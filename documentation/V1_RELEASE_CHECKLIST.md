# V1 release checklist (app 2.1.0, model bundle v1.2.0, 30 December 2026)

V1 is **not complete**: nothing has run on a physical phone yet. "Verified" below means checked on this computer or on the Android 17 emulator with its network off.

## AI
| Item | Status |
|---|---|
| Dataset checked, duplicates grouped, splits without leakage | COMPLETED AND VERIFIED |
| Three architectures compared under the same conditions | COMPLETED AND VERIFIED |
| Final model chosen by a written rule | COMPLETED AND VERIFIED |
| Test on photos from other farms | COMPLETED AND VERIFIED, 82.5 % accuracy, but seen during development, so not blind |
| Confidence calibrated, four result states | COMPLETED AND VERIFIED |
| Unsupported photos | COMPLETED AND VERIFIED, with known weak spots: rice, millet and maize close-ups, mite damage |
| Grad-CAM | COMPLETED AND VERIFIED |
| ONNX export | COMPLETED AND VERIFIED |
| Model below 30 MB | **Not met**: 55.9 MB. The smaller models were clearly worse on other farms |
| Seven of 12 classes on other farms | PENDING, only dried leaf could be tested; no open photos exist |
| Photos from Karnataka | PENDING: 3,388 openly licensed photos found, **without labels**; an expert must label them ([details](ADVANCED_DATASET_EXPANSION.md)) |
| Photos of a real screen | PENDING: the test is ready, nobody has taken the photos ([how](SCREEN_PHOTO_ROBUSTNESS.md#the-real-test)) |
| 90 % accuracy on other farms | **Not met**: 82.5 % ([details](REAL_WORLD_ACCURACY_REPORT.md)) |
| Outlining lesions | BLOCKED, no lesion annotations exist |

## Android
| Item | Status |
|---|---|
| Debug build, and shrunken release for the emulator | COMPLETED AND VERIFIED |
| **Release APK for phones (ARM)** | IMPLEMENTED BUT NOT VERIFIED: it builds, but crashes under the emulator's ARM translation, see [TEST_REPORT.md](TEST_REPORT.md#release-build) |
| Real model, real photos, same answers as Python | COMPLETED AND VERIFIED |
| Camera: preview, focus, capture, retake | COMPLETED AND VERIFIED on the emulator's virtual camera |
| Camera flash | IMPLEMENTED BUT NOT VERIFIED, the emulator has none |
| System photo picker | COMPLETED AND VERIFIED |
| History, settings, deletion | COMPLETED AND VERIFIED |
| Offline | COMPLETED AND VERIFIED on the emulator; on a phone **BLOCKED** |
| Haptics | IMPLEMENTED BUT NOT VERIFIED, an emulator cannot be felt |
| Screens: small, large, dark, large text | COMPLETED AND VERIFIED |
| Screen reader | IMPLEMENTED BUT NOT VERIFIED with TalkBack |
| Speed, memory and battery on a budget and a mid-range phone | BLOCKED, no phone |

## Before publishing
- [ ] **First: install the release APK on a real phone and see that it starts.**
- [ ] Measure speed and memory again: the numbers in the performance report are from the previous model.
- [ ] Run the device tests on two phones ([how](ANDROID_SETUP_GUIDE.md#test-on-a-phone-or-emulator)) and write the numbers into [PERFORMANCE_REPORT.md](PERFORMANCE_REPORT.md).
- [ ] On each phone: flight mode on, take a photo, analyse it, open history. Feel the haptics. Try the flash. Listen with TalkBack.
- [ ] Have an agriculture expert read the disease texts and look at the "RedSpot" photos.
- [ ] Decide about the CC BY-SA source ([DATASET_LICENSES.md](DATASET_LICENSES.md)).
- [ ] If the chosen model was trained with SPBDD (`build_splits --with-unlicensed`): written permission from its authors. Otherwise use the model without it.
- [ ] Create and back up a signing key.
- [ ] Collect labelled field photos from Karnataka and test on them.
