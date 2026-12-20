<!--
Report section 3 · Approach — part 1, the knowledge graph — draft v2 · 2026-12-20 (milestone 4, graph-v3)
v2: movement pattern property (D47), no IS_A edges (D52), 19 test cases. v1 · 2026-12-18 (graph-v1).
Every number comes from build_graph.py / check_graph.py (GRAPH_DECISIONS.md D32–D39, SYSTEM_DECISIONS.md D47, D52).
To be joined with the systems (M4–M5) and moved into the CEUR template in milestone 7.
-->

# 3 Approach

## 3.1 The knowledge graph

We store dataset-v1 as a property graph in Neo4j (graph-v3). Exercises, muscles and equipment are nodes, because queries start from them or traverse them; attributes used only for ranking (force, mechanic, level, and the movement pattern) are node properties. The movement pattern follows the standard strength-and-conditioning classification (squat, hinge, lunge, horizontal and vertical push and pull, core), extended with the single-joint classes a bodybuilding dataset needs (fly, raise, shrug, arm and leg isolation) and a flat/incline/decline split of the chest press; it is assigned by rules on the name, the first instruction and the main muscle, and agreed with a blind human check on 27 of 30 random exercises (0.90, 95% CI 0.74–0.97).

| Edge | From → to | Count | Meaning |
| --- | --- | --- | --- |
| PRIMARY, SECONDARY | Exercise → Muscle | 623, 1059 | the muscles trained |
| USES | Exercise → Equipment | 858 | a required item, with the sentence that justifies it |
| MAY_USE | Exercise → Equipment | 40 | an optional item; it never excludes an exercise |
| NEEDS_ONE_OF | Exercise → EquipmentGroup | 32 | at least one option of the group is needed |
| OPTION | EquipmentGroup → Equipment | 30 | the options of a group |
| IS_A | Equipment → Equipment | 0 | none: every item means only itself (a preacher bench is not "a bench" to the user); kept for future machine kinds |

*Table 2: edges of graph-v3 (622 exercises, 17 muscles, 26 equipment items, 14 groups).*

Two modelling choices matter. First, an alternative such as "a bench or a box" cannot be two USES edges, which would mean "needs both"; it is an n-ary relation, modelled with an intermediate group node — the role a blank node plays in RDF. Groups with the same options are shared: 14 group nodes serve 32 exercises. Second, the dataset values *body only* and *other* are not equipment. Body-only exercises get a property; the nine exercises whose equipment cannot be determined are marked as unknown.

**Constraint semantics.** A question states the items the user lacks, *N*. An exercise is excluded if (i) it uses an item of *N* (the rule also inherits a missing item down IS_A links, as with `rdfs:subClassOf`, but the final graph has none: an early version treated the preacher bench as a kind of bench and the Smith machine as a kind of machine, which removed substitutes the user still had, so every item now means only itself); (ii) every option of one of its groups is missing; or (iii) its equipment is unknown and *N* is not empty. Optional items never exclude. Point (iii) reflects the open-world assumption of knowledge graphs: a missing edge means *unknown*, not *absent*, so for a hard constraint we act conservatively.

**Validation.** The graph is rebuilt from dataset-v1 by a script and frozen by a fingerprint. The constraint rule is implemented twice, in Python over the graph files and in Cypher over Neo4j; both give the expected result on 19 test cases (e.g. 34 of the 68 chest exercises remain without a bench; 572 of the 622 exercises without a machine).
