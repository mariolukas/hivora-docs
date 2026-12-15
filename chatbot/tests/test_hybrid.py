import math

import pytest

from pipeline import hybrid


def test_grams_pad_words_after_normalize():
    g = hybrid.grams("Größe!", (3,))
    assert g == {" gr": 1, "gro": 1, "roe": 1, "oes": 1, "ess": 1, "sse": 1, "se ": 1}


def test_grams_counts_repeats_and_skips_short_n():
    g = hybrid.grams("ab ab", (3, 4))
    assert g == {" ab": 2, "ab ": 2, " ab ": 2}


def test_index_cosine_and_negative_row_max():
    docs = {"a": "powerbank akku", "b": "wlan router"}
    neg = ["wetter morgen", "powerbank wetter"]
    ix = hybrid.CharIndex(docs, neg, (3,))
    s = ix.scores("powerbank")
    assert s["a"] > 0.5 and s["b"] == 0
    assert 0 < s["unbekannt"] < 1
    assert hybrid.CharIndex(docs, [], (3,)).scores("powerbank")["unbekannt"] == 0
    assert ix.scores("xyz qqq") == {"a": 0.0, "b": 0.0, "unbekannt": 0.0}


def test_idf_smooth():
    ix = hybrid.CharIndex({"a": "abc", "b": "abd"}, [], (3,))
    assert ix.idf[" ab"] == pytest.approx(math.log(3 / 3) + 1)
    assert ix.idf["abc"] == pytest.approx(math.log(3 / 2) + 1)


def test_softmax_and_mix():
    p = hybrid.softmax({"a": 1.0, "b": 0.0}, 1.0)
    assert p["a"] == pytest.approx(math.e / (math.e + 1))
    m = hybrid.mische({"a": 1.0, "b": 0.0}, {"a": 0.0, "b": 1.0}, 0.25)
    assert m == {"a": 0.25, "b": 0.75}


def test_erkenne_combines_and_returns_top5():
    params = {"a": 0.5, "t1": 0.05, "t2": 0.05}
    char = {"a": 0.9, "b": 0.1, "unbekannt": 0.0}
    emb = {"a": 0.8, "b": 0.7, "unbekannt": 0.2}
    out = hybrid.kombiniere(char, emb, params)
    assert out[0][0] == "a" and 0 < out[0][1] <= 1
    assert [i for i, _ in out] == ["a", "b", "unbekannt"]
    assert sum(s for _, s in out) == pytest.approx(1.0)


def test_klassen_docs_uses_titles_text_and_rows():
    entries = [{"id": "faq/a", "titel": "Titel A", "text": "Text A"}]
    rows = [{"text": "frage a", "id": "faq/a"}, {"text": "wetter", "id": "unbekannt"}]
    docs, neg = hybrid.klassen_docs(entries, rows, titel_gewicht=2)
    assert docs == {"faq/a": "Titel A Titel A Text A frage a"}
    assert neg == ["wetter"]


def test_shared_fixture_matches_python():
    """tests/fixtures/hybrid.json is the parity contract for poc/src/hybrid.ts."""
    import json
    from pathlib import Path
    fx = json.loads((Path(__file__).parent / "fixtures" / "hybrid.json").read_text(encoding="utf-8"))
    ix = hybrid.CharIndex(fx["docs"], fx["neg"], tuple(fx["ns"]))
    for c in fx["cases"]:
        assert ix.scores(c["q"]) == pytest.approx(c["char"], abs=1e-9)
        out = hybrid.kombiniere(c["char"], c["emb"], fx["params"])
        assert [i for i, _ in out] == [i for i, _ in c["out"]]
        assert [s for _, s in out] == pytest.approx([s for _, s in c["out"]], abs=1e-9)
