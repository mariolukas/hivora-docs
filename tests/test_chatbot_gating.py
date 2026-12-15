"""The docs chat widget loader is opt-in: only HIVORA_CHATBOT=1 and the German build get it.

Read the Docs builds without the variable, so docs.hivora.eu never shows the button.
"""

import os
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
DOCS = REPO / "docs"
SPHINX_BUILD = Path(sys.executable).parent / "sphinx-build"
LOADER = "_static/chatbot/loader.js"
ENTWURF = REPO / "chatbot" / "poc" / "public" / "artefakte" / "dialoge.entwurf.json"


def build(out: Path, env: dict[str, str], *extra: str) -> Path:
    clean = {k: v for k, v in os.environ.items() if not k.startswith("HIVORA_CHATBOT")}
    result = subprocess.run(
        [str(SPHINX_BUILD), "-b", "html", "-q", "-W", *extra, str(DOCS), str(out)],
        capture_output=True, text=True, env={**clean, **env},
    )
    assert result.returncode == 0, result.stderr
    return out


@pytest.fixture(scope="module")
def ohne(tmp_path_factory):
    return build(tmp_path_factory.mktemp("ohne") / "html", {})


@pytest.fixture(scope="module")
def mit(tmp_path_factory):
    return build(tmp_path_factory.mktemp("mit") / "html", {"HIVORA_CHATBOT": "1"})


def test_no_loader_without_the_variable(ohne):
    for page in ("index.html", "sense/montage.html", "search.html"):
        assert "chatbot/loader.js" not in (ohne / page).read_text(encoding="utf-8"), page


def test_no_draft_dialogs_without_the_variable(ohne):
    assert not list(ohne.glob("**/*.entwurf.json"))


def test_loader_on_every_german_page_with_the_variable(mit):
    for page in ("index.html", "sense/montage.html"):
        html = (mit / page).read_text(encoding="utf-8")
        assert LOADER in html, page
    assert (mit / LOADER).is_file()


def test_no_draft_dialogs_without_the_draft_variable(mit):
    assert not list(mit.glob("**/*.entwurf.json"))


def test_no_loader_in_other_languages(tmp_path):
    out = build(tmp_path / "html", {"HIVORA_CHATBOT": "1"}, "-D", "language=en")
    assert "chatbot/loader.js" not in (out / "index.html").read_text(encoding="utf-8")


@pytest.mark.skipif(not ENTWURF.is_file(), reason="no local draft (make -C chatbot dialog-entwurf)")
def test_draft_dialogs_only_in_the_local_preview_build(tmp_path):
    out = build(tmp_path / "html", {"HIVORA_CHATBOT": "1", "HIVORA_CHATBOT_ENTWURF": "1"})
    assert (out / "_static/chatbot/artefakte/dialoge.entwurf.json").read_bytes() == ENTWURF.read_bytes()
    assert not list((DOCS / "_static").glob("**/*.entwurf.json"))
