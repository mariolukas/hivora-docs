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
