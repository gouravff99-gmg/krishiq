# Dataset collection report

> **Update, 29 December 2026.** The three "blocked" Mendeley sources below are now available as AgML mirrors on Hugging Face
> and were downloaded and checksum-verified. The section "Consequence for this build" describes the first model only.
> Current state: [DATASET_DIVERSITY_REPORT.md](../../documentation/DATASET_DIVERSITY_REPORT.md).

Generated 2026-12-24. Provenance source of truth: `dataset/metadata/dataset_sources.csv`,
`ml/configs/datasets.yaml`, and each `dataset/raw/<source>/SOURCE.json`.

## Access policy

Only openly licensed, verified sources are used. Mendeley Data places file downloads behind a
Cloudflare browser challenge (`HTTP 403`, `cf-mitigated: challenge` on
`data.mendeley.com/public-files/...`), which this project **does not bypass**. Mendeley's public
metadata API remains accessible and was used to record exact filenames, byte sizes and published
SHA-256 hashes so that browser-downloaded files can be verified before use.

## Verified local archives

| Source | Role | File | Size (bytes) | SHA-256 (published = local) |
|---|---|---|---|---|
| `thite_dib2024` (HF AgML mirror of DOI 10.17632/355y629ynj.1, CC BY 4.0) | train_pool | `train-00000-of-00002.parquet` | 455725903 | `f5c1254425711552d9a4074aac34113844a955b41c56bad8161bd32e6460b7c5` |
| `thite_dib2024` | train_pool | `train-00001-of-00002.parquet` | 334499707 | `d78b597ec737154988af7aa4fa069ba8a145f9365304e8a0c5a07bb5c09599f3` |

Both files were verified with `shasum -a 256` and `scripts/download/verify_downloads.py`: **OK**.

## Blocked: requires manual browser download

Download each file in a normal browser from the dataset page and place it in the given folder, then
run `python scripts/download/verify_downloads.py` to check it against Mendeley's published SHA-256.

| Source | Role | Page | File | Size (bytes) | Published SHA-256 | Destination |
|---|---|---|---|---|---|---|
| `daphal_koli_2022` (CC BY 4.0) | train_pool | https://data.mendeley.com/datasets/9424skmnrk/1 | `Sugarcane Leaf Disease Dataset.rar` | 167727696 | `4ec757cb7bf2fb6c415ac019b325f0986d05662f188fddce9771cb225c2f068f` | `dataset/raw/source_2_daphal_koli/archives/` |
| `shikalgar_2024` (CC BY 4.0) | external_test | https://data.mendeley.com/datasets/7fbnxcbnhp/2 | `Diseases.zip` | 491208256 | `ffadec48da071aed4ffbfbb6df13e684de4cacfeec5849a282e3ee805bddcfc5` | `dataset/raw/source_3_shikalgar/archives/` |
| `shikalgar_2024` | external_test | same | `Dried Leaves.zip` | 118207496 | `5c3a23aacc3af1c47ab2a02e5d55d5bf710e9a32a0036e128e78cfa94a6cee63` | same |
| `shikalgar_2024` | external_test | same | `Healthy Leaves.zip` | 87086642 | `aee46bd9e230dc4c8677799da311e8ff1cf6c2588bc8811d9486688a08d8cda5` | same |
| `kolase_2025` (CC BY 4.0, optional) | external_test | https://data.mendeley.com/datasets/69s3nh72rr/1 | `sugarcane_dataset.zip` | 2839593005 | `1aafca38f9d5d2dd0f867e1f40178554ef5c76b430a0f5536d1da43e785ec2a4` | `dataset/raw/source_4_kolase/archives/` |

## OOD probes

`ood_flowers102` (Oxford Flowers-102, 600 seeded test samples) and `ood_dtd` (Describable Textures
Dataset, 600 seeded test samples) are fetched via `python -m ml.data_collection.fetch_ood_probes`
from the official VGG/torchvision hosts, never used for training or threshold selection.

## Deliberate exclusions

* `thite_v2023`: same authors/farm as `thite_dib2024`; `Healthy` and `Dried` archives are
  byte-identical by SHA-256 — combining them would duplicate images across splits.
* `crespo_zenodo_2025`: preprocessed derivative of `daphal_koli_2022` plus an unverified Kaggle set.
* `kaggle_mirrors`: re-uploads of the Mendeley originals; originals preferred.
* `daphal_koli_2022` "Rust" class: species not stated (brown vs orange rust); excluded from
  `class_mapping.json` rather than silently merged with `brown_rust`.
* `kolase_2025` "white_leaf": mapped to an unsupported-condition probe, never a trained class.

## Consequence for this build

Because the three Mendeley sources could not be downloaded without a browser session, model
training and evaluation in this workspace use **only the verified `thite_dib2024` source** (single
farm, single phone model, Maharashtra). Therefore there is **no independent external test set** and
no evidence of generalisation to other farms, phone models, or Karnataka field conditions. All
published metrics are explicitly labelled with this limitation in `bundle.json`, `/model-info`, and
the UI. Manual acquisition of the Mendeley files above is required to complete the multi-source
benchmark.
