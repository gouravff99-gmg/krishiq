"""Compare evaluated architectures, select the best on VALIDATION evidence, export the bundle.

    python -m ml.benchmarking.compare                       # benchmark report, choice, bundle
    python -m ml.benchmarking.compare --final mobilenetv3   # bundle + report of the chosen model retrained on more data

Selection rule (set before EfficientNet-B0 and ConvNeXt were evaluated): among models whose FP32 weights fit the edge size
budget, the highest selection score wins: the mean of macro-F1 on field-varied validation photos and on the
calibration source (a farm none of the models trained on). Within 0.005 the lower validation AURC (better abstention
ranking) wins. A model over the budget is chosen only if it leads by more than 0.02 validation macro-F1.
Internal and external test numbers are reported, never used to choose.
"""
from __future__ import annotations

import argparse
import json
import shutil
from datetime import datetime

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import torch  # noqa: E402

from ml.paths import EXPERIMENTS, MODELS, REPORTS  # noqa: E402
from ml.uncertainty import calibration as cal  # noqa: E402

ARCHS = ["mobilenetv3", "efficientnet_b0", "convnext"]
EDGE_MB = 30.0   # size target of the phone app
EDGE_LEAD = 0.02  # validation macro-F1 an oversized model must gain to be worth shipping
BENCHMARK_RULE = """Rule (set after the first MobileNetV3 results showed the drop on new farms, before EfficientNet-B0 and ConvNeXt were
evaluated): highest mean of macro-F1 on field-varied validation photos and on the calibration photos among models whose FP32
weights are ≤ {EDGE_MB:.0f} MB, AURC as tie-break within 0.005; a larger model wins only with a lead above {EDGE_LEAD}.
Scores: {scores}."""
FINAL_RULE = """The benchmark chose this architecture (`../benchmark/model_comparison.md`). It was then retrained with field photos of
dried leaves added to the training data, because they caused most confident mistakes on the new farm."""
PICK_ON = ("validation_field", "calibration")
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


def score(r: dict, key: str = "macro_f1") -> float:
    return float(np.mean([r["eval"]["splits"][s][key] for s in PICK_ON]))


def select(res: dict) -> str:
    small = {a: r for a, r in res.items() if r["eval"]["params_millions"] * 4 <= EDGE_MB}
    best = _best(res)
    if not small or best in small:
        return best
    edge = _best(small)
    f1 = {a: score(res[a]) for a in (best, edge)}
    return best if f1[best] - f1[edge] > EDGE_LEAD else edge


def _best(res: dict) -> str:
    ranked = sorted(res, key=lambda a: (score(res[a]), -score(res[a], "aurc")), reverse=True)
    if len(ranked) > 1:
        a, b = res[ranked[0]], res[ranked[1]]
        if score(a) - score(b) < 0.005 and score(b, "aurc") < score(a, "aurc"):
            return ranked[1]
    return ranked[0]


def fmt(x, p=4):
    return "–" if x is None else f"{x:.{p}f}"


def table(res: dict) -> str:
    rows = ["| Model | Split | n | Accuracy | Macro-F1 | Weighted-F1 | ECE raw → calibrated | AURC | Coverage @ op | Acc on accepted |",
            "|---|---|---|---|---|---|---|---|---|---|"]
    for a, r in res.items():
        for s in ("validation", "validation_field", "calibration", "test", "external"):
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


def outcome_table(res: dict) -> str:
    """What the app says to photos that have no correct disease answer."""
    rows = ["| Model | Photos | Set | n | Refused as not sugarcane | Uncertain | Reliable (harmful) | Former gate refused |", "|---|---|---|---|---|---|---|---|"]
    for a, r in res.items():
        for key in ("not_sugarcane", "unfamiliar_condition"):
            for name, p in r["eval"][key].items():
                for label, q in p.get("by_condition", {}).items():
                    rows.append(f"| {a} | {label} | {name} | {q['n']} | {fmt(q['refused_not_sugarcane'],3)} | {fmt(q['uncertain'],3)} | {fmt(q['reliable'],3)} | |")
                rows.append(f"| {a} | {key.replace('_', ' ')} | {name} | {p['n']} | {fmt(p['refused_not_sugarcane'],3)} | {fmt(p['uncertain'],3)} | "
                            f"{fmt(p['reliable'],3)} | {fmt(p['old_gate_refused'],3)} |")
    return "\n".join(rows)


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


def plot_reliability(run_dir, t: float, path, multi: bool = False) -> None:
    p = np.load(run_dir / "preds_test.npz")
    keep = p["labels"] >= 0
    y, logits = p["labels"][keep], p["logits"][keep]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4))
    for name, probs in (("raw", cal.probabilities(logits, 1.0, multi)), (f"T={t:.2f}", cal.probabilities(logits, t, multi))):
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
    e = r["eval"]
    bundle = {
        "arch": best, "classes": e["classes"], "img_size": ck["meta"]["img_size"],
        "temperature": e["temperature"], "operating_point": e["operating_point"],
        "model_version": f"{best}-{e['run']}", "dataset_version": ck["meta"].get("dataset_version"),
        "exported_at": datetime.now().isoformat(timespec="seconds"),
        "pilot": e["pilot"],
        "metrics": {s: {k: m[k] for k in ("n", "accuracy", "macro_precision", "macro_recall", "macro_f1", "weighted_f1",
                                          "ece_calibrated", "selective", "labels_present", "confusion_matrix")}
                    | {"recall": {c: m["report"][c]["recall"] for c in m["labels_present"] if m["report"][c]["support"]}}
                    for s, m in e["splits"].items()},
        "external_validated": "external" in e["splits"],
    }
    (dst / "bundle.json").write_text(json.dumps(bundle, indent=2), encoding="utf-8")
    shutil.copy(r["dir"] / "eval.json", MODELS / "model_reports" / f"{best}_eval.json")


def main() -> None:
    global OUT
    ap = argparse.ArgumentParser()
    ap.add_argument("--final", metavar="ARCH", choices=ARCHS, help="use this architecture's latest run instead of choosing one")
    final = ap.parse_args().final
    OUT = OUT / ("final" if final else "benchmark")
    OUT.mkdir(parents=True, exist_ok=True)
    (REPORTS / "training").mkdir(parents=True, exist_ok=True)
    (MODELS / "model_reports").mkdir(parents=True, exist_ok=True)
    res = load()
    if not res:
        raise SystemExit("no evaluated models found; run ml.evaluation.evaluate first")
    if final:
        res = {final: res[final]}
    best = final or select(res)
    e = res[best]["eval"]
    plot_curves(res)
    plot_confusion(e["splits"]["test"], f"{best} – internal test (n={e['splits']['test']['n']})", OUT / "confusion_matrix.png")
    if "external" in e["splits"]:
        plot_confusion(e["splits"]["external"], f"{best} – external test (n={e['splits']['external']['n']})", OUT / "confusion_matrix_external.png")
    plot_reliability(res[best]["dir"], e["temperature"], OUT / "calibration_risk_coverage.png", e["operating_point"].get("multi", False))
    rows = []
    for a, r in res.items():
        for s, m in r["eval"]["splits"].items():
            for cls, v in m["report"].items():
                if isinstance(v, dict):
                    rows.append({"model": a, "split": s, "class": cls, **v})
    pd.DataFrame(rows).to_csv(OUT / "classification_report.csv", index=False)
    export_bundle(best, res[best])

    op = e["operating_point"]
    missing = [] if final else [a for a in ARCHS if a not in res]
    rule = FINAL_RULE if final else BENCHMARK_RULE.format(EDGE_MB=EDGE_MB, EDGE_LEAD=EDGE_LEAD, scores=", ".join(f"{a} {score(r):.4f}" for a, r in res.items()))
    pilot = any(r["eval"]["pilot"] for r in res.values())
    md = f"""# {"Final model" if final else "Model comparison"}

Generated {datetime.now():%Y-%m-%d %H:%M} by `python -m ml.benchmarking.compare`. All numbers are read from
`experiments/<arch>/runs/<run>/eval.json`; nothing here is typed by hand.

{"> **PILOT RUN** – at least one model was trained with a capped number of batches. These numbers are NOT final." if pilot else ""}
{"> Missing architectures (not trained/evaluated): " + ", ".join(missing) if missing else ""}

## Selected model: **{best}**

{rule}
Internal-test and external-test results below were not used for selection.

## Classification quality

{table(res)}

* `test` = internal held-out split (same sources as training, duplicate-group aware).
* `external` = photos from Shikalgar and Kolase; none of these photos was used for training or selection.
  {"Other photos of the Shikalgar farm set the thresholds" + (", and 157 of its dried leaves were trained on, so only the dried-leaf result is not farm-independent." if final else ".")}
* ECE = expected calibration error (15 bins). Calibrated = temperature scaling, the more cautious of a fit on validation and on calibration photos.
* AURC = area under the risk–coverage curve (lower is better abstention ranking).
* Coverage / accuracy on accepted = behaviour at the deployed operating point below.

## Cost

{cost_table(res)}

## Photos without a correct disease answer

{outcome_table(res)}

## Deployed operating point ({best})

* Temperature: **{e['temperature']:.3f}**
* Confidence threshold: **{op['confidence_threshold']:.3f}**, the stricter of two limits: at most {op['target_risk']:.0%} wrong
  on validation ({op['threshold_validation']:.3f}) and at most {op['shifted_risk']:.0%} wrong on the calibration source
  ({op['threshold_calibration_source']:.3f}). At this limit validation coverage is {op['val_coverage']:.1%} with
  {op['val_selective_risk']:.2%} wrong; calibration source {op['calibration_coverage']:.1%} with
  {op['calibration_selective_risk']:.2%} wrong (supported conditions; when setting the limits, a confident answer to a photo
  with an unsupported condition also counts as wrong). Below it the app answers *uncertain*.
* Sugarcane threshold: **{op['sugarcane_threshold']:.3f}** on the separate sugarcane head: at most
  {op['max_sugarcane_lost']:.1%} of the calibration source's sugarcane may be refused, and never a photo the head finds more likely
  sugarcane than not. The former Mahalanobis gate is only reported, it no longer decides anything.

Figures: `confusion_matrix.png`, `confusion_matrix_external.png` (if external data exists),
`training_curves.png`, `calibration_risk_coverage.png`. Per-class numbers: `classification_report.csv`.
"""
    (OUT / "model_comparison.md").write_text(md, encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
