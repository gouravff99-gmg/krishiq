# Tests and release gates

## State on 31 December 2026: V2 is NOT READY
| Gate | State |
|---|---|
| Photo counts audited | ✅ [V2_DATASET_AUDIT.md](V2_DATASET_AUDIT.md) |
| No leakage between training and tests | ✅ checked by script; the internal test still shows the training fields |
| Licences settled | ❌ Bandal, maize spots ([V2_DATA_PROVENANCE.md](V2_DATA_PROVENANCE.md)) |
| Disease list defensible | ⚠️ from literature, no pathologist yet ([V2_TAXONOMY.md](V2_TAXONOMY.md)) |
| Important labels checked by experts | ❌ 0 photos |
| Tests on independent farms | ⏳ run after training |
| Karnataka field test | ⚠️ healthy or diseased: measured for V1, 94 % and 97 % right on 952 leaves from one place. ❌ named diseases, other districts |
| Weak conditions fixed or left out | ❌ six come from one source; mosaic 11 % on another farm |
| Unknown and unsuitable photos | ⚠️ other plants yes; wrong plant part is not noticed |
| Red rot wording | ✅ server and website; ❌ Android, at its next text export |
| API unchanged for old clients | ✅ one new optional field, `guidance.confirmation` |
| Backend and model tests | ✅ see below |
| Website tests | ✅ see below |
| Android tests | ❌ not run for V2 |
| Going back to V1 | ✅ tried on 8 photos |

One ❌ is enough to keep V2 back. A new model also has to pass the written rule in `ml/evaluation/replace.py`, and then do better on the Jember photos, which stay unseen until one model has been chosen.

## What the tests cover
| Command | Covers | Does not cover |
|---|---|---|
| `python -m pytest ml/tests` | data split, copies, losses, calibration, release rules, expert answers | whether a model is good |
| `cd backend && python -m pytest` | answers, limits, bad files, wording, with a small stand-in model | the real model |
| `cd frontend && npx vitest run` | what the pages show | real browsers, real server |
| Android unit and device tests | the app with the real model | V2 |

## Changing or adding a condition
A condition enters the list only when: a photo can show it · experts named the photos · it comes from three or more farms · a model trained without one farm still finds it there · about 90 % of its confident answers on other farms are right.
Eye spot failed the fourth point: 2 of 628.

## Photos of a screen
Simulated only so far. Real test, about two hours:
1. `python -m ml.evaluation.screen_test make` writes 60 held-out photos and a page that shows them.
2. Show them on a laptop, a tablet and a phone. Photograph them with **two other phones**, at two distances, straight and from an angle, bright and dimmed, once with a lamp reflected.
3. Send the pictures once as original files, once through a messenger that compresses them.
4. `python -m ml.evaluation.screen_test score <folder> --device "laptop, full brightness"` for each folder.
5. Report the numbers on their own, never mixed with normal photos.

A photographed screen belongs to the same group as its original. If an original ever trains, all its screen photos leave the test.

## Release, when every gate is green
1. New bundle with its own version number. V1 stays in `models/archive`.
2. Compare server and phone on the same 50 photos.
3. Give it to a few growers and one expert first, for two weeks.
4. Go back to V1 when confident wrong answers rise, or when an expert finds a harmful mistake. How: [V2_PROGRAMME.md](V2_PROGRAMME.md#going-back-to-v1).
