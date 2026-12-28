"""Step 2 - rule labeller: decide the role of each equipment mention.

Version 6 · 2026-12-28 · comments and docstrings added, no change in behaviour
Version 5 · 2026-12-18 · docstring only: the rules ARE the classifier; the old plan of training a
                         model on their labels (model.py) was dropped; D29 compares them with
                         Naive Bayes (compare_nb.py). No change to the code or the results
Version 4 · 2026-12-04 · guideline v3 (D25): a word that only refers back to the equipment, or
                         names one of its parts, is NOT_NEEDED: "the bar" / "the rack" of a Smith
                         machine, "the machine" of a cable exercise. Only a phrase naming the
                         Smith machine is REQUIRED. Bug fix: "Smith machine bar or ... platform"
                         no longer makes the platform part of a machine
Version 3 · 2026-12-02 · D18: the Smith machine is the equipment itself, never "part of the
                         listed machine" (rule 3 no longer fires for Smith exercises);
                         D21: a platform that belongs to a machine (leg press, hack squat,
                         calf raise, cable row) is NOT_NEEDED (rule 3b);
                         D22 error 4: "you may need to <verb>" is an instruction, not a
                         suggestion ("you may need wrist wraps" still is);
                         D22 error 5: a suggestion cue in brackets ("(my preference)") applies
                         only to the item it follows;
                         D24: "corner" and "lacking" are fallbacks ("a landmine or, lacking
                         one, ... in a corner"),
                         landmine moved from the extra items to the gazetteer;
                         items_in() uses the longest match, as extract.py ("preacher bench" is
                         not also a "bench", "suspension straps" not also "straps");
                         the far side of a loose "or" is read over 40 characters (was 25)
Version 2 · 2026-11-27 · rule 4: "X or Y" between two items -> ALTERNATIVE (D13)
Version 1 · 2026-11-24 · first version

Labels
  REQUIRED    the exercise cannot be done without it   ("Lie on a flat bench")
  ALTERNATIVE one of a group of items joined by "or", and ONE of them is needed
              ("a bench or box", "a rope or dual handles", "a belt, rope, or band")
  OPTIONAL    the exercise works without it: a suggestion, a variant, or an "or"
              whose other side is not equipment ("the floor or an exercise mat",
              "a rack or other object", "best performed inside a squat rack")
  NOT_NEEDED  the word is there but the item is not used: a comparison
              ("similar to a bench press"), a verb ("Rack the bar"), a part of
              the machine already listed ("the bar" of a lat pulldown, "the weighted platform"
              of a leg press), ...

The rules look only at the sentence around the mention and at the exercise
name / listed equipment. They are the role classifier of the pipeline: hand-written
rules instead of a trained model, because only 140 mentions are hand-labelled and the
rare roles have very few examples. compare_nb.py measures this choice against a
Multinomial Naive Bayes trained on the same labels (D29).
"""
__version__ = "6"

import re
from extract import GAZETTEER

# one compiled regular expression per gazetteer item, e.g. SYNONYMS["bench"] matches "bench", "benches", ...
SYNONYMS = {lab: re.compile(rx, re.I) for lab, rx in GAZETTEER}

WIN = 45   # characters of context on each side used by the cue rules
LOOSE = 40  # characters read on the far side of a loose "or" (rule 4c); 25 missed "... in a corner" (D24)

# words before a mention that turn it into a comparison: "similar to a bench press" -> NOT_NEEDED (rule 2)
COMPARISON = re.compile(r"similar to|as for (?:a|the)|same (?:position|way) as|as opposed to|regular|such as the one|as in (?:a|the)|unlike|than (?:a|the)", re.I)
# words near a mention that make it a suggestion or a variant: "for safety", "if available", "you may" (rule 5)
OPTIONAL_CUE = re.compile(r"best performed|for safety|recommend|optional|if (?:you have|available|possible|needed|you are unable|more)|"
                          r"can (?:also )?(?:be )?use|alternativ|instead|you may(?! need to\b)|progress|adding|"
                          r"(?:like|such as) (?:a|an)\b|sturdy|preference", re.I)
OR_NEAR = re.compile(r"\bor\b")  # the word "or", the start of every ALTERNATIVE (rule 4)
# the stronger cues: even an "X or Y" choice is only a suggestion when one of these is near (rule 4a)
STRONG_OPTIONAL = re.compile(r"best performed|for safety|recommend|optional|if (?:you have|available|possible|needed|you are unable|more)", re.I)
# equipment words that are not in the gazetteer but still make "X or Y" a choice between two items
EXTRA_ITEMS = {"handle": r"handles?", "attachment": r"attachments?", "block": r"\bblocks?\b",
               "beam": r"\bbeams?\b", "straps": r"\bstraps?\b",
               "belt": r"\bbelts?\b", "band pegs": r"\bpegs?\b", "stirrup": r"stirrups?"}
EXTRA = {k: re.compile(v, re.I) for k, v in EXTRA_ITEMS.items()}  # compiled once, like SYNONYMS
# the other side of "or" is "no equipment" or "anything": the item is a suggestion, not a need
FALLBACK = re.compile(r"\bfloor\b|\bground\b|other (?:\w+ )?objects?|similar|anything|\bwall\b|standing|partner|someone|\bcorner\b|lacking", re.I)
PART_OF_MACHINE_FIELDS = {"machine", "cable"}          # their "bar" is an attachment / the machine itself  # listed equipment whose own "bar" is not a barbell (rule 3)
PART_NAMES = re.compile(r"pulldown|pull-down|wrist roller|lever|sled", re.I)   # "smith" removed (D18)  # names whose "bar" / "lever" is part of the device (rule 3)
SMITH_NAME = re.compile(r"\bsmith\b", re.I)  # "Smith" in an exercise name or in a mention (rules 3, 3a, 3b)
# D21: words that tie a platform to the machine it belongs to ("the weighted platform", "the front
# platform or crossbar provided", "sit down on the machine and place your legs on the platform")
PLATFORM_PART = re.compile(r"weighted platform|front platform|platform provided|\bprovided\b|crossbar|safety bars|(?<!smith )\bmachine\b", re.I)
PARENS = re.compile(r"\([^()]*\)")  # one pair of brackets and what is inside, used by cue_text()


def cue_text(left, right):
    """Context for the suggestion cues (rules 4 and 5) without brackets that belong to another item.

    D22 error 5: in "Lie on a flat bench with either an e-z bar (my preference) or a straight bar",
    "(my preference)" is about the e-z bar, not the bench. A bracket counts only when it follows
    this mention directly (it opens within 3 characters of the end of the mention).
    """
    lead = re.match(r"\s{0,3}\([^()]*\)", right)
    kept = right[:lead.end()] if lead else ""
    return PARENS.sub(" ", left) + kept + PARENS.sub(" ", right[len(kept):])

def window(sentence, start, surface):
    """The WIN characters before and after a mention, as (left, right).

    Example: sentence "Lie on a flat bench with a dumbbell", mention "bench" ->
    left = "Lie on a flat ", right = " with a dumbbell" (cut at 45 characters each side).
    """
    a, b = max(0, start - WIN), min(len(sentence), start + len(surface) + WIN)
    return sentence[a:start], sentence[start + len(surface):b]

# PREP: prepositions that separate a mention from an "or" that belongs to another phrase (or_side, strict).
# CUT_LEFT / CUT_RIGHT: where the far side of an "or" ends, so only the item right next to it is read.
PREP = re.compile(r"\b(?:on|in|into|to|with|by|from|at|of|under|behind|for|using|that|which)\b", re.I)
CUT_LEFT = re.compile(r"[,;:()]|\b(?:on|in|into|to|with|by|from|at|of|under|behind|for|using|that|which|and)\b", re.I)
CUT_RIGHT = re.compile(r"[;:()]|\b(?:on|in|into|to|from|at|under|behind|that|which|and)\b", re.I)

def or_side(left, right, strict=True):
    """Text on the far side of an "or" near the mention, or None.

    strict=True  (used for ALTERNATIVE): the "or" must be joined to THIS mention, so
                 the gap between them holds no other item, and on the right side no
                 preposition ("a flat bench with a barbell or E-Z bar": the "or" joins
                 barbell and E-Z bar, not bench); the far side is cut at the next preposition / punctuation,
                 so "a sled using a chain or rope" does not pull in the sled.
    strict=False (used for OPTIONAL): any "or" within 20 characters, far side 40 characters,
                 enough to see "the floor or ...", "standing or seated on a bench".
    """
    # case 1: an "or" just after the mention ("a bench or box")
    m = OR_NEAR.search(right[:20])
    if m:
        gap = right[:m.start()]  # the text between the mention and the "or"
        if not strict:
            return right[m.end():m.end() + LOOSE]
        if not items_in(gap) and not PREP.search(gap):
            far = right[m.end():m.end() + 30]
            c = CUT_RIGHT.search(far, 1)
            return far[:c.start()] if c else far
    # case 2: an "or" just before the mention ("a box or bench"); the last one is the closest
    hits = list(OR_NEAR.finditer(left[-20:]))
    if hits:
        cut = len(left) - min(20, len(left)) + hits[-1].start()  # position of that "or" inside left
        if not strict:
            return left[max(0, cut - LOOSE):cut]
        gap = left[cut + 2:]
        if not items_in(gap):        # "the rack, or secure them with dumbbells": a verb may sit in between
            far = left[max(0, cut - 30):cut].rstrip(" ,(")
            c = list(CUT_LEFT.finditer(far))
            return far[c[-1].end():] if c else far
    return None

def items_in(text):
    """Gazetteer labels and extra item words found in a piece of text.

    Longest match first, exactly as extract.py: a word already covered by a longer item is not
    counted again ("preacher bench" is not also a "bench", "cable machine" not also a "machine",
    "suspension straps" not also "straps").
    """
    found, taken = set(), []  # labels found; character spans already used by a longer match
    for lab, rx in list(SYNONYMS.items()) + list(EXTRA.items()):
        for m in rx.finditer(text):
            if any(a < m.end() and m.start() < b for a, b in taken):  # overlaps a span already taken
                continue
            taken.append((m.start(), m.end()))
            found.add(lab)
    return found

def or_partners(r):
    """For an ALTERNATIVE mention: the other items of its "or" group (used by enrich.py)."""
    left, right = window(r["sentence"], int(r["start"]), r["surface"])
    other = or_side(left, right)
    return items_in(other) - {r["label"]} if other is not None else set()

def label_mention(r):
    """Return REQUIRED / ALTERNATIVE / OPTIONAL / NOT_NEEDED for one mentions.csv row (dict-like)."""
    s, st, surf = r["sentence"], int(r["start"]), r["surface"]  # the sentence, where the mention starts, the matched words
    left, right = window(s, st, surf)
    lab, field, name = r["label"], (r["field_equipment"] or ""), r["name"]  # gazetteer item, the dataset's own equipment field, exercise name

    # 1. the word is a verb: "Rack the bar", "racking it"
    if lab == "rack" and re.match(r"rack(?:ed|ing)?\b", surf, re.I) and re.match(r"\s*(?:the|it)\b", right, re.I):
        return "NOT_NEEDED"
    # 2. comparison with another exercise: "similar to ... bench press"
    if COMPARISON.search(left[-30:]) or re.match(r"\s*press\b", right, re.I) and lab == "bench" and "press" not in name.lower():
        return "NOT_NEEDED"
    # 3. "bar"/"machine" that is just a part of the equipment already listed. Not for Smith
    #    machine exercises: there the bar and the rack ARE the Smith machine (D18, extract.py).
    if lab in {"barbell", "machine", "rack"} and (field in PART_OF_MACHINE_FIELDS or PART_NAMES.search(name)) \
            and not SMITH_NAME.search(name):
        return "NOT_NEEDED"
    # 3a. guideline v3 (D25): a word that refers back to the equipment or names one of its parts.
    #     "the bar", "the barbell", "the rack" linked to the Smith machine (extract.py) are its parts;
    #     only a phrase that names it ("the Smith machine", "a Smith machine bar") is REQUIRED.
    #     A bare "machine" linked to cable is the listed cable station, named again.
    if lab == "smith machine" and not SMITH_NAME.search(surf):
        return "NOT_NEEDED"
    if lab == "cable" and surf.strip().lower() == "machine":
        return "NOT_NEEDED"
    # 3b. D21: the platform of a machine (leg press, hack squat, calf raise, seated cable row)
    if lab == "platform" and not SMITH_NAME.search(name) and (field == "machine" or PLATFORM_PART.search(s)):
        return "NOT_NEEDED"
    # 4. "or" next to the mention: look at what the other side of "or" names
    #    4a. another item (bench, box, handles, ...)  -> ALTERNATIVE: one of them is needed
    #    4b. no equipment / anything (floor, other object) -> OPTIONAL
    #    4c. the same item ("preacher bench or incline bench") or no item at all
    #        ("up or down", "behind your neck", "two or three feet") -> not a choice, go on
    cues = cue_text(left, right)                 # D22 error 5: brackets of other items left out
    other = or_side(left, right)  # strict: an "or" joined to this mention
    if other is not None and items_in(other) - {lab}:
        return "OPTIONAL" if STRONG_OPTIONAL.search(cues) else "ALTERNATIVE"
    loose = or_side(left, right, strict=False)  # loose: any "or" nearby
    if loose is not None and FALLBACK.search(loose):
        return "OPTIONAL"
    # 5. suggestion / safety / variant cues
    if OPTIONAL_CUE.search(cues):
        return "OPTIONAL"
    # no rule fired: the sentence simply uses the item ("Lie on a flat bench")
    return "REQUIRED"
