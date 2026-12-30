> Historical: the state before the Android app, as of 2026-12-10. Current status: [`documentation/V1_RELEASE_CHECKLIST.md`](../../documentation/V1_RELEASE_CHECKLIST.md).

# KRISHIK project status

_Last updated: 2026-12-10 23:45 IST. A phase is "Completed" only after it has been run and verified._

| # | Phase | Status | Evidence / notes |
|---|---|---|---|
| 1 | Repository inspection | Completed | Workspace was empty. Hardware: Apple M2, 8 GB unified memory, no CUDA (MPS available). Python 3.11 installed project-locally via `uv`. |
| 2 | Project organisation | Completed | Directory structure, `.gitignore`, `pyproject.toml`, READMEs, architecture doc. |
| 3 | Dataset research | Completed | 9 candidate sources assessed (`dataset/metadata/dataset_sources.csv`). All four sugarcane sources CC BY 4.0, verified through repository APIs. |
| 4 | Dataset collection | In progress | Thite (HF AgML mirror) downloading; Mendeley sets downloading in a browser session (Mendeley refuses automated clients). Kolase (2.8 GB) deferred. |
| 5 | Dataset auditing | Not started (code written) | `ml/data_validation/audit.py`, `ml/duplicate_detection/find_duplicates.py`, `ml/data_validation/report.py`. |
| 6 | Dataset preparation | Not started (code written) | `class_mapping.json` drafted from source papers; `build_splits.py` written. |
| 7 | Model development | Code written, not run | ConvNeXt-Tiny / EfficientNet-B3 / DINOv2 ViT-S/14 via timm; trainer with MLflow. |
| 8 | Benchmarking | Not started | |
| 9 | Reliability | Code written, unit tests pending | Quality gate, temperature scaling, Mahalanobis OOD, risk–coverage, Grad-CAM. |
| 10 | Backend | Code written, tests pending | FastAPI, 3 endpoints, in-memory upload validation. |
| 11 | Frontend | Implemented; typecheck, lint and 6 tests passing | Not yet viewed against a live backend. |
| 12 | Integration | Not started | |
| 13 | Edge deployment | Code written, not run | `scripts/deployment/export_onnx.py`. |
| 14 | Final QA and docs | Not started | |

## Blockers
* **Network throughput** (~0.2–1 MB/s) makes the ~1 GB of downloads + Python wheels slow.
* **Mendeley Data** blocks non-browser downloads (Cloudflare). Not bypassed; files are fetched through
  a normal browser session at the user's request and checked against Mendeley's published SHA-256.
* **No independent field data from Karnataka** exists yet; real-world generalisation cannot be measured.
