import { normalize } from "./normalize";

export type Treffer = { id: string; score: number };

export interface Erkenner {
  name: "minisearch" | "neo" | "embedding" | "hybrid";
  /** Load artifacts from `basis` (a URL prefix ending in "/"). */
  laden(basis: string): Promise<void>;
  /** Top 5, descending, score in [0, 1]. Empty or meaningless input gives []. */
  erkenne(text: string): Promise<Treffer[]>;
}

export const MAX_ZEICHEN = 500;
export const MAX_TREFFER = 5;

/** Truncate the input; null if nothing meaningful is left (empty, symbols only). */
export function vorbereiten(text: string): string | null {
  const t = text.slice(0, MAX_ZEICHEN);
  return normalize(t) === "" ? null : t;
}

export const klemme = (x: number): number => (Number.isFinite(x) ? Math.min(1, Math.max(0, x)) : 0);

export function top5(scores: Map<string, number>): Treffer[] {
  return [...scores].map(([id, score]) => ({ id, score: klemme(score) }))
    .sort((a, b) => b.score - a.score).slice(0, MAX_TREFFER);
}

let geladen = 0;
/** Bytes fetched so far in this realm (decoded body sizes; one worker per variant). */
export const bytesGeladen = (): number => geladen;

let cacheModus: RequestCache = "default";
/**
 * Cache mode of the artifact fetches (default: normal HTTP caching; artifact folders are
 * versioned). Only the PoC measurement harness sets "no-store" to measure cold loads.
 */
export function setzeCacheModus(modus: RequestCache): void {
  cacheModus = modus;
}

async function hole(url: string): Promise<Response> {
  const r = await fetch(url, { cache: cacheModus });
  if (!r.ok) throw new Error(`${url}: HTTP ${r.status}`);
  return r;
}

export async function holeBuffer(url: string): Promise<ArrayBuffer> {
  const buf = await (await hole(url)).arrayBuffer();
  geladen += buf.byteLength;
  return buf;
}

export async function holeJson<T = any>(url: string): Promise<T> {
  const buf = await holeBuffer(url);
  return JSON.parse(new TextDecoder().decode(buf)) as T;
}
