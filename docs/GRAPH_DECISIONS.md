# Graph decisions — gymkg

Version 2 · 2026-12-18 · D39 (Neo4j); graph-v1 frozen and checked; next free number D40
Version 1 · 2026-12-18 · D32–D38 (milestone 2, steps 2.1–2.2)

Every decision about the knowledge graph, from D32 on. Dataset decisions (D2–D31) are in
`DATASET_DECISIONS.md`; the Notion decision log is the full record. Next free number: **D40**.

| # | Decision | Status |
| --- | --- | --- |
| D32 | Nodes: Exercise, Muscle, Equipment; force, mechanic, level as properties | ✅ |
| D33 | One-of groups as shared EquipmentGroup nodes | ✅ |
| D34 | "body only" and "other" are not nodes; bodyweight and equipment_unknown properties | ✅ |
| D35 | "handle" and "block" kept as Equipment nodes | ✅ |
| D36 | A missing item excludes its subtypes (IS_A); the answer states the assumption | ⛔ replaced by D52 (SYSTEM_DECISIONS.md) |
| D37 | The rule that decides "allowed" or "excluded" | ✅ |
| D38 | Graph files in `data/graph/`, rebuilt, not in git; decisions in this file | ✅ |
| D39 | Neo4j Desktop, loaded by a Python script; password in `.env`; graph-v1 frozen | ✅ |

---

## The graph (graph-v1, built by `src/graph/build_graph.py` v1)

```
(Exercise) -[PRIMARY]->      (Muscle)          623
(Exercise) -[SECONDARY]->    (Muscle)         1059
(Exercise) -[USES]->         (Equipment)       858   with the evidence sentence
(Exercise) -[MAY_USE]->      (Equipment)        40
(Exercise) -[NEEDS_ONE_OF]-> (EquipmentGroup)   32   with the evidence sentence
(EquipmentGroup) -[OPTION]-> (Equipment)        30
(Equipment) -[IS_A]->        (Equipment)         2
Nodes: Exercise 622 · Muscle 17 · Equipment 26 · EquipmentGroup 14
```

---

### D32 · What becomes a node (2026-12-18) ✅
**In simple words.** Things that a query starts from or passes through are nodes: exercises, muscles, equipment. Facts only used to sort the results are written on the exercise as properties: `force` (push / pull), `mechanic` (compound / isolation), `level`.

**Why.** Nobody asks "everything connected to *push*"; force and mechanic only rank exercises already found (D11). Rejected: force and mechanic as nodes (two tiny node types that add nothing).

**Theory.** In RDF everything is a triple, so a property is an edge to a value (`:BenchPress :force "push"`); a property graph (Neo4j) stores it on the node. Same information, two notations (2D).

### D33 · "A bench OR a box": a group node (2026-12-18) ✅
**In simple words.** An edge links two things; an "or" links three (the exercise and two options). Two USES edges would mean "needs both". So each group is its own small node: `(Step-up)-[NEEDS_ONE_OF]->(bench|box)-[OPTION]->(bench), (box)`. Groups with the same options are one node: 14 groups serve 32 exercises ([bench, box] alone serves 10).

**Rejected.** One group per exercise (the same group copied); a list property (invisible to graph traversal: "which exercises can I do with a box?" would need special code).

**Theory.** An n-ary relation is modelled with an intermediate node; in RDF, often a blank node (2D).

### D34 · "body only", "other", and unknown equipment (2026-12-18) ✅
**In simple words.** "body only" means no equipment; "other" means equipment the dataset did not name. Neither is a real item, so neither is a node. Two properties instead:
- `bodyweight` = the field is "body only" (44 exercises);
- `equipment_unknown` = we cannot check the equipment (9 exercises): the only equipment is "other" (Ab Roller, Balance Board, Bodyweight Mid Row, Dips - Chest Version, Otis-Up, Ring Dips), or there is none at all and the exercise is not bodyweight (Bodyweight Walking Lunge, Floor Glute-Ham Raise, Prone Manual Hamstring).

Under any equipment constraint the 9 are left out (D37 step 5).

**Why.** The system must never claim a constraint is satisfied without evidence; losing 9 of 622 costs little. Rejected: nodes called "body only" / "other" (fake items every query must ignore, and an LLM would read them as equipment); allowing the 9 (possible wrong suggestions).

**Theory.** Knowledge graphs are open-world: a missing edge means unknown, not false (S-KG4NLP 47–48). For a hard constraint we act conservatively.

### D35 · "handle" and "block" (2026-12-18) ✅
**In simple words.** These two words occur only inside groups: [handle, rope] (2 exercises), [block, plates] (1). They stay as Equipment nodes (24 + 2 = 26), so "no rope" still allows the exercise through the handles. Dropping them would turn [handle, rope] into [rope] and wrongly exclude the exercise.

### D36 · "Is a kind of" (2026-12-18) ⛔ replaced by D52
> **Replaced on 2026-12-20 by D52:** users see the preacher bench and the smith machine as their own items, so the two IS_A edges were removed (graph-v3). The text below is kept as the record of the original decision.

**In simple words.** `preacher bench IS_A bench`, `smith machine IS_A machine` (from D17, D18). When an item is missing, its subtypes are missing too: no bench ⇒ no preacher bench; no machine ⇒ no Smith machine. Availability does not go down: having a bench does not mean having a preacher bench. When an answer relies on this, it says so ("I assumed you also have no preacher bench").

**Effect.** No machine: 550 exercises allowed instead of 572 (22 Smith-machine exercises). No bench: 443 instead of 451 (8 preacher-bench exercises).

**Rejected.** IS_A stored but not used (30 wrong suggestions); asking the user every time (breaks the automatic evaluation on fixed questions; kept as future work for an interactive demo). Not IS_A on purpose: e-z curl bar (a different bar, D16), pull-up bar.

**Theory.** rdfs:subClassOf inference (2D, S-KG4NLP 35–41).

### D37 · Allowed or excluded: the rule (2026-12-18) ✅
The user names the items they do not have (N). For each exercise:
1. extend N down the IS_A links (D36; since D52 there are none, so N stays as it is);
2. **excluded** if it USES an item of N;
3. **excluded** if, in one of its groups, every OPTION is in N;
4. MAY_USE items never exclude (D6);
5. **excluded** if it is `equipment_unknown` and N is not empty (D34);
6. otherwise **allowed**.

Checks (become automatic tests in step 2.4): chest 68 / no barbell 58 / no bench 34; quadriceps 67 / no barbell 33 / no rack 44; all exercises, no machine 550 / no bench 443.

**For M3.** Questions "with X" (exercises that use X exactly: biceps + preacher bench → 8) and "only X" (every other item missing: the same rule) — to decide whether the test questions include them.

**Theory.** The semantics of the query, fixed before writing it; in SPARQL `FILTER NOT EXISTS`, in Cypher `WHERE NOT EXISTS` (2D, 2E).

### D38 · Where the graph lives (2026-12-18) ✅
The CSV files go in `data/graph/` and are not in git: `build_graph.py` rebuilds them in a second, and refuses to run unless the dataset is dataset-v1. Graph decisions are written in this file.

---

### D39 · Neo4j, and graph-v1 frozen (2026-12-18) ✅
**In simple words.** The graph runs in Neo4j Desktop on your PC (free, local, works offline at the oral). `src/graph/load_neo4j.py` empties the database and loads the 11 CSV files, then reads every count back: all match. The password is in `.env`, which git ignores; `.env.example` shows the settings without the password.

**graph-v1.** `src/graph/check_graph.py` freezes the graph (fingerprint `9fa0ab7c19420990`) and runs: the row count of each file, no broken edges, and 17 known answers of the D37 rule, computed in Python from the files and in Cypher in Neo4j. Both pass on every case. `src/graph/queries.cypher` holds the first six queries, with their expected results.

**Rejected.** AuraDB Free (cloud: pauses when unused, needs internet at the demo); `LOAD CSV` in the browser (Desktop only, harder to repeat).

**Theory.** Cypher pattern matching vs SPARQL triple patterns; `WHERE NOT EXISTS` vs `FILTER NOT EXISTS` (2D, 2E; S-KG4NLP 69–80, S-GraphRAG 71–75).

## Known limits carried into the graph
- Preacher Curl, Reverse Barbell Preacher Curls and Spider Curl USE both a barbell and an e-z curl bar (the field says one, the text the other; probably "either bar"). dataset-v1 is frozen, so it stays as a limit.
- All dataset-v1 limits (see `DATASET_DECISIONS.md`): Chair Squat, "foot plate", Hanging Bar Good Morning, …
