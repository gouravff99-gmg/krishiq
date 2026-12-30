# Android setup guide

## Install on a phone
Needs Android 9 or newer and a 64-bit (or 32-bit ARM) phone.
1. Copy `android-app/app/build/outputs/apk/release/app-release.apk` to the phone, or connect the phone with USB debugging on.
2. Open the file and allow installing from this source, or run `adb install -r app-release.apk`.

If an older KRISHIQ with another signature is installed, Android refuses the update. Uninstalling it first **deletes its saved results**.

## Build
Needs Android Studio (its JDK is used) and Android SDK 37. The trained model must exist in `models/edge/v1.2.0/`; it is not in Git.
See [TRAINING_GUIDE.md](TRAINING_GUIDE.md) if it is missing.

PowerShell, in `android-app/`:
```
$env:JAVA_HOME = "C:\Program Files\Android\Android Studio\jbr"
$env:ANDROID_HOME = "$env:LOCALAPPDATA\Android\Sdk"
.\gradlew.bat testDebugUnitTest assembleDebug assembleRelease
```

## Test on a phone or emulator
```
python scripts/deployment/make_android_fixtures.py --photos      # once: real held-out photos and expected answers
cd android-app
.\gradlew.bat installDebug installDebugAndroidTest
adb shell am instrument -w com.krishiq.edge.test/androidx.test.runner.AndroidJUnitRunner
```
Use `adb shell am instrument` rather than `connectedDebugAndroidTest`: the latter uninstalls the app afterwards, including saved results.
The tests delete only the results they create.

`DeviceTest` also prints the benchmark of that phone. `JourneyTest` saves screenshots; fetch them with
`adb pull /sdcard/Android/data/com.krishiq.edge/files/shots`.

## Sign for publishing
Without a keystore, the release APK is signed with Android's debug key. It installs, but **must not be published**: nobody could update it safely.
1. Create a key once and back it up. If it is lost, the app can never be updated again.
   ```
   keytool -genkeypair -v -keystore krishiq.jks -alias krishiq -keyalg RSA -keysize 4096 -validity 10000
   ```
2. Create `android-app/keystore.properties` (ignored by Git), then build again:
   ```
   storeFile=krishiq.jks
   storePassword=…
   keyAlias=krishiq
   keyPassword=…
   ```

## Use another model
Export it as a new version, change the folder in `assets.srcDir(...)` in `app/build.gradle.kts`, regenerate the test photos and run the tests.
The app checks the format number and the SHA-256 sums and refuses a bundle that does not fit.
