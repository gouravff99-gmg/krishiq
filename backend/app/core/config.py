"""Runtime settings from environment variables (see ../../.env.example). No secrets are needed."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[3]


def _list(name: str, default: str) -> list[str]:
    return [s.strip() for s in os.getenv(name, default).split(",") if s.strip()]


@dataclass(frozen=True)
class Settings:
    model_dir: Path = field(default_factory=lambda: PROJECT_ROOT / os.getenv("KRISHIK_MODEL_DIR", "models/best_model"))
    device: str = field(default_factory=lambda: os.getenv("KRISHIK_DEVICE", "cpu"))
    max_upload_mb: float = field(default_factory=lambda: float(os.getenv("KRISHIK_MAX_UPLOAD_MB", "10")))
    cors_origins: list[str] = field(default_factory=lambda: _list("KRISHIK_CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"))
    log_level: str = field(default_factory=lambda: os.getenv("KRISHIK_LOG_LEVEL", "INFO"))


settings = Settings()
