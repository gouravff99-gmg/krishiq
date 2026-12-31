# KRISHIQ V2: where each phase stands

31 December 2026. V1 = the shipped model `convnext-20261229-185831`. **V2 does not exist yet, and nothing has been deployed. V2 is NOT READY** ([gates](V2_TESTING_AND_RELEASE.md)).

Karnataka comes first: [plan](V2_KARNATAKA_PLAN.md) · [next steps](V2_ACTION_PLAN.md) · [what stops us](V2_BLOCKERS.md) · [expert review](V2_EXPERT_VALIDATION.md) · [licences](V2_DATA_PROVENANCE.md) · [model comparison](V2_MODEL_COMPARISON.md)

| Phase | State |
|---|---|
| 1 Audit of repository and data | **done**, below and in [V2_DATASET_AUDIT.md](V2_DATASET_AUDIT.md) |
| 2 Which diseases a photo can show | **done from literature**; a pathologist must confirm it: [V2_TAXONOMY.md](V2_TAXONOMY.md) |
| 3 More licensed photos | searched; **nothing new that is labelled, licensed and usable**. Needs field work: [DATASET_PROGRESS.md](DATASET_PROGRESS.md) |
| 4 Clean, annotate, split | cleaned and split; **annotation not started** (plant part, severity, lesions) |
| 5 Training environment | **done**, below |
| 6 Experiments | A is the shipped model. B is training, C follows. **D and E, see below** |
| 7 Evaluation and calibration | runs by itself after C |
| 8 Integration | only if a model passes `ml/evaluation/replace.py` |
| 9 Field validation | **not started**, needs farms and a pathologist |
| 10 Deployment | not started |

## Phase 1: reported figures against the repository
| Figure | Reported | Found |
|---|---:|---:|
| Training photos of the shipped model | 9,753 | 9,753 |
| of them the 12 conditions / everything else | 6,837 / 2,916 | 6,837 / 2,916 |
| Internal test | 1,202 | 1,202, but same fields and minutes as the training photos |
| Other-farm test | 1,343 | 1,343; 160 dried leaves share a field with training photos |
| Newer collection | 30,541 | 30,541 files, **24,891 usable** |
| its training part | 19,910 | 19,910, **15,350 usable for training** |
| Separate finished run | 12,405 | 12,405 (`20261230-224340`), not deployed, failed the replacement rule |

| Part | Found |
|---|---|
| Model | ConvNeXt-Tiny, 27.8 million parameters, 256 px, two outputs: sugarcane yes/no, and 12 conditions |
| Confidence | temperature scaling, one limit for all conditions; the code for a limit per condition exists, the shipped model does not have it |
| Refusal | not sugarcane, uncertain, bad photo. **Wrong plant part: not detected** |
| Explanation | Grad-CAM, labelled as approximate. No lesion outlines, and none are claimed |
| Phone | ONNX, 55.9 MB, offline. Website: PyTorch on the server's CPU. Both give the model version |
| Screens photographed with a phone | **simulated only**; the test kit is ready ([SCREEN_PHOTO_ROBUSTNESS.md](SCREEN_PHOTO_ROBUSTNESS.md)) |

**Known weakness of V1:** it can still name a condition it saw on one farm only (smut, pokkah boeng, grassy shoot, sett rot, brown spot, banded chlorosis) with confidence. The next model marks these as "not sure".

## Phase 6: the five experiments
| Your plan | State |
|---|---|
| A, shipped model | ready |
| B, 12 conditions on the larger audited set | training |
| C, more diseases | **not possible yet**: no photos for five of seven, and eye spot failed the test between sources |
| D, other architecture or several stages | MobileNetV3, EfficientNet-B0 and ConvNeXt were compared on 29 December. More only makes sense when the data improve. The plant-part stage needs annotation first |
| E, balance and Karnataka | queued; called **C** in the files (`dataset/processed/v7/c`) |

## Phase 5: machine and cost
* Laptop: Intel Arc graphics that share 7.8 GB with the 16 GB of memory, no CUDA. Mixed precision, checkpoints after each epoch and resuming work. 233 GB free.
* Measured with the shipped model: 9,753 training and 1,811 validation photos took about 9 minutes per epoch on the charger, about 22 photos per second.
* **A rented GPU is not needed for the present data.** B and C fit into one day here.

| | Now (B) | 170,000 photos (17 conditions) |
|---|---|---|
| One training of 12 epochs on this laptop | 3 to 5 hours | about 1 day (70 % used for training) |
| The same on a rented RTX 4090 | not worth the upload | about 1 to 2 hours, **an assumption, not measured** |
| Price per training | – | roughly $1 to $2 at $0.34 to $0.89 per hour ([RunPod](https://www.runpod.io/gpu-models/rtx-4090), [Vast.ai](https://vast.ai/article/how-much-does-it-cost-to-rent-a-gpu-in-the-cloud-live-pricing-guide), prices change) |
| Storage: 512 px copies / originals of 3 MB | 1 GB / – | about 12 GB / about 500 GB |

The limit is photos, not computing. Answers need no GPU: one takes well under a second on a processor.

## What only people can do
1. **Pathologist, a few days:** name the disease on 1,000 "diseased" leaves from Pandavapura, which we already have. This gives the first real Karnataka disease test. Then check eye spot and the 135 doubtful labels.
2. **Letters:** University of Agricultural Sciences, Mandya (2,940 leaves labelled with pathologists), the Sankeshwar station, ICAR-SBI Coimbatore and ICAR-IISR Lucknow. Ask for photos, permission, and which diseases matter in Karnataka today.
3. **Field visits:** Belagavi, Bagalkot, Vijayapura, Mandya, Mysuru, Davangere, with [PHOTO_CHECKLIST.md](PHOTO_CHECKLIST.md). New: note the **plant part**, and for red rot and wilt **cut the cane open**.
4. **Licences:** the Bandal set gives no origin, and the maize-spot set was compiled from others. Both are quarantined: a model trained on them may not be released. The Bangladesh set is settled ([V2_DATA_PROVENANCE.md](V2_DATA_PROVENANCE.md)).
5. **Real screens:** photograph the 60 prepared pictures from a laptop, a tablet and a phone.

**Plant-part check:** someone sorts about 3,000 of our photos into leaf, cut cane, outer cane, shoot tip, top leaves, clump, root and other. There is hardly any cut cane or root among them, so these parts need new photos too.

## Before V2 may go live
Every point must hold: passes `ml/evaluation/replace.py` · better on the Jember photos kept for the end · checked on named Karnataka photos · licences settled · phone and server give the same answers · rollback tested.

## Going back to V1
The copy in `models/archive/convnext-20261229-185831` was loaded on 31 December 2026 and gave the same answers as the live model on 8 of 8 photos.
* **Server:** set `KRISHIK_MODEL_DIR=models/archive/convnext-20261229-185831` in `.env` and restart. `/api/v1/health` must answer `ok`, and every prediction must name version `convnext-20261229-185831`.
* **Phone:** build with `models/edge/v1.2.0` again; its checksums are in `checksums.txt`.
* **Watch after a release:** share of "not sure" and "not sugarcane" answers, answers per condition, errors and response time, all by model version. This is not automated yet.
