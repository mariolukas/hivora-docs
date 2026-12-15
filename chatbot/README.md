# Chatbot proof of concept

Client-side support chatbot for the Hivora handbook. This directory holds the
knowledge pipeline and its tests.

## Build

    make excerpt      # public excerpt of the vault -> .cache/excerpt
    make knowledge    # entries -> .cache/knowledge.de.json

Set `VAULT` to point at another vault, or `EXCERPT` to use an existing excerpt
(for example `/srv/hivora/public-excerpt` on R.A.L.F.).

## Tests

    .venv/bin/pytest chatbot

Tests that need `.cache/excerpt` or `.cache/knowledge.de.json` are skipped with
a reason when the cache is missing.

## Test set

`data/test/fragen.de.jsonl`: one question per line with `frage`, `erwartet` (preferred entry id or `unbekannt`), `typ`, optional `kontext` (folgefrage only) and optional `auch_richtig` (ids that answer equally well; the PoC evaluation counts a hit on any id in `erwartet` ∪ `auch_richtig`).

## Normalization contract

`normalize` (shared with the TypeScript client via `tests/fixtures/normalize.json`):
NFC, lowercase, transliterate only `ä ö ü ß` to `ae oe ue ss`, then replace every run
of characters that are not a Unicode letter or digit (`[^\p{L}\p{N}]+`, with `_`,
tabs and newlines included) by one space and trim. Other accented letters stay
letters (`café` stays `café`). Combining marks that remain after NFC count as
separators. In TypeScript use `/[^\p{L}\p{N}]+/gu`.

Generation (`make dataset`) needs `tools/llm.py` from the main checkout until it lands on main; the tests do not.

## Variants and artifacts

Three intent-recognition variants are compared in the PoC page. Two ship a model, the third
is built in the browser:

| Variant | Artifact | Built by |
| --- | --- | --- |
| NLP.js Neo | `model.neo.de.json` | `make train` (`trainer-neo/train.mjs`) |
| Model2Vec static embeddings | `emb/*` | `make train` (distill) + `make export` |
| MiniSearch baseline | none | indexed in the browser from `knowledge.de.json` and `train.de.json` |

    make train      # Neo model + distilled embedding model (.cache/emb-model)
    make export     # writes poc/public/artefakte/ incl. manifest.json

`poc/public/artefakte/` is committed. `export.py` runs `assert_public` on every text artifact
(`sources:`, `[^`, `mailbox:`, `repo:`, `freigabe: intern` are rejected) and fails if a size
gate is violated. Its only inputs are the public excerpt (via `knowledge.de.json`) and the
generated training data.

`manifest.json` has `erzeugt`, `eintraege`, `trainzeilen`, `groessen` (bytes per file),
`groessen_gzip`, `vault_commit` and `docs_commit`. The excerpt carries no provenance and
R.A.L.F. has no vault checkout or `.git`, so pass `VAULT_COMMIT=<sha> DOCS_COMMIT=<sha>` to
`make export` there. On the Mac the defaults are `git -C ../../hivora-obsidian rev-parse
--short HEAD` and this repo's HEAD; `"unbekannt"` if unresolvable.

### Training on R.A.L.F.

    make ralf-sync
    ssh ralf   # then, in ~/hivora-docs-chatbot/chatbot:
      export PATH=$HOME/.local/share/fnm/node-versions/v22.24.0/installation/bin:$PATH
      export HF_HOME=$HOME/.cache/hf-chatbot OMP_NUM_THREADS=8   # ~/.cache/huggingface has a root-owned lock dir
      npm ci
      make train
      make export VAULT_COMMIT=<sha> DOCS_COMMIT=<sha>
    make ralf-fetch

The distillation needs `torch` and `transformers` (`requirements-train.txt`, CPU build is
enough); the tests do not.

### Neo (NLP.js Neo 5.1.2)

API used (verified against `@nlpjs-neo/nlp@5.1.2` type definitions; the README only shows
`addDocument`/`train`/`process`):

- `containerBootstrap()` from `@nlpjs-neo/core`, `container.use(Nlp)`, `container.use(LangDe)`,
  `container.get('nlp')`; `nlp.settings.autoSave = false`, `autoLoad = false`
- `nlp.addLanguage('de')`, `nlp.addDocument('de', text, id)`, `await nlp.train()`
- `nlp.export(true)` (minified JSON string), `nlp.import(string)` on a fresh container,
  `await nlp.process('de', text)` -> `{ intent, score, classifications }`

Neo sees `"unbekannt"` as an ordinary intent, so the PoC can read both an `unbekannt` top hit
and a below-threshold score as "unknown". The raw export is about 2.4 MB, over the 500 KB
gate, so `compact()` in `train.mjs` removes what `process()` does not read for classification
(stored training sentences, the `stemDict` exact-match shortcut, `featuresToIntent`), zeroes
perceptron weights below 0.75 and rounds floats to one decimal. Top-1 on
`data/test/fragen.de.jsonl` is identical before and after (0.390; counting `None` as
`unbekannt`).

### Static embeddings (Model2Vec)

Base model: `deutsche-telekom/gbert-large-paraphrase-cosine` (WordPiece, 31102 tokens,
checked by `embed.check_base`, which rejects non-WordPiece tokenizers and vocabularies above
64k). Distilled with `model2vec.distill(pca_dims=256)`.

Browser contract: tokenize with `emb/tokenizer.json` (`@huggingface/tokenizers`, no special
tokens; its own normalizer applies), take the rows of `vocab-emb.i8.bin` (int8, row-major,
`rows x dims` from `scale.json`, multiply by `scale.vocab`) per token id, average, L2-normalize.
Model2Vec's token mapping and per-token weights are already baked into those rows. The shared
`normalize()` is deliberately NOT applied: the vocabulary contains real umlauts and mixed case.
`train-vecs.i8.bin` holds the pre-embedded training sentences (int8, `scale.train`), row `i`
belongs to `train-ids.json[i]`. Train vectors are computed from the dequantized vocabulary
matrix so they match what the browser computes.

`tools/tokenizer_parity.mjs` prints the ids the browser tokenizer gives for a sentence, to
compare against the Python tokenizer.

### Sizes (run of 2026-12-15, 86 entries, 3038 training rows, dims 256)

| File | Raw bytes | Gzip bytes |
| --- | --- | --- |
| `model.neo.de.json` | 490995 (gate < 500000) | 74512 |
| `emb/vocab-emb.i8.bin` | 7961344 | 5567085 |
| `emb/train-vecs.i8.bin` | 777728 | 546531 |
| `emb/tokenizer.json` | 478407 | 198855 |
| `emb/train-ids.json` | 156966 | 2842 |
| `emb/scale.json` | 109 | 105 |
| `knowledge.de.json` | 60688 | 17137 |
| `train.de.json` | 358544 | 42430 |

`emb/*` gzip sum: 6.3 MB (gate < 15 MB), so no fallback (smaller vocabulary or `dims=128`) was
needed. Browser tokenizer parity (`@huggingface/tokenizers` 0.2.0 vs Python `tokenizers`)
holds for German sentences with umlauts, hyphens and digits. 1-NN top-1 of the embedding
variant on the test set, without a threshold: 0.384 (Neo: 0.390).

## PoC page

`poc/public/index.html` runs the three recognizers against the test set, each in its own Web
Worker (`poc/src/worker.ts`, one bundle per variant), and sets `window.__pocErgebnis`.

    make poc                 # test.de.json (Python split) + esbuild -> poc/public/*.js (committed)
    npx vitest run           # normalize, auswertung, erkenner, embedding parity
    npx playwright test --project=chromium --project=chromium-unthrottled --project=firefox --project=webkit

`make testset` adds `"haelfte": "kalibrierung" | "messung"` to every test row using
`pipeline/testset.py` (the page never reimplements the hash). The threshold is calibrated on the
calibration half; `top1`, `top3` and `unbekanntRichtig` are computed on the measurement half and
exclude `typ == "folgefrage"` (reported as `folgefrageTop1`, without context). A known row is a hit
only if the best score is >= the threshold; an unknown row is right if there is no hit, the best
score is below the threshold, or the top id is `unbekannt`. Results land in `poc/ergebnisse/<project>.json`
(incl. `fehler`: misses of the measurement half with their top 3).

The 4x CPU throttle (project `chromium`) reaches the page only: CDP refuses
`Emulation.setCPUThrottlingRate` on worker targets, so worker timings of `chromium` and
`chromium-unthrottled` are the same. `bytes` are decoded body sizes (the dev server does not compress;
see `manifest.json` for gzip sizes). Timings are the mean of 10 repeated runs per question, because
timer resolution is 0.1 to 1 ms.
