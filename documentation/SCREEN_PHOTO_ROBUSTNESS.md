# Photos of a screen

**No photo of a real screen has been tested yet.** Everything below is a simulation. **Shipped** = `convnext-20261229-185831` (bundle v1.2.0). **Previous** = `convnext-20261229-125041` (bundle v1.1.0).

250 photos from outside farms, each unchanged and "re-photographed" (`python -m ml.evaluation.robustness`). Intervals are ± 5 points.

| | Previous | Shipped |
|---|---|---|
| Original photo: accuracy | 82.0 % | 81.2 % |
| Easy screen (fills the frame, sharp): accuracy | 82.8 % | 82.4 % |
| **Hard screen** (45–80 % of the frame, moiré, tilt, glare): accuracy | **75.6 %** | **76.8 %**, no real difference |
| Hard screen: sugarcane wrongly refused | 12.8 % | **3.2 %** |
| Hard screen: rust found | 63 % (52 photos) | 73 % |
| Hard screen: confident answers / of those right | 54 % / 90 % | 55 % / 88 % |

* A screen that fills the frame costs nothing in the simulation. **Advice to users: fill the frame with the picture, without bezel or desk.**
* The first version of the simulation was too gentle and showed no effect at all; the hard version was added after looking at the pictures.
* Training and test use **different** simulations (`ml/data_preprocessing/screen.py`): waves drawn on the photo for training, a sampled red/green/blue pixel grid for the test.

## The real test
```
python -m ml.evaluation.screen_test make
```
Open `dataset/screen_test/show.html` full screen and photograph the 60 pictures with a second phone. Repeat for each display and brightness. Then:
```
python -m ml.evaluation.screen_test score <folder> --device "laptop, full brightness"
```
Photos are matched to the pictures by their details, so order does not matter (30 of 30 right on hard simulated photos). The pictures are held-out photos, never training photos.
