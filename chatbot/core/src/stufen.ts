// Answer tiers of one recognizer result (same rule as pipeline/stufen.py `stufe`).
import type { Treffer } from "./erkenner";

export type Schwellen = { hoch: number; tief: number };
export type Stufe = { stufe: "direkt" | "vorschlag" | "unbekannt"; ids: string[] };

const UNBEKANNT = "unbekannt";

/** Tier of one question, same rule as pipeline/stufen.py `stufe`. */
export function stufe(treffer: Treffer[], s: Schwellen): Stufe {
  const best = treffer[0];
  if (!best || best.id === UNBEKANNT || best.score < s.tief) return { stufe: "unbekannt", ids: [] };
  if (best.score >= s.hoch) return { stufe: "direkt", ids: [best.id] };
  return { stufe: "vorschlag", ids: treffer.filter((t) => t.id !== UNBEKANNT).slice(0, 3).map((t) => t.id) };
}
