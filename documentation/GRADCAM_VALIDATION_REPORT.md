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
