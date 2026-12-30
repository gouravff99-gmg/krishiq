# Model performance

Shipped model `convnext-20261229-185831` (phone bundle `v1.2.0`), dataset `2026-12-29-a3168024ce89`. Source: `experiments/convnext/runs/20261229-185831/eval.json`,
generated report `reports/evaluation/final/`. The web page *Performance* and the phone screen *Model performance* read the same numbers.

| | Internal test | External test |
|---|---|---|
| Photos | 1,202 | 1,343 |
| Accuracy | **98.1 %** | **82.5 %** |
| Macro precision | 97.5 % | 80.9 % |
| Macro recall | 98.4 % | 81.3 % |
| Macro F1 | 97.9 % | 80.2 % |
| Got a confident answer | 96.3 % | 72.5 % |
| Confident answers that were right | 99.1 % | 89.7 % |

**Read the external column.** The internal photos come from the same farms as the training photos.

## How independent is the external test?
* None of its photos was trained on.
* Shikalgar (1,162 photos): other photos of this farm set the thresholds, and 157 of its dried leaves were trained on. Without dried leaves, external accuracy is **80.1 %** (Shikalgar alone, with them: 85.8 %).
* Kolase (181 photos): fully independent, accuracy **61.3 %**. In 18 confident mistakes of the previous model that were looked at, the red rot leaves also showed rust spots; each photo has only one label.
* Results of earlier models on these sources were seen during development and led to data changes. It is not a blind test.

## Recall per class
| Class | Internal | External |
|---|---|---|
| Dried leaf | 100 % | 100 % (same farm as some training photos) |
| Rust | 93.1 % | 91.2 % |
| Healthy | 98.0 % | 88.0 % |
| Yellow leaf | 95.9 % | 70.7 % |
| Red rot | 98.7 % | **56.8 %** |
| Mosaic | 99.2 % | not tested |
| Brown spot | 99.4 % | not tested |
| Smut | 96.4 % (28 photos) | not tested |
| Banded chlorosis, grassy shoot, pokkah boeng, sett rot | 100 % | not tested |

## External confusion matrix
Rows: true condition. Columns: answer.

| | Dried | Healthy | Red rot | Rust | Yellow leaf | Mosaic | Other |
|---|---|---|---|---|---|---|---|
| Dried leaf (160) | **160** | | | | | | |
| Healthy (349) | 1 | **307** | 7 | 2 | 3 | 26 | 3 |
| Red rot (132) | 4 | | **75** | 53 | | | |
| Rust (340) | 7 | | 20 | **310** | 2 | | 1 |
| Yellow leaf (362) | 35 | 3 | 51 | 17 | **256** | | |

## Limits
1. Seven classes come from one farm and have no external test, except dried leaf. Expect them to do worse elsewhere.
2. A leaf with two diseases gets one main answer. Look at the other possibilities too.
3. Yellow leaf is sometimes called red rot (14 %), and red rot is often called rust.
4. Mite damage gets a confident wrong answer in 26 % of cases, close-ups of rice leaves in 10 %.
5. No photos from Karnataka, no expert review of the labels by this project, no test on a physical phone.
