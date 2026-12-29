"""Write dataset reports from inventory.csv / duplicate_report.csv / splits.csv (all numbers computed).

    python -m ml.data_validation.report
"""
from __future__ import annotations

import json
from datetime import datetime

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

from ml.paths import METADATA, PROCESSED, REPORTS  # noqa: E402

OUT = REPORTS / "dataset"


def md(df: pd.DataFrame) -> str:
    return df.to_markdown()


def main() -> None:
    inv = pd.read_csv(METADATA / "inventory.csv")
    dup = pd.read_csv(OUT / "duplicate_report.csv") if (OUT / "duplicate_report.csv").exists() else pd.DataFrame()
    splits = pd.read_csv(PROCESSED / "splits.csv")
    log = json.loads((METADATA / "split_log.json").read_text(encoding="utf-8"))
    ok = inv[inv.readable.astype(bool)]

    flagged = inv[inv["flags"].fillna("") != ""][["path", "source", "original_label", "flags", "blur", "brightness", "width", "height"]]
    flagged.to_csv(OUT / "flagged_images.csv", index=False)
    flag_counts = inv["flags"].fillna("").str.split(";").explode().loc[lambda s: s != ""].value_counts()

    by_src = ok.groupby("source").agg(images=("path", "size"), labels=("original_label", "nunique"),
                                      median_w=("width", "median"), median_h=("height", "median"),
                                      blur_p01=("blur", lambda s: s.quantile(0.01)), blur_median=("blur", "median"),
                                      brightness_median=("brightness", "median"))
    fmt = ok.groupby(["source", "format"]).size().unstack(fill_value=0)
    dims = ok.assign(dim=ok.width.astype(int).astype(str) + "x" + ok.height.astype(int).astype(str)).groupby("source").dim.agg(
        lambda s: ", ".join(f"{k} ({v})" for k, v in s.value_counts().head(4).items()))

    dup_summary = "No duplicate pairs found."
    if len(dup):
        dup_summary = md(pd.DataFrame({
            "pairs": [len(dup)], "exact_byte_identical": [int(dup.exact.sum())],
            "near_duplicate_only": [int((~dup.exact).sum())],
            "pairs_with_conflicting_original_labels": [int(dup.label_conflict.sum())],
            "cross_source_pairs": [int(dup.cross_source.sum())],
        }))
        within = dup[~dup.cross_source].groupby(["source_a", "label_a"]).size().rename("near/exact pairs within class")
        dup_summary += "\n\nPairs within the same source, by class:\n\n" + md(within.to_frame())

    q = f"""# Data quality report

Generated {datetime.now():%Y-%m-%d %H:%M} by `python -m ml.data_validation.report`.
Inputs: `dataset/metadata/inventory.csv` (one row per raw file), `reports/dataset/duplicate_report.csv`.
**No raw file was modified or deleted.** Flags are for human review; see `flagged_images.csv`.

## Files audited
* Total files: {len(inv)} · readable: {len(ok)} · corrupted/unreadable: {int((~inv.readable.astype(bool)).sum())}

## Per source
{md(by_src.round(1))}

### File formats
{md(fmt)}

### Most common dimensions
{md(dims.to_frame("top dimensions (count)"))}

## Quality flags (review only, nothing removed automatically)
Thresholds: blurry = var(Laplacian) < 60 on a 512-px copy; dark = mean < 40; overexposed = mean > 220;
too_small = short side < 128 px.

{md(flag_counts.to_frame("images")) if len(flag_counts) else "No images flagged."}

## Duplicates and near-duplicates
Exact = identical SHA-256. Near = 64-bit pHash Hamming distance ≤ 6. Near-duplicates are joined into
groups that are kept inside one split (see `ml/duplicate_detection/find_duplicates.py`).

{dup_summary}

## Label consistency
* Images whose duplicate group carried conflicting *standardized* labels were excluded from splits:
  {log.get('label_conflict_images_dropped', 0)} images (`label_conflicts.csv`).
* Images excluded by the class mapping (ambiguous labels, e.g. unspecified "Rust"): {log.get('excluded_by_mapping', 0)}.
* Missing labels (file not inside a class folder): {int((inv.original_label.fillna('') == '').sum())}.
"""
    (OUT / "data_quality_report.md").write_text(q, encoding="utf-8")

    ct = pd.crosstab(splits.label, splits.split)
    order = [c for c in ["train", "validation", "test", "external"] if c in ct.columns] + [c for c in ct.columns if c.startswith("ood_")]
    ct = ct[order]
    sup = ct.loc[[i for i in ct.index if not i.startswith("unsupported__") and i != "not_sugarcane"], [c for c in ("train", "validation", "test") if c in ct]]
    imbalance = sup.sum(1)
    s = f"""# Dataset summary

Dataset version **{log['version']}** (`dataset/processed/VERSION`). Built by `python -m ml.data_preprocessing.build_splits`.

## Pipeline counts
{md(pd.Series({k: v for k, v in log.items() if not isinstance(v, (dict, list))}).to_frame("count"))}

## Images per class and split
{md(ct)}

* train / validation / test come from the training sources, split by duplicate group (seed 42).
* `external` comes only from independent sources the model never sees in training.
* `unsupported__*` rows are sugarcane with a condition that is not a class: they should end as *uncertain*.
* `not_sugarcane` rows train and test the separate sugarcane check; `ood_*` columns are sources it never trained on.
* Class imbalance (train+val+test): largest/smallest = {imbalance.max() / max(1, imbalance.min()):.1f}×
  ({imbalance.idxmax()} {imbalance.max()} vs {imbalance.idxmin()} {imbalance.min()}). Handled with
  inverse-sqrt-frequency class weights in the loss and macro-F1 for model selection.

![class distribution](class_distribution.png)
"""
    (OUT / "dataset_summary.md").write_text(s, encoding="utf-8")

    fig, ax = plt.subplots(figsize=(10, 5))
    sup.sort_values("train").plot.barh(stacked=True, ax=ax, color=["#285c35", "#8fbf7f", "#c9ddc1"][: len(sup.columns)])
    ax.set_xlabel("Images"), ax.set_ylabel(""), ax.set_title("Supported classes: images per split")
    ax.grid(axis="x", alpha=0.3)
    fig.tight_layout(), fig.savefig(OUT / "class_distribution.png", dpi=150), plt.close(fig)
    print(f"wrote {OUT / 'data_quality_report.md'} and dataset_summary.md")  # a Windows console cannot print every symbol in them


if __name__ == "__main__":
    main()
