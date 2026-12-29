# Model benchmark

All three were trained from ImageNet weights on the same photos, splits (`2026-12-29-13e250e83e12`), augmentation, batch size (32), 12 epochs and seed. Only the learning
rate differs. Thresholds follow the same rule for all. Generated tables and plots: `reports/evaluation/benchmark/`.

| | MobileNetV3-Large | EfficientNet-B0 | **ConvNeXt-Tiny** |
|---|---|---|---|
| Internal test accuracy (1,202) | 96.7 % | 97.8 % | **98.1 %** |
| Internal macro precision / recall / F1 | 96.5 / 97.5 / 96.9 | 97.2 / 98.2 / 97.6 | **97.6 / 98.6 / 98.1** |
| External accuracy (1,500) | 60.1 % | 59.5 % | **64.6 %** |
| External macro precision / recall / F1 | 72.5 / 58.7 / 55.3 | 75.7 / 58.9 / 57.2 | **79.2 / 62.9 / 59.6** |
| External calibration error | 0.158 | 0.245 | **0.065** |
| Confident answers on external photos | 9.9 % | 0 % | **21.1 %** |
| **Selection score** | 0.787 | 0.785 | **0.818** |
| Parameters | 4.2 M | 4.0 M | 27.8 M |
| File, 32-bit / weights stored in 16 bits | 16.9 / 8.5 MB | 16.1 / 8.1 MB | 111.5 / **55.9 MB** |
| Desktop latency, ONNX Runtime, 32-bit | 5 ms | 8 ms | 31 ms |
| Extra memory on desktop, 32-bit | 63 MB | 49 MB | 230 MB |

## Recall per class
| Class | Mobile, internal | Efficient, internal | ConvNeXt, internal | Mobile, external | Efficient, external | ConvNeXt, external |
|---|---|---|---|---|---|---|
| Healthy | 97.0 | 97.0 | 98.0 | 75.4 | 79.1 | 85.1 |
| Rust | 89.2 | 93.1 | 93.1 | 82.4 | 81.5 | 91.5 |
| Yellow leaf | 95.3 | 97.6 | 97.1 | 76.2 | 69.3 | 77.6 |
| Red rot | 96.8 | 98.7 | 98.7 | 57.6 | 62.9 | 59.8 |
| Dried leaf | 100 | 100 | 100 | 2.2 | 1.9 | 0.3 |
| Mosaic | 95.3 | 96.1 | 96.9 | – | – | – |
| Brown spot | 98.2 | 98.8 | 99.4 | – | – | – |
| Banded chlorosis | 97.6 | 100 | 100 | – | – | – |
| Smut | 100 | 96.4 | 100 | – | – | – |
| Grassy shoot, pokkah boeng, sett rot | 100 | 100 | 100 | – | – | – |

## Choice
Rule: highest mean of macro-F1 on field-varied validation photos and on calibration photos. A model above 30 MB must lead by more than 0.02. ConvNeXt-Tiny leads by 0.031.
The rule was set after an early MobileNetV3 had shown the drop on new farms, and before EfficientNet-B0 and ConvNeXt were evaluated.

It costs about 47 MB more download and six times the computing time of MobileNetV3, and it is the only one of the three that stays usable on a farm it has not seen.

## Final training
All three failed on dried leaves in the field. The winner was therefore trained again with 157 field photos of dried leaves added, which raised its external accuracy from
64.6 % to 82.4 %. See [MODEL_PERFORMANCE_REPORT.md](MODEL_PERFORMANCE_REPORT.md).

## Android
| Measured on the Android 17 emulator (x86_64) | |
|---|---|
| Same status and class as Python, probability within 0.05 | 60 of 60 photos |
| Model loading | 1.0 s |
| Resize + model, median / 95th percentile | 440 / 716 ms |
| Including the photo quality check, median | 482 ms |
| App memory with the model loaded | 222 MB |

**No physical phone was available**, so speed on a real phone is not known.

## Phone file formats
| Variant | Size | Same final answer as PyTorch | Result |
|---|---|---|---|
| 32-bit | 111.5 MB | 100 % | accepted |
| **Weights stored in 16 bits, computed in 32** | **55.9 MB** | **100 %** | **shipped** |
| 8-bit | 106.0 MB | 99.2 % | rejected: one class lost more than 0.01 F1 |

Computing in 16 bits was also tried: ten times slower on a CPU (316 ms), so it was dropped.
