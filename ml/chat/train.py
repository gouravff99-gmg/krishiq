"""Train the assistant's question classifier and write the app's files. Seconds on a CPU, no GPU.

    python -m ml.chat.train

Reads phrases.yaml and knowledge.yaml, writes {answers.json, model.bin, model.json} for the app and the website,
the Kotlin test fixture and reports/evaluation/chat.md. Test questions never enter training.
"""
from __future__ import annotations

import json
import sys

import numpy as np
import yaml
from sklearn.linear_model import LogisticRegression

from ml.chat.engine import DIM, features, normalise, softmax
from ml.paths import REPORTS, ROOT

HERE, ASSETS = ROOT / "ml/chat", ROOT / "android-app/app/src/main/assets/chat"
WEB = ROOT / "frontend/public/chat"  # the website uses the same files
MIN_ASK, MIN_TOPIC, SURE_TOPIC = 0.35, 0.40, 0.90  # below: "I did not understand" / no disease named
ABOUT_DISEASE = ("what", "cause", "act", "dose")


def load(name: str):
    return yaml.safe_load((HERE / name).read_text(encoding="utf-8"))


CROPS, CANE = ({w for x in load("phrases.yaml")[k] for w in normalise(x).split()} for k in ("other_crops", "sugarcane"))


def typo(s: str, rng: np.random.Generator) -> str:
    """Drop, double or swap one letter: spelling varies and speech input is not perfect."""
    if len(s) < 5:
        return s
    i = int(rng.integers(1, len(s) - 2))
    return (s[:i] + s[i + 1:], s[:i] + s[i] + s[i:], s[:i] + s[i + 1] + s[i] + s[i + 2:])[int(rng.integers(3))]


def training_set() -> list[tuple[str, str, str]]:
    p, rng, rows = load("phrases.yaml"), np.random.default_rng(0), []
    for topic, names in p["topics"].items():
        for ask, by_lang in p["templates"].items():
            for lang, templates in by_lang.items():
                words = names[lang] + (names["en"][:2] if lang != "en" else [])  # English names inside other languages
                rows += [(t.replace("{t}", w), topic, ask) for t in templates for w in words]
    for part in (p["bare"], p["general"]):
        for ask, by_lang in part.items():
            for phrases in by_lang.values():
                for s in phrases:
                    rows += [(s, "none", ask)] * 6
                    if ask in ("insects", "farming"):
                        rows += [(t.format(s), "none", ask) for t in ("{} in sugarcane", "asked about {}", "asking about {} in sugarcane crop", "information about {}", "farmer asked about {} management", "{} management in sugarcane crop", "control of {}", "{} control", "गन्ने में {}", "ಕಬ್ಬಿನಲ್ಲಿ {}", "ganne me {}", "{} ka upchar", "{} ಪರಿಹಾರ")]
    return rows + [(typo(s, rng), t, a) for s, t, a in rows]


def fit(x: np.ndarray, y: list[str]) -> tuple[list[str], np.ndarray, np.ndarray]:
    m = LogisticRegression(C=30, max_iter=120, tol=1e-3, class_weight="balanced").fit(x, y)
    return m.classes_.tolist(), m.coef_, m.intercept_


def quantise(w: np.ndarray) -> tuple[np.ndarray, float]:
    scale = float(np.abs(w).max() / 127)
    return np.round(w / scale).astype(np.int8), scale


def answers_json() -> dict:
    sys.path.insert(0, str(ROOT / "backend"))
    from app.core.disease_info import CONFIRM, DISEASES

    k = load("knowledge.yaml")
    out = {"phrases": k["phrases"], "answers": k["answers"], "diseases": {}}
    for c, texts in k["diseases"].items():
        d = DISEASES[c]
        en = {"name": d["name"], "what": d["summary"], "cause": d["cause"] or "", "act": [s for s in d["steps"] if s != CONFIRM]}
        if c == "dried_leaf":
            en["cause"] = "An old leaf, water stress or a late stage of a disease can be the cause."
        assert len(en["act"]) == len(texts["kn"]["act"]) == len(texts["hi"]["act"]), c  # a translation lost or gained a step
        out["diseases"][c] = {"en": en, **texts}
    return out


def ask(model: dict, text: str) -> tuple[str, float, str, float]:
    f = features(text)
    r = []
    for head in ("ask", "topic"):
        h = model[head]
        p = softmax((h["w"].astype(np.float32) @ f) * h["scale"] + h["bias"])
        r += [h["labels"][int(p.argmax())], float(p.max())]
    return tuple(r)


def understood(text: str, a: str, pa: float, t: str, pt: float) -> tuple[str, str]:
    """(ask, topic) after the limits; the same rule as in ChatEngine.kt."""
    words = set(normalise(text).split())
    if words & CROPS and not words & CANE:
        return "other", "none"
    if pa < MIN_ASK and not (t != "none" and pt >= SURE_TOPIC):
        return "unsure", "none"
    if t != "none" and pt >= SURE_TOPIC and a not in ABOUT_DISEASE:  # a disease is clearly named: talk about the disease
        a = "act"
    return a, t if a in ABOUT_DISEASE and pt >= MIN_TOPIC else "none"


def main() -> None:
    rows = training_set()
    test = [(lang, *q) for lang, qs in load("test_questions.yaml").items() for q in qs]
    unseen = {normalise(q[1]) for q in test}
    rows = [r for r in rows if normalise(r[0]) not in unseen]  # templates can produce a test question by chance
    x = np.stack([features(s) for s, _, _ in rows])
    model = {}
    for head, col in (("topic", 1), ("ask", 2)):
        labels, w, b = fit(x, [r[col] for r in rows])
        q, s = quantise(w)
        model[head] = {"labels": labels, "w": q, "scale": s, "bias": b}
    files = {"model.bin": model["topic"]["w"].tobytes() + model["ask"]["w"].tobytes()}
    meta = {"dim": DIM, "min_ask": MIN_ASK, "min_topic": MIN_TOPIC, "sure_topic": SURE_TOPIC, "about_disease": ABOUT_DISEASE, "other_crops": sorted(CROPS), "sugarcane": sorted(CANE),
            **{h: {"labels": model[h]["labels"], "scale": model[h]["scale"], "bias": [round(float(v), 6) for v in model[h]["bias"]]} for h in ("topic", "ask")}}
    files["model.json"] = json.dumps(meta, ensure_ascii=False).encode()
    files["answers.json"] = json.dumps(answers_json(), ensure_ascii=False, indent=1).encode()
    for folder in (ASSETS, WEB):
        folder.mkdir(parents=True, exist_ok=True)
        for name, data in files.items():
            (folder / name).write_bytes(data)

    fixture, wrong, lines = [], [], []
    for lang, s, topic, want in test:
        a, pa, t, pt = ask(model, s)
        got = understood(s, a, pa, t, pt)
        fixture.append({"text": s, "ask": got[0], "topic": got[1], "p": [round(pa, 4), round(pt, 4)]})
        if got[0] not in want.split("|") or got[1] not in topic.split("|"):
            wrong.append((lang, s, f"{want}/{topic}", f"{got[0]}/{got[1]}", round(pa, 2), round(pt, 2)))
    for lang in ("en", "kn", "hi", "rom", "farmers", "farmers_final"):
        n = sum(q[0] == lang for q in test)
        lines.append(f"| {lang} | {n} | {n - sum(w[0] == lang for w in wrong)} |")
    (ROOT / "android-app/app/src/test/resources/chat.json").write_text(json.dumps(fixture, ensure_ascii=False), encoding="utf-8", newline="\n")
    report = "\n".join(["# Chat assistant: understanding", "", f"{len(rows)} training phrases, {len(test)} separate test questions.", "",
                        "| Language | Questions | Intent and disease both right |", "|---|---|---|", *lines, "", "## Wrong", "",
                        *(f"* `{w[0]}` {w[1]} — wanted {w[2]}, got {w[3]} ({w[4]}, {w[5]})" for w in wrong)]) + "\n"
    (REPORTS / "evaluation/chat.md").write_text(report, encoding="utf-8", newline="\n")
    sys.stdout.reconfigure(encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
