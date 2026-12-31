# Photo account

> **Superseded on 31 December 2026.** An audit found 5,096 turned copies and locked test photos in this set. Use [V2_DATASET_AUDIT.md](V2_DATASET_AUDIT.md).

Counted from the files on 31 December 2026, training set `2026-12-31-55de46cd2214` (second training run).
A photo counts once; copies are left out. "Different scenes" groups near-identical shots, and says more about the value of a class than the number of photos.

## By condition
| g                        |   train |   validation |   test |   calibration |   other_plants_test |   total |   different scenes |   farms or collections |
|:-------------------------|--------:|-------------:|-------:|--------------:|--------------------:|--------:|-------------------:|-----------------------:|
| healthy                  |    2854 |          623 |    567 |            19 |                   0 |    4063 |               3481 |                      7 |
| red_rot                  |    2801 |          541 |    544 |            72 |                   0 |    3958 |               3833 |                      5 |
| rust                     |    1390 |          284 |    268 |             0 |                   0 |    1942 |               1739 |                      5 |
| yellow_leaf              |    1316 |          287 |    263 |             0 |                   0 |    1866 |               1307 |                      3 |
| brown_spot               |    1043 |          196 |    160 |             0 |                   0 |    1399 |                701 |                      1 |
| mosaic                   |     696 |          129 |    133 |             0 |                   0 |     958 |                725 |                      3 |
| dried_leaf               |     538 |           93 |    110 |             0 |                   0 |     741 |                483 |                      2 |
| sett_rot                 |     470 |           95 |     87 |             0 |                   0 |     652 |                334 |                      1 |
| banded_chlorosis         |     298 |           36 |     54 |             0 |                   0 |     388 |                174 |                      1 |
| grassy_shoot             |     258 |           49 |     39 |             0 |                   0 |     346 |                234 |                      1 |
| pokkah_boeng             |     210 |           44 |     38 |             0 |                   0 |     292 |                163 |                      1 |
| smut                     |     153 |           29 |     24 |             0 |                   0 |     206 |                108 |                      1 |
| other sugarcane problems |    4086 |          830 |    821 |            26 |                   0 |    5763 |               5164 |                      5 |
| other plants and objects |    3797 |          760 |    778 |             0 |                2632 |    7967 |               7602 |                     13 |
| **all**                  |   19910 |         3996 |   3886 |           117 |                2632 |   30541 |              26048 |                     20 |

## By condition and source
| label            |   bandal_2024 |   daphal_koli_2022 |   kolase_2025 |   mangrule_2023 |   shikalgar_2024 |   sugarcaneld_bd |   thite_dib2024 |
|:-----------------|--------------:|-------------------:|--------------:|----------------:|-----------------:|-----------------:|----------------:|
| healthy          |          2057 |                551 |            49 |             317 |              455 |              213 |             421 |
| red_rot          |          2724 |                589 |           132 |             289 |                0 |              224 |               0 |
| rust             |           711 |                521 |             0 |              17 |              509 |                0 |             184 |
| yellow_leaf      |             0 |                494 |             0 |               0 |              522 |                0 |             850 |
| brown_spot       |             0 |                  0 |             0 |               0 |                0 |                0 |            1399 |
| mosaic           |            72 |                375 |             0 |               0 |                0 |                0 |             511 |
| dried_leaf       |             0 |                  0 |             0 |               0 |              472 |                0 |             269 |
| sett_rot         |             0 |                  0 |             0 |               0 |                0 |                0 |             652 |
| banded_chlorosis |             0 |                  0 |             0 |               0 |                0 |                0 |             388 |
| grassy_shoot     |             0 |                  0 |             0 |               0 |                0 |                0 |             346 |
| pokkah_boeng     |             0 |                  0 |             0 |               0 |                0 |                0 |             292 |
| smut             |             0 |                  0 |             0 |               0 |                0 |                0 |             206 |

## Blind test: never trained on
| label         |   alikhan |   rushizzz |   soundar |   spbdd |   All |
|:--------------|----------:|-----------:|----------:|--------:|------:|
| healthy       |       488 |         60 |       100 |     171 |   819 |
| mosaic        |         0 |         84 |         0 |       0 |    84 |
| not_sugarcane |         0 |        496 |         0 |       0 |   496 |
| pokkah_boeng  |         0 |          0 |         0 |     145 |   145 |
| red_rot       |       491 |        121 |       100 |       0 |   712 |
| rust          |         0 |        105 |         0 |       0 |   105 |
| unsupported   |         0 |          0 |       100 |       0 |   100 |
| All           |       979 |        866 |       300 |     316 |  2461 |

## By source
Left out: identical copies, photos whose copies carry two different labels, look-alikes without a certain label (Shikalgar "RedSpot", sorghum leaf spots, Mangrule "rust jpeg").

| source           |   on disk |   used |   left out |
|:-----------------|----------:|-------:|-----------:|
| bandal_2024      |     10273 |  10265 |          8 |
| daphal_koli_2022 |      2745 |   2530 |        215 |
| kolase_2025      |       303 |    238 |         65 |
| mangrule_2023    |      1348 |   1012 |        336 |
| neg_maize        |       900 |    834 |         66 |
| neg_maize_spots  |       800 |    800 |          0 |
| neg_maize_tz     |       800 |    775 |         25 |
| neg_millet_bf    |       281 |    264 |         17 |
| neg_openimages   |      1270 |   1270 |          0 |
| neg_rice         |       600 |    578 |         22 |
| neg_sorghum      |       900 |    814 |         86 |
| ood_dtd          |       600 |    599 |          1 |
| ood_flowers102   |       600 |    600 |          0 |
| ood_maize_cn     |       400 |    400 |          0 |
| ood_millet       |       400 |    400 |          0 |
| ood_people       |       250 |    250 |          0 |
| ood_rice_bd      |       400 |    383 |         17 |
| shikalgar_2024   |      3358 |   2373 |        985 |
| sugarcaneld_bd   |       638 |    638 |          0 |
| thite_dib2024    |      6748 |   5518 |       1230 |
| **all**          |     33614 |  30541 |       3073 |
