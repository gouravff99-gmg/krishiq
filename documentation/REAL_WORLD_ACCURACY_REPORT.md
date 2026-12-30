# Real-world accuracy

**The 90 % target is not reached.** It is exceeded on familiar farms only. **Shipped** = `convnext-20261229-185831` (bundle v1.2.0, in the app since 2.0.0). **Previous** = `convnext-20261229-125041` (bundle v1.1.0).

| Test | Photos | Previous | Shipped |
|---|---|---|---|
| Internal test, same farms as training | 1,202 | 98.1 % (97.1–98.7) | 98.1 % (97.1–98.7) |
| **Outside farms** (Shikalgar, Kolase) | 1,343 | **82.4 %** (80.3–84.4) | **82.5 %** (80.4–84.4) |
| – macro precision / recall / F1 | | 81.1 / 81.4 / 80.3 % | 80.9 / 81.3 / 80.2 % |
| – right answer among the first two | | 94.5 % | 94.7 % |
| **Never-seen farm, Pakistan, healthy leaves only** | 160 | **67.5 %** (59.9–74.3) | **81.3 %** (74.5–86.5) |
| – confident false alarms | | 18 | 3 |
| Simulated screen photos, hard | 250 | 75.6 % | 76.8 % |
| Real screen photos | 0 | not tested | not tested |

In brackets: 95 % interval. It assumes independent photos; photos of one field resemble each other, so the true uncertainty is larger.
The outside farms are not blind: earlier models were changed after seeing results on them. Pakistan is blind, but covers one class.

## Recall per condition, outside farms
| Condition | Photos | Previous | Shipped |
|---|---|---|---|
| Dried leaf | 160 | 100 % | 100 % |
| Rust | 340 | 92 % | 91 % |
| Healthy | 349 | 85 % | 88 % |
| Yellow leaf | 362 | 72 % | 71 % |
| Red rot | 132 | 58 % | 57 % |
| Mosaic, brown spot, smut, banded chlorosis, grassy shoot, pokkah boeng, sett rot | 0 | **insufficiently established** | **insufficiently established** |

Missed cases (false negatives) are 100 % minus recall. Of the answers "red rot", only 49 % were labelled red rot (both models).

## Karnataka
91 leaves from V.C. Farm, Mandya, have no labels, so accuracy is unknown. The shipped model accepted 89 as sugarcane and answered 56 with confidence, mostly rust and red rot.

## Why better training alone did not help
The shipped model used larger input, more augmentation and weight averaging. On the outside farms it corrected 51 photos and broke 50. The limits are photos from too few farms and one label per leaf ([HARD_EXAMPLE_ANALYSIS.md](HARD_EXAMPLE_ANALYSIS.md)).

Not tested: any physical phone, tablets, early stages as a group (no source marks the stage).
