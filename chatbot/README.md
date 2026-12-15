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
