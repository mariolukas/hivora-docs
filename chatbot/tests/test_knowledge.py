import json
from pathlib import Path

import pytest

from pipeline.knowledge import Entry, assert_public, extract_entries, write_knowledge

HERE = Path(__file__).parent
FIXTURE = HERE / "fixtures" / "excerpt"
CACHE = HERE.parent / ".cache"
COMMITTED = HERE.parent / "poc" / "public" / "artefakte" / "knowledge.de.json"
# The local build (make knowledge) if present, else the committed shipped copy (same entries).
KNOWLEDGE = CACHE / "knowledge.de.json" if (CACHE / "knowledge.de.json").exists() else COMMITTED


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
    (d / "bekannte-probleme-und-loesungen.md").write_text("# P\n", "utf-8")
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


def test_real_excerpt_is_public():
    """The local excerpt (make excerpt) if present; without it, the entries built from it."""
    if (CACHE / "excerpt").exists():
        es = [(e.titel, e.text) for e in extract_entries(CACHE / "excerpt")]
    else:
        es = [(e["titel"], e["text"]) for e in json.loads(COMMITTED.read_text("utf-8"))]
    assert es
    for titel, text in es:
        assert_public(titel + "\n" + text)


def test_real_knowledge_counts():
    data = json.loads(KNOWLEDGE.read_text("utf-8"))
    assert sum(d["art"] == "faq" for d in data) >= 60
    assert sum(d["art"] == "problem" for d in data) >= 10


def _faq_and_problem(tmp_path, problem_body):
    d = tmp_path / "04-Anleitungen"
    d.mkdir()
    (d / "support-faq.md").write_text("# T\n\n## Allgemein\n\n### F\n\na\n", "utf-8")
    (d / "bekannte-probleme-und-loesungen.md").write_text(
        "# P\n\n## S\n\n### Ein Problem\n\n| | |\n| --- | --- |\n" + problem_body, "utf-8")
    return tmp_path


def _geloest(tmp_path, stand_row):
    root = _faq_and_problem(tmp_path, "| **Symptom** | x |\n" + stand_row)
    return next(e for e in extract_entries(root) if e.art == "problem").geloest


@pytest.mark.parametrize("row,expected", [
    ("| **Stand** | behoben ab 1.6.0 |\n", True),
    ("| **Stand** | **Gelöst.** ok |\n", True),
    ("| **Stand** | Lösung vorhanden. Details |\n", True),
    ("| **Stand** | Im gemeldeten Fall gelöst (11.11.2026) |\n", False),
    ("| **Stand** | **offen** |\n", False),
    ("", False),
])
def test_stand_prefixes(tmp_path, row, expected):
    assert _geloest(tmp_path, row) is expected


def test_user_report_rows_are_dropped(tmp_path):
    root = _faq_and_problem(tmp_path, (
        "| **Symptom** | s |\n| **Lösung (Nutzerbericht)** | geheimer Tipp |\n"
        "| **Nutzerbericht** | noch ein Tipp |\n| **Lösung** | bare |\n"
        "| **Lösung (Hivora-Team)** | team |\n| **Stand** | offen |\n"))
    text = next(e for e in extract_entries(root) if e.art == "problem").text
    assert "Nutzerbericht" not in text and "geheimer" not in text
    assert "**Lösung:** bare" in text
    assert "**Lösung (Hivora-Team):** team" in text and "**Symptom:** s" in text


@pytest.mark.parametrize("missing", ["support-faq.md", "bekannte-probleme-und-loesungen.md"])
def test_missing_page_raises(tmp_path, missing):
    root = _faq_and_problem(tmp_path, "| **Symptom** | x |\n")
    (root / "04-Anleitungen" / missing).unlink()
    with pytest.raises(FileNotFoundError):
        extract_entries(root)
