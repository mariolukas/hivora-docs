"""Language resolution for images under ``_assets/<product>/<language>/``.

Pages reference images language-neutrally, e.g. ``/_assets/sense/foo.png`` or,
for images in a subfolder, ``/_assets/sense/montage/foo.webp``. This extension
points each image at

1. ``/_assets/<product>/<language>/<sub…>/<name>`` for the build language,
2. the neutral file itself, if it exists,
3. ``/_assets/<product>/de/<sub…>/<name>``, German being the source language.

Sphinx's own ``figure_language_filename`` puts the language directly before
the file name (``montage/de/foo.webp``), which does not match the asset layout
for subfolders, so the language directory is inserted after the product here.
Other image paths keep the plain ``figure_language_filename`` fallback to German.

The hook runs on ``doctree-read`` before Sphinx's own ImageCollector
(priority 500), so the collector then registers the resolved file.
"""

import os

from docutils import nodes
from sphinx.application import Sphinx

FALLBACK_LANGUAGE = "de"
ASSETS = "/_assets/"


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


def asset_for_language(uri: str, language: str) -> str | None:
    """``/_assets/<product>/<rest>`` -> ``/_assets/<product>/<language>/<rest>``."""
    if not uri.startswith(ASSETS):
        return None
    product, sep, rest = uri[len(ASSETS):].partition("/")
    if not sep or not rest:
        return None
    return f"{ASSETS}{product}/{language}/{rest}"


def _candidates(uri: str, env, language: str) -> list[str]:
    """Paths to try in order; the neutral ``uri`` is checked between them."""
    own = asset_for_language(uri, language)
    if own is not None:
        return [own, uri, asset_for_language(uri, FALLBACK_LANGUAGE)]
    return [_filename_for_language(uri, env, language), uri,
            _filename_for_language(uri, env, FALLBACK_LANGUAGE)]


def resolve_images(app: Sphinx, doctree: nodes.document) -> None:
    env = app.env
    language = env.config.language or FALLBACK_LANGUAGE
    docname = env.current_document.docname

    for node in doctree.findall(nodes.image):
        uri = node["uri"]
        if uri.startswith("data:") or "://" in uri or uri.endswith(".*"):
            continue
        for candidate in _candidates(uri, env, language):
            if _exists(env, candidate, docname):
                if candidate != uri:
                    rel, _ = env.relfn2path(candidate, docname)
                    node["uri"] = "/" + rel
                break


def setup(app: Sphinx) -> dict:
    app.connect("doctree-read", resolve_images, priority=400)
    return {"parallel_read_safe": True, "parallel_write_safe": True}
