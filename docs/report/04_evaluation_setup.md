<!--
Report section 4 · Evaluation setup — draft v2 · 2026-12-28 (M6: sample sizes as run, D52 wording, friends' questions)
v1 · 2026-12-19 (end of milestone 3)
Numbers from generate_questions.py / score_reader.py on branch milestone-3 (QUESTION_DECISIONS.md, D40–D46).
The friends' questions and all system results are added in M6; moved into the CEUR template in M7.
-->

# 4 Evaluation setup

## 4.1 Questions

The test set has 110 English questions, generated from templates (16 phrasings) and the lexicon, so that each controlled variable varies while the others stay balanced. Each question asks for a substitute for one of 60 standard exercises (48 used, at most three times each) under equipment constraints: 30 questions with one missing item, 30 with two, 30 with three, and 20 of the form "I only have X" (from dumbbells only to no equipment at all). The first missing item is always one the exercise needs, so the constraint matters; further items may be irrelevant, which tests whether a system is distracted. Every question is answerable: the graph leaves at least three allowed exercises with a shared primary muscle. Wording follows gym usage, including abbreviations and misspellings ("RDL", "dbs", "dumbells").

## 4.2 Reading the questions

A rule-based reader turns a question into the exercise to replace, the missing items and the constraint type, using a lexicon of 361 entries (abbreviations from the ExRx.net glossary, the rest written before any test question). The exercise is linked by exact match, then fuzzy string matching, then sentence-embedding similarity, with a threshold below which the reader answers "not found". Its accuracy is reported on three sets: 17 development questions (15 read correctly), the 110 generated questions (all read correctly, as expected for template text), and 12 real questions written by friends, labelled by hand, which are the fair test (§5.4).

## 4.3 Systems and metrics

All five systems (§3) answer every question with three substitutes. Each suggestion is checked automatically against the graph:

- **exists**: it can be linked to an exercise of the dataset;
- **violates**: it needs a missing item, or every option of one of its equipment groups is missing (for "only X": it needs anything else);
- **same muscle**: it shares a primary muscle with the exercise to replace.

A suggestion is **valid** if it exists, does not violate and shares a muscle. We report, per question group, the **violation rate** (questions with at least one violating suggestion), **valid@3** and the share of suggestions **not in the dataset**, each with a 95% Wilson interval. Because all systems answer the same questions, systems are compared with McNemar's paired test on the violation outcome.

Two aspects need human judgement and are measured on samples: substitute quality ("is this a good substitute?", 12 questions × 5 systems, every distinct suggestion judged once, blind) and the faithfulness of the GraphRAG explanations to the facts they were given (20 answers × 3 reasons). The automatic checks treat every system with the same rule, which avoids building references from the output of one of the systems compared.

**Limits.** Template questions are easier to read than real ones; substitute quality is judged on a sample; a free-text suggestion linked to the wrong exercise could be misjudged, so every link behind a counted violation is checked by hand.
