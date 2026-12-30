"""Two deliberately different imitations of "a photo of a photo on a screen".

* `ScreenAugment` is cheap and runs in training: moire is drawn as interfering waves.
* `rephotograph` is used only for TESTING: it builds the red/green/blue stripes of a display and lets a tilted virtual camera
  sample them, so moire appears by itself. Testing with the training imitation would only show that it was memorised.

Neither replaces photos of real screens (ml/evaluation/screen_test.py).
"""
from __future__ import annotations

import albumentations as A
import cv2
import numpy as np


def _glare(h: int, w: int, rng: np.random.Generator) -> np.ndarray:
    """Soft bright spot in 0..1."""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    cy, cx = rng.uniform(0, h), rng.uniform(0, w)
    sy, sx = rng.uniform(0.1, 0.4) * h, rng.uniform(0.1, 0.4) * w
    return np.exp(-(((y - cy) / sy) ** 2 + ((x - cx) / sx) ** 2))


def screen_waves(img: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """Training imitation on an already resized RGB image: coloured moire, lifted blacks, colour cast, glare."""
    h, w = img.shape[:2]
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    out = img.astype(np.float32) / 255
    angle, period, strength = rng.uniform(0, np.pi), rng.uniform(3, 40), rng.uniform(0.02, 0.12)
    for c in range(3):
        a = angle + rng.normal(0, 0.05)
        bend = rng.uniform(-3, 3) * np.sin(2 * np.pi * (x if c % 2 else y) / max(h, w))
        out[..., c] *= 1 + strength * np.sin(2 * np.pi * (x * np.cos(a) + y * np.sin(a)) / period + bend + c * 2 * np.pi / 3)
    out = out * rng.uniform(0.9, 1.05, 3).astype(np.float32)
    black = rng.uniform(0, 0.10)  # a lit screen in a lit room has no true black
    out = black + (1 - black) * out
    if rng.random() < 0.5:
        out += rng.uniform(0.05, 0.35) * _glare(h, w, rng)[..., None]
    return (out.clip(0, 1) * 255).astype(np.uint8)


class ScreenAugment(A.ImageOnlyTransform):
    """Half of the time the picture also shrinks to 50-95 % of the frame, on a dark display in a plain room."""

    def apply(self, img: np.ndarray, seed: int = 0, **_) -> np.ndarray:
        rng = np.random.default_rng(seed)
        out = screen_waves(img, rng)
        if rng.random() < 0.5:
            h, w = img.shape[:2]
            k = rng.uniform(0.5, 0.95)
            sh, sw = round(h * k), round(w * k)
            top, left, b = int(rng.integers(0, h - sh + 1)), int(rng.integers(0, w - sw + 1)), round(0.03 * h)
            room = np.full_like(img, rng.integers(10, 200, 3))
            room[max(0, top - b):top + sh + b, max(0, left - b):left + sw + b] = rng.integers(0, 60)
            room[top:top + sh, left:left + sw] = cv2.resize(out, (sw, sh), interpolation=cv2.INTER_AREA)
            out = room
        return out

    def get_params(self) -> dict:
        return {"seed": self.py_random.randrange(2**32)}

    def get_transform_init_args_names(self) -> tuple[str, ...]:
        return ()


def _in_room(photo: np.ndarray, bezel: float, rng: np.random.Generator) -> np.ndarray:
    """Put the photographed picture on a dark display in front of a plain, unevenly lit wall or desk."""
    h, w = photo.shape[:2]
    fill = rng.uniform(0.45, 0.8)
    H, W = round(h / fill), round(w / fill)
    top, left = int(rng.uniform(0.2, 0.8) * (H - h)), int(rng.uniform(0.2, 0.8) * (W - w))
    wall = rng.uniform(0.05, 0.5, 3).astype(np.float32) * np.linspace(rng.uniform(0.5, 1), 1, W, dtype=np.float32)[None, :, None]
    room = np.repeat(wall, H, 0)
    b = round(0.04 * max(h, w))
    room[max(0, top - b):top + h + b, max(0, left - b):left + w + b] = bezel
    room[top:top + h, left:left + w] = photo
    return room


def rephotograph(rgb: np.ndarray, seed: int, hard: bool = False, screen_px: int = 640) -> np.ndarray:
    """Test imitation: show `rgb` on an LCD or OLED and photograph it, slightly tilted, with glare, noise and JPEG.

    Easy: the picture fills the frame and the camera is sharper than the screen. Hard: one camera pixel per screen pixel or so
    (visible moire), stronger tilt, and the picture fills only 45-80 % of the frame, with bezel and room around it."""
    rng = np.random.default_rng(seed)
    camera_px = round(screen_px * rng.uniform(0.8, 1.35)) if hard else 1000
    k = screen_px / max(rgb.shape[:2])
    shown = cv2.resize(rgb, (round(rgb.shape[1] * k), round(rgb.shape[0] * k)), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)
    light = (shown.astype(np.float32) / 255) ** 2.2 * rng.uniform(0.45, 1.0)  # brightness setting of the screen
    # every screen pixel becomes 3x3 cells: one column per colour, the last row partly dark
    grid = np.repeat(np.repeat(light, 3, 0), 3, 1)
    leak = rng.uniform(0.15, 0.5)
    mask = np.full((3, 3, 3), leak, np.float32)
    for c in range(3):
        mask[:, c, c if rng.random() < 0.9 else 2 - c] = 1
    mask[2] *= rng.uniform(0.4, 0.9)
    mask /= mask.mean((0, 1))
    grid *= np.tile(mask, (light.shape[0], light.shape[1], 1))

    h, w = grid.shape[:2]
    s = camera_px / max(h, w)
    ch, cw = round(h * s), round(w * s)
    j = 0.14 if hard else 0.07
    src = np.float32([[0, 0], [w, 0], [w, h], [0, h]])
    dst = np.float32([[cw * (x + rng.uniform(-j, j)), ch * (y + rng.uniform(-j, j))] for x, y in ((0, 0), (1, 0), (1, 1), (0, 1))])
    grid = cv2.GaussianBlur(grid, (0, 0), rng.uniform(0.3, 0.8) if hard else rng.uniform(0.8, 1.6))  # lens
    bezel = float(rng.uniform(0.01, 0.05))
    photo = cv2.warpPerspective(grid, cv2.getPerspectiveTransform(src, dst), (cw, ch), flags=cv2.INTER_LINEAR, borderValue=(bezel,) * 3)
    if hard:
        photo = _in_room(photo, bezel, rng)
        ch, cw = photo.shape[:2]
    photo *= rng.uniform(0.85, 1.15, 3).astype(np.float32)  # white balance
    photo += rng.uniform(0.0, 0.04)  # room light on the glass
    if rng.random() < 0.6:
        photo += rng.uniform(0.05, 0.4) * _glare(ch, cw, rng)[..., None]
    photo *= rng.uniform(0.35, 0.55) / max(float(photo.mean()), 1e-3) * 0.5  # automatic exposure
    photo = photo.clip(0, 1) ** (1 / 2.2)
    if rng.random() < 0.3:
        photo = cv2.GaussianBlur(photo, (0, 0), rng.uniform(0.6, 1.8))  # imperfect focus
    photo += rng.normal(0, rng.uniform(0.004, 0.02), photo.shape).astype(np.float32)
    out = (photo.clip(0, 1) * 255).astype(np.uint8)
    _, buf = cv2.imencode(".jpg", out[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, int(rng.integers(60, 95))])
    return cv2.imdecode(buf, cv2.IMREAD_COLOR)[..., ::-1].copy()
