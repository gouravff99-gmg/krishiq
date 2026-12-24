import json

import cv2
import numpy as np
import pandas as pd
import pytest

from ml.data_preprocessing.build_splits import group_split
from ml.duplicate_detection.find_duplicates import near_pairs, phash_bits, union_find
from ml.paths import METADATA
from ml.uncertainty import calibration as cal
from ml.uncertainty import ood
from ml.uncertainty.quality import assess

rng = np.random.default_rng(0)


def test_temperature_scaling_recovers_overconfidence():
    y = rng.integers(0, 5, 4000)
    true_logits = rng.normal(0, 1, (4000, 5))
    true_logits[np.arange(4000), y] += 2.0
    over = true_logits * 3.0  # an overconfident model
    t = cal.fit_temperature(over, y)
    # Amplified additive noise makes the NLL-optimal T smaller than the 3x scale factor,
    # but it must still soften the overconfident logits and improve both NLL and ECE.
    assert 1.0 < t < 3.0
    assert cal.nll(over, y, t) < cal.nll(over, y, 1.0)
    assert cal.ece(cal.softmax(over, t), y) < cal.ece(cal.softmax(over), y)


def test_threshold_for_risk_respects_target():
    conf = rng.uniform(0, 1, 2000)
    correct = rng.uniform(0, 1, 2000) < conf  # higher confidence -> more often right
    thr, cov, risk = cal.threshold_for_risk(conf, correct, 0.05)
    accepted = conf >= thr
    assert (~correct[accepted]).mean() <= 0.05 + 1e-9
    assert 0 < cov < 1 and risk <= 0.05


def test_mahalanobis_separates_far_points():
    f = np.r_[rng.normal(0, 1, (300, 16)) + 3, rng.normal(0, 1, (300, 16)) - 3]
    y = np.r_[np.zeros(300, int), np.ones(300, int)]
    stats = ood.fit(f, y, 2)
    id_s = ood.score(f, stats)
    far = rng.normal(0, 1, (100, 16)) * 0.1 + np.r_[3, -3, 3, -3, 3, -3, 3, -3, 3, -3, 3, -3, 3, -3, 3, -3]
    assert ood.auroc(id_s, ood.score(far, stats)) > 0.95


def test_quality_gate_rejects_blur_and_darkness_but_accepts_texture():
    sharp = (rng.uniform(0, 1, (400, 400, 3)) * 255).astype(np.uint8)
    assert assess(sharp).ok
    assert not assess(cv2.GaussianBlur(sharp, (51, 51), 20)).ok
    assert not assess((sharp * 0.05).astype(np.uint8)).ok
    assert not assess(sharp[:100, :100]).ok


def test_group_split_never_splits_a_duplicate_group():
    n = 1400
    df = pd.DataFrame({"label": rng.choice(list("abcd"), n), "dup_group": rng.integers(0, 500, n)})
    df["label"] = df.groupby("dup_group").label.transform("first")  # groups are label-consistent
    s = group_split(df)
    assert (df.assign(split=s).groupby("dup_group").split.nunique() == 1).all()
    frac = s.value_counts(normalize=True)
    assert 0.6 < frac["train"] < 0.8 and 0.08 < frac["test"] < 0.22 and 0.08 < frac["validation"] < 0.22


def test_near_duplicate_grouping():
    base = "f0f0f0f0f0f0f0f0"
    flipped = "f0f0f0f0f0f0f0f1"  # 1 bit away
    far = "0f0f0f0f0f0f0f0f"
    bits = phash_bits(pd.Series([base, flipped, far]))
    pairs = near_pairs(bits, 6)
    assert [(i, j) for i, j, _ in pairs] == [(0, 1)]
    roots = union_find(3, [(0, 1)])
    assert roots[0] == roots[1] != roots[2]


def test_class_mapping_is_consistent():
    m = json.loads((METADATA / "class_mapping.json").read_text())
    classes = set(m["classes"])
    seen = set()
    for r in m["mappings"]:
        key = (r["source"], r["original"])
        assert key not in seen, f"duplicate mapping {key}"
        seen.add(key)
        assert r["decision"] in {"map", "exclude", "unsupported_probe"}
        if r["decision"] == "map":
            assert r["standard"] in classes
        else:
            assert r["standard"] is None
        assert r["verification"]


@pytest.mark.parametrize("name", ["brown_rust", "mosaic"])
def test_brown_rust_and_generic_rust_are_not_merged(name):
    m = json.loads((METADATA / "class_mapping.json").read_text())
    rust = [r for r in m["mappings"] if r["original"] == "Rust"]
    assert all(r["standard"] != "brown_rust" for r in rust)
    assert name in m["classes"]
