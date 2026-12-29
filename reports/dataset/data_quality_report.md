# Data quality report

Generated 2026-12-29 12:50 by `python -m ml.data_validation.report`.
Inputs: `dataset/metadata/inventory.csv` (one row per raw file), `reports/dataset/duplicate_report.csv`.
**No raw file was modified or deleted.** Flags are for human review; see `flagged_images.csv`.

## Files audited
* Total files: 21460 · readable: 21460 · corrupted/unreadable: 0

## Per source
| source           |   images |   labels |   median_w |   median_h |   blur_p01 |   blur_median |   brightness_median |
|:-----------------|---------:|---------:|-----------:|-----------:|-----------:|--------------:|--------------------:|
| daphal_koli_2022 |     2745 |        5 |      585   |     1040   |       24.2 |         177.6 |               128.9 |
| kolase_2025      |      303 |        3 |     3072   |     4096   |       34.9 |         189.7 |               117.9 |
| mangrule_2023    |     1348 |        8 |      960   |     1280   |        5.9 |         504.4 |               112.9 |
| neg_maize        |      900 |        5 |      256   |      256   |      290.8 |        6469.4 |               126   |
| neg_openimages   |     1270 |        1 |      640   |      480   |       29.7 |         777.4 |               116   |
| neg_rice         |      600 |        3 |      300   |      300   |        6.7 |         168.7 |               125   |
| neg_sorghum      |      900 |        6 |      810   |     1080   |       21.4 |         529.9 |               134.2 |
| ood_dtd          |      600 |        1 |      487.5 |      443.5 |       27.6 |         776   |               122.8 |
| ood_flowers102   |      600 |        1 |      667   |      500   |       31.5 |         187.1 |                96   |
| ood_maize_cn     |      400 |        6 |      256   |      256   |      141.5 |         636.4 |               112.6 |
| ood_millet       |      400 |        3 |      256   |      256   |       42.8 |         424.3 |               120.7 |
| ood_people       |      250 |        1 |      640   |      471   |       53.2 |        1223.7 |               114.2 |
| ood_rice_bd      |      400 |        6 |      480   |      640   |        6.8 |         340.1 |               120.8 |
| shikalgar_2024   |     3358 |        7 |     1000   |     1000   |       54.4 |         242.2 |               119.6 |
| sugarcaneld_bd   |      638 |        5 |      224   |      224   |       68.9 |         231.6 |               135.5 |
| thite_dib2024    |     6748 |       11 |      768   |     1024   |        6.4 |          94.9 |               158.5 |

### File formats
| source           |   JPEG |   PNG |
|:-----------------|-------:|------:|
| daphal_koli_2022 |   2745 |     0 |
| kolase_2025      |     16 |   287 |
| mangrule_2023    |   1348 |     0 |
| neg_maize        |    900 |     0 |
| neg_openimages   |   1270 |     0 |
| neg_rice         |    520 |    80 |
| neg_sorghum      |    900 |     0 |
| ood_dtd          |    600 |     0 |
| ood_flowers102   |    600 |     0 |
| ood_maize_cn     |      0 |   400 |
| ood_millet       |    400 |     0 |
| ood_people       |    250 |     0 |
| ood_rice_bd      |    400 |     0 |
| shikalgar_2024   |   3358 |     0 |
| sugarcaneld_bd   |    638 |     0 |
| thite_dib2024    |   6748 |     0 |

### Most common dimensions
| source           | top dimensions (count)                                          |
|:-----------------|:----------------------------------------------------------------|
| daphal_koli_2022 | 493x1040 (958), 780x1040 (580), 1040x493 (217), 224x224 (215)   |
| kolase_2025      | 3072x4096 (287), 4096x3072 (16)                                 |
| mangrule_2023    | 960x1280 (646), 4160x3120 (261), 900x1600 (244), 3120x4160 (95) |
| neg_maize        | 256x256 (830), 3456x3456 (36), 4284x4284 (17), 4284x5712 (10)   |
| neg_openimages   | 640x480 (378), 640x427 (182), 480x640 (70), 640x426 (54)        |
| neg_rice         | 300x300 (600)                                                   |
| neg_sorghum      | 810x1080 (776), 1440x1080 (124)                                 |
| ood_dtd          | 640x480 (24), 640x640 (10), 600x450 (7), 400x300 (7)            |
| ood_flowers102   | 667x500 (108), 752x500 (78), 666x500 (23), 750x500 (17)         |
| ood_maize_cn     | 256x256 (400)                                                   |
| ood_millet       | 256x256 (372), 640x640 (28)                                     |
| ood_people       | 640x480 (55), 640x427 (54), 480x640 (14), 640x426 (11)          |
| ood_rice_bd      | 480x640 (400)                                                   |
| shikalgar_2024   | 1000x1000 (3357), 4080x3072 (1)                                 |
| sugarcaneld_bd   | 224x224 (638)                                                   |
| thite_dib2024    | 768x1024 (6396), 768x576 (347), 768x1039 (1), 768x1052 (1)      |

## Quality flags (review only, nothing removed automatically)
Thresholds: blurry = var(Laplacian) < 60 on a 512-px copy; dark = mean < 40; overexposed = mean > 220;
too_small = short side < 128 px.

| flags       |   images |
|:------------|---------:|
| blurry      |     3263 |
| dark        |       46 |
| overexposed |       19 |

## Duplicates and near-duplicates
Exact = identical SHA-256. Near = 64-bit pHash Hamming distance ≤ 6. Near-duplicates are joined into
groups that are kept inside one split (see `ml/duplicate_detection/find_duplicates.py`).

|    |   pairs |   exact_byte_identical |   near_duplicate_only |   pairs_with_conflicting_original_labels |   cross_source_pairs |
|---:|--------:|-----------------------:|----------------------:|-----------------------------------------:|---------------------:|
|  0 |   16246 |                   3353 |                 12893 |                                     1031 |                   13 |

Pairs within the same source, by class:

|                                          |   near/exact pairs within class |
|:-----------------------------------------|--------------------------------:|
| ('daphal_koli_2022', 'Healthy')          |                             249 |
| ('daphal_koli_2022', 'Mosaic')           |                             117 |
| ('daphal_koli_2022', 'RedRot')           |                              44 |
| ('daphal_koli_2022', 'Rust')             |                             283 |
| ('daphal_koli_2022', 'Yellow')           |                              11 |
| ('kolase_2025', 'Normal leaf')           |                               5 |
| ('kolase_2025', 'Red rot')               |                            1439 |
| ('kolase_2025', 'White leaf')            |                              39 |
| ('mangrule_2023', 'Early Shoot Borer')   |                             303 |
| ('mangrule_2023', 'helathy jpeg')        |                              68 |
| ('mangrule_2023', 'helthy jpg')          |                               7 |
| ('mangrule_2023', 'red rot jpeg')        |                              15 |
| ('mangrule_2023', 'red rot jpg')         |                              47 |
| ('mangrule_2023', 'rust jpeg')           |                              82 |
| ('mangrule_2023', 'rust jpg')            |                               4 |
| ('mangrule_2023', 'wolly aphid.216')     |                              71 |
| ('neg_maize', 'health')                  |                              15 |
| ('neg_maize', 'healthy')                 |                               6 |
| ('neg_maize', 'mild')                    |                              22 |
| ('neg_maize', 'moderate')                |                              10 |
| ('neg_maize', 'serious')                 |                              13 |
| ('neg_rice', 'Bacterialblight')          |                              40 |
| ('neg_rice', 'Brownspot')                |                              22 |
| ('neg_rice', 'Leafsmut')                 |                              25 |
| ('neg_sorghum', 'Cereal Grain molds')    |                              46 |
| ('neg_sorghum', 'Covered Kernel smut')   |                               6 |
| ('neg_sorghum', 'Head Smut')             |                              16 |
| ('neg_sorghum', 'Rust')                  |                              18 |
| ('neg_sorghum', 'loose smut')            |                              73 |
| ('ood_dtd', 'ood_dtd')                   |                              15 |
| ('ood_maize_cn', 'Bipolaris_Maydis')     |                              21 |
| ('ood_maize_cn', 'Common_Rust')          |                              10 |
| ('ood_maize_cn', 'Sheath-Blight')        |                               2 |
| ('ood_millet', 'blast')                  |                              66 |
| ('ood_millet', 'rust')                   |                              14 |
| ('ood_rice_bd', 'bacterial_leaf_blight') |                               3 |
| ('ood_rice_bd', 'brown_spot')            |                               2 |
| ('ood_rice_bd', 'leaf_scald')            |                               1 |
| ('ood_rice_bd', 'narrow_brown_spot')     |                               2 |
| ('shikalgar_2024', 'BrownRust')          |                               8 |
| ('shikalgar_2024', 'Dried Leaves')       |                             149 |
| ('shikalgar_2024', 'Healthy Leaves')     |                              10 |
| ('shikalgar_2024', 'Mawa')               |                            1644 |
| ('shikalgar_2024', 'Mites')              |                             185 |
| ('shikalgar_2024', 'RedSpot')            |                            1187 |
| ('shikalgar_2024', 'YellowLeaf')         |                             178 |
| ('thite_dib2024', 'Banded Chlorosis')    |                             918 |
| ('thite_dib2024', 'Brown Spot')          |                            2463 |
| ('thite_dib2024', 'BrownRust')           |                             421 |
| ('thite_dib2024', 'Dried')               |                             518 |
| ('thite_dib2024', 'Grassy shoot')        |                             241 |
| ('thite_dib2024', 'Healthy')             |                             786 |
| ('thite_dib2024', 'Pokkah Boeng')        |                             479 |
| ('thite_dib2024', 'Sett Rot')            |                             661 |
| ('thite_dib2024', 'Smut')                |                             312 |
| ('thite_dib2024', 'Viral Disease')       |                             638 |
| ('thite_dib2024', 'Yellow Leaf')         |                            2203 |

## Label consistency
* Images whose duplicate group carried conflicting *standardized* labels were excluded from splits:
  181 images (`label_conflicts.csv`).
* Images excluded by the class mapping (ambiguous labels, e.g. unspecified "Rust"): 237.
* Missing labels (file not inside a class folder): 0.
