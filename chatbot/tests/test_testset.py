import json
from difflib import SequenceMatcher
from pathlib import Path

import pytest

from pipeline.normalize import normalize
from pipeline.testset import TYPES, load_testset, split

CHATBOT = Path(__file__).resolve().parent.parent
TESTSET = CHATBOT / "data" / "test" / "fragen.de.jsonl"
# The local build (make knowledge) if present, else the committed shipped copy (same entries).
_CACHE = CHATBOT / ".cache" / "knowledge.de.json"
KNOWLEDGE = _CACHE if _CACHE.exists() else CHATBOT / "poc" / "public" / "artefakte" / "knowledge.de.json"


@pytest.fixture(scope="module")
def rows():
    return load_testset(TESTSET)


@pytest.fixture(scope="module")
def knowledge():
    return {e["id"]: e for e in json.loads(KNOWLEDGE.read_text(encoding="utf-8"))}


def _accepted(row):
    """All ids that count as a hit: erwartet plus auch_richtig."""
    return [row["erwartet"], *row.get("auch_richtig", [])]


def _chars(a: str, b: str) -> float:
    """Character-level similarity; catches titles copied with typos."""
    return SequenceMatcher(None, normalize(a), normalize(b)).ratio()


def _jaccard(a: str, b: str) -> float:
    ta, tb = set(normalize(a).split()), set(normalize(b).split())
    return len(ta & tb) / len(ta | tb) if ta | tb else 0.0


def test_expected_ids_exist(rows, knowledge):
    missing = [i for r in rows if r["erwartet"] != "unbekannt"
               for i in _accepted(r) if i not in knowledge]
    assert not missing


def test_size(rows):
    assert len(rows) >= 120
    assert sum(r["erwartet"] == "unbekannt" for r in rows) >= 25


def test_row_shape(rows):
    for r in rows:
        assert r["typ"] in TYPES, r
        assert r["frage"].strip(), r
        assert ("kontext" in r) == (r["typ"] == "folgefrage"), r
    assert sum(r["typ"] == "folgefrage" for r in rows) <= 10


def test_auch_richtig_shape(rows):
    with_also = [r for r in rows if "auch_richtig" in r]
    assert with_also
    for r in with_also:
        also = r["auch_richtig"]
        assert r["erwartet"] != "unbekannt", r
        assert also and all(isinstance(i, str) and i for i in also), r
        assert r["erwartet"] not in also and len(set(also)) == len(also), r


TWINS = {  # FAQ entry -> problem entry covering the same case
    "faq/das-upgrade-auf-pro-oder-unterstuetzer-klappt-nicht":
        "problem/upgrade-auf-unterstuetzer-nicht-moeglich",
    "faq/der-locktopf-erkennt-wespen-als-asiatische-hornisse-was-kann-ich-tun":
        "problem/wespen-oder-europaeische-hornissen-als-asiatische-hornisse-erkannt",
    "faq/meine-powerbank-schaltet-sich-nachts-ab-was-tun":
        "problem/powerbank-schaltet-ab-locktopf-ist-morgens-aus",
    "faq/kann-ich-das-live-bild-der-kamera-sehen": "problem/live-bild-gespiegelt-oder-verdreht",
}


def test_twin_pairs_prefer_problem(rows):
    """When both twins are accepted, erwartet is the problem entry."""
    for r in rows:
        accepted = set(_accepted(r))
        for faq, problem in TWINS.items():
            if {faq, problem} <= accepted:
                assert r["erwartet"] == problem, r


def test_load_rejects_bad_auch_richtig(tmp_path):
    p = tmp_path / "t.jsonl"
    p.write_text('{"frage": "x", "erwartet": "faq/a", "typ": "direkt", "auch_richtig": "faq/b"}\n',
                 "utf-8")
    with pytest.raises(ValueError, match="auch_richtig"):
        load_testset(p)


def test_questions_unique(rows):
    qs = [normalize(r["frage"]) for r in rows]
    assert len(qs) == len(set(qs))


def test_not_a_copy(rows, knowledge):
    copies = [(r["frage"], knowledge[i]["titel"]) for r in rows
              if r["erwartet"] != "unbekannt" for i in _accepted(r)
              if _jaccard(r["frage"], knowledge[i]["titel"]) >= 0.6
              or _chars(r["frage"], knowledge[i]["titel"]) >= 0.8]
    assert not copies


def test_split_stable(rows):
    a1, b1 = split(rows)
    a2, b2 = split(rows)
    assert a1 == a2 and b1 == b2
    assert len(a1) >= 50 and len(b1) >= 50
    assert len(a1) + len(b1) == len(rows)


def test_split_depends_on_seed(rows):
    assert split(rows, seed="poc")[0] != split(rows, seed="other")[0]


def test_load_rejects_bad_type(tmp_path):
    p = tmp_path / "t.jsonl"
    p.write_text('{"frage": "x", "erwartet": "unbekannt", "typ": "quatsch"}\n', "utf-8")
    with pytest.raises(ValueError, match="quatsch"):
        load_testset(p)
