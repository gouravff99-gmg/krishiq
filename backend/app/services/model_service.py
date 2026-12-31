"""Loads the selected model bundle once and turns raw predictions into API responses."""
from __future__ import annotations

import json
import logging
import threading

from app.core.config import PROJECT_ROOT, settings
from app.core.disease_info import DISEASES, info
from app.schemas.prediction import (
    ClassProbability, Explanation, Guidance, Heatmap, ModelInfoResponse, PredictResponse, SupportedClass, Uncertainty,
)

log = logging.getLogger("krishik.model")


def load_failure(e: Exception) -> str:
    """User-safe reason (no paths or stack traces); the full error goes to the server log only."""
    if isinstance(e, ImportError):
        return "Python packages needed by the model are not installed. Run scripts/setup/setup.py."
    if isinstance(e, FileNotFoundError):
        return "Model files are missing. Train and export a model (see README)."
    if isinstance(e, MemoryError):
        return "Not enough memory to load the model."
    return "The model files are invalid or do not match this version of KRISHIK. See the server log."

DISCLAIMER = ("KRISHIK is a decision-support tool, not a replacement for an agronomist. It recognises only the "
              "listed conditions and has been evaluated on public datasets, not yet in Karnataka field trials.")

EDGE_WARNING = ("More than half of the influence lies near the edge of the picture. In our tests on other farms such answers were wrong "
                "about twice as often. Try another photo with the affected part in the middle.")

MESSAGES = {
    "reliable": "The photo matches a supported condition with enough confidence.",
    "uncertain": ("This looks like sugarcane, but the model cannot reliably tell which condition it is, or the leaf may "
                  "have a condition KRISHIK does not cover. Compare the leading possibilities with your leaf, and "
                  "photograph another affected leaf closer up in daylight."),
    "unsupported": ("KRISHIK does not recognise sugarcane in this photo, so no disease was looked for. If it is "
                    "sugarcane, fill more of the frame with one leaf and try again."),
    "invalid_image": "The image cannot be analysed reliably.",
}


KARNATAKA_REPORT = PROJECT_ROOT / "reports/evaluation/karnataka_test.json"  # written by ml/evaluation/karnataka_test.py
SCORED_AS = {"convnext-20261229-185831": "bundle_v1.2.0"}  # measured with the phone files of the same model


def karnataka_note(model_version: str) -> str:
    """What is known about this very model on Karnataka photos. A model without a result of its own gets the plain warning."""
    try:
        result = json.loads(KARNATAKA_REPORT.read_text(encoding="utf-8"))[SCORED_AS.get(model_version, model_version.replace("-", "_", 1))]
        healthy, sick = result["HEALTHY LEAF"], result["DISEASED LEAF"]
        return (f"Karnataka: tested on {healthy['photos'] + sick['photos']} field photos from Pandavapura, Mandya, taken on two visits. {healthy['right']:.0%} of the healthy "
                f"leaves were judged healthy and {sick['right']:.0%} of the diseased leaves diseased. Not yet tested: whether it names the right disease there, and other districts.")
    except (OSError, KeyError, ValueError):
        return "Not yet validated on field images from Karnataka."


class ModelService:
    def __init__(self) -> None:
        self.predictor = None
        self.error: str | None = None
        self._lock = threading.Lock()  # torch modules are not re-entrant for Grad-CAM hooks

    def load(self) -> None:
        try:
            from ml.inference.predictor import Predictor

            self.error = None
            self.predictor = Predictor(settings.model_dir, settings.device)
            self.bundle = json.loads((settings.model_dir / "bundle.json").read_text(encoding="utf-8"))
            missing = [c for c in self.predictor.classes if c not in DISEASES]
            if missing:
                raise RuntimeError(f"no guidance text for classes: {missing}")
            log.info("model loaded: %s", self.bundle["model_version"])
        except Exception as e:  # keep the API up so /health can report why
            self.predictor, self.error = None, load_failure(e)
            log.error("model not loaded: %s: %s", type(e).__name__, e)

    @property
    def ready(self) -> bool:
        return self.predictor is not None

    def _cp(self, class_id: str, p: float) -> ClassProbability:
        d = info(class_id)
        return ClassProbability(class_id=class_id, display_name=d["name"], probability=p, summary=d["summary"])

    def _track_record(self) -> str:
        """How often answers at this level were right on independent sources; empty when that was never measured."""
        right = self.bundle["metrics"].get("external", {}).get("selective", {}).get("accuracy_on_accepted")
        return "" if right is None else f" In tests on photos from other farms, {right:.0%} of answers at this level were right."

    def predict(self, data: bytes) -> PredictResponse:
        with self._lock:
            r = self.predictor.predict(data)
        top = [self._cp(t["class"], t["probability"]) for t in r.top_k]
        guidance = None
        if r.status == "reliable":
            d = info(r.predicted_class)
            guidance = Guidance(title=d["name"], summary=d["summary"], next_steps=d["steps"], image_view=d["view"], confirmation=d.get("confirm"))
        if r.gradcam_png_b64:
            grid = r.heatmap if r.heatmap is not None and max(r.heatmap.shape) <= 32 else None  # a full-size fallback map stays in the picture
            expl = Explanation(available=True, gradcam_png_base64=r.gradcam_png_b64, method="Grad-CAM",
                               heatmap=grid is not None and Heatmap(rows=grid.shape[0], columns=grid.shape[1], values=[round(float(v), 3) for v in grid.ravel()]) or None,
                               warning=EDGE_WARNING if r.heat_at_edge else None,
                               note="Approximate model explanation: these areas influenced the answer most. They do not outline the disease and do not prove a diagnosis.")
        else:
            expl = Explanation(available=False, note=r.gradcam_note or "No explanation is produced for images that were not analysed.")
        return PredictResponse(
            status=r.status,
            message=MESSAGES[r.status] + (self._track_record() if r.status == "reliable" else "") + (f" {guidance.confirmation}" if guidance and guidance.confirmation else ""),
            predicted_class=top[0] if r.status in ("reliable", "uncertain") else None,
            calibrated_confidence=r.confidence if r.status in ("reliable", "uncertain") else None,
            alternatives=top[1:] if r.status in ("reliable", "uncertain") else [],
            uncertainty=Uncertainty(confidence_threshold=r.confidence_threshold, sugarcane_probability=r.sugarcane_probability,
                                    sugarcane_threshold=r.sugarcane_threshold, quality_issues=r.quality_issues),
            explanation=expl,
            guidance=guidance,
            model_version=self.bundle["model_version"],
            disclaimer=DISCLAIMER,
        )

    def model_info(self) -> ModelInfoResponse:
        b, op = self.bundle, self.bundle["operating_point"]
        limitations = [
            "Trained on public photo collections from India and Bangladesh (few farms, few phone models).",
            "Recognises only the listed classes. Other sugarcane diseases should end as uncertain, but can be mistaken for a listed one.",
            karnataka_note(b["model_version"]),
        ]
        if not b.get("external_validated"):
            limitations.insert(0, "No independent external test set was available: real-world generalisation is unverified.")
        if b.get("pilot"):
            limitations.insert(0, "PILOT MODEL: trained with a capped schedule; metrics are not final.")
        return ModelInfoResponse(
            architecture=b["arch"],
            model_version=b["model_version"],
            supported_classes=[SupportedClass(class_id=c, display_name=info(c)["name"], image_view=info(c)["view"]) for c in b["classes"]],
            input_size=b["img_size"],
            temperature=b["temperature"],
            confidence_threshold=op["confidence_threshold"],
            sugarcane_threshold=op["sugarcane_threshold"],
            validation_status={"metrics": b["metrics"], "external_validated": b.get("external_validated", False),
                               "dataset_version": b.get("dataset_version")},
            deployment={"runtime": "PyTorch (CPU)" if settings.device == "cpu" else f"PyTorch ({settings.device})",
                        "exported_at": b.get("exported_at")},
            limitations=limitations,
        )


service = ModelService()
