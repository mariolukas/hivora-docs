# Shared core

The hybrid intent recognizer behind one small interface, used by the Hivora docs widget and the
website assistant. It runs in a Web Worker; the main thread only sends text and gets the top
matches back. Nothing is generated and nothing leaves the browser except fetches of static
artifacts.

    make -C chatbot core         # esbuild -> chatbot/core/dist/ (gitignored, an intermediate)
    make -C chatbot core-check   # builds into a temp dir and checks the shape (part of `make check`)

`dist/` holds `kern.js` (ESM, the entry), `worker-hybrid.js` (IIFE), `kern.d.ts` (plus the
declarations it imports) and `THIRD-PARTY-NOTICES.txt`. Later tasks copy it into the website
artifacts. The docs widget bundles the same sources itself (`widget/build.mjs`).

## Frozen interface

`src/kern.ts`. Changes need an explicit decision, both consumers depend on it.

```ts
export function starteKern(basis: string, fristen?: Fristen): Kern;

export interface Kern {
  bereit(): Promise<void>;
  erkenne(text: string): Promise<Treffer[]>;
  beende(): void;
}
```

- `basis`: URL of the folder that holds `worker-hybrid.js`; the artifacts are read from
  `<basis>artefakte/` (`hybrid/`, `emb/`). A missing trailing `/` is added.
- `bereit()` resolves when the worker has loaded the artifacts. Loading starts in `starteKern`.
  A failure (error, `Zeitueberschreitung`) rejects and the next call starts a fresh worker.
- `erkenne(text)` returns at most 5 `Treffer` (`{ id, score }`), descending, `score` in [0, 1].
  Empty text and text without a letter or digit (for example emoji only) give `[]` without
  reaching the worker. Input is cut to 500 characters.
- `beende()` terminates the worker and rejects pending requests.
- `fristen` is `{ laden, erkennen }` in ms (default `FRISTEN`: 60 s load, 10 s per request).

Re-exports from `kern.ts`: `stufe(treffer, { hoch, tief })`, `denkzeit(laenge, art, zufall, opt?)`,
`normalize`, and the types `Treffer`, `Schwellen`, `Stufe`, `Denkart`, `Fristen`.

`starteKernMit(neu, basis, fristen?)` takes a worker factory instead of creating a `Worker`
(tests, fake workers); it is not part of the frozen interface.

## Source

| File | Content |
| --- | --- |
| `normalize.ts` | text normalization, parity with `pipeline/normalize.py` |
| `erkenner.ts` | `Treffer`, `Erkenner`, `vorbereiten`, `klemme`, `top5`, fetch helpers |
| `embedding.ts` | static-embedding recognizer; `laden(basis, { trainVektoren: false })` skips the training sentences |
| `hybrid.ts` | logistic regression over char n-grams and the sentence vector (`pipeline/hybrid.py`) |
| `workerclient.ts` | `ErkennerClient`: request ids, timeouts, dropping a stuck worker |
| `worker.ts` | the hybrid worker (`laden`, `erkenne`) |
| `stufen.ts`, `denkzeit.ts` | answer tiers (`pipeline/stufen.py`) and the pseudo-thinking delay |
| `kern.ts` | the public entry |

Fetches use normal HTTP caching (artifact folders are versioned). `setzeCacheModus("no-store")`
(`erkenner.ts`) exists for the PoC measurement harness only (`poc/src/worker.ts`), which wants
cold loads. The hybrid does not fetch `emb/train-vecs.i8.bin` or `emb/train-ids.json`.

Tests: `core/test/` (`npx vitest run core`). Parity with the Python reference stays in
`poc/test/hybrid-artefakte.test.ts` and `tests/test_hybrid.py`.
