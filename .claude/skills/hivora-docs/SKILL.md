---
name: hivora-docs
description: Use when changing the Hivora end-user handbook in the hivora-docs repo (docs.hivora.eu), i.e. adding or editing pages or instructions, FAQ entries, images or videos, translations (DE to EN), or regenerating Sense CAD renderings or Cloud screenshots. German triggers - Handbuch, Doku aktualisieren, Anleitung ergänzen, FAQ-Seite, Seite hinzufügen, Screenshots neu erzeugen, Renderings neu, übersetzen, Übersetzung aktualisieren, docs.hivora.eu, Read the Docs.
---

# Hivora Documentation

Sphinx + MyST Markdown + Shibuya. **German pages are the source**; English comes from gettext catalogs. Published on Read the Docs (docs.hivora.eu). Run all commands from the repo root `hivora-docs/`; `make` runs in `docs/`.

## Layout

```
docs/
  index.md                  # top-level toctrees (one per section)
  erste-schritte/ sense/ cloud/ app/ select/ hilfe/   # German pages, one dir per product
  _assets/<produkt>/<lang>/<name>.<ext>               # images, see Assets
  locale/en/LC_MESSAGES/    # .po catalogs, mirrors the page tree
  _ext/                     # hivora_assets, hivora_meta, hivora_rag
  conf.py  Makefile
generators/                 # (created by later tasks) scripts for CAD renderings / Cloud screenshots
tests/                      # pytest build tests
```

`exclude_patterns` in `docs/conf.py` lists draft pages that are not built. A page that is excluded is not checked.

## Frontmatter (every page, mandatory)

```yaml
---
produkt: allgemein        # cloud | app | sense | select | allgemein (language-neutral)
thema: FAQ                # optional keyword, language-neutral
gilt_fuer: "Sense V1"     # optional: product/software version the page covers
zusammenfassung: "Wie lade ich den Hivora-Sense-Locktopf?"   # one plain-text German sentence, no markup
stand: "2026-12-10"       # ISO date of the last content review, quoted
---
```

Missing or invalid `produkt`, `zusammenfassung` or `stand` gives a Sphinx warning. `zusammenfassung` is translated through the page's `.po` file. Update `stand` whenever you review or change content. The frontmatter is followed by one `# Title` (H1).

## Writing rules

- Every page and every H2 section is understandable on its own: name the product ("Hivora Sense", "Hivora Cloud"), no "siehe oben", cross-references only as real links (`{doc}` `/sense/software`).
- One page = one task or topic. Instructions are numbered steps, one action each.
- Every image has meaningful alt text describing what it shows (the RAG agent sees only text).
- Facts about hornets, devices, numbers only from verified sources (repo code, firmware, datasheets, Mario's confirmation). If unsure, ask or leave it out. Never invent specs.
- Address the reader with "Sie"; match the tone of existing pages (read one in the same section first).
- Terminology: Hivora Sense / Locktopf is an observation device, **never a trap ("Falle")**. English: "bait station", "Wi-Fi" (German: WLAN). A pytest guard fails on "trap" in EN catalogs. See `docs/hilfe/glossar.md` and `references/konventionen.md`.

## Add or change a page

1. Read a neighbouring page in the target section for tone.
2. Create `docs/<section>/<slug>.md` (lowercase, ASCII, hyphens) with the frontmatter above.
3. **Register it in a toctree**, otherwise Sphinx warns "document isn't included in any toctree". Top-level sections are in `docs/index.md`. Subpages of a section go in a `{toctree}` in that section's `index.md` (add a `:hidden:` toctree if the index has none; `hilfe/index.md` has none yet). Also link the new page from the index text so readers find it.
4. Build and fix every warning (next section).
5. Translate (see Translation).
6. Commit in English, one logical change per commit.

## Build, preview, check

```bash
cd docs
make html SPHINXBUILD=$PWD/../.venv/bin/sphinx-build     # German -> _build/html
make html-all SPHINXBUILD=$PWD/../.venv/bin/sphinx-build  # DE + EN (en/)
make live                  # autobuild, http://127.0.0.1:8100 ; make live L=en
make rag                   # also writes _build/html/_rag/chunks.jsonl (one chunk per H2)
cd .. && .venv/bin/pytest  # build, i18n, meta, rag tests
```

First time: `python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt`. The build must finish with **no warnings**. `make html` uses `-a` (full rebuild). Use absolute `SPHINXBUILD` paths, `sphinx-build` is not on PATH outside the venv.

## Translation (DE to EN)

```bash
cd docs
make update-po SPHINXBUILD=$PWD/../.venv/bin/sphinx-build SPHINXINTL=$PWD/../.venv/bin/sphinx-intl
make po-coverage           # translated/total per language
```

Then fill the empty `msgstr` entries in `docs/locale/en/LC_MESSAGES/<section>/<page>.po` (including the `zusammenfassung` entry) and run `make html-all`. Clear any `fuzzy` flag after checking the entry. Compiled `.mo` files are not committed. Use the terminology rules above. Translating is part of the change, not a follow-up.

## Assets

- Path: `docs/_assets/<produkt>/<lang>/<name>.<ext>`, `<produkt>` as in frontmatter. German in `de/`, English variant in `en/` only when the image contains UI text.
- Reference neutrally, without the language dir: `![Alt text](/_assets/sense/name.png)`, or `{image}` with `:alt:`/`:width:`. The EN build uses `en/<name>` and falls back to `de/<name>`.
- Name files in lowercase with hyphens, describing content (`locktopf-laden.jpeg`).
- Never commit real user data in screenshots (Cloud uses demo data).
- Videos: a `youtube` directive (sphinxcontrib-youtube), `{youtube} VIDEO_ID` in a backtick fence. Only published YouTube videos, with a heading and a sentence of text around it.
- CAD renderings for Sense assembly: `references/cad.md`. Cloud screenshots: `references/cloud.md`.

## Common mistakes

| Mistake | Fix |
|---|---|
| Page not in any toctree | Add it to the section toctree |
| `zusammenfassung` with markdown or two sentences | One plain sentence |
| `stand` unquoted or not ISO | `"YYYY-MM-DD"` |
| Image path with `/de/` | Neutral path `/_assets/<produkt>/name.ext` |
| "Falle"/"trap" for the device | Observation device / Locktopf / "bait station" |
| Skipping EN catalogs | Run `make update-po`, fill msgstr |
