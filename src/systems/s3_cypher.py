"""Step 4.5 - system 3 inside Neo4j: the D53 filter and score written in Cypher (D54).

Version 3 · 2026-12-28 · comments and docstrings added, no change in behaviour
Version 2 · 2026-12-23 · same deltoid head +2 (D61, graph-v4)
Version 1 · 2026-12-20 · first version

What it does
    The same two stages as s3_graph.py, but the graph part runs in the graph database:
      Cypher  stage 1, the filter: same primary muscle + the D37 rule (as Q5 / check_graph.py)
              stage 2, the score: pattern 3, deltoid head 2 (D61), mechanic 1, force 1, secondary Jaccard 1, level 0.5
      Python  only the tie-break: the D51 cosine (the vectors are not in Neo4j; a vector index
              is an option for GraphRAG in M5)
    check_systems.py runs it on the dev set and compares it with s3_graph.py (D54: 30/30 equal).

Note on the query: the missing items are collected FIRST, with no other variable in scope, so
an empty constraint still gives one row (collect over no rows = []); collecting after MATCH (t)
would give no row at all when nothing is missing.

Needs  Neo4j running with graph-v4 loaded (load_neo4j.py) and .env (NEO4J_URI, NEO4J_PASSWORD,
       optional NEO4J_USER, NEO4J_DATABASE)
"""
__version__ = "3"

from pathlib import Path

ENV = Path(".env")  # Neo4j settings and password (gitignored)

# Parameters: $target (exercise id), $missing (items), $w (the WEIGHTS of s3_graph.py).
# Returns one row per allowed candidate: id and its D53 score. The // lines below are Cypher comments.
CANDIDATES = """
// missing items N: what the user lacks, plus anything that IS_A one of them (none since D52)
MATCH (q:Equipment)
WHERE q.name IN $missing OR EXISTS { MATCH (q)-[:IS_A*1..]->(p:Equipment) WHERE p.name IN $missing }
WITH collect(q.name) AS n
// the exercise to replace: its primary and secondary muscles
MATCH (t:Exercise {id: $target})
WITH n, t, [(t)-[:PRIMARY]->(m:Muscle) | m.name] AS tprim,
           [(t)-[:SECONDARY]->(m:Muscle) | m.name] AS tsec
// stage 1, the filter: same primary muscle, and allowed by D37 (steps 2, 3, 5; MAY_USE never excludes)
MATCH (x:Exercise)
WHERE x <> t
  AND EXISTS { MATCH (x)-[:PRIMARY]->(m:Muscle) WHERE m.name IN tprim }
  AND NOT EXISTS { MATCH (x)-[:USES]->(u:Equipment) WHERE u.name IN n }
  AND NOT EXISTS { MATCH (x)-[:NEEDS_ONE_OF]->(g:EquipmentGroup)
                   WHERE all(o IN [(g)-[:OPTION]->(e:Equipment) | e.name] WHERE o IN n) }
  AND NOT (x.equipment_unknown AND size(n) > 0)
// stage 2, the score (D53); Jaccard = |common| / |union| of the secondary muscles
WITH x, t, tsec, [(x)-[:SECONDARY]->(m:Muscle) | m.name] AS xsec
WITH x, t, size([s IN xsec WHERE s IN tsec]) AS common,
     size(xsec) + size([s IN tsec WHERE NOT s IN xsec]) AS union_
RETURN x.id AS id,
       (CASE WHEN x.pattern = t.pattern THEN $w.pattern ELSE 0.0 END)
     + (CASE WHEN x.delt_head IS NOT NULL AND x.delt_head <> "other" AND x.delt_head = t.delt_head THEN $w.head ELSE 0.0 END)
     + (CASE WHEN x.mechanic IS NOT NULL AND x.mechanic = t.mechanic THEN $w.mechanic ELSE 0.0 END)
     + (CASE WHEN x.force IS NOT NULL AND x.force = t.force THEN $w.force ELSE 0.0 END)
     + (CASE WHEN union_ > 0 THEN $w.secondary * toFloat(common) / union_ ELSE 0.0 END)
     + (CASE WHEN x.level = t.level THEN $w.level ELSE 0.0 END) AS score
ORDER BY id
"""


def connect():
    """(driver, database) from .env, or (None, reason) when Neo4j cannot be used."""
    if not ENV.exists():
        return None, "no .env file"
    from neo4j import GraphDatabase
    # read KEY=value lines of .env by hand, as check_graph.py does
    env = {}
    for line in ENV.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.strip().startswith("#"):
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip().strip('"').strip("'")
    driver = GraphDatabase.driver(env.get("NEO4J_URI", ""),
                                  auth=(env.get("NEO4J_USER", "neo4j"), env.get("NEO4J_PASSWORD", "")))
    try:
        driver.verify_connectivity()
    except Exception as e:  # any connection problem: report it, never crash
        driver.close()
        return None, f"Neo4j not reachable ({type(e).__name__})"
    return driver, env.get("NEO4J_DATABASE", "neo4j")


def candidates(driver, db: str, target: str, missing: list[str], weights: dict) -> dict[str, float]:
    """{candidate id: D53 score}, computed by Neo4j."""
    # Example: target Barbell_Bench_Press_-_Medium_Grip, missing ["bench"] -> 34 ids, Machine Bench Press 6.5, ...
    result = driver.execute_query(CANDIDATES, target=target, missing=list(missing), w=weights,
                                  database_=db)
    return {rec["id"]: rec["score"] for rec in result.records}
