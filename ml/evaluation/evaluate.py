"""Evaluate one trained architecture on every split, under identical conditions.

    python -m ml.evaluation.evaluate --arch convnext [--run <run_id>]

* Temperature, confidence threshold and OOD threshold are fitted on VALIDATION only.
* Internal test and external test are scored with those frozen settings.
* Writes experiments/<arch>/runs/<run>/eval.json (+ preds_<split>.npz with logits/features).
"""
from __future__ import annotations

import argparse
import json
import time

import numpy as np
import pandas as pd
import torch
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score, precision_score, recall_score
from torch.utils.data import DataLoader

from ml.data_preprocessing.dataset import ManifestDataset
from ml.data_preprocessing.transforms import eval_transform
from ml.paths import EXPERIMENTS, PROCESSED
from ml.training.models import build_model, device, logits_and_features
from ml.uncertainty import calibration as cal
from ml.uncertainty import ood

TARGET_RISK = 0.02  # accept a prediction as "reliable" only where validation error rate is <= 2%
OOD_TPR = 0.95      # 95% of in-distribution validation images must pass the OOD gate


def load_run(arch: str, run: str | None):
    run = run or (EXPERIMENTS / arch / "LATEST").read_text(encoding="utf-8").strip()
    ckpt = torch.load(EXPERIMENTS / arch / "runs" / run / "best.pt", map_location="cpu", weights_only=True)
    meta = ckpt["meta"]
    model = build_model(arch, len(meta["classes"]), meta["img_size"], pretrained=False)
    model.load_state_dict(ckpt["state_dict"])
    return model.eval(), meta, EXPERIMENTS / arch / "runs" / run, ckpt["epoch"]


@torch.no_grad()
def infer(model, df: pd.DataFrame, classes, size: int, dev) -> dict:
    loader = DataLoader(ManifestDataset(df, classes, eval_transform(size)), 32, num_workers=0)
    L, F, Y = [], [], []
    for x, y in loader:
        logit, feat = logits_and_features(model, x.to(dev))
        L.append(logit.float().cpu()), F.append(feat.float().cpu()), Y.append(y)
    return {"logits": torch.cat(L).numpy(), "features": torch.cat(F).numpy(), "labels": torch.cat(Y).numpy()}


def metrics(p: dict, classes: list[str], t: float) -> dict:
    keep = p["labels"] >= 0
    y, logits = p["labels"][keep], p["logits"][keep]
    probs = cal.softmax(logits, t)
    pred = probs.argmax(1)
    present = sorted(set(y) | set(pred))
    names = [classes[i] for i in present]
    _, _, aurc = cal.risk_coverage(probs.max(1), pred == y)
    return {
        "n": int(len(y)),
        "accuracy": float(accuracy_score(y, pred)),
        "macro_f1": float(f1_score(y, pred, average="macro", labels=present)),
        "macro_precision": float(precision_score(y, pred, average="macro", labels=present, zero_division=0)),
        "macro_recall": float(recall_score(y, pred, average="macro", labels=present, zero_division=0)),
        "weighted_f1": float(f1_score(y, pred, average="weighted", labels=present)),
        "ece_raw": cal.ece(cal.softmax(logits), y),
        "ece_calibrated": cal.ece(probs, y),
        "nll_raw": cal.nll(logits, y, 1.0),
        "nll_calibrated": cal.nll(logits, y, t),
        "aurc": aurc,
        "labels_present": names,
        "confusion_matrix": confusion_matrix(y, pred, labels=present).tolist(),
        "report": classification_report(y, pred, labels=present, target_names=names, output_dict=True, zero_division=0),
    }


def latency_ms(model, size: int, dev, runs: int = 30) -> float:
    x = torch.randn(1, 3, size, size, device=dev)
    for _ in range(5):
        model(x)
    if dev.type == "mps":
        torch.mps.synchronize()
    t = time.perf_counter()
    for _ in range(runs):
        model(x)
    if dev.type == "mps":
        torch.mps.synchronize()
    elif dev.type == "cuda":
        torch.cuda.synchronize()
    return (time.perf_counter() - t) / runs * 1000


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--arch", required=True)
    ap.add_argument("--run")
    args = ap.parse_args()
    model, meta, run_dir, epoch = load_run(args.arch, args.run)
    classes, size, dev = meta["classes"], meta["img_size"], device()
    model.to(dev)

    splits = pd.read_csv(PROCESSED / "splits.csv")
    preds = {}
    for name, df in splits.groupby("split"):
        preds[name] = infer(model, df.reset_index(drop=True), classes, size, dev)
        np.savez_compressed(run_dir / f"preds_{name}.npz", **preds[name])
        print(f"{name}: {len(df)} images")

    val = preds["validation"]
    t = cal.fit_temperature(val["logits"], val["labels"])
    vp = cal.softmax(val["logits"], t)
    conf_thr, cov, risk = cal.threshold_for_risk(vp.max(1), vp.argmax(1) == val["labels"], TARGET_RISK)

    train = preds["train"]
    stats = ood.fit(train["features"], train["labels"], len(classes))
    id_val = ood.score(val["features"], stats)
    ood_thr = ood.threshold_at_tpr(id_val, OOD_TPR)
    np.savez_compressed(run_dir / "ood_stats.npz", **stats)

    result = {
        "arch": args.arch, "run": run_dir.name, "best_epoch": epoch, "classes": classes,
        "pilot": meta.get("pilot", False),
        "temperature": t,
        "operating_point": {"target_risk": TARGET_RISK, "confidence_threshold": conf_thr,
                            "val_coverage": cov, "val_selective_risk": risk,
                            "ood_threshold": ood_thr, "ood_val_tpr": OOD_TPR},
        "params_millions": sum(p.numel() for p in model.parameters()) / 1e6,
        "checkpoint_mb": (run_dir / "best.pt").stat().st_size / 1e6,
        f"latency_ms_{dev.type}_bs1": latency_ms(model, size, dev),
        "latency_ms_cpu_bs1": latency_ms(model.cpu(), size, torch.device("cpu"), runs=10),
        "splits": {},
    }
    for name, p in preds.items():
        if not (p["labels"] >= 0).any():
            continue
        m = metrics(p, classes, t)
        # selective prediction at the frozen validation operating point
        keep = p["labels"] >= 0
        probs = cal.softmax(p["logits"][keep], t)
        ok_ood = ood.score(p["features"][keep], stats) <= ood_thr
        accepted = (probs.max(1) >= conf_thr) & ok_ood
        correct = probs.argmax(1) == p["labels"][keep]
        m["selective"] = {"coverage": float(accepted.mean()),
                          "accuracy_on_accepted": float(correct[accepted].mean()) if accepted.any() else None,
                          "ood_pass_rate": float(ok_ood.mean())}
        result["splits"][name] = m
        print(f"{name}: acc={m['accuracy']:.4f} macroF1={m['macro_f1']:.4f} ECE {m['ece_raw']:.3f}->{m['ece_calibrated']:.3f} "
              f"coverage={m['selective']['coverage']:.3f}")
    # OOD probes = rows whose label is outside the supported taxonomy (other datasets / unsupported
    # sugarcane conditions). Every one of them should be rejected.
    result["ood_probes"] = {}
    for name, p in preds.items():
        probe = p["labels"] < 0
        if probe.any():
            s = ood.score(p["features"][probe], stats)
            conf = cal.softmax(p["logits"][probe], t).max(1)
            result["ood_probes"][name] = {
                "n": int(probe.sum()), "auroc_vs_val": ood.auroc(id_val, s),
                "rejected_by_ood_gate": float((s > ood_thr).mean()),
                "rejected_overall": float(((s > ood_thr) | (conf < conf_thr)).mean()),
            }
            print(f"OOD probe {name}: {result['ood_probes'][name]}")
    (run_dir / "eval.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"wrote {run_dir / 'eval.json'}")


if __name__ == "__main__":
    main()
