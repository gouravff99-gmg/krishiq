"""Which explanation method describes the deployed web model best, and what does the model look at?

    python -m ml.evaluation.gradcam_compare            # a few minutes on a CPU; writes reports/evaluation/gradcam/compare.md

Uses photos the deployed model was not trained on (its own test and outside splits).
  faithfulness  drop of the predicted probability when the hottest fifth of the photo is blurred away, against a random fifth
  mirror        a mirrored photo must give a mirrored map
  plant         photos on a plain floor only: share of the heat on the plant / share of the photo it covers. Above 1 = looks at the plant.
                In field photos the leaf cannot be separated from other plants by colour (tried and rejected), so those are judged by
                eye on the picture sheets compare_sheet_*.jpg (kept out of Git: dataset photos).
  watermark     a caption is printed into a corner: how much heat moves there, and does the answer change?
  light, size   the same photo darker, brighter and at 300 px: is the map still the same?
"""
from __future__ import annotations

import argparse
import time

import cv2
import numpy as np
import pandas as pd
import torch

from ml.data_preprocessing.transforms import eval_transform, load_rgb
from ml.edge import head_gradient
from ml.explainability.gradcam import edge_share, heatmap, overlay
from ml.inference.predictor import Predictor
from ml.paths import MODELS, PROCESSED, REPORTS, ROOT

HIDE = 0.2
SPLITS = PROCESSED / "splits_2026-12-29-a3168024ce89.csv"  # the split convnext-20261229-185831 was trained with


def scale(m: np.ndarray) -> np.ndarray:
    m = np.maximum(m, 0)
    return (m - m.min()) / max(float(m.max() - m.min()), 1e-9)


def corr(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.corrcoef(a.ravel(), b.ravel())[0, 1])


def plant_mask(rgb: np.ndarray, side: int = 256) -> np.ndarray | None:
    """Everything that is not plain, light, colourless floor; None unless most of the photo is such a floor."""
    hsv = cv2.cvtColor(cv2.resize(rgb, (side, side), interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2HSV)
    floor = cv2.morphologyEx(((hsv[..., 1] < 45) & (hsv[..., 2] > 110)).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
    plant = cv2.morphologyEx(1 - floor, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)).astype(bool)
    return plant if floor.mean() > 0.55 and plant.mean() > 0.03 else None


class Methods:
    """Every map is an (n, n) grid. The gradient of the head is constant over the picture, so all but `stage3` need one forward pass."""

    def __init__(self, p: Predictor):
        self.p, self.m = p, p.model

    @torch.no_grad()
    def features(self, x):
        f = self.m.forward_features(x)
        out = self.m.get_classifier()(self.m.forward_head(f, pre_logits=True))[:, :-1]
        return f, out, head_gradient(self.m, self.p.arch, f.mean((2, 3)))[:, :-1]

    def maps(self, x: torch.Tensor) -> tuple[int, np.ndarray, dict[str, np.ndarray]]:
        f, out, g = self.features(torch.cat([x, x.flip(3)]))
        c = int(out[0].argmax())
        plain = [scale((g[i, c][:, None, None] * f[i]).sum(0).numpy()) for i in (0, 1)]
        a, w = f[0], g[0, c][:, None, None]
        alpha = w**2 / (2 * w**2 + a.sum((1, 2), keepdim=True) * w**3 + 1e-9)
        return c, out[0].numpy(), {"grad-cam": plain[0], "grad-cam++": scale((alpha * w.clamp(min=0) * a).sum(0).numpy()),
                                   "grad-cam, mirrored copy averaged": scale(plain[0] + plain[1][:, ::-1])}

    def finer(self, x: torch.Tensor, c: int) -> np.ndarray:
        """Grad-CAM one stage earlier: 16 x 16 instead of 8 x 8."""
        with torch.enable_grad():
            kept = []
            h = self.m.stages[-2].register_forward_hook(lambda _m, _i, o: (o.retain_grad(), kept.append(o))[0])
            self.m(x.clone().requires_grad_(True))[0, c].backward()
            h.remove()
        a = kept[0]
        self.m.zero_grad(set_to_none=True)
        return scale((a.grad.mean((2, 3), keepdim=True) * a).sum(1)[0].detach().numpy())


def edge_warning(p: Predictor, photos: int) -> None:
    """Are answers wrong more often when the heat lies near the edge of the picture? Photos from other farms; sets gradcam.EDGE_HEAT."""
    s = pd.read_csv(SPLITS)
    s = s[(s.split == "external") & s.label.isin(p.classes)].sample(photos, random_state=5)
    tf, rows = eval_transform(p.size), []
    for i in range(0, len(s), 16):
        q = s.iloc[i:i + 16]
        a, out, g = Methods(p).features(torch.stack([tf(image=load_rgb(str(ROOT / x.replace("\\", "/"))))["image"] for x in q.path]))
        for y, o, w, fmap in zip(q.label, out, g, a, strict=True):
            c = int(o.argmax())
            rows.append((p.classes[c] == y, edge_share(scale((w[c][:, None, None] * fmap).sum(0).numpy()))))
    d = pd.DataFrame(rows, columns=["right", "edge"])
    lines = [f"| {t} | {(d.edge > t).mean():.0%} | {d[d.edge > t].right.mean():.0%} | {d[d.edge <= t].right.mean():.0%} |" for t in (0.3, 0.4, 0.45, 0.5, 0.55, 0.6)]
    text = f"# Heat near the edge of the picture\n\n{len(d)} photos from other farms, {d.right.mean():.1%} right.\n\n| Edge share above | Photos | Right above | Right below |\n|---|---|---|---|\n" + "\n".join(lines) + "\n"
    (REPORTS / "evaluation" / "gradcam" / "edge_warning.md").write_text(text, encoding="utf-8", newline="\n")
    print(text)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--edge", type=int, default=0, metavar="PHOTOS", help="only check the edge warning, on this many photos")
    ap.add_argument("--per-class", type=int, default=6)
    a = ap.parse_args()
    p = Predictor(MODELS / "best_model")
    if a.edge:
        return edge_warning(p, a.edge)
    x_of, methods, rng = eval_transform(p.size), Methods(p), np.random.default_rng(0)
    s = pd.read_csv(SPLITS)
    s = s[s.split.isin(["test", "external"]) & s.label.isin(p.classes)].groupby(["split", "label"], group_keys=False).sample(a.per_class, random_state=9)
    tensor = lambda rgb: x_of(image=rgb)["image"].unsqueeze(0)  # noqa: E731

    @torch.no_grad()
    def prob(xs: list[torch.Tensor], c: int) -> np.ndarray:
        z = p.model(torch.cat(xs))[:, :-1]
        return torch.softmax(z / p.t, 1)[:, c].numpy()

    rows, looks, sheet = [], [], []
    for r in s.itertuples():
        rgb = load_rgb(str(ROOT / r.path.replace("\\", "/")))
        x = tensor(rgb)
        c, _, maps = methods.maps(x)
        maps["grad-cam, finer layer"] = methods.finer(x, c)
        blurred = torch.from_numpy(cv2.GaussianBlur(x[0].permute(1, 2, 0).numpy(), (0, 0), 25)).permute(2, 0, 1)[None]

        def hide(order: np.ndarray, n: int) -> torch.Tensor:
            m = np.zeros(n * n, np.float32)
            m[order[: round(HIDE * n * n)]] = 1
            m = torch.from_numpy(cv2.resize(m.reshape(n, n), (p.size, p.size), interpolation=cv2.INTER_NEAREST))[None, None]
            return x * (1 - m) + blurred * m

        base, *rand = prob([x, *(hide(rng.permutation(64), 8) for _ in range(2))], c)
        mask, flipped = plant_mask(rgb), methods.maps(x.flip(3))[2]
        flipped["grad-cam, finer layer"] = methods.finer(x.flip(3), c)
        drops = base - prob([hide(np.argsort(-m.ravel()), m.shape[0]) for m in maps.values()], c)
        for (name, m), drop in zip(maps.items(), drops, strict=True):
            big = np.clip(cv2.resize(m.astype(np.float32), (256, 256), interpolation=cv2.INTER_LINEAR), 0, 1)
            rows.append({"method": name, "split": r.split, "label": r.label, "right": p.classes[c] == r.label, "drop_hot": drop, "drop_random": base - np.mean(rand),
                         "mirror": corr(flipped[name][:, ::-1], m), "plant": big[mask].sum() / big.sum() / mask.mean() if mask is not None else np.nan,
                         "edge_share": 1 - big[32:-32, 32:-32].sum() / big.sum()})
        m0 = maps["grad-cam"]
        view = cv2.resize(rgb, (230, 230), interpolation=cv2.INTER_AREA)
        tile = np.vstack([view, overlay(view, m0)])
        cv2.putText(tile, f"{len(sheet) + 1} {r.label} > {p.classes[c]}", (4, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 0), 1, cv2.LINE_AA)
        sheet.append(tile)
        look = {"split": r.split, "label": r.label, "right": p.classes[c] == r.label, "p": base, "edge": rows[-4]["edge_share"], "plant": rows[-4]["plant"]}
        for name, changed in (("darker", np.uint8(rgb * 0.6)), ("brighter", np.uint8(np.clip(rgb * 1.35, 0, 255))),
                              ("300 px", cv2.resize(rgb, None, fx=300 / max(rgb.shape), fy=300 / max(rgb.shape), interpolation=cv2.INTER_AREA))):
            c2, _, m2 = methods.maps(tensor(changed))
            look |= {f"{name}: same map": corr(m0, m2["grad-cam"]), f"{name}: same answer": c2 == c}
        marked, (h, w) = rgb.copy(), rgb.shape[:2]
        cv2.rectangle(marked, (0, int(h * 0.88)), (int(w * 0.5), h), (255, 255, 255), -1)
        cv2.putText(marked, "stock photo", (6, int(h * 0.96)), cv2.FONT_HERSHEY_SIMPLEX, w / 500, (200, 30, 30), 2, cv2.LINE_AA)
        c3, _, m3 = methods.maps(tensor(marked))
        box = lambda m: float(np.clip(cv2.resize(m.astype(np.float32), (256, 256)), 0, 1)[225:, :128].sum() / max(cv2.resize(m.astype(np.float32), (256, 256)).clip(0).sum(), 1e-9))  # noqa: E731
        looks.append(look | {"watermark: same answer": c3 == c, "watermark: heat there before": box(m0), "watermark: heat there after": box(m3["grad-cam"])})

    d, k = pd.DataFrame(rows), pd.DataFrame(looks)
    x = tensor(load_rgb(str(ROOT / s.path.iloc[0].replace("\\", "/"))))
    old, new = [], []
    for _ in range(8):
        t = time.perf_counter()
        with torch.no_grad():
            p.model(x)
        heatmap(p.model, p.arch, x.clone().requires_grad_(True), 0)
        old.append(time.perf_counter() - t)
        t = time.perf_counter()
        methods.features(x)
        new.append(time.perf_counter() - t)
    d["beats_random"] = d.drop_hot > d.drop_random
    table = d.groupby("method", sort=False)[["drop_hot", "drop_random", "beats_random", "mirror", "plant", "edge_share"]].mean().round(3)
    by = k.groupby("split").mean(numeric_only=True).round(3).T
    out = REPORTS / "evaluation" / "gradcam"
    sheet += [np.zeros_like(sheet[0])] * (-len(sheet) % 9)
    for i in range(0, len(sheet), 36):
        rows9 = [np.hstack(sheet[j:j + 9]) for j in range(i, min(i + 36, len(sheet)), 9)]
        cv2.imwrite(str(out / f"compare_sheet_{i // 36 + 1}.jpg"), cv2.cvtColor(np.vstack(rows9), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 82])
    d.to_csv(out / "compare_methods.csv", index=False), k.to_csv(out / "compare_attention.csv", index=False)
    text = (f"# Explanation methods compared\n\nDeployed web model `{p.cfg['model_version']}`, {len(k)} photos it was not trained on "
            f"({int((k.split == 'external').sum())} from other farms). {int(k.plant.notna().sum())} show a plant on a plain floor.\n\n## Methods\n\n{table.to_markdown()}\n\n"
            f"## What the model looks at (Grad-CAM)\n\n{by.to_markdown()}\n\n## Time for prediction and map, this computer's CPU while it was busy, median of 8\n\n"
            f"Before (two passes and a backward pass): {np.median(old) * 1000:.0f} ms. One pass: {np.median(new) * 1000:.0f} ms.\n")
    (out / "compare.md").write_text(text, encoding="utf-8", newline="\n")
    print(text)


if __name__ == "__main__":
    main()
