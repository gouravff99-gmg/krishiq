"""Where does a run fail? Lists and pictures of its mistakes on held-out photos, from the predictions evaluate.py saved.

    python -m ml.evaluation.hard_examples --arch convnext [--run <run_id>]

Writes reports/evaluation/hard_examples/: mistakes.csv, summary.md and one picture sheet per frequent mix-up (sheets hold dataset
photos and stay out of Git). Look at them to check LABELS. Do not move these photos into training: they are the test.
"""
from __future__ import annotations

import argparse
import json

import cv2
import numpy as np
import pandas as pd

from ml.data_preprocessing.dataset import FOREIGN
from ml.data_preprocessing.transforms import load_rgb
from ml.evaluation.evaluate import outcomes
from ml.paths import EXPERIMENTS, PROCESSED, REPORTS, ROOT
from ml.uncertainty import calibration as cal

OUT = REPORTS / "evaluation/hard_examples"


def table(df: pd.DataFrame) -> str:
    rows = [list(df.columns), ["---"] * df.shape[1], *df.astype(str).values.tolist()]
    return "\n".join("| " + " | ".join(r) + " |" for r in rows)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--arch", required=True)
    ap.add_argument("--run")
    a = ap.parse_args()
    run = a.run or (EXPERIMENTS / a.arch / "LATEST").read_text(encoding="utf-8").strip()
    d = EXPERIMENTS / a.arch / "runs" / run
    ev = json.loads((d / "eval.json").read_text(encoding="utf-8"))
    names, t = np.array(ev["classes"]), ev["temperature"]
    label = pd.read_csv(PROCESSED / "splits.csv").set_index("path").label
    parts = []
    for f in sorted(d.glob("preds_*.npz")):
        split = f.stem.removeprefix("preds_")
        if split not in ("test", "external") and not split.startswith("ood_"):
            continue
        p = dict(np.load(f))
        probs, o = cal.probabilities(p["logits"], t, ev["operating_point"].get("multi", False)), outcomes(p, t, ev["operating_point"])
        top = np.sort(probs, 1)[:, ::-1]
        parts.append(pd.DataFrame({
            "split": split, "source": p["source"], "path": p["path"], "true": label.loc[p["path"]].to_numpy(), "predicted": names[probs.argmax(1)],
            "confidence": probs.max(1).round(3), "margin": (top[:, 0] - top[:, 1]).round(3), "sugarcane": p["sugarcane"].round(3),
            "answer": np.select([o == -2, o == -1], ["refused", "uncertain"], "confident"), "known": p["labels"] >= 0, "foreign": p["labels"] == FOREIGN}))
    df = pd.concat(parts, ignore_index=True)
    kind = np.select(
        [df.known & (df.answer == "refused"), df.known & (df.true != df.predicted), df.foreign & (df.answer != "refused"),
         ~df.known & ~df.foreign & (df.answer == "confident")],
        ["sugarcane refused", "wrong condition", "other plant or object accepted", "uncovered condition, confident answer"], "")
    bad = df.assign(kind=kind)[kind != ""].drop(columns=["known", "foreign"])
    OUT.mkdir(parents=True, exist_ok=True)
    bad.sort_values(["kind", "confidence"], ascending=[True, False]).to_csv(OUT / "mistakes.csv", index=False)

    wrong = bad[bad.kind == "wrong condition"]
    size = df[df.known].groupby(["split", "true"]).size()
    pairs = wrong.groupby(["split", "true", "predicted"]).agg(photos=("path", "size"), confident=("answer", lambda s: int((s == "confident").sum())),
                                                              confidence=("confidence", "median")).reset_index().sort_values("photos", ascending=False)
    pairs["share of class"] = [f"{n / size[s, c]:.0%} of {size[s, c]}" for s, c, n in zip(pairs.split, pairs.true, pairs.photos)]
    for r in pairs.head(6).itertuples():
        s = wrong[(wrong.split == r.split) & (wrong.true == r.true) & (wrong.predicted == r.predicted)].nlargest(12, "confidence")
        tiles = [cv2.resize(load_rgb(str(ROOT / p)), (220, 220), interpolation=cv2.INTER_AREA) for p in s.path]
        tiles += [np.zeros_like(tiles[0])] * (-len(tiles) % 6)
        sheet = np.vstack([np.hstack(tiles[i:i + 6]) for i in range(0, len(tiles), 6)])
        cv2.imwrite(str(OUT / f"{r.split}__{r.true}__called__{r.predicted}.jpg"), sheet[..., ::-1])
    kinds = bad.groupby(["kind", "split", "answer"]).size().rename("photos").reset_index()
    (OUT / "summary.md").write_text(f"# Hard examples of {a.arch} {run}\n\n## Mix-ups between conditions\n{table(pairs.head(20))}\n\n## All mistakes\n{table(kinds)}\n", encoding="utf-8")
    print(table(pairs.head(12)), "\n\n", table(kinds))


if __name__ == "__main__":
    main()
