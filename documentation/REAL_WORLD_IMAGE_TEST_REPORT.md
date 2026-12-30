# Real-world photo tests

Original files through the same code the app uses (`python -m ml.evaluation.field_tests`), shipped model `convnext-20261229-185831`.
Every photo with its expected behaviour, prediction, confidence, state and correctness: `reports/evaluation/field_tests.csv`.

| Scenario | Photos | Expected | Confident | Uncertain | Refused: not sugarcane | Unusable | Top class right | Confident answers right |
|---|---|---|---|---|---|---|---|---|
| A. Training sources, held-out photos | 60 | correct class | 98 % | 2 % | 0 % | 0 % | 100 % | 100 % |
| B. Independent sources | 60 | correct class | 72 % | 28 % | 0 % | 0 % | 87 % | 91 % |
| C. Darker | 120 | correct class | 90 % | 9 % | 1 % | 0 % | 93 % | 94 % |
| C. Brighter | 120 | correct class | 87 % | 13 % | 0 % | 0 % | 91 % | 94 % |
| C. Warm light | 120 | correct class | 87 % | 13 % | 0 % | 0 % | 92 % | 94 % |
| C. Cool light | 120 | correct class | 83 % | 17 % | 0 % | 0 % | 92 % | 95 % |
| D. Other background: Kolase | 60 | correct class | 62 % | 38 % | 0 % | 0 % | 67 % | 73 % |
| D. Other background: Shikalgar | 60 | correct class | 83 % | 17 % | 0 % | 0 % | 87 % | 90 % |
| D. Centre 60 % only | 120 | correct class | 81 % | 11 % | 0 % | 8 % | 94 % | 95 % |
| D. Centre 35 % only ¹ | 120 | correct class | 0 % | 0 % | 0 % | 100 % | – | – |
| E. Rotated 30° | 120 | correct class | 83 % | 15 % | 2 % | 0 % | 89 % | 94 % |
| E. Rotated 90° | 120 | correct class | 81 % | 18 % | 1 % | 0 % | 91 % | 95 % |
| E. Tilted | 120 | correct class | 81 % | 15 % | 4 % | 0 % | 90 % | 91 % |
| F. Healthy, independent sources | 60 | correct class | 57 % | 43 % | 0 % | 0 % | 78 % | 94 % |
| G. Supported diseases, independent sources | 60 | correct class | 80 % | 20 % | 0 % | 0 % | 77 % | 81 % |
| H. Other plants | 60 | not sugarcane | 5 % | 28 % | 67 % | 0 % | – | – |
| I. People | 60 | not sugarcane | 0 % | 0 % | 97 % | 3 % | – | – |
| J. Damaged files and a non-image | 11 | unusable | 0 % | 0 % | 0 % | 100 % | – | – |
| K. Conditions the app does not cover | 60 | uncertain | **28 %** | 58 % | 0 % | 13 % | – | – |
| L. Low resolution (224 px) | 120 | correct class | 86 % | 13 % | 1 % | 0 % | 93 % | 95 % |
| L. Heavy JPEG compression | 120 | correct class | 81 % | 17 % | 2 % | 0 % | 91 % | 94 % |
| L. Strong blur | 60 | unusable | 0 % | 0 % | 0 % | 100 % | – | – |

¹ The test copies are 512 px, so this crop falls below the 224 px minimum. A normal phone photo cropped the same way would be large enough.

C, E and L change real photos by computer, half from training sources and half from independent ones. D uses real photos from other farms; no backgrounds were swapped artificially.

## Where expectations were not met
* **K:** 28 % got a confident answer. Of these 17 photos, 13 are "RedSpot" called red rot, which they resemble. On the full set, mite damage gets a confident wrong answer in 26 % of cases.
* **H:** 28 % of other plants end as *uncertain* instead of refused. No treatment advice is shown for them.
* **D, Kolase:** many leaves show red rot and rust together but have one label.

## The photo from the screenshot
Found as `Downloads/images.jpg` (452×678 px). It carries a stock-agency watermark, so it was neither stored in the project nor trained on.

Checked with the model of bundle v1.1.0, not repeated since.

| | Old model | New model (v1.1.0) |
|---|---|---|
| Result | **Outside supported scope** | **Uncertain**, recognised as sugarcane (0.96) |
| Leading classes | none shown | rust 48 %, mosaic 12 %, red rot 12 % |
| Checked in | running web API | Python, new web API, and the Android app on the emulator (rust 47 %) |

**Its true disease is unknown** and no label was assigned. Sorghum with leaf spots looks almost the same, so even the plant cannot be confirmed from this photo alone.
