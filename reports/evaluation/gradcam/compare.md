# Explanation methods compared

Deployed web model `convnext-20261229-185831`, 102 photos it was not trained on (30 from other farms). 28 show a plant on a plain floor.

## Methods

| method                           |   drop_hot |   drop_random |   beats_random |   mirror |   plant |   edge_share |
|:---------------------------------|-----------:|--------------:|---------------:|---------:|--------:|-------------:|
| grad-cam                         |      0.249 |         0.015 |          0.961 |    0.938 |   2.484 |        0.262 |
| grad-cam++                       |      0.059 |         0.015 |          0.706 |    0.107 |   1.579 |        0.41  |
| grad-cam, mirrored copy averaged |      0.274 |         0.015 |          0.971 |    0.992 |   2.486 |        0.258 |
| grad-cam, finer layer            |      0.232 |         0.015 |          0.951 |    0.869 |   1.54  |        0.443 |

## What the model looks at (Grad-CAM)

|                              |   external |   test |
|:-----------------------------|-----------:|-------:|
| right                        |      0.767 |  1     |
| p                            |      0.849 |  0.971 |
| edge                         |      0.322 |  0.237 |
| plant                        |      0.62  |  2.627 |
| darker: same map             |      0.901 |  0.954 |
| darker: same answer          |      0.933 |  0.986 |
| brighter: same map           |      0.904 |  0.948 |
| brighter: same answer        |      0.967 |  0.986 |
| 300 px: same map             |      0.903 |  0.98  |
| 300 px: same answer          |      0.933 |  1     |
| watermark: same answer       |      1     |  0.986 |
| watermark: heat there before |      0.065 |  0.034 |
| watermark: heat there after  |      0.024 |  0.014 |

## Time for prediction and map, this computer's CPU while it was busy, median of 8

Before (two passes and a backward pass): 486 ms. One pass: 119 ms.
