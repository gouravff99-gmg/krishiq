# Disease by disease: what is known outside the training farms

31 December 2026, model `v1.2.0`. "Found" = the leading answer was right. Every row is from photos the model was not trained on.

| Condition | Training farms | Outside test | Found | State |
|---|---|---|---|---|
| Red rot | 3, now 5 | Ali Khan 491, Rushizzz 121, Soundar 100 | 94 %, 60 %, 71 % | good when red rot stands alone |
| Healthy | 5, now 7 | Ali Khan, Rushizzz, Soundar, SPBDD test: 819 | 83 % | |
| Rust | 3 to 4, now 5 | Shikalgar 340, Rushizzz 105 | 91 %, 73 % | also says rust where red rot is meant |
| Yellow leaf | 2, now 3 | Shikalgar 362 | 71 % | that farm now trains, so **a new outside test is needed** |
| Dried leaf | 2 | Shikalgar 160; Quevedo 170 pictures | 100 % (same farm partly trained); 41 % | whole stands of dry cane are not recognised |
| Mosaic | 2, now 3 | Rushizzz 84, Bandal 72 | 11 %, 18 % | weak |
| Smut | **1** | Quevedo 170 pictures, 65 scenes; 4 specialist photos | 42 % (51 % per scene); 3 of 4 | half are refused as "not sugarcane" |
| Pokkah boeng | **1** | SPBDD test 145; Assam 150 pictures of about 5 scenes | 3 %; 5 % | not usable |
| Brown spot, sett rot, grassy shoot, banded chlorosis | **1** | none found | unknown | unknown |

Searched on 31 December 2026 for the last row: Kaggle, Hugging Face, GitHub, Zenodo, Figshare, Mendeley, Flickr, Wikimedia, Openverse, iNaturalist, GBIF, Bugwood, Europe PMC and Open-i.
What exists is a copy of the one farm we train on (Thite et al.), or single figures in papers.

## Rule from now on
A condition trained on one farm only is **never reported as reliable** (`PROVEN_ELSEWHERE` in `ml/evaluation/evaluate.py`). It appears as "not sure", with the leading possibilities.
It is released from that rule when a test on other farms shows that about 90 % of its confident answers are right.
Every other condition gets its own confidence limit when there are enough calibration photos.

## What each condition needs
About 200 leaves or plants, from at least three farms, labelled by a plant pathologist: half to train, half to test.
Order of need: pokkah boeng, mosaic, smut, grassy shoot, sett rot, brown spot, banded chlorosis, yellow leaf.

## Second search for photos, 31 December 2026
Hugging Face, Kaggle, Zenodo and DataCite again. The file lists of 23 Kaggle sets were compared with our own files by size and checksum, without downloading them:
* **Copies of what we have:** brown spot, banded chlorosis, sett rot, pokkah boeng, grassy shoot, smut, mosaic and dried leaf photos in the mixed sets are the same files as Thite et al. and Daphal & Koli, or rotated and recoloured versions of them.
* **New, usable:** Kalhoro 2026, Pakistan, CC BY 4.0: 375 mosaic, 206 grassy shoot, 439 leaf scald. Mendeley asks for a download by hand: https://data.mendeley.com/datasets/rzh99cj2rj/1
* **New, for testing only:** DTM1Kv1, Jember, Indonesia, 1,004 camera photos. **Kept unseen for the final test of the next model.** First outside test of yellow leaf since Shikalgar became training data.
* **New, not usable for training:** the grassy shoot and pokkah boeng folders of `mmonur/sugarcane-leaf-disease-data` hold about 611 files each that are not ours; licence unknown, origin not stated.

## 20,000 views per disease
From the second new model on, every disease is shown 20,000 times over the whole training, at the owner's request. These are varied views of the photos we have, not new photos.
A smut photo is then seen about 131 times, a red rot photo 7 times. More views balance the diseases; they cannot teach what another farm looks like.
