"""Check that the dataset is still the frozen version described in the report (D31).

Version 2 · 2026-12-28 · comments and docstrings added, no change in behaviour
Version 1 · 2026-12-18 · first version: dataset-v1

Why
    From milestone 2 on, the graph, the questions, the systems and the results are all built
    on data/processed/exercises_enriched.json. That file is not in git (it is rebuilt by the
    scripts), so a silent change would make the results disagree with the Data section.
    Run this script first in every later milestone: it stops if anything changed.

How
    The fingerprint is a SHA-256 of the file's CONTENT, written in one fixed way
    (keys sorted, no spaces, UTF-8). So it is the same on Windows and Linux, whatever the
    line endings or indentation of the file on disk. The key counts are printed too, so a
    change can be located quickly.

Reads   data/processed/exercises_enriched.json   (built by enrich.py)
Prints  the fingerprint and the counts; exits with code 1 if they differ from dataset-v1

Run from the project folder:  uv run python src/dataset/freeze_check.py
"""
__version__ = "2"

import hashlib
import json
import sys
from pathlib import Path

ENRICHED = Path("data/processed/exercises_enriched.json")

# dataset-v1, frozen 2026-12-18 (git tag dataset-v1). Change these only with a new decision.
FROZEN = {
    "fingerprint": "896b040559184be0",
    "exercises": 622,
    "with_added_items": 298,
    "with_one_of_group": 32,
}


# The fingerprint ignores how the file is laid out on disk: keys are sorted and no spaces are written,
# so two files with the same content always give the same 16 characters (e.g. 896b040559184be0).
def fingerprint(data) -> str:
    """First 16 hex characters of the SHA-256 of the data in canonical JSON."""
    canonical = json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]


def main() -> None:
    """Compare the current enriched file with the numbers frozen as dataset-v1; exit 1 on any difference."""
    if not ENRICHED.exists():
        sys.exit(f"{ENRICHED} not found: run filter_exercises.py, extract.py and enrich.py first.")
    data = json.loads(ENRICHED.read_text(encoding="utf-8"))

    # the same four numbers as FROZEN, measured on the file as it is now
    found = {
        "fingerprint": fingerprint(data),
        "exercises": len(data),
        # an exercise "got an added item" when it requires something beyond its own field value
        "with_added_items": sum(
            1 for e in data if set(e["equipment_required"]) - {e.get("equipment")}),
        "with_one_of_group": sum(1 for e in data if e["equipment_one_of"]),
    }

    # print one line per number; ok stays True only if all four match
    ok = True
    for key, expected in FROZEN.items():
        same = found[key] == expected
        ok &= same  # False as soon as one number differs
        print(f"  {key:18s} {str(found[key]):18s} {'ok' if same else f'CHANGED (dataset-v1: {expected})'}")
    if not ok:
        sys.exit("The dataset is NOT dataset-v1. Find out why before going on (see D31).")
    print("dataset-v1: unchanged")


if __name__ == "__main__":
    main()
