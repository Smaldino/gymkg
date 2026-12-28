"""Step 4.5 - check system 3 twice (D54): Python on the CSV files vs Cypher in Neo4j.

Version 2 · 2026-12-28 · comments and docstrings added, no change in behaviour
Version 1 · 2026-12-20 · first version

For every question of the dev set (gold reading) it compares:
    1. the candidate set (stage 1: same primary muscle + D37), exactly;
    2. the score of every candidate (stage 2), within 1e-9;
    3. the final 3 answers after the cosine tie-break, in order.
Expected (D54): 30/30 questions equal. Any difference is a bug to fix before scoring (D55).

Run from the project folder, with Neo4j running and graph-v3 loaded:
    uv run python src/systems/check_systems.py
"""
__version__ = "2"

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import s3_graph as py  # noqa: E402  the Python version (D53)
from common import K, questions, reading  # noqa: E402
from s3_cypher import candidates as cypher_candidates, connect  # noqa: E402

TOLERANCE = 1e-9  # two scores closer than this count as equal (float arithmetic)


def top(scores: dict[str, float], target: str) -> list[str]:
    """The D53 order: score, then cosine, then id; the first K."""
    q = py.VECS[py.ROW[target]]  # the vector of the exercise to replace, for the cosine tie-break
    return sorted(scores, key=lambda x: (-round(scores[x], 6), -round(float(py.VECS[py.ROW[x]] @ q), 6), x))[:K]


def main() -> None:
    """Run system 3 in Python and in Cypher on the 30 dev questions and compare candidates, scores and top 3."""
    driver, db = connect()
    if driver is None:
        sys.exit(f"Cannot run the check: {db}. Start Neo4j and load graph-v3 (load_neo4j.py).")
    equal, problems = 0, []  # questions with identical results; (question id, what differs)
    with driver:
        qs = questions("dev")
        for q in qs:
            r = reading(q, "gold")
            t = r["exercise_id"]
            p_cands = py.candidates(r)
            p_scores = {x: py.score(x, t)[0] for x in p_cands}  # Python: candidate -> score
            c_scores = cypher_candidates(driver, db, t, r["missing"], py.WEIGHTS)  # Cypher: candidate -> score
            issues = []
            if set(p_scores) != set(c_scores):
                only_p = sorted(set(p_scores) - set(c_scores))[:3]
                only_c = sorted(set(c_scores) - set(p_scores))[:3]
                issues.append(f"candidates differ: {len(p_scores)} vs {len(c_scores)} "
                              f"(only Python {only_p}, only Cypher {only_c})")
            else:
                bad = [x for x in p_scores if abs(p_scores[x] - c_scores[x]) > TOLERANCE]
                if bad:
                    x = bad[0]
                    issues.append(f"{len(bad)} scores differ, e.g. {x}: {p_scores[x]:.4f} vs {c_scores[x]:.4f}")
                if top(p_scores, t) != top(c_scores, t):
                    issues.append(f"top 3 differ: {top(p_scores, t)} vs {top(c_scores, t)}")
            if issues:
                problems.append((q["id"], issues))
            else:
                equal += 1
            print(f"  {q['id']}: {len(c_scores):3d} candidates  {'ok' if not issues else 'DIFFERENT'}")
    print(f"\nsystem 3, Python vs Cypher on dev: {equal}/{len(qs)} questions equal")
    for qid, issues in problems:
        print(f"  - {qid}: " + "; ".join(issues))
    if problems:
        sys.exit(1)


if __name__ == "__main__":
    main()
