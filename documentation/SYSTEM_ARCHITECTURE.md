# System architecture (app 2.1.0)

```
Training computer (Python)                                Phone (Kotlin, no internet permission)
dataset/ → ml/training → ml/evaluation → ml/benchmarking  models/edge/v1.2.0 is packed into the APK
                 ↓                                                        ↓
        models/best_model/  → scripts/deployment/export_edge.py → model.onnx + JSON files
                 ↓
        backend/ (FastAPI) → frontend/ (React)            the web version; the phone never uses it
```

## On the phone
```
camera or photo picker → Photos.kt: upright, long side 1024–2047 px
  → ImageOps.quality: size, blur, light                    → "Photo not usable"
  → ImageOps.toTensor: 256×256, same maths as in training
  → ONNX Runtime: probs, sugarcane, cams
  → decide(): sugarcane < 0.50                             → "Not recognised as sugarcane"
              best probability ≥ 0.786                     → "Reliable result"
              else                                         → "Not sure" + top three
  → normaliseHeatmap(): Grad-CAM of the best class
  → Room (result) + app-private JPEG (photo), if saving is on
```

| Part | File |
|---|---|
| Screens as a back stack, tabs, transitions | `MainActivity.kt` |
| State, background work, settings (DataStore) | `AppViewModel.kt` |
| Engine: bundle check, preprocessing, inference, decision | `inference/` |
| History (Room), photos, disease texts | `data/` |
| Theme, haptics, motion, shared components | `ui/Common.kt` |
| Screens | `ui/HomeScreens.kt`, `CaptureScreens.kt`, `ResultScreens.kt`, `InfoScreens.kt` |

The ONNX session runs on one background thread. The bundle's SHA-256 sums are checked every time the model is loaded.

## Decisions
* **One network, two outputs** (disease, sugarcane). See [CLASSIFICATION_ARCHITECTURE_CHANGE.md](CLASSIFICATION_ARCHITECTURE_CHANGE.md).
* **No separate plant-part model.** No source labels the plant part, and in our data the part is tied to the class (smut and grassy shoot
  photos are the only whole-plant photos), so such a model could only repeat the disease answer. The app instead names the plant part each
  condition needs, before the photo and in the result.
* **Grad-CAM is inside the ONNX graph**, written in closed form, because ONNX Runtime Mobile cannot compute gradients. See
  [GRADCAM_VALIDATION_REPORT.md](GRADCAM_VALIDATION_REPORT.md).
* **Thresholds live in the bundle**, not in Kotlin code. A new model brings its own.
* **Text is ready for translation:** interface text is in `res/values/strings.xml`. Disease texts come from `diseases.json` and would need one file per language.
* The older web architecture is described in [`docs/architecture/ARCHITECTURE.md`](../docs/architecture/ARCHITECTURE.md).
