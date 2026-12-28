"""Step 1 - find every equipment mention in the instructions.

Version 4 · 2026-12-28 · comments and docstrings added, no change in behaviour
Version 3 · 2026-12-02 · new items smith machine (D18), preacher bench (D17), platform (D21),
                         suspension trainer and landmine (D24); cable machine / pulley machine /
                         lat pulldown machine / cable crossover are now "cable" (D20, D24);
                         in a Smith machine exercise "bar", "barbell" and "rack" link to the
                         Smith machine (D18); "straps" in a suspended exercise link to the
                         suspension trainer (D24); a bare "machine" in a cable exercise is the
                         cable station: "cable" (D20)
Version 2 · 2026-11-27 · output file names equipment_mentions.csv / .json (grouped copy)
Version 1 · 2026-11-24 · first version

For each exercise, split the instructions into sentences, find every phrase
from the gazetteer, map it to a canonical equipment label and keep the
sentence as context. Output: data/processed/equipment_mentions.csv, one row
per mention, and equipment_mentions.json, the same rows grouped by exercise.

Entity linking with context (the same word can name different items):
  "bar"     - smith machine  in a Smith machine exercise (see smith_context)
            - pull-up bar    if the exercise name is a pull-up / chin-up (or the sentence
                             talks about hanging / chin over), and the name is not a clean,
                             snatch or other barbell lift
            - e-z curl bar   if the listed equipment is the e-z curl bar
            - barbell        otherwise
  "barbell", "rack"          - smith machine in a Smith machine exercise ("lift it off the rack")
  "straps"                   - suspension trainer in a suspended exercise (Suspended Row, ...)
  "machine"                  - cable in a cable exercise: the listed equipment is cable, or the
                               exercise names a cable / pulley / lat pulldown machine ("Face away
                               from the machine, straddling the cable")

Run from the project folder:  uv run python src/dataset/equip/extract.py
"""
__version__ = "4"

import csv, json, re
from pathlib import Path

# Runs on ALL 876 exercises on purpose: the hand-labelled test sets in eval/ point at
# mentions of all exercises, so this file must not shrink when the scope changes.
# The category filter (src/dataset/filter_exercises.py, decision D10) is applied in enrich.py.
RAW = Path("data/raw/exercises.json")  # all 876 exercises of the original dataset
OUT_CSV = Path("data/processed/equipment_mentions.csv")  # one row per mention: input of rules.py and enrich.py
OUT_JSON = Path("data/processed/equipment_mentions.json")  # the same rows grouped by exercise, for reading by hand


# canonical label -> regex. Order matters: the longest match wins (see "taken" in mentions()),
# and at equal position the entry listed first wins. So compound names come first:
# "smith machine" before "rack" and "machine", "preacher bench" before "bench",
# "cable machine" before "machine", "elevated platform" is one platform mention.
GAZETTEER = [
    ("smith machine",      r"smith machines?(?: bar)?|smith rack"),                       # D18
    ("pull-up bar",        r"pull-?up bar|chin-?up bar|chinning bar"),
    ("e-z curl bar",       r"\be-?z(?:[ -]curl)? bar\b|\bez-?bar\b"),
    ("preacher bench",     r"preacher (?:curl )?bench(?:es)?"),                            # D17
    ("suspension trainer", r"suspension (?:straps?|trainers?)|\btrx\b|gymnastic rings|\brings\b"),  # D24
    ("landmine",           r"\bland ?mines?\b"),                                           # D24
    ("medicine ball",      r"medicine ball"),
    ("exercise ball",      r"exercise ball|stability ball|swiss ball|physio ball|bosu"),
    ("foam roll",          r"foam roll(?:er)?"),
    ("kettlebells",        r"kettlebells?"),
    ("dumbbell",           r"dumbbells?"),
    ("barbell",            r"barbells?|\bbar\b"),
    ("bench",              r"\bbench(?:es)?\b"),
    ("rack",               r"squat rack|power rack|\bracks?\b"),                           # Smith machine left (D18)
    ("cable",              r"(?:\bcable|\bpulley|\bhigh[- ]pulley|\blow[- ]pulley|\blat pull-?down|\bpull-?down) machines?\b"
                           r"|cable crossover|cable station|\bcables?\b|\bpulleys?\b"),    # D20, D24
    ("bands",              r"\bbands?\b"),
    ("platform",           r"(?:\b(?:elevated|raised|sturdy|short|step) )?\bplatforms?\b"),  # D21: box or bench
    ("box",                r"\bbox(?:es)?\b|\bstep\b(?= ?(?:up|bench))"),
    ("rope",               r"\bropes?\b"),
    ("chains",             r"\bchains?\b"),
    ("plates",             r"\bplates?\b"),
    ("mat",                r"\bmat\b"),
    ("towel",              r"\btowels?\b"),
    ("sled",               r"\bsleds?\b|\bprowler\b"),
    ("machine",            r"\bmachine\b"),
]
# Context cues for linking an ambiguous word (see the module docstring):
# HANG / PULLUP_NAME   a "bar" you hang from is a pull-up bar
# BARBELL_LIFT         ... unless the exercise is a barbell lift ("Hang Clean" also says "hang")
# SENT                 a sentence ends after . ! or ? followed by a space
# SMITH, SMITH_VARIANT the exercise is (or is only optionally) done on a Smith machine
# SUSPENDED_NAME, STRAPS   "straps" of a suspended exercise are the suspension trainer
# CABLE_MACHINE        the instructions name a cable / pulley machine
HANG = re.compile(r"\bhang(?:ing)? (?:from|on)|chin over|chin above|pull-?up|chin-?up", re.I)
PULLUP_NAME = re.compile(r"pull-?ups?\b|chin-?ups?\b|\bchins\b|hanging", re.I)
BARBELL_LIFT = re.compile(r"clean|snatch|jerk|deadlift|row|squat|press|curl", re.I)
SENT = re.compile(r"(?<=[.!?])\s+")
SMITH = re.compile(r"\bsmith\b", re.I)
SMITH_VARIANT = re.compile(r"(?:also|can|could) use a smith machine", re.I)   # "You can also use a smith machine."
SUSPENDED_NAME = re.compile(r"suspended|with straps", re.I)
STRAPS = re.compile(r"\bstraps?\b", re.I)
CABLE_MACHINE = re.compile(r"(?:\bcable|\bpulley|\blat pull-?down|\bpull-?down) machine", re.I)


def smith_context(ex):
    """True when the exercise is done on a Smith machine (D18).

    Either the name says so ("Smith Machine Squat"), or the instructions place the exercise
    on a Smith machine ("Adjust a bar in a Smith machine", "facing a Smith machine bar or ...").
    A Smith machine named only as a variant ("You can also use a smith machine.") does not count:
    there "the bar" is still a barbell.
    """
    text = " ".join(ex["instructions"])  # all instruction steps as one text
    if SMITH.search(ex["name"]):
        return True
    return bool(SMITH.search(text)) and not SMITH_VARIANT.search(text)


def mentions(ex):
    # ex: one exercise dict from exercises.json
    """Yield (label, surface, sentence, sentence_index, char_start) for one exercise."""
    sents = [s for ins in ex["instructions"] for s in SENT.split(ins) if s.strip()]  # every instruction step split into sentences
    smith = smith_context(ex)  # the three context flags are computed once per exercise
    suspended = bool(SUSPENDED_NAME.search(ex["name"]))
    cable = ex["equipment"] == "cable" or bool(CABLE_MACHINE.search(" ".join(ex["instructions"])))
    for i, s in enumerate(sents):
        taken = []                       # spans already used by a longer phrase
        found = []
        # gazetteer order = priority: a longer item listed earlier takes its words first
        for label, rx in GAZETTEER:
            for m in re.finditer(rx, s, re.I):
                if any(a < m.end() and m.start() < b for a, b in taken):
                    continue             # overlaps e.g. "bar" inside "pull-up bar"
                taken.append((m.start(), m.end()))
                lab, word = label, m.group().lower()  # the label may still be changed by the linking rules below
                if label == "machine" and cable and not smith:
                    lab = "cable"                # D20: the cable station of a cable exercise
                elif smith and (label == "barbell" or (label == "rack" and word.startswith("rack"))):
                    lab = "smith machine"        # D18: "the bar" / "lift it off the rack" of a Smith machine
                elif label == "barbell" and word == "bar":
                    name = ex["name"]
                    if (PULLUP_NAME.search(name) or HANG.search(s)) and not BARBELL_LIFT.search(name):
                        lab = "pull-up bar"      # "hold the bar" in a chin-up
                    elif ex["equipment"] == "e-z curl bar":
                        lab = "e-z curl bar"     # "grab the bar" in an EZ-bar skullcrusher
                found.append((m.start(), lab, m.group()))  # (position, linked label, words as written)
        if suspended:                            # D24: "lean into the straps" in Suspended Row, ...
            for m in STRAPS.finditer(s):
                if not any(a < m.end() and m.start() < b for a, b in taken):
                    taken.append((m.start(), m.end()))
                    found.append((m.start(), "suspension trainer", m.group()))
        for start, lab, surface in found:        # gazetteer order, as in version 2
            yield lab, surface, s, i, start


def main():
    """Find the mentions of every exercise and write them as a CSV (one row each) and a grouped JSON.

    Example row: exercise_id=Barbell_Bench_Press_-_Medium_Grip, label=bench, surface="flat bench",
    sent_idx=0, start=10, sentence="Lie back on a flat bench."
    """
    data = json.loads(RAW.read_text(encoding="utf-8"))
    rows = []
    for ex in data:
        for lab, surf, s, i, start in mentions(ex):
            rows.append({"exercise_id": ex["id"], "name": ex["name"],
                         "field_equipment": ex["equipment"] or "",
                         "label": lab, "surface": surf, "sent_idx": i,
                         "start": start, "sentence": s})
    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_CSV, "w", newline="", encoding="utf-8") as f:
        # the column names are the keys of the first row
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print(f"{len(rows)} mentions in {len({r['exercise_id'] for r in rows})} exercises -> {OUT_CSV}")

    # The same rows grouped by exercise, for reading and checking by hand.
    # Exercises with no mention are left out, exactly as in the CSV.
    grouped = {}
    for r in rows:
        entry = grouped.setdefault(r["exercise_id"], {
            "name": r["name"],
            "field_equipment": r["field_equipment"],
            "mentions": [],
        })
        entry["mentions"].append({k: r[k] for k in ("label", "surface", "sent_idx", "start", "sentence")})
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(grouped, f, indent=1, ensure_ascii=False)   # ensure_ascii=False keeps "é" readable
    print(f"{len(grouped)} exercises with mentions -> {OUT_JSON}")


if __name__ == "__main__":
    main()
