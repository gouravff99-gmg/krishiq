# Grad-CAM validation

Checked on the shipped model (`models/edge/v1.2.0/model.onnx`), 170 held-out photos: 10 per class from the internal test (120) and the external test (50).
Reproduce: `python -m ml.evaluation.gradcam_check`. Tables and every photo's values: `reports/evaluation/gradcam/`; the picture sheet is written there too, but kept out of Git because it holds dataset photos.

## Is it computed correctly? Yes.
| Check | Result |
|---|---|
| Layer | last feature map before pooling, 8×8 for ConvNeXt-Tiny at 256 px |
| Same as the reference library (`pytorch-grad-cam`), three architectures | largest difference 0.001 (`test_edge_graph_matches_python_inference`) |
| Right class: map of the second-best class compared with the best | correlation 0.14 internal, 0.05 external: clearly different maps |
| Right place: a mirrored photo gives a mirrored map | correlation 0.94; without mirroring back 0.09–0.38 |
| Overlay | the model sees the whole photo squeezed to a square, so stretching the map over the photo is exact |
| No usable signal | the app says so and shows no map |

## Does it show what the model used? Yes.
A fifth of the photo was blurred beyond recognition and the drop of the predicted probability measured:

| Hidden part | Internal test | External test |
|---|---|---|
| Hottest fifth of the map | **−23.3 points** | **−35.9 points** |
| Random fifth | −2.0 | −1.8 |
| Coldest fifth | 0.0 | +3.9 |

The hottest part mattered more than a random part in 98 % of the photos, internal and external. For sett rot and pokkah boeng hiding it changed almost nothing (0.2 and 3.5 points), so those maps explain little.

## Does the model look at the disease? Mostly, not always.
Seen on the picture sheet of the **previous** model (v1.1.0), two photos per class and source, not measured. The sheet of v1.2.0 has not been reviewed yet:
* **On the plant:** rust, yellow leaf, brown spot, dried leaf, mosaic, banded chlorosis and most red rot photos.
* **Partly on soil or straw:** sett rot, grassy shoot, pokkah boeng, and some healthy leaves in the field. These answers may lean on the surroundings.
* **An instructive mistake:** an external red rot leaf was called rust (93 %). The map lies on rust-like spots at the leaf edge, not on the red midrib.
  The photo shows both; the label names one.
* Many training photos of one source show a leaf on the same light floor. The maps lie on the leaf there, but the floor is one reason to distrust the 98 % internal accuracy.

## Limits
An 8×8 grid cannot outline small lesions. The map explains the model, not the disease. The app says: "Highlighted regions show areas that influenced
the model prediction. They are supporting evidence, not proof of diagnosis."

# Website explanation, 31 December 2026

Audit and rework of the website's explanation. The trained model, its weights, the preprocessing and the prediction rules were not touched. The Android app still has its previous display.

## What was found
| Finding | Change |
|---|---|
| Layer, class and position were already correct | kept |
| The network ran twice more for the map: forward and backward | the map is computed from the prediction's own feature map; equal to the reference library within 0.001 on three architectures |
| The rainbow overlay tinted the whole photo blue, green and red, colours that look like symptoms | one violet hue, only as strong as the influence; elsewhere the photo is unchanged |
| One finished picture, no opacity, no scale | the coarse 8×8 grid is sent as well, and the page draws heatmap and overlay from it |
| A failing explanation was silent in the log | logged; the prediction is still returned, with a reason |
| Nothing warned when the influence lay at the border | warning above one half |

## Before and after
| | Before | After |
|---|---|---|
| Whole request, median of 24 photos | 0.46 s | 0.19 s |
| Extra peak memory for prediction and map | about 327 MB | below 1 MB |
| Predictions, alternatives and confidence | | identical on 24 of 24 photos |

Measured on this laptop's CPU while a training run was active, so the absolute times are not final.

## Which method? Grad-CAM stays.
102 photos the model was not trained on (`python -m ml.evaluation.gradcam_compare`). A good map marks what the model needs: blurring the hottest fifth must lower the score.

| Method | Drop, hottest fifth | Drop, random fifth | Mirrored photo gives mirrored map |
|---|---|---|---|
| **Grad-CAM** | **24.9 points** | 1.5 | 0.94 |
| Grad-CAM++ | 5.9 | 1.5 | 0.11 |
| Grad-CAM averaged with a mirrored copy | 27.4 | 1.5 | 0.99 |
| Grad-CAM from an earlier, finer layer | 23.2 | 1.5 | 0.87 |

Averaging with a mirrored copy is slightly better (2.5 points, 95 % interval 0.4 to 5.1) but needs a second picture through the network, so it was not used.

## What does the model look at?
* **Plain floor, 28 photos:** in the 26 from the internal test the plant gets 2.6 times the heat its area would explain (median). Only 2 photos from other farms could be measured, and there it was 0.6 times; two photos prove nothing.
* **Field photos** cannot be measured this way, because leaf and background have the same colours. By eye on the picture sheets: mostly on the leaf or clump; in some sett rot, dried leaf and yellow leaf photos partly on soil or straw.
* **Red rot called rust, 4 photos:** the map lies on the leaf blade and its edge, not on the red midrib. The model overlooks the symptom that matters there.
* **Weak maps:** hiding the marked area hardly changes the answer for sett rot (0 points), grassy shoot (1), mosaic (4) and pokkah boeng (6). These maps explain little.
* **Printed caption in a corner:** same answer in 99 to 100 %, and the heat there does not grow.
* **Darker, brighter, 300 px:** same answer in 99 to 100 % of internal photos and 93 to 97 % of photos from other farms; maps correlate 0.90 to 0.98.
* **Near the edge:** on 620 photos from other farms, answers with more than half of the heat near the edge were right in 71 %, the others in 85 % (`--edge 620`). The limit was chosen on these same photos.

## Not covered
No expert has outlined lesions, so "the map lies on the lesion" is not measured. An 8×8 grid cannot outline small spots.
