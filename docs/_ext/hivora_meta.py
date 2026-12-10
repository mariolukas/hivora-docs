"""Frontmatter check for content pages.

Every page needs the MyST frontmatter fields in ``REQUIRED``. Problems are
logged as Sphinx warnings once all sources are read.
"""

import datetime
import re

from docutils import nodes
from sphinx.application import Sphinx
from sphinx.util import logging

logger = logging.getLogger(__name__)

REQUIRED = ("produkt", "zusammenfassung", "stand")
PRODUKTE = {"cloud", "app", "sense", "select", "allgemein"}


def check_metadata(docname: str, meta: dict) -> list[str]:
    """Return one message per problem found in a page's frontmatter."""
    problems = []
    for field in REQUIRED:
        if meta.get(field) in (None, ""):
            problems.append(f"{docname}: missing field '{field}'")

    produkt = meta.get("produkt")
    if produkt not in (None, "") and produkt not in PRODUKTE:
        problems.append(f"{docname}: invalid produkt '{produkt}'")

    stand = meta.get("stand")
    if stand not in (None, ""):
        if isinstance(stand, datetime.date):
            pass  # YAML dates are parsed to date objects
        else:
            try:
                datetime.date.fromisoformat(str(stand))
            except ValueError:
                problems.append(
                    f"{docname}: invalid stand '{stand}' (expected YYYY-MM-DD)"
                )
    return problems


_INLINE_MARKUP = [
    (re.compile(r"!?\[([^\]]*)\]\([^)]*\)"), r"\1"),  # links and images
    (re.compile(r"(\*\*|__)(.+?)\1"), r"\2"),  # strong
    (re.compile(r"(?<![\w*])([*_])(?=\S)(.+?)(?<=\S)\1(?![\w*])"), r"\2"),  # emphasis
    (re.compile(r"`+([^`]+)`+"), r"\1"),  # inline code
]


def plain_text(text: str) -> str:
    """Strip inline MyST markup so ``zusammenfassung`` is plain text.

    The summary is documented as plain text. This makes the metadata the same
    in every language: with ``language = "de"`` docutils parses the field
    (markup already gone), otherwise the raw frontmatter string remains.
    """
    for pattern, replacement in _INLINE_MARKUP:
        text = pattern.sub(replacement, text)
    return " ".join(text.split())


def _take_abstract(app: Sphinx, doctree: nodes.document) -> None:
    """Keep ``zusammenfassung`` in the metadata and out of the page.

    With ``language = "de"`` docutils knows ``zusammenfassung`` as the German
    name of the bibliographic field "abstract" and turns it into a visible
    topic instead of leaving it in the frontmatter. Move its text back into
    ``env.metadata``, where the check (and later consumers) expect it.
    """
    for node in list(doctree.children):
        if isinstance(node, nodes.topic) and "abstract" in node["classes"]:
            paragraphs = [c.astext() for c in node.children if isinstance(c, nodes.paragraph)]
            app.env.metadata.setdefault(app.env.docname, {})["zusammenfassung"] = " ".join(
                paragraphs
            )
            doctree.remove(node)
    meta = app.env.metadata.get(app.env.docname)
    if meta and isinstance(meta.get("zusammenfassung"), str):
        meta["zusammenfassung"] = plain_text(meta["zusammenfassung"])


def _check_all(app: Sphinx, env) -> list[str]:
    for docname in sorted(env.found_docs):
        for problem in check_metadata(docname, env.metadata.get(docname, {})):
            logger.warning(problem, location=docname)
    return []


def setup(app: Sphinx) -> dict:
    # Priority above 500: after Sphinx's MetadataCollector has filled env.metadata.
    app.connect("doctree-read", _take_abstract, priority=900)
    app.connect("env-updated", _check_all)
    return {"version": "0.1", "parallel_read_safe": True}
