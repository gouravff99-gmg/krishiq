# Dataset summary

Dataset version **2026-12-29-a3168024ce89** (`dataset/processed/VERSION`). Built by `python -m ml.data_preprocessing.build_splits`.

## Pipeline counts
|                                                  | count                   |
|:-------------------------------------------------|:------------------------|
| readable                                         | 21460                   |
| excluded_look_alikes                             | 86                      |
| excluded_by_mapping                              | 237                     |
| exact_duplicate_copies_dropped                   | 1905                    |
| label_conflict_images_dropped                    | 181                     |
| external_dropped_as_near_duplicate_of_train_pool | 0                       |
| version                                          | 2026-12-29-a3168024ce89 |

## Images per class and split
| label                          |   train |   validation |   test |   external |   ood_dtd |   ood_flowers102 |   ood_maize_cn |   ood_millet |   ood_people |   ood_rice_bd |
|:-------------------------------|--------:|-------------:|-------:|-----------:|----------:|-----------------:|---------------:|-------------:|-------------:|--------------:|
| banded_chlorosis               |     288 |           58 |     42 |          0 |         0 |                0 |              0 |            0 |            0 |             0 |
| brown_spot                     |    1085 |          148 |    166 |          0 |         0 |                0 |              0 |            0 |            0 |             0 |
| dried_leaf                     |     353 |           43 |     30 |        160 |         0 |                0 |              0 |            0 |            0 |             0 |
| grassy_shoot                   |     228 |           63 |     55 |          0 |         0 |                0 |              0 |            0 |            0 |             0 |
| healthy                        |    1102 |          197 |    203 |        349 |         0 |                0 |              0 |            0 |            0 |             0 |
| mosaic                         |     614 |          146 |    127 |          0 |         0 |                0 |              0 |            0 |            0 |             0 |
| not_sugarcane                  |    2491 |          506 |    499 |          0 |       599 |              600 |            400 |          400 |          250 |           383 |
| pokkah_boeng                   |     212 |           43 |     37 |          0 |         0 |                0 |              0 |            0 |            0 |             0 |
| red_rot                        |     790 |          154 |    158 |        132 |         0 |                0 |              0 |            0 |            0 |             0 |
| rust                           |     533 |           87 |    102 |        340 |         0 |                0 |              0 |            0 |            0 |             0 |
| sett_rot                       |     485 |           83 |     84 |          0 |         0 |                0 |              0 |            0 |            0 |             0 |
| smut                           |     156 |           22 |     28 |          0 |         0 |                0 |              0 |            0 |            0 |             0 |
| unsupported__Early Shoot Borer |     143 |           27 |     28 |          0 |         0 |                0 |              0 |            0 |            0 |             0 |
| unsupported__EyeSpot           |      55 |           11 |      9 |          0 |         0 |                0 |              0 |            0 |            0 |             0 |
| unsupported__Mawa              |       0 |            0 |      0 |         35 |         0 |                0 |              0 |            0 |            0 |             0 |
| unsupported__Mites             |       0 |            0 |      0 |        268 |         0 |                0 |              0 |            0 |            0 |             0 |
| unsupported__RedLeafSpot       |      33 |            5 |      5 |          0 |         0 |                0 |              0 |            0 |            0 |             0 |
| unsupported__RedSpot           |       0 |            0 |      0 |        406 |         0 |                0 |              0 |            0 |            0 |             0 |
| unsupported__RingSpot          |      58 |           11 |     14 |          0 |         0 |                0 |              0 |            0 |            0 |             0 |
| unsupported__White leaf        |       0 |            0 |      0 |         57 |         0 |                0 |              0 |            0 |            0 |             0 |
| unsupported__wolly aphid.216   |     136 |           24 |     31 |          0 |         0 |                0 |              0 |            0 |            0 |             0 |
| yellow_leaf                    |     991 |          183 |    170 |        362 |         0 |                0 |              0 |            0 |            0 |             0 |

* train / validation / test come from the training sources, split by duplicate group (seed 42).
* `external` comes only from independent sources the model never sees in training.
* `unsupported__*` rows are sugarcane with a condition that is not a class: they should end as *uncertain*.
* `not_sugarcane` rows train and test the separate sugarcane check; `ood_*` columns are sources it never trained on.
* Class imbalance (train+val+test): largest/smallest = 7.3×
  (healthy 1502 vs smut 206). Handled with
  inverse-sqrt-frequency class weights in the loss and macro-F1 for model selection.

![class distribution](class_distribution.png)
