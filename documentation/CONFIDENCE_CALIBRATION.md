# Confidence

Three different numbers:
* **Raw score:** the network's softmax output. Never shown.
* **Confidence:** the raw score corrected by temperature scaling. It describes one photo.
* **Accuracy:** share of right answers on a labelled test set. It describes the model.

The app and website say: "Prediction confidence describes this photograph. Overall accuracy describes performance across a labelled test dataset."

| Outside farms, 1,343 photos | Previous (v1.1.0) | Shipped (v1.2.0) |
|---|---|---|
| Temperature | 1.17 | 1.18 |
| Calibration error, raw → corrected | 0.078 → 0.058 | 0.080 → 0.070 |
| Limit for "reliable" | 74 % | 79 % |
| Photos with a confident answer | 79.2 % | 72.5 % |
| Confident answers that were right | 89.5 % | 89.7 % |

## Why a clearly diseased leaf can get 54 %
1. **Unfamiliar farm.** Confidence falls mostly on photos unlike the training farms. That is the intended behaviour.
2. **Two conditions on one leaf** share the score. Red rot with rust is the most frequent case.
3. **Conditions that look alike:** yellow leaf against dried leaf and red rot.
4. **Calibration** lowers scores slightly, because the model is overconfident on new farms.

Preprocessing is not the cause: phone and Python give the same answers. Raising the number would only hide the doubt.

Limits are set on validation photos and on calibration photos of another farm, never on the tests. Class-specific calibration was not tried: only four conditions have calibration photos.
Method and refusal of other plants: [CALIBRATION_AND_OOD_REPORT.md](CALIBRATION_AND_OOD_REPORT.md).
