"""Step 4.3 - system 1: the random baseline (D50).

Version 2 · 2026-12-28 · comments and docstrings added, no change in behaviour
Version 1 · 2026-12-20 · first version

What it does
    For each question: every other exercise that shares a primary muscle with the exercise to
    replace, then 3 of them at random. The equipment is IGNORED: it never looks at what is missing.
    It is the floor every real system must beat, and its violation rate measures how hard the
    constraints are (how often "same muscle" alone breaks them).

Same answer on every run: the random generator is seeded with "50-<question id>" (D50).

Run from the project folder:
    uv run python src/systems/s1_random.py                    # dev set, gold reading
    uv run python src/systems/s1_random.py --input end2end    # dev set, through the M3 reader
Writes  results/<set>/s1_<input>.jsonl
"""
__version__ = "2"

import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import K, finish, graph, run, target_muscles  # noqa: E402

SEED = 50  # the decision number (D50)


def answer(q: dict, r: dict) -> list[dict]:
    """System 1 for one question: 3 random exercises with the same primary muscle (equipment ignored).

    q: the question (its id seeds the generator); r: the reading (exercise_id, missing, ...).
    Example: d001 (Overhead Cable Curl, no cable) -> 3 random biceps exercises, whatever they need.
    """
    g = graph()
    muscles = target_muscles(r)
    if not muscles:                       # the reader found neither an exercise nor a muscle
        return []
    pool = sorted(x for x in g.ex if x != r["exercise_id"] and g.primary[x] & muscles)  # sorted: the sample must not depend on set order
    rnd = random.Random(f"{SEED}-{q['id']}")  # its own generator per question, e.g. seed "50-d001"
    picks = rnd.sample(pool, min(K, len(pool)))
    reason = f"random pick, same primary muscle ({', '.join(sorted(muscles))})"
    return finish(r["exercise_id"], [(p, reason) for p in picks])


if __name__ == "__main__":
    run("s1", answer)
