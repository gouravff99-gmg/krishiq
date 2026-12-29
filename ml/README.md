# KRISHIK ML package

Installed editable (`pip install -e .`) so training, evaluation, the API and ONNX validation share
one implementation. Run modules from the project root with the project venv.

| Step | Command | Output |
|---|---|---|
| Download | `python scripts/download/download_datasets.py` | `dataset/raw/<src>/archives/` + `SOURCE.json` |
| Verify | `python scripts/download/verify_downloads.py` | sha256 check of every archive |
| Extract | `python scripts/download/extract_archives.py` | `dataset/raw/<src>/extracted/` |
| OOD probes | `python -m ml.data_collection.fetch_ood_probes` | Flowers-102 / DTD samples |
| Audit | `python -m ml.data_validation.audit` | `dataset/metadata/inventory.csv` |
| Duplicates | `python -m ml.duplicate_detection.find_duplicates` | `reports/dataset/duplicate_report.csv`, dup groups |
| Splits | `python -m ml.data_preprocessing.build_splits` | `dataset/processed/`, `dataset/external_test/` |
| Reports | `python -m ml.data_validation.report` | `reports/dataset/*.md`, `class_distribution.png` |
| Train | `python -m ml.training.train --arch {convnext,efficientnet,dinov2}` | `experiments/<arch>/runs/<id>/`, `mlruns/` |
| Evaluate | `python -m ml.evaluation.evaluate --arch <arch>` | `eval.json`, predictions, OOD stats |
| Compare + export | `python -m ml.benchmarking.compare` | `reports/evaluation/*`, `models/best_model/` |
| ONNX | `python scripts/deployment/export_onnx.py` | `models/onnx/`, `reports/deployment/onnx_report.md` |
| All | `python scripts/training/run_pipeline.py --stage all` | everything above |

MLflow UI: `.venv/bin/mlflow ui --backend-store-uri ./mlruns`.

## Models (timm)
* ConvNeXt-Tiny `convnext_tiny.fb_in22k_ft_in1k`
* EfficientNet-B3 `efficientnet_b3.ra2_in1k`
* DINOv2 ViT-S/14 `vit_small_patch14_dinov2.lvd142m` (ViT-B/14 does not fit fine-tuning in 8 GB)

Hardware is detected automatically (CUDA → MPS → CPU) with batch size 64 / 32 / 16.

## Tests
`python -m pytest ml/tests -q` - calibration, risk thresholds, OOD scoring, quality gate,
leakage-free grouping, duplicate grouping, class-mapping integrity.
