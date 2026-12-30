"""Audit every extracted raw image. Read-only on dataset/raw.

Produces dataset/metadata/inventory.csv with one row per file:
source, original_label, path, readable, format, width, height, sha256, phash,
blur (variance of Laplacian), brightness, dark/bright clipping, and flags.

    python -m ml.data_validation.audit
    python -m ml.data_validation.audit --add neg_millet_bf   # only these sources, added to the existing inventory
"""
from __future__ import annotations

import argparse
import hashlib
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cv2
import imagehash
import numpy as np
import pandas as pd
import yaml
from PIL import Image, ImageOps

from ml.paths import METADATA, RAW, ROOT

IMG_EXT = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}
# Thresholds are for *flagging for review* only; nothing is deleted automatically.
BLUR_FLAG = 60.0  # var(Laplacian) on a 512px-long-side grayscale
DARK_FLAG, BRIGHT_FLAG = 40.0, 220.0
MIN_SIDE = 128


def _label_for(path: Path, extracted_root: Path) -> str:
    """The class label is the innermost folder name (datasets are folder-labelled)."""
    return path.parent.name if path.parent != extracted_root else ""


def inspect(args: tuple[str, str, str]) -> dict:
    source, path_s, root_s = args
    path, root = Path(path_s), Path(root_s)
    row: dict = {
        "source": source,
        "original_label": _label_for(path, root),
        "path": str(path.relative_to(ROOT)),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
    }
    try:
        with Image.open(path) as im:
            im.verify()
        with Image.open(path) as im:
            row["format"] = im.format
            im = ImageOps.exif_transpose(im).convert("RGB")
            row["width"], row["height"] = im.size
            row["phash"] = str(imagehash.phash(im))
            im.thumbnail((512, 512))
            arr = np.asarray(im)
        gray = cv2.cvtColor(arr, cv2.COLOR_RGB2GRAY)
        row["blur"] = float(cv2.Laplacian(gray, cv2.CV_64F).var())
        row["brightness"] = float(gray.mean())
        row["clip_dark"] = float((gray < 8).mean())
        row["clip_bright"] = float((gray > 247).mean())
        row["readable"] = True
    except Exception as e:  # corrupted / truncated / unsupported
        row["readable"] = False
        row["error"] = f"{type(e).__name__}: {e}"[:200]
    return row


def flags(r: pd.Series) -> str:
    if not r.readable:
        return "corrupted"
    out = []
    if min(r.width, r.height) < MIN_SIDE:
        out.append("too_small")
    if r.blur < BLUR_FLAG:
        out.append("blurry")
    if r.brightness < DARK_FLAG:
        out.append("dark")
    if r.brightness > BRIGHT_FLAG:
        out.append("overexposed")
    if not r.original_label:
        out.append("missing_label")
    return ";".join(out)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--add", nargs="+", metavar="KEY")
    add = ap.parse_args().add
    manifest = {d["folder"]: d for d in yaml.safe_load((ROOT / "ml/configs/datasets.yaml").read_text(encoding="utf-8"))["datasets"]}
    jobs = []
    for src in sorted(RAW.iterdir()):
        ext = src / "extracted"
        if manifest.get(src.name, {"role": "skip"})["role"] == "skip" or not ext.is_dir():
            continue
        if add and manifest[src.name]["key"] not in add:
            continue
        for p in sorted(ext.rglob("*")):
            if p.is_file() and p.suffix.lower() in IMG_EXT and "__MACOSX" not in p.parts and not p.name.startswith("._"):
                jobs.append((manifest[src.name]["key"], str(p), str(ext)))
    print(f"auditing {len(jobs)} files")
    with ProcessPoolExecutor(2 if add else 6) as pool:  # one worker per core exhausts a 16 GB laptop
        rows = list(pool.map(inspect, jobs, chunksize=32))
    df = pd.DataFrame(rows)
    df["flags"] = df.apply(flags, axis=1)
    if add:
        old = pd.read_csv(METADATA / "inventory.csv")
        df = pd.concat([old[~old.source.isin(add)], df], ignore_index=True)
    METADATA.mkdir(parents=True, exist_ok=True)
    df.to_csv(METADATA / "inventory.csv", index=False)
    print(df.groupby(["source", "original_label"]).size().to_string())
    print("flag counts:", df["flags"].str.split(";").explode().value_counts().to_dict())


if __name__ == "__main__":
    main()
