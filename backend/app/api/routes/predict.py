from __future__ import annotations

import logging

from fastapi import APIRouter, File, HTTPException, UploadFile, status
from fastapi.concurrency import run_in_threadpool

from app.core.config import settings
from app.schemas.prediction import ErrorResponse, PredictResponse
from app.services.model_service import service
from app.utils.upload import read_image

router = APIRouter()
log = logging.getLogger("krishik.api")


@router.post("/predict", response_model=PredictResponse,
             responses={413: {"model": ErrorResponse}, 415: {"model": ErrorResponse}, 503: {"model": ErrorResponse}})
async def predict(file: UploadFile = File(..., description="Sugarcane leaf / plant photo (JPEG, PNG or WebP)")) -> PredictResponse:
    if not service.ready:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Model is not loaded. See /api/v1/health.")
    data = await read_image(file, settings.max_upload_mb)
    result = await run_in_threadpool(service.predict, data)
    log.info("predict status=%s class=%s conf=%s", result.status,
             result.predicted_class.class_id if result.predicted_class else None, result.calibrated_confidence)
    return result
