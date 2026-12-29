# Model comparison

Generated 2026-12-29 14:23 by `python -m ml.benchmarking.compare`. All numbers are read from
`experiments/<arch>/runs/<run>/eval.json`; nothing here is typed by hand.




## Selected model: **convnext**

Rule (set after the first MobileNetV3 results showed the drop on new farms, before EfficientNet-B0 and ConvNeXt were
evaluated): highest mean of macro-F1 on field-varied validation photos and on the calibration photos among models whose FP32
weights are ≤ 30 MB, AURC as tie-break within 0.005; a larger model wins only with a lead above 0.02.
Scores: mobilenetv3 0.7873, efficientnet_b0 0.7850, convnext 0.8178.
Internal-test and external-test results below were not used for selection.

## Classification quality

| Model | Split | n | Accuracy | Macro-F1 | Weighted-F1 | ECE raw → calibrated | AURC | Coverage @ op | Acc on accepted |
|---|---|---|---|---|---|---|---|---|---|
| mobilenetv3 | validation | 1227 | 0.9739 | 0.9743 | 0.9739 | 0.011 → 0.098 | 0.0018 | 0.546 | 0.9985 |
| mobilenetv3 | validation_field | 1227 | 0.9535 | 0.9437 | 0.9534 | 0.011 → 0.110 | 0.0035 | 0.478 | 1.0000 |
| mobilenetv3 | calibration | 639 | 0.6166 | 0.6309 | 0.6354 | 0.143 → 0.163 | 0.2567 | 0.091 | 0.9310 |
| mobilenetv3 | test | 1202 | 0.9667 | 0.9688 | 0.9668 | 0.013 → 0.090 | 0.0032 | 0.542 | 0.9985 |
| mobilenetv3 | external | 1500 | 0.6013 | 0.5528 | 0.5952 | 0.152 → 0.158 | 0.2938 | 0.099 | 0.7718 |
| efficientnet_b0 | validation | 1227 | 0.9878 | 0.9870 | 0.9878 | 0.009 → 0.119 | 0.0008 | 0.033 | 1.0000 |
| efficientnet_b0 | validation_field | 1227 | 0.9617 | 0.9505 | 0.9616 | 0.013 → 0.125 | 0.0029 | 0.018 | 1.0000 |
| efficientnet_b0 | calibration | 639 | 0.5712 | 0.6195 | 0.6237 | 0.226 → 0.224 | 0.3842 | 0.003 | 1.0000 |
| efficientnet_b0 | test | 1202 | 0.9775 | 0.9761 | 0.9777 | 0.018 → 0.107 | 0.0029 | 0.047 | 1.0000 |
| efficientnet_b0 | external | 1500 | 0.5953 | 0.5721 | 0.6099 | 0.207 → 0.245 | 0.3686 | 0.000 | – |
| convnext | validation | 1227 | 0.9853 | 0.9853 | 0.9853 | 0.006 → 0.092 | 0.0013 | 0.760 | 0.9989 |
| convnext | validation_field | 1227 | 0.9707 | 0.9626 | 0.9708 | 0.010 → 0.113 | 0.0024 | 0.659 | 0.9988 |
| convnext | calibration | 639 | 0.6526 | 0.6730 | 0.6785 | 0.194 → 0.075 | 0.1570 | 0.224 | 0.9301 |
| convnext | test | 1202 | 0.9809 | 0.9805 | 0.9810 | 0.009 → 0.087 | 0.0026 | 0.776 | 0.9925 |
| convnext | external | 1500 | 0.6460 | 0.5961 | 0.6337 | 0.190 → 0.065 | 0.2003 | 0.211 | 0.8770 |

* `test` = internal held-out split (same sources as training, duplicate-group aware).
* `external` = images from independent datasets never used for training or selection. If absent,
  **generalisation beyond the training sources is unverified**.
* ECE = expected calibration error (15 bins). Calibrated = temperature scaling fitted on validation.
* AURC = area under the risk–coverage curve (lower is better abstention ranking).
* Coverage / accuracy on accepted = behaviour at the deployed operating point below.

## Cost

| Model | timm weights | Params (M) | Checkpoint (MB) | Latency bs=1 accel (ms) | Latency bs=1 CPU (ms) | Best epoch | Epochs run | Train time (min) | Pilot run? |
|---|---|---|---|---|---|---|---|---|---|
| mobilenetv3 | `mobilenetv3_large_100.ra_in1k` | 4.2 | 17 | – | 35.6 | 12 | 12 | 23 | no |
| efficientnet_b0 | `efficientnet_b0.ra_in1k` | 4.0 | 16 | – | 49.4 | 10 | 12 | 35 | no |
| convnext | `convnext_tiny.fb_in22k_ft_in1k` | 27.8 | 111 | – | 103.9 | 11 | 12 | 80 | no |

## Photos without a correct disease answer

| Model | Photos | Set | n | Refused as not sugarcane | Uncertain | Reliable (harmful) | Former gate refused |
|---|---|---|---|---|---|---|---|
| mobilenetv3 | not sugarcane | ood_dtd | 599 | 0.833 | 0.167 | 0.000 | 0.649 |
| mobilenetv3 | not sugarcane | ood_flowers102 | 600 | 0.975 | 0.025 | 0.000 | 0.272 |
| mobilenetv3 | not sugarcane | ood_maize_cn | 400 | 0.362 | 0.637 | 0.000 | 0.075 |
| mobilenetv3 | not sugarcane | ood_millet | 400 | 0.550 | 0.450 | 0.000 | 0.113 |
| mobilenetv3 | not sugarcane | ood_people | 250 | 0.984 | 0.016 | 0.000 | 0.380 |
| mobilenetv3 | not sugarcane | ood_rice_bd | 383 | 0.209 | 0.791 | 0.000 | 0.501 |
| mobilenetv3 | not sugarcane | test | 499 | 0.984 | 0.016 | 0.000 | 0.248 |
| mobilenetv3 | Mawa | calibration | 17 | 0.176 | 0.824 | 0.000 | |
| mobilenetv3 | Mites | calibration | 95 | 0.011 | 0.968 | 0.021 | |
| mobilenetv3 | RedSpot | calibration | 194 | 0.000 | 0.655 | 0.345 | |
| mobilenetv3 | unfamiliar condition | calibration | 306 | 0.013 | 0.761 | 0.225 | 0.337 |
| mobilenetv3 | Mawa | external | 35 | 0.029 | 0.971 | 0.000 | |
| mobilenetv3 | Mites | external | 268 | 0.000 | 0.981 | 0.019 | |
| mobilenetv3 | RedSpot | external | 406 | 0.000 | 0.633 | 0.367 | |
| mobilenetv3 | White leaf | external | 57 | 0.140 | 0.860 | 0.000 | |
| mobilenetv3 | unfamiliar condition | external | 766 | 0.012 | 0.787 | 0.201 | 0.368 |
| mobilenetv3 | Early Shoot Borer | test | 28 | 0.000 | 1.000 | 0.000 | |
| mobilenetv3 | EyeSpot | test | 9 | 0.000 | 1.000 | 0.000 | |
| mobilenetv3 | RedLeafSpot | test | 5 | 0.000 | 1.000 | 0.000 | |
| mobilenetv3 | RingSpot | test | 14 | 0.000 | 1.000 | 0.000 | |
| mobilenetv3 | wolly aphid.216 | test | 31 | 0.000 | 1.000 | 0.000 | |
| mobilenetv3 | unfamiliar condition | test | 87 | 0.000 | 1.000 | 0.000 | 0.046 |
| efficientnet_b0 | not sugarcane | ood_dtd | 599 | 0.900 | 0.100 | 0.000 | 0.441 |
| efficientnet_b0 | not sugarcane | ood_flowers102 | 600 | 0.987 | 0.013 | 0.000 | 0.020 |
| efficientnet_b0 | not sugarcane | ood_maize_cn | 400 | 0.547 | 0.453 | 0.000 | 0.250 |
| efficientnet_b0 | not sugarcane | ood_millet | 400 | 0.637 | 0.362 | 0.000 | 0.525 |
| efficientnet_b0 | not sugarcane | ood_people | 250 | 0.992 | 0.008 | 0.000 | 0.016 |
| efficientnet_b0 | not sugarcane | ood_rice_bd | 383 | 0.352 | 0.648 | 0.000 | 0.770 |
| efficientnet_b0 | not sugarcane | test | 499 | 0.990 | 0.010 | 0.000 | 0.052 |
| efficientnet_b0 | Mawa | calibration | 17 | 0.235 | 0.765 | 0.000 | |
| efficientnet_b0 | Mites | calibration | 95 | 0.011 | 0.989 | 0.000 | |
| efficientnet_b0 | RedSpot | calibration | 194 | 0.000 | 0.985 | 0.015 | |
| efficientnet_b0 | unfamiliar condition | calibration | 306 | 0.016 | 0.974 | 0.010 | 0.294 |
| efficientnet_b0 | Mawa | external | 35 | 0.200 | 0.800 | 0.000 | |
| efficientnet_b0 | Mites | external | 268 | 0.004 | 0.996 | 0.000 | |
| efficientnet_b0 | RedSpot | external | 406 | 0.000 | 1.000 | 0.000 | |
| efficientnet_b0 | White leaf | external | 57 | 0.000 | 1.000 | 0.000 | |
| efficientnet_b0 | unfamiliar condition | external | 766 | 0.010 | 0.990 | 0.000 | 0.398 |
| efficientnet_b0 | Early Shoot Borer | test | 28 | 0.000 | 1.000 | 0.000 | |
| efficientnet_b0 | EyeSpot | test | 9 | 0.000 | 1.000 | 0.000 | |
| efficientnet_b0 | RedLeafSpot | test | 5 | 0.000 | 1.000 | 0.000 | |
| efficientnet_b0 | RingSpot | test | 14 | 0.000 | 1.000 | 0.000 | |
| efficientnet_b0 | wolly aphid.216 | test | 31 | 0.000 | 1.000 | 0.000 | |
| efficientnet_b0 | unfamiliar condition | test | 87 | 0.000 | 1.000 | 0.000 | 0.874 |
| convnext | not sugarcane | ood_dtd | 599 | 0.933 | 0.065 | 0.002 | 0.998 |
| convnext | not sugarcane | ood_flowers102 | 600 | 1.000 | 0.000 | 0.000 | 1.000 |
| convnext | not sugarcane | ood_maize_cn | 400 | 0.465 | 0.535 | 0.000 | 0.968 |
| convnext | not sugarcane | ood_millet | 400 | 0.820 | 0.180 | 0.000 | 1.000 |
| convnext | not sugarcane | ood_people | 250 | 1.000 | 0.000 | 0.000 | 1.000 |
| convnext | not sugarcane | ood_rice_bd | 383 | 0.410 | 0.590 | 0.000 | 0.997 |
| convnext | not sugarcane | test | 499 | 1.000 | 0.000 | 0.000 | 1.000 |
| convnext | Mawa | calibration | 17 | 0.000 | 1.000 | 0.000 | |
| convnext | Mites | calibration | 95 | 0.000 | 0.958 | 0.042 | |
| convnext | RedSpot | calibration | 194 | 0.000 | 0.541 | 0.459 | |
| convnext | unfamiliar condition | calibration | 306 | 0.000 | 0.696 | 0.304 | 0.301 |
| convnext | Mawa | external | 35 | 0.000 | 1.000 | 0.000 | |
| convnext | Mites | external | 268 | 0.000 | 0.993 | 0.007 | |
| convnext | RedSpot | external | 406 | 0.000 | 0.515 | 0.485 | |
| convnext | White leaf | external | 57 | 0.035 | 0.965 | 0.000 | |
| convnext | unfamiliar condition | external | 766 | 0.003 | 0.738 | 0.260 | 0.413 |
| convnext | Early Shoot Borer | test | 28 | 0.000 | 1.000 | 0.000 | |
| convnext | EyeSpot | test | 9 | 0.000 | 1.000 | 0.000 | |
| convnext | RedLeafSpot | test | 5 | 0.000 | 1.000 | 0.000 | |
| convnext | RingSpot | test | 14 | 0.000 | 1.000 | 0.000 | |
| convnext | wolly aphid.216 | test | 31 | 0.000 | 1.000 | 0.000 | |
| convnext | unfamiliar condition | test | 87 | 0.000 | 1.000 | 0.000 | 0.552 |

## Deployed operating point (convnext)

* Temperature: **2.186**
* Confidence threshold: **0.868**, the stricter of two limits: at most 2% wrong
  on validation (0.257) and at most 10% wrong on the calibration source
  (0.868). At this limit validation coverage is 70.9% with
  0.11% wrong; calibration source 22.4% with
  6.99% wrong (supported conditions; when setting the limits, a confident answer to a photo
  with an unsupported condition also counts as wrong). Below it the app answers *uncertain*.
* Sugarcane threshold: **0.095** on the separate sugarcane head: at most
  2.0% of the calibration source's sugarcane may be refused, and never a photo the head finds more likely
  sugarcane than not. The former Mahalanobis gate is only reported, it no longer decides anything.

Figures: `confusion_matrix.png`, `confusion_matrix_external.png` (if external data exists),
`training_curves.png`, `calibration_risk_coverage.png`. Per-class numbers: `classification_report.csv`.
