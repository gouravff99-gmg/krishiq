"""Blind test on photo collections that no model of this project was trained, tuned or selected on.

    python -m ml.evaluation.blind_test prepare                       # after the downloads named in SOURCES
    python -m ml.evaluation.blind_test score --bundle models/edge/v1.2.0
    python -m ml.evaluation.blind_test score --run convnext/<run_id>

Rules, written down before the first result was seen (30 December 2026):
* The photos are never used for training, thresholds, model choice or augmentation design. `rushizzz` and `alikhan` state no
  licence, so they may only be looked at and measured here, never trained on, copied into the app or passed on.
* Photos of the same leaf are one scene (same perceptual hash group, or taken within GAP seconds). Intervals resample scenes,
  not photos, because fifty shots of one leaf are not fifty leaves. Photos near-identical to any project photo are dropped.
* `rushizzz` mixes sources: 1,712 of its photos repeat this project's own data (dropped), others are web search thumbnails
  ("OIP") whose labels nobody checked. Of its sugarcane photos only those with a camera file name count. Also decided before scoring.
* Added on 31 December 2026, before their first score: `soundar` (300 camera photos) and `spbdd` (pokkah boeng, China; no licence stated
  either). In `spbdd` one plant is one scene, and the black padding, which no phone photo has, is cut off.
* Labels are taken as the source states them. Doubtful labels are reported, never corrected or removed.
* Accuracy = the leading condition equals the label, over all photos of supported conditions. Refused photos count as wrong.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime
from pathlib import Path

import cv2
import imagehash
import numpy as np
import pandas as pd
from PIL import Image, ImageOps

from ml.data_preprocessing.build_splits import trim_black
from ml.data_preprocessing.transforms import eval_transform, load_rgb
from ml.duplicate_detection.find_duplicates import near_pairs, phash_bits, union_find
from ml.paths import METADATA, RAW, REPORTS, ROOT
from ml.uncertainty import calibration as cal

OUT = ROOT / "dataset/blind_test"
GAP = 20  # seconds
SAME_SCENE_BITS, SAME_PHOTO_BITS = 10, 6
# "Unhealthy" is red rot: the page of `alikhan` describes the set as "binary classification for the red rot".
# folder name in the source -> class; None = sugarcane with a condition the app does not cover; "-" = not sugarcane
SOURCES = {
    "rushizzz": ("source_12_rushizzz", {"RedRot": "red_rot", "Healthy": "healthy", "Mosaic": "mosaic", "Rust": "rust",
                                        "Wolly Aphid": None, "no_sugarcane": "-"}),
    "alikhan": ("source_13_alikhan", {"Healthy": "healthy", "healthy": "healthy",
                                       "Unhealthy": "red_rot", "unhealthy": "red_rot"}),
    "soundar": ("source_16_soundar", {"Healthy": "healthy", "Red Rot": "red_rot", "Bacterial Blight": None}),
    # severity grades of one disease; several photos per plant, padded to a square with black
    "spbdd": ("source_17_spbdd", {"Healthy": "healthy", "Mild": "pokkah_boeng", "Moderate": "pokkah_boeng", "Severe": "pokkah_boeng"}),
}


def shot_time(f: Path) -> float | None:
    m = re.match(r"(?:IMG_?|PXL_)?(\d{8})_(\d{6})", f.stem)
    return datetime.strptime("".join(m.groups()), "%Y%m%d%H%M%S").timestamp() if m else None


def prepare() -> None:
    try:
        import pillow_heif

        pillow_heif.register_heif_opener()
    except ImportError:
        print("pillow-heif is missing: HEIC photos will fail to open")
    project = pd.read_csv(METADATA / "inventory.csv").dropna(subset=["phash"])
    rows = []
    for key, (folder, labels) in SOURCES.items():
        files = [f for f in sorted((RAW / folder / "extracted").rglob("*")) if f.suffix.lower() in (".jpg", ".jpeg", ".png", ".heic", ".webp")]
        unknown = {f.parent.name for f in files} - set(labels)
        if unknown:
            raise SystemExit(f"{key}: folders without a decision: {sorted(unknown)}")
        copies = set()
        for i, f in enumerate(files):
            digest = hashlib.sha256(f.read_bytes()).hexdigest()
            if digest in copies:  # the same file twice counts once
                continue
            copies.add(digest)
            try:
                with Image.open(f) as im:
                    im.draft("RGB", (1100, 1100))
                    im = ImageOps.exif_transpose(im).convert("RGB")
            except OSError as e:
                print("unreadable", f.name, e)
                continue
            if key == "spbdd":
                im = Image.fromarray(trim_black(np.asarray(im)))
            dst = OUT / key / f"{i:05d}.jpg"
            dst.parent.mkdir(parents=True, exist_ok=True)
            a, k = np.asarray(im), min(1.0, 512 / max(im.size))
            cv2.imwrite(str(dst), cv2.resize(a, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 95])
            rows.append({"source": key, "file": str(f.relative_to(RAW)), "path": str(dst.relative_to(ROOT)), "folder": f.parent.name,
                         "label": labels[f.parent.name], "phash": str(imagehash.phash(im)), "time": shot_time(f)})
        print(key, sum(r["source"] == key for r in rows), "photos")
    d = pd.DataFrame(rows)
    d["label"] = d.label.fillna("unsupported").replace("-", "not_sugarcane")
    both = pd.concat([d.phash, project.phash], ignore_index=True)
    seen = {i for i, j, _ in near_pairs(phash_bits(both), SAME_PHOTO_BITS) if i < len(d) <= j}
    pairs = [(i, j) for i, j, _ in near_pairs(phash_bits(d.phash), SAME_SCENE_BITS) if d.source[i] == d.source[j] and d.label[i] == d.label[j]]
    for _, g in d.dropna(subset=["time"]).groupby(["source", "label"]):
        g = g.sort_values("time")
        pairs += [(a, b) for a, b, dt in zip(g.index[:-1], g.index[1:], g.time.diff()[1:], strict=True) if dt <= GAP]
    plants = d[d.source == "spbdd"].file.map(lambda f: Path(f).stem.split("_")[0])
    pairs += [(g[0], x) for g in plants.groupby(plants).groups.values() for x in g[1:]]
    d["scene"] = union_find(len(d), pairs)
    d["in_project"] = [i in seen for i in range(len(d))]
    camera = d.file.map(lambda f: bool(re.match(r"(IMG_?|PXL_)?\d{8}_\d{6}", Path(f).stem)))
    d["counts"] = ~d.in_project & ((d.source != "rushizzz") | camera | (d.label == "not_sugarcane"))
    d.to_csv(OUT / "index.csv", index=False)
    print(d.groupby(["source", "label"]).agg(photos=("path", "size"), scenes=("scene", "nunique"), already_in_project=("in_project", "sum"), counts=("counts", "sum")).to_string())


def interval(hit: np.ndarray, scene: np.ndarray, n: int = 2000) -> tuple[float, float]:
    """95 % bootstrap interval over scenes."""
    s = pd.DataFrame({"h": hit, "s": scene}).groupby("s").h.agg(["sum", "size"]).to_numpy(float)
    pick = np.random.default_rng(0).integers(0, len(s), (n, len(s)))
    r = s[pick, 0].sum(1) / s[pick, 1].sum(1)
    return float(np.quantile(r, 0.025)), float(np.quantile(r, 0.975))


def run_bundle(folder: Path, paths: list[str]):
    """The exact files the phone uses."""
    import onnxruntime as ort

    j = lambda n: json.loads((folder / n).read_text(encoding="utf-8"))  # noqa: E731
    size, names, op = j("preprocessing.json")["input_size"], j("labels.json")["labels"], j("bundle.json")["operating_point"]
    s, tf, P, C = ort.InferenceSession(str(folder / "model.onnx"), providers=["CPUExecutionProvider"]), eval_transform(size), [], []
    for i in range(0, len(paths), 16):
        x = np.stack([tf(image=load_rgb(str(ROOT / p)))["image"].numpy() for p in paths[i:i + 16]])
        probs, cane = s.run(["probs", "sugarcane"], {"input": x})
        P.append(probs), C.append(cane)
    return np.concatenate(P), np.concatenate(C), names, op


def run_model(spec: str, paths: list[str]):
    from ml.evaluation.evaluate import infer, load_run
    from ml.training.models import device
    arch, run = spec.split("/")
    model, meta, folder, _ = load_run(arch, run)
    ev, dev = json.loads((folder / "eval.json").read_text(encoding="utf-8")), device()
    p = infer(model.to(dev), pd.DataFrame({"path": paths, "label": "x"}), meta["classes"], eval_transform(meta["img_size"]), dev)
    return cal.probabilities(p["logits"], ev["temperature"], ev["operating_point"].get("multi", False)), p["sugarcane"], meta["classes"], ev["operating_point"]


def score(name: str, result) -> dict:
    d = pd.read_csv(OUT / "index.csv")
    probs, cane, names, op = result(d.path.tolist())
    names = np.array(names)
    d["top"], d["p"], d["cane"] = names[probs.argmax(1)], probs.max(1), cane
    d["answer"] = np.select([d.cane < op["sugarcane_threshold"], d.p < cal.limits(op, len(names))[probs.argmax(1)]], ["refused", "uncertain"], "confident")
    d["hit"] = (d.top == d.label) & (d.answer != "refused")
    d.to_csv(OUT / f"answers_{name}.csv", index=False)
    # one experimental model trains on the authors' train and val plants of `spbdd`, so only their test plants count, for every model
    d = d[(d.source != "spbdd") | d.file.str.contains(r"[\\/]test[\\/]")]
    d, out = d[d.counts], {"model": name, "threshold": op["confidence_threshold"], "sources": {}}
    for src, g in d.groupby("source"):
        k = g[g.label.isin(names)]
        sure = k[k.answer == "confident"]
        r = {"photos": len(k), "scenes": int(k.scene.nunique()), "accuracy": float(k.hit.mean()), "accuracy_95ci": interval(k.hit.to_numpy(), k.scene.to_numpy()),
             "balanced_accuracy": float(k.groupby("label").hit.mean().mean()), "confident": len(sure) / len(k),
             "confident_right": float(sure.hit.mean()) if len(sure) else None, "classes": {}}
        for c, q in k.groupby("label"):
            r["classes"][c] = {"photos": len(q), "scenes": int(q.scene.nunique()), "recall": float(q.hit.mean()),
                               "recall_95ci": interval(q.hit.to_numpy(), q.scene.to_numpy()), "precision": float((k.label[k.top == c] == c).mean()) if (k.top == c).any() else None,
                               "answered": q.top.where(q.answer != "refused", "refused").value_counts().to_dict()}
        for other in ("unsupported", "not_sugarcane"):
            q = g[g.label == other]
            if len(q):
                r[other] = {"photos": len(q), **q.answer.value_counts(normalize=True).round(4).to_dict()}
        out["sources"][src] = r
    f = REPORTS / "evaluation/blind_test.json"
    old = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    f.write_text(json.dumps(old | {name: out}, indent=2), encoding="utf-8")
    print(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=("prepare", "score"))
    ap.add_argument("--bundle", type=Path)
    ap.add_argument("--run")
    a = ap.parse_args()
    if a.step == "prepare":
        prepare()
    elif a.bundle:
        score(f"bundle_{a.bundle.name}", lambda p: run_bundle(ROOT / a.bundle, p))
    else:
        score(a.run.replace("/", "_"), lambda p: run_model(a.run, p))
