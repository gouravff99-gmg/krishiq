"""PyTorch dataset over the split manifest written by build_splits.py."""
from __future__ import annotations

import numpy as np
import pandas as pd
import torch
import yaml
from torch.utils.data import Dataset

from ml.data_preprocessing.build_splits import NOT_SUGARCANE, UNLABELLED
from ml.data_preprocessing.coinfection import add_spots, join
from ml.data_preprocessing.transforms import load_rgb
from ml.paths import ROOT

UNFAMILIAR, FOREIGN = -1, -2  # sugarcane without a supported label; not sugarcane at all
SICK, UNNAMED = -3, -4  # sugarcane that growers called diseased without naming the disease; sugarcane nobody has judged
MIXED_SOURCES = {d["key"] for d in yaml.safe_load((ROOT / "ml/configs/datasets.yaml").read_text(encoding="utf-8"))["datasets"] if d.get("mixed_labels")}
COMMON = {"rust", "red_rot", "yellow_leaf", "dried_leaf", "brown_spot"}  # conditions that share a leaf in the field


class ManifestDataset(Dataset):
    def __init__(self, df: pd.DataFrame, classes: list[str], transform):
        self.paths = [str(ROOT / p) for p in df.path]
        idx = {c: i for i, c in enumerate(classes)}
        idx |= {NOT_SUGARCANE: FOREIGN, UNLABELLED: UNNAMED}
        labels = df.label.map(idx).fillna(UNFAMILIAR).astype(int)
        labels[(df.label == UNLABELLED) & df.get("original_label", df.label).eq("DISEASED LEAF")] = SICK
        self.labels = torch.tensor(labels.to_numpy(), dtype=torch.long)
        self.transform = transform

    def __len__(self) -> int:
        return len(self.paths)

    def __getitem__(self, i: int):
        return self.transform(image=load_rgb(self.paths[i]))["image"], self.labels[i]


class MultiConditionDataset(ManifestDataset):
    """Adds a target per condition: 1 present, 0 absent, -1 unknown (left out of the loss). See coinfection.py."""

    SPOTTED = {"red_rot", "yellow_leaf", "mosaic", "healthy"}  # classes whose leaves are green enough to carry painted spots

    def __init__(self, df: pd.DataFrame, classes: list[str], transform, spots: float = 0.4, joined: float = 0.2):
        super().__init__(df, classes, transform)
        self.classes, self.spots, self.joined = classes, spots, joined
        self.mixed = df.source.isin(MIXED_SOURCES).to_numpy()
        self.known = torch.nonzero(self.labels >= 0).flatten()

    def _one(self, i: int, rng: np.random.Generator):
        img, y = load_rgb(self.paths[i]), int(self.labels[i])
        t = torch.full((len(self.classes),), -1.0 if y in (SICK, UNNAMED) else 0.0)
        if y == SICK:  # "not healthy" is all these leaves teach
            t[self.classes.index("healthy")] = 0
        name = self.classes[y] if y >= 0 else ""
        if self.mixed[i] and name != "healthy":  # one label, but often more than one condition on the leaf
            # An uncovered problem was told apart from rust, spots and yellowing by its source: potassium shortage is not yellow leaf disease.
            for c in COMMON - {name} if name else {"red_rot", "dried_leaf"}:
                t[self.classes.index(c)] = -1
        if y >= 0:
            t[y] = 1
            if self.classes[y] in self.SPOTTED and rng.random() < self.spots:
                img = add_spots(img, rng)
                for c in {"rust", "brown_spot"} - {self.classes[y]}:
                    t[self.classes.index(c)] = -1
                if self.classes[y] == "healthy":
                    t[y] = 0
        return self.transform(image=img)["image"], t

    def __getitem__(self, i: int):
        rng = np.random.default_rng(int(torch.randint(2**31, ())))  # follows the per-epoch torch seed
        x, t = self._one(i, rng)
        if self.labels[i] >= 0 and rng.random() < self.joined:
            x2, t2 = self._one(int(self.known[int(rng.integers(len(self.known)))]), rng)
            x, t = join(x, x2, rng), torch.where((t == 1) | (t2 == 1), 1.0, torch.where((t == -1) | (t2 == -1), -1.0, 0.0))
            h = self.classes.index("healthy")
            if t.sum() > 1:  # a leaf with any condition is not healthy
                t[h] = 0
        return x, self.labels[i], t
