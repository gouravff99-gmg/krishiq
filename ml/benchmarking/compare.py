"""Compare evaluated architectures, select the best on VALIDATION evidence, export the bundle.

    python -m ml.benchmarking.compare

Selection rule (fixed before any V1 model was trained): among models whose FP32 weights fit the edge size
budget, the highest validation macro-F1 wins; within 0.005 the lower validation AURC (better abstention
ranking) wins. A model over the budget is chosen only if it leads by more than 0.02 validation macro-F1.
Internal and external test numbers are reported, never used to choose.
"""
from __future__ import annotations

import json
import shutil
from datetime import datetime

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import torch  # noqa: E402

from ml.paths import EXPERIMENTS, MODELS, PROCESSED, REPORTS  # noqa: E402
from ml.uncertainty import calibration as cal  # noqa: E402

ARCHS = ["mobilenetv3", "efficientnet_b0", "convnext"]
EDGE_MB = 30.0   # size target of the phone app
EDGE_LEAD = 0.02  # validation macro-F1 an oversized model must gain to be worth shipping
OUT = REPORTS / "evaluation"


def load() -> dict:
    res = {}
    for a in ARCHS:
        latest = EXPERIMENTS / a / "LATEST"
        if latest.exists():
            run = EXPERIMENTS / a / "runs" / latest.read_text(encoding="utf-8").strip()
            if (run / "eval.json").exists():
                res[a] = {"eval": json.loads((run / "eval.json").read_text(encoding="utf-8")),
                          "history": json.loads((run / "history.json").read_text(encoding="utf-8")), "dir": run}
    return res


def select(res: dict) -> str:
    small = {a: r for a, r in res.items() if r["eval"]["params_millions"] * 4 <= EDGE_MB}
    best = _best(res)
    if not small or best in small:
        return best
    edge = _best(small)
    f1 = {a: res[a]["eval"]["splits"]["validation"]["macro_f1"] for a in (best, edge)}
    return best if f1[best] - f1[edge] > EDGE_LEAD else edge


def _best(res: dict) -> str:
    def key(a):
        v = res[a]["eval"]["splits"]["validation"]
        return v["macro_f1"], -v["aurc"]
    ranked = sorted(res, key=key, reverse=True)
    best = ranked[0]
    if len(ranked) > 1:
        a, b = res[ranked[0]]["eval"]["splits"]["validation"], res[ranked[1]]["eval"]["splits"]["validation"]
        if a["macro_f1"] - b["macro_f1"] < 0.005 and b["aurc"] < a["aurc"]:
            best = ranked[1]
    return best


def fmt(x, p=4):
    return "–" if x is None else f"{x:.{p}f}"


def table(res: dict) -> str:
    rows = ["| Model | Split | n | Accuracy | Macro-F1 | Weighted-F1 | ECE raw → calibrated | AURC | Coverage @ op | Acc on accepted |",
            "|---|---|---|---|---|---|---|---|---|---|"]
    for a, r in res.items():
        for s in ("validation", "test", "external"):
            m = r["eval"]["splits"].get(s)
            if m:
                sel = m["selective"]
                rows.append(f"| {a} | {s} | {m['n']} | {fmt(m['accuracy'])} | {fmt(m['macro_f1'])} | {fmt(m['weighted_f1'])} | "
                            f"{fmt(m['ece_raw'],3)} → {fmt(m['ece_calibrated'],3)} | {fmt(m['aurc'])} | {fmt(sel['coverage'],3)} | "
                            f"{fmt(sel['accuracy_on_accepted'])} |")
    return "\n".join(rows)


def cost_table(res: dict) -> str:
    rows = ["| Model | timm weights | Params (M) | Checkpoint (MB) | Latency bs=1 accel (ms) | Latency bs=1 CPU (ms) | Best epoch | Epochs run | Train time (min) | Pilot run? |",
            "|---|---|---|---|---|---|---|---|---|---|"]
    from ml.training.models import ARCHS as TAGS
    for a, r in res.items():
        e = r["eval"]
        acc = next((v for k, v in e.items() if k.startswith("latency_ms_") and "cpu" not in k), None)
        mins = sum(h["epoch_seconds"] for h in r["history"]) / 60
        rows.append(f"| {a} | `{TAGS[a]}` | {e['params_millions']:.1f} | {e['checkpoint_mb']:.0f} | {fmt(acc,1)} | "
                    f"{fmt(e['latency_ms_cpu_bs1'],1)} | {e['best_epoch']} | {len(r['history'])} | {mins:.0f} | {'YES' if e['pilot'] else 'no'} |")
    return "\n".join(rows)


def ood_table(res: dict) -> str:
    rows = ["| Model | Probe set | n | AUROC (vs validation) | Rejected by OOD gate | Rejected overall |", "|---|---|---|---|---|---|"]
    for a, r in res.items():
        for name, p in r["eval"]["ood_probes"].items():
            rows.append(f"| {a} | {name} | {p['n']} | {fmt(p['auroc_vs_val'],3)} | {fmt(p['rejected_by_ood_gate'],3)} | {fmt(p['rejected_overall'],3)} |")
    return "\n".join(rows) if len(rows) > 2 else "_No OOD probe data available._"


def plot_confusion(m: dict, title: str, path) -> None:
    cm = np.array(m["confusion_matrix"], dtype=float)
    norm = cm / cm.sum(1, keepdims=True).clip(1)
    names = m["labels_present"]
    fig, ax = plt.subplots(figsize=(1.0 + 0.75 * len(names), 0.8 + 0.7 * len(names)))
    ax.imshow(norm, cmap="Greens", vmin=0, vmax=1)
    for i in range(len(names)):
        for j in range(len(names)):
            ax.text(j, i, int(cm[i, j]), ha="center", va="center", fontsize=8, color="white" if norm[i, j] > 0.6 else "black")
    ax.set_xticks(range(len(names)), names, rotation=45, ha="right", fontsize=8)
    ax.set_yticks(range(len(names)), names, fontsize=8)
    ax.set_xlabel("Predicted"), ax.set_ylabel("True"), ax.set_title(title, fontsize=10)
    fig.tight_layout(), fig.savefig(path, dpi=150), plt.close(fig)


def plot_curves(res: dict) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    for a, r in res.items():
        ep = [h["epoch"] for h in r["history"]]
        axes[0].plot(ep, [h["train_loss"] for h in r["history"]], marker="o", label=a)
        axes[1].plot(ep, [h["val_macro_f1"] for h in r["history"]], marker="o", label=a)
    axes[0].set_title("Training loss"), axes[1].set_title("Validation macro-F1")
    for ax in axes:
        ax.set_xlabel("Epoch"), ax.grid(alpha=0.3), ax.legend()
    fig.tight_layout(), fig.savefig(OUT / "training_curves.png", dpi=150), plt.close(fig)
    shutil.copy(OUT / "training_curves.png", REPORTS / "training" / "training_curves.png")


def plot_reliability(run_dir, t: float, path) -> None:
    p = np.load(run_dir / "preds_test.npz")
    keep = p["labels"] >= 0
    y, logits = p["labels"][keep], p["logits"][keep]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    for name, probs in (("raw", cal.softmax(logits)), (f"T={t:.2f}", cal.softmax(logits, t))):
        conf, ok = probs.max(1), probs.argmax(1) == y
        bins = np.linspace(0, 1, 11)
        idx = np.digitize(conf, bins[1:-1])
        xs = [conf[idx == b].mean() for b in range(10) if (idx == b).any()]
        ys = [ok[idx == b].mean() for b in range(10) if (idx == b).any()]
        axes[0].plot(xs, ys, marker="o", label=name)
        cov, risk, aurc = cal.risk_coverage(conf, ok)
        axes[1].plot(cov, risk, label=f"{name} (AURC {aurc:.4f})")
    axes[0].plot([0, 1], [0, 1], "k--", lw=1), axes[0].set_title("Reliability (internal test)")
    axes[0].set_xlabel("Confidence"), axes[0].set_ylabel("Accuracy")
    axes[1].set_title("Risk–coverage (internal test)"), axes[1].set_xlabel("Coverage"), axes[1].set_ylabel("Selective error")
    for ax in axes:
        ax.grid(alpha=0.3), ax.legend()
    fig.tight_layout(), fig.savefig(path, dpi=150), plt.close(fig)


def export_bundle(best: str, r: dict) -> None:
    dst = MODELS / "best_model"
    dst.mkdir(parents=True, exist_ok=True)
    ck = torch.load(r["dir"] / "best.pt", map_location="cpu", weights_only=True)
    torch.save(ck["state_dict"], dst / "model.pt")
    shutil.copy(r["dir"] / "ood_stats.npz", dst / "ood_stats.npz")
    e = r["eval"]
    bundle = {
        "arch": best, "classes": e["classes"], "img_size": ck["meta"]["img_size"],
        "temperature": e["temperature"], "operating_point": e["operating_point"],
        "model_version": f"{best}-{e['run']}", "dataset_version": ck["meta"].get("dataset_version"),
        "exported_at": datetime.now().isoformat(timespec="seconds"),
        "pilot": e["pilot"],
        "metrics": {s: {k: m[k] for k in ("n", "accuracy", "macro_f1", "weighted_f1", "ece_calibrated")}
                    for s, m in e["splits"].items()},
        "external_validated": "external" in e["splits"],
    }
    (dst / "bundle.json").write_text(json.dumps(bundle, indent=2), encoding="utf-8")
    shutil.copy(r["dir"] / "eval.json", MODELS / "model_reports" / f"{best}_eval.json")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    (REPORTS / "training").mkdir(parents=True, exist_ok=True)
    (MODELS / "model_reports").mkdir(parents=True, exist_ok=True)
    res = load()
    if not res:
        raise SystemExit("no evaluated models found; run ml.evaluation.evaluate first")
    best = select(res)
    e = res[best]["eval"]
    plot_curves(res)
    plot_confusion(e["splits"]["test"], f"{best} – internal test (n={e['splits']['test']['n']})", OUT / "confusion_matrix.png")
    if "external" in e["splits"]:
        plot_confusion(e["splits"]["external"], f"{best} – external test (n={e['splits']['external']['n']})", OUT / "confusion_matrix_external.png")
    plot_reliability(res[best]["dir"], e["temperature"], OUT / "calibration_risk_coverage.png")
    rows = []
    for a, r in res.items():
        for s, m in r["eval"]["splits"].items():
            for cls, v in m["report"].items():
                if isinstance(v, dict):
                    rows.append({"model": a, "split": s, "class": cls, **v})
    pd.DataFrame(rows).to_csv(OUT / "classification_report.csv", index=False)
    export_bundle(best, res[best])

    op = e["operating_point"]
    missing = [a for a in ARCHS if a not in res]
    pilot = any(r["eval"]["pilot"] for r in res.values())
    md = f"""# Model comparison

Generated {datetime.now():%Y-%m-%d %H:%M} by `python -m ml.benchmarking.compare`. All numbers are read from
`experiments/<arch>/runs/<run>/eval.json`; nothing here is typed by hand.

{"> **PILOT RUN** – at least one model was trained with a capped number of batches. These numbers are NOT final." if pilot else ""}
{"> Missing architectures (not trained/evaluated): " + ", ".join(missing) if missing else ""}

## Selected model: **{best}**

Rule (fixed before training): highest **validation** macro-F1 among models whose FP32 weights are ≤ {EDGE_MB:.0f} MB,
AURC as tie-break within 0.005; a larger model wins only with a lead above {EDGE_LEAD} macro-F1.
Internal-test and external-test results below were not used for selection.

## Classification quality

{table(res)}

* `test` = internal held-out split (same sources as training, duplicate-group aware).
* `external` = images from independent datasets never used for training or selection. If absent,
  **generalisation beyond the training sources is unverified**.
* ECE = expected calibration error (15 bins). Calibrated = temperature scaling fitted on validation.
* AURC = area under the risk–coverage curve (lower is better abstention ranking).
* Coverage / accuracy on accepted = behaviour at the deployed operating point below.

## Cost

{cost_table(res)}

## Out-of-distribution rejection

{ood_table(res)}

## Deployed operating point ({best})

* Temperature: **{e['temperature']:.3f}**
* Confidence threshold: **{op['confidence_threshold']:.3f}**, chosen as the lowest threshold whose
  validation selective error is ≤ {op['target_risk']:.0%} (validation coverage {op['val_coverage']:.1%},
  achieved risk {op['val_selective_risk']:.2%}). Below it the app answers *uncertain*.
* OOD threshold: **{op['ood_threshold']:.3f}** (Mahalanobis on penultimate features), the
  {op['ood_val_tpr']:.0%} quantile of validation scores → ~{1-op['ood_val_tpr']:.0%} of in-distribution
  images are deliberately sent to *unsupported*. Trade-off: a stricter gate rejects more unusual-but-valid
  field photos; a looser one lets more non-sugarcane images through to the classifier.

Figures: `confusion_matrix.png`, `confusion_matrix_external.png` (if external data exists),
`training_curves.png`, `calibration_risk_coverage.png`. Per-class numbers: `classification_report.csv`.
"""
    (OUT / "model_comparison.md").write_text(md, encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
