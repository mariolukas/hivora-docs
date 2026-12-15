// Pure logic of the docs chat widget (no DOM): answer tiers, links, framing of open problems
// (design 7.2) and the Markdown subset of entry texts (design 9.3). Tested in widget/test.
import type { Treffer } from "../../poc/src/erkenner";

export type Eintrag = {
  id: string; art: string; produkt: string; titel: string; text: string; geloest: boolean | null;
  /** Docs locations as `docname#anker` (design 7.5); not exported by the pipeline yet. */
  links?: string[];
};
export type Schwellen = { hoch: number; tief: number };
export type Stufe = { stufe: "direkt" | "vorschlag" | "unbekannt"; ids: string[] };

const UNBEKANNT = "unbekannt";

/** Tier of one question, same rule as pipeline/stufen.py `stufe`. */
export function stufe(treffer: Treffer[], s: Schwellen): Stufe {
  const best = treffer[0];
  if (!best || best.id === UNBEKANNT || best.score < s.tief) return { stufe: "unbekannt", ids: [] };
  if (best.score >= s.hoch) return { stufe: "direkt", ids: [best.id] };
  return { stufe: "vorschlag", ids: treffer.filter((t) => t.id !== UNBEKANNT).slice(0, 3).map((t) => t.id) };
}

/** `docname#anker` -> URL relative to the current page (`root` = Sphinx data-content_root). */
export function dokuLink(ziel: string, root: string): string {
  const i = ziel.indexOf("#");
  const doc = i < 0 ? ziel : ziel.slice(0, i);
  const anker = i < 0 ? "" : ziel.slice(i);
  return `${root}${doc}.html${anker}`;
}

export function suchLink(anfrage: string, root: string): string {
  return `${root}search.html?q=${encodeURIComponent(anfrage)}`;
}

export type QuelleLink = { art: "doku" | "suche"; href: string; text: string };

export function quelleLink(e: Eintrag, root: string): QuelleLink {
  const ziel = e.links?.[0];
  if (ziel) return { art: "doku", href: dokuLink(ziel, root), text: "In der Dokumentation lesen" };
  return { art: "suche", href: suchLink(e.titel, root), text: "In der Dokumentation suchen" };
}

const ERLAUBTE_HOSTS = new Set(["docs.hivora.eu", "hivora.eu", "www.hivora.eu", "hivora.discourse.group"]);

/** Links rendered as links: docs.hivora.eu, hivora.eu, the forum and mail addresses (design 9.3). */
export function erlaubterLink(href: string): boolean {
  if (/^mailto:[^\s@]+@[^\s@]+$/.test(href)) return true;
  try {
    const u = new URL(href);
    return u.protocol === "https:" && ERLAUBTE_HOSTS.has(u.hostname);
  } catch {
    return false;
  }
}

export const VORSATZ_OFFEN = "Das ist ein bekanntes Problem, das Hivora-Team ist dran.";
const NUTZERBERICHT = /^\*\*(?:Lösung \(Nutzerbericht\)|Nutzerbericht):\*\*\s*/;

/**
 * Framing per design 7.2. Only whole verbatim paragraphs are kept or dropped; no text is made up.
 * Open problem (`geloest` false): preface "bekannt, das Hivora-Team ist dran", no solution
 * paragraph. A user report is shown only as "Andere Nutzer berichten: …".
 */
export function rahmen(e: Eintrag): { vorsatz?: string; text: string } {
  const offen = e.art === "problem" && e.geloest === false;
  const absaetze = e.text.split(/\n\s*\n/)
    .filter((a) => !(offen && /^\*\*Lösung(?: \(Hivora-Team\))?:\*\*/.test(a)))
    .map((a) => (NUTZERBERICHT.test(a) ? a.replace(NUTZERBERICHT, "Andere Nutzer berichten: ") : a));
  const text = absaetze.join("\n\n");
  return offen ? { vorsatz: VORSATZ_OFFEN, text } : { text };
}

export type Inline = { typ: "text" | "b" | "i"; text: string } | { typ: "a"; text: string; href: string };
export type Block = { typ: "p"; inhalt: Inline[] } | { typ: "ul" | "ol"; punkte: Inline[][] };

const INLINE = /\*\*([^*]+)\*\*|\*([^*\n]+)\*|\[([^\]]+)\]\(([^)\s]+)\)/g;

function inline(s: string): Inline[] {
  const out: Inline[] = [];
  let pos = 0;
  for (const m of s.matchAll(INLINE)) {
    if (m.index! > pos) out.push({ typ: "text", text: s.slice(pos, m.index) });
    if (m[1] !== undefined) out.push({ typ: "b", text: m[1] });
    else if (m[2] !== undefined) out.push({ typ: "i", text: m[2] });
    else if (erlaubterLink(m[4])) out.push({ typ: "a", text: m[3], href: m[4] });
    else out.push({ typ: "text", text: m[3] });
    pos = m.index! + m[0].length;
  }
  if (pos < s.length) out.push({ typ: "text", text: s.slice(pos) });
  return out;
}

const PUNKT = /^\s*(?:([-*])|\d+\.)\s+(.*)$/;

/** Markdown subset: paragraphs, bold, italic, lists (wrapped lines joined), allowed links. */
export function markdown(text: string): Block[] {
  const bloecke: Block[] = [];
  for (const absatz of text.split(/\n\s*\n/)) {
    const zeilen = absatz.split("\n").map((z) => z.trimEnd()).filter((z) => z.trim());
    if (!zeilen.length) continue;
    let p: string[] = [];
    let liste: { typ: "ul" | "ol"; punkte: string[] } | null = null;
    const schliesse = () => {
      if (p.length) bloecke.push({ typ: "p", inhalt: inline(p.join(" ")) });
      if (liste) bloecke.push({ typ: liste.typ, punkte: liste.punkte.map(inline) });
      p = [];
      liste = null;
    };
    for (const z of zeilen) {
      const m = PUNKT.exec(z);
      if (m) {
        const typ = m[1] ? "ul" : "ol";
        if (p.length || (liste && liste.typ !== typ)) schliesse();
        liste ??= { typ, punkte: [] };
        liste.punkte.push(m[2]);
      } else if (liste) {
        liste.punkte[liste.punkte.length - 1] += ` ${z.trim()}`;
      } else {
        p.push(z.trim());
      }
    }
    schliesse();
  }
  return bloecke;
}

export type Denkart = "antwort" | "unbekannt" | "dialog";
const DENK = { basis: 700, proZeichen: 8, max: 1800, unbekannt: 600, dialog: 500, jitter: 0.15, reduziert: 0.5 };

/**
 * Pseudo-thinking delay in ms before an answer is shown: 700 ms + 8 ms per answer character
 * (cap 1800 ms), "weiß ich nicht" 600 ms, dialog step 500 ms; ±15 % jitter from `zufall()` in
 * [0, 1] (0.5 = none), never above the cap; half with reduced motion. Time already spent
 * (loading, recognition) is subtracted, so a slow first load adds no wait on top.
 */
export function denkzeit(
  laenge: number, art: Denkart, zufall: () => number,
  opt: { reduziert?: boolean; vergangen?: number } = {},
): number {
  const ziel = art === "unbekannt" ? DENK.unbekannt
    : art === "dialog" ? DENK.dialog
    : Math.min(DENK.basis + DENK.proZeichen * Math.max(0, laenge), DENK.max);
  let d = Math.min(ziel * (1 + (zufall() * 2 - 1) * DENK.jitter), DENK.max);
  if (opt.reduziert) d *= DENK.reduziert;
  return Math.max(0, d - (opt.vergangen ?? 0));
}
