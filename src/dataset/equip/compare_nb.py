"""Rules vs a trained classifier for the role of each mention (D29).

Version 3 · 2026-12-28 · comments and docstrings added, no change in behaviour
Version 2 · 2026-12-18 · 95% confidence interval (Wilson) on accuracy; dev labels read from
                         eval/dev_mentions.csv (D30)
Version 1 · 2026-12-18 · first version

Question
    Would a supervised classifier have done better than the hand-written rules (rules.py)?
    The course alternative is Multinomial Naive Bayes on a bag of words (1D, S-TC 28-43).

Setup, fixed before looking at any result (no tuning on the test set)
    - Data: the hand labels, one row per mention, four classes
      (REQUIRED, ALTERNATIVE, OPTIONAL, NOT_NEEDED).
    - Input text of a mention: its sentence, lower-cased, with the mention itself replaced by
      the token "target" so the model knows WHICH item is being judged (a sentence can name
      several). Two views, both reported:
        sentence  the whole sentence
        window    the 6 words on each side of the target (closer words matter more)
    - Model: MultinomialNB, Laplace smoothing alpha = 1, unigram counts (CountVectorizer).
    - Two evaluations:
        A. train on dev (80 rows) -> test on test (60 rows)   same split as the rules
        B. leave-one-out on all 140 rows                       the best case for NB: it
                                                               trains on 139 rows each time
    - Compared with: the rules (rules.py v4, read from equipment_mentions_labelled.csv) and
      the all-REQUIRED baseline.
    - Metrics: accuracy (with its 95% Wilson interval) and macro-F1 (the mean F1 of the four roles, so rare roles count as
      much as REQUIRED).

Honest note
    The rules were written and revised while reading part of these labels (D19, D22, D25),
    so the comparison favours them; the fair rules figure is the held-out one in score_rules.py.

Reads   data/processed/equipment_mentions_labelled.csv, eval/dev_mentions.csv (dev),
        eval/test_mentions.csv (test)
Prints  one table: system x evaluation -> accuracy, macro-F1; then NB's confusion matrix (A).

Run from the project folder:  uv run python src/dataset/equip/compare_nb.py
"""
__version__ = "3"

import re
import sys
from pathlib import Path

import pandas as pd
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.naive_bayes import MultinomialNB

sys.path.insert(0, str(Path(__file__).parent))
from score_rules import ROLES, ci, macro_f1, match  # noqa: E402  same matching and metric as the rules

MENTIONS = Path("data/processed/equipment_mentions_labelled.csv")  # the rules' roles, to compare with NB
DEV = Path("eval/dev_mentions.csv")  # 80 hand-labelled mentions: NB's training data in evaluation A
TEST = Path("eval/test_mentions.csv")  # 60 hand-labelled mentions: the test data in evaluation A
WINDOW = 6   # words on each side of the target
ALPHA = 1.0  # Laplace smoothing, as in the course (add-one)


def mark_target(row) -> str:
    """The sentence, lower-cased, with the labelled mention replaced by the word 'target'."""
    # Example: "Lie on a flat bench with a dumbbell" (mention "bench") -> "lie on a flat  target  with a dumbbell"
    s, start, surface = str(row["sentence"]), int(row["start"]), str(row["surface"])
    return (s[:start] + " target " + s[start + len(surface):]).lower()


def window(text: str) -> str:
    """The WINDOW words on each side of 'target' (the token itself included)."""
    words = re.findall(r"[a-z0-9'-]+", text)  # simple word split; 'target' becomes one word
    i = words.index("target")  # position of the mention
    return " ".join(words[max(0, i - WINDOW): i + WINDOW + 1])


def views(df: pd.DataFrame) -> dict[str, list[str]]:
    """The two text views of every row: {"sentence": [...], "window": [...]}, in row order."""
    sentences = [mark_target(r) for _, r in df.iterrows()]
    return {"sentence": sentences, "window": [window(s) for s in sentences]}


def nb_predict(train_x, train_y, test_x) -> list[str]:
    """Fit a bag-of-words Multinomial NB on the training texts and label the test texts."""
    vec = CountVectorizer(token_pattern=r"[a-z0-9'-]+")  # bag of words: one count per word
    model = MultinomialNB(alpha=ALPHA).fit(vec.fit_transform(train_x), train_y)  # the vocabulary is learned on the training texts only
    return list(model.predict(vec.transform(test_x)))


def scores(gold, pred) -> str:
    """One result line: accuracy with its count and 95% interval, then macro-F1."""
    right = sum(g == p for g, p in zip(gold, pred))
    return (f"accuracy {right / len(gold):.3f} ({right:3d}/{len(gold)}, {ci(right, len(gold))})"
            f"   macro-F1 {macro_f1(gold, pred):.3f}")


def main() -> None:
    """Compare the rules, the all-REQUIRED baseline and Naive Bayes (two text views) in evaluations A and B."""
    dev, test = pd.read_csv(DEV), pd.read_csv(TEST)
    both = pd.concat([dev, test], ignore_index=True)  # all 140 rows: dev first, then test

    # Rules: the role rules.py gave to the same mention (same matching as score_rules.py).
    m = pd.read_csv(MENTIONS)
    by_sentence = {}
    for _, r in m.iterrows():
        by_sentence.setdefault((r["exercise_id"], int(r["sent_idx"])), []).append(r)
    rules = {i: match(r, by_sentence) for i, r in both.iterrows()}
    if any(v is None for v in rules.values()):
        raise SystemExit("Some hand-labelled rows match no mention: run score_rules.py first.")
    rules_test = [rules[len(dev) + i] for i in range(len(test))]  # test rows come after the dev rows in `both`
    rules_all = [rules[i] for i in range(len(both))]

    gold_test, gold_all = list(test["gold"]), list(both["gold"])
    v_dev, v_test, v_all = views(dev), views(test), views(both)

    print(f"labels: dev {len(dev)}, test {len(test)}; classes in dev: { {k: int(v) for k, v in dev['gold'].value_counts().items()} }")
    print("\nA. train on dev (80) -> evaluate on test (60)")
    print(f"  {'all REQUIRED (baseline)':26s} {scores(gold_test, ['REQUIRED'] * len(test))}")
    print(f"  {'rules (rules.py v4)':26s} {scores(gold_test, rules_test)}")
    nb_a = {}
    for name in ("sentence", "window"):
        nb_a[name] = nb_predict(v_dev[name], dev["gold"], v_test[name])
        print(f"  {'Naive Bayes, ' + name:26s} {scores(gold_test, nb_a[name])}")

    print("\nB. leave-one-out on all 140 (NB trains on 139 rows each time)")
    print(f"  {'all REQUIRED (baseline)':26s} {scores(gold_all, ['REQUIRED'] * len(both))}")
    print(f"  {'rules (rules.py v4)':26s} {scores(gold_all, rules_all)}")
    for name in ("sentence", "window"):
        x, y = v_all[name], list(both["gold"])
        # leave-one-out: train on every row except i, predict row i
        pred = [nb_predict(x[:i] + x[i + 1:], y[:i] + y[i + 1:], [x[i]])[0] for i in range(len(x))]
        print(f"  {'Naive Bayes, ' + name:26s} {scores(gold_all, pred)}")

    print("\nNaive Bayes (window, A): confusion on test (rows = gold, columns = NB)")
    print("  " + " " * 12 + "".join(f"{r[:8]:>10s}" for r in ROLES))
    for g in ROLES:
        print(f"  {g:12s}" + "".join(
            f"{sum(1 for a, b in zip(gold_test, nb_a['window']) if a == g and b == p):10d}" for p in ROLES))


if __name__ == "__main__":
    main()
