"""Step 3 of the equipment extraction: decide, for every exercise, which equipment it needs.

Version 5 · 2026-12-28 · comments and docstrings added, no change in behaviour
Version 4 · 2026-12-04 · guideline v3 (D25): references to the Smith machine are now NOT_NEEDED,
                         so the Smith machine comes from a phrase naming it or from the exercise
                         name ("Smith Single-Leg Split Squat", "Decline Smith Press"); the name
                         rule (D16) is blocked only by a mention that decides the item (REQUIRED,
                         OPTIONAL, ALTERNATIVE), not by a NOT_NEEDED reference
Version 3 · 2026-12-02 · D16: the exercise name no longer settles an "or" group (the
                         instructions win); an item named only in the name is added;
                         D18 option A: "smith machine" replaces the generic field value "machine";
                         D21: "platform" means one of [bench, box];
                         D22 errors 1-2: an "or" group in an anchor sentence does not absorb a
                         later REQUIRED use of its items; error 3 follows from D16
Version 2 · 2026-11-27 · "X or Y" groups -> equipment_one_of (D13); file names fixed
Version 1 · 2026-11-25 · first version

Input
  data/processed/exercises_filtered.json   the 622 kept exercises   (src/dataset/filter_exercises.py)
  data/processed/equipment_mentions.csv    one row per equipment word (src/dataset/equip/extract.py)
Output
  data/processed/equipment_mentions_labelled.csv   the mentions + "role" and "partners" columns,
                                                   to check the rules by hand
  data/processed/exercises_enriched.json   the 622 exercises with four new fields:
      equipment_required   the original field + every item that wins the vote below
      equipment_one_of     groups of items joined by "or": at least ONE item of each group
                           is needed ("a box or bench" -> ["bench", "box"])
      equipment_optional   items mentioned only as a suggestion or a variant
      equipment_evidence   for each added item or group, the sentence that justified it

How the decision is made
  1. rules.py gives every mention a role: REQUIRED, ALTERNATIVE, OPTIONAL or NOT_NEEDED.
  2. For each exercise and each item, the mentions vote: the item is required when it
     has MORE REQUIRED mentions than OPTIONAL ones. ALTERNATIVE and NOT_NEEDED mentions
     do not vote.
  3. Every ALTERNATIVE mention forms a group with the items on the other side of its "or"
     (rules.or_partners). An item of the group is "needed on its own" when it is the
     dataset's equipment value, or it is REQUIRED in a sentence before the "or", or (anchor
     groups only) it is REQUIRED in a later sentence. Then it covers the need and the others
     become optional. Otherwise the group goes to equipment_one_of and its items leave
     equipment_required: a later "sit on the bench" after "place a bench or a box behind you"
     refers back to the chosen option, it does not make the bench necessary.
     Anchor groups (D22): when the "or" sentence says where to anchor something ("Secure a
     band to the base of a rack or the bench"), a later use of an item is a different job
     ("Lay on the bench"), so that item is needed on its own.
     The exercise name does NOT settle a group any more (D16): "Flat Bench Leg Pull-In" with
     "Lie on an exercise mat or a flat bench" keeps the group [bench, mat].
  4. "platform" (D21) is not an item of its own: a required platform becomes the group
     [bench, box], unless a bench or a box is already required; an optional platform makes
     bench and box optional; inside an "or" group it is replaced by bench and box.
  5. D17: when "preacher bench" is required, a plain "bench" is not added as well (it is
     the same bench: "on top of the bench pad").
     D18 option A: when "smith machine" is required and the dataset value is the generic
     "machine", the Smith machine replaces it (the graph links smith machine IS_A machine).
  6. D16: an item named in the exercise name and not decided anywhere else (not in the field, no
     REQUIRED / OPTIONAL / ALTERNATIVE mention; "Smith" alone names the Smith machine) is added as required, except after a negation ("With No Hyperextension
     Bench"), for "bench press" on a machine that is not a Smith machine, and when it is a
     bar of another type than the field (the field wins: "Reverse Barbell Preacher Curls"
     keeps its e-z curl bar).
  7. "body only" is removed when a real item or group is added (a mat is still equipment).

Run from the project folder:  uv run python src/dataset/equip/enrich.py
"""
__version__ = "5"

import json
import re
from collections import defaultdict
from pathlib import Path

import pandas as pd

from extract import GAZETTEER                   # same folder: the item names and their regexes
from rules import label_mention, or_partners   # rules.py sits in the same folder as this file

EXERCISES = Path("data/processed/exercises_filtered.json")  # input: the 622 kept exercises
MENTIONS = Path("data/processed/equipment_mentions.csv")  # input: one row per equipment word (all 876 exercises)
OUT_MENTIONS = Path("data/processed/equipment_mentions_labelled.csv")  # output: the mentions with their role, for hand checks
OUT = Path("data/processed/exercises_enriched.json")  # output: dataset-v1 (checked by freeze_check.py)

PLATFORM = ("bench", "box")                     # D21: what a generic platform can be
# D22: an anchor verb followed by a destination ("secured TO either band pegs, the rack, or dumbbells");
# the group's items must come after the destination word, so "Secure a band or rope in place above
# the box" (the band itself is anchored) is not an anchor group
ANCHOR = re.compile(r"\b(?:secur\w*|attach\w*|anchor\w*|tie|tied|loop\w*)\b[^.]*?\b(?:to|onto|around|from)\b", re.I)
ITEM_RX = {lab: re.compile(rx, re.I) for lab, rx in GAZETTEER}  # item -> compiled regex, used by anchor_group()
# a later sentence about the anchoring itself is the SAME job, not a new use of the item
# ("ensure that the dumbbells you are using are heavy enough for the bands")
SAME_JOB = re.compile(r"tension|heavy enough|secur\w*|anchor\w*|attach\w*", re.I)
# "no" or "without" up to two words before an item named in the exercise name
NEGATION = re.compile(r"\b(?:no|without)\s+(?:\w+\s+){0,2}$", re.I)                  # D16
BARS = {"barbell", "e-z curl bar"}               # D16: bar types; the field wins over the name
NAME_ITEMS = [(lab, re.compile(rx, re.I)) for lab, rx in GAZETTEER
              if lab not in {"platform", "machine"}]   # "machine" in a name is the exercise type


def expand(group):
    """D21: replace "platform" inside a group by the items a platform can be."""
    return frozenset((set(group) - {"platform"}) | (set(PLATFORM) if "platform" in group else set()))


def anchor_group(group, text):
    """True when the "or" sentence says WHERE something is anchored and the group lists those places."""
    # Example: "Secure a band to the base of a rack or the bench" with group {rack, bench} -> True;
    # "Place a bench or a box behind you" (no anchor verb) -> False.
    a = ANCHOR.search(text)
    if not a:
        return False
    after = text[a.end():]
    return all(ITEM_RX[i].search(after) for i in group if i in ITEM_RX)


def name_items(ex):
    """D16: equipment items named in the exercise name, minus the exceptions."""
    # Example: "Smith Machine Bench Press" -> {"bench", "smith machine"}; "Machine Bench Press" -> set().
    name, field = ex["name"], ex["equipment"] or ""
    found = set()
    taken = []  # character spans already matched by a longer item
    for lab, rx in NAME_ITEMS:
        for m in rx.finditer(name):
            if any(a < m.end() and m.start() < b for a, b in taken):
                continue
            taken.append((m.start(), m.end()))
            if NEGATION.search(name[:m.start()]):
                continue                        # "Hyperextensions With No Hyperextension Bench"
            if lab == "barbell" and m.group().lower() == "bar":
                continue                        # "Long Bar Row", "T-Bar Row": not a barbell by name
            if lab == "bench" and re.match(r"\s*press", name[m.end():], re.I) \
                    and field == "machine" and not re.search(r"\bsmith\b", name, re.I):
                continue                        # "Machine Bench Press": the machine has its own seat
            if lab in BARS and field in BARS and lab != field:
                continue                        # the field wins over the name for the bar type
            found.add(lab)
    if re.search(r"\bsmith\b", name, re.I):
        found.add("smith machine")              # "Decline Smith Press": "Smith" alone names the machine
    return found


def main():
    """Label every mention, let the mentions vote per item, and write the four new equipment fields.

    Example: Barbell Bench Press - Medium Grip (field "barbell"; "Lie back on a flat bench" is REQUIRED,
    "inside a rack" is REQUIRED) -> equipment_required = ["barbell", "bench", "rack"].
    """
    exercises = json.loads(EXERCISES.read_text(encoding="utf-8"))
    m = pd.read_csv(MENTIONS).fillna({"field_equipment": ""})  # m: one row per mention, as written by extract.py

    # 1. role of every mention, and the "or" partners of the ALTERNATIVE ones
    m["role"] = [label_mention(r) for _, r in m.iterrows()]
    m["partners"] = [";".join(sorted(or_partners(r))) if role == "ALTERNATIVE" else ""
                     for (_, r), role in zip(m.iterrows(), m["role"])]
    m.to_csv(OUT_MENTIONS, index=False)

    # 2. votes per exercise and item, and the sentences that made an item REQUIRED
    votes = defaultdict(lambda: defaultdict(lambda: {"REQUIRED": 0, "OPTIONAL": 0}))  # exercise -> item -> {"REQUIRED": n, "OPTIONAL": n}
    evidence = defaultdict(dict)  # exercise -> item -> the first sentence that made it REQUIRED
    groups = defaultdict(dict)        # exercise -> {frozenset(items): (sent_idx, sentence)}
    req_sents = defaultdict(lambda: defaultdict(dict))  # exercise -> item -> {sentence index: sentence} with a REQUIRED mention
    decided = defaultdict(set)        # exercise -> items a mention decides: REQUIRED, OPTIONAL, ALTERNATIVE (D16)
    for _, r in m.iterrows():
        if r.role != "NOT_NEEDED":    # a NOT_NEEDED reference ("the bar" of the Smith machine) decides nothing
            decided[r.exercise_id].add(r.label)
        if r.role in ("REQUIRED", "OPTIONAL"):
            votes[r.exercise_id][r.label][r.role] += 1
        if r.role == "REQUIRED":
            evidence[r.exercise_id].setdefault(r.label, r.sentence)
            req_sents[r.exercise_id][r.label][int(r.sent_idx)] = r.sentence
        if r.role == "ALTERNATIVE":
            g = frozenset({r.label} | set(filter(None, r.partners.split(";"))))  # the mentioned item plus its "or" partners, e.g. {box, bench}
            groups[r.exercise_id].setdefault(g, (int(r.sent_idx), r.sentence))

    # 3. new fields for each kept exercise (mentions of dropped exercises are simply not used)
    added = defaultdict(int)  # item -> how many exercises got it as an extra requirement (for the log)
    n_changed = n_one_of = n_name_only = 0  # counters printed at the end
    for ex in exercises:
        eid = ex["id"]
        base = {ex["equipment"]} if ex["equipment"] else set()     # the original single value
        v = votes[eid]  # this exercise's votes
        required = base | {item for item, c in v.items() if c["REQUIRED"] > c["OPTIONAL"]}  # step 2: more REQUIRED than OPTIONAL mentions
        optional = {item for item, c in v.items() if c["OPTIONAL"]}  # at least one OPTIONAL mention
        one_of, group_evidence = [], {}  # the "or" groups that stay, and their sentences

        # "or" groups, with "platform" expanded to bench / box (D21); drop a group contained in a
        # bigger one ("box or bench" seen from both sides is one group)
        raw = groups[eid]
        expanded = {}
        for g, (g_sent, g_text) in raw.items():
            expanded.setdefault(expand(g), (g_sent, g_text))
        gs = [g for g in expanded if not any(g < h for h in expanded)]  # "g < h" = g is a strict subset of h
        for g in gs:
            g_sent, g_text = expanded[g]
            anchor = anchor_group(g, g_text)
            # needed on its own: the dataset's value, required in a sentence BEFORE the "or",
            # or, for an anchor group (D22), required in a LATER sentence too
            own = {i for i in g if i in base
                   or any(s < g_sent or (anchor and s > g_sent and not SAME_JOB.search(txt))
                          for s, txt in req_sents[eid].get(i, {}).items())}
            if own:
                rest = g - own - base                 # the need is covered: the other items are options,
                optional |= rest                      # and their later mentions only refer back to the
                required -= rest                      # anchoring choice ("the dumbbells ... heavy enough")
                required |= own
            else:
                one_of.append(sorted(g))          # later mentions ("sit on the bench") only refer back
                required -= g                     # to the chosen option, so they do not make it required
                group_evidence[" | ".join(sorted(g))] = g_text

        # D21: a required platform is a [bench, box] group, unless a bench or a box is already required
        if "platform" in required:
            required.discard("platform")
            if not required & set(PLATFORM) and sorted(PLATFORM) not in one_of:
                one_of.append(sorted(PLATFORM))
                group_evidence[" | ".join(sorted(PLATFORM))] = evidence[eid].get("platform", "")
        if "platform" in optional:
            optional.discard("platform")
            optional |= set(PLATFORM)

        # D16 (before D17 / D18, which look at the required items): an item named only in the exercise name, and nowhere else, is required
        seen = decided[eid] | (set(PLATFORM) if "platform" in decided[eid] else set())   # a platform covers bench / box
        for item in name_items(ex) - base - seen:
            required.add(item)
            evidence[eid].setdefault(item, f"exercise name: {ex['name']}")
            n_name_only += 1

        # D17: a plain "bench" mention next to a required preacher bench refers to it ("the bench pad")
        if "preacher bench" in required and "bench" not in base:
            required.discard("bench")

        # D18 option A: the Smith machine replaces the generic "machine" of the dataset field
        if "smith machine" in required and "machine" in base:
            required.discard("machine")

        if len(required) > 1 or one_of:
            required.discard("body only")
        in_groups = {item for g in one_of for item in g}  # an item inside an "or" group is never also required on its own
        required -= in_groups
        ex["equipment_required"] = sorted(required)
        ex["equipment_one_of"] = sorted(one_of)
        ex["equipment_optional"] = sorted(optional - required - in_groups)
        # keep evidence only for items that were ADDED (the dataset's own value needs none)
        ex["equipment_evidence"] = {item: s for item, s in evidence[eid].items()
                                    if item not in base and item in required}
        ex["equipment_evidence"].update(group_evidence)
        for item in required - base:
            added[item] += 1
        n_changed += bool(required - base)
        n_one_of += bool(one_of)

    OUT.write_text(json.dumps(exercises, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"mention roles: {m['role'].value_counts().to_dict()}  -> {OUT_MENTIONS}")
    print(f"{n_changed} of {len(exercises)} exercises got at least one extra required item -> {OUT}")
    print(f"{n_one_of} exercises need one item out of an \"or\" group (equipment_one_of)")
    print(f"{n_name_only} items added only from the exercise name (D16)")
    print("items added:", dict(sorted(added.items(), key=lambda kv: -kv[1])))


if __name__ == "__main__":
    main()
