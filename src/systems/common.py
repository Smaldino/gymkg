"""Step 4.3 - what every system shares (D48): questions in, 3 suggestions out.

Version 2 · 2026-12-28 · comments and docstrings added, no change in behaviour
Version 1 · 2026-12-20 · first version (D48, D49)

What it gives the systems
    questions(set_name)       the questions of a set: "dev" (D49, questions_dev.jsonl) or
                              "test" (D45, questions_v1.jsonl; run once, in M6)
    reading(q, how)           what a system receives for one question (D48):
                                "gold"    the reading stored with the question (exercise_id, mode,
                                          missing, allowed): certain, so systems are compared alone
                                "end2end" the M3 reader applied to the raw sentence: its mistakes count
    finish(eid, picks)        the D48 output rules on a ranked list of (id, reason):
                              drop the exercise to replace, drop repeats, keep the first 3
    write(rows, ...)          one JSONL file per system, set and input:
                              results/<set>/<system>_<input>.jsonl
    run(system, answer)       the command line shared by every system:
                              --set dev|test (default dev) --input gold|end2end (default gold)

Output line (D48)
    {"question_id", "system", "input", "suggestions": [{"id", "reason"}, ...]}
    fewer than 3 suggestions are written as they are; the scorer counts each missing one as invalid.
"""
__version__ = "2"

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]  # the src/ folder
sys.path.insert(0, str(ROOT / "graph"))
from check_graph import PythonGraph  # noqa: E402  graph-v2 from the CSV files, the D37 rule

SETS = {"dev": Path("data/questions/questions_dev.jsonl"),     # D49: build and tune here
        "test": Path("data/questions/questions_v1.jsonl")}     # D45: run once, in M6
K = 3                                                          # D48: exactly 3 suggestions

_graph = None  # the PythonGraph, created the first time graph() is called


def graph() -> PythonGraph:
    """The graph, loaded once and shared by every system in the same run."""
    global _graph
    if _graph is None:
        _graph = PythonGraph()
    return _graph


def questions(set_name: str) -> list[dict]:
    """All questions of the "dev" or "test" set, one dict per line of its JSONL file."""
    with SETS[set_name].open(encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def reading(q: dict, how: str) -> dict:
    """The input a system receives (D48): exercise_id, mode, missing, allowed, muscle."""
    # Example, gold, for q001 ("...instead of concentration curls? I have no dumbbell."):
    # {"exercise_id": "Concentration_Curls", "mode": "missing", "missing": ["dumbbell"], "allowed": [], "muscle": None}
    if how == "gold":
        return {"exercise_id": q.get("exercise_id"), "mode": q["mode"],
                "missing": list(q.get("missing", [])), "allowed": list(q.get("allowed", [])),
                "muscle": q.get("muscle")}
    sys.path.insert(0, str(ROOT / "questions"))
    from reader import read                        # loaded only for end-to-end runs
    r = read(q["question"])
    return {k: r.get(k) for k in ("exercise_id", "mode", "missing", "allowed", "muscle")}


def target_muscles(r: dict) -> set[str]:
    """The primary muscles of the exercise to replace (or the muscle the question names)."""
    if r["exercise_id"]:
        return set(graph().primary[r["exercise_id"]])
    return {r["muscle"]} if r.get("muscle") else set()


def finish(eid: str | None, picks: list[tuple[str, str]]) -> list[dict]:
    """D48 rules: never the exercise itself, no repeats, at most K, best first."""
    # Example: eid "A", picks [("A", ..), ("B", ..), ("B", ..), ("C", ..), ("D", ..), ("E", ..)] -> B, C, D
    out, seen = [], {eid}
    for pid, reason in picks:
        if pid in seen:
            continue
        seen.add(pid)
        out.append({"id": pid, "reason": reason})
        if len(out) == K:
            break
    return out


def write(rows: list[dict], system: str, set_name: str, how: str) -> Path:
    """Write a system's answers to results/<set>/<system>_<input>.jsonl and return that path."""
    path = Path("results") / set_name / f"{system}_{how}.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return path


def run(system: str, answer) -> None:
    """answer(q, reading) -> list of {"id", "reason"}; runs it on every question of the set."""
    ap = argparse.ArgumentParser(description=f"run system {system}")
    ap.add_argument("--set", choices=sorted(SETS), default="dev")
    ap.add_argument("--input", choices=["gold", "end2end"], default="gold")
    a = ap.parse_args()
    rows = []
    for q in questions(a.set):
        r = reading(q, a.input)
        rows.append({"question_id": q["id"], "system": system, "input": a.input,  # one output line per question
                     "suggestions": answer(q, r)})
    path = write(rows, system, a.set, a.input)
    short = sum(len(row["suggestions"]) < K for row in rows)  # answers with fewer than 3 suggestions
    print(f"{system} · {a.set} · {a.input}: {len(rows)} questions -> {path}"
          f" ({short} with fewer than {K} suggestions)")
