from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

Status = Literal["reliable", "uncertain", "unsupported", "invalid_image"]


class ClassProbability(BaseModel):
    class_id: str
    display_name: str
    probability: float = Field(ge=0, le=1)
    summary: str  # what the condition looks like, so an uncertain result can be compared with the leaf


class Guidance(BaseModel):
    title: str
    summary: str
    next_steps: list[str]
    image_view: str
    confirmation: str | None = None  # set when a photo can only raise a suspicion; says how the condition is confirmed


class Uncertainty(BaseModel):
    confidence_threshold: float | None = None
    sugarcane_probability: float | None = None
    sugarcane_threshold: float | None = None
    quality_issues: list[str] = []


class Heatmap(BaseModel):
    """Coarse grid, row by row, 0 (no influence) to 1 (strongest in this photo). Stretch it over the whole photo."""
    rows: int
    columns: int
    values: list[float]


class Explanation(BaseModel):
    available: bool
    gradcam_png_base64: str | None = None  # photo with the map on it, for clients that do not draw `heatmap` themselves
    note: str
    method: str | None = None
    heatmap: Heatmap | None = None
    warning: str | None = None


class PredictResponse(BaseModel):
    status: Status
    message: str
    predicted_class: ClassProbability | None = None
    calibrated_confidence: float | None = Field(default=None, ge=0, le=1)
    alternatives: list[ClassProbability] = []
    uncertainty: Uncertainty
    explanation: Explanation
    guidance: Guidance | None = None
    model_version: str
    disclaimer: str


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    model_loaded: bool
    detail: str | None = None


class SupportedClass(BaseModel):
    class_id: str
    display_name: str
    image_view: str


class ModelInfoResponse(BaseModel):
    architecture: str
    model_version: str
    supported_classes: list[SupportedClass]
    input_size: int
    temperature: float
    confidence_threshold: float
    sugarcane_threshold: float
    validation_status: dict
    deployment: dict
    limitations: list[str]


class ErrorResponse(BaseModel):
    detail: str
