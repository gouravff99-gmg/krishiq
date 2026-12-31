"""Evaluate one trained architecture on every split, under identical conditions.

    python -m ml.evaluation.evaluate --arch convnext [--run <run_id>]

* Temperature and limits are set on VALIDATION, clean plus field-varied copies (light, colour, framing, rotation), together with
  the CALIBRATION photos, with every farm counting the same. Until 31 December 2026 the more cautious of two separate fits was
  used. The only calibration farm has red rot and rust on the same leaves; where a model is right on less than half of them, no
  temperature fits, and it ended up unsure of everything.
* "Reliable" must hold twice: on the validation photos as they are, and per condition over all farms with equal weight.
  Confident answers to photos with an unsupported condition count as wrong. The sugarcane limit comes from the calibration photos.
* Internal test and external test are scored with those frozen settings.
* The former Mahalanobis gate is still scored ("old_gate") to show what it would have refused. It decides nothing.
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

from ml.data_preprocessing.dataset import FOREIGN, UNFAMILIAR, ManifestDataset
from ml.data_preprocessing.transforms import eval_transform, train_transform
from ml.paths import EXPERIMENTS, PROCESSED
from ml.training.models import build_model, device, logits_and_features
from ml.uncertainty import calibration as cal
from ml.uncertainty import ood

TARGET_RISK = 0.02   # "reliable" answers may be wrong at most this often on validation ...
SHIFTED_RISK = 0.10  # ... and at most this often, per condition, when every farm counts the same
MAX_LOST = 0.02      # share of the calibration photos (all sugarcane) that may be refused as "not sugarcane"
# Shikalgar's "RedSpot": many photos look like red rot on the midrib, but nobody has confirmed it. Neither answer can be
# called right or wrong, so these photos do not set the limit. They are always reported on their own.
UNDECIDED = "unsupported__RedSpot"
# A class trained on photos of a single farm scores well there and may fail everywhere else (pokkah boeng: 41 of 41 at home, 4 of 145 in
# China). Its answers stay "uncertain" until a test on other farms shows that they can be trusted; such classes are listed here.
PROVEN_ELSEWHERE: dict[str, str] = {}
NEVER = 1.01
FIELD_SEED = 7      # fixed variations, different from the ones used to pick the epoch


def load_run(arch: str, run: str | None):
    run = run or (EXPERIMENTS / arch / "LATEST").read_text(encoding="utf-8").strip()
    ckpt = torch.load(EXPERIMENTS / arch / "runs" / run / "best.pt", map_location="cpu", weights_only=True)
    meta = ckpt["meta"]
    model = build_model(arch, len(meta["classes"]), meta["img_size"], pretrained=False)
    model.load_state_dict(ckpt["state_dict"])
    return model.eval(), meta, EXPERIMENTS / arch / "runs" / run, ckpt["epoch"]


@torch.no_grad()
def infer(model, df: pd.DataFrame, classes, tf, dev) -> dict:
    loader = DataLoader(ManifestDataset(df, classes, tf), 32, num_workers=0)
    L, S, F, Y = [], [], [], []
    for x, y in loader:
        logit, domain, feat = logits_and_features(model, x.to(dev))
        L.append(logit.float().cpu()), S.append(torch.sigmoid(domain.float()).cpu()), F.append(feat.float().cpu()), Y.append(y)
    return {"logits": torch.cat(L).numpy(), "sugarcane": torch.cat(S).numpy(), "features": torch.cat(F).numpy(), "labels": torch.cat(Y).numpy()}


def predictions(run_dir, name: str, df: pd.DataFrame, compute) -> dict:
    """Model outputs for one split, reused from an earlier run when it covered exactly the same photos."""
    f, paths = run_dir / f"preds_{name}.npz", df.path.to_numpy(str)
    if f.exists():
        old = dict(np.load(f))
        if "path" in old and np.array_equal(old["path"], paths):
            return old
    p = compute() | {"source": df.source.to_numpy(str), "path": paths}
    np.savez_compressed(f, **p)
    return p


def metrics(p: dict, classes: list[str], t: float, multi: bool = False) -> dict:
    keep = p["labels"] >= 0
    y, logits = p["labels"][keep], p["logits"][keep]
    probs = cal.probabilities(logits, t, multi)
    pred = probs.argmax(1)
    present = sorted(set(y) | set(pred))  # rows of the confusion matrix
    true = sorted(set(y))  # averages run over classes that really occur in this split
    names = [classes[i] for i in present]
    _, _, aurc = cal.risk_coverage(probs.max(1), pred == y)
    return {
        "n": int(len(y)),
        "accuracy": float(accuracy_score(y, pred)),
        "macro_f1": float(f1_score(y, pred, average="macro", labels=true)),
        "macro_precision": float(precision_score(y, pred, average="macro", labels=true, zero_division=0)),
        "macro_recall": float(recall_score(y, pred, average="macro", labels=true, zero_division=0)),
        "weighted_f1": float(f1_score(y, pred, average="weighted", labels=present)),
        "ece_raw": cal.ece(cal.probabilities(logits, 1.0, multi), y),
        "ece_calibrated": cal.ece(probs, y),
        "nll_raw": cal.nll(logits, y, 1.0),
        "nll_calibrated": cal.nll(logits, y, t),
        "aurc": aurc,
        "labels_present": names,
        "confusion_matrix": confusion_matrix(y, pred, labels=present).tolist(),
        "report": classification_report(y, pred, labels=present, target_names=names, output_dict=True, zero_division=0),
    }


def outcomes(p: dict, t: float, op: dict) -> np.ndarray:
    """What the app answers per photo: -2 not sugarcane, -1 uncertain, else the class index of a reliable result."""
    probs = cal.probabilities(p["logits"], t, op.get("multi", False))
    best = np.where(probs.max(1) >= cal.limits(op, probs.shape[1])[probs.argmax(1)], probs.argmax(1), -1)
    return np.where(p["sugarcane"] < op["sugarcane_threshold"], -2, best)


def rates(o: np.ndarray) -> dict:
    return {"n": int(len(o)), "refused_not_sugarcane": float((o == -2).mean()), "uncertain": float((o == -1).mean()),
            "reliable": float((o >= 0).mean())}


def pick(p: dict, mask: np.ndarray) -> dict:
    return {k: v[mask] for k, v in p.items()}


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
    ap.add_argument("--data", help="data set below dataset/processed; default: the one the run was trained on")
    args = ap.parse_args()
    model, meta, run_dir, epoch = load_run(args.arch, args.run)
    classes, size, dev, multi = meta["classes"], meta["img_size"], device(), meta.get("head") == "multi"
    model.to(dev)

    splits = pd.read_csv(PROCESSED / (meta.get("data", "") if args.data is None else args.data) / "splits.csv", low_memory=False)
    preds = {}
    for name, df in splits.groupby("split"):
        df = df.reset_index(drop=True)
        preds[name] = predictions(run_dir, name, df, lambda: infer(model, df, classes, eval_transform(size), dev))
        if name == "validation":
            field = predictions(run_dir, "validation_field", df,
                                lambda: infer(model, df, classes, train_transform(size, FIELD_SEED), dev))
        print(f"{name}: {len(df)} images")

    both = {k: np.concatenate([preds["validation"][k], field[k]]) for k in field}
    preds["validation_field"] = field
    val = pick(both, both["labels"] >= 0)
    new = pick(preds["calibration"], preds["calibration"]["labels"] >= 0)
    pooled = {k: np.concatenate([both[k], preds["calibration"][k]]) for k in both}
    pooled["weight"] = 1 / pd.Series(pooled["source"]).groupby(pooled["source"]).transform("size").to_numpy()  # every farm counts the same
    known = pick(pooled, pooled["labels"] >= 0)
    t = cal.fit_temperature(known["logits"], known["labels"], multi, known["weight"])
    cane_thr = cal.domain_threshold(preds["calibration"]["sugarcane"], MAX_LOST)
    label_of = splits.set_index("path").label

    def limit(p: dict, risk: float) -> float:
        """Lowest confidence that keeps errors <= risk. A confident answer to a photo without a supported condition is an error."""
        p = pick(p, (p["sugarcane"] >= cane_thr) & (label_of.loc[p["path"]].to_numpy() != UNDECIDED))
        probs = cal.probabilities(p["logits"], t, multi)
        return cal.threshold_for_risk(probs.max(1), probs.argmax(1) == p["labels"], risk, p.get("weight"))[0]

    familiar_thr, shifted_thr = limit(both, TARGET_RISK), limit(pooled, SHIFTED_RISK)
    conf_thr = max(familiar_thr, shifted_thr)

    def at_limit(p: dict) -> tuple[float, float]:
        """Share of supported photos answered with confidence, and how many of those answers are wrong."""
        probs = cal.probabilities(p["logits"], t, multi)
        sure = probs.max(1) >= np.array(class_limits)[probs.argmax(1)]
        return float(sure.mean()), float((probs.argmax(1) != p["labels"])[sure].mean())

    farms = splits[splits.split == "train"].groupby("label").source.nunique()

    def class_limit(i: int) -> float:
        if farms.get(classes[i], 0) < 2 and classes[i] not in PROVEN_ELSEWHERE:
            return NEVER
        p = pick(pooled, pooled["sugarcane"] >= cane_thr)
        probs = cal.probabilities(p["logits"], t, multi)
        named = probs.argmax(1) == i
        if named.sum() < 20:  # too few answers to set a limit of its own
            return conf_thr
        return max(conf_thr, cal.threshold_for_risk(probs.max(1)[named], (p["labels"] == i)[named], SHIFTED_RISK, p["weight"][named])[0])

    class_limits = [float(class_limit(i)) for i in range(len(classes))]
    (val_cov, val_risk), (new_cov, new_risk) = at_limit(val), at_limit(new)
    op = {"multi": multi, "class_limits": class_limits, "target_risk": TARGET_RISK, "shifted_risk": SHIFTED_RISK, "confidence_threshold": conf_thr,
          "threshold_validation": familiar_thr, "threshold_calibration_source": shifted_thr,
          "val_coverage": val_cov, "val_selective_risk": val_risk,
          "calibration_coverage": new_cov, "calibration_selective_risk": new_risk,
          "sugarcane_threshold": cane_thr, "max_sugarcane_lost": MAX_LOST}

    train = pick(preds["train"], preds["train"]["labels"] >= 0)
    stats = ood.fit(train["features"], train["labels"], len(classes))
    clean = pick(preds["validation"], preds["validation"]["labels"] >= 0)
    old_thr = ood.threshold_at_tpr(ood.score(clean["features"], stats), 0.95)  # exactly the former rule

    result = {
        "arch": args.arch, "run": run_dir.name, "best_epoch": epoch, "classes": classes,
        "pilot": meta.get("pilot", False),
        "temperature": t,
        "operating_point": op,
        "params_millions": sum(p.numel() for p in model.parameters()) / 1e6,
        "checkpoint_mb": (run_dir / "best.pt").stat().st_size / 1e6,
        f"latency_ms_{dev.type}_bs1": latency_ms(model, size, dev),
        "latency_ms_cpu_bs1": latency_ms(model.cpu(), size, torch.device("cpu"), runs=10),
        "splits": {},
    }
    for name, p in preds.items():
        if not (p["labels"] >= 0).any():
            continue
        p = pick(p, p["labels"] >= 0)
        m = metrics(p, classes, t, multi)
        # selective prediction at the frozen validation operating point
        o = outcomes(p, t, op)
        accepted = o >= 0
        m["selective"] = {"coverage": float(accepted.mean()),
                          "accuracy_on_accepted": float((o == p["labels"])[accepted].mean()) if accepted.any() else None,
                          "sugarcane_pass_rate": float((o != -2).mean()),
                          "old_gate_pass_rate": float((ood.score(p["features"], stats) <= old_thr).mean())}
        if name in ("test", "external"):
            m["by_source"] = {s: metrics(pick(p, p["source"] == s), classes, t, multi) | {"outcomes": rates(o[p["source"] == s])}
                              for s in sorted(set(p["source"]))}
        result["splits"][name] = m
        print(f"{name}: acc={m['accuracy']:.4f} macroF1={m['macro_f1']:.4f} ECE {m['ece_raw']:.3f}->{m['ece_calibrated']:.3f} "
              f"coverage={m['selective']['coverage']:.3f}")
    # Photos without a correct disease answer. Not sugarcane should be refused; sugarcane with an unfamiliar
    # condition should be called sugarcane but uncertain. "reliable" is the harmful outcome for both.
    cane = both["sugarcane"][both["labels"] != FOREIGN]
    for key, code in (("not_sugarcane", FOREIGN), ("unfamiliar_condition", UNFAMILIAR)):
        result[key] = {}
        for name, p in preds.items():
            q = pick(p, p["labels"] == code)
            if name in ("train", "validation", "validation_field") or not len(q["labels"]):
                continue
            o = outcomes(q, t, op)
            r = rates(o) | {"old_gate_refused": float((ood.score(q["features"], stats) > old_thr).mean())}
            if code == FOREIGN:
                r["auroc_vs_validation_sugarcane"] = 1 - ood.auroc(cane, q["sugarcane"])
            print(f"{key} {name}: {r}")
            if code == UNFAMILIAR:
                names = label_of.loc[q["path"]].to_numpy()
                r["by_condition"] = {c.removeprefix("unsupported__"): rates(o[names == c]) for c in sorted(set(names))}
            result[key][name] = r
    (run_dir / "eval.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"wrote {run_dir / 'eval.json'}")


if __name__ == "__main__":
    main()
