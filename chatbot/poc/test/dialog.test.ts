import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import { antworte, findeOption, starte, type Dialog, type Zustand } from "../src/dialog";

// Same file the Python extractor is checked against (tests/test_dialogs.py).
const d: Dialog = JSON.parse(
  readFileSync(new URL("../../tests/fixtures/dialog-beispiel.json", import.meta.url), "utf8"),
);

const NACHT_FAQ = "faq/warum-ist-der-locktopf-nachts-nicht-erreichbar-oder-offline";

function schritt(z: Zustand, eingabe: string) {
  const r = antworte(d, z, eingabe);
  if (!r) throw new Error(`no option for ${eingabe}`);
  return r;
}

describe("starte", () => {
  it("asks the start question with its options", () => {
    const { zustand, ausgabe } = starte(d, {});
    expect(zustand).toEqual({ dialog: d.id, schritt: "nacht", angaben: {} });
    expect(ausgabe).toEqual({ frage: d.schritte.nacht.frage, optionen: ["Ja", "Nein", "Weiß ich nicht"] });
  });

  it("does not change the caller's angaben", () => {
    const angaben = { stromversorgung: "powerbank" };
    starte(d, angaben);
    expect(angaben).toEqual({ stromversorgung: "powerbank" });
  });
});

describe("antworte", () => {
  it("treats 'jo' like 'Ja'", () => {
    const { zustand } = starte(d, {});
    expect(antworte(d, zustand, "jo")).toEqual(antworte(d, zustand, "Ja"));
    expect(antworte(d, zustand, "jo")).toEqual({ zustand: null, ausgabe: { eintrag: NACHT_FAQ, ende: true } });
  });

  it("matches after normalize (case, punctuation, umlauts)", () => {
    const { zustand } = starte(d, {});
    expect(schritt(zustand, "  NEIN! ").zustand?.schritt).toBe("strom");
    expect(schritt(zustand, "weiss ich nicht").zustand?.schritt).toBe("strom");
    expect(schritt(zustand, "keine Ahnung").zustand?.schritt).toBe("strom");
  });

  it("returns null for free text that matches no option", () => {
    const { zustand } = starte(d, {});
    expect(antworte(d, zustand, "was kostet das")).toBeNull();
    expect(antworte(d, zustand, "")).toBeNull();
  });

  it("matches an option by its wert and remembers it under merkt", () => {
    const z = schritt(starte(d, {}).zustand, "Nein").zustand!;
    const r = schritt(z, "netzteil");
    expect(r.zustand).toEqual({ dialog: d.id, schritt: "wlan", angaben: { stromversorgung: "netzteil" } });
  });

  it("skips the strom step when stromversorgung is already known", () => {
    const { zustand } = starte(d, { stromversorgung: "powerbank" });
    const r = schritt(zustand, "Nein");
    // strom is skipped; powerbank shows its entry and continues to wlan in the same turn.
    expect(r.zustand?.schritt).toBe("wlan");
    expect(r.ausgabe).toEqual({
      eintrag: "faq/meine-powerbank-schaltet-sich-nachts-ab-was-tun",
      frage: d.schritte.wlan.frage,
      optionen: ["Ja", "Nein"],
    });
  });

  it("asks the merkt step when the known value fits no option", () => {
    const { zustand } = starte(d, { stromversorgung: "windrad" });
    expect(schritt(zustand, "Nein").zustand?.schritt).toBe("strom");
  });

  it("walks a complete path to ende: true", () => {
    let z = starte(d, {}).zustand;
    let r = schritt(z, "Weiß ich nicht");
    expect(r.ausgabe.frage).toBe(d.schritte.strom.frage);
    r = schritt(r.zustand!, "Powerbank");
    expect(r.ausgabe.eintrag).toBe("faq/meine-powerbank-schaltet-sich-nachts-ab-was-tun");
    expect(r.zustand?.angaben).toEqual({ stromversorgung: "powerbank" });
    r = schritt(r.zustand!, "nee");
    expect(r).toEqual({
      zustand: null,
      ausgabe: { eintrag: "problem/locktopf-ist-im-wlan-aber-auf-hivora-eu-kommt-nichts-an", ende: true },
    });
  });

  it("does not mutate the state it is given", () => {
    const { zustand } = starte(d, {});
    const vorher = structuredClone(zustand);
    schritt(schritt(zustand, "Nein").zustand!, "Powerbank");
    expect(zustand).toEqual(vorher);
  });
});

describe("findeOption synonyms", () => {
  const ja = [{ antwort: "Ja", weiter: "a" }, { antwort: "Nein", weiter: "b" }, { antwort: "Weiß ich nicht", weiter: "c" }];
  const handy = [{ antwort: "iPhone", wert: "ios", weiter: "a" }, { antwort: "Android", wert: "android", weiter: "b" }];
  const cases: [typeof ja, string, string | undefined][] = [
    [ja, "jep", "a"], [ja, "Klar", "a"], [ja, "nö", "b"], [ja, "Nee.", "b"],
    [ja, "weiß nicht", "c"], [ja, "keine ahnung", "c"], [ja, "vielleicht", undefined],
    [handy, "ios", "a"], [handy, "IPHONE", "a"], [handy, "samsung", "b"], [handy, "Android", "b"],
    [handy, "ja", undefined],
  ];
  for (const [optionen, eingabe, weiter] of cases) {
    it(`${JSON.stringify(eingabe)} -> ${weiter ?? "none"}`, () => {
      expect(findeOption(optionen, eingabe)?.weiter).toBe(weiter);
    });
  }
});
