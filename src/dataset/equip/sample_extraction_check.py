"""Pick the exercises for the extraction check (D28): does extract.py find every item?

Version 3 · 2026-12-28 · comments and docstrings added, no change in behaviour
Version 2 · 2026-12-18 · dev labels read from eval/dev_mentions.csv (renamed, D30); same sample
Version 1 · 2026-12-17 · first version

Why
    The hand labels in eval/ judge the ROLE of mentions that extract.py already found.
    They cannot show an item the extractor MISSED. The extraction check measures that:
    the user reads a random sample of exercises, blind, and lists every equipment item
    the instructions mention; score_extraction.py compares that list with the extractor.

How the sample is drawn
    - from the 622 kept exercises (D10), including those with no mention at all,
      because an exercise where the extractor found nothing may be exactly a miss;
    - exercises that appear in the hand-label files are left out: the rules were tuned
      on them, so they are not a fair test;
    - simple random sample with a fixed seed, so the same 30 come out on every run.

Reads   data/processed/exercises_filtered.json, eval/test_mentions.csv, eval/dev_mentions.csv
Writes  eval/extraction_sample.csv   (exercise_id, name), sorted by name

Run from the project folder:  uv run python src/dataset/equip/sample_extraction_check.py
"""
__version__ = "3"

import csv
import json
import random
from pathlib import Path

FILTERED = Path("data/processed/exercises_filtered.json")  # the 622 kept exercises
LABEL_FILES = [Path("eval/test_mentions.csv"), Path("eval/dev_mentions.csv")]  # exercises in these files are left out of the sample
OUT = Path("eval/extraction_sample.csv")  # the sample, read by the check page and by score_extraction.py
SAMPLE_SIZE = 30  # exercises shown to the user
SEED = 28  # the decision number (D28): fixed so the sample never changes


def main() -> None:
    """Draw the 30 exercises of the extraction check and write them as a CSV."""
    exercises = json.loads(FILTERED.read_text(encoding="utf-8"))

    # Exercises already used to write or tune the rules.
    seen = set()
    for path in LABEL_FILES:
        with path.open(encoding="utf-8", newline="") as f:
            seen.update(row["exercise_id"] for row in csv.DictReader(f))

    pool = sorted((e for e in exercises if e["id"] not in seen), key=lambda e: e["id"])  # sorted by id so the seed always picks the same 30
    sample = random.Random(SEED).sample(pool, SAMPLE_SIZE)
    sample.sort(key=lambda e: e["name"])  # shown alphabetically on the page

    with OUT.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["exercise_id", "name"])
        for e in sample:
            writer.writerow([e["id"], e["name"]])

    print(f"{len(exercises)} kept exercises, {len(seen)} used in the hand labels, "
          f"{len(pool)} left to sample from")
    print(f"{SAMPLE_SIZE} exercises (seed {SEED}) -> {OUT}")


if __name__ == "__main__":
    main()
