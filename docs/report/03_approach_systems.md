<!--
Report section 3 · Approach — part 2, the systems without an LLM — draft v1 · 2026-12-20 (end of milestone 4)
Every number comes from the scripts on branch milestone-4 (SYSTEM_DECISIONS.md, D47–D55): s1_random.py,
s2_dense.py, s3_graph.py, s3_cypher.py, check_systems.py, score_systems.py (results/dev/scores.md).
Systems 4–5 (LLM alone, GraphRAG) are added in milestone 5; test-set results come in milestone 6.
To be moved into the CEUR template in milestone 7.
-->

## 3.2 Systems

All systems receive the same input and return the same kind of answer, so one scorer judges them all. The input is the *reading* of a question: the exercise to replace and the items the user lacks (or, for "only X" questions, the items the user has). The main results use the **gold reading** stored with each generated question, so that differences come from the systems and not from the question reader; a second, **end-to-end** run passes the raw sentence through the question reader (Section 4.2) first. Every system returns exactly **three distinct exercises** of the dataset, best first, each with a one-line reason; the exercise to replace never counts as a substitute. The systems form a ladder in which each one adds a single ingredient:

| System | Knows the meaning | Applies the constraints | Explains in words |
| --- | --- | --- | --- |
| 1 · Random, same muscle | no | no | no |
| 2 · Dense retrieval | yes | no | no |
| 3 · Graph filter + ranking | partly (movement pattern) | yes, exactly | no (facts only) |
| 4 · LLM alone (M5) | yes | from its training only | yes |
| 5 · GraphRAG (M5) | yes | yes, from the graph | yes |

*Table 3: the five systems.*

**System 1 — random baseline.** Three exercises drawn at random among those sharing a primary muscle with the exercise to replace, ignoring the equipment; the generator is seeded per question, so every run gives the same answer. It is the floor every system must beat, and its violation rate measures how hard the constraints are: how often "same muscle" alone breaks them.

**System 2 — dense retrieval.** Every exercise is embedded with all-MiniLM-L6-v2 from its name and all its instructions; the system returns the three nearest neighbours (cosine similarity) of the exercise to replace. This is the retrieval step of RAG on its own: meaning without rules. The query is the exercise, not the user's sentence: "no bench" contains the word *bench* and would pull the query towards bench exercises, since sentence embeddings represent negation poorly.

**System 3 — graph filter and ranking.** In a first, exact stage, the graph keeps the exercises that share a primary muscle with the exercise to replace and are allowed by the constraint rule of Section 3.1, so no answer can break a constraint. In a second stage, the candidates are ranked by a score built from the graph's facts about the exercise to replace: same movement pattern +3, same mechanic +1, same force +1, Jaccard overlap of the secondary muscles +1, same level +0.5. The pattern weighs as much as the rest together, because it is what makes a substitute "the same movement with other tools". Ties, which are frequent at the top, are broken by the cosine similarity of System 2. The weights were fixed before any result was seen. The reason states the facts that matched, e.g. *"allowed (needs none of: cable); same pattern arm_isolation; isolation; pull; level intermediate; score 5.50"*; GraphRAG will build its prompt on these facts.

The filter and the score are written twice: in Python over the graph files and as a single Cypher query in Neo4j (the cosine tie-break stays in Python, since the vectors are not stored in the graph). On all 30 development questions both give the same candidates, the same scores and the same three answers, so every result of System 3 holds for the query run inside the graph database.

**Development data.** Systems are built and checked on a separate set of 30 generated questions (8 with one, two and three missing items, 6 "only X") whose 30 exercises never occur in the 110 test questions; the test set is run once, at the end, and nothing is changed after seeing it.

**Development check.** On the development set (gold reading), a suggestion breaks a constraint in 19 of 30 questions for System 1 (0.63, 95% CI 0.46–0.78; 3/8, 5/8, 5/8 and 6/6 by group), in all 30 for System 2 (1.00, 0.89–1.00), and in none for System 3 (0.00, 0.00–0.11). System 2 is worse than random because the nearest neighbours of an exercise are its variants with the same equipment (Overhead Cable Curl → Lying, Standing and Reverse Cable Curl). The share of valid suggestions (existing, allowed, same muscle) is 0.59, 0.07 and 1.00. The end-to-end run gives identical numbers: the reader misreads one question ("squat with chains" as the barbell squat), without changing any score. Whether System 3's substitutes are also *good* is not measured by these rule-based metrics; it is judged by people in Section 4, together with the LLM-based systems.
