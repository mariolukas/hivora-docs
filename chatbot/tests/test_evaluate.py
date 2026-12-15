"""The offline evaluator must reproduce poc/src/auswertung.ts (same cases as auswertung.test.ts)."""
import pytest

from pipeline.evaluate import auswerten, kalibriere, messe


def t(i, s):
    return (i, s)


KNOWN = [
    {"erwartet": "a", "treffer": [t("a", 0.9), t("b", 0.1)]},
    {"erwartet": "b", "treffer": [t("c", 0.8), t("b", 0.7), t("a", 0.1)]},
    {"erwartet": "c", "treffer": [t("d", 0.9), t("e", 0.5), t("f", 0.4), t("c", 0.3)]},
]


def test_top1_top3_known():
    r = auswerten(KNOWN, 0.5)
    assert r["top1"] == pytest.approx(1 / 3)
    assert r["top3"] == pytest.approx(2 / 3)
    assert r["unbekanntRichtig"] == 0


def test_below_threshold_is_miss_and_equal_counts():
    rows = [{"erwartet": "a", "treffer": [t("a", 0.4)]}]
    assert auswerten(rows, 0.5)["top1"] == 0
    assert auswerten(rows, 0.3)["top1"] == 1
    rows = [{"erwartet": "a", "treffer": [t("a", 0.5)]}, {"erwartet": "unbekannt", "treffer": [t("a", 0.5)]}]
    r = auswerten(rows, 0.5)
    assert r["top1"] == 1 and r["unbekanntRichtig"] == 0


def test_unknown_rules_and_auch_richtig():
    rows = [
        {"erwartet": "unbekannt", "treffer": [t("a", 0.4)]},
        {"erwartet": "unbekannt", "treffer": [t("unbekannt", 0.95)]},
        {"erwartet": "unbekannt", "treffer": []},
        {"erwartet": "unbekannt", "treffer": [t("a", 0.9)]},
    ]
    assert auswerten(rows, 0.5)["unbekanntRichtig"] == pytest.approx(0.75)
    assert auswerten([{"erwartet": "a", "auch_richtig": ["z"], "treffer": [t("z", 0.9)]}], 0.5)["top1"] == 1
    assert auswerten([{"erwartet": "a", "treffer": [t("unbekannt", 0.9), t("a", 0.8)]}], 0.5)["top1"] == 0


def test_kalibriere_between_distributions_median_of_ties():
    rows = ([{"erwartet": "a", "treffer": [t("a", s)]} for s in (0.8, 0.85, 0.9, 0.95)]
            + [{"erwartet": "unbekannt", "treffer": [t("a", s)]} for s in (0.1, 0.2, 0.25, 0.3)])
    s = kalibriere(rows)
    assert 0.3 < s <= 0.8
    assert s == 0.55  # ties 0.31..0.80, median index like the TS code


def test_messe_excludes_folgefrage_and_splits_halves():
    fragen = [
        {"frage": "x", "erwartet": "a", "typ": "direkt", "haelfte": "kalibrierung"},
        {"frage": "y", "erwartet": "unbekannt", "typ": "fachfremd", "haelfte": "kalibrierung"},
        {"frage": "z", "erwartet": "a", "typ": "folgefrage", "haelfte": "kalibrierung", "kontext": "k"},
        {"frage": "w", "erwartet": "a", "typ": "direkt", "haelfte": "messung"},
    ]
    scores = {"x": [("a", 0.9)], "y": [("a", 0.2)], "z": [("b", 0.9)], "w": [("a", 0.9)]}
    r = messe(fragen, lambda q: scores[q], haelfte="kalibrierung")
    assert r["n"] == 2 and r["top1"] == 1 and r["unbekanntRichtig"] == 1
