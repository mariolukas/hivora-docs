import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import { grams, HybridModell, type ModellMeta } from "../src/hybrid";

const fx: { modell: ModellMeta; gewichte: number[]; cases: { q: string; emb: number[]; out: [string, number][] }[] } =
  JSON.parse(readFileSync(new URL("../../tests/fixtures/hybrid.json", import.meta.url), "utf8"));

describe("hybrid parity with pipeline/hybrid.py", () => {
  const m = new HybridModell(fx.modell, Int8Array.from(fx.gewichte));

  it("pads normalized words for n-grams", () => {
    expect([...grams("Größe!", [3]).keys()]).toEqual([" gr", "gro", "roe", "oes", "ess", "sse", "se "]);
  });

  for (const c of fx.cases) {
    it(`probabilities for ${JSON.stringify(c.q)}`, () => {
      const out = m.erkenne(c.q, Float32Array.from(c.emb));
      expect(out.map((t) => t.id)).toEqual(c.out.map(([i]) => i));
      out.forEach((t, i) => expect(t.score).toBeCloseTo(c.out[i][1], 6));
    });
  }
});
