"""Step 4.6 - score the systems' answers by rule in the graph (D46, D55).

Version 5 · 2026-12-28 · comments and docstrings added, no change in behaviour
Version 4 · 2026-12-27 · McNemar headings say "official, test set" on --set test, "dry run on dev" only on dev (D64)
Version 3 · 2026-12-23 · graph-v4; descriptive "same delt head" on the shoulder questions (D61)
Version 2 · 2026-12-23 · adds the McNemar pair s5 vs s4 (D59)
Version 1 · 2026-12-20 · first version (systems 1-3 on the dev set; D55)

What it checks, for every suggestion (D46), on graph-v4
    exists       the id is an exercise of the dataset (an LLM's names are linked first, in M5)
    violates     it breaks the D37 rule for the question's missing items
                 (for "only X" the missing items are all the others: it needs anything else)
    same muscle  it shares a primary muscle with the exercise to replace
    valid        exists, does not violate, same muscle, and is not the exercise itself (D48)
    Fewer than 3 suggestions: each missing one counts as invalid (D48).

Metrics, per group (1, 2, 3 missing items, only X) and overall, with 95% Wilson intervals
    violation rate     questions with at least one violating suggestion (the core result)
    valid@3            share of the 3 slots that hold a valid suggestion (slots of one question
                       are not independent, so its interval is only indicative)
    not in dataset     share of suggestions that do not exist
    same pattern       descriptive only (D55): system 3 ranks by the pattern, so this is NOT a
                       quality measure; quality is judged by people in M6 (D41)
    same delt head     descriptive only (D61), on the shoulder questions: share of suggestions with the
                       deltoid head of the exercise to replace (front / side / rear / rotator; "other"
                       targets are left out, as they have no clear head)
Paired comparison: exact McNemar test on "question has a violation", system 3 against each other
system, and system 5 against system 4 (same LLM with and without the graph). On the 30 dev questions this is a dry run (D55); the real test is in M6, on the test set.

Run from the project folder:
    uv run python src/evaluation/score_systems.py               # dev set, every results file
    uv run python src/evaluation/score_systems.py --set test    # M6 only
Reads   results/<set>/<system>_<input>.jsonl, the question set, graph-v4 (data/graph/)
Writes  results/<set>/scores.md
"""
__version__ = "5"

import argparse
import json
import sys
from math import comb
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "systems"))
sys.path.insert(0, str(ROOT / "dataset" / "equip"))
from common import K, graph, questions  # noqa: E402
from score_rules import wilson  # noqa: E402  the same 95% interval used since M1

GROUPS = ["1", "2", "3", "only"]  # question groups: 1, 2, 3 missing items, and "only X"


def judge(q: dict, suggestions: list[dict]) -> dict:
    """The D46 checks for one answer."""
    # Example: q001 (Concentration Curls, no dumbbell), suggestions [Hammer Curls, Cable Curl, Barbell Curl]
    # -> violates True (Hammer Curls needs a dumbbell), valid 2, same_pattern 3, n 3.
    g, t = graph(), q["exercise_id"]
    out = {"violates": False, "valid": 0, "missing_slots": max(0, K - len(suggestions)),
           "not_in_dataset": 0, "same_pattern": 0, "n": len(suggestions), "same_head": 0,
           "head_target": g.ex.get(t, {}).get("delt_head", "") not in ("", "other")}
    for s in suggestions[:K]:
        x = s["id"]
        if x not in g.ex:
            out["not_in_dataset"] += 1
            continue
        bad = not g.allowed(x, q["missing"])  # the D37 rule with the GOLD missing items
        out["violates"] |= bad
        same_muscle = bool(g.primary[x] & g.primary[t])
        out["valid"] += (not bad) and same_muscle and x != t
        out["same_pattern"] += g.ex[x]["pattern"] == g.ex[t]["pattern"]
        out["same_head"] += out["head_target"] and g.ex[x].get("delt_head") == g.ex[t]["delt_head"]
    return out


def mcnemar(a: list[bool], b: list[bool]) -> tuple[int, int, float]:
    """Exact two-sided McNemar test on paired yes/no outcomes: (b, c, p)."""
    only_a = sum(x and not y for x, y in zip(a, b))
    only_b = sum(y and not x for x, y in zip(a, b))
    n, k = only_a + only_b, min(only_a, only_b)
    p = 1.0 if n == 0 else min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n)
    return only_a, only_b, p


def pct(k: int, n: int) -> str:
    """A proportion with its 95% Wilson interval, e.g. pct(55, 110) -> "55/110 = 0.50 [0.41–0.59]"."""
    lo, hi = wilson(k, n)
    return f"{k}/{n} = {k / n:.2f} [{lo:.2f}–{hi:.2f}]" if n else "–"


def main() -> None:
    """Judge every results file of the set and write results/<set>/scores.md (also printed)."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", choices=["dev", "test"], default="dev")
    a = ap.parse_args()
    qs = {q["id"]: q for q in questions(a.set)}
    folder = Path("results") / a.set
    tag = "dry run on dev" if a.set == "dev" else "official, test set"   # D64
    files = sorted(p for p in folder.glob("s*_*.jsonl"))
    if not files:
        sys.exit(f"no results in {folder}: run the systems first")

    judged = {}                                    # (system, input) -> {question id: judgement}
    for path in files:
        system, how = path.stem.split("_", 1)  # "s4_end2end" -> ("s4", "end2end")
        rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
        judged[(system, how)] = {r["question_id"]: judge(qs[r["question_id"]], r["suggestions"]) for r in rows}

    lines = [f"# Scores · {a.set} set · graph-v4", "",
             f"{len(qs)} questions; {K} suggestions each; 95% Wilson intervals. Generated by "
             "`src/evaluation/score_systems.py` (D46, D55).", ""]
    for how in ("gold", "end2end"):
        keys = [k for k in sorted(judged) if k[1] == how]
        if not keys:
            continue
        lines += [f"## Input: {how}", "", "### Violation rate (questions with ≥ 1 suggestion breaking a constraint)", "",
                  "| system | " + " | ".join(f"{g} missing" if g != "only" else "only X" for g in GROUPS) + " | all |",
                  "| --- |" + " --- |" * (len(GROUPS) + 1)]
        for k in keys:
            cells = []
            for grp in GROUPS + ["all"]:
                ids = [i for i in qs if grp == "all" or qs[i]["group"] == grp]
                cells.append(pct(sum(judged[k][i]["violates"] for i in ids), len(ids)))
            lines.append(f"| {k[0]} | " + " | ".join(cells) + " |")
        lines += ["", "### valid@3, not in dataset, same pattern (all questions)", "",
                  "| system | valid@3 | not in dataset | same pattern (descriptive) | missing slots |",
                  "| --- | --- | --- | --- | --- |"]
        for k in keys:
            j = judged[k].values()
            slots = K * len(qs)  # 3 slots per question
            lines.append(f"| {k[0]} | {pct(sum(x['valid'] for x in j), slots)} | "
                         f"{pct(sum(x['not_in_dataset'] for x in j), slots)} | "
                         f"{pct(sum(x['same_pattern'] for x in j), slots)} | {sum(x['missing_slots'] for x in j)} |")
        heads = [i for i in qs if any(judged[k][i]["head_target"] for k in keys)]  # shoulder questions whose exercise has a clear head
        if heads:
            lines += ["", f"### Same deltoid head (descriptive, D61; the {len(heads)} shoulder questions with a clear head)",
                      "", "| system | same head |", "| --- | --- |"]
            for k in keys:
                lines.append(f"| {k[0]} | {pct(sum(judged[k][i]['same_head'] for i in heads), K * len(heads))} |")
        ref = ("s3", how)
        if ref in judged:
            lines += ["", f"### McNemar, system 3 vs each other system (violation yes/no; {tag})", "",
                      "| pair | only s3 violates | only other violates | exact p |", "| --- | --- | --- | --- |"]
            order = sorted(qs)
            for k in keys:
                if k == ref:
                    continue
                b, c, p = mcnemar([judged[ref][i]["violates"] for i in order],
                                  [judged[k][i]["violates"] for i in order])
                lines.append(f"| s3 vs {k[0]} | {b} | {c} | {p:.2g} |")
        # the comparison the project is about: the same LLM with the graph (s5) vs alone (s4)
        if ("s4", how) in judged and ("s5", how) in judged:
            order = sorted(qs)
            b, c, p = mcnemar([judged[("s5", how)][i]["violates"] for i in order],
                              [judged[("s4", how)][i]["violates"] for i in order])
            lines += ["", f"### McNemar, system 5 (GraphRAG) vs system 4 (LLM alone) ({tag})", "",
                      "| pair | only s5 violates | only s4 violates | exact p |", "| --- | --- | --- | --- |",
                      f"| s5 vs s4 | {b} | {c} | {p:.2g} |"]
        lines.append("")
    out = folder / "scores.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    print(f"-> {out}")


if __name__ == "__main__":
    main()
