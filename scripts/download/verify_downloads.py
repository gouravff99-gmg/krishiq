"""Re-verify every downloaded archive against the sha256 recorded in its SOURCE.json.

    python scripts/download/verify_downloads.py
Exit code 1 if any archive is missing or corrupted.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from download_datasets import RAW, sha256  # noqa: E402


def main() -> int:
    bad = 0
    for src in sorted(RAW.glob("*/SOURCE.json")):
        meta = json.loads(src.read_text(encoding="utf-8"))
        for f in meta["files"]:
            p = src.parent / "archives" / f["filename"]
            if not p.exists() and f.get("status") == "MANUAL_DOWNLOAD_REQUIRED":
                print(f"PENDING {meta['key']:<18} {f['filename']} (manual browser download required)")
                continue
            ok = p.exists() and p.stat().st_size == f["size"] and sha256(p) == f["sha256"]
            bad += not ok
            print(f"{'OK ' if ok else 'BAD '} {meta['key']:<18} {f['filename']}")
    print(f"{bad} problem(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
