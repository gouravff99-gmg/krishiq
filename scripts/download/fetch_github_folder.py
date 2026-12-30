"""Download the photos of a GitHub repository one by one at a fixed commit. Safe to stop and run again.

    python scripts/download/fetch_github_folder.py OWNER/REPO COMMIT OUT_DIR

Used for the blind test (ml/evaluation/blind_test.py); GitHub's own zip download cannot be resumed.
"""
import hashlib
import json
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

IMG = (".jpg", ".jpeg", ".png", ".heic", ".webp")


def get(url: str) -> bytes:
    for attempt in range(6):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return r.read()
        except OSError:
            if attempt == 5:
                raise
            time.sleep(2**attempt)


def main() -> None:
    repo, commit, out = sys.argv[1], sys.argv[2], Path(sys.argv[3])
    tree = json.loads(get(f"https://api.github.com/repos/{repo}/git/trees/{commit}?recursive=1"))
    if tree["truncated"]:
        raise SystemExit("file list is incomplete")
    files = [f for f in tree["tree"] if f["type"] == "blob" and f["path"].lower().endswith(IMG)]

    def fetch(f: dict) -> bool:
        dst = (out / f["path"]).resolve()
        if out.resolve() not in dst.parents:
            raise ValueError(f"unsafe path: {f['path']}")
        if dst.exists() and dst.stat().st_size == f["size"]:
            return False
        data = get(f"https://raw.githubusercontent.com/{repo}/{commit}/{urllib.parse.quote(f['path'])}")
        if hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest() != f["sha"]:  # Git's own checksum
            raise ValueError(f"checksum mismatch: {f['path']}")
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(data)
        return True

    with ThreadPoolExecutor(8) as pool:
        new = sum(pool.map(fetch, files))
    print(f"{len(files)} photos in place, {new} new")


if __name__ == "__main__":
    main()
