# System decisions — gymkg

Version 1 · 2026-12-20 · D47 (movement patterns, checked blind: 27 of 30); graph-v2; next free number D48

Decisions about the systems that answer the questions (milestone 4), from D47 on.
Dataset decisions (D2–D31) are in `DATASET_DECISIONS.md`, graph decisions (D32–D39) in
`GRAPH_DECISIONS.md`, question decisions (D40–D46) in `QUESTION_DECISIONS.md`; the Notion
decision log is the full record. Next free number: **D48**.

| # | Decision | Status |
| --- | --- | --- |
| D47 | Movement patterns: 16 patterns given by rules (name → first instruction → main muscle), checked blind on 30 exercises; replaces D44 | ✅ 27/30 |

---

### D47 · Movement patterns (2026-12-20) ✅
**In simple words.** Every exercise gets one **movement pattern** (how the body moves: squat, hinge,
horizontal pull, …). Two exercises with the same pattern are the most natural substitutes for each
other, so system 3 will rank by it (D52). Replaces D44, which only planned it.

**The 16 patterns.** `press_flat`, `press_incline`, `press_decline`, `fly`, `press_overhead`, `raise`,
`pull_horizontal`, `pull_vertical`, `shrug`, `squat`, `hinge`, `lunge`, `leg_isolation`,
`arm_isolation`, `core`, `other`.

**Where they come from.** The standard strength-and-conditioning classification: Dan John's
fundamental movements (squat, hinge, push, pull, loaded carry; the lunge added by J. Rusin) and the
horizontal/vertical push and pull split (Science for Sport, "Basic movement patterns"). Our additions,
because the dataset is gym/bodybuilding and full of single-joint moves: `fly`, `raise`, `shrug`,
`leg_isolation`, `arm_isolation`, and the flat/incline/decline split of the chest press (the bench
angle from D44). Loaded carries are too few to have their own pattern and fall in `other`.

**How.** `src/graph/patterns.py`: rules on the **name** first, then on the **first instruction**, then a
default from the **main muscle**; otherwise `other`. Result on the 622 exercises: 551 by name, 7 by
instruction, 28 by muscle, 36 `other`. The rules were frozen (commit before the check) and **not changed
after** the check.

**Check (blind).** 30 exercises drawn with seed 47 (`score_patterns.py`); I labelled them on a page that
did not show the program's answer (`eval/pattern_check.json`).
**Result: 27 of 30 agree, 0.90 (95% Wilson CI 0.744–0.965).** The 3 disagreements:
- *Hip Extension with Bands*: program `arm_isolation`, me `leg_isolation` — a **real error**: the word
  "extension" means a triceps move in most names, a hip move here.
- *Hyperextensions With No Hyperextension Bench*: program `hinge`, me `other` — borderline; coaching
  sources usually count back extensions as hinges.
- *Ring Dips*: program `press_flat`, me `arm_isolation` — borderline; dips are a multi-joint push.
My labels are kept as they are (no corrections after seeing the program), so 0.90 is the official figure.

**In the graph (graph-v2).** `pattern` is a property of every Exercise node (`build_graph.py` v2,
`load_neo4j.py` v2). New fingerprint **fc8c8398585baf8c** (graph-v1 was 9fa0ab7c19420990);
`check_graph.py` v2 also checks that every exercise has a pattern from the list.

**Honest limits.** One label per exercise (a thruster is squat + press); name rules can be fooled by a
word with two meanings; the check has one labeller and 30 exercises, so the interval is wide.
**Future work (from D44):** split shoulder, biceps and triceps exercises by arm position.
