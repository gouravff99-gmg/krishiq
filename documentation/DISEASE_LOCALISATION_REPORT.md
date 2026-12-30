# Showing where the disease is

**KRISHIQ cannot do this yet.** It names a condition; it does not outline lesions. No segmentation or detection model was trained.

| Question | Status |
|---|---|
| What is it? (classification) | works, see [REAL_WORLD_ACCURACY_REPORT.md](REAL_WORLD_ACCURACY_REPORT.md) |
| Where is the affected region? (detection) | not available |
| Which pixels are lesion? (segmentation) | not available |

**Reason:** no sugarcane source found has lesion masks or verified lesion boxes. Roboflow projects could not be read. General plant sets such as PlantSeg do not allow commercial use or changes.
Intersection over Union, Dice and detection scores therefore do not exist, and none is claimed.

## What the app shows instead
Grad-CAM, an 8×8 map of what influenced the answer. It is computed correctly and marks areas the model really used ([GRADCAM_VALIDATION_REPORT.md](GRADCAM_VALIDATION_REPORT.md)), but it cannot outline a lesion. Changed on 29 December 2026:
* "AI attention" is now **"Model explanation"**, described as approximate and "does not outline the disease". Same on the website.
* The original photo is shown first; the overlay appears only when chosen. Zoom and full view exist.
* The camera has **no** live AI grid: only framing corners. Checked in `CaptureScreens.kt`.

## Plan
1. An expert outlines lesions on about 300 photos, 50 each for red rot, rust, brown spot, mosaic and yellow leaf, plus healthy leaves. Tools: CVAT or Label Studio. A second person repeats 50 to measure agreement.
2. Train a small U-Net on the training farms; test on another farm. Report IoU and Dice per condition.
3. Show the mask in the app only if it holds on that farm.
