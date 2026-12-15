# Build targets for the chatbot knowledge base.
VAULT ?= ../../hivora-obsidian/Hivora
# On R.A.L.F. use: make EXCERPT=/srv/hivora/public-excerpt knowledge
EXCERPT ?= .cache/excerpt
PY ?= ../.venv/bin/python

.PHONY: excerpt knowledge test dataset train export testset poc ralf-sync ralf-fetch

# LLM settings for the dataset target, see tools/llm.env.example. Values from the
# environment win. Never commit .llm.env.
-include ../.llm.env
export HIVORA_LLM_PROVIDER HIVORA_LLM_BASE_URL HIVORA_LLM_MODEL HIVORA_LLM_API_KEY HIVORA_LLM_TIMEOUT
RALF ?= ralf
RALF_DIR ?= hivora-docs-chatbot
NODE ?= node
ARTEFAKTE ?= poc/public/artefakte
# Base model for the static-embedding variant (WordPiece, vocabulary <= 64k, checked in embed.py).
BASE ?= deutsche-telekom/gbert-large-paraphrase-cosine
DIMS ?= 256
# Provenance for manifest.json. The excerpt carries none and R.A.L.F. has no vault checkout or
# .git, so pass VAULT_COMMIT / DOCS_COMMIT explicitly there.
VAULT_COMMIT ?= $(shell git -C ../../hivora-obsidian rev-parse --short HEAD 2>/dev/null || echo unbekannt)
DOCS_COMMIT ?= $(shell git rev-parse --short HEAD 2>/dev/null || echo unbekannt)

excerpt:
	uv run --project ../../hivora-agentur hivora-excerpt --vault $(VAULT) --out .cache/excerpt

knowledge:
	$(PY) -m pipeline.knowledge $(EXCERPT) .cache/knowledge.de.json

test:
	$(PY) -m pytest tests

# Paraphrases, typos and negatives via the configured LLM -> data/train/ (long run, resumable).
dataset: knowledge
	PYTHONPATH=../tools $(PY) -m pipeline.dataset .cache/knowledge.de.json data/test/fragen.de.jsonl data/train

# Train the Neo model (-> $(ARTEFAKTE)/model.neo.de.json) and distill the embedding model
# (-> .cache/emb-model). The MiniSearch baseline is indexed in the browser, nothing to train.
train:
	$(NODE) trainer-neo/train.mjs data/train/train.de.jsonl $(ARTEFAKTE)/model.neo.de.json
	$(PY) -m pipeline.train_emb $(BASE) .cache/emb-model $(DIMS)

# Write all static artifacts + manifest.json (asserts that nothing non-public is shipped).
export: knowledge
	VAULT_COMMIT=$(VAULT_COMMIT) DOCS_COMMIT=$(DOCS_COMMIT) $(PY) -m pipeline.export $(ARTEFAKTE) \
		--knowledge .cache/knowledge.de.json --train data/train/train.de.jsonl --model .cache/emb-model

# Test set for the PoC page: rows plus their calibration/measurement half (Python split).
testset:
	$(PY) -m pipeline.testexport data/test/fragen.de.jsonl $(ARTEFAKTE)/test.de.json

# Build the PoC page bundles (poc/public/*.js, committed because RTD has no Node).
poc: testset
	$(NODE) poc/build.mjs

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
