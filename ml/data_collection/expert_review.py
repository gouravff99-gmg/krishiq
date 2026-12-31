"""Let a plant pathologist name what is on our photos, without a server and without our guesses in view.

    python -m ml.data_collection.expert_review make pandavapura      # also: doubtful, eye_spot, red_rot   [--limit 50]
    python -m ml.data_collection.expert_review read review_P1.csv    # add the returned answers

`make` writes a folder dataset/processed/review/<set>/ with the photos, review.html (opens in any browser, works offline, keeps answers
in the browser, saves a CSV) and sheet.csv for those who prefer a spreadsheet. Give the whole folder to the expert.
`read` checks the answers and adds them to dataset/annotations/expert_decisions.csv. The original labels are never changed: a label
only counts as confirmed for training when somebody decides so with this file in hand.

* No model answer is shown, because it would pull the expert's judgement towards it.
* "Cannot tell" is always a valid answer. A disease is only stored as confirmed with a plant part and at least one condition.
* The reviewer is a code such as P1. Names and contacts stay in dataset/annotations/reviewers.csv, which Git ignores.
"""
from __future__ import annotations

import argparse
import csv
import html
import json
import shutil
from datetime import datetime
from pathlib import Path

import cv2
import pandas as pd

from ml.data_preprocessing.pandavapura import HOME
from ml.paths import DATASET, METADATA, PROCESSED, REPORTS, ROOT

OUT, DECISIONS = PROCESSED / "review", DATASET / "annotations/expert_decisions.csv"
LONG_SIDE = 1280
OUTCOMES = {"confirmed": "I can name it from this photo", "suspected": "Signs fit, but this photo is not proof", "insufficient": "Cannot tell from this photo",
            "not_usable": "Not usable (blurred, no sugarcane)"}
PARTS = ["leaf", "split stalk", "outside of stalk", "shoot tip or whip", "spindle or top leaves", "whole plant or clump", "root or sett", "other or unclear"]
CONDITIONS = ["healthy", "red rot", "rust", "brown spot", "ring spot", "eye spot", "red stripe", "leaf scald", "yellow leaf disease", "mosaic", "banded chlorosis",
              "grassy shoot", "smut", "pokkah boeng", "sett rot", "wilt", "dried by age or drought", "lack of nutrients", "insect or mite damage", "other (write it in the note)"]
SEVERITY = ["", "light", "medium", "heavy"]
FIELDS = ["image_id", "original_label", "outcome", "conditions", "plant_part", "severity", "note", "reviewer", "reviewed_at"]


def photos(name: str) -> pd.DataFrame:
    """image_id, original_label, file. One photo per scene comes first, so an unfinished review still covers the most plants."""
    m = pd.read_csv(METADATA / "inventory_manifest_v7.csv", low_memory=False)
    if name == "pandavapura":
        d = m[(m.source == "mandya_leaf_stalk_2026") & (m.original_label == "DISEASED LEAF")]
        d = d.assign(file=[HOME / "extracted_all" / k for k in d.key], shown="diseased (growers)")
    else:
        d = {"doubtful": m[m.status == "label in doubt"], "eye_spot": m[m.condition.isin(["eye_spot", "ring_spot"]) & (m.status == "usable")],
             "red_rot": m[(m.condition == "red_rot") & (m.status == "usable")]}[name]
        d = d.assign(file=[ROOT / k for k in d.key], shown=d.original_label)
    d = d.sample(frac=1, random_state=0)
    return d.assign(turn=d.groupby("scene").cumcount()).sort_values("turn", kind="stable").rename(columns={"original_label": "raw_label", "shown": "original_label"})


PAGE = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>KRISHIQ photo review</title>
<style>body{font:16px/1.5 system-ui,sans-serif;margin:0;background:#f4f6f1;color:#1c2a1e}main{max-width:1100px;margin:auto;padding:16px;display:grid;gap:16px}
@media(min-width:900px){main{grid-template-columns:3fr 2fr}}img{width:100%;max-height:80vh;object-fit:contain;background:#dfe5da;border-radius:8px}
fieldset{border:1px solid #b9c5b3;border-radius:8px;margin:0 0 12px}legend{font-weight:600}label{display:block;padding:4px 0}.two{columns:2}
input[type=text],textarea,select{width:100%;font:inherit;padding:6px;box-sizing:border-box}button{font:inherit;padding:10px 16px;border-radius:8px;border:1px solid #2f5d34;background:#fff}
button.main{background:#2f5d34;color:#fff}header{padding:12px 16px;background:#fff;border-bottom:1px solid #b9c5b3}#problem{color:#9a2a1a;min-height:1.5em}</style>
<header><strong>KRISHIQ photo review: __NAME__</strong> · <span id="count" aria-live="polite"></span><br>
Please judge only what this photo shows. "Cannot tell" helps us as much as a name. Several conditions may be ticked. Answers stay in this browser until you save the file.</header>
<main><div><a id="full" target="_blank"><img id="photo" alt="Sugarcane photo to be judged"></a><p id="about"></p></div><form id="form">
<label>Your code (for example P1)<input type="text" id="reviewer" required maxlength="20"></label>
<fieldset><legend>Your judgement</legend>__OUTCOMES__</fieldset><fieldset><legend>What is on it?</legend><div class="two">__CONDITIONS__</div></fieldset>
<label>Plant part<select id="part"><option value="">choose</option>__PARTS__</select></label><label>Severity, if clear<select id="severity">__SEVERITY__</select></label>
<label>Note<textarea id="note" rows="2" maxlength="500"></textarea></label><p id="problem" role="alert"></p>
<button type="button" id="back">Back</button> <button class="main">Save and next</button> <button type="button" id="file">Download answers (CSV)</button></form></main>
<script>const P=__PHOTOS__,KEY="krishiq-review-__NAME__",F=__FIELDS__,$=i=>document.getElementById(i);let A=JSON.parse(localStorage.getItem(KEY)||"{}"),n=Math.max(0,P.findIndex(p=>!A[p[0]]));
function show(){const [id,label]=P[n],a=A[id]||{};$("photo").src=$("full").href="photos/"+id+".jpg";$("about").textContent=id+" · label so far: "+label;
$("count").textContent="photo "+(n+1)+" of "+P.length+", "+Object.keys(A).length+" answered";
document.querySelectorAll("[name=outcome]").forEach(e=>e.checked=e.value===a.outcome);const c=(a.conditions||"").split(";");document.querySelectorAll("[name=condition]").forEach(e=>e.checked=c.includes(e.value));
$("part").value=a.plant_part||"";$("severity").value=a.severity||"";$("note").value=a.note||"";$("reviewer").value=a.reviewer||$("reviewer").value||localStorage.getItem(KEY+"-who")||"";$("problem").textContent=""}
$("form").onsubmit=e=>{e.preventDefault();const o=document.querySelector("[name=outcome]:checked"),c=[...document.querySelectorAll("[name=condition]:checked")].map(e=>e.value);
const bad=!$("reviewer").value.trim()?"Please enter your code.":!o?"Please choose a judgement.":["confirmed","suspected"].includes(o.value)&&(!c.length||!$("part").value)?"Please tick what you see and choose the plant part.":"";
if(bad){$("problem").textContent=bad;return}const [id,label]=P[n];A[id]={image_id:id,original_label:label,outcome:o.value,conditions:c.join(";"),plant_part:$("part").value,severity:$("severity").value,note:$("note").value.trim(),reviewer:$("reviewer").value.trim(),reviewed_at:new Date().toISOString()};
localStorage.setItem(KEY,JSON.stringify(A));localStorage.setItem(KEY+"-who",$("reviewer").value.trim());if(n<P.length-1)n++;show()};
$("back").onclick=()=>{if(n)n--;show()};
window.toCsv=()=>[F.join(","),...P.filter(p=>A[p[0]]).map(p=>F.map(f=>'"'+String(A[p[0]][f]||"").replace(/"/g,'""')+'"').join(","))].join("\\r\\n");
$("file").onclick=()=>{const a=document.createElement("a");a.href=URL.createObjectURL(new Blob(["\\ufeff"+toCsv()],{type:"text/csv"}));a.download="review___NAME___"+($("reviewer").value.trim()||"unnamed")+".csv";a.click()};show()</script></html>"""


def make(name: str, limit: int | None) -> Path:
    d = photos(name).head(limit) if limit else photos(name)
    folder = OUT / name
    (folder / "photos").mkdir(parents=True, exist_ok=True)
    for r in d.itertuples():
        to = folder / "photos" / f"{r.image_id}.jpg"
        if not to.exists():
            img = cv2.imread(str(r.file), cv2.IMREAD_COLOR)
            if img is None:
                raise SystemExit(f"cannot open {r.file}")
            k = min(1.0, LONG_SIDE / max(img.shape))
            cv2.imwrite(str(to), cv2.resize(img, None, fx=k, fy=k, interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 88])
    options = lambda xs: "".join(f'<option value="{x}">{x or "not judged"}</option>' for x in xs)  # noqa: E731
    page = PAGE
    for mark, text in {"__OUTCOMES__": "".join(f'<label><input type="radio" name="outcome" value="{k}"> {v}</label>' for k, v in OUTCOMES.items()),
                       "__CONDITIONS__": "".join(f'<label><input type="checkbox" name="condition" value="{c}"> {c}</label>' for c in CONDITIONS),
                       "__PARTS__": options(PARTS), "__SEVERITY__": options(SEVERITY), "__FIELDS__": json.dumps(FIELDS), "__NAME__": html.escape(name),
                       "__PHOTOS__": json.dumps([[r.image_id, r.original_label] for r in d.itertuples()]).replace("</", "<\\/")}.items():
        page = page.replace(mark, text)
    (folder / "review.html").write_text(page, encoding="utf-8")
    d.reindex(columns=FIELDS).to_csv(folder / "sheet.csv", index=False)
    print(f"{len(d)} photos -> {folder}")
    return folder


def check(d: pd.DataFrame, known: set[str]) -> list[str]:
    """Reasons to refuse a returned file. An empty list means it is fine."""
    if list(d.columns) != FIELDS:
        return [f"columns must be {', '.join(FIELDS)}"]
    named = d.outcome.isin(["confirmed", "suspected"])
    conditions = d.conditions.str.split(";").explode()
    problems = {"unknown photo": ~d.image_id.isin(known), "judgement not allowed": ~d.outcome.isin(OUTCOMES), "reviewer code missing": d.reviewer.str.strip() == "",
                "condition or plant part missing": named & ((d.conditions == "") | ~d.plant_part.isin(PARTS)), "photo judged twice in this file": d.image_id.duplicated(),
                "condition not in the list": d.index.isin(conditions[~conditions.isin([*CONDITIONS, ""])].index), "healthy and sick at once": d.conditions.str.contains("healthy;|;healthy")}
    return [f"{text}: {', '.join(d.image_id[bad].head(5))}" for text, bad in problems.items() if bad.any()]


def agreement(d: pd.DataFrame) -> str:
    """Two experts on the same photos: how often do they give the same conditions?"""
    pairs = d.assign(answer=d.conditions.str.split(";").map(sorted).str.join(";") + "|" + d.outcome.isin(["insufficient", "not_usable"]).astype(str)).groupby("image_id").answer
    twice = pairs.nunique()[pairs.size() > 1]
    return f"{len(twice)} photos judged by more than one expert, {(twice == 1).mean():.0%} the same" if len(twice) else "no photo judged twice yet: agreement unknown"


def read(file: Path) -> None:
    d = pd.read_csv(file, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    d = d[d.outcome != ""].reset_index(drop=True) if "outcome" in d else d  # rows of the spreadsheet nobody filled in
    problems = check(d, set(pd.read_csv(METADATA / "inventory_manifest_v7.csv", usecols=["image_id"]).image_id))
    if problems or d.empty:
        raise SystemExit("not added:\n" + "\n".join(problems or ["no answers in the file"]))
    if DECISIONS.exists():
        shutil.copy(DECISIONS, DECISIONS.with_suffix(".bak"))
        d = pd.concat([pd.read_csv(DECISIONS, dtype=str, keep_default_na=False), d]).drop_duplicates(["image_id", "reviewer"], keep="last")
    d.to_csv(DECISIONS, index=False, quoting=csv.QUOTE_ALL)
    text = f"{len(d)} judgements on {d.image_id.nunique()} photos by {d.reviewer.nunique()} experts\n{d.outcome.value_counts().to_string()}\n{agreement(d)}\n"
    (REPORTS / "dataset/expert_review.md").write_text(f"# Expert review, {datetime.now():%d %B %Y}\n\n```\n{text}```\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("step", choices=("make", "read"))
    ap.add_argument("what")
    ap.add_argument("--limit", type=int)
    a = ap.parse_args()
    make(a.what, a.limit) if a.step == "make" else read(Path(a.what))
