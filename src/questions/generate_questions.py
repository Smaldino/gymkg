"""Steps 3.4 and 4.2 - generate the test questions (D45) and the dev questions (D49).

Version 3 · 2026-12-28 · comments and docstrings added, no change in behaviour
Version 2 · 2026-12-20 · --dev writes the dev set (D49): 30 questions (8/8/8 + 6 "only"), seed 49,
                         exercises NOT in the test set, each at most once, written with their
                         dataset name; the default run still writes questions_v1.jsonl unchanged
Version 1 · 2026-12-19 · first version

What it builds
    About 110 questions: 30 with 1 missing item, 30 with 2, 30 with 3, and 20 "only X"
    (D40, D41). Each question is a real exercise to replace, real constraints and a varied
    sentence, and is stored with the answer the question reader should give, so step 3.5 can
    also score the reader.

How one question is made
    1. the exercise to replace: one of the 60 standard exercises of the lexicon (the names
       people use), at most MAX_PER_EXERCISE times in the whole set;
    2. the missing items: the first one is an item the exercise really USES or needs one of
       ("bench press, no bench"), so the constraint is never trivial; the others come from its
       other equipment, then from common gym items;
       "only X": a realistic home setup (only dumbbells, only bands, no equipment at all, ...)
    3. the sentence: one of several templates, with the words for the exercise and the items
       drawn from the lexicon ("RDL", "DB", "squat rack"), so the wording varies;
    4. kept only if answerable: the D37 rule must leave at least MIN_SUBSTITUTES other
       exercises that share a primary muscle with it; otherwise another draw is made;
    5. a fixed seed, so the same questions come out on every run.

Reads   data/lexicon/lexicon.csv, data/graph/*.csv (graph-v1)
Dev set (--dev, D49)
    Used to build and tune the systems in M4-M5, so the test set is run only once, in M6.
    The exercises are drawn from the dataset exercises that the test set does not use (option A
    of D49: no exercise in both sets); the lexicon has words for only 60 exercises, so the
    sentence uses the dataset name in lower case ("dumbbell lunges"). Ids are d001..d030.

Writes  data/questions/questions_v1.jsonl   (the frozen test set: kept in git)
        data/questions/questions_dev.jsonl  (with --dev: the dev set, D49)
Prints  the counts per group, per muscle and per template, and the smallest number of allowed
        substitutes of any question

Run from the project folder:  uv run python src/questions/generate_questions.py [--dev]
"""
__version__ = "3"

import csv
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "graph"))
from check_graph import PythonGraph  # noqa: E402  the D37 rule, the same code the graph checks use

LEXICON = Path("data/lexicon/lexicon.csv")  # the words people use for exercises and equipment
OUT = Path("data/questions/questions_v1.jsonl")  # the test set (frozen, D45)
SEED = 45                     # the decision number (D45)
PER_GROUP = {1: 30, 2: 30, 3: 30}  # questions with 1, 2 and 3 missing items
N_ONLY = 20  # "only X" questions
MAX_PER_EXERCISE = 3  # an exercise is the one to replace in at most 3 test questions
# the dev set (D49): its own seed, size, file and id prefix
DEV = {"seed": 49, "per_group": {1: 8, 2: 8, 3: 8}, "n_only": 6, "max_per_exercise": 1,
       "out": Path("data/questions/questions_dev.jsonl"), "prefix": "d"}
MIN_SUBSTITUTES = 3  # a question must have at least 3 allowed substitutes, or it cannot be answered
# items that may be added as extra missing items (things many gyms or homes lack)
COMMON = ["barbell", "dumbbell", "bench", "rack", "cable", "machine", "kettlebells", "bands",
          "pull-up bar", "smith machine", "e-z curl bar", "plates", "box"]

# {ex} = exercise words, {items} = the missing items as a list with "or" ("a bench or a rack"),
# {bare} = the same without articles, after "no" ("no bench or rack"), {is} = "is" / "are",
# {no_items} = "no bench and no rack", {item} = the single missing item (1-item templates only)
MISSING_TEMPLATES = [
    "What can I do instead of {ex}? I have no {bare}.",
    "Replace {ex} without {items}",
    "I don't have {items}, what's a good substitute for {ex}?",
    "{No_items}: alternative to {ex}?",
    "Substitute for {ex} with no {bare}?",
    "{Ex} alternative without {items} please",
    "Can't use {items} today. What should I do instead of {ex}?",
    "My gym doesn't have {items}. What can replace {ex}?",
]
ONE_ITEM_TEMPLATES = [
    "The {item} {is} taken, any alternative to {ex}?",
    "The {item} {is} broken at my gym, what can I do instead of {ex}?",
]
ONLY_TEMPLATES = [
    "I only have {items_and} at home, what can replace {ex}?",
    "Just {items_and}: what can I do instead of {ex}?",
    "All I have is {items_and}. Alternative to {ex}?",
    "Training at home with only {items_and}, substitute for {ex}?",
]
NONE_TEMPLATES = [
    "I have no equipment at all, what can I do instead of {ex}?",
    "Bodyweight only: substitute for {ex}?",
]
# the equipment of the "only X" questions, used in turn
ONLY_SETUPS = [["dumbbell"], ["bands"], ["kettlebells"], ["bench", "dumbbell"], ["pull-up bar"],
               ["dumbbell", "bands"], ["barbell", "rack"], ["mat"], []]     # [] = no equipment


def lexicon():
    """Read the lexicon: (exercise id -> phrases, item -> phrases); every item's plain name is a phrase too."""
    with LEXICON.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    ex_words = defaultdict(list)                  # exercise id -> phrases people use for it
    eq_words = defaultdict(list)                  # item -> phrases for it
    for r in rows:
        if r["part"] == "exercise":
            ex_words[r["target"]].append(r["phrase"])
        elif r["part"] == "equipment":
            eq_words[r["target"]].append(r["phrase"])
    for item in COMMON + ["preacher bench", "suspension trainer", "landmine", "medicine ball",
                          "exercise ball", "rope", "chains", "sled", "mat", "towel", "foam roll"]:
        eq_words[item].insert(0, item)            # the plain name is always one option
    return ex_words, eq_words


def items_text(words, joiner):
    """["bench", "rack"] -> "a bench or a rack" (joiner "or") / "a bench and a rack" ("and")."""
    def art(w):
        """Add "a" / "an" unless the word is plural, already has a determiner, or the list is bare."""
        if joiner == "bare" or w.endswith("s") or w.split()[0] in {"any", "my", "the", "some"}:
            return w
        return ("an " if w[0] in "aeiou" else "a ") + w
    parts = [art(w) for w in words]
    if len(parts) == 1:
        return parts[0]
    word = "or" if joiner == "bare" else joiner
    return ", ".join(parts[:-1]) + f" {word} " + parts[-1]


def main(dev: bool = False) -> None:
    """Draw the questions (test set, or the dev set with dev=True) and write them as JSON lines.

    Example line: {"id": "q001", "group": "1", "question": "What can I do instead of concentration curls?
    I have no dumbbell.", "exercise_id": "Concentration_Curls", "mode": "missing", "missing": ["dumbbell"], ...}
    """
    seed, per_group, n_only, max_per_ex, out, prefix = (
        (DEV["seed"], DEV["per_group"], DEV["n_only"], DEV["max_per_exercise"], DEV["out"], DEV["prefix"])
        if dev else (SEED, PER_GROUP, N_ONLY, MAX_PER_EXERCISE, OUT, "q"))
    rnd = random.Random(seed)  # one seeded generator for every random choice
    g = PythonGraph()
    ex_words, eq_words = lexicon()
    if dev:
        # D49 option A: only exercises the test set does not use, named as in the dataset
        with OUT.open(encoding="utf-8") as f:
            test_ids = {json.loads(line)["exercise_id"] for line in f}
        ex_words = defaultdict(list, {eid: [g.ex[eid]["name"].lower()] for eid in g.ex
                                      if eid not in test_ids})
    targets = sorted(ex_words)  # the exercises that can be the one to replace
    used = Counter()  # exercise id -> questions it is already in
    questions = []

    def substitutes(eid, missing):
        """Allowed exercises with a primary muscle in common with eid (the D37 rule): the possible answers."""
        muscles = g.primary[eid]
        return [x for x in g.ex if x != eid and g.primary[x] & muscles and g.allowed(x, missing)]

    def needs(eid):
        """Items this exercise depends on: its USES, and the options of its groups."""
        own = set(g.uses[eid])
        for grp in g.groups[eid]:
            own |= grp
        return sorted(own)

    def draw_target(require_items=True):
        """A random exercise not yet used too often (and, by default, that needs some equipment)."""
        for _ in range(1000):
            eid = rnd.choice(targets)
            if used[eid] < max_per_ex and (needs(eid) or not require_items):
                return eid
        raise SystemExit("could not draw an exercise")

    # groups with 1, 2, 3 missing items
    for n, count in per_group.items():
        made = 0
        while made < count:
            eid = draw_target()
            own = needs(eid)
            first = rnd.choice(own)  # the first missing item is always one the exercise needs
            pool = [i for i in own if i != first] + [i for i in COMMON if i not in own]  # the others: more of its own items first, then common ones
            rnd.shuffle(pool)
            missing = [first] + [i for i in pool if i != first][: n - 1]
            if len(missing) < n:
                continue
            subs = substitutes(eid, missing)
            if len(subs) < MIN_SUBSTITUTES:
                continue
            words = [rnd.choice(eq_words[i]) for i in missing]  # how each missing item is written ("db", "dumbbells", ...)
            ex = rnd.choice(ex_words[eid])
            templates = MISSING_TEMPLATES + (ONE_ITEM_TEMPLATES if n == 1 else [])
            t = rnd.choice(templates)
            text = t.format(ex=ex, Ex=ex[0].upper() + ex[1:], items=items_text(words, "or"),
                            bare=items_text(words, "bare"),
                            No_items=" and ".join("no " + w for w in words).capitalize(),
                            item=words[0], **{"is": "are" if words[0].endswith("s") else "is"})
            questions.append({"id": f"{prefix}{len(questions) + 1:03d}", "group": str(n), "question": text,
                              "exercise_id": eid, "mode": "missing", "missing": sorted(missing),
                              "allowed": [], "n_constraints": n, "n_substitutes": len(subs),
                              "template": templates.index(t) + 1})
            used[eid] += 1
            made += 1

    # "only X" group
    made = 0
    with Path("data/graph/nodes_equipment.csv").open(encoding="utf-8", newline="") as f:
        items_all = sorted(r["name"] for r in csv.DictReader(f))   # all 26 equipment nodes
    while made < n_only:
        eid = draw_target()
        allowed = ONLY_SETUPS[made % len(ONLY_SETUPS)]  # the setups in turn
        missing = [i for i in items_all if i not in allowed]  # "only X": everything else is missing
        subs = substitutes(eid, missing)
        if len(subs) < MIN_SUBSTITUTES or set(needs(eid)) <= set(allowed):
            continue                              # unanswerable, or the exercise itself is allowed
        ex = rnd.choice(ex_words[eid])
        if allowed:
            t = rnd.choice(ONLY_TEMPLATES)
            text = t.format(ex=ex, items_and=items_text([rnd.choice(eq_words[i]) for i in allowed], "and"))
        else:
            t = rnd.choice(NONE_TEMPLATES)
            text = t.format(ex=ex)
        questions.append({"id": f"{prefix}{len(questions) + 1:03d}", "group": "only", "question": text,
                          "exercise_id": eid, "mode": "only", "missing": missing,
                          "allowed": sorted(allowed), "n_constraints": len(missing),
                          "n_substitutes": len(subs), "template": t})
        used[eid] += 1
        made += 1

    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8") as f:
        for q in questions:
            f.write(json.dumps(q, ensure_ascii=False) + "\n")

    print(f"{len(questions)} questions -> {out}")
    print("  per group:", dict(Counter(q["group"] for q in questions)))
    print("  distinct exercises:", len({q["exercise_id"] for q in questions}),
          "(at most", max_per_ex, "each)")
    print("  per primary muscle:", dict(Counter(sorted(g.primary[q["exercise_id"]])[0]
                                                for q in questions).most_common()))
    print("  fewest allowed substitutes in a question:", min(q["n_substitutes"] for q in questions))


if __name__ == "__main__":
    main(dev="--dev" in sys.argv[1:])
