# Data quality report

Generated 2026-12-29 07:16 by `python -m ml.data_validation.report`.
Inputs: `dataset/metadata/inventory.csv` (one row per raw file), `reports/dataset/duplicate_report.csv`.
**No raw file was modified or deleted.** Flags are for human review; see `flagged_images.csv`.

## Files audited
* Total files: 7948 · readable: 7948 · corrupted/unreadable: 0

## Per source
| source         |   images |   labels |   median_w |   median_h |   blur_p01 |   blur_median |   brightness_median |
|:---------------|---------:|---------:|-----------:|-----------:|-----------:|--------------:|--------------------:|
| ood_dtd        |      600 |        1 |      487.5 |      443.5 |       27.6 |         776   |               122.8 |
| ood_flowers102 |      600 |        1 |      667   |      500   |       31.5 |         187.1 |                96   |
| thite_dib2024  |     6748 |       11 |      768   |     1024   |        6.4 |          94.9 |               158.5 |

### File formats
| source         |   JPEG |
|:---------------|-------:|
| ood_dtd        |    600 |
| ood_flowers102 |    600 |
| thite_dib2024  |   6748 |

### Most common dimensions
| source         | top dimensions (count)                                     |
|:---------------|:-----------------------------------------------------------|
| ood_dtd        | 640x480 (24), 640x640 (10), 600x450 (7), 400x300 (7)       |
| ood_flowers102 | 667x500 (108), 752x500 (78), 666x500 (23), 750x500 (17)    |
| thite_dib2024  | 768x1024 (6396), 768x576 (347), 768x1039 (1), 768x1052 (1) |

## Quality flags (review only, nothing removed automatically)
Thresholds: blurry = var(Laplacian) < 60 on a 512-px copy; dark = mean < 40; overexposed = mean > 220;
too_small = short side < 128 px.

| flags       |   images |
|:------------|---------:|
| blurry      |     2456 |
| dark        |       17 |
| overexposed |       11 |

## Duplicates and near-duplicates
Exact = identical SHA-256. Near = 64-bit pHash Hamming distance ≤ 6. Near-duplicates are joined into
groups that are kept inside one split (see `ml/duplicate_detection/find_duplicates.py`).

|    |   pairs |   exact_byte_identical |   near_duplicate_only |   pairs_with_conflicting_original_labels |   cross_source_pairs |
|---:|--------:|-----------------------:|----------------------:|-----------------------------------------:|---------------------:|
|  0 |    9655 |                   1056 |                  8599 |                                      983 |                    0 |

Pairs within the same source, by class:

|                                       |   near/exact pairs within class |
|:--------------------------------------|--------------------------------:|
| ('ood_dtd', 'ood_dtd')                |                              15 |
| ('thite_dib2024', 'Banded Chlorosis') |                             918 |
| ('thite_dib2024', 'Brown Spot')       |                            2463 |
| ('thite_dib2024', 'BrownRust')        |                             421 |
| ('thite_dib2024', 'Dried')            |                             518 |
| ('thite_dib2024', 'Grassy shoot')     |                             241 |
| ('thite_dib2024', 'Healthy')          |                             786 |
| ('thite_dib2024', 'Pokkah Boeng')     |                             479 |
| ('thite_dib2024', 'Sett Rot')         |                             661 |
| ('thite_dib2024', 'Smut')             |                             312 |
| ('thite_dib2024', 'Viral Disease')    |                             638 |
| ('thite_dib2024', 'Yellow Leaf')      |                            2203 |

## Label consistency
* Images whose duplicate group carried conflicting *standardized* labels were excluded from splits:
  177 images (`label_conflicts.csv`).
* Images excluded by the class mapping (ambiguous labels, e.g. unspecified "Rust"): 0.
* Missing labels (file not inside a class folder): 0.
