# Hard examples of convnext 20261229-185831

## Mix-ups between conditions
| split | true | predicted | photos | confident | confidence | share of class |
| --- | --- | --- | --- | --- | --- | --- |
| external | red_rot | rust | 53 | 43 | 0.97 | 40% of 132 |
| external | yellow_leaf | red_rot | 51 | 18 | 0.728 | 14% of 362 |
| external | yellow_leaf | dried_leaf | 35 | 23 | 0.825 | 10% of 362 |
| external | healthy | mosaic | 25 | 3 | 0.51 | 7% of 349 |
| external | rust | red_rot | 20 | 3 | 0.612 | 6% of 340 |
| external | yellow_leaf | rust | 17 | 8 | 0.712 | 5% of 362 |
| external | rust | dried_leaf | 7 | 1 | 0.604 | 2% of 340 |
| external | healthy | red_rot | 7 | 0 | 0.448 | 2% of 349 |
| test | rust | banded_chlorosis | 5 | 5 | 0.986 | 5% of 102 |
| external | red_rot | dried_leaf | 4 | 0 | 0.40600002 | 3% of 132 |
| external | healthy | yellow_leaf | 3 | 0 | 0.37 | 1% of 349 |
| external | yellow_leaf | healthy | 3 | 0 | 0.462 | 1% of 362 |
| test | healthy | mosaic | 3 | 1 | 0.703 | 1% of 203 |
| test | yellow_leaf | dried_leaf | 3 | 0 | 0.529 | 2% of 170 |
| test | rust | red_rot | 2 | 0 | 0.46 | 2% of 102 |
| external | healthy | rust | 2 | 0 | 0.448 | 1% of 349 |
| external | healthy | pokkah_boeng | 2 | 0 | 0.394 | 1% of 349 |
| test | yellow_leaf | mosaic | 2 | 0 | 0.485 | 1% of 170 |
| test | red_rot | yellow_leaf | 2 | 0 | 0.544 | 1% of 158 |
| external | rust | yellow_leaf | 2 | 0 | 0.5295 | 1% of 340 |

## All mistakes
| kind | split | answer | photos |
| --- | --- | --- | --- |
| other plant or object accepted | ood_dtd | confident | 2 |
| other plant or object accepted | ood_dtd | uncertain | 31 |
| other plant or object accepted | ood_maize_cn | confident | 18 |
| other plant or object accepted | ood_maize_cn | uncertain | 138 |
| other plant or object accepted | ood_millet | confident | 24 |
| other plant or object accepted | ood_millet | uncertain | 26 |
| other plant or object accepted | ood_rice_bd | confident | 39 |
| other plant or object accepted | ood_rice_bd | uncertain | 147 |
| other plant or object accepted | test | uncertain | 1 |
| sugarcane refused | external | refused | 5 |
| uncovered condition, confident answer | external | confident | 417 |
| wrong condition | external | confident | 100 |
| wrong condition | external | uncertain | 133 |
| wrong condition | test | confident | 10 |
| wrong condition | test | uncertain | 13 |
