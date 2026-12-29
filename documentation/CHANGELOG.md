# Changelog

## V1.1.0 – 29 December 2026

### Fixed
* Genuine sugarcane is no longer refused for looking different. External sugarcane refused: 200 of 200 before (sample), 1.9 % of 1,343 now.
* Red rot was not a trained class. It is now.
* The live model was an unfinished epoch-3 checkpoint. The new one completed its training.
* Photos without a stored name or with non-Latin file names broke the data pipeline on Windows.
* The audit started one process per core and could exhaust a 16 GB laptop. Now six.

### Changed
* **Decision:** a trained sugarcane check replaces the feature-distance gate. The API status `unsupported` now means "not recognised as sugarcane".
* **Uncertain results** name the most likely condition as *not confirmed*, list the top three with symptoms, and give no treatment advice.
* **Model:** ConvNeXt-Tiny replaces MobileNetV3-Large. The phone model grows to 55.9 MB.
* **Classes:** 12. "Brown rust" became "Rust (species not determined)".
* **Thresholds** also use photos from another farm.
* **API:** `ood_score` and `ood_threshold` became `sugarcane_probability` and `sugarcane_threshold`; classes carry a `summary`; `model-info` has precision, recall and confusion matrices.
* **Phone bundle format 2.** App 1.1.0 needs bundle `models/edge/v1.1.0`. Saved history still opens.

### Added
* Five sugarcane sources besides Thite, and photos of other crops, people and objects.
* Performance page (web) and Model performance screen (Android).
* Scenario tests A–L: `python -m ml.evaluation.field_tests`.
* Training on Intel GPUs. Evaluation reuses saved predictions.

### Kept
* Old model: `models/archive/mobilenetv3-interim-epoch3/`. Old split files: `dataset/processed/splits_*.csv`. All training runs: `experiments/*/runs/`.

### Reproduce
```
python scripts/download/download_datasets.py
python -m ml.data_collection.fetch_ood_probes
python scripts/training/run_pipeline.py --stage data
python -m ml.training.train --arch convnext --batch-size 32
python -m ml.evaluation.evaluate --arch convnext
python -m ml.benchmarking.compare --final convnext
python scripts/deployment/export_edge.py --version v1.1.0
```
The benchmark used the same steps without the `train_labels` line in `ml/configs/datasets.yaml`. Training ran on an Intel Arc GPU with PyTorch 2.8 (XPU); the app uses 2.5.
