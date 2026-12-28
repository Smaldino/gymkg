"""Step 4.4 - exercise vectors for system 2 (D51), reused later by system 3's tie-breaker (D52).

Version 2 · 2026-12-28 · comments and docstrings added, no change in behaviour
Version 1 · 2026-12-20 · first version

What it does
    Turns every exercise of graph-v2 into a vector with a sentence-embedding model (2A, 2C):
    text = name + ". " + all instructions (D51 choice 1). Vectors are normalised, so the dot
    product of two of them is their cosine similarity.

Cache: data/embeddings/exercises_minilm.npy (+ the ids, in the same order). It is rebuilt when the
exercise file changes (its SHA-256 is stored next to it), and is not kept in git (.gitignore):
anyone can rebuild it in about half a minute on a CPU.
"""
__version__ = "2"

import csv
import hashlib
import json
from pathlib import Path

import numpy as np

MODEL = "sentence-transformers/all-MiniLM-L6-v2"   # D51 choice 3: same model as the M3 reader
EXERCISES = Path("data/graph/nodes_exercise.csv")  # the exercise texts (from the graph files)
CACHE = Path("data/embeddings/exercises_minilm.npy")  # the 622 x 384 vectors
META = CACHE.with_suffix(".json")  # model name, SHA-256 of the exercise file, ids in row order

_model = None  # loaded on first use only


def model():
    """The sentence-embedding model, loaded once (the import is here so that using the cache needs no model)."""
    global _model
    if _model is None:
        from sentence_transformers import SentenceTransformer
        _model = SentenceTransformer(MODEL)
    return _model


def text(row: dict) -> str:
    """The description that is embedded: name + all instructions."""
    return f"{row['name']}. {row['instructions']}".strip()


def exercise_vectors() -> tuple[list[str], np.ndarray]:
    """(ids, matrix 622 x 384), one normalised row per exercise, from the cache when it is current."""
    digest = hashlib.sha256(EXERCISES.read_bytes()).hexdigest()  # changes whenever the exercise file changes
    if CACHE.exists() and META.exists():
        meta = json.loads(META.read_text(encoding="utf-8"))
        if meta.get("sha256") == digest and meta.get("model") == MODEL:
            return meta["ids"], np.load(CACHE)
    with EXERCISES.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    ids = [r["id"] for r in rows]
    vecs = model().encode([text(r) for r in rows], batch_size=64, normalize_embeddings=True,
                          show_progress_bar=False).astype(np.float32)
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    # save the vectors and what they were made from, for the next run
    np.save(CACHE, vecs)
    META.write_text(json.dumps({"model": MODEL, "sha256": digest, "ids": ids}), encoding="utf-8")
    return ids, vecs
