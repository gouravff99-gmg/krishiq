"""Fetch public non-sugarcane image sets used ONLY to measure out-of-distribution rejection.

    python -m ml.data_collection.fetch_ood_probes [--only ood_flowers102] [--n 600]

Downloads via torchvision's official dataset loaders (original hosts), then writes a fixed random
sample (seeded) as JPEGs into dataset/raw/<folder>/extracted/<key>/ so the normal audit / duplicate
/ split pipeline treats them like any other source. They are never used for training or threshold
selection, only for reporting how many of them the deployed gate rejects.
"""
from __future__ import annotations

import argparse
import random

import yaml
from torchvision import datasets

from ml.paths import RAW, ROOT

LOADERS = {
    "flowers102": lambda root: datasets.Flowers102(root, split="test", download=True),
    "dtd": lambda root: datasets.DTD(root, split="test", download=True),
}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--n", type=int, default=600)
    args = ap.parse_args()
    for d in yaml.safe_load((ROOT / "ml/configs/datasets.yaml").read_text(encoding="utf-8"))["datasets"]:
        if d["provider"] != "torchvision" or (args.only and d["key"] not in args.only):
            continue
        base = RAW / d["folder"]
        out = base / "extracted" / d["key"]
        if (out / ".extracted").exists():
            print(f"{d['key']}: already prepared")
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
