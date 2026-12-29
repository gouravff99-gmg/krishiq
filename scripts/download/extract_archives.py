"""Safely extract downloaded archives into dataset/raw/<source>/extracted/.

* Refuses absolute paths, '..' components and symlinks (zip-slip protection).
* Idempotent: an archive is skipped when its marker file exists.
* ZIP via the stdlib; HF parquet via pyarrow; RAR via the system `bsdtar` (libarchive, ships with macOS / most Linux).
Originals in archives/ are never modified.
"""
from __future__ import annotations

import json
import os
import random
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path, PurePosixPath

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from download_datasets import MANIFEST, RAW  # noqa: E402

IMG = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}


def safe_member(name: str) -> bool:
    p = PurePosixPath(name.replace("\\", "/"))
    return not p.is_absolute() and ".." not in p.parts and not name.startswith("/")


def extract_zip(archive: Path, out: Path, sample: int | None) -> None:
    with zipfile.ZipFile(archive) as z:
        for info in z.infolist():
            if not safe_member(info.filename):
                raise ValueError(f"unsafe path in {archive.name}: {info.filename}")
            if (info.external_attr >> 16) & 0o170000 == 0o120000:
                raise ValueError(f"symlink in {archive.name}: {info.filename}")
        z.extractall(out)


def bsdtar() -> str | None:
    """libarchive's tar reads RAR; Windows 10+ ships it as System32\\tar.exe (Git Bash's `tar` is GNU tar)."""
    win = Path(os.environ.get("SystemRoot", "C:/Windows")) / "System32" / "tar.exe"
    return shutil.which("bsdtar") or (str(win) if win.exists() else None)


def extract_with_bsdtar(archive: Path, out: Path, sample: int | None) -> None:
    listing = subprocess.run([bsdtar(), "-tf", str(archive)], check=True, capture_output=True, text=True).stdout
    for name in listing.splitlines():
        if not safe_member(name):
            raise ValueError(f"unsafe path in {archive.name}: {name}")
    out.mkdir(parents=True, exist_ok=True)
    # -P is NOT passed, so bsdtar additionally strips absolute paths / '..'
    subprocess.run([bsdtar(), "-xf", str(archive), "-C", str(out)], check=True)


def extract_parquet(archive: Path, out: Path, sample: int | None) -> None:
    """HF `datasets` parquet: columns image{bytes,path} + label(int). Class names come from the
    'huggingface' schema metadata the file carries, so labels are never guessed. `sample` keeps a seeded random subset."""
    import pyarrow.parquet as pq

    pf = pq.ParquetFile(archive)
    meta = json.loads(pf.schema_arrow.metadata[b"huggingface"])
    names = meta["info"]["features"]["label"]["names"]
    out.mkdir(parents=True, exist_ok=True)
    total = pf.metadata.num_rows
    keep = set(random.Random(42).sample(range(total), min(sample or total, total)))
    row = -1
    for batch in pf.iter_batches(batch_size=16, columns=["image", "label"]):
        for img, label in zip(batch.column("image"), batch.column("label").to_pylist()):
            row += 1
            if row not in keep:
                continue
            img = img.as_py()
            name = Path(img["path"]).name if img.get("path") else f"{archive.stem}_{row:05d}.jpg"  # some mirrors drop names
            if not name or not safe_member(name):
                raise ValueError(f"unsafe image name in {archive.name}")
            d = out / names[label]
            d.mkdir(exist_ok=True)
            dest = d / name
            if dest.exists():  # same filename twice in one class: keep both, never overwrite
                dest = d / f"{dest.stem}__dup{len(list(d.glob(dest.stem + '*')))}{dest.suffix}"
            dest.write_bytes(img["bytes"])


EXTRACTORS = {".zip": extract_zip, ".rar": extract_with_bsdtar, ".parquet": extract_parquet}


def main() -> int:
    if not bsdtar():
        print("warning: bsdtar not found; RAR archives will be skipped")
    samples = {d["folder"]: d.get("sample") for d in yaml.safe_load(MANIFEST.read_text(encoding="utf-8"))["datasets"]}
    summary = {}
    for src in sorted(p for p in RAW.iterdir() if (p / "archives").is_dir()):
        out_root = src / "extracted"
        archives = [a for a in sorted((src / "archives").iterdir()) if a.suffix.lower() in EXTRACTORS]
        for archive in archives:
            out = out_root / archive.stem
            marker = out / ".extracted"
            if not marker.exists():
                print(f"extracting {src.name}/{archive.name}")
                shutil.rmtree(out, ignore_errors=True)  # partial previous run
                n = samples.get(src.name)
                EXTRACTORS[archive.suffix.lower()](archive, out, n and n // len(archives))
                marker.touch()
        n = sum(1 for p in out_root.rglob("*") if p.suffix.lower() in IMG and "__MACOSX" not in p.parts)
        summary[src.name] = n
        print(f"{src.name}: {n} image files")
    (RAW.parent / "metadata" / "raw_file_counts.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
