"""Grad-CAM heatmaps for the selected model (supporting evidence only, never proof of diagnosis)."""
from __future__ import annotations

import cv2
import numpy as np
import torch
from pytorch_grad_cam import GradCAM
from pytorch_grad_cam.utils.model_targets import ClassifierOutputTarget

from ml.training.models import gradcam_target_layers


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


def overlay(rgb: np.ndarray, cam: np.ndarray, alpha: float = 0.45) -> np.ndarray:
    cam = cv2.resize(cam, (rgb.shape[1], rgb.shape[0]), interpolation=cv2.INTER_LINEAR)
    color = cv2.cvtColor(cv2.applyColorMap(np.uint8(255 * cam), cv2.COLORMAP_JET), cv2.COLOR_BGR2RGB)
    return np.uint8((1 - alpha) * rgb + alpha * color)
