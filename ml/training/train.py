"""Fine-tune one architecture on the train split, select the epoch on validation macro-F1.

    python -m ml.training.train --arch convnext
    python -m ml.training.train --arch convnext --head multi               # one yes/no per condition instead of one choice
    python -m ml.training.train --arch dinov2 --epochs 2 --max-batches 20   # smoke / pilot run
    python -m ml.training.train --arch convnext --resume 20260101-120000    # continue an interrupted run

Outputs: experiments/<arch>/runs/<run_id>/{best.pt, history.json, config.json} and an MLflow run
in ./mlruns. The internal test and external test splits are never touched here.
"""
from __future__ import annotations

import argparse
import json
import math
import platform
import random
import time
from datetime import datetime

import mlflow
import numpy as np
import pandas as pd
import torch
import yaml
from sklearn.metrics import f1_score
from torch import nn
from torch.nn import functional as F
from timm.utils import ModelEmaV2
from torch.utils.data import DataLoader, WeightedRandomSampler

from ml.data_preprocessing.dataset import FOREIGN, SICK, UNNAMED, ManifestDataset, MultiConditionDataset
from ml.data_preprocessing.transforms import train_transform
from ml.paths import EXPERIMENTS, PROCESSED, ROOT
from ml.training.models import ARCHS, build_model, device

BATCH = {"cuda": 64, "xpu": 32, "mps": 32, "cpu": 16}


def seed_all(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)


def load_split(split: str, data: str = "") -> tuple[pd.DataFrame, list[str]]:
    """data: a folder below dataset/processed, e.g. v7/b (ml/data_preprocessing/build_experiments.py)."""
    df = pd.read_csv(PROCESSED / data / "splits.csv")
    classes = json.loads((PROCESSED / data / "classes.json").read_text(encoding="utf-8"))
    return df[df.split == split].reset_index(drop=True), classes


def balanced_weights(df: pd.DataFrame, classes: list[str], per_class: int) -> tuple[torch.Tensor, int]:
    """Sampling weights and epoch length: every disease is drawn `per_class` times, spread evenly over its scenes, so forty shots
    of one leaf do not count forty times. Conditions the app does not cover get at most twice that together, other plants and objects
    their natural share.
    This gives varied views of the same photos, not new photos: it balances the diseases, it cannot replace field data."""
    known = df.label.isin(classes)
    scene = df.groupby(["label", "dup_group"]).path.transform("size")
    share = 1 / scene
    w = (per_class * share / share.groupby(df.label).transform("sum")).where(known, 1.0)
    uncovered = ~known & (df.label != "not_sugarcane")
    w[uncovered] = min(1.0, 2 * per_class / max(1, uncovered.sum()))
    return torch.tensor(w.to_numpy(), dtype=torch.double), round(w.sum())


def two_head_loss(out: torch.Tensor, y: torch.Tensor, class_w: torch.Tensor, cfg: dict, healthy: int = 0) -> torch.Tensor:
    """Disease loss + domain loss. Photos without a supported disease label (y < 0) get a uniform disease target
    (outlier exposure, Hendrycks et al. 2019), so an unfamiliar condition ends in low confidence, not a wrong diagnosis.
    Leaves called diseased without a name only teach "not healthy"; leaves nobody judged only teach "sugarcane"."""
    logp, known = F.log_softmax(out[:, :-1].float(), 1), y >= 0
    n = logp.shape[1]
    target = torch.where(known[:, None], F.one_hot(y.clamp(min=0), n).to(logp.dtype), 1 / n)
    w = torch.where(known, class_w[y.clamp(min=0)], cfg["unfamiliar_weight"])
    w = torch.where(y == UNNAMED, 0.0, w)
    each = torch.where(y == SICK, -torch.log1p(-logp[:, healthy].exp().clamp(max=1 - 1e-6)), -(target * logp).sum(1))
    disease = (each * w).sum() / w.sum().clamp(min=1e-6)
    return disease + cfg["domain_weight"] * F.binary_cross_entropy_with_logits(out[:, -1], (y != FOREIGN).to(out.dtype))


def multi_condition_loss(out: torch.Tensor, y: torch.Tensor, t: torch.Tensor, class_w: torch.Tensor, cfg: dict) -> torch.Tensor:
    """One yes/no loss per condition + domain loss. `t` is 1 present, 0 absent, -1 unknown. Photos without a supported
    disease have only zeros: nothing should stand out."""
    seen = (t >= 0).to(out.dtype)
    bce = F.binary_cross_entropy_with_logits(out[:, :-1], t.clamp(min=0).to(out.dtype), reduction="none") * seen * class_w
    photo = torch.where(y >= 0, 1.0, cfg["unfamiliar_weight"])
    disease = (bce.sum(1) * photo).sum() / photo.sum()
    return disease + cfg["domain_weight"] * F.binary_cross_entropy_with_logits(out[:, -1], (y != FOREIGN).to(out.dtype))


@torch.no_grad()
def predict(model: nn.Module, loader: DataLoader, dev: torch.device, max_batches: int | None = None):
    """Labels, predicted disease and sugarcane logit."""
    model.eval()
    ys, ps, ds = [], [], []
    for b, (x, y) in enumerate(loader):
        if max_batches and b >= max_batches:
            break
        out = model(x.to(dev)).float().cpu()
        ps.append(out[:, :-1].argmax(1)), ds.append(out[:, -1])
        ys.append(y)
    return torch.cat(ys).numpy(), torch.cat(ps).numpy(), torch.cat(ds).numpy()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--arch", required=True, choices=list(ARCHS))
    ap.add_argument("--resume", metavar="RUN_ID", help="continue an interrupted run from its last.pt")
    ap.add_argument("--head", choices=("single", "multi"), default="single", help="multi: several conditions can be present on one leaf")
    ap.add_argument("--views", type=int, help="show every disease this often over the whole training, in varied views (e.g. 10000)")
    ap.add_argument("--data", default="", metavar="FOLDER", help="data set below dataset/processed, e.g. v7/b")
    ap.add_argument("--epochs", type=int)
    ap.add_argument("--max-batches", type=int, help="cap batches per epoch (pilot/smoke runs only)")
    ap.add_argument("--batch-size", type=int)
    args = ap.parse_args()

    cfg_all = yaml.safe_load((ROOT / "ml/configs/train.yaml").read_text(encoding="utf-8"))
    cfg = {**cfg_all["common"], **cfg_all["archs"][args.arch]}
    if args.epochs:
        cfg["epochs"] = args.epochs
    seed_all(cfg["seed"])
    dev = device()
    bs = args.batch_size or BATCH[dev.type]

    train_df, classes = load_split("train", args.data)
    val_df, _ = load_split("validation", args.data)
    size = cfg["img_size"]
    multi = args.head == "multi"
    train_ds = (MultiConditionDataset if multi else ManifestDataset)(train_df, classes, train_transform(size, cfg["seed"]))
    # validate on field-varied copies: robustness is what the epoch and the model are chosen for
    val_ds = ManifestDataset(val_df, classes, train_transform(size, cfg["seed"]))
    dl = dict(num_workers=cfg["num_workers"])  # new workers every epoch, so they pick up the per-epoch seed set below
    shuffle_rng = torch.Generator()
    if args.views:
        weights, n = balanced_weights(train_df, classes, round(args.views / cfg["epochs"]))
        order = {"sampler": WeightedRandomSampler(weights, n, replacement=True, generator=shuffle_rng)}
    else:
        order = {"shuffle": True, "generator": shuffle_rng}
    train_loader = DataLoader(train_ds, bs, drop_last=True, **order, **dl)
    val_loader = DataLoader(val_ds, bs * 2, shuffle=False, **dl)

    counts = np.bincount(train_ds.labels[train_ds.labels >= 0].numpy(), minlength=len(classes)).astype(float)
    w = np.ones(len(classes)) if args.views else 1 / np.sqrt(np.maximum(counts, 1))  # balanced sampling needs no loss weights
    w = torch.tensor(w / w.mean(), dtype=torch.float32, device=dev)

    model = build_model(args.arch, len(classes), size).to(dev)
    ema = ModelEmaV2(model, decay=cfg["ema_decay"])
    head = set(map(id, model.get_classifier().parameters()))
    opt = torch.optim.AdamW(
        [
            {"params": [p for p in model.parameters() if id(p) not in head], "lr": cfg["lr"]},
            {"params": list(model.get_classifier().parameters()), "lr": cfg["lr"] * cfg["head_lr_mult"]},
        ],
        weight_decay=cfg["weight_decay"],
    )
    steps_per_epoch = min(len(train_loader), args.max_batches or 10**9)
    total, warm = cfg["epochs"] * steps_per_epoch, cfg["warmup_epochs"] * steps_per_epoch
    sched = torch.optim.lr_scheduler.LambdaLR(
        opt, lambda s: (s + 1) / warm if s < warm else 0.5 * (1 + math.cos(math.pi * (s - warm) / max(1, total - warm)))
    )

    run_id = args.resume or datetime.now().strftime("%Y%m%d-%H%M%S")
    out = EXPERIMENTS / args.arch / "runs" / run_id
    if not args.resume:
        out.mkdir(parents=True)
    meta = {
        "arch": args.arch, "head": args.head, "views_per_disease": args.views, "data": args.data, "classes": classes, "batch_size": bs, "device": dev.type,
        "train_images": len(train_ds), "val_images": len(val_ds),
        "dataset_version": (PROCESSED / args.data / "VERSION").read_text(encoding="utf-8").strip() if (PROCESSED / args.data / "VERSION").exists() else None,
        "pilot": bool(args.max_batches), "torch": str(torch.__version__), "python": platform.python_version(),
        **cfg,
    }
    (out / "config.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")

    mlflow.set_tracking_uri((ROOT / "mlruns").as_uri())
    mlflow.set_experiment(f"krishik-{args.arch}")
    best_f1, bad_epochs, history, first_epoch = -1.0, 0, [], 1
    if args.resume:
        ck = torch.load(out / "last.pt", map_location=dev, weights_only=True)
        if ck["meta"] != meta:
            changed = sorted(k for k in meta if ck["meta"].get(k) != meta[k])
            raise SystemExit(f"cannot resume {run_id}: settings or data changed: {changed}")
        model.load_state_dict(ck["model"]), ema.module.load_state_dict(ck["ema"]), opt.load_state_dict(ck["opt"]), sched.load_state_dict(ck["sched"])
        best_f1, bad_epochs, history, first_epoch = ck["best_f1"], ck["bad_epochs"], ck["history"], ck["epoch"] + 1
        print(f"resuming {run_id} at epoch {first_epoch}")
    scaler = torch.amp.GradScaler(dev.type, enabled=dev.type == "cuda")
    t0 = time.time()
    with mlflow.start_run(run_name=run_id):
        mlflow.log_params({k: v for k, v in meta.items() if k != "classes"})
        for epoch in range(first_epoch, cfg["epochs"] + 1):
            if bad_epochs >= cfg["patience"]:
                break
            # per-epoch seeds, so a resumed run sees the same data order and augmentation
            seed_all(cfg["seed"] + epoch)
            shuffle_rng.manual_seed(cfg["seed"] + epoch)
            train_ds.transform.set_random_seed(cfg["seed"] + epoch)
            for p in model.parameters():
                p.requires_grad_(epoch > cfg["freeze_epochs"] or id(p) in head)
            model.train()
            tl, n, te = 0.0, 0, time.time()
            for b, (x, y, *t) in enumerate(train_loader):
                if args.max_batches and b >= args.max_batches:
                    break
                x, y = x.to(dev), y.to(dev)
                with torch.autocast(dev.type, enabled=dev.type in ("cuda", "xpu")):  # xpu defaults to bfloat16: no loss scaling needed
                    loss = multi_condition_loss(model(x), y, t[0].to(dev), w, cfg) if multi else two_head_loss(model(x), y, w, cfg, classes.index("healthy"))
                opt.zero_grad(set_to_none=True)
                scaler.scale(loss).backward()
                scaler.step(opt)
                scaler.update()
                ema.update(model)
                sched.step()
                tl += loss.item() * len(y)
                n += len(y)
            val_ds.transform.set_random_seed(cfg["seed"])  # the same variations every epoch
            yt, yp, yd = predict(ema.module, val_loader, dev, args.max_batches)
            sugarcane, known = yt != FOREIGN, yt >= 0
            yt, yp = yt[known], yp[known]
            rec = {
                "epoch": epoch, "train_loss": tl / n, "val_acc": float((yt == yp).mean()),
                "val_macro_f1": float(f1_score(yt, yp, average="macro")),
                "val_domain_acc": float(((yd > 0) == sugarcane).mean()),
                "epoch_seconds": time.time() - te,
            }
            history.append(rec)
            mlflow.log_metrics({k: v for k, v in rec.items() if k != "epoch"}, step=epoch)
            print(json.dumps(rec), flush=True)
            if rec["val_macro_f1"] > best_f1:
                best_f1, bad_epochs = rec["val_macro_f1"], 0
                torch.save({"state_dict": ema.module.state_dict(), "meta": meta, "epoch": epoch}, out / "best.pt")
            else:
                bad_epochs += 1
            tmp = out / "last.pt.tmp"  # write then rename: a crash mid-save must not destroy the resume point
            torch.save({"model": model.state_dict(), "ema": ema.module.state_dict(), "opt": opt.state_dict(), "sched": sched.state_dict(), "meta": meta,
                        "epoch": epoch, "history": history, "best_f1": best_f1, "bad_epochs": bad_epochs}, tmp)
            tmp.replace(out / "last.pt")
            if bad_epochs >= cfg["patience"]:
                print(f"early stop at epoch {epoch}")
        (out / "history.json").write_text(json.dumps(history, indent=2), encoding="utf-8")
        mlflow.log_metrics({"best_val_macro_f1": best_f1, "train_seconds": time.time() - t0})
        mlflow.log_artifact(str(out / "history.json"))
        mlflow.log_param("checkpoint", str((out / "best.pt").relative_to(ROOT)))
    (EXPERIMENTS / args.arch / "LATEST").write_text(run_id, encoding="utf-8")
    print(f"best val macro-F1 {best_f1:.4f} -> {out / 'best.pt'}")


if __name__ == "__main__":
    main()
