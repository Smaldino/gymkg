"""Step 2.3 - load the graph files (data/graph/*.csv) into Neo4j.

Version 4 · 2026-12-28 · comments and docstrings added, no change in behaviour
Version 3 · 2026-12-23 · stores the deltoid head of shoulder exercises (D61, graph-v4)
Version 2 · 2026-12-20 · stores the movement pattern of each exercise (D47, graph-v2)
Version 1 · 2026-12-18 · first version (D39: Neo4j Desktop, Python driver, password in .env)

What it does, in order
    1. reads the connection settings from the file .env (never in git: it holds the password);
    2. connects to Neo4j and stops with a clear message if it cannot;
    3. DELETES everything in the database, so every run gives the same graph (the CSV files
       are the source of truth, the database is just a copy you can rebuild at any time);
    4. creates uniqueness constraints: one node per exercise id, muscle, equipment, group;
    5. loads the 4 node files, then the 7 edge files, in batches of 500 rows;
    6. counts the nodes and edges back from the database and compares them with the files.

.env (in the gymkg folder, one setting per line):
    NEO4J_URI=neo4j://127.0.0.1:7687
    NEO4J_USER=neo4j
    NEO4J_PASSWORD=<your password>
    NEO4J_DATABASE=neo4j

Reads   .env, data/graph/*.csv   (run src/graph/build_graph.py first)
Writes  the Neo4j database
Prints  nodes and edges per type, read back from Neo4j, next to the file counts

Run from the project folder (Neo4j Desktop running):  uv run python src/graph/load_neo4j.py
"""
__version__ = "4"

import csv
import sys
from pathlib import Path

from neo4j import GraphDatabase
from neo4j.exceptions import AuthError, ServiceUnavailable

ENV = Path(".env")  # connection settings and password (gitignored)
GRAPH = Path("data/graph")  # the CSV files of build_graph.py
BATCH = 500  # rows sent to Neo4j per query, so no single request is huge

# label, key property, file. The key is what makes a node unique (constraint below).
NODES = [
    ("Exercise", "id", "nodes_exercise.csv"),
    ("Muscle", "name", "nodes_muscle.csv"),
    ("Equipment", "name", "nodes_equipment.csv"),
    ("EquipmentGroup", "id", "nodes_group.csv"),
]

# file, Cypher. Each query receives $rows (a list of CSV rows as dictionaries) and, for every
# row, finds the two end nodes with MATCH and creates the edge with MERGE (no duplicates).
EDGES = {
    "edges_primary.csv": """
        UNWIND $rows AS r
        MATCH (e:Exercise {id: r.exercise_id}) MATCH (m:Muscle {name: r.muscle})
        MERGE (e)-[:PRIMARY]->(m)""",
    "edges_secondary.csv": """
        UNWIND $rows AS r
        MATCH (e:Exercise {id: r.exercise_id}) MATCH (m:Muscle {name: r.muscle})
        MERGE (e)-[:SECONDARY]->(m)""",
    "edges_uses.csv": """
        UNWIND $rows AS r
        MATCH (e:Exercise {id: r.exercise_id}) MATCH (q:Equipment {name: r.equipment})
        MERGE (e)-[u:USES]->(q) SET u.evidence = r.evidence""",
    "edges_may_use.csv": """
        UNWIND $rows AS r
        MATCH (e:Exercise {id: r.exercise_id}) MATCH (q:Equipment {name: r.equipment})
        MERGE (e)-[:MAY_USE]->(q)""",
    "edges_needs_one_of.csv": """
        UNWIND $rows AS r
        MATCH (e:Exercise {id: r.exercise_id}) MATCH (g:EquipmentGroup {id: r.group_id})
        MERGE (e)-[n:NEEDS_ONE_OF]->(g) SET n.evidence = r.evidence""",
    "edges_option.csv": """
        UNWIND $rows AS r
        MATCH (g:EquipmentGroup {id: r.group_id}) MATCH (q:Equipment {name: r.equipment})
        MERGE (g)-[:OPTION]->(q)""",
    "edges_is_a.csv": """
        UNWIND $rows AS r
        MATCH (c:Equipment {name: r.child}) MATCH (p:Equipment {name: r.parent})
        MERGE (c)-[:IS_A]->(p)""",
}
# file -> relationship type, used to count the edges back in step 6
EDGE_TYPE = {"edges_primary.csv": "PRIMARY", "edges_secondary.csv": "SECONDARY",
             "edges_uses.csv": "USES", "edges_may_use.csv": "MAY_USE",
             "edges_needs_one_of.csv": "NEEDS_ONE_OF", "edges_option.csv": "OPTION",
             "edges_is_a.csv": "IS_A"}


def read_env() -> dict[str, str]:
    """The KEY=VALUE lines of .env (blank lines and # comments ignored)."""
    if not ENV.exists():
        sys.exit(".env not found in the project folder: create it (see the docstring of this file).")
    settings = {}
    for line in ENV.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            settings[key.strip()] = value.strip().strip('"').strip("'")
    for key in ("NEO4J_URI", "NEO4J_PASSWORD"):
        if not settings.get(key):
            sys.exit(f".env has no {key}.")
    return settings


def read_csv(name: str) -> list[dict]:
    """All rows of one CSV file in data/graph/, each as a dict {column: text}."""
    with (GRAPH / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def exercise_row(r: dict) -> dict:
    """CSV text -> the types Neo4j should store (booleans, and empty text as no value)."""
    return {"id": r["id"], "name": r["name"], "level": r["level"],
            "force": r["force"] or None, "mechanic": r["mechanic"] or None,
            "category": r["category"], "bodyweight": r["bodyweight"] == "True",
            "equipment_unknown": r["equipment_unknown"] == "True",
            "instructions": r["instructions"], "pattern": r["pattern"],
            "delt_head": r.get("delt_head") or None}


def run(driver, db: str, query: str, rows: list[dict]) -> None:
    """Run a query once per batch of rows."""
    for i in range(0, len(rows), BATCH):
        driver.execute_query(query, rows=rows[i:i + BATCH], database_=db)  # $rows in the query = this slice


def main() -> None:
    """Steps 1-6 of the module docstring: connect, empty the database, load nodes and edges, count them back."""
    if not (GRAPH / "nodes_exercise.csv").exists():
        sys.exit("data/graph/ is empty: run src/graph/build_graph.py first.")
    env = read_env()
    db = env.get("NEO4J_DATABASE", "neo4j")
    driver = GraphDatabase.driver(env["NEO4J_URI"],
                                  auth=(env.get("NEO4J_USER", "neo4j"), env["NEO4J_PASSWORD"]))
    try:
        driver.verify_connectivity()
    except AuthError:
        sys.exit("Neo4j refused the user or password in .env.")
    except ServiceUnavailable:
        sys.exit(f"Cannot reach Neo4j at {env['NEO4J_URI']}: is the instance started in Neo4j Desktop?")

    with driver:
        # 3. start from an empty database, so the result never depends on earlier runs
        driver.execute_query("MATCH (n) DETACH DELETE n", database_=db)
        # 4. one node per key; also makes the MATCH lookups below fast
        for label, key, _ in NODES:
            driver.execute_query(
                f"CREATE CONSTRAINT {label.lower()}_{key} IF NOT EXISTS "
                f"FOR (n:{label}) REQUIRE n.{key} IS UNIQUE", database_=db)

        # 5a. nodes
        expected = {}  # node label or edge type -> rows in the files
        for label, key, name in NODES:
            rows = read_csv(name)
            if label == "Exercise":
                rows = [exercise_row(r) for r in rows]
                query = "UNWIND $rows AS r MERGE (n:Exercise {id: r.id}) SET n += r"  # every column becomes a property
            else:
                query = f"UNWIND $rows AS r MERGE (n:{label} {{{key}: r.{key}}})"  # e.g. MERGE (n:Muscle {name: r.name})
            run(driver, db, query, rows)
            expected[label] = len(rows)
        # 5b. edges
        for name, query in EDGES.items():
            rows = read_csv(name)
            run(driver, db, query, rows)
            expected[EDGE_TYPE[name]] = len(rows)

        # 6. read back
        ok = True  # stays True only if every count matches
        print(f"  {'type':16s} {'in Neo4j':>9s} {'in files':>9s}")
        for label, _, _ in NODES:
            n = driver.execute_query(f"MATCH (n:{label}) RETURN count(n) AS c",
                                     database_=db).records[0]["c"]
            ok &= n == expected[label]
            print(f"  {label:16s} {n:9d} {expected[label]:9d}{'' if n == expected[label] else '   DIFFERENT'}")
        for name, rel in EDGE_TYPE.items():
            n = driver.execute_query(f"MATCH ()-[r:{rel}]->() RETURN count(r) AS c",
                                     database_=db).records[0]["c"]
            ok &= n == expected[rel]
            print(f"  {rel:16s} {n:9d} {expected[rel]:9d}{'' if n == expected[rel] else '   DIFFERENT'}")
    if not ok:
        sys.exit("Some counts differ: a CSV row points to a node that does not exist.")
    print("graph loaded into Neo4j: every count matches the files")


if __name__ == "__main__":
    main()
