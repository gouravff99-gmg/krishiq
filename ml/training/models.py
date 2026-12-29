"""Model factory (all via timm, ImageNet-pretrained).

Every network has two heads on one backbone: C disease outputs (softmax) and, as the last output, one
sugarcane / not-sugarcane logit (sigmoid). They are trained with separate losses and decided separately.
The V1 edge benchmark is mobilenetv3 / efficientnet_b0 / convnext; efficientnet (B3) and dinov2 remain usable.
"""
from __future__ import annotations

import timm
import torch
from torch import nn

# timm weight tags. DINOv2 uses ViT-S/14: ViT-B/14 does not fit fine-tuning in 8 GB unified memory.
ARCHS = {
    "mobilenetv3": "mobilenetv3_large_100.ra_in1k",
    "efficientnet_b0": "efficientnet_b0.ra_in1k",
    "convnext": "convnext_tiny.fb_in22k_ft_in1k",
    "efficientnet": "efficientnet_b3.ra2_in1k",
    "dinov2": "vit_small_patch14_dinov2.lvd142m",
}


class _ContiguousGrad(torch.autograd.Function):
    """Identity in forward; makes grad_output contiguous before an MPS Conv2d backward.

    PyTorch 2.5's MPS depthwise-conv backward raises
    'view size is not compatible with input tensor's size and stride' when the upstream
    op (timm's channels-last permute + LayerNorm) sends a non-contiguous gradient.
    """

    @staticmethod
    def forward(ctx, x: torch.Tensor) -> torch.Tensor:
        return x.clone(memory_format=torch.contiguous_format)

    @staticmethod
    def backward(ctx, g: torch.Tensor) -> torch.Tensor:
        return g.contiguous()


def _mps_conv_guard(model: nn.Module) -> nn.Module:
    """Ensure contiguous Conv2d inputs and gradients on MPS (PyTorch 2.5 backward bug)."""
    if device().type != "mps":
        return model
    for mod in model.modules():
        if isinstance(mod, nn.Conv2d):
            fwd = mod.forward

            def guarded(x, _fwd=fwd):
                return _ContiguousGrad.apply(_fwd(x if x.is_contiguous() else x.contiguous()))

            mod.forward = guarded
    return model


def build_model(arch: str, num_classes: int, img_size: int, pretrained: bool = True) -> nn.Module:
    kwargs = {"img_size": img_size} if arch == "dinov2" else {}  # interpolates DINOv2's 518px pos-embed
    model = timm.create_model(ARCHS[arch], pretrained=pretrained, num_classes=num_classes + 1, **kwargs)  # + domain
    return _mps_conv_guard(model)


def logits_and_features(model: nn.Module, x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor]:
    """Disease logits (B, C), sugarcane logit (B,) and penultimate features."""
    feats = model.forward_head(model.forward_features(x), pre_logits=True)
    out = model.get_classifier()(feats)
    return out[:, :-1], out[:, -1], feats


def gradcam_target_layers(model: nn.Module, arch: str) -> list[nn.Module]:
    if arch == "convnext":
        return [model.stages[-1]]
    if arch in ("efficientnet", "efficientnet_b0"):
        return [model.bn2]  # last spatial map (norm + activation), right before pooling
    if arch == "mobilenetv3":
        return [model.blocks[-1]]  # conv_head sits after pooling here, so it has no spatial map
    if arch == "dinov2":
        return [model.blocks[-1].norm1]
    raise ValueError(arch)


def device() -> torch.device:
    if torch.cuda.is_available():
        return torch.device("cuda")
    if torch.xpu.is_available():  # Intel Arc; needs the XPU build of PyTorch
        return torch.device("xpu")
    if torch.backends.mps.is_available():
        return torch.device("mps")
    return torch.device("cpu")
