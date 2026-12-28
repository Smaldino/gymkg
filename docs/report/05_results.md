<!--
Report section 5 · Results and error analysis — draft v1 · 2026-12-28 (milestone 6)
Numbers from results/test/scores.md, faithfulness.md, s4_self_named.md, results/friends/scores.md and
score_reader.py on eval/friends_questions.jsonl (SYSTEM_DECISIONS.md, D63–D66 and the M6 amendments).
§5.3 filled 2026-12-28 (score_quality.py, one judge). Moved into the CEUR template in M7,
where the whole report is cut to 6 pages.
-->

# 5 Results

All numbers are on the 110 test questions, run once after every choice had been fixed on the development set (D49, D64).
Intervals are 95% Wilson intervals.

## 5.1 Do the suggestions respect the constraint?

| System | 1 missing | 2 missing | 3 missing | only X | all: violation rate | valid@3 | not in dataset |
| --- | --- | --- | --- | --- | --- | --- | --- |
| s1 random | 0.53 | 0.73 | 0.63 | 1.00 | 0.70 [0.61–0.78] | 0.60 | 0 |
| s2 dense | 0.97 | 1.00 | 1.00 | 1.00 | 0.99 [0.95–1.00] | 0.10 | 0 |
| s3 graph | 0 | 0 | 0 | 0 | **0.00** [0.00–0.03] | **1.00** | 0 |
| s4 LLM alone | 0.37 | 0.63 | 0.60 | 0.35 | 0.50 [0.41–0.59] | 0.25 | 0.21 |
| s5 GraphRAG | 0 | 0 | 0 | 0 | **0.00** [0.00–0.03] | **1.00** | 0 |

*Table: share of questions with at least one suggestion that breaks the constraint (gold reading), and share of the
330 suggestions that are valid or not in the dataset.*

The two systems that use the graph never suggest an exercise the user cannot do; the three that do not, fail on half
or more of the questions. The difference between GraphRAG and the LLM alone is the central result: on 55 questions only
the LLM alone breaks the constraint, on none only GraphRAG does (McNemar exact p = 5.6·10⁻¹⁷). The numbers repeat the
development set (s4 violations 0.37 on dev, s5 0), with a weaker LLM-alone result on the test set, which has more
questions with two or three missing items. With the raw sentence instead of the gold reading (end-to-end), systems 1–3
and 5 do not change, because the reader reads all 110 generated questions correctly; system 4 breaks the constraint on
34 questions (0.31 [0.23–0.40]) instead of 55, still against 0 for GraphRAG (p = 1.2·10⁻¹⁰). Same deltoid head on the 9
shoulder questions with a clear head: 27/27 for systems 3 and 5, 9/27 for system 4.

## 5.2 Why the systems fail

**Random and dense retrieval.** System 1 shares the muscle but ignores the equipment; it breaks every "only X" question.
System 2 is worse than random: the nearest neighbours of an exercise are its variants with the same equipment
(Overhead Cable Curl → three other cable curls), and an embedding cannot express "without".

**The LLM alone ignores the constraint rather than misunderstanding it.** In 47 of its 82 violating suggestions the
model's own reason names the missing item as used ("uses the available barbell" when the barbell is missing, 16 times
"available"). Its violations grow with the number of missing items (0.37 → 0.63 → 0.60), one suggestion in five is not
an exercise of the dataset ("Wall Sit", "Bodyweight Bench Press"), and its reasons often misstate muscles (a bench press
"targets the quadriceps"). Linking free names to the dataset is itself error-prone: of the 107 links behind a counted
violation, 34 were wrong (20 not in the dataset, 14 another exercise) and were corrected by hand before scoring (D65);
the corrections lowered system 4's violations from 57 to 55 questions, so the result does not come from the linker.
System 4 breaks the constraint less often with the raw question (0.31) than with the structured reading (0.50); we
report this without a tested explanation.

**GraphRAG explains its choices mostly faithfully.** On 20 sampled answers, 47 of 60 reasons state only facts given
in the prompt (0.78 [0.66–0.87]; development set 0.80), and all three reasons are faithful in 14 of 20 answers. Every
unfaithful reason goes wrong when it compares the choice with the exercise to replace ("a squat variation, similar to
the original" for a split squat labelled lunge; "uses the same equipment" when it does not): the model describes the
chosen exercise correctly and over-generalises the comparison.

## 5.3 Are the suggestions good substitutes?

| System | good substitutes (36 slots) | good among existing suggestions |
| --- | --- | --- |
| s1 random | 0.56 [0.40–0.70] | 0.56 |
| s2 dense | 0.08 [0.03–0.22] | 0.08 |
| s3 graph | **1.00** [0.90–1.00] | 1.00 |
| s4 LLM alone | 0.39 [0.25–0.55] | 0.52 [0.34–0.69] |
| s5 GraphRAG | **1.00** [0.90–1.00] | 1.00 |

*Table: share of suggestion slots judged a good substitute for the user, with the equipment they have; 12 test
questions (3 per group), 138 distinct (question, exercise) pairs judged once, blind and shuffled, by one judge (the
author). A system-4 slot with no dataset exercise counts as not good.*

Human judgement gives the same ranking as the automatic checks. Every suggestion of the two graph systems was judged
acceptable. In the blind pass the judge had rejected two of them (a triceps kickback and a seated triceps press for a
pushdown, with only a bench and a dumbbell); asked about them, he called both slips and changed them. Because this
review happened after he knew the two cards came from the graph systems, we also give the blind first-pass values:
0.94 for system 3 and 0.97 for GraphRAG. The LLM alone is acceptable in about half of the suggestions that exist, and in
0.39 of all slots, because a quarter of its slots are not dataset exercises. GraphRAG's re-ranking does not choose better
exercises than system 3 here; its value is the explanation, not the choice. Dense retrieval, which keeps the equipment
of the exercise to replace, is almost never usable. With one judge and 36 slots per system, the intervals are wide; the judge's two notes on dips point to the dataset's
equipment errors (parallel bars recorded as a barbell).

## 5.4 Real users

Of 19 questions written by friends, 11 ask exactly this task, 1 partly and 7 something else (technique, pain, loading,
a variant choice): the task covers about 60% of what people asked. On the 12 usable questions the reader finds the right
exercise in 7 (0.58 [0.32–0.81]) but the right constraint in only 2 (0.17 [0.05–0.45]): people write "the bench is
busy", "the leg curl is taken", "can't do calf raises on the leg press today", "multipower", none of which is in the
lexicon, which was not changed after reading them. The consequence is visible downstream: with the hand-labelled reading
system 3 breaks no constraint on these questions, end-to-end it breaks it on 8 of 12, because a constraint the reader
misses is never filtered. On real language the bottleneck is reading the question, not choosing the substitute.

Google searches tell the other half of the story. Of 78 autocomplete suggestions for eight query starts ("bench press
alternative", "squat without", ...), 47 are this task and 18 partly (mostly "at home" with nothing named). They are
written as "X without Y", the style the lexicon covers: the reader gets the exercise and the constraint right on 56 of 65
(0.86 [0.76–0.93]), and system 3 end-to-end breaks the constraint on 7 of 65, almost all because "cable fly without
machine" is read as a weight machine rather than the cable station. The reader handles search-style text and fails on
conversation; an LLM reader, or the unavailability phrases found here, are the obvious next step.
