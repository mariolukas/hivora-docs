# Design: Hivora-Assistent in der Dokumentation (clientseitiger Support-Chatbot)

Stand: 15.12.2026 · Grundlage: Projektbeschreibung „Hivora – Clientseitiger intelligenter
Support-Chatbot“ (Mario) und Design-Gespräch vom 15.12.2026

## 1. Absicht

Auf docs.hivora.eu soll ein Assistent Fragen zu Hivora Sense, HornetLog und hivora.eu
beantworten und bei typischen Störungen Schritt für Schritt durch die Fehlersuche führen.
Er soll sich im Gespräch natürlich anfühlen, aber **kein generatives Modell zur Laufzeit**
verwenden: Er erkennt, was gemeint ist, und antwortet ausschließlich mit geprüften Texten.

Warum so:

- **Betrieb kostet nichts.** Alles läuft im Browser der Besucher. Kein Server, keine API,
  keine Inferenz bei Hivora. Read the Docs liefert nur statische Dateien aus.
- **Ein Wissen, eine Stelle.** Die Antworten kommen aus demselben öffentlichen Auszug des
  Obsidian-Vaults, aus dem Roy (hivora-agentur) heute Support-Mails beantwortet. Wer den
  Vault ändert, ändert beides.
- **Nichts erfinden.** Der Bot zeigt Vault-Texte wörtlich; Fakten, Zahlen, Preise und
  Regeln (keine Termine, Bilder zuerst sichern …) bleiben so, wie sie geprüft wurden.
- **Lesen statt glauben.** Jede Antwort verweist, wo möglich, auf den passenden Abschnitt
  der Dokumentation.

Die Dokumentation ist der erste Einsatzort. Website (hivora.eu) und HornetLog-App sind
spätere Kandidaten; das Design hält den Kern dafür wiederverwendbar, baut sie aber nicht.

## 2. Ziele, Nicht-Ziele, Anti-Ziele

**Ziele (erste Version)**
- Freitextfragen auf Deutsch beantworten aus: Support-FAQ, bekannten Problemen,
  Anleitungen/Playbooks des Vaults sowie Abschnitten der Dokumentation.
- Zu jeder Antwort, wo vorhanden, Link auf den passenden Abschnitt der Dokumentation.
- Geführte Fehlersuche für **zwei bis drei** Fehlerbilder (Vorschlag: „Locktopf wird
  offline angezeigt“, „WLAN-Einrichtung klappt nicht“, „Synchronisation klappt nicht“).
- Gesprächskontext: zuletzt besprochenes Produkt, laufender Dialogschritt, bekannte
  Angaben (Android/iPhone, Kamera-Revision, Betriebsart, Stromversorgung).
- Themenwechsel mitten im Dialog erkennen und Rückkehr anbieten.
- Gestufte Unsicherheit: direkt antworten, nachfragen, Auswahl anbieten, auf
  Dokumentation/Support verweisen.
- Messbar: unabhängige Testfragen, Kennzahlen, Browser-Benchmarks.
- Vorher nachgewiesen: Ein auf R.A.L.F. trainiertes Modell läuft im normalen Browser ohne
  Backend (Proof of Concept, Abschnitt 11, ist ein Tor vor der eigentlichen Entwicklung).

**Nicht-Ziele (erste Version)**
- Andere Sprachen als Deutsch (Architektur ist vorbereitet, Abschnitt 9.6).
- Einbau in hivora.eu oder die HornetLog-App.
- Mehrere Anliegen in einem Satz getrennt beantworten (der Bot nimmt das stärkste und
  bietet die anderen als Auswahl an, wenn sie erkannt werden).
- Eigene, generierte Antwortvarianten.
- Feedback an Matomo (vorbereitet als Erweiterung, nicht gebaut).
- Grafischer Dialog-Editor, lokales LLM als Fallback, Sprachsteuerung.
- Zugriff auf Konto- oder Gerätedaten.

**Anti-Ziele** (wäre ein Fehlschlag, auch wenn es technisch läuft)
- Der Bot nennt eine Zahl, einen Termin, einen Preis oder eine Lösung, die nicht genau so
  im Vault oder in der Dokumentation steht.
- Interne Inhalte (Seiten mit `freigabe: intern`, Quellenangaben, Mail-Verweise,
  Repo-Pfade) landen in ausgelieferten Dateien.
- Die Dokumentation lädt spürbar langsamer, auch für Leute, die den Chat nie öffnen.
- Eine zweite Stelle entsteht, an der Antworttexte gepflegt werden müssen.
- Der Bot gibt sich als Mensch aus.

## 3. Rahmenbedingungen

- Laufzeit: nur Browser. Keine Netzwerkanfragen außer an dieselbe Herkunft (statische
  Dateien von docs.hivora.eu). Kein CDN, keine Schlüssel, keine externen Dienste.
- Auslieferung: Read the Docs, `fail_on_warning: true`, Build nur mit Python (kein Node im
  RTD-Build). Fertige JavaScript-Bündel und Modelldateien werden daher ins Repo committet.
- Alles, was ausgeliefert wird, ist öffentlich lesbar. Der Vault-Auszug ist bereits
  öffentlich freigegeben (ADR 0003 in hivora-agentur), die Dokumentation ohnehin.
- Training und Aufbereitung: R.A.L.F. (Ubuntu, 2 × RX 7600 XT, ROCm, llama.cpp mit
  Qwen/Gemma), angesprochen über `tools/llm.py`. R.A.L.F. wird zur Laufzeit nicht gebraucht.
- Sprache der Repo-Dateien: README, Code-Kommentare, Commits Englisch; Texte für Nutzer
  Deutsch, du-Form. Nutzer-sichtbar heißt es „Dokumentation“, nicht „Handbuch“.

## 4. Ansätze

**A: Suche plus wenige Dialoge** (gewählt von Mario, 15.12.2026)
Pipeline auf R.A.L.F. liest Vault-Auszug und `chunks.jsonl`, erzeugt Umformulierungen,
trainiert die Erkennung, ordnet Links zu und baut Wissensdateien. Dialoge als kurze,
deklarative Dateien; ein kleiner eigener Interpreter führt sie aus. Widget in schlankem
TypeScript, Erkennung im Web Worker. Texte wörtlich aus dem Vault.
*Warum:* nutzt, was schon da ist (Auszug, RAG-Export, LLM-Client), Texte bleiben an einer
Stelle, wenige bewegliche Teile; Größeres lässt sich gezielt ergänzen, wenn Messungen es
verlangen.

**B: Voller Stapel** (verworfen)
50–100 Intents mit Mehrfach-Intents, NLP.js + Transformers.js + Fuse.js + XState,
generierte Antwortvarianten. Natürlicher, aber drei- bis viermal so viele Teile, und die
Varianten wären eine zweite Textstelle mit eigener Prüfung.

**C: Reine Textsuche ohne Training** (verworfen als Lösung, bleibt Messlatte)
MiniSearch/Fuse über FAQ und Abschnitte. Schnell gebaut, scheitert an Umgangssprache.
Im Proof of Concept läuft C als Untergrenze mit: Ist A nicht klar besser, lohnt das
Training nicht.

## 5. Entscheidungen

Von Mario entschieden:
1. Einsatz zuerst in der Dokumentation (docs.hivora.eu).
2. Laufende Kosten null, Inferenz vollständig im Client.
3. Wissen aus der Dokumentation **und** aus den Katalogen, mit denen hivora-agentur
   Support-Mails beantwortet; Pflege an einer zentralen Stelle.
4. Der Bot verweist auf die jeweiligen Abschnitte der Dokumentation.
5. Geführte Fehlersuche-Dialoge gehören in die erste Version.
6. Die Erkennungstechnik (NLP.js Neo oder kleines Embedding-Modell) entscheidet der Proof
   of Concept anhand von Messungen; bei Gleichstand Neo.
7. Weg A.
8. **Anrede:** Die öffentlichen Vault-Seiten werden auf du-Form umgestellt (eine Stelle,
   eine Anrede für Dokumentation, Bot und Vault). Roys Persona bekommt den Hinweis, dass
   der Vault duzt und er bei gesiezten Mails selbst in die Sie-Form überträgt
   (Arbeitspaket in hivora-obsidian und hivora-agentur, Voraussetzung für Phase 1).
9. **Testfragen** schreibt Claude Code auf Grundlage des vorhandenen Wissens (Vault,
   Dokumentation, Forum-Themen aus den Vault-Quellen), neu formuliert und ohne Kopien;
   damit stammen Testsatz (Claude) und Trainingsdaten (lokales Modell auf R.A.L.F.) von
   verschiedenen Modellen.
10. **Dialogseiten** entwirft Claude Code aus den Playbooks; Mario gibt sie im Vault frei.

Meine Festlegungen (Claude), korrigierbar:
- **Zentrale Stelle = Obsidian-Vault** für alle Antworttexte und Dialoge. Die
  Dokumentation ist zusätzliche Quelle für Kontext und Links. Widersprechen sich beide,
  meldet die Pipeline das, sie entscheidet nicht selbst.
- Eingang ist **genau der öffentliche Auszug** von `hivora-excerpt`
  (`/srv/hivora/public-excerpt` auf R.A.L.F.), kein eigener Filter.
- Dialoge liegen **im Vault** als Markdown-Seiten (Abschnitt 7.3), damit sie dort gepflegt,
  über `freigabe` gefiltert und vom Auszug mitgenommen werden.
- Code liegt in `hivora-docs` unter `chatbot/`; Auslagerung in ein eigenes Paket erst,
  wenn ein zweiter Einsatzort kommt.
- Pipeline in Python (passend zu Repo und `tools/llm.py`), Widget in TypeScript. Falls Neo
  gewinnt, läuft dessen Training in Node, aufgerufen aus der Python-Pipeline (Training und
  Laufzeit müssen dieselbe Bibliothek nutzen).
- Dialoge mit eigenem kleinem Interpreter statt XState.
- Roys Suchreihenfolge wird die Rangfolge des Bots (Abschnitt 7.2).

## 6. Architektur

### 6.1 Überblick

```mermaid
flowchart LR
  subgraph Pflege
    V[Obsidian-Vault<br/>git.lukasnet.org]
    D[hivora-docs<br/>MyST-Seiten]
  end
  subgraph RALF[R.A.L.F.]
    X[hivora-excerpt<br/>06:30 täglich]
    S[Sphinx-Build<br/>chunks.jsonl]
    P[Chatbot-Pipeline<br/>chatbot/pipeline]
    L[llama.cpp<br/>Qwen/Gemma]
  end
  subgraph Repo[hivora-docs auf GitHub]
    A[docs/_static/chatbot/<br/>Artefakte]
  end
  RTD[Read the Docs<br/>docs.hivora.eu]
  B[Browser<br/>Widget + Worker]

  V --> X --> P
  D --> S --> P
  P <--> L
  P -->|Branch + PR| A
  A --> RTD --> B
```

### 6.2 Laufzeit im Browser

```mermaid
flowchart TB
  U[Eingabe] --> N[Normalisierung<br/>Kleinschreibung, Umlaute, Synonyme,<br/>Produktnamen]
  N --> Q{Läuft ein Dialog<br/>und passt die Eingabe<br/>zu einer Antwortoption?}
  Q -->|ja| DS[Dialogschritt weiter]
  Q -->|nein| C[Erkennung im Worker<br/>Top-k Einträge mit Score]
  C --> K[Kontext anwenden<br/>Produkt-Bonus, Rangfolge]
  K --> T{Sicherheit}
  T -->|hoch| R[Antwort + Link + Folge-Knöpfe]
  T -->|mittel| M[„Meinst du …?“]
  T -->|mehrere knapp| W[Auswahl, max. 3]
  T -->|niedrig| F[Abschnittssuche<br/>in der Dokumentation]
  F -->|nichts| SUP[Verweis auf Doku-Suche<br/>und Support]
  DS --> R
```

Das Widget lädt beim Seitenaufruf nur einen kleinen Starter (Knopf). Erst beim Öffnen
lädt es Oberfläche, Worker, Modell und Wissensdateien; danach greift der Browser-Cache.

## 7. Wissensmodell

### 7.1 Eintragsarten

| Art | Quelle im Auszug | Inhalt |
| --- | --- | --- |
| `faq` | `04-Anleitungen/support-faq.md`, je `###` | Frage (Überschrift), Antwort (Absatztext), Produkt (aus `##`) |
| `problem` | `bekannte-probleme-und-loesungen.md`, je Fehlerbild | Symptom, Betroffen, Stand (`gelöst`/`offen`), Lösung/Workaround |
| `anleitung` | Playbook-Seiten (`firmware-*`, `aufbau-*`, `cloud-*`, `app-*`) | Titel, Beschreibung, Prüfreihenfolge |
| `dialog` | Dialogseiten im Vault (7.3) | Schritte, Fragen, Optionen, Ziele |
| `abschnitt` | `chunks.jsonl` der Dokumentation | Titel, Abschnitt, Text, Anker-URL |

Jeder Eintrag hat eine **stabile ID** aus Seitenpfad und Überschrift
(z. B. `faq/warum-ist-der-locktopf-nachts-nicht-erreichbar`). Ändert sich eine Überschrift,
ändert sich die ID; die Pipeline meldet Trainingsdaten ohne Eintrag als Fehler.

Zuschnitt (Festlegung Claude nach Builder-Check):
- `anleitung`: **ein** Eintrag je Playbook (Antwort = Beschreibung + Prüfreihenfolge als
  Liste + Link); einzelne Prüfschritte werden nur über Dialoge erreicht.
- `problem`: Symptom, Betroffen, Stand, Workaround/Lösung des Hivora-Teams. Ein
  „Nutzerbericht“ wird nur mit dem Vorsatz „Andere Nutzer berichten: …“ gezeigt (wie bei
  Roy) und nie als Lösung.
- Stand: Nur was ausdrücklich als gelöst mit Lösung des Hivora-Teams markiert ist, gilt als
  gelöst; jeder andere Stand-Text („offen“, „nicht bestätigt“, „vermutlich …“) wird wie
  `offen` behandelt.
- Fußnotenmarker, Tabellen (→ Liste) und Vault-interne Links werden beim Export in die
  Markdown-Teilmenge überführt.

### 7.2 Rangfolge

Wie bei Roy: `problem` vor `anleitung` vor `faq` vor `abschnitt`. Bei vergleichbarem Score
gewinnt die höhere Art. Ein `problem` mit Stand `offen` liefert nur „bekannt, das
Hivora-Team ist dran“ und den Workaround, nie eine Lösung oder einen Termin.

### 7.3 Dialoge im Vault (Beispiel)

Neue Seiten unter `04-Anleitungen/dialog-*.md`, `type: Dialog`, `freigabe: öffentlich`.
Die Schritte stehen in einem YAML-Block; der Fließtext darüber ist für Menschen.

````markdown
---
type: Dialog
title: "Dialog: Locktopf wird offline angezeigt"
freigabe: öffentlich
grundlage: /04-Anleitungen/firmware-locktopf-offline-angezeigt.md
---

# Dialog: Locktopf wird offline angezeigt

```yaml
start: nacht
schritte:
  nacht:
    frage: Ist bei deinem Locktopf gerade Nacht oder war es bis vor Kurzem dunkel?
    optionen:
      - {antwort: "Ja", weiter: nacht_normal}
      - {antwort: "Nein", weiter: strom}
      - {antwort: "Weiß ich nicht", weiter: strom}
  nacht_normal:
    eintrag: faq/warum-ist-der-locktopf-nachts-nicht-erreichbar
    ende: true
  strom:
    frage: Wie wird dein Locktopf mit Strom versorgt?
    merkt: stromversorgung
    optionen:
      - {antwort: "Powerbank", wert: powerbank, weiter: powerbank}
      - {antwort: "Netzteil", wert: netzteil, weiter: wlan}
      - {antwort: "Solar/Akku", wert: solar, weiter: wlan}
  powerbank:
    eintrag: faq/meine-powerbank-schaltet-sich-nachts-ab
    weiter: wlan
  # …
```
````

Antworttexte stehen nicht im Dialog, sondern werden über `eintrag:` aus FAQ/Anleitungen
geholt. Fragen und Optionen sind die einzigen neuen Texte; sie werden im Vault geprüft wie
jede andere Seite. Ob `hivora-excerpt` den YAML-Block unverändert durchlässt, prüft der
Proof of Concept; falls nicht, wird der Auszug angepasst (hivora-agentur).

### 7.4 Kontext

Gehalten im Widget, nur im Speicher des Tabs:

```ts
type Kontext = {
  produkt?: "sense" | "app" | "cloud";   // aus Eintrag oder Produktnamen
  letzteEintraege: string[];             // gegen Wiederholung, für „und wie …?“
  angaben: Partial<{ telefon: "android" | "iphone"; revision: "A" | "B" | "C";
                     betriebsart: "wlan" | "ohne-internet" | "ohne-app";
                     stromversorgung: "powerbank" | "netzteil" | "solar" }>;
  dialog?: { id: string; schritt: string; pausiert?: boolean };
};
```

- **Folgefragen ohne Produktnamen** („Was kostet das?“): Einträge des Produkts aus dem
  Kontext bekommen einen Score-Bonus; die Höhe wird im Proof of Concept kalibriert.
- **Kurzantworten** (Ja, Nein, Android, iPhone, Weiß ich nicht) werden zuerst gegen die
  Optionen des laufenden Dialogschritts geprüft, erst danach klassifiziert.
- **Themenwechsel:** Erkennt die Klassifikation mit hoher Sicherheit einen anderen Eintrag,
  wird der Dialog pausiert, die neue Frage beantwortet und ein Knopf „Zurück zu: Locktopf
  offline“ angeboten.
- **Bekannte Angaben** werden nicht erneut gefragt; ein Dialogschritt mit `merkt:` wird
  übersprungen, wenn der Wert schon da ist.

### 7.5 Links in die Dokumentation

- R.A.L.F. bettet jeden Vault-Eintrag und jeden Abschnitt aus `chunks.jsonl` ein und ordnet
  jedem Eintrag bis zu zwei Abschnitte über einer Ähnlichkeitsschwelle zu. Kein Link ohne
  Treffer in `chunks.jsonl`.
- Korrekturen in `chatbot/links.yaml` (`fest:` / `gesperrt:` je Eintrags-ID).
- Test: Jede ausgelieferte URL muss in der aktuellen `chunks.jsonl` vorkommen.
- Ausgeliefert wird nicht die absolute URL, sondern `docname#anker`. Das Widget setzt die
  URL relativ zur aktuellen Seite zusammen, damit Links in `latest`, `stable` oder einem
  Branch-Build in derselben Version bleiben.
- Roys Persona-Regel „nicht auf die Sense-Doku verweisen“ meint die alte Doku und sollte
  angepasst werden, sobald docs.hivora.eu live ist (hivora-agentur, außerhalb dieses
  Projekts).

## 8. Pipeline auf R.A.L.F.

Python, aufrufbar über `make -C chatbot <ziel>` (Ziele unten), später als systemd-Timer
nach `hivora-excerpt` (06:30) und als CI-Job.

| Ziel | Schritt |
| --- | --- |
| `knowledge` | Auszug + `chunks.jsonl` einlesen, Einträge mit IDs bauen, Änderungen gegenüber letztem Stand (Inhalts-Hash je Eintrag) ermitteln |
| `dataset` | Für neue/geänderte Einträge per LLM Umformulierungen, Umgangssprache, Tippfehler erzeugen; Negativbeispiele (fachfremd) |
| `validate` | Dubletten, Überschneidungen zwischen Einträgen (gleiche Formulierung, zwei Ziele), Widersprüche Vault ↔ Dokumentation (LLM-gestützt, nur Meldung), tote Links, Dialog-Ziele existieren |
| `train` | Erkennung trainieren (Technik aus dem Proof of Concept) |
| `evaluate` | Unabhängiger Testsatz, Kennzahlen, Vergleich mit letztem Stand; bricht bei Verschlechterung ab |
| `export` | Artefakte nach `docs/_static/chatbot/<version>/` + `manifest.json` |
| `publish` | Branch `chatbot/update-JJJJMMTT`, Commit, Pull Request auf GitHub |

**Fachliche Freigabe** ist der Pull Request: Er enthält den Bericht von `validate` und
`evaluate` (Kennzahlen, neue Fehlklassifikationen, gemeldete Widersprüche). Mario merged
oder nicht. Die Antworttexte selbst sind bereits im Vault geprüft.

**Ohne Neutraining:** Antworttexte liegen in `knowledge.de.json`, getrennt vom Modell, das
nur IDs kennt. Ändert sich nur Text (Preis, Formulierung), wird nur `knowledge` neu
exportiert. Neu trainiert wird bei neuen oder umbenannten Einträgen.

Erzeugte Trainingsdaten werden versioniert in `chatbot/data/` abgelegt, damit Training
reproduzierbar ist und Umformulierungen nicht bei jedem Lauf neu entstehen.

### 8.1 Artefakte (ausgeliefert)

```
docs/_static/chatbot/
├── loader.js                 # Starter, wenige KB, auf jeder Seite
└── <version>/
    ├── widget.js, widget.css # Oberfläche, erst beim Öffnen
    ├── worker.js             # Erkennung
    ├── model.de.*            # Klassifikator (Format je nach PoC-Ergebnis)
    ├── knowledge.de.json     # Einträge: id, art, produkt, titel, text (Markdown-Teilmenge), links
    ├── dialogs.de.json
    └── manifest.json         # version, erzeugt, Hashes, Quell-Commits (Vault, Docs)
```

Versionierte Unterordner sorgen dafür, dass der Cache nach einem Update nicht alte und
neue Dateien mischt. `loader.js` kennt die aktuelle Version. Im Repo liegt immer nur die
aktuelle Version; der Publish-PR löscht den alten Ordner (Git-Historie reicht). Kein Git
LFS. Neu trainiert wird nur, wenn sich Einträge geändert haben, nicht bei jedem Lauf.

## 9. Laufzeit und Oberfläche

### 9.1 Erkennung (Proof of Concept entscheidet)

Gemeinsame Schnittstelle im Worker:
`erkenne(text: string): Promise<{id: string; score: number}[]>`.

Kandidaten:
1. **NLP.js Neo** (`@nlpjs-neo/nlu`, `lang-de`; MIT; Fork von kibertoad, erste Version
   21.09.2026, ein Maintainer). Klassifikator über Wortmerkmale, Modell als JSON.
2. **Statische Embeddings** (Model2Vec-artig, auf deutsches Vokabular zugeschnitten,
   quantisiert) mit vorberechneten Vektoren aller Trainingsformulierungen; Cosinus-Suche
   im Worker, optional kleiner Klassifikationskopf.
3. **MiniSearch/BM25** als Messlatte.

Die Abschnittssuche für den Fallback (Stufe „niedrig“) nutzt dieselbe Technik über die
Texte aus `chunks.jsonl`, ohne Training.

### 9.2 Unsicherheit

Drei Schwellen auf dem Score, kalibriert am Testsatz (Abschnitt 10): hoch → antworten;
mittel → „Meinst du: …?“ mit Ja/Nein; mehrere innerhalb eines Abstands → bis zu drei
Knöpfe; niedrig → Abschnittssuche; nichts → „Dazu finde ich nichts in der Dokumentation“,
Link auf die Doku-Suche und die Support-Adresse, so wie sie im Vault steht.

### 9.3 Widget

```
                                   ┌───────────────────────────────┐
                                   │ Hivora-Assistent          ↻ ✕ │
                                   │ Automatischer Assistent – ant-│
                                   │ wortet aus der Dokumentation. │
                                   ├───────────────────────────────┤
                                   │        Mein Locktopf ist     ▌│
                                   │        offline.               │
                                   │ ▌Ist bei deinem Locktopf      │
                                   │  gerade Nacht?                │
                                   │ [Ja] [Nein] [Weiß ich nicht]  │
                                   ├───────────────────────────────┤
                                   │ Frag etwas …              ➤   │
                                   └───────────────────────────────┘
                                                           ( 💬 )
```

- Schwebender Knopf unten rechts, Farben aus `hivora-shibuya.css` (Amber), Dark Mode folgt
  dem Theme-Schalter von Shibuya.
- Mobil: Vollbild-Panel.
- Antworten: Markdown-Teilmenge (Absätze, fett, Listen, Links), eigener Renderer ohne
  rohes HTML; Links nur auf docs.hivora.eu, hivora.eu, das Forum und Mail-Adressen aus dem
  Vault.
- Quick Replies aus Dialogoptionen und Folge-Einträgen.
- Kurze Tipp-Animation (300–600 ms, abschaltbar über `prefers-reduced-motion`).
- „Neues Gespräch“, 👍/👎 je Antwort (in v1 nur lokal gezählt, nicht gesendet).
- Barrierefrei: Tastatur, Fokusführung, `aria-live` für neue Antworten, Kontraste.
- Seitenwechsel: Die Dokumentation lädt bei jedem Link eine neue Seite. Der Verlauf wird
  deshalb in `sessionStorage` des Tabs gehalten und beim Schließen des Tabs verworfen;
  nichts verlässt den Browser.

### 9.4 Datenschutz und Sicherheit

- Keine Anfragen an Dritte; nur Dateien von derselben Herkunft.
- Keine Chat-Inhalte an Hivora; Matomo-Anbindung ist eine spätere Erweiterung, die nur
  Ereignisse (Eintrags-ID, Sicherheitsstufe, 👍/👎) senden dürfte, nie Text.
- Ausgeliefert wird nur, was aus dem öffentlichen Auszug und der Dokumentation stammt; ein
  Test sucht in den Artefakten nach `sources:`, `[^`, `mailbox:`, `repo:`, `freigabe: intern`.

### 9.5 Leistung (Zielwerte, im PoC geprüft)

| Größe | Ziel |
| --- | --- |
| Zusatz beim Seitenaufruf (`loader.js`) | < 10 KB |
| Beim Öffnen (Widget + Worker + Modell + Wissen, komprimiert) | Neo: < 500 KB; Embeddings: < 15 MB, sonst verwerfen |
| Erkennung je Eingabe | Median < 50 ms bei 4× CPU-Drosselung |
| Antwort sichtbar (ohne Tipp-Animation) | < 100 ms |

### 9.6 Mehrsprachigkeit

Artefakte je Sprache (`knowledge.<lang>.json`, `model.<lang>.*`); das Widget wählt nach
`<html lang>` der Seite. In v1 zeigt `loader.js` den Knopf nur, wenn Artefakte für die
Seitensprache existieren; auf dem englischen RTD-Projekt erscheint er also nicht. Für Englisch fehlt ein englischer Vault-Auszug; das ist ein
eigenes Folgeprojekt. Getrennte Modelle je Sprache sind bei Neo zwingend; bei Embeddings
wäre ein mehrsprachiges Modell möglich, aber größer.

## 10. Qualitätssicherung

**Testsätze** (in `chatbot/data/test/`, nie im Training):
- **Handgeschrieben:** 100–150 Fragen, geschrieben von Claude Code aus dem vorhandenen
  Wissen (Formulierung neu, keine Kopien), je mit erwarteter Eintrags-ID oder `unbekannt`;
  Mario sieht sie stichprobenartig durch.
- **Generiert, getrennt:** mit einem anderen Modell und anderem Prompt als die
  Trainingsdaten erzeugt, danach Dubletten-Abgleich gegen Trainingsdaten (Ähnlichkeit über
  Schwelle → verworfen).
- **Fachfremd/unbekannt:** Fragen ohne Antwort im Wissen (Wetter, Wespen allgemein, andere
  Produkte).
- **Dialogverläufe:** Skripte mit Eingabefolge und erwarteten Schritten, inkl.
  Themenwechsel, Rückkehr, Korrektur, Kurzantworten.

**Kennzahlen:** Top-1- und Top-3-Treffer, Precision/Recall/F1 je Eintrag, Konfusionsmatrix
(die häufigsten Verwechslungen im Bericht), Erkennungsrate „unbekannt“, Fehlerrate bei
Tippfehlern, Latenz und Speicher im Browser, Downloadgröße.

**Automatisierung:** `pytest` für Pipeline; Vitest für Widget-Logik (Normalisierung,
Dialog-Interpreter, Schwellen); Playwright gegen den lokalen Sphinx-Build für ganze
Gesprächsverläufe in Chromium, Firefox, WebKit, mit Mobil-Emulation und CPU-Drosselung.

## 11. Proof of Concept (Tor)

Ziel: zeigen, dass ein auf R.A.L.F. trainiertes Modell exportiert und in einem normalen
Browser ohne Backend läuft, und entscheiden, welche Erkennung gebaut wird.

1. Einträge aus Support-FAQ und bekannten Problemen extrahieren (nur `knowledge`).
2. Trainingsdaten per LLM für alle Einträge; handgeschriebenen Testsatz (mind. 100 Fragen)
   anlegen.
3. Neo, statische Embeddings und MiniSearch auf R.A.L.F. trainieren bzw. indizieren und
   exportieren.
4. Statische Testseite (`python -m http.server`, kein Node-Backend) mit Worker: alle drei
   laden, Testsatz im Browser durchlaufen, Treffer/Latenz/Speicher messen; in Chromium,
   Firefox, WebKit und auf einem schwachen Android-Handy.
5. Einen Dialog (offline) mit Interpreter durchspielen; prüfen, ob `hivora-excerpt` den
   YAML-Block unverändert lässt.
6. Testseite auf einem RTD-Branch-Build ausliefern (Beweis: läuft von RTD).

**Bestanden**, wenn eine Variante (Vorschläge, beim PoC-Start bestätigen):
Top-1 ≥ 85 % auf dem handgeschriebenen Testsatz, „unbekannt“ ≥ 80 % richtig erkannt,
mindestens 10 Prozentpunkte besser als MiniSearch, Latenz und Größe innerhalb 9.5, und in
allen drei Browsern lauffähig. Sonst: Ergebnis mit Mario besprechen, bevor weitergebaut wird.

## 12. Verzeichnisstruktur (hivora-docs)

```
chatbot/
├── README.md
├── Makefile                 # knowledge, dataset, validate, train, evaluate, export, publish
├── pipeline/                # Python: Extraktion, Datensatz, Validierung, Export
├── trainer-neo/             # Node, nur falls Neo gewinnt
├── widget/                  # TypeScript, esbuild → docs/_static/chatbot/
├── links.yaml               # manuelle Link-Korrekturen
├── data/
│   ├── train/               # erzeugte Trainingsdaten (versioniert)
│   └── test/                # unabhängige Testsätze
└── tests/                   # pytest, vitest, playwright
docs/_static/chatbot/        # ausgelieferte Artefakte (committet)
docs/conf.py                 # html_js_files += loader.js
```

## 13. Phasen und Aufwand (grob, Personentage mit Agenten-Unterstützung)

| Phase | Inhalt | Aufwand |
| --- | --- | --- |
| 0 | Proof of Concept (Abschnitt 11) | 4–6 |
| 0b | Vault-Seiten auf du-Form, Hinweis in Roys Persona | 1–2 |
| 1 | Pipeline: knowledge, dataset, validate, train, evaluate, export | 5–7 |
| 2 | Widget: Oberfläche, Worker, Kontext, Schwellen, Barrierefreiheit | 5–7 |
| 3 | Dialoge: Interpreter, 2–3 Dialogseiten im Vault, Themenwechsel | 3–5 |
| 4 | Testsätze, Playwright-Verläufe, Kalibrierung | 3–4 |
| 5 | Publish-Automatik (Timer, PR), Go-live auf RTD | 1–2 |

Testfragen und Dialogseiten schreibt Claude Code; bei Mario liegen die Durchsicht der
Testfragen, die Freigabe der Dialogseiten und das Mergen der Publish-PRs.

## 14. Risiken und Grenzen

- **Neo ist jung** (ein Maintainer, eine Version). Gegenmittel: schmale Schnittstelle,
  Version fest pinnen, Modell selbst im Repo.
- **Wortbasierte Erkennung** versteht keine Bedeutung; hängt an Umformulierungen von
  R.A.L.F. Gegenmittel: Messung im PoC, Embedding-Variante als Alternative.
- **Wissenslücken:** Fragen zu Kauf, Preisen, Cloud-Tarifen sind im Vault nur teilweise
  beantwortet. Der Bot sagt dann ehrlich „weiß ich nicht“; Lücken erscheinen im Bericht.
- **Anker ändern sich** mit Überschriften; Test fängt das ab, aber jede Umbenennung braucht
  einen neuen Export.
- **Alles ist öffentlich.** Wer die Dateien lädt, sieht das ganze Wissen. Unkritisch, solange
  nur der öffentliche Auszug hineinkommt.
- **Erzeugte Trainingsdaten können falsch zuordnen** (Umformulierung passt zu einem anderen
  Eintrag). Gegenmittel: Überschneidungsprüfung in `validate`.
- **Zielwerte für schwache Handys** sind ungeprüft, bis der PoC misst.

## 15. Dem Builder überlassen

Exakte Normalisierungsregeln und Synonymlisten; Prompt-Texte für die Datensatz-Erzeugung;
Format der Neo- bzw. Embedding-Datei; Bündelgrößen-Optimierung; CSS-Details innerhalb des
Hivora-Designs; Aufbau der Berichte; Makefile-Details; Wahl des Embedding-Basismodells für
Linkzuordnung und Variante 2.
