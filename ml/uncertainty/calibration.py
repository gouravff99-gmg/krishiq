"""Confidence calibration and selective-prediction analysis (numpy only, no torch at inference)."""
from __future__ import annotations

import numpy as np
from scipy.optimize import minimize_scalar


def softmax(logits: np.ndarray, t: float = 1.0) -> np.ndarray:
    z = logits / t
    z = z - z.max(1, keepdims=True)
    e = np.exp(z)
    return e / e.sum(1, keepdims=True)


def probabilities(logits: np.ndarray, t: float = 1.0, multi: bool = False) -> np.ndarray:
    """Confidence per class. multi: one yes/no per condition, so several can be high at once and they need not add up to 1."""
    return 1 / (1 + np.exp(-np.clip(logits / t, -60, 60))) if multi else softmax(logits, t)


def nll(logits: np.ndarray, y: np.ndarray, t: float, weights: np.ndarray | None = None) -> float:
    p = softmax(logits, t)
    return float(-np.average(np.log(np.clip(p[np.arange(len(y)), y], 1e-12, None)), weights=weights))


def fit_temperature(logits: np.ndarray, y: np.ndarray, multi: bool = False, weights: np.ndarray | None = None) -> float:
    """Temperature scaling (Guo et al. 2017): one scalar fitted by NLL on the validation split.
    multi: fitted so that the confidence of the leading condition says how often it is right."""
    if multi:
        top, hit = logits.max(1), logits.argmax(1) == y

        def loss(t: float) -> float:
            p = np.clip(probabilities(top, t, True), 1e-12, 1 - 1e-12)
            return float(-np.average(np.where(hit, np.log(p), np.log(1 - p)), weights=weights))

        return float(minimize_scalar(loss, bounds=(0.05, 20.0), method="bounded").x)
    return float(minimize_scalar(lambda t: nll(logits, y, t, weights), bounds=(0.05, 20.0), method="bounded").x)


def ece(probs: np.ndarray, y: np.ndarray, bins: int = 15) -> float:
    conf, pred = probs.max(1), probs.argmax(1)
    edges = np.linspace(0, 1, bins + 1)
    total = 0.0
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (conf > lo) & (conf <= hi)
        if m.any():
            total += m.mean() * abs((pred[m] == y[m]).mean() - conf[m].mean())
    return float(total)


def risk_coverage(conf: np.ndarray, correct: np.ndarray) -> tuple[np.ndarray, np.ndarray, float]:
    """Coverage/selective-risk curve when abstaining on the least confident first, plus AURC."""
    order = np.argsort(-conf)
    errs = np.cumsum(~correct[order])
    n = np.arange(1, len(conf) + 1)
    coverage, risk = n / len(conf), errs / n
    return coverage, risk, float(risk.mean())


def domain_threshold(sugarcane_probs: np.ndarray, max_lost: float) -> float:
    """Photos scoring below this are refused as "not sugarcane". At most `max_lost` of the given sugarcane photos may
    fall below it, and never a photo the detector itself finds more likely sugarcane than not (0.5)."""
    return float(min(0.5, np.quantile(sugarcane_probs, max_lost)))


def limits(op: dict, n: int) -> np.ndarray:
    """Confidence each class needs for a reliable answer. Above 1: never reliable, because it was only ever seen on one farm."""
    return np.asarray(op.get("class_limits") or [op["confidence_threshold"]] * n, float)


def threshold_for_risk(conf: np.ndarray, correct: np.ndarray, target_risk: float, weights: np.ndarray | None = None) -> tuple[float, float, float]:
    """Smallest confidence threshold whose accepted set has selective risk <= target (max coverage).
    weights: how much each photo counts, e.g. so that every farm counts the same.
    Returns (threshold, coverage, achieved_risk). Falls back to the most confident sample's score."""
    order = np.argsort(-conf)
    c, ok = conf[order], correct[order]
    w = np.ones(len(c)) if weights is None else weights[order]
    risk = np.cumsum(w * ~ok) / np.cumsum(w)
    feasible = np.nonzero(risk <= target_risk)[0]
    k = feasible.max() if len(feasible) else 0
    return float(c[k]), float((k + 1) / len(c)), float(risk[k])
