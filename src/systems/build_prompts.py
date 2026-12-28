"""Step 5.2 - build every LLM prompt on the PC, for systems 4 and 5 (D57, D58).

Version 3 · 2026-12-28 · comments and docstrings added, no change in behaviour
Version 2 · 2026-12-23 · GraphRAG facts show the deltoid head, e.g. "shoulders [side delt]"; also writes
                         prompts_<set>_s5.jsonl, the system-5 prompts only, for the graph-v4 re-run (D61)
Version 1 · 2026-12-22 · first version

Why the prompts are built here and not on Kaggle (D56)
    The graph, the reader and all the logic stay in the repo; Kaggle only turns prompts into text.
    Every prompt is saved, so it is always possible to show exactly what the LLM saw.

What it writes, one JSON line per question x system x input
    {"key": "d001|s4|gold", "question_id", "system": "s4"|"s5", "input": "gold"|"end2end",
     "messages": [{"role": "system", ...}, {"role": "user", ...}],
     "candidates": {"C1": "<exercise id>", ...}}            # system 5 only (D58)

System 4 · LLM alone (D57)
    gold     the gold reading written as text: exercise to replace + missing / allowed items
    end2end  the raw question exactly as written; the LLM reads it itself (no M3 reader)
System 5 · GraphRAG (D58)
    retrieve system 3's ranked candidates (s3_graph.ranked: same muscle, allowed by D37, D53 order),
    augment the prompt with the top 10 and their graph facts (no score), and ask the LLM to answer
    only with candidate codes. end2end = the M3 reader's reading, then the same pipeline.
Both prompts are zero-shot: no example answers are shown (the candidates are retrieved context).

Run from the project folder:
    uv run python src/systems/build_prompts.py               # dev set
    uv run python src/systems/build_prompts.py --set test    # M6 only
Writes  data/llm/prompts_<set>.jsonl   (upload it to Kaggle, then run kaggle/generate.py)
"""
__version__ = "3"

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import graph, questions, reading  # noqa: E402
import s3_graph  # noqa: E402  the D53 ranking, reused for retrieval (D58)

TOP = 10                     # D58: candidates given to the LLM
OUT = Path("data/llm")  # folder of the prompt files (and later of the answers)

SYSTEM = "You are an expert strength coach."  # the system message, the same for s4 and s5

# the instruction of system 4: free exercise names, so the answer must be linked afterwards (llm_link.py)
S4_TASK = (
    "Suggest exactly 3 substitute exercises. Each must train the same main muscle as the "
    "exercise to replace and must NOT need any equipment the person does not have.\n"
    'Answer only with JSON, no other text: [{"name": "<exercise name>", "reason": "<one sentence>"}, '
    "...]"
)

# the instruction of system 5: answer only with candidate codes, so nothing outside the list can be chosen
S5_TASK = (
    "Choose exactly 3 substitutes from the candidates above. Every candidate already trains the "
    "right muscle and needs none of the missing equipment. Prefer the candidates that move the "
    "same way as the exercise to replace. Base each reason only on the facts listed.\n"
    'Answer only with JSON, no other text: [{"code": "C1", "reason": "<one sentence>"}, ...]'
)


def constraint_text(r: dict) -> str:
    """The equipment constraint of a reading, in plain words."""
    # Examples: missing ["bench", "rack"] -> "Missing equipment: bench, rack.";
    # only ["dumbbell"] -> "Available equipment: only dumbbell."
    if r["mode"] == "missing":
        return "Missing equipment: " + (", ".join(r["missing"]) or "none") + "."
    return "Available equipment: only " + (", ".join(r["allowed"]) or "no equipment at all") + "."


# how each deltoid head is written in the facts line ("other" is not shown)
HEAD_TEXT = {"front": "front delt", "side": "side delt", "rear": "rear delt", "rotator": "rotator cuff"}


def facts(eid: str) -> str:
    """One line of graph facts for an exercise (D58): name, muscles, pattern, mechanic, force, needs."""
    # Example: "Barbell Squat · quadriceps (also calves, glutes, hamstrings, lower back) · squat · compound
    # · push · needs: barbell, rack"
    g = graph()
    x = g.ex[eid]
    primary = ", ".join(sorted(g.primary[eid])) or "unknown"
    secondary = ", ".join(sorted(s3_graph.SECONDARY[eid]))
    if x.get("delt_head") in HEAD_TEXT:                    # D61: "shoulders [side delt]"
        primary = primary.replace("shoulders", f"shoulders [{HEAD_TEXT[x['delt_head']]}]")
    muscles = primary + (f" (also {secondary})" if secondary else "")
    needs = sorted(g.uses[eid]) + [" or ".join(sorted(opts)) for opts in g.groups[eid]]  # required items, then each group as "bench or box"
    need_text = ", ".join(needs) if needs else ("nothing" if x.get("bodyweight") in ("True", "true", "1")
                                                else "nothing listed")
    parts = [x["name"], muscles, x["pattern"], x["mechanic"] or "-", x["force"] or "-", "needs: " + need_text]
    return " · ".join(parts)


def s4_prompt(q: dict, how: str) -> dict:
    """The system-4 chat messages: the gold reading as text, or the raw question (end2end)."""
    if how == "gold":
        r = reading(q, "gold")
        name = graph().ex[r["exercise_id"]]["name"]
        user = f"Exercise to replace: {name}.\n{constraint_text(r)}\n\n{S4_TASK}"
    else:
        user = f"Question: {q['question']}\n\n{S4_TASK}"
    return {"messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]}


def s5_prompt(q: dict, how: str) -> dict:
    """The system-5 chat messages and the code -> exercise map of its 10 candidates (retrieve + augment, D58)."""
    r = reading(q, how)
    if not r["exercise_id"]:                      # the reader found no exercise: nothing to retrieve
        return {"messages": None, "candidates": {}, "note": "reader found no exercise"}
    top = [x for x, _ in s3_graph.ranked(r)][:TOP]  # retrieve: system 3's best 10
    codes = {f"C{i}": x for i, x in enumerate(top, 1)}  # "C1" -> exercise id, ...
    lines = "\n".join(f"{c} · {facts(x)}" for c, x in codes.items())
    user = (f"Exercise to replace: {facts(r['exercise_id'])}\n{constraint_text(r)}\n\n"
            f"Candidates (all allowed):\n{lines}\n\n{S5_TASK}")
    return {"messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}],
            "candidates": codes}


def main() -> None:
    """Build the 4 prompts of every question (s4 / s5 x gold / end2end) and write them as JSON lines."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", choices=["dev", "test"], default="dev")
    a = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for q in questions(a.set):
        for system, build in (("s4", s4_prompt), ("s5", s5_prompt)):
            for how in ("gold", "end2end"):
                p = build(q, how)
                rows.append({"key": f"{q['id']}|{system}|{how}", "question_id": q["id"],
                             "system": system, "input": how, **p})
    path = OUT / f"prompts_{a.set}.jsonl"
    with path.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    skipped = sum(r["messages"] is None for r in rows)  # prompts not built (reader found no exercise)
    print(f"{len(rows)} prompts -> {path} ({skipped} skipped: no exercise to retrieve for)")
    # D61: graph-v4 changes only the GraphRAG prompts, so system 5 alone is re-run on Kaggle
    part = OUT / f"prompts_{a.set}_s5.jsonl"
    with part.open("w", encoding="utf-8") as f:
        for row in rows:
            if row["system"] == "s5":
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"{sum(r['system'] == 's5' for r in rows)} system-5 prompts -> {part} (upload this one to Kaggle)")


if __name__ == "__main__":
    main()
