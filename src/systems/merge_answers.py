"""Step 5.6 - put the re-run system-5 answers into the answers file (D61).

Version 1 · 2026-12-23 · first version (D61)

Why
    graph-v4 (D61) changes only the GraphRAG prompts: the deltoid head appears in the facts lines of
    shoulder questions. System 4 never sees the graph, so its answers stay; system 5 is re-run on Kaggle
    with prompts_<set>_s5.jsonl, which writes answers_<set>_s5.jsonl.
What it does
    1. keeps the old file once as answers_<set>_graph-v3.jsonl (never overwritten);
    2. replaces every system-5 line of answers_<set>.jsonl with the new one (same key);
    3. prints how many system-5 answers changed text, overall and for unchanged prompts (greedy decoding:
       an unchanged prompt should give the same text; a difference there is GPU batching noise, D57).
Run from the project folder, then read_answers.py and score_systems.py as usual:
    uv run python src/systems/merge_answers.py --set dev
"""
__version__ = "1"

import argparse
import json
import shutil
import sys
from pathlib import Path

LLM = Path("data/llm")


def load(path: Path) -> dict:
    with path.open(encoding="utf-8") as f:
        return {r["key"]: r for r in (json.loads(line) for line in f if line.strip())}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", choices=["dev", "test"], default="dev")
    a = ap.parse_args()
    main_file, new_file = LLM / f"answers_{a.set}.jsonl", LLM / f"answers_{a.set}_s5.jsonl"
    backup, old_prompts = LLM / f"answers_{a.set}_graph-v3.jsonl", LLM / f"prompts_{a.set}_graph-v3.jsonl"
    if not new_file.exists():
        sys.exit(f"{new_file} not found: download it from Kaggle first.")
    if not backup.exists():
        shutil.copy(main_file, backup)
        print(f"old answers kept as {backup}")
    answers, new = load(backup), load(new_file)
    if any(k.split("|")[1] != "s5" for k in new):
        sys.exit(f"{new_file} must contain system-5 answers only.")
    same_prompt = set()
    if old_prompts.exists():                     # which prompts did not change between graph-v3 and v4
        old_p, cur_p = load(old_prompts), load(LLM / f"prompts_{a.set}.jsonl")
        same_prompt = {k for k in new if k in old_p and old_p[k]["messages"] == cur_p[k]["messages"]}
    changed = [k for k in new if answers.get(k, {}).get("text") != new[k]["text"]]
    noise = [k for k in changed if k in same_prompt]
    answers.update(new)
    with main_file.open("w", encoding="utf-8") as f:
        for k in answers:                         # same order as before: updated keys keep their place
            f.write(json.dumps(answers[k], ensure_ascii=False) + "\n")
    print(f"{len(new)} system-5 answers merged into {main_file}; {len(changed)} changed text"
          + (f", of which {len(noise)} with an unchanged prompt: {noise}" if old_prompts.exists() else ""))


if __name__ == "__main__":
    main()
