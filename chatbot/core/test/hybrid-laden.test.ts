import { readFileSync } from "node:fs";
import { afterEach, describe, expect, it, vi } from "vitest";
import { HybridErkenner } from "../src/hybrid";

const ARTEFAKTE = new URL("../../poc/public/artefakte/", import.meta.url);

afterEach(() => vi.unstubAllGlobals());

describe("HybridErkenner.laden", () => {
  it("does not fetch the embedding training vectors or ids, and uses normal caching", async () => {
    const urls: string[] = [];
    const inits: (RequestInit | undefined)[] = [];
    vi.stubGlobal("fetch", async (url: string, init?: RequestInit) => {
      urls.push(url);
      inits.push(init);
      const buf = readFileSync(new URL(url.replace(/^https:\/\/x\//, ""), ARTEFAKTE));
      return new Response(new Uint8Array(buf));
    });
    const h = new HybridErkenner();
    await h.laden("https://x/");
    expect(urls.length).toBeGreaterThan(0);
    expect(urls.filter((u) => u.endsWith("train-vecs.i8.bin") || u.endsWith("train-ids.json"))).toEqual([]);
    expect(inits.filter((i) => i?.cache === "no-store")).toEqual([]);
    expect((await h.erkenne("Wie richte ich das WLAN ein?"))[0].id).toMatch(/\//);
  });
});
