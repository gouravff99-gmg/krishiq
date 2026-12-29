# Real-world photo tests

Original files through the same code the app uses (`python -m ml.evaluation.field_tests`), final model `convnext-20261229-125041`.
Every photo with its expected behaviour, prediction, confidence, state and correctness: `reports/evaluation/field_tests.csv`.

| Scenario | Photos | Expected | Confident | Uncertain | Refused: not sugarcane | Unusable | Top class right | Confident answers right |
|---|---|---|---|---|---|---|---|---|
| A. Training sources, held-out photos | 60 | correct class | 98 % | 2 % | 0 % | 0 % | 100 % | 100 % |
| B. Independent sources | 60 | correct class | 82 % | 18 % | 0 % | 0 % | 83 % | 86 % |
| C. Darker | 120 | correct class | 92 % | 8 % | 0 % | 0 % | 92 % | 93 % |
| C. Brighter | 120 | correct class | 89 % | 11 % | 0 % | 0 % | 89 % | 92 % |
| C. Warm light | 120 | correct class | 87 % | 13 % | 0 % | 0 % | 88 % | 92 % |
| C. Cool light | 120 | correct class | 90 % | 10 % | 0 % | 0 % | 90 % | 94 % |
| D. Other background: Kolase | 60 | correct class | 68 % | 27 % | 5 % | 0 % | 68 % | 68 % |
| D. Other background: Shikalgar | 60 | correct class | 83 % | 17 % | 0 % | 0 % | 88 % | 96 % |
| D. Centre 60 % only | 120 | correct class | 88 % | 3 % | 0 % | 8 % | 93 % | 93 % |
| D. Centre 35 % only ¹ | 120 | correct class | 0 % | 0 % | 0 % | 100 % | – | – |
| E. Rotated 30° | 120 | correct class | 87 % | 10 % | 3 % | 0 % | 89 % | 91 % |
| E. Rotated 90° | 120 | correct class | 87 % | 12 % | 1 % | 0 % | 90 % | 94 % |
| E. Tilted | 120 | correct class | 82 % | 11 % | 8 % | 0 % | 88 % | 91 % |
| F. Healthy, independent sources | 60 | correct class | 70 % | 25 % | 5 % | 0 % | 82 % | 90 % |
| G. Supported diseases, independent sources | 60 | correct class | 82 % | 18 % | 0 % | 0 % | 77 % | 82 % |
| H. Other plants | 60 | not sugarcane | 2 % | 30 % | 68 % | 0 % | – | – |
| I. People | 60 | not sugarcane | 0 % | 0 % | 97 % | 3 % | – | – |
| J. Damaged files and a non-image | 11 | unusable | 0 % | 0 % | 0 % | 100 % | – | – |
| K. Conditions the app does not cover | 60 | uncertain | **33 %** | 53 % | 0 % | 13 % | – | – |
| L. Low resolution (224 px) | 120 | correct class | 91 % | 9 % | 0 % | 0 % | 92 % | 94 % |
| L. Heavy JPEG compression | 120 | correct class | 82 % | 17 % | 2 % | 0 % | 86 % | 90 % |
| L. Strong blur | 60 | unusable | 0 % | 0 % | 0 % | 100 % | – | – |

¹ The test copies are 512 px, so this crop falls below the 224 px minimum. A normal phone photo cropped the same way would be large enough.

C, E and L change real photos by computer, half from training sources and half from independent ones. D uses real photos from other farms; no backgrounds were swapped artificially.

## Where expectations were not met
* **K:** a third got a confident answer. Most are "RedSpot" photos called red rot, which they resemble. Mite damage is the real problem.
* **H:** 30 % of other plants end as *uncertain* instead of refused. No treatment advice is shown for them.
* **D, Kolase:** many leaves show red rot and rust together but have one label.

## The photo from the screenshot
Found as `Downloads/images.jpg` (452×678 px). It carries a stock-agency watermark, so it was neither stored in the project nor trained on.

| | Old model | New model |
|---|---|---|
| Result | **Outside supported scope** | **Uncertain**, recognised as sugarcane (0.96) |
| Leading classes | none shown | rust 48 %, mosaic 12 %, red rot 12 % |
| Checked in | running web API | Python, new web API, and the Android app on the emulator (rust 47 %) |

**Its true disease is unknown** and no label was assigned. Sorghum with leaf spots looks almost the same, so even the plant cannot be confirmed from this photo alone.
