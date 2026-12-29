"""End-to-end prediction with abstention. This is the single code path the API uses.

Decision order (first match wins):
  1. invalid_image  - undecodable, or fails the quality gate (blur / exposure / size)
  2. unsupported    - feature-space OOD score above the validation-chosen threshold
  3. uncertain      - calibrated confidence below the validation-chosen threshold
  4. reliable       - otherwise
The bundle (models/best_model/) carries everything the decision needs, all fitted on validation data.
"""
from __future__ import annotations

import base64
import io
import json
from dataclasses import dataclass, field
from pathlib import Path

import cv2
import numpy as np
import torch
from PIL import Image, ImageOps

from ml.data_preprocessing.transforms import eval_transform
from ml.explainability.gradcam import heatmap, overlay
from ml.training.models import build_model, logits_and_features
from ml.uncertainty import calibration as cal
from ml.uncertainty import ood
from ml.uncertainty.quality import assess

MAX_PIXELS = 40_000_000  # decompression-bomb guard


@dataclass
class Prediction:
    status: str  # reliable | uncertain | unsupported | invalid_image
    predicted_class: str | None = None
    confidence: float | None = None
    top_k: list[dict] = field(default_factory=list)
    ood_score: float | None = None
    ood_threshold: float | None = None
    confidence_threshold: float | None = None
    quality_issues: list[str] = field(default_factory=list)
    quality_metrics: dict = field(default_factory=dict)
    gradcam_png_b64: str | None = None
    gradcam_note: str | None = None


def decode(data: bytes) -> np.ndarray:
    Image.MAX_IMAGE_PIXELS = MAX_PIXELS
    with Image.open(io.BytesIO(data)) as im:
        im.verify()
    with Image.open(io.BytesIO(data)) as im:
        return np.asarray(ImageOps.exif_transpose(im).convert("RGB"))


def png_b64(rgb: np.ndarray) -> str:
    ok, buf = cv2.imencode(".png", cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR))
    return base64.b64encode(buf.tobytes()).decode() if ok else ""


class Predictor:
    def __init__(self, bundle_dir: Path, dev: str = "cpu"):
        self.cfg = json.loads((bundle_dir / "bundle.json").read_text(encoding="utf-8"))
        self.classes: list[str] = self.cfg["classes"]
        self.arch: str = self.cfg["arch"]
        self.size: int = self.cfg["img_size"]
        self.dev = torch.device(dev)
        self.model = build_model(self.arch, len(self.classes), self.size, pretrained=False)
        self.model.load_state_dict(torch.load(bundle_dir / "model.pt", map_location="cpu", weights_only=True))
        self.model.eval().to(self.dev)
        s = np.load(bundle_dir / "ood_stats.npz")
        self.ood_stats = {"means": s["means"], "precision": s["precision"]}
        self.t = float(self.cfg["temperature"])
        self.conf_thr = float(self.cfg["operating_point"]["confidence_threshold"])
        self.ood_thr = float(self.cfg["operating_point"]["ood_threshold"])
        self.tf = eval_transform(self.size)

    def predict(self, data: bytes, explain: bool = True) -> Prediction:
        try:
            rgb = decode(data)
        except Exception:
            return Prediction("invalid_image", quality_issues=["The file could not be read as an image."])
        q = assess(rgb)
        if not q.ok:
            return Prediction("invalid_image", quality_issues=q.issues, quality_metrics=q.metrics)

        x = self.tf(image=rgb)["image"].unsqueeze(0).to(self.dev)
        with torch.no_grad():
            logits, feats = logits_and_features(self.model, x)
        probs = cal.softmax(logits.cpu().numpy(), self.t)[0]
        o = float(ood.score(feats.cpu().numpy(), self.ood_stats)[0])
        order = np.argsort(-probs)
        top = [{"class": self.classes[i], "probability": float(probs[i])} for i in order[:3]]
        base = dict(top_k=top, ood_score=o, ood_threshold=self.ood_thr, confidence_threshold=self.conf_thr,
                    quality_metrics=q.metrics)
        if o > self.ood_thr:
            return Prediction("unsupported", **base)
        best = int(order[0])
        status = "reliable" if probs[best] >= self.conf_thr else "uncertain"
        pred = Prediction(status, predicted_class=self.classes[best] if status == "reliable" else None,
                          confidence=float(probs[best]), **base)
        if explain:
            try:
                cam = heatmap(self.model, self.arch, x.clone().requires_grad_(True), best)
                if cam is None:
                    pred.gradcam_note = "Explanation unavailable: the attribution map was empty for this image."
                else:
                    # the model saw the whole image squashed, so stretching the map back is exact
                    k = min(1.0, 512 / max(rgb.shape[:2]))
                    shown = cv2.resize(rgb, (int(rgb.shape[1] * k), int(rgb.shape[0] * k)), interpolation=cv2.INTER_AREA)
                    pred.gradcam_png_b64 = png_b64(overlay(shown, cam))
            except Exception:
                pred.gradcam_note = "Explanation unavailable: Grad-CAM failed for this image."
        return pred
