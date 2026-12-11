# eval/archive — earlier versions of the hand labels (never edit)

The working label files are `eval/test_mentions.csv` (test, 60) and `eval/gold_mentions.csv`
(dev, 80): version 4, one label column `gold` (decision log D25).

| File | What it is |
| --- | --- |
| `test_mentions_v3.csv`, `gold_mentions_v3.csv` | label files version 3 (D19): mention ids of extract.py v2 |
| `labels_v4_changes.json` | v3 -> v4: old and new mention id, old and new item and label, source of each final label (D25) |
| `test_mentions_history.json`, `gold_mentions_history.json` | every pass up to version 3: Claude's labels (gold_v2), your first and second pass, decisions, linking notes (D19) |
| `test_mentions.csv`, `gold_mentions.csv` | version 2: columns gold (v1) and gold_v2, written by Claude (D13) |
| `test_mentions_fabbro.csv`, `gold_mentions_fabbro.csv` | identical copies of the two version 2 files above |
| `test_mentions_fabbro (1).json`, `gold_mentions_fabbro (1).json` | your first labelling pass in the raw file (my_label not quoted; the first 20 dev rows were not blind) |
| `exercise_equipment_mentions.json` | the version 2 dev file (80 rows) as JSON |
