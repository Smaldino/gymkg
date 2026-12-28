"""Step 5.6 - build the page for the blind hand labelling of deltoid heads (D61, part 3).

Version 3 · 2026-12-28 · comments and docstrings added, no change in behaviour
Version 2 · 2026-12-23 · --open: second pass on skipped cards with a movement help (D61)
Version 1 · 2026-12-23 · first version (D61)

What it does
    One card per shoulder exercise (the 106 whose primary muscle is shoulders), in a fixed random order
    (seed 61). Each card shows the name, the two pictures, the muscles, the equipment and the instructions,
    but NOT the label given by the rules (src/graph/delt_heads.py), so the hand labels are blind.
    Keys: 1 front · 2 side · 3 rear · 4 rotator · 5 other · arrows to move · N next unfinished.
    The hand labels are the ones used in the graph (graph-v4); the rules' accuracy against them is a result.

Run from the project folder:
    uv run python src/evaluation/make_head_check.py
Reads   data/processed/exercises_enriched.json
    uv run python src/evaluation/make_head_check.py --open --recheck Cable_Seated_Lateral_Raise
            second pass on the skipped cards, with a plain "how it moves" help (eval/head_help.json);
            these labels are NOT blind and are reported apart from the blind accuracy
Writes  eval/head_check.html  (answers are downloaded as eval/head_check.json)
        eval/head_check_open.html  (with --open; answers as eval/head_check_open.json)
"""
__version__ = "3"

import json
import random
from pathlib import Path

# the dataset's own pictures (free-exercise-db, public domain); an image path is appended to this address
IMG = "https://raw.githubusercontent.com/yuhonas/free-exercise-db/main/exercises/"


def main() -> None:
    """Build eval/head_check.html: one card per shoulder exercise, in a seeded random order, for the blind D61 check.

    With --open: only the skipped cards (plus --recheck ids), each with a help text (not blind).
    """
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--open", action="store_true",
                    help="only the cards skipped in eval/head_check.json, plus --recheck ids, with help text")
    ap.add_argument("--recheck", nargs="*", default=[], help="ids to show again even if labelled")
    a = ap.parse_args()
    data = json.loads(Path("data/processed/exercises_enriched.json").read_text(encoding="utf-8"))
    # one card per shoulder exercise: name, muscles, equipment, instructions, up to 2 pictures
    cards = [{"id": e["id"], "name": e["name"],
              "muscles": ", ".join(e["primaryMuscles"]) + ((" (also " + ", ".join(e["secondaryMuscles"]) + ")")
                                                           if e["secondaryMuscles"] else ""),
              "equipment": e.get("equipment") or "-",
              "instructions": e["instructions"] if isinstance(e["instructions"], list) else [e["instructions"]],
              "images": [IMG + i for i in e.get("images", [])[:2]]}
             for e in data if "shoulders" in e["primaryMuscles"]]
    random.Random(61).shuffle(cards)  # seed 61 (D61): a fixed order that hides any pattern in the file
    tag = "head_check"
    if a.open:                                        # second pass: NOT blind, the user asked for help
        saved = json.loads(Path("eval/head_check.json").read_text(encoding="utf-8"))
        want = {r["id"] for r in saved if not r["done"]} | set(a.recheck)
        helps = json.loads(Path("eval/head_help.json").read_text(encoding="utf-8"))
        cards = [dict(c, help=helps.get(c["id"], "")) for c in cards if c["id"] in want]
        tag = "head_check_open"
    out = Path("eval") / f"{tag}.html"
    out.parent.mkdir(exist_ok=True)
    # the page is the PAGE template below with the cards inserted as JSON
    out.write_text(PAGE.replace("__DATA__", json.dumps(cards, ensure_ascii=False)).replace("__TAG__", tag),
                   encoding="utf-8")
    print(f"{len(cards)} shoulder exercises -> {out}")


# The check page: HTML, CSS and JavaScript in one string. __DATA__ and __TAG__ are replaced in main().
# The page keeps answers in the browser (localStorage) and downloads them as eval/<tag>.json.
PAGE = r"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>gymkg · deltoid heads</title>
<style>
 body{font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;margin:0;background:#f6f7f9;color:#1d2433}
 header{position:sticky;top:0;background:#1d2433;color:#fff;padding:12px 16px;z-index:2}
 header b{font-size:1.05rem} .bar{height:6px;background:#3a4357;border-radius:3px;margin-top:8px}
 .bar i{display:block;height:6px;background:#4cc38a;border-radius:3px;width:0}
 main{max-width:820px;margin:0 auto;padding:12px}
 .help{background:#fff;border-radius:10px;padding:10px 14px;margin-bottom:12px;font-size:.9rem;line-height:1.5}
 kbd{display:inline-block;min-width:1.4em;text-align:center;padding:1px 6px;border:1px solid #c9ced8;border-bottom-width:2px;
     border-radius:5px;background:#fff;font-family:inherit;font-size:.85rem;font-weight:600}
 .card{background:#fff;border-radius:10px;padding:16px;border-left:6px solid #c9ced8} .card.done{border-left-color:#4cc38a}
 .tag{display:inline-block;font-size:.75rem;padding:2px 8px;border-radius:10px;background:#eef0f4;margin-right:6px}
 h2{margin:8px 0 4px;font-size:1.3rem} .meta{font-size:.88rem;color:#4b5568}
 .pics{display:flex;gap:6px;margin:10px 0} .pics a{width:calc(50% - 3px)}
 .pics img{width:100%;height:auto;max-height:42vh;object-fit:contain;border-radius:8px;background:#eef0f4;display:block}
 .hint{background:#fff7e0;border-radius:8px;padding:8px 10px;margin:8px 0;font-size:.95rem;line-height:1.45}
 ol{font-size:.9rem;line-height:1.45;padding-left:20px;margin:8px 0}
 .opts{display:grid;grid-template-columns:repeat(5,1fr);gap:6px;margin-top:10px}
 .opt{padding:10px 6px;border:1px solid #d7dbe3;border-radius:8px;text-align:center;cursor:pointer;font-size:.93rem}
 .opt.sel{border-color:#2f6feb;background:#eef4ff;font-weight:600}
 .nav{display:flex;gap:8px;margin:12px 0}
 button{flex:1;padding:12px;border:0;border-radius:8px;font-size:1rem;background:#2f6feb;color:#fff;cursor:pointer}
 button.sec{background:#5b6475} button.lt{background:#e4e7ec;color:#1d2433}
 @media(max-width:560px){.opts{grid-template-columns:1fr 1fr}}
</style></head><body>
<header><b>Deltoid heads</b> · <span id="count"></span><div class="bar"><i id="prog"></i></div></header>
<main>
<div class="help"><b>Which part of the shoulder does this exercise mainly train?</b> Use the name, the pictures and the instructions.<br>
<kbd>1</kbd> <b>front</b> (presses, front raises) &nbsp; <kbd>2</kbd> <b>side</b> (lateral raises, upright rows) &nbsp;
<kbd>3</kbd> <b>rear</b> (reverse flyes, face pulls) &nbsp; <kbd>4</kbd> <b>rotator</b> (rotations) &nbsp;
<kbd>5</kbd> <b>other</b> (whole-body, or no clear head)<br>
<kbd>←</kbd> <kbd>→</kbd> previous / next &nbsp;·&nbsp; <kbd>N</kbd> next unfinished. A number moves to the next card. Answers are saved in this browser.</div>
<div id="card"></div>
<div class="nav"><button class="lt" onclick="go(-1)">← Previous</button><button class="lt" onclick="nextOpen()">Next unfinished</button><button class="lt" onclick="go(1)">Next →</button></div>
<div class="nav"><button onclick="download()">Download answers</button><button class="sec" onclick="copy()">Copy</button></div>
</main>
<script>
const CARDS=__DATA__, KEY="gymkg___TAG__";
const HEADS=["front","side","rear","rotator","other"];
let st={}, cur=0; try{st=JSON.parse(localStorage.getItem(KEY)||"{}")}catch(e){}
try{cur=Math.min(CARDS.length-1,+localStorage.getItem(KEY+"_pos")||0)}catch(e){}
const esc=s=>String(s).replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
function render(){
 const c=CARDS[cur], h=st[c.id]||"";
 document.getElementById("card").innerHTML=`<div class="card ${h?"done":""}">
  <span class="tag">${cur+1} / ${CARDS.length}</span>
  <h2>${esc(c.name)}</h2><div class="meta">muscles: ${esc(c.muscles)} · equipment: ${esc(c.equipment)}</div>
  ${c.images.length?`<div class="pics">${c.images.map(u=>`<a href="${esc(u)}" target="_blank"><img src="${esc(u)}" alt=""></a>`).join("")}</div>`:""}
  ${c.help?`<div class="hint"><b>How it moves:</b> ${esc(c.help)}</div>`:""}
  <ol>${c.instructions.map(t=>`<li>${esc(t)}</li>`).join("")}</ol>
  <div class="opts">${HEADS.map((x,i)=>`<div class="opt ${h===x?"sel":""}" onclick="mark('${x}')"><kbd>${i+1}</kbd> ${x}</div>`).join("")}</div>
 </div>`;
 const done=CARDS.filter(x=>st[x.id]).length;
 document.getElementById("count").textContent=`${done} / ${CARDS.length} done`;
 document.getElementById("prog").style.width=(100*done/CARDS.length)+"%";
 try{localStorage.setItem(KEY+"_pos",cur)}catch(e){}
 const n=CARDS[cur+1]; if(n) n.images.forEach(u=>{const i=new Image(); i.src=u});   // preload the next pictures
}
function go(d){cur=Math.max(0,Math.min(CARDS.length-1,cur+d)); render(); window.scrollTo(0,0)}
function nextOpen(){for(let i=1;i<=CARDS.length;i++){const k=(cur+i)%CARDS.length; if(!st[CARDS[k].id]){cur=k; render(); window.scrollTo(0,0); return}} alert("All done: press Download.")}
function mark(h){st[CARDS[cur].id]=h; try{localStorage.setItem(KEY,JSON.stringify(st))}catch(e){} if(cur<CARDS.length-1){go(1)}else{render()}}
document.addEventListener("keydown",e=>{ if(e.ctrlKey||e.metaKey||e.altKey) return; const k=e.key;
 if(k==="ArrowRight"){go(1)} else if(k==="ArrowLeft"){go(-1)} else if(k>="1"&&k<="5"){mark(HEADS[+k-1])}
 else if(k==="n"||k==="N"){nextOpen()} else return; e.preventDefault()});
function result(){return CARDS.map(c=>({id:c.id,name:c.name,head:st[c.id]||"",done:!!st[c.id]}))}
function download(){const b=new Blob([JSON.stringify(result(),null,1)],{type:"application/json"});
 const a=document.createElement("a"); a.href=URL.createObjectURL(b); a.download="__TAG__.json"; a.click()}
function copy(){navigator.clipboard.writeText(JSON.stringify(result(),null,1)).then(()=>alert("Copied"),()=>alert("Copy failed: use Download"))}
render();
</script></body></html>"""


if __name__ == "__main__":
    main()
