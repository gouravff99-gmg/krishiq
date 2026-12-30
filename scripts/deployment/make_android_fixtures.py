"""Write the reference values that the Android tests compare against, produced by the real Python code.

    python scripts/deployment/make_android_fixtures.py            # preprocessing (JVM unit tests)
    python scripts/deployment/make_android_fixtures.py --photos   # + test photos and expected answers (on-device tests)
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from ml.data_preprocessing.transforms import eval_transform  # noqa: E402
from ml.uncertainty.quality import assess  # noqa: E402

SRC = ROOT / "android-app/app/src"


def preprocessing() -> None:
    rng = np.random.default_rng(7)
    cases = []
    # the last three have to grow on both sides or on one: photos may be smaller than the model input
    for w, h, size in ((61, 83, 16), (96, 64, 32), (600, 450, 224), (224, 224, 256), (240, 300, 256), (300, 230, 256)):
        # smooth colour field + noise: has both gradients and detail
        img = cv2.resize(rng.integers(0, 256, (6, 5, 3), np.uint8), (w, h), interpolation=cv2.INTER_CUBIC).astype(int)
        img = np.clip(img + rng.integers(-12, 13, img.shape), 0, 255).astype(np.uint8)
        q = assess(img)
        packed = (img[..., 0].astype(int) << 16) | (img[..., 1].astype(int) << 8) | img[..., 2]
        t = eval_transform(size)(image=img)["image"].numpy().ravel()
        step = max(1, len(t) // 1500)
        cases.append({"width": w, "height": h, "size": size, "pixels": packed.ravel().tolist(), "step": step,
                      "tensor": [round(float(v), 5) for v in t[::step]], "blur": q.metrics["blur"], "brightness": q.metrics["brightness"]})
    out = SRC / "test/resources/preprocessing.json"
    out.write_text(json.dumps(cases, separators=(",", ":")), encoding="utf-8")
    print(f"wrote {out.relative_to(ROOT)}")


def photos() -> None:
    import pandas as pd

    from ml.inference.predictor import Predictor
    from ml.paths import MODELS, PROCESSED

    p = Predictor(MODELS / "best_model")
    s = pd.read_csv(PROCESSED / "splits.csv")
    test = s[s.split == "test"].groupby("label").sample(2, random_state=1)
    probes = s[s.split.str.startswith("ood_")].groupby("split").sample(4, random_state=1)
    out = SRC / "androidTest/assets/photos"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    expected = []
    for r in pd.concat([test, probes]).itertuples():
        # the original camera file, not the 512 px training copy: this is what a phone really gets
        name, src = Path(r.path).name, ROOT / r.raw_path
        shutil.copy(src, out / name)
        a = p.predict(src.read_bytes(), explain=False)
        expected.append({"file": name, "label": r.label, "status": a.status.upper(), "sugarcane": a.sugarcane_probability,
                         "matches": [[t["class"], t["probability"]] for t in a.top_k]})
    (out / "expected.json").write_text(json.dumps(expected, indent=1), encoding="utf-8")
    print(f"wrote {len(expected)} photos to {out.relative_to(ROOT)}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--photos", action="store_true")
    a = ap.parse_args()
    preprocessing()
    if a.photos:
        photos()
