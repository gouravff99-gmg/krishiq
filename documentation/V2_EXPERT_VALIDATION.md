# How experts check photos

No photo has been checked by a plant pathologist for this project yet.

## In short
```
python -m ml.data_collection.expert_review make pandavapura
```
makes the folder `dataset/processed/review/pandavapura`. Copy it to a USB stick. The expert opens `review.html` in any browser, without internet, and sends back one CSV file. `sheet.csv` is the same list for a spreadsheet.
```
python -m ml.data_collection.expert_review read review_pandavapura_P1.csv
```
checks the file and adds it to `dataset/annotations/expert_decisions.csv`. A summary goes to `reports/dataset/expert_review.md`.

| Set | Photos | Why |
|---|---:|---|
| `pandavapura` | 1,000 | diseased leaves from Karnataka without a disease name. **First** |
| `doubtful` | 135 | label and picture do not seem to fit |
| `eye_spot` | 786 | eye spot and ring spot; do the two sources mean the same disease? |
| `red_rot` | 2,523 | plant part and strength of the evidence |

With `--limit 50` a first trial can be made. One photo of each scene comes first, so a review that stops early still covers most plants.

## Rules
* The expert sees the photo and the label so far. **Our model's answer is not shown**, because it would influence the judgement.
* Four answers: *I can name it* · *signs fit, but no proof* · *cannot tell* · *not usable*. "Cannot tell" is never sent back.
* Several conditions may be ticked. Plant part is needed for a name; severity is optional.
* A red rot leaf is at most "signs fit", unless the expert saw the cane.
* The original label is never overwritten. Both stay side by side.
* A second expert judges every fifth photo. Where they differ, they talk; if they still differ, the photo counts as "cannot tell".
* Before anything is trained on new names, look at how often two experts agree. Below about 80 % for a condition, its definition needs work first.
* Names given to the locked Karnataka photos are used for testing only.

## Reviewers
In files a reviewer is only a code such as P1. Name, institution, contact, qualification and consent stand in `dataset/annotations/reviewers.csv` on one computer. Git ignores that file. Do not send it.

## Plant part and lesions: not built yet
**Plant part.** Classes: leaf, split stalk, outside of stalk, shoot tip or whip, spindle or top leaves, whole plant or clump, root or sett, other or unclear. The review page already asks for it.
Needed for a first model: about 300 photos per class from at least five sources or farms, 100 of them for testing. We have nearly no split stalks and no roots, so this cannot start from present photos.

**Lesions.** Grad-CAM shows roughly what influenced the answer. It does not outline a disease. For real outlines: 300 photos marked by an expert, 50 of them by two; tested on another farm with IoU and Dice. Plan: [DISEASE_LOCALISATION_REPORT.md](DISEASE_LOCALISATION_REPORT.md).
