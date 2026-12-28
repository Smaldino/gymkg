"""Step 2.2 - turn dataset-v1 into the knowledge graph, written as CSV files.

Version 5 · 2026-12-28 · comments and docstrings added, no change in behaviour
Version 4 · 2026-12-23 · shoulder exercises get the deltoid head (D61, data/lexicon/delt_heads.csv): graph-v4
Version 3 · 2026-12-20 · no IS_A edges (D52): "bench" no longer covers "preacher bench", "machine" no
                         longer covers "smith machine"; the IS_A mechanism stays, empty: graph-v3
Version 2 · 2026-12-20 · Exercise nodes get the movement pattern (D47, patterns.py): graph-v2
Version 1 · 2026-12-18 · first version (decisions D32-D38)

Why CSV files and not Neo4j directly
    One plain format, read by every later step: load_neo4j.py (Neo4j, step 2.3),
    check_graph.py (tests, step 2.4) and the optional RDF export. The files are rebuilt from
    dataset-v1 in about a second, so they are not kept in git (data/graph/ is in .gitignore, D38).

The graph (D32-D36)
    Nodes      Exercise (622)   id, name, level, force, mechanic, category, bodyweight,
                                equipment_unknown, instructions, pattern (D47),
                                delt_head (D61: front/side/rear/rotator/other; empty if not shoulders)
               Muscle (17)      name
               Equipment (26)   name: the 24 gazetteer items found in the data + "handle" and
                                "block", which only occur inside one-of groups (D35)
               EquipmentGroup (14) id = its options joined by "|", e.g. "bench|box" (D33)
    Edges      PRIMARY, SECONDARY     Exercise -> Muscle
               USES                   Exercise -> Equipment   required item, with the evidence
                                                              sentence when the item was added
               MAY_USE                Exercise -> Equipment   optional item, never excludes (D6)
               NEEDS_ONE_OF           Exercise -> EquipmentGroup, with the evidence sentence
               OPTION                 EquipmentGroup -> Equipment
               IS_A                   Equipment -> Equipment  none since D52 (was preacher bench -> bench,
                                                              smith machine -> machine, D36)
    "body only" and "other" are NOT equipment nodes (D34). Instead:
        bodyweight         True when the dataset field is "body only"
        equipment_unknown  True when we cannot check the exercise's equipment: its only
                           equipment is "other", or it has none at all and is not body only
                           (9 exercises). Queries leave these out under any constraint (D37).

Reads   data/processed/exercises_enriched.json   (must be dataset-v1: checked first)
Writes  data/graph/nodes_*.csv (4 files), data/graph/edges_*.csv (7 files)
Prints  the row count of every file and the graph fingerprint (graph-v3: frozen in check_graph.py)

Run from the project folder:  uv run python src/graph/build_graph.py
"""
__version__ = "5"

import csv
import hashlib
import json
import sys
from pathlib import Path

# Reuse the dataset-v1 check (one definition of the fingerprint, in src/dataset/freeze_check.py).
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "dataset"))
from freeze_check import FROZEN, fingerprint  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent))
from patterns import pattern  # noqa: E402  the movement pattern of an exercise (D47)

ENRICHED = Path("data/processed/exercises_enriched.json")  # dataset-v1 (input)
HEADS = Path("data/lexicon/delt_heads.csv")              # D61: the 106 hand-checked labels
OUT = Path("data/graph")  # folder of the 11 CSV files (output)

NOT_ITEMS = {"body only", "other"}                       # D34: not equipment nodes
# D52 replaces D36: users see a preacher bench and a smith machine as their own items, so "no bench"
# and "no machine" mean only those items. Kept as an empty list: future machine kinds (leg press IS_A
# machine, ...) would go here.
IS_A: list[tuple[str, str]] = []


def group_id(options) -> str:
    """The id of a one-of group: its options, sorted, joined by "|" (D33)."""
    # Example: ["box", "bench"] -> "bench|box" (sorted, so the same group always gets the same id)
    return "|".join(sorted(options))


def is_unknown(ex) -> bool:
    """D34: True when the exercise's equipment cannot be checked."""
    # Examples: required ["other"] -> True; required [] with field None -> True;
    # required [] with field "body only" (a push-up) -> False.
    required = set(ex["equipment_required"]) - {"body only"}
    if ex["equipment_one_of"]:
        return False                                      # a group is real equipment information
    if required == {"other"}:
        return True                                       # only "something not named"
    return not required and ex["equipment"] != "body only"   # nothing at all, and not bodyweight


def write(name: str, header: list[str], rows: list[list]) -> int:
    """Write one CSV file in data/graph/ and return its number of rows."""
    with (OUT / name).open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    return len(rows)


def main() -> None:
    """Check dataset-v1, build every node and edge row, write the 11 CSV files and print the graph fingerprint."""
    data = json.loads(ENRICHED.read_text(encoding="utf-8"))
    if fingerprint(data) != FROZEN["fingerprint"]:
        sys.exit("exercises_enriched.json is not dataset-v1: run src/dataset/freeze_check.py (D31).")
    OUT.mkdir(parents=True, exist_ok=True)

    with HEADS.open(encoding="utf-8", newline="") as f:
        heads = {r["id"]: r["delt_head"] for r in csv.DictReader(f)}  # exercise id -> front / side / rear / rotator / other
    shoulder_ids = {ex["id"] for ex in data if "shoulders" in ex["primaryMuscles"]}
    if set(heads) != shoulder_ids:
        sys.exit(f"{HEADS} must label exactly the {len(shoulder_ids)} shoulder exercises (D61).")
    # one list of CSV rows per file; the node sets are filled from the edges
    exercises, primary, secondary, uses, may_use, needs, = [], [], [], [], [], []
    muscles, equipment, groups = set(), set(), {}
    for ex in data:
        eid = ex["id"]
        # one Exercise row, in the column order of nodes_exercise.csv below
        exercises.append([eid, ex["name"], ex["level"], ex["force"] or "", ex["mechanic"] or "",
                          ex["category"], ex["equipment"] == "body only", is_unknown(ex),
                          " ".join(ex["instructions"]),
                          pattern(ex["name"], ex["instructions"], ex["primaryMuscles"])[0],
                          heads.get(eid, "")])
        for m in ex["primaryMuscles"]:
            primary.append([eid, m])
            muscles.add(m)
        for m in ex["secondaryMuscles"]:
            secondary.append([eid, m])
            muscles.add(m)
        evidence = ex["equipment_evidence"]  # item (or "a | b" group) -> the sentence that added it
        for item in ex["equipment_required"]:
            if item not in NOT_ITEMS:
                uses.append([eid, item, evidence.get(item, "")])   # "" = the dataset field value
                equipment.add(item)
        for item in ex["equipment_optional"]:
            if item not in NOT_ITEMS:
                may_use.append([eid, item])
                equipment.add(item)
        for options in ex["equipment_one_of"]:
            gid = group_id(options)
            groups[gid] = sorted(options)
            needs.append([eid, gid, evidence.get(" | ".join(sorted(options)), "")])
            equipment.update(options)
    for child, parent in IS_A:
        equipment.update((child, parent))

    option = [[gid, item] for gid, opts in sorted(groups.items()) for item in opts]  # one OPTION edge per item of every group
    counts = {  # file name -> rows written
        "nodes_exercise.csv": write("nodes_exercise.csv",
                                    ["id", "name", "level", "force", "mechanic", "category",
                                     "bodyweight", "equipment_unknown", "instructions", "pattern",
                                     "delt_head"],
                                    exercises),
        "nodes_muscle.csv": write("nodes_muscle.csv", ["name"], [[m] for m in sorted(muscles)]),
        "nodes_equipment.csv": write("nodes_equipment.csv", ["name"], [[e] for e in sorted(equipment)]),
        "nodes_group.csv": write("nodes_group.csv", ["id"], [[g] for g in sorted(groups)]),
        "edges_primary.csv": write("edges_primary.csv", ["exercise_id", "muscle"], primary),
        "edges_secondary.csv": write("edges_secondary.csv", ["exercise_id", "muscle"], secondary),
        "edges_uses.csv": write("edges_uses.csv", ["exercise_id", "equipment", "evidence"], uses),
        "edges_may_use.csv": write("edges_may_use.csv", ["exercise_id", "equipment"], may_use),
        "edges_needs_one_of.csv": write("edges_needs_one_of.csv",
                                        ["exercise_id", "group_id", "evidence"], needs),
        "edges_option.csv": write("edges_option.csv", ["group_id", "equipment"], option),
        "edges_is_a.csv": write("edges_is_a.csv", ["child", "parent"], [list(p) for p in IS_A]),
    }

    for name, n in counts.items():
        print(f"  {name:24s} {n:5d}")
    print(f"  equipment_unknown exercises: {sum(1 for row in exercises if row[7])}")  # row[7] is the equipment_unknown column
    # Graph fingerprint: SHA-256 of every file's rows in a fixed order (same idea as dataset-v1).
    canonical = json.dumps({name: (OUT / name).read_text(encoding="utf-8").splitlines()
                            for name in sorted(counts)}, ensure_ascii=False, separators=(",", ":"))
    print(f"graph fingerprint: {hashlib.sha256(canonical.encode('utf-8')).hexdigest()[:16]} -> {OUT}/")


if __name__ == "__main__":
    main()
