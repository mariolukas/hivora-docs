# Hivora documentation

End-user handbook for Hivora (Hivora Sense, HornetLog App, Hivora Cloud,
Hivora Select), published on Read the Docs at <https://docs.hivora.eu>.

Built with Sphinx, MyST Markdown and the Shibuya theme. **German is the source
language** (the `.md` pages); English is maintained through gettext catalogs
(`.po`).

## Layout

```
docs/
├── conf.py, Makefile, requirements.txt
├── index.md
├── erste-schritte/  sense/  cloud/  app/  select/  hilfe/   # pages (German)
├── _assets/<product>/<language>/   # images per product and language
├── _static/                        # theme CSS, fonts, logo, store badges
├── _ext/                           # project Sphinx extensions
└── locale/en/LC_MESSAGES/          # English translations
tests/                              # build tests (pytest)
```

Draft pages that are not built yet are listed in `exclude_patterns` in
`docs/conf.py`.

## Setup

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt
```

## Build

```bash
cd docs
make html        # German only  -> _build/html/index.html
make html-all    # German at the root, English under en/
```

## Live preview

Rebuilds on every change and reloads the browser:

```bash
cd docs
make live        # German, http://127.0.0.1:8100
make live L=en   # English preview
```

Options: `make live LIVEPORT=9000 LIVEHOST=0.0.0.0`. The watcher also observes
`locale/`, so translation changes show up live.

## Images

Reference images language-neutrally, relative to the source root:

```markdown
![Alt text describing the image](/_assets/sense/foo.png)
```

Sphinx loads `/_assets/sense/<language>/foo.png`. If the variant for the build
language is missing, `docs/_ext/hivora_assets.py` falls back to the German one
(`de/`). Language-neutral images therefore only need to exist in `de/`.

## Videos

YouTube videos are embedded with
[`sphinxcontrib-youtube`](https://sphinxcontrib-youtube.readthedocs.io/):

````markdown
```{youtube} VIDEO_ID
```
````

## Translations

After changing German pages, update the catalogs:

```bash
cd docs
make update-po   # = make gettext + sphinx-intl update -l en
```

Then translate the `msgstr` entries in `docs/locale/en/LC_MESSAGES/**/*.po` and
rebuild with `make html-all`. `.mo` files are compiled by Sphinx during the
build and are not committed.

`docs/locale/_alt/` holds the catalogs of the former reStructuredText pages
(old page names) as a reference for merging translations.

## Tests

```bash
.venv/bin/pytest
```

## Deployment

Read the Docs (`.readthedocs.yaml`): one main project (German) plus a
translation project (English), linked in the RTD dashboard. RTD sets the
language per project and provides the language flyout.
