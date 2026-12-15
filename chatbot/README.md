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

## Normalization contract

`normalize` (shared with the TypeScript client via `tests/fixtures/normalize.json`):
NFC, lowercase, transliterate only `ä ö ü ß` to `ae oe ue ss`, then replace every run
of characters that are not a Unicode letter or digit (`[^\p{L}\p{N}]+`, with `_`,
tabs and newlines included) by one space and trim. Other accented letters stay
letters (`café` stays `café`). Combining marks that remain after NFC count as
separators. In TypeScript use `/[^\p{L}\p{N}]+/gu`.
