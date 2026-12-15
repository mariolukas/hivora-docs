// Pseudo-thinking delay shown before an answer.

export type Denkart = "antwort" | "unbekannt" | "dialog";
const DENK = { basis: 700, proZeichen: 8, max: 1800, unbekannt: 600, dialog: 500, jitter: 0.15, reduziert: 0.5 };

/**
 * Pseudo-thinking delay in ms before an answer is shown: 700 ms + 8 ms per answer character
 * (cap 1800 ms), "weiß ich nicht" 600 ms, dialog step 500 ms; ±15 % jitter from `zufall()` in
 * [0, 1] (0.5 = none), never above the cap; half with reduced motion. Time already spent
 * (loading, recognition) is subtracted, so a slow first load adds no wait on top.
 */
export function denkzeit(
  laenge: number, art: Denkart, zufall: () => number,
  opt: { reduziert?: boolean; vergangen?: number } = {},
): number {
  const ziel = art === "unbekannt" ? DENK.unbekannt
    : art === "dialog" ? DENK.dialog
    : Math.min(DENK.basis + DENK.proZeichen * Math.max(0, laenge), DENK.max);
  let d = Math.min(ziel * (1 + (zufall() * 2 - 1) * DENK.jitter), DENK.max);
  if (opt.reduziert) d *= DENK.reduziert;
  return Math.max(0, d - (opt.vergangen ?? 0));
}
