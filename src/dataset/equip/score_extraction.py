"""Score the extraction check (D28): precision and recall of extract.py on a blind sample.

Version 3 · 2026-12-28 · comments and docstrings added, no change in behaviour
Version 2 · 2026-12-18 · 95% confidence interval (Wilson) on precision and recall
Version 1 · 2026-12-17 · first version

What is compared
    For each exercise in eval/extraction_sample.csv the user listed, blind, every equipment
    item the instructions mention, in any role (needed, optional, alternative, "do not use"),
    as the real item it refers to (a Smith machine's bar is "smith machine").
    The extractor's answer is the set of item labels it found in that exercise
    (data/processed/equipment_mentions.csv, every mention, before any role is decided).
    The unit is one (exercise, item) pair:
        true positive   the user and the extractor both list the item
        false negative  the user lists it, the extractor does not   -> a MISS (lowers recall)
        false positive  the extractor lists it, the user does not   -> a WRONG FIND (lowers precision)
    Items the user wrote under "other" are not in the gazetteer, so they are always misses.

Baseline
    The dataset's own equipment field (one value per exercise), read as a one-item list.
    It shows how much the text adds over the field alone.

Reads   eval/extraction_sample.csv, eval/extraction_check.json (downloaded from the check page),
        data/processed/equipment_mentions.csv, data/processed/exercises_filtered.json
Prints  micro precision / recall (each with its 95% interval) / F1 for the extractor and the baseline, then every miss
        and wrong find with its exercise, so each one can be explained.

Run from the project folder:  uv run python src/dataset/equip/score_extraction.py
"""
__version__ = "3"

import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from extract import GAZETTEER  # noqa: E402  the item labels, one source of truth
from score_rules import ci      # noqa: E402  the same 95% interval as the role scores

SAMPLE = Path("eval/extraction_sample.csv")  # the blind sample of exercises shown on the check page
ANSWERS = Path("eval/extraction_check.json")  # the user's answers downloaded from that page
MENTIONS = Path("data/processed/equipment_mentions.csv")  # what extract.py found
FILTERED = Path("data/processed/exercises_filtered.json")  # for the baseline: the dataset's own equipment field


def prf(tp: int, fp: int, fn: int) -> tuple[float, float, float]:
    """Precision, recall and F1 from counts; 0.0 when a denominator is empty."""
    # Example: tp = 90, fp = 5, fn = 10 -> precision 0.947, recall 0.900, F1 0.923.
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    f = 2 * p * r / (p + r) if p + r else 0.0
    return p, r, f


def compare(gold: dict[str, set], pred: dict[str, set]) -> tuple[int, list, list]:
    """Count (exercise, item) pairs: true positives, misses, wrong finds."""
    # gold / pred: exercise id -> set of item labels. Example: gold {bench, barbell}, pred {bench, rack}
    # -> 1 true positive, miss (ex, barbell), wrong find (ex, rack).
    tp, misses, wrong = 0, [], []
    for ex_id, items in gold.items():
        found = pred.get(ex_id, set())
        tp += len(items & found)
        misses += [(ex_id, item) for item in sorted(items - found)]
        wrong += [(ex_id, item) for item in sorted(found - items)]
    return tp, misses, wrong


def report(title: str, gold: dict, pred: dict, names: dict, show: bool) -> None:
    """Print precision, recall (each with its 95% interval) and F1; with show=True also every miss and wrong find."""
    tp, misses, wrong = compare(gold, pred)
    p, r, f = prf(tp, len(wrong), len(misses))
    print(f"{title:<28} precision {p:.3f} ({tp}/{tp + len(wrong)}, {ci(tp, tp + len(wrong))})   "
          f"recall {r:.3f} ({tp}/{tp + len(misses)}, {ci(tp, tp + len(misses))})   F1 {f:.3f}")
    if show:
        print(f"  misses ({len(misses)}): the user lists the item, the extractor does not")
        for ex_id, item in misses:
            print(f"    {names[ex_id]:<45} {item}")
        print(f"  wrong finds ({len(wrong)}): the extractor lists the item, the user does not")
        for ex_id, item in wrong:
            print(f"    {names[ex_id]:<45} {item}")


def main() -> None:
    """Score the extractor and the dataset-field baseline on the blind extraction sample (D28)."""
    with SAMPLE.open(encoding="utf-8", newline="") as f:
        sample = {row["exercise_id"]: row["name"] for row in csv.DictReader(f)}  # exercise id -> name

    answers = {a["exercise_id"]: a for a in json.loads(ANSWERS.read_text(encoding="utf-8"))}
    missing = sorted(set(sample) - set(answers))  # sample exercises with no answer at all
    unfinished = sorted(i for i, a in answers.items() if i in sample and not a.get("done"))
    if missing or unfinished:
        raise SystemExit(f"Not finished: {len(missing)} exercises missing, "
                         f"{len(unfinished)} not marked done: {(missing + unfinished)[:5]} ...")

    # The user's list: ticked items plus free-text "other" items (comma-separated).
    gold = {}
    for ex_id in sample:
        a = answers[ex_id]
        others = {"other: " + o.strip().lower() for o in a.get("other", "").split(",") if o.strip()}
        gold[ex_id] = set(a.get("items", [])) | others

    # The extractor's list: every item label found in the exercise, any role.
    pred = defaultdict(set)
    with MENTIONS.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            if row["exercise_id"] in sample:
                pred[row["exercise_id"]].add(row["label"])

    # Baseline: the dataset field alone, kept only if it names a real item.
    items = {label for label, _ in GAZETTEER}  # every item the extractor can find
    field = {e["id"]: e.get("equipment") for e in json.loads(FILTERED.read_text(encoding="utf-8"))}
    baseline = {i: ({field[i]} if field.get(i) in items else set()) for i in sample}

    pairs = sum(len(v) for v in gold.values())
    print(f"{len(sample)} exercises, {pairs} (exercise, item) pairs listed by the user, "
          f"{sum(1 for v in gold.values() if not v)} exercises with no item")
    report("extractor (extract.py v3)", gold, pred, sample, show=True)
    report("baseline (dataset field)", gold, baseline, sample, show=False)


if __name__ == "__main__":
    main()
