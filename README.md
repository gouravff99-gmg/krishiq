# KRISHIK — sugarcane disease detection

KRISHIK takes one photo of a sugarcane leaf or plant and returns one of four honest outcomes:

| Outcome | When | What the user sees |
|---|---|---|
| **Reliable** | supported condition, calibrated confidence above the validated threshold | disease, confidence, Grad-CAM, next steps |
| **Uncertain** | sugarcane, but too close to call or possibly an unsupported condition | the most likely condition marked "not confirmed", the leading three with their symptoms, no treatment advice |
| **Not sugarcane** (`unsupported`) | a separate check does not see sugarcane | explanation; no disease is named |
| **Invalid image** | blurry, dark, overexposed, tiny or unreadable | concrete instructions to retake |

A sugarcane photo is never refused for looking unusual, and a guess is never presented as a diagnosis. Scope is **sugarcane only**.

> **Current status:** see [`documentation/V1_RELEASE_CHECKLIST.md`](documentation/V1_RELEASE_CHECKLIST.md).
> All accuracy figures live in generated reports under `reports/`; this README quotes none, so it
> cannot go stale or overstate results.

---

## KRISHIQ EDGE, the Android app
`android-app/` holds the main product: camera or photo → trained model → result, entirely on the phone. It has no internet permission.
[Build and install](documentation/ANDROID_SETUP_GUIDE.md) · [Use](documentation/ANDROID_USER_GUIDE.md) ·
[Architecture](documentation/SYSTEM_ARCHITECTURE.md) · [Measured accuracy](documentation/MODEL_EVALUATION_REPORT.md) ·
[Tests](documentation/TEST_REPORT.md) · [Train a model](documentation/TRAINING_GUIDE.md)

The rest of this page describes the web version and the training code.

## Architecture (web)
React app → FastAPI → `ml.inference.Predictor` (quality gate → one network with a sugarcane head and a disease head → temperature-scaled
confidence → Grad-CAM). Thresholds are fitted on validation data and photos from another farm and shipped in
`models/best_model/bundle.json`. Details and a directory map: [`docs/architecture/ARCHITECTURE.md`](docs/architecture/ARCHITECTURE.md).

```
frontend/   React + TS + Vite + Tailwind UI          backend/   FastAPI service
ml/         data, training, evaluation, inference     dataset/   raw (read-only) / processed / external_test / metadata
models/     best_model bundle, onnx, reports          experiments/  per-architecture runs
reports/    dataset / training / evaluation / deployment   scripts/   setup, download, training, deployment
docs/       architecture, api, dataset, development
```

## Technology
Python 3.11 · PyTorch 2.5 · torchvision · timm (ConvNeXt-Tiny; MobileNetV3-Large and EfficientNet-B0 were compared) ·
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
| Mangrule & Afreen 2023 (doi 10.7910/DVN/QN1THC) | CC0 | training pool |
| SugarcaneLD-BD, Bangladesh (Kaggle) | CC BY-SA 4.0 | training pool |
| Shikalgar et al. 2024 (doi 10.17632/7fbnxcbnhp.2) | CC BY 4.0 | a third sets thresholds, the rest is external test; some dried leaves train |
| Jadhav & Kolase 2025 (doi 10.17632/69s3nh72rr.1) | CC BY 4.0 | external test |
| Rice, maize, sorghum heads (AgML), Open Images sample | CC BY 4.0 / 2.0 | "not sugarcane" training |
| Other maize, rice and millet, people, Flowers-102, DTD (samples) | see `datasets.yaml` | "not sugarcane" test only |

`python scripts/download/download_datasets.py` fetches everything and checks each file's SHA-256. The Mendeley sources come from
their AgML mirrors on Hugging Face, because Mendeley itself puts downloads behind a browser check.

## Preparing data, training, evaluating
```bash
.venv/bin/python scripts/training/run_pipeline.py --stage data    # verify, extract, audit, dedupe, split, report
.venv/bin/python scripts/training/run_pipeline.py --stage train   # 3 architectures, evaluation, selection, bundle
.venv/bin/python scripts/training/run_pipeline.py --stage onnx    # ONNX export + FP16/INT8 acceptance
```
Individual steps: [`ml/README.md`](ml/README.md). Label decisions: [`dataset/metadata/class_mapping.json`](dataset/metadata/class_mapping.json).

**Evaluation** (`reports/evaluation/final/model_comparison.md`): accuracy, per-class precision/recall,
macro/weighted F1, confusion matrices, classification report, training curves, calibration (ECE,
NLL before/after temperature scaling), risk–coverage (AURC), selective accuracy at the deployed
operating point, what happens to photos without a correct answer, latency and size. Selection uses validation data and the calibration source, never the test sets.

## API
`POST /api/v1/predict`, `GET /api/v1/health`, `GET /api/v1/model-info` — see [`docs/api/API.md`](docs/api/API.md)
and `http://localhost:8000/docs`.

## ONNX / edge
`scripts/deployment/export_onnx.py` exports FP32, FP16 and INT8 (dynamic) models and accepts a
variant only if top-1 agreement with PyTorch ≥ 99 % and no class loses > 0.01 F1. Android notes
are in [`reports/deployment/edge_report.md`](reports/deployment/edge_report.md); the phone bundle is made by `scripts/deployment/export_edge.py`.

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
| MPS out of memory | `python -m ml.training.train --arch convnext --batch-size 16`. |
| Port 5173/8000 busy | Stop the other process or set `KRISHIK_BACKEND_PORT`. |

## Known limitations
* Training images come from a few farms in India and Bangladesh and few phone models. In Karnataka the
  shipped model was tested on 952 leaves from one place (Pandavapura, Mandya): 94 % of healthy leaves judged healthy, 97 % of diseased leaves diseased.
  Whether it names the right disease there, and how it does in other districts, is **unverified**.
* Seven classes come from a single farm and phone (Thite et al.); internal-test scores are therefore optimistic. Compare the external test.
* Grassy shoot and smut are whole-plant / shoot symptoms; leaf-only photos of them are unreliable.
* The rust class does not name the species, because two of its sources do not.
* Close-ups of other grasses with spots cannot be told from sugarcane by photo; they usually end as *uncertain*.
* Guidance text is general; treatment decisions must be confirmed by local agricultural experts.
