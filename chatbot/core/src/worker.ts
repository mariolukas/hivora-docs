// The hybrid recognizer in a Web Worker (built to worker-hybrid.js by core/build.mjs).
// Protocol: {typ:"laden", basis} -> {typ:"geladen", bytes}
//           {typ:"erkenne", text, id?} -> {typ:"treffer", treffer, id?} (`id` is echoed so the
//           client can match replies)
//           any failure -> {typ:"fehler", meldung, id?} (`id` of the failed request, if it had one)
// The PoC harness (poc/src/worker.ts) adds a timed run and the other variants on top of the same
// recognizer.
import { bytesGeladen } from "./erkenner";
import { HybridErkenner } from "./hybrid";

let erkenner: HybridErkenner | null = null;
const post = (m: unknown) => (self as unknown as { postMessage(m: unknown): void }).postMessage(m);

self.onmessage = async (ev: MessageEvent) => {
  const m = ev.data;
  try {
    if (m.typ === "laden") {
      const e = new HybridErkenner();
      await e.laden(m.basis);
      erkenner = e;
      post({ typ: "geladen", bytes: bytesGeladen() });
    } else if (m.typ === "erkenne" && erkenner) {
      post({ typ: "treffer", id: m.id, treffer: await erkenner.erkenne(m.text) });
    } else if (m.typ === "erkenne") {
      post({ typ: "fehler", id: m.id, meldung: "not loaded" });
    }
  } catch (e) {
    post({ typ: "fehler", id: m?.id, meldung: String((e as Error)?.stack ?? e) });
  }
};
