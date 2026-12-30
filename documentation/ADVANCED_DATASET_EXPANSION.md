# Dataset expansion (29 December 2026)

**Result: no labelled photos were added to training.** The search found new sources, but none that is new, labelled and usable. The best way forward is to have Karnataka photos labelled.

Searched: Hugging Face, Zenodo, DataCite (Mendeley, Dataverse, Figshare), Kaggle and the web. Roboflow Universe refuses automated reading, so its sugarcane projects are **not checked**. ICAR and TNAU image collections were not searched separately.
Thite, Daphal & Koli and Shikalgar were already in use ([DATASET_REPORT.md](DATASET_REPORT.md)).

| Source | Licence | Finding | Decision |
|---|---|---|---|
| Sugarcane Plant Disease Dataset of Assam (10.17632/x98kpjvxxg) | CC BY 4.0 | copies, see below | **rejected** |
| V.C. Farm, Mandya, Karnataka (10.5281/zenodo.18930856), 3,388 photos | CC BY 4.0 | real field photos, **no labels** | best candidate for a blind test, after expert labelling |
| Leaf and Stalk Dataset, Pandavapura, Mandya (10.17632/v2srybjfsd), 4 × about 1,000 photos | CC BY 4.0 | only healthy / diseased; needs a manual browser download | not inspected yet |
| PyriCane, Pakistan (10.5281/zenodo.22999610), 3,079 healthy leaves among pest photos | CC BY 4.0 | labelled by experts, per its authors | 160 healthy leaves used as a never-seen **test** |
| Kaggle smut set (ingjuanquevedo) | CC BY-NC-SA | non-commercial | not used |
| Other Kaggle and Hugging Face sets | mixed or unknown | by their class names and descriptions, re-uploads or augmented versions of sources in use; not checked photo by photo | not used |

## Why the Assam dataset was rejected
5,095 different files match the publisher's SHA-256 sums. The photos themselves are the problem:

| Folder | Files | Scenes found | Files in scenes that match our training sources |
|---|---|---|---|
| Grassy shoot | 493 | 5 | 493 |
| Healthy | 430 | 25 | 402 |
| Mosaic | 611 | 114 | 540 |
| Red rot | 875 | 7 | 392 |
| Pokkah boeng | 589 | 5 | 0 |
| Red leaf spot | 200 | 1 | 0 |
| Yellow leaf | 697 | 512 | 196 |

Most files are rotated or mirrored copies. Scenes were grouped by local image features and an ImageNet network, so the counts are estimates; matches with Thite and with Daphal & Koli were confirmed by eye on 17 of 20 pairs looked at (the other three were false matches).
As a test set it would have leaked training photos; as training data it adds copies.

## What is needed
1. A plant pathologist labels V.C. Farm photos, **allowing more than one condition per leaf**.
2. About 100 leaves per condition from farms not used so far. With 100 photos, a measured 90 % means 83–94 %.
3. Priority: red rot, yellow leaf, then the seven classes that come from one farm only.
