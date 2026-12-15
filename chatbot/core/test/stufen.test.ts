import { describe, expect, it } from "vitest";
import { stufe } from "../src/stufen";

const S = { hoch: 0.38, tief: 0.23 };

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
