# Design: Hivora-Docs – Endnutzer-Handbuch (Phase 1: Fundament, Sense, Cloud)

Stand: 10.12.2026 · Grundlage: Konzept „Automatisierte Gesamtdokumentation für Hivora“ (Mario)

## 1. Absicht

Hivora braucht **ein** Endnutzer-Handbuch für alle Produkte – Hivora Cloud, HornetLog App,
Hivora Sense, Hivora Select –, das auf **Read the Docs** läuft, bei neuen Produktversionen
weitgehend automatisch (Claude Code + Skripte) aktualisiert wird und als **Single Source of Truth**
dient für:

- das Online-Handbuch (RTD, DE + EN),
- Video-Tutorials (später, über die bestehenden Skills `hivora-video` / `hivora-youtube`),
- einen **KI-Support-Agenten, der den Nutzern zur Verfügung steht** (später, eigenes Projekt).

Phase 1 umfasst drei Teile (Entscheidung Mario, 10.12.2026):
1. **Fundament**: Repo, Struktur, Theme, Build, RTD unter `docs.hivora.eu`, Konventionen,
   maschinenlesbare Ausgabe für den Agenten.
2. **Sense neu**: Umzug *und* Umbau der Sense-Seiten auf das neue Design; Montageanleitung neu
   aus der FreeCAD-Assembly, in Blender gerendert (Abschnitt 6.9).
3. **Cloud**: Cloud-Anleitungen mit automatisch erzeugten Screenshots über eine eigene
   Playwright-Pipeline/Skill (Abschnitt 6.10).
App (Maestro), Videos, Select und der Agent bleiben Folgeprojekte (Abschnitt 9).
Umsetzung mit Subagents (je Teil parallel, wo unabhängig).

## 2. Ziele, Nicht-Ziele, Anti-Ziele

**Ziele**
- Neues Repo `hivora-docs` als einziger Ort für Endnutzer-Doku aller Produkte.
- Bestehende Doku aus `hivora-sense/docs` übernehmen – mit Git-Historie, EN-Übersetzung,
  sprachabhängigen Bildern und Hivora-Design.
- Sphinx + **MyST-Markdown** + **Shibuya**-Theme.
- Veröffentlichung auf Read the Docs, DE als Hauptprojekt, EN als verknüpfte Übersetzung.
- Seiten so schreiben und auszeichnen, dass ein Agent sie abschnittsweise verwenden kann
  (Metadaten je Seite, maschinenlesbarer Export im Build).
- Feste Ablage-Konventionen, in die spätere Generatoren (Screenshots, Renderings, Videos)
  ihre Ergebnisse schreiben.

**Nicht-Ziele**
- **Keine PDF-Ausgabe.**
- Keine Entwickler-/Betriebsdoku. `hivora-cloud/docs` (Deployment, ENV, API) bleibt, wo es ist.
- Noch keine App-Screenshots, Videos, Select-Anleitung (Folgeprojekte).
- Noch kein Agent / keine Vektor-DB (Folgeprojekt); hier nur die Datenquelle dafür.

**Anti-Ziele** (wäre ein Fehlschlag, auch wenn es technisch läuft)
- Die heutige EN-Übersetzung oder Bildlokalisierung geht beim Umzug verloren.
- Seiten, die nur im Zusammenhang verständlich sind („wie oben beschrieben“) – unbrauchbar für den Agenten.
- Abhängigkeit von kostenpflichtigen SaaS-Diensten (RTD Community ist kostenlos und zulässig).
- Veraltete/ungeprüfte Inhalte, die öffentlich als aktuell erscheinen.

## 3. Ausgangslage (geprüft)

- `hivora-sense/docs` (GitHub `mariolukas/hivora-sense`, zuletzt 09.11.2026): Sphinx, RST,
  `sphinx_rtd_theme` mit eigenem Hivora-CSS (`hivora-cloud-theme.css`, Inter-Fonts, Logo,
  Dark-Mode-JS), `layout.html`-Template mit eigenem Sprachumschalter, DE-Quelle + EN via
  gettext (`docs/locale/en/LC_MESSAGES/*.po`), `figure_language_filename` für Bilder je Sprache,
  `.readthedocs.yaml` vorhanden, GitHub-Pages-Workflow `.github/workflows/docs.yml`.
- Gebaute Seiten: `introduction`, `material`, `hardware_setup`, `software_installation`,
  `troubleshooting` (Sense).
- Vorhanden, aber per `exclude_patterns` ausgeblendet: `cloud_introduction`, `cloud_account`,
  `cloud_locktoepfe`, `cloud_sichtungen`, `cloud_hornetlog`, `configuration`, `terminology`.
- `hivora-cloud/docs` (Gitea, Furo, EN): Entwicklerdoku – außerhalb des Scopes.
- `hivora-cloud-audit-33c690da/docs`: Kopie, ignorieren.

## 4. Ansätze (betrachtet)

| | Ansatz | Abwägung |
|---|---|---|
| **A** | **Neues Repo `hivora-docs`**, Doku aus `hivora-sense` mit Historie umziehen | Ein Ort für alle Produkte und alle Generator-Skripte; eine Quelle für den Agenten. Einmaliger Umzugsaufwand. |
| B | In `hivora-sense/docs` weiterbauen | Am wenigsten Arbeit, aber Cloud-/App-Doku im Hardware-Repo; URL `hivora-sense…`. |
| C | Doku je Produkt-Repo, RTD-Subprojekte | Nah am Code, aber mehrere Handbücher, getrennte Suche, schwieriger für den Agenten. |

**Gewählt: A** (Entscheidung Mario, 10.12.2026).

## 5. Entscheidungen

### Von Mario entschieden
- Endnutzer-Dokumentation, Hosting auf **Read the Docs**.
- Sphinx + MyST; Theme Shibuya (aus dem Konzept).
- Keine PDF.
- Video-Tutorials und KI-Support gehören zum Gesamtziel.
- KI-Support läuft später als **Agent für die Nutzer**.
- Neues Repo für die Doku.
- Adresse: **`docs.hivora.eu`** (Subdomain, Custom Domain bei RTD; DNS richtet Mario ein).
  WP-105/B22 (`hivora.eu/anleitung`) wird dadurch zu „Website verlinkt auf docs.hivora.eu“.
- Sense-Seiten werden umgezogen **und** umgebaut; Cloud-Anleitungen entstehen gleich mit.
- Sense-Design für die Anleitung: **`PartDesign_Neuaufbau/Variante_Rastung_liegend`**
  (`Hivora_Sense_Assembly_Rast_liegend.FCStd`) mit **`Deckelring_Standard`**.
- Montage-Bilder werden aus der FreeCAD-Assembly über Blender neu gestaltet. **Fotos bleiben nur
  für die Kameramontage** (Elektronik: Antenne, Platinen stecken, SD-Karte, Einbau ins Gehäuse,
  Kühlkörper).
- Umsetzung mit Subagents.

### Vorschläge von Claude (korrigierbar)
- **Repo:** `github.com/mariolukas/hivora-docs`, öffentlich (RTD Community braucht ein
  erreichbares Repo; `hivora-sense` liegt ebenfalls auf GitHub). Lokal unter
  `~/workspace/beeguard/hivora-docs`.
- **Umzug mit Historie** via `git filter-repo --subdirectory-filter docs` (plus `.readthedocs.yaml`)
  aus einem Klon von `hivora-sense`. In `hivora-sense` wird `docs/` erst entfernt und der
  Pages-Workflow abgeschaltet, **nachdem** RTD live ist; dort bleibt ein Link im README.
- **MyST für neue Seiten, RST bleibt parallel lauffähig.** Bestehende RST-Seiten werden im
  Rahmen dieses Projekts nach Markdown konvertiert (`rst-to-myst`), weil sonst zwei
  Konventionen für Metadaten nötig sind. Die EN-`.po`-Kataloge müssen danach neu abgeglichen
  werden (msgids ändern sich durch die Konvertierung teils) – siehe 6.6.
- **Shibuya** ersetzt `sphinx_rtd_theme`; Hivora-Farben/Fonts/Logo werden auf Shibuya-Variablen
  übertragen. Der eigene Sprachumschalter (`layout.html`, `languages`, `base_path`) entfällt –
  auf RTD übernimmt das Flyout.
- **Cloud-Seiten** (`cloud_*`) werden in diesem Projekt gegen die laufende Cloud neu geschrieben
  und mit frischen Screenshots freigeschaltet. **App-Seite** (`cloud_hornetlog`) bleibt Entwurf bis
  zum Maestro-Projekt. Neue Bereiche `erste-schritte/`, `select/`, `hilfe/` bekommen eine kurze
  Startseite; FAQ/Glossar aus vorhandenem Material (`terminology`, `troubleshooting`).

## 6. Design

### 6.1 Repo-Layout

```
hivora-docs/
├── .readthedocs.yaml
├── README.md                    # Build, Konventionen, Übersetzung
├── docs/
│   ├── conf.py
│   ├── requirements.txt
│   ├── Makefile                 # html, html-all, live, gettext, update-po, rag
│   ├── index.md
│   ├── erste-schritte/          # Was ist Hivora, Konto anlegen, Überblick Produkte
│   ├── cloud/                   # Hivora Cloud
│   ├── app/                     # HornetLog App
│   ├── sense/                   # Hivora Sense (heutige Inhalte)
│   ├── select/                  # Hivora Select (Platzhalter-Startseite)
│   ├── hilfe/                   # FAQ, Glossar (terminology), übergreifende Fehlersuche
│   ├── _static/                 # Theme-CSS/JS, Fonts, Logo
│   ├── _assets/<produkt>/<sprache>/...   # Bilder je Produkt, sprachabhängig
│   ├── _ext/                    # eigene Sphinx-Erweiterungen (Metadaten-Check, RAG-Export)
│   └── locale/en/LC_MESSAGES/   # Übersetzungen
├── generators/                  # leer + README; Folgeprojekte legen hier ihre Skripte ab
└── .claude/skills/hivora-docs/  # Skill mit Schreib- und Build-Konventionen
```

### 6.2 Seiten-Metadaten (für Agent und Pflege)

Jede Inhaltsseite beginnt mit MyST-Frontmatter:

```yaml
---
produkt: sense            # cloud | app | sense | select | allgemein
thema: aufbau             # freies Stichwort, z. B. aufbau, konto, sichtung, fehlersuche
gilt_fuer: "Sense V1"     # Produkt-/Softwareversion, auf die sich die Seite bezieht
stand: 2026-12-10         # letzte inhaltliche Prüfung
zusammenfassung: Ein Satz, was die Seite beantwortet.
---
```

`produkt` und `thema` sind feste, sprachneutrale Kürzel (keine Übersetzung nötig).
`zusammenfassung` wird übersetzt: eine `_ext`-Erweiterung speist das Feld in die gettext-Kataloge
ein, damit EN-Chunks eine englische Zusammenfassung tragen (Claudes Entscheidung).

Eine kleine Erweiterung in `_ext/` warnt beim Build, wenn Pflichtfelder fehlen
(`produkt`, `zusammenfassung`, `stand`). Auf RTD wird mit `-W` gebaut, sobald alle Seiten
migriert sind.

### 6.3 Schreibregeln (im Skill festgehalten)

- Jede Seite und jeder Abschnitt (H2) ist allein verständlich: Produktname nennen, keine
  „siehe oben“-Bezüge, Querverweise nur als echte Links.
- Eine Seite = eine Aufgabe oder ein Thema. Anleitungen als nummerierte Schritte.
- Bilder immer mit aussagekräftigem Alt-Text (der Agent sieht nur den Text).
- Fakten zu Hornissen, Geräten, Zahlen nur aus belegten Quellen (Hausregel wie bei Video).

### 6.4 Theme

- Shibuya mit Hivora-Farben, Inter-Font, Logo; Hell/Dunkel aus Shibuya.
- Videos werden als eingebettete YouTube-Videos eingebunden (Konvention über eine kleine
  Direktive oder `sphinxcontrib-youtube`; Wahl beim Builder).

### 6.5 Maschinenlesbare Ausgabe für den Agenten

Zusätzlicher Build-Schritt (`make rag`, auch auf RTD ausgeführt) erzeugt pro Sprache eine
JSONL-Datei, ein Eintrag je Abschnitt (H2):

```json
{"id": "sense/hardware_setup#stromversorgung", "sprache": "de", "produkt": "sense",
 "gilt_fuer": "Sense V1", "stand": "2026-12-10", "titel": "…", "abschnitt": "…",
 "text": "… Klartext inkl. Alt-Texte …", "url": "https://…/de/latest/sense/hardware_setup.html#stromversorgung"}
```

Die Datei wird mit dem HTML veröffentlicht (z. B. `…/_rag/chunks.jsonl`), damit der spätere
Agent sie ohne Repo-Zugang abholen kann. Zusätzlich `llms.txt` (z. B. via `sphinx-llms-txt`),
falls ohne Aufwand verfügbar – Entscheidung beim Builder.

### 6.6 Übersetzung (EN)

- DE ist Quellsprache. EN über gettext wie bisher (`make update-po`).
- Nach der RST→MyST-Konvertierung werden die EN-Kataloge neu erzeugt und bestehende
  Übersetzungen per Fuzzy-Matching übernommen; Lücken übersetzt Claude, Ergebnis wird
  stichprobenartig geprüft.
- Bilder je Sprache unter `_assets/<produkt>/<sprache>/`, Fallback auf DE.

### 6.7 Read the Docs

- RTD-Projekt `hivora` (DE) + Übersetzungsprojekt (EN), beide auf `hivora-docs`.
- Versionen: `latest` (main) und Tags des Doku-Repos (z. B. `2026.12`). Produktversionen
  stehen in den Seiten-Metadaten, nicht in RTD-Versionen.
- Das Anlegen der RTD-Projekte im Dashboard macht Mario (Login/Verknüpfung); Claude liefert
  die Klickschritte.

### 6.8 Skill `hivora-docs`

Projektlokaler Skill mit: Repo-Layout, Frontmatter-Schema, Schreibregeln, Build-/Preview-
Befehlen, Übersetzungs-Workflow, Ablage von Assets. Folgeprojekte erweitern ihn um ihre
Generatoren (Cloud-Screenshots, Maestro, Blender, Video) – er wird der übergeordnete
„Hivora Documentation Skill“ aus dem Konzept.

### 6.9 Sense: Montageanleitung aus CAD (Blender)

- **Quelle**: `hivora-sense/3D_Files/PartDesign_Neuaufbau/Variante_Rastung_liegend/Hivora_Sense_Assembly_Rast_liegend.FCStd`
  (verlinkt `Einzelteile/` und `../Einzelteile/`), Deckelring_Standard. Welche Gehäusehälften
  (`_Kuehl` oder nicht) gilt, ergibt sich aus der Assembly-Verlinkung.
- **Pipeline** (Skripte in `generators/cad/`, reproduzierbar):
  1. FreeCAD headless: Teile der Assembly mit Platzierung als glTF/OBJ exportieren, Teileliste
     (Name, Anzahl, Druckdatei, Material) als YAML/JSON.
  2. Blender (Python, headless): Szene mit Hivora-Material/-Farben, Licht, Kamera; Renderings je
     Montageschritt (vorher montierte Teile neutral, neues Teil farbig hervorgehoben, Pfeil/Explosion
     entlang der Montagerichtung), Gesamt-Explosionszeichnung, Teilebild je Bauteil für die Stückliste.
  3. Optional kurze Turntable-/Montage-Clips (Grundlage für spätere Aufbauvideos).
- **Montagereihenfolge** wird einmal in `generators/cad/montage.yaml` festgelegt (Schritte, Teile,
  Richtung, Text-Stichpunkte) und **von Mario geprüft** – sie lässt sich nicht sicher ableiten.
- **Stil**: sauberes Produkt-Rendering, heller Hintergrund, Hivora-Akzentfarbe für das aktive Teil,
  große Nummern für Schritte, nahe an IKEA-Logik (Bild trägt, Text kurz). Kein Text im Bild
  (sprachneutral, Übersetzung bleibt im Seitentext).
- **Fotos bleiben** für die Kameramontage (bestehende Bilder 04–12 o. ä.), werden aber neu
  benannt und sortiert. Alle anderen Aufbaufotos/Screenshots werden ersetzt oder entfallen.
- **Seiten Sense neu**: Einführung, Material/Stückliste (mit Teilebildern, Druckdateien, Kaufteile),
  3D-Druck, Kamera vorbereiten (Fotos), Montage (Renderings), Software/Inbetriebnahme, Fehlersuche.
  Inhalte aus den bestehenden Seiten übernehmen, an das neue Design anpassen (keine Clip-Montage mehr,
  Schwalbenschwanz + Rastnase, Federzunge, Antennenclip).

### 6.10 Cloud: Anleitungen mit automatischen Screenshots

- **Werkzeug** (Claudes Entscheidung): eigene Playwright-Skripte in `generators/cloud/`, aufbauend
  auf den vorhandenen E2E-Helfern in `hivora-cloud/docker/hivora-frontend/e2e/_helpers`. Webapp Docs
  Kit / Guidewright werden kurz geprüft und nur übernommen, wenn sie ohne SaaS laufen und Zeit sparen.
- **Umgebung**: lokaler Dev-Stack mit **Demo-Daten** (eigener Seed: Demo-Verein, Demo-Locktöpfe,
  Demo-Sichtungen) – keine echten Nutzerdaten in Screenshots. Feste Viewport-Größe, Hell-Modus, DE
  und EN (UI-Sprache umschalten).
- **Je Anleitung** ein Ablauf-Skript (Schritte + Screenshot-Punkte, optional Hervorhebung des
  Klickziels), Ausgabe nach `_assets/cloud/<sprache>/`. Erneut ausführbar bei neuer Cloud-Version.
- **Themen**: Konto anlegen/anmelden, Überblick/Dashboard, Locktöpfe koppeln und verwalten,
  Sichtungen ansehen/bearbeiten, Verein/Team; Umfang wird aus dem Frontend-Code und den bestehenden
  Entwürfen abgeleitet.
- Skill `hivora-docs` beschreibt, wie man eine Cloud-Anleitung ergänzt und neu aufnimmt.

## 7. Abnahme

- `make html-all` baut DE + EN lokal ohne Warnungen.
- RTD zeigt DE und EN mit Sprach-Flyout, Hivora-Design, alle bisherigen Sense-Seiten.
- Alle bisherigen EN-Übersetzungen sind inhaltlich vorhanden.
- `chunks.jsonl` je Sprache ist erreichbar und enthält für jede Seite Abschnitte mit Metadaten.
- `hivora-sense` verweist auf das neue Handbuch; alte Pages-Seite ist abgeschaltet.
- Sense-Montage zeigt Variante Rastung liegend mit Renderings aus Blender; Fotos nur bei der Kameramontage;
  Renderings lassen sich per Skript neu erzeugen.
- Cloud-Seiten mit aktuellen Screenshots (DE + EN) sind freigeschaltet; Screenshots per Skript neu erzeugbar.
- `docs.hivora.eu` liefert das Handbuch aus.

## 8. Dem Builder überlassen

Konkrete Shibuya-Optionen und CSS-Umsetzung, Wahl der YouTube-Einbettung, Implementierung der
`_ext`-Erweiterungen, Chunking-Details im JSONL, ob `llms.txt` dazukommt, Makefile-Details.

## 9. Folgeprojekte (je eigenes Brainstorming)

1. **HornetLog-App**: Maestro-Flows (Emulator/Simulator), Screenshots/Aufnahmen nach `_assets/app/`.
2. **Videos**: Aufnahmen aus Cloud (6.10), App und CAD (6.9) + TTS über `hivora-video`, Upload über `hivora-youtube`,
   Einbettung im Handbuch.
3. **Select**: Aufbauanleitung mit der CAD-Pipeline aus 6.9; Aufbauvideos Sense/Select.
4. **KI-Support-Agent** für Nutzer auf Basis von `chunks.jsonl`.
