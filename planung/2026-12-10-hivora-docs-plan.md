# Hivora-Docs Phase 1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Neues Repo `hivora-docs` mit Endnutzer-Handbuch (Sphinx + MyST + Shibuya, DE/EN) auf Read the Docs unter `docs.hivora.eu`, darin Sense-Anleitung neu (Renderings aus FreeCAD via Blender) und Cloud-Anleitungen mit Playwright-Screenshots, plus RAG-Export für den späteren Agenten.

**Architecture:** Die Doku aus `hivora-sense/docs` wird mit Historie in ein neues Repo gezogen, nach MyST konvertiert und auf Shibuya umgestellt. Zwei lokale Sphinx-Erweiterungen (`_ext/hivora_meta.py`, `_ext/hivora_rag.py`) prüfen Frontmatter und schreiben `_rag/chunks.jsonl`. Generatoren unter `generators/` (CAD: FreeCAD → glTF → Blender; Cloud: Playwright gegen lokalen Dev-Stack mit Demo-Daten) schreiben Bilder nach `docs/_assets/<produkt>/<sprache>/`.

**Tech Stack:** Python 3.13, Sphinx ≥ 8, myst-parser, shibuya, sphinx-intl, sphinx-autobuild, pytest; git-filter-repo; FreeCAD (`/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd`); Blender (`/Applications/Blender.app/Contents/MacOS/Blender -b -P`); Node + `@playwright/test`; Read the Docs (v2-Konfiguration).

**Spec:** `/Users/mariolukas/workspace/beeguard/hivora-dokumente/06_Konzepte/Hivora-Dokumentation/2026-12-10-hivora-docs-portal-design.md` – Executors lesen Spec und Plan.

## Global Constraints

- Repo: `github.com/mariolukas/hivora-docs` (öffentlich), lokal `/Users/mariolukas/workspace/beeguard/hivora-docs`. Spec und Plan liegen im Repo unter `planung/` (nicht im Sphinx-Build).
- Domain: `docs.hivora.eu`; `html_baseurl = "https://docs.hivora.eu/de/latest/"` bzw. per RTD-Umgebung (`READTHEDOCS_CANONICAL_URL`) überschrieben.
- Quellsprache Deutsch, Übersetzung Englisch über gettext (`docs/locale/en/LC_MESSAGES/`). Keine PDF-Ausgabe.
- Keine Entwickler-/Betriebsdoku im Handbuch.
- Frontmatter-Pflichtfelder je Inhaltsseite: `produkt` (eines von `cloud|app|sense|select|allgemein`), `zusammenfassung`, `stand` (ISO-Datum). Optional: `thema`, `gilt_fuer`.
- Seiten/Abschnitte allein verständlich: keine „siehe oben“/„wie oben“-Bezüge; jedes Bild mit Alt-Text.
- Bilder: `docs/_assets/<produkt>/<sprache>/<name>.<ext>`; im Quelltext neutral referenziert, Fallback auf `de`.
- Sense-Anleitung: `hivora-sense/3D_Files/PartDesign_Neuaufbau/Variante_Rastung_liegend/Hivora_Sense_Assembly_Rast_liegend.FCStd` mit `Deckelring_Standard`. Fotos nur für die Kameramontage.
- Renderings ohne Text im Bild; das aktive Teil in Hivora-Akzentfarbe (aus `hivora-cloud-theme.css` übernehmen), übrige Teile neutral.
- Cloud-Screenshots nur gegen `http://localhost:*` mit Demo-Seed; nie gegen Produktion, keine echten Nutzerdaten.
- Keine kostenpflichtigen SaaS-Abhängigkeiten.
- `hivora-sense/docs` wird erst entfernt, nachdem `docs.hivora.eu` live ist (Task 13).
- Commits enden mit `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Review Focus

1. **EN-Bild fehlt** → Seite zeigt das DE-Bild, Build bricht nicht. (Test in Task 2)
2. **Zwei H2 mit gleichem Titel / Umlaute im Titel** → eindeutige, stabile Chunk-IDs, die mit den HTML-Ankern übereinstimmen. (Test in Task 4)
3. **Seite ohne/mit unvollständigem Frontmatter** → Warnung nennt Datei und fehlendes Feld; `index.md`/Bereichs-Startseiten zählen als Inhaltsseiten. (Test in Task 3)
4. **Cloud-Capture gegen falsche Umgebung oder leere DB** → Skript bricht vor dem ersten Screenshot mit klarer Meldung ab, statt leere/falsche Bildschirme aufzunehmen. (Test in Task 11)
5. **CAD-Neurender nach Konstruktionsänderung** → identische Dateinamen, Seiten bleiben gültig; ein in `montage.yaml` genanntes Teil, das in der Assembly fehlt, bricht den Lauf mit Teilenamen ab. (Test in Task 7 und 9)

---

## Ablauf und Parallelität

- Tasks 1–2 nacheinander (Fundament).
- Danach parallel: **Spur A** Tasks 3–6 (Erweiterungen, Übersetzung, Skill), **Spur B** Tasks 7–10 (Sense/CAD), **Spur C** Tasks 11–12 (Cloud).
- **Haltepunkt:** Task 8 endet mit Freigabe von `montage.yaml` durch Mario; Task 9 startet erst danach.
- Task 13 zuletzt; enthält Schritte, die Mario selbst macht (RTD-Dashboard, DNS).

---

### Task 1: Repo mit Historie anlegen

**Files:**
- Create: `/Users/mariolukas/workspace/beeguard/hivora-docs/` (aus Klon von `hivora-sense`)
- Create: `planung/2026-12-10-hivora-docs-portal-design.md`, `planung/2026-12-10-hivora-docs-plan.md` (Kopien)
- Create: `README.md`, `.gitignore` (`docs/_build/`, `.venv/`, `__pycache__/`, `generators/**/out/`)

**Interfaces:**
- Produces: Repo-Wurzel mit `docs/` (bisher `docs/source/*` → nach `docs/` hochgezogen), `docs/locale/`, `.readthedocs.yaml`, Git-Historie der Doku.

- [ ] **Step 1:** `git clone /Users/mariolukas/workspace/beeguard/hivora-sense /Users/mariolukas/workspace/beeguard/hivora-docs` und darin `git filter-repo --path docs --path .readthedocs.yaml --force`.
- [ ] **Step 2:** `docs/source/*` per `git mv` nach `docs/` verschieben; `docs/locale` bleibt; `README_DOCS.md` → Inhalt in `README.md` übernehmen und auf neue Pfade anpassen; `sphinx.configuration` in `.readthedocs.yaml` auf `docs/conf.py`; Makefile `SOURCEDIR = .`, `locale_dirs = ["locale/"]`.
- [ ] **Step 3:** venv, `pip install -r docs/requirements.txt`, Run: `make -C docs html-all` – Expected: Build erfolgreich, `docs/_build/html/index.html` und `docs/_build/html/en/index.html` existieren.
- [ ] **Step 4:** `git log --oneline | wc -l` ≥ 4 (Historie vorhanden). Commit „chore: Doku aus hivora-sense übernommen“.
- [ ] **Step 5:** `gh repo create mariolukas/hivora-docs --public --source . --remote origin --push` (Remote `origin` auf hivora-sense vorher entfernen).

### Task 2: Struktur, MyST, Shibuya

**Files:**
- Modify: `docs/conf.py`, `docs/requirements.txt`, `docs/Makefile`
- Delete: `docs/_templates/layout.html`, `docs/_static/js/hivora-theme.js` (falls nur für den alten Umschalter/Darkmode nötig)
- Create: `docs/_static/hivora-shibuya.css` (ersetzt `hivora-cloud-theme.css`, `pygments-dark.css`)
- Move/convert: alle `*.rst` → `*.md` in `erste-schritte/`, `sense/`, `cloud/`, `app/`, `select/`, `hilfe/`; Bilder nach `_assets/sense/<sprache>/` bzw. `_assets/allgemein/`
- Test: `tests/test_build.py`

**Interfaces:**
- Consumes: Repo aus Task 1.
- Produces: `docs/conf.py` mit `extensions = ["myst_parser", "sphinx.ext.autosectionlabel"]` (Task 3/4 hängen `"hivora_meta"`, `"hivora_rag"` an, `sys.path` enthält `docs/_ext`), `myst_enable_extensions = ["colon_fence", "deflist", "attrs_inline", "attrs_block"]`, `myst_heading_anchors = 3`, `html_theme = "shibuya"`, `figure_language_filename` für `_assets/<produkt>/{language}/`. Seitenpfade: `sense/{einfuehrung,material,3d-druck,kamera-vorbereiten,montage,software,fehlersuche}.md`, `cloud/{index,…}.md`, `app/index.md`, `select/index.md`, `hilfe/{index,glossar,faq}.md`, `erste-schritte/index.md`.

- [ ] **Step 1: Failing tests** in `tests/test_build.py`:
  - `test_html_builds_de_and_en()` – führt `sphinx-build -b html` DE und `-D language=en` aus, Returncode 0.
  - `test_en_falls_back_to_de_image(tmp_path)` – Testprojekt-Kopie mit einem Bild nur unter `_assets/sense/de/x.png`; EN-Build-HTML referenziert eine existierende Bilddatei.
  - `test_no_rst_sources_left()` – `glob("docs/**/*.rst")` außerhalb `_build` ist leer.
- [ ] **Step 2:** `pytest tests/test_build.py -v` – Expected: FAIL.
- [ ] **Step 3:** `rst2myst convert` (Paket `rst-to-myst[sphinx]`) auf alle RST; Dateien in Zielstruktur verschieben; Cloud-/App-/`configuration`-Seiten bleiben in `exclude_patterns` (Cloud wird in Task 12 freigeschaltet). Bereichs-Startseiten für `erste-schritte`, `select`, `hilfe`, `app`, `cloud` mit je 1 Absatz anlegen.
- [ ] **Step 4:** Shibuya konfigurieren: Logo `_static/hivora-logo.svg`, Inter-Fonts, Akzentfarbe aus altem CSS (`--sy-c-...`-Variablen bzw. `html_theme_options["accent_color"]`), `languages`/`base_path`/`html_context`-Umschalter entfernen. EN-Bild-Fallback: kleines `env-before-read-docs`- oder `doctree-read`-Hook im neuen `_ext/hivora_assets.py`, der bei fehlender `{language}`-Datei auf `de` zurückfällt. YouTube-Einbettung: `sphinxcontrib-youtube` in `requirements.txt` + `extensions`, Verwendung im Skill (Task 6) dokumentieren.
- [ ] **Step 5:** `pytest tests/test_build.py -v` – Expected: PASS. `make -C docs live` kurz öffnen und Optik prüfen (Screenshot via Chrome).
- [ ] **Step 6:** Commit „feat: MyST, Shibuya, neue Struktur“.

### Task 3: Frontmatter-Prüfung `hivora_meta`

**Files:**
- Create: `docs/_ext/hivora_meta.py`, `tests/test_meta.py`
- Modify: `docs/conf.py` (Extension eintragen), alle Inhaltsseiten (Frontmatter ergänzen)

**Interfaces:**
- Produces: `hivora_meta.REQUIRED = ("produkt", "zusammenfassung", "stand")`, `hivora_meta.PRODUKTE = {"cloud","app","sense","select","allgemein"}`; Funktion `check_metadata(docname: str, meta: dict) -> list[str]` (Fehlermeldungen); Sphinx-Hook `env-updated`/`doctree-read` loggt `logger.warning(f"{docname}: fehlendes Feld '{feld}'")`.

- [ ] **Step 1: Failing tests:**
  - `test_missing_field_reported()` – `check_metadata("sense/montage", {"produkt": "sense"}) == ["sense/montage: fehlendes Feld 'zusammenfassung'", "sense/montage: fehlendes Feld 'stand'"]`
  - `test_invalid_produkt()` – `produkt: "web"` → eine Meldung enthält `"ungültiges produkt 'web'"`.
  - `test_invalid_stand()` – `stand: "gestern"` → Meldung enthält `"stand"`.
  - `test_build_warns_for_page_without_frontmatter(tmp_path)` – Mini-Projekt, `sphinx-build` stderr enthält Dateiname + `fehlendes Feld`.
- [ ] **Step 2:** `pytest tests/test_meta.py -v` – Expected: FAIL.
- [ ] **Step 3:** Implementieren; Frontmatter (MyST `---`-Block) liegt in `env.metadata[docname]`.
- [ ] **Step 4:** Frontmatter in alle gebauten Seiten schreiben; `stand` für migrierte Seiten = Datum der letzten inhaltlichen Prüfung (heute nur, wenn geprüft, sonst letztes Commit-Datum).
- [ ] **Step 5:** `pytest tests/test_meta.py -v` PASS; `make -C docs html` ohne `fehlendes Feld`-Warnung. Commit.

### Task 4: RAG-Export `hivora_rag`

**Files:**
- Create: `docs/_ext/hivora_rag.py`, `tests/test_rag.py`
- Modify: `docs/conf.py`, `docs/Makefile` (Ziel `rag`), `.readthedocs.yaml`

**Interfaces:**
- Consumes: `env.metadata` (Task 3).
- Produces: Datei `<outdir>/_rag/chunks.jsonl`, je Zeile `{"id","sprache","produkt","thema","gilt_fuer","stand","titel","abschnitt","zusammenfassung","text","url"}`; `id = "<docname>#<html-anker>"`; `url = html_baseurl + <docname>.html#<anker>`. Funktion `chunks_for_doctree(docname: str, doctree, meta: dict, base_url: str, language: str) -> list[dict]`. Hook `build-finished` (nur HTML-Builder) schreibt die Datei – damit erzeugt jeder RTD-Build sie automatisch; `make rag` ist ein Alias für `html` + Kontrollausgabe.

- [ ] **Step 1: Failing tests:**
  - `test_one_chunk_per_h2()` – Seite mit Intro + 2 H2 → 3 Chunks (Intro als Abschnitt `""`).
  - `test_duplicate_h2_ids_unique_and_match_html_anchors()` – zwei H2 „Fehlersuche“ → IDs verschieden und je als `id="…"` im HTML vorhanden.
  - `test_umlaut_heading_anchor()` – H2 „Stromversorgung prüfen“ → Anker stimmt mit HTML überein.
  - `test_image_alt_text_in_chunk_text()` – Alt-Text eines Bildes steht in `text`.
  - `test_en_build_has_english_text_and_language_en()`.
- [ ] **Step 2:** FAIL bestätigen.
- [ ] **Step 3:** Implementieren (Anker aus `section["ids"][0]` nehmen, nicht selbst slugifizieren).
- [ ] **Step 4:** PASS; `make -C docs html && head -3 docs/_build/html/_rag/chunks.jsonl`. Commit.

### Task 5: Übersetzung neu abgleichen

**Files:**
- Modify: `docs/locale/en/LC_MESSAGES/**`, `docs/_ext/hivora_meta.py` (Zusammenfassung übersetzbar), `docs/Makefile`
- Create: `tools/po_coverage.py`, `tests/test_i18n.py`

**Interfaces:**
- Consumes: Struktur aus Task 2, Frontmatter aus Task 3.
- Produces: `hivora_meta` registriert `zusammenfassung` als übersetzbaren Text (eigener Katalog `_meta.po` über `sphinx.locale`/gettext-Builder-Hook); `hivora_rag` nutzt die übersetzte Zusammenfassung für `language=en`. `tools/po_coverage.py <locale_dir> -> prints "<übersetzt>/<gesamt>"`.

- [ ] **Step 1:** Vor der Änderung Altbestand messen: Anzahl übersetzter msgids im alten `hivora-sense`-Katalog (Wert im Commit festhalten).
- [ ] **Step 2: Failing tests:** `test_en_summary_translated()` (EN-Chunk einer Seite hat englische `zusammenfassung`); `test_po_coverage_not_below_baseline()` (≥ gemessener Altbestand für die übernommenen Sense-Seiten).
- [ ] **Step 3:** `make -C docs update-po`; alte Übersetzungen per `msgmerge --previous` aus den alten `.po` übernehmen (Pfade wurden umbenannt → alte Kataloge vorher nach neuen Dateinamen zuordnen); Lücken und `fuzzy` durch Claude übersetzen, `fuzzy`-Flags danach entfernen.
- [ ] **Step 4:** Tests PASS; EN-Build stichprobenartig prüfen (3 Seiten). Commit.

### Task 6: Skill `hivora-docs`

**Files:**
- Create: `.claude/skills/hivora-docs/SKILL.md`, `.claude/skills/hivora-docs/references/{konventionen.md,cad.md,cloud.md}`

**Interfaces:**
- Produces: Skill mit Frontmatter `name: hivora-docs`, Beschreibung auf Deutsch („Nutzen, sobald Mario das Hivora-Handbuch ändern, eine Anleitung ergänzen, Screenshots/Renderings neu erzeugen oder übersetzen will“). Inhalt: Layout, Frontmatter-Schema, Schreibregeln, Build/Preview/`update-po`, Asset-Ablage; `cad.md` und `cloud.md` werden von Task 9 bzw. 12 gefüllt (zunächst Gliederung).

- [ ] **Step 1:** Skill nach `superpowers:writing-skills` schreiben (Skill vorher laden).
- [ ] **Step 2:** Prüfen: frischer Subagent bekommt nur den Skill und die Aufgabe „Ergänze eine FAQ-Seite ‚Wie lade ich den Locktopf?‘“ → Ergebnis hat korrektes Frontmatter, liegt unter `hilfe/`, Build ohne Warnung. Ergebnis verwerfen.
- [ ] **Step 3:** Commit.

### Task 7: CAD-Export aus FreeCAD

**Files:**
- Create: `generators/cad/export_assembly.py` (läuft in freecadcmd), `generators/cad/run_export.sh`, `generators/cad/tests/test_export.py`
- Output: `generators/cad/out/sense/parts/<teil>.glb`, `generators/cad/out/sense/parts.json`

**Interfaces:**
- Produces: `parts.json` = Liste `{"id": str, "label": str, "datei": str (Quell-FCStd), "glb": str, "placement": [[4x4]], "bbox_mm": [x,y,z], "anzahl": int}`; `id` stabil aus Body-Label (ASCII-slug, z. B. `kameragehaeuse_links`). Aufruf: `run_export.sh <assembly.FCStd> <outdir>`.

- [ ] **Step 1: Failing tests** (`pytest`, lesen `parts.json`):
  - `test_expected_parts_present()` – IDs enthalten mindestens: Standfuß, Becher, Docht, Becherdeckel, Deckelring (Standard), Ständer (Rast liegend), Kameragehäuse links, Kameragehäuse rechts, Dach (Rast), Elektronik.
  - `test_glb_files_exist_and_nonempty()`
  - `test_placements_from_assembly()` – Z-Lage Standfuß < Becher < Dach (Reihenfolge aus Spec-LIESMICH).
  - `test_ids_stable_across_runs()` – zweiter Lauf → identische ID-Liste.
- [ ] **Step 2:** FAIL.
- [ ] **Step 3:** Implementieren: Assembly öffnen, verlinkte Dokumente laden, je sichtbarem Body globale Placement + Shape tessellieren und via `importGLTF`/`Mesh`-Export schreiben (Toleranz 0,05 mm); unsichtbare Hilfskörper (z. B. `Werkzeug_Kehle`) auslassen. Welche Gehäusehälfte (`_Kuehl` oder nicht) gilt, aus der Verlinkung lesen und im Commit nennen.
- [ ] **Step 4:** PASS. Commit (ohne `out/`, das ist gitignored; `parts.json` als Referenz unter `generators/cad/sense/parts.json` einchecken).

### Task 8: Montagereihenfolge festlegen (Haltepunkt)

**Files:**
- Create: `generators/cad/sense/montage.yaml`, `generators/cad/tests/test_montage.py`

**Interfaces:**
- Produces: Schema
  ```yaml
  produkt: sense
  schritte:
    - nr: 1
      titel: Becher in den Standfuß setzen
      neu: [becher]            # Teil-IDs aus parts.json
      sichtbar: [standfuss]    # bereits montiert
      richtung: [0, 0, -1]     # Explosionsrichtung des neuen Teils
      kamera: front_iso        # front_iso | top | side | detail_<teil>
      hinweis: kurzer Stichpunkt für den Seitentext
  ```
- [ ] **Step 1: Failing tests:** `test_all_ids_exist_in_parts()`; `test_every_part_mounted_once()` (jedes Teil außer Elektronik genau einmal in `neu`, Elektronik nach den Kamera-Foto-Schritten); `test_unknown_id_error_names_part()` (Lade-Funktion `load_montage(path, parts) -> list[Step]` wirft `ValueError` mit Teil-ID).
- [ ] **Step 2:** Entwurf aus Spec 6.9, Variante-LIESMICH (Schwalbenschwanz + Rastnase, Federzunge, Antennenclip von oben, Kabel durch Dach-Kabeltasche) und bisheriger `hardware_setup` ableiten; Tests PASS.
- [ ] **Step 3: HALT – Mario prüft `montage.yaml`** (als lesbare Liste vorlegen, mit Vorschau-Viewport-Screenshots aus FreeCAD je Schritt). Änderungen einarbeiten. Commit erst nach Freigabe.

### Task 9: Blender-Renderings

**Files:**
- Create: `generators/cad/render_steps.py` (Blender-Python), `generators/cad/run_render.sh`, `generators/cad/style.py` (Farben, Licht, Kamera-Presets), `generators/cad/tests/test_render.py`
- Output: `docs/_assets/sense/de/montage/schritt-<nr:02d>.webp`, `.../explosion.webp`, `.../teile/<id>.webp`, `.../titelbild.webp`

**Interfaces:**
- Consumes: `parts.json` (Task 7), `load_montage` (Task 8).
- Produces: deterministische Dateinamen wie oben; Aufruf `run_render.sh <parts.json> <montage.yaml> <docs/_assets/sense/de>`; Option `--preview` (niedrige Samples, 800 px) und Endqualität (Cycles, 1600 px, 64 Samples, Denoise).

- [ ] **Step 1: Failing tests:** `test_outputs_for_every_step()`; `test_part_thumbnails_for_every_part()`; `test_missing_part_aborts_with_name()` (manipuliertes `montage.yaml` → Exit ≠ 0, stderr enthält ID); `test_rerender_same_filenames()`.
- [ ] **Step 2:** FAIL.
- [ ] **Step 3:** Implementieren: Szene pro Lauf neu; montierte Teile hellgrau matt, neues Teil Hivora-Akzent, Explosionsversatz entlang `richtung` mit dezenter Pfeil-/Linien-Geometrie (Freestyle-Konturen für Zeichnungscharakter); heller Hintergrund, weicher Schatten; Kamera-Presets in `style.py`.
- [ ] **Step 4:** `--preview`-Lauf, Ergebnisse ansehen (Read der Bilder), Stil 1× mit Mario abstimmen (3 Beispielbilder zeigen), dann Endqualität. Tests PASS.
- [ ] **Step 5:** `references/cad.md` im Skill füllen (Ablauf neu rendern). Commit (Bilder als webp einchecken).

### Task 10: Sense-Seiten neu

**Files:**
- Modify/Create: `docs/sense/{einfuehrung,material,3d-druck,kamera-vorbereiten,montage,software,fehlersuche}.md`, `docs/_assets/sense/{de,en}/kamera/*.jpeg` (umbenannte Fotos)
- Delete: nicht mehr verwendete Fotos/Screenshots aus der alten Aufbauanleitung

**Interfaces:**
- Consumes: Renderings (Task 9), Teileliste (`parts.json`), Frontmatter-Regeln (Task 3).

- [ ] **Step 1:** Fotos der Kameramontage (bisher `04`–`12`: Teile, Antenne, Platinen, SD-Karte, Einbau ins Gehäuse, Antennenkabel, Kühlkörper) nach `_assets/sense/de/kamera/` mit sprechenden Namen; prüfen, ob sie zum neuen Gehäuse passen – falls ein Foto das alte Gehäuse zeigt, in der Seite markieren und Mario melden.
- [ ] **Step 2:** `material.md`: Stückliste aus `parts.json` (Teilebild, Name, Anzahl, Druckdatei aus `Variante_Rastung_liegend/Druckdateien` bzw. `../Druckdateien`) + Kaufteile aus alter `material`-Seite.
- [ ] **Step 3:** `3d-druck.md` (liegender Druck, ohne Stützen, Buildplate-Hinweis aus LIESMICH inkl. „3mf enthält alte Hälften“), `montage.md` (ein Abschnitt je `montage.yaml`-Schritt, Rendering + 1–3 Sätze), Übrige aus alten Seiten anpassen (kein Kamera-Clip mehr).
- [ ] **Step 4:** `make -C docs update-po`, neue Texte übersetzen; `pytest` gesamt PASS; Build ohne Warnung. Commit.

### Task 11: Cloud-Capture-Grundlage

**Files:**
- Create: `generators/cloud/package.json`, `generators/cloud/playwright.config.ts`, `generators/cloud/lib/capture.ts`, `generators/cloud/lib/guard.ts`, `generators/cloud/seed/demo_seed.py`, `generators/cloud/tests/guard.spec.ts`

**Interfaces:**
- Consumes: Helfer aus `../hivora-cloud/docker/hivora-frontend/e2e/_helpers` (`loginViaForm`, `seedCookieConsent`, `acquireAdminAccessToken`) – per relativem Import oder kopiert mit Herkunftskommentar.
- Produces:
  - `assertDocsEnvironment(baseURL: string, backendURL: string): Promise<void>` – wirft, wenn Host nicht `localhost`/`127.0.0.1`, oder Demo-Verein `Hivora Demo-Verein` fehlt.
  - `shot(page: Page, name: string, opts?: { highlight?: Locator; lang: "de" | "en" }): Promise<void>` → `docs/_assets/cloud/<lang>/<name>.webp`, Viewport 1440×900, Hell-Modus, Cookie-Banner aus.
  - `setUiLanguage(page: Page, lang: "de"|"en")`.
  - `demo_seed.py --backend http://localhost:<port>` legt idempotent an: Demo-Verein, Demo-Nutzer `demo@hivora.example` / `docs-demo@hivora.example`, 3 Demo-Locktöpfe, ~10 Demo-Sichtungen mit fiktiven Koordinaten.
- [ ] **Step 1: Failing tests:** `guard rejects remote host` (`https://hivora.eu` → throws), `guard rejects missing demo tenant`, `shot writes webp under lang folder`.
- [ ] **Step 2:** FAIL.
- [ ] **Step 3:** Implementieren; Dev-Stack laut `hivora-cloud/README.md`/`docker-compose.dev.yml` starten (Frontend :5175). Seed über die Backend-API (Admin-Token), nicht direkt in die DB.
- [ ] **Step 4:** PASS. Commit.

### Task 12: Cloud-Anleitungen

**Files:**
- Create: `generators/cloud/flows/{konto,ueberblick,locktoepfe,sichtungen,verein}.spec.ts`
- Modify/Create: `docs/cloud/{index,konto,ueberblick,locktoepfe,sichtungen,verein}.md`; `cloud_*`-Entwürfe aus `exclude_patterns` entfernen
- Modify: `.claude/skills/hivora-docs/references/cloud.md`

**Interfaces:**
- Consumes: `assertDocsEnvironment`, `shot`, `setUiLanguage` (Task 11).

- [ ] **Step 1:** Abläufe aus Frontend-Code (`src/features/{auth,account,operations,tenants,community}`, Routen in `src/App.tsx`) und den bisherigen `cloud_*`-Entwürfen ableiten; Liste der Anleitungen + Screenshot-Punkte als Kommentar am Kopf jeder Flow-Datei.
- [ ] **Step 2:** Jede Flow-Datei läuft für `de` und `en` (`test.describe.each`), endet mit erwarteten Dateien; Run: `npx playwright test` – Expected: alle grün, Bilder unter `docs/_assets/cloud/{de,en}/`.
- [ ] **Step 3:** Seiten schreiben (Frontmatter `produkt: cloud`, `gilt_fuer: "Cloud <Version aus hivora-cloud CHANGELOG>"`), EN übersetzen, Bilder einbinden; Screenshots ansehen und auf Fremddaten prüfen.
- [ ] **Step 4:** `pytest` + Build ohne Warnung; `references/cloud.md` füllen. Commit.

### Task 13: Read the Docs, Domain, Aufräumen

**Files:**
- Modify: `.readthedocs.yaml` (`build.jobs`, Python 3.13), `docs/conf.py` (`html_baseurl` aus `READTHEDOCS_CANONICAL_URL`)
- Modify (anderes Repo, erst nach Go-live): `hivora-sense/README.md`, `hivora-sense/.github/workflows/docs.yml` (löschen), `hivora-sense/docs/` (löschen)
- Modify: `hivora-cloud/dev_context/working_packages/WP-105-website-audit.md` (B22 auf „Link auf docs.hivora.eu“)

- [ ] **Step 1:** Push; Klickanleitung für Mario schreiben: RTD-Projekt `hivora` (Sprache de, Repo `hivora-docs`), Übersetzungsprojekt `hivora-en` (Sprache en, gleiches Repo) als Translation verknüpfen, Custom Domain `docs.hivora.eu`; DNS: `CNAME docs → <von RTD angezeigtes Ziel>`.
- [ ] **Step 2 (Mario):** RTD + DNS einrichten.
- [ ] **Step 3:** Prüfen: `curl -sI https://docs.hivora.eu/de/latest/` → 200; `…/en/latest/` → 200; `…/de/latest/_rag/chunks.jsonl` → 200 mit Zeilen; Sprach-Flyout sichtbar (Screenshot).
- [ ] **Step 4:** Erst nach Step 3 und Rückfrage bei Mario: in `hivora-sense` Branch anlegen, `docs/` + Pages-Workflow entfernen, README-Link auf `https://docs.hivora.eu`; WP-105 B22 anpassen. Commits in den jeweiligen Repos.
