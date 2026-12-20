"""Step 4.4 - system 2: dense retrieval, meaning without rules (D51).

Version 1 · 2026-12-20 · first version

What it does
    The "R" of RAG on its own: the 3 exercises whose vectors are closest (cosine similarity)
    to the vector of the exercise to replace. It does NOT look at the constraints, so it shows
    what meaning alone achieves; similar exercises tend to need the same equipment, which is the
    gap the graph should fill.

Choices (D51)
    1. exercise text = name + all instructions (embeddings.py)
    2. query = the exercise to replace, in the same format, NOT the user's sentence: "no bench"
       contains "bench" and would pull the query towards bench exercises (embeddings handle
       negation badly; a point for the report)
    3. model all-MiniLM-L6-v2, no equipment filter; reason "cosine 0.83 to the exercise"
    A question with no exercise but a muscle ("what for chest?") is answered with the exercises
    of that muscle closest to their own average vector.

Run from the project folder:
    uv run python src/systems/s2_dense.py                    # dev set, gold reading
    uv run python src/systems/s2_dense.py --input end2end
Writes  results/<set>/s2_<input>.jsonl
"""
__version__ = "1"

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import K, finish, graph, run  # noqa: E402
from embeddings import exercise_vectors  # noqa: E402

IDS, VECS = exercise_vectors()
ROW = {eid: i for i, eid in enumerate(IDS)}


def answer(q: dict, r: dict) -> list[dict]:
    eid = r["exercise_id"]
    if eid:
        query = VECS[ROW[eid]]
    elif r.get("muscle"):
        rows = [ROW[x] for x in IDS if r["muscle"] in graph().primary[x]]
        query = VECS[rows].mean(axis=0)
        query /= np.linalg.norm(query)
    else:                                   # the reader found nothing to search for
        return []
    sims = VECS @ query                     # cosine: the vectors are normalised
    order = np.argsort(-sims, kind="stable")
    picks = [(IDS[i], f"cosine {sims[i]:.2f} to the exercise") for i in order[: K + 1]]
    return finish(eid, picks)


if __name__ == "__main__":
    run("s2", answer)
