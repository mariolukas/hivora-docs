# Hivora-Assistent – Plan 1: Proof of Concept (Phase 0) und du-Form (Phase 0b)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Nachweisen, dass ein auf R.A.L.F. trainiertes Erkennungsmodell exportiert und in
einem normalen Browser ohne Backend läuft, drei Erkennungsvarianten messen und die Wahl für
die eigentliche Entwicklung treffen; dazu die öffentlichen Vault-Seiten auf du-Form bringen.

**Architecture:** Eine Python-Pipeline unter `hivora-docs/chatbot/pipeline/` macht aus dem
öffentlichen Vault-Auszug und `chunks.jsonl` Einträge, Trainings- und Testdaten und
exportiert drei Varianten (MiniSearch, NLP.js Neo, statische Embeddings). Eine statische
Testseite lädt sie in einem Web Worker hinter einer gemeinsamen Schnittstelle, spielt den
Testsatz durch und misst. Playwright fährt die Seite in drei Browsern, lokal und von Read
the Docs.

**Tech Stack:** Python 3.13 (pytest, PyYAML, numpy, model2vec), `tools/llm.py` gegen
llama.cpp auf R.A.L.F.; Node 22 mit TypeScript, esbuild, Vitest, Playwright, MiniSearch
7.2.0, `@nlpjs-neo/*` 5.1.2, `@huggingface/tokenizers` 0.2.0.

**Spec:** `planung/2026-12-15-chatbot-design.md` (freigegeben 15.12.2026). Die Phasen 1–5
bekommen einen eigenen Plan, wenn das Ergebnis dieses Plans (Task 10) vorliegt, weil Format
und Technik der Erkennung erst dann feststehen.

## Global Constraints

- Laufzeit nur im Browser; keine Anfragen außer an dieselbe Herkunft; kein CDN.
- Read-the-Docs-Build bleibt reines Python (`fail_on_warning: true`); alles Gebaute wird
  committet.
- Eingang ist ausschließlich der öffentliche Auszug von `hivora-excerpt`; Ausgelieferte
  Dateien dürfen `sources:`, `[^`, `mailbox:`, `repo:`, `freigabe: intern` nicht enthalten.
- Antworttexte nur wörtlich aus dem Vault; keine generierten Antworten.
- Repo-Dateien (Code, Kommentare, Commits, README) Englisch; Nutzertexte Deutsch, du-Form;
  „Dokumentation“, nie „Handbuch“.
- `@nlpjs-neo/*` exakt `5.1.2` pinnen (kein `^`).
- PoC-Schwellen (Design §11): Top-1 ≥ 85 % auf bekannten Testfragen, „unbekannt“ ≥ 80 %
  richtig, ≥ 10 Prozentpunkte Top-1 über MiniSearch, Erkennung Median < 50 ms bei
  4× CPU-Drosselung, Downloadgröße beim Öffnen: Neo < 500 KB, Embeddings < 15 MB
  (komprimiert), lauffähig in Chromium, Firefox, WebKit.
- Commits nur lokal; Pushen (GitHub, git.lukasnet.org) erst nach Rückfrage bei Mario.
- **Datensatz, Training und Export laufen auf R.A.L.F.** (`ssh ralf`, per SSH erreichbar).
  Stand 15.12.2026 dort: Node 12, Python 3.10 → Node 22 und Python 3.13 werden im
  Benutzerverzeichnis installiert (fnm bzw. `uv python install 3.13`, kein sudo). Der
  Arbeitsstand kommt per `rsync` nach `~/hivora-docs-chatbot/` (kein Push nötig), Ergebnisse
  per `rsync` zurück und werden auf dem Mac committet. Der öffentliche Auszug liegt dort
  unter `/srv/hivora/public-excerpt`. Die GPUs braucht nur llama.cpp; Neo-Training und
  Model2Vec-Destillation laufen auf der CPU (12 Kerne, 46 GB RAM).

## Review Focus

- **Testfrage, die fast wörtlich einer Trainingsformulierung entspricht** → muss vor dem
  Training aussortiert werden, sonst sind die Messwerte geschönt (Task 5, Leak-Test).
- **Eingabe aus Emoji, nur Satzzeichen, leer oder 2.000 Zeichen** → Worker antwortet mit
  leerer Liste statt Fehler oder Hänger (Task 7, `erkenne`-Test).
- **Umlaute vs. Umschreibung und Großschreibung** („Lockstoff“, „lockstoff“,
  „Lockstoff ueberpruefen“) → gleiche Normalform in Python und TypeScript (Task 3 und 7,
  gemeinsame Fixture).
- **Überschrift im Vault umbenannt** → alte ID verschwindet, Trainings- und Testdaten mit
  dieser ID lassen `validate` scheitern statt still zu verfallen (Task 3 und 5).
- **Erste Nutzung auf langsamem Netz** → Testseite misst Ladezeit getrennt von
  Erkennungszeit, damit 15 MB nicht als „schnelle Erkennung“ durchgehen (Task 7).

---

## Phase 0b – du-Form

### Task 1: Öffentliche Vault-Seiten auf du-Form

**Files (Repo `hivora-obsidian`):**
- Modify: alle Seiten unter `Hivora/01-…` bis `Hivora/09-…` mit `freigabe: öffentlich`, die
  Sie-Anrede enthalten (Stand 15.12.2026: 20 Seiten, u. a. `04-Anleitungen/support-faq.md`
  31 Stellen, `aufbau-ersteinrichtung.md` 11, `cloud-konto-registrieren-und-anmelden.md` 10,
  `bekannte-probleme-und-loesungen.md` 9)
- Create: `hivora-docs/chatbot/tools/sie_check.py`, Test `hivora-docs/chatbot/tests/test_sie_check.py`

**Interfaces:**
- Produces: `sie_formen(text: str) -> list[str]` – Anrede-Treffer (Sie/Ihr/Ihre/Ihnen/…
  nicht am Satzanfang, plus Satzanfang-„Sie“ direkt vor einem von: können, müssen,
  sollten, brauchen, finden, sehen, bekommen, erreichen; „Sie sind/haben“ am Satzanfang
  zählt nicht, weil meist Pronomen); Code-Blöcke und Zitate
  (`>`) ignoriert. CLI: `python chatbot/tools/sie_check.py <vault-bundle-root>` listet
  `pfad:zeile: treffer`, Exit 1 bei Treffern in öffentlichen Seiten.

- [ ] **Step 1: Failing tests** in `test_sie_check.py`:
  `sie_formen("Bitte melden Sie sich.") == ["Sie"]`;
  `sie_formen("Ihre Daten bleiben.") == ["Ihre"]`;
  `sie_formen("Sie sind tagaktiv.") == []` (Hornissen, Pronomen);
  `sie_formen("```\nSie\n```") == []`;
  `sie_formen("Melde dich beim Team.") == []`.
- [ ] **Step 2:** `pytest chatbot/tests/test_sie_check.py -v` → FAIL (Modul fehlt).
- [ ] **Step 3:** `sie_formen` und CLI implementieren (nur Seiten mit
  `freigabe: öffentlich`, Bereiche wie in `hivora-agentur/src/agentur/excerpt.py`
  `in_public_area`).
- [ ] **Step 4:** Tests PASS. Commit in hivora-docs: `feat(chatbot): check public vault pages for formal address`.
- [ ] **Step 5:** Seiten umschreiben: Anrede auf du/dein (klein), Verben anpassen, Sinn und
  jede Zahl unverändert; „man“-Sätze bleiben. Pronomen „sie“ (3. Person) nicht anfassen.
  Fußnoten und Frontmatter nicht ändern.
- [ ] **Step 6:** `python chatbot/tools/sie_check.py ../hivora-obsidian/Hivora` → Exit 0.
  `git -C ../hivora-obsidian diff --stat` zeigt nur Textzeilen; Stichprobe von 3 Seiten im
  Diff lesen: keine Zahl, kein Link, keine Fußnote verändert.
- [ ] **Step 7:** Commit in hivora-obsidian: `Anleitungen: öffentliche Seiten duzen (Chatbot, Design 2026-12-15)`.

### Task 2: Hinweis in Roys Persona

**Files (Repo `hivora-agentur`):**
- Modify: `staff/support/persona.md` (Absatz „Entwürfe schreibst du in der Sprache …“)

- [ ] **Step 1:** Nach der Liste der Anreden einfügen (wörtlich):
  „Die Seiten unter `/work/wissen` duzen. Übernimmst du Formulierungen in eine Antwort mit
  Sie, überträgst du sie in die Sie-Form, ohne Inhalt, Zahlen oder Bezeichnungen zu ändern.“
- [ ] **Step 2:** `uv run pytest` in hivora-agentur → PASS (Persona-Tests, falls vorhanden,
  bleiben grün).
- [ ] **Step 3:** Commit: `support: vault pages use du, convert when replying formally`.

---

## Phase 0 – Proof of Concept

Alle weiteren Pfade relativ zu `hivora-docs/`.

### Task 3: Gerüst, Normalisierung und Einträge aus dem Auszug

**Files:**
- Create: `chatbot/README.md`, `chatbot/Makefile`, `chatbot/requirements.txt`
  (`pyyaml`, `numpy`, `model2vec`), `chatbot/pipeline/__init__.py`,
  `chatbot/pipeline/normalize.py`, `chatbot/pipeline/knowledge.py`,
  `chatbot/tests/conftest.py` (fügt `chatbot/` und `tools/` zu `sys.path`),
  `chatbot/tests/fixtures/excerpt/04-Anleitungen/{support-faq,bekannte-probleme-und-loesungen}.md`
  (gekürzte echte Auszugsseiten), `chatbot/tests/fixtures/normalize.json`
- Test: `chatbot/tests/test_normalize.py`, `chatbot/tests/test_knowledge.py`
- Modify: `.gitignore` (`chatbot/.cache/`, `chatbot/node_modules/`)

**Interfaces:**
- Produces:
  - `normalize(text: str) -> str` – NFC, Kleinschreibung, `ä→ae ö→oe ü→ue ß→ss`,
    Satzzeichen → Leerzeichen, Mehrfach-Leerzeichen zusammenfassen. Fixture
    `normalize.json` = Liste `{"in": str, "out": str}`, die Task 7 in TypeScript
    wiederverwendet.
  - `slug(text: str) -> str` – `normalize`, dann Leerzeichen → `-`, nur `[a-z0-9-]`.
  - `@dataclass Entry(id: str, art: Literal["faq","problem"], produkt: str, titel: str, text: str, quelle: str, geloest: bool | None)`
  - `extract_entries(excerpt: Path) -> list[Entry]`
  - `assert_public(text: str) -> None` – `ValueError` bei `sources:`, `[^`, `mailbox:`,
    `repo:`, `freigabe: intern`.
  - `write_knowledge(entries: list[Entry], out: Path) -> None` → JSON-Liste der Felder.
  - Makefile-Ziele: `excerpt` (ruft `uv run --project ../../hivora-agentur hivora-excerpt --vault $(VAULT) --out .cache/excerpt`, `VAULT ?= ../../hivora-obsidian/Hivora`; auf R.A.L.F. `EXCERPT=/srv/hivora/public-excerpt`), `knowledge` → `.cache/knowledge.de.json`.

Regeln, die die Tests festnageln:
- `faq`: je `###` in `support-faq.md`; `produkt` aus dem `##` darüber
  (`HornetLog (App)`→`app`, `Hivora Sense …`→`sense`, `Konto auf hivora.eu`→`cloud`,
  sonst `allgemein`); `id = "faq/" + slug(titel)`; `text` = Absätze bis zur nächsten
  Überschrift.
- `problem`: je `###` in `bekannte-probleme-und-loesungen.md` mit Tabelle; `text` = Zeilen
  Symptom, Ursache, Hinweis, Prüfen, Lösung/Workaround (Hivora-Team), Stand als
  `**Feld:** Wert`-Absätze; `geloest = True`, wenn Stand (ohne `**`) mit „gelöst“,
  „behoben“ oder „Lösung vorhanden“ beginnt (Groß/klein egal), sonst `False`;
  `id = "problem/" + slug(titel)`.
- Doppelte IDs → `ValueError` mit beiden Titeln.

- [ ] **Step 1: Failing tests:**
  `test_normalize_fixture` (jede Zeile aus `normalize.json`, darunter
  `"Lockstoff ÜBERPRÜFEN!" → "lockstoff ueberpruefen"`, `"  Was   kostet’s? " → "was kostet s"`);
  `test_faq_entry_fields` (Fixture-FAQ „Warum ist der Locktopf nachts nicht erreichbar …“ →
  `id == "faq/warum-ist-der-locktopf-nachts-nicht-erreichbar-oder-offline"`,
  `produkt == "sense"`, Text beginnt mit „Das ist der Nachtmodus“);
  `test_problem_open` (Fixture „Synchronisation und Live-Bild … obwohl der Locktopf im WLAN
  ist“ → `geloest is False`); `test_problem_solved` („Nur ein Bild wird synchronisiert“ →
  `True`); `test_problem_unconfirmed_is_open` („Nach einigen Minuten an der Powerbank …“,
  Stand „nicht bestätigt …“ → `False`);
  `test_duplicate_ids_fail`; `test_assert_public_rejects_footnote` (`"x[^a]"` → ValueError);
  `test_real_excerpt_is_public` (überspringt, wenn `.cache/excerpt` fehlt; sonst
  `assert_public` auf jedem Eintrag).
- [ ] **Step 2:** `pytest chatbot/tests -v` → FAIL.
- [ ] **Step 3:** `normalize.py` und `knowledge.py` implementieren, Makefile-Ziele anlegen.
- [ ] **Step 4:** Tests PASS; `make -C chatbot excerpt knowledge` erzeugt
  `.cache/knowledge.de.json` mit ≥ 60 `faq` und ≥ 10 `problem`.
- [ ] **Step 5:** Commit: `feat(chatbot): extract knowledge entries from the public excerpt`.

### Task 4: Unabhängiger Testsatz

**Files:**
- Create: `chatbot/data/test/fragen.de.jsonl`, `chatbot/pipeline/testset.py`
- Test: `chatbot/tests/test_testset.py`

**Interfaces:**
- Consumes: `extract_entries`, `normalize` (Task 3)
- Produces: Zeilenformat `{"frage": str, "erwartet": str, "typ": "direkt"|"umgangssprache"|"tippfehler"|"folgefrage"|"fachfremd"}`; `erwartet` ist eine Eintrags-ID oder `"unbekannt"`.
  `load_testset(path: Path) -> list[dict]`, `split(rows, seed="poc") -> tuple[list, list]`
  (Kalibrier-/Messhälfte, stabil per Hash von `frage`).

Inhalt (schreibt Claude Code, nicht das lokale Modell): ≥ 120 Fragen; ≥ 25 `fachfremd`
(Wetter, Wespen allgemein, Imkerei ohne Hivora-Bezug, andere Produkte, Preise, die nicht im
Vault stehen); jede Frage so formuliert, wie ein Imker sie tippen würde, aus Vault,
Dokumentation und den Forum-Themen in den Vault-Quellen abgeleitet, nie die Überschrift
umgestellt.

- [ ] **Step 1: Failing tests:** `test_expected_ids_exist` (jede `erwartet` ≠ `unbekannt`
  ist ID in `.cache/knowledge.de.json`); `test_size` (≥ 120, ≥ 25 `unbekannt`);
  `test_not_a_copy` (für jede Frage: Token-Jaccard von `normalize(frage)` zu
  `normalize(titel)` des erwarteten Eintrags < 0.6); `test_split_stable` (zweimal `split`
  → gleiche Hälften, beide ≥ 50 Fragen).
- [ ] **Step 2:** FAIL.
- [ ] **Step 3:** `testset.py` implementieren, Fragen schreiben.
- [ ] **Step 4:** PASS. 20 zufällige Fragen in `chatbot/data/test/STICHPROBE.md` für Marios
  Durchsicht auflisten.
- [ ] **Step 5:** Commit: `test(chatbot): independent German test questions`.

### Task 5: Trainingsdaten auf R.A.L.F.

**Files:**
- Create: `chatbot/pipeline/dataset.py`, `chatbot/data/train/train.de.jsonl` (Ergebnis,
  committet)
- Test: `chatbot/tests/test_dataset.py`

**Interfaces:**
- Consumes: `Entry`, `normalize`, `load_testset`; `tools/llm.py`:
  `complete(system: str, user: str, config: LLMConfig | None = None) -> str`
- Produces:
  - `paraphrasen(entry: Entry, n: int, complete=llm.complete) -> list[str]` – fordert eine
    JSON-Liste an; nimmt die erste parsebare Liste in der Antwort; verwirft Duplikate (nach
    `normalize`) und Einträge > 200 Zeichen.
  - `tippfehler(text: str, rng: random.Random) -> str` – genau eine Störung aus:
    Buchstabe vertauscht, Buchstabe fehlt, Umlaut umschrieben, alles klein, Leerzeichen
    fehlt.
  - `fachfremd(n: int, complete=llm.complete) -> list[str]`
  - `build_dataset(entries, testset, n_para=30, n_typo=5, n_neg=150, seed=15) -> list[dict]`
    mit Zeilen `{"text": str, "id": str}` (`id = "unbekannt"` für Negativbeispiele).
  - Leak-Schutz: Zeilen mit Token-Jaccard ≥ 0.8 zu irgendeiner Testfrage werden verworfen.
  - Makefile-Ziel `dataset` (lädt `.llm.env` aus der Repo-Wurzel wie `docs/Makefile`,
    schreibt nach `chatbot/data/train/`).

- [ ] **Step 0: R.A.L.F. vorbereiten:** Node 22 per fnm und Python 3.13 per uv im
  Benutzerverzeichnis; `make -C chatbot ralf-sync` (Makefile-Ziel: `rsync -a --delete`
  ohne `node_modules/`, `.venv/` und ohne `.cache/` außer `.cache/excerpt/` nach
  `ralf:~/hivora-docs-chatbot/`; so nutzt R.A.L.F. den auf dem Mac gebauten Auszug mit der
  du-Form aus Task 1, auch solange der Vault nicht gepusht ist);
  dort venv mit `chatbot/requirements.txt` und `npm ci`. Prüfen:
  `ssh ralf 'cd ~/hivora-docs-chatbot && node --version && .venv/bin/python --version'`
  → `v22.x`, `3.13.x`; `curl -s $HIVORA_LLM_BASE_URL/models` auf R.A.L.F. listet das Modell.
- [ ] **Step 1: Failing tests** mit falschem `complete` (gibt festen Text zurück):
  `test_paraphrasen_parses_list_in_prose` (Antwort `"Hier:\n[\"a\", \"b\"]"` → `["a","b"]`);
  `test_paraphrasen_dedup`; `test_tippfehler_deterministic` (gleicher Seed → gleiches
  Ergebnis, Ergebnis ≠ Eingabe); `test_leak_guard` (Testfrage „wie lange hält die
  powerbank“ und Paraphrase „Wie lange hält die Powerbank?“ → Paraphrase fehlt im Ergebnis);
  `test_unknown_label` (Negativbeispiele tragen `"unbekannt"`).
- [ ] **Step 2:** FAIL.
- [ ] **Step 3:** Implementieren. Prompt (Deutsch, System): Imker ohne Technikwissen,
  du-Form und Sie-Form gemischt, kurze und lange Fragen, Umgangssprache, keine Fakten
  hinzufügen, nur die JSON-Liste.
- [ ] **Step 4:** PASS. Auf R.A.L.F. `make -C chatbot dataset` mit dem dort laufenden
  Gemma- oder Qwen-Modell; Ergebnis hat ≥ 25 Zeilen je Eintrag. Modell und Laufzeit in
  `chatbot/data/train/README.md` notieren.
- [ ] **Step 5:** Commit: `feat(chatbot): generate training data on ralf`.

### Task 6: Drei Varianten trainieren und exportieren

**Files:**
- Create: `chatbot/package.json` (Node-Abhängigkeiten aus Tech Stack, exakt gepinnt),
  `chatbot/trainer-neo/train.mjs`, `chatbot/pipeline/embed.py`, `chatbot/pipeline/export.py`
- Test: `chatbot/tests/test_artifact_export.py`, `chatbot/trainer-neo/train.test.mjs`
- Output: `chatbot/poc/public/artefakte/` (committet): `knowledge.de.json`,
  `train.de.json`, `model.neo.de.json`, `emb/tokenizer.json`, `emb/vocab-emb.i8.bin`,
  `emb/scale.json`, `emb/train-vecs.i8.bin`, `emb/train-ids.json`, `manifest.json`

**Interfaces:**
- Consumes: `train.de.jsonl`, `knowledge.de.json`
- Produces:
  - `train.mjs`: liest `train.de.jsonl`, trainiert mit `@nlpjs-neo/nlp` +
    `@nlpjs-neo/lang-de` (Sprache `de`, `addDocument(text, id)`, `train()`), schreibt das
    exportierte Modell nach `model.neo.de.json`. Die exakten API-Namen vorher in der README
    von `@nlpjs-neo/nlp@5.1.2` prüfen und in `chatbot/README.md` festhalten.
  - `embed.py`: `distill(base: str, dims: int = 256) -> StaticModel` mit `model2vec`;
    Basismodell mit Tokenizer-Vokabular ≤ 64 k (Vorschlag:
    `deutsche-telekom/gbert-large-paraphrase-cosine`, sonst ein anderes deutsches
    Sentence-Transformer-Modell mit WordPiece); `quantize(m: np.ndarray) -> tuple[np.ndarray, float]`
    (int8, symmetrisch, ein Skalierungsfaktor je Matrix); Trainingssätze vorab einbetten
    (Mittelwert der Token-Vektoren, L2-normiert) → `train-vecs.i8.bin` + `train-ids.json`.
  - `export.py`: `export(out: Path)` schreibt alle Artefakte und `manifest.json`
    `{"erzeugt": iso, "eintraege": int, "trainzeilen": int, "groessen": {datei: bytes}, "vault_commit": str, "docs_commit": str}`; ruft `assert_public` auf jeder Textdatei.
  - Makefile-Ziele `train`, `export`.

- [ ] **Step 1: Failing tests:** `test_quantize_roundtrip` (Kosinus zwischen Original und
  dequantisiertem Vektor ≥ 0.99 für 100 Zufallsvektoren); `test_export_manifest_sizes`
  (jede Datei im Manifest existiert, Größe stimmt); `test_export_public` (eingeschleuste
  Fußnote in einem Eintrag → `ValueError`); `train.test.mjs`: Mini-Datensatz mit zwei IDs
  trainieren, exportieren, neu laden, `process("de", "powerbank geht aus")` liefert die
  passende ID als Top-Treffer (`node --test`).
- [ ] **Step 2:** FAIL.
- [ ] **Step 3:** Implementieren; `npm ci` in `chatbot/`.
- [ ] **Step 4:** PASS; auf R.A.L.F. `make -C chatbot train export` (Auszug aus `.cache/excerpt/`),
  Artefakte per `make -C chatbot ralf-fetch` zurückholen; Manifest zeigt
  `model.neo.de.json` < 500 KB und Summe `emb/*` gzip-komprimiert < 15 MB (sonst
  Basismodell mit kleinerem Vokabular oder `dims=128` und Größen in `chatbot/README.md`
  festhalten).
- [ ] **Step 5:** Commit: `feat(chatbot): train and export Neo, embedding and baseline artifacts`.

### Task 7: Testseite mit Worker und Messung

**Files:**
- Create: `chatbot/poc/src/erkenner.ts` (Schnittstelle), `chatbot/poc/src/normalize.ts`,
  `chatbot/poc/src/minisearch.ts`, `chatbot/poc/src/neo.ts`,
  `chatbot/poc/src/embedding.ts`, `chatbot/poc/src/worker.ts`, `chatbot/poc/src/main.ts`,
  `chatbot/poc/src/auswertung.ts`, `chatbot/poc/public/index.html`, `chatbot/poc/build.mjs`
  (esbuild → `chatbot/poc/public/*.js`)
- Test: `chatbot/poc/test/normalize.test.ts`, `chatbot/poc/test/auswertung.test.ts`,
  `chatbot/poc/test/erkenner.test.ts`, `chatbot/poc/e2e/poc.spec.ts`

**Interfaces:**
- Consumes: Artefakte aus Task 6, `normalize.json` (Task 3), `fragen.de.jsonl` (Task 4,
  als `public/artefakte/test.de.json` kopiert)
- Produces:
  - `interface Erkenner { name: "minisearch" | "neo" | "embedding"; laden(basis: string): Promise<void>; erkenne(text: string): Promise<{ id: string; score: number }[]> }`
    – Top 5, absteigend, `score` in [0, 1]; leere/nichtssagende Eingabe → `[]`; Eingabe
    auf 500 Zeichen gekürzt.
  - MiniSearch: Index über `titel` + `text` der Einträge (kein Training), Score = Treffer-
    Score / bester Score.
  - Embedding: Query mit `@huggingface/tokenizers` tokenisieren, Mittelwert der
    dequantisierten Token-Vektoren, Kosinus gegen `train-vecs`; Score je ID = Maximum.
  - `auswerten(ergebnisse: {erwartet: string; treffer: {id:string;score:number}[]}[], schwelle: number) -> {top1: number; top3: number; unbekanntRichtig: number}`
    – „unbekannt“ gilt als erkannt, wenn bester Score < `schwelle` oder Top-ID `unbekannt`.
  - `kalibriere(kalibrierHaelfte) -> number` – Schwelle mit maximalem
    `(top1 + unbekanntRichtig) / 2`, Raster 0.00–1.00 in 0.01.
  - Seite: Knopf „Test starten“; misst je Variante Ladezeit (ms, Bytes übertragen) getrennt
    von Erkennungszeit (Median, p95 je Frage); zeigt Tabelle und setzt
    `window.__pocErgebnis` = `{browser, varianten: {[name]: {ladezeitMs, bytes, medianMs, p95Ms, top1, top3, unbekanntRichtig, schwelle, speicherMB?}}}`
    (`speicherMB` nur, wo `performance.measureUserAgentSpecificMemory` verfügbar).

- [ ] **Step 1: Failing tests (Vitest):** `normalize.test.ts` liest `normalize.json` und
  prüft jede Zeile (gleiche Normalform wie Python); `auswertung.test.ts`: drei bekannte
  Ergebnisse mit festen Scores → `top1 == 2/3`, Schwelle 0.5 → `unbekanntRichtig` wie
  erwartet; `kalibriere` wählt bei getrennten Score-Verteilungen eine Schwelle dazwischen;
  `erkenner.test.ts` (MiniSearch mit Mini-Wissen): `erkenne("")` → `[]`,
  `erkenne("🐝🐝")` → `[]`, 2.000-Zeichen-Eingabe → Ergebnis in < 200 ms.
- [ ] **Step 2:** `npx vitest run` → FAIL.
- [ ] **Step 3:** Implementieren; Erkennung ausschließlich im Worker.
- [ ] **Step 4:** PASS. `node chatbot/poc/build.mjs`.
- [ ] **Step 5: Failing E2E** `poc.spec.ts`: startet `python -m http.server` auf
  `chatbot/poc/public`, öffnet die Seite, klickt „Test starten“, wartet auf
  `window.__pocErgebnis`, prüft: alle drei Varianten vorhanden, `top1` zwischen 0 und 1,
  keine Netzwerkanfrage an eine fremde Herkunft (`page.on("request")`). In Chromium
  zusätzlich per CDP `Emulation.setCPUThrottlingRate({rate: 4})`. Schreibt das Ergebnis
  nach `chatbot/poc/ergebnisse/<browser>.json`.
- [ ] **Step 6:** `npx playwright test --project=chromium --project=firefox --project=webkit`
  → PASS in allen drei.
- [ ] **Step 7:** Commit: `feat(chatbot): static PoC page measures the three recognizers`.

### Task 8: Ein Dialog und sein Interpreter

**Files:**
- Create (Vault, Repo `hivora-obsidian`): `Hivora/04-Anleitungen/dialog-locktopf-offline.md`
  nach Design §7.3, Grundlage `firmware-locktopf-offline-angezeigt.md`,
  `freigabe: intern` bis Mario freigibt
- Create: `chatbot/pipeline/dialogs.py`, `chatbot/poc/src/dialog.ts`
- Test: `chatbot/tests/test_dialogs.py`, `chatbot/poc/test/dialog.test.ts`

**Interfaces:**
- Consumes: `Entry`-IDs (Task 3), `normalize`
- Produces:
  - `extract_dialogs(excerpt: Path) -> list[dict]` – Seiten mit `type: Dialog`, erster
    `yaml`-Codeblock; Ergebnis `{"id": "dialog/" + slug(titel ohne "Dialog: "), "start": str, "schritte": {...}}`.
  - `validate_dialog(d: dict, ids: set[str]) -> list[str]` – Fehler: `start` fehlt,
    `weiter` zeigt auf unbekannten Schritt, `eintrag` ist keine ID, Schritt ohne `frage`,
    `eintrag` oder `ende`, unerreichbarer Schritt.
  - TS: `type Zustand = { dialog: string; schritt: string; angaben: Record<string,string> }`;
    `starte(d: Dialog, angaben: Record<string,string>): { zustand: Zustand; ausgabe: Ausgabe }`;
    `antworte(d: Dialog, z: Zustand, eingabe: string): { zustand: Zustand | null; ausgabe: Ausgabe } | null`
    – `null`, wenn die Eingabe zu keiner Option passt (Vergleich über `normalize`, auch
    Synonyme „jo/jep/klar“→Ja, „nö/nee“→Nein, „keine ahnung/weiss nicht“→Weiß ich nicht,
    „iphone/ios“, „android/samsung“); Schritte mit `merkt:` werden übersprungen, wenn die
    Angabe schon da ist. `Ausgabe = { frage?: string; optionen?: string[]; eintrag?: string; ende?: boolean }`.

- [ ] **Step 1: Failing tests:** Python: `test_extract_dialog_from_excerpt` (Fixture-Seite
  mit YAML-Block → `start == "nacht"`); `test_validate_unknown_step`;
  `test_validate_unknown_entry`; `test_validate_unreachable`;
  `test_excerpt_keeps_yaml_block` (Fixture-Vault mit der Dialogseite als `öffentlich`
  durch `hivora-excerpt` schicken → YAML-Block byteweise gleich; überspringt, wenn
  `hivora-agentur` nicht neben `hivora-docs` liegt). TS: `antworte(..., "jo")` geht wie
  „Ja“; `antworte(..., "was kostet das")` → `null`; mit `angaben.stromversorgung =
  "powerbank"` wird Schritt `strom` übersprungen; kompletter Pfad bis `ende: true`.
- [ ] **Step 2:** FAIL.
- [ ] **Step 3:** Dialogseite schreiben (Fragen und Optionen du-Form, Antworten nur per
  `eintrag:`), `dialogs.py` und `dialog.ts` implementieren; Testseite bekommt einen
  zweiten Knopf „Dialog ausprobieren“ (Freitextfeld + Quick Replies, Freitext ohne
  Optionstreffer geht an den besten Erkenner).
- [ ] **Step 4:** PASS. Ergebnis von `test_excerpt_keeps_yaml_block` im PoC-Bericht
  vermerken; falls FAIL, die nötige Änderung an `excerpt.py` beschreiben, nicht umsetzen.
- [ ] **Step 5:** Commits: hivora-obsidian `Anleitungen: Dialog „Locktopf offline“ (Entwurf)`;
  hivora-docs `feat(chatbot): dialog extraction and interpreter`.

### Task 9: Auslieferung über Read the Docs und Messung auf dem Handy

**Files:**
- Create: `docs/_static/chatbot-poc/` (Kopie von `chatbot/poc/public/` per
  `make -C chatbot poc-static`)
- Modify: `chatbot/Makefile` (Ziel `poc-static`), `chatbot/poc/e2e/poc.spec.ts`
  (Basis-URL per `POC_URL`)

- [ ] **Step 1:** `make -C chatbot poc-static`; `make -C docs html` → baut ohne Warnung;
  `docs/_build/html/_static/chatbot-poc/index.html` existiert.
- [ ] **Step 2:** `POC_URL=http://127.0.0.1:8000/_static/chatbot-poc/ npx playwright test`
  gegen `python -m http.server -d docs/_build/html` → PASS.
- [ ] **Step 3:** Branch `chatbot-poc` committen (`chore(chatbot): ship PoC page as static file`).
  **Stopp:** Mario fragen, ob gepusht und im RTD-Dashboard der Branch-Build aktiviert
  werden darf.
- [ ] **Step 4:** Nach Freigabe: `POC_URL=https://docs.hivora.eu/de/chatbot-poc/_static/chatbot-poc/ npx playwright test`
  → PASS in allen drei Browsern; Ergebnisse nach `chatbot/poc/ergebnisse/rtd-<browser>.json`.
- [ ] **Step 5:** Mario öffnet die URL auf einem schwachen Android-Handy, tippt
  „Test starten“ und schickt einen Screenshot der Tabelle; Werte in
  `chatbot/poc/ergebnisse/handy.json` übertragen. Commit.

### Task 10: PoC-Bericht und Entscheidung

**Files:**
- Create: `planung/2026-12-XX-chatbot-poc-ergebnis.md` (Datum des Abschlusses)

- [ ] **Step 1:** Bericht schreiben: Tabelle je Variante × Browser (Top-1, Top-3,
  unbekannt, Schwelle, Ladezeit, Bytes, Median/p95, Speicher), Handy-Werte, die 10
  häufigsten Verwechslungen der besten Variante, Ergebnis des YAML-Durchlaufs, Abgleich mit
  jeder Schwelle aus den Global Constraints (bestanden/nicht), Empfehlung nach Design §5
  Punkt 6 (bei Gleichstand Neo).
- [ ] **Step 2:** Prüfen, dass jede Zahl im Bericht aus einer Datei in
  `chatbot/poc/ergebnisse/` stammt (Pfad je Tabelle angeben).
- [ ] **Step 3:** Commit: `docs(planning): chatbot PoC results`.
- [ ] **Step 4: Tor.** Bericht Mario vorlegen. Erst nach seiner Entscheidung wird Plan 2
  (Phasen 1–5) geschrieben. Hat keine Variante bestanden, wird mit ihm geklärt, ob eine
  reine Textsuche als erste Version reicht oder das Projekt pausiert.
