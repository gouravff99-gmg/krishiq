# KRISHIK API (v1)

Base URL: `http://localhost:8000`. Interactive docs: `/docs` (Swagger) and `/redoc`.

## `POST /api/v1/predict`
`multipart/form-data` with one field `file` (JPEG, PNG or WebP, ≤ `KRISHIK_MAX_UPLOAD_MB`, default 10 MB).

```bash
curl -F "file=@leaf.jpg;type=image/jpeg" http://localhost:8000/api/v1/predict
```

Response `200` (`PredictResponse`):

| Field | Meaning |
|---|---|
| `status` | `reliable` · `uncertain` · `unsupported` · `invalid_image` |
| `message` | Plain-language explanation of the status |
| `predicted_class` | `{class_id, display_name, probability, summary}` when `reliable`; when `uncertain` the most likely class, **not a diagnosis** |
| `calibrated_confidence` | Temperature-scaled top-1 probability (`reliable`/`uncertain`), else `null` |
| `alternatives` | The next two classes (`reliable`/`uncertain`) |
| `uncertainty` | `confidence_threshold`, `sugarcane_probability`, `sugarcane_threshold`, `quality_issues[]` |
| `explanation` | `{available, gradcam_png_base64, note, method, heatmap, warning}`; `available=false` with a reason when not produced. `heatmap` is `{rows, columns, values[]}`, row by row, 0..1, to be stretched over the whole photo; `warning` is set when more than half of the influence lies near the edge of the picture. The last three are optional and were added on 31 December 2026 |
| `guidance` | `{title, summary, next_steps[], image_view}` for reliable predictions |
| `model_version`, `disclaimer` | Provenance and scope statement |

Errors: `400` empty file · `413` too large · `415` not JPEG/PNG/WebP (checked by header **and** magic
bytes) · `503` model not loaded · `500` generic message (details only in server log).

## `GET /api/v1/health`
`{"status": "ok"|"degraded", "model_loaded": bool, "detail": str|null}`. Never exposes paths.

## `GET /api/v1/model-info`
Architecture, version, supported classes (with recommended photo view), input size, temperature,
thresholds, metrics per split (accuracy, macro precision/recall/F1, recall per class, confusion matrix), whether external validation exists, and limitations.
