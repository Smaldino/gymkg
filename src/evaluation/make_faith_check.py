"""Step 5.5 - build the page for the faithfulness check of GraphRAG reasons (D41, D46, D60).

Version 4 · 2026-12-26 · second round: facts shown as a two-column table (to replace | chosen; rows muscles, movement,
                         type, force, needs), readable on a phone, a "what to check" line, fresh saved-answers key
                         (the first round was not judged card by card and is discarded, D60)
Version 3 · 2026-12-23 · built on the graph-v4 answers (D61); fresh saved-answers key
Version 2 · 2026-12-23 · one card at a time; keys 1 faithful, 2 not faithful, 3-5 reason, arrows to move
Version 1 · 2026-12-23 · first version (D60)

What it checks
    System 5 picks 3 candidates from the graph's list and writes one reason for each. A reason is FAITHFUL when
    every factual claim it makes about equipment, muscles or movement is supported by the facts the LLM was
    given in the prompt (the exercise-to-replace line, the missing/available equipment line and the
    candidate's facts line). Opinions ("a close substitute", "effective") are not facts and are not judged.
    Not faithful, with the main reason:
        invents       states something the facts do not say (e.g. "also works the glutes" when not listed)
        contradicts   states the opposite of a fact (e.g. "uses a barbell" when it needs dumbbell)
        equipment     wrong about the missing or available equipment (e.g. "uses a rope, which is missing")

One card per reason: 30 questions x 3 reasons = 90 cards, gold input (the LLM saw the same facts on both inputs;
gold keeps the question reading out of the judgement). On dev this is a trial run of the page and of the
categories, with a first number; the official check is on the test set in M6 (D60).

Run from the project folder, after read_answers.py:
    uv run python src/evaluation/make_faith_check.py            # dev set
Reads   results/<set>/s5_gold.jsonl, data/llm/prompts_<set>.jsonl, data/questions/questions_<set>.jsonl
Writes  eval/faith_check_<set>.html   (answers are downloaded as eval/faith_check_<set>.json,
        scored by src/evaluation/score_faith.py)
"""
__version__ = "4"

import argparse
import html
import json
from pathlib import Path


FIELDS = ["muscles", "movement", "type", "force", "needs"]


def split_facts(line: str) -> dict:
    """'Name · muscles · pattern · mechanic · force · needs: x' -> {name, muscles, movement, type, force, needs}."""
    parts = [x.strip() for x in line.split(" · ")]
    if len(parts) < 6:
        return {"name": line, **{k: "" for k in FIELDS}}
    name, muscles, pattern, mechanic, force = parts[:5]
    needs = " · ".join(parts[5:]).removeprefix("needs: ")
    return {"name": name, "muscles": muscles, "movement": pattern, "type": mechanic, "force": force, "needs": needs}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", choices=["dev", "test"], default="dev")
    a = ap.parse_args()

    questions = {}
    with (Path("data/questions") / f"questions_{a.set}.jsonl").open(encoding="utf-8") as f:
        for line in f:
            q = json.loads(line)
            questions[q["id"]] = q

    prompts = {}
    with (Path("data/llm") / f"prompts_{a.set}.jsonl").open(encoding="utf-8") as f:
        for line in f:
            p = json.loads(line)
            if p["system"] == "s5" and p["input"] == "gold":
                prompts[p["question_id"]] = p

    cards = []
    with (Path("results") / a.set / "s5_gold.jsonl").open(encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            qid = r["question_id"]
            p = prompts[qid]
            text = p["messages"][-1]["content"]
            header = text.split("Candidates")[0].strip().splitlines()      # replace line + equipment line
            facts = {}                                                     # candidate id -> its facts line
            code_of = {v: k for k, v in p["candidates"].items()}
            for row in text.splitlines():
                code = row.split(" · ")[0].strip()
                if code in p["candidates"]:
                    facts[p["candidates"][code]] = row.split(" · ", 1)[1]
            for n, s in enumerate(r["suggestions"], 1):
                cards.append({"key": f"{qid}|{n}", "question_id": qid, "group": questions[qid]["group"],
                              "question": questions[qid]["question"],
                              "replace": header[0].removeprefix("Exercise to replace: "),
                              "equipment": header[1] if len(header) > 1 else "",
                              "code": code_of.get(s["id"], "?"), "id": s["id"],
                              "facts": facts.get(s["id"], "(not on the list)"), "reason": s["reason"],
                              "t_replace": split_facts(header[0].removeprefix("Exercise to replace: ")),
                              "t_chosen": split_facts(facts.get(s["id"], "(not on the list)"))})

    out = Path("eval") / f"faith_check_{a.set}.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(PAGE.replace("__DATA__", json.dumps(cards, ensure_ascii=False))
                       .replace("__SET__", html.escape(a.set)), encoding="utf-8")
    print(f"{len(cards)} reasons from {len(cards) // 3} answers -> {out}")


PAGE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>gymkg · faithfulness check (__SET__)</title>
<style>
 body{font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;margin:0;background:#f6f7f9;color:#1d2433}
 header{position:sticky;top:0;background:#1d2433;color:#fff;padding:12px 16px;z-index:2}
 header b{font-size:1.05rem} .bar{height:6px;background:#3a4357;border-radius:3px;margin-top:8px}
 .bar i{display:block;height:6px;background:#4cc38a;border-radius:3px;width:0}
 main{max-width:760px;margin:0 auto;padding:12px}
 .help{background:#fff;border-radius:10px;padding:10px 14px;margin-bottom:12px;font-size:.9rem;line-height:1.45}
 kbd{display:inline-block;min-width:1.4em;text-align:center;padding:1px 6px;border:1px solid #c9ced8;border-bottom-width:2px;
     border-radius:5px;background:#fff;font-family:inherit;font-size:.85rem;font-weight:600}
 .card{background:#fff;border-radius:10px;padding:16px;border-left:6px solid #c9ced8}
 .card.no{border-left-color:#e5484d} .card.yes{border-left-color:#4cc38a}
 .tag{display:inline-block;font-size:.75rem;padding:2px 8px;border-radius:10px;background:#eef0f4;margin-right:6px}
 .q{font-size:.88rem;color:#4b5568;margin:8px 0}
 .box{background:#f3f5f8;border-radius:8px;padding:8px 10px;margin:6px 0;font-size:.92rem;line-height:1.45}
 .lab{font-size:.75rem;color:#8a93a6;text-transform:uppercase;letter-spacing:.03em}
 .reason{font-size:1.15rem;font-weight:600;margin:12px 0 8px;line-height:1.4}
 .opt{display:flex;gap:10px;align-items:center;padding:10px 12px;border:1px solid #d7dbe3;border-radius:8px;margin:6px 0;cursor:pointer}
 .opt.sel{border-color:#2f6feb;background:#eef4ff} .why{margin-left:22px} .why .opt{padding:8px 12px;font-size:.93rem}
 input[type=text]{width:100%;box-sizing:border-box;padding:8px;border:1px solid #d7dbe3;border-radius:8px;margin-top:6px}
 .nav{display:flex;gap:8px;margin:12px 0}
 button{flex:1;padding:12px;border:0;border-radius:8px;font-size:1rem;background:#2f6feb;color:#fff;cursor:pointer}
 button.sec{background:#5b6475} button.lt{background:#e4e7ec;color:#1d2433}
 table.f{width:100%;border-collapse:collapse;font-size:.92rem;margin-top:8px;background:#fff}
 table.f th,table.f td{border:1px solid #d7dbe3;padding:5px 7px;text-align:left;vertical-align:top}
 table.f th{background:#eef0f4;font-weight:600} .chk{font-size:.88rem;color:#3a4357;margin-top:6px}
</style></head><body>
<header><b>Faithfulness check · __SET__</b> · <span id="count"></span><div class="bar"><i id="prog"></i></div></header>
<main>
<div class="help"><b>Is every fact in the sentence written in the grey boxes?</b> (equipment, muscles, movement; opinions like “effective” don't count)<br>
<kbd>1</kbd> faithful &nbsp; <kbd>2</kbd> not faithful, then the reason: <kbd>3</kbd> invents &nbsp;<kbd>4</kbd> contradicts &nbsp;<kbd>5</kbd> equipment<br>
<kbd>←</kbd> <kbd>→</kbd> previous / next card &nbsp; · &nbsp; <kbd>N</kbd> next unfinished card. Answers are saved in this browser.</div>
<div id="card"></div>
<div class="nav"><button class="lt" onclick="go(-1)">← Previous</button><button class="lt" onclick="nextOpen()">Next unfinished</button><button class="lt" onclick="go(1)">Next →</button></div>
<div class="nav"><button onclick="download()">Download answers</button><button class="sec" onclick="copy()">Copy</button></div>
</main>
<script>
const CARDS=__DATA__, KEY="gymkg_faith_check___SET___graph-v4_round2";  // new key: the first-round answers are not reloaded
let st={}, cur=0; try{st=JSON.parse(localStorage.getItem(KEY)||"{}")}catch(e){}
try{cur=Math.min(CARDS.length-1, +localStorage.getItem(KEY+"_pos")||0)}catch(e){}
const esc=s=>String(s).replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const WHY=[["invents","Invents a fact the boxes do not give","3"],["contradicts","Contradicts a fact in the boxes","4"],
           ["equipment","Wrong about the missing or available equipment","5"]];
function isDone(s){return s.verdict==="yes"||(s.verdict==="no"&&!!s.why)}
function render(){
 const c=CARDS[cur], s=st[c.key]||{};
 document.getElementById("card").innerHTML=`<div class="card ${s.verdict==="no"?"no":s.verdict==="yes"?"yes":""}">
  <span class="tag">${cur+1} / ${CARDS.length}</span><span class="tag">${esc(c.question_id)} · reason ${c.key.split("|")[1]} of 3</span><span class="tag">group ${esc(c.group)}</span>
  <div class="q">Question: “${esc(c.question)}”</div>
  <div class="box"><div class="lab">facts the LLM was given</div>${esc(c.equipment)}
   <table class="f"><tr><th></th><th>to replace</th><th>chosen ${esc(c.code)}</th></tr>
   ${[["exercise","name"],["muscles","muscles"],["movement","movement"],["type","type"],["force","force"],["needs","needs"]].map(([l,k])=>`<tr><th>${l}</th><td>${k==="name"?"<b>":""}${esc(c.t_replace[k])}${k==="name"?"</b>":""}</td><td>${k==="name"?"<b>":""}${esc(c.t_chosen[k])}${k==="name"?"</b>":""}</td></tr>`).join("")}</table>
   <div class="chk">Check each claim of the sentence against the table: <b>equipment</b> (and the missing line) · <b>muscles / delt head</b> · <b>movement</b> (pattern) · <b>type</b> (isolates = isolation) · <b>force</b> (push / pull)</div></div>
  <div class="reason">“${esc(c.reason)}”</div>
  <div class="opt ${s.verdict==="yes"?"sel":""}" onclick="mark('yes')"><kbd>1</kbd> Faithful: every fact it states is in the boxes</div>
  <div class="opt ${s.verdict==="no"?"sel":""}" onclick="mark('no')"><kbd>2</kbd> Not faithful</div>
  ${s.verdict==="no"?`<div class="why">${WHY.map(([v,t,k])=>`<div class="opt ${s.why===v?"sel":""}" onclick="why('${v}')"><kbd>${k}</kbd> ${t}</div>`).join("")}
   <input type="text" id="note" placeholder="optional note: which words are wrong" value="${esc(s.note||"")}" onchange="note(this.value)"></div>`:""}
 </div>`;
 const done=CARDS.filter(x=>isDone(st[x.key]||{})).length;
 document.getElementById("count").textContent=`${done} / ${CARDS.length} done`;
 document.getElementById("prog").style.width=(100*done/CARDS.length)+"%";
 try{localStorage.setItem(KEY+"_pos",cur)}catch(e){}
}
function save(){try{localStorage.setItem(KEY,JSON.stringify(st))}catch(e){}}
function go(d){cur=Math.max(0,Math.min(CARDS.length-1,cur+d)); render()}
function nextOpen(){for(let i=1;i<=CARDS.length;i++){const k=(cur+i)%CARDS.length; if(!isDone(st[CARDS[k].key]||{})){cur=k; render(); return}} alert("All cards are done: press Download.")}
function mark(v){const c=CARDS[cur]; st[c.key]=Object.assign(st[c.key]||{},{verdict:v});
 if(v==="yes"){delete st[c.key].why; delete st[c.key].note; save(); if(cur<CARDS.length-1){cur++} render()} else {save(); render()}}
function why(v){const c=CARDS[cur]; st[c.key]=Object.assign(st[c.key]||{},{verdict:"no",why:v}); save(); render()}
function note(t){const c=CARDS[cur]; st[c.key]=Object.assign(st[c.key]||{},{note:t}); save()}
document.addEventListener("keydown",e=>{
 if(e.target.tagName==="INPUT"){if(e.key==="Enter"||e.key==="Escape"){e.target.blur()} return}
 if(e.ctrlKey||e.metaKey||e.altKey) return;
 const k=e.key;
 if(k==="ArrowRight"){go(1)} else if(k==="ArrowLeft"){go(-1)} else if(k==="1"){mark("yes")} else if(k==="2"){mark("no")}
 else if(k==="3"){why("invents")} else if(k==="4"){why("contradicts")} else if(k==="5"){why("equipment")}
 else if(k==="n"||k==="N"){nextOpen()} else return;
 e.preventDefault()});
function result(){return CARDS.map(c=>{const s=st[c.key]||{};
 return {key:c.key,question_id:c.question_id,group:c.group,id:c.id,reason:c.reason,
  faithful:s.verdict==="yes"?true:(s.verdict==="no"?false:null),why:s.verdict==="no"?(s.why||""):"",
  note:s.note||"",done:isDone(s)}})}
function download(){const b=new Blob([JSON.stringify(result(),null,1)],{type:"application/json"});
 const a=document.createElement("a"); a.href=URL.createObjectURL(b); a.download="faith_check___SET__.json"; a.click()}
function copy(){navigator.clipboard.writeText(JSON.stringify(result(),null,1)).then(()=>alert("Copied"),()=>alert("Copy failed: use Download"))}
render();
</script></body></html>"""


if __name__ == "__main__":
    main()
