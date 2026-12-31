"""Leakage and label audit over every photo: training candidates, blind tests, Karnataka and the reserved final test.

    python -m ml.data_validation.leakage fingerprints   # about 8 minutes
    python -m ml.data_validation.leakage pairs          # about 2 minutes on a GPU
    python -m ml.data_validation.leakage labels         # 1 minute

The upright perceptual hash of ml/duplicate_detection misses rotated copies and neighbouring shots. In `bandal_2024` it missed 5,081 photos
that are another photo of the set turned by 180 degrees. So every photo gets hashes in 8 orientations and the features of an ImageNet network
that never saw our labels. No photo of a blind or reserved test is scored here; they are only compared with the training candidates.

Writes dataset/processed/v7/: fingerprints.csv, features.npy, pairs.pkl, labels.csv. Used by ml/data_preprocessing/build_experiments.py.
"""
from __future__ import annotations

import io
import sys
import zipfile
from concurrent.futures import ProcessPoolExecutor

import cv2
import numpy as np
import pandas as pd
from PIL import Image, ImageOps

from ml.data_preprocessing.pandavapura import HOME
from ml.paths import PROCESSED, RAW, ROOT

OUT = PROCESSED / "v7"
JEMBER = RAW / "source_20_jember/archives/jember.zip"
_zip = None


def phash(gray: np.ndarray) -> str:
    c = cv2.dct(cv2.resize(gray, (32, 32), interpolation=cv2.INTER_AREA).astype(np.float32))[:8, :8]
    return np.packbits(c > np.median(c)).tobytes().hex()


def orientations(gray: np.ndarray) -> list[str]:
    """0-3: turned by 0, 90, 180, 270 degrees; 4-7: the same, mirrored."""
    return [phash(np.rot90(g, k).copy()) for g in (gray, gray[:, ::-1]) for k in range(4)]


def read(row: tuple) -> tuple[tuple, np.ndarray]:
    """(pool, key, file to decode, file with the camera data) -> camera, time, GPS, hashes, small picture."""
    global _zip
    pool, key, file, original = row
    gps = ""
    try:
        if pool == "jember":
            _zip = _zip or zipfile.ZipFile(JEMBER)
            file = original = io.BytesIO(_zip.read(file))
        with Image.open(original) as im:
            e = im.getexif()
            camera = str(e.get(272) or "").strip("\0 ")
            time, g = str(e.get_ifd(0x8769).get(36867) or e.get(306) or ""), e.get_ifd(0x8825)
            if 2 in g and 4 in g:
                try:
                    gps = "%.5f,%.5f" % tuple(float(g[k][0]) + float(g[k][1]) / 60 + float(g[k][2]) / 3600 for k in (2, 4))
                except (TypeError, IndexError, ZeroDivisionError, ValueError):
                    pass
        with Image.open(file) as im:
            im.draft("RGB", (300, 300))
            x = cv2.resize(np.asarray(ImageOps.exif_transpose(im).convert("RGB")), (224, 224), interpolation=cv2.INTER_AREA)
        return (pool, key, camera, time, gps, *orientations(cv2.cvtColor(x, cv2.COLOR_RGB2GRAY)), ""), x
    except Exception as e:  # reported in the `error` column and counted by build_experiments
        return (pool, key, "", "", "", *[""] * 8, repr(e)[:200]), np.zeros((224, 224, 3), np.uint8)


def rows() -> list[tuple]:
    v4 = pd.read_csv(PROCESSED / "v4/splits.csv", low_memory=False)
    v6 = pd.read_csv(PROCESSED / "v6_invalid/splits.csv", low_memory=False)
    d = pd.concat([v4, v6[v6.source == "mandya_vcfarm_2026"]])
    out = [("pool", r, ROOT / p, ROOT / r) for r, p in zip(d.raw_path, d.path)]
    blind = pd.read_csv(ROOT / "dataset/blind_test/index.csv")
    out += [(f"blind_{s}", p, ROOT / p, ROOT / p) for s, p in zip(blind.source, blind.path)]
    for r in pd.read_csv(HOME / "sessions.csv").itertuples():
        side = "test" if r.test else "train"
        f = HOME / "extracted" / side / r.label / r.file
        out.append((f"pandavapura_{side}", f"{r.label}/{r.file}", f, f))
    with zipfile.ZipFile(JEMBER) as z:
        out += [("jember", n, n, n) for n in z.namelist() if n.lower().endswith((".jpg", ".jpeg", ".png"))]
    return out


def fingerprints() -> None:
    import timm
    import torch

    from ml.training.models import ARCHS, device
    dev = device()
    net = timm.create_model(ARCHS["convnext"], pretrained=True, num_classes=0).eval().to(dev)
    mean, std = (torch.tensor(v, device=dev).view(1, 3, 1, 1) for v in ([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]))
    meta, feats, batch, todo = [], [], [], rows()

    @torch.no_grad()
    def flush() -> None:
        x = torch.from_numpy(np.stack(batch)).to(dev).permute(0, 3, 1, 2).float() / 255
        feats.append(net((x - mean) / std).float().cpu().numpy().astype(np.float16))
        batch.clear()

    with ProcessPoolExecutor(7) as pool:
        for m, x in pool.map(read, todo, chunksize=32):
            meta.append(m), batch.append(x)
            if len(batch) == 128:
                flush()
    if batch:
        flush()
    OUT.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(meta, columns=["pool", "key", "camera", "time", "gps", *[f"h{k}" for k in range(8)], "error"]).to_csv(OUT / "fingerprints.csv", index=False)
    np.save(OUT / "features.npy", np.concatenate(feats))


def same_scene(ham: pd.Series, cos: pd.Series) -> pd.Series:
    """Checked by eye on 42 pairs: every pair it names is the same scene. It still misses some shots of one leaf from another angle."""
    return (ham <= 2) | (ham <= 6) & (cos >= 0.80) | (ham <= 10) & (cos >= 0.93) | (cos >= 0.975)


def pairs() -> None:
    import torch

    from ml.training.models import device
    dev, f = device(), pd.read_csv(OUT / "fingerprints.csv", dtype=str, keep_default_na=False)
    ok = (f.error == "").to_numpy()
    bits = [torch.from_numpy(np.stack([np.unpackbits(np.frombuffer(bytes.fromhex(h or "0" * 16), np.uint8)) for h in f[f"h{k}"]]).astype(np.float32) * 2 - 1).to(dev)
            for k in range(8)]
    e = torch.from_numpy(np.load(OUT / "features.npy").astype(np.float32)).to(dev)
    e, found, step = e / e.norm(dim=1, keepdim=True).clamp_min(1e-6), [], 512
    for s in range(0, len(f), step):
        cos = e[s:s + step] @ e.T
        ham, turn = torch.full_like(cos, 99), torch.zeros_like(cos, dtype=torch.uint8)
        for k, b in enumerate(bits):
            h = (64 - bits[0][s:s + step] @ b.T) / 2
            closer = h < ham
            ham[closer], turn[closer] = h[closer], k
        i, j = torch.nonzero((ham <= 2) | (ham <= 10) & (cos >= 0.80) | (cos >= 0.975), as_tuple=True)
        i, j = i[i + s < j], j[i + s < j]
        found.append(np.stack([v.cpu().numpy() for v in (i + s, j, ham[i, j], turn[i, j], cos[i, j])], 1))
    p = pd.DataFrame(np.concatenate(found), columns=["i", "j", "ham", "turn", "cos"]).astype({"i": int, "j": int, "ham": int, "turn": int})
    p = p[ok[p.i] & ok[p.j]]
    p = p[same_scene(p.ham, p.cos)]
    p.to_pickle(OUT / "pairs.pkl")
    print(len(p), "pairs show the same scene")


def labels() -> None:
    """Out-of-fold linear probe on the neutral features. A photo is suspect when the probe is sure of another label. That is a reason
    to ask an expert, not a correction: many of these leaves really show two conditions."""
    import torch
    from sklearn.model_selection import StratifiedGroupKFold

    from ml.training.models import device
    f, v4 = pd.read_csv(OUT / "fingerprints.csv", dtype=str, keep_default_na=False), pd.read_csv(PROCESSED / "v4/splits.csv", low_memory=False).set_index("raw_path")
    d = f[["pool", "key"]].join(v4[["label", "source", "dup_group"]], on="key")
    use = ((d.pool == "pool") & d.label.notna() & ~d.source.fillna("").str.startswith("ood_")).to_numpy()
    x, d = np.load(OUT / "features.npy")[use].astype(np.float32), d[use].reset_index(drop=True)
    x /= np.linalg.norm(x, axis=1, keepdims=True)
    x = (x - x.mean(0)) / x.std(0)
    names, y = np.unique(d.label, return_inverse=True)
    dev, prob = device(), np.zeros((len(d), len(names)), np.float32)
    for tr, te in StratifiedGroupKFold(5, shuffle=True, random_state=0).split(x, y, d.dup_group):
        torch.manual_seed(0)
        a, b = torch.from_numpy(x[tr]).to(dev), torch.from_numpy(y[tr]).to(dev)
        w = 1 / np.sqrt(np.bincount(y[tr], minlength=len(names)).clip(1))
        w, net = torch.tensor(w / w.mean(), dtype=torch.float32, device=dev), torch.nn.Linear(x.shape[1], len(names)).to(dev)
        opt = torch.optim.AdamW(net.parameters(), 1e-3, weight_decay=0.05)
        for _ in range(15):
            for i in torch.randperm(len(a), device=dev).split(512):
                opt.zero_grad()
                torch.nn.functional.cross_entropy(net(a[i]), b[i], w).backward()
                opt.step()
        with torch.no_grad():
            prob[te] = net(torch.from_numpy(x[te]).to(dev)).softmax(1).cpu().numpy()
    d["answer"], d["p_answer"], d["p_label"] = names[prob.argmax(1)], prob.max(1), prob[np.arange(len(d)), y]
    d["suspect"] = (d.answer != d.label) & (d.p_answer > 0.8) & (d.p_label < 0.05)
    d.drop(columns=["pool", "dup_group"]).to_csv(OUT / "labels.csv", index=False)
    print(f"{(d.answer == d.label).mean():.1%} agree, {d.suspect.sum()} suspect of {len(d)}")


if __name__ == "__main__":
    {"fingerprints": fingerprints, "pairs": pairs, "labels": labels}[sys.argv[1]]()
