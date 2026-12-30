# Hard examples

Shipped model (`convnext-20261229-185831`), held-out photos. Reproduce: `python -m ml.evaluation.hard_examples --arch convnext`. Every mistake: `reports/evaluation/hard_examples/mistakes.csv`. Picture sheets stay out of Git.

| Outside farms: true → answered | Photos | With confidence | Share of the condition |
|---|---|---|---|
| **Red rot → rust** | 53 | 43 | 40 % |
| **Yellow leaf → red rot** | 51 | 18 | 14 % |
| Yellow leaf → dried leaf | 35 | 23 | 10 % |
| Healthy → mosaic | 25 | 3 | 7 % |
| Rust → red rot | 20 | 3 | 6 % |

## What the pictures show
Looked at for the previous model (v1.1.0), whose mix-ups were nearly the same.
* **Red rot → rust:** the leaves looked at show both a red midrib and many rust-like spots. The label allows one. Part of these are probably not real mistakes, but only an expert can say. No label was changed.
* **Yellow leaf → dried leaf:** several leaves are more than half dry. The border between the two conditions is not defined by the sources.
* **Healthy → mosaic:** bright leaves in hard sunlight, some with faint pale streaks.
* **Rust → red rot:** leaves with large red and orange patches.

## Other failures
| | Photos |
|---|---|
| Sugarcane refused (outside farms) | 5 of 1,343 |
| Rice called a sugarcane condition with confidence | 39 of 383 |
| Pearl millet, same | 24 of 400 |
| Maize, same | 18 of 400 |
| Mite damage, confident wrong answer | 26 % of 268 |
| Healthy leaf from Pakistan, confident false alarm | 3 of 160 |

These photos are the test. They were **not** added to training.

## Next
Labels that allow two conditions per leaf, and a model with one yes/no output per condition instead of a single choice.
