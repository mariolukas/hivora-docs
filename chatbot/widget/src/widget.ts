// Chat panel of the docs widget (design 9.3), loaded by loader.ts on the first click.
// Answers are knowledge entries shown verbatim (design 7.1/7.2); nothing is generated. Free text
// goes to the hybrid recognizer (core/src/worker.ts) and is tiered with the
// calibrated thresholds from artefakte/stufen.json. Dialogs run on poc/src/dialog.ts like the PoC
// page. State lives in memory only; only same-origin static files are fetched.
import { antworte, starte, type Ausgabe, type Dialog, type Zustand } from "../../poc/src/dialog";
import { ErkennerClient, Zeitueberschreitung, type WorkerLike } from "../../core/src/workerclient";
import { denkzeit, type Denkart } from "../../core/src/denkzeit";
import { stufe, type Schwellen } from "../../core/src/stufen";
import { markdown, quelleLink, rahmen, suchLink, type Block, type Eintrag, type Inline } from "./logik";

type Quelle = { dialog: Dialog; entwurf: boolean };

const knopf = document.getElementById("hv-chat-knopf") as HTMLButtonElement;
const BASIS = knopf.dataset.basis!;
const ARTEFAKTE = `${BASIS}artefakte/`;
/** Common questions offered as quick replies (shown only if the entry exists). */
const HAEUFIG = [
  "faq/wo-finde-ich-die-aufbauanleitung",
  "faq/wie-richte-ich-das-wlan-des-locktopfs-ein",
  "faq/kostet-die-app-etwas",
];
const DIALOG_NAMEN: Record<string, string> = { "dialog/locktopf-wird-offline-angezeigt": "Locktopf ist offline" };

/** Prefix that turns a docs-relative path into one relative to this page (Sphinx data-content_root). */
const root = (): string => document.documentElement.dataset.content_root ?? new URL("../../", BASIS).href;

// -- Hybrid recognizer in its worker (protocol of core/src/worker.ts) ---------------------------
// Replies are matched by request id; an error reply or a timeout rejects (core/src/workerclient.ts).
const hybrid = new ErkennerClient(() => new Worker(`${BASIS}worker-hybrid.js`) as unknown as WorkerLike, ARTEFAKTE);

async function json<T>(name: string, optional = false): Promise<T | null> {
  const r = await fetch(`${ARTEFAKTE}${name}`);
  if (r.ok) return (await r.json()) as T;
  if (optional) return null;
  throw new Error(`${name}: HTTP ${r.status}`);
}

// -- DOM helpers ---------------------------------------------------------------------------------
function el<K extends keyof HTMLElementTagNameMap>(tag: K, attr: Record<string, string> = {}, ...kinder: (Node | string)[]): HTMLElementTagNameMap[K] {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attr)) {
    if (k === "class") e.className = v;
    else e.setAttribute(k, v);
  }
  e.append(...kinder);
  return e;
}

function inlineNodes(teile: Inline[]): Node[] {
  return teile.map((t) => {
    if (t.typ === "b") return el("strong", {}, t.text);
    if (t.typ === "i") return el("em", {}, t.text);
    if (t.typ === "a") return el("a", { href: t.href, rel: "noopener", target: "_blank" }, t.text);
    return document.createTextNode(t.text);
  });
}

function bloecke(b: Block[]): Node[] {
  return b.map((x) => (x.typ === "p"
    ? el("p", {}, ...inlineNodes(x.inhalt))
    : el(x.typ, {}, ...x.punkte.map((p) => el("li", {}, ...inlineNodes(p))))));
}

// -- Panel ---------------------------------------------------------------------------------------
const titelId = "hv-chat-titel";
const verlauf = el("div", { class: "hv-chat-verlauf", role: "log", "aria-live": "polite", "aria-label": "Gesprächsverlauf" });
const chips = el("div", { class: "hv-chat-chips" });
const feld = el("input", { class: "hv-chat-feld", type: "text", "aria-label": "Deine Frage", placeholder: "Frag etwas …", autocomplete: "off", maxlength: "500" });
const senden = el("button", { class: "hv-chat-senden", type: "submit", "aria-label": "Senden" }, "➤");
const form = el("form", { class: "hv-chat-form" }, feld, senden);
const schliessen = el("button", { class: "hv-chat-zu", type: "button", "aria-label": "Chat schließen" }, "✕");
const panel = el("div", { class: "hv-chat-panel", id: "hv-chat-panel", role: "dialog", "aria-labelledby": titelId, hidden: "" },
  el("div", { class: "hv-chat-kopf" },
    el("div", {},
      el("div", { class: "hv-titelzeile" },
        el("h2", { id: titelId }, "Hivora-Assistent"),
        el("span", { class: "hv-beta", "data-beta": "" }, "Beta")),
      el("p", {}, "Automatischer Assistent – antwortet aus der Dokumentation.")),
    schliessen),
  el("p", { class: "hv-chat-hinweis", "data-hinweis": "" }, "Beta – Antworten können falsch sein. Im Zweifel gilt die Dokumentation."),
  verlauf, chips, form);
document.body.appendChild(panel);

let wissen = new Map<string, Eintrag>();
let schwellen: Schwellen | null = null;
let dialoge: Quelle[] = [];
let aktiv: Quelle | null = null;
let zustand: Zustand | null = null;
let offeneFrage: Ausgabe | null = null;
let start: Promise<void> | null = null;
let beschaeftigt = false;

function blase(wer: "bot" | "du", attr: Record<string, string>, ...inhalt: (Node | string)[]): HTMLElement {
  const b = el("div", { class: `hv-blase hv-${wer}`, ...attr }, ...inhalt);
  verlauf.appendChild(b);
  verlauf.scrollTop = verlauf.scrollHeight;
  return b;
}

function knoepfe(liste: { text: string; los: () => void; marke?: string }[]): void {
  chips.replaceChildren(...liste.map(({ text, los, marke }) => {
    const b = el("button", { type: "button", class: "hv-chip" }, text);
    if (marke) b.append(" ", el("span", { class: "hv-marke" }, marke));
    b.addEventListener("click", () => { if (!beschaeftigt) los(); });
    return b;
  }));
}

function zeigeEintrag(id: string): void {
  const e = wissen.get(id);
  if (!e) { blase("bot", {}, "Dazu fehlt mir gerade der Eintrag."); return; }
  const r = rahmen(e);
  const link = quelleLink(e, root());
  blase("bot", { "data-eintrag": id, "data-quelle": link.art },
    el("strong", { class: "hv-titel" }, e.titel),
    ...(r.vorsatz ? [el("p", { class: "hv-vorsatz" }, r.vorsatz)] : []),
    el("div", { class: "hv-text" }, ...bloecke(markdown(r.text))),
    el("a", { class: "hv-quelle", href: link.href }, `${link.text} →`));
}

const reduziert = (): boolean => window.matchMedia("(prefers-reduced-motion: reduce)").matches;
const pause = (ms: number) => new Promise((ok) => setTimeout(ok, ms));
const eintragLaenge = (id: string): number => { const e = wissen.get(id); return e ? rahmen(e).text.length : 0; };
type Gedanke = { art: Denkart; laenge: number; zeige: () => void };

/**
 * Pseudo-thinking: typing indicator, then `arbeit` (recognition etc.), then only the rest of
 * `denkzeit` (time already spent counts), then the answer. Sending is blocked meanwhile (serial
 * guard); the input stays usable.
 */
async function denke(arbeit: () => Promise<Gedanke> | Gedanke): Promise<void> {
  beschaeftigt = true;
  senden.disabled = true;
  const t0 = performance.now();
  const anzeige = blase("bot", { class: "hv-blase hv-bot hv-denkt", "data-denkt": "" },
    el("span", { class: "hv-punkte", "aria-hidden": "true" }, el("span"), el("span"), el("span")),
    el("span", { class: "hv-sr" }, "Ich schaue nach …"));
  try {
    const g = await arbeit();
    await pause(denkzeit(g.laenge, g.art, Math.random, { reduziert: reduziert(), vergangen: performance.now() - t0 }));
    anzeige.remove();
    g.zeige();
  } catch (e) {
    anzeige.remove();
    console.error("Hivora-Assistent:", e);
    blase("bot", { "data-fehler": "" }, e instanceof Zeitueberschreitung
      ? "Das dauert gerade zu lange. Versuch es bitte gleich noch einmal."
      : "Da ist etwas schiefgegangen. Versuch es bitte noch einmal.");
  } finally {
    beschaeftigt = false;
    senden.disabled = false;
    if (!panel.contains(document.activeElement)) feld.focus();
  }
}

/** A dialog turn is a short "next question" pause unless it also shows an entry. */
const dialogGedanke = (a: Ausgabe, zeige: () => void): Gedanke =>
  (a.eintrag ? { art: "antwort", laenge: eintragLaenge(a.eintrag), zeige } : { art: "dialog", laenge: 0, zeige });

function waehleEintrag(id: string, titel: string): void {
  if (beschaeftigt) return;
  blase("du", {}, titel);
  void denke(() => ({ art: "antwort", laenge: eintragLaenge(id), zeige: () => zeigeEintrag(id) }));
}

function startKnoepfe(): void {
  const liste: { text: string; los: () => void; marke?: string }[] = [];
  for (const q of dialoge.slice(0, 1)) {
    const name = DIALOG_NAMEN[q.dialog.id] ?? (q.dialog.titel ?? q.dialog.id).replace(/^Dialog:\s*/, "");
    liste.push({ text: `${name} – geführte Fehlersuche`, los: () => beginneDialog(q), marke: q.entwurf ? "Entwurf" : undefined });
  }
  for (const id of HAEUFIG) {
    const e = wissen.get(id);
    if (e) liste.push({ text: e.titel, los: () => waehleEintrag(id, e.titel) });
  }
  knoepfe(liste);
}

function zeigeDialog(a: Ausgabe): void {
  if (a.eintrag) zeigeEintrag(a.eintrag);
  if (a.frage) {
    offeneFrage = a;
    blase("bot", { "data-frage": "" }, a.frage);
    knoepfe((a.optionen ?? []).map((o) => ({ text: o, los: () => void eingabe(o) })));
  }
  if (a.ende) {
    offeneFrage = null;
    aktiv = null;
    blase("bot", { "data-ende": "" }, "Damit ist die Fehlersuche zu Ende. Du kannst gern weiter fragen.");
    startKnoepfe();
  }
}

function beginneDialog(q: Quelle): void {
  if (beschaeftigt) return;
  const titel = (q.dialog.titel ?? q.dialog.id).replace(/^Dialog:\s*/, "");
  blase("du", {}, `${DIALOG_NAMEN[q.dialog.id] ?? titel} – geführte Fehlersuche`);
  void denke(() => {
    const r = starte(q.dialog, zustand?.angaben ?? {});
    return dialogGedanke(r.ausgabe, () => {
      aktiv = q;
      const kopf = el("p", { class: "hv-dialogkopf" }, `Geführte Fehlersuche: ${titel}`);
      if (q.entwurf) kopf.append(" ", el("span", { class: "hv-marke", "data-entwurf": "" }, "Entwurf"));
      blase("bot", { "data-dialog": q.dialog.id }, kopf);
      zustand = r.zustand;
      zeigeDialog(r.ausgabe);
    });
  });
}

function vorschlag(ids: string[]): void {
  const liste = el("div", { class: "hv-vorschlaege" });
  for (const id of ids) {
    const e = wissen.get(id);
    if (!e) continue;
    const b = el("button", { type: "button", class: "hv-chip" }, e.titel);
    b.addEventListener("click", () => waehleEintrag(id, e.titel));
    liste.append(b);
  }
  blase("bot", { "data-vorschlag": "" }, el("p", {}, "Meintest du …?"), liste);
}

function unbekannt(frage: string): void {
  blase("bot", { "data-unbekannt": "" },
    el("p", {}, "Das weiß ich leider nicht. Vielleicht findest du es in der Dokumentation:"),
    el("a", { class: "hv-quelle", href: suchLink(frage, root()) }, `Dokumentation durchsuchen: „${frage}“ →`));
}

async function eingabe(text: string): Promise<void> {
  const t = text.trim();
  if (!t || beschaeftigt) return;
  blase("du", {}, t);
  if (aktiv && zustand) {
    const r = antworte(aktiv.dialog, zustand, t);
    if (r) { await denke(() => dialogGedanke(r.ausgabe, () => { zustand = r.zustand; zeigeDialog(r.ausgabe); })); return; }
  }
  await denke(async () => {
    await bereit();
    const s = stufe(await hybrid.erkenne(t), schwellen!);
    const laenge = s.stufe === "direkt" ? eintragLaenge(s.ids[0])
      : s.ids.reduce((n, id) => n + (wissen.get(id)?.titel.length ?? 0), 0);
    return {
      art: s.stufe === "unbekannt" ? "unbekannt" : "antwort",
      laenge,
      zeige: () => {
        // Outside a dialog the topic chips give way to the conversation; they return after "weiß ich nicht".
        if (!aktiv) { if (s.stufe === "unbekannt") startKnoepfe(); else knoepfe([]); }
        if (s.stufe === "direkt") zeigeEintrag(s.ids[0]);
        else if (s.stufe === "vorschlag") vorschlag(s.ids);
        else unbekannt(t);
        // The dialog stays at its step: repeat the open question.
        if (aktiv && zustand && offeneFrage?.frage) {
          blase("bot", { "data-frage": "" }, `Zurück zu meiner Frage: ${offeneFrage.frage}`);
          knoepfe((offeneFrage.optionen ?? []).map((o) => ({ text: o, los: () => void eingabe(o) })));
        }
      },
    };
  });
}

async function laden(): Promise<void> {
  const [st, eintraege, oeffentlich, entwurf] = await Promise.all([
    json<Schwellen>("stufen.json"),
    json<Eintrag[]>("knowledge.de.json"),
    json<Dialog[]>("dialoge.de.json"),
    json<Dialog[]>("dialoge.entwurf.json", true),
  ]);
  schwellen = { hoch: st!.hoch, tief: st!.tief };
  wissen = new Map(eintraege!.map((e) => [e.id, e]));
  dialoge = [
    ...(oeffentlich ?? []).map((dialog) => ({ dialog, entwurf: false })),
    ...(entwurf ?? []).map((dialog) => ({ dialog, entwurf: true })),
  ];
  await hybrid.laden();
}

/**
 * Loads knowledge, thresholds, dialogs and the worker once. A failed start is forgotten, so the
 * next question or reopening the panel tries again.
 */
function bereit(): Promise<void> {
  if (start) return start;
  const lade = blase("bot", { "data-laedt": "" }, "Einen Moment, ich lade mein Wissen …");
  const p = laden().then(() => { lade.remove(); startKnoepfe(); }, (e) => {
    if (start === p) start = null;
    console.error("Hivora-Assistent:", e);
    lade.removeAttribute("data-laedt");
    lade.setAttribute("data-fehler", "");
    lade.textContent = "Ich konnte mein Wissen gerade nicht laden. Schließ den Chat und öffne ihn noch einmal.";
    throw e;
  });
  start = p;
  return p;
}

let gegruesst = false;
function oeffnen(): void {
  panel.hidden = false;
  knopf.setAttribute("aria-expanded", "true");
  knopf.setAttribute("aria-label", "Chat schließen");
  if (!gegruesst) {
    gegruesst = true;
    blase("bot", { "data-gruss": "" }, "Hallo! Ich bin der automatische Hivora-Assistent und antworte mit Texten aus der Dokumentation. Frag einfach – oder wähle ein Thema:");
  }
  if (!start) bereit().catch(() => undefined);
  feld.focus();
}

function zu(): void {
  panel.hidden = true;
  knopf.setAttribute("aria-expanded", "false");
  knopf.setAttribute("aria-label", "Chat öffnen");
  knopf.focus();
}

form.addEventListener("submit", (ev) => {
  ev.preventDefault();
  if (beschaeftigt) return; // keep the draft until the answer is there
  const t = feld.value;
  feld.value = "";
  void eingabe(t);
});
schliessen.addEventListener("click", zu);
document.addEventListener("keydown", (ev) => { if (ev.key === "Escape" && !panel.hidden) { ev.stopPropagation(); zu(); } });
knopf.setAttribute("aria-controls", panel.id);

window.__hivoraChat = { umschalten: () => (panel.hidden ? oeffnen() : zu()) };

declare global { interface Window { __hivoraChat?: { umschalten(): void } } }
