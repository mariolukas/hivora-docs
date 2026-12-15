# Website-Assistent für hivora.eu – Design

Stand: 15.12.2026 · Status: Entwurf, Freigabe durch Mario ausstehend
Bezug: Doku-Chatbot (`planung/2026-12-15-chatbot-design.md`, PoC-Ergebnis
`planung/2026-12-15-chatbot-poc-ergebnis.md`, Entscheidung (a) vom 15.12.2026)

## 1. Absicht

Anonyme Besucher von hivora.eu stellen immer wieder dieselben einfachen Fragen:
Was ist Hivora, was ist Hivora Sense, was kostet das, kann ich das selbst bauen?
Ein kleiner Assistent unten rechts soll diese Fragen sofort beantworten. Er soll
technische Fragen in die Dokumentation (docs.hivora.eu) lenken und alles Spezielle
an das Kontaktformular übergeben. Laufende Kosten soll er nicht verursachen: Er
rechnet wie der Doku-Chatbot vollständig im Browser.

## 2. Ziele, Nicht-Ziele, Anti-Ziele

**Ziele**
- Er beantwortet die einfachen Fragen aus den Website-FAQ wörtlich und richtig.
- Er erkennt technische Fragen und verlinkt auf die passende Stelle der Dokumentation.
- Spezielles und Unbekanntes leitet er erkennbar auf `/kontakt` weiter.
- Er kommt ohne Server, Konto und Cookies aus. Beim Seitenaufruf lädt nur ein
  kleiner Knopf.

**Nicht-Ziele (v1)**
- Eingeloggte Nutzer: Für sie erscheint der Assistent nicht.
- Andere Sprachen als Deutsch: Englisch kommt als Nächstes, FR/ES/IT später.
- Technische Antworten selbst geben: Die gibt die Dokumentation bzw. der Doku-Chatbot.
- Formular im Chat und Übergabe des Gesprächs an das Kontaktformular: v1 verlinkt
  nur.
- Gesprächsprotokolle oder Analytics der Fragen.

**Anti-Ziele (wäre ein Fehlschlag, auch wenn es technisch läuft)**
- Er erfindet Antworten oder nennt Preise und Zusagen, die nicht in den FAQ stehen.
- Er beantwortet eine Frage, die er nicht kennt, mit einer falschen FAQ, statt
  auf das Kontaktformular zu verweisen.
- Er lädt externe Ressourcen oder verschlechtert den Seitenaufbau der Startseite
  messbar.
- Der Inhalt läuft auseinander: Er nutzt keine zweite, von Hand gepflegte
  FAQ-Kopie.

## 3. Randbedingungen

- **Laufzeit:** nur im Browser, keine Anfragen außer an hivora.eu selbst, kein CDN.
- **Wissen:** Die Website-FAQ stammen aus den i18n-Dateien
  (`docker/hivora-frontend/src/i18n/locales/de.json`, Namensräume `landing`,
  `sense`, `hornetlog`, `cloud`, `pricing`, Schlüssel `faq<N>Q/A`; heute 49
  nummerierte Paare: 12 + 12 + 10 + 6 + 9). Dieselbe Quelle erzeugt schon
  `llms.txt` (`scripts/generate-llms.mjs`). Die Preis-Pilotfrage
  (`pricing.faqPilotQ/A`, nicht nummeriert) bleibt wie dort ausgenommen.
- **Technisches Wissen:** öffentlicher Auszug des Vaults, wie beim Doku-Chatbot
  (nur `freigabe: öffentlich`).
- **Antworten** sind nur wörtliche FAQ-Antworten. Der Browser liest den
  Antworttext zur Laufzeit per Schlüssel (`sense.faq3A` …) aus dem i18n-Bundle,
  das die Seite ohnehin geladen hat. So gibt es keine Kopie der Antworttexte in
  den Artefakten. Aus Vault-Einträgen kommen nur der Titel und der Link, nie ihr
  Text.
- **hivora-cloud-Regeln** (`AGENTS.md`, `dev_context/AGENT_START.md`): Arbeit als
  Working Package (WP) in `dev_context/working_packages/`; Tests im Docker-Container.
- **Sicherheitsrichtlinie:** nginx setzt nur `frame-ancestors 'none'`. Worker und
  `fetch` vom selben Ursprung sind erlaubt.
- **Sprache:** Nutzertexte Deutsch, du-Form (wie die Website-FAQ);
  „Dokumentation“, nie „Handbuch“.

## 4. Ansätze

| | Ansatz | Vorteil | Nachteil |
| --- | --- | --- | --- |
| **A** | **Gemeinsamer Kern, zwei Profile** (gewählt) | ein Code für Doku und Website; Verbesserungen aus Plan 2 kommen beiden zugute; Messung identisch | Der Kern muss vorher aus dem PoC herausgelöst werden; zwei Repos müssen zusammenspielen |
| B | Eigener Ableger in hivora-cloud | sofort unabhängig | zwei Codestände laufen auseinander (wie früher `llms.txt`) |
| C | Volltextsuche über die 50 FAQ + Stichwortregeln | 1–2 Tage | erkennt Unbekanntes praktisch nie (PoC: 0 %), also kaum Weiterleitung zum Kontakt und mehr falsche Antworten |

**Gewählt: A** (Mario, 15.12.2026).

## 5. Entscheidungen

1. **Zielgruppe:** nur anonyme Besucher. Der Knopf erscheint auf den öffentlichen
   Seiten (Routengruppe `LocalePublicRoute`: `/`, `/kontakt`, `/preise`,
   `/privacy`, `/impressum`), aber nicht für angemeldete Nutzer (Sitzung laut
   `useAuthStore`) und nicht im eingebetteten Partner-Widget.
   *Meine Annahme:* Auf `/kontakt` selbst erscheint er auch, dort aber ohne
   Kontakt-Verweis als Ausweg (der Besucher ist ja schon da).
2. **Sprache:** v1 nur Deutsch. Der Knopf erscheint nur, wenn die Seitensprache
   `de` ist. Englisch ist der nächste Schritt (eigener Gemma-Lauf und Testsatz).
3. **Drei Wege nach dem Erkennen:**
   - **FAQ** (sicher erkannt): wörtliche Antwort aus der FAQ.
   - **Technisch** (ein Vault-Eintrag oder Abschnitt der Dokumentation erkannt):
     kurzer fester Satz („Das ist eine technische Frage – dazu steht alles in der
     Dokumentation:“) plus Link mit dem Titel des Eintrags.
   - **Unbekannt oder speziell:** fester Satz plus Knopf „Zum Kontaktformular“ (`/kontakt`).
4. **Drei Sicherheitsstufen** wie beim Doku-Chatbot. Bei hoher Sicherheit kommt
   die Antwort direkt. Bei mittlerer Sicherheit fragt er „Meintest du …?“ und
   zeigt bis zu 3 Vorschläge, die FAQ und technische Ziele mischen dürfen. Bei
   niedriger Sicherheit folgt der Weg „Kontakt“.
5. **Erkenner:** derselbe Hybrid (logistische Regression + LDA-Embedding) wie im
   Doku-Chatbot, mit eigenem Training für das Website-Profil. Die Klassen sind:
   50 FAQ, ein Ziel je technischem Vault-Eintrag und `unbekannt`.
6. **Gemeinsamer Kern zuerst:** Normalisierung, Erkenner, Worker-Client und die
   Stufenlogik werden aus `chatbot/poc/src` und `chatbot/widget` in einen Kern
   gezogen, etwa `chatbot/core/`. Das ist ohnehin Empfehlung 1 des
   Abschluss-Reviews für Plan 2. Erst danach bauen Doku-Widget (Plan 2) und
   Website-Assistent darauf auf.
7. **Auslieferung nach hivora-cloud:** Die Pipeline in hivora-docs erzeugt die
   Artefakte des Website-Profils (Modell, Wissen, Stufen, Manifest mit
   Hash). Ein Skript im Frontend übernimmt sie versioniert nach
   `docker/hivora-frontend/public/assistent/<version>/`, und sie werden dort
   committet. Der gebaute Kern kommt als kleines eigenständiges Bundle mit; es
   gibt keine npm-Abhängigkeit zwischen den Repos.
8. **Einbindung im Frontend:** Eine kleine React-Komponente (Knopf) wird träge
   (`lazy`) geladen. Chatfenster, Worker und Modell lädt sie erst beim ersten Klick.
   Optik nach den Tokens des Frontends (shadcn/Tailwind, Amber), Dunkelmodus nach
   `theme-provider`.
9. **Datenschutz:**
   - Es gibt kein Cookie und keinen Speicher, der über das Chatfenster hinaus
     hält. Der Gesprächsverlauf liegt nur im Speicher; es gibt kein
     sessionStorage.
   - Matomo bekommt genau ein Ereignis, „Assistent geöffnet“, ohne Inhalt und
     ohne Weg, und nur wenn der Besucher Matomo zugestimmt hat. Das hat Mario am
     15.12.2026 so entschieden.
10. **Qualitätsziel** wie beim Doku-Chatbot nach der Gate-Entscheidung, gemessen auf
    einem eigenen Website-Testsatz (≥ 200 Fragen, davon ≥ 50 unbekannt/speziell
    und ≥ 40 technisch):
    - direkte FAQ-Antworten ≥ 90 % richtig;
    - ≥ 80 % der FAQ-Fragen geholfen (direkt oder per Vorschlag);
    - technische Fragen ≥ 80 % auf eine Dokumentationsseite gelenkt, falsche
      FAQ-Antwort ≤ 5 %;
    - unbekannte/spezielle Fragen ≥ 80 % zum Kontakt.

    Die Schwellen werden nur an der Kalibrierhälfte gesetzt. Die Messhälfte
    bleibt bis zum Endlauf ungesehen.

    **Bei einer Zielverfehlung** (Mario, 15.12.2026) geht der Assistent als
    gekennzeichnete **Beta** live, wenn die Sicherheitsziele halten: falsche
    direkte FAQ-Antworten ≤ 10 % der Direktantworten und unbekannte/spezielle
    Fragen ≥ 80 % zum Kontakt. Hält auch das nicht, folgt genau eine
    Verbesserungsrunde, danach entscheidet Mario neu. Die Komponente bekommt
    deshalb von Anfang an ein „Beta“-Kennzeichen, das per Konfiguration
    abschaltbar ist.
11. **Neu trainieren bei FAQ-Änderungen** (Mario, 15.12.2026): Claude auf Zuruf.
    - Das Manifest trägt einen Hash der FAQ-Paare (Schlüssel und Fragetext).
    - Ein Vitest im Frontend vergleicht ihn mit `de.json` und schlägt bei
      Abweichung fehl, mit dem Hinweis „Website-Assistent neu trainieren“.
    - Claude startet dann Gemma, Training und Messung auf R.A.L.F. und liefert
      neue Artefakte.
    - Ändert sich nur ein Antworttext, schlägt nichts fehl, weil der Text zur
      Laufzeit aus `de.json` kommt.
12. **Fehler- und Ladezustand (meine Entscheidung):**
    - Beim ersten Klick zeigt der Assistent „Ich lade kurz …“.
    - Lädt das Modell nicht (Worker-Fehler, Zeitüberschreitung nach 15 s),
      bleibt das Fenster nutzbar. Es zeigt dann einen festen Satz mit dem
      Knopf „Zum Kontaktformular“ und einem Link zur Dokumentation.
    - Beim nächsten Öffnen versucht er es erneut.
13. **„Anonym“ erkennen (meine Entscheidung):** Der Knopf erscheint erst, wenn
    der Start der Anmeldung (Refresh über das HttpOnly-Cookie) abgeschlossen ist
    und keine Sitzung besteht. So blitzt er bei eingeloggten Nutzern nicht auf.
    In der vorgerenderten HTML-Ausgabe (`scripts/prerender.mjs`) fehlt er. Das
    eingebettete Partner-Widget ist ein eigenes Bundle (`widget-entry.tsx`) und
    bindet die Komponente nicht ein.
14. **Sprache erkennen (meine Entscheidung):** Maßgeblich ist die Sprache, die
    `LocalePublicRoute` aus der URL setzt. Wechselt der Besucher die Sprache,
    verschwindet der Knopf und ein offenes Fenster schließt sich.
15. **Auslieferung der Dateien (meine Entscheidung):**
    - nginx bekommt für `/assistent/<version>/` eine eigene Location mit
      `Cache-Control: public, max-age=31536000, immutable`, weil die Versionen
      unveränderlich sind.
    - Im Repo liegt nur die aktuelle Version; die alte wird beim Übernehmen
      gelöscht.
    - Git LFS kommt nicht zum Einsatz, wie beim Doku-Chatbot.

## 6. Ablauf

```mermaid
flowchart LR
  FAQ[i18n de.json<br/>faq*Q/A] --> P[Pipeline hivora-docs<br/>Profil website]
  V[Vault-Auszug<br/>öffentlich] --> P
  P -->|Gemma auf R.A.L.F.| T[Trainingsfragen]
  T --> M[Hybrid-Modell + Stufen]
  M --> A[Artefakte + Manifest]
  A -->|Übernahme-Skript| F[hivora-frontend<br/>public/assistent/version]
  F --> B[Browser: Knopf → Worker → Antwort]
```

**Pipeline (Profil „website“):**
1. FAQ aus `de.json` lesen (gleiche Regel wie `generate-llms.mjs`). Der Pfad zum
   hivora-cloud-Checkout wird als Variable übergeben.
2. Technische Ziele aus dem Vault-Auszug: je Eintrag ein Ziel mit ID, Titel und
   Link in die Dokumentation. Ob Einträge später zu Gruppen je
   Dokumentationsseite zusammengefasst werden, entscheidet die Kalibrierung
   (§11). Solange der Doku-Chatbot noch keine echten Abschnittslinks hat, ist
   der Link eine Suche in der deutschen Dokumentation nach dem Titel
   (`https://docs.hivora.eu/de/latest/search.html?q=<Titel>`; die Form beim
   Bauen gegen die Live-Seite prüfen). Das wird in Plan 2 ersetzt.
3. Trainingsfragen mit Gemma: FAQ-Umformulierungen; technische Fragen (Doku-Training
   wiederverwenden, wo es passt); unbekannte/spezielle Fragen mit neutralem
   Prompt (Lehre aus dem PoC: keine Themenhinweise, Leak-Prüfung gegen den
   Testsatz).
4. Training, Kalibrierung und Export wie im PoC; Messung im Browser mit der vorhandenen
   Messseite.

## 7. Oberfläche

```
                                   ┌─────────────────────────────┐
                                   │ Hivora-Assistent       ✕    │
                                   │ Fragen zu Hivora & Sense    │
                                   ├─────────────────────────────┤
                                   │ Hallo! Frag mich z. B.:     │
                                   │ [Was ist Hivora Sense?]     │
                                   │ [Was kostet das?]           │
                                   │ [Kann ich ihn selbst bauen?]│
                                   │                             │
                                   │      Wie flashe ich die  ◀  │
                                   │      Firmware?              │
                                   │ ● ● ●                       │
                                   │ Das ist eine technische     │
                                   │ Frage – dazu steht alles in │
                                   │ der Dokumentation:          │
                                   │ → Firmware aktualisieren    │
                                   ├─────────────────────────────┤
                                   │ [Frag etwas …        ] [➤] │
                                   └─────────────────────────────┘
                                                          (🤖)
```

- Es gibt Tipp-Punkte und eine Denkzeit wie beim Doku-Widget.
- Der Hinweis im Kopf lautet „Automatischer Assistent – antwortet aus unseren FAQ“.
- Auf dem Handy öffnet sich der Assistent als Blatt über die volle Breite. Esc
  schließt ihn, und der Fokus wird gesteuert.

## 8. Test und Abnahme

- **Pipeline:** pytest in hivora-docs, darunter die FAQ-Extraktion. Die Prüfung
  vergleicht dabei gegen `generate-llms.mjs`, damit beide dieselben Paare liefern.
- **Kern und Komponente:** Vitest. Im Frontend laufen die Tests im
  Docker-Container, wie es `dev_context/testing/test-strategy.md` verlangt.
- **E2E (Playwright):**
  - Der Knopf erscheint anonym auf `/` und fehlt nach dem Login.
  - FAQ-Frage, technische Frage und Kontakt-Frage nehmen je ihren Weg.
  - Es gibt keine Anfrage an fremde Ursprünge.
  - Auf `/en` erscheint kein Knopf.
- **Messung:** Bericht wie der PoC-Bericht, mit Zahlen aus Dateien und Gate gegen
  die Ziele aus §5.10.

## 9. Aufwand (grob)

| Schritt | Personentage |
| --- | --- |
| Gemeinsamer Kern aus dem PoC herauslösen (auch für Plan 2) | 2–3 |
| Profil „website“ in der Pipeline, FAQ-Extraktion, Testsatz schreiben | 2–3 |
| Gemma-Lauf, Training, Messung, Bericht | 1–2 |
| Frontend-Komponente, Übernahme-Skript, E2E, WP-Dokument | 3–4 |
| **Summe** | **8–12** |

## 10. Risiken

- **50 FAQ sind wenig:** Viele einfache Fragen stehen vielleicht gar nicht in
  den FAQ. Dann landen sie zu Recht beim Kontakt, zeigen aber Lücken.
  Gegenmaßnahme: Die Kontakt-Fälle aus dem Testsatz werden als FAQ-Vorschläge
  an Mario gemeldet.
- **Mehrdeutigkeit FAQ ↔ technisch:** Zum Beispiel steht „Kann ich Hivora Sense
  selbst bauen?“ in den FAQ und in der Dokumentation. Regel: Gibt es eine FAQ,
  gewinnt sie. Im Testsatz zählen solche Paare über `auch_richtig`. Einen
  automatischen Zusatzlink zur Dokumentation unter FAQ-Antworten gibt es in v1
  nicht; heute enthält keine FAQ-Antwort einen Link.
- **Gleichzeitige Arbeit mit Plan 2** am Kern: Deshalb kommt der Kern zuerst
  und bekommt eine feste Schnittstelle.
- **Downloadgröße auf der Startseite:** Der Knopf wiegt nur ~2 KB, das Modell lädt
  erst beim Klick (~3 MB komprimiert, beim Website-Profil vermutlich weniger).

## 11. Zuständigkeit und Reihenfolge

- Claude baut den gemeinsamen Kern auf dem lokalen Branch `chatbot-poc`. Erstes
  Ergebnis ist die festgeschriebene Schnittstelle des Kerns. Doku-Widget (Plan 2)
  und Website-Assistent bauen erst danach darauf auf.
- `tools/llm.py` liegt nur in Marios Arbeitskopie. Für den Gemma-Lauf wird sie
  wie bisher bereitgelegt.
- Den Testsatz schreibt Claude. Die Fälle „unbekannt/speziell“ und die festen
  Sätze sieht Mario vor der Messung durch.
- Den hivora-cloud-Teil führt ein eigenes WP in `dev_context/working_packages/`.

## 12. Offen für den Bauenden

- Name und Ort des Kerns (`chatbot/core/`) und seine Build-Form (ESM-Bundle für
  das Doku-Widget, IIFE oder ESM für das Frontend).
- Die genaue Formulierung der festen Sätze, die Mario freigibt.
- Die technischen Ziele starten mit einem Ziel je Vault-Eintrag. Ob sie nach der
  Kalibrierung zu Gruppen je Dokumentationsseite zusammengefasst werden, bleibt
  offen.
