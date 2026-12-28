"""Step 5.4 - link an exercise name written by the LLM to a dataset exercise, respecting its equipment (D59).

Version 2 · 2026-12-28 · comments and docstrings added, no change in behaviour
Version 1 · 2026-12-23 · first version

Why a separate linker for LLM answers
    The M3 linker (reader.link_exercise) was built for questions, where extra words should be
    ignored: "smith machine squats" is the squat the user means. In an LLM answer the extra words
    are the equipment, which is exactly what is being tested. Ignoring them swapped equipment on
    the dev run ("Kettlebell Single Arm Row" -> One-Arm Dumbbell Row, "Band Tricep Pushdown" ->
    the cable pushdown) and created violations the model never made.

The rule (D59, part 1)
    1. Find the equipment the name mentions: the M1/M3 equipment gazetteer (reader.find_equipment),
       plus "band/banded" -> bands and "bodyweight / body weight / no equipment" -> bodyweight.
    2. Link the name with the M3 linker (exact -> fuzzy -> embedding).
    3. If the name mentions equipment, the linked exercise must use all of it (USES, an option of a
       one-of group, or MAY_USE); "bodyweight" means it must need no equipment at all.
    4. If it does not, search again only among the exercises that do: fuzzy (token sort >= 88, as in
       D43), then embedding with a stricter threshold, cosine >= 0.80: the pool is small, so its
       nearest exercise is often a different movement with the same tool (on dev, at 0.65,
       "Kettlebell Side Raise" -> Kettlebell Sumo High Pull, "Band Tricep Pushdown" -> an overhead
       extension; at 0.80 both become "not in dataset", while "Kettlebell Single Arm Row" ->
       One-Arm Kettlebell Row, 0.85, is kept).
    5. Nothing left: "not in dataset (equipment)" - the dataset has no such exercise with that
       equipment. That slot is invalid, but it is NOT a constraint violation.
"""
__version__ = "2"

import csv
import re
import sys
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

from rapidfuzz import fuzz, process

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "questions"))
sys.path.insert(0, str(ROOT / "systems"))
from common import graph  # noqa: E402
import reader  # noqa: E402  the M3 linker, its thresholds and its embedding model

BAND = re.compile(r"\bband(?:s|ed)?\b")  # "band", "bands", "banded": not all are in the gazetteer
BODYWEIGHT = re.compile(r"\bbody ?weight\b|\bno equipment\b|\bwithout (?:any )?equipment\b")  # the name says it needs no equipment
PARENS = re.compile(r"\([^)]*\)")  # text in brackets, e.g. "(using a chair)": kept for the equipment, removed for the name
EQUIP_EMBED_MIN = 0.80     # D59: stricter than D43 inside the equipment-restricted pool


@lru_cache(maxsize=1)
def may_use() -> dict[str, set[str]]:
    """Exercise id -> its optional items (MAY_USE edges), read once."""
    out = defaultdict(set)
    with Path("data/graph/edges_may_use.csv").open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            out[r["exercise_id"]].add(r["equipment"])
    return out


def items_of(eid: str) -> set[str]:
    """Every item an exercise can involve: USES, the options of its groups, MAY_USE."""
    g = graph()
    options = set().union(*g.groups[eid]) if g.groups[eid] else set()
    return g.uses[eid] | options | may_use()[eid]


def needs_nothing(eid: str) -> bool:
    """True when the exercise needs no equipment (no USES, no group) and its equipment is known."""
    g = graph()
    return not g.uses[eid] and not g.groups[eid] and g.ex[eid].get("equipment_unknown") not in ("True", "true")


def named_equipment(text: str) -> tuple[set[str], bool]:
    """(equipment items named, bodyweight named) in a normalised name."""
    items = {lab for _, _, lab in reader.find_equipment(text)}
    if BAND.search(text):
        items.add("bands")
    return items, bool(BODYWEIGHT.search(text))


def compatible(eid: str, items: set[str], bodyweight: bool) -> bool:
    """True when the exercise involves every item the name mentions (or needs nothing, for "bodyweight").

    Example: compatible("One-Arm_Dumbbell_Row", {"kettlebells"}, False) -> False, so "Kettlebell Single
    Arm Row" is searched again among kettlebell exercises.
    """
    if bodyweight and not items:
        return needs_nothing(eid)
    return items <= items_of(eid)


def link(name: str) -> tuple[str | None, str, float]:
    """(exercise id or None, method, score) for one name written by the LLM."""
    # Examples (dev): "Kettlebell Single Arm Row" -> (One-Arm_Kettlebell_Row, "embedding+equipment", 0.85);
    # "Wall Sit" -> (None, "not found", ...); "Pushups" -> (Pushups, "exact", 100).
    full = reader.normalise(name)
    core = PARENS.sub(" ", full)  # the name without brackets
    core = re.sub(r"\s+", " ", core).strip()
    items, bodyweight = named_equipment(full)
    eid, method, score = reader.link_exercise(core) if core else (None, "not found", 0.0)
    if not items and not bodyweight:
        return eid, method, score                      # no equipment named: the M3 linker as it is
    if eid and compatible(eid, items, bodyweight):
        return eid, method, score
    # search again among the exercises that use what the name says
    g = graph()
    pool = [x for x in g.ex if compatible(x, items, bodyweight)]  # only exercises with that equipment
    if not pool:
        return None, "not in dataset (equipment)", 0.0
    names = {reader.normalise(g.ex[x]["name"]).replace(",", ""): x for x in pool}  # normalised name -> id, inside the pool
    match = process.extractOne(core, list(names), scorer=fuzz.token_sort_ratio)
    if match and match[1] >= reader.FUZZY_MIN:
        return names[match[0]], "fuzzy+equipment", float(match[1])
    try:
        model, keys, vectors = reader.embedder()
    except Exception:                                  # no model: say so, never guess
        return None, "not in dataset (equipment)", 0.0
    row = {k: i for i, k in enumerate(keys)}  # exercise id -> its row in the reader's vectors
    idx = [row[x] for x in pool if x in row]
    q = model.encode([core], normalize_embeddings=True)[0]
    scores = vectors[idx] @ q  # cosine with every exercise of the pool
    best = int(scores.argmax())
    if scores[best] >= EQUIP_EMBED_MIN:
        return keys[idx[best]], "embedding+equipment", round(float(scores[best]), 3)
    return None, "not in dataset (equipment)", round(float(scores[best]), 3)
