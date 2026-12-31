"""Training sets A, B and C with one common set of validation and test photos. Run ml/data_validation/leakage.py first.

    python -m ml.data_preprocessing.build_experiments

A  the 9,753 photos the shipped model was trained on, unchanged
B  A without copies and suspect labels, plus the audited new sources (Bandal, diseased maize and millet)
C  B plus Karnataka: one farm visit to Pandavapura and the unlabelled leaves of V.C. Farm; trained with balanced sampling

Rules
* A photo that was locked away when the shipped model was made (test, validation, calibration, external) never trains B or C.
* A test photo that shows the same scene as a training photo of A, B or C is dropped for all three.
* External dried leaves are dropped: they were taken in the same field and hour as dried leaves the shipped model trained on.
* The internal test stays "same farm, same day": 100 % of its Thite photos were taken within 10 s of a training photo. It proves nothing
  about other farms. That is what external, blind_test.py and karnataka_test.py are for.
* Nothing is written unless no scene is on both sides.
"""
from __future__ import annotations

import hashlib
import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from ml.data_preprocessing.build_splits import _resize_copy
from ml.data_preprocessing.pandavapura import HOME
from ml.data_validation.leakage import OUT
from ml.duplicate_detection.find_duplicates import union_find
from ml.paths import EXTERNAL, METADATA, PROCESSED, REPORTS, ROOT

SHIPPED = "splits_2026-12-29-a3168024ce89.csv"
VAL_SHARE = 0.15


def turned_copies(f: pd.DataFrame, p: pd.DataFrame) -> set[int]:
    """Photos that are another photo of the same source, turned or mirrored. The one with the lower file number is kept."""
    number = f.key.str.extract(r"(\d+)\D*(?:_jpg\.rf\.\w+)?\.\w+$")[0].astype(float).fillna(0).to_numpy()
    q, drop = p[(p.turn > 0) & (p.ham <= 6) & (f.source.to_numpy()[p.i] == f.source.to_numpy()[p.j]) & (f.pool.to_numpy()[p.i] == "pool")], set()
    for i, j in zip(q.i, q.j):
        if i not in drop and j not in drop:
            drop.add(j if (number[i], i) < (number[j], j) else i)
    return drop


def last_part(d: pd.DataFrame, share: float = VAL_SHARE) -> pd.Series:
    """True for the last photos of every label in file order: neighbours in the numbering are neighbours in the field."""
    number = d.key.str.extract(r"-(\d+)-")[0].astype(float)
    return number.groupby(d.label).rank(pct=True) > 1 - share


def main() -> None:
    f = pd.read_csv(OUT / "fingerprints.csv", dtype=str, keep_default_na=False)
    p = pd.read_pickle(OUT / "pairs.pkl")
    shipped = pd.read_csv(PROCESSED / SHIPPED, low_memory=False).set_index("raw_path")
    v4 = pd.read_csv(PROCESSED / "v4/splits.csv", low_memory=False).set_index("raw_path")
    v6 = pd.read_csv(PROCESSED / "v6_invalid/splits.csv", low_memory=False).set_index("raw_path")
    known = pd.concat([v4, v6[v6.source == "mandya_vcfarm_2026"]])
    for c in ("path", "label", "source", "original_label"):
        f[c] = f.key.map(known[c])
    f["was"] = f.key.map(shipped.split).fillna("")
    karnataka = f.pool.str.startswith("pandavapura")
    f.loc[karnataka, "source"] = "mandya_leaf_stalk_2026"
    f.loc[karnataka, "original_label"] = f.key[karnataka].str.split("/").str[0]
    f.loc[karnataka, "label"] = np.where(f.original_label[karnataka] == "HEALTHY LEAF", "healthy", "unlabelled")
    blind = pd.read_csv(ROOT / "dataset/blind_test/index.csv").set_index("path")
    f["counts"] = f.key.map(blind.counts).ne(False)
    checked = pd.read_csv(OUT / "labels.csv").set_index("key").suspect
    f["suspect"] = f.key.map(checked).eq(True)
    f["scene"] = union_find(len(f), list(zip(p.i, p.j)))
    copies = turned_copies(f, p)
    f["copy"] = f.index.isin(copies)
    good = (f.error == "") & ~f["copy"]

    pool = f.pool == "pool"
    a_train = pool & (f.was == "train")
    new = pool & (f.was == "") & ~f.source.str.startswith("ood_", na=False) & good & ~f.suspect & (f.source != "mandya_vcfarm_2026")
    bandal, new_val = f.source == "bandal_2024", pd.Series(False, index=f.index)
    new_val[f.index[new & bandal]] = last_part(f[new & bandal]).astype(bool)
    rest = f[new & ~bandal]
    scenes = np.random.default_rng(42).permutation(rest.scene.unique())
    new_val[rest.index] = rest.scene.isin(scenes[:round(len(scenes) * VAL_SHARE)])
    b_train = (a_train & good & ~f.suspect) | (new & ~new_val)
    k_train = ((f.pool == "pandavapura_train") | (pool & (f.source == "mandya_vcfarm_2026"))) & good
    c_train = b_train | k_train
    any_train = a_train | c_train

    f["split"] = ""
    f.loc[pool & f.was.isin(["test", "calibration", "external", "validation"]) & good, "split"] = f.was
    f.loc[new_val, "split"] = "validation"
    f.loc[pool & f.source.str.startswith("ood_", na=False) & good, "split"] = "ood_" + f.source.str.removeprefix("ood_")
    log = {"same_field_dried_leaves_dropped": int(((f.split == "external") & (f.label == "dried_leaf")).sum())}
    f.loc[(f.split == "external") & (f.label == "dried_leaf"), "split"] = ""

    # the stricter side wins: tests lose photos that show a training scene, validation and calibration those that show a test scene
    def drop_linked(split: pd.Series, others: pd.Series, name: str) -> None:
        hit = split & f.scene.isin(f.scene[others])
        log[name] = f.split[hit].value_counts().to_dict()
        f.loc[hit, "split"] = ""

    drop_linked(f.split != "", any_train, "dropped_same_scene_as_training")
    probes = f.split.str.startswith("ood_")
    drop_linked(f.split.isin(["validation", "calibration", "test"]), probes, "dropped_same_scene_as_probe")
    drop_linked(f.split.isin(["validation", "calibration"]), f.split.eq("test") | f.split.eq("external"), "dropped_same_scene_as_test")
    drop_linked(f.split == "validation", f.split == "calibration", "dropped_same_scene_as_calibration")

    held = f.split != ""
    locked = f.pool.str.startswith("blind_") & f.counts | f.pool.isin(["jember", "pandavapura_test"])
    seen = set(f.scene[any_train])
    assert not seen & set(f.scene[held]), "a training scene is in a validation or test set"
    assert not seen & set(f.scene[locked]), "a training scene is in a blind, Karnataka or reserved test"
    both = f[held].groupby("scene").split.agg(lambda s: " and ".join(sorted(set(s))))
    both = both[both.str.contains(" and ")]
    assert both.empty, f"a scene is in two evaluation sets: {both.value_counts().to_dict()}"
    assert not (c_train & pool & f.was.isin(["test", "validation", "calibration", "external"])).any(), "a locked photo trains"
    assert not f["copy"][b_train | c_train | held].any(), "a turned copy is in use"

    new_paths = f.path.copy()
    jobs = []
    for i in f.index[f.pool == "pandavapura_train"]:
        name = f"mandya_leaf_stalk_2026__{hashlib.sha1(f.key[i].encode()).hexdigest()[:10]}.jpg"
        to = PROCESSED / "train" / f.label[i] / name
        new_paths[i] = str(to.relative_to(ROOT))
        if not to.exists():
            jobs.append((str(HOME / "extracted/train" / f.key[i]), str(to), False))
    with ProcessPoolExecutor(4) as workers:
        assert all(workers.map(_resize_copy, jobs, chunksize=16)), "a Karnataka photo failed to convert"
    f["path"] = new_paths

    columns = {"path": f.path, "label": f.label, "split": f.split, "source": f.source, "original_label": f.original_label, "dup_group": f.scene, "raw_path": f.key}
    everything, counts = pd.DataFrame(columns), {}
    evaluation = everything[held]
    for name, train in {"a": a_train, "b": b_train, "c": c_train}.items():
        d = pd.concat([everything[train].assign(split="train"), evaluation]).sort_values(["split", "label", "path"])
        assert d.path.is_unique and d.notna().all().all()
        folder = OUT / name
        folder.mkdir(exist_ok=True)
        d.to_csv(folder / "splits.csv", index=False)
        (folder / "classes.json").write_text((PROCESSED / "v4/classes.json").read_text(encoding="utf-8"), encoding="utf-8")
        version = f"v7{name}-" + hashlib.sha256(d[["path", "label", "split"]].to_csv(index=False).encode()).hexdigest()[:12]
        (folder / "VERSION").write_text(version + "\n", encoding="utf-8")
        t = d[d.split == "train"]
        counts[name] = {"version": version, "train_photos": len(t), "train_scenes": int(t.dup_group.nunique()), "karnataka": int(t.source.str.startswith("mandya").sum()),
                        "by_label": t.label.str.replace("unsupported__.*", "other sugarcane problems", regex=True).value_counts().to_dict()}
    evaluated = evaluation.assign(label=evaluation.label.str.replace("unsupported__.*", "other sugarcane problems", regex=True))
    usable = pool & good & ~f.suspect | k_train | (f.pool == "pandavapura_test")
    v4_photo = pool & (f.source != "mandya_vcfarm_2026")
    log |= {
        "collection_photos": int(v4_photo.sum()), "unreadable": int((f.error != "").sum()), "turned_copies": f[f["copy"]].source.value_counts().to_dict(),
        "suspect_labels": int((f.suspect & ~f["copy"]).sum()), "usable_from_collection": int((v4_photo & good & ~f.suspect).sum()),
        "usable_with_karnataka": int(usable.sum()), "scenes_with_karnataka": int(f.scene[usable].nunique()),
        "shipped_training_photos_without_fingerprint": int((~shipped[shipped.split == "train"].index.isin(f.key)).sum()),
        "experiments": counts, "evaluation": pd.crosstab(evaluated.label, evaluated.split).to_dict(),
        "evaluation_totals": evaluation.split.value_counts().to_dict(), "locked": f[locked].pool.value_counts().to_dict(),
    }
    (METADATA / "experiments_v7.json").write_text(json.dumps(log, indent=2, default=int), encoding="utf-8")
    answers = pd.read_csv(OUT / "labels.csv")[["key", "answer", "p_answer"]]
    f[f.suspect & ~f["copy"]][["key", "path", "source", "label"]].merge(answers, on="key").to_csv(REPORTS / "dataset/suspect_labels.csv", index=False)
    print(json.dumps(log, indent=1, default=int))
    print("no scene on both sides, no locked photo in training, no turned copy in use")


if __name__ == "__main__":
    main()
