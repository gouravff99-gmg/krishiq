"""Sort the leaf photos from Pandavapura, Mandya (Karnataka) into train and test folders. Run once, after the download.

    python -m ml.data_preprocessing.pandavapura

* Only camera originals are used. The set also holds altered copies (mirrored borders, shifted), which carry no camera data.
* A session is one visit to the farm, over all cameras: no break longer than GAP. A visit goes to one side as a whole, so the
  Karnataka test never shows a leaf, or its neighbour, that was trained on. The first version split by camera, but two people
  photographed the same field at the same time, and one camera's clock is twelve hours off (daylight at "4 am"). GAP is far longer than that.
* Everything else stays where it is, in `extracted_all`; the sorted folders are hard links and take no extra space.
"""
from __future__ import annotations

import os
import shutil
from datetime import datetime

import numpy as np
import pandas as pd
from PIL import Image

from ml.paths import RAW

HOME, GAP = RAW / "source_10_mandya_leaf_stalk", 36 * 3600


def camera_and_time(f) -> tuple[str, datetime] | None:
    e = Image.open(f).getexif()
    try:
        return str(e[272]), datetime.strptime(str(e.get_ifd(0x8769).get(36867) or e[306]), "%Y:%m:%d %H:%M:%S")
    except (KeyError, ValueError):
        return None


def sessions(d: pd.DataFrame, gap: int = GAP) -> pd.Series:
    d = d.sort_values("time")
    return (d.time.diff().dt.total_seconds() > gap).cumsum().add(1).reindex(d.index)


def halves(d: pd.DataFrame, seed: int = 0) -> pd.Series:
    """True = test. Whole sessions, largest first, each to the side that has fewer photos of that label so far."""
    side, rng = {}, np.random.default_rng(seed)
    for _, g in d.groupby("label"):
        n = {True: 0, False: 0}
        sizes = g.session.value_counts()
        for s in sorted(sizes.index, key=lambda s: (-sizes[s], rng.random())):
            if s not in side:
                side[s] = n[True] < n[False] if n[True] != n[False] else bool(rng.integers(2))
            n[side[s]] += sizes[s]
    return d.session.map(side)


def main() -> None:
    source = HOME / "extracted_all"
    if not source.exists():
        (HOME / "extracted").rename(source)
    rows = [(f, f.parent.name, *(camera_and_time(f) or (None, None))) for f in sorted(source.glob("* LEAF/*.jpg"))]
    d = pd.DataFrame(rows, columns=["file", "label", "camera", "time"])
    print("without camera data, not used:", d[d.camera.isna()].groupby("label").size().to_dict())
    d = d.dropna().reset_index(drop=True)
    d["session"] = sessions(d)
    d["test"] = halves(d).astype(bool)
    shutil.rmtree(HOME / "extracted", ignore_errors=True)  # only ever holds the links made below
    for r in d.itertuples():
        to = HOME / "extracted" / ("test" if r.test else "train") / r.label / r.file.name
        to.parent.mkdir(parents=True, exist_ok=True)
        os.link(r.file, to)
    d["file"] = [f.name for f in d.file]
    d.to_csv(HOME / "sessions.csv", index=False)
    print(d.groupby(["label", "test"]).agg(photos=("file", "size"), sessions=("session", "nunique"), days=("time", lambda t: t.dt.date.nunique())).to_string())
    print(d.groupby(["label", "camera"]).size().to_string())


if __name__ == "__main__":
    main()
