"""May a newly trained model replace the shipped one? Compares both on the same blind photos.

    python -m ml.evaluation.blind_test score --run convnext/<run_id>
    python -m ml.evaluation.replace convnext_<run_id> [more candidates]

Rule, written on 31 December 2026 before any new model was scored on these photos. A candidate may replace the shipped model when
1. the mean of the sources' balanced accuracies is higher, and the 95 % interval of the difference (scenes resampled, both models on
   the same photos) lies above zero;
2. no condition with at least MIN_PHOTOS photos in a source is found more than MAX_LOSS less often there;
3. its confident answers are right at most MAX_RISK less often, averaged over the sources.
4. on the leaves from Mandya, Karnataka (karnataka_test.py), healthy and diseased leaves are each judged right at most MAX_LOSS
   less often. Added on 31 December 2026 at the owner's request to put Karnataka first, before any model was scored on them.
Of several that pass, the highest mean wins. A model trained with `--with-unlicensed` is never released without the authors' permission.
Choosing with these photos uses them up: the chosen model's score here is slightly too good, and a final claim needs new photos.
"""
from __future__ import annotations

import json
import sys

import numpy as np
import pandas as pd

from ml.evaluation import karnataka_test
from ml.evaluation.blind_test import OUT
from ml.paths import REPORTS

SHIPPED, MIN_PHOTOS, MAX_LOSS, MAX_RISK = "bundle_v1.2.0", 30, 0.05, 0.02


def load(name: str) -> pd.DataFrame:
    d = pd.read_csv(OUT / f"answers_{name}.csv")
    d = d[d.counts & ~d.label.isin(["unsupported", "not_sugarcane"])]
    return d[(d.source != "spbdd") | d.file.str.contains(r"[\\/]test[\\/]")].reset_index(drop=True)


def balanced(d: pd.DataFrame) -> float:
    """Every condition counts the same within a source, every source the same in the mean."""
    return d.groupby(["source", "label"]).hit.mean().groupby("source").mean().mean()


def gain(old: pd.DataFrame, new: pd.DataFrame, n: int = 1000) -> tuple[float, float, float]:
    """Difference of `balanced` with its 95 % interval, resampling whole scenes within each source and condition."""
    rng, total = np.random.default_rng(0), np.zeros(n)
    diff = pd.DataFrame({"source": old.source, "label": old.label, "scene": old.scene, "d": new.hit.astype(float) - old.hit.astype(float)})
    sources = diff.source.nunique()
    for _, s in diff.groupby("source"):
        labels = s.label.nunique()
        for _, c in s.groupby("label"):
            g = c.groupby("scene").d.agg(["sum", "size"]).to_numpy()
            pick = rng.integers(0, len(g), (n, len(g)))
            total += g[pick, 0].sum(1) / g[pick, 1].sum(1) / labels / sources
    return balanced(new) - balanced(old), *np.quantile(total, [0.025, 0.975])


def confident_right(d: pd.DataFrame) -> float:
    return d[d.answer == "confident"].groupby("source").hit.mean().mean()


def karnataka(old: dict, new: dict) -> tuple[bool, str]:
    ok = all(new[k]["right"] >= old[k]["right"] - MAX_LOSS for k in old)
    return ok, "Karnataka: " + ", ".join(f"{k.lower()} judged right {old[k]['right']:.1%} -> {new[k]['right']:.1%}" for k in old)


def judge(old: pd.DataFrame, new: pd.DataFrame) -> tuple[bool, list[str], pd.DataFrame]:
    assert (old.path == new.path).all(), "the two models were scored on different photos"
    t = old.groupby(["source", "label"]).hit.agg(photos="size", shipped="mean").join(new.groupby(["source", "label"]).hit.mean().rename("candidate"))
    d, lo, hi = gain(old, new)
    lost = t[(t.photos >= MIN_PHOTOS) & (t.candidate < t.shipped - MAX_LOSS)]
    a, b = confident_right(old), confident_right(new)
    checks = [(lo > 0, f"mean balanced accuracy {balanced(old):.1%} -> {balanced(new):.1%}, difference {d:+.1%} ({lo:+.1%} to {hi:+.1%})"),
              (lost.empty, "no condition lost" if lost.empty else "lost: " + ", ".join(f"{s} {c} {r.shipped:.0%} -> {r.candidate:.0%}" for (s, c), r in lost.iterrows())),
              (b >= a - MAX_RISK, f"confident answers right {a:.1%} -> {b:.1%}")]
    return all(ok for ok, _ in checks), [f"{'PASS' if ok else 'FAIL'}: {text}" for ok, text in checks], t


if __name__ == "__main__":
    old, parts = load(SHIPPED), ["# May a new model replace the shipped one?\n\nRule: `ml/evaluation/replace.py`. Same blind photos for both.\n"]
    for name in sys.argv[1:]:
        ok, lines, table = judge(old, load(name))
        local = json.loads(karnataka_test.REPORT.read_text(encoding="utf-8"))
        passed, text = karnataka(local[SHIPPED], local[name])
        ok, lines = ok and passed, [*lines, f"{'PASS' if passed else 'FAIL'}: {text}"]
        parts.append(f"## {name}: {'may replace it' if ok else 'stays out'}\n\n" + "\n".join(f"* {x}" for x in lines) + f"\n\n{table.round(3).to_markdown()}\n")
    (REPORTS / "evaluation/replace.md").write_text("\n".join(parts), encoding="utf-8", newline="\n")
    print("\n".join(parts))
