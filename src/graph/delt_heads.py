"""Step 5.6 - the deltoid head trained by every shoulder exercise (D61).

Version 2 · 2026-12-28 · comments and docstrings added, no change in behaviour
Version 1 · 2026-12-23 · first version (frozen before the blind check of all 106; not changed after it)

Why
    free-exercise-db has one muscle "shoulders" (106 exercises in the graph). A lateral raise (side delt),
    a front raise (front delt) and a reverse fly (rear delt) all "train shoulders", and they are often the
    same movement pattern (raise, D47), so system 3 could rank a rear-delt fly as a substitute for a lateral
    raise. D61 adds one finer level, only for exercises whose primary muscle is shoulders:
        front     front delt: overhead presses, front raises, push presses and jerks
        side      side delt: lateral raises, upright rows, scaption
        rear      rear delt: reverse flyes, rear delt raises, face pulls, band pull-aparts
        rotator   rotator cuff: external / internal rotations, Cuban press
        other     whole-body or unclear (snatches, get-ups, battling ropes): better than a wrong guess
    The head is used only to RANK candidates (same head first), never to filter them: a rear-delt exercise
    still trains the shoulders.

How, in three tries (the first that answers wins), like patterns.py (D47)
    1. the NAME, most specific first ("bent over ... lateral" is rear before "lateral" is side;
       "reverse flyes with external rotation" is rear before "rotation"; any "press" is front);
    2. the INSTRUCTIONS (all steps): how the arms move ("out to the sides", "in front of you",
       "bent over ... shoulder blades", "rotate");
    3. the PATTERN (D47): press_overhead -> front.
Used by   build_graph.py v3 (property "delt_head" on shoulder Exercise nodes, graph-v4)
Run       uv run python src/graph/delt_heads.py      prints the count of each head and of each try
"""
__version__ = "2"

import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from patterns import pattern  # noqa: E402

HEADS = ["front", "side", "rear", "rotator", "other"]  # the five values of the "delt_head" property

# try 1: (head, regex on the exercise name); the first rule that matches wins, so the order matters
NAME_RULES = [
    ("rear",    r"rear[- ](?:delt|lateral)|reverse (?:machine )?fl(?:y|ye|yes|ys)\b|face pull|pull[- ]?apart|"
                r"back fl(?:y|ye|yes)|bent[- ]over\b.*\b(?:lateral|raise|fl(?:y|ye|yes))|posterior|row to (?:the )?neck"),
    ("rotator", r"rotation|rotator|cuban"),
    ("side",    r"lateral|side raise|upright (?:\w+ )?row|iron cross|scaption|\by[- ]raise"),
    ("front",   r"front (?:[\w-]+ )*raise|front plate|plate raise|incline shoulder raise|front delt|"
                r"\bpress(?:es)?\b|\bjerk\b|handstand|\bpike\b|car drivers"),
    ("other",   r"snatch|clean\b|get-?up|thruster|battling rope|sled|pirate ship|halo|linear jammer"),
]

# try 2: (head, regex on all instruction steps joined)
INSTRUCTION_RULES = [
    ("rotator", r"\brotate (?:your )?(?:arm|forearm|hand)s?\b[^.]*\b(?:out|in|away|towards?)|external(?:ly)? rotat"),
    ("rear",    r"bent over|bend over|torso (?:is )?(?:nearly )?parallel to the floor|squeez\w* your shoulder blades|"
                r"rear delt"),
    ("side",    r"(?:to|out to) (?:the|your) sides?\b|laterally|out to the side"),
    ("front",   r"in front of (?:you|your)|straight out in front|forward until|overhead|above your head|"
                r"over your head"),
]

# compiled once, order kept
_NAME = [(h, re.compile(rx, re.I)) for h, rx in NAME_RULES]
_INSTR = [(h, re.compile(rx, re.I)) for h, rx in INSTRUCTION_RULES]


def delt_head(name: str, instructions: list[str] | str, primary_muscles: list[str]) -> tuple[str, str]:
    """(head, which try decided: "name" | "instruction" | "pattern" | "none"); ("", "") if not a shoulder exercise."""
    # Examples: "Side Lateral Raise" -> ("side", "name"); "Reverse Flyes" -> ("rear", "name");
    # "Barbell Bench Press" (chest) -> ("", "").
    if "shoulders" not in primary_muscles:
        return "", ""
    for h, rx in _NAME:
        if rx.search(name):
            return h, "name"
    text = " ".join(instructions) if isinstance(instructions, list) else (instructions or "")
    for h, rx in _INSTR:
        if rx.search(text):
            return h, "instruction"
    if pattern(name, instructions, primary_muscles)[0] == "press_overhead":
        return "front", "pattern"
    return "other", "none"


def main() -> None:
    """Print the count of each head and of each try, then every shoulder exercise grouped by head."""
    data = json.loads(Path("data/processed/exercises_enriched.json").read_text(encoding="utf-8"))
    counts, tries = Counter(), Counter()
    rows = []  # (head, try, name) for every shoulder exercise
    for ex in data:
        h, how = delt_head(ex["name"], ex["instructions"], ex["primaryMuscles"])
        if h:
            counts[h] += 1
            tries[how] += 1
            rows.append((h, how, ex["name"]))
    print("heads:", dict(counts.most_common()), "· decided by:", dict(tries))
    for h in HEADS:
        print(f"\n{h}:", "; ".join(f"{n} [{how}]" for hh, how, n in sorted(rows) if hh == h))


if __name__ == "__main__":
    main()
