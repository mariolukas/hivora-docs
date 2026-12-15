// Runs one recognizer variant (chosen at build time via __VARIANTE__) off the main thread.
// Protocol: {typ:"laden", basis} -> {typ:"geladen", bytes}
//           {typ:"lauf", fragen} -> {typ:"ergebnis", laeufe:[{treffer, ms}]}
//           {typ:"erkenne", text, id?} -> {typ:"treffer", treffer, id?} (one untimed call, for the
//           dialog page and the docs widget; `id` is echoed so callers can match replies)
//           any failure -> {typ:"fehler", meldung, id?} (`id` of the failed request, if it had one)
import { bytesGeladen, setzeCacheModus, type Erkenner } from "../../core/src/erkenner";

declare const __VARIANTE__: "minisearch" | "neo" | "embedding" | "hybrid";

async function erzeuge(): Promise<Erkenner> {
  if (__VARIANTE__ === "minisearch") return new (await import("./minisearch")).MiniSearchErkenner();
  if (__VARIANTE__ === "neo") return new (await import("./neo")).NeoErkenner();
  if (__VARIANTE__ === "hybrid") return new (await import("../../core/src/hybrid")).HybridErkenner();
  return new (await import("../../core/src/embedding")).EmbeddingErkenner();
}

// The harness measures cold loads, so it bypasses the HTTP cache (the core default is normal caching).
setzeCacheModus("no-store");

const WIEDERHOLUNGEN = 10;
let erkenner: Erkenner | null = null;
const post = (m: unknown) => (self as unknown as { postMessage(m: unknown): void }).postMessage(m);

self.onmessage = async (ev: MessageEvent) => {
  const m = ev.data;
  try {
    if (m.typ === "laden") {
      erkenner = await erzeuge();
      await erkenner.laden(m.basis);
      post({ typ: "geladen", bytes: bytesGeladen() });
    } else if (m.typ === "lauf" && erkenner) {
      for (const f of m.fragen.slice(0, 3)) await erkenner.erkenne(f); // warm-up, not timed
      const laeufe = [];
      for (const frage of m.fragen as string[]) {
        // Timer resolution is coarse (0.1 to 1 ms), so time WIEDERHOLUNGEN runs and take the mean.
        const t0 = performance.now();
        let treffer = await erkenner.erkenne(frage);
        for (let i = 1; i < WIEDERHOLUNGEN; i += 1) treffer = await erkenner.erkenne(frage);
        laeufe.push({ treffer, ms: (performance.now() - t0) / WIEDERHOLUNGEN });
      }
      post({ typ: "ergebnis", laeufe });
    } else if (m.typ === "erkenne" && erkenner) {
      post({ typ: "treffer", id: m.id, treffer: await erkenner.erkenne(m.text) });
    } else if (m.typ === "erkenne") {
      post({ typ: "fehler", id: m.id, meldung: "not loaded" });
    }
  } catch (e) {
    post({ typ: "fehler", id: m?.id, meldung: String((e as Error)?.stack ?? e) });
  }
};
