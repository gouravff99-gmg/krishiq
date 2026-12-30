"""Grad-CAM heatmaps for the selected model (supporting evidence only, never proof of diagnosis).

`grid` works from the feature map of the prediction itself, so no second run and no backward pass is needed; ml/edge.py explains
why that is exact. `heatmap` is the autograd version from pytorch-grad-cam: the reference in the tests, and the fallback for
networks without a closed form. Grad-CAM++ and an earlier layer were measured and rejected (reports/evaluation/gradcam/compare.md).
"""
from __future__ import annotations

import cv2
import numpy as np
import torch
from pytorch_grad_cam import GradCAM
from pytorch_grad_cam.utils.model_targets import ClassifierOutputTarget

from ml.edge import EDGE_ARCHS, head_gradient
from ml.training.models import gradcam_target_layers

METHOD = "Grad-CAM"
EDGE_HEAT = 0.5  # above this, 71% of 620 photos from other farms were answered correctly, below it 85%; see edge_share
# one hue, from "no colour" to violet: no colour of a leaf or a lesion, so heat cannot be mistaken for rust or red rot
LOW, HIGH = np.array([196, 181, 253.0]), np.array([76, 29, 149.0])


def _vit_reshape(t: torch.Tensor, prefix: int = 1) -> torch.Tensor:
    """ViT tokens (B, 1+HW, C) -> (B, C, H, W); drops the CLS token."""
    t = t[:, prefix:, :]
    s = int(t.shape[1] ** 0.5)
    return t.reshape(t.size(0), s, s, t.size(2)).permute(0, 3, 1, 2)


def heatmap(model: torch.nn.Module, arch: str, x: torch.Tensor, class_idx: int) -> np.ndarray | None:
    """Returns a (H, W) map in [0, 1] at input resolution, or None when the explanation is unusable
    (all-zero / non-finite), so the UI shows 'unavailable' instead of a misleading picture."""
    with GradCAM(model=model, target_layers=gradcam_target_layers(model, arch),
                 reshape_transform=_vit_reshape if arch == "dinov2" else None) as cam:
        m = cam(input_tensor=x, targets=[ClassifierOutputTarget(class_idx)])[0]
    if not np.isfinite(m).all() or m.max() - m.min() < 1e-6:
        return None
    return m


def normalise(cam: np.ndarray) -> np.ndarray | None:
    """Evidence for the class only, scaled to 0..1 within this photo. None when there is nothing usable to show."""
    if not np.isfinite(cam).all():
        return None
    cam = np.maximum(cam, 0)
    span = float(cam.max() - cam.min())
    return None if span < 1e-6 else (cam - cam.min()) / span


@torch.no_grad()
def grid(model: torch.nn.Module, arch: str, fmap: torch.Tensor, class_idx: int) -> np.ndarray | None:
    """Grad-CAM as a coarse (h, w) grid for the first photo of the batch, from its last feature map (B, K, h, w)."""
    g = head_gradient(model, arch, fmap.mean((2, 3)))[0, class_idx]
    return normalise((g[:, None, None] * fmap[0]).sum(0).float().cpu().numpy())


def has_closed_form(arch: str) -> bool:
    return arch in EDGE_ARCHS


def edge_share(cam: np.ndarray) -> float:
    """Share of the heat in the outer eighth on each side, where background usually is."""
    m = cv2.resize(cam.astype(np.float32), (64, 64), interpolation=cv2.INTER_LINEAR).clip(0)
    return float(1 - m[8:-8, 8:-8].sum() / max(float(m.sum()), 1e-9))


def overlay(rgb: np.ndarray, cam: np.ndarray, opacity: float = 0.75) -> np.ndarray:
    """Colour only where the influence is: the rest of the photo keeps its natural colours."""
    cam = cv2.resize(cam.astype(np.float32), (rgb.shape[1], rgb.shape[0]), interpolation=cv2.INTER_CUBIC).clip(0, 1)[..., None]
    return np.uint8((1 - opacity * cam) * rgb + opacity * cam * (LOW + (HIGH - LOW) * cam))
