# Security and privacy

| Topic | What the app does | Checked by |
|---|---|---|
| Internet | **No internet permission.** Android itself blocks every connection, also from libraries | `appCannotUseTheInternet` |
| Permissions | Camera, asked for when the camera is opened, and microphone, asked for when the microphone button is first pressed. The system photo picker hands over single photos, so no storage permission | same test |
| Voice questions | only Android's **on-device** recogniser is used (`createOnDeviceSpeechRecognizer`, Android 12 and later). The ordinary one may send speech to a server, so there is no fallback to it. The app stores no recording | code (`chat/Speech.kt`) |
| Reading aloud | only installed voices that Android marks as working without internet (`isNetworkConnectionRequired`). The text goes to the phone's text-to-speech app, which is a separate app | code (`chat/Speaker.kt`), `SpeakerTest` in airplane mode |
| Chat | answered on the phone, kept in memory only | code (`AppViewModel.messages`) |
| Location, account, analytics, API keys | none | same test, code review |
| Saved photos | in the app's private folder, long side below 2048 px, written anew without the original's metadata such as GPS | code (`History.save`) |
| Backups | off (`allowBackup=false`, `data_extraction_rules.xml`) | manifest |
| Deleting | one result, or all, removes the database row and the photo file. Uninstalling removes everything | `historySurvivesReopeningAndDeletesEverything`, `JourneyTest` |
| Not saving | *Settings → Save results* off | |
| Camera files | temporary, deleted as soon as the photo is opened | code (`AppViewModel.open`) |
| Hostile or damaged photos | decoded by Android's `ImageDecoder` at reduced size, so a huge picture cannot fill the memory; errors end as "could not be opened" | `damagedAndForeignFilesAreRefused` |
| Changed model files | SHA-256 of every file the engine reads is checked at each start | `modelProblemsAreToldApart` |

## Limits
* Saved photos are protected by Android's app isolation and device encryption, not by extra encryption of our own.
* The checksums detect damage. Whoever can rebuild the APK can also change them; the APK signature protects against that.
* The web version (`backend/`) is a separate development tool. It receives photos over HTTP and has no login; do not put it on the internet.
