# Changelog

## Website – 31 December 2026
* **Explanation panel rebuilt:** original photo, heatmap and overlay, opacity slider, legend, method, confidence and a warning when the influence lies near the edge of the picture. Leaf colours stay natural.
* The map now comes from the prediction itself, without a second run: same predictions, less time and memory ([GRADCAM_VALIDATION_REPORT.md](GRADCAM_VALIDATION_REPORT.md)). The Android app is unchanged.

## App 2.2.0 – in progress, 31 December 2026
* **Answers can be read aloud** in English, Kannada and Hindi, offline, with a female or male voice where the device has one, and at three speeds. The same on the website ([CHAT_ASSISTANT.md](CHAT_ASSISTANT.md)).
* Heatmap in one violet hue, only as strong as the influence, as on the website. The rest of the leaf keeps its natural colours.
* Each condition can have its own confidence limit. Conditions the model saw on one farm only can be marked "never reliable"; the result then says why. The present model still has one limit for all.
* A written rule decides whether a new model may replace the present one (`ml/evaluation/replace.py`), fixed before the first score.
* [Photo checklist](PHOTO_CHECKLIST.md) for farm visits, English and Kannada.

## In progress – 30 December 2026, night
* **Ask**, a new tab: an assistant in Kannada, Hindi and English, by text or voice, entirely on the phone ([CHAT_ASSISTANT.md](CHAT_ASSISTANT.md)). New permission: microphone.
* The same assistant on the website, at the bottom right of every page.
* Uploads of ten sizes and formats give the same answer as the original in 97–100 % of cases; black-and-white files do not ([upload_test.md](../reports/evaluation/upload_test.md)).
* Training data v3 and a model that can see several conditions on one leaf, in training ([RED_ROT_ANALYSIS.md](RED_ROT_ANALYSIS.md)).

## Not released – 30 December 2026
* **The reports now describe the model that is in the app** (bundle `v1.2.0`). They still called it a candidate that is not in the app.
* Grad-CAM check, scenario tests and list of mistakes repeated with that model. They had only been run on the previous one.
* Web: the known limits named India only; training photos also come from Bangladesh.
* `run.py` ignored `KRISHIK_BACKEND_PORT` in `.env`; `npm run dev` did not.
* Web build tools: a dependency with a known weakness (`minimatch`) updated.

## App 2.1.0 – 30 December 2026
* The design of 1.2.0 is back, at the owner's request. The toy design of 2.0.0 is kept in `android-app/v2-toy-design-backup.zip`.
* The newer model (bundle `v1.2.0`) and its image-processing fix stay. The `VIBRATE` permission is gone.

## App 2.0.0 – 29 December 2026
* New look after Channapatna toys: spinning top, ring stacks, drawn conditions, picture diary, quiz.
* Ring stacks can be pushed, the top flies into the camera, and the model explanation can be dragged over the photo. Haptics have graded strength on Android 13 and later (new permission `VIBRATE`, granted without asking). See [UI_UX_IMPLEMENTATION.md](UI_UX_IMPLEMENTATION.md).
* Fixed: turning vibration on in the settings could not be felt.

## Not released – 29 December 2026, evening
* "AI attention" is now "Model explanation", clearly marked as approximate. New sentence on confidence and accuracy. App and website; **the app has to be rebuilt to show it**.
* Tests for never-seen farms, simulated screens and real screens; list of hard examples.
* New training recipe and a candidate model. **The app still uses the old model.** Eight new reports, starting with [REAL_WORLD_ACCURACY_REPORT.md](REAL_WORLD_ACCURACY_REPORT.md).
* The Assam dataset was rejected: copies, many of them from our training sources.

## App 1.2.0 – 29 December 2026
The model is unchanged (bundle `v1.1.0`). Saved results from 1.1.0 still open.

### Added
* Welcome pages, tab bar (rail on wide screens), dark theme, screen transitions, reduced motion, haptics, all with settings that are stored.
* Home: recent results with pictures, model status, photo tips.
* Camera: framing corners, focus ring, flash, camera switch, retake.
* Result: confidence bar with the limit for a reliable result, plant part, top three, explanation of the confidence, original / AI attention switch, full-screen zoom.
* Disease guide: cause of each disease, with sources.
* About and privacy page, storage use, confirmation before a result is deleted.
* `ml/evaluation/gradcam_check.py`: tests whether the heatmap is right and whether it matters.
* `JourneyTest`: UI tests with the real model. `export_edge.py --text-only`.
* The remaining V1 documents. Four reports were renamed: `DATASET_REPORT`, `MODEL_BENCHMARK_REPORT`, `MODEL_EVALUATION_REPORT`, `CALIBRATION_AND_OOD_REPORT`.

### Fixed
* Turning the phone during an analysis lost the result screen.
* Leaving the photo page during an analysis could show the old result with the next photo.
* Retaking a photo went back to the home screen instead of the camera.
* On Android 9 to 11, leaving with Back and reopening loaded a second copy of the model (over 100 MB).
* The known limits named India only; training photos also come from Bangladesh.

### Changed
* Release builds without a keystore are signed with the debug key, so they can be installed for testing. They must not be published.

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
