# Website-Assistent für hivora.eu – Implementierungsplan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Anonyme deutschsprachige Besucher von hivora.eu bekommen unten rechts einen
Assistenten. Er beantwortet Website-FAQ wörtlich, lenkt technische Fragen in die
Dokumentation und leitet Unbekanntes an `/kontakt` weiter, vollständig im Browser.

**Architecture:**
- Zuerst wird ein gemeinsamer Kern (`chatbot/core/`) aus PoC und Doku-Widget
  herausgelöst.
- Die Pipeline in hivora-docs bekommt ein Profil „website“. Es liest die FAQ aus
  `de.json` von hivora-cloud und die technischen Ziele aus dem Vault-Auszug,
  erzeugt Trainingsdaten mit Gemma auf R.A.L.F., trainiert den Hybrid und exportiert
  versionierte Artefakte samt gebautem Kern.
- hivora-cloud übernimmt sie per Skript nach `public/assistent/<version>/`. Eine
  träge geladene React-Komponente zeigt den Knopf.

**Tech Stack:**
- hivora-docs: Python 3.13 (pytest, numpy, scikit-learn), TypeScript, esbuild, Vitest,
  Playwright, `@huggingface/tokenizers` 0.2.0.
- hivora-cloud: React/Vite, Vitest + Testing Library, Playwright; Tests nur im
  Docker-Container.

**Spec:** `planung/2026-12-15-website-assistent-design.md` (freigegeben 15.12.2026).
Hintergrund: `planung/2026-12-15-chatbot-design.md`,
`planung/2026-12-15-chatbot-poc-ergebnis.md`, `chatbot/README.md`.

## Global Constraints

- Laufzeit nur im Browser; keine Anfragen außer an den eigenen Ursprung; kein CDN.
- Antworten sind nur wörtliche FAQ-Antworten aus `de.json`. Der Antworttext wird zur
  Laufzeit per i18n-Schlüssel gelesen und nie in Artefakte kopiert. Aus
  Vault-Einträgen werden nur Titel und Link ausgeliefert.
- FAQ-Quelle: `docker/hivora-frontend/src/i18n/locales/de.json`, Namensräume in
  dieser Reihenfolge: `landing`, `hornetlog`, `sense`, `cloud`, `pricing`, mit den
  Schlüsseln `faq<N>Q`/`faq<N>A`, ab N=1 lückenlos. `pricing.faqPilotQ/A` ist
  ausgenommen. Heute sind es 49 Paare.
- Technisches Wissen kommt nur aus dem öffentlichen Vault-Auszug. Ausgelieferte
  Dateien dürfen `sources:`, `[^`, `mailbox:`, `repo:` und `freigabe: intern` nicht
  enthalten (`[^` als Regex in gebautem JS ist ausgenommen).
- Nutzertexte sind Deutsch in du-Form, „Dokumentation“, nie „Handbuch“. Repo-Dateien
  sind Englisch (Code, Kommentare, Commits). In hivora-cloud gilt dessen Konvention
  (`AGENTS.md`).
- Der Knopf erscheint nur für Anonyme, nur auf den Routen der `LocalePublicRoute`
  ohne Sprachpräfix (`/`, `/kontakt`, `/preise`, `/privacy`, `/impressum`) und nur
  bei Sprache `de`. Er fehlt in der vorgerenderten HTML-Ausgabe und im
  Partner-Widget-Bundle.
- Matomo: genau ein Ereignis „Assistent geöffnet“ (Kategorie `assistent`, Aktion
  `geoeffnet`), ohne Inhalt, nur nach Zustimmung. Kein Cookie, kein Web Storage.
- Qualitätsziel (Design §5.10, gemessen auf der Messhälfte des Website-Testsatzes):
  - direkte FAQ-Antworten ≥ 90 % richtig;
  - FAQ geholfen ≥ 80 %;
  - technisch → Dokumentation ≥ 80 % bei falscher FAQ-Antwort ≤ 5 %;
  - unbekannt/speziell → Kontakt ≥ 80 %.

  Bei Verfehlung gilt: Beta, wenn die falschen Direktantworten ≤ 10 % liegen und
  unbekannt → Kontakt ≥ 80 %; sonst eine Verbesserungsrunde, dann entscheidet Mario.
- Schwellen werden nur an der Kalibrierhälfte gesetzt. Die Messhälfte wird genau
  einmal, im Endlauf, angesehen.
- Commits nur lokal. Pushen, Deployen und Merge nur nach Rückfrage bei Mario.
  Dienste auf R.A.L.F. (llama-server) nie anfassen; LLM-Anfragen nacheinander.
- hivora-docs arbeitet auf dem lokalen Branch `chatbot-poc` im Worktree
  `hivora-docs-chatbot`. hivora-cloud arbeitet auf einem neuen Branch
  `feat/website-assistent` in einem eigenen Worktree
  `../hivora-cloud-assistent`, weil der Hauptordner fremde, nicht committete
  Änderungen hat.
- Feste Sätze (exakt so; Mario sieht sie in Task 3 durch):
  - Kopfzeile: „Hivora-Assistent“, Untertitel: „Automatischer Assistent – antwortet aus unseren FAQ“, Kennzeichen „Beta“
  - Begrüßung: „Hallo! Frag mich etwas zu Hivora – zum Beispiel:“
  - Technisch: „Das ist eine technische Frage – dazu steht alles in der Dokumentation:“
  - Unbekannt: „Dazu kann ich dir leider nichts Sicheres sagen. Schreib uns am besten über das Kontaktformular – wir melden uns.“
  - Knopf: „Zum Kontaktformular“
  - Vorschläge: „Meintest du …?“
  - Laden: „Ich lade kurz …“
  - Fehler: „Ich kann gerade nicht antworten. Schreib uns über das Kontaktformular oder schau in die Dokumentation.“

## Review Focus

1. **Eingeloggter Nutzer beim Seitenstart:** Solange der Refresh läuft, darf kein
   Knopf aufblitzen, auch nicht für einen Frame. → Task 7, Test
   `does not render before auth bootstrap settles`.
2. **Ein FAQ-Schlüssel fehlt zur Laufzeit in `de.json`** (FAQ gelöscht, Modell
   alt): Der Assistent zeigt nie den rohen Schlüssel. Er nimmt dann den Weg „Unbekannt“.
   → Task 7, Test `missing i18n key falls back to contact`.
3. **Das Modell lädt nicht oder zu langsam:** Das Fenster bleibt bedienbar und
   zeigt den Fehlersatz. Beim nächsten Öffnen versucht es erneut. → Task 7, Tests
   `shows error sentence on worker failure`, `retries on reopen`.
4. **Leere, sehr lange (> 500 Zeichen) oder nur Emoji-Eingaben:** Es gibt keinen
   Absturz und keinen Leerlauf. Leer wird nicht gesendet, Emoji nimmt den Weg
   „Unbekannt“, und lange Eingaben werden gekürzt. → Task 1, Test
   `kern.erkenne handles empty, emoji and long input`.
5. **Sprachwechsel bei offenem Fenster:** Fenster und Knopf verschwinden, und es
   bleibt kein laufender Worker-Timer zurück. → Task 7, Test
   `closes on language switch`.

---

### Task 1: Gemeinsamer Kern `chatbot/core/`

**Files:**
- Create: `chatbot/core/src/{normalize,erkenner,hybrid,workerclient,worker,stufen,denkzeit,kern}.ts`,
  `chatbot/core/build.mjs`, `chatbot/core/README.md`, `chatbot/core/test/*.test.ts`
- Modify: `chatbot/poc/src/*` and `chatbot/widget/src/*` import from `chatbot/core/src`
  (no copies left behind); `chatbot/Makefile` (`core`, `core-check` in `check`);
  `chatbot/package.json` (vitest includes core)

**Interfaces:**
- Consumes: the existing modules in `chatbot/poc/src` (normalize, erkenner, hybrid,
  workerclient, worker) and `chatbot/widget/src/logik.ts` (`stufe`, `denkzeit`).
- Produces:
  - `chatbot/core/src/kern.ts`, the public entry:
    `starteKern(basis: string, fristen?: Fristen): Kern`, with
    `interface Kern { bereit(): Promise<void>; erkenne(text: string): Promise<Treffer[]>; beende(): void }`.
  - Re-exports: `stufe(treffer, {hoch, tief})`, `denkzeit(...)`,
    `normalize`, and the types `Treffer`, `Schwellen`, `Stufe`.
  - The build output is an ESM bundle `kern.js` plus `worker-hybrid.js` and `kern.d.ts`.
    `starteKern` loads `worker-hybrid.js` relative to `basis`.

Behaviour stays identical except for two fixes:
- The hybrid no longer fetches `emb/train-vecs.i8.bin` or `emb/train-ids.json`.
- The fetches drop `no-store` (versioned folders make caching safe).

The PoC measurement harness (repeats, `bytesGeladen`) stays in `chatbot/poc/src`.

- [ ] **Step 1: Failing tests** in `chatbot/core/test/`:
  - `kern.test.ts`, with a fake worker:
    - `starteKern` resolves `bereit`;
    - `erkenne` returns top 5 sorted;
    - `kern.erkenne handles empty, emoji and long input`, where `""` → `[]`,
      `"🐝🐝"` → `[]`, and a 2,000-character input returns without error.
  - `hybrid-laden.test.ts`: a stubbed `fetch` records URLs. After `laden`, none of
    them ends in `train-vecs.i8.bin` or `train-ids.json`.
- [ ] **Step 2:** `npx vitest run core` → FAIL.
- [ ] **Step 3:** Move the code, adjust the imports in poc/widget, and write
  `core/build.mjs` (esbuild ESM for `kern.ts`, IIFE for the worker, `legalComments:
  "linked"`, notices via `tools/notices.mjs`, `tsc --emitDeclarationOnly` for
  `kern.d.ts`). `core/README.md` documents the interface above as frozen.
- [ ] **Step 4:** `make -C chatbot check` → all green. This includes the hybrid
  parity test on the shipped artifacts and the widget/PoC drift checks; the latter
  pass after a rebuild because only the bundle source moved. Widget e2e passes.
- [ ] **Step 5:** Commit: `refactor(chatbot): extract shared core for docs widget and website assistant`.

### Task 2: FAQ-Extraktion und FAQ-Hash

**Files:**
- Create: `chatbot/pipeline/website_faq.py`, `chatbot/tests/test_website_faq.py`,
  `chatbot/tests/fixtures/website-de.json` (a small i18n extract),
  `chatbot/tests/fixtures/faq-hash.json` (shared with the frontend in Task 6)
- Modify: `chatbot/Makefile` (variable `CLOUD ?= ../../hivora-cloud`)

**Interfaces:**
- Produces:
  - `@dataclass Faq(id: str, schluessel: str, frage: str, antwort: str)`, with
    `id = "faq-web/" + schluessel`, e.g. `faq-web/sense.faq3`, and
    `schluessel = "<ns>.faq<N>"`.
  - `lade_faq(de_json: Path) -> list[Faq]`, in namespace order and then N.
  - `faq_hash(faqs: list[Faq]) -> str`: sha256 hex of the UTF-8 bytes of
    `json.dumps([[f.schluessel, f.frage] for f in faqs], ensure_ascii=False, separators=(",", ":"))`.
    It is byte-identical to `JSON.stringify` in JS for these strings.

- [ ] **Step 1: Failing tests:**
  - `test_lade_faq_order_and_ids`: on the fixture, ids and order are exact and
    `pricing.faqPilotQ` is absent.
  - `test_lade_faq_stops_at_gap`: `faq1`, `faq2`, `faq4` gives 2 pairs.
  - `test_faq_hash_matches_fixture`: equal to `faq-hash.json["hash"]`.
  - `test_real_de_json_has_49_pairs` (skips with a reason if `$(CLOUD)` is missing):
    `len == 49`.
  - `test_matches_generate_llms`: runs `node scripts/generate-llms.mjs`'s pair logic
    in hivora-cloud via a tiny node one-liner that imports nothing and parses the
    same JSON. Keys and questions must be identical. It skips if Node or the
    checkout is missing.
- [ ] **Step 2:** FAIL. **Step 3:** Implement. **Step 4:** PASS.
- [ ] **Step 5:** Commit: `feat(chatbot): read website FAQ from the frontend i18n file`.

### Task 3: Website-Testsatz und feste Sätze (mit Durchsicht durch Mario)

**Files:**
- Create: `chatbot/data/website/test/fragen.de.jsonl`, `chatbot/data/website/test/STICHPROBE.md`,
  `chatbot/data/website/saetze.de.json` (the fixed sentences from Global Constraints),
  `chatbot/tests/test_website_testset.py`

**Interfaces:**
- Consumes: `lade_faq`; the vault ids from `chatbot/poc/public/artefakte/knowledge.de.json`;
  `testset.load_testset` and `split` (seed `"website"`).
- Produces: the rows `{frage, erwartet, typ, auch_richtig?}`.
  - `typ` is one of `faq|technisch|unbekannt|umgangssprache|tippfehler`.
  - `erwartet` is a `faq-web/…` id, a vault id (for technical questions), or `"unbekannt"`.
  - FAQ/vault twins go in `auch_richtig`, with the FAQ preferred as `erwartet`.

- [ ] **Step 1: Failing test** `test_website_testset_shape`:
  - ≥ 200 rows; ≥ 50 with `erwartet == "unbekannt"`; ≥ 40 with a vault id;
  - every FAQ id appears at least twice;
  - all ids exist;
  - no row is a near-copy of an FAQ question (difflib ratio < 0.8);
  - the split halves are each ≥ 80 rows.
- [ ] **Step 2:** Write the questions the way real visitors talk: prospects, club
  members, beekeepers; colloquial, with typos. Unknown/special covers offers,
  cooperation, press, delivery to Switzerland and similar, plus off-topic.
  Never derive them from training data, because none exists yet.
- [ ] **Step 3:** PASS. Commit: `test(chatbot): website assistant test set and fixed sentences`.
- [ ] **Step 4: STOPP. Show Mario `STICHPROBE.md`**, with 30 rows including all
  unknown/special types, and `saetze.de.json`. Apply his corrections and commit
  them, before Task 4 starts.

### Task 4: Trainingsdaten „website“ auf R.A.L.F.

**Files:**
- Modify: `chatbot/pipeline/dataset.py`, adding
  `fragen_faq(faq: Faq, n: int, nachbar_fragen: list[str], complete=None) -> list[str]`
  and `luecken_website(faqs, n: int, complete=None) -> list[str]`.
  Add `build_website(faqs, technik_rows, offtopic_rows, testset, n_para=30, n_neg=150, seed=15) -> list[dict]`.
- Modify: `chatbot/Makefile`, target `website-dataset`
- Create: `chatbot/data/website/train/{train.de.jsonl,stats.json,README.md,leakcheck.json}`
- Test: `chatbot/tests/test_dataset.py` (new cases, fake `complete`)

**Interfaces:**
- Consumes:
  - `lade_faq`;
  - the doc training rows `chatbot/data/train/train.de.jsonl`: rows whose id is a vault
    id become the technical rows, keeping their id;
  - the round-1 off-topic negatives (ids `unbekannt`);
  - `leakcheck.naechste_paare`, `dataset.tippfehler`, `robust_complete`.
- Produces: `train.de.jsonl` rows `{text, id}`, ≥ 25 rows per FAQ id, with the technical
  rows taken over unchanged.

Rules from the PoC:
- The prompt for `luecken_website` contains only a neutral description of hivora.eu
  (what Hivora, Sense, the app and Cloud are) and the FAQ questions as "answered,
  avoid them". It gives no topic hints and no examples, and it is written without
  looking at the test set.
- Leak guard for every row against every test question:
  - token Jaccard: drop at ≥ 0.8, and at ≥ 0.5 for `unbekannt`;
  - embedding cosine ≥ 0.80 with the reference embedder on R.A.L.F.: drop.
  - Report the maximum values in `leakcheck.json`.

- [ ] **Step 1: Failing tests:**
  - `test_fragen_faq_uses_neighbours`: the prompt contains the neighbour questions.
  - `test_luecken_website_prompt_has_no_topics`: the prompt contains none of the
    words in `["Preis", "Garantie", "Export", "Sprache", "Lieferung"]`.
  - `test_build_website_counts_and_leak`: with a fake LLM, ≥ 25 rows per FAQ id;
    a test question planted in the LLM output is dropped.
- [ ] **Step 2:** FAIL. **Step 3:** Implement. **Step 4:** PASS locally.
- [ ] **Step 5:** `make -C chatbot ralf-sync`; then on R.A.L.F., in the background with
  nohup and a checkpoint: `make -C chatbot website-dataset CLOUD=<path of the synced
  de.json>`; then `make -C chatbot ralf-fetch`. Check `stats.json`. Commit:
  `feat(chatbot): website training data generated on ralf`.

### Task 5: Training, Export, Messung und Ergebnisbericht

**Files:**
- Create: `chatbot/pipeline/website.py`, with
  - `trainiere_website(train: Path, faqs, ziele_technik) -> HybridModell`, which
    reuses `hybrid.trainiere` and `embed.lda_projektion` with the frozen PoC
    configuration `C=10, ew=0.5, min_df=2`;
  - `exportiere_website(out: Path, …) -> dict` (manifest);
  - `website_auswerten(zeilen: list[dict], hoch: float, tief: float, ziele: dict) -> dict`.
- Create: `chatbot/tests/test_website.py`, `chatbot/website/artefakte/` (committed),
  and `planung/2026-12-XX-website-assistent-ergebnis.md`
- Modify: `chatbot/Makefile`, targets `website-train` and `website-export`; the measuring
  page `chatbot/poc` gets the parameter `?profil=website`, whose base is
  `website/artefakte/`, and writes the per-row top 5 to `chatbot/poc/ergebnisse/website/<browser>.json`.

**Interfaces:**
- Produces in `chatbot/website/artefakte/`:
  - `hybrid/`, plus `emb/` with its own LDA projection baked into the vocabulary, and
    `tokenizer.json`;
  - `ziele.de.json`: `[{id, art: "faq", schluessel} | {id, art: "technisch", titel, link}]`,
    with no answer texts;
  - `stufen.json`: `{hoch, tief}`;
  - `kern.js`, `worker-hybrid.js`, `kern.d.ts` from Task 1, plus `THIRD-PARTY-NOTICES.txt`;
  - `manifest.json`:
    `{version: sha256-first-12 over all file hashes, faq_hash, dateien: {pfad: {bytes, sha256}}}`.
- The link of a technical target is
  `https://docs.hivora.eu/de/latest/search.html?q=<urlencoded titel>`. Check the form
  once against the live page and note it in the README.
- `website_auswerten` returns
  `{faq_direkt_richtig, faq_geholfen, technisch_doku, technisch_falsche_faq, unbekannt_kontakt, falsche_direkt}`.
  The routes are:
  - top id `faq-web/*` at score ≥ hoch → FAQ direct;
  - vault id at score ≥ tief → documentation;
  - between tief and hoch → suggestions;
  - otherwise → contact.

  A row is helped if the expected id is direct or among the suggestions.

- [ ] **Step 1: Failing tests:**
  - `test_website_auswerten_routes`, with hand-made rows for each route and each metric;
  - `test_manifest_version_changes_with_files`;
  - `test_ziele_have_no_answer_text`: no `antwort`/`text` field, and every
    `schluessel` exists in `de.json`;
  - `test_shipped_website_is_public`: the forbidden-strings check over the whole folder.
- [ ] **Step 2:** FAIL. **Step 3:** Implement.
- [ ] **Step 4:** Train on R.A.L.F. or locally with the CPU, export, and fix the
  thresholds on the calibration half with the PoC rule:
  - hoch = argmax of (FAQ direct correct + unknown → contact)/2;
  - tief = the smallest value with unknown → contact ≥ 0.80.

  Then measure **once** in the browser on the measurement half (Chromium, Firefox,
  WebKit) and compute the metrics in Python.
- [ ] **Step 5:** Write the results report in the style of the PoC report:
  - every number from a file;
  - the gate against the quality target;
  - the beta rule applied;
  - the confusions;
  - the contact cases worth suggesting as new FAQ for Mario.

  Commit: `feat(chatbot): website assistant artifacts and measurement`.
- [ ] **Step 6: STOPP. Present the report to Mario.** Task 6 starts only after his
  decision (live / beta / improvement round).

### Task 6: hivora-cloud – WP, Übernahme-Skript, nginx, FAQ-Hash-Test

**Files (hivora-cloud, worktree `../hivora-cloud-assistent`, branch `feat/website-assistent`):**
- Create:
  - `dev_context/working_packages/WP-127-website-assistent.md`. Check the number
    against the list; it holds scope, acceptance criteria from Global Constraints
    and the Docker test commands.
  - `docker/hivora-frontend/scripts/import-assistent.mjs`
  - `docker/hivora-frontend/src/features/assistent/version.json`
  - `docker/hivora-frontend/src/features/assistent/faqHash.ts`
  - `docker/hivora-frontend/src/features/assistent/__tests__/faqHash.test.ts`
  - `docker/hivora-frontend/src/features/assistent/__tests__/fixtures/faq-hash.json`,
    a copy of the fixture from Task 2.
- Modify: `docker/hivora-frontend/nginx.conf`, adding
  `location /assistent/ { add_header Cache-Control "public, max-age=31536000, immutable"; … }`
  and keeping the existing security headers; also `docker/hivora-frontend/package.json`
  (script `import-assistent`).

**Interfaces:**
- `node scripts/import-assistent.mjs <artefakte-dir>`:
  - copies to `public/assistent/<version>/` and deletes other versions;
  - writes `version.json` = `{version, faqHash}`;
  - fails if `manifest.faq_hash` ≠ `faqHash(de.json)`.
- `faqHash(de: object): Promise<string>`, using the same algorithm as `faq_hash`
  in Task 2 (WebCrypto/Node crypto).

- [ ] **Step 1: Failing tests:**
  - `faqHash.test.ts › matches shared fixture`;
  - `faqHash.test.ts › model matches current de.json`, which compares `version.json`
    with `de.json` and fails with the message „Website-Assistent neu trainieren
    (Claude auf Zuruf)“.
- [ ] **Step 2:** In the container:
  `docker compose exec frontend sh -lc 'cd /app && npm test -- --run src/features/assistent'` → FAIL.
- [ ] **Step 3:** Implement. Import the artifacts from Task 5 with the script.
- [ ] **Step 4:** Run the same command → PASS.
- [ ] **Step 5:** Commit: `feat(frontend): import pipeline and FAQ guard for the website assistant (WP-127)`.

### Task 7: hivora-cloud – Knopf und Chatfenster

**Files:**
- Create: `docker/hivora-frontend/src/features/assistent/{AssistentKnopf.tsx,AssistentFenster.tsx,useAssistent.ts,texte.ts,kern.d.ts}`,
  `__tests__/AssistentKnopf.test.tsx`, `__tests__/useAssistent.test.ts`,
  `docker/hivora-frontend/e2e/assistent.spec.ts`
- Modify: `docker/hivora-frontend/src/components/LocalePublicRoute.tsx`, which renders
  `<AssistentKnopf />` (lazy), and `docker/hivora-frontend/src/lib/matomo.ts`
  (`trackAssistentGeoeffnet()`, which respects consent).

**Interfaces:**
- `useAssistent(basis = "/assistent/" + version.version)`. It returns
  `{status: "aus"|"laedt"|"bereit"|"fehler", frage(text): Promise<Antwort>, oeffnen(), schliessen()}`.
  It loads `kern.js` via `import(/* @vite-ignore */ url)` only on the first `oeffnen()`
  and calls `starteKern(basis, {laden: 15_000, erkennen: 10_000})`. That is the
  15 s timeout from Design §5.12.
- `type Antwort = {art: "faq", schluessel, titel} | {art: "technisch", titel, link} | {art: "vorschlag", ziele: Ziel[]} | {art: "kontakt"}`.
  `faq` resolves its text with `t(schluessel)`. If `i18n.exists(schluessel)` is
  false, it becomes `kontakt`.
- Visibility: `useAuthStore` reports bootstrap done, no session, `i18n.language === "de"`,
  and the route has no language prefix. During prerendering nothing renders. Use the
  signal `scripts/prerender.mjs` already provides; read the script first. If it
  provides none, add a global flag that only the prerender run sets.
- Look: shadcn/Tailwind tokens, Amber, dark mode via `theme-provider`; on a phone a
  full-width sheet; Esc closes; focus goes into the window. Thinking delay with
  dots via `denkzeit` from the core. The „Beta“ label is controlled by `texte.ts` →
  `BETA = true`.

- [ ] **Step 1: Failing tests (Vitest + Testing Library):**
  - `does not render before auth bootstrap settles`;
  - `renders for anonymous de visitor on /`;
  - `hidden for logged-in user`;
  - `hidden on /en`;
  - `closes on language switch`;
  - `missing i18n key falls back to contact`;
  - `shows error sentence on worker failure`;
  - `retries on reopen`;
  - `tracks open once with consent, never without`;
  - `no kontakt button on /kontakt`.
- [ ] **Step 2:** In the container → FAIL.
- [ ] **Step 3:** Implement.
- [ ] **Step 4:** Vitest in the container → PASS. Run the Playwright e2e in the container
  (`--config=playwright.docker.config.ts --project=chromium`, plus firefox/webkit if
  the image has them; otherwise note it in the WP):
  - the button appears anonymously on `/`, and the first paint carries no `kern.js` request;
  - an FAQ question gets the FAQ text;
  - „Wie flashe ich die Firmware?“ gets a documentation link;
  - „Macht ihr auch Angebote für Vereine in der Schweiz?“ gets the contact button;
  - no request goes to a foreign origin;
  - the button is absent after login;
  - the prerendered HTML of `/` contains no assistant markup.
- [ ] **Step 5:** `npm run lint` and `npm run build` in the container → green. Record
  the commands in the WP and in `PROGRESS.md` if the repo has one.
  Commit: `feat(frontend): website assistant for anonymous visitors (WP-127)`.
- [ ] **Step 6: STOPP. Ask Mario** whether the branch may be pushed and deployed.
  He opens a PR per repo convention and leaves out „Beta“ if he decides so.

### Task 8: Doku nachziehen

**Files:** Modify `chatbot/README.md` (website profile, retraining on request: the
commands `website-dataset`, `website-train`, `website-export` and the import into
hivora-cloud) and `chatbot/core/README.md` (consumers: docs widget, website assistant).

- [ ] **Step 1:** Write the sections. A fresh clone can follow the commands; run
  `make -C chatbot check` once as proof.
- [ ] **Step 2:** Commit: `docs(chatbot): website profile and retraining on request`.
