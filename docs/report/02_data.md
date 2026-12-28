<!--
Report section 2 · Data — draft v2 · 2026-12-26: 2.2 the instruction corpus (D62, src/dataset/corpus_stats.py)
v1 · 2026-12-18 (end of milestone 1, dataset-v1)
Every number comes from the scripts on branch milestone-1 (see DATASET_DECISIONS.md, D2–D31).
To be trimmed and moved into the CEUR template in milestone 7.
-->

# 2 Data

## 2.1 Source and scope

We use free-exercise-db, a public-domain collection of 876 exercises. Each entry gives the exercise name, primary and secondary muscles, a force type (push, pull, static), a mechanic (compound, isolation), one equipment value and a list of instructions in English. We keep the 622 exercises of the *strength* (584) and *powerlifting* (38) categories: stretching, plyometrics, cardio, strongman and Olympic weightlifting exercises are not plausible substitutes for a strength exercise. The source file is never edited; every derived file is rebuilt by scripts, so every number below can be reproduced. The version used in this report is frozen as `dataset-v1`.

## 2.2 The instruction corpus

The instructions of the 622 exercises form a small, repetitive corpus: 5,645 sentences and 81,708 tokens (131 per exercise on average), but only 1,558 word types (type/token ratio 0.019; 391 hapax legomena). The ten most frequent words cover 32% of the tokens and the hundred most frequent 72%. The most frequent content words are procedural (*position*, *starting*, *bar*, *arms*, *movement*, *repeat*), and the strongest collocations by log-likelihood ratio are fixed phrases such as *starting position* (935 times), *shoulder width* (199), *palms facing* (120) and *flat bench* (102). Word frequencies follow Zipf's law over the frequent words (slope −0.82 on the top 100 ranks, −1.18 on the top 500), while the tail falls faster than the law predicts (−1.73 over all ranks), and the vocabulary grows slowly with the text (Heaps' law, V ≈ 17.3·N^0.40; Figure 1). Equipment shows the same long tail: the three most mentioned items (barbell, dumbbell, bench) make 53% of the 2,846 mentions, while *landmine*, *foam roll* and *medicine ball* occur five times or fewer. A small, closed and formulaic vocabulary is the setting in which a hand-written gazetteer and rules work well (Section 2.4), and the long tail is why rare items needed their own entries.

*Figure 1: Zipf (left, log-log rank vs frequency, line fitted on the top 500 ranks) and Heaps (right, vocabulary vs tokens) for the instruction corpus (`results/corpus/zipf_heaps.png`).*

## 2.3 Recovering the missing equipment

An equipment constraint ("I have no bench") can only be checked if each exercise lists all the equipment it needs, but the dataset gives a single value, and often not the decisive one: a bench press is listed as *barbell* only. The rest is stated in the instructions ("lie back on a flat bench"). We recover it in three steps.

1. **Extraction (rule-based NER).** A gazetteer of 25 items written as regular expressions, matched longest-first, finds 2,846 equipment mentions in 556 of the 622 exercises.
2. **Entity linking.** Ambiguous words are linked to an item using the exercise context: a bare *bar* is a barbell, unless the exercise is done on a Smith machine, a pull-up bar or with an e-z curl bar; *pulley* and a bare *machine* in a cable exercise are the cable station.
3. **Role classification.** Hand-written rules assign each mention one of four roles: REQUIRED (2,334), NOT_NEEDED (369, e.g. "rack the bar", "similar to a bench press"), ALTERNATIVE (71, "a bench or a box") and OPTIONAL (72). A per-exercise vote turns the roles into the lists the system uses: required items, one-of groups and optional items.

As a result, 298 exercises gain at least one required item missing from the dataset field (most often a bench, 162; a rack, 62), and 32 exercises have a one-of group.

## 2.4 Evaluation

Table 1 reports three checks against hand labels, with 95% Wilson intervals.

| Check | Labels | Result | Comparison |
| --- | --- | --- | --- |
| Extraction: are all items found? | 30 random exercises, 40 (exercise, item) pairs, labelled blind | recall 0.975 (0.871–0.996), precision 0.929 | dataset field alone: recall 0.625 (0.470–0.758) |
| Roles: rules on the test set | 60 mentions | accuracy 0.967 (0.886–0.991), macro-F1 0.900 | always REQUIRED: 0.667, macro-F1 0.200 |
| Roles: rules vs a trained classifier | train 80 dev, test 60 | rules 0.967 | Multinomial Naive Bayes: 0.700 (0.575–0.801) |

*Table 1: evaluation of the equipment pipeline.*

The intervals of the pipeline and of its alternatives do not overlap. Every equipment word in the extraction sample was found; the remaining errors are linking errors, such as a Smith machine not named as such. Naive Bayes labels all twelve NOT_NEEDED test mentions as REQUIRED: a bag of words cannot see the word order and structure that the rules read.

## 2.5 Limitations

The labels were written by one annotator, checked against a first pass by the language model assisting the project (Cohen's κ 0.62 on test, 0.50 on dev), not by two human annotators. Some rules were corrected after reading test sentences, so the role scores are optimistic; on the 43 test mentions not involved in those corrections the rules score 41/43. The samples are small: one label moves a score by about two points.
