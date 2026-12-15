import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ErkennerClient, Zeitueberschreitung, type WorkerLike } from "../../poc/src/workerclient";

/** Fake worker: records what the client posts; the test answers through `antworte`. */
class FakeWorker implements WorkerLike {
  gesendet: any[] = [];
  beendet = false;
  onmessage: ((ev: { data: any }) => void) | null = null;
  onerror: ((ev: { message?: string }) => void) | null = null;
  postMessage(m: unknown): void { this.gesendet.push(m); }
  terminate(): void { this.beendet = true; }
  antworte(data: unknown): void { this.onmessage?.({ data }); }
  letzteId(): number { return this.gesendet.filter((m) => m.typ === "erkenne").at(-1).id; }
}

const FRISTEN = { laden: 60_000, erkennen: 10_000 };
const T = [{ id: "faq/a", score: 0.9 }];

function client() {
  const worker: FakeWorker[] = [];
  const c = new ErkennerClient(() => { const w = new FakeWorker(); worker.push(w); return w; }, "artefakte/", FRISTEN);
  return { c, worker };
}

async function geladen(c: ErkennerClient, w: () => FakeWorker) {
  const p = c.laden();
  w().antworte({ typ: "geladen", bytes: 0 });
  await p;
}

describe("ErkennerClient", () => {
  beforeEach(() => vi.useFakeTimers({ toFake: ["setTimeout", "clearTimeout"] }));
  afterEach(() => vi.useRealTimers());

  it("matches replies by request id, also out of order", async () => {
    const { c, worker } = client();
    await geladen(c, () => worker[0]);
    const a = c.erkenne("a");
    const b = c.erkenne("b");
    await vi.advanceTimersByTimeAsync(0);
    const [ia, ib] = worker[0].gesendet.filter((m) => m.typ === "erkenne").map((m) => m.id);
    expect(ia).not.toBe(ib);
    worker[0].antworte({ typ: "treffer", id: ib, treffer: [{ id: "faq/b", score: 0.5 }] });
    worker[0].antworte({ typ: "treffer", id: ia, treffer: T });
    expect(await a).toEqual(T);
    expect(await b).toEqual([{ id: "faq/b", score: 0.5 }]);
  });

  it("rejects a request on an error reply and stays usable", async () => {
    const { c, worker } = client();
    await geladen(c, () => worker[0]);
    const a = c.erkenne("a");
    await vi.advanceTimersByTimeAsync(0);
    worker[0].antworte({ typ: "fehler", id: worker[0].letzteId(), meldung: "kaputt" });
    await expect(a).rejects.toThrow("kaputt");
    const b = c.erkenne("b");
    await vi.advanceTimersByTimeAsync(0);
    worker[0].antworte({ typ: "treffer", id: worker[0].letzteId(), treffer: T });
    expect(await b).toEqual(T);
    expect(worker).toHaveLength(1);
  });

  it("rejects pending requests on an error reply without id (the worker failed) and restarts", async () => {
    const { c, worker } = client();
    await geladen(c, () => worker[0]);
    const a = c.erkenne("a");
    await vi.advanceTimersByTimeAsync(0);
    worker[0].antworte({ typ: "fehler", meldung: "worker kaputt" });
    await expect(a).rejects.toThrow("worker kaputt");
    expect(worker[0].beendet).toBe(true);
    const b = c.erkenne("b");
    worker[1].antworte({ typ: "geladen", bytes: 0 });
    await vi.advanceTimersByTimeAsync(0);
    worker[1].antworte({ typ: "treffer", id: worker[1].letzteId(), treffer: T });
    expect(await b).toEqual(T);
  });

  it("rejects a request without reply after the timeout and drops the stuck worker", async () => {
    const { c, worker } = client();
    await geladen(c, () => worker[0]);
    const a = c.erkenne("a");
    const fehler = expect(a).rejects.toBeInstanceOf(Zeitueberschreitung);
    await vi.advanceTimersByTimeAsync(FRISTEN.erkennen - 1);
    let fertig = false;
    void a.catch(() => undefined).finally(() => { fertig = true; });
    await vi.advanceTimersByTimeAsync(0);
    expect(fertig).toBe(false);
    await vi.advanceTimersByTimeAsync(1);
    await fehler;
    expect(worker[0].beendet).toBe(true);
    // A late reply of the dropped worker is ignored.
    worker[0].antworte({ typ: "treffer", id: 1, treffer: T });
    const b = c.erkenne("b");
    expect(worker).toHaveLength(2);
    worker[1].antworte({ typ: "geladen", bytes: 0 });
    await vi.advanceTimersByTimeAsync(0);
    worker[1].antworte({ typ: "treffer", id: worker[1].letzteId(), treffer: T });
    expect(await b).toEqual(T);
  });

  it("retries after a failed start (error reply while loading)", async () => {
    const { c, worker } = client();
    const erst = c.laden();
    worker[0].antworte({ typ: "fehler", meldung: "artefakte: HTTP 404" });
    await expect(erst).rejects.toThrow("HTTP 404");
    expect(worker[0].beendet).toBe(true);
    const zweit = c.laden();
    expect(worker).toHaveLength(2);
    expect(worker[1].gesendet).toEqual([{ typ: "laden", basis: "artefakte/" }]);
    worker[1].antworte({ typ: "geladen", bytes: 0 });
    await expect(zweit).resolves.toBeUndefined();
  });

  it("retries after a start that times out or a worker error event", async () => {
    const { c, worker } = client();
    const erst = c.laden();
    const f1 = expect(erst).rejects.toBeInstanceOf(Zeitueberschreitung);
    await vi.advanceTimersByTimeAsync(FRISTEN.laden);
    await f1;
    const zweit = c.laden();
    worker[1].onerror?.({ message: "script error" });
    await expect(zweit).rejects.toThrow("script error");
    const dritt = c.laden();
    worker[2].antworte({ typ: "geladen", bytes: 0 });
    await expect(dritt).resolves.toBeUndefined();
    expect(worker.map((w) => w.beendet)).toEqual([true, true, false]);
  });

  it("a failed start rejects a waiting request instead of hanging", async () => {
    const { c, worker } = client();
    const a = c.erkenne("a");
    worker[0].antworte({ typ: "fehler", meldung: "laden fehlgeschlagen" });
    await expect(a).rejects.toThrow("laden fehlgeschlagen");
  });
});
