"""Export models/best_model to the versioned bundle the Android app ships, and prove it is equivalent.

    python scripts/deployment/export_edge.py --version v1.0.0 [--format fp32|fp16|int8] [--force]
    python scripts/deployment/export_edge.py --version v1.0.0 --text-only   # only refresh the disease guide

Builds FP32, FP16-weights and static-INT8 variants of the self-contained graph (ml/edge.py), runs all of them on
the whole internal test split and writes reports/deployment/edge_report.md. A variant is ACCEPTED only
if it gives the same final answer as PyTorch (status and class) on >= 99% of test images and no class
loses more than 0.01 F1. --format picks which accepted variant is shipped.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import time
from pathlib import Path

import numpy as np
import onnx
import onnxruntime as ort
import pandas as pd
import torch
from sklearn.metrics import f1_score

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "backend")]
from app.core.disease_info import DISEASES  # noqa: E402
from ml.data_preprocessing.transforms import MEAN, STD, eval_transform, load_rgb  # noqa: E402
from ml.edge import EdgeModel  # noqa: E402
from ml.paths import MODELS, PROCESSED, REPORTS  # noqa: E402
from ml.training.models import build_model  # noqa: E402
from ml.uncertainty import calibration as cal  # noqa: E402
from ml.uncertainty import quality  # noqa: E402

SCHEMA = 2  # must equal ModelBundle.SCHEMA in the Android app
OUTPUTS = ["logits", "probs", "sugarcane", "cams"]


def batches(df: pd.DataFrame, size: int, n: int = 32):
    tf = eval_transform(size)
    for i in range(0, len(df), n):
        yield np.stack([tf(image=load_rgb(str(ROOT / p)))["image"].numpy() for p in df.path[i : i + n]])


def run_all(fn, df: pd.DataFrame, size: int) -> list[np.ndarray]:
    parts = [fn(x) for x in batches(df, size)]
    return [np.concatenate(p) for p in zip(*parts)]


def answers(out: list[np.ndarray], op: dict) -> np.ndarray:
    """Final app answer per image: -2 not sugarcane, -1 uncertain, else class index."""
    _, probs, cane, _ = out
    best = np.where(probs.max(1) >= cal.limits(op, probs.shape[1])[probs.argmax(1)], probs.argmax(1), -1)
    return np.where(cane < op["sugarcane_threshold"], -2, best)


def session(path: Path) -> ort.InferenceSession:
    return ort.InferenceSession(str(path), providers=["CPUExecutionProvider"])


def latency_ms(s: ort.InferenceSession, size: int, runs: int = 40) -> float:
    x = np.random.default_rng(0).normal(size=(1, 3, size, size)).astype(np.float32)
    times = []
    for _ in range(runs + 5):
        t = time.perf_counter()
        s.run(None, {"input": x})
        times.append((time.perf_counter() - t) * 1000)
    return float(np.median(times[5:]))


def store_weights_as_fp16(model: onnx.ModelProto) -> onnx.ModelProto:
    """Half the file size, full speed: weights are saved in 16 bits and ONNX Runtime expands them once, while loading.
    Running the whole graph in FP16 was about ten times slower on a CPU."""
    g, casts = model.graph, []
    for w in g.initializer:
        if w.data_type == onnx.TensorProto.FLOAT and np.prod(w.dims) > 1024:
            name = w.name
            w.CopyFrom(onnx.numpy_helper.from_array(onnx.numpy_helper.to_array(w).astype(np.float16), f"{name}_fp16"))
            casts.append(onnx.helper.make_node("Cast", [f"{name}_fp16"], [name], to=onnx.TensorProto.FLOAT))
    for node in reversed(casts):
        g.node.insert(0, node)
    onnx.checker.check_model(model)
    return model


def build_variants(edge: EdgeModel, size: int, out: Path, calib: pd.DataFrame) -> dict[str, Path]:
    from onnxruntime.quantization import CalibrationDataReader, QuantFormat, QuantType, quantize_static
    from onnxruntime.quantization.shape_inference import quant_pre_process

    fp32 = out / "fp32.onnx"
    torch.onnx.export(edge, torch.randn(1, 3, size, size), str(fp32), opset_version=17, input_names=["input"],
                      output_names=OUTPUTS, dynamic_axes={n: {0: "batch"} for n in ["input", *OUTPUTS]})
    onnx.checker.check_model(str(fp32))

    fp16 = out / "fp16.onnx"
    onnx.save(store_weights_as_fp16(onnx.load(str(fp32))), str(fp16))

    class Reader(CalibrationDataReader):
        def __init__(self):
            self.it = ({"input": x} for x in batches(calib, size, 1))

        def get_next(self):
            return next(self.it, None)

    pre, int8 = out / "pre.onnx", out / "int8.onnx"
    quant_pre_process(str(fp32), str(pre))
    # Quantise the convolutional backbone only: 8-bit rounding would ruin the Grad-CAM matrices.
    quantize_static(str(pre), str(int8), Reader(), quant_format=QuantFormat.QDQ, per_channel=True,
                    weight_type=QuantType.QInt8, activation_type=QuantType.QUInt8, op_types_to_quantize=["Conv"])
    pre.unlink()
    return {"fp32": fp32, "fp16": fp16, "int8": int8}


def write_checksums(dst: Path) -> None:
    names = ["model.onnx", "bundle.json", "labels.json", "preprocessing.json", "metrics.json", "diseases.json"]
    sums = [f"{hashlib.sha256((dst / n).read_bytes()).hexdigest()}  {n}" for n in names]
    (dst / "checksums.txt").write_text("\n".join(sums) + "\n", encoding="utf-8", newline="\n")


def write_json(path: Path, content: dict) -> None:
    path.write_text(json.dumps(content, indent=2, ensure_ascii=False), encoding="utf-8", newline="\n")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", default="v1.0.0")
    ap.add_argument("--format", choices=["fp32", "fp16", "int8"], default="fp16")
    ap.add_argument("--force", action="store_true", help="replace an existing bundle of this version")
    ap.add_argument("--text-only", action="store_true", help="rewrite diseases.json of an existing bundle; the model stays as it is")
    a = ap.parse_args()
    dst = MODELS / "edge" / a.version
    if a.text_only:
        classes = json.loads((dst / "labels.json").read_text(encoding="utf-8"))["labels"]
        write_json(dst / "diseases.json", {c: DISEASES[c] for c in classes})
        write_checksums(dst)
        return print(f"refreshed the disease guide in {dst.relative_to(ROOT)}")
    if (dst / "model.onnx").exists() and not a.force:
        raise SystemExit(f"{dst.relative_to(ROOT)} already holds a model; use a new --version or --force")

    src = MODELS / "best_model"
    b = json.loads((src / "bundle.json").read_text(encoding="utf-8"))
    classes, size, op = b["classes"], b["img_size"], b["operating_point"]
    missing = [c for c in classes if c not in DISEASES]
    if missing:
        raise SystemExit(f"no guidance text for {missing}")
    model = build_model(b["arch"], len(classes), size, pretrained=False)
    model.load_state_dict(torch.load(src / "model.pt", map_location="cpu", weights_only=True))
    edge = EdgeModel(model, b["arch"], b["temperature"], b["operating_point"].get("multi", False)).eval()

    splits = pd.read_csv(PROCESSED / "splits.csv")
    test = splits[(splits.split == "test") & splits.label.isin(classes)].reset_index(drop=True)
    calib = splits[splits.split == "train"].groupby("label").sample(12, random_state=42).reset_index(drop=True)
    work = MODELS / "onnx"
    work.mkdir(parents=True, exist_ok=True)
    variants = build_variants(edge, size, work, calib)

    y = test.label.map({c: i for i, c in enumerate(classes)}).to_numpy()
    f1 = lambda probs: f1_score(y, probs.argmax(1), average=None, labels=range(len(classes)), zero_division=0)  # noqa: E731
    with torch.no_grad():
        ref = run_all(lambda x: [t.numpy() for t in edge(torch.from_numpy(x))], test, size)
    ref_ans, ref_f1 = answers(ref, op), f1(ref[1])

    rows = []
    for name, path in variants.items():
        s = session(path)
        out = run_all(lambda x: s.run(OUTPUTS, {"input": x}), test, size)
        agree, drop = float((answers(out, op) == ref_ans).mean()), float((ref_f1 - f1(out[1])).max())
        rows.append({"variant": name, "size_mb": path.stat().st_size / 1e6, "same_final_answer": agree,
                     "max_prob_diff": float(np.abs(out[1] - ref[1]).max()),
                     "max_sugarcane_diff": float(np.abs(out[2] - ref[2]).max()),
                     "accuracy": float((out[1].argmax(1) == y).mean()), "macro_f1": float(f1(out[1]).mean()),
                     "worst_class_f1_drop": drop, "desktop_ms": latency_ms(s, size),
                     "accepted": "ACCEPTED" if agree >= 0.99 and drop <= 0.01 else "REJECTED"})
        print(rows[-1], flush=True)
    chosen = next(r for r in rows if r["variant"] == a.format)
    if chosen["accepted"] != "ACCEPTED":
        raise SystemExit(f"{a.format} failed the acceptance rule; not exported")

    ev = json.loads((MODELS / "model_reports" / f"{b['arch']}_eval.json").read_text(encoding="utf-8"))
    files = {
        "bundle.json": {"schema_version": SCHEMA, "model_version": f"{a.version}-{b['model_version']}", "architecture": b["arch"],
                        "format": a.format, "dataset_version": b["dataset_version"], "evaluated_on": b["exported_at"][:10], "pilot": b["pilot"], "temperature": b["temperature"],
                        "operating_point": op, "input": {"name": "input", "shape": [1, 3, size, size], "type": "float32"},
                        "outputs": {"probs": "calibrated class probabilities, order of labels.json",
                                    "sugarcane": "probability that the photo shows sugarcane; below sugarcane_threshold = not sugarcane",
                                    "cams": "Grad-CAM per class; apply max(0, x), then scale to 0..1",
                                    "logits": "uncalibrated classifier output"}},
        "labels.json": {"labels": classes},
        "preprocessing.json": {"input_size": size, "layout": "NCHW", "channels": "RGB", "scale": 1 / 255, "mean": MEAN, "std": STD,
                               "resize": "squash whole image, area averaging",
                               "quality": {"long_side": 512, "min_side": quality.MIN_SIDE, "blur_min": quality.BLUR_MIN,
                                           "dark_max_mean": quality.DARK_MAX_MEAN, "bright_min_mean": quality.BRIGHT_MIN_MEAN,
                                           "clip_fraction": quality.CLIP_FRACTION}},
        "metrics.json": b["metrics"] | {"not_sugarcane": ev["not_sugarcane"], "unfamiliar_condition": ev["unfamiliar_condition"], "export": chosen},
        "diseases.json": {c: DISEASES[c] for c in classes},
    }
    dst.mkdir(parents=True, exist_ok=True)
    shutil.copy(variants[a.format], dst / "model.onnx")
    for name, content in files.items():
        write_json(dst / name, content)
    write_checksums(dst)

    rep = REPORTS / "deployment"
    rep.mkdir(parents=True, exist_ok=True)
    (rep / "edge_report.md").write_text(f"""# Edge export report

Model `{b['model_version']}` · shipped as **{a.format}** in `{dst.relative_to(ROOT).as_posix()}` · {len(test)} internal test images.
Accepted = same final answer (status and class) as PyTorch on ≥ 99 % of images and no class loses more than 0.01 F1.

{pd.DataFrame(rows).to_markdown(index=False, floatfmt='.4f')}

`desktop_ms` is this computer's CPU, batch 1. It does not predict phone speed.
""", encoding="utf-8")
    print(f"exported {a.format} to {dst.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
