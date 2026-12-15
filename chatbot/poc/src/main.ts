// Test page: runs each variant in its own worker, measures load and recognition time, computes
// the metrics on the measurement half (threshold calibrated on the calibration half).
import { auswerten, bewerte, kalibriere, type Zeile } from "./auswertung";
import type { Treffer } from "../../core/src/erkenner";
import { richteDialogEin } from "./dialogseite";

type Frage = {
  frage: string; erwartet: string; typ: string; haelfte: "kalibrierung" | "messung";
  auch_richtig?: string[]; kontext?: string;
};
type Lauf = { treffer: Treffer[]; ms: number };

const NAMEN = ["minisearch", "neo", "embedding", "hybrid"] as const;
const BASIS = "artefakte/";

const quantil = (xs: number[], q: number): number => {
  const s = [...xs].sort((a, b) => a - b);
  return s.length ? s[Math.min(s.length - 1, Math.ceil(q * s.length) - 1)] : 0;
};

function inWorker(name: string, fragen: string[]): Promise<{ ladezeitMs: number; bytes: number; laeufe: Lauf[] }> {
  return new Promise((resolve, reject) => {
    const t0 = performance.now();
    const w = new Worker(`worker-${name}.js`);
    let ladezeitMs = 0;
    let bytes = 0;
    w.onerror = (e) => reject(new Error(`worker ${name}: ${e.message}`));
    w.onmessage = (ev) => {
      const m = ev.data;
      if (m.typ === "geladen") {
        ladezeitMs = performance.now() - t0;
        bytes = m.bytes;
        w.postMessage({ typ: "lauf", fragen });
      } else if (m.typ === "ergebnis") {
        w.terminate();
        resolve({ ladezeitMs, bytes, laeufe: m.laeufe });
      } else if (m.typ === "fehler") {
        w.terminate();
        reject(new Error(m.meldung));
      }
    };
    w.postMessage({ typ: "laden", basis: BASIS });
  });
}

function browserName(): string {
  const ua = navigator.userAgent;
  if (/Firefox\//.test(ua)) return "firefox";
  if (/Chrome\//.test(ua)) return "chromium";
  if (/Safari\//.test(ua)) return "webkit";
  return "unbekannt";
}

async function speicherMB(): Promise<number | undefined> {
  const p = performance as any;
  if (typeof p.measureUserAgentSpecificMemory !== "function" || !self.crossOriginIsolated) return undefined;
  try { return (await p.measureUserAgentSpecificMemory()).bytes / 1048576; } catch { return undefined; }
}

const zeile = (f: Frage, l: Lauf): Zeile => ({ erwartet: f.erwartet, auchRichtig: f.auch_richtig, treffer: l.treffer });

async function messe(fragen: Frage[], name: string) {
  const r = await inWorker(name, fragen.map((f) => f.frage));
  const alle = fragen.map((f, i) => ({ f, z: zeile(f, r.laeufe[i]) }));
  // Gate metrics exclude follow-up questions (no context in this PoC); they are reported separately.
  const gate = (h: string) => alle.filter((x) => x.f.haelfte === h && x.f.typ !== "folgefrage");
  const schwelle = kalibriere(gate("kalibrierung").map((x) => x.z));
  const messung = gate("messung").map((x) => x.z);
  const folge = alle.filter((x) => x.f.haelfte === "messung" && x.f.typ === "folgefrage").map((x) => x.z);
  const zeiten = r.laeufe.map((l) => l.ms);
  const fehler = alle
    .filter((x) => x.f.haelfte === "messung")
    .filter((x) => { const b = bewerte(x.z, schwelle); return !b.top1; })
    .map((x) => ({ frage: x.f.frage, erwartet: x.f.erwartet, typ: x.f.typ, top: x.z.treffer.slice(0, 3) }));
  return {
    ladezeitMs: r.ladezeitMs, bytes: r.bytes,
    medianMs: quantil(zeiten, 0.5), p95Ms: quantil(zeiten, 0.95),
    ...auswerten(messung, schwelle), schwelle,
    folgefrageTop1: auswerten(folge, schwelle).top1,
    folgefrageN: folge.length, messungN: messung.length,
    kalibrierN: gate("kalibrierung").length,
    speicherMB: await speicherMB(),
    fehler,
  };
}

function tabelle(varianten: Record<string, any>): void {
  const z = (v: number, d = 1) => v.toFixed(d);
  const p = (v: number) => `${z(v * 100, 1)} %`;
  const kopf = ["Variante", "Ladezeit (ms)", "Bytes", "Median (ms)", "p95 (ms)", "Top-1", "Top-3", "Unbekannt erkannt", "Schwelle"];
  const zeilen = Object.entries(varianten).map(([n, v]) =>
    [n, z(v.ladezeitMs, 0), v.bytes.toLocaleString("de-DE"), z(v.medianMs, 2), z(v.p95Ms, 2),
      p(v.top1), p(v.top3), p(v.unbekanntRichtig), z(v.schwelle, 2)]);
  const el = document.getElementById("tabelle")!;
  el.innerHTML = "";
  const t = document.createElement("table");
  for (const [i, r] of [kopf, ...zeilen].entries()) {
    const tr = t.insertRow();
    for (const c of r) { const td = document.createElement(i === 0 ? "th" : "td"); td.textContent = c; tr.appendChild(td); }
  }
  el.appendChild(t);
}

async function start(): Promise<void> {
  const knopf = document.getElementById("start") as HTMLButtonElement;
  const status = document.getElementById("status")!;
  knopf.disabled = true;
  try {
    status.textContent = "Lade Testfragen …";
    const fragen: Frage[] = await (await fetch(`${BASIS}test.de.json`, { cache: "no-store" })).json();
    const varianten: Record<string, any> = {};
    for (const name of NAMEN) {
      status.textContent = `Messe ${name} …`;
      varianten[name] = await messe(fragen, name);
    }
    tabelle(varianten);
    status.textContent = "Fertig.";
    (window as any).__pocErgebnis = { browser: browserName(), varianten };
  } catch (e) {
    status.textContent = `Fehler: ${(e as Error).message}`;
    (window as any).__pocFehler = String(e);
    knopf.disabled = false;
  }
}

document.getElementById("start")!.addEventListener("click", () => { void start(); });
richteDialogEin();
