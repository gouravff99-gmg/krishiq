# Final model

Generated 2026-12-29 21:04 by `python -m ml.benchmarking.compare`. All numbers are read from
`experiments/<arch>/runs/<run>/eval.json`; nothing here is typed by hand.




## Selected model: **convnext**

The benchmark chose this architecture (`../benchmark/model_comparison.md`). It was then retrained with field photos of
dried leaves added to the training data, because they caused most confident mistakes on the new farm.
Internal-test and external-test results below were not used for selection.

## Classification quality

| Model | Split | n | Accuracy | Macro-F1 | Weighted-F1 | ECE raw → calibrated | AURC | Coverage @ op | Acc on accepted |
|---|---|---|---|---|---|---|---|---|---|
| convnext | validation | 1227 | 0.9829 | 0.9767 | 0.9827 | 0.013 → 0.018 | 0.0016 | 0.954 | 0.9940 |
| convnext | validation_field | 1227 | 0.9617 | 0.9467 | 0.9621 | 0.011 → 0.020 | 0.0035 | 0.919 | 0.9876 |
| convnext | calibration | 639 | 0.8873 | 0.9153 | 0.9149 | 0.042 → 0.039 | 0.0232 | 0.804 | 0.9455 |
| convnext | test | 1202 | 0.9809 | 0.9788 | 0.9810 | 0.008 → 0.015 | 0.0020 | 0.963 | 0.9914 |
| convnext | external | 1343 | 0.8250 | 0.8021 | 0.8366 | 0.080 → 0.070 | 0.0834 | 0.725 | 0.8973 |

* `test` = internal held-out split (same sources as training, duplicate-group aware).
* `external` = photos from Shikalgar and Kolase; none of these photos was used for training or selection.
  Other photos of the Shikalgar farm set the thresholds, and 157 of its dried leaves were trained on, so only the dried-leaf result is not farm-independent.
* ECE = expected calibration error (15 bins). Calibrated = temperature scaling, the more cautious of a fit on validation and on calibration photos.
* AURC = area under the risk–coverage curve (lower is better abstention ranking).
* Coverage / accuracy on accepted = behaviour at the deployed operating point below.

## Cost

| Model | timm weights | Params (M) | Checkpoint (MB) | Latency bs=1 accel (ms) | Latency bs=1 CPU (ms) | Best epoch | Epochs run | Train time (min) | Pilot run? |
|---|---|---|---|---|---|---|---|---|---|
| convnext | `convnext_tiny.fb_in22k_ft_in1k` | 27.8 | 111 | 38.9 | 290.7 | 12 | 12 | 99 | no |

## Photos without a correct disease answer

| Model | Photos | Set | n | Refused as not sugarcane | Uncertain | Reliable (harmful) | Former gate refused |
|---|---|---|---|---|---|---|---|
| convnext | not sugarcane | ood_dtd | 599 | 0.945 | 0.052 | 0.003 | 0.998 |
| convnext | not sugarcane | ood_flowers102 | 600 | 1.000 | 0.000 | 0.000 | 1.000 |
| convnext | not sugarcane | ood_maize_cn | 400 | 0.610 | 0.345 | 0.045 | 0.907 |
| convnext | not sugarcane | ood_millet | 400 | 0.875 | 0.065 | 0.060 | 1.000 |
| convnext | not sugarcane | ood_people | 250 | 1.000 | 0.000 | 0.000 | 1.000 |
| convnext | not sugarcane | ood_rice_bd | 383 | 0.514 | 0.384 | 0.102 | 1.000 |
| convnext | not sugarcane | test | 499 | 0.998 | 0.002 | 0.000 | 1.000 |
| convnext | Mawa | calibration | 17 | 0.000 | 0.882 | 0.118 | |
| convnext | Mites | calibration | 95 | 0.000 | 0.747 | 0.253 | |
| convnext | RedSpot | calibration | 194 | 0.000 | 0.309 | 0.691 | |
| convnext | unfamiliar condition | calibration | 306 | 0.000 | 0.477 | 0.523 | 0.288 |
| convnext | Mawa | external | 35 | 0.000 | 0.943 | 0.057 | |
| convnext | Mites | external | 268 | 0.000 | 0.743 | 0.257 | |
| convnext | RedSpot | external | 406 | 0.000 | 0.160 | 0.840 | |
| convnext | White leaf | external | 57 | 0.000 | 0.912 | 0.088 | |
| convnext | unfamiliar condition | external | 766 | 0.000 | 0.456 | 0.544 | 0.393 |
| convnext | Early Shoot Borer | test | 28 | 0.000 | 1.000 | 0.000 | |
| convnext | EyeSpot | test | 9 | 0.000 | 1.000 | 0.000 | |
| convnext | RedLeafSpot | test | 5 | 0.000 | 1.000 | 0.000 | |
| convnext | RingSpot | test | 14 | 0.000 | 1.000 | 0.000 | |
| convnext | wolly aphid.216 | test | 31 | 0.000 | 1.000 | 0.000 | |
| convnext | unfamiliar condition | test | 87 | 0.000 | 1.000 | 0.000 | 0.690 |

## Deployed operating point (convnext)

* Temperature: **1.184**
* Confidence threshold: **0.786**, the stricter of two limits: at most 2% wrong
  on validation (0.514) and at most 10% wrong on the calibration source
  (0.786). At this limit validation coverage is 93.7% with
  0.91% wrong; calibration source 80.4% with
  5.45% wrong (supported conditions; when setting the limits, a confident answer to a photo
  with an unsupported condition also counts as wrong). Below it the app answers *uncertain*.
* Sugarcane threshold: **0.500** on the separate sugarcane head: at most
  2.0% of the calibration source's sugarcane may be refused, and never a photo the head finds more likely
  sugarcane than not. The former Mahalanobis gate is only reported, it no longer decides anything.

Figures: `confusion_matrix.png`, `confusion_matrix_external.png` (if external data exists),
`training_curves.png`, `calibration_risk_coverage.png`. Per-class numbers: `classification_report.csv`.
