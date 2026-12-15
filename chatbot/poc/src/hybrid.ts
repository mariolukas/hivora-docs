import { UNBEKANNT } from "./auswertung";
import { EmbeddingErkenner } from "./embedding";
import { type Erkenner, type Treffer, MAX_TREFFER, holeJson, vorbereiten } from "./erkenner";
import { normalize } from "./normalize";

/**
 * Hybrid recognizer (reference: pipeline/hybrid.py, parity via tests/fixtures/hybrid.json).
 * Expert 1: char n-gram TF-IDF, one document per entry (title x titelGewicht, entry text, its
 * training rows), cosine to the query; "unbekannt" = max cosine to any single negative row.
 * Expert 2: the embedding variant's 1-NN max cosine per id. Each expert goes through a softmax
 * (temperatures t1, t2), the two distributions are mixed with weight a (char) / 1 - a.
 */
export type HybridParameter = { a: number; t1: number; t2: number; ns: number[]; titelGewicht: number };
type Eintrag = { id: string; titel: string; text: string };
type Zeile = { text: string; id: string };

export function grams(text: string, ns: number[]): Map<string, number> {
  const c = new Map<string, number>();
  for (const wort of normalize(text).split(" ")) {
    if (!wort) continue;
    const w = ` ${wort} `;
    const zeichen = [...w]; // code points, like Python string slicing
    for (const n of ns) {
      for (let i = 0; i + n <= zeichen.length; i += 1) {
        const g = zeichen.slice(i, i + n).join("");
        c.set(g, (c.get(g) ?? 0) + 1);
      }
    }
  }
  return c;
}

export class CharIndex {
  readonly idf = new Map<string, number>();
  private readonly ids: string[];
  private readonly post = new Map<string, [string, number][]>();
  private readonly neg: Map<string, number>[];

  constructor(docs: Map<string, string>, neg: string[], private readonly ns: number[]) {
    const tfs = new Map<string, Map<string, number>>();
    for (const [k, t] of docs) tfs.set(k, grams(t, ns));
    const df = new Map<string, number>();
    for (const tf of tfs.values()) for (const g of tf.keys()) df.set(g, (df.get(g) ?? 0) + 1);
    const n = tfs.size;
    for (const [g, d] of df) this.idf.set(g, Math.log((1 + n) / (1 + d)) + 1);
    this.ids = [...docs.keys()];
    for (const [k, tf] of tfs) {
      for (const [g, x] of this.vec(tf)) {
        const p = this.post.get(g);
        if (p) p.push([k, x]); else this.post.set(g, [[k, x]]);
      }
    }
    this.neg = neg.map((t) => this.vec(grams(t, ns)));
  }

  private vec(tf: Map<string, number>): Map<string, number> {
    const v = new Map<string, number>();
    let norm = 0;
    for (const [g, c] of tf) {
      const idf = this.idf.get(g);
      if (idf === undefined) continue;
      const x = (1 + Math.log(c)) * idf;
      v.set(g, x);
      norm += x * x;
    }
    if (norm === 0) return new Map();
    norm = Math.sqrt(norm);
    for (const [g, x] of v) v.set(g, x / norm);
    return v;
  }

  scores(text: string): Map<string, number> {
    const q = this.vec(grams(text, this.ns));
    const s = new Map<string, number>(this.ids.map((k) => [k, 0]));
    for (const [g, x] of q) for (const [k, y] of this.post.get(g) ?? []) s.set(k, s.get(k)! + x * y);
    let negMax = 0;
    for (const nv of this.neg) {
      let dot = 0;
      for (const [g, x] of q) dot += x * (nv.get(g) ?? 0);
      if (dot > negMax) negMax = dot;
    }
    s.set(UNBEKANNT, negMax);
    return s;
  }
}

function softmax(s: Map<string, number>, t: number): Map<string, number> {
  const m = Math.max(...s.values());
  const e = new Map<string, number>();
  let z = 0;
  for (const [k, v] of s) { const x = Math.exp((v - m) / t); e.set(k, x); z += x; }
  for (const [k, v] of e) e.set(k, v / z);
  return e;
}

/** Top 5 of the mixed softmax distributions (ties by id, like the Python reference). */
export function kombiniere(char: Map<string, number>, emb: Map<string, number>,
  p: { a: number; t1: number; t2: number }): Treffer[] {
  const p1 = softmax(char, p.t1);
  const p2 = emb.size ? softmax(emb, p.t2) : new Map<string, number>();
  const a = emb.size ? p.a : 1;
  const ids = new Set([...p1.keys(), ...p2.keys()]);
  return [...ids].map((id) => ({ id, score: a * (p1.get(id) ?? 0) + (1 - a) * (p2.get(id) ?? 0) }))
    .sort((x, y) => y.score - x.score || (x.id < y.id ? -1 : x.id > y.id ? 1 : 0))
    .slice(0, MAX_TREFFER);
}

export function klassenDocs(eintraege: Eintrag[], zeilen: Zeile[], titelGewicht: number):
  { docs: Map<string, string>; neg: string[] } {
  const docs = new Map<string, string>();
  for (const e of eintraege) docs.set(e.id, [...Array(titelGewicht).fill(e.titel), e.text].join(" "));
  const neg: string[] = [];
  for (const z of zeilen) {
    if (z.id === UNBEKANNT) neg.push(z.text);
    else if (docs.has(z.id)) docs.set(z.id, `${docs.get(z.id)} ${z.text}`);
  }
  return { docs, neg };
}

export class HybridErkenner implements Erkenner {
  readonly name = "hybrid" as const;
  private emb = new EmbeddingErkenner();
  private index: CharIndex | null = null;
  private p!: HybridParameter;

  async laden(basis: string): Promise<void> {
    const [p, eintraege, zeilen] = await Promise.all([
      holeJson<HybridParameter>(`${basis}hybrid.json`),
      holeJson<Eintrag[]>(`${basis}knowledge.de.json`),
      holeJson<Zeile[]>(`${basis}train.de.json`),
      this.emb.laden(basis),
    ]);
    this.p = p;
    const { docs, neg } = klassenDocs(eintraege, zeilen, p.titelGewicht);
    this.index = new CharIndex(docs, neg, p.ns);
  }

  async erkenne(text: string): Promise<Treffer[]> {
    const t = vorbereiten(text);
    if (t === null) return [];
    if (!this.index) throw new Error("hybrid: not loaded");
    const q = this.emb.einbetten(t);
    return kombiniere(this.index.scores(t), q ? this.emb.alleScores(q) : new Map(), this.p);
  }
}
