"""Download the verified public datasets listed in ml/configs/datasets.yaml.

Resumable (HTTP Range), idempotent (skips files whose sha256 already matches) and
integrity-checked against the sha256 that the hosting repository publishes for every file.

Mendeley Data serves files behind a Cloudflare browser challenge. We do not bypass it:
for those datasets the script prints exactly which files to download in a browser and where
to put them, then verifies whatever is placed there.

    python scripts/download/download_datasets.py            # all non-skipped datasets
    python scripts/download/download_datasets.py --only thite_v2023
"""
from __future__ import annotations

import argparse
import hashlib
import json
import logging
import sys
import time
from pathlib import Path

import requests
import yaml

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "ml" / "configs" / "datasets.yaml"
RAW = ROOT / "dataset" / "raw"
MENDELEY_API = "https://data.mendeley.com/public-api/datasets/{id}/files?folder_id=root&version={v}"
HF_TREE = "https://huggingface.co/api/datasets/{repo}/tree/main/{path}"
HF_FILE = "https://huggingface.co/datasets/{repo}/resolve/main/{path}"
CHUNK = 1 << 20

log = logging.getLogger("download")


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(CHUNK), b""):
            h.update(block)
    return h.hexdigest()


def list_files(ds: dict) -> list[dict]:
    if ds["provider"] == "url":
        return ds["files"]
    if ds["provider"] == "huggingface":
        r = requests.get(HF_TREE.format(repo=ds["hf_repo"], path=ds["hf_path"]), timeout=60)
        r.raise_for_status()
        return [
            {
                "filename": Path(f["path"]).name,
                "size": f["lfs"]["size"],
                "sha256": f["lfs"]["oid"],
                "url": HF_FILE.format(repo=ds["hf_repo"], path=f["path"]),
            }
            for f in r.json()
            if f["type"] == "file" and "lfs" in f and Path(f["path"]).name in ds.get("hf_files", [Path(f["path"]).name])
        ]
    r = requests.get(MENDELEY_API.format(id=ds["mendeley_id"], v=ds["version"]), timeout=60)
    r.raise_for_status()
    return [
        {
            "filename": f["filename"],
            "size": f["content_details"]["size"],
            "sha256": f["content_details"]["sha256_hash"],
            "url": f["content_details"]["download_url"],
        }
        for f in r.json()
    ]


def fetch(url: str, dest: Path, size: int, retries: int = 5) -> None:
    part = dest.with_suffix(dest.suffix + ".part")
    for attempt in range(1, retries + 1):
        have = part.stat().st_size if part.exists() else 0
        if have >= size:
            break
        headers = {"Range": f"bytes={have}-"} if have else {}
        try:
            with requests.get(url, headers=headers, stream=True, timeout=120) as r:
                if r.status_code == 200 and have:  # server ignored Range: restart cleanly
                    have = 0
                    part.unlink(missing_ok=True)
                if r.status_code in (401, 403):
                    raise PermissionError(f"{r.status_code} from host; not retrying (no bypass)")
                r.raise_for_status()
                with part.open("ab") as f:
                    done = have
                    last = time.time()
                    for block in r.iter_content(CHUNK):
                        f.write(block)
                        done += len(block)
                        if time.time() - last > 15:
                            log.info("  %s %.0f%%", dest.name, 100 * done / size)
                            last = time.time()
        except requests.RequestException as e:
            log.warning("  attempt %d/%d failed for %s: %s", attempt, retries, dest.name, e)
            time.sleep(min(30, 2**attempt))
    if not part.exists() or part.stat().st_size != size:
        raise IOError(f"incomplete download for {dest.name} after {retries} attempts (resume by re-running)")
    part.rename(dest)


def download(ds: dict) -> dict:
    target = RAW / ds["folder"] / "archives"
    target.mkdir(parents=True, exist_ok=True)
    files = list_files(ds)
    result = {"key": ds["key"], "files": []}
    for f in files:
        dest = target / f["filename"]
        status = "cached"
        valid = dest.exists() and dest.stat().st_size == f["size"] and sha256(dest) == f["sha256"]
        if not valid and ds["provider"] == "mendeley":
            status = "MANUAL_DOWNLOAD_REQUIRED" if not dest.exists() else "CHECKSUM_MISMATCH"
            log.warning("%s: %s -> open %s in a browser, download '%s' and save it as %s",
                        ds["key"], status, ds["page"], f["filename"], dest.relative_to(ROOT))
        elif not valid:
            log.info("downloading %s / %s (%.1f MB)", ds["key"], f["filename"], f["size"] / 1e6)
            dest.unlink(missing_ok=True)
            fetch(f["url"], dest, f["size"])
            status = "downloaded" if sha256(dest) == f["sha256"] else "CHECKSUM_MISMATCH"
        log.info("%s / %s: %s", ds["key"], f["filename"], status)
        result["files"].append({**{k: f[k] for k in ("filename", "size", "sha256")}, "status": status})
    # provenance travels with the data
    (RAW / ds["folder"] / "SOURCE.json").write_text(
        json.dumps({k: v for k, v in ds.items()} | {"files": result["files"]}, indent=2), encoding="utf-8"
    )
    return result


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", help="dataset keys to download")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    manifest = yaml.safe_load(MANIFEST.read_text(encoding="utf-8"))["datasets"]
    failed = False
    for ds in manifest:
        if ds["role"] == "skip" or ds["provider"] not in ("huggingface", "mendeley", "url") or (args.only and ds["key"] not in args.only):
            continue
        try:
            res = download(ds)
            failed |= any(f["status"] in ("CHECKSUM_MISMATCH", "MANUAL_DOWNLOAD_REQUIRED") for f in res["files"])
        except Exception as e:  # keep going with the other sources, but report failure
            log.error("FAILED %s: %s", ds["key"], e)
            failed = True
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
