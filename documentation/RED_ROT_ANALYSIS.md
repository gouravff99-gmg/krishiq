# Red rot: why it is missed, and what was tried

30 December 2026. Shipped model `convnext-20261229-185831`. Numbers for the new model are added when it has been measured.

## Where the 57 % comes from
* All 132 red rot photos of the outside test come from **one source** (Kolase, Maharashtra). They fall into 104 groups of near-identical photos; the two largest hold 20 and 10.
* On held-out photos of the three training sources the same model finds 156 of 158.
* Of the 57 misses, **53 were answered "rust"**, half of them with a confidence of 97 % or more.

## What the missed photos show
Seen on 24 of the 53, not measured: a red or dark midrib (red rot) **and** many small rust-like spots on the blade. Kolase has no rust label, so its folder name cannot say whether rust is also there.
In the training photos looked at, red rot leaves are mostly clean. The model had to name exactly one condition and learned "spots = rust".

The same pattern explains much of the yellow leaf errors (71 % found): those leaves often also have rust-like spots, dry edges or red midrib streaks.
"Healthy called mosaic" at Kolase is 11 photos of two or three leaves.

**Consequence:** one label per leaf limits what any single-choice model can score on these tests.

## Other crops taken for sugarcane
| Test photos | Confident false alarms | What they are |
|---|---|---|
| Maize, 400 | 18, all "mosaic" | only the two leaf-spot diseases (Bipolaris, Curvularia); the other four classes: none |
| Pearl millet, 400 | 24, all "rust" | 17 millet rust, 7 blast |
| Rice, 383 | 39 | half of them bacterial blight or healthy fields |

Cause: the training photos of maize show insect damage only, those of sorghum only seed heads, and there was no millet.
A stricter sugarcane limit (0.9 instead of 0.5) would cut millet from 24 to 5 and lose 1.1 % of real sugarcane, but would not remove one maize error.

## New sources checked
| Source | Finding | Use |
|---|---|---|
| Rushizzz, GitHub, 2,899 photos | **1,712 repeat our own data**, about 150 are web search thumbnails; 370 new camera photos remain; **no licence stated** | blind test only |
| Ali Khan, Kaggle, 979 photos | red rot 491, healthy 488; none repeats our data; **licence unknown** | blind test only |
| Roshita B, Kaggle, Apache 2.0 | **1,394 of 1,769 files match our training photos** (Daphal & Koli) | rejected |
| Kalhoro et al., Pakistan (10.17632/rzh99cj2rj), CC BY 4.0 | leaf scald, mosaic, grassy shoot; red rot folder is empty in the listing | needs a browser download; useful for mosaic and grassy shoot |
| Other Kaggle, GitHub and Zenodo sets | augmented copies or mixtures of sources in use, by their own descriptions | not used |
| GBIF and iNaturalist, *Colletotrichum falcatum* | 33 records, nearly all herbarium specimens; 10 observations | too few |

## Blind test of the shipped model
Photos no model of this project was trained, tuned or chosen on. The rules were committed before the first score (`f92eac5`). Exact phone files, `models/edge/v1.2.0`. In brackets: 95 % interval.

| | Ali Khan | Rushizzz, camera photos only |
|---|---|---|
| Photos / scenes | 979 / 957 | 370 / 78 |
| **Accuracy** | **91.8 %** (90.0–93.5) | **54.1 %** (44.8–63.6) |
| Red rot found | 94.3 % (92.1–96.3) of 491 | 60.3 % (51.3–70.9) of 121 |
| Healthy | 89.3 % of 488 | 68.3 % of 60, only 8 scenes |
| Rust found | – | 73.3 % of 105, only 13 scenes |
| Mosaic found | – | **10.7 %** of 84 |
| Confident answers / of those right | 86 % / 96 % | 33 % / 76 % |
| Not sugarcane, refused | – | 495 of 496 |

* **Red rot is recognised well on another farm when the leaf shows red rot alone.** Ali Khan's leaves are mostly clean, and the set has only two conditions, so it is the easier test.
* The low score is repeated where conditions look mixed: 32 of the 48 missed red rot photos at Rushizzz were called rust, as at Kolase.
* **New weakness: mosaic.** Half of the mosaic photos were called healthy. The outside test had no mosaic, so this was not known.
* Nobody has checked the labels of either set. The photos of one set probably come from few fields, so the true uncertainty is larger than the brackets.
* From now on these sets are no longer unseen. They stay out of training and tuning, but a final claim needs new photos.

### Two more blind sets, 31 December 2026, same model
| | Soundar, 300 camera photos | SPBDD, China, the authors' test plants only |
|---|---|---|
| Accuracy | 66.5 % (59.8–73.4) of 200 | – |
| Red rot found | 71 of 100 | – |
| Pokkah boeng found | – | **4 of 145** (71 plants), 57 % called healthy |
| Healthy | 62 of 100, 23 called mosaic | 139 of 171 |
| Bacterial blight, not covered | 76 % uncertain, 24 % confident wrong answer | – |

Pokkah boeng is not usable outside its training farm. The training photos explain it: of 16 looked at (each from another duplicate group), 8 show cut stalks on the same tiled floor and 7 the same few plants in one field. The model has hardly seen the disease, only that place.
The perfect score of this class in the internal test (41 of 41) therefore means nothing. Nearly all SPBDD cases are graded mild, which makes them harder as well.
A sample of the Bandal photos, taken before any training on them: 79.9 % of 462 right; red rot 86 %, rust 98 %, healthy 89 %, mosaic 13 of 72.

## The new approach
1. One yes/no per condition instead of one choice (`--head multi`), so "red rot" and "rust" can both be true.
2. Training leaves with several conditions, made from training photos (`ml/data_preprocessing/coinfection.py`): spots painted on the blade, and two photos joined.
   Spots are also painted on healthy, yellow and mosaic leaves, where red rot stays "no". Painted spots never count as rust.
3. Diseased maize and millet from new sources as "not sugarcane".

Each step is trained separately, so its effect can be measured on its own. Rules of the blind test: `ml/evaluation/blind_test.py`.
