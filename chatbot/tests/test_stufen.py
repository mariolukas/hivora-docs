"""Three-tier simulation (offline, not part of the gate)."""
from pipeline.stufen import auswerten, simuliere, stufe, waehle_tief


def test_stufe_tiers_and_suggestions_skip_unknown():
    hits = [("a", 0.5), ("unbekannt", 0.2), ("b", 0.1), ("c", 0.1), ("d", 0.05)]
    assert stufe(hits, 0.4, 0.2) == ("direkt", ["a"])
    assert stufe(hits, 0.6, 0.2) == ("vorschlag", ["a", "b", "c"])
    assert stufe(hits, 0.8, 0.6) == ("unbekannt", [])
    assert stufe([("unbekannt", 0.9), ("a", 0.05)], 0.4, 0.0) == ("unbekannt", [])
    assert stufe([], 0.4, 0.2) == ("unbekannt", [])


def test_auswerten_counts_known_and_unknown_rows():
    rows = [
        {"erwartet": "a", "treffer": [("a", 0.9)]},                       # direkt richtig
        {"erwartet": "a", "treffer": [("b", 0.9)]},                       # direkt falsch
        {"erwartet": "a", "treffer": [("b", 0.3), ("a", 0.2)]},           # vorschlag richtig
        {"erwartet": "x", "auch_richtig": ["c"], "treffer": [("b", 0.3), ("c", 0.2)]},
        {"erwartet": "a", "treffer": [("b", 0.3)]},                       # vorschlag falsch
        {"erwartet": "a", "treffer": [("a", 0.1)]},                       # unbekannt
        {"erwartet": "unbekannt", "treffer": [("a", 0.1)]},
        {"erwartet": "unbekannt", "treffer": [("a", 0.3)]},
        {"erwartet": "unbekannt", "treffer": [("a", 0.9)]},
    ]
    r = auswerten(rows, 0.5, 0.2)
    assert r["bekannt"] == {"direkt_richtig": 1, "direkt_falsch": 1, "vorschlag_richtig": 2,
                            "vorschlag_falsch": 1, "unbekannt": 1}
    assert r["unbekannt"] == {"unbekannt": 1, "vorschlag": 1, "direkt": 1}
    assert r["anteil_bekannt"]["vorschlag_richtig"] == 2 / 6
    assert r["bekannt_roh"] == {"top1": 2, "top3": 4, "unbekannt_top1": 1, "unbekannt_top3": 1}


def test_waehle_tief_is_smallest_value_keeping_the_unknown_floor():
    unk = [{"erwartet": "unbekannt", "treffer": [("a", s)]} for s in (0.05, 0.1, 0.2, 0.3, 0.35)]
    # 4 of 5 must stay below tief: tief must exceed 0.3 -> 0.31
    assert waehle_tief(unk, 0.4, 0.80) == 0.31
    # floor unreachable below hoch -> no suggestion band
    assert waehle_tief(unk, 0.2, 0.80) == 0.2


def test_simuliere_uses_only_kalibrierung_for_thresholds():
    def row(frage, erwartet, haelfte):
        return {"frage": frage, "erwartet": erwartet, "typ": "direkt", "haelfte": haelfte}
    hits = {"k1": [("a", 0.9)], "k2": [("unbekannt", 0.9)], "m1": [("a", 0.2), ("b", 0.1)]}
    fragen = [row("k1", "a", "kalibrierung"), row("k2", "unbekannt", "kalibrierung"),
              row("m1", "a", "messung"), {**row("f", "a", "messung"), "typ": "folgefrage"}]
    r = simuliere(fragen, lambda q: hits.get(q, []))
    assert r["kalibrierung"]["bekannt_n"] == 1 and r["messung"]["bekannt_n"] == 1
    assert 0 <= r["tief"] <= r["hoch"]
