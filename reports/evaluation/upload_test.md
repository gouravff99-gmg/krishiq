# Uploads of any size and format

Bundle `models/edge/v1.2.0`, 36 held-out photos, each saved in 10 ways and compared with the original file.
Every one was brought to 256×256 pixels.

| variant            |   same condition |   same state |   confidence change |
|:-------------------|-----------------:|-------------:|--------------------:|
| 4000 px            |            0.972 |        0.972 |               0     |
| 1600 px            |            0.972 |        0.972 |               0     |
| 640 px             |            0.972 |        0.972 |               0     |
| 400 px             |            0.972 |        0.972 |               0     |
| PNG                |            0.972 |        0.972 |               0     |
| WebP               |            1     |        1     |               0     |
| rotation tag       |            1     |        1     |               0     |
| strong compression |            1     |        1     |               0.001 |
| grey-scale file    |            0.528 |        0.583 |               0.135 |
| transparent PNG    |            0.972 |        0.972 |               0     |
