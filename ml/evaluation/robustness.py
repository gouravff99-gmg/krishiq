"""Accuracy of one run on held-out photos, unchanged and re-photographed from a VIRTUAL screen (simulation, not real screens).

    python -m ml.evaluation.robustness --arch convnext [--run <run_id>] [--split external] [--n 300]

Goes through the same quality check, limits and decision as the app. Intervals are 95 % Wilson intervals.
"""
from __future__ import annotations

import argparse
import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
import torch

from ml.data_preprocessing.screen import rephotograph
from ml.data_preprocessing.transforms import eval_transform, load_rgb
from ml.paths import PROCESSED, ROOT
from ml.uncertainty import calibration as cal
from ml.uncertainty.quality import assess


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if not n:
        return 0.0, 1.0
    p, d = k / n, 1 + z * z / n
    mid, half = (p + z * z / (2 * n)) / d, z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return float(max(0, mid - half)), float(min(1, mid + half))


def prepare(job: tuple[str, int | None, int, bool]) -> tuple[np.ndarray, bool]:
    path, seed, size, hard = job
    rgb = load_rgb(path)
    if seed is not None:
        rgb = rephotograph(rgb, seed, hard)
    return eval_transform(size)(image=rgb)["image"].numpy(), assess(rgb).ok


def summary(y: np.ndarray, probs: np.ndarray, cane: np.ndarray, ok: np.ndarray, op: dict, classes: list[str]) -> dict:
    pred, conf = probs.argmax(1), probs.max(1)
    hit = pred == y
    sure = ok & (cane >= op["sugarcane_threshold"]) & (conf >= op["confidence_threshold"])
    out = {"n": len(y), "accuracy": float(hit.mean()), "accuracy_95ci": wilson(int(hit.sum()), len(y)),
           "unusable": float((~ok).mean()), "refused_not_sugarcane": float((ok & (cane < op["sugarcane_threshold"])).mean()),
           "confident": float(sure.mean()), "confident_right": float(hit[sure].mean()) if sure.any() else None,
           "ece": cal.ece(probs, y), "recall": {}}
    for c in sorted(set(y)):
        m = y == c
        out["recall"][classes[c]] = {"n": int(m.sum()), "recall": float(hit[m].mean()), "95ci": wilson(int(hit[m].sum()), int(m.sum()))}
    return out


@torch.no_grad()
def run_model(model, x: np.ndarray, dev) -> tuple[np.ndarray, np.ndarray]:
    out = torch.cat([model(torch.from_numpy(x[i:i + 32]).to(dev)).float().cpu() for i in range(0, len(x), 32)])
    return out[:, :-1].numpy(), torch.sigmoid(out[:, -1]).numpy()


def score(model, dev, size: int, paths: list[str], y: np.ndarray, screen: str | None, t: float, op: dict, classes: list[str], pool) -> dict:
    jobs = [(p, 1000 + i if screen else None, size, screen == "hard") for i, p in enumerate(paths)]
    xs, ok = zip(*pool.map(prepare, jobs, chunksize=8))
    logits, cane = run_model(model, np.stack(xs), dev)
    return summary(y, cal.probabilities(logits, t, op.get("multi", False)), cane, np.array(ok), op, classes)


def main() -> None:
    from ml.evaluation.evaluate import load_run
    from ml.training.models import device

    ap = argparse.ArgumentParser()
    ap.add_argument("--arch", required=True)
    ap.add_argument("--run")
    ap.add_argument("--split", default="external")
    ap.add_argument("--n", type=int, default=300)
    a = ap.parse_args()
    model, meta, run_dir, _ = load_run(a.arch, a.run)
    ev = json.loads((run_dir / "eval.json").read_text(encoding="utf-8"))
    classes, dev = meta["classes"], device()
    model.to(dev)
    df = pd.read_csv(PROCESSED / "splits.csv")
    df = df[(df.split == a.split) & df.label.isin(classes)]
    df = df.sample(min(a.n, len(df)), random_state=42)
    paths, y = [str(ROOT / p) for p in df.path], df.label.map(classes.index).to_numpy()
    res = {}
    with ProcessPoolExecutor(4) as pool:
        for name, screen in (("original", None), ("simulated_screen_easy", "easy"), ("simulated_screen_hard", "hard")):
            res[name] = r = score(model, dev, meta["img_size"], paths, y, screen, ev["temperature"], ev["operating_point"], classes, pool)
            print(name, json.dumps({k: v for k, v in r.items() if k != "recall"}))
            print("   recall", {c: (round(v["recall"], 2), v["n"]) for c, v in r["recall"].items()})
    (run_dir / f"robustness_{a.split}.json").write_text(json.dumps(res, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
