"""Scenario tests A-L: original photo files through the deployed Predictor, one logged row per photo.

    python -m ml.evaluation.field_tests [--photo path/to/leaf.jpg ...]

Writes reports/evaluation/field_tests.csv (every input) and field_tests.md (per scenario). Photos given with --photo are
diagnosed without a true label. Nothing here feeds back into training or thresholds.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import cv2
import numpy as np
import pandas as pd

from ml.data_preprocessing.build_splits import NOT_SUGARCANE
from ml.data_preprocessing.transforms import load_rgb
from ml.inference.predictor import Predictor
from ml.paths import MODELS, PROCESSED, REPORTS, ROOT

N = 60  # photos per scenario
OUT = REPORTS / "evaluation"


def gain(r: float, g: float, b: float):
    return lambda a: np.clip(a * np.array([r, g, b]), 0, 255).astype(np.uint8)


def crop(f: float):
    def go(a):
        h, w = a.shape[:2]
        y, x = int(h * (1 - f) / 2), int(w * (1 - f) / 2)
        return a[y : h - y, x : w - x]
    return go


def rotate(deg: float):
    return lambda a: cv2.warpAffine(a, cv2.getRotationMatrix2D((a.shape[1] / 2, a.shape[0] / 2), deg, 1), a.shape[1::-1],
                                    borderMode=cv2.BORDER_REFLECT_101)


def tilt(a: np.ndarray) -> np.ndarray:
    h, w = a.shape[:2]
    src = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
    dst = np.float32([[w * 0.18, h * 0.08], [w * 0.82, h * 0.08], [w, h], [0, h]])
    return cv2.warpPerspective(a, cv2.getPerspectiveTransform(src, dst), (w, h), borderMode=cv2.BORDER_REFLECT_101)


def shrink(side: int):
    return lambda a: cv2.resize(a, None, fx=side / min(a.shape[:2]), fy=side / min(a.shape[:2]), interpolation=cv2.INTER_AREA)


def encode(rgb: np.ndarray, quality: int = 95) -> bytes:
    return cv2.imencode(".jpg", cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, quality])[1].tobytes()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--photo", nargs="*", type=Path, default=[])
    a = ap.parse_args()
    p = Predictor(MODELS / "best_model")
    s = pd.read_csv(PROCESSED / "splits.csv")
    known = s.label.isin(p.classes)

    def take(df: pd.DataFrame, by: str = "label") -> pd.DataFrame:
        """About N photos spread evenly over `by`."""
        k = -(-N // df[by].nunique())
        return df.groupby(by, group_keys=False)[df.columns].apply(lambda g: g.sample(min(k, len(g)), random_state=5))

    test, ext = s[(s.split == "test") & known], s[(s.split == "external") & known]
    mixed = pd.concat([take(test), take(ext)])
    foreign = s[s.split.str.startswith("ood_") & (s.label == NOT_SUGARCANE)]
    plants = foreign[foreign.source.isin(["ood_maize_cn", "ood_rice_bd", "ood_millet", "ood_flowers102"])]
    unfamiliar = s[(s.split == "external") & s.label.str.startswith("unsupported__")]
    right, not_cane, unsure, unusable = "correct class", "not sugarcane", "uncertain", "not usable"
    scenarios = [
        ("A training sources", "held-out photos", take(test), None, right),
        ("B independent sources", "as taken", take(ext), None, right),
        *[("C lighting", n, mixed, f, right) for n, f in (("darker x0.6", gain(.6, .6, .6)), ("brighter x1.3", gain(1.3, 1.3, 1.3)),
                                                          ("warm light", gain(1.15, 1, .8)), ("cool light", gain(.85, 1, 1.15)))],
        *[("D background and framing", f"source {src}", take(g), None, right) for src, g in ext.groupby("source")],
        ("D background and framing", "centre 60 % only", mixed, crop(.6), right),
        ("D background and framing", "centre 35 % only", mixed, crop(.35), right),
        *[("E camera angle", n, mixed, f, right) for n, f in (("rotated 30°", rotate(30)), ("rotated 90°", lambda x: np.rot90(x).copy()), ("tilted", tilt))],
        ("F healthy leaves", "independent sources", take(ext[ext.label == "healthy"], "source"), None, right),
        ("G supported diseases", "independent sources", take(ext[~ext.label.isin(["healthy", "dried_leaf"])]), None, right),
        ("H other plants", "crops and flowers never trained on", take(plants, "source"), None, not_cane),
        ("I people", "Open Images", foreign[foreign.source == "ood_people"].head(N), None, not_cane),
        ("J corrupted files", "cut after 300 bytes", take(test).head(10), "cut", unusable),
        ("J corrupted files", "not an image", take(test).head(1), "text", unusable),
        ("K unfamiliar sugarcane conditions", "not in the class list", take(unfamiliar), None, unsure),
        ("L low quality", "short side 224 px", mixed, shrink(224), right),
        ("L low quality", "JPEG quality 10", mixed, "q10", right),
        ("L low quality", "strong blur", take(test), lambda x: cv2.GaussianBlur(x, (0, 0), max(x.shape) / 60), unusable),
    ]
    rows = []
    for name, variant, df, change, expected in scenarios:
        for r in df.itertuples():
            raw = (ROOT / r.raw_path).read_bytes()
            if change == "cut":
                raw = raw[:300]
            elif change == "text":
                raw = b"not a photo"
            elif change is not None:
                rgb = load_rgb(str(ROOT / r.path))
                raw = encode(rgb, 10) if change == "q10" else encode(change(rgb))
            rows.append(record(p, raw, name, variant, r.raw_path, r.label, expected))
    for f in a.photo:
        rows.append(record(p, f.read_bytes(), "User photo", "diagnostic, no verified label", f.name, None, "sugarcane"))
    d = pd.DataFrame(rows)
    OUT.mkdir(parents=True, exist_ok=True)
    d.to_csv(OUT / "field_tests.csv", index=False)
    summary = d[d.true_label.notna()].groupby(["scenario", "variant"], sort=False).apply(summarise, include_groups=False)
    text = f"""# Scenario tests

Model `{p.cfg['model_version']}` through the deployed `Predictor`, original files. Every photo is in `field_tests.csv`.
*Top class right* ignores the reliability state; it is shown only where the photo has a supported true label.

{summary.reset_index().to_markdown(index=False)}
"""
    (OUT / "field_tests.md").write_text(text, encoding="utf-8")
    print(text)
    if a.photo:
        print(d[d.true_label.isna()].T.to_string())


def record(p: Predictor, raw: bytes, scenario: str, variant: str, file: str, label: str | None, expected: str) -> dict:
    r = p.predict(raw, explain=False)
    top = r.predicted_class
    return {"scenario": scenario, "variant": variant, "file": file, "true_label": label, "expected": expected, "status": r.status,
            "prediction": top, "confidence": r.confidence, "sugarcane_probability": r.sugarcane_probability,
            "top3": "; ".join(f"{t['class']} {t['probability']:.3f}" for t in r.top_k), "issues": "; ".join(r.quality_issues),
            "correct": (top == label if top else None) if label in p.classes else None}


def summarise(g: pd.DataFrame) -> pd.Series:
    share = lambda m: f"{m.mean():.0%}"  # noqa: E731
    reliable, answered = g[g.status == "reliable"], g[g.correct.notna()]
    return pd.Series({
        "photos": len(g), "expected": g.expected.iloc[0], "reliable": share(g.status == "reliable"), "uncertain": share(g.status == "uncertain"),
        "refused: not sugarcane": share(g.status == "unsupported"), "refused: unusable": share(g.status == "invalid_image"),
        "top class right": share(answered.correct.astype(bool)) if len(answered) else "–",
        "reliable answers right": share(reliable.correct.astype(bool)) if len(reliable) and reliable.correct.notna().all() else "–",
    })


if __name__ == "__main__":
    main()
