import { describe, expect, it } from "vitest";
import { auswerten, kalibriere, type Zeile } from "../src/auswertung";

const t = (id: string, score: number) => ({ id, score });

describe("auswerten", () => {
  const known: Zeile[] = [
    { erwartet: "a", treffer: [t("a", 0.9), t("b", 0.1)] },
    { erwartet: "b", treffer: [t("c", 0.8), t("b", 0.7), t("a", 0.1)] },
    { erwartet: "c", treffer: [t("d", 0.9), t("e", 0.5), t("f", 0.4), t("c", 0.3)] },
  ];

  it("counts top1 and top3 on known rows", () => {
    const r = auswerten(known, 0.5);
    expect(r.top1).toBeCloseTo(1 / 3);
    expect(r.top3).toBeCloseTo(2 / 3);
  });

  it("returns 0 for unbekanntRichtig without unknown rows", () => {
    expect(auswerten(known, 0.5).unbekanntRichtig).toBe(0);
  });

  it("known row below the threshold is a miss", () => {
    const rows: Zeile[] = [{ erwartet: "a", treffer: [t("a", 0.4)] }];
    expect(auswerten(rows, 0.5).top1).toBe(0);
    expect(auswerten(rows, 0.5).top3).toBe(0);
    expect(auswerten(rows, 0.3).top1).toBe(1);
  });

  it("score equal to the threshold counts as known", () => {
    const rows: Zeile[] = [
      { erwartet: "a", treffer: [t("a", 0.5)] },
      { erwartet: "unbekannt", treffer: [t("a", 0.5)] },
    ];
    const r = auswerten(rows, 0.5);
    expect(r.top1).toBe(1);
    expect(r.unbekanntRichtig).toBe(0);
  });

  it("unknown row is right below the threshold, on top id unbekannt, or with no hits", () => {
    const rows: Zeile[] = [
      { erwartet: "unbekannt", treffer: [t("a", 0.4)] },
      { erwartet: "unbekannt", treffer: [t("unbekannt", 0.95)] },
      { erwartet: "unbekannt", treffer: [] },
      { erwartet: "unbekannt", treffer: [t("a", 0.9)] },
    ];
    expect(auswerten(rows, 0.5).unbekanntRichtig).toBeCloseTo(3 / 4);
  });

  it("accepts ids from auchRichtig", () => {
    const rows: Zeile[] = [{ erwartet: "a", auchRichtig: ["z"], treffer: [t("z", 0.9)] }];
    expect(auswerten(rows, 0.5).top1).toBe(1);
  });

  it("known row whose top id is unbekannt is a miss", () => {
    const rows: Zeile[] = [{ erwartet: "a", treffer: [t("unbekannt", 0.9), t("a", 0.8)] }];
    expect(auswerten(rows, 0.5).top1).toBe(0);
  });
});

describe("kalibriere", () => {
  it("picks a threshold between separated score distributions", () => {
    const rows: Zeile[] = [
      ...[0.8, 0.85, 0.9, 0.95].map((s) => ({ erwartet: "a", treffer: [t("a", s)] })),
      ...[0.1, 0.2, 0.25, 0.3].map((s) => ({ erwartet: "unbekannt", treffer: [t("a", s)] })),
    ];
    const s = kalibriere(rows);
    expect(s).toBeGreaterThan(0.3);
    expect(s).toBeLessThanOrEqual(0.8);
  });
});
