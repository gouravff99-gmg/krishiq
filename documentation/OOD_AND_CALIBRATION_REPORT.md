# Out-of-scope check and calibration

Final model `convnext-20261229-125041`. Full tables: `reports/evaluation/final/model_comparison.md`.

## What was wrong
The old gate measured how far a photo's features lie from the training photos. All training photos came from one farm, so "far" meant "another farm, another light", not "another plant".

| Photos | Old model: refused |
|---|---|
| Same leaves, unchanged | 3 % |
| Same leaves, warmer or cooler light, cropped or rotated | 37–47 % |
| Sugarcane from three independent sources | **200 of 200** |

Raising its limit would not have helped, because the score does not separate sugarcane from other plants. Recomputed on the **new** model,
the same gate would still refuse 40 % of genuine external sugarcane.

## What replaced it
A separate output answers "is this sugarcane?". It refuses a photo only below 0.50, and the limit is set so that at most 2 % of a new farm's sugarcane is lost.

| Photos | n | Refused as not sugarcane | Uncertain | Confident disease answer |
|---|---|---|---|---|
| **Sugarcane, supported condition, external** | 1,343 | **1.9 %** | 18.9 % | 79.2 % |
| People | 250 | 100 % | 0 % | 0 % |
| Flowers | 600 | 100 % | 0 % | 0 % |
| Textures | 599 | 98.7 % | 1.2 % | 0.2 % |
| Pearl millet | 400 | 91.0 % | 6.0 % | 3.0 % |
| Maize (other source) | 400 | 60.5 % | 38.8 % | 0.7 % |
| Rice (other source) | 383 | 55.9 % | 33.7 % | **10.4 %** |

Close-ups of rice leaves are the weak spot: one in ten gets a confident sugarcane disease. A close-up often shows nothing that separates the two plants.

## Calibration
* **Confidence.** Temperature scaling, using the more cautious of two fits (validation photos; calibration photos from another farm). Temperature 1.17.
  Expected calibration error on the external test: 0.078 before, 0.058 after.
* **"Reliable" limit: 0.743**, the stricter of two rules:
  1. at most 2 % wrong on validation photos, including light, colour, crop and rotation changes (0.332);
  2. at most 10 % wrong on 945 calibration photos from the Shikalgar farm (0.743).
* A confident answer to a photo with an **uncovered** condition counts as wrong when the limit is set. An earlier version ignored this and was too generous: 74 % of
  external photos with uncovered conditions got a confident answer.

| At the limit | Confident answers | Of those, right |
|---|---|---|
| Internal test | 97.8 % | 99.1 % |
| External test | 79.2 % | **89.5 %** |

Only 90 % right on new farms is why the app says "in tests on photos from other farms, 89 % of answers at this level were right".

## Sugarcane with conditions the app does not cover (external)
| Condition | n | Uncertain | Confident answer |
|---|---|---|---|
| White leaf | 57 | 96 % | 0 % |
| "Mawa" (probably woolly aphid) | 35 | 97 % | 3 % |
| Mites | 268 | 72 % | **28 %** |
| "RedSpot" | 406 | 13 % | 87 %, nearly always red rot |

RedSpot photos often look like red rot on the midrib. Whether these answers are right needs an expert, so RedSpot did not influence the limit.

## Order of decisions made
The rules changed during the work, always on validation and calibration photos: first a 10 % rule on supported conditions only, then uncovered conditions were added.
The calibration source changed twice, first SugarcaneLD-BD, then Kolase, now a third of Shikalgar. Kolase was dropped because many of its red rot leaves also show rust but carry one label.
