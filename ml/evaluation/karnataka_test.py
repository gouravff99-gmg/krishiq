"""Test on leaves from Pandavapura, Mandya: the first labelled photos from Karnataka.

    python -m ml.evaluation.karnataka_test --bundle models/edge/v1.2.0
    python -m ml.evaluation.karnataka_test --run convnext/<run_id>

The growers only said healthy or diseased, not which disease. So this measures two things a farmer needs first:
healthy leaves must not be called sick, and sick leaves must not be called healthy. It cannot say whether the named disease is right.
Whole shooting sessions are held back (ml/data_preprocessing/pandavapura.py). Intervals resample sessions, not photos.

Added on 31 December 2026, before the first score, to the rule in replace.py: a new model must not be worse here by more than
0.05 in either number.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import cv2
import numpy as np
import pandas as pd

from ml.data_preprocessing.pandavapura import HOME
from ml.data_preprocessing.transforms import load_rgb
from ml.evaluation.blind_test import interval, run_bundle, run_model
from ml.paths import REPORTS, ROOT
from ml.uncertainty import calibration as cal

OUT, REPORT = ROOT / "dataset/blind_test/pandavapura", REPORTS / "evaluation/karnataka_test.json"


def photos() -> pd.DataFrame:
    d = pd.read_csv(HOME / "sessions.csv")
    d = d[d.test].reset_index(drop=True)
    for r in d.itertuples():
        to = OUT / r.label / r.file
        if not to.exists():
            to.parent.mkdir(parents=True, exist_ok=True)
            img = load_rgb(str(HOME / "extracted/test" / r.label / r.file))
            k = 512 / max(img.shape)
            cv2.imwrite(str(to), cv2.resize(img, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 95])
    d["path"] = [str((OUT / r.label / r.file).relative_to(ROOT)) for r in d.itertuples()]
    return d


def summary(d: pd.DataFrame) -> dict:
    out = {}
    for label, g in d.groupby("label"):
        right = ((g.top == "healthy") == label.startswith("HEALTHY")) & ~g.refused
        low, high = interval(right.to_numpy(), g.session.to_numpy())
        out[label] = {"photos": len(g), "sessions": int(g.session.nunique()), "right": round(float(right.mean()), 4), "right_95ci": [round(low, 4), round(high, 4)],
                      "refused": round(float(g.refused.mean()), 4), "confident": round(float(g.sure.mean()), 4),
                      "confident_wrong": round(float((g.sure & ~right).mean()), 4), "answers": g.top.value_counts().to_dict()}
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bundle", type=Path)
    ap.add_argument("--run")
    a = ap.parse_args()
    d = photos()
    probs, cane, names, op = run_bundle(ROOT / a.bundle, d.path.tolist()) if a.bundle else run_model(a.run, d.path.tolist())
    best = probs.argmax(1)
    d["top"], d["refused"] = np.array(names)[best], cane < op["sugarcane_threshold"]
    d["sure"] = ~d.refused & (probs.max(1) >= cal.limits(op, len(names))[best])
    name = f"bundle_{a.bundle.name}" if a.bundle else a.run.replace("/", "_")
    old = json.loads(REPORT.read_text(encoding="utf-8")) if REPORT.exists() else {}
    REPORT.write_text(json.dumps(old | {name: summary(d)}, indent=2), encoding="utf-8")
    print(json.dumps(summary(d), indent=1))


if __name__ == "__main__":
    main()
