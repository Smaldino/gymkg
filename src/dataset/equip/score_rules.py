"""Score the rule labeller against the hand labels.

Version 1 · 2026-12-02 · first version: reads the single label column `gold` (label files
version 3, D19) and matches hand-labelled rows to mentions by overlapping text span, so the
score still works when extract.py changes and the mention numbers shift.

Input
  data/processed/equipment_mentions_labelled.csv   mentions + "role" column (enrich.py)
  data/raw/exercises.json                          exercise categories (kept = strength, powerlifting; D10)
  eval/test_mentions.csv, eval/gold_mentions.csv   hand labels, one column "gold"
Output (printed)
  for test and dev, on all mentions and on kept categories only:
  accuracy, macro-F1, the every-mention-REQUIRED baseline, the confusion matrix,
  every error, and the rows that no longer match a mention (to relabel).

A hand-labelled row matches a mention when both are in the same exercise and sentence, their
character spans overlap, and the mention's item equals the hand-labelled item. A row whose
item changed (for example "Smith machine" now linked to smith machine, not rack) does not
match: it is listed as "to relabel", never scored against the wrong item.

Run from the project folder:  uv run python src/dataset/equip/score_rules.py
"""
__version__ = "1"

import json
from collections import Counter
from pathlib import Path

import pandas as pd

MENTIONS = Path("data/processed/equipment_mentions_labelled.csv")
RAW = Path("data/raw/exercises.json")
LABELS = {"test": Path("eval/test_mentions.csv"), "dev": Path("eval/gold_mentions.csv")}
ROLES = ["REQUIRED", "ALTERNATIVE", "OPTIONAL", "NOT_NEEDED"]
KEPT = {"strength", "powerlifting"}


def match(row, by_sentence):
    """Return the predicted role of the mention that covers this hand-labelled row, or None."""
    a, b = int(row["start"]), int(row["start"]) + len(str(row["surface"]))
    for m in by_sentence.get((row["exercise_id"], int(row["sent_idx"])), []):
        s, e = int(m["start"]), int(m["start"]) + len(str(m["surface"]))
        if s < b and a < e and m["label"] == row["label"]:      # overlapping span, same item
            return m["role"]
    return None


def macro_f1(gold, pred):
    """Mean F1 over the roles present in gold or pred (F1 = 2PR / (P + R))."""
    f1s = []
    for r in ROLES:
        tp = sum(g == r and p == r for g, p in zip(gold, pred))
        fp = sum(g != r and p == r for g, p in zip(gold, pred))
        fn = sum(g == r and p != r for g, p in zip(gold, pred))
        if tp + fp + fn:
            f1s.append(0.0 if tp == 0 else 2 * tp / (2 * tp + fp + fn))
    return sum(f1s) / len(f1s)


def report(name, path, by_sentence, category):
    labels = pd.read_csv(path)
    rows, unmatched = [], []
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
        base = sum(x == "REQUIRED" for x in g) / len(g)
        print(f"  {subset:16s} n={len(sel):3d}  accuracy={acc:.3f} ({sum(x == y for x, y in sel)}/{len(sel)})"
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
    m = pd.read_csv(MENTIONS)
    by_sentence = {}
    for _, r in m.iterrows():
        by_sentence.setdefault((r["exercise_id"], int(r["sent_idx"])), []).append(r)
    category = {e["id"]: e["category"] for e in json.loads(RAW.read_text(encoding="utf-8"))}
    print("mention roles:", dict(Counter(m["role"])))
    for name, path in LABELS.items():
        report(name, path, by_sentence, category)


if __name__ == "__main__":
    main()
