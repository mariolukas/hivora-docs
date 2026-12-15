import MiniSearch from "minisearch";
import { type Erkenner, type Treffer, MAX_TREFFER, holeJson, klemme, vorbereiten } from "../../core/src/erkenner";
import { normalize } from "../../core/src/normalize";

export type Eintrag = { id: string; titel: string; text: string };

/** Baseline: full-text index over titel + text of the entries, no training. */
export class MiniSearchErkenner implements Erkenner {
  readonly name = "minisearch" as const;
  private index: MiniSearch<Eintrag> | null = null;

  ladeEintraege(eintraege: Eintrag[]): void {
    const index = new MiniSearch<Eintrag>({
      fields: ["titel", "text"],
      processTerm: (term) => normalize(term) || null,
      searchOptions: { prefix: true, fuzzy: 0.2, combineWith: "OR", boost: { titel: 2 } },
    });
    index.addAll(eintraege.map(({ id, titel, text }) => ({ id, titel, text })));
    this.index = index;
  }

  async laden(basis: string): Promise<void> {
    this.ladeEintraege(await holeJson<Eintrag[]>(`${basis}knowledge.de.json`));
  }

  async erkenne(text: string): Promise<Treffer[]> {
    const t = vorbereiten(text);
    if (t === null) return [];
    if (!this.index) throw new Error("minisearch: not loaded");
    const hits = this.index.search(t);
    if (hits.length === 0) return [];
    const best = hits[0].score;
    // score / best score: the top hit is always 1.0, so this variant can only say "unknown"
    // when there are no hits at all (see the PoC report).
    return hits.slice(0, MAX_TREFFER).map((h) => ({ id: String(h.id), score: klemme(h.score / best) }));
  }
}
