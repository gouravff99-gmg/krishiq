"""End-to-end prediction with abstention. This is the single code path the API uses.

Decision order (first match wins):
  1. invalid_image  - undecodable, or fails the quality gate (blur / exposure / size)
  2. unsupported    - the sugarcane head says the photo does not show sugarcane
  3. uncertain      - sugarcane, but calibrated confidence is below the validation-chosen threshold;
                      the leading classes are still returned
  4. reliable       - otherwise
An unusual-looking sugarcane photo is never refused for being unusual; at worst it is uncertain.
The bundle (models/best_model/) carries everything the decision needs, all fitted on validation data.
"""
from __future__ import annotations

import base64
import io
import json
import logging
from dataclasses import dataclass, field
from pathlib import Path

import cv2
import numpy as np
import torch
from PIL import Image, ImageOps

from ml.data_preprocessing.transforms import eval_transform
from ml.explainability import gradcam
from ml.training.models import build_model
from ml.uncertainty import calibration as cal
from ml.uncertainty.quality import assess

log = logging.getLogger("krishik.model")
MAX_PIXELS = 40_000_000  # decompression-bomb guard


@dataclass
class Prediction:
    status: str  # reliable | uncertain | unsupported | invalid_image
    predicted_class: str | None = None
    confidence: float | None = None
    top_k: list[dict] = field(default_factory=list)
    sugarcane_probability: float | None = None
    sugarcane_threshold: float | None = None
    confidence_threshold: float | None = None
    quality_issues: list[str] = field(default_factory=list)
    quality_metrics: dict = field(default_factory=dict)
    gradcam_png_b64: str | None = None
    heatmap: np.ndarray | None = None  # coarse grid, 0..1; stretched over the photo it is exact, because the model saw the photo squashed
    heat_at_edge: bool = False  # much of the influence lies where background usually is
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
        self.t = float(self.cfg["temperature"])
        self.limits = cal.limits(self.cfg["operating_point"], len(self.classes))
        self.cane_thr = float(self.cfg["operating_point"]["sugarcane_threshold"])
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
            fmap = self.model.forward_features(x)
            out = self.model.get_classifier()(self.model.forward_head(fmap, pre_logits=True))
            logits, domain = out[:, :-1], out[:, -1]
        probs = cal.probabilities(logits.cpu().numpy(), self.t, self.cfg["operating_point"].get("multi", False))[0]
        cane = float(torch.sigmoid(domain)[0])
        order = np.argsort(-probs)
        top = [{"class": self.classes[i], "probability": float(probs[i])} for i in order[:3]]
        base = dict(top_k=top, sugarcane_probability=cane, sugarcane_threshold=self.cane_thr, confidence_threshold=min(1.0, float(self.limits[order[0]])),
                    quality_metrics=q.metrics)
        if not cane >= self.cane_thr:  # also refuses NaN
            return Prediction("unsupported", **base)
        best = int(order[0])
        status = "reliable" if probs[best] >= self.limits[best] else "uncertain"
        pred = Prediction(status, predicted_class=self.classes[best],
                          confidence=float(probs[best]), **base)
        if explain:
            try:
                if gradcam.has_closed_form(self.arch):  # reuses the prediction's own feature map: no second run
                    cam = gradcam.grid(self.model, self.arch, fmap, best)
                else:
                    cam = gradcam.heatmap(self.model, self.arch, x.clone().requires_grad_(True), best)
                if cam is None:
                    pred.gradcam_note = "Explanation unavailable: the attribution map was empty for this image."
                else:
                    pred.heatmap, pred.heat_at_edge = cam, gradcam.edge_share(cam) > gradcam.EDGE_HEAT
                    k = min(1.0, 512 / max(rgb.shape[:2]))
                    shown = cv2.resize(rgb, (int(rgb.shape[1] * k), int(rgb.shape[0] * k)), interpolation=cv2.INTER_AREA)
                    pred.gradcam_png_b64 = png_b64(gradcam.overlay(shown, cam))
            except Exception:  # the prediction stands without its explanation
                log.exception("Grad-CAM failed")
                pred.gradcam_note = "Explanation unavailable: Grad-CAM failed for this image."
        return pred
