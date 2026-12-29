# Dataset summary

Dataset version **2026-12-29-6f8313af1a05** (`dataset/processed/VERSION`). Built by `python -m ml.data_preprocessing.build_splits`.

## Pipeline counts
|                                                  | count                   |
|:-------------------------------------------------|:------------------------|
| readable                                         | 7948                    |
| excluded_by_mapping                              | 0                       |
| exact_duplicate_copies_dropped                   | 1053                    |
| label_conflict_images_dropped                    | 177                     |
| external_dropped_as_near_duplicate_of_train_pool | 0                       |
| version                                          | 2026-12-29-6f8313af1a05 |

## Images per class and split
| label                       |   train |   validation |   test |   ood_ood_dtd |   ood_ood_flowers102 |
|:----------------------------|--------:|-------------:|-------:|--------------:|---------------------:|
| banded_chlorosis            |     265 |           61 |     62 |             0 |                    0 |
| brown_rust                  |     131 |           25 |     28 |             0 |                    0 |
| brown_spot                  |     969 |          200 |    230 |             0 |                    0 |
| dried_leaf                  |     207 |           31 |     31 |             0 |                    0 |
| grassy_shoot                |     254 |           55 |     37 |             0 |                    0 |
| healthy                     |     279 |           93 |     49 |             0 |                    0 |
| mosaic                      |     375 |           67 |     69 |             0 |                    0 |
| pokkah_boeng                |     215 |           30 |     47 |             0 |                    0 |
| sett_rot                    |     475 |          106 |     71 |             0 |                    0 |
| smut                        |     121 |           43 |     42 |             0 |                    0 |
| unsupported__ood_dtd        |       0 |            0 |      0 |           600 |                    0 |
| unsupported__ood_flowers102 |       0 |            0 |      0 |             0 |                  600 |
| yellow_leaf                 |     627 |          132 |     91 |             0 |                    0 |

* train / validation / test come only from `train_pool` sources, split by duplicate group (seed 42).
* `external` comes only from independent sources; `unsupported__*` rows there are conditions the model
  does not support and must be rejected. `ood_*` columns are non-sugarcane probe images.
* Class imbalance (train+val+test): largest/smallest = 7.6×
  (brown_spot 1399 vs brown_rust 184). Handled with
  inverse-sqrt-frequency class weights in the loss and macro-F1 for model selection.

![class distribution](class_distribution.png)
