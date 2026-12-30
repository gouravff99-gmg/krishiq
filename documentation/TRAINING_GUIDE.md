# Training guide

## Needs
Python 3.11 and 16 GB of RAM. A GPU is optional: NVIDIA (CUDA), Apple (MPS) and Intel Arc (XPU, PyTorch 2.8) are detected.
On this project's laptop (Core Ultra 5 125H, Intel Arc) one ConvNeXt-Tiny epoch took 414 s, so the final 12 epochs took about 83 minutes.

## From nothing to a phone model
```
python scripts/setup/setup.py
python scripts/download/download_datasets.py            # checks every file's SHA-256
python -m ml.data_collection.fetch_ood_probes
python scripts/training/run_pipeline.py --stage data    # inspect, find duplicates, split
python -m ml.training.train --arch convnext --epochs 2 --max-batches 20   # pilot: speed and memory
python -m ml.training.train --arch convnext --batch-size 32
python -m ml.evaluation.evaluate --arch convnext
python -m ml.benchmarking.compare --final convnext      # writes models/best_model
python scripts/deployment/export_edge.py --version v1.2.0
python -m ml.evaluation.gradcam_check --version v1.2.0
python -m ml.evaluation.field_tests
```
Then point `assets.srcDir` in `android-app/app/build.gradle.kts` at the new bundle, run `make_android_fixtures.py --photos` and the device tests.

## Good to know
* **Architectures:** `mobilenetv3`, `efficientnet_b0`, `convnext` (ImageNet weights from timm). Settings: `ml/configs/train.yaml`.
* **Schedule:** one epoch for the new head only, then the whole network with a falling learning rate; early stopping after 3 epochs without a better macro-F1.
* **Interrupted?** Add `--resume <run folder name>`. The result matches an uninterrupted run.
* **Nothing is overwritten:** each run has its own folder in `experiments/<arch>/runs/`. `best.pt` changes only when validation improves. `export_edge.py` refuses an existing version.
* **Test photos** are never used for training, thresholds or model choice; the split script stops when an external photo is a near-duplicate of a training photo.
* **Preprocessing** is defined once in `ml/data_preprocessing/transforms.py`. The phone's version is compared with it by `EngineTest` and `DeviceTest`.
* **Only the disease texts changed?** `export_edge.py --version v1.2.0 --text-only` leaves the model untouched.
* Several runs at once exceed 16 GB of memory. Train one model at a time.
