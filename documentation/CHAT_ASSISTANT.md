# The assistant ("Ask")

Kannada, Hindi and English, by text or voice, without internet.

## How it works
```
text or speech → ChatEngine: which disease? what is asked? → prepared answer in the farmer's language
```
* **It picks answers, it does not write them.** A small language model could invent a pesticide or a dose. Here every sentence is in `ml/chat/knowledge.yaml`; the English texts are the app's sourced disease guide.
* **Understanding is trained:** two linear classifiers on letter groups and words, 220 KB. Trained on 44,000 generated phrases, including Kannada and Hindi in English letters and spelling mistakes (`python -m ml.chat.train`, about a minute).
* It remembers the disease being discussed and knows the last saved photo result. An **uncertain** photo never leads to advice.
* No chemicals and no doses, ever: it points to the KVK and the Kisan Call Centre. A test checks every answer in every language.
* Questions about other crops are refused.

## How well does it understand?
Right means: the intention **and** the disease. Details: `reports/evaluation/chat.md`.

| Questions | Right | |
|---|---|---|
| **Real farmers, second sample** (Kisan Call Centre) | **60 of 70 (86 %)** | scored once, never tuned on. The fair number |
| Real farmers, first sample | 63 of 86 (73 %) at first, 84 after fixes | used for fixing |
| Own questions: English 25, Kannada 22, Hindi 22, mixed 12 | 76 of 81 | written by the developer, used for fixing: too optimistic |

After that score, one rule was added (other crops), which repairs two of the ten mistakes.
The call centre notes are in English or in Hindi with English letters. **No real Kannada-script or Hindi-script questions from farmers have been tested.**

## Voice
Only Android's on-device recogniser (Android 12 and later), so speech never leaves the phone. Whether Kannada is available depends on the phone; if not, the app says so.
**Not tested with a real voice yet.** If Kannada is missing on common phones, AI4Bharat's IndicConformer (MIT licence, 137 MB per language, runs with the ONNX Runtime already in the app) can be packed in.

## On the website
The same files and rules run in the browser (`frontend/src/utils/chat.ts`, button at the bottom right of every page). All 237 test questions get the same answer as in Python.
Voice there uses the **browser's** speech service, which may send the recording to its maker; the chat says so before listening. It needs Chrome or Edge: Brave and Firefox block it. Not tested with a real voice yet.

## Before release
- [ ] A native Kannada speaker and a native Hindi speaker read every text in `knowledge.yaml`. They were translated by an AI.
- [ ] An agriculture expert checks the same texts.
- [ ] Voice test on real phones in all three languages, outdoors.

The training phrases use the question wording of `Omegaindebt/Kisan_Call_Centre_Transcripts` (Hugging Face, no licence stated) only as inspiration; the downloaded questions are not in Git, except the 156 short test questions.
