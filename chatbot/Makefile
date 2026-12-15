# Build targets for the chatbot knowledge base.
VAULT ?= ../../hivora-obsidian/Hivora
# On R.A.L.F. use: make EXCERPT=/srv/hivora/public-excerpt knowledge
EXCERPT ?= .cache/excerpt
PY ?= ../.venv/bin/python

.PHONY: excerpt knowledge test

excerpt:
	uv run --project ../../hivora-agentur hivora-excerpt --vault $(VAULT) --out .cache/excerpt

knowledge:
	$(PY) -m pipeline.knowledge $(EXCERPT) .cache/knowledge.de.json

test:
	$(PY) -m pytest tests
