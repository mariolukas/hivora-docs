"""The docs chat widget is opt-in.

Without HIVORA_CHATBOT=1 a build ships no chatbot file at all (docs.hivora.eu, de and en): the
widget and PoC trees live in docs/_static_chatbot/, which conf.py adds to html_static_path only
with the variable or on the Read the Docs branch build "chatbot-poc". The loader is linked only
with HIVORA_CHATBOT=1 and in the German build.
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
    clean = {k: v for k, v in os.environ.items()
             if not k.startswith("HIVORA_CHATBOT") and k != "READTHEDOCS_VERSION_NAME"}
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


def test_no_chatbot_files_without_the_variable(ohne):
    assert not list((ohne / "_static").glob("chatbot*"))
    assert not list(ohne.glob("**/_static_chatbot"))


def test_no_chatbot_files_in_the_english_default_build(tmp_path):
    out = build(tmp_path / "html", {}, "-D", "language=en")
    assert not list((out / "_static").glob("chatbot*"))
    assert "chatbot/loader.js" not in (out / "index.html").read_text(encoding="utf-8")


def test_rtd_branch_build_ships_the_poc_page_without_the_loader(tmp_path):
    out = build(tmp_path / "html", {"READTHEDOCS_VERSION_NAME": "chatbot-poc"})
    assert (out / "_static/chatbot-poc/index.html").is_file()
    for page in ("index.html", "sense/montage.html"):
        assert "chatbot/loader.js" not in (out / page).read_text(encoding="utf-8"), page


def test_loader_on_every_german_page_with_the_variable(mit):
    for page in ("index.html", "sense/montage.html"):
        html = (mit / page).read_text(encoding="utf-8")
        assert LOADER in html, page
    assert (mit / LOADER).is_file()
    assert (mit / "_static/chatbot/widget.js").is_file()
    assert (mit / "_static/chatbot-poc/index.html").is_file()


def test_no_draft_dialogs_without_the_draft_variable(mit):
    assert not list(mit.glob("**/*.entwurf.json"))


def test_live_beta_build_has_no_draft_dialog(mit):
    """docs.hivora.eu beta = HIVORA_CHATBOT=1 without HIVORA_CHATBOT_ENTWURF: no draft at all."""
    assert not (mit / "_static/chatbot/artefakte/dialoge.entwurf.json").exists()
    assert not list(mit.glob("**/dialoge.entwurf.json"))
    if ENTWURF.is_file():  # a local draft exists: none of its dialog ids may leak into the output
        import json

        ids = [d["id"] for d in json.loads(ENTWURF.read_text(encoding="utf-8"))]
        for f in (mit / "_static/chatbot").rglob("*.json"):
            text = f.read_text(encoding="utf-8")
            assert not any(i in text for i in ids), f


def test_no_loader_in_other_languages(tmp_path):
    out = build(tmp_path / "html", {"HIVORA_CHATBOT": "1"}, "-D", "language=en")
    assert "chatbot/loader.js" not in (out / "index.html").read_text(encoding="utf-8")


@pytest.mark.skipif(not ENTWURF.is_file(), reason="no local draft (make -C chatbot dialog-entwurf)")
def test_draft_dialogs_only_in_the_local_preview_build(tmp_path):
    out = build(tmp_path / "html", {"HIVORA_CHATBOT": "1", "HIVORA_CHATBOT_ENTWURF": "1"})
    assert (out / "_static/chatbot/artefakte/dialoge.entwurf.json").read_bytes() == ENTWURF.read_bytes()
    assert not list((DOCS / "_static_chatbot").glob("**/*.entwurf.json"))
