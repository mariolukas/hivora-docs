import { containerBootstrap } from "@nlpjs-neo/core";
import { LangDe } from "@nlpjs-neo/lang-de";
import { Nlp } from "@nlpjs-neo/nlp";
import { type Erkenner, type Treffer, holeBuffer, top5, vorbereiten } from "./erkenner";
import { UNBEKANNT } from "./auswertung";

/** NLP.js Neo intent classifier from the shipped (compacted) model; Neo's "None" is "unbekannt". */
export class NeoErkenner implements Erkenner {
  readonly name = "neo" as const;
  private nlp: any = null;

  async laden(basis: string): Promise<void> {
    const model = new TextDecoder().decode(await holeBuffer(`${basis}model.neo.de.json`));
    const container = await containerBootstrap();
    container.use(Nlp);
    container.use(LangDe);
    const nlp: any = container.get("nlp");
    nlp.settings.autoSave = false;
    nlp.settings.autoLoad = false;
    nlp.settings.modelFileName = undefined;
    nlp.settings.nluByDomain = undefined;
    nlp.import(model);
    this.nlp = nlp;
  }

  async erkenne(text: string): Promise<Treffer[]> {
    const t = vorbereiten(text);
    if (t === null) return [];
    if (!this.nlp) throw new Error("neo: not loaded");
    const r = await this.nlp.process("de", t);
    const scores = new Map<string, number>();
    for (const c of r.classifications ?? []) {
      const id = c.intent === "None" ? UNBEKANNT : c.intent;
      scores.set(id, Math.max(scores.get(id) ?? 0, c.score));
    }
    return top5(scores);
  }
}
