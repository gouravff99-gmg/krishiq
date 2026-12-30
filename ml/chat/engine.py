"""Understands a farmer's question in Kannada, Hindi or English and picks an answer from knowledge.yaml.

Twin of android-app/.../chat/ChatEngine.kt; ChatEngineTest compares both on the same questions.
Text -> hashed letter groups, words and word pairs -> two linear classifiers: which disease (topic) and what is asked (ask).
"""
from __future__ import annotations

import unicodedata

import numpy as np

DIM = 8192
SIZES = (2, 3, 4)
WORD = 4  # a whole word counts as much as four letter groups


def normalise(text: str) -> str:
    """Lower case, letters and digits of any script, single spaces, a space at both ends."""
    t = unicodedata.normalize("NFC", text.lower())
    kept = "".join(c if unicodedata.category(c)[0] in "LMN" else "" if unicodedata.category(c) == "Cf" else " " for c in t)
    return " " + " ".join(kept.split()) + " "


def bucket(gram: str) -> int:
    """FNV-1a over UTF-16 units: the same number in Kotlin."""
    h = 2166136261
    for i in range(0, len(b := gram.encode("utf-16-le")), 2):
        h = ((h ^ (b[i] | b[i + 1] << 8)) * 16777619) & 0xFFFFFFFF
    return h % DIM


def features(text: str) -> np.ndarray:
    t, v = normalise(text), np.zeros(DIM, np.float32)
    for n in SIZES:
        for i in range(len(t) - n + 1):
            v[bucket(t[i:i + n])] += 1
    words = t.split()
    for i, w in enumerate(words):
        v[bucket("#" + w)] += WORD
        if i:
            v[bucket("#" + words[i - 1] + " " + w)] += WORD
    v = np.sqrt(v)
    norm = float(np.linalg.norm(v))
    return v / norm if norm else v


def softmax(z: np.ndarray) -> np.ndarray:
    e = np.exp(z - z.max(-1, keepdims=True))
    return e / e.sum(-1, keepdims=True)
