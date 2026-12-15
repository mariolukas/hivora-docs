import json
from pathlib import Path

from pipeline.testexport import export_testset
from pipeline.testset import load_testset, split

CHATBOT = Path(__file__).resolve().parent.parent
TESTSET = CHATBOT / "data" / "test" / "fragen.de.jsonl"


def test_halves_match_split(tmp_path):
    out = tmp_path / "test.de.json"
    export_testset(TESTSET, out)
    rows = json.loads(out.read_text(encoding="utf-8"))
    calib, measure = split(load_testset(TESTSET))
    assert len(rows) == len(calib) + len(measure)
    assert {r["frage"] for r in rows if r["haelfte"] == "kalibrierung"} == {r["frage"] for r in calib}
    assert {r["frage"] for r in rows if r["haelfte"] == "messung"} == {r["frage"] for r in measure}
    assert {r["haelfte"] for r in rows} == {"kalibrierung", "messung"}


def test_optional_fields_are_kept(tmp_path):
    out = tmp_path / "test.de.json"
    export_testset(TESTSET, out)
    rows = json.loads(out.read_text(encoding="utf-8"))
    assert any("auch_richtig" in r for r in rows)
    assert all("kontext" in r for r in rows if r["typ"] == "folgefrage")
