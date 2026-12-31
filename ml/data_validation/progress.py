"""One line per photo with its origin, and how far each condition is from 10,000 real photos.

    python -m ml.data_validation.progress

Writes dataset/metadata/inventory_manifest_v7.csv (local), documentation/DATASET_PROGRESS.md and frontend/src/data/priorities.json, which
the website shows. Run build_experiments first.
Counts only what is on disk. Unknown stays unknown: no place, plant part or severity is guessed.
"""
from __future__ import annotations

import json
import sys

import numpy as np
import pandas as pd
import yaml

from ml.data_preprocessing.build_experiments import turned_copies
from ml.data_preprocessing.build_splits import NOT_SUGARCANE, UNLABELLED, UNSUPPORTED_PREFIX, assign_labels
from ml.data_validation.leakage import OUT
from ml.duplicate_detection.find_duplicates import union_find
from ml.paths import METADATA, ROOT

TARGET = 10_000
KARNATAKA = {"mandya_leaf_stalk_2026": "Karnataka (Pandavapura, Mandya)", "mandya_vcfarm_2026": "Karnataka (V.C. Farm, Mandya)"}
REGION = {"thite_dib2024": "India (Pune, Maharashtra)", "daphal_koli_2022": "India (Maharashtra)", "kolase_2025": "India (Maharashtra)",
          "shikalgar_2024": "India (GPS in 29 % of the photos)", "sugarcaneld_bd": "Bangladesh"}
EXPERT = {"thite_dib2024", "sugarcaneld_bd"}  # named by botanists or plant pathologists, according to the source; none was checked for this project
CANDIDATES = {"unsupported__EyeSpot": "eye_spot", "unsupported__Eyespot": "eye_spot", "unsupported__RingSpot": "ring_spot"}
NO_PHOTOS = ["leaf_scald", "red_stripe", "wilt", "ratoon_stunting", "root_rot"]


def manifest() -> pd.DataFrame:
    sources = yaml.safe_load((ROOT / "ml/configs/datasets.yaml").read_text(encoding="utf-8"))["datasets"]
    inv = pd.read_csv(METADATA / "inventory.csv", low_memory=False)
    inv = assign_labels(inv[~inv.source.isin({"spbdd_2026"})], {s["key"]: s["role"] for s in sources}).rename(columns={"path": "key"})
    f, pairs = pd.read_csv(OUT / "fingerprints.csv", dtype=str, keep_default_na=False), pd.read_pickle(OUT / "pairs.pkl")
    f["scene"] = union_find(len(f), list(zip(pairs.i, pairs.j)))
    f["source"] = f.key.map(inv.set_index("key").source).fillna(f.pool)
    f["turned"] = f.index.isin(turned_copies(f, pairs))
    k = f[f.pool.str.startswith("pandavapura")]
    local = pd.DataFrame({"key": k.key, "source": "mandya_leaf_stalk_2026", "original_label": k.key.str.split("/").str[0], "readable": True, "sha256": k.key})
    local["label"] = np.where(local.original_label == "HEALTHY LEAF", "healthy", UNLABELLED)
    d = pd.concat([inv, local], ignore_index=True).merge(f[["key", "scene", "turned", "camera", "time"]], on="key", how="left")
    suspect = pd.read_csv(OUT / "labels.csv").set_index("key").suspect
    left_out = d.scene.isna()  # excluded look-alike, two labels for one photo, or a copy
    d["status"] = np.select([~d.readable.astype(bool), d.sort_values("key").sha256.duplicated().reindex(d.index), d.turned.eq(True), d.key.map(suspect).eq(True), left_out],
                            ["unreadable", "identical copy", "turned copy", "label in doubt", "left out: label unclear or contradictory"], "usable")
    for name in "abc":
        d[f"use_{name}"] = d.key.map(pd.read_csv(OUT / name / "splits.csv", low_memory=False).set_index("raw_path").split)
    d.loc[d.key.isin(k.key[k.pool == "pandavapura_test"]), ["use_a", "use_b", "use_c"]] = "karnataka_test"
    d["licence"] = d.source.map({s["key"]: s["licence"] for s in sources})
    d["region"] = d.source.map(KARNATAKA | REGION).fillna("not stated")
    d["label_status"] = np.where(d.source.isin(EXPERT), "expert, according to the source", "source label, not checked by an expert")
    d["plant_part"], d["severity"], d["checked_by_project_expert"] = "not annotated", "not annotated", False
    d["image_id"] = [f"{s}-{n}" for s, n in zip(d.source, d.groupby("source").cumcount())]
    d["condition"] = d.label.replace(CANDIDATES)
    return d


def table(d: pd.DataFrame, conditions: list[str]) -> pd.DataFrame:
    rows = []
    for c in conditions:
        g = d[d.condition == c]
        ok = g[g.status == "usable"]
        rows.append({"Condition": c.replace("_", " "), "Files": len(g), "Copies": int(g.status.isin(["identical copy", "turned copy"]).sum()),
                     "Label doubtful or left out": int(g.status.str.contains("label").sum()), "**Usable**": len(ok), "Scenes": int(ok.scene.nunique()), "Sources": ok.source.nunique(),
                     "Named by an expert (source)": int(ok.source.isin(EXPERT).sum()), "Karnataka": int(ok.region.str.startswith("Karnataka").sum()),
                     "Elsewhere in India": int(ok.region.str.startswith("India").sum()), "**Missing to 10,000**": TARGET - len(ok)})
    return pd.DataFrame(rows)


def splits(d: pd.DataFrame, conditions: list[str]) -> pd.DataFrame:
    """Where the usable photos went (experiments B and C share every evaluation set) and why others were left out."""
    rows = []
    for c in conditions:
        g = d[d.condition == c]
        n, why = g.use_c.value_counts(), g.status.value_counts()
        rows.append({"Condition": c.replace("_", " "), "Training B": int((g.use_b == "train").sum()), "Training C": int(n.get("train", 0)), "Validation": int(n.get("validation", 0)),
                     "Internal test": int(n.get("test", 0)), "Calibration": int(n.get("calibration", 0)), "Other-farm test": int(n.get("external", 0)),
                     "Karnataka test": int(n.get("karnataka_test", 0)), "In no set (scene or field shared with another set)": int((g.use_c.isna() & (g.status == "usable")).sum()),
                     "Identical copy": int(why.get("identical copy", 0)), "Turned copy": int(why.get("turned copy", 0)), "Label in doubt": int(why.get("label in doubt", 0)),
                     "Label unclear or contradictory": int(why.get("left out: label unclear or contradictory", 0))})
    return pd.DataFrame(rows)


def website(d: pd.DataFrame, classes: list[str]) -> dict:
    """What the website says about priorities: conditions known from one source only come first, then those with the fewest scenes."""
    sys.path.insert(0, str(ROOT / "backend"))
    from app.core.disease_info import DISEASES

    ok, local = d[d.status == "usable"], d[(d.status == "usable") & d.source.eq("mandya_leaf_stalk_2026")]
    need = [{"id": c, "name": DISEASES[c]["name"], "photograph": DISEASES[c]["view"], "photos": int((ok.condition == c).sum()), "sources": int(ok[ok.condition == c].source.nunique()),
             "scenes": int(ok[ok.condition == c].scene.nunique())} for c in classes if c not in ("healthy", "dried_leaf")]
    return {"karnataka": {"healthy": int((local.condition == "healthy").sum()), "diseased_unnamed": int((local.condition == UNLABELLED).sum()), "disease_named": 0},
            "conditions": sorted(need, key=lambda x: (x["sources"] > 1, x["scenes"]))}


def main() -> None:
    d = manifest()
    assert d.key.is_unique and (d.status != "").all()
    d[["image_id", "key", "condition", "original_label", "plant_part", "region", "source", "licence", "scene", "camera", "time", "label_status", "severity",
       "checked_by_project_expert", "status", "use_a", "use_b", "use_c"]].to_csv(METADATA / "inventory_manifest_v7.csv", index=False)
    classes = json.loads((OUT / "c/classes.json").read_text(encoding="utf-8"))
    now, new = table(d, classes), table(d, ["eye_spot", "ring_spot", *NO_PHOTOS])
    sick = d[(d.region.str.startswith("Karnataka")) & (d.condition == UNLABELLED)]
    total = lambda t: {k: int(v) if k != "Sources" else "" for k, v in t.drop(columns="Condition").sum().items()}  # noqa: E731
    now.loc[len(now)] = {"Condition": "**all 12**"} | total(now)
    share = now["**Usable**"].iloc[-1] / (TARGET * len(classes))
    other = d[d.condition.str.startswith(UNSUPPORTED_PREFIX, na=False) & (d.status == "usable")]
    text = f"""# Progress towards 10,000 real photos per condition

Written by `ml/data_validation/progress.py` from the files on disk. Do not edit by hand.
Only photos that may be used under their licence. Copies are not counted. Usable includes photos kept for validation and tests.

## The 12 present conditions
{now.to_markdown(index=False)}

**{share:.1%} of the 12-condition goal is reached.** "Scenes" says more about value than the number of photos: many are shots of the same leaf.

## Training, validation, tests and photos left out
{splits(d, classes).to_markdown(index=False)}

Doubtful labels are left out of training only. Hard photos stay in the tests.

## Proposed conditions
{new.to_markdown(index=False)}

Whether these conditions can be judged from a photo at all: [V2_TAXONOMY.md](V2_TAXONOMY.md).

## What is not known
* **Karnataka:** no photo from Karnataka has a disease name. {len(sick)} usable leaves are "diseased" or not judged at all, the others are healthy.
* **Plant part and severity** are not annotated in any source that may be used. They are not guessed.
* **Checked for this project by a plant pathologist: 0 photos.** "Named by an expert" repeats what the source says.
* Also usable, but not a condition of the app: {len(other):,} photos of other sugarcane problems and {int(((d.condition == NOT_SUGARCANE) & (d.status == "usable")).sum()):,} of other plants and objects.

The origin, licence, scene and use of every photo: `dataset/metadata/inventory_manifest_v7.csv` (local file, {len(d):,} lines).
"""
    (ROOT / "documentation/DATASET_PROGRESS.md").write_text(text, encoding="utf-8", newline="\n")
    data = ROOT / "frontend/src/data/priorities.json"
    data.parent.mkdir(exist_ok=True)
    data.write_text(json.dumps(website(d, classes), indent=2) + "\n", encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
