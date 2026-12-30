# Out-of-scope check and calibration

Shipped model `convnext-20261229-185831`. Full tables: `reports/evaluation/final/model_comparison.md`.

## What was wrong
The old gate measured how far a photo's features lie from the training photos. All training photos came from one farm, so "far" meant "another farm, another light", not "another plant".

| Photos | Old model: refused |
|---|---|
| Same leaves, unchanged | 3 % |
| Same leaves, warmer or cooler light, cropped or rotated | 37–47 % |
| Sugarcane from three independent sources | **200 of 200** |

Raising its limit would not have helped, because the score does not separate sugarcane from other plants. Recomputed on the shipped model,
the same gate would still refuse 38 % of genuine external sugarcane.

## What replaced it
A separate output answers "is this sugarcane?". It refuses a photo only below 0.50, and the limit is set so that at most 2 % of a new farm's sugarcane is lost.

| Photos | n | Refused as not sugarcane | Uncertain | Confident disease answer |
|---|---|---|---|---|
| **Sugarcane, supported condition, external** | 1,343 | **0.4 %** | 27.1 % | 72.5 % |
| People | 250 | 100 % | 0 % | 0 % |
| Flowers | 600 | 100 % | 0 % | 0 % |
| Textures | 599 | 94.5 % | 5.2 % | 0.3 % |
| Pearl millet | 400 | 87.5 % | 6.5 % | 6.0 % |
| Maize (other source) | 400 | 61.0 % | 34.5 % | 4.5 % |
| Rice (other source) | 383 | 51.4 % | 38.4 % | **10.2 %** |

Close-ups of rice leaves are the weak spot: one in ten gets a confident sugarcane disease. A close-up often shows nothing that separates the two plants.

## Calibration
* **Confidence.** Temperature scaling, using the more cautious of two fits (validation photos; calibration photos from another farm). Temperature 1.18.
  Expected calibration error on the external test: 0.080 before, 0.070 after.
* **"Reliable" limit: 0.786**, the stricter of two rules:
  1. at most 2 % wrong on validation photos, including light, colour, crop and rotation changes (0.514);
  2. at most 10 % wrong on 945 calibration photos from the Shikalgar farm (0.786).
* A confident answer to a photo with an **uncovered** condition counts as wrong when the limit is set. An earlier version ignored this and was too generous: 74 % of
  external photos with uncovered conditions got a confident answer.

| At the limit | Confident answers | Of those, right |
|---|---|---|
| Internal test | 96.3 % | 99.1 % |
| External test | 72.5 % | **89.7 %** |

Only 90 % right on new farms is why the app says "in tests on photos from other farms, 89 % of answers at this level were right".

## Sugarcane with conditions the app does not cover (external)
| Condition | n | Uncertain | Confident answer |
|---|---|---|---|
| White leaf | 57 | 91 % | 9 % |
| "Mawa" (probably woolly aphid) | 35 | 94 % | 6 % |
| Mites | 268 | 74 % | **26 %** |
| "RedSpot" | 406 | 16 % | 84 %, mostly red rot |

RedSpot photos often look like red rot on the midrib. Whether these answers are right needs an expert, so RedSpot did not influence the limit.

## Order of decisions made
The rules changed during the work, always on validation and calibration photos: first a 10 % rule on supported conditions only, then uncovered conditions were added.
The calibration source changed twice, first SugarcaneLD-BD, then Kolase, now a third of Shikalgar. Kolase was dropped because many of its red rot leaves also show rust but carry one label.
