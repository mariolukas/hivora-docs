# Training data

`train.de.jsonl`: one row per line, `{"text": ..., "id": ...}`; `id` is a knowledge-base entry id
or `unbekannt` for questions the bot cannot answer. It is `streng.de.jsonl` (round 2) followed by
`runde1.de.jsonl` (round 1), deduplicated after `normalize()`, minus negatives that are too close
to a test question (`pipeline/leakcheck.py`, cosine >= 0.80, report in `leakcheck.json`)
(`make trainset`): 7108 rows, 226 `unbekannt`, 74 / 80 / 84 rows per entry (min / median / max).
Never edited by hand.

## Round 2 (`streng.de.jsonl`, `stats-streng.json`)

- Same model and server; thinking off, `max_tokens` 2500, temperature 0.7, sequential requests
- Prompt: stand-alone questions that name the device or feature, cover the situations of the entry
  text, mix registers; the six most similar other entry titles are listed as "not meant"
- Per entry: title, 40 questions, 8 typo variants; seed 15
- Negatives: the 118 round-1 off-topic questions plus 114 in-domain questions that no entry answers,
  from a category-free prompt (neutral product description + answered titles). The first 112
  in-domain negatives came from a prompt whose topic list mirrored the test unknowns. They were
  discarded (see chatbot/README.md, "Contamination and fix").
- Leak guard: Jaccard >= 0.8 to a test question drops any row (2); negatives also need Jaccard
  < 0.5 (dropped 3, highest kept 0.4)
- Run on 2026-12-15: 1385 s for the questions, 34 s for regenerating the in-domain negatives

| Item | Count |
| --- | --- |
| Rows total | 4298 |
| Rows per entry (min / median / max) | 44 / 47 / 49 |
| `unbekannt` rows | 230 |
| Texts generated (incl. titles, negatives) | 3758 |
| Dropped as duplicates | 143 |
| Dropped by the leak guard | 2 (+ 3 negatives) |

## Round 1 (`runde1.de.jsonl`, `stats-runde1.json`)

- Model: `gemma-4-26B_q4_0-it` (llama.cpp router on R.A.L.F., `http://127.0.0.1:18089/v1`),
  temperature 0.7, one request at a time
- Prompts: German; laypeople, mixed du/Sie, short and long, colloquial, no added facts
- Per entry: the entry title, up to 30 LLM paraphrases (duplicates after `normalize` and texts
  over 200 characters dropped) and 5 typo variants (one disturbance each: swapped letter,
  missing letter, transliterated umlaut, all lowercase, missing space); seed 15
- Negatives: LLM-written off-topic questions labelled `unbekannt`
- Leak guard: rows with token Jaccard >= 0.8 to any test question (both halves) are dropped
- Run on 2026-12-15, duration 8277 s (about 2 h 18 min)

| Item | Count |
| --- | --- |
| Entries | 86 (64 faq, 22 problem) |
| Rows total | 3038 |
| Rows per entry (min / median / max) | 30 / 34 / 36 |
| `unbekannt` rows | 118 |
| Texts generated (incl. titles, negatives) | 2784 |
| Dropped as duplicates | 176 |
| Dropped by the leak guard | 0 (highest similarity to a test question: 0.71) |

No test question was used as input; the test set only feeds the leak guard.
