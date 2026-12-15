# Build targets for the chatbot knowledge base.
VAULT ?= ../../hivora-obsidian/Hivora
# On R.A.L.F. use: make EXCERPT=/srv/hivora/public-excerpt knowledge
EXCERPT ?= .cache/excerpt
PY ?= ../.venv/bin/python

.PHONY: excerpt knowledge test dataset ralf-sync ralf-fetch

# LLM settings for the dataset target, see tools/llm.env.example. Values from the
# environment win. Never commit .llm.env.
-include ../.llm.env
export HIVORA_LLM_PROVIDER HIVORA_LLM_BASE_URL HIVORA_LLM_MODEL HIVORA_LLM_API_KEY HIVORA_LLM_TIMEOUT
RALF ?= ralf
RALF_DIR ?= hivora-docs-chatbot

excerpt:
	uv run --project ../../hivora-agentur hivora-excerpt --vault $(VAULT) --out .cache/excerpt

knowledge:
	$(PY) -m pipeline.knowledge $(EXCERPT) .cache/knowledge.de.json

test:
	$(PY) -m pytest tests

# Paraphrases, typos and negatives via the configured LLM -> data/train/ (long run, resumable).
dataset: knowledge
	PYTHONPATH=../tools $(PY) -m pipeline.dataset .cache/knowledge.de.json data/test/fragen.de.jsonl data/train

# Mirror the working tree to R.A.L.F. (keeps .cache/excerpt, drops other caches/venvs;
# R.A.L.F. keeps its own .venv, node_modules, .cache/* and .llm.env).
ralf-sync:
	rsync -a --delete \
		--include='/chatbot/.cache/' --include='/chatbot/.cache/excerpt/***' \
		--exclude='/chatbot/.cache/*' \
		--exclude='node_modules/' --exclude='.venv/' --exclude='/.llm.env' \
		--exclude='.git' --exclude='.superpowers' --exclude='/docs/_build' \
		--exclude='__pycache__' --exclude='.pytest_cache' \
		../ $(RALF):$(RALF_DIR)/

ralf-fetch:
	rsync -a $(RALF):$(RALF_DIR)/chatbot/data/train/ data/train/
