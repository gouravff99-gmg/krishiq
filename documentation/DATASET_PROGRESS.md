# Progress towards 10,000 real photos per condition

Written by `ml/data_validation/progress.py` from the files on disk. Do not edit by hand.
Only photos that may be used under their licence. Copies are not counted. Usable includes photos kept for validation and tests.

## The 12 present conditions
| Condition        |   Files |   Copies |   Label doubtful or left out |   **Usable** |   Scenes | Sources   |   Named by an expert (source) |   Karnataka |   Elsewhere in India |   **Missing to 10,000** |
|:-----------------|--------:|---------:|-----------------------------:|-------------:|---------:|:----------|------------------------------:|------------:|---------------------:|------------------------:|
| banded chlorosis |     471 |       54 |                           38 |          379 |      110 | 1         |                           379 |           0 |                  379 |                    9621 |
| brown spot       |    1722 |      311 |                           25 |         1386 |      371 | 1         |                          1386 |           0 |                 1386 |                    8614 |
| dried leaf       |     816 |       73 |                            2 |          741 |      331 | 2         |                           269 |           0 |                  741 |                    9259 |
| grassy shoot     |     346 |        0 |                            0 |          346 |      133 | 1         |                           346 |           0 |                  346 |                    9654 |
| healthy          |    5063 |     1084 |                           22 |         3957 |     2350 | 8         |                           623 |         944 |                 1465 |                    6043 |
| mosaic           |    1197 |      241 |                           40 |          916 |      535 | 3         |                           509 |           0 |                  881 |                    9084 |
| pokkah boeng     |     297 |        0 |                            7 |          290 |       98 | 1         |                           290 |           0 |                  290 |                    9710 |
| red rot          |    4029 |     1476 |                           30 |         2523 |     2361 | 5         |                           222 |           0 |                  707 |                    7477 |
| rust             |    2144 |      496 |                           65 |         1583 |     1226 | 5         |                           177 |           0 |                 1193 |                    8417 |
| sett rot         |     652 |        0 |                            0 |          652 |      220 | 1         |                           652 |           0 |                  652 |                    9348 |
| smut             |     316 |      110 |                            0 |          206 |       56 | 1         |                           206 |           0 |                  206 |                    9794 |
| yellow leaf      |    2222 |      306 |                           71 |         1845 |     1006 | 3         |                           835 |           0 |                 1845 |                    8155 |
| **all 12**       |   19275 |     4151 |                          300 |        14824 |     8797 |           |                          5894 |         944 |                10091 |                  105176 |

**12.4% of the 12-condition goal is reached.** "Scenes" says more about value than the number of photos: many are shots of the same leaf.

## Training, validation, tests and photos left out
| Condition        |   Training B |   Training C |   Validation |   Internal test |   Calibration |   Other-farm test |   Karnataka test |   In no set (scene or field shared with another set) |   Identical copy |   Turned copy |   Label in doubt |   Label unclear or contradictory |
|:-----------------|-------------:|-------------:|-------------:|----------------:|--------------:|------------------:|-----------------:|----------------------------------------:|-----------------:|--------------:|-----------------:|---------------------------------:|
| banded chlorosis |          280 |          280 |           18 |              21 |             0 |                 0 |                0 |                                      60 |               53 |             1 |                8 |                               30 |
| brown spot       |         1073 |         1073 |           39 |              65 |             0 |                 0 |                0 |                                     209 |              311 |             0 |               13 |                               12 |
| dried leaf       |          353 |          353 |            5 |               6 |           132 |                 0 |                0 |                                     245 |               73 |             0 |                0 |                                2 |
| grassy shoot     |          228 |          228 |           22 |              27 |             0 |                 0 |                0 |                                      69 |                0 |             0 |                0 |                                0 |
| healthy          |         1961 |         2487 |          250 |             150 |           145 |               349 |              418 |                                     160 |               47 |          1037 |               13 |                                9 |
| mosaic           |          641 |          641 |           78 |              92 |             0 |                 0 |                0 |                                     109 |              204 |            37 |                5 |                               35 |
| pokkah boeng     |          210 |          210 |           17 |               9 |             0 |                 0 |                0 |                                      54 |                0 |             0 |                2 |                                5 |
| red rot          |         1900 |         1900 |          336 |             135 |             0 |               132 |                0 |                                      32 |               68 |          1408 |               27 |                                3 |
| rust             |          838 |          838 |          124 |              87 |           162 |               340 |                0 |                                      40 |              165 |           331 |               28 |                               37 |
| sett rot         |          485 |          485 |           42 |              22 |             0 |                 0 |                0 |                                     103 |                0 |             0 |                0 |                                0 |
| smut             |          156 |          156 |           10 |               3 |             0 |                 0 |                0 |                                      37 |              110 |             0 |                0 |                                0 |
| yellow leaf      |          972 |          972 |           96 |             119 |           104 |               362 |                0 |                                     194 |              304 |             2 |               19 |                               52 |

Doubtful labels are left out of training only. Hard photos stay in the tests.

## Proposed conditions
| Condition       |   Files |   Copies |   Label doubtful or left out |   **Usable** |   Scenes |   Sources |   Named by an expert (source) |   Karnataka |   Elsewhere in India |   **Missing to 10,000** |
|:----------------|--------:|---------:|-----------------------------:|-------------:|---------:|----------:|------------------------------:|------------:|---------------------:|------------------------:|
| eye spot        |    1336 |      628 |                            5 |          703 |      539 |         2 |                            75 |           0 |                    0 |                    9297 |
| ring spot       |      83 |        0 |                            0 |           83 |       83 |         1 |                            83 |           0 |                    0 |                    9917 |
| leaf scald      |       0 |        0 |                            0 |            0 |        0 |         0 |                             0 |           0 |                    0 |                   10000 |
| red stripe      |       0 |        0 |                            0 |            0 |        0 |         0 |                             0 |           0 |                    0 |                   10000 |
| wilt            |       0 |        0 |                            0 |            0 |        0 |         0 |                             0 |           0 |                    0 |                   10000 |
| ratoon stunting |       0 |        0 |                            0 |            0 |        0 |         0 |                             0 |           0 |                    0 |                   10000 |
| root rot        |       0 |        0 |                            0 |            0 |        0 |         0 |                             0 |           0 |                    0 |                   10000 |

Whether these conditions can be judged from a photo at all: [V2_TAXONOMY.md](V2_TAXONOMY.md).

## What is not known
* **Karnataka:** no photo from Karnataka has a disease name. 1407 usable leaves are "diseased" or not judged at all, the others are healthy.
* **Plant part and severity** are not annotated in any source that may be used. They are not guessed.
* **Checked for this project by a plant pathologist: 0 photos.** "Named by an expert" repeats what the source says.
* Also usable, but not a condition of the app: 2,587 photos of other sugarcane problems and 7,638 of other plants and objects.

The origin, licence, scene and use of every photo: `dataset/metadata/inventory_manifest_v7.csv` (local file, 35,965 lines).
