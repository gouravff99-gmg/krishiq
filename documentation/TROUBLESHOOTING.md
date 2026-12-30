# Troubleshooting

## App
| Problem | Cause and fix |
|---|---|
| "Model files are missing" or "damaged" | Built without, or with a changed, `models/edge/v1.2.0`. Run `export_edge.py`, or `--text-only` after editing disease texts, and rebuild |
| "Not enough free memory" | Close other apps and tap *Try again* |
| Always "Photo not usable" | Follow the hint shown. The limits are in `preprocessing.json` of the bundle |
| "Not recognised as sugarcane" for real sugarcane | Fill the picture with one leaf. Fewer than 1 in 100 real photos from other farms were refused in tests |
| No vibration | *Settings → Vibration feedback*, and the phone's own touch feedback |
| The camera never asks for permission | Refused twice: Android stops asking. The app then offers the phone settings |
| "App not installed" on update | Different signature, see [ANDROID_SETUP_GUIDE.md](ANDROID_SETUP_GUIDE.md) |

## Build
| Problem | Fix |
|---|---|
| `JAVA_HOME is not set` | Use the JDK of Android Studio, see the setup guide |
| Hundreds of "Unresolved reference" errors after an interrupted build | Broken compiler cache: delete `android-app/app/build/kotlin` and build again |
| The emulator takes minutes to start, or the build crashes | Too little memory (16 GB laptop). Do not run Gradle and the emulator together: `gradlew --stop` first |
| The release APK crashes at start on an Intel emulator | The emulator's ARM translation. Build with `gradlew assembleRelease -Pemulator` for the emulator, and without it for phones |
| Device tests: file `photos/expected.json` not found | Run `make_android_fixtures.py --photos` |

## Python and web
See the table in [README.md](../README.md#troubleshooting).
