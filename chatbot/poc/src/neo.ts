import { containerBootstrap } from "@nlpjs-neo/core";
import { LangDe } from "@nlpjs-neo/lang-de";
import { Nlp } from "@nlpjs-neo/nlp";
import { type Erkenner, type Treffer, holeBuffer, top5, vorbereiten } from "../../core/src/erkenner";
import { UNBEKANNT } from "./auswertung";

type Sparse = { n: number; i: number[]; v: number[] };

/** Dense perceptrons for nlp.import; the shipped model stores them sparse (trainer-neo/train.mjs). */
export function expandiere(model: string): string {
  const json = JSON.parse(model);
  for (const dm of Object.values<any>(json.nluManager.domainManagers)) {
    for (const domain of Object.values<any>(dm.domains)) {
      const nn = domain.neuralNetwork;
      nn.perceptrons = nn.perceptrons.map((p: number[] | Sparse) => {
        if (Array.isArray(p)) return p;
        const d = new Array<number>(p.n).fill(0);
        p.i.forEach((k, j) => { d[k] = p.v[j]; });
        return d;
      });
    }
  }
  return JSON.stringify(json);
}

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
    nlp.import(expandiere(model));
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
