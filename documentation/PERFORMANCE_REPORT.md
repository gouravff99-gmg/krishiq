# Performance (measured on app 1.2.0, model bundle v1.1.0)

**The app now ships bundle v1.2.0**, whose 256×256 input needs about 1.3 times the computation. File size is the same. These times have to be measured again.

**No number here comes from a real phone.** Everything was measured on the Android 17 emulator (x86_64, 6 cores of a Core Ultra 5 125H, 2 GB RAM, network off),
on a computer that was short of memory. A budget phone will probably be slower.

| | Target | Emulator |
|---|---|---|
| Resize and model, median of 60 | below 500 ms | **89, 278 and 345 ms** in three runs (95th percentile 242, 464 and 681 ms) |
| With the photo quality check, median | | 102, 321 and 398 ms |
| Loading the model | | 0.9–2.2 s, in the background |
| App memory with the model loaded | | 237–265 MB |
| Model file | below 30 MB | **55.9 MB, target missed** |
| Release APK | | 122 MB: model 56, ONNX Runtime for two processor types 62 |
| Cold start of the shrunken release, 5 starts | | median 1.6 s (1.3–3.1 s) |
| Battery | | not measured, not possible on an emulator |

The three runs used the same model and inference code. The difference comes from how busy the computer was, so these numbers say little about a phone.

## Why the model is larger than the target
The 8 MB models reached 60 % accuracy on other farms where ConvNeXt-Tiny reached 65 % on the same training data, and gave almost no confident answers. See
[MODEL_BENCHMARK_REPORT.md](MODEL_BENCHMARK_REPORT.md). An 8-bit version was not smaller and lost accuracy.

## What keeps the app responsive
* The model, photo decoding, database and files never run on the main thread.
* Photos are decoded at reduced size (long side below 2048 px), pictures in lists below 320 px.
* The heatmap is computed inside the model run and stored as 64 numbers, not as a picture.
* Animations read their value while drawing, so they do not rebuild the screen.
* **Fixed in 1.2.0:** on Android 9 to 11, leaving with Back and reopening loaded a second copy of the model. There is now one per process.

## Ways to make it smaller, not done
* A Play Store bundle (`bundleRelease`) sends each phone only its own processor type: about 26–36 MB less.
* A custom ONNX Runtime with only the needed operators.
* Training a small model to imitate the large one (distillation). It needs a new training run and evaluation.

## Measure on a phone
Run the device tests as described in [ANDROID_SETUP_GUIDE.md](ANDROID_SETUP_GUIDE.md#test-on-a-phone-or-emulator). `DeviceTest` prints a line starting with `benchmark on`.
