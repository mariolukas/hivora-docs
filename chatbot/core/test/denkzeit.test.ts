import { describe, expect, it } from "vitest";
import { denkzeit } from "../src/denkzeit";

describe("denkzeit (pseudo-thinking delay)", () => {
  const mitte = () => 0.5; // no jitter
  it("answers: 700 ms + 8 ms per character, capped at 1800 ms", () => {
    expect(denkzeit(0, "antwort", mitte)).toBe(700);
    expect(denkzeit(50, "antwort", mitte)).toBe(1100);
    expect(denkzeit(5000, "antwort", mitte)).toBe(1800);
  });

  it("is shorter for 'weiß ich nicht' and for dialog steps", () => {
    expect(denkzeit(500, "unbekannt", mitte)).toBe(600);
    expect(denkzeit(500, "dialog", mitte)).toBe(500);
  });

  it("jitters by at most 15 % and never exceeds the cap", () => {
    expect(denkzeit(50, "antwort", () => 0)).toBeCloseTo(935);
    expect(denkzeit(50, "antwort", () => 1)).toBeCloseTo(1265);
    expect(denkzeit(5000, "antwort", () => 1)).toBe(1800);
    expect(denkzeit(0, "dialog", () => 0)).toBeCloseTo(425);
    expect(denkzeit(0, "dialog", () => 1)).toBeCloseTo(575);
    for (let i = 0; i <= 10; i += 1) {
      const d = denkzeit(80, "antwort", () => i / 10);
      expect(d).toBeGreaterThanOrEqual(1340 * 0.85 - 1e-9);
      expect(d).toBeLessThanOrEqual(1800);
    }
  });

  it("halves the delay with reduced motion", () => {
    expect(denkzeit(50, "antwort", mitte, { reduziert: true })).toBe(550);
    expect(denkzeit(0, "unbekannt", mitte, { reduziert: true })).toBe(300);
  });

  it("subtracts time already spent and never goes below zero", () => {
    expect(denkzeit(50, "antwort", mitte, { vergangen: 400 })).toBe(700);
    expect(denkzeit(50, "antwort", mitte, { vergangen: 5000 })).toBe(0);
    expect(denkzeit(50, "antwort", mitte, { reduziert: true, vergangen: 550 })).toBe(0);
  });
});
