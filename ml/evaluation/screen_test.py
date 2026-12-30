"""Test with REAL photos of REAL screens. Only this can show that screen photos work; the simulation cannot.

    python -m ml.evaluation.screen_test make                       # writes dataset/screen_test/show.html with held-out photos
    ... open it full screen on a laptop, phone or tablet and photograph every picture with a second phone ...
    python -m ml.evaluation.screen_test score <folder with your photos> --device "laptop, full brightness"

Order and file names do not matter: every photo is matched to the picture it shows by its details. Photos that cannot be
matched are listed and not scored. Results of each device are appended to reports/evaluation/screen_test.csv.
"""
from __future__ import annotations

import argparse
import html
from pathlib import Path

import cv2
import numpy as np
import pandas as pd

from ml.evaluation.robustness import wilson
from ml.paths import PROCESSED, REPORTS, ROOT

HOME = ROOT / "dataset/screen_test"
MIN_INLIERS = 15


def make(per_class: int) -> None:
    """Held-out photos only: outside farms where there are any, else the internal test."""
    df = pd.read_csv(PROCESSED / "splits.csv")
    classes = set(df[df.split == "train"].label) - {"not_sugarcane"}
    df = df[df.split.isin(["external", "test"]) & df.label.isin([c for c in classes if not c.startswith("unsupported__")])]
    df = df.sample(frac=1, random_state=42).sort_values("split", kind="stable").groupby("label").head(per_class).sample(frac=1, random_state=1)
    HOME.mkdir(parents=True, exist_ok=True)
    df = df.assign(path=df.raw_path)  # the original file, not our small copy
    df[["path", "label", "split", "source"]].to_csv(HOME / "shown.csv", index=False)
    slides = "".join(f'<img src="{html.escape((ROOT / p.replace(chr(92), "/")).as_uri())}">' for p in df.path)
    (HOME / "show.html").write_text(
        f"""<!doctype html><meta charset="utf-8"><title>KRISHIQ screen test</title>
<style>body{{margin:0;background:#000}}img{{display:none;width:100vw;height:100vh;object-fit:contain}}img.on{{display:block}}
p{{position:fixed;right:8px;bottom:0;color:#777;font:14px sans-serif}}</style>{slides}<p></p>
<script>const s=[...document.images];let i=0;function go(d){{s[i].className='';i=Math.min(s.length-1,Math.max(0,i+d));s[i].className='on';
document.querySelector('p').textContent=(i+1)+' / '+s.length}}go(0);onclick=()=>go(1);
onkeydown=e=>go(e.key==='ArrowLeft'||e.key==='Backspace'?-1:1)</script>""", encoding="utf-8")
    print(f"{len(df)} pictures in {HOME / 'show.html'} (F11 = full screen; click or arrow keys = next)")


def details(rgb: np.ndarray, side: int, n: int):
    k = side / max(rgb.shape[:2])
    gray = cv2.GaussianBlur(cv2.resize(cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY), None, fx=k, fy=k, interpolation=cv2.INTER_AREA), (0, 0), 1)
    points, desc = cv2.SIFT_create(n).detectAndCompute(gray, None)
    return np.float32([p.pt for p in points]), desc


def inliers(a, b) -> int:
    if a[1] is None or b[1] is None or min(len(a[1]), len(b[1])) < 8:
        return 0
    good = [m[0] for m in cv2.BFMatcher().knnMatch(a[1], b[1], k=2) if len(m) == 2 and m[0].distance < 0.8 * m[1].distance]
    if len(good) < 8:
        return 0
    _, mask = cv2.findHomography(a[0][[m.queryIdx for m in good]], b[0][[m.trainIdx for m in good]], cv2.RANSAC, 6)
    return 0 if mask is None else int(mask.sum())


def match(photo: np.ndarray, shown: list) -> int | None:
    """Index of the shown picture, or None when nothing fits clearly."""
    d = details(photo, 1000, 2500)
    scores = [inliers(s, d) for s in shown]
    order = np.argsort(scores)[::-1]
    best = scores[order[0]]
    second = scores[order[1]] if len(order) > 1 else 0
    return int(order[0]) if best >= MIN_INLIERS and best >= 1.5 * second else None


def score(folder: Path, device: str) -> None:
    from ml.inference.predictor import Predictor, decode

    shown = pd.read_csv(HOME / "shown.csv")
    known = [details(decode((ROOT / p).read_bytes()), 512, 1200) for p in shown.path]
    model = Predictor(ROOT / "models/best_model")
    rows, lost = [], []
    for f in sorted(p for p in folder.iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp")):
        data = f.read_bytes()
        i = match(decode(data), known)
        if i is None:
            lost.append(f.name)
            continue
        r = model.predict(data, explain=False)
        rows.append({"device": device, "photo": f.name, "shown": shown.path[i], "true": shown.label[i], "split": shown.split[i],
                     "status": r.status, "predicted": r.predicted_class, "confidence": r.confidence, "right": r.predicted_class == shown.label[i],
                     "original_right": model.predict((ROOT / shown.path[i]).read_bytes(), explain=False).predicted_class == shown.label[i],
                     "model": model.cfg.get("model_version")})
    if lost:
        print(f"{len(lost)} photos could not be matched and are not scored: {', '.join(lost)}")
    if not rows:
        raise SystemExit("nothing to score")
    res = pd.DataFrame(rows)
    out = REPORTS / "evaluation/screen_test.csv"
    res.to_csv(out, mode="a", header=not out.exists(), index=False)
    n, k, sure = len(res), int(res.right.sum()), res[res.status == "reliable"]
    lo, hi = wilson(k, n)
    print(f"{device}: {k}/{n} right = {k / n:.0%} (95% interval {lo:.0%}-{hi:.0%}); same pictures, original files: {res.original_right.mean():.0%}")
    print(f"confident answers: {len(sure)}/{n}, of those right: {sure.right.mean():.0%}" if len(sure) else "no confident answers")
    print(res.groupby("true").right.agg(["size", "mean"]).to_string())


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("make").add_argument("--per-class", type=int, default=5)
    s = sub.add_parser("score")
    s.add_argument("folder", type=Path)
    s.add_argument("--device", required=True)
    a = ap.parse_args()
    make(a.per_class) if a.cmd == "make" else score(a.folder, a.device)


if __name__ == "__main__":
    main()
