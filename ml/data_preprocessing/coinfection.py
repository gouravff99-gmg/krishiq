"""Leaves with more than one condition, made from single-label training photos.

Outside the training farms, red rot leaves usually carry rust-like spots as well (documentation/RED_ROT_ANALYSIS.md), but the
sources give one label per photo and their red rot leaves are mostly clean. Two imitations close that gap:
  add_spots  dark elongated spots on the green blade, along the leaf. The first label stays true; whether the spots are
             "rust" is left open (the caller masks that class out of the loss), because painted spots are not rust.
  join       a rectangle of a second photo pasted into the first: both labels are true.
"""
from __future__ import annotations

import cv2
import numpy as np


def leaf_angle(gray: np.ndarray) -> float:
    """Dominant line direction in degrees, from the structure tensor: spots and veins run along the leaf."""
    gx, gy = cv2.Sobel(gray, cv2.CV_32F, 1, 0), cv2.Sobel(gray, cv2.CV_32F, 0, 1)
    return float(np.degrees(0.5 * np.arctan2(2 * (gx * gy).sum(), (gx * gx - gy * gy).sum())) + 90)


def add_spots(rgb: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    h, w = rgb.shape[:2]
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
    green = ((hsv[..., 0] > 28) & (hsv[..., 0] < 95) & (hsv[..., 1] > 35) & (hsv[..., 2] > 50)).astype(np.uint8)
    green = cv2.erode(green, np.ones((5, 5), np.uint8))
    ys, xs = np.nonzero(green)
    if len(ys) < 0.05 * h * w:  # no green blade to put spots on
        return rgb
    angle, side = leaf_angle(cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)), max(h, w)
    core, halo = np.zeros((h, w), np.uint8), np.zeros((h, w), np.uint8)
    size = rng.uniform(0.0008, 0.003) * side
    for i in rng.integers(0, len(ys), int(rng.integers(30, 420))):
        a = max(0.6, size * rng.lognormal(0, 0.6))
        axes = (round(8 * a * rng.uniform(1.3, 4.5)), round(8 * a))  # eighths of a pixel (shift=3)
        at, turn = (int(xs[i]) * 8, int(ys[i]) * 8), angle + rng.normal(0, 8)
        cv2.ellipse(halo, at, (axes[0] + 8, axes[1] + 8), turn, 0, 360, 255, -1, cv2.LINE_AA, 3)
        cv2.ellipse(core, at, axes, turn, 0, 360, 255, -1, cv2.LINE_AA, 3)
    out = rgb.astype(np.float32)
    light = out.mean(2, keepdims=True) / 110  # spots follow light and shade
    colours = (np.array([165, 160, 70]) + rng.normal(0, 15, 3), np.array([110, 55, 35]) + rng.normal(0, 18, 3))
    for mask, colour, strength in zip((halo, core), colours, (rng.uniform(0, 0.4), rng.uniform(0.5, 0.95)), strict=True):
        m = cv2.GaussianBlur(mask * green, (3, 3), 0)[..., None] / 255 * strength
        out = out * (1 - m) + np.clip(colour * light, 0, 255) * m
    return out.clip(0, 255).astype(np.uint8)


def join(a, b, rng: np.random.Generator):
    """CutMix (Yun et al. 2019) for (C, H, W) arrays: a rectangle covering 35-55 % of `a` comes from the same place in `b`."""
    _, h, w = a.shape
    share, ratio = rng.uniform(0.35, 0.55), rng.uniform(0.7, 1.4)
    rh, rw = min(h, int(h * np.sqrt(share * ratio))), min(w, int(w * np.sqrt(share / ratio)))
    y, x = int(rng.integers(0, h - rh + 1)), int(rng.integers(0, w - rw + 1))
    out = a.clone() if hasattr(a, "clone") else a.copy()
    out[:, y:y + rh, x:x + rw] = b[:, y:y + rh, x:x + rw]
    return out
