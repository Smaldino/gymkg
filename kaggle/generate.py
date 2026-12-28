"""Step 5.3 - generate the LLM answers on Kaggle (D56, D57, D58). Paste this file into ONE notebook cell.

Version 3 · 2026-12-28 · comments and docstrings added, no change in behaviour
Version 2 · 2026-12-26 · SET_NAME at the top: with several prompts files attached it uses the one named, never the first found (D64)
Version 1 · 2026-12-22 · first version

What it does
    Reads prompts_<set>.jsonl (built on the PC by src/systems/build_prompts.py), runs Qwen3-8B on
    every prompt and writes answers_<set>.jsonl: one line per prompt, with the raw text the model
    wrote. Nothing else happens here: parsing, linking and scoring are done back on the PC.

Kaggle settings (right-hand panel, before running)
    Accelerator: GPU T4 x2 · Internet: On · Add Input: your private dataset with prompts_<set>.jsonl
    (the account must be phone-verified for GPUs and Internet)

Fixed choices
    model     Qwen/Qwen3-8B, pinned to revision b968826d9c46dd6066d109eabc6255188de91218 (D56)
    thinking  off: enable_thinking=False in the chat template (hard switch, no <think> block)
    decoding  greedy (do_sample=False), at most 300 new tokens (D57): the same prompt always
              gives the same answer
    precision float16 across the two T4s (device_map="auto"; T4s have no fast bfloat16)

Safe to re-run: answers already in the output file are kept and skipped, so a session that
stops halfway can simply be started again.
Output: /kaggle/working/answers_<set>.jsonl  -> download it and put it in data/llm/ in the repo.
"""
__version__ = "3"

import glob
import json
import os
import platform
import time

import torch
import transformers
from transformers import AutoModelForCausalLM, AutoTokenizer

MODEL = "Qwen/Qwen3-8B"
REVISION = "b968826d9c46dd6066d109eabc6255188de91218"      # D56: never "main"
MAX_NEW_TOKENS = 300                                          # D57
BATCH = 8                                                     # prompts per forward pass

# ---- 1. find the prompts file in the attached Kaggle dataset ---------------------------------
SET_NAME = "test"                                             # D64: "test" for M6 ("dev", "dev_s5" before)
found = sorted(glob.glob(f"/kaggle/input/**/prompts_{SET_NAME}.jsonl", recursive=True))
assert len(found) == 1, f"Expected one prompts_{SET_NAME}.jsonl in the attached dataset, found {found}."
PROMPTS = found[0]
OUT = f"/kaggle/working/answers_{SET_NAME}.jsonl"
print("prompts:", PROMPTS, "->", OUT)

v = tuple(int(p) for p in transformers.__version__.split(".")[:2])  # e.g. "5.20.2" -> (5, 20)
assert v >= (4, 51), f"transformers {transformers.__version__} is too old for Qwen3: pip install -U transformers"
assert torch.cuda.is_available(), "No GPU: set Accelerator to GPU T4 x2."

with open(PROMPTS, encoding="utf-8") as f:
    prompts = [json.loads(line) for line in f if line.strip()]
done = set()  # keys already answered in an earlier, interrupted session
if os.path.exists(OUT):                                      # resume a stopped session
    with open(OUT, encoding="utf-8") as f:
        done = {json.loads(line)["key"] for line in f if line.strip()}
todo = [p for p in prompts if p["key"] not in done and p.get("messages")]  # prompts still to answer
skipped = [p for p in prompts if p["key"] not in done and not p.get("messages")]  # prompts with no messages (reader found no exercise)
print(f"{len(prompts)} prompts · {len(done)} already answered · {len(todo)} to do · {len(skipped)} with no prompt")

# ---- 2. load the model once ---------------------------------------------------------------------
tok = AutoTokenizer.from_pretrained(MODEL, revision=REVISION)
tok.padding_side = "left"                                    # needed for batched generation
if tok.pad_token is None:
    tok.pad_token = tok.eos_token
model = AutoModelForCausalLM.from_pretrained(MODEL, revision=REVISION, torch_dtype=torch.float16,
                                             device_map="auto")
model.eval()
# the exact setup, stored on every answer line so the run can be described in the report
meta = {"model": MODEL, "revision": REVISION, "decoding": "greedy", "max_new_tokens": MAX_NEW_TOKENS,
        "thinking": False, "dtype": "float16", "transformers": transformers.__version__,
        "torch": torch.__version__, "python": platform.python_version(),
        "gpus": [torch.cuda.get_device_name(i) for i in range(torch.cuda.device_count())]}
print(meta)

# ---- 3. generate, batch by batch, appending each answer as soon as it exists -------------------
with open(OUT, "a", encoding="utf-8") as out:
    for p in skipped:                                        # keep one line per prompt, always
        out.write(json.dumps({"key": p["key"], "text": None, "note": p.get("note", "no prompt"),
                              **meta}, ensure_ascii=False) + "\n")
    start = time.time()
    for i in range(0, len(todo), BATCH):
        batch = todo[i:i + BATCH]
        texts = [tok.apply_chat_template(p["messages"], tokenize=False, add_generation_prompt=True,  # each chat turned into Qwen's prompt text
                                         enable_thinking=False) for p in batch]
        enc = tok(texts, return_tensors="pt", padding=True).to(model.device)  # token ids of the batch, padded on the left
        with torch.no_grad():
            gen = model.generate(**enc, max_new_tokens=MAX_NEW_TOKENS, do_sample=False,
                                 temperature=None, top_p=None, top_k=None,
                                 pad_token_id=tok.pad_token_id)
        new = gen[:, enc["input_ids"].shape[1]:]             # only the tokens the model wrote
        for p, ids in zip(batch, new):
            text = tok.decode(ids, skip_special_tokens=True).strip()
            n = int((ids != tok.pad_token_id).sum())  # tokens actually written (padding not counted)
            out.write(json.dumps({"key": p["key"], "text": text, "new_tokens": n,
                                  "hit_limit": n >= MAX_NEW_TOKENS, **meta}, ensure_ascii=False) + "\n")
        out.flush()
        print(f"{min(i + BATCH, len(todo))}/{len(todo)} · {time.time() - start:.0f}s")

print("done ->", OUT)
