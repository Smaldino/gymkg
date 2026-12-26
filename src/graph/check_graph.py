"""Step 2.4 - check the graph: counts, no broken edges, and known answers (D37), twice.

Version 4 · 2026-12-23 · graph-v4: shoulder exercises have a deltoid head (D61); new fingerprint
                         322072add9423fa1; new check 1c: every shoulder exercise and only those has a head
Version 3 · 2026-12-20 · graph-v3: no IS_A edges (D52); new fingerprint 8004d1a34f5e631b; the IS_A cases
                         now check the opposite ("no bench" keeps the Preacher Curl)
Version 2 · 2026-12-20 · graph-v2: Exercise nodes have a movement pattern (D47); new fingerprint
                         fc8c8398585baf8c; new check: every exercise has a pattern from the list,
                         and the pattern counts of graph-v2
Version 1 · 2026-12-18 · first version; graph-v1 frozen (fingerprint 9fa0ab7c19420990)

Why
    The graph is what systems 3 and 4 (M4, M5) will query. Before building on it, we check it
    the same way as the dataset: fixed numbers that must come out, and the constraint rule
    (D37) computed in two independent ways that must agree:
        A. in Python, directly from the CSV files in data/graph/;
        B. in Neo4j, with Cypher (only if .env exists and Neo4j is running).
    If A and B agree with each other and with the expected numbers, the files, the database
    and the rule all say the same thing.

Checks
    1. graph-v4: the fingerprint of the CSV files and the row count of each file
    1b. every exercise has a movement pattern from the D47 list
    1c. the 106 shoulder exercises, and only they, have a deltoid head (D61)
    2. no broken edges: every edge points to nodes that exist
    3. the D37 cases below, in Python (A)
    4. the same cases in Neo4j (B), skipped with a note if Neo4j is not reachable

Reads   data/graph/*.csv, .env (optional)
Prints  one line per check, then "graph-v4: all checks passed" or the failures; exit code 1 on failure

Run from the project folder:  uv run python src/graph/check_graph.py
"""
__version__ = "4"

import csv
import hashlib
import json
import sys
from collections import defaultdict
from pathlib import Path

GRAPH = Path("data/graph")
ENV = Path(".env")

FROZEN = {  # graph-v4, frozen 2026-12-23 (graph-v3 + deltoid heads, D61). Change only with a new decision.
    "fingerprint": "322072add9423fa1",
    "rows": {"nodes_exercise.csv": 622, "nodes_muscle.csv": 17, "nodes_equipment.csv": 26,
             "nodes_group.csv": 14, "edges_primary.csv": 623, "edges_secondary.csv": 1059,
             "edges_uses.csv": 858, "edges_may_use.csv": 40, "edges_needs_one_of.csv": 32,
             "edges_option.csv": 30, "edges_is_a.csv": 0},
}

# (description, primary muscle or None for all exercises, missing items, expected count)
COUNT_CASES = [
    ("chest, no constraint", "chest", [], 68),
    ("chest, no barbell", "chest", ["barbell"], 58),
    ("chest, no bench", "chest", ["bench"], 34),
    ("chest, no barbell and no bench", "chest", ["barbell", "bench"], 34),
    ("quadriceps, no constraint", "quadriceps", [], 67),
    ("quadriceps, no barbell", "quadriceps", ["barbell"], 33),
    ("quadriceps, no rack", "quadriceps", ["rack"], 44),
    ("quadriceps, no barbell and no machine", "quadriceps", ["barbell", "machine"], 24),  # 19 before D52: + 5 smith machine exercises
    ("all exercises, no machine (D52: smith machine still there)", None, ["machine"], 572),
    ("all exercises, no bench (D52: preacher bench still there)", None, ["bench"], 451),
]
# (exercise name, missing items, expected: allowed?, which D37 step decides)
EXERCISE_CASES = [
    ("Barbell Bench Press - Medium Grip", ["bench"], False, "step 2: USES bench"),
    ("Step-up with Knee Raise", ["bench"], True, "step 3: the box is still there"),
    ("Step-up with Knee Raise", ["bench", "box"], False, "step 3: whole group missing"),
    ("Landmine 180's", ["landmine"], True, "step 4: MAY_USE never excludes"),
    ("Preacher Curl", ["bench"], True, "D52: no bench is not no preacher bench"),
    ("Preacher Curl", ["preacher bench"], False, "step 2: USES preacher bench"),
    ("Smith Machine Bench Press", ["machine"], True, "D52: no machine is not no smith machine"),
    ("Ab Roller", ["barbell"], False, "step 5: equipment unknown"),
    ("Ab Roller", [], True, "no constraint"),
]

CYPHER = """
MATCH (q:Equipment)
WHERE q.name IN $missing OR EXISTS { MATCH (q)-[:IS_A*1..]->(p:Equipment) WHERE p.name IN $missing }
WITH collect(q.name) AS n
MATCH (x:Exercise)
WHERE ($muscle IS NULL OR EXISTS { MATCH (x)-[:PRIMARY]->(:Muscle {name: $muscle}) })
  AND ($name IS NULL OR x.name = $name)
  AND NOT EXISTS { MATCH (x)-[:USES]->(u:Equipment) WHERE u.name IN n }
  AND NOT EXISTS { MATCH (x)-[:NEEDS_ONE_OF]->(g:EquipmentGroup)
                   WHERE all(o IN [(g)-[:OPTION]->(e) | e.name] WHERE o IN n) }
  AND NOT (x.equipment_unknown AND size(n) > 0)
RETURN count(x) AS c
"""


def rows(name: str) -> list[dict]:
    with (GRAPH / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def graph_fingerprint() -> str:
    """Same definition as build_graph.py: SHA-256 of the lines of every file, in name order."""
    canonical = json.dumps({name: (GRAPH / name).read_text(encoding="utf-8").splitlines()
                            for name in sorted(FROZEN["rows"])}, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()[:16]


class PythonGraph:
    """The graph read from the CSV files, with the D37 rule written in plain Python."""

    def __init__(self):
        self.ex = {r["id"]: r for r in rows("nodes_exercise.csv")}
        self.by_name = {r["name"]: r["id"] for r in self.ex.values()}
        self.primary = defaultdict(set)
        for r in rows("edges_primary.csv"):
            self.primary[r["exercise_id"]].add(r["muscle"])
        self.uses = defaultdict(set)
        for r in rows("edges_uses.csv"):
            self.uses[r["exercise_id"]].add(r["equipment"])
        options = defaultdict(set)
        for r in rows("edges_option.csv"):
            options[r["group_id"]].add(r["equipment"])
        self.groups = defaultdict(list)
        for r in rows("edges_needs_one_of.csv"):
            self.groups[r["exercise_id"]].append(options[r["group_id"]])
        self.parent = {r["child"]: r["parent"] for r in rows("edges_is_a.csv")}

    def expand(self, missing) -> set:
        """D37 step 1: the missing items plus every item that IS_A one of them (any depth)."""
        n = set(missing)
        for item in self.parent:
            p = item
            while p in self.parent:
                p = self.parent[p]
                if p in n:
                    n.add(item)
                    break
        return n

    def allowed(self, eid: str, missing) -> bool:
        """D37 steps 2-6 for one exercise."""
        n = self.expand(missing)
        if self.uses[eid] & n:                                   # step 2
            return False
        if any(g <= n for g in self.groups[eid]):                # step 3 (step 4: MAY_USE ignored)
            return False
        if n and self.ex[eid]["equipment_unknown"] == "True":    # step 5
            return False
        return True                                              # step 6

    def count(self, muscle, missing) -> int:
        return sum(1 for eid in self.ex
                   if (muscle is None or muscle in self.primary[eid]) and self.allowed(eid, missing))


def neo4j_session():
    """A function that runs the D37 Cypher query, or None (with the reason) if Neo4j is not usable."""
    if not ENV.exists():
        return None, "no .env file"
    try:
        from neo4j import GraphDatabase
    except ImportError:
        return None, "neo4j driver not installed"
    env = {}
    for line in ENV.read_text(encoding="utf-8").splitlines():
        if "=" in line and not line.strip().startswith("#"):
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip().strip('"').strip("'")
    driver = GraphDatabase.driver(env.get("NEO4J_URI", ""), auth=(env.get("NEO4J_USER", "neo4j"),
                                                                   env.get("NEO4J_PASSWORD", "")))
    try:
        driver.verify_connectivity()
    except Exception as e:  # any connection problem: skip part B, never fail on it
        driver.close()
        return None, f"Neo4j not reachable ({type(e).__name__})"
    db = env.get("NEO4J_DATABASE", "neo4j")

    def query(muscle=None, missing=(), name=None) -> int:
        result = driver.execute_query(CYPHER, muscle=muscle, missing=list(missing), name=name,
                                      database_=db)
        return result.records[0]["c"]
    return (query, driver), ""


def main() -> None:
    if not (GRAPH / "nodes_exercise.csv").exists():
        sys.exit("data/graph/ is empty: run src/graph/build_graph.py first.")
    failures = []

    def check(ok: bool, text: str) -> None:
        print(f"  {'ok  ' if ok else 'FAIL'} {text}")
        if not ok:
            failures.append(text)

    print("1. graph-v4")
    fp = graph_fingerprint()
    check(fp == FROZEN["fingerprint"], f"fingerprint {fp}")
    for name, n in FROZEN["rows"].items():
        found = len(rows(name))
        check(found == n, f"{name:24s} {found:5d} rows (graph-v1: {n})")

    print("1b. movement patterns (D47)")
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from patterns import PATTERNS
    pats = [r["pattern"] for r in rows("nodes_exercise.csv")]
    bad = [p for p in pats if p not in PATTERNS]
    check(not bad, f"every exercise has a pattern from the list ({len(set(pats))} patterns used, {len(bad)} invalid)")
    check(pats.count("other") == 36, f"exercises with pattern 'other': {pats.count('other')} (graph-v2: 36)")

    print("1c. deltoid heads (D61)")
    shoulders = {r["exercise_id"] for r in rows("edges_primary.csv") if r["muscle"] == "shoulders"}
    heads = {r["id"]: r["delt_head"] for r in rows("nodes_exercise.csv")}
    with_head = {i for i, h in heads.items() if h}
    check(with_head == shoulders, f"{len(with_head)} exercises with a head = the {len(shoulders)} shoulder exercises")
    from collections import Counter
    c = Counter(h for h in heads.values() if h)
    check(c == Counter(front=53, rear=18, side=15, other=14, rotator=6), f"head counts {dict(c)}")

    print("2. no broken edges")
    nodes = {"exercise": {r["id"] for r in rows("nodes_exercise.csv")},
             "muscle": {r["name"] for r in rows("nodes_muscle.csv")},
             "equipment": {r["name"] for r in rows("nodes_equipment.csv")},
             "group": {r["id"] for r in rows("nodes_group.csv")}}
    ends = {"edges_primary.csv": [("exercise_id", "exercise"), ("muscle", "muscle")],
            "edges_secondary.csv": [("exercise_id", "exercise"), ("muscle", "muscle")],
            "edges_uses.csv": [("exercise_id", "exercise"), ("equipment", "equipment")],
            "edges_may_use.csv": [("exercise_id", "exercise"), ("equipment", "equipment")],
            "edges_needs_one_of.csv": [("exercise_id", "exercise"), ("group_id", "group")],
            "edges_option.csv": [("group_id", "group"), ("equipment", "equipment")],
            "edges_is_a.csv": [("child", "equipment"), ("parent", "equipment")]}
    for name, cols in ends.items():
        broken = sum(1 for r in rows(name) if any(r[c] not in nodes[t] for c, t in cols))
        check(broken == 0, f"{name:24s} {broken} broken")

    print("3. D37 in Python (from the CSV files)")
    g = PythonGraph()
    for text, muscle, missing, expected in COUNT_CASES:
        n = g.count(muscle, missing)
        check(n == expected, f"{text}: {n} (expected {expected})")
    for name, missing, expected, why in EXERCISE_CASES:
        ok = g.allowed(g.by_name[name], missing)
        check(ok == expected, f"{name}, no {missing or 'constraint'}: "
                              f"{'allowed' if ok else 'excluded'} ({why})")

    print("4. D37 in Neo4j (Cypher), compared with Python")
    neo, reason = neo4j_session()
    if neo is None:
        print(f"  skipped: {reason}")
    else:
        query, driver = neo
        with driver:
            for text, muscle, missing, expected in COUNT_CASES:
                n = query(muscle=muscle, missing=missing)
                check(n == expected, f"{text}: {n} (expected {expected})")
            for name, missing, expected, why in EXERCISE_CASES:
                ok = query(missing=missing, name=name) == 1
                check(ok == expected, f"{name}, no {missing or 'constraint'}: "
                                      f"{'allowed' if ok else 'excluded'}")

    if failures:
        sys.exit(f"{len(failures)} check(s) failed.")
    print("graph-v4: all checks passed")


if __name__ == "__main__":
    main()
