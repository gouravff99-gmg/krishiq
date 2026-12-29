# KRISHIK ML package

Installed editable (`pip install -e .`) so training, evaluation, the API and ONNX validation share
one implementation. Run modules from the project root with the project venv.

| Step | Command | Output |
|---|---|---|
| Download | `python scripts/download/download_datasets.py` | `dataset/raw/<src>/archives/` + `SOURCE.json` |
| Verify | `python scripts/download/verify_downloads.py` | sha256 check of every archive |
| Extract | `python scripts/download/extract_archives.py` | `dataset/raw/<src>/extracted/` |
| Not-sugarcane photos | `python -m ml.data_collection.fetch_ood_probes` | Open Images, Flowers-102, DTD samples |
| Audit | `python -m ml.data_validation.audit` | `dataset/metadata/inventory.csv` |
| Duplicates | `python -m ml.duplicate_detection.find_duplicates` | `reports/dataset/duplicate_report.csv`, dup groups |
| Splits | `python -m ml.data_preprocessing.build_splits` | `dataset/processed/`, `dataset/external_test/` |
| Reports | `python -m ml.data_validation.report` | `reports/dataset/*.md`, `class_distribution.png` |
| Train | `python -m ml.training.train --arch {mobilenetv3,efficientnet_b0,convnext}` | `experiments/<arch>/runs/<id>/`, `mlruns/` |
| Evaluate | `python -m ml.evaluation.evaluate --arch <arch>` | `eval.json`, predictions |
| Scenario tests | `python -m ml.evaluation.field_tests [--photo leaf.jpg]` | `reports/evaluation/field_tests.{md,csv}` |
| Compare + export | `python -m ml.benchmarking.compare` | `reports/evaluation/*`, `models/best_model/` |
| ONNX | `python scripts/deployment/export_onnx.py` | `models/onnx/`, `reports/deployment/onnx_report.md` |
| All | `python scripts/training/run_pipeline.py --stage all` | everything above |

MLflow UI: `.venv/bin/mlflow ui --backend-store-uri ./mlruns`.

## Models (timm)
* MobileNetV3-Large `mobilenetv3_large_100.ra_in1k`
* EfficientNet-B0 `efficientnet_b0.ra_in1k`
* ConvNeXt-Tiny `convnext_tiny.fb_in22k_ft_in1k`
* also usable: EfficientNet-B3 and DINOv2 ViT-S/14 (not part of the phone benchmark)

Hardware is detected automatically (CUDA → Intel XPU → MPS → CPU) with batch size 64 / 32 / 16.

## Tests
`python -m pytest ml/tests -q` - calibration, risk thresholds, OOD scoring, quality gate,
leakage-free grouping, duplicate grouping, class-mapping integrity.
