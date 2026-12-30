# Shipped model convnext-20261229-185831 (phone bundle v1.2.0)

The weights are not in Git: the PyTorch file is larger than GitHub's 100 MB limit. They stay on the training computer; a second copy
of the first two files is in `models/archive/convnext-20261229-185831/`. Check a copy against these SHA-256 sums:

| File | Size | SHA-256 |
|---|---|---|
| `models/best_model/model.pt` | 111.4 MB | `ed91916aa789ff0a3ede2db007625d98fc8971832e76c7692fff02f93c8d7d29` |
| `models/best_model/bundle.json` | 0.0 MB | `ca5eb0d7d770ee889a1ae88e1e4d9c10a149c4f043b274b4a12302e1f03d33c9` |
| `models/edge/v1.2.0/model.onnx` | 55.9 MB | `ce5c3765bbbc21b755502d9140973836a40aa415f0e052fafd8e7828bd54abe8` |
| `experiments/convnext/runs/20261229-185831/best.pt` | 111.4 MB | `ae236809ca3af228981f1f3e14f621ee64d079c073f1279039cbd54d09273462` |
| `dataset/processed/splits.csv` | 3.9 MB | `7efacb26c3c081418ed279a72b8f2ed6bfe023f97a4a93f3644793e8d0c3b880` |

In this folder: `config.json` (all training settings, seed 42), `history.json` (every epoch), `splits.csv.gz` (which photo was used for what),
`edge_v1.2.0/` (the small files of the phone bundle). Results: `../convnext_eval.json`.

Dataset `2026-12-29-a3168024ce89`, PyTorch 2.8.0 (Intel XPU), Python 3.11. Steps: `documentation/TRAINING_GUIDE.md`.
A new training run gives a similar model, not a bit-identical one, because GPU arithmetic is not deterministic.
