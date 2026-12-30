"""Out-of-distribution scoring on penultimate features. EVALUATION ONLY since V1.1: as a gate it refused genuine
sugarcane photographed differently from the training set (documentation/CALIBRATION_AND_OOD_REPORT.md).

Calibrated softmax says how sure the model is *among the supported classes*; it says nothing about
whether the image belongs to that world at all. We therefore also score the distance of the image's
feature vector to the training distribution (class-conditional Gaussians, shared covariance:
Lee et al. 2018, "Mahalanobis"). Larger score = more unusual. The rejection threshold is chosen on
the *validation* split so that a fixed fraction (e.g. 95%) of in-distribution images pass.
"""
from __future__ import annotations

import numpy as np
from sklearn.metrics import roc_auc_score


def fit(features: np.ndarray, labels: np.ndarray, n_classes: int, shrinkage: float = 1e-3) -> dict:
    f = l2n(features)
    means = np.stack([f[labels == c].mean(0) for c in range(n_classes)])
    centered = f - means[labels]
    cov = centered.T @ centered / len(f)
    cov += shrinkage * np.trace(cov) / cov.shape[0] * np.eye(cov.shape[0])
    return {"means": means.astype(np.float32), "precision": np.linalg.inv(cov).astype(np.float32)}


def l2n(f: np.ndarray) -> np.ndarray:
    return f / np.linalg.norm(f, axis=1, keepdims=True).clip(1e-12)


def score(features: np.ndarray, stats: dict) -> np.ndarray:
    """Min over classes of squared Mahalanobis distance (higher = more out-of-distribution)."""
    f = l2n(features.astype(np.float32))
    d = f[:, None, :] - stats["means"][None]
    m = np.einsum("nkd,de,nke->nk", d, stats["precision"], d)
    return m.min(1)


def threshold_at_tpr(id_scores: np.ndarray, tpr: float = 0.95) -> float:
    return float(np.quantile(id_scores, tpr))


def auroc(id_scores: np.ndarray, ood_scores: np.ndarray) -> float:
    y = np.r_[np.zeros(len(id_scores)), np.ones(len(ood_scores))]
    return float(roc_auc_score(y, np.r_[id_scores, ood_scores]))
