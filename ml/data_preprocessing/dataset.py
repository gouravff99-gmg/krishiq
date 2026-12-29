"""PyTorch dataset over the split manifest written by build_splits.py."""
from __future__ import annotations

import pandas as pd
import torch
from torch.utils.data import Dataset

from ml.data_preprocessing.transforms import load_rgb
from ml.paths import ROOT


class ManifestDataset(Dataset):
    def __init__(self, df: pd.DataFrame, classes: list[str], transform):
        self.paths = [str(ROOT / p) for p in df.path]
        idx = {c: i for i, c in enumerate(classes)}
        # labels outside the supported taxonomy (e.g. OOD probes) get -1
        self.labels = torch.tensor([idx.get(c, -1) for c in df.label], dtype=torch.long)
        self.transform = transform

    def __len__(self) -> int:
        return len(self.paths)

    def __getitem__(self, i: int):
        return self.transform(image=load_rgb(self.paths[i]))["image"], self.labels[i]
