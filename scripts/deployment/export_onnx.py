"""Export the selected model to ONNX and validate FP32 / FP16 / INT8 variants against PyTorch.

    python scripts/deployment/export_onnx.py

Outputs models/onnx/krishik_{fp32,fp16,int8}.onnx and reports/deployment/onnx_report.md.
A variant is marked ACCEPTED only if, versus the PyTorch baseline, top-1 agreement is >= 99% and no
class loses more than PER_CLASS_F1_TOL F1 on the evaluation set (external test if present, otherwise
internal test - stated in the report).
"""
from __future__ import annotations

import json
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
sys.path.insert(0, str(ROOT))
from ml.data_preprocessing.transforms import eval_transform, load_rgb  # noqa: E402
from ml.paths import MODELS, PROCESSED, REPORTS  # noqa: E402
from ml.training.models import build_model, logits_and_features  # noqa: E402

PER_CLASS_F1_TOL = 0.01
OUT = MODELS / "onnx"


class Wrapped(torch.nn.Module):
    def __init__(self, m):
        super().__init__()
        self.m = m

    def forward(self, x):
        return logits_and_features(self.m, x)


def batch_inputs(df: pd.DataFrame, size: int) -> np.ndarray:
    tf = eval_transform(size)
    return np.stack([tf(image=load_rgb(str(ROOT / p)))["image"].numpy() for p in df.path]).astype(np.float32)


def ort_logits(path: Path, x: np.ndarray) -> np.ndarray:
    s = ort.InferenceSession(str(path), providers=["CPUExecutionProvider"])
    in_type = s.get_inputs()[0].type
    xx = x.astype(np.float16) if "float16" in in_type else x
    return np.concatenate([s.run(["logits"], {"input": xx[i : i + 32]})[0] for i in range(0, len(xx), 32)]).astype(np.float32)


def latency(path: Path, size: int, runs: int = 30) -> float:
    s = ort.InferenceSession(str(path), providers=["CPUExecutionProvider"])
    x = np.random.rand(1, 3, size, size).astype(np.float16 if "float16" in s.get_inputs()[0].type else np.float32)
    for _ in range(5):
        s.run(None, {"input": x})
    t = time.perf_counter()
    for _ in range(runs):
        s.run(None, {"input": x})
    return (time.perf_counter() - t) / runs * 1000


def main() -> None:
    b = json.loads((MODELS / "best_model" / "bundle.json").read_text(encoding="utf-8"))
    classes, size = b["classes"], b["img_size"]
    model = build_model(b["arch"], len(classes), size, pretrained=False)
    model.load_state_dict(torch.load(MODELS / "best_model" / "model.pt", map_location="cpu", weights_only=True))
    model.eval()
    OUT.mkdir(parents=True, exist_ok=True)

    fp32 = OUT / "krishik_fp32.onnx"
    torch.onnx.export(Wrapped(model), torch.randn(1, 3, size, size), str(fp32), opset_version=17,
                      input_names=["input"], output_names=["logits", "domain", "features"],
                      dynamic_axes={"input": {0: "batch"}, "logits": {0: "batch"}, "domain": {0: "batch"}, "features": {0: "batch"}})
    onnx.checker.check_model(str(fp32))

    from onnxconverter_common import float16
    fp16 = OUT / "krishik_fp16.onnx"
    onnx.save(float16.convert_float_to_float16(onnx.load(str(fp32)), keep_io_types=True), str(fp16))

    from onnxruntime.quantization import QuantType, quantize_dynamic
    int8 = OUT / "krishik_int8.onnx"
    quantize_dynamic(str(fp32), str(int8), weight_type=QuantType.QInt8)

    splits = pd.read_csv(PROCESSED / "splits.csv")
    idx = {c: i for i, c in enumerate(classes)}
    ext = splits[(splits.split == "external") & splits.label.isin(classes)]
    eval_name = "external" if len(ext) else "test (no external set available)"
    ev = ext if len(ext) else splits[splits.split == "test"]
    y = ev.label.map(idx).to_numpy()
    x = batch_inputs(ev, size)
    with torch.no_grad():
        ref = np.concatenate([model(torch.from_numpy(x[i : i + 32])).numpy() for i in range(0, len(x), 32)])
    ref_pred = ref.argmax(1)
    ref_f1 = f1_score(y, ref_pred, average=None, labels=range(len(classes)), zero_division=0)

    rows = [{"variant": "pytorch_fp32", "size_mb": (MODELS / "best_model" / "model.pt").stat().st_size / 1e6,
             "max_abs_logit_diff": 0.0, "top1_agreement": 1.0, "accuracy": float((ref_pred == y).mean()),
             "macro_f1": float(ref_f1.mean()), "worst_class_f1_drop": 0.0, "latency_ms_cpu": None, "accepted": "baseline"}]
    for name, path in (("onnx_fp32", fp32), ("onnx_fp16", fp16), ("onnx_int8", int8)):
        lg = ort_logits(path, x)
        pred = lg.argmax(1)
        f1 = f1_score(y, pred, average=None, labels=range(len(classes)), zero_division=0)
        agree = float((pred == ref_pred).mean())
        drop = float((ref_f1 - f1).max())
        rows.append({"variant": name, "size_mb": path.stat().st_size / 1e6,
                     "max_abs_logit_diff": float(np.abs(lg - ref).max()), "top1_agreement": agree,
                     "accuracy": float((pred == y).mean()), "macro_f1": float(f1.mean()),
                     "worst_class_f1_drop": drop, "latency_ms_cpu": latency(path, size),
                     "accepted": "ACCEPTED" if agree >= 0.99 and drop <= PER_CLASS_F1_TOL else "REJECTED"})
        print(rows[-1])

    df = pd.DataFrame(rows)
    (REPORTS / "deployment").mkdir(parents=True, exist_ok=True)
    md = f"""# ONNX export and edge optimisation

Model: `{b['model_version']}` ({b['arch']}), input {size}×{size}, opset 17, outputs `logits` and `features`
(features are needed on-device for the OOD gate; temperature and thresholds come from `bundle.json`).

Evaluation set for the acceptance rule: **{eval_name}**, n = {len(ev)}.
Acceptance: top-1 agreement with PyTorch ≥ 99 % **and** no class loses more than {PER_CLASS_F1_TOL} F1.

{df.to_markdown(index=False, floatfmt='.4f')}

Latency = ONNX Runtime CPUExecutionProvider, batch 1, this machine. Mobile latency must be measured on
the target phone.

## Android notes
* **ONNX Runtime Mobile** (`onnxruntime-android`) runs these files directly; use the NNAPI or XNNPACK
  execution provider for acceleration. INT8 dynamic quantisation suits CPU/XNNPACK.
* **LiteRT (TFLite)** is the alternative when GPU/NPU delegates are needed; it needs an ONNX→TF or
  `ai-edge-torch` conversion that must be re-validated with this same script's acceptance rule.
* Ship the variant marked ACCEPTED with the smallest size; never ship a REJECTED one.
"""
    (REPORTS / "deployment" / "onnx_report.md").write_text(md, encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
