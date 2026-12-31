# Dataset audit before experiments A, B and C

31 December 2026. Code: `ml/data_validation/leakage.py`, `ml/data_preprocessing/build_experiments.py`. All counts: `dataset/metadata/experiments_v7.json`.

## Result
**The 30,541-photo set (v4) failed. No model was trained on it. The corrected set (v7) passes every leakage check.**

| | Photos |
|---|---:|
| Collection v4 | 30,541 |
| Cannot be opened | 0 |
| Byte-identical copies | 0 (1,946 had been removed earlier) |
| Copies that are another photo turned or mirrored | 5,515, of them 5,096 in Bandal |
| Labels in serious doubt, set aside for an expert | 135 |
| **Usable** | **24,891** |
| Usable with the Karnataka photos added | 27,242, showing 19,406 different scenes |

Usable includes the photos kept for validation and tests.

## What was wrong
1. **The Bandal set contains every photo twice.** The second half of each class is the first half turned by 180 degrees. Compared pixel by pixel, 5,081 pairs match. 2,264 of these pairs were split across training, validation and test. The earlier check only compared photos the right way up.
2. **Locked photos had moved into training.** 1,151 photos of the shipped model's other-farm test and 541 of its calibration photos were in the 19,910. In the other direction, 1,345 of its training photos were in the v4 test.
3. **The 19,910 training photos contained none from Karnataka.**
4. **The Karnataka split leaked.** It separated cameras, but two people had photographed the same field at the same time, and one camera's clock is 12 hours off. It now separates whole farm visits. No model had been scored on it.
5. **The internal test cannot show how the model does on a new farm.** The 5,513 photos of Thite et al. with a camera time were taken on five days. Every one of the shipped model's test photos from this source was taken within 10 seconds of a training photo. Its 98 % therefore only describes the same field on the same day.

The shipped model was not trained on Bandal and is not affected by points 1 and 2.

## Training, validation and test
A is the shipped model's own training set (one of its 9,753 photos was removed from the collection later). All three share every photo to the right of column C.

| | A | B | C | Scenes in C | Sources in C | Validation | Internal test | Calibration | Other-farm test |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Healthy | 1,102 | 1,961 | 2,487 | 1,361 | 6 | 250 | 150 | 145 | 349 |
| Red rot | 790 | 1,900 | 1,900 | 1,811 | 4 | 336 | 135 | 0 | 132 |
| Rust | 533 | 838 | 838 | 542 | 4 | 124 | 87 | 162 | 340 |
| Yellow leaf | 991 | 972 | 972 | 529 | 2 | 96 | 119 | 104 | 362 |
| Mosaic | 613 | 641 | 641 | 393 | 3 | 78 | 92 | 0 | 0 |
| Dried leaf | 353 | 353 | 353 | 164 | 2 | 5 | 6 | 132 | 0 |
| Brown spot | 1,085 | 1,073 | 1,073 | 309 | **1** | 39 | 65 | 0 | 0 |
| Sett rot | 485 | 485 | 485 | 172 | **1** | 42 | 22 | 0 | 0 |
| Banded chlorosis | 288 | 280 | 280 | 85 | **1** | 18 | 21 | 0 | 0 |
| Grassy shoot | 228 | 228 | 228 | 101 | **1** | 22 | 27 | 0 | 0 |
| Pokkah boeng | 212 | 210 | 210 | 76 | **1** | 17 | 9 | 0 | 0 |
| Smut | 156 | 156 | 156 | 47 | **1** | 10 | 3 | 0 | 0 |
| Karnataka, disease not named | 0 | 0 | 873 | 834 | 2 | 0 | 0 | 0 | 0 |
| Other sugarcane problems | 425 | 2,420 | 2,420 | 1,639 | 3 | 412 | 66 | 80 | 339 |
| Not sugarcane | 2,491 | 3,833 | 3,833 | 3,584 | 7 | 673 | 423 | 0 | 0 |
| **All** | **9,752** | **15,350** | **16,749** | 11,638 | 15 | **2,122** | **1,225** | **623** | **1,522** |

Further locked tests, never trained on: Ali Khan 979, Rushizzz 866, Soundar 300, SPBDD 316 (the authors' test plants), Karnataka 952, probes of other plants and objects 2,607, and Jember in Indonesia 1,004, which stays unscored until a model has been chosen. None of them shows a scene from a training photo.

* Of the 30,541, all that may honestly train is 15,350. The rest are copies, doubtful, or kept for validation and tests.
* The external dried leaves (160) were dropped: they come from the same field and hour as training photos.
* The calibration photos come from one of the two farms of the other-farm test (Shikalgar). Only Kolase, 238 photos, is new in every respect there.

## Karnataka
| Source | Photos | Label | Use |
|---|---:|---|---|
| Pandavapura, visit of 5 March 2026 | 992 | 526 healthy, 466 diseased | trains C |
| Pandavapura, visits of 21 February and 1 March 2026 | 952 | 418 healthy, 534 diseased | locked test |
| V.C. Farm, Mandya, a sample | 407 | none | trains C: "this is sugarcane" |

**No Karnataka photo has a disease name.** The growers only said healthy or diseased. So the Karnataka test shows whether a sick leaf is seen as sick. It cannot show whether red rot is recognised in Karnataka.
Both test visits are to the farm that also trains C, on other days. A test on a farm no model has seen needs new photos.
"Diseased" leaves teach the model only "not healthy". No disease name was invented for them.

## Labels
A classifier that never saw a photo's own label disagreed strongly on 135 photos (`reports/dataset/suspect_labels.csv`, local). They are left out of B and C, not relabelled. No plant pathologist has checked any label for this project.
* **Red rot and rust** is the main conflict. Many leaves show a red midrib *and* rust spots, but carry only one name. This explains most of the red rot missed on other farms.
* **Yellow leaf, banded chlorosis and brown spot** are often confused at Thite et al.
* **Mosaic and healthy** look alike in photos from a distance.
* Photos do not state the plant part. It follows only from the class (smut: shoot tip; grassy shoot: whole clump).

## What to collect
Six conditions come from a single source. More training cannot fix that. In this order, from at least three farms each, at least one of them in Karnataka, named by a plant pathologist:
1. **Red rot in Karnataka**, on its own and together with rust, with *every* condition on the leaf noted: 200 leaves.
2. **Smut** (47 scenes) and **pokkah boeng** (76): 200 plants each.
3. **Banded chlorosis** (85), **grassy shoot** (101), **sett rot** (172), **brown spot** (309).
4. **Mosaic**: 11 % found on another farm.

No more healthy leaves are needed. Quickest first step: ask a pathologist to name the disease on the 1,000 diseased Pandavapura leaves. Second: ask the authors of the 2,940 leaves collected with pathologists around UAS Mandya (github.com/ShakirKhurshid/pytorch-sugarcane) for the photos and permission. How to take photos: [PHOTO_CHECKLIST.md](PHOTO_CHECKLIST.md).

## Experiments
Same network, recipe and seed 42 as the shipped model; only the data differ. Started by `scripts/training/run_experiments.py`.
* **A**: the shipped model itself.
* **B**: the larger audited set.
* **C**: B plus Karnataka, with every disease drawn equally often. An epoch is about as long as in B.

Each is trained once, so small differences may be chance. The rule for replacing the shipped model is in `ml/evaluation/replace.py`. It was completed before B and C were trained.
