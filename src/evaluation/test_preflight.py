"""Step 6.1 - check that everything is frozen before the ONE run on the test set (D64).

Version 2 · 2026-12-28 · comments and docstrings added, no change in behaviour
Version 1 · 2026-12-26 · first version (D64)

Why
    The 110 test questions are run once (D49). Before that run, this script proves that the inputs
    are exactly the ones described in the report, and that no test result exists yet, so the numbers
    cannot have been tuned on the test set (0A.8).

What it checks (it stops at the first failure)
    1. dataset-v1   fingerprint 896b040559184be0 (D31)
    2. graph-v4     fingerprint 322072add9423fa1 (D61) of the CSV files in data/graph/
    3. questions    data/questions/questions_v1.jsonl: SHA-256 941ac19f... (line endings normalised, so a
                    Windows checkout with CRLF gives the same hash), 110 questions, groups 30/30/30/20
    4. no results   results/test/ holds no system output yet (s*_*.jsonl)
    It then writes results/test/RUN.md with the date, the git commit and the three fingerprints:
    the record of when the test set was run.

Run from the project folder:
    uv run python src/evaluation/test_preflight.py
"""
__version__ = "2"

import hashlib
import json
import subprocess
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "dataset"))
sys.path.insert(0, str(ROOT / "graph"))
from freeze_check import fingerprint  # noqa: E402  (D31)
from check_graph import graph_fingerprint  # noqa: E402  (D38, graph-v4 since D61)

DATASET_V1 = "896b040559184be0"  # frozen fingerprints and the test file's SHA-256 (D31, D61, D45)
GRAPH_V4 = "322072add9423fa1"
QUESTIONS = Path("data/questions/questions_v1.jsonl")
QUESTIONS_SHA = "941ac19f845d7db85924ebea9f6924b59c3f12b2a3d1e149df308a75c75cd1ee"
GROUPS = {"1": 30, "2": 30, "3": 30, "only": 20}  # questions per group in the test set
OUT = Path("results/test")  # must still be empty of system results


def fail(msg: str) -> None:
    """Stop the script with a STOP message (exit code 1)."""
    sys.exit(f"STOP: {msg}")


def main() -> None:
    """Run the four pre-flight checks, then write results/test/RUN.md with the commit and the fingerprints."""
    data = json.loads(Path("data/processed/exercises_enriched.json").read_text(encoding="utf-8"))
    fp = fingerprint(data)
    if fp != DATASET_V1:
        fail(f"dataset fingerprint {fp}, expected dataset-v1 {DATASET_V1}")
    print(f"ok   dataset-v1  {fp}")

    gfp = graph_fingerprint()
    if gfp != GRAPH_V4:
        fail(f"graph fingerprint {gfp}, expected graph-v4 {GRAPH_V4}: run src/graph/build_graph.py")
    print(f"ok   graph-v4    {gfp}")

    raw = QUESTIONS.read_bytes().replace(b"\r\n", b"\n")  # Windows line endings made Unix, so the SHA is the same on every PC
    sha = hashlib.sha256(raw).hexdigest()
    if sha != QUESTIONS_SHA:
        fail(f"questions_v1.jsonl SHA-256 {sha[:8]}..., expected {QUESTIONS_SHA[:8]}...")
    qs = [json.loads(line) for line in raw.decode("utf-8").splitlines() if line.strip()]
    groups = Counter(q["group"] for q in qs)
    if len(qs) != 110 or dict(groups) != GROUPS:
        fail(f"{len(qs)} questions, groups {dict(groups)}; expected 110, {GROUPS}")
    print(f"ok   questions   {sha[:8]}... · 110 questions · groups {dict(groups)}")

    done = sorted(OUT.glob("s*_*.jsonl"))
    if done:
        fail(f"results/test already holds {len(done)} system file(s): the test set has been run already")
    print("ok   results/test holds no system output yet")

    try:
        # the current git commit, written into RUN.md ("unknown" if git is not available)
        commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True,
                                check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        commit = "unknown"
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "RUN.md").write_text(
        "# The test-set run (D64)\n\n"
        f"Pre-flight passed on {datetime.now():%Y-%m-%d %H:%M} at git commit `{commit}`.\n\n"
        f"- dataset-v1 `{fp}`\n- graph-v4 `{gfp}`\n- questions_v1.jsonl `{sha[:16]}`, 110 questions\n\n"
        "The systems are run once on these inputs; nothing is changed after seeing the results (D49).\n",
        encoding="utf-8")
    print(f"-> {OUT / 'RUN.md'}: everything is frozen, the test set can be run")


if __name__ == "__main__":
    main()
