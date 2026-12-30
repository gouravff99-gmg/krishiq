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
| Rushizzz, GitHub, 2,900 phone photos | red rot 699, rust 305, mosaic 546, healthy 582; **no licence stated** | blind test only |
| Ali Khan, Kaggle, over 900 photos | red rot and healthy; **licence unknown** | blind test only |
| Roshita B, Kaggle, Apache 2.0 | **1,394 of 1,769 files match our training photos** (Daphal & Koli) | rejected |
| Kalhoro et al., Pakistan (10.17632/rzh99cj2rj), CC BY 4.0 | leaf scald, mosaic, grassy shoot; red rot folder is empty in the listing | needs a browser download; useful for mosaic and grassy shoot |
| Other Kaggle, GitHub and Zenodo sets | augmented copies or mixtures of sources in use, by their own descriptions | not used |
| GBIF and iNaturalist, *Colletotrichum falcatum* | 33 records, nearly all herbarium specimens; 10 observations | too few |

## The new approach
1. One yes/no per condition instead of one choice (`--head multi`), so "red rot" and "rust" can both be true.
2. Training leaves with several conditions, made from training photos (`ml/data_preprocessing/coinfection.py`): spots painted on the blade, and two photos joined.
   Spots are also painted on healthy, yellow and mosaic leaves, where red rot stays "no". Painted spots never count as rust.
3. Diseased maize and millet from new sources as "not sugarcane".

Each step is trained separately, so its effect can be measured on its own. Rules of the blind test: `ml/evaluation/blind_test.py`.
