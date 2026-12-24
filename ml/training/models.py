"""Model factory for the three benchmarked architectures (all via timm, ImageNet-pretrained)."""
from __future__ import annotations

import timm
import torch
from torch import nn

# timm weight tags. DINOv2 uses ViT-S/14: ViT-B/14 does not fit fine-tuning in 8 GB unified memory.
ARCHS = {
    "convnext": "convnext_tiny.fb_in22k_ft_in1k",
    "efficientnet": "efficientnet_b3.ra2_in1k",
    "dinov2": "vit_small_patch14_dinov2.lvd142m",
}


def build_model(arch: str, num_classes: int, img_size: int, pretrained: bool = True) -> nn.Module:
    kwargs = {"img_size": img_size} if arch == "dinov2" else {}  # interpolates DINOv2's 518px pos-embed
    return timm.create_model(ARCHS[arch], pretrained=pretrained, num_classes=num_classes, **kwargs)


def logits_and_features(model: nn.Module, x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
    """Penultimate (pooled, pre-classifier) features are reused for OOD scoring."""
    feats = model.forward_head(model.forward_features(x), pre_logits=True)
    return model.get_classifier()(feats), feats


def gradcam_target_layers(model: nn.Module, arch: str) -> list[nn.Module]:
    if arch == "convnext":
        return [model.stages[-1]]
    if arch == "efficientnet":
        return [model.conv_head]
    if arch == "dinov2":
        return [model.blocks[-1].norm1]
    raise ValueError(arch)


def device() -> torch.device:
    if torch.cuda.is_available():
        return torch.device("cuda")
    if torch.backends.mps.is_available():
        return torch.device("mps")
    return torch.device("cpu")
