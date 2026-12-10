# Sphinx Makefile for the Hivora handbook.

SPHINXOPTS    ?=
SPHINXBUILD   ?= sphinx-build
SPHINXINTL    ?= sphinx-intl
# Project venv (.venv at the repo root, needs polib) if present, else python3.
PYTHON        ?= $(if $(wildcard $(abspath ../.venv/bin/python)),$(abspath ../.venv/bin/python),python3)
SOURCEDIR     = .
BUILDDIR      = _build

# Translations built in addition to the German source (root of the output).
LANGUAGES     = en

# Live preview: German by default, other languages via ``make live L=en``.
SPHINXAUTOBUILD ?= sphinx-autobuild
# Port 8000 is taken by hivora-backend in the dev stack -> default 8100.
LIVEHOST      ?= 127.0.0.1
LIVEPORT      ?= 8100

.PHONY: help Makefile html rag gettext html-all update-po po-coverage live clean

help:
	@$(SPHINXBUILD) -M help "$(SOURCEDIR)" "$(BUILDDIR)" $(SPHINXOPTS)

html:
	@$(SPHINXBUILD) -a -b html "$(SOURCEDIR)" "$(BUILDDIR)/html" $(SPHINXOPTS)

# Build the HTML (which also writes the RAG export) and show a short summary.
rag: html
	@wc -l < "$(BUILDDIR)/html/_rag/chunks.jsonl" | xargs echo "chunks:"
	@head -n 1 "$(BUILDDIR)/html/_rag/chunks.jsonl"

gettext:
	@$(SPHINXBUILD) -b gettext "$(SOURCEDIR)" "$(BUILDDIR)/gettext" $(SPHINXOPTS)

# Update the .po catalogs from the German sources.
update-po: gettext
	$(SPHINXINTL) update -p "$(BUILDDIR)/gettext" $(foreach L,$(LANGUAGES),-l $(L))

# Translated/total messages per language (non-empty, non-fuzzy msgstr).
po-coverage:
	@for lang in $(LANGUAGES); do \
		echo "$$lang: $$($(PYTHON) ../tools/po_coverage.py locale/$$lang)"; \
	done

# Multilingual build: German to _build/html, every other language to _build/html/<code>.
html-all:
	@$(SPHINXBUILD) -a -b html "$(SOURCEDIR)" "$(BUILDDIR)/html" $(SPHINXOPTS)
	@for lang in $(LANGUAGES); do \
		echo "Building language: $$lang"; \
		$(SPHINXBUILD) -a -b html -D language=$$lang "$(SOURCEDIR)" "$(BUILDDIR)/html/$$lang" $(SPHINXOPTS); \
	done

# Live preview with automatic rebuild and browser reload.
# Default: German. Other language: ``make live L=en``.
live:
	$(SPHINXAUTOBUILD) \
		-a \
		$(if $(L),-D language=$(L)) \
		--host $(LIVEHOST) --port $(LIVEPORT) --open-browser \
		--watch "locale" \
		--ignore "*/_build/*" \
		"$(SOURCEDIR)" "$(BUILDDIR)/live" $(SPHINXOPTS)

clean:
	rm -rf "$(BUILDDIR)"
