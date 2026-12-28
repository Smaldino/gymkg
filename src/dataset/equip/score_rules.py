"""Score the rule labeller against the hand labels.

Version 3 · 2026-12-28 · comments and docstrings added, no change in behaviour
Version 2 · 2026-12-18 · 95% confidence interval (Wilson) on every accuracy; dev labels read from
                         eval/dev_mentions.csv (renamed from gold_mentions.csv, D30)
Version 1 · 2026-12-02 · first version: reads the single label column `gold` (label files
version 3, D19) and matches hand-labelled rows to mentions by overlapping text span, so the
score still works when extract.py changes and the mention numbers shift.

Input
  data/processed/equipment_mentions_labelled.csv   mentions + "role" column (enrich.py)
  data/raw/exercises.json                          exercise categories (kept = strength, powerlifting; D10)
  eval/test_mentions.csv, eval/dev_mentions.csv    hand labels, one column "gold"
Output (printed)
  for test and dev, on all mentions and on kept categories only:
  accuracy with its 95% confidence interval, macro-F1, the every-mention-REQUIRED baseline, the confusion matrix,
  every error, and the rows that no longer match a mention (to relabel).

A hand-labelled row matches a mention when both are in the same exercise and sentence, their
character spans overlap, and the mention's item equals the hand-labelled item. A row whose
item changed (for example "Smith machine" now linked to smith machine, not rack) does not
match: it is listed as "to relabel", never scored against the wrong item.

Run from the project folder:  uv run python src/dataset/equip/score_rules.py
"""
__version__ = "3"

import json
from collections import Counter
from math import sqrt
from pathlib import Path

import pandas as pd

MENTIONS = Path("data/processed/equipment_mentions_labelled.csv")  # the rules' predictions (role column)
RAW = Path("data/raw/exercises.json")  # only for each exercise's category
LABELS = {"test": Path("eval/test_mentions.csv"), "dev": Path("eval/dev_mentions.csv")}  # the two hand-labelled sets (D30)
ROLES = ["REQUIRED", "ALTERNATIVE", "OPTIONAL", "NOT_NEEDED"]  # the four roles, in the order of the confusion matrix
KEPT = {"strength", "powerlifting"}  # the categories kept in the dataset (D10)


def match(row, by_sentence):
    """Return the predicted role of the mention that covers this hand-labelled row, or None."""
    a, b = int(row["start"]), int(row["start"]) + len(str(row["surface"]))  # character span of the hand-labelled words
    for m in by_sentence.get((row["exercise_id"], int(row["sent_idx"])), []):
        s, e = int(m["start"]), int(m["start"]) + len(str(m["surface"]))
        if s < b and a < e and m["label"] == row["label"]:      # overlapping span, same item
            return m["role"]
    return None


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% confidence interval (Wilson score) for a proportion k/n.

    Small test sets make a single number look more precise than it is: on 60 mentions one
    label moves accuracy by 1.7 points. The Wilson interval stays inside [0, 1] and works
    near 0 and 1, where the simple p +/- 1.96*sqrt(p(1-p)/n) does not.
    """
    if n == 0:
        return 0.0, 0.0
    p = k / n
    # Worked example: k = 52, n = 60 -> p = 0.867, interval about 0.758-0.931.
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0.0, centre - half), min(1.0, centre + half)


def ci(k: int, n: int) -> str:
    """The interval as text, e.g. '95% CI 0.886-0.991'."""
    lo, hi = wilson(k, n)
    return f"95% CI {lo:.3f}-{hi:.3f}"


def macro_f1(gold, pred):
    """Mean F1 over the roles present in gold or pred (F1 = 2PR / (P + R))."""
    # Example: gold [R, R, O], pred [R, O, O] -> F1(REQUIRED) = 0.67, F1(OPTIONAL) = 0.67, macro = 0.67.
    f1s = []
    for r in ROLES:
        tp = sum(g == r and p == r for g, p in zip(gold, pred))  # true positives of role r
        fp = sum(g != r and p == r for g, p in zip(gold, pred))  # predicted r, gold is something else
        fn = sum(g == r and p != r for g, p in zip(gold, pred))  # gold r, predicted something else
        if tp + fp + fn:
            f1s.append(0.0 if tp == 0 else 2 * tp / (2 * tp + fp + fn))
    return sum(f1s) / len(f1s)


def report(name, path, by_sentence, category):
    """Print accuracy (with interval), macro-F1, baseline, confusion matrix and errors for one label file.

    name: "test" or "dev"; path: its CSV; by_sentence: mentions grouped by (exercise, sentence);
    category: exercise id -> dataset category (to split kept / dropped exercises).
    """
    labels = pd.read_csv(path)
    rows, unmatched = [], []  # (hand row, predicted role, kept?) and rows no mention covers
    for _, r in labels.iterrows():
        pred = match(r, by_sentence)
        if pred is None:
            unmatched.append(r)
        else:
            rows.append((r, pred, category[r["exercise_id"]] in KEPT))
    print(f"\n=== {name}: {len(labels)} hand-labelled mentions, {len(rows)} matched, {len(unmatched)} to relabel")
    for subset, keep in (("all", lambda k: True), ("kept categories", lambda k: k)):
        sel = [(r["gold"], p) for r, p, k in rows if keep(k)]
        g, p = [x for x, _ in sel], [y for _, y in sel]
        acc = sum(x == y for x, y in sel) / len(sel)
        base = sum(x == "REQUIRED" for x in g) / len(g)  # baseline: call every mention REQUIRED
        right = sum(x == y for x, y in sel)
        print(f"  {subset:16s} n={len(sel):3d}  accuracy={acc:.3f} ({right}/{len(sel)}, {ci(right, len(sel))})"
              f"  macro-F1={macro_f1(g, p):.3f}  all-REQUIRED baseline={base:.3f}")
    g, p = [r["gold"] for r, _, _ in rows], [x for _, x, _ in rows]
    print("  confusion (rows = gold, columns = rules):")
    print("  " + " " * 12 + "".join(f"{x[:8]:>10s}" for x in ROLES))
    for x in ROLES:
        print(f"  {x:12s}" + "".join(f"{sum(1 for a, b in zip(g, p) if a == x and b == c):10d}" for c in ROLES))
    print("  errors:")
    for r, pred, kept in rows:
        if r["gold"] != pred:
            print(f"   {r['mention_id']:5d} {r['name'][:36]:36s} {r['label']:13s} gold {r['gold']:11s} rules {pred:11s}"
                  f" {'kept' if kept else 'dropped'} | {str(r['sentence'])[:90]}")
    if unmatched:
        print("  to relabel (the item of this text changed, or the mention is gone):")
        for r in unmatched:
            print(f"   {r['mention_id']:5d} {r['name'][:36]:36s} old item {r['label']:13s} \"{r['surface']}\"")


def main():
    """Load the labelled mentions once and score them against both hand-labelled files."""
    m = pd.read_csv(MENTIONS)
    by_sentence = {}  # (exercise id, sentence index) -> the mentions in that sentence
    for _, r in m.iterrows():
        by_sentence.setdefault((r["exercise_id"], int(r["sent_idx"])), []).append(r)
    category = {e["id"]: e["category"] for e in json.loads(RAW.read_text(encoding="utf-8"))}
    print("mention roles:", dict(Counter(m["role"])))
    for name, path in LABELS.items():
        report(name, path, by_sentence, category)


if __name__ == "__main__":
    main()
