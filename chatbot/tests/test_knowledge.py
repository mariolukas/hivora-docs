import json
from pathlib import Path

import pytest

from pipeline.knowledge import Entry, assert_public, extract_entries, write_knowledge

HERE = Path(__file__).parent
FIXTURE = HERE / "fixtures" / "excerpt"
CACHE = HERE.parent / ".cache"


@pytest.fixture(scope="module")
def entries():
    return {e.id: e for e in extract_entries(FIXTURE)}


def by_title(entries, start):
    return next(e for e in entries.values() if e.titel.startswith(start))


def test_faq_entry_fields(entries):
    e = by_title(entries, "Warum ist der Locktopf nachts nicht erreichbar")
    assert e.id == "faq/warum-ist-der-locktopf-nachts-nicht-erreichbar-oder-offline"
    assert e.art == "faq" and e.produkt == "sense" and e.geloest is None
    assert e.text.startswith("Das ist der Nachtmodus")


def test_faq_products(entries):
    assert by_title(entries, "Was ist HornetLog").produkt == "app"
    assert by_title(entries, "Was brauche ich für die Registrierung").produkt == "cloud"


def test_problem_open(entries):
    e = by_title(entries, "Synchronisation und Live-Bild")
    assert e.art == "problem" and e.geloest is False
    assert e.id.startswith("problem/")
    assert "**Symptom:**" in e.text and "**Stand:**" in e.text


def test_problem_solved(entries):
    assert by_title(entries, "Nur ein Bild wird synchronisiert").geloest is True


def test_problem_unconfirmed_is_open(entries):
    assert by_title(entries, "Nach einigen Minuten an der Powerbank").geloest is False


def test_problem_without_table_is_skipped(entries):
    assert not any(e.titel == "Synchronisation nur mit Strom" for e in entries.values())


def test_duplicate_ids_fail(tmp_path):
    d = tmp_path / "04-Anleitungen"
    d.mkdir()
    (d / "support-faq.md").write_text(
        "# T\n\n## Allgemein\n\n### Was kostet's?\n\na\n\n### Was kostet s\n\nb\n", "utf-8")
    with pytest.raises(ValueError, match="Was kostet"):
        extract_entries(tmp_path)


def test_assert_public_rejects_footnote():
    with pytest.raises(ValueError):
        assert_public("x[^a]")
    with pytest.raises(ValueError):
        assert_public("freigabe: intern")
    assert_public("alles in Ordnung")


def test_write_knowledge(tmp_path):
    out = tmp_path / "k.json"
    write_knowledge([Entry("faq/a", "faq", "app", "A", "t", "/q", None)], out)
    assert json.loads(out.read_text("utf-8"))[0]["id"] == "faq/a"


@pytest.mark.skipif(not (CACHE / "excerpt").exists(), reason=".cache/excerpt missing; run make excerpt")
def test_real_excerpt_is_public():
    es = extract_entries(CACHE / "excerpt")
    assert es
    for e in es:
        assert_public(e.titel + "\n" + e.text)


@pytest.mark.skipif(not (CACHE / "knowledge.de.json").exists(), reason=".cache/knowledge.de.json missing; run make knowledge")
def test_real_knowledge_counts():
    data = json.loads((CACHE / "knowledge.de.json").read_text("utf-8"))
    assert sum(d["art"] == "faq" for d in data) >= 60
    assert sum(d["art"] == "problem" for d in data) >= 10
