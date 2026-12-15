import { EmbeddingErkenner } from "./embedding";
import { type Erkenner, type Treffer, MAX_TREFFER, holeBuffer, holeJson, vorbereiten } from "./erkenner";
import { normalize } from "./normalize";

/**
 * Hybrid recognizer (reference: pipeline/hybrid.py, parity via tests/fixtures/hybrid.json):
 * multinomial logistic regression over char n-gram TF-IDF (sublinear tf, L2) and the embedding
 * variant's sentence vector times `ew`; score = softmax probability.
 * Artifacts: hybrid/modell.json + hybrid/gewichte.i8.bin (int8, klassen x (grams + dims), row k
 * times skala[k]); the embedding part reuses the tokenizer and vocabulary of emb/* (not its training sentences).
 */
export type ModellMeta = {
  klassen: string[]; grams: string[]; idf: number[]; ns: number[]; ew: number;
  bias: number[]; skala: number[]; dims: number;
};

export function grams(text: string, ns: number[]): Map<string, number> {
  const c = new Map<string, number>();
  for (const wort of normalize(text).split(" ")) {
    if (!wort) continue;
    const z = [...` ${wort} `]; // code points, like Python string slicing
    for (const n of ns) {
      for (let i = 0; i + n <= z.length; i += 1) {
        const g = z.slice(i, i + n).join("");
        c.set(g, (c.get(g) ?? 0) + 1);
      }
    }
  }
  return c;
}

export class HybridModell {
  private readonly index = new Map<string, number>();
  private readonly breite: number;

  constructor(private readonly m: ModellMeta, private readonly w: Int8Array) {
    m.grams.forEach((g, i) => this.index.set(g, i));
    this.breite = m.grams.length + m.dims;
  }

  /** Top 5 (id, probability); `emb` may be null (no usable token). */
  erkenne(text: string, emb: Float32Array | null): Treffer[] {
    const { klassen, idf, ns, ew, bias, skala } = this.m;
    const idx: number[] = [];
    const val: number[] = [];
    for (const [g, c] of grams(text, ns)) {
      const i = this.index.get(g);
      if (i === undefined) continue;
      idx.push(i);
      val.push((1 + Math.log(c)) * idf[i]);
    }
    let norm = 0;
    for (const v of val) norm += v * v;
    norm = Math.sqrt(norm);
    const f = this.m.grams.length;
    const z = klassen.map((_, k) => {
      const zeile = k * this.breite;
      let s = 0;
      for (let j = 0; j < idx.length; j += 1) s += this.w[zeile + idx[j]] * (val[j] / norm);
      if (emb) for (let d = 0; d < this.m.dims; d += 1) s += this.w[zeile + f + d] * emb[d] * ew;
      return bias[k] + s * skala[k];
    });
    const max = Math.max(...z);
    const e = z.map((x) => Math.exp(x - max));
    const summe = e.reduce((a, b) => a + b, 0);
    return klassen.map((id, k) => ({ id, score: e[k] / summe }))
      .sort((a, b) => b.score - a.score || (a.id < b.id ? -1 : a.id > b.id ? 1 : 0))
      .slice(0, MAX_TREFFER);
  }
}

export class HybridErkenner implements Erkenner {
  readonly name = "hybrid" as const;
  private emb = new EmbeddingErkenner();
  private modell: HybridModell | null = null;

  async laden(basis: string): Promise<void> {
    const [meta, w] = await Promise.all([
      holeJson<ModellMeta>(`${basis}hybrid/modell.json`),
      holeBuffer(`${basis}hybrid/gewichte.i8.bin`),
      this.emb.laden(basis, { trainVektoren: false }),
    ]);
    this.modell = new HybridModell(meta, new Int8Array(w));
  }

  async erkenne(text: string): Promise<Treffer[]> {
    const t = vorbereiten(text);
    if (t === null) return [];
    if (!this.modell) throw new Error("hybrid: not loaded");
    return this.modell.erkenne(t, this.emb.einbetten(t));
  }
}
