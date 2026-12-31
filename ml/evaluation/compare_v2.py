"""Write documentation/V2_MODEL_COMPARISON.md from the finished runs. Computes nothing on a photo again; decides nothing.

    python -m ml.evaluation.compare_v2      # after scripts/training/run_experiments.py has finished
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import confusion_matrix

from ml.data_validation.progress import KARNATAKA, REGION
from ml.evaluation.blind_test import interval
from ml.evaluation.evaluate import outcomes
from ml.evaluation.release_gate import blocked
from ml.paths import EXPERIMENTS, METADATA, PROCESSED, REPORTS, ROOT
from ml.uncertainty import calibration as cal

RUNS, SHIPPED_ON_V7 = EXPERIMENTS / "convnext/runs", "20261229-185831-v7"
pct = lambda x: "–" if x is None else f"{x:.1%}"  # noqa: E731


def answers(folder: Path, split: str, scenes: pd.Series) -> pd.DataFrame:
    """One line per photo of a supported condition: truth, answer, right or wrong, scene, source."""
    e, p = json.loads((folder / "eval.json").read_text(encoding="utf-8")), np.load(folder / f"preds_{split}.npz")
    op, y = e["operating_point"], p["labels"]
    q = cal.probabilities(p["logits"], e["temperature"], op.get("multi", False))
    names = np.array(e["classes"])
    d = pd.DataFrame({"path": p["path"], "source": p["source"], "answer": names[q.argmax(1)], "sure": outcomes(p, e["temperature"], op) >= 0, "refused": p["sugarcane"] < op["sugarcane_threshold"]})
    d["scene"], d["label"] = d.path.map(scenes), np.where(y >= 0, names[y.clip(min=0)], "")
    if d.scene.isna().any():
        raise SystemExit(f"{folder.name} was evaluated on other photos: run ml.evaluation.evaluate with --data first")
    d = d[y >= 0].reset_index(drop=True)
    return d.assign(hit=(d.answer == d.label) & ~d.refused)


def with_range(d: pd.DataFrame) -> str:
    if d.empty:
        return "–"
    low, high = interval(d.hit.to_numpy(), d.scene.to_numpy())
    return f"{d.hit.mean():.0%} ({low:.0%}–{high:.0%})"


def runs() -> dict[str, Path]:
    out = {"A shipped": RUNS / SHIPPED_ON_V7}
    for f in sorted(RUNS.glob("*/config.json")):
        c = json.loads(f.read_text(encoding="utf-8"))
        name = {"v7/b": "B larger set", "v7/c": "C Karnataka, balanced"}.get(c.get("data"))
        if name and not c["pilot"] and (f.parent / "eval.json").exists():
            out[name] = f.parent
    return out


def report(models: dict[str, Path], scenes: pd.Series) -> str:
    ev = {n: json.loads((f / "eval.json").read_text(encoding="utf-8")) for n, f in models.items()}
    ext, test = ({n: answers(f, s, scenes) for n, f in models.items()} for s in ("external", "test"))
    main_rows = {
        "**Other-farm test**: accuracy": {n: with_range(d) for n, d in ext.items()},
        "Other-farm test: macro F1 / weighted F1": {n: f"{e['splits']['external']['macro_f1']:.3f} / {e['splits']['external']['weighted_f1']:.3f}" for n, e in ev.items()},
        "Other-farm test: calibration error": {n: f"{e['splits']['external']['ece_calibrated']:.3f}" for n, e in ev.items()},
        "Other-farm test: confident answers / of those right": {n: f"{d.sure.mean():.0%} / {pct(d[d.sure].hit.mean() if d.sure.any() else None)}" for n, d in ext.items()},
        "**Red rot found** on other farms": {n: with_range(d[d.label == "red_rot"]) for n, d in ext.items()},
        "Internal test (same fields): accuracy": {n: with_range(d) for n, d in test.items()},
        "Internal test: macro F1 / weighted F1": {n: f"{e['splits']['test']['macro_f1']:.3f} / {e['splits']['test']['weighted_f1']:.3f}" for n, e in ev.items()},
        "Smut found (internal test only)": {n: f"{int(d[d.label == 'smut'].hit.sum())} of {int((d.label == 'smut').sum())}" for n, d in test.items()},
    } | {f"Confident disease on {k.removeprefix('ood_').replace('_', ' ')} (lower is better)": {n: pct(e["not_sugarcane"][k]["reliable"]) for n, e in ev.items()}
         for k in ev["A shipped"]["not_sugarcane"] if k.startswith("ood_")} | {
        "Confident answer on sugarcane problems the app does not cover": {n: pct(e["unfamiliar_condition"].get("external", {}).get("reliable")) for n, e in ev.items()},
        "Time per photo on the processor (laptop, varies with load)": {n: f"{e['latency_ms_cpu_bs1']:.0f} ms" for n, e in ev.items()},
        "Parameters / checkpoint": {n: f"{e['params_millions']:.1f} million / {e['checkpoint_mb']:.0f} MB" for n, e in ev.items()},
    }
    out = ["# V2: comparison of the finished models\n\nWritten by `ml/evaluation/compare_v2.py`. Same photos for every model (`dataset/processed/v7`). In brackets: 95 % interval over scenes, not photos.",
           "Each model was trained once. Small differences can be chance.\n", pd.DataFrame(main_rows).T.to_markdown(), "\n## Other-farm test by condition: found, precision, F1\n"]
    a = ext["A shipped"]
    order = a.label.value_counts()
    out.append(pd.DataFrame({"Photos": order} | {n: {c: f"{with_range(d[d.label == c])}, {(r := ev[n]['splits']['external']['report'][c])['precision']:.0%}, {r['f1-score']:.2f}" for c in order.index} for n, d in ext.items()}).to_markdown())
    out += ["\n## Internal test by condition: found, precision, F1\n\nSame fields and minutes as the training photos. Not evidence for a new farm.\n"]
    order = test["A shipped"].label.value_counts()
    out.append(pd.DataFrame({"Photos": order} | {n: {c: f"{with_range(d[d.label == c])}, {(r := ev[n]['splits']['test']['report'][c])['precision']:.0%}, {r['f1-score']:.2f}" for c in order.index} for n, d in test.items()}).to_markdown())
    out += ["\n## By source and place\n"]
    both = {n: pd.concat([ext[n], test[n]]) for n in models}
    src = both["A shipped"].source.value_counts()
    out.append(pd.DataFrame({"Place": {s: (KARNATAKA | REGION).get(s, "not stated") for s in src.index}, "Photos": src} | {n: {s: with_range(d[d.source == s]) for s in src.index} for n, d in both.items()}).to_markdown())
    blind, local = (json.loads(f.read_text(encoding="utf-8")) if (f := REPORTS / "evaluation" / x).exists() else {} for x in ("blind_test.json", "karnataka_test.json"))
    key = {n: "bundle_v1.2.0" if n == "A shipped" else f"convnext_{f.name}" for n, f in models.items()}
    out += ["\n## Blind tests\n", pd.DataFrame({n: {f"{s}: {c}": f"{v['recall']:.0%} ({v['recall_95ci'][0]:.0%}–{v['recall_95ci'][1]:.0%}) of {v['photos']}" for s, r in blind.get(k, {}).get("sources", {}).items() if s != "spbdd" or n != "A shipped"
            for c, v in r["classes"].items()} for n, k in key.items()}).fillna("–").to_markdown(), "\nPokkah boeng (`spbdd`) of the shipped model: 4 of 145, see `DISEASE_BY_DISEASE.md`; its stored row covers other photos.",
            "\n## Karnataka (Pandavapura, two visits)\n\nHealthy or diseased only. Whether the *named* disease is right cannot be measured yet. C trained on another visit to the same farm.\n",
            pd.DataFrame({n: {c.lower(): f"{pct(v['right'])} of {v['photos']}; confident and wrong {pct(v['confident_wrong'])}" for c, v in local.get(k, {}).items()} for n, k in key.items()}).to_markdown()]
    for n, d in ext.items():
        names = sorted(set(d.label) | set(d.answer))
        out += [f"\n## Confusion on the other-farm test: {n}\n\nRows: label. Columns: answer.\n", pd.DataFrame(confusion_matrix(d.label, d.answer, labels=names), names, names).loc[sorted(set(d.label))].to_markdown()]
    register = pd.read_csv(METADATA / "provenance_register.csv")
    out += ["\n## May they be released?\n"]
    for n, x in zip(models, "abc"):
        t = pd.read_csv(PROCESSED / "v7" / x / "splits.csv", usecols=["split", "source"])
        b = blocked(t[t.split == "train"], register)
        out.append(f"* **{n}**, licences: " + ("settled" if b.empty else "not settled for " + ", ".join(f"{r.Index} ({r.share:.0%})" for r in b.itertuples())))
    out.append("\nThe written rule for replacing the shipped model gives its own verdict in `reports/evaluation/replace.md`. Nothing is deployed by this script.\n")
    return "\n".join(out)


if __name__ == "__main__":
    models = runs()
    if len(models) < 3 or not all((f / "eval.json").exists() for f in models.values()):
        raise SystemExit(f"not finished yet, evaluated so far: {[n for n, f in models.items() if (f / 'eval.json').exists()]}")
    scenes = pd.read_csv(PROCESSED / "v7/a/splits.csv", usecols=["path", "dup_group"]).set_index("path").dup_group
    (ROOT / "documentation/V2_MODEL_COMPARISON.md").write_text(report(models, scenes), encoding="utf-8", newline="\n")
    print("written")
