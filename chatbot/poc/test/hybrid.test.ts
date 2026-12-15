import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import { CharIndex, grams, kombiniere } from "../src/hybrid";

type Fall = { q: string; emb: Record<string, number>; char: Record<string, number>; out: [string, number][] };
const fx: { docs: Record<string, string>; neg: string[]; ns: number[]; params: { a: number; t1: number; t2: number }; cases: Fall[] } =
  JSON.parse(readFileSync(new URL("../../tests/fixtures/hybrid.json", import.meta.url), "utf8"));

describe("hybrid parity with pipeline/hybrid.py", () => {
  const ix = new CharIndex(new Map(Object.entries(fx.docs)), fx.neg, fx.ns);

  it("pads normalized words for n-grams", () => {
    expect([...grams("Größe!", [3]).keys()]).toEqual([" gr", "gro", "roe", "oes", "ess", "sse", "se "]);
  });

  for (const c of fx.cases) {
    it(`char scores and mix for ${JSON.stringify(c.q)}`, () => {
      const s = ix.scores(c.q);
      for (const [k, v] of Object.entries(c.char)) expect(s.get(k), k).toBeCloseTo(v, 9);
      const out = kombiniere(s, new Map(Object.entries(c.emb)), fx.params);
      expect(out.map((t) => t.id)).toEqual(c.out.map(([i]) => i).slice(0, 5));
      out.forEach((t, i) => expect(t.score).toBeCloseTo(c.out[i][1], 9));
    });
  }
});
