# Interface

Kotlin and Jetpack Compose with Material 3. Everything shared is in `ui/Common.kt`.

## Look
* **Colour:** deep forest green, warm off-white, white cards, amber and red only for states; the same palette as the web app. A dark theme exists; the default follows the phone.
* **Type:** the phone's own font in the Material type scale, so it follows the phone's text size.
* **Space and shape:** 20 dp page margin, 16 dp between blocks, corners of 10, 16 and 24 dp, no shadows or gradients on surfaces.
* **Buttons:** at least 56 dp high. All other touch targets are at least 48 dp.
* **States never depend on colour alone:** each has its own icon and words.
* **Large screens:** content stays at most 640 dp wide, and from 600 dp the tab bar becomes a rail at the side. The camera has a landscape layout.

## Screens
Splash (until the settings are read) · welcome (3 pages, once) · home · camera · photo check and analysis · result · full-screen photo ·
history · disease list and pages · model · performance · settings · about and privacy.

## Haptics
One short pulse per event, never repeated. Android's own touch-feedback setting still applies, and *Settings → Vibration feedback* turns it off.

| Event | Pulse |
|---|---|
| Button, link, expand, start of analysis | context click |
| Tab, choice, flash, camera switch, photo chosen, focus found | segment tick |
| Switch | toggle on / off |
| Photo taken, reliable result, deletion confirmed | confirm |
| Uncertain, not sugarcane | long press |
| Unusable photo, camera or analysis error | reject |

Android 9 and 10 do not know confirm and reject; AndroidX substitutes similar pulses.

## Motion
| Where | What |
|---|---|
| Between screens | short slide and fade (260 ms): forward from the right, back from the left; tabs only fade |
| Buttons | shrink to 97 % while pressed |
| Analysis | a band of light over the photo and an indeterminate bar. The model reports no progress, so none is shown |
| Result | blocks appear one after another and the confidence bar fills, once per result |
| Photo and heatmap | cross-fade |
| History | rows move when one is deleted |

*Settings → Reduce motion*, or Android's "Remove animations", turns all of this off. The analysis then shows plain text.

## Rules for results
* The words "Most likely, not confirmed" stand above every uncertain name, and no treatment advice follows.
* Probabilities are rounded down and never shown as 100 %.
* The limit and the test accuracy are only shown if the result came from the installed model version.

## Not included
Kannada and Hindi (the interface text is ready for translation), sharing or exporting results, tablet-specific layouts beyond the ones above.
