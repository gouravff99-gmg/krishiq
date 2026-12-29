from __future__ import annotations

from fastapi import APIRouter, HTTPException, status

from app.schemas.prediction import HealthResponse, ModelInfoResponse
from app.services.model_service import service

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    if service.ready:
        return HealthResponse(status="ok", model_loaded=True)
    # report the failure class only, never paths or stack traces
    return HealthResponse(status="degraded", model_loaded=False,
                          detail="Model bundle not available. Train and export a model (see README).")


@router.get("/model-info", response_model=ModelInfoResponse)
def model_info() -> ModelInfoResponse:
    if not service.ready:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Model is not loaded.")
    return service.model_info()
