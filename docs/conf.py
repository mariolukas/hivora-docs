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

# Drafts are kept in the repo but not built yet: the app page waits for the
# HornetLog documentation, the configuration page and glossary are still
# placeholders.
exclude_patterns = [
    "_build",
    "_assets",
    "_static_chatbot",
    "locale",
    "sense/konfiguration.md",
    "hilfe/glossar.md",
    "app/hornetlog.md",
    "select/index.md",  # Hivora Select is not part of the docs yet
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
# Chatbot files (widget and PoC page, see chatbot/README.md) live outside _static/ so the
# default build (docs.hivora.eu, de and en) ships none of them. They are copied to
# _static/chatbot/ and _static/chatbot-poc/ only for a local build with HIVORA_CHATBOT=1 or the
# Read the Docs branch build "chatbot-poc" (PoC page for the phone test; the widget loader
# stays off there unless HIVORA_CHATBOT=1, see _chatbot_loader below).
if (os.environ.get("HIVORA_CHATBOT") == "1"
        or os.environ.get("READTHEDOCS_VERSION_NAME") == "chatbot-poc"):
    html_static_path.append("_static_chatbot")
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


# -- Chat widget (local preview only) ------------------------------------------
# The loader (a floating button, see chatbot/widget/) is added only when the
# build runs with HIVORA_CHATBOT=1 and in German. Read the Docs never sets the
# variable, so docs.hivora.eu shows no button. With HIVORA_CHATBOT_ENTWURF=1 the
# gitignored draft dialogs (make -C chatbot dialog-entwurf) are copied into this
# build's output only, never into docs/_static_chatbot.
_CHATBOT_ENTWURF = (
    Path(__file__).parent.parent / "chatbot" / "poc" / "public" / "artefakte" / "dialoge.entwurf.json"
)


def _chatbot_enabled(config) -> bool:
    return os.environ.get("HIVORA_CHATBOT") == "1" and config.language == "de"


def _chatbot_loader(app, config):
    if _chatbot_enabled(config):
        config.html_js_files = [*config.html_js_files, ("chatbot/loader.js", {"defer": "defer"})]


def _chatbot_entwurf(app, exception):
    if exception or app.builder.format != "html" or not _chatbot_enabled(app.config):
        return
    if os.environ.get("HIVORA_CHATBOT_ENTWURF") == "1" and _CHATBOT_ENTWURF.is_file():
        import shutil

        target = Path(app.outdir) / "_static" / "chatbot" / "artefakte" / _CHATBOT_ENTWURF.name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(_CHATBOT_ENTWURF, target)


def setup(app):
    app.connect("config-inited", _default_baseurl)
    app.connect("config-inited", _chatbot_loader)
    app.connect("build-finished", _chatbot_entwurf)
