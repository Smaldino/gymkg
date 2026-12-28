# System decisions — gymkg

Version 24 · 2026-12-28 · D66: two cards re-judged as slips (s3, s5 1.00; blind first pass 0.94, 0.97 kept in the record)
Version 23 · 2026-12-28 · D66 result (one judge): s5 0.97, s3 0.94, s1 0.56, s4 0.39, s2 0.08; next free number D67
Version 22 · 2026-12-28 · future work: new equipment items (parallel bars, cable attachments, machine kinds); next free number D67
Version 21 · 2026-12-28 · D63, D65, D66 amended to the lean versions actually run, with results; D64 done; next free number D67
Version 20 · 2026-12-26 · M6 decisions D63–D66 (real questions, the test run, hand checks, human judgement); a stray D60 line moved back; next free number D67
Version 19 · 2026-12-26 · D62 is in DATASET_DECISIONS.md (corpus statistics); next free number D63
Version 18 · 2026-12-26 · D60 result on dev (second round, consistency review); D60 'Rejected' line completed;
                         future work: unilateral vs bilateral; next free number D62
Version 17 · 2026-12-23 · D61 (deltoid heads); next free number D62
Version 16 · 2026-12-23 · D60 (faithfulness check); next free number D61
Version 15 · 2026-12-23 · D59 final numbers (hand check complete; s5 vs s4 McNemar); next free number D60
Version 14 · 2026-12-23 · D59 (trustworthy linking of the LLM's answers); next free number D60
Version 13 · 2026-12-22 · D56: back to Kaggle (the account was recovered); Colab 4-bit kept as a backup
Version 12 · 2026-12-22 · D56 amended: Colab (one T4) in 4-bit instead of Kaggle
Version 11 · 2026-12-22 · M5: D56 (the LLM), D57 (system 4), D58 (system 5); next free number D59
Version 10 · 2026-12-20 · D52 amended: question files regenerated on graph-v3 (only n_substitutes changes)
Version 9 · 2026-12-20 · D55 (official scoring of systems 1–3 on dev); D54 result 30/30; next free number D56
Version 8 · 2026-12-20 · D54 (system 3 in Cypher, compared with Python); next free number D55
Version 7 · 2026-12-20 · D53 (system 3, graph filter + ranking); next free number D54
Version 6 · 2026-12-20 · D52 (no IS_A: every item means only itself; graph-v3); the system-3 decisions become D53–D55; next free number D53
Version 5 · 2026-12-20 · D51 (system 2, dense retrieval); embeddings.py; next free number D52
Version 4 · 2026-12-20 · D50 (system 1, random baseline); common.py; next free number D51
Version 3 · 2026-12-20 · D49 (dev set, questions_dev.jsonl); next free number D50
Version 2 · 2026-12-20 · D48 (what the systems receive and return); next free number D49
Version 1 · 2026-12-20 · D47 (movement patterns, checked blind: 27 of 30); graph-v2; next free number D48

Decisions about the systems that answer the questions (milestone 4), from D47 on.
Dataset decisions (D2–D31) are in `DATASET_DECISIONS.md`, graph decisions (D32–D39) in
`GRAPH_DECISIONS.md`, question decisions (D40–D46) in `QUESTION_DECISIONS.md`; the Notion
decision log is the full record. Next free number: **D67** (D62, corpus statistics, is in `DATASET_DECISIONS.md`).

| # | Decision | Status |
| --- | --- | --- |
| D47 | Movement patterns: 16 patterns given by rules (name → first instruction → main muscle), checked blind on 30 exercises; replaces D44 | ✅ 27/30 |
| D48 | Systems' input and output: gold reading first, end-to-end as a second run; exactly 3 distinct exercise ids, each with a reason | ✅ |
| D49 | Dev set: 30 questions (8/8/8 + 6 "only"), seed 49, exercises not in the test set; build and tune on dev, test run once in M6 | ✅ |
| D50 | System 1: 3 random exercises sharing a primary muscle, equipment ignored; seed "50-<question id>" | ✅ |
| D51 | System 2: dense retrieval, all-MiniLM-L6-v2 on name + all instructions, query = the exercise to replace, no filter | ✅ |
| D52 | No IS_A: "no bench" ≠ no preacher bench, "no machine" ≠ no smith machine; graph-v3; replaces D36; machine kinds = future work | ✅ |
| D53 | System 3: filter (same primary muscle + D37 allowed) then rank (pattern 3, mechanic 1, force 1, secondary Jaccard 1, level 0.5; cosine tie-break) | ✅ |
| D54 | System 3 in Cypher (filter + score in Neo4j, cosine tie-break in Python), must equal Python on all 30 dev questions | ✅ 30/30 |
| D55 | Scoring on dev: D46 metrics, gold + end-to-end; same pattern descriptive only; D53 weights kept; McNemar as a dry run | ✅ |
| D56 | The LLM: Qwen/Qwen3-8B (open weights), pinned revision, thinking off, on Kaggle T4 ×2 in float16 (Colab 4-bit only as a backup); same model for systems 4 and 5 | ✅ |
| D57 | System 4: gold reading as text + raw question; zero-shot JSON prompt; greedy; names linked with the M3 linker | ✅ |
| D58 | System 5: top 10 of system 3 with graph facts, LLM picks 3 by code with fact-based reasons; no filling | ✅ |
| D59 | System 4 links: equipment-aware linker for LLM names; every counted violation and 30 random other links checked by hand | ✅ |
| D60 | Faithfulness check of GraphRAG reasons: 90 reasons (30 answers × 3, gold input), faithful / not faithful (invents · contradicts · equipment); dev = trial run, test = official (M6) | ✅ |
| D61 | Deltoid heads (front · side · rear · rotator · other) for the 106 shoulder exercises: rules (name → instructions → pattern) agree with the blind hand labels on 69/75; hand labels used; same head +2 in ranking ("other" no bonus), never a filter; graph-v4; finer muscles elsewhere = future work | ✅ |
| D63 | Real questions from friends: 19 collected, pre-labelled by the assistant and corrected by the author (11 in scope · 1 partly · 7 out); reader on the 12: exercise 7/12, constraints 2/12; s1–s3 on them (s4–s5 not re-run); lexicon not changed | ✅ |
| D64 | The test set is run once: pre-flight (dataset-v1, graph-v4, questions SHA 941ac19f, no results yet), s1–s3 locally, s4–s5 on Kaggle (440 answers), nothing changed after | ✅ |
| D65 | Hand checks on test (lean): system-4 links behind every counted violation (107 pairs; 16 identical names accepted automatically), no random sample; faithfulness on 20 GraphRAG answers (5 per group) × 3 = 60 cards: 47/60 = 0.78 | ✅ |
| D66 | Human judgement of quality (lean): 12 test questions (3 per group, seed 66), 138 unique (question, suggestion) cards, blind and shuffled, one judge (the author): good substitutes s5 1.00 · s3 1.00 (blind first pass 0.97 · 0.94) · s1 0.56 · s4 0.39 · s2 0.08 | ✅ |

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

### D48 · What every system receives and returns (2026-12-20) ✅
**In simple words.** All five systems (1 random, 2 embedding search, 3 graph ranking, 4 LLM alone,
5 GraphRAG) get the same input and give the same kind of answer, so one scoring program (D46) judges them all.

**Input, two runs.**
- **Gold (main results).** The system gets the correct reading stored with each question in
  `questions_v1.jsonl` (`exercise_id`, `mode`, `missing` / `allowed`). The generator built each sentence from
  these fields, so they are certain. Differences between systems then come only from the systems
  (ablation: change one thing at a time).
- **End-to-end (second run).** The system gets only the `question` text; the M3 reader rebuilds the reading,
  so reader mistakes are included. On the 110 generated questions the reader is 110/110, so the two runs
  should be close; the friends' questions show the reader's real effect.

**Output.** One JSONL line per question, system and input:
`{"question_id", "system": "s1".."s5", "input": "gold" | "end2end", "suggestions": [{"id", "reason"} × 3]}`.
- Exactly **3 distinct** exercise ids from the dataset; fixed k = 3 keeps valid@3 and the violation rate comparable.
- System 4 answers with names; they are linked to ids with the M3 linker, and a name that cannot be linked
  counts as "not in dataset" (D46).
- More than 3 answers: the first 3 distinct ones are kept; fewer than 3: missing slots count as invalid.
- Suggesting the exercise to be replaced counts as invalid.
- Every suggestion has a one-line reason (template reasons for systems 1–2); GraphRAG's reasons are used for
  the faithfulness check.

### D49 · The dev set (2026-12-20) ✅
**In simple words.** The systems are built and tuned (for example the weights of system 3's ranking) on a
separate set of **30 dev questions**; the 110 test questions are run **once**, in M6, and the systems are not
changed after seeing test results. Tuning on the test would overfit to it (train / validation / test, 0A.8).

**How.** `generate_questions.py` v2 with `--dev` → `data/questions/questions_dev.jsonl`: seed 49; groups as in
the test set (8 × 1 missing item, 8 × 2, 8 × 3, 6 "only X"); each question has at least 3 allowed substitutes;
ids d001–d030. The default run still wrote `questions_v1.jsonl` byte for byte on graph-v2 (SHA-256 c557c22f81f19394…);
since graph-v3 (D52) only its `n_substitutes` counts changed (test 941ac19f…, dev 8f3936fa…).

**No overlap (option A).** The test set uses 48 of the 60 exercises the lexicon has words for, so the dev set
draws from the **other dataset exercises** (each at most once: 30 distinct, 0 shared with the test set) and
writes them with their dataset name in lower case. Alternatives rejected: only the 12 lexicon exercises left
(too narrow); the same 48 exercises with other missing items (leakage).

**What it looks like.** Primary muscles: shoulders 8, triceps 7, abdominals 4, biceps 3, others 1–2 (the
dataset has many isolation exercises; the test set has more chest and legs). Reader on dev: constraints 30/30,
exercise 29/30 — "squat with chains" is read as `Barbell_Squat`, because the lexicon word "squat" matches
exactly before the longer dataset name. This only affects the end-to-end run (D48); the reader stays frozen
(questions-v1) and the case is noted as a known limit.

### D50 · System 1: the random baseline (2026-12-20) ✅
**In simple words.** For each question, system 1 takes every other exercise that shares a primary muscle with
the exercise to replace and picks 3 at random. It **ignores the equipment**. It is the floor every real system
must beat, and its violation rate shows how hard the constraints are: how often "same muscle" alone breaks them.

**Alternatives rejected.** Random over all 622 exercises (fails on the muscle too, so it says nothing about the
constraints); random among the allowed exercises (already half of system 3; it would hide what the graph
filter is worth).

**How.** `src/systems/s1_random.py`; reason "random pick, same primary muscle (…)". The generator is seeded
with "50-<question id>", so every run gives the same file. `src/systems/common.py` (shared by all systems):
loads the dev or test set, gives the gold or end-to-end reading (D48), applies the output rules (not the
exercise itself, no repeats, at most 3), writes `results/<set>/<system>_<input>.jsonl`.

**First look (dev, gold; the official scoring is D54).** Questions with at least one suggestion that breaks a
constraint: 1 missing item 3/8, 2 items 5/8, 3 items 5/8, "only X" 6/6 — it grows with the constraints, as
expected for a system that ignores them.

### D51 · System 2: dense retrieval (2026-12-20) ✅
**In simple words.** Every exercise becomes a vector; system 2 returns the 3 exercises closest (cosine) to the
exercise to replace. It does not look at the constraints: it is the "R" of RAG alone, meaning without rules
(2A, 2C; S-RAG 35–44).

**Choices.**
1. Exercise text = **name + all instructions** (rejected: name only, too little for names like "Good Morning";
   name + first instruction, which suits the reader's quick match, not a full description of the movement).
2. Query = **the exercise to replace**, not the user's sentence: "no bench" contains "bench" and would pull the
   query towards bench exercises; embeddings handle negation badly. This goes in the report as a reason why
   plain retrieval is not enough.
3. Model **all-MiniLM-L6-v2** (same as the reader; small, CPU), no equipment filter; reason
   "cosine 0.91 to the exercise".

**How.** `src/systems/embeddings.py` builds the 622 normalised vectors and caches them in `data/embeddings/`
(not in git, rebuilt when the exercise file changes); `src/systems/s2_dense.py`.

**First look (dev, gold; official scoring in D54).** At least one violating suggestion in **every** question
(8/8, 8/8, 8/8, 6/6): worse than random, because the closest exercises are variants of the same movement with
the same equipment (Overhead Cable Curl → Lying Cable Curl, Standing Biceps Cable Curl, Reverse Cable Curl).
Only 57/90 suggestions share a primary muscle (random: 90/90 by construction): similar text is not always the
same muscle. This is the clearest evidence that similarity needs the rules of the graph.

### D52 · Every item means only itself: no IS_A (2026-12-20) ✅
**In simple words.** Until now "no bench" also removed the **preacher bench**, and "no machine" also removed the
**smith machine** (D36, IS_A, applied by step 1 of D37). Reviewing M2, I decided this is wrong: users see these as
**different items** ("the bench is taken" means the flat or adjustable bench; a smith machine is a barbell on rails,
closer to a rack than to a leg press). A constraint must mean what the user means; removing more throws away good
substitutes (no Preacher Curl when only the flat bench is busy). The home case ("I have nothing") is covered by the
"only X" mode, which excludes every other item anyway. **Replaces D36** and the IS_A step of D37.

**How.** `build_graph.py` v3 writes no IS_A edges (the mechanism stays, as an empty list, for future kinds);
graph-v3, fingerprint **8004d1a34f5e631b** (graph-v2: fc8c8398585baf8c). The D37 rule is unchanged: step 1 simply
has nothing to expand. `check_graph.py` v3: IS_A rows 0; "no machine" 572 allowed (was 550), "no bench" 451 (was
443), quadriceps without barbell and machine 24 (was 19: five smith machine exercises); new cases "Preacher Curl,
no bench → allowed", "Smith Machine Bench Press, no machine → allowed". Q6 now returns only "machine".

**Question sets.** Unchanged (their gold reading does not depend on IS_A). Allowed sets only grow, so every
question still has ≥ 3 substitutes; the answer set changes for 31 test and 12 dev "missing" questions (those
naming bench or machine). **Amended the same day:** the files are regenerated on graph-v3, so re-running the pipeline gives back the
committed files (a rule kept since M1). Only `n_substitutes` changes (13 test, 5 dev questions); question text,
exercise, mode and missing items, i.e. the test set's content and gold readings, are identical. New SHA-256:
`questions_v1.jsonl` 941ac19f…, `questions_dev.jsonl` 8f3936fa… Systems 1–2 ignore the equipment, so their outputs do not change; the
scoring (D55) uses graph-v3.

**Future work.** "machine" covers 41 exercises of many kinds (leg press, leg extension, leg curl, chest press,
calf machine, adductor, hack squat, …). Splitting it into kinds, each `IS_A machine` so that "no machines" still
covers them all, would let users say "the leg press is taken". Not done now: none of the 140 questions names a
specific machine, so measuring it would need a new test set.

### D53 · System 3: graph filter + ranking (2026-12-20) ✅
**In simple words.** Two stages. **Filter** (exact): keep the exercises that share a primary muscle with the
exercise to replace and are allowed by the D37 rule on graph-v3, so a constraint can never be broken. **Rank**
(a judgement): score each candidate with the graph's facts and keep the top 3.

**Score.** Same movement pattern (D47) +3 · same mechanic +1 · same force +1 · secondary muscles +1 × Jaccard
overlap · same level +0.5 · ties broken by the D51 cosine, then by id. The pattern weighs as much as the rest
together, because it is what makes a substitute "the same exercise with other tools". The weights were fixed
before any result was seen; they are checked once on dev (D55), never on test (D49).

**Reason.** The facts that matched and the score, e.g. "allowed (needs none of: cable); same pattern
arm_isolation; isolation; pull; level intermediate; score 5.50; cosine 0.85"; for "only X": "allowed (needs only:
bands, dumbbell); …". GraphRAG (M5) will build its prompt on these facts. A question with only a muscle is
ranked by cosine to the candidates' average vector.

**How.** `src/systems/s3_graph.py` (Python, on the CSV files of graph-v3); the same query in Cypher is D54.
Same output on every run (checked).

**First look (dev, gold; official scoring in D55).**

| System | violating questions (1 / 2 / 3 / only) | same primary muscle | same pattern |
| --- | --- | --- | --- |
| 1 random | 3/8 · 5/8 · 5/8 · 6/6 | 90/90 | 45/90 |
| 2 dense | 8/8 · 8/8 · 8/8 · 6/6 | 57/90 | 55/90 |
| 3 graph | **0/8 · 0/8 · 0/8 · 0/6** | 90/90 | **76/90** |

**To look at in D55 (not changed now).** Many candidates tie at the top (5.5 or 6.5), so the cosine often decides.
The level bonus (+0.5) can beat a much closer exercise: for "lying close-grip barbell triceps extension, no bench",
"Body-Up" (same level, cosine 0.69) ranks above "Standing Overhead Barbell Triceps Extension" (other level, cosine
0.91).

### D54 · System 3 in Cypher, checked equal to Python (2026-12-20) ✅
**In simple words.** The project claims the answers come from a knowledge graph, so the D53 query also runs
inside Neo4j and must give exactly the same answers as the Python version, as the D37 rule does in check_graph
part 4. GraphRAG (M5) will retrieve its facts the same way, so every number measured on system 3 also holds for
the graph database.

**How.** `src/systems/s3_cypher.py`: one Cypher query computes stage 1 (same primary muscle + D37) and stage 2
(the D53 score, Jaccard of secondary muscles with list comprehensions); Python only breaks ties with the D51
cosine (vectors are not in Neo4j; a vector index is an option for M5). The missing items are collected before
anything else is matched, so an empty constraint still returns one row. `src/systems/check_systems.py` compares,
for each dev question: the candidate set (exact), every score (within 1e-9), the final 3 in order. The comparison
code was tested offline (a fake database returning Python's answers → 30/30; an injected score error → reported,
exit 1). `queries.cypher` Q8 shows the query for "bench press, no bench" in Neo4j Browser.

**Rule.** 30/30 equal is required; any difference is a bug to fix before the scoring (D55).

**Result (2026-12-20, Neo4j Desktop, graph-v3).** 30/30 dev questions equal: same candidates, same scores, same
final 3. Every result of system 3 therefore holds for the query run inside the graph database.

### D55 · Scoring systems 1–3 on the dev set (2026-12-20) ✅
**In simple words.** `src/evaluation/score_systems.py` checks every suggestion by rule in graph-v3 (D46: exists,
violates, same muscle; valid = all three and not the exercise itself) and writes `results/dev/scores.md`.

**Choices.**
1. D46 metrics per group with 95% Wilson intervals, for gold and end-to-end input.
2. **Same pattern is descriptive only**: system 3 ranks by it, so as a quality metric it would be circular.
   Quality ("good substitute?") is judged by people in M6 (D41).
3. **D53 weights kept.** On dev there is no non-circular metric that could show a change is better; changing
   them by eye would be tuning without evidence. The level case (Body-Up) goes to error analysis and future work.
4. **McNemar on dev is a dry run** (30 questions); the real comparison is on the test set in M6.

**Results (dev, gold).**

| system | violation rate, all | 1 / 2 / 3 / only | valid@3 | same pattern (descr.) |
| --- | --- | --- | --- | --- |
| 1 random | 19/30 = 0.63 [0.46–0.78] | 3/8 · 5/8 · 5/8 · 6/6 | 53/90 = 0.59 | 45/90 |
| 2 dense | 30/30 = 1.00 [0.89–1.00] | 8/8 · 8/8 · 8/8 · 6/6 | 6/90 = 0.07 | 55/90 |
| 3 graph | **0/30 = 0.00 [0.00–0.11]** | 0 · 0 · 0 · 0 | **90/90 = 1.00** | 76/90 |

McNemar (dry run): s3 vs s1 0 vs 19 discordant, p = 3.8e-06; s3 vs s2 0 vs 30, p = 1.9e-09.
**End-to-end:** identical numbers. Only d017 differs ("squat with chains" read as Barbell Squat, D49): every system
answers for the wrong squat, but the substitutes are still quadriceps exercises allowed by the same constraints, so
no score changes. On generated questions the reader costs nothing; the friends' questions will test it for real.

**Reading.** The constraint problem is real (random breaks it in 63% of questions, more as constraints grow);
similarity alone is worse (100%: nearest neighbours share the equipment); the graph filter removes it completely,
by construction. What remains open is quality, for the human judgement and for the LLM systems in M5.

### D56 · The LLM for systems 4 and 5 (2026-12-22) ✅
**In simple words.** One open-weight model for both LLM systems, so the only difference between them is the
graph (ablation, as in D48): **Qwen/Qwen3-8B** (Apache-2.0, 8.2B parameters), pinned to Hugging Face revision
`b968826d9c46dd6066d109eabc6255188de91218`, thinking mode off (`enable_thinking=False`), float16 on Kaggle's two
T4 GPUs. Rejected: a free API (5–15 requests per minute; models are retired over time, so results may not be
reproducible by the oral; free-tier data is used by the provider) and a paid API (cost, same versioning problem).
**Honest risk:** an 8B model knows less and may hallucinate more; the claim is "same model, with and without the
graph", and a bigger model is future work.

**Backup only (the Kaggle account was recovered the same day, so Kaggle in float16 is used).** When no Kaggle account could be phone-verified, the generation
runs on Google Colab (free tier, one T4 with 15 GB). The model needs about 16.4 GB in float16, so it is loaded in
**4-bit NF4** (bitsandbytes, compute in float16, about 6 GB): the same pinned weights, quantised. Every answer line
records the precision. Honest note: 4-bit can change a few answers compared with float16; the comparison stays fair
because systems 4 and 5 use exactly the same quantised model. `colab/generate.py` is kept as a backup
(prompts and answers in Google Drive, `MyDrive/gymkg_llm/`); it is used only if Kaggle becomes unavailable, and
then the change is recorded here. The cause on Kaggle: an older account under a Gmail alias of the same address
already held the phone number; signing in to that account solved it.

**What runs where.** Prompts are built in the repo (`src/systems/build_prompts.py` → `data/llm/prompts_<set>.jsonl`),
Kaggle only generates (`kaggle/generate.py` → `answers_<set>.jsonl`), and the answers are read, linked and scored
in the repo (`src/systems/read_answers.py`, `score_systems.py`). The graph and `.env` never leave the PC, and every
prompt is saved. Size: about 300 answers per LLM system, about 600 in total.

### D57 · System 4: LLM alone (2026-12-22) ✅
- **Inputs.** Gold: the reading written as text ("Exercise to replace: … Missing equipment: …"). End-to-end: the raw
  question, read by the LLM itself (no M3 reader in between).
- **Prompt.** Zero-shot (no example answers, which would hint at substitutes); system role "You are an expert
  strength coach."; task: exactly 3 substitutes, same main muscle, nothing needing the missing equipment; answer
  only as JSON `[{"name", "reason"}]`.
- **Decoding.** Greedy (`do_sample=False`), at most 300 new tokens: the same prompt always gives the same answer.
- **Reading.** The JSON list is parsed (code fences ignored); a fallback reads numbered or bulleted lines; parse
  failures are counted. Each name goes through the M3 linker (exact → fuzzy → embedding); below the thresholds it is
  "not in dataset" (D46). Every name and its link is written to `data/llm/links_<set>.csv` for the hand check of a
  sample (D46).

### D58 · System 5: GraphRAG (2026-12-22) ✅
- **Retrieve.** System 3's ranked candidates (`s3_graph.ranked`, v2: same answers as v1, checked): same primary
  muscle, allowed by D37, in the D53 order.
- **Augment.** The **top 10** go into the prompt with their graph facts — name, primary (and secondary) muscles,
  movement pattern, mechanic, force, equipment needed — in system 3's order but **without the score**; the same
  facts for the exercise to replace. Rejected: the top 3 (no real choice) and all candidates (often 30–100: a long
  prompt whose middle gets ignored, "lost in the middle", S-RAG 50–53).
- **Generate.** The LLM picks 3 **by code** (C1–C10), each with a reason based only on the facts listed. Still
  zero-shot: the candidates are retrieved context, not example answers. A code not on the list is invalid and
  counted; an unreadable answer is **not** filled in from system 3 (missing slots invalid, D48). Same model and
  decoding as system 4. End-to-end: the M3 reader's reading, then the same pipeline.

**Pipeline check (offline, before any real answer).** With made-up answers, `read_answers.py` and `score_systems.py`
ran end to end (JSON, fallback lines, failed answers, codes off the list, unlinked names); the made-up files were
deleted before the commit.

### D59 · Making system 4's score trustworthy (2026-12-23) ✅
**The problem (first dev run).** System 4 answers with names, linked to dataset ids by the M3 linker. That linker
was built for questions, where extra words should be ignored ("smith machine squats" is the squat the user means);
in LLM answers the extra words are the **equipment**, which is what is being tested. Reading all 180 links showed:
- **false violations** — the LLM named allowed equipment and the link swapped it: "Kettlebell Single Arm Row" →
  One-Arm *Dumbbell* Row and "Kettlebell Upright Row" → *Dumbbell* Upright Row ("only a kettlebell", d027);
  "Band Tricep Pushdown" → the *cable* pushdown and "Band Tricep Kickback" → *Dumbbell* Kickback ("only a band",
  d026); "Banded Face Pull" and "Bodyweight Rear Delt Fly" → *cable* exercises (d030); "Leg Raises" → Standing
  *Calf* Raises (d029);
- **wrong links either way** — "Side Plank with Arm Raise" → Plank, "Jump Squats" → Barbell Squat, "Leg Raises on
  Pull-Up Bar" → Pullups; variants linked to the exercise being replaced ("Wall External Rotation"), so a good
  suggestion was dropped as "the exercise itself";
- **real violations stay real** — e.g. "Dumbbell Row" with no dumbbell (d014), Pull-Up / Barbell Row / Kettlebell
  Deadlift with none of the three (d019), Bench Press with no bench (d015), dumbbell bench exercises with no bench
  (d011, d025), "bb" misread as available (d021).
A wrong-muscle suggestion (e.g. a row for a lateral raise) is already caught by the same-muscle check; it must not
also be counted as an equipment violation.

**Decision (option B).**
1. **Equipment-aware linker** (`src/systems/llm_link.py`): the equipment a name mentions (M1/M3 gazetteer, plus
   band/banded and bodyweight) must be used by the linked exercise (USES, a group option, MAY_USE; bodyweight = no
   equipment). If the M3 link does not, the search is repeated only among compatible exercises: fuzzy ≥ 88, then
   embedding ≥ **0.80** (stricter than D43, because in a small pool the nearest exercise is often a different
   movement with the same tool). Otherwise **"not in dataset (equipment)"**: invalid, but not a violation.
2. **Every counted violation is checked by hand**: "is this the exercise the LLM meant?" (equipment only).
3. **30 random other links** (seed 59) are checked too, to report the linker's accuracy and catch hidden violations.
4. Hand verdicts (`eval/llm_link_check_<set>.json`, from the page built by `src/evaluation/make_link_check.py`) replace
   the automatic links for those (name, id) pairs in `read_answers.py` v2.
Rejected: checking all links by hand (about 180 on dev, 660 on test); keeping the numbers with a note (the examiner
could pick one false violation and the result would look unreliable).

**Effect so far (dev, gold, before the hand check).** System 4 violation rate 0.43 → **0.37** [0.22–0.54]; by group
0.12 · 0.50 · 0.50 · **0.33** ("only X" was 0.67: the false violations were concentrated there); valid@3 0.34 → 0.29,
not in dataset 0.10 → 0.19 (equipment variants our dataset does not have). System 5 unchanged (it answers with
candidate codes, never through the linker). Page: 27 violation pairs + 30 sampled pairs.

**Final result (dev, after the hand check of all 57 links, 2026-12-23).**
- **Linker accuracy.** Violation links: **24/27 right** (89%); the 3 wrong ones: "Leg Raises" → Flat Bench Lying
  Leg Raise (still a violation: it needs a bench), "Doorway External Rotation" and "Kettlebell Deadlift" → not in
  dataset. Sampled other links: **17/30 right** (57%); 9 meant another exercise (e.g. "Jump Squats" → Freehand Jump
  Squat, "Tricep dips using a chair" → Bench Dips, "Side Plank Hold" → Side Bridge), 4 not in dataset (e.g.
  "Kettlebell Upright Row", "Single-leg squat"). So the violations are real, while the automatic links outside
  them are weak: this is why every counted violation is checked by hand, and on test the same check is repeated.
- **System 4 violation rate.** Gold **11/30 = 0.37** [0.22–0.54] (by group 1/8 · 4/8 · 4/8 · 2/6); end-to-end
  **9/30 = 0.30** [0.17–0.48] (0/8 · 2/8 · 4/8 · 3/6), up from 0.20 because the corrected links revealed hidden
  violations (e.g. "Tricep dips using a chair" = Bench Dips, which needs the missing bench). valid@3 0.29 (gold) and
  0.28 (end-to-end); not in dataset 0.20 and 0.17.
- **System 5 vs system 4** (exact McNemar on "question has a violation", dry run): gold 0 vs 11, p = 0.001;
  end-to-end 0 vs 9, p = 0.004. Added to `score_systems.py` v2. The real test is in M6, on the test set.
- Hand verdicts: `eval/llm_link_check_dev.json` (50 cards) and `eval/llm_link_check_dev_open.json` (the last 7,
  from `make_link_check.py --open` v4); `read_answers.py` v3 reads both.

### D60 · The faithfulness check of GraphRAG reasons (2026-12-23) ✅
**What D41/D46 left open.** "About 30 GraphRAG answers checked for faithfulness (every claim about equipment and
muscles supported by the facts given)" — but not what is judged, on which input, or how it is reported.
**Decision.**
1. **Unit = one reason.** 30 answers × 3 reasons = **90 cards**, from the **gold** input (the facts the LLM saw are
   the same on both inputs; gold keeps the question reading out of the judgement).
2. **Faithful** = every factual claim about **equipment, muscles or movement** is supported by the facts in the
   prompt: the exercise-to-replace line, the missing/available equipment line and the chosen candidate's facts
   line. Opinions ("a close substitute", "effective") are not judged.
3. **Not faithful**, with the main reason: **invents** (a fact the prompt does not give), **contradicts** (the opposite
   of a given fact), **equipment** (wrong about the missing or available equipment, e.g. d016 "uses a rope, which
   is the missing equipment").
4. **Reported** as reasons faithful and answers with all 3 reasons faithful, overall and by group, with 95% Wilson
   intervals, plus the counts per reason and the list of unfaithful reasons (`score_faith.py` →
   `results/<set>/faithfulness.md`).
5. **Dev = trial run** of the page and the categories (and a first number); the **official** check is on the test set
   in M6, run once, like every other test result.
Tools: `src/evaluation/make_faith_check.py` → `eval/faith_check_<set>.html`; answers in `eval/faith_check_<set>.json`.
Rejected: judging whole answers only (hides which sentence is wrong); judging both inputs (twice the work, same
facts in the prompt); letting the LLM judge itself (an examiner would not trust it).
**Result on dev (2026-12-26).**
- **First round discarded.** The cards were not judged one by one (after the first ones looked right, the rest were
  marked faithful without checking). Kept, unused, as `eval/archive/faith_check_dev_round1.json`.
- **Second round** on page v4 (`make_faith_check.py` v4: the facts as a two-column table, a "what to check" line,
  answers saved online so a phone and a computer share them): all 90 judged. Rule made explicit while judging: **a
  comparison that implies a fact absent from the prompt counts as invents** (d001|2: "engages the forearms, similar to
  the overhead cable curl", whose facts list no forearms).
- **Consistency review** of six cards flagged against the rule, decided by the judge: three changed to not faithful
  (d020|1 "with the same equipment", like d020|2, while the original also needs a bench; d017|2 "uses a barbell",
  needs only a bench; d016|2 "a pushing motion and uses a rope": force pull, and the rope is the missing item), three
  kept faithful (d008|1 "targets the obliques", d014|1 and d028|1 "rotational movement": general descriptions the
  names suggest). Before the review: 75/90 = 0.83.
- **Final:** reasons faithful **72/90 = 0.80** [0.71–0.87]; answers with all 3 faithful **20/30 = 0.67** [0.49–0.81];
  by group 1 / 2 / 3 / only: 0.83 · 0.83 · 0.75 · 0.78; main reason invents 10 · contradicts 7 · equipment 1
  (`results/dev/faithfulness.md`).
- **Finding.** 16 of the 18 unfaithful reasons go wrong in the **comparison with the exercise to replace** ("uses the
  same equipment as the original", "a lunge movement similar to the single-leg leg extension", "isolates", for a
  compound substitute described as like an isolation original): what the model says about the chosen exercise alone is
  almost always in the facts. Only one reason is wrong about the missing equipment (d016|2). So the graph keeps the
  choices valid, but a reason still needs checking before it is shown as evidence.
- **Limits.** One judge (the author), not blind to the system; dev only. The official check is on the test set in M6,
  with the same page and the rule above written in the instructions from the start.

### D61 · Deltoid heads for shoulder exercises (2026-12-23) ✅
**The problem (found in the review).** free-exercise-db has one muscle "shoulders" (106 exercises in the graph,
the second biggest group), and lateral, front and rear raises share the pattern "raise" (D47). So the ranking can
suggest a rear-delt or front-delt exercise for a lateral raise. On dev: d020 Front Incline Dumbbell Raise → Side
Lateral Raise (s3 and s5); d030 Seated Bent-Over Rear Delt Raise → Lying One-Arm Lateral Raise (s3); d027 Side Lateral
Raise with only kettlebells → presses and halos, but there the dataset has **no** kettlebell side-delt exercise
(a dataset gap for error analysis, not fixed by this decision).
**Decision (option B; the user's idea: use the name, the instructions and the movement).**
1. **Five labels**, only for exercises whose primary muscle is shoulders: **front** (presses, front raises, jerks),
   **side** (lateral raises, upright rows, scaption), **rear** (reverse flyes, rear-delt raises, face pulls,
   pull-aparts), **rotator** (rotations, Cuban press), **other** (whole-body or unclear: snatches, get-ups, ropes).
2. **Rules** (`src/graph/delt_heads.py`, frozen before the hand check), first match wins: the **name** (most specific
   first: "bent over … lateral" is rear), then the **instructions** ("to the sides", "in front of you", "bent over",
   "rotate"), then the **pattern** (press_overhead → front). First result: front 52 · rear 17 · side 16 · other 15 ·
   rotator 6; decided by the name 100, instructions 5, none 1. Frozen output: `eval/delt_heads_rules.csv`.
3. **All 106 labelled blind by hand** (`src/evaluation/make_head_check.py` → `eval/head_check.html`; the rules' label is
   not shown). The **hand labels go into the graph**; the rules' agreement with them is reported as a result.
4. **Ranking only, never a filter**: same head **+2** (below same pattern +3), so same head and pattern 5 > pattern
   only 3 > head only 2. A rear-delt exercise still trains the shoulders and stays a valid substitute. GraphRAG's
   facts line shows the head (e.g. `shoulders [side delt]`).
5. **Redone**: graph-v4, system 3 and the Cypher = Python check (D54), system 5 prompts and one Kaggle run, scores,
   faithfulness page (D60), explorer. System 4 is unchanged (it never sees the graph).
**Hand labelling, done 2026-12-23.**
- **Blind pass:** 75 of 106 labelled (31 skipped: whole-body moves the user did not know). **The rules agree on 69/75
  (92%)**; the 6 differences, all won by the hand label: Standing Low-Pulley Deltoid Raise (side, rules front),
  Single-Arm and Landmine Linear Jammer (front, rules other), Single Dumbbell Raise (front, rules none), Alternating
  Deltoid Raise (front and side alternate; rules side), **Cable Seated Lateral Raise (rear, rules side)**: its
  instructions bend the torso over the thighs, so it is a rear-delt raise despite the name (the user kept it after a
  second look).
- **Second pass, with help** (`make_head_check.py --open`, a plain "how it moves" line from the instructions,
  `eval/head_help.json`; NOT blind): 5 more labelled by the user; the other 26 labelled by the assistant from the
  instructions and **accepted by the user** (7 front, 3 side, 1 rear, 1 rotator, 14 other).
- **Final labels** (`data/lexicon/delt_heads.csv`, with the source of each): front 53 · rear 18 · side 15 ·
  other 14 · rotator 6. The accuracy reported is the blind one (69/75); the rules agree with 96/106 final labels.
**Implementation (graph-v4, fingerprint 322072add9423fa1).** `build_graph.py` v4 (property `delt_head`),
`check_graph.py` v4 (new check 1c: the 106 shoulder exercises and only they have a head; the head counts),
`load_neo4j.py` v3, `s3_graph.py` v3 and `s3_cypher.py` v2 (+2 for the same head), `build_prompts.py` v2
(facts line `shoulders [side delt]`; also writes `prompts_<set>_s5.jsonl`), `merge_answers.py` v1 (puts the
re-run system-5 answers into `answers_<set>.jsonl`, keeping the old file as `answers_<set>_graph-v3.jsonl`),
`demo/explorer.html` v2. **"other" gets no bonus**: it means "no clear head", so two "other" exercises are not more
alike (without this rule, Battling Ropes was replaced by a sled walk and a kettlebell halo).
**Effect on system 3 (dev, both inputs): 2 questions change, as intended.** d020 Front Incline Dumbbell Raise: Side
Lateral Raise → Front Cable Raise (3 front raises). d030 Seated Bent-Over Rear Delt Raise: the two rear-delt exercises
move to the top; the third stays Lying One-Arm Lateral Raise because with only dumbbells and bands **only two**
rear-delt exercises exist in the dataset (checked; a dataset gap, like d027). Violations unchanged (0). A weight of 4
instead of 2 was tried on the 8 shoulder questions and gives the same top 3, so the weight fixed before the results
stays. System 5: the 16 prompts of the 8 shoulder questions change; system 5 is re-run on Kaggle (60 prompts).
**Effect on system 5 (Kaggle re-run, 2026-12-23).** 18 of 60 answers changed text: the 16 changed prompts and d029
(gold and end2end), whose prompt is identical. d029 is GPU noise: Kaggle batches 8 prompts with left padding in
float16, and this run held only system-5 prompts, so d029 had different neighbours and tiny rounding differences
flipped one greedy choice. Each answer is generated once and kept (also on test), so this does not affect validity;
it is noted as a limit of "greedy = deterministic". Violations stay 0, valid@3 1.00. **Same deltoid head** (new
descriptive measure in `score_systems.py` v3, the 7 shoulder questions with a clear head, 21 suggestions):
s3 16 → **17/21**, s5 15 → **17/21**; s1 8, s2 9, s4 5 (gold) / 2 (end2end). d020 now gets three front raises from
s5 too; d030 the two rear-delt exercises plus a side raise (the gap above). The faithfulness page (D60) is rebuilt
on these answers (`make_faith_check.py` v3, with a new saved-answers key so no graph-v3 answer is reused).

**Future work.** The same finer level for the other muscles: chest upper / middle / lower; biceps and triceps heads
(with the arm-position note of D44); abdominals vs obliques; and in general sub-muscles for every group.
**Future work (your note, 2026-12-25): unilateral vs bilateral.** Tell apart exercises done with one arm or one leg
at a time (One-Arm Dumbbell Row, Bulgarian split squat, lunges, step-ups, alternating curls) from those done with both
sides together (Barbell Row, Back Squat). Today a one-arm row and a barbell row look the same to the ranking (same muscle,
same pattern). A property `unilateral` (true / false), found like the deltoid head from the name ("one-arm",
"single-leg", "alternating", "split") and then the instructions, checked blind by hand, would let system 3 prefer
the same kind first; a rough search of the names finds about 90 candidates (unverified). Ranking only, never a filter.
**Rejected.** Documenting it only as a limitation (the error is easy to see and the examiner could pick it);
filtering by head (a rear-delt exercise is still a correct muscle match); doing all muscles now (time).

---

## Milestone 6 · the final evaluation (D63–D66, decided 2026-12-26)

### D63 · The friends' questions (real language) — decided
**What arrived.** 19 questions from friends (one cut off), written in their own words. A first reading shows that
only about a third ask exactly the project's task (replace an exercise because an item is missing or busy); others
mix in "only X", a goal (upper chest, quads), a variant choice, equipment swaps ("dumbbell instead of kettlebell"),
technique (band thickness) or pain. That spread is itself a result about the scope of the task.
**Decision.** (1) The user labels each question: **in scope** / **partly** / **out of scope**, and for in-scope and
partly questions the expected reading (exercise, missing or allowed items), in `eval/friends_questions.jsonl`.
(2) The question reader is scored on them (`score_reader.py`), the first test of the fuzzy and embedding tiers on real
language. (3) The 5 systems run end-to-end on the in-scope questions as a small extra group, reported descriptively.
(4) The lexicon and the reader are **not changed** after reading these questions (D42 rule); the cut-off question is
kept only if the friend sends it whole.

### D64 · The one run on the test set — decided
**Decision.** `src/evaluation/test_preflight.py` first checks dataset-v1, graph-v4, the SHA-256 of
`questions_v1.jsonl` (941ac19f…, line endings normalised), 110 questions in groups 30/30/30/20, and that
`results/test/` holds no output; it writes `results/test/RUN.md` with the date and commit. Then: s1–s3 with gold and
end-to-end input; `build_prompts.py --set test` (440 prompts); Kaggle (`generate.py` v2 now names the prompts file:
`SET_NAME = "test"`); `read_answers.py --set test`; the hand checks of D65; `score_systems.py --set test`. Nothing in
the systems is changed after the results are seen (D49).

### D65 · Hand checks on the test set — decided
**Links (as D59).** Every system-4 link behind a counted violation plus 30 random other links (seed 59), judged on the
link page; hand verdicts override the automatic links before scoring.
**Faithfulness (as D60, the official check).** 30 random GraphRAG answers (gold input) × 3 reasons = 90 cards, on the
online page; the comparison rule found on dev ("a comparison that implies a fact absent from the prompt counts as
invents") is written in the instructions from the start.

### D66 · Human judgement of quality — decided
**Decision.** 20 test questions (5 per group, random) × 5 systems. Every distinct (question, suggested exercise) pair is
judged **once**, even when several systems give it, **blind** (no system names) and in **shuffled** order: "is this a
good substitute for the exercise, with the equipment the user has?" yes / no. Each system's quality = its share of good
suggestions, with Wilson intervals. One judge (the author): a stated limit.
**Rejected.** Judging whole answers (one verdict for 3 exercises hides which one is bad).

### M6 amendments (2026-12-28) · the lean versions actually run
The author asked to cut slow hand work. These changes were made **before** any of the affected results were seen.

**D63, as run.** The 19 friends' questions were pre-labelled by the assistant and every label was checked and corrected
by the author on the full original sentences (`eval/friends_questions.jsonl`, 12 scored; `eval/friends_out_of_scope.jsonl`,
7). Scope: 11 in · 1 partly · 7 out (only about 60% of real questions are this task, many with a goal or a preference the
system cannot express). Reader on the 12: right exercise 7/12 = 0.58 [0.32–0.81], right constraint 2/12 = 0.17
[0.05–0.45]: real users say "is busy / taken / broken", "can't do … today", "my gym doesn't have one", "multipower",
none in the lexicon. Systems 1–3 on the 12 (`src/evaluation/run_friends.py`, `results/friends/scores.md`): with the gold
reading s3 has 0/12 violations, end-to-end 8/12, because a constraint the reader misses is never filtered. Systems 4–5 were
not re-run on them (another Kaggle session): a stated limit. The lexicon was not changed (D42).

**D64, done.** Pre-flight passed (`results/test/RUN.md`); s1–s3 run locally; 440 prompts answered on Kaggle in one
session, all valid JSON, none at the token limit.

**D65, as run.** *Links:* only the 107 distinct (name → exercise) pairs behind a counted system-4 violation were judged
(online page; 16 identical names accepted automatically): 73 right, 20 not in the dataset, 14 another exercise. No random
sample of non-violating links: their accuracy is the dev estimate (D59). After the verdicts, s4 gold violations 57 → 55
of 110, end-to-end 41 → 34. *Faithfulness:* 20 GraphRAG answers, 5 per group (seed 65), × 3 reasons = 60 cards, with the
comparison rule stated on the page; a consistency review with the author fixed 10 cards. Result 47/60 = 0.78 [0.66–0.87]
(dev 0.80); all 3 faithful in 14/20 answers; every one of the 13 unfaithful reasons goes wrong when comparing with the
exercise to replace (4 invents, 8 contradicts, 1 equipment).

**D66, as run.** 12 questions (3 per group, seed 66) instead of 20: 138 unique cards, judged once, blind, shuffled, on the
offline judge page (the author's answers under the page name "fabbro"; the online page stayed empty, so no judge counts
twice); `src/evaluation/make_quality_check.py` v2 adds pictures of the exercise to replace, same cards and order (`src/evaluation/make_quality_check.py`, `score_quality.py`). A system-4 slot with no linked exercise counts
as not good. Friends with gym experience may judge the same 138 cards on an offline Italian page; if at least one does,
agreement (Cohen's kappa) is reported and the "one judge" limit becomes "two judges". **Result (one judge, 36 slots
per system, `results/test/quality.md`):** good substitutes s5 35/36 = 0.97 [0.86–1.00], s3 34/36 = 0.94 [0.82–0.98],
s1 0.56, s4 14/36 = 0.39 [0.25–0.55] (14/27 = 0.52 among existing exercises), s2 0.08. In the blind pass the only
graph-system suggestions judged not good were two cards of q094 (triceps pushdown, "only a bench and a dumbbell":
Tricep Dumbbell Kickback, given by s3 and s5, and Seated Triceps Press, s3). Asked whether this was deliberate, the
author re-judged both on a 2-card page and called them slips: final s3 36/36 = 1.00 [0.90–1.00], s5 36/36 = 1.00
[0.90–1.00]. The review was not blind (the author knew the cards came from the graph systems), so the blind first-pass
values are reported too; no other card was re-judged.
Judging rule agreed during the check: when the user says "no machines", a cable station counts as a machine too.

**Extra measure (automatic).** In 47 of the 82 violating system-4 suggestions (gold input) the LLM's own reason names the
missing item as used, 16 times saying it "is available": system 4 ignores the constraint rather than being mislinked.

**D63 extended: Google searches.** The author copied 80 Google autocomplete suggestions for 8 query starts ("bench press
alternative", "squat without", ...); 2 near-duplicates dropped, 78 kept. Pre-labelled by the assistant with four stated
rules, accepted by the author: a preferred item ("with dumbbells", "machine") is not a constraint (as F18); "without
weights / no equipment" = only nothing; "bar" = barbell; in "cable fly without machine" the machine is the cable station.
Scope 47 in · 18 partly (mostly "at home" with nothing named) · 13 out (`eval/google_queries.jsonl`,
`eval/google_out_of_scope.jsonl`). Reader on the 65: exercise 60/65 = 0.92, constraint 58/65 = 0.89, both 56/65 = 0.86;
7 of the 9 errors are about cables. Systems 1–3 (`run_friends.py --file eval/google_queries.jsonl --out results/google`):
s3 0/65 violations with the hand reading, 7/65 end-to-end. Search text ("X without Y") is read well, chat text ("the
bench is busy") is not. For 4 "no equipment" deadlift questions the dataset has no equipment-free exercise with the same
primary muscle: system 3 returns nothing rather than a violating suggestion.

**Future work (your note, 2026-12-28): new equipment items.** Some equipment users name is not an item of the
gazetteer, so a constraint on it cannot be expressed or checked. **Parallel bars / dip station:** a friend asked what to
use "instead of parallel bars for my L sit" (F08, out of scope for this reason); in the dataset the bars are recorded
in three different wrong ways: Dips - Triceps Version needs "nothing" (so it is suggested to people with no bars),
Dips - Chest Version is "other" (equipment unknown, so excluded as soon as anything is missing), and Parallel Bar Dip
needs a barbell (the "bar" of "parallel bars" read as a barbell) plus "other". **Cable attachments** (V-bar, straight bar, handles;
the rope already exists) and **machine kinds** (D52 future work) would make "the leg press is taken" or "no
machines" precise; the quality check showed the gap: a user who says "I don't have any machine" usually means no cable
station either, while the graph treats cable and machine as different items (D52). Adding items changes the extractor
gazetteer and therefore dataset-v1, the graph and every result: a next version of the dataset, not a change now.

