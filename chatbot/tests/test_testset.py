import json
from pathlib import Path

import pytest

from pipeline.normalize import normalize
from pipeline.testset import TYPES, load_testset, split

CHATBOT = Path(__file__).resolve().parent.parent
TESTSET = CHATBOT / "data" / "test" / "fragen.de.jsonl"
KNOWLEDGE = CHATBOT / ".cache" / "knowledge.de.json"

needs_cache = pytest.mark.skipif(
    not KNOWLEDGE.exists(),
    reason=f"{KNOWLEDGE} missing; run `make -C chatbot excerpt knowledge`")


@pytest.fixture(scope="module")
def rows():
    return load_testset(TESTSET)


@pytest.fixture(scope="module")
def knowledge():
    return {e["id"]: e for e in json.loads(KNOWLEDGE.read_text(encoding="utf-8"))}


def _jaccard(a: str, b: str) -> float:
    ta, tb = set(normalize(a).split()), set(normalize(b).split())
    return len(ta & tb) / len(ta | tb) if ta | tb else 0.0


@needs_cache
def test_expected_ids_exist(rows, knowledge):
    missing = [r["erwartet"] for r in rows
               if r["erwartet"] != "unbekannt" and r["erwartet"] not in knowledge]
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


def test_questions_unique(rows):
    qs = [normalize(r["frage"]) for r in rows]
    assert len(qs) == len(set(qs))


@needs_cache
def test_not_a_copy(rows, knowledge):
    copies = [(r["frage"], knowledge[r["erwartet"]]["titel"]) for r in rows
              if r["erwartet"] != "unbekannt"
              and _jaccard(r["frage"], knowledge[r["erwartet"]]["titel"]) >= 0.6]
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
