"""Do the licences allow this model to be released?   python -m ml.evaluation.release_gate <run_id | v7/b | v7/c>

Every source of its training photos must be `cleared` in dataset/metadata/provenance_register.csv. A source that is missing there counts as not cleared.
The other release conditions: documentation/V2_TESTING_AND_RELEASE.md.
"""
from __future__ import annotations

import json
import sys

import pandas as pd

from ml.paths import EXPERIMENTS, METADATA, PROCESSED

SHIPPED = "20261229-185831"


def blocked(train: pd.DataFrame, register: pd.DataFrame) -> pd.DataFrame:
    """Training photos per source that is not cleared, with the reason."""
    n = train.source.value_counts().rename("training_photos").to_frame()
    n["share"] = n.training_photos / len(train)
    n = n.join(register.set_index("key")[["status", "open_question"]])
    n["status"] = n.status.fillna("not in the register")
    return n[n.status != "cleared"]


def main(what: str) -> int:
    if "/" not in what:
        config = EXPERIMENTS / "convnext/runs" / what / "config.json"
        what = "v7/a" if what.startswith(SHIPPED) else json.loads(config.read_text(encoding="utf-8"))["data"]
    d = pd.read_csv(PROCESSED / what / "splits.csv", usecols=["split", "source"])
    b = blocked(d[d.split == "train"], pd.read_csv(METADATA / "provenance_register.csv"))
    print(f"{what}: {'licences NOT settled' if len(b) else 'licences settled'}")
    for r in b.itertuples():
        print(f"  {r.Index}: {r.training_photos} photos ({r.share:.0%}), {r.status}. {r.open_question if isinstance(r.open_question, str) else ''}")
    return int(len(b) > 0)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
