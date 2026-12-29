# Dataset diversity report

Final dataset version `2026-12-29-a3168024ce89` (benchmark: `2026-12-29-13e250e83e12`). Counts come from `dataset/processed/splits.csv`; full tables: `reports/dataset/dataset_summary.md`.

## Before and after
| | First model | Now |
|---|---|---|
| Sugarcane sources used for training | 1 (Thite) | 4 (Thite, Daphal & Koli, Mangrule & Afreen, SugarcaneLD-BD), plus dried leaves from Shikalgar |
| Disease classes | 11, without red rot | 12, with red rot |
| Labelled training photos | 3,918 | 6,837 |
| Photos that are not sugarcane, for the sugarcane check | 0 | 2,491 |
| Sugarcane with an unsupported condition, trained as "no class stands out" | 0 | 425 |
| Photos from another farm that set the thresholds | none | a third of Shikalgar, 945 photos |
| Independent external test | none | rest of Shikalgar and Kolase: 1,343 labelled photos + 766 with other conditions |

## Sugarcane sources
| Source | Licence | Role | Photos after de-duplication | Used for |
|---|---|---|---|---|
| Thite et al. 2024 | CC BY 4.0 | training | 5,518 | 11 classes |
| Daphal & Koli 2022 | CC BY 4.0 | training | 2,531 | healthy, mosaic, red rot, rust, yellow leaf |
| Mangrule & Afreen 2023 | CC0 | training | 1,012 | healthy, red rot, rust; two pests as "unfamiliar" |
| SugarcaneLD-BD (Bangladesh) | CC BY-SA 4.0 | training | 638 | healthy, red rot; eye spot, ring spot and red leaf spot as "unfamiliar" |
| Shikalgar et al. 2024 | CC BY 4.0 | 945 set thresholds, 1,871 **external test**, 157 dried leaves for training | 2,973 | healthy, dried leaf, rust, yellow leaf; red spot, mites and "mawa" as "unfamiliar" |
| Kolase & Jadhav 2025 | CC BY 4.0 | **external test**, never trained on | 238 | healthy, red rot; white leaf as "unfamiliar" |

The Mendeley sources come from the AgML mirrors on Hugging Face. The mirrors publish a SHA-256 for every file and each was checked.
SugarcaneLD-BD's host publishes no checksum; ours is pinned in `ml/configs/datasets.yaml`.

## Photos that are not sugarcane
* Training: rice, maize, sorghum heads (AgML, CC BY 4.0) and 1,270 everyday photos (Open Images, CC BY 2.0).
* Test only, from **other** sources: maize (China), rice (Bangladesh), pearl millet, flowers, textures, and 250 photos of people.
  12 rice pairs were near-duplicates across the two rice sources; those photos were removed from the test set.

## A mistake found and corrected
The first version of the new sugarcane check still refused the user's red-spotted photo. The cause was 86 close-ups of spotted **sorghum leaves** used
as "not sugarcane": to the eye they match spotted sugarcane, so the check learned to refuse exactly the photos that matter.
* Those 86 photos are now left out. Sorghum heads, which are clearly different, stay in.
* SugarcaneLD-BD moved into training, because its spotted leaves were checked by plant pathologists.
* The choice was made on SugarcaneLD-BD photos: refusals of real sugarcane fell from 36 % to 25 % without the sorghum leaves, and to 0.6 % with half of that
  source in training (quick test on pretrained features; the last figure comes from the same source and is therefore optimistic).
* All three models were retrained afterwards.

## Dried leaves
All three benchmark models failed on dried leaves in the field (at most 2 % found) and called them rust, red rot or sett rot, often with high confidence. Thite's dried leaves were mostly
photographed on a floor. Shikalgar is the only source with field photos, so a third of its dried leaves (157) went into the final training, a third sets thresholds and a third (160) is tested.

**Independence of the external test.** None of its photos was trained on or set a threshold. Other photos of the Shikalgar farm did both. Results of earlier models on these
sources were seen during development, so it is not a blind test.

## Label decisions
* **Rust.** Only Thite names the species (brown rust). The class is now *Rust (species not determined)*. Every rust photo fits it, and it claims nothing the labels do not support.
* **Mangrule "rust jpeg" (237 photos): excluded.** Most sampled photos show purple-edged young shoots or shaded leaves without pustules.
* **Shikalgar "RedSpot" (600 photos): not relabelled.** Many look like red rot on the midrib, but the source does not say so. An expert should review them.
* **"Mawa"** shows white insect colonies, probably woolly aphid. Not a supported class.
* No label was invented, and no class was added without photos behind it.

## Leakage control
* 21,460 readable files. Near-duplicates (perceptual hash) form groups, and a group never crosses train, validation and test.
* Exact copies are kept once. 181 photos whose near-duplicates carry a different label were dropped.
* No external or calibration photo is a near-duplicate of a training photo (perceptual hash). The split script stops if one is.

## Augmentation
Crop to 35–100 % of the area, flips, quarter turns, tilt up to 35°, brightness and contrast ±25 %, gamma, white-balance shift, mild blur, JPEG artefacts.
Hue is not rotated, because yellow, brown and red define the symptoms.

## Gaps that remain
| Gap | Effect |
|---|---|
| External red rot comes only from Kolase (132 photos), where many leaves also show rust but carry one label | Red rot results outside the training farms are uncertain |
| Seven classes still come from one source (Thite): banded chlorosis, brown spot, dried leaf, grassy shoot, pokkah boeng, sett rot, smut | Their accuracy on other farms is **unknown**, except for dried leaf |
| Field photos of dried leaves come from one farm | The 100 % external result for dried leaf may not hold elsewhere |
| No openly licensed smut set of clear origin was found. A Kaggle set of 8,056 photos is non-commercial and collected from videos and websites | Not used |
| No photos from Karnataka | Not validated there |
