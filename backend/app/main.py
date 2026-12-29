"""KRISHIK API.  Run: uvicorn app.main:app --app-dir backend --port 8000"""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes import predict, system
from app.core.config import settings
from app.services.model_service import service

logging.basicConfig(level=settings.log_level, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("krishik")


@asynccontextmanager
async def lifespan(_: FastAPI):
    service.load()  # once per process
    yield


app = FastAPI(title="KRISHIK API", version="0.1.0", lifespan=lifespan,
              description="Sugarcane disease detection with calibrated abstention and Grad-CAM.")


@app.middleware("http")
async def unhandled(request: Request, call_next):
    # Must sit inside CORSMiddleware (added after it): a 500 without CORS headers is hidden by the
    # browser, and the UI would then report a running server as unreachable.
    try:
        return await call_next(request)
    except Exception:
        log.exception("unhandled error")  # details to server log only
        return JSONResponse(status_code=500, content={"detail": "Internal error while processing the request."})


app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_methods=["GET", "POST"],
                   allow_headers=["*"])
app.include_router(system.router, prefix="/api/v1", tags=["system"])
app.include_router(predict.router, prefix="/api/v1", tags=["prediction"])
