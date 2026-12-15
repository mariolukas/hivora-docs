import { describe, expect, it } from "vitest";
import { starteKernMit } from "../src/kern";
import type { WorkerLike } from "../src/workerclient";

/** Fake worker: answers "laden" with "geladen" and "erkenne" with a fixed, unsorted answer. */
class FakeWorker implements WorkerLike {
  gesendet: any[] = [];
  beendet = false;
  onmessage: ((ev: { data: any }) => void) | null = null;
  onerror: ((ev: { message?: string }) => void) | null = null;
  constructor(private antwort: { id: string; score: number }[] = []) {}
  postMessage(m: any): void {
    this.gesendet.push(m);
    queueMicrotask(() => {
      if (m.typ === "laden") this.onmessage?.({ data: { typ: "geladen", bytes: 0 } });
      if (m.typ === "erkenne") this.onmessage?.({ data: { typ: "treffer", id: m.id, treffer: this.antwort } });
    });
  }
  terminate(): void { this.beendet = true; }
}

const UNSORTIERT = [
  { id: "a", score: 0.1 }, { id: "b", score: 0.9 }, { id: "c", score: 0.4 }, { id: "d", score: 0.7 },
  { id: "e", score: 0.2 }, { id: "f", score: 0.8 }, { id: "g", score: 0.3 },
];

describe("starteKern", () => {
  it("resolves bereit and sends the artifact base to the worker", async () => {
    const w = new FakeWorker();
    const kern = starteKernMit(() => w, "https://hivora.eu/assistent/");
    await kern.bereit();
    expect(w.gesendet[0]).toEqual({ typ: "laden", basis: "https://hivora.eu/assistent/artefakte/" });
    kern.beende();
  });

  it("erkenne returns the top 5, sorted descending", async () => {
    const kern = starteKernMit(() => new FakeWorker(UNSORTIERT), "x/");
    const t = await kern.erkenne("wie richte ich das wlan ein");
    expect(t.map((x) => x.id)).toEqual(["b", "f", "d", "c", "g"]);
    kern.beende();
  });

  it("kern.erkenne handles empty, emoji and long input", async () => {
    const w = new FakeWorker(UNSORTIERT);
    const kern = starteKernMit(() => w, "x/");
    expect(await kern.erkenne("")).toEqual([]);
    expect(await kern.erkenne("🐝🐝")).toEqual([]);
    const lang = await kern.erkenne("wlan ".repeat(400));
    expect(lang).toHaveLength(5);
    const text = w.gesendet.filter((m) => m.typ === "erkenne").map((m) => m.text);
    expect(text).toHaveLength(1); // empty and emoji never reach the worker
    expect(text[0].length).toBeLessThanOrEqual(500);
    kern.beende();
  });

  it("beende terminates the worker", async () => {
    const w = new FakeWorker();
    const kern = starteKernMit(() => w, "x/");
    await kern.bereit();
    kern.beende();
    expect(w.beendet).toBe(true);
  });
});
