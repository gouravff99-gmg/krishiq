"""Builds a real (randomly initialised) model bundle so the API is tested end-to-end through the same
Predictor code that serves the trained model. Thresholds are set per test to force each outcome."""
import io
import json

import numpy as np
import pytest
import torch
from PIL import Image

CLASSES = ["healthy", "mosaic", "red_rot"]


@pytest.fixture(scope="session")
def bundle_dir(tmp_path_factory):
    from ml.training.models import build_model, logits_and_features

    d = tmp_path_factory.mktemp("bundle")
    torch.manual_seed(0)
    model = build_model("convnext", len(CLASSES), 224, pretrained=False).eval()
    torch.save(model.state_dict(), d / "model.pt")
    with torch.no_grad():
        _, f = logits_and_features(model, torch.randn(8, 3, 224, 224))
    np.savez(d / "ood_stats.npz", means=f[:3].numpy(), precision=np.eye(f.shape[1], dtype=np.float32))
    (d / "bundle.json").write_text(json.dumps({
        "arch": "convnext", "classes": CLASSES, "img_size": 224, "temperature": 1.0,
        "operating_point": {"confidence_threshold": 0.0, "ood_threshold": 1e9},
        "model_version": "convnext-test", "dataset_version": "test", "metrics": {}, "external_validated": False, "pilot": True,
    }))
    return d


@pytest.fixture()
def client(bundle_dir, monkeypatch):
    from fastapi.testclient import TestClient

    import app.core.config as config
    from app.main import app

    monkeypatch.setattr(config, "settings", config.Settings(model_dir=bundle_dir))
    import app.services.model_service as ms

    monkeypatch.setattr(ms, "settings", config.settings)
    import app.api.routes.predict as pr

    monkeypatch.setattr(pr, "settings", config.settings)
    with TestClient(app) as c:
        yield c


def image_bytes(fmt="JPEG", size=(400, 300), noise=True) -> bytes:
    rng = np.random.default_rng(1)
    arr = (rng.uniform(0, 255, (*size[::-1], 3)) if noise else np.full((*size[::-1], 3), 120)).astype(np.uint8)
    arr[..., 1] = np.maximum(arr[..., 1], 100)  # greenish
    buf = io.BytesIO()
    Image.fromarray(arr).save(buf, fmt)
    return buf.getvalue()
