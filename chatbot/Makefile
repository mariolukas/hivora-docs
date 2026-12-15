# Build targets for the chatbot knowledge base.
VAULT ?= ../../hivora-obsidian/Hivora
# On R.A.L.F. use: make EXCERPT=/srv/hivora/public-excerpt knowledge
EXCERPT ?= .cache/excerpt
# Checkout of hivora-cloud (website FAQ in docker/hivora-frontend/src/i18n/locales/de.json).
# The tests read it via HIVORA_CLOUD and skip when it is missing.
CLOUD ?= ../../hivora-cloud
HIVORA_CLOUD ?= $(CLOUD)
export HIVORA_CLOUD
PY ?= ../.venv/bin/python

.PHONY: check excerpt knowledge test dataset dataset-streng trainset train export testset core core-check poc poc-static poc-static-check widget widget-check ralf-sync ralf-fetch dialoge dialog-entwurf

# LLM settings for the dataset targets (dataset, dataset-streng). Only these need ../tools/llm.py
# (and its tools/llm.env.example), which is not on this branch yet: copy both from the main checkout
# (README, Setup). Values from the environment win. Never commit .llm.env.
-include ../.llm.env
export HIVORA_LLM_PROVIDER HIVORA_LLM_BASE_URL HIVORA_LLM_MODEL HIVORA_LLM_API_KEY HIVORA_LLM_TIMEOUT
RALF ?= ralf
RALF_DIR ?= hivora-docs-chatbot
NODE ?= node
ARTEFAKTE ?= poc/public/artefakte
# Base model for the static-embedding variant (WordPiece, vocabulary <= 64k, checked in embed.py).
BASE ?= deutsche-telekom/gbert-large-paraphrase-cosine
DIMS ?= 512
# Shrinkage of the LDA projection baked into the embedding vocabulary (see README).
LDA ?= 0.3
# Provenance for the unshipped build record data/build-record.json (the shipped manifest.json has
# none). The excerpt carries none and R.A.L.F. has no vault checkout or .git, so pass
# VAULT_COMMIT / DOCS_COMMIT explicitly there.
VAULT_COMMIT ?= $(shell git -C ../../hivora-obsidian rev-parse --short HEAD 2>/dev/null || echo unbekannt)
DOCS_COMMIT ?= $(shell git describe --always --dirty --abbrev=7 2>/dev/null || echo unbekannt)

excerpt:
	uv run --project ../../hivora-agentur hivora-excerpt --vault $(VAULT) --out .cache/excerpt

knowledge:
	$(PY) -m pipeline.knowledge $(EXCERPT) .cache/knowledge.de.json

test: poc-static-check widget-check
	$(PY) -m pytest tests

# Everything a fresh clone can check (README, Setup): drift checks + pytest, type check, Vitest
# and the Neo trainer tests.
check: test core-check
	npx tsc -p tsconfig.json
	npx vitest run
	$(NODE) --test trainer-neo/train.test.mjs

# Round 1 (kept as data/train/runde1.de.jsonl): paraphrases, typos and negatives via the LLM.
dataset: knowledge
	PYTHONPATH=../tools $(PY) -m pipeline.dataset .cache/knowledge.de.json data/test/fragen.de.jsonl .cache/train-runde1

# Round 2: stand-alone questions naming the device, in-domain negatives (resumable, ~25 min).
# The round-1 negatives are reused by seeding the checkpoint with their line.
dataset-streng: knowledge
	grep '"id": "unbekannt"' .cache/dataset-raw.jsonl >> .cache/dataset-raw-streng.jsonl || true
	PYTHONPATH=../tools $(PY) -m pipeline.dataset .cache/knowledge.de.json data/test/fragen.de.jsonl .cache/train-streng --streng
	cp .cache/train-streng/train.de.jsonl data/train/streng.de.jsonl
	cp .cache/train-streng/stats.json data/train/stats-streng.json

# Training rows = round 2 + round 1, deduplicated after normalize(); negatives with a
# reference-embedder cosine >= 0.80 to any test question are dropped (R.A.L.F.: torch).
HF_CACHE ?= $(HOME)/.cache/hf-chatbot
trainset:
	$(PY) -m pipeline.dataset --vereinige .cache/train-merged.jsonl data/train/streng.de.jsonl data/train/runde1.de.jsonl
	HF_HOME=$(HF_CACHE) $(PY) -m pipeline.leakcheck .cache/train-merged.jsonl \
		data/test/fragen.de.jsonl data/train/leakcheck.json --drop 0.80 --out data/train/train.de.jsonl

# Train the Neo model (-> $(ARTEFAKTE)/model.neo.de.json) and distill the embedding model
# (-> .cache/emb-model). The MiniSearch baseline is indexed in the browser, nothing to train.
train:
	$(NODE) trainer-neo/train.mjs data/train/train.de.jsonl $(ARTEFAKTE)/model.neo.de.json
	$(PY) -m pipeline.train_emb $(BASE) .cache/emb-model $(DIMS)

# Write all static artifacts + manifest.json (asserts that nothing non-public is shipped) and the
# unshipped build record data/build-record.json.
export: knowledge
	VAULT_COMMIT=$(VAULT_COMMIT) DOCS_COMMIT=$(DOCS_COMMIT) $(PY) -m pipeline.export $(ARTEFAKTE) \
		--knowledge .cache/knowledge.de.json --train data/train/train.de.jsonl --model .cache/emb-model \
		--lda $(LDA) --hybrid data/hybrid-parameter.json --record data/build-record.json

# Guided dialogs (design 7.3). The committed artifact comes from the public excerpt only.
dialoge:
	$(PY) -m pipeline.dialogs $(EXCERPT) $(ARTEFAKTE)/knowledge.de.json $(ARTEFAKTE)/dialoge.de.json

# Local opt-in: draft dialog pages straight from the vault (any freigabe) into a gitignored file
# that the PoC page shows labelled "Entwurf". Never ship or commit it.
dialog-entwurf:
	$(PY) -m pipeline.dialogs $(VAULT)/04-Anleitungen $(ARTEFAKTE)/knowledge.de.json $(ARTEFAKTE)/dialoge.entwurf.json --entwurf

# Test set for the PoC page: rows plus their calibration/measurement half (Python split).
testset:
	$(PY) -m pipeline.testexport data/test/fragen.de.jsonl $(ARTEFAKTE)/test.de.json

# Shared core (hybrid recognizer behind starteKern, see core/README.md) -> core/dist (gitignored,
# an intermediate: later tasks copy it into the website artifacts).
core:
	$(NODE) core/build.mjs

# Builds the core into a temp dir and checks the shipped shape: the files exist and no fetch
# bypasses the HTTP cache (that the hybrid skips the training vectors is core/test/hybrid-laden.test.ts).
core-check:
	@tmp=$$(mktemp -d) && trap 'rm -rf "$$tmp"' EXIT && \
	$(NODE) core/build.mjs $$tmp >/dev/null && \
	for f in kern.js worker-hybrid.js kern.d.ts THIRD-PARTY-NOTICES.txt; do \
		test -s $$tmp/$$f || { echo "core-check: $$f missing"; exit 1; }; done && \
	if grep -l 'no-store' $$tmp/kern.js $$tmp/worker-hybrid.js; then \
		echo "core-check: forbidden string in the files above"; exit 1; fi

# Build the PoC page bundles (poc/public/*.js, committed because RTD has no Node).
poc: testset
	$(NODE) poc/build.mjs
	$(MAKE) poc-static

# Ship the PoC page inside the Sphinx output (RTD has no Node). docs/_static_chatbot/ is copied to
# _static/ only by a HIVORA_CHATBOT=1 build or the RTD branch build chatbot-poc (docs/conf.py).
# Wipes the target first; leaves out local draft dialogs; fails if non-public front matter leaked.
# Built .js may contain the regex `[^` and is not scanned.
POC_STATIC ?= ../docs/_static_chatbot/chatbot-poc
POC_SELECT = git ls-files -co --exclude-standard poc/public | grep -v '\.entwurf\.json$$' | sed 's|^poc/public/||'
poc-static:
	rm -rf $(POC_STATIC)
	mkdir -p $(POC_STATIC)
	$(POC_SELECT) | rsync -a --files-from=- poc/public/ $(POC_STATIC)/
	@if grep -rlE 'sources:|mailbox:|repo:|freigabe: intern' --include='*.json' --include='*.html' $(POC_STATIC); then \
		echo "poc-static: forbidden string in the files above"; rm -rf $(POC_STATIC); exit 1; fi

# Fails if the committed static copy differs from what poc-static would produce (run by `make test`).
poc-static-check:
	@if ! git rev-parse --is-inside-work-tree >/dev/null 2>&1; then \
		echo "poc-static-check skipped: no git work tree"; exit 0; fi; \
	tmp=$$(mktemp -d) && trap 'rm -rf "$$tmp"' EXIT && \
	$(POC_SELECT) | rsync -a --files-from=- poc/public/ $$tmp/ && \
	if ! diff -r $$tmp $(POC_STATIC) >/dev/null 2>&1; then \
		diff -rq $$tmp $(POC_STATIC); \
		echo "poc-static-check: $(POC_STATIC) is out of date, run: make -C chatbot poc-static"; exit 1; fi

# Docs chat widget (design 9.3): bundles + the hybrid artifacts into docs/_static_chatbot/chatbot/
# (committed, RTD has no Node). Same selection as poc-static (never *.entwurf.json), limited to
# what the widget loads; stufen.json carries the two calibrated tier thresholds. The loader is
# only linked into a build with HIVORA_CHATBOT=1 (docs/conf.py); draft dialogs reach a local
# build output via HIVORA_CHATBOT_ENTWURF=1, never this folder. Stale files are not removed
# here; widget-check reports them.
WIDGET_STATIC ?= ../docs/_static_chatbot/chatbot
STUFEN ?= poc/ergebnisse/offline/stufen-hybrid.json
WIDGET_SELECT = $(POC_SELECT) | grep -E '^artefakte/(hybrid/|emb/|knowledge\.de\.json$$|dialoge\.de\.json$$)'
STUFEN_PY = import json, sys; s = json.load(open(sys.argv[1])); \
	open(sys.argv[2], "w").write(json.dumps({"hoch": s["hoch"], "tief": s["tief"], "quelle": sys.argv[1]}) + "\n")
widget:
	mkdir -p $(WIDGET_STATIC)/artefakte
	$(NODE) widget/build.mjs $(WIDGET_STATIC)
	$(WIDGET_SELECT) | rsync -a --files-from=- poc/public/ $(WIDGET_STATIC)/
	$(PY) -c '$(STUFEN_PY)' $(STUFEN) $(WIDGET_STATIC)/artefakte/stufen.json
	@if find $(WIDGET_STATIC) -name '*.entwurf.json' | grep -q .; then \
		echo "widget: draft dialogs must not be in $(WIDGET_STATIC)"; exit 1; fi
	@if grep -rlE 'sources:|mailbox:|repo:|freigabe: intern' --include='*.json' $(WIDGET_STATIC); then \
		echo "widget: forbidden string in the files above"; exit 1; fi

# Fails if the committed widget folder differs from what `make widget` would produce (run by `make test`).
widget-check:
	@if ! git rev-parse --is-inside-work-tree >/dev/null 2>&1; then \
		echo "widget-check skipped: no git work tree"; exit 0; fi; \
	tmp=$$(mktemp -d) && trap 'rm -rf "$$tmp"' EXIT && \
	$(MAKE) -s widget WIDGET_STATIC=$$tmp/chatbot >/dev/null && \
	if ! diff -r $$tmp/chatbot $(WIDGET_STATIC) >/dev/null 2>&1; then \
		diff -rq $$tmp/chatbot $(WIDGET_STATIC); \
		echo "widget-check: $(WIDGET_STATIC) is out of date, run: make -C chatbot widget"; exit 1; fi

# Mirror the working tree to R.A.L.F. (keeps .cache/excerpt, drops other caches/venvs;
# R.A.L.F. keeps its own .venv, node_modules, .cache/* and .llm.env).
ralf-sync:
	rsync -a --delete \
		--include='/chatbot/.cache/' --include='/chatbot/.cache/excerpt/***' \
		--exclude='/chatbot/.cache/*' \
		--exclude='/chatbot/poc/public/artefakte/' --exclude='node_modules/' --exclude='.venv/' --exclude='/.llm.env' \
		--exclude='.git' --exclude='.superpowers' --exclude='/docs/_build' \
		--exclude='__pycache__' --exclude='.pytest_cache' \
		../ $(RALF):$(RALF_DIR)/

ralf-fetch:
	rsync -a $(RALF):$(RALF_DIR)/chatbot/data/train/ data/train/
	@mkdir -p $(ARTEFAKTE)
	rsync -a $(RALF):$(RALF_DIR)/chatbot/$(ARTEFAKTE)/ $(ARTEFAKTE)/
