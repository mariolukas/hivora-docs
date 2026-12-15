// "Dialog ausprobieren" on the PoC page: runs a guided dialog with quick replies and a free-text
// field. Free text that matches no option goes to the hybrid recognizer (in its worker); the
// dialog state stays where it was. Answers are always knowledge entries shown verbatim by id.
import { antworte, starte, type Ausgabe, type Dialog, type Zustand } from "./dialog";
import type { Treffer } from "./erkenner";

/**
 * Calibrated threshold of the hybrid recognizer: `varianten.hybrid.schwelle` in
 * poc/ergebnisse/*.json (0.38 in all four browser projects). Recalibrate when the model changes.
 */
export const HYBRID_SCHWELLE = 0.38;

const BASIS = "artefakte/";
/** Committed, built from the public excerpt only (`make dialoge`). */
const DIALOGE = `${BASIS}dialoge.de.json`;
/** Local opt-in, gitignored (`make dialog-entwurf`); loaded only if it exists. */
const ENTWURF = `${BASIS}dialoge.entwurf.json`;

type Eintrag = { id: string; titel: string; text: string };
type Quelle = { dialog: Dialog; entwurf: boolean };

const $ = <T extends HTMLElement = HTMLElement>(id: string) => document.getElementById(id) as T;

async function json<T>(url: string): Promise<T | null> {
  const r = await fetch(url, { cache: "no-store" });
  return r.ok ? ((await r.json()) as T) : null;
}

/** One hybrid worker, loaded on first use; requests are answered in order. */
class Hybrid {
  private w: Worker | null = null;
  private bereit: Promise<void> | null = null;
  private warten: ((t: Treffer[]) => void)[] = [];

  laden(): Promise<void> {
    if (this.bereit) return this.bereit;
    this.bereit = new Promise((resolve, reject) => {
      const w = new Worker("worker-hybrid.js");
      this.w = w;
      w.onerror = (e) => reject(new Error(`worker hybrid: ${e.message}`));
      w.onmessage = (ev) => {
        const m = ev.data;
        if (m.typ === "geladen") resolve();
        else if (m.typ === "treffer") this.warten.shift()?.(m.treffer);
        else if (m.typ === "fehler") reject(new Error(m.meldung));
      };
      w.postMessage({ typ: "laden", basis: BASIS });
    });
    return this.bereit;
  }

  async erkenne(text: string): Promise<Treffer[]> {
    await this.laden();
    return new Promise((resolve) => {
      this.warten.push(resolve);
      this.w!.postMessage({ typ: "erkenne", text });
    });
  }
}

const hybrid = new Hybrid();
let wissen = new Map<string, Eintrag>();
let quelle: Quelle | null = null;
let zustand: Zustand | null = null;
let letzteFrage: Ausgabe | null = null;

function blase(wer: "bot" | "du", inhalt: string | Node, attr: Record<string, string> = {}): HTMLElement {
  const el = document.createElement("div");
  el.className = `blase ${wer}`;
  for (const [k, v] of Object.entries(attr)) el.setAttribute(k, v);
  el.append(inhalt);
  $("dialog-verlauf").appendChild(el);
  el.scrollIntoView({ block: "nearest" });
  return el;
}

function eintrag(id: string, vorsatz?: string): void {
  const e = wissen.get(id);
  const box = document.createElement("div");
  if (vorsatz) box.append(Object.assign(document.createElement("p"), { textContent: vorsatz }));
  if (!e) {
    box.append(`Eintrag ${id} fehlt in knowledge.de.json.`);
  } else {
    box.append(Object.assign(document.createElement("strong"), { textContent: e.titel }));
    // Verbatim entry text (Markdown subset, shown raw in the PoC).
    box.append(Object.assign(document.createElement("div"), { className: "eintrag-text", textContent: e.text }));
  }
  blase("bot", box, { "data-eintrag": id });
}

function knoepfe(texte: string[]): void {
  const el = $("dialog-optionen");
  el.innerHTML = "";
  for (const t of texte) {
    const b = Object.assign(document.createElement("button"), { type: "button", textContent: t });
    b.addEventListener("click", () => { void eingabe(t); });
    el.appendChild(b);
  }
}

function zeige(a: Ausgabe): void {
  if (a.eintrag) eintrag(a.eintrag);
  if (a.frage) {
    letzteFrage = a;
    blase("bot", a.frage, { "data-frage": "" });
    knoepfe(a.optionen ?? []);
  }
  if (a.ende) {
    letzteFrage = null;
    blase("bot", "Ende des Dialogs. Du kannst weiter frei fragen.", { "data-ende": "" });
    knoepfe(["Neu starten"]);
  }
}

function beginne(q: Quelle): void {
  quelle = q;
  $("dialog-verlauf").innerHTML = "";
  $("dialog-titel").textContent = q.dialog.titel ?? q.dialog.id;
  $("dialog-entwurf").hidden = !q.entwurf;
  const r = starte(q.dialog, {});
  zustand = r.zustand;
  zeige(r.ausgabe);
}

async function eingabe(text: string): Promise<void> {
  if (!quelle || !text.trim()) return;
  if (!zustand && text === "Neu starten") { beginne(quelle); return; }
  blase("du", text);
  const r = zustand ? antworte(quelle.dialog, zustand, text) : null;
  if (r) {
    zustand = r.zustand;
    zeige(r.ausgabe);
    return;
  }
  const feld = $<HTMLInputElement>("dialog-eingabe");
  feld.disabled = true;
  try {
    const top = (await hybrid.erkenne(text))[0];
    if (top && top.id !== "unbekannt" && top.score >= HYBRID_SCHWELLE) eintrag(top.id, "Dazu passt vielleicht:");
    else blase("bot", "Das weiß ich leider nicht.", { "data-unbekannt": "" });
  } catch (e) {
    blase("bot", `Fehler: ${(e as Error).message}`);
  } finally {
    feld.disabled = false;
    feld.focus();
  }
  // The dialog stays at its step: repeat the open question.
  if (zustand && letzteFrage?.frage) {
    blase("bot", `Zurück zu meiner Frage: ${letzteFrage.frage}`, { "data-frage": "" });
    knoepfe(letzteFrage.optionen ?? []);
  }
}

async function oeffne(): Promise<void> {
  const knopf = $<HTMLButtonElement>("dialog-start");
  const status = $("dialog-status");
  knopf.disabled = true;
  try {
    status.textContent = "Lade Dialoge …";
    const eintraege = (await json<Eintrag[]>(`${BASIS}knowledge.de.json`)) ?? [];
    wissen = new Map(eintraege.map((e) => [e.id, e]));
    const quellen: Quelle[] = [
      ...((await json<Dialog[]>(DIALOGE)) ?? []).map((dialog) => ({ dialog, entwurf: false })),
      ...((await json<Dialog[]>(ENTWURF)) ?? []).map((dialog) => ({ dialog, entwurf: true })),
    ];
    void hybrid.laden().catch(() => undefined); // warm up; errors surface on first use
    if (!quellen.length) {
      status.textContent = "Es ist noch kein Dialog freigegeben. Einen Entwurf lädst du lokal mit „make dialog-entwurf“.";
      knopf.disabled = false;
      return;
    }
    const wahl = $("dialog-wahl");
    wahl.innerHTML = "";
    if (quellen.length > 1) {
      for (const q of quellen) {
        const b = Object.assign(document.createElement("button"), {
          type: "button", textContent: `${q.dialog.titel ?? q.dialog.id}${q.entwurf ? " (Entwurf)" : ""}`,
        });
        b.addEventListener("click", () => beginne(q));
        wahl.appendChild(b);
      }
    }
    $("dialog").hidden = false;
    status.textContent = "";
    beginne(quellen[0]);
  } catch (e) {
    status.textContent = `Fehler: ${(e as Error).message}`;
    knopf.disabled = false;
  }
}

export function richteDialogEin(): void {
  $("dialog-start").addEventListener("click", () => { void oeffne(); });
  $("dialog-form").addEventListener("submit", (ev) => {
    ev.preventDefault();
    const feld = $<HTMLInputElement>("dialog-eingabe");
    const text = feld.value;
    feld.value = "";
    void eingabe(text);
  });
}
