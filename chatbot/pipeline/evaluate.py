"""Offline evaluator for recognizer experiments; reproduces poc/src/auswertung.ts exactly.

Hits are (id, score) tuples, best first. Only the calibration half may be used offline:
`messe` calibrates AND evaluates on the half it is given, so its numbers are optimistic and are
never reported as measurement results (those come from the browser run only).
"""
from __future__ import annotations

UNBEKANNT = "unbekannt"


def bewerte(z: dict, schwelle: float) -> dict:
    hits = z["treffer"]
    best = hits[0] if hits else None
    if z["erwartet"] == UNBEKANNT:
        ok = best is None or best[1] < schwelle or best[0] == UNBEKANNT
        return {"unbekannt": True, "top1": ok, "top3": ok}
    if best is None or best[1] < schwelle:
        return {"unbekannt": False, "top1": False, "top3": False}
    ok = {z["erwartet"], *z.get("auch_richtig", [])}
    return {"unbekannt": False, "top1": best[0] in ok, "top3": any(i in ok for i, _ in hits[:3])}


def auswerten(zeilen: list[dict], schwelle: float) -> dict:
    bekannt = t1 = t3 = unbekannt = ur = 0
    for z in zeilen:
        b = bewerte(z, schwelle)
        if b["unbekannt"]:
            unbekannt += 1
            ur += b["top1"]
        else:
            bekannt += 1
            t1 += b["top1"]
            t3 += b["top3"]
    q = lambda n, d: 0 if d == 0 else n / d  # noqa: E731
    return {"top1": q(t1, bekannt), "top3": q(t3, bekannt), "unbekanntRichtig": q(ur, unbekannt)}


def kalibriere(zeilen: list[dict]) -> float:
    """Threshold 0.00..1.00 (step 0.01) maximizing (top1 + unbekanntRichtig) / 2; median of ties."""
    best_val, best = -1.0, []
    for i in range(101):
        m = auswerten(zeilen, i / 100)
        val = (m["top1"] + m["unbekanntRichtig"]) / 2
        if val > best_val + 1e-12:
            best_val, best = val, [i]
        elif abs(val - best_val) <= 1e-12:
            best.append(i)
    return best[(len(best) - 1) // 2] / 100


def messe(fragen: list[dict], erkenne, haelfte: str = "kalibrierung", schwelle: float | None = None) -> dict:
    """Calibrate (unless `schwelle` is given) and evaluate on one half, folgefrage excluded."""
    zeilen = [{**f, "treffer": erkenne(f["frage"])} for f in fragen
              if f["haelfte"] == haelfte and f["typ"] != "folgefrage"]
    s = kalibriere(zeilen) if schwelle is None else schwelle
    return {**auswerten(zeilen, s), "schwelle": s, "n": len(zeilen), "zeilen": zeilen}
