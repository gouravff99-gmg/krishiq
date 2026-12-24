# KRISHIK backend (FastAPI)

```
app/
  main.py              app factory, CORS, lifespan (model loaded once), generic 500 handler
  api/routes/          predict.py (POST /api/v1/predict), system.py (/health, /model-info)
  services/            model_service.py - wraps ml.inference.Predictor, builds responses
  schemas/             prediction.py - Pydantic API contract
  core/                config.py (env vars), disease_info.py (guidance text per class)
  utils/               upload.py - type / size / magic-byte validation, in-memory only
tests/                 end-to-end API tests against a real (random-weight) model bundle
```

## Run
From this folder (or from the project root), npm starts the Python API:
```bash
npm run dev          # http://localhost:8000/docs
```
`dev.mjs` uses the shared `.venv`; if it is missing or lacks the API packages, it creates it and installs
`backend/requirements.txt` automatically. `KRISHIK_BACKEND_PORT` (or `.env`) sets the port.

Equivalent direct commands from the project root (uses the `.venv` created by `python scripts/setup/setup.py`):
```bash
.venv/bin/python -m uvicorn app.main:app --app-dir backend --port 8000
# or simply: python run.py --backend-only
```
Without `models/best_model/` the API starts in **degraded** mode (`/health` says so, `/predict` → 503).

## Configuration (env vars, see `../.env.example`)
`KRISHIK_MODEL_DIR` (relative to project root), `KRISHIK_DEVICE` (`cpu`/`mps`/`cuda`),
`KRISHIK_MAX_UPLOAD_MB`, `KRISHIK_CORS_ORIGINS`, `KRISHIK_LOG_LEVEL`. No secrets are needed.

## Test
```bash
.venv/bin/python -m pytest backend/tests -q
```
API reference: `../docs/api/API.md`.
