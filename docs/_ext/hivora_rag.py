"""RAG export: one JSONL line per page section for the support agent.

After an HTML build, ``<outdir>/_rag/chunks.jsonl`` holds one chunk per
level-2 section of every content page, plus one intro chunk per page for the
text before the first H2. Level-3+ sections belong to their H2 chunk.

Chunk ids and URLs use the anchors Sphinx wrote into the HTML (the section's
first ``ids`` entry), never a self-made slug. The intro chunk uses the id of
the page's top-level section (the H1), so its URL is ``<page>.html#<h1-id>``.
Texts come from the resolved doctrees, i.e. after translation: an English
build exports English text.
"""

import datetime
import json
from pathlib import Path

from docutils import nodes
from sphinx import addnodes
from sphinx.application import Sphinx
from sphinx.util import logging

logger = logging.getLogger(__name__)

SKIPPED = (
    nodes.comment,
    nodes.system_message,
    nodes.target,
    nodes.substitution_definition,
    nodes.raw,
    addnodes.toctree,
)


def _is_toctree_wrapper(node: nodes.Node) -> bool:
    """The resolved doctree wraps a (visible) toctree in a compound node."""
    return isinstance(node, nodes.compound) and "toctree-wrapper" in node.get("classes", [])


def _text(node: nodes.Node) -> str:
    """Plain text of a node, image alt texts included, headings included."""
    if isinstance(node, nodes.Text):
        return node.astext()
    if isinstance(node, SKIPPED) or _is_toctree_wrapper(node):
        return ""
    if isinstance(node, nodes.image):
        return node.get("alt", "")
    separator = "" if isinstance(node, nodes.TextElement) else "\n"
    parts = [_text(child) for child in node.children]
    return separator.join(p for p in parts if p)


def _clean(text: str) -> str:
    lines = [" ".join(line.split()) for line in text.splitlines()]
    return "\n".join(line for line in lines if line)


def _body_text(nodes_: list[nodes.Node]) -> str:
    return _clean("\n".join(t for t in (_text(n) for n in nodes_) if t))


def _iso(stand) -> str:
    if isinstance(stand, (datetime.date, datetime.datetime)):
        return stand.isoformat()[:10]
    return str(stand or "")


def chunks_for_doctree(
    docname: str, doctree, meta: dict, base_url: str, language: str
) -> list[dict]:
    """Return the RAG chunks of one page (empty chunks are dropped)."""
    if not base_url.endswith("/"):
        base_url += "/"
    page_url = f"{base_url}{docname}.html"
    common = {
        "sprache": language,
        "produkt": meta.get("produkt", ""),
        "thema": meta.get("thema", ""),
        "gilt_fuer": meta.get("gilt_fuer", ""),
        "stand": _iso(meta.get("stand")),
        "zusammenfassung": meta.get("zusammenfassung", ""),
    }

    def make(titel: str, abschnitt: str, anchor: str, text: str) -> dict:
        return {
            "id": f"{docname}#{anchor}",
            **common,
            "titel": titel,
            "abschnitt": abschnitt,
            "text": text,
            "url": f"{page_url}#{anchor}",
        }

    chunks = []
    top_sections = [n for n in doctree.children if isinstance(n, nodes.section)]
    page_title = top_sections[0].next_node(nodes.title).astext() if top_sections else ""
    for top in top_sections:
        children = [c for c in top.children if not isinstance(c, nodes.title)]
        intro = [c for c in children if not isinstance(c, nodes.section)]
        text = _body_text(intro)
        if text:
            chunks.append(make(page_title, "", top["ids"][0], text))
        for sub in (c for c in children if isinstance(c, nodes.section)):
            heading = sub.next_node(nodes.title).astext()
            body = _body_text([c for c in sub.children if not isinstance(c, nodes.title)])
            if body:
                chunks.append(make(page_title, heading, sub["ids"][0], body))
    return chunks


def _write_chunks(app: Sphinx, exception) -> None:
    if exception is not None or app.builder.format != "html":
        return
    env = app.env
    base_url = app.config.html_baseurl
    lines = []
    for docname in sorted(env.found_docs):
        meta = env.metadata.get(docname, {})
        if "orphan" in meta:
            continue
        # Resolved doctree: cross-references ({doc}, {ref}) carry their link
        # text instead of the raw target path.
        doctree = env.get_and_resolve_doctree(docname, app.builder)
        for chunk in chunks_for_doctree(docname, doctree, meta, base_url, app.config.language):
            lines.append(json.dumps(chunk, ensure_ascii=False))
    out = Path(app.outdir) / "_rag" / "chunks.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(line + "\n" for line in lines), encoding="utf-8")
    logger.info("RAG export: %d chunks -> %s", len(lines), out)


def setup(app: Sphinx) -> dict:
    app.connect("build-finished", _write_chunks)
    return {"version": "0.1", "parallel_read_safe": True}
