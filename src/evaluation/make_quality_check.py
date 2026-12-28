"""Step 6.5 - the cards of the human quality judgement (D66, lean version decided 2026-12-28).

Version 2 · 2026-12-28 · pictures of the exercise to replace too (same cards, same order)
Version 1 · 2026-12-28 · first version

What it does
    Draws 3 test questions per group (seed 66; 12 questions) and collects every DISTINCT exercise that any of the
    5 systems suggested for them (gold input). Each (question, exercise) pair becomes one card, judged once even
    when several systems gave it, in a shuffled order and without system names (blind). The judge answers one
    question per card: "is this a good substitute for the exercise, with the equipment the user has?" yes / no.
    score_quality.py then gives every system the share of its suggestions that were judged good.

    A system-4 suggestion that could not be linked to a dataset exercise (id null: "not found" or "not in dataset")
    has no card: it counts as NOT good, like a missing slot in D48.

Run from the project folder (after the test results and the D65 link verdicts):
    uv run python src/evaluation/make_quality_check.py
Writes  eval/quality_cards_test.json   (the cards; the online check page is built from this file)
"""
__version__ = "2"

import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "systems"))
from common import graph, questions  # noqa: E402

SEED = 66                                   # the decision number (D66)
PER_GROUP = 3                               # 3 questions x 4 groups = 12 questions (lean D66)
SYSTEMS = ["s1", "s2", "s3", "s4", "s5"]
OUT = Path("eval/quality_cards_test.json")
IMG = "https://raw.githubusercontent.com/yuhonas/free-exercise-db/main/exercises/"   # the dataset's own pictures


def facts(eid: str) -> dict:
    """What the judge sees about one exercise: name, muscles, movement, type, force, needs, pictures."""
    g = graph()
    x = g.ex[eid]
    needs = sorted(g.uses[eid]) + [" or ".join(sorted(o)) for o in g.groups[eid]]   # required items, then groups
    return {"id": eid, "name": x["name"],
            "muscles": ", ".join(sorted(g.primary[eid])),
            "movement": x["pattern"], "type": x["mechanic"] or "-", "force": x["force"] or "-",
            "needs": ", ".join(needs) if needs else "nothing"}


def main() -> None:
    """Sample the questions, merge the 5 systems' suggestions into unique cards, shuffle and write them."""
    qs = questions("test")
    rnd = random.Random(SEED)
    chosen = []                                        # the 12 question ids, 3 per group
    for grp in ("1", "2", "3", "only"):
        ids = sorted(q["id"] for q in qs if q["group"] == grp)
        chosen += sorted(rnd.sample(ids, PER_GROUP))
    by_id = {q["id"]: q for q in qs}

    suggested = {}                                     # (question id, exercise id) -> systems that suggested it
    for s in SYSTEMS:
        with (Path("results/test") / f"{s}_gold.jsonl").open(encoding="utf-8") as f:
            for line in f:
                r = json.loads(line)
                if r["question_id"] not in chosen:
                    continue
                for sug in r["suggestions"][:3]:
                    if sug["id"]:                      # an unlinked system-4 name has no card (counts as not good)
                        suggested.setdefault((r["question_id"], sug["id"]), []).append(s)

    with Path("data/processed/exercises_enriched.json").open(encoding="utf-8") as f:
        images = {e["id"]: [IMG + p for p in e.get("images", [])[:2]] for e in json.load(f)}
    cards = []
    for (qid, eid), systems in sorted(suggested.items()):
        q = by_id[qid]
        cards.append({"key": f"{qid}|{eid}", "question_id": qid, "group": q["group"], "question": q["question"],
                      "constraint": (f"Missing: {', '.join(q['missing'])}" if q["mode"] == "missing"
                                     else f"Only: {', '.join(q['allowed'])}"),
                      "replace": dict(facts(q["exercise_id"]), images=images.get(q["exercise_id"], [])),
                      "suggested": dict(facts(eid), images=images.get(eid, [])),
                      "systems": systems})           # kept for scoring; never shown on the page
    rnd.shuffle(cards)                                 # blind: the order says nothing about the system
    OUT.write_text(json.dumps(cards, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(chosen)} questions ({', '.join(chosen)}) -> {len(cards)} unique cards -> {OUT}")


if __name__ == "__main__":
    main()
