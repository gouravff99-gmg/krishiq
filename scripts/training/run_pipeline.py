"""Run the data + training + evaluation pipeline end to end (never started by run.py).

    python scripts/training/run_pipeline.py --stage data        # extract, audit, dedupe, split, report
    python scripts/training/run_pipeline.py --stage train       # train + evaluate all 3 archs, compare, export bundle
    python scripts/training/run_pipeline.py --stage onnx        # ONNX export + validation
    python scripts/training/run_pipeline.py --stage all
    python scripts/training/run_pipeline.py --stage train --archs convnext --pilot   # quick capped run
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PY = sys.executable


def step(*args: str) -> None:
    print("\n$", " ".join(args), flush=True)
    subprocess.run([PY, *args], cwd=ROOT, check=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=["data", "train", "onnx", "all"], default="all")
    ap.add_argument("--archs", nargs="*", default=["mobilenetv3", "efficientnet_b0", "convnext"])
    ap.add_argument("--pilot", action="store_true", help="2 epochs x 30 batches per arch; NOT a final result")
    a = ap.parse_args()
    if a.stage in ("data", "all"):
        step("scripts/download/verify_downloads.py")
        step("scripts/download/extract_archives.py")
        step("-m", "ml.data_validation.audit")
        step("-m", "ml.duplicate_detection.find_duplicates")
        step("-m", "ml.data_preprocessing.build_splits")
        step("-m", "ml.data_validation.report")
    if a.stage in ("train", "all"):
        extra = ["--epochs", "2", "--max-batches", "30"] if a.pilot else []
        for arch in a.archs:
            step("-m", "ml.training.train", "--arch", arch, *extra)
            step("-m", "ml.evaluation.evaluate", "--arch", arch)
        step("-m", "ml.benchmarking.compare")
    if a.stage in ("onnx", "all"):
        step("scripts/deployment/export_onnx.py")


if __name__ == "__main__":
    main()
