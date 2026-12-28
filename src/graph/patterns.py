"""Step 4.1 - the movement pattern of every exercise (D47, carrying out D44).

Version 2 · 2026-12-28 · comments and docstrings added, no change in behaviour
Version 1 · 2026-12-20 · first version (frozen before the 30-exercise check; not changed after it)

What it gives
    One label per exercise, saying HOW it moves, so the ranking of system 3 can prefer
    substitutes that move the same way (an incline press for an incline press):
        chest      press_flat, press_incline, press_decline, fly
        shoulders  press_overhead, raise
        back       pull_horizontal (rows), pull_vertical (pull-ups, pulldowns), shrug
        legs       squat, hinge, lunge, leg_isolation
        arms/core  arm_isolation, core
        fallback   other  (no rule is sure: better than a wrong guess)

How, in three tries (the first that answers wins)
    1. the NAME: key words such as "incline ... press", "row", "pulldown", "lunge", "deadlift";
       the list is ordered from the most specific pattern to the most general;
    2. the FIRST INSTRUCTION, for names that say nothing ("Cuban Press", "Iron Cross"):
       movement words such as "raise ... to the side", "press ... overhead", "pull ... towards";
    3. the PRIMARY MUSCLE, as a last clue: abdominals -> core, calves -> leg_isolation,
       biceps / triceps / forearms -> arm_isolation, traps -> shrug.

Used by   build_graph.py v2 (property "pattern" on every Exercise node, graph-v2)
Run       uv run python src/graph/patterns.py      prints the count of each pattern and of each try
"""
__version__ = "2"

import json
import re
from collections import Counter, defaultdict
from pathlib import Path

# the 16 labels, in the order they are reported
PATTERNS = ["press_flat", "press_incline", "press_decline", "fly", "press_overhead", "raise",
            "pull_horizontal", "pull_vertical", "shrug", "squat", "hinge", "lunge",
            "leg_isolation", "arm_isolation", "core", "other"]

# Try 1: the name. Order matters: the first pattern whose words appear wins, so the more
# specific patterns come first ("incline bench press" is press_incline, not press_flat;
# "upright row" and "rear delt row" are raises / rows by name before the generic "row").
NAME_RULES = [
    ("press_incline",   r"\bincline\b.*\b(?:press|push[- ]?ups?)\b|incline (?:dumbbell|barbell) bench"),
    ("press_decline",   r"\bdecline\b.*\b(?:press|push[- ]?ups?)\b"),
    ("raise",           r"reverse fly|reverse flye|rear delt(?:oid)? (?:fly|raise)|upright (?:\w+ )?row|"
                        r"lateral raise|front raise|side raise|deltoid raise|\biron cross\b"),
    ("fly",             r"\bfly\b|\bflyes?\b|\bflys\b|cross ?over|butterfly|pec deck"),
    ("press_overhead",  r"overhead press|military|shoulder press|arnold|push press|\bjerk\b|"
                        r"seated barbell press|handstand|\bpike\b|bradford|cuban press|z press"),
    ("press_flat",      r"bench press|floor press|push[- ]?ups?\b|pushups?\b|\bdips?\b|board press|"
                        r"chest press|svend|\bpin press"),
    ("pull_vertical",   r"pull-?downs?|pull-?ups?|pullups?|chin-?ups?|\bchins\b|muscle[- ]up"),
    ("pull_horizontal", r"\brows?\b|face pull"),
    ("shrug",           r"\bshrugs?\b"),
    ("lunge",           r"lunges?|split squat|step[- ]?ups?|bulgarian"),
    ("squat",           r"\bsquats?\b|leg press|\bhack\b|wall sit|thruster"),
    ("hinge",           r"deadlift|good morning|\brdl\b|hip thrust|glute bridge|\bbridge\b|\bswings?\b|"
                        r"hyperextension|back extension|pull[- ]?through|glute[- ]ham|\bclean\b|snatch"),
    ("leg_isolation",   r"leg extension|leg curl|\bcalf\b|calves|adductor|abductor|"
                        r"hip (?:adduction|abduction)|glute kickback"),
    ("arm_isolation",   r"\bcurls?\b|extensions?\b|pushdown|press-?down|kickback|skull|tricep|bicep|"
                        r"\bwrist\b"),
    ("core",            r"crunch|sit-?ups?|plank|twist|leg raise|knee raise|ab roll|rollout|\bv-?ups?\b|"
                        r"jackknife|russian|side bend|wood ?chop|flutter|mountain climber|hollow|"
                        r"dead bug|pallof|oblique"),
    # general words, checked last so the specific rules above win first
    ("raise",           r"(?<!leg )(?<!knee )(?<!calf )\braises?\b|\blateral\b|scaption|pull[- ]apart"),
    ("press_any",       r"\bpress\b"),                 # a "press" not caught above: see pattern()
]

# Try 2: the first instruction (movement words), for names that say nothing.
INSTRUCTION_RULES = [
    ("raise",           r"\b(?:raise|lift)\b[^.]*\b(?:to the sides?|out to the side|in front of you|"
                        r"shoulder (?:height|level)|parallel to the floor)"),
    ("press_overhead",  r"\bpress\b[^.]*\b(?:overhead|above your head|over your head|straight up)"),
    ("pull_horizontal", r"\bpull\b[^.]*\b(?:towards?|to) your (?:chest|torso|stomach|waist|sternum)"),
    ("pull_vertical",   r"\bpull\b[^.]*\b(?:up|down)\b[^.]*\b(?:chin|bar|chest)"),
    ("squat",           r"\bsquat down\b|\bbend your knees\b[^.]*\bsit\b"),
    ("hinge",           r"\bbend(?:ing)? (?:forward )?at the hips?\b|\bhinge\b"),
    ("lunge",           r"\bstep forward\b|\blunge\b"),
    ("arm_isolation",   r"\bcurl\b|\bextend your arms?\b"),
    ("core",            r"\bcrunch\b|\bcontract your abs\b"),
]

# Try 3: the primary muscle.
MUSCLE_DEFAULT = {"abdominals": "core", "calves": "leg_isolation", "biceps": "arm_isolation",
                  "triceps": "arm_isolation", "forearms": "arm_isolation", "traps": "shrug",
                  "abductors": "leg_isolation", "adductors": "leg_isolation"}

# compiled once; the list order is kept, because the first match wins
_NAME = [(p, re.compile(rx, re.I)) for p, rx in NAME_RULES]
_INSTR = [(p, re.compile(rx, re.I)) for p, rx in INSTRUCTION_RULES]


def pattern(name: str, instructions: list[str] | str, primary_muscles: list[str]) -> tuple[str, str]:
    """(pattern, which try decided: "name" | "instruction" | "muscle" | "none")."""
    # Examples: "Incline Dumbbell Press" -> ("press_incline", "name");
    # "Cuban Press" -> ("press_overhead", "name"); a name with no movement word -> instruction, then muscle.
    for p, rx in _NAME:
        if rx.search(name):
            if p == "press_any":                       # "Chain Press", "Kettlebell Seated Press"
                p = "press_flat" if "chest" in primary_muscles else "press_overhead"
            return p, "name"
    # the first instruction step (the dataset stores a list; a plain string is cut at the first ". ")
    first = instructions[0] if isinstance(instructions, list) and instructions else \
        (instructions.split(". ")[0] if isinstance(instructions, str) else "")
    for p, rx in _INSTR:
        if rx.search(first):
            return p, "instruction"
    for m in primary_muscles:
        if m in MUSCLE_DEFAULT:
            return MUSCLE_DEFAULT[m], "muscle"
    return "other", "none"


def main() -> None:
    """Print how many exercises get each pattern, how they were decided, and the patterns per main muscle."""
    data = json.loads(Path("data/processed/exercises_enriched.json").read_text(encoding="utf-8"))
    counts, tries, by_muscle = Counter(), Counter(), defaultdict(Counter)  # pattern -> n; try -> n; muscle -> pattern -> n
    for ex in data:
        p, how = pattern(ex["name"], ex["instructions"], ex["primaryMuscles"])
        counts[p] += 1
        tries[how] += 1
        by_muscle[ex["primaryMuscles"][0]][p] += 1  # grouped by the first primary muscle
    print("patterns:", dict(counts.most_common()))
    print("decided by:", dict(tries))
    for m in ("chest", "shoulders", "lats", "middle back", "quadriceps", "hamstrings", "glutes"):
        print(f"  {m:12s}", dict(by_muscle[m].most_common()))


if __name__ == "__main__":
    main()
