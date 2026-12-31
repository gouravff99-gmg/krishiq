# Karnataka first

Other states follow when the first Karnataka test is done. Register of every source: `dataset/metadata/karnataka_register.csv`.

## Where we stand, 31 December 2026
| District | Photos here | Disease named | Next step |
|---|---:|---:|---|
| Mandya | 1,944 leaves from Pandavapura, 407 from V.C. Farm | 0 | expert names the 1,000 diseased leaves |
| Belagavi | 0 | 0 | [questions to Sankeshwar](outreach/SANKESHWAR_QUESTIONS.md) |
| Bagalkot | 0 | 0 | first field visit |
| Vijayapura | 0 | 0 | first field visit |
| Mysuru | 0 | 0 | with Mandya |
| Davangere | 0 | 0 | after the first four |

* 944 of the Pandavapura leaves are healthy, 1,000 diseased according to growers. All come from three visits. **They stand for one place, not for Karnataka.**
* Not used yet: about 2,000 stalk photos in the Pandavapura set, and 2,981 more leaves of V.C. Farm on Zenodo. The stalks could be the first cane photos for red rot and wilt.
* 2,940 leaves labelled with pathologists exist according to their authors: [request to UAS Mandya](outreach/UAS_MANDYA_REQUEST.md).
* We do not know which diseases matter most in each district. Nobody should guess it from old or partial surveys.

**First result of the shipped model, 31 December 2026:** on the 952 locked leaves from Pandavapura, 94 % of the healthy ones were judged healthy and 97 % of the diseased ones diseased ([details](REAL_WORLD_ACCURACY_REPORT.md#karnataka)). The name of the disease could not be checked.

## Steps
1. **Name what we have.** 1,000 diseased Pandavapura leaves: [V2_EXPERT_VALIDATION.md](V2_EXPERT_VALIDATION.md). 534 of them are the locked Karnataka test, which then measures named diseases for the first time.
2. **Ask.** UAS Mandya and Sankeshwar.
3. **First field round, three districts:** Belagavi, Bagalkot, Mandya. At least three farms in each, 30 healthy plants per farm, and every diseased plant the expert can name.
4. **Decide per farm, before any model sees the photos,** whether a farm trains or tests. At least one farm in each district only tests.
5. **Second round:** Vijayapura, Mysuru, Davangere. Then other states.

**Good enough to speak of a Karnataka result:** at least five test farms in three districts, and at least 100 plants per condition that is reported. With 100 plants, a measured 90 % means about 83 to 94 %. Fewer plants: report the condition as "not tested in Karnataka".

## Photos per plant part
| Condition | Take a photo of | Remark |
|---|---|---|
| **Red rot** | 1. the leaf midrib, 2. the cane **cut open lengthwise**, over at least three joints, 3. the whole cane | see below |
| Wilt | cane cut open lengthwise | looks partly like red rot |
| Smut | shoot tip with the black whip | |
| Grassy shoot | whole clump from two metres | |
| Pokkah boeng | top leaves | |
| Sett rot | planted sett cut open | |
| Leaf conditions | one leaf, sick part in the middle | upper and lower side for rust |

### Red rot
All 2,523 usable red rot photos show leaves: 144 examples, chosen to stand for all of them, were looked at, and none shows a cane. So the app can only give a warning sign, and says so since 31 December 2026.
1. An expert or trained helper picks a cane with drying upper leaves or red midrib spots.
2. Photograph the leaf first, with the plant number in the file list.
3. Cut the cane lengthwise with a clean knife. Clean the knife with spirit after every cane, so that the disease is not carried on.
4. Photograph the cut face in daylight within minutes, dry, filling the picture.
5. The expert writes: red tissue with white patches across it, yes or no; smell; confirmed, suspected or not red rot.
6. Also cut 20 healthy canes per farm, and canes with wilt or borer damage. Otherwise the model only learns "cut cane = red rot".
7. Remove diseased pieces as the expert advises.

Goal of the first round: 100 cut canes with confirmed red rot from three farms, 100 without.

## Which conditions first
Order by: known from one source only, then number of scenes. Table for all conditions: [DATASET_PROGRESS.md](DATASET_PROGRESS.md). The start page of the website shows the same list.
**Smut · pokkah boeng · banded chlorosis · grassy shoot · sett rot · brown spot**, then **red rot in cut cane** and **mosaic** (11 % found on another farm). The answers from Sankeshwar may change this order. 10,000 photos per condition is a goal for collecting, not a promise of quality.
