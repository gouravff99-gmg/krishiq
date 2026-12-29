"""Fetch public non-sugarcane photos: evaluation probes (role ood_probe) and detector training photos (negative_pool).

    python -m ml.data_collection.fetch_ood_probes [--only ood_flowers102] [--n 600]

Downloads via torchvision's official dataset loaders (original hosts), then writes a fixed random
sample (seeded) as JPEGs into dataset/raw/<folder>/extracted/<key>/ so the normal audit / duplicate
/ split pipeline treats them like any other source. ood_probe sets are never used for training or
threshold selection, only for reporting how many of them the deployed gate rejects.
"""
from __future__ import annotations

import argparse
import csv
import io
import random
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests
import yaml
from PIL import Image
from torchvision import datasets

from ml.paths import RAW, ROOT

LOADERS = {
    "flowers102": lambda root: datasets.Flowers102(root, split="test", download=True),
    "dtd": lambda root: datasets.DTD(root, split="test", download=True),
}


OI_IDS = "https://storage.googleapis.com/openimages/2018_04/{0}/{0}-images-with-rotation.csv"
OI_LABELS = "https://storage.googleapis.com/openimages/v5/{0}-annotations-human-imagelabels-boxable.csv"


def fetch_openimages(d: dict, out: Path) -> int:
    """Seeded sample of one Open Images split, optionally only photos verified to contain one class.
    Uses the 300K-pixel copies from the official index: ample for a 224 px model, and far faster than the originals."""
    split, cls = d["openimages_split"], d.get("openimages_class")

    def table(url: str) -> csv.DictReader:
        r = requests.get(url.format(split), timeout=300)
        r.raise_for_status()
        return csv.DictReader(io.StringIO(r.content.decode("utf-8")))

    urls = {x["ImageID"]: x["Thumbnail300KURL"] for x in table(OI_IDS) if x["Thumbnail300KURL"]}
    if cls:
        verified = {x["ImageID"] for x in table(OI_LABELS) if x["LabelName"] == cls and x["Confidence"] == "1"}
        urls = {i: u for i, u in urls.items() if i in verified}

    def one(i: str) -> bool:
        try:
            r = requests.get(urls[i], timeout=30)
            r.raise_for_status()
            img = Image.open(io.BytesIO(r.content)).convert("RGB")
        except (requests.RequestException, OSError):
            return False  # owners remove photos over time
        img.save(out / f"{d['key']}_{i}.jpg", quality=92)
        return True

    ids = random.Random(42).sample(sorted(urls), d["sample"])
    with ThreadPoolExecutor(12) as ex:
        return sum(ex.map(one, ids))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--n", type=int, default=600)
    args = ap.parse_args()
    for d in yaml.safe_load((ROOT / "ml/configs/datasets.yaml").read_text(encoding="utf-8"))["datasets"]:
        if d["provider"] not in ("torchvision", "openimages") or (args.only and d["key"] not in args.only):
            continue
        base = RAW / d["folder"]
        out = base / "extracted" / d["key"]
        if (out / ".extracted").exists():
            print(f"{d['key']}: already prepared")
            continue
        if d["provider"] == "openimages":
            out.mkdir(parents=True, exist_ok=True)
            n = fetch_openimages(d, out)
            if n < 0.8 * d["sample"]:
                raise SystemExit(f"{d['key']}: only {n} of {d['sample']} photos could be downloaded; run again")
            (out / ".extracted").touch()
            print(f"{d['key']}: wrote {n} images")
            continue
        ds = LOADERS[d["torchvision"]](str(base / "archives"))
        idx = random.Random(42).sample(range(len(ds)), min(args.n, len(ds)))
        out.mkdir(parents=True, exist_ok=True)
        for i in idx:
            img, _ = ds[i]
            img.convert("RGB").save(out / f"{d['key']}_{i:05d}.jpg", quality=95)
        (out / ".extracted").touch()
        print(f"{d['key']}: wrote {len(idx)} images")


if __name__ == "__main__":
    main()
