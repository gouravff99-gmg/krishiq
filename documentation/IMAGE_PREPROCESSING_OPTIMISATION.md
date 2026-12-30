# Image preprocessing

**Input size.** Previous model (v1.1.0), 639 labelled calibration photos, only the input size changed:

| Input | Accuracy | Rust found | Yellow leaf found |
|---|---|---|---|
| 224 (as trained) | 87.5 % | 91 % | 76 % |
| 256 | 89.7 % | 93 % | 76 % |
| 288 | 88.4 % | 95 % | 74 % |
| 320 | 89.2 % | 96 % | 73 % |
| 224 and 288 averaged | 89.4 % | | |

The differences are within the uncertainty of ± 2.5 points. More pixels help rust a little and nothing else.
The shipped model (v1.2.0) was trained at 256 with new augmentation: 88.7 % on calibration photos, 82.5 % on outside farms (previous: 87.5 % and 82.4 %). Its 256 input needs about 1.3 times the computation.
Averaging both models gave 82.4 % on outside farms, so it was dropped. Tiling was not tried: small lesions are not the main error.

**Kept as it is**
* The whole photo is resized to a square, never cropped, so lesions at the edge survive.
* Area averaging for shrinking. EXIF rotation is applied. JPEG, PNG and WebP are read; phones also read HEIC.
* Phone and Python are compared by `EngineTest` and `DeviceTest`.

**Added to training for the shipped model:** viewing angle, lower resolution, sensor noise and screen imitation (`ml/data_preprocessing/transforms.py`). Hue is still not changed, because colour defines the symptoms.
