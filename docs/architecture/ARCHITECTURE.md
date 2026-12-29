# KRISHIK architecture

## System overview

```
 Phone photo ──► React app (frontend/) ──HTTP multipart──► FastAPI (backend/)
                                                              │
                                                              ▼
                                         ml.inference.predictor.Predictor  (single code path)
                                         1. decode + EXIF orientation + pixel-bomb guard
                                         2. quality gate        (ml/uncertainty/quality.py)   → invalid_image
                                         3. CNN forward, 2 heads (ml/training/models.py)
                                         4. sugarcane head      (separate sigmoid output)      → unsupported
                                         5. temperature softmax (ml/uncertainty/calibration.py)→ uncertain / reliable
                                         6. Grad-CAM            (ml/explainability/gradcam.py)
                                                              │
                         models/best_model/{model.pt, bundle.json}
                         (written by ml.benchmarking.compare from the evaluated winner)
```

Every threshold in `bundle.json` (temperature, confidence threshold, sugarcane threshold) is fitted by
`ml/evaluation/evaluate.py` on the validation split and on calibration photos from another farm. The backend never invents numbers; the frontend
never invents predictions.

## Offline pipeline

```
datasets.yaml ─► download ─► verify (sha256) ─► extract ─► audit ─► dedupe (pHash groups)
   ─► class_mapping.json ─► build_splits (group-aware 70/15/15 + calibration + external + not-sugarcane probes)
   ─► train ×3 (MLflow) ─► evaluate ×3 (fitted thresholds, test, external, photos without an answer)
   ─► compare (select on validation, export bundle) ─► ONNX export + FP16/INT8 acceptance
```
Driver: `scripts/training/run_pipeline.py`; optional DVC mirror: `dvc.yaml`.

## Directory map

| Path | Purpose |
|---|---|
| `frontend/` | React + TypeScript + Vite + Tailwind app. `src/services/api.ts` is the only network layer; `src/types/api.ts` zod-validates every response. |
| `backend/app/api/routes/` | HTTP endpoints (`/api/v1/predict`, `/health`, `/model-info`). |
| `backend/app/services/` | `ModelService`: loads the bundle once, maps predictions to API responses. |
| `backend/app/schemas/` | Pydantic response models (the API contract). |
| `backend/app/core/` | Settings (env vars) and per-class guidance text. |
| `backend/app/utils/` | Upload validation (type, size, magic bytes; in-memory only). |
| `ml/` | Importable Python package (installed editable). Training, evaluation and inference share it. |
| `ml/configs/` | `datasets.yaml` (sources), `train.yaml` (hyper-parameters). |
| `ml/data_collection/` | OOD probe fetcher. Dataset downloads live in `scripts/download/`. |
| `ml/data_validation/` | Image audit and dataset reports. |
| `ml/duplicate_detection/` | Exact + perceptual-hash near-duplicate grouping. |
| `ml/data_preprocessing/` | Transforms, dataset class, split builder. |
| `ml/training/` | Model factory, trainer. |
| `ml/evaluation/` | Per-architecture evaluation. |
| `ml/benchmarking/` | Cross-architecture comparison, model selection, bundle export. |
| `ml/uncertainty/` | Quality gate, calibration; the former OOD score, for comparison in evaluation only. |
| `ml/explainability/` | Grad-CAM. |
| `ml/inference/` | `Predictor` used by the API. |
| `dataset/raw/<source>/` | Downloaded archives + extracted originals + `SOURCE.json` provenance. **Read-only.** |
| `dataset/processed/{train,validation,test}/` | Resized copies (long side 512) + `splits.csv`, `classes.json`, `VERSION`. |
| `dataset/external_test/` | Independent-source images and OOD probes (never used for training/selection). |
| `dataset/metadata/` | `dataset_sources.csv`, `class_mapping.json`, `inventory.csv`, logs. |
| `models/best_model/` | Deployed bundle. `models/onnx/` edge exports. `models/model_reports/` eval JSON. |
| `experiments/<arch>/runs/<id>/` | Checkpoints, histories, predictions per run. `mlruns/` = MLflow store. |
| `reports/` | Generated dataset / training / evaluation / deployment reports. |
| `scripts/` | Setup, download, training pipeline, deployment entry points. |
| `docs/` | Architecture, API, dataset, development status. |

## Key design decisions

* **One inference path.** Evaluation, API and ONNX validation all use `ml/` code, so reported
  metrics describe the deployed behaviour.
* **Abstention is layered.** Quality gate → is it sugarcane → calibrated confidence. The two questions have separate
  heads and losses. A feature-distance gate was removed: it refused every sugarcane photo from a new farm
  (`documentation/OOD_AND_CALIBRATION_REPORT.md`).
* **Leakage control.** Near-duplicate groups never cross train/val/test; external images that are
  near-duplicates of the training pool are dropped.
* **Fair benchmark.** Same splits, input size (224), augmentation, schedule, early stopping and
  evaluation code for all three architectures; only the learning rate differs.
* **No silent label merging.** Every (source, label) pair has an explicit decision in
  `class_mapping.json`; unknown labels abort the split build.
* **Uploads never touch disk.** Bytes are validated and processed in memory.
