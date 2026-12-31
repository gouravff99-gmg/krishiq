"""Build leakage-resistant train / validation / test / external splits and resized copies.

    python -m ml.data_preprocessing.build_splits [--with-unlicensed]

Rules
* Labels come only from dataset/metadata/class_mapping.json; an unmapped label aborts the run.
* Duplicate groups (exact + near-duplicate pHash clusters, see ml/duplicate_detection) are never
  split across train / validation / test. Exact byte-identical copies are kept once.
* A duplicate group whose members carry different standardized labels is excluded (label conflict).
* train_pool sources -> stratified group split 70 / 15 / 15 (seeded). Sugarcane with a condition that is not a
  supported class stays in, labelled unsupported__<name>: it teaches "sugarcane, but no confident disease".
* negative_pool sources (other crops, people, objects) -> the same split, labelled not_sugarcane. They train the
  domain detector only and never count as a disease class.
* external_split source -> a seeded, group-aware third becomes "calibration" (sets the thresholds), the rest "external".
  Never trained on, except the labels in `train_labels`: of those, a third goes to training and a third to each of the others.
* calibration sources -> "calibration" split as a whole. train_and_calibration -> half to training, half to calibration, by group.
* external_test sources -> "external" split; images near-duplicate to anything in the train pool are
  dropped so external numbers stay independent. Unsupported-condition probes stay in "external" with
  their own label (sugarcane that must not get a confident diagnosis).
* ood_probe sources (non-sugarcane images) -> "ood_<key>" splits.
* dataset/raw is read-only. Resized copies (long side 512, JPEG q95) go to dataset/processed and
  dataset/external_test.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from concurrent.futures import ProcessPoolExecutor
from datetime import date

import cv2
import numpy as np
import pandas as pd
import yaml
from sklearn.model_selection import StratifiedGroupKFold

from ml.paths import EXTERNAL, METADATA, PROCESSED, REPORTS, ROOT

SEED = 42
LONG_SIDE = 512
UNSUPPORTED_PREFIX = "unsupported__"
NOT_SUGARCANE = "not_sugarcane"
UNLABELLED = "unlabelled"  # sugarcane, disease unknown: trains the sugarcane check only


def load_mapping() -> dict[tuple[str, str], dict]:
    m = json.loads((METADATA / "class_mapping.json").read_text(encoding="utf-8"))
    return {(r["source"], r["original"]): r for r in m["mappings"]}


def assign_labels(inv: pd.DataFrame, roles: dict[str, str]) -> pd.DataFrame:
    mapping = load_mapping()
    labels, decisions = [], []
    unknown = set()
    for src, orig in zip(inv.source, inv.original_label):
        if roles[src] in ("ood_probe", "negative_pool"):
            labels.append(NOT_SUGARCANE)
            decisions.append(roles[src])
            continue
        r = mapping.get((src, orig))
        if r is None:
            unknown.add((src, orig))
            labels.append(None), decisions.append("unmapped")
        elif r["decision"] == "unlabelled":
            labels.append(UNLABELLED), decisions.append("unlabelled")
        elif r["decision"] == "map":
            labels.append(r["standard"]), decisions.append("map")
        elif r["decision"] == "unsupported_probe":
            labels.append(f"{UNSUPPORTED_PREFIX}{orig}"), decisions.append("unsupported_probe")
        else:
            labels.append(None), decisions.append(r["decision"])
    if unknown:
        raise SystemExit(f"Unmapped labels (add them to class_mapping.json): {sorted(unknown)}")
    inv = inv.assign(label=labels, decision=decisions)
    return inv


def group_split(df: pd.DataFrame) -> pd.Series:
    """~70/15/15 with whole duplicate-groups per split, stratified by label."""
    split = pd.Series("train", index=df.index)
    outer = StratifiedGroupKFold(n_splits=7, shuffle=True, random_state=SEED)  # 1/7 ≈ 14% test
    rest_idx, test_idx = next(outer.split(df, df.label, df.dup_group))
    split.iloc[test_idx] = "test"
    rest = df.iloc[rest_idx]
    inner = StratifiedGroupKFold(n_splits=6, shuffle=True, random_state=SEED)  # 1/6 of 6/7 ≈ 14% val
    _, val_idx = next(inner.split(rest, rest.label, rest.dup_group))
    split.loc[rest.index[val_idx]] = "validation"
    return split


def trim_black(img: np.ndarray) -> np.ndarray:
    """Cut off black padding: no phone photo has it, and it could be learned as a sign of a disease."""
    lit = img.max(2) > 16
    ys, xs = np.flatnonzero(lit.mean(1) > 0.2), np.flatnonzero(lit.mean(0) > 0.2)
    return img[ys[0]:ys[-1] + 1, xs[0]:xs[-1] + 1] if len(ys) and len(xs) else img


def _resize_copy(job: tuple[str, str, bool]) -> bool:
    src, dst, padded = job
    img = cv2.imdecode(np.fromfile(src, np.uint8), cv2.IMREAD_COLOR)  # imread cannot open non-ASCII paths on Windows
    if img is None:
        return False
    if padded:
        img = trim_black(img)
    h, w = img.shape[:2]
    k = LONG_SIDE / max(h, w)
    if k < 1:
        img = cv2.resize(img, (round(w * k), round(h * k)), interpolation=cv2.INTER_AREA)
    from pathlib import Path

    Path(dst).parent.mkdir(parents=True, exist_ok=True)
    return bool(cv2.imwrite(dst, img, [cv2.IMWRITE_JPEG_QUALITY, 95]))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--with-unlicensed", action="store_true", help="add sources marked needs_permission; do not release a model trained on them without it")
    unlicensed = ap.parse_args().with_unlicensed
    manifest = yaml.safe_load((ROOT / "ml/configs/datasets.yaml").read_text(encoding="utf-8"))["datasets"]
    left_out = {d["key"] for d in manifest if d.get("needs_permission") and not unlicensed}
    flagged = lambda flag: {d["key"] for d in manifest if d.get(flag)}  # noqa: E731
    roles = {d["key"]: d["role"] for d in manifest}
    inv = pd.read_csv(METADATA / "inventory.csv")
    inv = inv[inv.readable.astype(bool) & ~inv.source.isin(left_out)].copy()
    inv = inv[~(inv.source.isin(flagged("own_split")) & inv.path.str.contains(r"[\\/]test[\\/]"))]
    inv.loc[inv.source.isin(flagged("unlabelled")), "original_label"] = UNLABELLED
    log: dict[str, int] = {"readable": len(inv)}
    barred = {(d["key"], label) for d in manifest for label in d.get("exclude_labels", [])}
    keep = [pair not in barred for pair in zip(inv.source, inv.original_label)]
    log["excluded_look_alikes"] = len(inv) - sum(keep)
    inv = assign_labels(inv[keep], roles)

    excluded = inv[inv.label.isna()]
    log["excluded_by_mapping"] = len(excluded)
    inv = inv[inv.label.notna()].copy()

    # exact duplicate bytes: keep one copy (deterministically the first path)
    before = len(inv)
    inv = inv.sort_values("path").drop_duplicates("sha256", keep="first")
    log["exact_duplicate_copies_dropped"] = before - len(inv)

    # label conflicts inside a duplicate group -> drop the group (supported labels only)
    sup = inv[inv.label != NOT_SUGARCANE]
    conflict_groups = sup.groupby("dup_group").label.nunique()
    conflict_groups = set(conflict_groups[conflict_groups > 1].index)
    conflicts = inv[inv.dup_group.isin(conflict_groups)]
    conflicts.to_csv(REPORTS / "dataset" / "label_conflicts.csv", index=False)
    inv = inv[~inv.dup_group.isin(conflict_groups)]
    log["label_conflict_images_dropped"] = len(conflicts)

    inv["role"] = inv.source.map(roles)
    pool = inv[inv.role.isin(["train_pool", "negative_pool"])].copy()
    own, bare = pool.source.isin(flagged("own_split")), pool.source.isin(flagged("unlabelled"))
    pool["split"] = "train"
    pool.loc[~own & ~bare, "split"] = group_split(pool[~own & ~bare])
    pool.loc[own & pool.path.str.contains(r"[\\/]val[\\/]"), "split"] = "validation"

    ext = inv[inv.role.isin(["external_test", "external_split", "calibration", "train_and_calibration"])].copy()
    leaked = ext.dup_group.isin(set(pool.dup_group))
    log["external_dropped_as_near_duplicate_of_train_pool"] = int(leaked.sum())
    ext = ext[~leaked]
    ext["split"] = np.where(ext.role == "calibration", "calibration", "external")
    half = ext[ext.role == "train_and_calibration"]
    if len(half):
        a, b = next(StratifiedGroupKFold(n_splits=2, shuffle=True, random_state=SEED).split(half, half.label, half.dup_group))
        ext.loc[half.index[a], "split"], ext.loc[half.index[b], "split"] = "train", "calibration"
    part = ext[ext.role == "external_split"]
    if len(part):
        thirds = [part.index[i] for _, i in StratifiedGroupKFold(n_splits=3, shuffle=True, random_state=SEED).split(part, part.label, part.dup_group)]
        ext.loc[thirds[0], "split"] = "calibration"
        train_labels = {label for d in manifest for label in d.get("train_labels", [])}
        ext.loc[[i for i in thirds[1] if ext.label[i] in train_labels], "split"] = "train"

    probes = inv[inv.role == "ood_probe"].copy()
    probes = probes[~probes.dup_group.isin(set(pool.dup_group))]
    probes["split"] = "ood_" + probes.source.str.removeprefix("ood_")

    df = pd.concat([pool, ext, probes], ignore_index=True)
    out_paths, jobs = [], []
    for r in df.itertuples():
        stem = hashlib.sha1(r.path.encode()).hexdigest()[:10]
        name = f"{r.source}__{stem}.jpg"
        if r.split in ("train", "validation", "test"):
            dst = PROCESSED / r.split / r.label / name
        elif r.split in ("external", "calibration"):
            dst = EXTERNAL / r.label / name
        else:
            dst = EXTERNAL / "ood_probes" / r.source / name
        out_paths.append(str(dst.relative_to(ROOT)))
        if not dst.exists():
            jobs.append((str(ROOT / r.path), str(dst), r.source in flagged("padded")))
    with ProcessPoolExecutor(3) as pool_ex:
        ok = list(pool_ex.map(_resize_copy, jobs, chunksize=32))
    if not all(ok):
        raise SystemExit(f"{ok.count(False)} images failed to convert")

    splits = pd.DataFrame({
        "path": out_paths, "label": df.label, "split": df.split, "source": df.source,
        "original_label": df.original_label, "dup_group": df.dup_group, "raw_path": df.path,
    }).sort_values(["split", "label", "path"])
    # leakage self-check, before anything is written: no duplicate group in more than one of train/validation/test
    inner = splits[splits.split.isin(["train", "validation", "test"])]
    assert (inner.groupby("dup_group").split.nunique() == 1).all(), "duplicate group leaked across splits"
    outer = splits[splits.split.isin(["external", "calibration"])]
    assert not set(outer.dup_group) & set(inner.dup_group), "external leaked"
    assert (outer.groupby("dup_group").split.nunique() == 1).all(), "calibration source leaked into the external test"

    PROCESSED.mkdir(parents=True, exist_ok=True)
    splits.to_csv(PROCESSED / "splits.csv", index=False)
    classes = sorted(c for c in splits[splits.split == "train"].label.unique()
                     if c not in (NOT_SUGARCANE, UNLABELLED) and not c.startswith(UNSUPPORTED_PREFIX))
    (PROCESSED / "classes.json").write_text(json.dumps(classes, indent=2), encoding="utf-8")
    digest = hashlib.sha256(splits[["path", "label", "split"]].to_csv(index=False).encode()).hexdigest()[:12]
    (PROCESSED / "VERSION").write_text(f"{date.today()}-{digest}\n", encoding="utf-8")

    log["final_counts"] = splits.groupby("split").size().to_dict()
    log["classes"] = classes
    log["version"] = (PROCESSED / "VERSION").read_text(encoding="utf-8").strip()
    (METADATA / "split_log.json").write_text(json.dumps(log, indent=2, default=int), encoding="utf-8")
    print(json.dumps(log, indent=2, default=int))
    print(pd.crosstab(splits.label, splits.split).to_string())


if __name__ == "__main__":
    main()
