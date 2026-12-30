"""Farms no model has seen: healthy leaves from Pakistan (PyriCane) and unlabelled leaves from Mandya, Karnataka.

    python -m ml.evaluation.new_farms --arch convnext --runs <run_id> [<run_id> ...]

Fetch the photos with scripts/download/sample_remote_zip.py. Never train on them or tune limits with them.
The Mandya photos have no labels, so only the share that is refused or answered can be reported, not accuracy.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageOps

from ml.data_preprocessing.transforms import eval_transform
from ml.evaluation.evaluate import load_run, outcomes
from ml.evaluation.robustness import run_model, wilson
from ml.paths import REPORTS, ROOT
from ml.training.models import device
from ml.uncertainty import calibration as cal

FARMS = {"pakistan_healthy": ("dataset/raw/source_9_pyricane/Healthy", "healthy"),
         "mandya_unlabelled": ("dataset/raw/source_8_mandya_vcfarm/sample", None)}


def small(f: Path) -> np.ndarray:
    with Image.open(f) as im:
        im.draft("RGB", (1100, 1100))  # decode at reduced size: these files have up to 50 megapixels
        rgb = np.asarray(ImageOps.exif_transpose(im).convert("RGB"))
    k = 512 / max(rgb.shape[:2])
    return cv2.resize(rgb, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--arch", required=True)
    ap.add_argument("--runs", nargs="+", required=True)
    a = ap.parse_args()
    dev, res = device(), {}
    photos = {k: [small(f) for f in sorted((ROOT / d).glob("*.jpg"))] for k, (d, _) in FARMS.items()}
    for run in a.runs:
        model, meta, run_dir, _ = load_run(a.arch, run)
        ev = json.loads((run_dir / "eval.json").read_text(encoding="utf-8"))
        model.to(dev)
        for farm, (_, label) in FARMS.items():
            x = np.stack([eval_transform(meta["img_size"])(image=i)["image"].numpy() for i in photos[farm]])
            logits, cane = run_model(model, x, dev)
            top = np.array(meta["classes"])[cal.softmax(logits, ev["temperature"]).argmax(1)]
            o = outcomes({"logits": logits, "sugarcane": cane}, ev["temperature"], ev["operating_point"])
            r = {"n": len(x), "refused": int((o == -2).sum()), "confident": int((o >= 0).sum()), "leading_class": dict(Counter(top.tolist()).most_common())}
            if label:
                hit = top == label
                r |= {"right": int(hit.sum()), "accuracy": float(hit.mean()), "accuracy_95ci": wilson(int(hit.sum()), len(hit)), "confident_wrong": int(((o >= 0) & ~hit).sum())}
            res.setdefault(farm, {})[run] = r
            print(farm, run, json.dumps(r))
    (REPORTS / "evaluation/new_farms.json").write_text(json.dumps(res, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
