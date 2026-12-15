import { describe, expect, it } from "vitest";
import { MiniSearchErkenner } from "../src/minisearch";

const wissen = [
  { id: "faq/kosten", titel: "Kostet die App etwas?", text: "Die App ist kostenlos." },
  { id: "faq/konto", titel: "Brauche ich ein Benutzerkonto?", text: "Ein Konto ist nötig, um Sichtungen zu melden." },
];

describe("MiniSearchErkenner", () => {
  const e = new MiniSearchErkenner();
  e.ladeEintraege(wissen);

  it("returns [] for empty input", async () => expect(await e.erkenne("")).toEqual([]));
  it("returns [] for symbols only", async () => expect(await e.erkenne("🐝🐝")).toEqual([]));
  it("finds the matching entry with scores in [0,1]", async () => {
    const r = await e.erkenne("Ist die App kostenlos?");
    expect(r[0].id).toBe("faq/kosten");
    for (const x of r) {
      expect(x.score).toBeGreaterThanOrEqual(0);
      expect(x.score).toBeLessThanOrEqual(1);
    }
  });
  it("handles 2000 characters in under 200 ms", async () => {
    const long = "kostenlos konto sichtung ".repeat(80);
    expect(long.length).toBeGreaterThanOrEqual(2000);
    const t0 = performance.now();
    await e.erkenne(long);
    expect(performance.now() - t0).toBeLessThan(200);
  });
});
