"""Step 3.5 - measure the question reader (D43) on a labelled question file.

Version 2 · 2026-12-28 · comments and docstrings added, no change in behaviour
Version 1 · 2026-12-19 · first version

What is measured, per question
    exercise     the reader found the right exercise to replace (or the right muscle, or correctly
                 said "not found" when the exercise is not in the dataset)
    constraints  the reader found exactly the right type (missing / only) and the right items
    both         both of the above: the question is read correctly end to end
    Each with its 95% Wilson interval, and the exercise accuracy split by link method
    (exact / fuzzy / embedding / not found), so the report can say which tier fails.

Input files (one JSON object per line), all with the same fields:
    question, exercise_id (or null), muscle (or null), mode ("missing" | "only"),
    missing (list, for mode "missing"), allowed (list, for mode "only")
    eval/reader_dev.jsonl              17 development questions (written while building the reader)
    data/questions/questions_v1.jsonl  the 110 generated test questions (easy: lexicon words)
    eval/friends_questions.jsonl       real questions written by friends (the fair test)

Prints  the three accuracies with intervals, the accuracy per link method, every error

Run from the project folder:  uv run python src/questions/score_reader.py eval/reader_dev.jsonl
"""
__version__ = "2"

import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "dataset" / "equip"))
from reader import read      # noqa: E402
from score_rules import ci   # noqa: E402  the same 95% interval as every other score


def constraints_ok(expected: dict, got: dict) -> bool:
    """True when the reader found the same mode and exactly the same items as the label.

    For "only" the allowed items are compared; for "missing" the missing items. Example: expected
    missing ["bench"], got missing ["bench", "rack"] -> False (one extra item is already an error).
    """
    if expected["mode"] != got["mode"]:
        return False
    if expected["mode"] == "only":
        return sorted(expected.get("allowed", [])) == got["allowed"]
    return sorted(expected.get("missing", [])) == got["missing"]


def main() -> None:
    """Score the reader on every labelled file given on the command line (default: the dev file)."""
    paths = sys.argv[1:] or ["eval/reader_dev.jsonl"]
    for path in paths:
        rows = [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]
        n = len(rows)
        ok = Counter()  # "exercise" / "constraints" / "both" -> questions right
        by_method, right_by_method = Counter(), Counter()  # link method -> questions; -> right exercise
        errors = []
        for q in rows:
            r = read(q["question"])
            ex = r["exercise_id"] == q.get("exercise_id") and r["muscle"] == q.get("muscle")  # right exercise AND right muscle (both None for an exercise question)
            co = constraints_ok(q, r)
            ok["exercise"] += ex
            ok["constraints"] += co
            ok["both"] += ex and co
            by_method[r["link_method"]] += 1
            right_by_method[r["link_method"]] += ex
            if not (ex and co):
                errors.append((q, r, ex, co))
        print(f"\n=== {path}: {n} questions")
        for k in ("exercise", "constraints", "both"):
            print(f"  {k:12s} {ok[k] / n:.3f} ({ok[k]}/{n}, {ci(ok[k], n)})")
        print("  exercise accuracy by link method:",
              ", ".join(f"{m} {right_by_method[m]}/{c}" for m, c in by_method.most_common()))
        for q, r, ex, co in errors:
            exp = q.get("exercise_id") or (f"muscle {q.get('muscle')}" if q.get("muscle") else "not in dataset")
            got = r["exercise_id"] or (f"muscle {r['muscle']}" if r["muscle"] else "not found")
            what = []
            if not ex:
                what.append(f"exercise {got} (expected {exp}, {r['link_method']} {r['link_score']})")
            if not co:
                e_items = q.get("allowed") if q["mode"] == "only" else q.get("missing")
                g_items = r["allowed"] if r["mode"] == "only" else r["missing"]
                what.append(f"{r['mode']} {g_items} (expected {q['mode']} {e_items})")
            print(f"   - {q['question'][:70]}\n       {'; '.join(what)}")


if __name__ == "__main__":
    main()
