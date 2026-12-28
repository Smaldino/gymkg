"""Step 4.1 - check the movement patterns (D47) against your blind labels.

Version 2 · 2026-12-28 · comments and docstrings added, no change in behaviour
Version 1 · 2026-12-20 · first version

The check
    30 exercises drawn at random from the 622 (seed 47). You chose, for each, the pattern you
    think is right, WITHOUT seeing what patterns.py says (the page does not show it).
    This script compares your choice with patterns.py and prints the accuracy with its 95%
    interval, the accuracy per "try" (name / instruction / muscle / none) and every disagreement.
    The rules of patterns.py were frozen before the check and are not changed after it.

Reads   eval/pattern_check.json   (downloaded from the check page: exercise_id, pattern, done)
        data/processed/exercises_enriched.json
Run     uv run python src/graph/score_patterns.py
"""
__version__ = "2"

import json
import random
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "dataset" / "equip"))
from patterns import pattern      # noqa: E402
from score_rules import ci        # noqa: E402

ENRICHED = Path("data/processed/exercises_enriched.json")  # dataset-v1
ANSWERS = Path("eval/pattern_check.json")  # the user's blind labels from the check page
SEED, SIZE = 47, 30  # seed = the decision number (D47); 30 exercises


def sample(data: list[dict]) -> list[dict]:
    """The 30 exercises of the check: sorted by id first, so the draw does not depend on file order."""
    pool = sorted(data, key=lambda e: e["id"])
    return sorted(random.Random(SEED).sample(pool, SIZE), key=lambda e: e["name"])


def main() -> None:
    """Compare patterns.py with the user's 30 blind labels: accuracy with its interval, per try, and every disagreement."""
    data = json.loads(ENRICHED.read_text(encoding="utf-8"))
    chosen = sample(data)
    answers = {a["exercise_id"]: a for a in json.loads(ANSWERS.read_text(encoding="utf-8"))}
    missing = [e["name"] for e in chosen if not answers.get(e["id"], {}).get("done")]  # exercises the user has not finished
    if missing:
        sys.exit(f"Not finished: {len(missing)} exercises not marked done, e.g. {missing[:3]}")
    right, by_try, right_by_try, errors = 0, Counter(), Counter(), []  # agreements; cases and agreements per try; disagreements
    for e in chosen:
        p, how = pattern(e["name"], e["instructions"], e["primaryMuscles"])
        gold = answers[e["id"]]["pattern"]
        ok = p == gold
        right += ok
        by_try[how] += 1
        right_by_try[how] += ok
        if not ok:
            errors.append((e["name"], p, how, gold))
    print(f"{SIZE} exercises: patterns.py agrees with you on {right} ({right / SIZE:.3f}, {ci(right, SIZE)})")
    print("  by try:", ", ".join(f"{h} {right_by_try[h]}/{n}" for h, n in by_try.most_common()))
    for name, p, how, gold in errors:
        print(f"  - {name[:45]:45s} patterns.py {p:15s} ({how:11s}) you {gold}")


if __name__ == "__main__":
    main()
