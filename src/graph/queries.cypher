// queries.cypher — first queries on graph-v1 (M2, step 2.3)
// Version 1 · 2026-12-18 · first version
// Run them one at a time in Neo4j Desktop: instance gymkg -> Connect -> Query.
// Expected results were computed in Python on dataset-v1 (D37); check_graph.py (step 2.4)
// repeats them automatically.

// ---------------------------------------------------------------------------------------
// Q1 · How big is the graph?  Expected: Exercise 622, Muscle 17, Equipment 26, EquipmentGroup 14
MATCH (n)
RETURN labels(n)[0] AS type, count(*) AS nodes
ORDER BY nodes DESC;

// ---------------------------------------------------------------------------------------
// Q2 · Look at one exercise and everything around it (switch to the Graph view).
// Step-up with Knee Raise: trains glutes, needs ONE of [bench, box] through a group node (D33).
MATCH p = (x:Exercise {name: "Step-up with Knee Raise"})-[*1..2]->()
RETURN p;

// ---------------------------------------------------------------------------------------
// Q3 · What does the bench press need, and why?  Expected: barbell (from the dataset field,
// no sentence), bench "Lie back on a flat bench.", rack "... lift the bar from the rack ..."
MATCH (x:Exercise {name: "Barbell Bench Press - Medium Grip"})-[u:USES]->(q:Equipment)
RETURN q.name AS needs, u.evidence AS because;

// ---------------------------------------------------------------------------------------
// Q4 · Candidate substitutes: other exercises with the same primary muscle.
// Expected: 67 rows (68 chest exercises minus the bench press itself).
MATCH (x:Exercise {name: "Barbell Bench Press - Medium Grip"})-[:PRIMARY]->(m:Muscle)
MATCH (y:Exercise)-[:PRIMARY]->(m)
WHERE y <> x
RETURN y.name AS substitute, y.force AS force, y.mechanic AS mechanic
ORDER BY substitute;

// ---------------------------------------------------------------------------------------
// Q5 · The D37 rule: chest exercises allowed when the user has NO BENCH.  Expected: 34.
// Change the list in the first line to try other constraints:
//   ["barbell"] -> 58     ["barbell", "bench"] -> 34     []  -> 68
WITH ["bench"] AS missing
// step 1: the missing items plus their subtypes (D36): no bench => no preacher bench
MATCH (q:Equipment)
WHERE q.name IN missing OR EXISTS { MATCH (q)-[:IS_A*1..]->(p:Equipment) WHERE p.name IN missing }
WITH collect(q.name) AS n
MATCH (x:Exercise)-[:PRIMARY]->(:Muscle {name: "chest"})
// step 2: it must not USE a missing item
WHERE NOT EXISTS { MATCH (x)-[:USES]->(u:Equipment) WHERE u.name IN n }
// step 3: no group whose options are ALL missing
  AND NOT EXISTS { MATCH (x)-[:NEEDS_ONE_OF]->(g:EquipmentGroup)
                   WHERE all(o IN [(g)-[:OPTION]->(e) | e.name] WHERE o IN n) }
// step 4: MAY_USE is simply never checked (D6)
// step 5: unknown equipment is left out when there is a constraint (D34)
  AND NOT (x.equipment_unknown AND size(n) > 0)
RETURN count(x) AS allowed;

// ---------------------------------------------------------------------------------------
// Q6 · IS_A at work: everything that counts as missing when the user says "no machine".
// Expected (graph-v3, D52): machine only — the smith machine is its own item. (graph-v1/v2: machine, smith machine)
MATCH (q:Equipment)
WHERE q.name = "machine" OR EXISTS { MATCH (q)-[:IS_A*1..]->(:Equipment {name: "machine"}) }
RETURN q.name AS missing_item;

// Q7 (graph-v2, D47) — exercises per movement pattern.
// Expected: arm_isolation 118, core 72, hinge 57, press_flat 50, press_overhead 49, squat 49, ... (16 rows)
MATCH (e:Exercise)
RETURN e.pattern AS pattern, count(*) AS exercises
ORDER BY exercises DESC;
