"""Offline simulation of the three-tier answer UX (design 6.2 / 9.2) for one recognizer.

Not part of the PoC gate. Uses the parity-proven Python path (`hybrid.aus_artefakten`), so the
hits are those the browser computes.

Tiers for one question, given hits (id, score), best first:
- "direkt": best id is an entry and its score >= `hoch` -> answer directly;
- "vorschlag": best id is an entry and `tief` <= score < `hoch` -> "Meintest du ...?" with the
  first three entry ids among the hits ("unbekannt" skipped);
- "unbekannt": no hits, best id is "unbekannt", or score < `tief` -> "not known".

Threshold rule, fixed on the kalibrierung half before the messung half is looked at:
- `hoch` = the existing calibrated threshold (`evaluate.kalibriere` on kalibrierung, which is
  what the browser page uses);
- `tief` = the smallest value in 0.00..hoch (step 0.01) for which at least `MIN_UNBEKANNT` of
  the unknown kalibrierung rows still end in tier "unbekannt". Smaller `tief` means more
  suggestions; the unknown share can only fall as `tief` falls, so this is the most permissive
  suggestion band that keeps the unknown floor of the gate.

Output also holds `messung_nur_hoch` (two tiers, today's page) and `messung_nur_tief` (two tiers
with `tief` as the only threshold, i.e. "maximize direct answers subject to the unknown floor").

Usage: python -m pipeline.stufen <test.de.json> <artefakte dir> [<out.json>]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from .evaluate import UNBEKANNT, kalibriere

MIN_UNBEKANNT = 0.80


def stufe(treffer: list[tuple[str, float]], hoch: float, tief: float) -> tuple[str, list[str]]:
    best = treffer[0] if treffer else None
    if best is None or best[0] == UNBEKANNT or best[1] < tief:
        return "unbekannt", []
    if best[1] >= hoch:
        return "direkt", [best[0]]
    return "vorschlag", [i for i, _ in treffer if i != UNBEKANNT][:3]


def auswerten(zeilen: list[dict], hoch: float, tief: float) -> dict:
    """Counts per outcome. Known rows: direkt_richtig, direkt_falsch, vorschlag_richtig (a right
    id among the suggestions), vorschlag_falsch, unbekannt. Unknown rows: unbekannt (right),
    vorschlag, direkt. `bekannt_roh`: known rows whose raw top 1 / top 3 (no threshold) holds a
    right id, overall and among those that ended in tier "unbekannt"."""
    bekannt = dict.fromkeys(("direkt_richtig", "direkt_falsch", "vorschlag_richtig",
                             "vorschlag_falsch", "unbekannt"), 0)
    unbekannt = dict.fromkeys(("unbekannt", "vorschlag", "direkt"), 0)
    roh = dict.fromkeys(("top1", "top3", "unbekannt_top1", "unbekannt_top3"), 0)
    for z in zeilen:
        s, ids = stufe(z["treffer"], hoch, tief)
        if z["erwartet"] == UNBEKANNT:
            unbekannt[s] += 1
            continue
        ok = {z["erwartet"], *z.get("auch_richtig", [])}
        r1 = bool(z["treffer"]) and z["treffer"][0][0] in ok
        r3 = any(i in ok for i, _ in z["treffer"][:3])
        roh["top1"] += r1
        roh["top3"] += r3
        if s == "unbekannt":
            bekannt["unbekannt"] += 1
            roh["unbekannt_top1"] += r1
            roh["unbekannt_top3"] += r3
        else:
            bekannt[f"{s}_{'richtig' if any(i in ok for i in ids) else 'falsch'}"] += 1
    nb, nu = sum(bekannt.values()), sum(unbekannt.values())
    return {"hoch": hoch, "tief": tief, "bekannt_n": nb, "unbekannt_n": nu,
            "bekannt": bekannt, "unbekannt": unbekannt, "bekannt_roh": roh,
            "anteil_bekannt": {k: (v / nb if nb else 0) for k, v in bekannt.items()},
            "anteil_unbekannt": {k: (v / nu if nu else 0) for k, v in unbekannt.items()}}


def waehle_tief(zeilen: list[dict], hoch: float, min_unbekannt: float = MIN_UNBEKANNT) -> float:
    for i in range(round(hoch * 100) + 1):
        t = i / 100
        if auswerten(zeilen, hoch, t)["anteil_unbekannt"]["unbekannt"] >= min_unbekannt - 1e-12:
            return t
    return hoch


def simuliere(fragen: list[dict], erkenne) -> dict:
    """Thresholds from the kalibrierung half only, then both halves (folgefrage excluded)."""
    halb = {h: [{**f, "treffer": erkenne(f["frage"])} for f in fragen
                if f["haelfte"] == h and f["typ"] != "folgefrage"]
            for h in ("kalibrierung", "messung")}
    hoch = kalibriere(halb["kalibrierung"])
    tief = waehle_tief(halb["kalibrierung"], hoch)
    return {"regel": {"hoch": "evaluate.kalibriere on kalibrierung",
                      "tief": f"smallest value with unknown share >= {MIN_UNBEKANNT} on kalibrierung"},
            "hoch": hoch, "tief": tief,
            "kalibrierung": auswerten(halb["kalibrierung"], hoch, tief),
            "messung": auswerten(halb["messung"], hoch, tief),
            "messung_nur_hoch": auswerten(halb["messung"], hoch, hoch),
            "messung_nur_tief": auswerten(halb["messung"], tief, tief)}


def main() -> None:
    if len(sys.argv) not in (3, 4):
        sys.exit("usage: python -m pipeline.stufen <test.de.json> <artefakte dir> [<out.json>]")
    from .hybrid import aus_artefakten

    fragen = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    res = simuliere(fragen, aus_artefakten(Path(sys.argv[2])))
    text = json.dumps(res, ensure_ascii=False, indent=1) + "\n"
    if len(sys.argv) == 4:
        Path(sys.argv[3]).parent.mkdir(parents=True, exist_ok=True)
        Path(sys.argv[3]).write_text(text, encoding="utf-8")
    print(text, end="")


if __name__ == "__main__":
    main()
