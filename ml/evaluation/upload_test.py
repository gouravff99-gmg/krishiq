"""Does the same photo get the same answer whatever its size, format and rotation tag?

    python -m ml.evaluation.upload_test --bundle models/edge/v1.2.0

Every upload goes through the same steps as in the app: decode, turn upright, quality check, resize the whole photo to the model's
square input, sugarcane check, answer. Writes reports/evaluation/upload_test.md.
"""
from __future__ import annotations

import argparse
import io
import json
from pathlib import Path

import numpy as np
import onnxruntime as ort
import pandas as pd
from PIL import Image

from ml.data_preprocessing.transforms import eval_transform
from ml.inference.predictor import decode
from ml.paths import PROCESSED, REPORTS, ROOT
from ml.uncertainty.quality import assess


def save(im: Image.Image, fmt: str = "JPEG", **kw) -> bytes:
    b = io.BytesIO()
    im.save(b, fmt, **kw)
    return b.getvalue()


def tagged(im: Image.Image) -> bytes:
    """Stored lying on its side with a rotation tag, as phones do."""
    ex = Image.Exif()
    ex[0x0112] = 6
    return save(im.transpose(Image.Transpose.ROTATE_90), quality=95, exif=ex)


def long_side(im: Image.Image, n: int) -> Image.Image:
    k = n / max(im.size)
    return im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.Resampling.LANCZOS)


VARIANTS = {
    "4000 px": lambda im: save(long_side(im, 4000), quality=92), "1600 px": lambda im: save(long_side(im, 1600), quality=92),
    "640 px": lambda im: save(long_side(im, 640), quality=92), "400 px": lambda im: save(long_side(im, 400), quality=92),
    "PNG": lambda im: save(long_side(im, 1024), "PNG"), "WebP": lambda im: save(long_side(im, 1024), "WEBP", quality=90),
    "rotation tag": tagged, "strong compression": lambda im: save(im, quality=35),
    "grey-scale file": lambda im: save(im.convert("L")), "transparent PNG": lambda im: save(long_side(im, 800).convert("RGBA"), "PNG"),
}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--bundle", type=Path, required=True)
    ap.add_argument("--n", type=int, default=36)
    a = ap.parse_args()
    j = lambda n: json.loads((ROOT / a.bundle / n).read_text(encoding="utf-8"))  # noqa: E731
    size, op, names = j("preprocessing.json")["input_size"], j("bundle.json")["operating_point"], j("labels.json")["labels"]
    s, tf = ort.InferenceSession(str(ROOT / a.bundle / "model.onnx"), providers=["CPUExecutionProvider"]), eval_transform(size)

    def answer(data: bytes) -> tuple[str, str, float]:
        rgb = decode(data)
        if not assess(rgb).ok:
            return "not usable", "", 0.0
        x = tf(image=rgb)["image"].numpy()[None]
        assert x.shape == (1, 3, size, size)
        p, cane = s.run(["probs", "sugarcane"], {"input": x})
        state = "not sugarcane" if cane[0] < op["sugarcane_threshold"] else "reliable" if p.max() >= op["confidence_threshold"] else "uncertain"
        return state, names[int(p.argmax())], float(p.max())

    d = pd.read_csv(PROCESSED / "splits.csv")
    d = d[(d.split == "test") & d.label.isin(names)].groupby("label").sample(max(1, a.n // len(names)), random_state=4)
    rows = []
    for r in d.itertuples():
        raw = (ROOT / r.raw_path).read_bytes()
        with Image.open(io.BytesIO(raw)) as im:
            base, im = answer(raw), im.convert("RGB")
            for name, make in VARIANTS.items():
                got = answer(make(im))
                rows.append({"variant": name, "same condition": got[1] == base[1], "same state": got[0] == base[0], "confidence change": abs(got[2] - base[2])})
    t = pd.DataFrame(rows).groupby("variant", sort=False).agg({"same condition": "mean", "same state": "mean", "confidence change": "median"})
    text = (f"# Uploads of any size and format\n\nBundle `{a.bundle.as_posix()}`, {len(d)} held-out photos, each saved in {len(VARIANTS)} ways and compared with the original file.\n"
            f"Every one was brought to {size}×{size} pixels.\n\n{t.round(3).to_markdown()}\n")
    (REPORTS / "evaluation/upload_test.md").write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
