import copy
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from pipeline.dialogs import extract_dialogs, main, validate_dialog

HERE = Path(__file__).parent
CHATBOT = HERE.parent
FIXTURE = HERE / "fixtures" / "dialoge"
FIXTURE_PAGE = FIXTURE / "04-Anleitungen" / "dialog-beispiel.md"
EXPECTED = HERE / "fixtures" / "dialog-beispiel.json"
KNOWLEDGE = CHATBOT / "poc" / "public" / "artefakte" / "knowledge.de.json"
# The worktree and hivora-docs both sit next to hivora-agentur and hivora-obsidian.
AGENTUR = CHATBOT.parent.parent / "hivora-agentur"
VAULT_PAGE = CHATBOT.parent.parent / "hivora-obsidian" / "Hivora" / "04-Anleitungen" / "dialog-locktopf-offline.md"
YAML_BLOCK = re.compile(r"^```yaml\n.*?^```\n", re.S | re.M)


@pytest.fixture(scope="module")
def ids():
    return {e["id"] for e in json.loads(KNOWLEDGE.read_text(encoding="utf-8"))}


@pytest.fixture()
def dialog():
    return extract_dialogs(FIXTURE)[0]


def test_extract_dialog_from_excerpt():
    dialoge = extract_dialogs(FIXTURE)
    assert len(dialoge) == 1
    d = dialoge[0]
    assert d["id"] == "dialog/locktopf-wird-offline-angezeigt"
    assert d["start"] == "nacht"  # the first yaml block wins
    assert d["schritte"]["strom"]["merkt"] == "stromversorgung"


def test_extract_matches_shared_fixture():
    """tests/fixtures/dialog-beispiel.json is what poc/test/dialog.test.ts runs on."""
    assert extract_dialogs(FIXTURE) == [json.loads(EXPECTED.read_text(encoding="utf-8"))]


def test_extract_skips_non_dialog_and_internal_pages(tmp_path):
    d = tmp_path / "04-Anleitungen"
    d.mkdir()
    page = FIXTURE_PAGE.read_text(encoding="utf-8")
    (d / "dialog-intern.md").write_text(page.replace("freigabe: öffentlich", "freigabe: intern"), "utf-8")
    (d / "anleitung.md").write_text(page.replace("type: Dialog", "type: Playbook"), "utf-8")
    assert extract_dialogs(tmp_path) == []
    assert [x["id"] for x in extract_dialogs(tmp_path, entwurf=True)] == ["dialog/locktopf-wird-offline-angezeigt"]


def test_fixture_is_valid(dialog, ids):
    assert validate_dialog(dialog, ids) == []


def test_validate_missing_start(dialog, ids):
    del dialog["start"]
    assert any("start" in f for f in validate_dialog(dialog, ids))


def test_validate_unknown_step(dialog, ids):
    dialog["schritte"]["nacht"]["optionen"][1]["weiter"] = "gibts_nicht"
    fehler = validate_dialog(dialog, ids)
    assert any("gibts_nicht" in f for f in fehler), fehler


def test_validate_unknown_step_after_entry(dialog, ids):
    dialog["schritte"]["powerbank"]["weiter"] = "gibts_nicht"
    assert any("gibts_nicht" in f for f in validate_dialog(dialog, ids))


def test_validate_unknown_entry(dialog, ids):
    dialog["schritte"]["wlan_neu"]["eintrag"] = "faq/gibt-es-nicht"
    fehler = validate_dialog(dialog, ids)
    assert any("faq/gibt-es-nicht" in f for f in fehler), fehler


def test_validate_step_without_content(dialog, ids):
    dialog["schritte"]["team"] = {}
    assert any("team" in f for f in validate_dialog(dialog, ids))


def test_validate_unreachable(dialog, ids):
    dialog["schritte"]["insel"] = {"eintrag": "faq/was-ist-hornetlog", "ende": True}
    fehler = validate_dialog(dialog, ids)
    assert any("insel" in f and "unreachable" in f for f in fehler), fehler


def test_validate_entry_chain(dialog, ids):
    """An entry step may only continue to a question: the interpreter shows one entry per turn."""
    dialog["schritte"]["powerbank"]["weiter"] = "team"
    assert any("powerbank" in f for f in validate_dialog(dialog, ids))


def test_validate_question_without_options(dialog, ids):
    dialog["schritte"]["wlan"]["optionen"] = []
    assert any("wlan" in f for f in validate_dialog(dialog, ids))


def test_validate_does_not_mutate(dialog, ids):
    before = copy.deepcopy(dialog)
    validate_dialog(dialog, ids)
    assert dialog == before


def test_cli_writes_public_dialogs(tmp_path):
    out = tmp_path / "dialoge.de.json"
    assert main([str(FIXTURE), str(KNOWLEDGE), str(out)]) == 0
    assert json.loads(out.read_text(encoding="utf-8")) == extract_dialogs(FIXTURE)


def test_cli_fails_on_invalid_dialog(tmp_path):
    d = tmp_path / "04-Anleitungen"
    d.mkdir()
    page = FIXTURE_PAGE.read_text(encoding="utf-8").replace("weiter: team", "weiter: nirgends")
    (d / "dialog-kaputt.md").write_text(page, "utf-8")
    out = tmp_path / "dialoge.de.json"
    assert main([str(tmp_path), str(KNOWLEDGE), str(out)]) == 1
    assert not out.exists()


def _yaml_block(text: str) -> str:
    m = YAML_BLOCK.search(text)
    assert m, "no yaml block"
    return m.group(0)


EXCERPT_PAGES = [pytest.param(FIXTURE_PAGE, id="fixture")]
if VAULT_PAGE.exists():
    EXCERPT_PAGES.append(pytest.param(VAULT_PAGE, id="vault-draft"))


@pytest.mark.skipif(not (AGENTUR / "pyproject.toml").exists(), reason="hivora-agentur is not next to hivora-docs")
@pytest.mark.skipif(shutil.which("uv") is None, reason="uv is not installed")
@pytest.mark.parametrize("page", EXCERPT_PAGES)
def test_excerpt_keeps_yaml_block(tmp_path, page):
    """The dialog page, marked public, goes through hivora-excerpt; its yaml block must survive byte for byte."""
    text = page.read_text(encoding="utf-8")
    text = re.sub(r"^freigabe: .*$", "freigabe: öffentlich", text, count=1, flags=re.M)
    vault = tmp_path / "vault"
    (vault / "04-Anleitungen").mkdir(parents=True)
    (vault / "04-Anleitungen" / page.name).write_text(text, encoding="utf-8")
    out = tmp_path / "excerpt"
    subprocess.run(["uv", "run", "--offline", "--project", str(AGENTUR), "hivora-excerpt",
                    "--vault", str(vault), "--out", str(out)], check=True, capture_output=True)
    copied = (out / "04-Anleitungen" / page.name).read_text(encoding="utf-8")
    assert _yaml_block(copied).encode("utf-8") == _yaml_block(text).encode("utf-8")
    assert extract_dialogs(out)[0]["schritte"] == extract_dialogs(vault)[0]["schritte"]
