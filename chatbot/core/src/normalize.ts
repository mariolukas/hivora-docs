// Text normalization shared with the Python pipeline (tests/fixtures/normalize.json).
const UMLAUTS: Record<string, string> = { "ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss" };

export function normalize(text: string): string {
  const s = text.normalize("NFC").toLowerCase().replace(/[äöüß]/g, (c) => UMLAUTS[c]);
  return s.replace(/[^\p{L}\p{N}]+/gu, " ").trim();
}
