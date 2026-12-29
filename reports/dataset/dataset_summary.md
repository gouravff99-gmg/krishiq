# Dataset summary

Dataset version **2026-12-24-864ad6d46388** (`dataset/processed/VERSION`). Built by `python -m ml.data_preprocessing.build_splits`.

## Pipeline counts
|                                                  | count                   |
|:-------------------------------------------------|:------------------------|
| readable                                         | 6748                    |
| excluded_by_mapping                              | 0                       |
| exact_duplicate_copies_dropped                   | 1053                    |
| label_conflict_images_dropped                    | 177                     |
| external_dropped_as_near_duplicate_of_train_pool | 0                       |
| version                                          | 2026-12-24-864ad6d46388 |

## Images per class and split
| label            |   train |   validation |   test |
|:-----------------|--------:|-------------:|-------:|
| banded_chlorosis |     265 |           61 |     62 |
| brown_rust       |     131 |           25 |     28 |
| brown_spot       |     969 |          200 |    230 |
| dried_leaf       |     207 |           31 |     31 |
| grassy_shoot     |     254 |           55 |     37 |
| healthy          |     279 |           93 |     49 |
| mosaic           |     375 |           67 |     69 |
| pokkah_boeng     |     215 |           30 |     47 |
| sett_rot         |     475 |          106 |     71 |
| smut             |     121 |           43 |     42 |
| yellow_leaf      |     627 |          132 |     91 |

* train / validation / test come only from `train_pool` sources, split by duplicate group (seed 42).
* `external` comes only from independent sources; `unsupported__*` rows there are conditions the model
  does not support and must be rejected. `ood_*` columns are non-sugarcane probe images.
* Class imbalance (train+val+test): largest/smallest = 7.6×
  (brown_spot 1399 vs brown_rust 184). Handled with
  inverse-sqrt-frequency class weights in the loss and macro-F1 for model selection.

![class distribution](class_distribution.png)
