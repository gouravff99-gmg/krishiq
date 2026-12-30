# Test report (app 2.1.0, 30 December 2026)

The computer tests ran on 30 December. The emulator tests ran the same morning on app 2.1.0; since then only a comment changed in the app code.
The sections "Looked at by eye" and "Release build" are from app 1.2.0, whose design 2.1.0 restores.

## Automatic tests
| Suite | Result | Covers |
|---|---|---|
| Python, `ml/tests` | 17 of 17 | labels, splits, duplicates, calibration, quality check, ONNX graph and Grad-CAM against reference code, decision rules |
| Python, `backend/tests` | 14 of 14 | web API, errors, uploads |
| Web | 12 of 12; lint, types and build clean; `npm audit` reports nothing | |
| Web API, running, real photos | 15 of 15 give the expected state | reliable, uncertain, not sugarcane, broken uploads |
| Android, on the computer (`EngineTest`) | 5 of 5 | preprocessing against Python, bundle errors, decision rules |
| Android, on the emulator (`DeviceTest`) | 10 of 10 | see below |
| Android, on the emulator (`JourneyTest`) | 6 of 6 | see below |

Everything on the emulator ran with Wi-Fi and mobile data off ("Network is unreachable").

* **`DeviceTest`:** 60 of 60 held-out photos get the same status and class as in Python, with a probability within 0.05. Also: 12-megapixel photo, rotation tag,
  damaged files, black photo, history on disk, no internet permission, guidance for every class, one model per process, benchmark.
* **`JourneyTest`:** the real app with the real model: welcome, every tab and page, reliable / uncertain / refused photo, saving, heatmap, full screen, deleting, no
  treatment advice for uncertain results, stored settings, rotation during an analysis, abandoned analysis, unusable photos.

## Looked at by eye, on the emulator
| | Result |
|---|---|
| Phone 1080×2400 | good |
| Small phone 720×1280, dark theme, text 130 % | one fault found and fixed: long values squeezed their label to one letter per line |
| Tablet 1600×2560 | good, tabs move to the side |
| Virtual camera: preview, focus ring, capture, camera switch | works; its picture of a living room was refused as "not sugarcane" |
| System photo picker | works |

## Release build
| Build | Where | Result |
|---|---|---|
| Shrunken release, Intel (`-Pemulator`) | emulator | works: starts, opens a photo from the picker, gives the same answer as Python (banded chlorosis, uncertain, 62 %) |
| Release for phones (ARM), the one to install | emulator, ARM translation | **crashes at start** |
| Unshrunk debug build, forced to ARM | emulator, ARM translation | crashes in the same way |

So shrinking is not the cause. The crash is inside the emulator's ARM translation code, which points to the emulator. **Only a real ARM phone can confirm that the phone build works.**

## Not tested
* **Any physical phone**: speed, battery, real camera and flash, haptics, flight mode. Blocked, none was connected.
* TalkBack, camera in landscape, Android versions other than 17.
* Fields in Karnataka.

## Problems met during testing
* Android's own System UI froze on the emulator because the computer ran out of memory, and its dialog covered the app. Suppressed with `settings put global hide_error_dialogs 1`.
* The first version of `JourneyTest` could have deleted results that were on the phone before. Fixed: it now compares with the database and removes only its own.
