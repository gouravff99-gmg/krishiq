"""Is the shipped heatmap technically right, and does it point at what the model really used?

    python -m ml.evaluation.gradcam_check          # about a minute; writes reports/evaluation/gradcam/

Runs the exact model the phone ships (models/edge/<version>/model.onnx) on held-out photos:
  alignment     mirroring the photo must mirror the map (a transposed or shifted map would fail)
  class index   the map of the second-best class must differ from the map of the best one
  faithfulness  hiding the hottest fifth of the photo must hurt the prediction more than hiding a random or the coldest fifth
  border        share of the heat in the outer ring, where background usually is (uniform attention would give the ring's area)
"""
from __future__ import annotations

import argparse
import json

import cv2
import numpy as np
import onnxruntime as ort
import pandas as pd

from ml.data_preprocessing.transforms import eval_transform, load_rgb
from ml.explainability.gradcam import overlay
from ml.paths import MODELS, PROCESSED, REPORTS, ROOT

HIDE = 0.2


def normalise(cam: np.ndarray) -> np.ndarray | None:
    """Same steps as normaliseHeatmap() on the phone."""
    cam = np.maximum(cam, 0)
    span = cam.max() - cam.min()
    return None if span < 1e-6 else (cam - cam.min()) / span


def corr(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.corrcoef(a.ravel(), b.ravel())[0, 1])


def hide(x: np.ndarray, blurred: np.ndarray, cells: np.ndarray, n: int) -> np.ndarray:
    """Replace the chosen grid cells by a strongly blurred copy: removes detail without adding hard black shapes."""
    mask = np.zeros(n * n, np.float32)
    mask[cells] = 1
    mask = cv2.resize(mask.reshape(n, n), x.shape[1:][::-1], interpolation=cv2.INTER_NEAREST)
    return x * (1 - mask) + blurred * mask


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", default="v1.2.0")
    ap.add_argument("--per-class", type=int, default=10)
    a = ap.parse_args()
    bundle = MODELS / "edge" / a.version
    labels = json.loads((bundle / "labels.json").read_text(encoding="utf-8"))["labels"]
    size = json.loads((bundle / "preprocessing.json").read_text(encoding="utf-8"))["input_size"]
    model = ort.InferenceSession(str(bundle / "model.onnx"), providers=["CPUExecutionProvider"])
    run = lambda xs: model.run(["probs", "cams"], {"input": np.stack(xs).astype(np.float32)})  # noqa: E731

    s = pd.read_csv(PROCESSED / "splits.csv")
    s = s[s.split.isin(["test", "external"]) & s.label.isin(labels)]
    s = s.groupby(["split", "label"], group_keys=False).sample(a.per_class, random_state=3, replace=False)
    tf, rng, rows, sheet = eval_transform(size), np.random.default_rng(0), [], []
    for r in s.itertuples():
        rgb = load_rgb(str(ROOT / r.path))
        x = tf(image=rgb)["image"].numpy()
        blurred = cv2.GaussianBlur(x.transpose(1, 2, 0), (0, 0), 25).transpose(2, 0, 1)
        probs, cams = run([x, x[:, :, ::-1]])
        order = np.argsort(-probs[0])
        best = int(order[0])
        cam, mirrored, second = normalise(cams[0, best]), normalise(cams[1, best]), normalise(cams[0, order[1]])
        row = {"split": r.split, "label": r.label, "predicted": labels[best], "p": float(probs[0, best]), "has_map": cam is not None}
        if cam is not None:
            n = cam.shape[0]
            k, hot = round(HIDE * n * n), np.argsort(-cam.ravel())
            hidden = [hot[:k], hot[-k:], *(rng.permutation(n * n)[:k] for _ in range(3))]
            p = run([hide(x, blurred, c, n) for c in hidden])[0][:, best]
            ring = np.ones((n, n), bool)
            ring[1:-1, 1:-1] = False
            row |= {"mirror": corr(mirrored[:, ::-1], cam) if mirrored is not None else np.nan,
                    "wrong_mirror": corr(mirrored, cam) if mirrored is not None else np.nan,
                    "second_class": corr(second, cam) if second is not None else np.nan,
                    "drop_hot": row["p"] - p[0], "drop_cold": row["p"] - p[1], "drop_random": row["p"] - p[2:].mean(),
                    "border_heat": cam[ring].sum() / cam.sum(), "border_area": ring.mean()}
            if len([t for t in sheet if t[0] == (r.split, r.label)]) < 2:
                view = cv2.resize(rgb, (224, 224), interpolation=cv2.INTER_AREA)
                tile = np.hstack([view, overlay(view, cam)])
                cv2.putText(tile, f"{r.label} > {labels[best]} {probs[0, best]:.2f}", (4, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (255, 255, 255), 1, cv2.LINE_AA)
                sheet.append(((r.split, r.label), tile))
        rows.append(row)

    d, out = pd.DataFrame(rows), REPORTS / "evaluation" / "gradcam"
    out.mkdir(parents=True, exist_ok=True)
    d.to_csv(out / "gradcam_check.csv", index=False)
    d["hot_beats_random"] = (d.drop_hot > d.drop_random).where(d.has_map)
    d["border_ratio"] = d.border_heat / d.border_area
    cols = ["mirror", "wrong_mirror", "second_class", "drop_hot", "drop_random", "drop_cold", "hot_beats_random", "border_ratio"]
    table = pd.concat([d.groupby("split")[cols].mean(), d.groupby("predicted")[cols].mean()]).astype(float).round(3)
    table.insert(0, "photos", pd.concat([d.groupby("split").size(), d.groupby("predicted").size()]))
    (out / "gradcam_check.md").write_text(f"# Grad-CAM check\n\n{len(d)} photos, model bundle {a.version}, {int((~d.has_map).sum())} without a usable map.\n\n{table.to_markdown()}\n", encoding="utf-8")
    tiles = [t for _, t in sorted(sheet, key=lambda t: t[0])]
    tiles += [np.zeros_like(tiles[0])] * (-len(tiles) % 4)
    grid = np.vstack([np.hstack(tiles[i:i + 4]) for i in range(0, len(tiles), 4)])
    cv2.imwrite(str(out / "contact_sheet.jpg"), cv2.cvtColor(grid, cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 80])
    print(table.to_string())


if __name__ == "__main__":
    main()
