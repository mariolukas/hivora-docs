import os
from datetime import datetime

project = "Hivora"
author = "Hivora Team"
copyright = f"{datetime.now().year}, {author}"

extensions = [
    "sphinx.ext.autosectionlabel",
    "sphinx.ext.githubpages",
]

templates_path = ["_templates"]

# Cloud- und HornetLog-Kapitel sind vorerst aus der Menuestruktur genommen.
# Die Quelldateien bleiben erhalten und werden nur nicht gebaut; zum
# Reaktivieren hier austragen und die Toctrees in ``index.rst`` ergaenzen.
exclude_patterns = [
    "_build",
    "locale",
    "README_DOCS.md",
    "configuration.rst",
    "terminology.rst",
    "cloud_introduction.rst",
    "cloud_account.rst",
    "cloud_locktoepfe.rst",
    "cloud_sichtungen.rst",
    "cloud_hornetlog.rst",
]

# Quellsprache; wird beim Build pro Sprache via ``-D language=<code>``
# (bzw. durch Read the Docs) überschrieben.
language = "de"
locale_dirs = ["locale/"]
gettext_compact = False

# Sprachabhängige Bilder: Referenzen im Quelltext bleiben neutral
# (``_static/aufbauanleitung/bild.png``) und werden je Sprache aus dem
# passenden Unterordner geladen – ``.../de/bild.png`` bzw. ``.../en/bild.png``.
# Fehlt eine Sprachvariante, greift Sphinx auf die neutrale Referenz zurück.
figure_language_filename = "{path}{language}/{basename}{ext}"

html_theme = "sphinx_rtd_theme"
html_static_path = ["_static"]
html_css_files = ["hivora-cloud-theme.css", "pygments-dark.css"]
html_js_files = ["js/hivora-theme.js"]

# Wortmarke wie im Frontend-Header: Logo plus Schriftzug "Hivora".
html_logo = "_static/hivora-logo.svg"
html_favicon = "_static/hivora-logo.svg"

# ``style_nav_header_background`` ist hier bewusst nicht gesetzt: die Option
# schreibt eine feste Farbe als Inline-Style in den Sidebar-Kopf und liesse
# sich im Dunkelmodus nicht mehr ueberschreiben. Die Farbe kommt aus
# _static/hivora-cloud-theme.css.
html_theme_options = {
    "logo_only": False,
    "collapse_navigation": False,
    "navigation_depth": 3,
    "sticky_navigation": True,
    "prev_next_buttons_location": "bottom",
}

# Verfügbare Sprachen für den eigenen Umschalter (GitHub Pages).
# DE liegt im Wurzelverzeichnis, weitere Sprachen im Unterordner ``<code>/``.
languages = [
    ("Deutsch", ""),
    ("English", "en"),
]

# Basispfad der GitHub-Pages-Seite (Projektseite -> "/<repo>").
# Lokal per ``DOCS_BASE_PATH=""`` überschreibbar. Auf Read the Docs wird der
# Umschalter ausgeblendet (RTD liefert ein eigenes Sprach-Flyout).
html_context = {
    "languages": languages,
    "base_path": os.environ.get("DOCS_BASE_PATH", "/hivora-sense"),
    "current_language": language,
}
