"""Step 3.3 - the question reader: free text -> exercise to replace + missing items (D43).

Version 4 · 2026-12-28 · comments and docstrings added, no change in behaviour
Version 3 · 2026-12-19 · two general bugs found while checking the generated questions: "good" was
                         dropped as a determiner ("good morning" became "morning"); without a
                         trigger word, a name inside a constrained item ("without an incline
                         bench") could be taken as the exercise
Version 2 · 2026-12-19 · "no equipment / bodyweight only" (lexicon target "none") = mode only with
                         nothing allowed (D45)
Version 1 · 2026-12-19 · first version

What it returns for one question
    exercise_id      the exercise to replace (an id of graph-v1), or None if not found
    link_method      how it was linked: "exact", "fuzzy", "embedding" or "not found"
    link_score       the score of that method (exact = 100; fuzzy 0-100; embedding cosine 0-1)
    mode             "missing" (no X / without X / X is taken) or "only" (I only have X)
    missing          the items the user does NOT have (for "only": every item except those named)
    allowed          for "only": the items the user has
    unassigned       items named in the question but not tied to any constraint word
    muscle           when no exercise is named but a muscle is ("what can I do for chest?"): the muscle
    span             the words read as the exercise name

How (D43): rules and the lexicon (D42), no LLM
    1. normalise the text: lower case, plain apostrophes, no punctuation except - and '
    2. equipment words: the extract.py gazetteer + the lexicon's equipment part, longest match
    3. the exercise: the words after "instead of / replace / alternative to / substitute for /
       swap ...", up to the next clause; linked in three tries, most precise first:
           exact      a lexicon phrase or a dataset name, also when it is contained in the span
           fuzzy      rapidfuzz token-sort ratio >= FUZZY_MIN, for typos
           embedding  cosine similarity >= EMBED_MIN with a sentence-embedding model (2A)
       (fuzzy is tried before a shorter name contained in the span, so a misspelt full name wins)
       the embedding compares the span with each exercise's name AND its first instruction, so a
       description ("lie down and push dumbbells up") can match how the exercise is done;
       below the thresholds the reader answers "not found" instead of guessing
    4. an equipment word inside the exercise span is part of the name, not a constraint
       ("instead of DB press", "instead of bench"): this is how "bench" is disambiguated
    5. a constraint word ("no", "without", "don't have", "only"...) applies to the items that
       follow it in a list ("no barbell, bench or rack"); "X is taken / broken / busy" after
       the item also makes it missing

Reads   data/lexicon/lexicon.csv, data/graph/nodes_exercise.csv, nodes_equipment.csv,
        the GAZETTEER of src/dataset/equip/extract.py
Run     uv run python src/questions/reader.py "I have no bench, what can I do instead of bench press?"
"""
__version__ = "4"

import csv
import re
import sys
from functools import lru_cache
from pathlib import Path

from rapidfuzz import fuzz, process

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "dataset" / "equip"))
from extract import GAZETTEER  # noqa: E402  one equipment list for the extractor and the reader

LEXICON = Path("data/lexicon/lexicon.csv")  # user words -> dataset exercises, items, muscles, constraint cues
EXERCISES = Path("data/graph/nodes_exercise.csv")  # the 622 exercise names (and instructions, for the embedding)
EQUIPMENT = Path("data/graph/nodes_equipment.csv")  # the 26 equipment items: "only X" means all the others are missing
FUZZY_MIN = 88          # rapidfuzz score (0-100); below: not a typo of a known name
EMBED_MIN = 0.65        # cosine similarity; below: not found. To calibrate on the dev questions (3.5)
EMBED_MODEL = "sentence-transformers/all-MiniLM-L6-v2"   # small English model, runs on CPU

# Words that introduce the exercise to replace.
TRIGGER = re.compile(r"\b(?:instead of|in place of|rather than|replace|replacing|replacement for|"
                     r"substitute (?:for|to)|substitutes? for|substitution for|alternatives? (?:to|for)|"
                     r"swap(?:ping)?(?: out)?|other than|similar to|like|for)\b")
# Where the exercise name stops.
CLAUSE_END = re.compile(r"\b(?:without|with|because|since|if|but|as|when|while|and i|i |i'm|im |"
                        r"my |at home|at the gym|today|now|no |dont|don't|do not|can't|cannot|"
                        r"what|which|that|any|please)\b|[,.?!;:]")
# words that may stand between a constraint cue and its items without breaking the list
# ("no barbell, AND no bench", "I don't have A rack OR AN ez bar")
LIST_WORDS = {"a", "an", "the", "any", "my", "or", "and", "nor", "also", "either", "neither",
              "even", "own", "some", "of", "access", "to", "have", "got", "use", "using", "with"}
# words AFTER an item that make it missing: "the bench is taken", "cable busy"
AFTER_CUE = re.compile(r"^\s*(?:is|are|'s|s)?\s*(?:all\s+)?(?:taken|busy|broken|occupied|missing|"
                       r"unavailable|not available|in use|being used)\b")
DETERMINERS = re.compile(r"^(?:the|a|an|my|some|doing|do|an? alternative to)\s+")   # not "good": "good morning"


def normalise(text: str) -> str:
    """Lower-case, curly apostrophes made straight, other symbols replaced by spaces, spaces squeezed.

    Example: "What’s a SUB for Bench-Press?!" -> "what's a sub for bench-press?!"
    """
    text = text.lower().replace("’", "'").replace("‘", "'")
    text = re.sub(r"[^a-z0-9'\- ,.?!;:]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


@lru_cache(maxsize=1)
def resources():
    """Everything the reader needs, read once."""
    with LEXICON.open(encoding="utf-8", newline="") as f:
        lex = list(csv.DictReader(f))  # rows: part, phrase, target, source, note
    with EXERCISES.open(encoding="utf-8", newline="") as f:
        names = {r["id"]: r["name"] for r in csv.DictReader(f)}  # exercise id -> dataset name
    with EQUIPMENT.open(encoding="utf-8", newline="") as f:
        items = [r["name"] for r in csv.DictReader(f)]
    ex_phrases = {}                                     # phrase -> exercise id
    for r in lex:
        if r["part"] == "exercise":
            ex_phrases[r["phrase"]] = r["target"]
    # every dataset name is also an exact phrase (the lexicon wins if both exist)
    for eid, name in names.items():
        ex_phrases.setdefault(normalise(name).replace(",", ""), eid)
    # equipment words: the extractor's gazetteer plus the lexicon's user words ("db" -> dumbbell)
    eq_patterns = [(lab, re.compile(rx, re.I)) for lab, rx in GAZETTEER]
    eq_patterns += [(r["target"], re.compile(r"\b" + re.escape(r["phrase"]) + r"\b"))
                    for r in lex if r["part"] == "equipment"]
    # constraint phrases, longest first so "don't have" is matched before "have"
    missing_cues = sorted((r["phrase"] for r in lex if r["part"] == "constraint" and r["target"] == "missing"),
                          key=len, reverse=True)
    only_cues = sorted((r["phrase"] for r in lex if r["part"] == "constraint" and r["target"] == "only"),
                       key=len, reverse=True)
    none_cues = sorted((r["phrase"] for r in lex if r["part"] == "constraint" and r["target"] == "none"),
                       key=len, reverse=True)
    muscles = {r["phrase"]: r["target"] for r in lex if r["part"] == "muscle"}  # "quads" -> quadriceps, ...
    with Path("data/graph/nodes_muscle.csv").open(encoding="utf-8", newline="") as f:
        muscles.update({r["name"]: r["name"] for r in csv.DictReader(f)})
    return {"names": names, "items": items, "ex_phrases": ex_phrases, "eq": eq_patterns,
            "muscles": muscles,
            "missing_cues": missing_cues, "only_cues": only_cues, "none_cues": none_cues}


def find_equipment(text: str) -> list[tuple[int, int, str]]:
    """(start, end, item) for every equipment word, longest match first (as in extract.py)."""
    # Example: "no smith machine or bench" -> [(3, 16, "smith machine"), (20, 25, "bench")]
    found, taken = [], []
    candidates = []
    for lab, rx in resources()["eq"]:
        for m in rx.finditer(text):
            candidates.append((m.start(), m.end(), lab))
    for s, e, lab in sorted(candidates, key=lambda c: (-(c[1] - c[0]), c[0])):  # longest first, then leftmost
        if lab in {"body only", "other"} or any(a < e and s < b for a, b in taken):
            continue
        taken.append((s, e))
        found.append((s, e, lab))
    return sorted(found)


def find_cues(text: str, cues: list[str]) -> list[tuple[int, int]]:
    """(start, end) of every cue phrase in the text, as whole words, a longer cue first.

    Example: find_cues("i don't have a bench", ["don't have", "no"]) -> [(2, 12)].
    """
    spans, taken = [], []
    for cue in cues:
        for m in re.finditer(r"(?<![a-z'])" + re.escape(cue) + r"(?![a-z'])", text):
            if not any(a < m.end() and m.start() < b for a, b in taken):
                taken.append((m.start(), m.end()))
                spans.append((m.start(), m.end()))
    return sorted(spans)


def exercise_span(text: str) -> tuple[int, int] | None:
    """The words after the last trigger that is followed by a name, up to the end of the clause."""
    # Example: "what can i do instead of bench press? i have no bench" -> the span of "bench press"
    best = None
    for m in TRIGGER.finditer(text):
        rest = text[m.end():]  # the text after the trigger
        end = CLAUSE_END.search(rest)
        words = rest[:end.start() if end else len(rest)].strip(" -'")
        if words:
            start = m.end() + rest.index(words)
            best = (start, start + len(words))
            if m.group() not in {"like", "for", "similar to"}:
                break                                  # a strong trigger wins at once
    return best


@lru_cache(maxsize=1)
def embedder():
    """The sentence model and the 622 exercise vectors, loaded once: (model, ids, vectors)."""
    from sentence_transformers import SentenceTransformer  # imported here: only needed when exact and fuzzy fail
    model = SentenceTransformer(EMBED_MODEL)
    with EXERCISES.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    ids = [r["id"] for r in rows]
    # name + the first sentence of the instructions: what the exercise is called and how it is done
    texts = [r["name"] + ". " + r["instructions"].split(". ")[0] for r in rows]
    return model, ids, model.encode(texts, normalize_embeddings=True)


def link_exercise(span: str) -> tuple[str | None, str, float]:
    """Exact -> fuzzy -> embedding (D43). Returns (exercise id, method, score)."""
    # Examples: "bench press" -> (Barbell_Bench_Press_-_Medium_Grip, "exact", 100);
    # "romanain deadlift" -> (Romanian_Deadlift, "fuzzy", ~94); a description -> "embedding" or "not found".
    phrases = resources()["ex_phrases"]
    s = DETERMINERS.sub("", span).strip()  # "the bench press" -> "bench press"
    s = re.sub(r"\s+(?:exercise|exercises|movement|workout)$", "", s)
    if s in phrases:
        return phrases[s], "exact", 100.0
    # a typo or a plural of a whole known name beats a shorter name found inside the span:
    # "romanain deadlift" is Romanian Deadlift, not Deadlift; "smith machine squats" is not Squat
    match = process.extractOne(s, list(phrases), scorer=fuzz.token_sort_ratio)
    if match and match[1] >= FUZZY_MIN:
        return phrases[match[0]], "fuzzy", float(match[1])
    inside = [p for p in phrases if re.search(r"(?<![a-z])" + re.escape(p) + r"(?![a-z])", s)]
    if inside:
        p = max(inside, key=len)                      # the longest known name inside the span
        return phrases[p], "exact", 100.0
    try:
        model, keys, vectors = embedder()
    except Exception:                                  # no model available: say so, never guess
        return None, "not found", 0.0
    q = model.encode([s], normalize_embeddings=True)[0]
    scores = vectors @ q  # cosine with every exercise (all vectors have length 1)
    i = int(scores.argmax())
    if scores[i] >= EMBED_MIN:
        return keys[i], "embedding", round(float(scores[i]), 3)
    return None, "not found", round(float(scores[i]), 3)


def read(question: str) -> dict:
    """Read one user question: the exercise to replace (or a muscle) and the equipment constraint (D43).

    Example: read("I have no bench, what can I do instead of bench press?") ->
    {exercise_id: "Barbell_Bench_Press_-_Medium_Grip", link_method: "exact", mode: "missing",
     missing: ["bench"], allowed: [], unassigned: [], span: "bench press", ...}
    """
    text = normalise(question)
    res = resources()
    span = exercise_span(text)  # where the exercise name is, or None
    exercise_id, method, score = (None, "not found", 0.0)
    if span:
        exercise_id, method, score = link_exercise(text[span[0]:span[1]])
    if exercise_id is None and not span:               # no trigger: look for a known name anywhere
        # ... but not inside an item that follows a constraint word ("without an incline bench")
        cue_ends = [e for _, e in find_cues(text, res["missing_cues"] + res["only_cues"])]  # where each constraint phrase ends
        constrained = [(s, e) for s, e, _ in find_equipment(text)  # items within 15 characters after a cue
                       if any(0 <= s - c <= 15 for c in cue_ends)]
        best = None
        for p, eid in res["ex_phrases"].items():
            for m in re.finditer(r"(?<![a-z])" + re.escape(p) + r"(?![a-z])", text):
                if any(a < m.end() and m.start() < b for a, b in constrained):
                    continue
                if best is None or len(p) > len(best[2]):
                    best = (m.start(), m.end(), p, eid)
        if best:
            span = (best[0], best[1])
            exercise_id, method, score = best[3], "exact", 100.0

    muscle = None
    if exercise_id is None:                            # a question by muscle: "for chest", "for my quads"
        hits = [(len(p), t) for p, t in res["muscles"].items()
                if re.search(r"(?<![a-z])" + re.escape(p) + r"(?![a-z])", text)]
        if hits:
            muscle = max(hits)[1]

    # the equipment words outside the exercise name, and the constraint cues, in text order
    items = [(s, e, lab) for s, e, lab in find_equipment(text)
             if not (span and s >= span[0] and e <= span[1])]      # rule 4: part of the name
    cues = [(s, e, "missing") for s, e in find_cues(text, res["missing_cues"])]
    cues += [(s, e, "only") for s, e in find_cues(text, res["only_cues"])]
    cues.sort()

    # rule 5: each item takes the kind of the closest cue before it, if only list words stand between them;
    # otherwise a cue after it ("is taken") makes it missing; otherwise it stays unassigned (just mentioned)
    missing, allowed, unassigned = set(), set(), set()
    for s, e, lab in items:
        kind = None
        before = [c for c in cues if c[1] <= s]  # cues that end before this item
        if before:
            c = before[-1]
            gap = text[c[1]:s]
            # only list words and other items may stand between the cue and this item
            other_items = [x for x in items if x[0] >= c[1] and x[1] <= s]
            # cut the other items out of the gap, from the right so the positions stay valid
            for a, b, _ in sorted(other_items, reverse=True):
                gap = gap[:a - c[1]] + " " + gap[b - c[1]:] if a >= c[1] else gap
            words = re.findall(r"[a-z']+", gap)
            if all(w in LIST_WORDS or w in {"i", "dont", "don't", "do", "not", "have"} for w in words) \
                    and len(words) <= 6:
                kind = c[2]
        if kind is None and AFTER_CUE.match(text[e:]):
            kind = "missing"
        if kind == "missing":
            missing.add(lab)
        elif kind == "only":
            allowed.add(lab)
        else:
            unassigned.add(lab)

    no_equipment = bool(find_cues(text, res["none_cues"]))   # "no equipment", "bodyweight only"
    # "only X" (or "no equipment") is stored as: every other item is missing
    mode = "only" if allowed or no_equipment else "missing"
    if mode == "only":
        missing = set(res["items"]) - allowed
    return {"question": question, "exercise_id": exercise_id,
            "exercise_name": res["names"].get(exercise_id), "muscle": muscle, "link_method": method,
            "link_score": score, "mode": mode, "missing": sorted(missing),
            "allowed": sorted(allowed), "unassigned": sorted(unassigned),
            "span": text[span[0]:span[1]] if span else ""}


if __name__ == "__main__":
    for q in sys.argv[1:] or ["I have no bench, what can I do instead of bench press?"]:
        r = read(q)
        print(f"{q}\n  -> {r['exercise_name']} [{r['link_method']} {r['link_score']}] "
              f"mode={r['mode']} missing={r['missing'] if r['mode'] == 'missing' else '(all but ' + str(r['allowed']) + ')'}"
              f" unassigned={r['unassigned']}")
