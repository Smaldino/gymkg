# Dataset decisions — gymkg

Version 8 · 2026-12-26 · D62 (corpus statistics for the Data section; numbered after the system decisions)
Version 7 · 2026-12-18 · D11 decided (option B); D31 dataset frozen as dataset-v1; next free number D32
Version 6 · 2026-12-18 · D30 (dev label file renamed; 95% intervals on every score); file list updated; next free number D31
Version 5 · 2026-12-18 · D29 (rules vs Naive Bayes); next free number D30
Version 4 · 2026-12-18 · D27 (bare "bar") and D28 (extraction check with its scores); next free number D29
Version 3 · 2026-12-17 · step 1.1 outcomes added (Olympic-style names after M4, grip variants in M3); D26 is the roadmap, not a dataset decision; next free number D27
Version 2 · 2026-12-07 · every decision now has "In simple words" and "Why", with the options considered
Version 1 · 2026-12-07 · first version: every dataset decision D2–D25 from the Notion decision log

The Notion decision log stays the source of truth; this file is a frozen summary for the
repository and for Claude Code. Next free number: D32 (D26 is the project roadmap, logged in Notion).

Step 1.1 review (2026-12-17): the 24 Olympic-style names still in the strength category
(e.g. Dumbbell Clean) are judged after M4, only if they show up as bad substitutes; grip and
stance variants of the same exercise (e.g. five Incline Push-Ups) are handled in M3, when
"a good substitute" is defined.

Status: ✅ decided · 🟡 proposed / waiting · ⏸ postponed

---

## 0. The whole story in one paragraph

The system must answer questions like "I have no bench, what can I do instead of the bench press?".
To check "no bench", every exercise must list **all** the equipment it needs. The dataset we chose
lists only **one** item per exercise, and often not the important one (a bench press says "barbell",
never "bench"). So most of the dataset work was teaching the computer to **read the exercise
instructions and find the missing equipment**, then checking by hand how often it is right, and
fixing the cases where it reads the text wrongly.

---

## 1. Summary

| # | Topic | In one line | Status |
| --- | --- | --- | --- |
| D2 | Data source | use free-exercise-db only | ✅ |
| D3 | Project setup | never touch the original data; everything else is rebuilt by scripts | ✅ |
| D4 | Graph schema | exercises, muscles, equipment as nodes; "uses" and "may use" as links | ✅ |
| D10 | Which exercises | only strength and powerlifting: 622 of 876 | ✅ |
| D5 | Missing equipment | read it from the instructions, with rules | ✅ |
| D6 | Optional equipment | an optional item never rules an exercise out | ✅ |
| D13 | "X or Y" | "a box or a bench" means you need one of the two | ✅ |
| D16 | Exercise name | the instructions beat the name; a name-only item is still added | ✅ |
| D17 | Preacher bench | its own item, a special kind of bench | ✅ |
| D18 | Smith machine | its own item, a special kind of machine | ✅ |
| D20 | Cable machine | "cable machine" means the cable station | ✅ |
| D21 | Platform | "a platform" means a box or a bench | ✅ |
| D24 | New items | suspension trainer and landmine added | ✅ |
| D22 | Known errors | five wrong results fixed with rules | ✅ |
| D19 | Hand labels | you checked the labels blind; rules clarified | ✅ |
| D25 | Guideline v3 | naming the equipment = needed; pointing back at it = nothing new | ✅ |
| D27 | Bare "bar" | a barbell, unless the context says Smith machine, pull-up bar or e-z curl bar | ✅ |
| D28 | Extraction check | 30 blind exercises: extractor recall 0.975, dataset field alone 0.625 | ✅ |
| D29 | Rules, not ML | Naive Bayes on the same labels: accuracy 0.70 vs 0.97 for the rules | ✅ |
| D30 | Evaluation files | dev labels renamed `dev_mentions.csv`; every score printed with its 95% interval | ✅ |
| D11 | Movement pattern | use the existing force + mechanic fields; finer patterns are future work | ✅ |
| D31 | Freeze | dataset-v1: fingerprint 896b040559184be0, checked by freeze_check.py; git tag dataset-v1 | ✅ |
| — | Empty fields, "other" | left as they are, listed as limits | ⏸ |

Not about the dataset (for context only): D1 task, D7 systems, D8 / D14 / D15 questions and lexicon, D9 evaluation, D12 calendar.

---

## 2. Source and setup

### D2 · Data source (2026-11-24) ✅
**In simple words.** We needed a list of gym exercises with their muscles and instructions. We took one free, public list and stuck with it.

**Decided.** Use only free-exercise-db: 876 exercises, public domain (Unlicense), 11 fields each.

**Why.**
- *The problem:* we needed exercises with muscles, equipment and instructions, free to use in a report.
- *Option considered:* wger, a second database that lists several equipment items per exercise (it even has the bench).
- *Why not wger:* its website could not be reached from Claude's workspace, so we could not use it reliably; and the missing equipment could be recovered from the instructions of free-exercise-db anyway (D5). Using one source also keeps the project simple and fully reproducible.
- *What we checked:* `equipment` holds one value only and is missing for 77 exercises; `force` is missing for 30, `mechanic` for 87.

### D3 · Project setup (2026-11-24) ✅
**In simple words.** The original data file is like a photo negative: we never touch it. Every other file is made from it by a script, so anyone can rebuild everything.

**Decided.** A uv project (Python 3.11) with fixed folders; `data/raw/exercises.json` is never edited; everything in `data/processed/` is regenerated by scripts.

**Why.** The examiners can ask "how did you get this number?". If every result comes from the raw file through scripts, the answer is always "run these four commands". Editing data by hand would make results impossible to reproduce or explain.

### D4 · Graph schema (2026-11-24) ✅
**In simple words.** The dataset becomes a map: exercises are connected to the muscles they train and to the equipment they need. "No bench" then simply means "don't follow the link to bench".

**Decided.** Nodes Exercise, Muscle, Equipment; links PRIMARY / SECONDARY (muscles), USES (required equipment), MAY_USE (optional equipment); stored as CSV, loaded into Neo4j.

**Why.**
- *Option considered:* RDF with SPARQL (course topic 2D).
- *Why Neo4j:* it is the tool of the GraphRAG part of the course (2E), and its Cypher queries are short and easy to show at the oral.
- *Why CSV first:* the simple systems can read the CSV files directly, so they work even without Neo4j running.
- *Still to design:* how to store "one of" groups and the "is a kind of" links (D17, D18) in `build_graph.py`.

### D10 · Which exercises we keep (2026-11-25) ✅
**In simple words.** A stretch is not a replacement for a bench press. So we kept only the exercises people actually swap in the gym: strength and powerlifting.

**Decided.** Keep `strength` (584) and `powerlifting` (38): **622 exercises**. Drop stretching 123, plyometrics 61, olympic weightlifting 35, strongman 21, cardio 14.

**Why.**
- *The problem:* with all categories, system 3 suggested stretches, jumps and strongman lifts as substitutes, because they train the same main muscle: 15% of its suggestions (440 of 2,920).
- *Evidence:* after the filter, 0 of 3,089 suggestions were of that kind.
- *Option considered first:* keep stretching and plyometrics too (806 exercises). Replaced, because stretches and jumps are not substitutes for a lift.
- *Detail:* the equipment extraction still reads all 876 exercises, so the hand-labelled rows keep their numbers; the filter is applied later.

---

## 3. Recovering the missing equipment

### D5 · Read the equipment from the instructions (2026-11-24) ✅
**In simple words.** The instructions say things like "Lie on a flat bench" or "Remove the bar from the rack". A program reads every sentence, spots the equipment words, decides if each one is really needed, and adds the missing items to the exercise.

**Decided.** Three steps:
1. `extract.py` finds every equipment word with a list of items and their synonyms (a gazetteer), and decides from context what an ambiguous word means ("bar" can be a barbell, a pull-up bar, an EZ bar or a Smith machine);
2. `rules.py` gives each mention a role: REQUIRED, ALTERNATIVE, OPTIONAL or NOT_NEEDED;
3. `enrich.py` lets the mentions of each item "vote" and writes the final lists, keeping the sentence that justifies each item.

**Why.**
- *Why not just search for the word "bench":* the same word plays different roles. "Lie on a bench" needs it; "similar to a bench press" does not; "rack the bar" is a verb. Plain keyword search added a wrong item 37% of the time.
- *Options for step 2:* hand-written rules, logistic regression, a small neural network (MLP).
- *Why rules:* on 60 test mentions the three were tied (rules 0.833, MLP 0.817, logistic regression 0.800). The models learned from labels made by the rules, so they could only copy them. Rules are fully explainable: every added item comes with the sentence that justified it. The MLP stays in the report as the comparison.
- *Course links:* finding the words is NER, deciding which item they mean is entity linking (1E); deciding the role is text classification (1D).

### D6 · An optional item never rules an exercise out (2026-11-24) ✅
**In simple words.** "Lie on a mat or a bench" can be done without a bench. So if you say "no bench", that exercise must still be suggested.

**Decided.** When the user bans an item, only USES (required) links exclude an exercise; MAY_USE (optional) links never do.

**Why.** Excluding on optional items would throw away valid substitutes for no reason, and make the graph look worse than it is.

### D13 · "X or Y" means one of them is needed (2026-11-27) ✅
**In simple words.** "Put your feet on a box or a bench" means you need **one** of the two, not that both are optional. So these become a "one of" group.

**Decided.** A new role ALTERNATIVE and a new field `equipment_one_of`. If one item of the group is needed anyway (it is the dataset's item, or a sentence before already requires it), the group is covered and the rest becomes optional. Otherwise the group is kept, and later sentences ("sit on the bench") are read as referring to the chosen option.

**Why.**
- *The problem:* before, every "or" made both items optional, so "a box or bench" exercises looked like they needed nothing, which is wrong.
- *Why later sentences refer back:* after "place a box or a bench", the text says "sit on the bench" only because it had to pick one word; it does not make the bench necessary.
- *Exceptions:* if the other side is not equipment ("the floor or a mat") or the sentence is a suggestion, it stays OPTIONAL.

---

## 4. Which item a word really names (entity linking)

### D16 · The exercise name (2026-11-29; decided 2026-12-01 and 2026-12-02) ✅
**In simple words.** The name usually tells you the equipment ("Barbell Guillotine **Bench** Press"). But when the name and the instructions disagree, we trust the instructions, because they describe what you actually do.

**Decided.**
- *Conflict:* when the name and the data disagree, the dataset field and the instructions win ("Reverse Barbell Preacher Curls" keeps the EZ bar of the field; "Flat Bench Leg Pull-In" with "lie on a mat or a flat bench" keeps the choice mat **or** bench).
- *Name only:* an item that appears only in the name, and nowhere else, is added. Not after "no" or "without" ("Hyperextensions With **No** Hyperextension Bench"), not for "bench press" on a machine ("Machine Bench Press" has its own seat), not for a different bar type than the field, not for the bare word "bar" ("Long Bar Row"). "Smith" alone means the Smith machine.

**Why.**
- *Your proposal:* an item in the name is always required. *Evidence:* 358 of the 622 exercises have an equipment word in the name, so the rule matters a lot.
- *But* the data showed exceptions (negations, "bench press" as an exercise name, name vs field conflicts), so a blind rule would add wrong items.
- *Why the instructions win in a conflict:* they say what the person does, the name is a short label. *Why name-only items are still added:* when nothing else mentions the item, the name is the only evidence and is usually right (the Guillotine bench press does need a bench).

### D17 · Preacher bench (2026-11-29; decided 2026-12-01) ✅
**In simple words.** A preacher bench is a special bench with an arm pad. Someone with only a flat bench cannot do a preacher curl, so it must be its own item. But it is still "a kind of bench".

**Decided.** New item `preacher bench`. In the graph: preacher bench **is a** bench, so "no bench" also removes it, while "no preacher bench" leaves flat benches alone. Incline and decline benches stay plain "bench". When the preacher bench is required, a plain "bench" mention ("the bench pad") is not added as well.

**Why.**
- *The problem:* the word list turned "preacher bench" into "bench", so "the preacher bench or the incline bench" looked like the same item twice, and the choice was lost. You found this while labelling.
- *Why not split incline and decline too:* most gyms have one adjustable bench that does all three; more items would mean more errors and more labels for little gain.
- *Course link:* "is a kind of" is exactly `rdfs:subClassOf` in RDF-S (2D).
- *Evidence:* 10 kept exercises mention "preacher", 8 of them in the name.

### D18 · Smith machine (2026-11-29; decided 2026-12-01 and 2026-12-02) ✅
**In simple words.** A Smith machine is a barbell fixed on rails. In its exercises, "the bar" is part of the machine, not a free barbell. So "I have no barbell" should not remove Smith exercises, but "I have no Smith machine" should.

**Decided.**
- New item `smith machine` (before, it was wrongly counted as a "rack"). In an exercise done on a Smith machine, "bar", "barbell" and "rack" point to the Smith machine; not when the text only mentions it as a variant ("You can also use a smith machine").
- The Smith machine **is a** machine (so "no machines" removes it too).
- *Option A:* it **replaces** the generic dataset value "machine": `[smith machine]`, not `[machine, smith machine]`.

**Why.**
- *The problem:* "no rack" wrongly removed all Smith exercises, and nothing said they need a Smith machine. You found this while labelling.
- *Why option A:* keeping both items would make every Smith exercise look similar to every other machine exercise (leg press, leg curl) and would say the same thing twice in the explanations; "no machines" still removes it through "is a".
- *Evidence:* 27 kept exercises mention the Smith machine; 22 get it as an added item.

### D20 · Cable machine (2026-12-01; decided 2026-12-02) ✅
**In simple words.** "Low pulley machine" and "cable machine" are just other names for the cable station, which the dataset already calls "cable".

**Decided.** These phrases (and "cable crossover", "lat pulldown machine", D24) point to `cable`; a bare "machine" in a cable exercise is the cable station too.

**Why.** Before, they counted as a separate "machine", so you and Claude labelled the same sentences differently and both were right for different items. Pointing them to "cable" removes the confusion and adds nothing wrong (cable is already the exercise's item).

### D21 · Platform (2026-12-01) ✅
**In simple words.** When the instructions just say "stand on a platform", anything raised works: a box or a bench. When they say "a bench", they mean a bench.

**Decided.** A generic "platform" becomes the choice [bench, box]. A named bench stays a bench. The platform that is part of a machine (the leg press footplate) is part of that machine, not a separate item.

**Why.**
- *The problem:* "platform" was always turned into "box", which was too narrow.
- *Your observations:* a platform can be a box or a bench (mention 231); bench dips could also be done on boxes (3100).
- *Why we follow the text:* 231 is about the words (a generic word means "any of these"). 3100 is about the real world (the text says bench, boxes would also work). Deciding real-world substitutes is the job of the whole system, so it belongs in the graph, not in how we read one sentence. That is why 3100 stays REQUIRED.

### D24 · New items in the word list (2026-12-02) ✅
**In simple words.** We added equipment that people could realistically say they don't have, and that appears often enough to matter.

**Decided.** Added `suspension trainer` (suspension straps, TRX, rings) and `landmine`; "lat pulldown machine" → cable. Not added: calf block, dip station, hyperextension bench, trap bar, t-bar, ab roller; and words that are noise or not equipment (handle, pad, step, partner, floor).

**Why.**
- *The test for each word:* could a user say "I don't have a ___"? Does it appear in enough exercises?
- *Counts (622 exercises):* suspension 7, landmine 5 → added. Dip station 2, hyperextension bench 2, trap bar 1 → too rare. Handle/attachment 144 → every cable station has them, so it would add noise everywhere. "Step" 42 → almost always the verb ("step back").
- *Cost:* every new item changes the extraction, so the hand labels must be re-matched; so we added only what was worth it.

---

### D27 · A bare "bar" is a barbell (2026-12-17) ✅
**In simple words.** When the text just says "the bar", we read it as a normal barbell, unless the exercise shows it is something else: the Smith machine's bar, a pull-up bar, or an e-z curl bar.

**Decided.** This is how `extract.py` v3 already worked; the decision makes the default explicit.

**Why.**
- *It is where most of the evidence is:* 627 of the 774 barbell mentions in the 622 exercises are a bare "bar"; leaving it unlinked would lose them.
- *The field alone is not enough:* Smith exercises often say "machine" or "barbell" in the field, so the context (the name, "smith" in the text) has to decide.
- *Known exceptions:* Hanging Bar Good Morning (a pull-up bar); Chair Squat (a Smith machine without "Smith" in its name, found in D28).

## 5. Fixing the known errors

### D22 · The five known equipment errors (2026-12-01, 2026-12-02) ✅
**In simple words.** Five exercises came out wrong. Instead of correcting them by hand one by one, we found the reason behind each error and fixed the rule, so similar exercises are fixed too.

| # | Exercise | What went wrong | What we changed |
| --- | --- | --- | --- |
| 1 | Squat with Bands | lost the rack | "anchor" rule (below) |
| 2 | Band Skull Crusher | "bench or rack", but you lie on the bench | "anchor" rule |
| 3 | Flat Bench Leg Pull-In | mat and bench both required | the choice mat **or** bench (instructions win, D16) |
| 4 | Rack Pull with Bands | bands only optional | "you may need to choke the bands" is an instruction, not a suggestion |
| 5 | Lying Triceps Press | bench only optional | "(my preference)" applies only to the word it follows (the EZ bar) |

**The anchor rule, simply.** "Tie the band to the rack **or** the bench" answers *where do I tie the band?*. If a later sentence uses the bench for a **different job** ("lay on the bench"), the bench is needed anyway. If the later sentence is about the tying itself ("make sure the dumbbells are heavy enough for the bands"), it is not a new job.

**Why.**
- *Options for each error:* fix the rule (helps similar exercises), correct by hand (only that exercise), or leave it as a known limit.
- *Your choice:* errors 3, 4, 5 by rule, because your labels proved they were wrong; errors 1 and 2 turned out to share one cause, so one rule fixed both and 4 similar band exercises.
- *Honest note:* errors 4 and 5 were confirmed by test-set labels (2057, 1665), so the test set influenced the rules; the report must say so.

---

## 6. Checking the results by hand

### D19 · Hand labels, agreement and guideline v2 (2026-12-01) ✅
**In simple words.** To know how often the program is right, someone must decide the right answer by hand. Claude wrote the first answers, so you checked them without looking at Claude's answers. You agreed only moderately, mostly because the instructions for labelling were unclear. So we clarified them and you re-decided the disagreements.

**Decided.**
- 140 mentions: 60 test (for the final score), 80 dev (for tuning the rules).
- Agreement with Claude: test 0.78 (κ 0.62), dev 0.74 (κ 0.50). Kappa removes the agreement you would get by chance: 0.41–0.60 is "moderate".
- **Guideline v2:** judge the sentence, not the whole exercise; ALTERNATIVE only when the sentence says "X or Y"; the item already listed, or a part of it, is "nothing new to add" (NOT_NEEDED).
- You relabelled the 34 disagreements blind, settled 7 conflicts on a decision page, and changed 3100 to REQUIRED. One label column, `gold`; every earlier pass kept in `eval/archive/`.

**Why.**
- *Why check at all:* labels written by the same AI that wrote the rules would make the score meaningless; the examiners always ask "who wrote your gold labels?".
- *Why blind:* if you see Claude's answer, you tend to agree with it.
- *Why the disagreements happened:* the first labelling page asked about the whole exercise ("could you do it without?"), while the rules judge one sentence. That was Claude's mistake, now fixed.
- *Course link:* guideline → agreement → settling disagreements is the standard way to build an evaluation set (1D).

### D25 · Guideline v3, label files v4, rules v4 (2026-12-04) ✅
**In simple words.** When the equipment is **named**, it is needed ("the Smith machine"). When a word only **points back** at it or at one of its parts ("the bar" of the Smith machine, "face away from the machine"), it tells us nothing new.

**Decided.** Guideline v3 as above; 33 labels redone after the new items (D17–D24); the rules changed to follow the same principle. The exercise data did not change at all; only the role of single mentions.

**Why.**
- *Where it came from:* the new items changed the item of 33 labelled mentions. Reading each sentence on its own, you consistently marked the naming phrase as needed and the pointing words as "nothing new". We made it the official rule and fixed the 5 rows that broke it.
- *Why it does not change the data:* the Smith machine or the cable is already added by the naming phrase or the name; the pointing words only repeated it.

**Scores (rules v4):**

| Set | All rows | Fair figure: rows not used to write rules v4 |
| --- | --- | --- |
| test | 0.967 (58/60) | 0.953 (41/43) |
| dev | 0.938 (75/80) | 0.922 (59/64) |

**Honest notes for the report.** Claude wrote the first labels; the first 20 dev rows were not blind; rules v4 were written after seeing the 33 relabelled rows (17 of them test); several fixes (D16–D18, D22) came from reading test sentences; with so few rows, one mention moves the test score by 1.7 points.

---

### D28 · Extraction check: does the extractor find every item? (2026-12-17, scored 2026-12-18) ✅
**In simple words.** The hand labels only judged words the extractor had already found. This check asks the opposite question: of all the equipment the text talks about, how much does it find? You read 30 random exercises without seeing the extractor's answer and listed every item mentioned.

**Decided.** 30 exercises drawn at random (seed 28) from the 622, leaving out the 115 in the hand-label files; unit = one (exercise, item) pair; any role counts; the real item is ticked (a Smith machine's bar is "smith machine"). Baseline: the dataset's equipment field alone. Three of your labels were corrected to the guideline after scoring (Smith bar, low pulley → cable, Chair Squat → smith machine from the picture); the original file is in `eval/archive/`. The two extractor errors were **not** fixed, because fixing after seeing the test would be tuning on it.

**Scores:**

| | Precision | Recall | F1 |
| --- | --- | --- | --- |
| extractor (`extract.py` v3) | 0.929 (39/42) | 0.975 (39/40) | 0.951 |
| baseline: dataset field only | 0.893 (25/28) | 0.625 (25/40) | 0.735 |

Before the three corrections: extractor 0.952 / 0.930 / 0.941; baseline recall 0.558.

**What the errors are.** Every equipment word in the 30 texts was found; the errors are linking errors. Chair Squat: a Smith machine not named as such, read as barbell + rack (one miss, two wrong finds). Glute Ham Raise: "foot plate" read as weight plates (one wrong find).

**Honest notes for the report.** One annotator (you); 30 exercises is small, so one pair moves recall by 2.5 points; the three corrections were made after seeing the scores, but each follows the guideline or the picture, and both versions are reported.

### D29 · Hand-written rules, not a trained classifier, for the roles (2026-12-18) ✅
**In simple words.** Deciding whether a mention is required, optional, an alternative or not needed is a classification task. We could have trained a model on the hand labels; we wrote rules instead. To check that choice, we trained the course's standard model, Naive Bayes, on the same labels and compared.

**Decided.** Keep the rules. The comparison stays in the project as evidence (`compare_nb.py`).

**Setup (fixed before running).** Multinomial Naive Bayes, Laplace smoothing (alpha 1), bag of words of the sentence with the mention replaced by "target"; two views: whole sentence, and 6 words on each side. A: trained on dev (80), tested on test (60). B: leave-one-out on all 140.

**Scores:**

| | A: accuracy | A: macro-F1 | B: accuracy | B: macro-F1 |
| --- | --- | --- | --- | --- |
| all REQUIRED (baseline) | 0.667 | 0.200 | 0.671 | 0.201 |
| rules (`rules.py` v4) | 0.967 | 0.900 | 0.950 | 0.885 |
| Naive Bayes, sentence | 0.667 | 0.547 | 0.693 | 0.522 |
| Naive Bayes, window | 0.700 | 0.564 | 0.700 | 0.554 |

**Why.**
- *Too little data:* 140 labels, and the rare roles have 3 (OPTIONAL) and 16 (ALTERNATIVE) examples. Naive Bayes ends up close to "always REQUIRED".
- *Order matters, and a bag of words throws it away:* on test, Naive Bayes labels **all 12** NOT_NEEDED mentions as REQUIRED. "Rack the bar" or "similar to a bench press" need the word order and the structure, which the rules read.
- *Rules are explainable:* every role can be traced to one rule.

**Honest notes for the report.** The rules were revised while reading part of these labels, so the comparison favours them; the fair rules figure is the held-out one (D25). Naive Bayes was not tuned, on purpose: any tuning would have used the same 140 labels.

### D30 · Clearer evaluation: dev file renamed, 95% intervals (2026-12-18) ✅
**In simple words.** Two small changes so the numbers are read correctly. The dev labels were in a file called `gold_mentions.csv`, which sounds like the test set; it is now `eval/dev_mentions.csv`. And every score is now printed with a range, because on 40–60 examples a single number looks more precise than it is.

**Decided.** `git mv` keeps the file's history; `score_rules.py` v2, `score_extraction.py` v2, `compare_nb.py` v2 and `sample_extraction_check.py` v2 read the new name (same 30-exercise sample). Old files in `eval/archive/` keep their names: there, `gold_mentions_*` means dev. The interval is the 95% Wilson score interval, which stays inside 0–1 and works near 100%.

**The main scores with their intervals:**

| Score | Value | 95% interval |
| --- | --- | --- |
| rules, test accuracy | 0.967 (58/60) | 0.886–0.991 |
| rules, dev accuracy | 0.938 (75/80) | 0.862–0.973 |
| Naive Bayes (window), test accuracy | 0.700 (42/60) | 0.575–0.801 |
| all REQUIRED, test accuracy | 0.667 (40/60) | 0.541–0.773 |
| extractor recall | 0.975 (39/40) | 0.871–0.996 |
| extractor precision | 0.929 (39/42) | 0.810–0.975 |
| dataset field recall | 0.625 (25/40) | 0.470–0.758 |

**Why it matters.** The intervals of the rules and of Naive Bayes do not overlap, nor do those of the extractor and of the dataset field: both differences hold even with these small samples.

## 7. Open and postponed

### D11 · Movement pattern (proposed 2026-11; decided 2026-12-18) ✅
**In simple words.** A good substitute usually moves the same way: a press for a press, a row for a row. The dataset already has two fields that describe this roughly: `force` (push 296, pull 310, static 8, empty 8) and `mechanic` (compound 366, isolation 252, empty 4). Together they separate a press (compound push) from a fly (isolation push).

**Decided (option B).** Use `force` and `mechanic` as they are: properties in the graph (M2) and a ranking signal (M4). No new labels. Finer patterns (squat, hinge, horizontal vs vertical push…) are future work in the report.

**Why.**
- *Options considered:* A, new rules on the names for about 12 patterns (a first try gave 34 classes, left 42 exercises out and matched "chin" inside "machine"; it would need a new hand check, about a week of work done well); B, the existing fields; C, no movement signal at all.
- *B costs nothing* and gives a real signal now; A would take time the knowledge graph (M2) needs, with the project already 3 days behind the roadmap.
- *Known limit:* "pull" mixes a deadlift (hinge) with a row (pull); state it in the report.

### D31 · Dataset frozen as dataset-v1 (2026-12-18) ✅
**In simple words.** Everything from M2 on is built on `exercises_enriched.json`. It is not in git (the scripts rebuild it), so we fix its version and make any change visible.

**Decided.** `src/dataset/freeze_check.py` v1 prints a fingerprint of the file's content (SHA-256 of the data in one fixed JSON form, so Windows and Linux agree) and the key counts, and stops with an error if they differ from dataset-v1: fingerprint `896b040559184be0`, 622 exercises, 298 with an added item, 32 with a one-of group. Every later milestone runs it first. After the merge of milestone 1, `main` gets the git tag `dataset-v1`. Changing the dataset after this needs a new decision and a new version (dataset-v2).

**Why.** The results of M6 must come from the data described in the Data section (reproducibility; test-set integrity, 0A.8).

### Empty fields and "other" equipment ⏸ postponed
**In simple words.** A few exercises have missing information. Fixing them is small but slow work, so we left them and will name them as a limit.

- Empty fields among the 622: equipment 6, force 8, mechanic 4; 4 exercises have no instructions.
- 51 exercises list "other" as equipment, so "no bench" can never exclude them.

### Known limits of the current pipeline
- Barbell Step Ups: the bench is required, but the text compares with "the one used behind a flat bench" (comparison missed).
- Romanian Deadlift: gets "bench or box" from a tip ("you may need … a raised platform"), because the tip word is too far from "platform".
- Deficit Deadlift: "a platform or weight plates" gives bench, box or plates (standing on a bench is odd, but it follows D21).
- Hanging Bar Good Morning: requires a pull-up bar because the name contains "Hanging".

---

## 8. The dataset today (pipeline v4, run 2026-12-07)

| What | Value |
| --- | --- |
| Exercises in the source | 876 |
| Exercises kept (D10) | 622 |
| Equipment mentions found | 3,215 in 669 exercises |
| Roles | REQUIRED 2,664 · NOT_NEEDED 369 · ALTERNATIVE 105 · OPTIONAL 77 |
| Exercises with at least one added item | 298 |
| Exercises with a "one of" group | 32 |
| Items added from the name only | 7 |
| Most added items | bench 162, rack 62, plates 23, smith machine 22, rope 19, bands 17, pull-up bar 17 |

Files (2026-12-18): `src/dataset/filter_exercises.py` v1 · `src/dataset/equip/extract.py` v3 · `rules.py` v5 (docstring only since v4) · `enrich.py` v4 · `score_rules.py` v2 · `score_extraction.py` v2 · `sample_extraction_check.py` v2 · `compare_nb.py` v2 · `eval/test_mentions.csv`, `eval/dev_mentions.csv` (named `gold_mentions.csv` until D30) label files v4.

---

### D62 · Descriptive statistics of the instruction corpus (2026-12-26) ✅
**In simple words.** Before saying "rules work here", show what the text looks like: how big, how repetitive, which
phrases recur. The course lab tools (NLTK) measure it, and the numbers go into the Data section (2.2) with one figure.
**Why now.** The user remembered the lab's corpus tools (LAB1 concordance, FreqDist, collocations; LAB4 regex
tokenizer) and asked whether the project should have used them. The extraction itself is not a frequency task, so
the pipeline stays as it is; but describing the corpus links the project to 1B (types and tokens, Zipf, Heaps) and
explains why a gazetteer and rules suffice.
**Decision.** `src/dataset/corpus_stats.py` (NLTK added as a dependency, with matplotlib for the figure), on the
622 exercises of dataset-v1 (fingerprint checked): sentences by the M1 rule, tokens by `nltk.regexp_tokenize`,
stop words from scikit-learn (no NLTK data download). Measures: size, type/token ratio, hapax, top words with and
without stop words, Zipf slope on the top 100 / 500 / all ranks, Heaps fit, bigram collocations by PMI and by
log-likelihood ratio (frequency ≥ 5, no stop words), equipment mentions per item.
**Result.** 5,645 sentences, 81,708 tokens, 1,558 types (TTR 0.019; 391 hapax, 25% of the types); top 10 words =
32% of the tokens, top 100 = 72%. Zipf slope −0.82 (top 100) · −1.18 (top 500) · −1.73 (all): the tail of a small,
closed vocabulary falls faster than the law. Heaps V ≈ 17.3·N^0.40. Collocations (LLR): starting position 935,
shoulder width 199, palms facing 120, flat bench 102; by PMI the top pairs are rare fixed phrases (frequency 5–18),
the known PMI bias towards rare events. Equipment: barbell, dumbbell, bench = 53% of 2,846 mentions; landmine 5,
foam roll 3, medicine ball 2. Output `results/corpus/corpus_stats.md`, `results/corpus/zipf_heaps.png`.
**Rejected.** Plain Python counters (same numbers, but the link to the lab tools would only be verbal); the NLTK
stop-word list (needs a data download on every machine).

