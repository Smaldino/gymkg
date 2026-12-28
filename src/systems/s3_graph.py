"""Step 4.5 - system 3: graph filter + ranking, no LLM (D53).

Version 4 · 2026-12-28 · comments and docstrings added, no change in behaviour
Version 3 · 2026-12-23 · same deltoid head +2 (D61, graph-v4)
Version 2 · 2026-12-22 · ranked() returns the whole D53 order, reused by GraphRAG (D58); answers unchanged
Version 1 · 2026-12-20 · first version (Python; the same query in Cypher is checked in D54)

What it does, in two stages
    1. FILTER (the rules, exact): keep the exercises that
         - share a primary muscle with the exercise to replace, and
         - are allowed by the D37 rule on graph-v4 (they need nothing that is missing).
       So system 3 can never break a constraint: the graph guarantees it.
    2. RANK (similarity, a judgement): order the candidates by a score built from the graph's
       facts about the exercise to replace, and keep the top 3:
            same movement pattern (D47)             +3
            same deltoid head (D61, shoulders only) +2   ("other" means no clear head: no bonus)
            same mechanic (compound / isolation)    +1
            same force (push / pull / static)       +1
            secondary muscles in common             +1 x Jaccard overlap (0-1; 0 if neither has any)
            same level                              +0.5
       Ties (frequent: many candidates reach the maximum, 6.5, or 8.5 for shoulders) are broken by the cosine
       similarity of the D51 vectors, then by id. The weights were fixed before any result was
       seen and are checked once on the dev set (D55), never on the test set (D49).
    A question with a muscle but no exercise ("what for chest?") has nothing to compare with:
    candidates = allowed exercises of that muscle, ranked by cosine to the muscle's average vector.

Reason (D53): the facts that matched and the score, e.g.
    "allowed (needs none of: bench); same pattern press_flat; compound; push; ...; score 6.50; cosine 0.83"
    for "only X": "allowed (needs only: bands, dumbbell); ..."

Run from the project folder:
    uv run python src/systems/s3_graph.py                    # dev set, gold reading
    uv run python src/systems/s3_graph.py --input end2end
Writes  results/<set>/s3_<input>.jsonl
"""
__version__ = "4"

import csv
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import K, finish, graph, run, target_muscles  # noqa: E402
from embeddings import exercise_vectors  # noqa: E402

# points for each fact a candidate shares with the exercise to replace (fixed before any result, D53)
WEIGHTS = {"pattern": 3.0, "head": 2.0, "mechanic": 1.0, "force": 1.0, "secondary": 1.0, "level": 0.5}  # D53, D61

IDS, VECS = exercise_vectors()  # the system-2 vectors, used only to break ties
ROW = {eid: i for i, eid in enumerate(IDS)}  # exercise id -> its row in VECS
SECONDARY = defaultdict(set)  # exercise id -> its secondary muscles (for the Jaccard share)
with Path("data/graph/edges_secondary.csv").open(encoding="utf-8", newline="") as f:
    for r in csv.DictReader(f):
        SECONDARY[r["exercise_id"]].add(r["muscle"])


def candidates(r: dict) -> list[str]:
    """Stage 1: same primary muscle and allowed by D37 (graph-v4)."""
    # Example: Barbell Bench Press, missing ["bench"] -> the 34 chest exercises that need no bench
    g = graph()
    muscles = target_muscles(r)
    return sorted(x for x in g.ex if x != r["exercise_id"] and g.primary[x] & muscles
                  and g.allowed(x, r["missing"]))


def score(x: str, t: str) -> tuple[float, list[str]]:
    """Stage 2: the D53 score of candidate x against the exercise to replace t, and what matched."""
    # Example: x = Machine Bench Press, t = Barbell Bench Press -> pattern 3 + compound 1 + push 1
    # + secondary {shoulders, triceps} 2/2 = 1 + level 0.5 = 6.50, with matched = the five facts.
    X, T = graph().ex[x], graph().ex[t]
    s, matched = 0.0, []  # the score, and the facts that earned points (they become the reason line)
    if X["pattern"] == T["pattern"]:
        s += WEIGHTS["pattern"]
        matched.append(f"same pattern {X['pattern']}")
    if X.get("delt_head") not in ("", None, "other") and X["delt_head"] == T.get("delt_head"):  # D61; "other" = no head
        s += WEIGHTS["head"]
        matched.append(f"same head {X['delt_head']} delt")
    for key in ("mechanic", "force"):
        if X[key] and X[key] == T[key]:  # an empty value never matches
            s += WEIGHTS[key]
            matched.append(X[key])
    a, b = SECONDARY[x], SECONDARY[t]
    if a | b:
        share = len(a & b) / len(a | b)  # Jaccard: shared / all secondary muscles
        if share:
            s += WEIGHTS["secondary"] * share
            matched.append(f"secondary {', '.join(sorted(a & b))}")
    if X["level"] == T["level"]:
        s += WEIGHTS["level"]
        matched.append(f"level {X['level']}")
    return s, matched


def ranked(r: dict) -> list[tuple[str, str]]:
    """Every candidate in the D53 order (score, then cosine, then id), with its reason line.

    Used by answer() (top 3) and by GraphRAG (top 10, D58), so both see the same order.
    """
    t = r["exercise_id"]  # the exercise to replace (None for a question about a muscle)
    cands = candidates(r)
    if not cands:
        return []
    if r["mode"] == "missing":
        allowed = f"allowed (needs none of: {', '.join(r['missing'])})"
    else:
        allowed = f"allowed (needs only: {', '.join(r['allowed']) or 'no equipment'})"
    if t:
        query = VECS[ROW[t]]
    else:                                     # a muscle only: compare with the muscle's average
        query = VECS[[ROW[x] for x in cands]].mean(axis=0)
        query /= np.linalg.norm(query)
    order = []  # (-score, -cosine, id, reason): sorting it gives best score first, then highest cosine, then id
    for x in cands:
        s, matched = score(x, t) if t else (0.0, [])  # no exercise to compare with: score 0, the cosine decides
        cos = float(VECS[ROW[x]] @ query)
        reason = f"{allowed}; {'; '.join(matched) or 'no shared facts'}; score {s:.2f}; cosine {cos:.2f}"
        order.append((-round(s, 6), -round(cos, 6), x, reason))  # rounded so float noise cannot change the order
    order.sort()
    return [(x, reason) for _, _, x, reason in order]


def answer(q: dict, r: dict) -> list[dict]:
    """System 3 for one question: the top 3 of ranked(); never breaks a constraint (stage 1 filters)."""
    return finish(r["exercise_id"], ranked(r)[: K + 1])


if __name__ == "__main__":
    run("s3", answer)
