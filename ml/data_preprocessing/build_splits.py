"""Build leakage-resistant train / validation / test / external splits and resized copies.

    python -m ml.data_preprocessing.build_splits

Rules
* Labels come only from dataset/metadata/class_mapping.json; an unmapped label aborts the run.
* Duplicate groups (exact + near-duplicate pHash clusters, see ml/duplicate_detection) are never
  split across train / validation / test. Exact byte-identical copies are kept once.
* A duplicate group whose members carry different standardized labels is excluded (label conflict).
* train_pool sources -> stratified group split 70 / 15 / 15 (seeded).
* external_test sources -> "external" split; images near-duplicate to anything in the train pool are
  dropped so external numbers stay independent. Unsupported-condition probes stay in "external" with
  their own label (they are scored as must-reject, never as a class).
* ood_probe sources (non-sugarcane images) -> "ood_<key>" splits.
* dataset/raw is read-only. Resized copies (long side 512, JPEG q95) go to dataset/processed and
  dataset/external_test.
"""
from __future__ import annotations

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


def load_mapping() -> dict[tuple[str, str], dict]:
    m = json.loads((METADATA / "class_mapping.json").read_text(encoding="utf-8"))
    return {(r["source"], r["original"]): r for r in m["mappings"]}


def assign_labels(inv: pd.DataFrame, roles: dict[str, str]) -> pd.DataFrame:
    mapping = load_mapping()
    labels, decisions = [], []
    unknown = set()
    for src, orig in zip(inv.source, inv.original_label):
        if roles[src] == "ood_probe":
            labels.append(f"{UNSUPPORTED_PREFIX}{src}")
            decisions.append("ood_probe")
            continue
        r = mapping.get((src, orig))
        if r is None:
            unknown.add((src, orig))
            labels.append(None), decisions.append("unmapped")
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


def _resize_copy(job: tuple[str, str]) -> bool:
    src, dst = job
    img = cv2.imread(src, cv2.IMREAD_COLOR)
    if img is None:
        return False
    h, w = img.shape[:2]
    k = LONG_SIDE / max(h, w)
    if k < 1:
        img = cv2.resize(img, (round(w * k), round(h * k)), interpolation=cv2.INTER_AREA)
    from pathlib import Path

    Path(dst).parent.mkdir(parents=True, exist_ok=True)
    return bool(cv2.imwrite(dst, img, [cv2.IMWRITE_JPEG_QUALITY, 95]))


def main() -> None:
    manifest = yaml.safe_load((ROOT / "ml/configs/datasets.yaml").read_text(encoding="utf-8"))["datasets"]
    roles = {d["key"]: d["role"] for d in manifest}
    inv = pd.read_csv(METADATA / "inventory.csv")
    inv = inv[inv.readable.astype(bool)].copy()
    inv = assign_labels(inv, roles)
    log: dict[str, int] = {"readable": len(inv)}

    excluded = inv[inv.label.isna()]
    log["excluded_by_mapping"] = len(excluded)
    inv = inv[inv.label.notna()].copy()

    # exact duplicate bytes: keep one copy (deterministically the first path)
    before = len(inv)
    inv = inv.sort_values("path").drop_duplicates("sha256", keep="first")
    log["exact_duplicate_copies_dropped"] = before - len(inv)

    # label conflicts inside a duplicate group -> drop the group (supported labels only)
    sup = inv[~inv.label.str.startswith(UNSUPPORTED_PREFIX)]
    conflict_groups = sup.groupby("dup_group").label.nunique()
    conflict_groups = set(conflict_groups[conflict_groups > 1].index)
    conflicts = inv[inv.dup_group.isin(conflict_groups)]
    conflicts.to_csv(REPORTS / "dataset" / "label_conflicts.csv", index=False)
    inv = inv[~inv.dup_group.isin(conflict_groups)]
    log["label_conflict_images_dropped"] = len(conflicts)

    inv["role"] = inv.source.map(roles)
    pool = inv[inv.role == "train_pool"].copy()
    pool["split"] = group_split(pool)

    ext = inv[inv.role == "external_test"].copy()
    leaked = ext.dup_group.isin(set(pool.dup_group))
    log["external_dropped_as_near_duplicate_of_train_pool"] = int(leaked.sum())
    ext = ext[~leaked].assign(split="external")

    probes = inv[inv.role == "ood_probe"].copy()
    probes["split"] = "ood_" + probes.source

    df = pd.concat([pool, ext, probes], ignore_index=True)
    out_paths, jobs = [], []
    for r in df.itertuples():
        stem = hashlib.sha1(r.path.encode()).hexdigest()[:10]
        name = f"{r.source}__{stem}.jpg"
        if r.split in ("train", "validation", "test"):
            dst = PROCESSED / r.split / r.label / name
        elif r.split == "external":
            dst = EXTERNAL / r.label / name
        else:
            dst = EXTERNAL / "ood_probes" / r.source / name
        out_paths.append(str(dst.relative_to(ROOT)))
        if not dst.exists():
            jobs.append((str(ROOT / r.path), str(dst)))
    with ProcessPoolExecutor() as pool_ex:
        ok = list(pool_ex.map(_resize_copy, jobs, chunksize=32))
    if not all(ok):
        raise SystemExit(f"{ok.count(False)} images failed to convert")

    splits = pd.DataFrame({
        "path": out_paths, "label": df.label, "split": df.split, "source": df.source,
        "original_label": df.original_label, "dup_group": df.dup_group, "raw_path": df.path,
    }).sort_values(["split", "label", "path"])
    PROCESSED.mkdir(parents=True, exist_ok=True)
    splits.to_csv(PROCESSED / "splits.csv", index=False)
    classes = sorted(splits[splits.split == "train"].label.unique())
    (PROCESSED / "classes.json").write_text(json.dumps(classes, indent=2), encoding="utf-8")
    digest = hashlib.sha256(splits[["path", "label", "split"]].to_csv(index=False).encode()).hexdigest()[:12]
    (PROCESSED / "VERSION").write_text(f"{date.today()}-{digest}\n", encoding="utf-8")

    # leakage self-check: no duplicate group in more than one of train/validation/test
    inner = splits[splits.split.isin(["train", "validation", "test"])]
    assert (inner.groupby("dup_group").split.nunique() == 1).all(), "duplicate group leaked across splits"
    assert not set(splits[splits.split == "external"].dup_group) & set(inner.dup_group), "external leaked"

    log["final_counts"] = splits.groupby("split").size().to_dict()
    log["classes"] = classes
    log["version"] = (PROCESSED / "VERSION").read_text(encoding="utf-8").strip()
    (METADATA / "split_log.json").write_text(json.dumps(log, indent=2, default=int), encoding="utf-8")
    print(json.dumps(log, indent=2, default=int))
    print(pd.crosstab(splits.label, splits.split).to_string())


if __name__ == "__main__":
    main()
