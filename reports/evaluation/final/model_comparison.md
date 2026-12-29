# Final model

Generated 2026-12-29 14:25 by `python -m ml.benchmarking.compare`. All numbers are read from
`experiments/<arch>/runs/<run>/eval.json`; nothing here is typed by hand.




## Selected model: **convnext**

The benchmark chose this architecture (`../benchmark/model_comparison.md`). It was then retrained with field photos of
dried leaves added to the training data, because they caused most confident mistakes on the new farm.
Internal-test and external-test results below were not used for selection.

## Classification quality

| Model | Split | n | Accuracy | Macro-F1 | Weighted-F1 | ECE raw → calibrated | AURC | Coverage @ op | Acc on accepted |
|---|---|---|---|---|---|---|---|---|---|
| convnext | validation | 1227 | 0.9821 | 0.9760 | 0.9821 | 0.007 → 0.010 | 0.0006 | 0.980 | 0.9942 |
| convnext | validation_field | 1227 | 0.9780 | 0.9708 | 0.9780 | 0.009 → 0.016 | 0.0019 | 0.964 | 0.9941 |
| convnext | calibration | 639 | 0.8748 | 0.9069 | 0.9073 | 0.042 → 0.038 | 0.0215 | 0.804 | 0.9475 |
| convnext | test | 1202 | 0.9809 | 0.9784 | 0.9810 | 0.007 → 0.013 | 0.0013 | 0.978 | 0.9906 |
| convnext | external | 1343 | 0.8243 | 0.8034 | 0.8373 | 0.078 → 0.058 | 0.0840 | 0.792 | 0.8946 |

* `test` = internal held-out split (same sources as training, duplicate-group aware).
* `external` = photos from Shikalgar and Kolase; none of these photos was used for training or selection.
  Other photos of the Shikalgar farm set the thresholds, and 157 of its dried leaves were trained on, so only the dried-leaf result is not farm-independent.
* ECE = expected calibration error (15 bins). Calibrated = temperature scaling, the more cautious of a fit on validation and on calibration photos.
* AURC = area under the risk–coverage curve (lower is better abstention ranking).
* Coverage / accuracy on accepted = behaviour at the deployed operating point below.

## Cost

| Model | timm weights | Params (M) | Checkpoint (MB) | Latency bs=1 accel (ms) | Latency bs=1 CPU (ms) | Best epoch | Epochs run | Train time (min) | Pilot run? |
|---|---|---|---|---|---|---|---|---|---|
| convnext | `convnext_tiny.fb_in22k_ft_in1k` | 27.8 | 111 | 11.5 | 59.7 | 11 | 12 | 79 | no |

## Photos without a correct disease answer

| Model | Photos | Set | n | Refused as not sugarcane | Uncertain | Reliable (harmful) | Former gate refused |
|---|---|---|---|---|---|---|---|
| convnext | not sugarcane | ood_dtd | 599 | 0.987 | 0.012 | 0.002 | 0.998 |
| convnext | not sugarcane | ood_flowers102 | 600 | 1.000 | 0.000 | 0.000 | 1.000 |
| convnext | not sugarcane | ood_maize_cn | 400 | 0.605 | 0.388 | 0.007 | 0.945 |
| convnext | not sugarcane | ood_millet | 400 | 0.910 | 0.060 | 0.030 | 0.998 |
| convnext | not sugarcane | ood_people | 250 | 1.000 | 0.000 | 0.000 | 1.000 |
| convnext | not sugarcane | ood_rice_bd | 383 | 0.559 | 0.337 | 0.104 | 1.000 |
| convnext | not sugarcane | test | 499 | 1.000 | 0.000 | 0.000 | 1.000 |
| convnext | Mawa | calibration | 17 | 0.000 | 0.882 | 0.118 | |
| convnext | Mites | calibration | 95 | 0.000 | 0.737 | 0.263 | |
| convnext | RedSpot | calibration | 194 | 0.000 | 0.247 | 0.753 | |
| convnext | unfamiliar condition | calibration | 306 | 0.000 | 0.435 | 0.565 | 0.314 |
| convnext | Mawa | external | 35 | 0.000 | 0.971 | 0.029 | |
| convnext | Mites | external | 268 | 0.000 | 0.724 | 0.276 | |
| convnext | RedSpot | external | 406 | 0.000 | 0.133 | 0.867 | |
| convnext | White leaf | external | 57 | 0.035 | 0.965 | 0.000 | |
| convnext | unfamiliar condition | external | 766 | 0.003 | 0.440 | 0.557 | 0.432 |
| convnext | Early Shoot Borer | test | 28 | 0.000 | 1.000 | 0.000 | |
| convnext | EyeSpot | test | 9 | 0.000 | 1.000 | 0.000 | |
| convnext | RedLeafSpot | test | 5 | 0.000 | 1.000 | 0.000 | |
| convnext | RingSpot | test | 14 | 0.000 | 1.000 | 0.000 | |
| convnext | wolly aphid.216 | test | 31 | 0.000 | 1.000 | 0.000 | |
| convnext | unfamiliar condition | test | 87 | 0.000 | 1.000 | 0.000 | 0.529 |

## Deployed operating point (convnext)

* Temperature: **1.168**
* Confidence threshold: **0.743**, the stricter of two limits: at most 2% wrong
  on validation (0.332) and at most 10% wrong on the calibration source
  (0.743). At this limit validation coverage is 97.2% with
  0.59% wrong; calibration source 81.4% with
  5.19% wrong (supported conditions; when setting the limits, a confident answer to a photo
  with an unsupported condition also counts as wrong). Below it the app answers *uncertain*.
* Sugarcane threshold: **0.500** on the separate sugarcane head: at most
  2.0% of the calibration source's sugarcane may be refused, and never a photo the head finds more likely
  sugarcane than not. The former Mahalanobis gate is only reported, it no longer decides anything.

Figures: `confusion_matrix.png`, `confusion_matrix_external.png` (if external data exists),
`training_curves.png`, `calibration_risk_coverage.png`. Per-class numbers: `classification_report.csv`.
