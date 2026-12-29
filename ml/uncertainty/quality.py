"""Image quality gate run *before* the model: rejects images no model should be trusted on."""
from __future__ import annotations

from dataclasses import dataclass, field

import cv2
import numpy as np

MIN_SIDE = 224  # the model input size: smaller photos would have to be enlarged
# Blur threshold is on var(Laplacian) of a 512px-long-side grayscale copy. It is set just below the
# 1st percentile of the curated training images (see reports/dataset/data_quality_report.md) so
# that only clearly defocused / motion-smeared photos are rejected.
BLUR_MIN = 6.0  # 1st percentile is 6.4; the former 25 rejected 11% of the expert-labelled photos (20% of brown spot)
DARK_MAX_MEAN, BRIGHT_MIN_MEAN = 25.0, 235.0
CLIP_FRACTION = 0.5


@dataclass
class QualityResult:
    ok: bool
    issues: list[str] = field(default_factory=list)
    metrics: dict[str, float] = field(default_factory=dict)


def assess(rgb: np.ndarray) -> QualityResult:
    h, w = rgb.shape[:2]
    issues: list[str] = []
    if min(h, w) < MIN_SIDE:
        issues.append(f"Image is too small ({w}x{h}px). Use at least {MIN_SIDE}px on the short side.")
    scale = 512 / max(h, w)
    small = cv2.resize(rgb, (max(1, int(w * scale)), max(1, int(h * scale))), interpolation=cv2.INTER_AREA) if scale < 1 else rgb
    gray = cv2.cvtColor(small, cv2.COLOR_RGB2GRAY)
    blur = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    mean = float(gray.mean())
    dark, bright = float((gray < 8).mean()), float((gray > 247).mean())
    if blur < BLUR_MIN:
        issues.append("Image is too blurry. Hold the phone steady and tap to focus on the leaf.")
    if mean < DARK_MAX_MEAN or dark > CLIP_FRACTION:
        issues.append("Image is too dark. Photograph the leaf in daylight.")
    if mean > BRIGHT_MIN_MEAN or bright > CLIP_FRACTION:
        issues.append("Image is overexposed. Avoid direct glare on the leaf.")
    return QualityResult(not issues, issues, {"blur": blur, "brightness": mean, "dark_fraction": dark, "bright_fraction": bright})
