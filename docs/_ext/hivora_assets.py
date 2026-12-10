"""Language fallback for images under ``_assets/<product>/<language>/``.

Pages reference images language-neutrally, e.g. ``/_assets/sense/foo.png``.
Sphinx resolves that through ``figure_language_filename`` to
``/_assets/sense/<language>/foo.png``. If no variant exists for the build
language, this extension points the image at the German variant
(``/_assets/sense/de/foo.png``), German being the source language.

The hook runs on ``doctree-read`` before Sphinx's own ImageCollector
(priority 500), so the collector then registers the fallback file.
"""

import os

from docutils import nodes
from sphinx.application import Sphinx

FALLBACK_LANGUAGE = "de"


def _exists(env, uri: str, docname: str) -> bool:
    _, abspath = env.relfn2path(uri, docname)
    return os.path.exists(abspath)


def _filename_for_language(uri: str, env, language: str) -> str:
    """Like Sphinx's get_image_filename_for_language, for any language."""
    root, ext = os.path.splitext(uri)
    dirname = os.path.dirname(root)
    docpath = os.path.dirname(env.current_document.docname)
    return env.config.figure_language_filename.format(
        root=root,
        ext=ext,
        path=dirname and dirname + "/",
        basename=os.path.basename(root),
        docpath=docpath and docpath + "/",
        language=language,
    )


def fallback_images(app: Sphinx, doctree: nodes.document) -> None:
    env = app.env
    language = env.config.language or FALLBACK_LANGUAGE
    if language == FALLBACK_LANGUAGE:
        return
    docname = env.current_document.docname

    for node in doctree.findall(nodes.image):
        uri = node["uri"]
        if uri.startswith("data:") or "://" in uri or uri.endswith(".*"):
            continue
        if _exists(env, _filename_for_language(uri, env, language), docname):
            continue  # language-specific variant present
        if _exists(env, uri, docname):
            continue  # neutral file present

        fallback = _filename_for_language(uri, env, FALLBACK_LANGUAGE)
        if _exists(env, fallback, docname):
            rel, _ = env.relfn2path(fallback, docname)
            node["uri"] = "/" + rel


def setup(app: Sphinx) -> dict:
    app.connect("doctree-read", fallback_images, priority=400)
    return {"parallel_read_safe": True, "parallel_write_safe": True}
