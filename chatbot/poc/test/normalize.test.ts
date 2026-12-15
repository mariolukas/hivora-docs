import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import { normalize } from "../src/normalize";

const fixture: { in: string; out: string }[] = JSON.parse(
  readFileSync(new URL("../../tests/fixtures/normalize.json", import.meta.url), "utf8"),
);

describe("normalize", () => {
  it("has fixture rows", () => expect(fixture.length).toBeGreaterThan(10));
  for (const row of fixture) {
    it(`matches Python for ${JSON.stringify(row.in)}`, () => {
      expect(normalize(row.in)).toBe(row.out);
    });
  }
});
