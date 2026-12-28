"""Step 5.4 - read the LLM answers back into the D48 format (D57, D58).

Version 4 · 2026-12-28 · comments and docstrings added, no change in behaviour
Version 3 · 2026-12-23 · also reads eval/llm_link_check_<set>_open.json (cards finished later)
Version 2 · 2026-12-23 · D59: system-4 names linked by llm_link (respects the equipment named);
                         hand-checked links in eval/llm_link_check_<set>.json override the automatic ones
Version 1 · 2026-12-22 · first version

Input   data/llm/prompts_<set>.jsonl (from build_prompts.py) and data/llm/answers_<set>.jsonl
        (from kaggle/generate.py)
Output  results/<set>/s4_gold.jsonl, s4_end2end.jsonl, s5_gold.jsonl, s5_end2end.jsonl
        (the same format as systems 1-3, so score_systems.py scores all five alike)
        data/llm/read_<set>.json   counts: parse failures, links by method, codes off the list
        data/llm/links_<set>.csv   every system-4 name, its automatic link (auto_id) and the final id
                                   after any hand verdict (id), for the
                                   hand check of a sample of links (D46, D57)

How an answer is read
    1. Parse: the JSON list in the text (code fences and text around it are ignored); if there is
       none, a fallback reads numbered or bulleted lines ("1. Name - reason"). An answer with no
       readable item counts as a parse failure and gets no suggestions (all 3 slots invalid, D48).
    2. Turn each item into an exercise id:
         system 4  the name goes through llm_link (D59): the M3 linker, but the linked exercise must
                   use the equipment the name mentions; otherwise "not in dataset" (id null, D46).
                   If eval/llm_link_check_<set>.json exists, every (name, id) pair checked by hand
                   there replaces the automatic link (D59, parts 2-3)
         system 5  the code (C1-C10) is looked up in that prompt's candidate list (D58);
                   a code that is not on the list is kept as an id that does not exist, so it
                   counts as invalid, and it is counted in read_<set>.json
    3. common.finish: no repeats, never the exercise to replace, at most 3 (D48). Nothing is ever
       filled in from another system (D58).

Run from the project folder:
    uv run python src/systems/read_answers.py               # dev set
"""
__version__ = "4"

import argparse
import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "systems"))
sys.path.insert(0, str(ROOT / "questions"))
from common import finish, questions, reading, write  # noqa: E402

LLM = Path("data/llm")  # prompts, answers, and the files this script writes
LINE = re.compile(r"^\s*(?:\d+[.)]|[-*•])\s*(?P<item>.+?)\s*$")       # "1. ...", "2) ...", "- ..."
CODE = re.compile(r"\bC\d{1,2}\b")  # a candidate code such as "C7"


def parse(text: str | None) -> tuple[list[dict], str]:
    """The items of one answer, and how they were read: "json", "lines" or "failed"."""
    # Examples: '[{"code": "C1", "reason": "..."}]' -> ([{...}], "json");
    # "1. Goblet Squat - uses a kettlebell" -> ([{"name": "Goblet Squat", "reason": "uses a kettlebell", ...}], "lines").
    if not text:
        return [], "failed"
    t = re.sub(r"```(?:json)?", "", text)  # drop Markdown code fences
    start, end = t.find("["), t.rfind("]")  # the outermost [...] in the text
    if start != -1 and end > start:
        try:
            items = json.loads(t[start:end + 1])
            if isinstance(items, list):
                items = [i for i in items if isinstance(i, dict)]
                if items:
                    return items, "json"
        except json.JSONDecodeError:
            pass
    # fallback: one item per numbered or bulleted line
    items = []
    for line in t.splitlines():
        m = LINE.match(line)
        if not m:
            continue
        item = m.group("item")
        code = CODE.search(item)
        name, reason = (re.split(r"\s*:\s+|\s+[-–—]\s+", item, maxsplit=1) + [""])[:2]  # "Name: reason" or "Name - reason"
        items.append({"code": code.group(0) if code else None, "name": name.strip("*\"' "),
                      "reason": reason.strip()})
    return (items, "lines") if items else ([], "failed")


def main() -> None:
    """Read every answer of the set, turn it into at most 3 exercise ids, and write the results and the link log."""
    from llm_link import link                          # D59: equipment-aware linker for LLM names
    from reader import normalise

    ap = argparse.ArgumentParser()
    ap.add_argument("--set", choices=["dev", "test"], default="dev")
    a = ap.parse_args()
    prompts = {}  # key ("q001|s5|gold") -> its prompt row
    with (LLM / f"prompts_{a.set}.jsonl").open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                p = json.loads(line)
                prompts[p["key"]] = p
    answers = {}  # key -> its answer row from Kaggle
    with (LLM / f"answers_{a.set}.jsonl").open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                r = json.loads(line)
                answers[r["key"]] = r                   # the last line wins if a key was re-run
    missing = sorted(set(prompts) - set(answers))  # prompts Kaggle has not answered
    if missing:
        sys.exit(f"{len(missing)} prompts have no answer yet (e.g. {missing[0]}): re-run kaggle/generate.py")

    checked = {}                                        # (normalised name, automatic id) -> hand verdict
    # the main check file, then any later page of unfinished cards (llm_link_check_<set>_open.json)
    for check_file in sorted(Path("eval").glob(f"llm_link_check_{a.set}*.json")):
        for row in json.loads(check_file.read_text(encoding="utf-8")):
            if row.get("done"):
                checked[(row["name_norm"], row["auto_id"] or "")] = row
    qs = {q["id"]: q for q in questions(a.set)}
    stats = Counter()  # what is written to read_<set>.json: parse results, link methods, codes off the list
    links = []  # one row per system-4 name, for links_<set>.csv
    out = {}                                            # (system, input) -> rows
    for key, p in prompts.items():
        q = qs[p["question_id"]]
        system, how = p["system"], p["input"]
        target = reading(q, "gold")["exercise_id"] if system == "s4" else None
        items, how_read = parse(answers[key].get("text"))
        stats[f"{system}.{how_read}"] += 1
        stats[f"{system}.hit_token_limit"] += bool(answers[key].get("hit_limit"))
        picks = []
        for item in items:
            reason = str(item.get("reason") or "").strip()
            if system == "s4":
                name = str(item.get("name") or "").strip()
                eid, method, score = link(name) if name else (None, "not found", 0.0)
                auto_id = eid or ""
                hand = checked.get((normalise(name), auto_id))
                if hand and hand["verdict"] != "right":
                    eid = hand.get("correct_id") or None   # "wrong": the right exercise, or not in dataset
                    method = "hand"
                stats[f"s4.link.{method}"] += 1
                links.append({"key": key, "name": name, "auto_id": auto_id, "id": eid or "", "method": method,
                              "score": score, "exercise_to_replace": target})
                picks.append((eid, reason))
            else:
                code = str(item.get("code") or "").strip().upper()
                eid = p["candidates"].get(code)
                if eid is None:
                    stats["s5.code_not_on_list"] += 1
                    eid = f"NOT_ON_LIST:{code or '?'}"
                picks.append((eid, reason))
        # the exercise to replace comes from the input the system had (gold or the reader's reading)
        r = reading(q, "gold" if system == "s4" or how == "gold" else "end2end")
        suggestions = finish(r["exercise_id"], picks)
        out.setdefault((system, how), []).append({"question_id": q["id"], "system": system,
                                                  "input": how, "suggestions": suggestions})
    for (system, how), rows in sorted(out.items()):
        rows.sort(key=lambda row: row["question_id"])
        path = write(rows, system, a.set, how)
        short = sum(len(row["suggestions"]) < 3 for row in rows)
        print(f"{system} · {how}: {len(rows)} questions -> {path} ({short} with fewer than 3 suggestions)")
    (LLM / f"read_{a.set}.json").write_text(json.dumps(dict(sorted(stats.items())), indent=1), encoding="utf-8")
    with (LLM / f"links_{a.set}.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["key", "exercise_to_replace", "name", "auto_id", "id", "method", "score"])
        w.writeheader()
        w.writerows(links)
    print(dict(sorted(stats.items())))


if __name__ == "__main__":
    main()
