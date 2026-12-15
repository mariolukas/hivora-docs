// Interpreter for guided dialogs (design section 7.3; extracted by pipeline/dialogs.py).
// A dialog never carries answer text: steps point at knowledge entries by id (`eintrag`).
import { normalize } from "../../core/src/normalize";

export type Option = { antwort: string; wert?: string; weiter: string };
export type Schritt = {
  frage?: string; optionen?: Option[]; merkt?: string;
  eintrag?: string; weiter?: string; ende?: boolean;
};
export type Dialog = { id: string; titel?: string; start: string; schritte: Record<string, Schritt> };
export type Zustand = { dialog: string; schritt: string; angaben: Record<string, string> };
export type Ausgabe = { frage?: string; optionen?: string[]; eintrag?: string; ende?: boolean };
export type Ergebnis = { zustand: Zustand | null; ausgabe: Ausgabe };

/**
 * The only synonym table. Each group is a set of inputs that count as the same answer; all
 * terms are compared after `normalize` (so "nö" is "noe", "weiß" is "weiss").
 */
const SYNONYME: string[][] = [
  ["ja", "jo", "jep", "klar"],
  ["nein", "noe", "nee"],
  ["weiss ich nicht", "keine ahnung", "weiss nicht"],
  ["iphone", "ios"],
  ["android", "samsung"],
];
const KANON = new Map<string, string>();
for (const gruppe of SYNONYME) for (const w of gruppe) KANON.set(normalize(w), normalize(gruppe[0]));
const kanon = (text: string): string => { const n = normalize(text); return KANON.get(n) ?? n; };

/** The option the input stands for (by antwort or wert, after normalize and synonyms), if any. */
export function findeOption(optionen: Option[], eingabe: string): Option | undefined {
  const k = kanon(eingabe);
  if (!k) return undefined;
  return optionen.find((o) => kanon(o.antwort) === k || (o.wert !== undefined && kanon(o.wert) === k));
}

const MAX_SPRUENGE = 100;

/** Walk from step `name` until a question or the end; skip merkt steps whose value is known. */
function gehe(d: Dialog, name: string, angaben: Record<string, string>): Ergebnis {
  let eintrag: string | undefined;
  for (let i = 0; i < MAX_SPRUENGE; i += 1) {
    const s = d.schritte[name];
    if (!s) throw new Error(`${d.id}: unknown step ${name}`);
    const bekannt = s.merkt !== undefined ? angaben[s.merkt] : undefined;
    const vorab = bekannt !== undefined && s.optionen ? findeOption(s.optionen, bekannt) : undefined;
    if (vorab) { name = vorab.weiter; continue; }
    if (s.frage) {
      const ausgabe: Ausgabe = { frage: s.frage, optionen: (s.optionen ?? []).map((o) => o.antwort) };
      return { zustand: { dialog: d.id, schritt: name, angaben }, ausgabe: eintrag ? { eintrag, ...ausgabe } : ausgabe };
    }
    if (s.eintrag) {
      if (eintrag) throw new Error(`${d.id}: two entries in one turn (${name})`);
      eintrag = s.eintrag;
    }
    if (s.ende || !s.weiter) return { zustand: null, ausgabe: eintrag ? { eintrag, ende: true } : { ende: true } };
    name = s.weiter;
  }
  throw new Error(`${d.id}: loop at ${name}`);
}

export function starte(d: Dialog, angaben: Record<string, string>): { zustand: Zustand; ausgabe: Ausgabe } {
  const r = gehe(d, d.start, { ...angaben });
  if (!r.zustand) throw new Error(`${d.id}: dialog ends before its first question`);
  return { zustand: r.zustand, ausgabe: r.ausgabe };
}

/**
 * Answer the current question. Returns null if the input matches no option: the caller hands
 * it to the recognizer and keeps the state. `zustand` is null once the dialog has ended.
 */
export function antworte(d: Dialog, z: Zustand, eingabe: string): Ergebnis | null {
  const s = d.schritte[z.schritt];
  const o = s?.optionen ? findeOption(s.optionen, eingabe) : undefined;
  if (!o) return null;
  const angaben = s.merkt ? { ...z.angaben, [s.merkt]: o.wert ?? o.antwort } : { ...z.angaben };
  return gehe(d, o.weiter, angaben);
}
