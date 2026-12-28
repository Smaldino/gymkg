"""Step 6.0 - descriptive statistics of the instruction corpus, for the Data section (D62).

Version 2 · 2026-12-28 · comments and docstrings added, no change in behaviour
Version 1 · 2026-12-26 · first version (D62)

What it measures, on the instructions of the 622 exercises of dataset-v1 (course 1B, LAB1, LAB4)
    size        exercises, sentences, tokens, types, type/token ratio, hapax legomena
    frequency   the 20 most frequent words, with and without stop words (NLTK FreqDist)
    Zipf        frequency x rank stays roughly constant; slope of log f vs log rank (least squares)
    Heaps       vocabulary V grows as K * N^beta with the number of tokens N; K and beta fitted
    bigrams     collocations ranked by PMI and by log-likelihood ratio, frequency >= 5
                (NLTK BigramCollocationFinder, as in LAB1)
    equipment   how often each equipment item is mentioned (M1 mentions): the long tail

How the text is cut
    sentences   the same rule as the M1 extractor: a ".", "!" or "?" followed by a space
    tokens      nltk.regexp_tokenize, lower-cased words with inner hyphens or apostrophes
                ("pull-up", "don't"); numbers and punctuation are left out (LAB4: regex tokenizer)
    stop words  scikit-learn's English list (already a dependency; no NLTK data download needed)

Run from the project folder (after: uv add nltk matplotlib):
    uv run python src/dataset/corpus_stats.py
Reads   data/processed/exercises_enriched.json (checked to be dataset-v1),
        data/processed/equipment_mentions_labelled.csv
Writes  results/corpus/corpus_stats.md and results/corpus/zipf_heaps.png
"""
__version__ = "2"

import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

import nltk
import numpy as np
from nltk.collocations import BigramAssocMeasures, BigramCollocationFinder
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

sys.path.insert(0, str(Path(__file__).resolve().parent))
from freeze_check import fingerprint  # noqa: E402  the dataset-v1 fingerprint (D31)

DATA = Path("data/processed/exercises_enriched.json")  # dataset-v1: the instructions are read from here
MENTIONS = Path("data/processed/equipment_mentions_labelled.csv")  # the M1 equipment mentions, for the equipment counts
OUT = Path("results/corpus")  # folder of the report and the figure
DATASET_V1 = "896b040559184be0"  # must match freeze_check.FROZEN
SENT = re.compile(r"(?<=[.!?])\s+")             # the M1 sentence rule (extract.py)
TOKEN = r"[a-z]+(?:[-'][a-z]+)*"                # words, with inner hyphens or apostrophes
MIN_BIGRAM = 5                                  # collocations seen at least 5 times


def fit_line(x, y) -> tuple[float, float]:
    """Least-squares line y = a + b x; returns (a, b)."""
    # Example: x = [0, 1, 2], y = [1, 3, 5] -> (a, b) = (1.0, 2.0). polyfit returns the slope first.
    b, a = np.polyfit(x, y, 1)
    return float(a), float(b)


def main() -> None:
    """Compute the corpus statistics of D62 and write results/corpus/corpus_stats.md and zipf_heaps.png."""
    data = json.loads(DATA.read_text(encoding="utf-8"))
    if fingerprint(data) != DATASET_V1:
        sys.exit("the dataset is not dataset-v1: run src/dataset/freeze_check.py")

    sentences, tokens, per_exercise = [], [], []  # all sentences, all tokens, tokens per exercise
    for ex in data:
        sents = [s for ins in ex["instructions"] for s in SENT.split(ins) if s.strip()]
        toks = nltk.regexp_tokenize(" ".join(ex["instructions"]).lower(), TOKEN)
        sentences += sents
        tokens += toks
        per_exercise.append(len(toks))

    fd = nltk.FreqDist(tokens)  # word -> count over the whole corpus
    n_tokens, n_types = len(tokens), len(fd)
    hapax = fd.hapaxes()  # words seen exactly once
    content = nltk.FreqDist(t for t in tokens if t not in ENGLISH_STOP_WORDS and len(t) > 1)  # the same counts without stop words and one-letter words

    # Zipf: log f = a - s log r, fitted on the top 100 and 500 ranks and on all ranks (the tail of a
    # small, closed vocabulary falls faster than Zipf's line, so the three slopes are reported)
    freqs = np.array(sorted(fd.values(), reverse=True), dtype=float)  # frequencies from the most to the least frequent word
    ranks = np.arange(1, len(freqs) + 1)  # rank 1 = the most frequent word
    fits = {k: fit_line(np.log10(ranks[:k]), np.log10(freqs[:k])) for k in (100, 500, len(freqs))}  # k -> (intercept, slope) on the top k ranks
    slopes = {k: b for k, (_, b) in fits.items()}
    zipf_a, zipf_slope = fits[500]  # the line drawn in the figure

    # Heaps: V(N) along the corpus, in the dataset's order; fit log V = log K + beta log N
    seen, curve = set(), []  # types seen so far; (N, V) points every 200 tokens
    for i, t in enumerate(tokens, 1):
        seen.add(t)
        if i % 200 == 0 or i == n_tokens:
            curve.append((i, len(seen)))
    hn, hv = np.array(curve, dtype=float).T  # N values and V values as two arrays
    log_k, beta = fit_line(np.log10(hn), np.log10(hv))  # V = 10**log_k * N**beta

    # collocations (LAB1): bigrams seen at least MIN_BIGRAM times, no stop word on either side
    finder = BigramCollocationFinder.from_words(tokens)
    finder.apply_freq_filter(MIN_BIGRAM)
    finder.apply_word_filter(lambda w: w in ENGLISH_STOP_WORDS or len(w) < 2)
    m = BigramAssocMeasures()  # the association scores: PMI and log-likelihood ratio
    by_pmi = finder.score_ngrams(m.pmi)[:15]
    by_llr = finder.score_ngrams(m.likelihood_ratio)[:15]
    bigram_count = finder.ngram_fd  # bigram -> count, printed next to each score

    # equipment mentions of the 622 kept exercises (M1)
    kept = {ex["id"] for ex in data}
    with MENTIONS.open(encoding="utf-8", newline="") as f:
        eq = Counter(r["label"] for r in csv.DictReader(f) if r["exercise_id"] in kept)

    # ---- figure: Zipf (log-log rank / frequency) and Heaps (V vs N)
    OUT.mkdir(parents=True, exist_ok=True)
    # imported here, not at the top: only this part needs it, and "Agg" draws without a screen
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(9, 3.6))
    a1.loglog(ranks, freqs, ".", ms=3)
    a1.loglog(ranks[:500], 10 ** zipf_a * ranks[:500] ** zipf_slope, "-", lw=1)
    a1.set_xlabel("rank"), a1.set_ylabel("frequency"), a1.set_title(f"Zipf: slope {zipf_slope:.2f} (top 500 ranks)")
    a2.plot(hn, hv, "-", lw=1.5)
    a2.plot(hn, 10 ** log_k * hn ** beta, "--", lw=1)
    a2.set_xlabel("tokens N"), a2.set_ylabel("types V"), a2.set_title(f"Heaps: V = {10 ** log_k:.1f} N^{beta:.2f}")
    fig.tight_layout()
    fig.savefig(OUT / "zipf_heaps.png", dpi=150)

    # ---- report
    def row(words):
        """[("the", 5), ("bar", 3)] -> "the 5 · bar 3"."""
        return " · ".join(f"{w} {c}" for w, c in words)

    top_eq = eq.most_common()
    lines = [
        "# The instruction corpus · dataset-v1", "",
        "Generated by `src/dataset/corpus_stats.py` (D62).", "",
        "## Size", "",
        "| measure | value |", "| --- | --- |",
        f"| exercises | {len(data)} |",
        f"| sentences | {len(sentences)} ({len(sentences) / len(data):.1f} per exercise) |",
        f"| tokens N | {n_tokens} (mean {np.mean(per_exercise):.0f}, median {np.median(per_exercise):.0f} per exercise) |",
        f"| types V | {n_types} |",
        f"| type/token ratio | {n_types / n_tokens:.3f} |",
        f"| hapax legomena | {len(hapax)} ({len(hapax) / n_types:.0%} of the types) |",
        f"| tokens per sentence | {n_tokens / len(sentences):.1f} |", "",
        "## Most frequent words", "",
        f"- all words: {row(fd.most_common(20))}",
        f"- without stop words: {row(content.most_common(20))}",
        f"- the 10 most frequent words cover {sum(c for _, c in fd.most_common(10)) / n_tokens:.0%} of the tokens; "
        f"the 100 most frequent cover {sum(c for _, c in fd.most_common(100)) / n_tokens:.0%}", "",
        "## Zipf and Heaps", "",
        "- Zipf: slope of log frequency vs log rank (Zipf's law predicts about -1): " + " · ".join(
            (f"top {k} ranks" if k != len(freqs) else "all ranks") + f" **{s:.2f}**" for k, s in slopes.items()),
        "- rank x frequency for the top 10: " + " · ".join(
            f"{w} {r * c}" for r, (w, c) in enumerate(fd.most_common(10), 1)),
        f"- Heaps: V = {10 ** log_k:.1f} x N^**{beta:.2f}** (typical beta 0.4-0.6 for general English)",
        "- figure: `results/corpus/zipf_heaps.png`", "",
        f"## Collocations (bigrams seen at least {MIN_BIGRAM} times, no stop words)", "",
        "| by PMI | count | by log-likelihood ratio | count |", "| --- | --- | --- | --- |",
    ]
    for (b1, _), (b2, _) in zip(by_pmi, by_llr):
        lines.append(f"| {' '.join(b1)} | {bigram_count[b1]} | {' '.join(b2)} | {bigram_count[b2]} |")
    lines += ["", "## Equipment mentions (M1, 622 kept exercises)", "",
              f"- {sum(eq.values())} mentions of {len(eq)} items; the top 3 ({', '.join(k for k, _ in top_eq[:3])}) "
              f"make {sum(c for _, c in top_eq[:3]) / sum(eq.values()):.0%} of them",
              f"- all items: {row(top_eq)}", ""]
    (OUT / "corpus_stats.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines))
    print(f"-> {OUT / 'corpus_stats.md'}, {OUT / 'zipf_heaps.png'}")


if __name__ == "__main__":
    main()
