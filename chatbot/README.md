# Chatbot proof of concept

Client-side support chatbot for the Hivora documentation. This directory holds the knowledge
pipeline (`pipeline/`, Python), the training data and test set (`data/`), the Neo trainer
(`trainer-neo/`), the PoC page that compares four recognizers (`poc/`), the docs widget
(`widget/`), the shared recognizer core (`core/`, see `core/README.md`) and their tests (`tests/` for pytest, `core/test/`, `poc/test/` and `widget/test/` for Vitest,
`poc/e2e/` and `widget/e2e/` for Playwright). The files served by the docs live in
`../docs/_static_chatbot/` (see "Shipping" below).

## Setup

From the repository root, on a fresh clone (Python 3.13, Node 22):

    python3 -m venv .venv
    .venv/bin/pip install -r requirements-dev.txt -r chatbot/requirements.txt
    cd chatbot
    npm ci                                  # exact versions from package-lock.json
    npx playwright install chromium firefox webkit   # only for the e2e runs
    make check                              # drift checks, pytest, tsc, Vitest, node --test

`make check` needs no vault, no excerpt and no trained model: tests that read the knowledge
base use `.cache/knowledge.de.json` if `make knowledge` built one, else the committed
`poc/public/artefakte/knowledge.de.json`. Only `tests/test_dialogs.py::test_excerpt_keeps_yaml_block`
is skipped when `../hivora-agentur` or `uv` is missing. From the repository root, `.venv/bin/pytest`
runs the docs tests and the chatbot tests together.

- `requirements.txt`: pipeline and tests, pinned. `requirements-train.txt`: adds
  `model2vec[distill]` (torch, transformers) for `make train` and `make trainset`.
- `make excerpt` needs the vault next to this repo (`../../hivora-obsidian`) and
  `../../hivora-agentur` (uv). `make dataset` and `make dataset-streng` also need
  `../tools/llm.py` and `../tools/llm.env.example`, which are not on this branch yet: copy them
  from the main checkout and put the LLM settings into `../.llm.env` (never commit it). No other
  target or test needs them.
- `@nlpjs-neo/core` is pinned to 6.1.1 in `package.json` because `@nlpjs-neo/nlp@5.1.2` depends on
  `core@6.1.1` itself (`npm ls @nlpjs-neo/core` shows one deduplicated copy); the other Neo
  packages are 5.1.2/5.2.1.
- R.A.L.F. (training, see "Training on R.A.L.F." below): `make ralf-sync` mirrors this tree,
  there use the fnm Node 22, `HF_HOME=$HOME/.cache/hf-chatbot` (the default HF cache has a
  root-owned lock dir) and its own `.venv` with `requirements-train.txt`; `make ralf-fetch`
  brings the results back.

## Build

    make excerpt      # public excerpt of the vault -> .cache/excerpt
    make knowledge    # entries -> .cache/knowledge.de.json

Set `VAULT` to point at another vault, or `EXCERPT` to use an existing excerpt
(for example `/srv/hivora/public-excerpt` on R.A.L.F.).

## Tests

    .venv/bin/pytest chatbot

Without `.cache/`, the tests fall back to the committed `poc/public/artefakte/knowledge.de.json`
(see Setup).

## Test set

`data/test/fragen.de.jsonl`: one question per line with `frage`, `erwartet` (preferred entry id or `unbekannt`), `typ`, optional `kontext` (folgefrage only) and optional `auch_richtig` (ids that answer equally well; the PoC evaluation counts a hit on any id in `erwartet` ∪ `auch_richtig`).

## Normalization contract

`normalize` (shared with the TypeScript client via `tests/fixtures/normalize.json`):
NFC, lowercase, transliterate only `ä ö ü ß` to `ae oe ue ss`, then replace every run
of characters that are not a Unicode letter or digit (`[^\p{L}\p{N}]+`, with `_`,
tabs and newlines included) by one space and trim. Other accented letters stay
letters (`café` stays `café`). Combining marks that remain after NFC count as
separators. In TypeScript use `/[^\p{L}\p{N}]+/gu`.

Generation (`make dataset`, `make dataset-streng`) needs `tools/llm.py` from the main checkout
until it lands on main (see Setup); no other target and no test does.

## Variants and artifacts

Four intent-recognition variants are compared in the PoC page:

| Variant | Artifact | Built by |
| --- | --- | --- |
| NLP.js Neo | `model.neo.de.json` | `make train` (`trainer-neo/train.mjs`) |
| Model2Vec static embeddings | `emb/*` | `make train` (distill) + `make export` (LDA projection) |
| Hybrid (logistic regression, char n-grams + embedding) | `hybrid/*` + `emb/*` | `make export` |
| MiniSearch baseline | none | indexed in the browser from `knowledge.de.json` (titel + text) |

    make dataset-streng  # round-2 training questions via the LLM (data/train/streng.de.jsonl)
    make trainset        # data/train/train.de.jsonl = streng + runde1, deduplicated
    make train           # Neo model + distilled embedding model (.cache/emb-model)
    make export          # writes poc/public/artefakte/ incl. manifest.json (trains the hybrid)

`make export` needs `scikit-learn` (`requirements-train.txt`) for the hybrid. In round 2 it ran on
the Mac (the distilled model was copied from R.A.L.F. with rsync); ralf's venv has no scikit-learn.

`poc/public/artefakte/` is committed. `export.py` runs `assert_public` on every text artifact
(`sources:`, `[^`, `mailbox:`, `repo:`, `freigabe: intern` are rejected) and fails if a size
gate is violated. Its only inputs are the public excerpt (via `knowledge.de.json`) and the
generated training data.

`manifest.json` (shipped) has `erzeugt`, `eintraege`, `trainzeilen`, `groessen` (bytes per file)
and `groessen_gzip`, no provenance. The shipped `knowledge.de.json` has the entry fields `id`,
`art`, `produkt`, `titel`, `text` and `geloest` (the widget needs it for open problems); the
pipeline-only `quelle` (a vault path) is dropped by `export`. Provenance goes to the unshipped
build record `data/build-record.json` (`erzeugt`, `eintraege`, `trainzeilen`, `vault_commit`,
`docs_commit`). The excerpt carries no provenance and R.A.L.F. has no vault checkout or `.git`,
so pass `VAULT_COMMIT=<sha> DOCS_COMMIT=<sha>` to `make export` there. On the Mac the defaults are `git -C ../../hivora-obsidian rev-parse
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

### Training data (round 2)

Round 1 (`data/train/runde1.de.jsonl`, 3038 rows) had many paraphrases that only make sense in
context ("Was kann ich da sehen?"). Round 2 (`data/train/streng.de.jsonl`, `make dataset-streng`)
uses a stricter prompt (`STRENG_SYSTEM` in `pipeline/dataset.py`): every question stands alone,
names the device or feature (with lay words such as Topf, Kameratopf, Ding), covers the situations
of the entry text and mixes registers; the prompt lists the six most similar other entry titles
(token overlap) as "not meant". Per entry: title, 40 questions, 8 typo variants. Negatives: the
118 round-1 off-topic questions plus 114 in-domain questions no entry answers (`LUECKEN_SYSTEM`).

Contamination and fix (fix round 1): the first `LUECKEN_SYSTEM` named topic categories ("Sprachen,
Grenzen, Preise von Zubehör, Pflege, Datenexport, Funktionen, die es nicht gibt") that mirror the
in-domain unknowns of the test set. Its 112 negatives contained near-paraphrases of test unknowns
labelled `unbekannt` (e.g. CSV export, French manual, warranty), and the Jaccard-0.8 guard did not
catch them, so the first round-2 unknown rate (0.889, kept in `poc/ergebnisse/runde2-verworfen/`)
was flattered. All of them were removed. The prompt now gives only a neutral product
description and the answered entry titles, with no topics and no examples. It was written without
looking at the test unknowns. Two extra guards apply to negatives: token Jaccard to every test
question must stay below 0.5 (`LEAK_JACCARD_UNBEKANNT`, dropped 3), and `pipeline/leakcheck.py`
drops negatives whose cosine to any test question under the full `gbert-large-paraphrase-cosine`
is >= 0.80. This dropped 6, and the highest cosine was 0.856. The cut was first set to 0.85 and
lowered to 0.80 after reading the nearest pairs ("Kann man den Locktopf auch im Winter draußen
lassen?" sat at 0.831 to a test unknown). Lowering it can only make the unknown rate less
flattering. The nearest pairs are listed in `data/train/leakcheck.json`. Neutral generation still
produces natural product questions, so some topical closeness to test unknowns remains.
Requests go out without Gemma's thinking (`chat_template_kwargs.enable_thinking = false`) and with
`max_tokens = 2500`: with thinking on, ~85 % of the tokens were hidden reasoning and one request
looped for 18k tokens. A truncated answer keeps its complete string literals.
`data/train/train.de.jsonl` = round 2 + round 1, deduplicated after `normalize()`, minus the
leak-checked negatives (7108 rows, 226 `unbekannt`).

`pipeline/filter.py` (drop rows whose k nearest neighbours under the full
`gbert-large-paraphrase-cosine` belong to another entry) was tried and is not used: it changed
round-1 results by noise only and removed in-domain negatives, which lowered unknown detection.

### Offline evaluation

`pipeline/evaluate.py` reproduces `poc/src/auswertung.ts` (same cases in `tests/test_evaluate.py`).
Experiments used the calibration half only: 90 rows without follow-ups (72 known, 18 unknown).
Offline, the threshold is calibrated AND scored on that same half, so offline numbers are
optimistic. About 40 configurations (data sets, n-gram ranges, mixing weights, temperatures, C,
LDA shrinkage, embedding dims, filters) were compared on these 90 rows, so the chosen
configuration carries selection bias on top of the ±5-point sampling noise. Measurement-half
numbers come only from the browser run. The measurement-half error analysis in the reports was
written after the final run and was not used for tuning. The fix round retrained the frozen
configuration once and did no new model selection.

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

Round 2 (7111 rows): the dense perceptrons (87 x 2986 numbers, mostly zero) alone were over 500 KB,
so `compact()` stores each perceptron sparse as `{n, i, v}`; `expand()` (train.mjs) and
`expandiere()` (`poc/src/neo.ts`) restore the dense arrays before `nlp.import`. The weights kept are
the same as before (floor 0.75); `kompaktUnter` would raise the floor in steps if a model still did
not fit under 490 000 bytes.

### Static embeddings (Model2Vec)

Base model: `deutsche-telekom/gbert-large-paraphrase-cosine` (WordPiece, 31102 tokens,
checked by `embed.check_base`, which rejects non-WordPiece tokenizers and vocabularies above
64k). Distilled with `model2vec.distill(pca_dims=512)` (round 1: 256).

Round 2 bakes a supervised projection into the vocabulary: `embed.lda_projektion` fits a linear
discriminant analysis (shrinkage 0.3, `LDA` in the Makefile) on the training sentence vectors and
`export` stores `matrix @ W` (512 -> 86 dims). A sentence vector is the mean of its token rows,
so the browser contract below is unchanged. On the calibration half this raised 1-NN top-1 without
a threshold from 0.47 (256 dims, round-1 data) to 0.71 (512 dims + LDA, round-1 data). That figure
comes from 72 known calibration rows, after the configuration (dims, shrinkage) was chosen on the
same rows. Treat it as an optimistic estimate, not a measurement.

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

### Hybrid

`pipeline/hybrid.py` (reference) and `core/src/hybrid.ts` (parity via `tests/fixtures/hybrid.json`):
multinomial logistic regression (scikit-learn, `C = 10`) over
- char 3/4/5-grams of every `normalize()`d word padded with spaces, TF-IDF with sublinear tf, smooth
  idf and L2 norm, vocabulary = grams in >= 2 training documents (14204), and
- the embedding variant's sentence vector (the shipped `emb/*`, 86 dims) times 0.5.
Training documents are the training rows plus one "titel text" document per entry; `unbekannt` is
an ordinary class. The score is the softmax probability. Parameters: `data/hybrid-parameter.json`.
`hybrid/gewichte.i8.bin` holds int8 weights (87 x 14290, one scale per class in `modell.json`).
Chosen on the calibration half among char-TF-IDF centroids, mixtures of softmax experts and
logistic regression variants (see the round-2 report and the selection-bias note above). Frozen
since; the fix round only retrained it on the cleaned data.

Parity: `tests/fixtures/hybrid.json` (toy model) and `tests/fixtures/hybrid-artefakte.json`
(10 calibration questions on the shipped artifacts, full path: tokenizer, LDA-baked int8 vocab,
mean, L2, `ew`, int8 weights; `hybrid.aus_artefakten`). `poc/test/hybrid-artefakte.test.ts` runs
`HybridErkenner` on the real files. Max probability deviation is 9e-9 (tolerance 1e-3).
`tests/test_hybrid.py` fails if the artifacts change without regenerating that fixture.

### Sizes (fix round 1 of round 2: 86 entries, 7108 training rows, dims 512 -> LDA 86)

| File | Raw bytes | Gzip bytes |
| --- | --- | --- |
| `model.neo.de.json` | 484850 (gate < 500000) | 137859 |
| `emb/vocab-emb.i8.bin` | 2674514 | 1884296 |
| `emb/train-vecs.i8.bin` | 611288 | 491878 |
| `emb/tokenizer.json` | 478407 | 198855 |
| `emb/train-ids.json` | 368733 | 5846 |
| `hybrid/gewichte.i8.bin` | 1232529 | 375230 |
| `hybrid/modell.json` | 392531 | 67883 |
| `knowledge.de.json` | 52590 (60688 before `quelle` was dropped) | 16441 |
| `train.de.json` | 916184 | 112514 |

`emb/*` gzip sum: 2.6 MB (gate < 15 MB). `docs_commit` in `data/build-record.json` is the commit
the inputs were exported from: `make export` uses `git describe --dirty`, so an uncommitted tree is marked
`-dirty`. Pass `DOCS_COMMIT=<sha>` when only freshly built outputs are uncommitted.

### Sizes, round 1 (86 entries, 3038 training rows, dims 256)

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

`poc/public/index.html` runs the four recognizers against the test set, each in its own Web
Worker (`poc/src/worker.ts`, one bundle per variant), and sets `window.__pocErgebnis`.

    make poc                 # test.de.json (Python split) + esbuild -> poc/public/*.js (committed), then `make poc-static` copies it to docs/_static_chatbot/chatbot-poc
    make poc-static-check    # fails if that copy is stale; runs as part of `make test`, skipped without a git work tree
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
`chromium-unthrottled` are the same. Round-1 results are kept in `poc/ergebnisse/runde1/`. `bytes` are decoded body sizes (the dev server does not compress;
see `manifest.json` for gzip sizes). Timings are the mean of 10 repeated runs per question, because
timer resolution is 0.1 to 1 ms.

## Dialogs

Guided troubleshooting dialogs (design 7.3) are vault pages `04-Anleitungen/dialog-*.md` with
`type: Dialog`. Their steps are the first ```` ```yaml ```` block of the page. A dialog never
holds answer text: a step points at a knowledge entry id (`eintrag: faq/...` or `problem/...`),
and the page shows that entry verbatim.

`pipeline/dialogs.py`: `extract_dialogs(dir, entwurf=False)` -> `[{id: "dialog/<slug of title
without "Dialog: ">", titel, start, schritte}]`; `validate_dialog(d, ids)` reports a missing
start, `weiter` to an unknown step, an `eintrag` that is not an entry id, a step without
`frage`/`eintrag`/`ende`, a question without options, an unreachable step, and an entry step
that does not continue to a question (the interpreter shows one entry per turn).
`poc/src/dialog.ts` (`starte`, `antworte`) interprets it: input is matched to an option after
`normalize`, by `antwort` or `wert`, with the one synonym table in that file (jo/jep/klar = Ja,
nö/nee = Nein, keine ahnung/weiss nicht = Weiß ich nicht, iphone = ios, android = samsung).
A step with `merkt: <key>` stores the chosen `wert` and is skipped when the value is already known.

### Public vs. draft

    make dialoge          # public excerpt only -> poc/public/artefakte/dialoge.de.json (committed)
    make dialog-entwurf   # vault drafts, any freigabe -> poc/public/artefakte/dialoge.entwurf.json

`dialoge.de.json` is built from the public excerpt (`EXCERPT`) only, so a page with
`freigabe: intern` never reaches it (currently `[]`: "Locktopf offline" is still a draft).
`dialoge.entwurf.json` is an explicit local opt-in: it reads `$(VAULT)/04-Anleitungen` directly,
is gitignored, is never listed in `manifest.json`, and the page labels its dialogs "Entwurf".
Never ship it: anything that publishes `poc/public/` must exclude `*.entwurf.json` (or publish
from a clean checkout).

### On the PoC page

"Dialog ausprobieren" loads `dialoge.de.json` and, if it exists, `dialoge.entwurf.json`, and runs
the first dialog with quick replies and a free-text field. Free text that matches no option goes
to the hybrid recognizer (worker message `{typ: "erkenne", text, id}`): its top entry is shown if the
score is >= `HYBRID_SCHWELLE` (0.38, the calibrated hybrid threshold in `poc/ergebnisse/*.json`;
`poc/src/dialogseite.ts`), otherwise "Das weiß ich leider nicht." The dialog stays at its step.
`poc/e2e/dialog.spec.ts` serves `tests/fixtures/dialog-beispiel.json` in place of both files.

`tests/test_dialogs.py::test_excerpt_keeps_yaml_block` puts the fixture page (and, if the vault
is next to this checkout, the draft page) marked `öffentlich` into a temporary vault, runs
`hivora-excerpt` from `../hivora-agentur` on it and compares the yaml block byte for byte.

## Docs widget (local preview)

A first slice of the widget in design 9.3: a floating robot button at the bottom right of every
German docs page that opens the "Hivora-Assistent" panel (marked „Beta“, with a notice that answers can be wrong). It is **opt-in**: `docs/conf.py`
links `_static/chatbot/loader.js` only when the build runs with `HIVORA_CHATBOT=1` and
`language == "de"`. Read the Docs never sets the variable, so docs.hivora.eu shows no button.

    make widget         # esbuild -> docs/_static_chatbot/chatbot/{loader,widget}.js, widget.css, worker-hybrid.js
                        # + artefakte/ (hybrid, emb, knowledge, dialoge.de.json) + artefakte/stufen.json
    make widget-check   # fails if that folder is stale (part of `make test`)
    HIVORA_CHATBOT=1 HIVORA_CHATBOT_ENTWURF=1 ../.venv/bin/sphinx-build -W -a -b html ../docs ../docs/_build/html
    npx playwright test -c playwright.widget.config.ts   # e2e against ../docs/_build/html (Chromium)

- `widget/src/loader.ts` (~2 KB) only draws the button. The first click loads `widget.css`/`widget.js`,
  which load `worker-hybrid.js` (`core/src/worker.ts`) and the
  artifacts, all relative to the loader's URL. No other origin is contacted.
- `widget/src/logik.ts` holds the widget logic: link building, the design 7.2 framing and the Markdown
  subset renderer (no raw HTML; links only to docs.hivora.eu, hivora.eu, the forum and mail).
  The tiers come from `core/src/stufen.ts` (`stufe`, same rule as `pipeline/stufen.py`; the
  thresholds `hoch`/`tief` come from `poc/ergebnisse/offline/stufen-hybrid.json` via
  `artefakte/stufen.json`, never from code).
- Answers are entry texts verbatim. An open problem (`geloest: false`) gets the preface "Das ist ein
  bekanntes Problem, das Hivora-Team ist dran." and its `**Lösung…**` paragraphs are left out; a
  user report would be shown as "Andere Nutzer berichten: …". Below each answer: a link to the entry's
  docs location (`links: ["docname#anker"]`, made relative via Sphinx `data-content_root`) or, as long
  as the pipeline exports no links, the docs search for the entry title.
- Dialogs run on `poc/src/dialog.ts` exactly like the PoC page. `dialoge.entwurf.json` never enters
  `docs/_static_chatbot/chatbot/` (gitignored there as a guard); with `HIVORA_CHATBOT_ENTWURF=1` the
  `build-finished` hook in `docs/conf.py` copies it into that build's output only, and the panel
  labels it "Entwurf".
- State is held in memory only (a page change starts a new conversation).
- The recognizer worker is driven by `core/src/workerclient.ts` (also used by the PoC dialog page):
  every request carries an id that the worker echoes, an error reply rejects its request, a request
  without reply rejects after 10 s and a start after 60 s, and a failed or stuck worker is dropped
  so the next question or reopening the panel starts again. The panel then shows a short error
  bubble and sending is released (`widget/test/workerclient.test.ts`, `widget/e2e/widget.spec.ts`).

### Shipping

The widget and the PoC page live in `docs/_static_chatbot/chatbot/` and
`docs/_static_chatbot/chatbot-poc/`, outside `docs/_static/`. `docs/conf.py` adds
`_static_chatbot` to `html_static_path` only when `HIVORA_CHATBOT=1` or on the Read the Docs branch
build `chatbot-poc` (`READTHEDOCS_VERSION_NAME`, for the phone test of the PoC page; the loader stays
off there). Their URLs are `_static/chatbot/…` and `_static/chatbot-poc/…`. A build without
either (docs.hivora.eu, de and en) contains no chatbot file at all (`tests/test_chatbot_gating.py`).
Each bundle directory has a `THIRD-PARTY-NOTICES.txt` (written by `tools/notices.mjs` from the
esbuild metafiles: the bundled npm packages with their licence texts, plus the base model
`deutsche-telekom/gbert-large-paraphrase-cosine`, MIT per its model card); esbuild puts licence
comments into `<bundle>.LEGAL.txt` (`legalComments: "linked"`; none at the moment).
