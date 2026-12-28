"""Step 4.4 - system 2: dense retrieval, meaning without rules (D51).

Version 2 · 2026-12-28 · comments and docstrings added, no change in behaviour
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
__version__ = "2"

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import K, finish, graph, run  # noqa: E402
from embeddings import exercise_vectors  # noqa: E402

IDS, VECS = exercise_vectors()  # loaded once when the module is imported
ROW = {eid: i for i, eid in enumerate(IDS)}  # exercise id -> its row in VECS


def answer(q: dict, r: dict) -> list[dict]:
    """System 2 for one question: the 3 nearest exercises by cosine (equipment ignored).

    Example: Overhead Cable Curl -> Lying Cable Curl (0.91), Standing Biceps Cable Curl (0.90), ... all with a cable.
    """
    eid = r["exercise_id"]
    if eid:
        query = VECS[ROW[eid]]  # the vector of the exercise to replace
    elif r.get("muscle"):
        rows = [ROW[x] for x in IDS if r["muscle"] in graph().primary[x]]
        query = VECS[rows].mean(axis=0)  # the average vector of the muscle's exercises ...
        query /= np.linalg.norm(query)  # ... made length 1 again
    else:                                   # the reader found nothing to search for
        return []
    sims = VECS @ query                     # cosine: the vectors are normalised
    order = np.argsort(-sims, kind="stable")  # most similar first; ties keep the file order
    picks = [(IDS[i], f"cosine {sims[i]:.2f} to the exercise") for i in order[: K + 1]]  # K + 1: the exercise itself (cosine 1) is dropped by finish()
    return finish(eid, picks)


if __name__ == "__main__":
    run("s2", answer)
