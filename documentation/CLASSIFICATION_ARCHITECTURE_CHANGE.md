# Classification architecture change (V1.1)

## Why
The old app answered "outside supported scope" for genuine sugarcane. Measured: **200 of 200** sugarcane photos from three independent sources were refused,
including the user's red-spotted leaf. Cause and evidence: [rejection_diagnosis.md](../reports/evaluation/rejection_diagnosis.md).

## Old and new decision
| Step | Old | New |
|---|---|---|
| 1. Image check | size, blur, light | unchanged |
| 2. Scope | distance of the photo's features from the training photos (Mahalanobis). Unusual = refused | **a separate "is this sugarcane?" output** trained on sugarcane against other crops, people and objects |
| 3. Disease | softmax over 11 classes | softmax over 12 classes, now with red rot |
| 4. Reliability | calibrated on photos from the training farm | calibrated on validation photos **and** on photos from another farm, of which only dried leaves were trained on |
| 5. Uncertain | no disease named | most likely condition marked *not confirmed*, top three with symptoms, no treatment advice |

```
photo → image check → network ─┬─ sugarcane output (sigmoid) ── below limit → "Not recognised as sugarcane"
                               └─ disease outputs (softmax) → temperature → confidence ≥ limit → Reliable
                                                                                        else  → Uncertain + top three
```

## Two questions, one network
Both outputs share the backbone, so the phone still runs a single model. They are trained with separate losses (`two_head_loss` in `ml/training/train.py`):
* **Disease loss** uses only photos with a supported label. Photos without one (other sugarcane problems, other crops, objects) are trained towards
  "no class stands out", so an unfamiliar problem tends to end as *uncertain*.
* **Sugarcane loss** uses every photo.

Removing the distance gate also removed a 6 MB matrix from the model bundle.

Results: [performance](MODEL_PERFORMANCE_REPORT.md), [calibration](OOD_AND_CALIBRATION_REPORT.md), [benchmark](NEW_MODEL_BENCHMARK_REPORT.md), [scenario tests](REAL_WORLD_IMAGE_TEST_REPORT.md).

## What changed where
| Part | Files |
|---|---|
| Two outputs, loss, stronger augmentation, Intel GPU support | `ml/training/models.py`, `train.py`, `ml/data_preprocessing/transforms.py` |
| Sources, labels, splits | `ml/configs/datasets.yaml`, `dataset/metadata/class_mapping.json`, `build_splits.py` |
| Thresholds and evaluation | `ml/evaluation/evaluate.py`, `ml/uncertainty/calibration.py` |
| Scenario tests A–L | `ml/evaluation/field_tests.py` (new) |
| Decision | `ml/inference/predictor.py` (web) and `Decision.kt`, `Classifier.kt` (phone): same order, same limits |
| Phone export | `ml/edge.py`, `scripts/deployment/export_edge.py`; bundle format 2 |
| Web | result panel, new **Performance** page |
| Android | result screen, new **Model performance** screen |

The status name `unsupported` stays in the API and in the phone's saved history, so old entries still open. Its text now reads "Not recognised as sugarcane".

## Unchanged by design
Kotlin, Compose, CameraX, ONNX Runtime Mobile and Room. Inference stays on the phone and the app still has no internet permission. FastAPI only serves the web version.
