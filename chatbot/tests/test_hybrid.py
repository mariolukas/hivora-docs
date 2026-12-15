import json
import math
from pathlib import Path

import numpy as np
import pytest

from pipeline import hybrid

FIXTURE = Path(__file__).parent / "fixtures" / "hybrid.json"


def test_grams_pad_words_after_normalize():
    assert hybrid.grams("Größe!", (3,)) == {" gr": 1, "gro": 1, "roe": 1, "oes": 1, "ess": 1, "sse": 1, "se ": 1}
    assert hybrid.grams("ab ab", (3, 4)) == {" ab": 2, "ab ": 2, " ab ": 2}


def test_vokabular_min_df_and_smooth_idf():
    vocab, idf = hybrid.vokabular(["abc", "abd", "xyz"], ns=(3,), min_df=2)
    assert vocab == [" ab"]  # only gram in >= 2 docs
    assert idf[0] == pytest.approx(math.log(4 / 3) + 1)


def test_tfidf_sublinear_and_l2():
    vocab, idf = [" ab", "ab "], np.array([1.0, 2.0])
    idx, val = hybrid.tfidf("ab ab", {g: i for i, g in enumerate(vocab)}, idf, ns=(3,))
    raw = np.array([1 + math.log(2), (1 + math.log(2)) * 2])
    assert list(idx) == [0, 1]
    assert val == pytest.approx(raw / np.linalg.norm(raw))
    idx, val = hybrid.tfidf("zzz", {g: i for i, g in enumerate(vocab)}, idf, ns=(3,))
    assert len(idx) == 0


def toy():
    entries = [{"id": "faq/akku", "titel": "Powerbank leer", "text": "Lade die Powerbank am Locktopf."},
               {"id": "faq/wlan", "titel": "WLAN einrichten", "text": "Öffne die Einstellungen des Locktopfs."}]
    rows = [{"text": t, "id": "faq/akku"} for t in ("powerbank leer", "akku leer locktopf", "powerbank geht aus")]
    rows += [{"text": t, "id": "faq/wlan"} for t in ("wlan einrichten", "wlan passwort locktopf", "wlan geht nicht")]
    rows += [{"text": t, "id": "unbekannt"} for t in ("wetter morgen", "fussball heute", "kochen rezept")]
    return entries, rows


def fake_embed(texts):
    v = np.array([[t.count("a"), t.count("e"), 1.0] for t in texts], dtype=np.float32)
    return v / np.linalg.norm(v, axis=1, keepdims=True)


def test_trainiere_recognizes_training_topics_and_unknown():
    entries, rows = toy()
    m = hybrid.trainiere(rows, entries, fake_embed, ns=(3,), min_df=1, C=10.0, ew=0.5)
    assert m.klassen == ["faq/akku", "faq/wlan", "unbekannt"]
    p = m.wahrscheinlichkeiten("powerbank leer?", fake_embed(["powerbank leer?"])[0])
    assert max(p, key=p.get) == "faq/akku"
    assert sum(p.values()) == pytest.approx(1.0)


def test_export_roundtrip_int8(tmp_path):
    entries, rows = toy()
    m = hybrid.trainiere(rows, entries, fake_embed, ns=(3,), min_df=1, C=10.0, ew=0.5)
    files = hybrid.exportiere(m, tmp_path)
    assert sorted(files) == ["hybrid/gewichte.i8.bin", "hybrid/modell.json"]
    m2 = hybrid.lade(tmp_path)
    for q in ("wlan passwort", "wetter", "powerbank"):
        e = fake_embed([q])[0]
        a, b = m.wahrscheinlichkeiten(q, e), m2.wahrscheinlichkeiten(q, e)
        assert max(a, key=a.get) == max(b, key=b.get)
        assert a == pytest.approx(b, abs=0.02)


def test_shared_fixture_matches_python():
    """tests/fixtures/hybrid.json is the parity contract for poc/src/hybrid.ts."""
    fx = json.loads(FIXTURE.read_text(encoding="utf-8"))
    m = hybrid.HybridModell.aus_json(fx["modell"], np.array(fx["gewichte"], dtype=np.int8))
    for c in fx["cases"]:
        p = m.wahrscheinlichkeiten(c["q"], np.array(c["emb"], dtype=np.float32))
        assert hybrid.top(p) == [tuple(x) for x in c["out"]] or (
            [i for i, _ in hybrid.top(p)] == [i for i, _ in c["out"]]
            and [s for _, s in hybrid.top(p)] == pytest.approx([s for _, s in c["out"]], abs=1e-9))


ART = Path(__file__).resolve().parent.parent / "poc" / "public" / "artefakte"


@pytest.mark.skipif(not (ART / "hybrid" / "modell.json").exists(), reason="no exported artifacts")
def test_artifact_fixture_matches_shipped_model():
    """tests/fixtures/hybrid-artefakte.json = Python full path on the shipped artifacts (10
    calibration questions); poc/test/hybrid-artefakte.test.ts checks the browser path against it."""
    cases = json.loads((Path(__file__).parent / "fixtures" / "hybrid-artefakte.json").read_text(encoding="utf-8"))
    erk = hybrid.aus_artefakten(ART)
    assert len(cases) == 10
    for c in cases:
        out = erk(c["q"])
        assert [i for i, _ in out] == [i for i, _ in c["out"]], c["q"]
        assert [s for _, s in out] == pytest.approx([s for _, s in c["out"]], abs=1e-9)
