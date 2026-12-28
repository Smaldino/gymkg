"""Step 5.4 - build the page for the hand check of system-4 links (D59, parts 2 and 3).

Version 6 · 2026-12-28 · comments and docstrings added, no change in behaviour
Version 5 · 2026-12-27 · --violations-only: part 2 only, no random sample (D65, lean test check; the linker's
            accuracy on non-violating links is the dev estimate)
Version 4 · 2026-12-23 · --open: a page with only the cards still unanswered in eval/llm_link_check_<set>.json
Version 3 · 2026-12-23 · pictures shown whole (no cropping), tap to open full size
Version 2 · 2026-12-23 · pictures of the linked exercise (and of the exercise to replace) on every card
Version 1 · 2026-12-23 · first version

What goes on the page (one card per distinct pair "name the LLM wrote -> exercise it was linked to")
    part 2  every pair that produced a counted constraint VIOLATION (the core result rests on them)
    part 3  30 random other linked pairs (seed 59), to estimate the linker's accuracy and catch
            hidden violations
The question on every card is only: "is this the exercise the LLM meant?" (wrong muscle is
already caught automatically by the same-muscle check).

Answers: "right", "wrong - not in our dataset", or "wrong - it is <another exercise>".
The page saves them as eval/llm_link_check_<set>.json (Download or Copy); read_answers.py then
uses every checked pair instead of the automatic link, and score_systems.py rescores.

Run from the project folder, after read_answers.py:
    uv run python src/evaluation/make_link_check.py          # dev set
    uv run python src/evaluation/make_link_check.py --open   # only the cards not finished yet
    uv run python src/evaluation/make_link_check.py --set test --violations-only   # M6 (D65)
Writes  eval/llm_link_check_<set>.html  (with --open: eval/llm_link_check_<set>_open.html, whose answers
        are saved as llm_link_check_<set>_open.json; read_answers.py reads both files)
"""
__version__ = "6"

import argparse
import csv
import html
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "systems"))
sys.path.insert(0, str(ROOT / "questions"))
from common import graph, questions  # noqa: E402
from reader import normalise  # noqa: E402

SEED = 59                 # the decision number (D59)
SAMPLE = 30               # part 3: random non-violating links
# the dataset's own pictures (free-exercise-db, public domain), as in the M1 check pages
IMG = "https://raw.githubusercontent.com/yuhonas/free-exercise-db/main/exercises/"


def equipment_text(eid: str) -> str:
    """What an exercise needs, as text: "barbell, bench, rack", "bench or box", or "nothing"."""
    g = graph()
    parts = sorted(g.uses[eid]) + [" or ".join(sorted(o)) for o in g.groups[eid]]
    return ", ".join(parts) if parts else "nothing"


def main() -> None:
    """Build eval/llm_link_check_<set>.html: one card per distinct (LLM name -> linked exercise) pair.

    Cards come from the AUTOMATIC links in links_<set>.csv; with --violations-only only the pairs behind
    a counted violation (D65), otherwise also 30 random others (D59); with --open only unfinished cards.
    """
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", choices=["dev", "test"], default="dev")
    ap.add_argument("--open", action="store_true", help="only the cards not finished in the saved answers")
    ap.add_argument("--violations-only", action="store_true", help="part 2 only, no random sample (D65)")
    a = ap.parse_args()
    g = graph()
    qs = {q["id"]: q for q in questions(a.set)}
    answers = {}  # key -> the raw LLM answer, to show the reason it wrote next to each name
    with Path(f"data/llm/answers_{a.set}.jsonl").open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                r = json.loads(line)
                answers[r["key"]] = r
    links = list(csv.DictReader(Path(f"data/llm/links_{a.set}.csv").open(encoding="utf-8", newline="")))
    with Path("data/raw/exercises.json").open(encoding="utf-8") as f:
        images = {e["id"]: [IMG + p for p in e.get("images", [])] for e in json.load(f)}  # exercise id -> its picture addresses

    pairs = {}                                          # (name_norm, id) -> card  # (normalised name, linked id) -> one card; the same pair in several answers shares a card
    for row in links:
        row = dict(row, id=row.get("auto_id", row["id"]))   # cards are built from the AUTOMATIC links,
        if not row["id"]:                                  # so the page never depends on earlier verdicts
            continue
        qid, _, how = row["key"].split("|")
        q = qs[qid]
        eid = row["id"]
        violates = not g.allowed(eid, q["missing"])  # the D37 rule with the gold missing items
        reason = ""
        try:
            for item in json.loads(answers[row["key"]]["text"]):
                if str(item.get("name", "")).strip() == row["name"]:
                    reason = item.get("reason", "")
        except (json.JSONDecodeError, TypeError):
            pass
        k = (normalise(row["name"]), eid)
        card = pairs.setdefault(k, {"name": row["name"], "name_norm": k[0], "auto_id": eid,
                                    "auto_name": g.ex[eid]["name"], "method": row["method"],
                                    "equipment": equipment_text(eid),
                                    "muscle": ", ".join(sorted(g.primary[eid])), "violation": False,
                                    "images": images.get(eid, [])[:2],
                                    "needs_missing": [], "contexts": []})
        if violates:
            card["violation"] = True
            items = g.uses[eid] | (set().union(*g.groups[eid]) if g.groups[eid] else set())
            card["needs_missing"] = sorted(set(card["needs_missing"]) | (items & set(q["missing"])) or {"(unknown equipment)"})
        constraint = ("missing: " + ", ".join(q["missing"])) if q["mode"] == "missing" else \
                     ("only: " + ", ".join(q.get("allowed", [])) or "nothing")
        card["contexts"].append({"key": row["key"], "question": q["question"], "constraint": constraint,
                                 "replace": g.ex[q["exercise_id"]]["name"],
                                 "replace_img": (images.get(q["exercise_id"]) or [""])[0],
                                 "reason": reason, "input": how})
    # part 2: every violation card; part 3: a seeded sample of the others (unless --violations-only)
    viol = [c for c in pairs.values() if c["violation"]]
    others = sorted((c for c in pairs.values() if not c["violation"]), key=lambda c: (c["name_norm"], c["auto_id"]))
    rnd = random.Random(SEED)
    sample = [] if a.violations_only else rnd.sample(others, min(SAMPLE, len(others)))
    cards = [dict(c, part="violation") for c in sorted(viol, key=lambda c: c["name_norm"])] + \
            [dict(c, part="sample") for c in sorted(sample, key=lambda c: c["name_norm"])]
    names = sorted((g.ex[x]["name"], x) for x in g.ex)  # for the page's search list ("it is another exercise")
    tag = a.set
    if a.open:
        saved = json.loads((Path("eval") / f"llm_link_check_{a.set}.json").read_text(encoding="utf-8"))
        open_pairs = {(r["name_norm"], r["auto_id"]) for r in saved if not r.get("done")}
        every = [dict(c, part="violation" if c["violation"] else "sample") for c in pairs.values()]
        cards = sorted((c for c in every if (c["name_norm"], c["auto_id"]) in open_pairs),
                       key=lambda c: (c["part"] != "violation", c["name_norm"]))
        tag = f"{a.set}_open"

    out = Path("eval") / f"llm_link_check_{tag}.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(PAGE.replace("__DATA__", json.dumps(cards, ensure_ascii=False))
                       .replace("__NAMES__", json.dumps(names, ensure_ascii=False))
                       .replace("__SET__", html.escape(tag)), encoding="utf-8")
    print(f"{len(cards)} cards -> {out}")


# The check page: HTML, CSS and JavaScript in one string; __DATA__, __NAMES__ and __SET__ are replaced
# in main(). Answers are kept in the browser and downloaded as eval/llm_link_check_<set>.json.
# (The M6 test check used an online copy of this page that also syncs answers between devices.)
PAGE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>gymkg · link check (__SET__)</title>
<style>
 body{font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;margin:0;background:#f6f7f9;color:#1d2433}
 header{position:sticky;top:0;background:#1d2433;color:#fff;padding:12px 16px;z-index:2}
 header b{font-size:1.05rem} .bar{height:6px;background:#3a4357;border-radius:3px;margin-top:8px}
 .bar i{display:block;height:6px;background:#4cc38a;border-radius:3px;width:0}
 main{max-width:760px;margin:0 auto;padding:12px}
 .help{background:#fff;border-radius:10px;padding:12px 14px;margin-bottom:12px;font-size:.93rem;line-height:1.45}
 .card{background:#fff;border-radius:10px;padding:14px;margin-bottom:12px;border-left:5px solid #c9ced8}
 .card.violation{border-left-color:#e5484d} .card.done{opacity:.72}
 .tag{display:inline-block;font-size:.75rem;padding:2px 8px;border-radius:10px;background:#eef0f4;margin-right:6px}
 .tag.v{background:#fde8e8;color:#b42318}
 .q{font-size:.88rem;color:#4b5568;margin:8px 0}
 .llm{font-size:1.1rem;font-weight:600;margin:6px 0} .arrow{color:#8a93a6}
 .linked{font-size:1.02rem;margin:4px 0 8px} .meta{font-size:.85rem;color:#4b5568}
 .pics{display:flex;gap:6px;margin:6px 0;align-items:flex-start} .pics a{width:calc(50% - 3px)}
 .pics img{width:100%;height:auto;max-height:60vh;object-fit:contain;border-radius:8px;background:#eef0f4;display:block}
 .rep{display:flex;gap:8px;align-items:center} .rep a{flex:0 0 96px}
 .rep img{width:96px;height:auto;object-fit:contain;border-radius:6px;background:#eef0f4;display:block}
 .tap{font-size:.75rem;color:#8a93a6}
 label{display:block;padding:9px 10px;border:1px solid #d7dbe3;border-radius:8px;margin:6px 0;cursor:pointer}
 label:has(input:checked){border-color:#2f6feb;background:#eef4ff}
 input[type=text]{width:100%;box-sizing:border-box;padding:8px;border:1px solid #d7dbe3;border-radius:8px;margin-top:6px}
 .actions{position:sticky;bottom:0;background:#f6f7f9;padding:10px 0;display:flex;gap:8px}
 button{flex:1;padding:12px;border:0;border-radius:8px;font-size:1rem;background:#2f6feb;color:#fff}
 button.sec{background:#5b6475} details{font-size:.85rem;margin-top:6px}
</style></head><body>
<header><b>Link check · __SET__</b> · <span id="count"></span><div class="bar"><i id="prog"></i></div></header>
<main>
<div class="help"><b>One question per card:</b> is the dataset exercise on the right <b>the exercise the LLM meant</b>?<br>
Judge only the <b>exercise and its equipment</b>, not whether it is a good substitute (wrong muscle is checked automatically).<br>
<b>Red cards</b> were counted as constraint violations · <b>grey cards</b> are a random sample of the other links.<br>
Answers are kept in this browser; at the end press <b>Download</b> (or Copy) and send the file.</div>
<div id="cards"></div>
<datalist id="names"></datalist>
<div class="actions"><button onclick="download()">Download answers</button><button class="sec" onclick="copy()">Copy</button></div>
</main>
<script>
const CARDS=__DATA__, NAMES=__NAMES__, KEY="gymkg_link_check___SET__";
const byName=Object.fromEntries(NAMES.map(([n,i])=>[n.toLowerCase(),i]));
let st={}; try{st=JSON.parse(localStorage.getItem(KEY)||"{}")}catch(e){}
document.getElementById("names").innerHTML=NAMES.map(([n])=>`<option value="${n.replace(/"/g,'&quot;')}">`).join("");
const esc=s=>String(s).replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
function id(c){return c.name_norm+"||"+c.auto_id}
function render(){
 document.getElementById("cards").innerHTML=CARDS.map((c,k)=>{const s=st[id(c)]||{}; const ctx=c.contexts[0];
  return `<div class="card ${c.part==="violation"?"violation":""} ${s.verdict?"done":""}" id="c${k}">
  <span class="tag ${c.part==="violation"?"v":""}">${c.part==="violation"?"counted violation · needs "+esc(c.needs_missing.join(", ")):"sample"}</span><span class="tag">${k+1} / ${CARDS.length}</span>
  <div class="q rep">${ctx.replace_img?`<a href="${esc(ctx.replace_img)}" target="_blank"><img loading="lazy" src="${esc(ctx.replace_img)}" alt=""></a>`:""}<div>Question: “${esc(ctx.question)}”<br>Replace: <b>${esc(ctx.replace)}</b> · ${esc(ctx.constraint)}</div></div>
  <div class="llm">LLM wrote: “${esc(c.name)}”</div>
  ${ctx.reason?`<div class="meta">its reason: ${esc(ctx.reason)}</div>`:""}
  <div class="linked"><span class="arrow">linked to →</span> <b>${esc(c.auto_name)}</b></div>
  ${c.images.length?`<div class="pics">${c.images.map(u=>`<a href="${esc(u)}" target="_blank"><img loading="lazy" src="${esc(u)}" alt="${esc(c.auto_name)}"></a>`).join("")}</div><div class="tap">tap a picture to open it full size</div>`:""}
  <div class="meta">needs: ${esc(c.equipment)} · main muscle: ${esc(c.muscle)} · link: ${esc(c.method)}</div>
  ${c.contexts.length>1?`<details><summary>also in ${c.contexts.length-1} other answer(s)</summary>${c.contexts.slice(1).map(x=>esc(x.key)).join("<br>")}</details>`:""}
  <label><input type="radio" name="r${k}" value="right" ${s.verdict==="right"?"checked":""} onchange="set(${k},'right')"> Right: this is the exercise the LLM meant</label>
  <label><input type="radio" name="r${k}" value="not_in_dataset" ${s.verdict==="not_in_dataset"?"checked":""} onchange="set(${k},'not_in_dataset')"> Wrong: what it meant is not in our dataset</label>
  <label><input type="radio" name="r${k}" value="other" ${s.verdict==="other"?"checked":""} onchange="set(${k},'other')"> Wrong: it meant another dataset exercise
   <input type="text" list="names" placeholder="type to search the exercise" value="${esc(s.correct_name||"")}" onchange="other(${k},this.value)"></label>
  </div>`}).join("");
 const done=CARDS.filter(c=>(st[id(c)]||{}).verdict && ((st[id(c)]).verdict!=="other"||(st[id(c)]).correct_id)).length;
 document.getElementById("count").textContent=`${done} / ${CARDS.length} done`;
 document.getElementById("prog").style.width=(100*done/CARDS.length)+"%";
}
function save(){try{localStorage.setItem(KEY,JSON.stringify(st))}catch(e){} render()}
function set(k,v){const c=CARDS[k]; st[id(c)]=Object.assign(st[id(c)]||{}, {verdict:v}); save()}
function other(k,val){const c=CARDS[k]; const cid=byName[val.trim().toLowerCase()]||"";
 st[id(c)]=Object.assign(st[id(c)]||{}, {verdict:"other", correct_name:val, correct_id:cid});
 if(val && !cid) alert("Pick a name from the list, so it matches a dataset exercise."); save()}
function result(){return CARDS.map(c=>{const s=st[id(c)]||{}; const v=s.verdict||"";
 return {part:c.part,name:c.name,name_norm:c.name_norm,auto_id:c.auto_id,
  verdict:v==="right"?"right":(v?"wrong":""), reason_wrong:v==="not_in_dataset"?"not in dataset":(v==="other"?"other exercise":""),
  correct_id:v==="other"?(s.correct_id||""):"", done:!!v && (v!=="other"||!!s.correct_id)}})}
function download(){const b=new Blob([JSON.stringify(result(),null,1)],{type:"application/json"});
 const a=document.createElement("a"); a.href=URL.createObjectURL(b); a.download="llm_link_check___SET__.json"; a.click()}
function copy(){navigator.clipboard.writeText(JSON.stringify(result(),null,1)).then(()=>alert("Copied"),()=>alert("Copy failed: use Download"))}
render();
</script></body></html>"""


if __name__ == "__main__":
    main()
