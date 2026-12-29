"""Self-contained deployment graph: everything the phone needs is computed inside the ONNX model.

Outputs for a (B, 3, S, S) normalised input:
  logits     (B, C)        raw classifier output
  probs      (B, C)        temperature-calibrated softmax
  ood_score  (B,)          min squared Mahalanobis distance (same maths as ml.uncertainty.ood.score)
  cams       (B, C, h, w)  un-rectified Grad-CAM map per class

ONNX Runtime Mobile cannot run autograd, so Grad-CAM's channel weights (the gradient of each logit with
respect to the last feature map) are written out in closed form. This is exact, not an approximation:
after the last feature map every supported network is global average pooling + a small head.
"""
from __future__ import annotations

import numpy as np
import torch
from torch import nn

EDGE_ARCHS = ("mobilenetv3", "efficientnet_b0", "efficientnet", "convnext")


def head_gradient(model: nn.Module, arch: str, pooled: torch.Tensor) -> torch.Tensor:
    """d logits / d pooled features, shape (B, C, K)."""
    w = model.get_classifier().weight
    if arch in ("efficientnet", "efficientnet_b0"):
        return w[None].expand(pooled.shape[0], -1, -1)
    if arch == "mobilenetv3":  # pool -> 1x1 conv -> hard-swish -> linear
        z = model.conv_head(pooled[..., None, None]).flatten(1)
        slope = torch.where(z >= 3, torch.ones_like(z), torch.where(z <= -3, torch.zeros_like(z), (2 * z + 3) / 6))
        return (w[None] * slope[:, None]) @ model.conv_head.weight.flatten(1)
    if arch == "convnext":  # pool -> LayerNorm -> linear
        norm = model.head.norm
        mu = pooled.mean(1, keepdim=True)
        s = (((pooled - mu) ** 2).mean(1, keepdim=True) + norm.eps).sqrt()
        xh = (pooled - mu) / s
        v = w * norm.weight
        g = (v - v.mean(1, keepdim=True))[None] - ((v[None] * xh[:, None]).mean(2, keepdim=True)) * xh[:, None]
        return g / s[:, None]
    raise ValueError(f"no closed-form Grad-CAM for {arch}")


class EdgeModel(nn.Module):
    def __init__(self, model: nn.Module, arch: str, temperature: float, ood_stats: dict):
        super().__init__()
        self.m, self.arch, self.t = model, arch, temperature
        self.register_buffer("means", torch.from_numpy(np.asarray(ood_stats["means"], np.float32)))
        self.register_buffer("precision", torch.from_numpy(np.asarray(ood_stats["precision"], np.float32)))

    def forward(self, x: torch.Tensor):
        fmap = self.m.forward_features(x)
        feats = self.m.forward_head(fmap, pre_logits=True)
        logits = self.m.get_classifier()(feats)
        f = feats / feats.norm(dim=1, keepdim=True).clamp(min=1e-12)
        d = f[:, None] - self.means[None]
        ood = ((d @ self.precision) * d).sum(2).min(1).values
        g = head_gradient(self.m, self.arch, fmap.mean((2, 3)))
        cams = (g @ fmap.flatten(2)).reshape(x.shape[0], -1, fmap.shape[2], fmap.shape[3])
        return logits, torch.softmax(logits / self.t, 1), ood, cams
