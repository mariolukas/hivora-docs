import { readFileSync } from "node:fs";
import { afterAll, beforeAll, describe, expect, it, vi } from "vitest";
import { EmbeddingErkenner } from "../src/embedding";

const ART = new URL("../../poc/public/artefakte/", import.meta.url);
const train: { text: string; id: string }[] = JSON.parse(readFileSync(new URL("train.de.json", ART), "utf8"));

const cosine = (a: Float32Array, b: Float32Array) => {
  let d = 0, x = 0, y = 0;
  for (let i = 0; i < a.length; i += 1) { d += a[i] * b[i]; x += a[i] * a[i]; y += b[i] * b[i]; }
  return d / Math.sqrt(x * y);
};

describe("EmbeddingErkenner parity with the Python pre-embedding", () => {
  const e = new EmbeddingErkenner();
  beforeAll(async () => {
    vi.stubGlobal("fetch", async (url: string) => {
      const buf = readFileSync(new URL(String(url).replace(/^\/?/, ""), ART));
      return new Response(buf);
    });
    await e.laden("");
  });
  afterAll(() => vi.unstubAllGlobals());

  it("JS vector of a training sentence equals its train-vecs row (cosine ~ 1)", () => {
    for (const row of [0, 1, 500, 1500, 3000]) {
      const v = e.einbetten(train[row].text);
      expect(v, `row ${row}`).not.toBeNull();
      const c = cosine(v!, e.trainVektor(row));
      console.info(`parity row ${row}: cosine ${c.toFixed(6)}`);
      expect(c).toBeGreaterThan(0.999);
    }
  });

  it("recognizes a training sentence with its own id and score ~ 1", async () => {
    const r = await e.erkenne(train[10].text);
    expect(r[0].id).toBe(train[10].id);
    expect(r[0].score).toBeGreaterThan(0.99);
    expect(r[0].score).toBeLessThanOrEqual(1);
  });

  it("returns [] for symbols only", async () => expect(await e.erkenne("🐝🐝")).toEqual([]));
});
