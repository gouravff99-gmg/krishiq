# Project audit (Phase 0, 29 December 2026)

State of the repository when V1 work began, checked by running it. The untouched original is Git commit `b1c465d`.

## Architecture found
React web app → FastAPI → Python `Predictor` (quality check → model → out-of-scope check → calibrated confidence → Grad-CAM).
There was no Android code. Data, training and evaluation scripts live in `ml/` and `scripts/`.

## Working
* Frontend: 6 tests, lint and build passed. ML and backend tests (20) passed once the packages were installed, using a dummy model.
* Dataset download, checksum, audit, de-duplication and split code.

## Reported issues, checked
| # | Issue | Verdict | Action |
|---|---|---|---|
| 1 | No trained model in `models/best_model/` | Confirmed | Trained in Phase 2 |
| 2 | ML packages missing from `.venv` | Confirmed (`npm run dev` installs only API packages) | Installed |
| 3 | `frontend/node_modules` missing | Confirmed | Installed |
| 4 | `setup.py` cannot start npm on Windows | Confirmed (`FileNotFoundError`) | Fixed |
| 5 | Reports crash on Windows (cp1252) | Confirmed in `report.py`, `compare.py`, `export_onnx.py` | All text I/O now UTF-8 |
| 6 | Dataset missing | Confirmed | Downloaded, SHA-256 verified |
| 7 | Red rot dataset missing | Confirmed; needs a manual browser download | Open, see DATASET_REPORT.md |
| 8 | Blur check too strict | Confirmed: limit 25 rejected 11 % of expert-labelled photos and 20 % of brown spot | Limit is now 6 (1st percentile is 6.4) |
| 9 | API hides missing packages | Confirmed | Separate message per cause |
| 10 | Status badge never updates | Confirmed | Checks every 10 s |
| 11 | npm audit findings | Confirmed (5, test tools only) | vitest 5, jsdom 31: 0 findings |

## Found in addition
* `evaluate.py` could not open any checkpoint written by `train.py` (version object refused by safe loading). Fixed.
* `evaluate.py` started 4 worker processes, each loading PyTorch; too much for this laptop's memory. Now 0.
* An interrupted training run could not be continued. `--resume` added and shown to reproduce an uninterrupted run exactly.
* `extract_archives.py` could not open RAR files on Windows. It now uses the built-in `tar.exe`. Not yet tried on a real RAR file.
* Disease guidance had no sources. Added.

## Hardware limits
Intel Core Ultra 5 125H, 16 GB RAM (about 3 GB free during this work), no CUDA GPU, 276 GB free disk. Training runs on the CPU, one model at a time.
Android Studio, SDK 37 and one x86_64 emulator are installed. No physical phone was connected.

## Plan
Dataset → three-model benchmark → reliability → ONNX export → Android app → phone testing → release. Existing folders stay where they are:
`ml/` is the "ai-engine", `docs/` keeps the older web documentation. Only `android-app/` and `documentation/` are new.
