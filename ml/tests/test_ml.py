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
    m = json.loads((METADATA / "class_mapping.json").read_text(encoding="utf-8"))
    classes = set(m["classes"])
    seen = set()
    for r in m["mappings"]:
        key = (r["source"], r["original"])
        assert key not in seen, f"duplicate mapping {key}"
        seen.add(key)
        assert r["decision"] in {"map", "exclude", "unsupported_probe", "unlabelled"}
        if r["decision"] == "map":
            assert r["standard"] in classes
        else:
            assert r["standard"] is None
        assert r["verification"]


@pytest.mark.parametrize("name", ["brown_rust", "mosaic"])
def test_unspecified_rust_is_never_called_brown_rust(name):
    m = json.loads((METADATA / "class_mapping.json").read_text(encoding="utf-8"))
    rust = [r for r in m["mappings"] if r["original"] == "Rust"]
    assert all(r["standard"] != "brown_rust" for r in rust)
    assert name in m["classes"]


@pytest.mark.parametrize("arch", ["mobilenetv3", "efficientnet_b0", "convnext"])
def test_edge_graph_matches_python_inference(arch):
    """Closed-form Grad-CAM, both heads and calibration in the exported graph == the autograd/numpy versions."""
    import torch

    from ml.edge import EdgeModel
    from ml.explainability.gradcam import heatmap
    from ml.training.models import build_model, logits_and_features

    torch.manual_seed(0)
    model = build_model(arch, 4, 224, pretrained=False).eval()
    x = torch.randn(2, 3, 224, 224)
    with torch.no_grad():
        logits, domain, _ = logits_and_features(model, x)
        out_logits, probs, cane, cams = EdgeModel(model, arch, 1.7)(x)
        several = EdgeModel(model, arch, 1.7, multi=True)(x)[1]
    assert logits.shape == (2, 4) and cams.shape[1] == 4  # the sugarcane output is not a disease class
    np.testing.assert_allclose(out_logits, logits, atol=1e-5)
    np.testing.assert_allclose(probs, cal.softmax(logits.numpy(), 1.7), atol=1e-5)
    np.testing.assert_allclose(several, cal.probabilities(logits.numpy(), 1.7, multi=True), atol=1e-5)
    np.testing.assert_allclose(cane, torch.sigmoid(domain), atol=1e-5)
    ref = heatmap(model, arch, x[:1].clone().requires_grad_(True), 2)
    cam = np.maximum(cams[0, 2].numpy(), 0)
    cam = cv2.resize(cam - cam.min(), (224, 224))
    np.testing.assert_allclose(cam / cam.max(), ref / ref.max(), atol=1e-3)


def test_model_selection_prefers_edge_size_unless_large_model_clearly_wins():
    from ml.benchmarking.compare import select

    def res(big_f1):
        return {a: {"eval": {"params_millions": p, "splits": {s: {"macro_f1": f, "aurc": u} for s in ("validation_field", "calibration")}}}
                for a, p, f, u in (("small_a", 4.2, 0.900, 0.02), ("small_b", 4.0, 0.898, 0.01), ("big", 28.0, big_f1, 0.01))}

    assert select(res(0.915)) == "small_b"  # tie inside 0.005 -> lower AURC; big leads by too little
    assert select(res(0.950)) == "big"


def test_domain_threshold_never_refuses_likely_sugarcane():
    assert cal.domain_threshold(np.full(1000, 0.99), 0.005) == 0.5  # clean separation: stay at the neutral 0.5
    weak = np.linspace(0, 1, 1001)
    thr = cal.domain_threshold(weak, 0.005)
    assert thr < 0.5 and (weak < thr).mean() <= 0.005


def test_two_head_loss_keeps_the_tasks_apart():
    import torch

    from ml.data_preprocessing.dataset import FOREIGN, SICK, UNFAMILIAR, UNNAMED
    from ml.training.train import two_head_loss

    cfg, w = {"domain_weight": 1.0, "unfamiliar_weight": 0.5}, torch.ones(3)
    y = torch.tensor([0, 2, UNFAMILIAR, FOREIGN])
    good = torch.tensor([[9.0, 0, 0, 9], [0, 0, 9, 9], [0, 0, 0, 9], [0, 0, 0, -9]])
    assert two_head_loss(good, y, w, cfg) < 0.4  # uniform targets keep their entropy, ln(3) * weight share
    for row, bad in ((0, [0.0, 9, 0, 9]), (2, [9.0, 0, 0, 9]), (2, [0.0, 0, 0, -9]), (3, [0.0, 0, 0, 9])):
        worse = good.clone()
        worse[row] = torch.tensor(bad)
        assert two_head_loss(worse, y, w, cfg) > two_head_loss(good, y, w, cfg) + 0.5
    assert torch.isfinite(two_head_loss(good[2:], y[2:], w, cfg))  # a batch without any disease label
    sick, unnamed = torch.tensor([SICK]), torch.tensor([UNNAMED])
    healthy, red, blue = torch.tensor([[[9.0, 0, 0, 9]], [[0.0, 9, 0, 9]], [[0.0, 0, 9, 9]]])
    assert two_head_loss(healthy, sick, w, cfg) > 5  # a sick leaf must not be called healthy ...
    assert abs(two_head_loss(red, sick, w, cfg) - two_head_loss(blue, sick, w, cfg)) < 1e-4  # ... but any disease will do
    assert abs(two_head_loss(healthy, unnamed, w, cfg) - two_head_loss(red, unnamed, w, cfg)) < 1e-4
    extreme = torch.tensor([[60.0, 0, 0, 9]], dtype=torch.bfloat16)
    assert torch.isfinite(two_head_loss(extreme, sick, w, cfg))


def test_outcomes_unusual_sugarcane_is_uncertain_not_refused():
    from ml.evaluation.evaluate import outcomes

    p = {"logits": np.array([[9.0, 0], [0.1, 0], [9.0, 0]]), "sugarcane": np.array([0.9, 0.6, 0.1])}
    assert outcomes(p, 1.0, {"confidence_threshold": 0.8, "sugarcane_threshold": 0.5}).tolist() == [0, -1, -2]


def test_screen_imitations_keep_shape_and_repeat_with_the_seed():
    from ml.data_preprocessing.screen import ScreenAugment, rephotograph

    img = np.random.default_rng(0).integers(0, 255, (120, 160, 3), np.uint8)
    for hard in (False, True):
        a, b = rephotograph(img, 5, hard), rephotograph(img, 5, hard)
        assert a.dtype == np.uint8 and a.shape[2] == 3 and np.array_equal(a, b) and not np.array_equal(a, rephotograph(img, 6, hard))
    for seed in range(20):
        out = ScreenAugment(p=1).apply(img, seed=seed)
        assert out.shape == img.shape and out.dtype == np.uint8


def test_multi_condition_targets_and_loss():
    import torch

    from ml.data_preprocessing.coinfection import add_spots, join
    from ml.data_preprocessing.dataset import FOREIGN
    from ml.training.train import multi_condition_loss

    green = np.full((120, 160, 3), (60, 140, 50), np.uint8)
    spotted = add_spots(green, np.random.default_rng(0))
    assert spotted.shape == green.shape and (spotted != green).any() and np.array_equal(spotted, add_spots(green, np.random.default_rng(0)))
    grey = np.full((120, 160, 3), 128, np.uint8)
    assert np.array_equal(add_spots(grey, np.random.default_rng(0)), grey)  # no green blade, nothing painted
    share = join(np.zeros((3, 64, 64)), np.ones((3, 64, 64)), np.random.default_rng(1)).mean()
    assert 0.3 < share < 0.6

    cfg, w = {"unfamiliar_weight": 0.5, "domain_weight": 1.0}, torch.ones(3)
    y = torch.tensor([0, FOREIGN])
    t = torch.tensor([[1.0, 1.0, -1.0], [0, 0, 0]])
    good = torch.tensor([[9.0, 9, -9, 9], [-9, -9, -9, -9]])
    unknown_differs = good.clone()
    unknown_differs[0, 2] = 9
    bad = torch.tensor([[9.0, -9, -9, 9], [-9, -9, -9, -9]])  # misses the second condition on the leaf
    assert multi_condition_loss(good, y, t, w, cfg) < 0.01
    assert torch.isclose(multi_condition_loss(good, y, t, w, cfg), multi_condition_loss(unknown_differs, y, t, w, cfg))  # -1 is ignored
    assert multi_condition_loss(bad, y, t, w, cfg) > 1


def test_balanced_sampling_is_even_over_diseases_and_scenes():
    from ml.training.train import balanced_weights

    df = pd.DataFrame({"path": range(107), "label": ["rust"] * 90 + ["smut"] * 10 + ["not_sugarcane"] * 7,
                       "dup_group": [0] * 80 + list(range(1, 11)) + list(range(20, 30)) + list(range(40, 47))})
    w, n = balanced_weights(df, ["rust", "smut"], 50)
    assert n == 107
    np.testing.assert_allclose([w[:90].sum(), w[90:100].sum(), w[100:].sum()], [50, 50, 7])
    np.testing.assert_allclose(w[:80].sum(), w[80])  # eighty shots of one leaf weigh as much as one shot of another


def test_a_disease_seen_on_one_farm_only_is_never_reliable():
    from ml.evaluation.evaluate import NEVER, outcomes

    op = {"confidence_threshold": 0.7, "sugarcane_threshold": 0.5, "class_limits": [0.7, NEVER], "multi": True}
    p = {"logits": np.array([[9.0, -9.0], [-9.0, 40.0], [0.5, -9.0]]), "sugarcane": np.ones(3)}
    assert outcomes(p, 1.0, op).tolist() == [0, -1, -1]
    del op["class_limits"]  # models exported earlier have one limit for all
    assert outcomes(p, 1.0, op).tolist() == [0, 1, -1]


@pytest.mark.parametrize("arch", ["mobilenetv3", "efficientnet_b0", "convnext"])
def test_single_pass_gradcam_equals_the_reference(arch):
    import torch

    from ml.explainability import gradcam
    from ml.training.models import build_model

    torch.manual_seed(1)
    model = build_model(arch, 5, 224, pretrained=False).eval()
    x = torch.randn(1, 3, 224, 224)
    with torch.no_grad():
        fmap = model.forward_features(x)
    for c in (0, 3):
        g = gradcam.grid(model, arch, fmap, c)
        ref = gradcam.heatmap(model, arch, x.clone().requires_grad_(True), c)
        big = cv2.resize(g.astype(np.float32), (224, 224))
        np.testing.assert_allclose(big / big.max(), ref / ref.max(), atol=1e-3)


def test_heatmap_is_aligned_quiet_and_refuses_to_guess():
    from ml.explainability import gradcam

    assert gradcam.normalise(np.zeros((8, 8))) is None and gradcam.normalise(np.full((8, 8), np.nan)) is None
    assert gradcam.normalise(-np.ones((8, 8))) is None  # evidence against the class is not shown as evidence for it
    cam = np.zeros((8, 8), np.float32)
    cam[1, 6] = 1  # top right
    photo = np.full((300, 500, 3), (60, 140, 50), np.uint8)
    out = gradcam.overlay(photo, cam)
    changed = np.abs(out.astype(int) - photo).sum(2)
    y, x = np.unravel_index(changed.argmax(), changed.shape)
    assert abs(y - 300 * 1.5 / 8) < 20 and abs(x - 500 * 6.5 / 8) < 32  # stretched to a photo that is not square
    assert (out[200:, :250] == photo[200:, :250]).all()  # no influence, no colour: the leaf stays as it is
    edge = np.zeros((8, 8), np.float32)
    edge[0] = 1
    middle = np.zeros((8, 8), np.float32)
    middle[3:5, 3:5] = 1
    assert gradcam.edge_share(edge) > 0.9 and gradcam.edge_share(middle) < 0.05


def test_a_new_model_must_pass_the_written_rule():
    from ml.evaluation.replace import judge, karnataka

    def answers(rust, healthy):
        n = 100
        hit = [i < rust for i in range(n)] + [i < healthy for i in range(n)]
        return pd.DataFrame({"path": range(2 * n), "source": "a", "label": ["rust"] * n + ["healthy"] * n, "scene": range(2 * n), "hit": hit, "answer": "confident"})

    old = answers(50, 90)
    assert judge(old, answers(80, 90))[0]
    assert not judge(old, answers(52, 90))[0]  # better, but within chance
    assert not judge(old, answers(90, 80))[0]  # better on average, but healthy leaves got worse
    assert not judge(old, old)[0]
    k = lambda healthy, sick: {"HEALTHY LEAF": {"right": healthy}, "DISEASED LEAF": {"right": sick}}  # noqa: E731
    assert karnataka(k(0.8, 0.7), k(0.95, 0.66))[0] and not karnataka(k(0.8, 0.7), k(0.95, 0.6))[0]


def test_karnataka_sessions_stay_on_one_side_and_unnamed_disease_teaches_only_not_healthy(tmp_path):
    from ml.data_preprocessing.dataset import MultiConditionDataset
    from ml.data_preprocessing.pandavapura import halves, sessions

    start = pd.Timestamp("2026-03-01 10:00")
    hours = [0, 1, 12, 100, 101, 100, 101, 102, 0, 1]
    d = pd.DataFrame({"camera": ["Pixel", "Sony"] * 5, "time": [start + pd.Timedelta(hours=h) for h in hours], "label": ["a"] * 5 + ["b"] * 5})
    d["session"] = sessions(d)
    assert d.session.tolist() == [1, 1, 1, 2, 2, 2, 2, 2, 1, 1]  # two cameras on one visit, one with a wrong clock: still one visit
    d["test"] = halves(d)
    assert (d.groupby("session").test.nunique() == 1).all() and (d.groupby("label").test.nunique() == 2).all()

    f = tmp_path / "x.jpg"
    cv2.imwrite(str(f), np.full((64, 64, 3), 90, np.uint8))
    df = pd.DataFrame({"path": [str(f)] * 2, "label": "unlabelled", "source": "s", "original_label": ["DISEASED LEAF", "unlabelled"]})
    import torch

    data = MultiConditionDataset(df, ["healthy", "rust"], lambda image: {"image": torch.zeros(1)})
    assert data[0][2].tolist() == [0, -1] and data[1][2].tolist() == [-1, -1]


def test_one_difficult_farm_cannot_take_away_all_confidence():
    rng = np.random.default_rng(0)
    farm = np.repeat(["a", "b", "c", "hard"], [900, 300, 300, 100])
    right = rng.random(1600) < np.where(farm == "hard", 0.45, 0.97)
    top = np.where(right, rng.normal(4, 1, 1600), rng.normal(2, 1, 1600)).clip(0.1)
    logits, y = np.stack([top, np.full(1600, -5.0)], 1), np.where(right, 0, 1)
    w = 1 / pd.Series(farm).groupby(farm).transform("size").to_numpy()
    hard = farm == "hard"
    assert cal.fit_temperature(logits[hard], y[hard], True) > 5  # alone it flattens everything
    t = cal.fit_temperature(logits, y, True, w)
    conf = cal.probabilities(logits, t, True).max(1)
    thr, _, risk = cal.threshold_for_risk(conf, right, 0.10, w)
    sure = conf >= thr
    assert t < 5 and risk <= 0.10 and sure.mean() > 0.5
    assert np.average(~right[sure], weights=w[sure]) <= 0.10


def test_turned_copies_are_found_and_only_the_original_is_kept():
    from ml.data_preprocessing.build_experiments import last_part, turned_copies
    from ml.data_validation.leakage import orientations

    rng = np.random.default_rng(0)
    leaf = cv2.resize(rng.integers(0, 255, (9, 9), np.uint8), (224, 224), interpolation=cv2.INTER_CUBIC)
    distance = lambda a, b: bin(int(a, 16) ^ int(b, 16)).count("1")  # noqa: E731
    turned = orientations(leaf[::-1, ::-1])
    assert distance(orientations(leaf)[0], turned[2]) <= 2 < 10 < distance(orientations(leaf)[0], turned[0])

    f = pd.DataFrame({"key": ["x\\rr-12-_jpg.rf.a9.jpg", "x\\rr-2-_jpg.rf.b1.jpg", "x\\rr-3-_jpg.rf.c1.jpg"], "source": "s", "pool": "pool", "label": "red_rot"})
    pairs = pd.DataFrame({"i": [0, 1], "j": [1, 2], "ham": [0, 0], "turn": [2, 0], "cos": [0.9, 0.99]})
    assert turned_copies(f, pairs) == {0}  # 12 is 2 turned over; 3 is a second shot of 2, not a copy
    assert last_part(f, 0.3).tolist() == [True, False, False]


def test_a_model_that_diagnoses_maize_or_misses_a_disease_elsewhere_stays_out():
    from ml.evaluation.replace import elsewhere

    def ev(maize, red, few=1.0):
        report = {"red_rot": {"recall": red, "support": 132}, "smut": {"recall": few, "support": 3}}
        return {"classes": ["red_rot", "smut"], "not_sugarcane": {"ood_maize_cn": {"reliable": maize}, "test": {"reliable": 1.0}}, "splits": {"external": {"report": report}}}

    passed = lambda new: [ok for ok, _ in elsewhere(ev(0.05, 0.6), new)]  # noqa: E731
    assert passed(ev(0.06, 0.58, few=0.0)) == [True, True]  # three photos decide nothing
    assert passed(ev(0.08, 0.9)) == [False, True] and passed(ev(0.0, 0.5)) == [True, False]


def test_a_source_without_a_settled_licence_blocks_the_release():
    from ml.evaluation.release_gate import blocked

    register = pd.DataFrame({"key": ["fine", "unclear"], "status": ["cleared", "quarantined"], "open_question": ["", "who took them?"]})
    train = pd.DataFrame({"source": ["fine"] * 6 + ["unclear"] * 3 + ["forgotten"]})
    b = blocked(train, register)
    assert b.status.to_dict() == {"unclear": "quarantined", "forgotten": "not in the register"} and b.share["unclear"] == 0.3
    assert blocked(train[train.source == "fine"], register).empty


def test_expert_answers_need_evidence_and_may_say_cannot_tell():
    from ml.data_collection.expert_review import FIELDS, agreement, check

    row = dict.fromkeys(FIELDS, "") | {"image_id": "a", "outcome": "confirmed", "conditions": "red rot;rust", "plant_part": "leaf", "reviewer": "P1"}
    ok = lambda **k: check(pd.DataFrame([row | k]), {"a", "b"})  # noqa: E731
    assert not ok() and not ok(outcome="insufficient", conditions="", plant_part="")
    assert ok(plant_part="") and ok(conditions="") and ok(conditions="red rott") and ok(conditions="healthy;rust") and ok(reviewer=" ") and ok(image_id="x")
    two = pd.DataFrame([row, row | {"reviewer": "P2", "conditions": "rust;red rot"}, row | {"image_id": "b"}, row | {"image_id": "b", "reviewer": "P2", "conditions": "rust"}])
    assert "2 photos" in agreement(two) and "50%" in agreement(two)
