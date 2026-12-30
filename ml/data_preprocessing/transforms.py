"""Albumentations pipelines.

Training augmentation imitates real phone captures in a field: exposure, contrast, white-balance
drift, mild defocus/motion blur, sensor noise, low resolution, JPEG re-encoding, framing, viewing angle, any
orientation, and photos of a screen. The ranges cover the
conditions under which the first model failed (reports/evaluation/rejection_diagnosis.md). Hue is deliberately NOT
rotated: chlorosis (yellow), rust (brown/orange) and red rot (red) are colour-defined symptoms.
Evaluation squashes the whole image to the input size instead of centre-cropping, so lesions near
the border are never cut away.
"""
from __future__ import annotations

import albumentations as A
import cv2
import numpy as np
from albumentations.pytorch import ToTensorV2

from ml.data_preprocessing.screen import ScreenAugment

MEAN = (0.485, 0.456, 0.406)
STD = (0.229, 0.224, 0.225)


def train_transform(size: int, seed: int | None = None) -> A.Compose:
    return A.Compose(
        [
            A.RandomResizedCrop(size=(size, size), scale=(0.35, 1.0), ratio=(0.6, 1.67)),
            A.HorizontalFlip(),
            A.VerticalFlip(p=0.2),
            A.RandomRotate90(p=0.3),
            A.Affine(rotate=(-35, 35), border_mode=cv2.BORDER_REFLECT_101, p=0.5),
            A.Perspective(scale=(0.03, 0.10), p=0.3),
            A.RandomBrightnessContrast(brightness_limit=0.25, contrast_limit=0.25, p=0.8),
            A.RandomGamma(gamma_limit=(80, 120), p=0.3),
            # white balance drift: independent small per-channel gain, not a hue rotation
            A.RGBShift(r_shift_limit=25, g_shift_limit=10, b_shift_limit=25, p=0.5),
            A.OneOf([A.GaussianBlur(blur_limit=(3, 5)), A.MotionBlur(blur_limit=(3, 5))], p=0.2),
            ScreenAugment(p=0.25),
            A.Downscale(scale_range=(0.5, 0.9), p=0.15),
            A.GaussNoise(var_limit=(5.0, 80.0), p=0.2),
            A.ImageCompression(quality_range=(55, 95), p=0.3),
            A.Normalize(MEAN, STD),
            ToTensorV2(),
        ],
        seed=seed,
    )


def eval_transform(size: int) -> A.Compose:
    return A.Compose([A.Resize(size, size, interpolation=cv2.INTER_AREA), A.Normalize(MEAN, STD), ToTensorV2()])


def load_rgb(path: str) -> np.ndarray:
    img = cv2.imread(path, cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError(f"unreadable image: {path}")
    return cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
