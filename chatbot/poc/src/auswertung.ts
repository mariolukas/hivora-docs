import type { Treffer } from "../../core/src/erkenner";

export const UNBEKANNT = "unbekannt";

export type Zeile = { erwartet: string; auchRichtig?: string[]; treffer: Treffer[] };
export type Metriken = { top1: number; top3: number; unbekanntRichtig: number };

/**
 * Per-row verdict.
 * unknown row (erwartet == "unbekannt"): right if there are no hits, the best score is below
 *   `schwelle`, or the top id is "unbekannt"; top1/top3 both mean "recognized as unknown".
 * known row: a hit needs best score >= schwelle and the id in erwartet + auchRichtig
 *   (top1: first hit; top3: any of the first three). A below-threshold answer is a miss.
 */
export function bewerte(z: Zeile, schwelle: number): { unbekannt: boolean; top1: boolean; top3: boolean } {
  const best = z.treffer[0];
  if (z.erwartet === UNBEKANNT) {
    const ok = !best || best.score < schwelle || best.id === UNBEKANNT;
    return { unbekannt: true, top1: ok, top3: ok };
  }
  if (!best || best.score < schwelle) return { unbekannt: false, top1: false, top3: false };
  const ok = new Set([z.erwartet, ...(z.auchRichtig ?? [])]);
  return {
    unbekannt: false,
    top1: ok.has(best.id),
    top3: z.treffer.slice(0, 3).some((t) => ok.has(t.id)),
  };
}

const anteil = (n: number, von: number): number => (von === 0 ? 0 : n / von);

export function auswerten(zeilen: Zeile[], schwelle: number): Metriken {
  let bekannt = 0, t1 = 0, t3 = 0, unbekannt = 0, ur = 0;
  for (const z of zeilen) {
    const b = bewerte(z, schwelle);
    if (b.unbekannt) { unbekannt += 1; if (b.top1) ur += 1; }
    else { bekannt += 1; if (b.top1) t1 += 1; if (b.top3) t3 += 1; }
  }
  return { top1: anteil(t1, bekannt), top3: anteil(t3, bekannt), unbekanntRichtig: anteil(ur, unbekannt) };
}

/** Threshold in 0.00..1.00 (step 0.01) maximizing (top1 + unbekanntRichtig) / 2; the median of ties. */
export function kalibriere(zeilen: Zeile[]): number {
  let besteWert = -1;
  let beste: number[] = [];
  for (let i = 0; i <= 100; i += 1) {
    const m = auswerten(zeilen, i / 100);
    const wert = (m.top1 + m.unbekanntRichtig) / 2;
    if (wert > besteWert + 1e-12) { besteWert = wert; beste = [i]; }
    else if (Math.abs(wert - besteWert) <= 1e-12) beste.push(i);
  }
  return beste[Math.floor((beste.length - 1) / 2)] / 100;
}
