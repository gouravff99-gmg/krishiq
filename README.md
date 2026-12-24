# KRISHIK — sugarcane disease detection

KRISHIK takes one photo of a sugarcane leaf or plant and returns one of four honest outcomes:

| Outcome | When | What the user sees |
|---|---|---|
| **Reliable** | supported condition, calibrated confidence above the validated threshold | disease, confidence, Grad-CAM, next steps |
| **Uncertain** | in scope but too close to call | closest matches (explicitly *not* a diagnosis) + request for a better photo |
| **Unsupported** | image far from anything the model was trained on | explanation that it is out of scope |
| **Invalid image** | blurry, dark, overexposed, tiny or unreadable | concrete instructions to retake |

It never forces an image into a disease class. Scope is **sugarcane only**.

> **Current status:** see [`docs/development/PROJECT_STATUS.md`](docs/development/PROJECT_STATUS.md).
> All accuracy figures live in generated reports under `reports/`; this README quotes none, so it
> cannot go stale or overstate results.

---

## Architecture
React app → FastAPI → `ml.inference.Predictor` (quality gate → model → OOD gate → temperature-scaled
confidence → Grad-CAM). Thresholds are fitted on validation data and shipped in
`models/best_model/bundle.json`. Details and a directory map: [`docs/architecture/ARCHITECTURE.md`](docs/architecture/ARCHITECTURE.md).

```
frontend/   React + TS + Vite + Tailwind UI          backend/   FastAPI service
ml/         data, training, evaluation, inference     dataset/   raw (read-only) / processed / external_test / metadata
models/     best_model bundle, onnx, reports          experiments/  per-architecture runs
reports/    dataset / training / evaluation / deployment   scripts/   setup, download, training, deployment
docs/       architecture, api, dataset, development
```

## Technology
Python 3.11 · PyTorch 2.5 · torchvision · timm (ConvNeXt-Tiny, EfficientNet-B3, DINOv2 ViT-S/14) ·
Albumentations · OpenCV · scikit-learn · pytorch-grad-cam · MLflow · (optional) DVC · ONNX / ONNX
Runtime · FastAPI · Pydantic · Uvicorn · React 19 · TypeScript · Vite 6 · Tailwind CSS 4 · zod · Vitest.

## Quick start
Requirements: [`uv`](https://docs.astral.sh/uv/) (or Python 3.11), Node.js 20+.

```bash
python scripts/setup/setup.py     # project-local .venv + npm install (nothing global)
python run.py                     # backend http://localhost:8000 + frontend http://localhost:5173
```
`python run.py --backend-only | --frontend-only` also work. Ctrl+C stops everything. Without a trained
bundle in `models/best_model/` the API runs in *degraded* mode and the UI says so.

If you prefer npm, `npm run dev` (from this folder or from `backend/`) starts just the backend at
`http://localhost:8000/docs`; it bootstraps `.venv` and the API dependencies on first run. For the
frontend, use `cd frontend && npm run dev`.

## Datasets
Only verified, openly licensed sources are used. Full provenance: [`dataset/README.md`](dataset/README.md),
[`dataset/metadata/dataset_sources.csv`](dataset/metadata/dataset_sources.csv) and
[`reports/dataset/dataset_collection_report.md`](reports/dataset/dataset_collection_report.md).

| Source | Licence | Role |
|---|---|---|
| Thite et al. 2024, *Data in Brief* 53:110268 (doi 10.17632/355y629ynj.1) | CC BY 4.0 | training pool |
| Daphal & Koli 2022 (doi 10.17632/9424skmnrk.1) | CC BY 4.0 | training pool |
| Shikalgar et al. 2024 (doi 10.17632/7fbnxcbnhp.2) | CC BY 4.0 | external test |
| Jadhav & Kolase 2025 (doi 10.17632/69s3nh72rr.1) | CC BY 4.0 | external test (optional, 2.8 GB) |
| Oxford Flowers-102, DTD (samples) | research use | OOD rejection probes only |

Mendeley Data puts file downloads behind a browser check, which KRISHIK does not bypass: download
those files in a browser into `dataset/raw/<source>/archives/` (exact names are printed by the
download script), then `python scripts/download/verify_downloads.py` checks them against Mendeley's
published SHA-256.

## Preparing data, training, evaluating
```bash
.venv/bin/python scripts/training/run_pipeline.py --stage data    # verify, extract, audit, dedupe, split, report
.venv/bin/python scripts/training/run_pipeline.py --stage train   # 3 architectures, evaluation, selection, bundle
.venv/bin/python scripts/training/run_pipeline.py --stage onnx    # ONNX export + FP16/INT8 acceptance
```
Individual steps: [`ml/README.md`](ml/README.md). Label decisions: [`dataset/metadata/class_mapping.json`](dataset/metadata/class_mapping.json).

**Evaluation** (`reports/evaluation/model_comparison.md`): accuracy, per-class precision/recall,
macro/weighted F1, confusion matrices, classification report, training curves, calibration (ECE,
NLL before/after temperature scaling), risk–coverage (AURC), selective accuracy at the deployed
operating point, OOD AUROC/rejection, latency and size. Selection uses **validation** data only.

## API
`POST /api/v1/predict`, `GET /api/v1/health`, `GET /api/v1/model-info` — see [`docs/api/API.md`](docs/api/API.md)
and `http://localhost:8000/docs`.

## ONNX / edge
`scripts/deployment/export_onnx.py` exports FP32, FP16 and INT8 (dynamic) models and accepts a
variant only if top-1 agreement with PyTorch ≥ 99 % and no class loses > 0.01 F1. Android notes
(ONNX Runtime Mobile with NNAPI/XNNPACK; LiteRT alternative) are in `reports/deployment/onnx_report.md`.

## Tests
```bash
.venv/bin/python -m pytest -q          # ml/tests + backend/tests
cd frontend && npm test && npm run lint && npm run build
```

## Troubleshooting
| Symptom | Fix |
|---|---|
| UI says *Server offline* | Backend not running / wrong `VITE_API_BASE_URL`; start with `python run.py`. |
| UI says *Model not loaded* | No `models/best_model/bundle.json`; run the training stage. |
| `download_datasets.py` reports `MANUAL_DOWNLOAD_REQUIRED` | Download the named file from the printed Mendeley page in a browser into the printed folder, re-run verify. |
| `build_splits` aborts with *Unmapped labels* | A source contains a folder name not in `class_mapping.json`; add an explicit decision. |
| MPS out of memory | `python -m ml.training.train --arch dinov2 --batch-size 16`. |
| Port 5173/8000 busy | Stop the other process or set `KRISHIK_BACKEND_PORT`. |

## Known limitations
* All training images come from Maharashtra, from few farms and few phone models; Karnataka field
  performance is **unverified** until field images are collected and evaluated.
* Thite et al. images come from a single farm and phone; internal-test scores are therefore optimistic.
* Grassy shoot and smut are whole-plant / shoot symptoms; leaf-only photos of them are unreliable.
* Labels that could not be verified (e.g. unspecified "Rust") are excluded, not guessed.
* OOD rejection is measured on proxy sets (other datasets, flowers, textures), which cannot cover
  every real-world input.
* Guidance text is general; treatment decisions must be confirmed by local agricultural experts.
