"""Sphinx configuration for the Hivora handbook (docs.hivora.eu)."""

import os
import sys
from datetime import datetime
from pathlib import Path

# Project-local Sphinx extensions live in _ext/.
sys.path.insert(0, str(Path(__file__).parent / "_ext"))

project = "Hivora"
author = "Hivora Team"
copyright = f"{datetime.now().year}, {author}"

extensions = [
    "myst_parser",
    "sphinx.ext.autosectionlabel",
    "sphinxcontrib.youtube",
    "hivora_assets",
    "hivora_meta",
    "hivora_rag",
]

# Section labels are prefixed with the page ("sense/montage:Title") so equal
# headings on different pages do not clash.
autosectionlabel_prefix_document = True

# -- MyST ---------------------------------------------------------------------
myst_enable_extensions = ["colon_fence", "deflist", "attrs_inline", "attrs_block"]
myst_heading_anchors = 3

source_suffix = {".md": "markdown"}

# Drafts are kept in the repo but not built yet: the cloud pages go live in
# a later step, the app page waits for the HornetLog documentation, the
# configuration page and glossary are still placeholders.
exclude_patterns = [
    "_build",
    "_assets",
    "locale",
    "sense/konfiguration.md",
    "hilfe/glossar.md",
    "cloud/einfuehrung.md",
    "cloud/konto.md",
    "cloud/locktoepfe.md",
    "cloud/sichtungen.md",
    "app/hornetlog.md",
]

# -- Internationalisation -----------------------------------------------------
# German is the source language; other languages are built with
# ``-D language=<code>`` (Read the Docs sets it per project).
language = "de"
locale_dirs = ["locale/"]
gettext_compact = False

# Language-dependent images: pages reference ``/_assets/<product>/foo.png``,
# Sphinx loads ``/_assets/<product>/<language>/foo.png``. If that variant is
# missing, the hivora_assets extension falls back to the German one.
figure_language_filename = "{path}{language}/{basename}{ext}"

# -- HTML output (Shibuya) ----------------------------------------------------
html_theme = "shibuya"
html_title = "Hivora"
html_static_path = ["_static"]
html_css_files = ["hivora-shibuya.css"]
html_logo = "_static/hivora-logo.svg"
html_favicon = "_static/hivora-logo.svg"

html_theme_options = {
    "accent_color": "amber",  # fine-tuned to the Hivora amber in hivora-shibuya.css
    "color_mode": "auto",
    "show_ai_links": False,
}

# -- Canonical URL ------------------------------------------------------------
# Base for absolute links (also used by the RAG export). Read the Docs sets
# READTHEDOCS_CANONICAL_URL per project and language; elsewhere it is derived
# from the build language, which may be overridden with ``-D language=<code>``
# and is therefore only known in ``config-inited``.
html_baseurl = os.environ.get("READTHEDOCS_CANONICAL_URL", "")


def _default_baseurl(app, config):
    if not config.html_baseurl:
        config.html_baseurl = f"https://docs.hivora.eu/{config.language}/latest/"


def setup(app):
    app.connect("config-inited", _default_baseurl)
