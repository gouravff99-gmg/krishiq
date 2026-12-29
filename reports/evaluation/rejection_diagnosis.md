# Why genuine sugarcane photos were rejected (measured 29 December 2026)

Model at that time: `mobilenetv3-interim-epoch3`, kept in `models/archive/`. Rejection limit: Mahalanobis score 5918.

## 1. Same leaves, only the photo conditions changed
198 held-out Thite photos (18 per class) through the old model.

| Condition | Refused by OOD gate | Uncertain | Answered | Top class right, all photos | Top class right among the refused |
|---|---|---|---|---|---|
| raw file, as uploaded | 3.5 % | 39.9 % | 56.6 % | 90.4 % | 71.4 % |
| 512 px copy, as in training | 3.0 % | 37.9 % | 59.1 % | 89.9 % | 83.3 % |
| darker ×0.6 | 7.1 % | 37.4 % | 55.6 % | 91.9 % | 85.7 % |
| brighter ×1.3 | 5.6 % | 33.3 % | 61.1 % | 90.4 % | 81.8 % |
| warm light | 42.9 % | 32.3 % | 24.7 % | 83.3 % | 81.2 % |
| cool light | 40.9 % | 31.8 % | 27.3 % | 81.8 % | 76.5 % |
| centre crop 60 % | 46.0 % | 22.7 % | 31.3 % | 92.4 % | 92.3 % |
| centre crop 35 % ¹ | 86.4 % | 11.1 % | 2.5 % | 67.7 % | 70.8 % |
| rotated 90° | 47.0 % | 32.3 % | 20.7 % | 63.6 % | 63.4 % |
| rotated 30° | 37.4 % | 30.8 % | 31.8 % | 79.8 % | 75.7 % |
| 240 px wide | 4.0 % | 35.9 % | 60.1 % | 90.4 % | 75.0 % |

¹ These crops fall below 224 px, so the app's size check would have stopped them first.

## 2. Independent sugarcane photos, through the running API
25 photos per source and class: Shikalgar (healthy, dried, rust, yellow leaf), SugarcaneLD-BD (healthy, red rot), Kolase (healthy, red rot).

**200 of 200 were rejected as "outside supported scope".** Per photo: `before_live_api.csv`.

## 3. The user's photo
`images.jpg`, 452×678 px. Score 11126 against a limit of 5918: rejected at 1.9 times the limit. No quality problem was found.
The photo has a stock-agency watermark, so it is not stored in this repository and was never trained on.

## Findings
| Suspected cause | Verdict |
|---|---|
| OOD limit too aggressive | Yes, but moving it is no cure: the score itself measures the wrong thing (next row) |
| OOD detector learned dataset-source differences | **Main cause.** One farm and one phone defined "normal", so a warmer light or another farm counted as foreign |
| Training photos lacked diversity | **Main cause.** A single source (Thite) |
| Incomplete classes | Yes. Red rot was not trained at all, and only 184 rust photos were usable |
| Interim checkpoint | Yes. Epoch 3 of an unfinished run |
| Preprocessing differs from training | No. Raw files and training copies gave the same result (3.5 % and 3.0 % refused) |
| Class mapping wrong | No error found |
