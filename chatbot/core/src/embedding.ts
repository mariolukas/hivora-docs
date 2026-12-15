import { Tokenizer } from "@huggingface/tokenizers";
import { type Erkenner, type Treffer, holeBuffer, holeJson, klemme, top5, vorbereiten } from "./erkenner";

type Skala = { vocab: number; train: number; dims: number; rows: number; train_rows: number };

/**
 * Static embeddings (Model2Vec). Contract (chatbot/README.md): tokenize with emb/tokenizer.json
 * (no special tokens, its own normalizer, NOT the shared normalize()), mean of the int8 vocab
 * rows times scale.vocab, L2 normalize; cosine against the pre-embedded training sentences,
 * score per id = maximum over its rows, clamped to [0, 1].
 */
export class EmbeddingErkenner implements Erkenner {
  readonly name = "embedding" as const;
  private tok!: Tokenizer;
  private vocab!: Int8Array;
  private skala!: Skala;
  private trainVecs = new Float32Array(0); // dequantized, L2-normalized rows
  private ids: string[] = [];

  /**
   * `trainVektoren: false` loads only what `einbetten` needs (tokenizer, scale, vocabulary);
   * the hybrid uses it and skips the training sentences (about 0.5 MB gzip). Then `alleScores`,
   * `bewerte`, `trainVektor` and `erkenne` have no data.
   */
  async laden(basis: string, opt: { trainVektoren?: boolean } = {}): Promise<void> {
    const mitTrain = opt.trainVektoren ?? true;
    const [tokJson, skala, vocab, ids, train] = await Promise.all([
      holeJson(`${basis}emb/tokenizer.json`),
      holeJson<Skala>(`${basis}emb/scale.json`),
      holeBuffer(`${basis}emb/vocab-emb.i8.bin`),
      mitTrain ? holeJson<string[]>(`${basis}emb/train-ids.json`) : Promise.resolve([] as string[]),
      mitTrain ? holeBuffer(`${basis}emb/train-vecs.i8.bin`) : Promise.resolve(null),
    ]);
    this.tok = new Tokenizer(tokJson, {});
    this.skala = skala;
    this.ids = ids;
    this.vocab = new Int8Array(vocab);
    if (!train) return;
    const q = new Int8Array(train);
    const d = skala.dims;
    const out = new Float32Array(q.length);
    for (let r = 0; r < skala.train_rows; r += 1) {
      let n = 0;
      for (let k = 0; k < d; k += 1) { const v = q[r * d + k] * skala.train; out[r * d + k] = v; n += v * v; }
      const inv = n > 0 ? 1 / Math.sqrt(n) : 0;
      for (let k = 0; k < d; k += 1) out[r * d + k] *= inv;
    }
    this.trainVecs = out;
  }

  /** L2-normalized query vector, or null if the text yields no usable token. */
  einbetten(text: string): Float32Array | null {
    const { dims, rows, vocab: scale } = this.skala;
    const tokenIds: number[] = this.tok.encode(text, { add_special_tokens: false }).ids;
    const v = new Float32Array(dims);
    let n = 0;
    for (const id of tokenIds) {
      if (id < 0 || id >= rows) continue;
      for (let k = 0; k < dims; k += 1) v[k] += this.vocab[id * dims + k];
      n += 1;
    }
    if (n === 0) return null;
    let norm = 0;
    for (let k = 0; k < dims; k += 1) { v[k] = (v[k] / n) * scale; norm += v[k] * v[k]; }
    if (norm === 0) return null;
    const inv = 1 / Math.sqrt(norm);
    for (let k = 0; k < dims; k += 1) v[k] *= inv;
    return v;
  }

  /** Cosine of a query vector against every training row, max per id (unclamped, all ids). */
  alleScores(q: Float32Array): Map<string, number> {
    const d = this.skala.dims;
    const best = new Map<string, number>();
    for (let r = 0; r < this.ids.length; r += 1) {
      let dot = 0;
      for (let k = 0; k < d; k += 1) dot += q[k] * this.trainVecs[r * d + k];
      const id = this.ids[r];
      if (dot > (best.get(id) ?? -Infinity)) best.set(id, dot);
    }
    return best;
  }

  /** Top 5 of `alleScores`, clamped to [0, 1]. */
  bewerte(q: Float32Array): Treffer[] {
    const best = this.alleScores(q);
    for (const [id, s] of best) best.set(id, klemme(s));
    return top5(best);
  }

  trainVektor(zeile: number): Float32Array {
    const d = this.skala.dims;
    return this.trainVecs.slice(zeile * d, (zeile + 1) * d);
  }

  async erkenne(text: string): Promise<Treffer[]> {
    const t = vorbereiten(text);
    if (t === null) return [];
    const q = this.einbetten(t);
    return q ? this.bewerte(q) : [];
  }
}
