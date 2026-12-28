"""Step 0 - choose which exercises can be substitutes (decision D10).

Version 2 · 2026-12-28 · comments and docstrings added, no change in behaviour
Version 1 · 2026-11-25 · first version (header added 2026-12-07; the code is unchanged)

Reads   data/raw/exercises.json            (original free-exercise-db file, never edited)
Writes  data/processed/exercises_filtered.json

Kept categories: strength and powerlifting, the gym exercises people actually swap.
Dropped: stretching (not a substitute for a lift), cardio, olympic weightlifting and
strongman (several movements in one repetition, special equipment), plyometrics.
To change the scope, edit KEEP and rerun the pipeline.
"""
__version__ = "2"

import json
from collections import Counter
from pathlib import Path

RAW = Path("data/raw/exercises.json")  # the original dataset, read only
OUT = Path("data/processed/exercises_filtered.json")  # the kept exercises, input of extract.py
KEEP = {"strength", "powerlifting"}  # the dataset's "category" values that stay (D10)

def main():
    """Keep only strength and powerlifting exercises and report what was dropped.

    Example: 876 exercises in -> 622 kept; 'stretching': 123, 'cardio': 14, ... dropped.
    """
    data = json.loads(RAW.read_text(encoding="utf-8"))
    kept = [ex for ex in data if ex["category"] in KEEP]  # same order as the raw file
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(kept, indent=1, ensure_ascii=False), encoding="utf-8")
    dropped = Counter(ex["category"] for ex in data if ex["category"] not in KEEP)  # how many of each dropped category, for the log
    print(f"kept {len(kept)} of {len(data)} exercises -> {OUT}")
    print("dropped:", dict(dropped))

if __name__ == "__main__":
    main()
