import { readFileSync } from "node:fs";
import { afterAll, beforeAll, describe, expect, it, vi } from "vitest";
import { HybridErkenner } from "../../core/src/hybrid";

// End-to-end parity on the shipped artifacts: tokenizer, LDA-baked int8 vocab, einbetten, ew and
// the int8 hybrid weights, against pipeline/hybrid.py aus_artefakten (tests/fixtures/hybrid-artefakte.json).
const ART = new URL("../public/artefakte/", import.meta.url);
const faelle: { q: string; out: [string, number][] }[] =
  JSON.parse(readFileSync(new URL("../../tests/fixtures/hybrid-artefakte.json", import.meta.url), "utf8"));

describe("HybridErkenner on the shipped artifacts", () => {
  const e = new HybridErkenner();
  beforeAll(async () => {
    vi.stubGlobal("fetch", async (url: string) => new Response(readFileSync(new URL(String(url), ART))));
    await e.laden("");
  });
  afterAll(() => vi.unstubAllGlobals());

  it("has 10 calibration questions", () => expect(faelle.length).toBe(10));
  for (const f of faelle) {
    it(`matches Python for ${JSON.stringify(f.q)}`, async () => {
      const out = await e.erkenne(f.q);
      expect(out.map((t) => t.id)).toEqual(f.out.map(([i]) => i));
      // float32 embedding sums in JS vs float32/float64 numpy: probabilities agree to ~1e-5
      const d = Math.max(...out.map((t, i) => Math.abs(t.score - f.out[i][1])));
      console.info(`hybrid parity max |dp| ${d.toExponential(2)}`);
      expect(d).toBeLessThan(1e-3);
    });
  }
});
