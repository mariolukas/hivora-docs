import { describe, expect, it } from "vitest";
import {
  dokuLink, erlaubterLink, markdown, quelleLink, rahmen, stufe, suchLink, type Eintrag,
} from "../src/logik";

const S = { hoch: 0.38, tief: 0.23 };
const e = (over: Partial<Eintrag> = {}): Eintrag => ({
  id: "faq/x", art: "faq", produkt: "app", titel: "Kostet die App etwas?", text: "Nein.", geloest: null, ...over,
});

describe("stufe (mirrors pipeline/stufen.py)", () => {
  it("answers directly at or above hoch", () => {
    expect(stufe([{ id: "faq/a", score: 0.38 }, { id: "faq/b", score: 0.1 }], S)).toEqual({ stufe: "direkt", ids: ["faq/a"] });
    expect(stufe([{ id: "faq/a", score: 0.91 }], S)).toEqual({ stufe: "direkt", ids: ["faq/a"] });
  });

  it("suggests up to three entries between tief and hoch, skipping unbekannt", () => {
    const t = [
      { id: "faq/a", score: 0.3 }, { id: "unbekannt", score: 0.2 }, { id: "faq/b", score: 0.1 },
      { id: "faq/c", score: 0.05 }, { id: "faq/d", score: 0.01 },
    ];
    expect(stufe(t, S)).toEqual({ stufe: "vorschlag", ids: ["faq/a", "faq/b", "faq/c"] });
    expect(stufe([{ id: "faq/a", score: 0.23 }], S)).toEqual({ stufe: "vorschlag", ids: ["faq/a"] });
  });

  it("is unknown below tief, on no hits, or when unbekannt wins", () => {
    expect(stufe([{ id: "faq/a", score: 0.229 }], S)).toEqual({ stufe: "unbekannt", ids: [] });
    expect(stufe([], S)).toEqual({ stufe: "unbekannt", ids: [] });
    expect(stufe([{ id: "unbekannt", score: 0.9 }, { id: "faq/a", score: 0.05 }], S)).toEqual({ stufe: "unbekannt", ids: [] });
  });
});

describe("links", () => {
  it("builds a docs link relative to the page from docname#anker", () => {
    expect(dokuLink("sense/montage#schritt-2", "../")).toBe("../sense/montage.html#schritt-2");
    expect(dokuLink("sense/montage", "./")).toBe("./sense/montage.html");
    expect(dokuLink("index", "../../")).toBe("../../index.html");
  });

  it("builds a search link relative to the page", () => {
    expect(suchLink("Kostet die App etwas?", "../")).toBe("../search.html?q=Kostet%20die%20App%20etwas%3F");
    expect(suchLink("Ä & ß", "./")).toBe("./search.html?q=%C3%84%20%26%20%C3%9F");
  });

  it("links the docs location of an entry if it has one, else the search for its title", () => {
    expect(quelleLink(e({ links: ["app/hornetlog#kosten"] }), "../")).toEqual({
      art: "doku", href: "../app/hornetlog.html#kosten", text: "In der Dokumentation lesen",
    });
    expect(quelleLink(e(), "../")).toEqual({
      art: "suche", href: "../search.html?q=Kostet%20die%20App%20etwas%3F", text: "In der Dokumentation suchen",
    });
    expect(quelleLink(e({ links: [] }), "./").art).toBe("suche");
  });

  it("allows only docs, hivora.eu, the forum and mail links", () => {
    expect(erlaubterLink("https://docs.hivora.eu/de/latest/")).toBe(true);
    expect(erlaubterLink("https://hivora.eu/preise")).toBe(true);
    expect(erlaubterLink("https://hivora.discourse.group/t/x/12")).toBe(true);
    expect(erlaubterLink("mailto:support@hivora.eu")).toBe(true);
    expect(erlaubterLink("https://www.thingiverse.com/thing:1")).toBe(false);
    expect(erlaubterLink("/04-Anleitungen/aufbau-materialliste.md")).toBe(false);
    expect(erlaubterLink("javascript:alert(1)")).toBe(false);
    expect(erlaubterLink("https://hivora.eu.evil.example/")).toBe(false);
  });
});

describe("rahmen (design 7.2)", () => {
  const offen = e({
    art: "problem", geloest: false,
    text: "**Symptom:** Geht nicht.\n\n**Lösung (Hivora-Team):** sollte mit 1.6.0 behoben sein\n\n**Workaround (Hivora-Team):** Neu starten.\n\n**Stand:** offen",
  });

  it("frames an open problem as known, keeps the workaround and drops any solution paragraph", () => {
    const r = rahmen(offen);
    expect(r.vorsatz).toBe("Das ist ein bekanntes Problem, das Hivora-Team ist dran.");
    expect(r.text).toBe("**Symptom:** Geht nicht.\n\n**Workaround (Hivora-Team):** Neu starten.\n\n**Stand:** offen");
  });

  it("shows solved problems and FAQ entries verbatim without a preface", () => {
    expect(rahmen(e())).toEqual({ text: "Nein." });
    const geloest = e({ art: "problem", geloest: true, text: "**Lösung (Hivora-Team):** Update." });
    expect(rahmen(geloest)).toEqual({ text: "**Lösung (Hivora-Team):** Update." });
  });

  it("relabels a user report as 'Andere Nutzer berichten' and never as a solution", () => {
    const r = rahmen(e({ art: "problem", geloest: false, text: "**Symptom:** A.\n\n**Lösung (Nutzerbericht):** Kabel tauschen." }));
    expect(r.text).toBe("**Symptom:** A.\n\nAndere Nutzer berichten: Kabel tauschen.");
    const f = rahmen(e({ text: "**Nutzerbericht:** Hilft bei mir." }));
    expect(f.text).toBe("Andere Nutzer berichten: Hilft bei mir.");
  });
});

describe("markdown subset", () => {
  it("parses paragraphs, bold, italic and lists with wrapped lines", () => {
    const b = markdown("**Symptom:** Die *App* hängt.\n\n1. Erst\n   weiter\n2. Dann\n\n- a\n- b");
    expect(b).toEqual([
      { typ: "p", inhalt: [{ typ: "b", text: "Symptom:" }, { typ: "text", text: " Die " }, { typ: "i", text: "App" }, { typ: "text", text: " hängt." }] },
      { typ: "ol", punkte: [[{ typ: "text", text: "Erst weiter" }], [{ typ: "text", text: "Dann" }]] },
      { typ: "ul", punkte: [[{ typ: "text", text: "a" }], [{ typ: "text", text: "b" }]] },
    ]);
  });

  it("keeps allowed links and turns other links into plain text", () => {
    expect(markdown("Im [Forum](https://hivora.discourse.group/t/x) oder [Materialliste](/04-Anleitungen/m.md).")).toEqual([
      { typ: "p", inhalt: [
        { typ: "text", text: "Im " }, { typ: "a", text: "Forum", href: "https://hivora.discourse.group/t/x" },
        { typ: "text", text: " oder " }, { typ: "text", text: "Materialliste" }, { typ: "text", text: "." },
      ] },
    ]);
  });

  it("never produces HTML: tags stay text", () => {
    expect(markdown("<img src=x onerror=alert(1)>")).toEqual([{ typ: "p", inhalt: [{ typ: "text", text: "<img src=x onerror=alert(1)>" }] }]);
  });
});
