# Ergebnis Proof of Concept: Hivora-Assistent in der Dokumentation

Stand: 15.12.2026 · Branch `chatbot-poc` (lokal, nicht gepusht) · Grundlage:
`planung/2026-12-15-chatbot-design.md` §11 (Tor) und §5 Punkt 6 (Entscheidungsregel)

## Kurzfassung

- **Das Tor aus §11 ist nicht bestanden.** Keine Variante erreicht Top-1 ≥ 85 %. Die beste
  Variante, das **Hybrid-Modell** (Zeichen-n-Gramme plus Embedding mit kleinem
  Klassifikationskopf), kommt auf **69,6 %** Top-1 bei **83,3 %** richtig erkannten
  „unbekannt“-Fragen. Größe, drei Browser und +26,8 Punkte über MiniSearch erfüllt es. Die
  Latenz ist voraussichtlich erfüllt, unter Drosselung aber noch nicht belegt: Die
  4×-Drosselung erreichte die Worker nicht, und die Handy-Messung fehlt noch.
- Der Abstand zur 85-%-Marke ist kein Messrauschen. Das 95-%-Intervall für 39 von 56 reicht
  bis etwa 80 %.
- **Technisch ist der Nachweis erbracht.** Das Modell wird auf R.A.L.F. trainiert, als
  statische Dateien ausgeliefert und läuft im Browser ohne Backend, auf dem Desktop unter 1 ms je Frage, in
  Chromium, Firefox und WebKit. Der Dialog-YAML-Block übersteht `hivora-excerpt`
  byteidentisch.
- **Ausstehend:** der Lauf vom RTD-Branch-Build und die Messung auf dem Android-Handy. Beides
  wartet auf deine Freigabe zum Push.
- **Zusatzanalyse (offline, nicht Teil des Tors):** Mit den drei Stufen aus dem Design
  (direkt antworten / „Meintest du …?“ / „weiß ich nicht“) bekäme man auf dem Messteil
  folgendes Bild:
  - 70 % der bekannten Fragen werden direkt und richtig beantwortet, weitere 7 % über
    Vorschläge.
  - 2 % werden direkt falsch beantwortet.
  - Bei 21 % sagt der Bot „weiß ich nicht“, obwohl es eine Antwort gäbe.
  - Von den unbekannten Fragen werden 3 von 18 fälschlich direkt beantwortet.
- **Meine Empfehlung:** Option (a) mit einer kurzen Vorstufe. Du entscheidest neu, woran die
  erste Version gemessen wird; vorher wird der Testsatz vergrößert. Optionen und Kosten stehen
  am Ende.

## 1. Was gemessen wurde

- **Testsatz:** 172 handgeschriebene Fragen in `chatbot/data/test/fragen.de.jsonl`. Sie sind
  stabil per Hash in zwei Hälften geteilt (`pipeline/testset.py`; mit Hälfte exportiert in
  `chatbot/poc/public/artefakte/test.de.json`):
  - Kalibrierung: 90 Fragen, davon 72 bekannt und 18 unbekannt, dazu 5 Folgefragen.
  - Messung: 74 Fragen, davon **56 bekannt und 18 unbekannt**, dazu 3 Folgefragen.
  - Folgefragen zählen nicht zum Tor, weil der PoC keinen Gesprächskontext hat.
- **Schwelle:** Die Testseite kalibriert sie je Variante auf der Kalibrierhälfte und misst
  dann auf der Messhälfte. Als Treffer zählt eine Frage, wenn die beste ID stimmt **und** ihr
  Score über der Schwelle liegt. Eine unbekannte Frage ist richtig erkannt, wenn nichts über
  der Schwelle liegt oder die Klasse `unbekannt` gewinnt.
- **Varianten:**
  - MiniSearch: Textsuche, die Messlatte.
  - NLP.js Neo.
  - Statische Embeddings (Model2Vec, `gbert-large-paraphrase-cosine`).
  - Hybrid, erst in Runde 2 dazugekommen. Es ist die Embedding-Variante mit
    „Klassifikationskopf“ aus Design §9.1 Punkt 2. Es nutzt dieselben `emb/*`-Dateien plus
    eine logistische Regression über Zeichen-n-Gramme.
- **Kleine Stichprobe.** 56 bekannte Fragen heißen: eine Frage entspricht 1,8 Punkten. Das
  95-%-Intervall liegt bei etwa ±12 Punkten, bei den 18 unbekannten Fragen bei etwa
  ±17 Punkten.
  - Die Intervalle sind Wilson-Intervalle, von mir aus den Zählungen in den Ergebnisdateien
    berechnet.
  - Unterschiede von wenigen Punkten zwischen Varianten sind deshalb nicht belastbar.

## 2. Verlauf: drei Durchläufe

Es gab drei Durchläufe. Alle drei sind aufbewahrt.

1. **Runde 1** (Task 7): Trainingsdaten von Gemma auf R.A.L.F., 3038 Zeilen. Viele davon
   waren nur im Kontext verständlich, etwa „Was kann ich da sehen?“. Alle Varianten lagen weit
   unter dem Ziel.
2. **Runde 2, verworfen:**
   - Die Daten wurden strenger erzeugt: Jede Frage steht für sich und nennt das Gerät. Dazu kam
     die Hybrid-Variante.
   - **Im Review fiel eine Verunreinigung auf.** Der Prompt für die Negativbeispiele nannte
     Themen wie Sprachen, Zubehörpreise und Datenexport. Genau diese Themen haben auch die
     unbekannten Testfragen. Dadurch kamen fast wörtliche Umschreibungen von Testfragen als
     `unbekannt` ins Training, und die „unbekannt“-Rate war geschönt.
   - Diese Ergebnisse sind verworfen und nur zur Transparenz aufbewahrt.
3. **Endstand:**
   - Die Negativbeispiele wurden mit einem neutralen Prompt ohne Themenliste neu erzeugt.
   - Zwei zusätzliche Leck-Prüfungen gegen den Testsatz kamen dazu: Wortüberlappung sowie
     Satzähnlichkeit ≥ 0,80, die 6 Zeilen verworfen hat.
   - Die Hybrid-Konfiguration blieb eingefroren und wurde einmal neu trainiert und gemessen.

Messhälfte, Chromium (Genauigkeit in allen Browsern identisch):

| Variante | Runde 1 Top-1 / Top-3 / unb. / Schwelle | Runde 2 verworfen | **Endstand** |
| --- | --- | --- | --- |
| MiniSearch | 42,9 / 60,7 / 0,0 / 0,50 | 42,9 / 60,7 / 0,0 / 0,50 | **42,9 / 60,7 / 0,0 / 0,50** |
| Neo | 23,2 / 25,0 / 72,2 / 0,94 | 41,1 / 50,0 / 72,2 / 0,88 | **46,4 / 55,4 / 72,2 / 0,76** |
| Embedding | 23,2 / 30,4 / 77,8 / 0,75 | 32,1 / 32,1 / 100,0 / 0,75 | **53,6 / 62,5 / 88,9 / 0,67** |
| Hybrid | – | 71,4 / 73,2 / 88,9 / 0,39 | **69,6 / 75,0 / 83,3 / 0,38** |

Quelle: `chatbot/poc/ergebnisse/runde1/chromium.json`,
`chatbot/poc/ergebnisse/runde2-verworfen/chromium.json`, `chatbot/poc/ergebnisse/chromium.json`
(Felder `top1`, `top3`, `unbekanntRichtig`, `schwelle`).

**Vorbehalte, ehrlich benannt:**

- **Auswahlverzerrung.** Für Runde 2 wurden etwa 40 Konfigurationen auf denselben
  90 Kalibrierfragen verglichen, unter anderem Datensätze, n-Gramme, Gewichte und Dimensionen.
  Die gewählte Konfiguration ist auf diesen 90 Fragen also optimistisch ausgewählt.
- **Die Messhälfte wurde dreimal angesehen.** Runde 1, die verworfene Runde 2 und der
  Endstand wurden alle auf derselben Messhälfte gemessen (`messungN` 74 in
  `runde1/chromium.json` und `runde2-verworfen/chromium.json`). Runde 2 zeigte dort bereits
  71,4 % für das Hybrid. Das endgültige Hybrid wurde also entworfen, nachdem Messergebnisse
  bekannt waren. Dass die Konfiguration danach eingefroren und nicht mehr auf der Messhälfte
  ausgewählt wurde, hebt diese Vorbelastung nicht auf. Die Messzahlen sind deshalb eher
  etwas zu günstig als zu streng.
- **Kalibrier- und Messwerte im Vergleich.** Bei Top-1 liegen sie nahe beieinander (0,708
  gegenüber 0,696). Bei „unbekannt“ fällt der Wert aber von 100 % auf der Kalibrierhälfte auf
  83,3 % auf der Messhälfte. Die Schwelle ist also auf der Kalibrierhälfte zu günstig
  ausgefallen. Für Überanpassung bei der Rangfolge spricht das wenig; bei der Trennung von
  „unbekannt“ ist sie wahrscheinlich.
- **Die Bereinigung hat Punkte gekostet.** Sie kostete das Hybrid 5,6 Punkte bei „unbekannt“
  und 1,8 Punkte bei Top-1. Auch nach der Bereinigung liegen manche Negativbeispiele
  thematisch nahe an Testfragen. Der höchste behaltene Kosinus ist 0,78, gegen eine bekannte
  Frage (WLAN); gegen eine unbekannte Testfrage sind es 0,74 (0,7365). Die Liste steht in
  `chatbot/data/train/leakcheck.json`.
- **Die Embedding-Variante springt stark, auf 53,6 %.** Das liegt vor allem an ihrer neu
  kalibrierten, niedrigeren Schwelle (0,75 → 0,67). Es ist also ebenso Kalibrierrauschen wie
  ein Modellfortschritt.

## 3. Endstand je Variante und Browser

Messhälfte, n = 74 (56 bekannt / 18 unbekannt). Folgefragen n = 3.

| Browser | Variante | Top-1 | Top-3 | unb. | Schwelle | Laden ms | Bytes (roh) | Median / p95 ms | Folgefr. |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Chromium 4× | MiniSearch | 42,9 | 60,7 | 0,0 | 0,50 | 28 | 60 688 | 0,17 / 0,30 | 33 % |
| Chromium 4× | Neo | 46,4 | 55,4 | 72,2 | 0,76 | 21 | 484 850 | 0,02 / 0,03 | 33 % |
| Chromium 4× | Embedding | 53,6 | 62,5 | 88,9 | 0,67 | 20 | 4 133 049 | 0,38 / 0,40 | 0 % |
| Chromium 4× | Hybrid | 69,6 | 75,0 | 83,3 | 0,38 | 24 | 5 758 109 | 0,04 / 0,06 | 0 % |
| Chromium | MiniSearch | 42,9 | 60,7 | 0,0 | 0,50 | 9 | 60 688 | 0,17 / 0,29 | 33 % |
| Chromium | Neo | 46,4 | 55,4 | 72,2 | 0,76 | 18 | 484 850 | 0,02 / 0,04 | 33 % |
| Chromium | Embedding | 53,6 | 62,5 | 88,9 | 0,67 | 18 | 4 133 049 | 0,37 / 0,38 | 0 % |
| Chromium | Hybrid | 69,6 | 75,0 | 83,3 | 0,38 | 21 | 5 758 109 | 0,04 / 0,06 | 0 % |
| Firefox | MiniSearch | 42,9 | 60,7 | 0,0 | 0,50 | 38 | 60 688 | 0,30 / 0,40 | 33 % |
| Firefox | Neo | 46,4 | 55,4 | 72,2 | 0,76 | 28 | 484 850 | 0,10 / 0,10 | 33 % |
| Firefox | Embedding | 53,6 | 62,5 | 88,9 | 0,67 | 19 | 4 133 049 | 0,40 / 0,50 | 0 % |
| Firefox | Hybrid | 69,6 | 75,0 | 83,3 | 0,38 | 21 | 5 758 109 | 0,00 / 0,10 | 0 % |
| WebKit | MiniSearch | 42,9 | 60,7 | 0,0 | 0,50 | 17 | 60 688 | 0,20 / 0,30 | 33 % |
| WebKit | Neo | 46,4 | 55,4 | 72,2 | 0,76 | 22 | 484 850 | 0,00 / 0,10 | 33 % |
| WebKit | Embedding | 53,6 | 62,5 | 88,9 | 0,67 | 16 | 4 133 049 | 0,30 / 0,40 | 0 % |
| WebKit | Hybrid | 69,6 | 75,0 | 83,3 | 0,38 | 18 | 5 758 109 | 0,00 / 0,10 | 0 % |

Quelle: `chatbot/poc/ergebnisse/{chromium,chromium-unthrottled,firefox,webkit}.json`.

Hinweise zu den Spalten:

- „Chromium 4×“ = Projekt `chromium` mit `cpuDrosselung: 4`; „Chromium“ = `chromium-unthrottled`.
- Bytes sind die dekodierten Größen vom lokalen Server, also ohne Kompression.
- Zeiten sind der Mittelwert aus 10 Wiederholungen je Frage. Die Timer in Firefox und WebKit
  sind nur auf 0,1 ms genau.
- **Speicher wurde nicht gemessen.** Dafür bräuchte die Seite Cross-Origin-Isolation; das Feld
  `speicherMB` fehlt in allen Dateien.

Komprimierte Größen, die für das Tor zählen:

| Was | gzip-Bytes | Quelle |
| --- | --- | --- |
| Neo-Modell `model.neo.de.json` | 137 859 | `chatbot/poc/public/artefakte/manifest.json` |
| Neo-Worker `worker-neo.js` | 68 051 | `gzip -9c chatbot/poc/public/worker-neo.js \| wc -c` |
| **Neo gesamt** (Modell + Worker + `knowledge.de.json` 17 137) | **223 047** | Summe der Zeilen |
| `emb/*` (Tokenizer, Vokabular, Trainingsvektoren) | 2 580 981 | `manifest.json`, Summe `emb/*` |
| `hybrid/*` | 443 113 | `manifest.json` |
| Hybrid-Worker `worker-hybrid.js` | 13 502 | `gzip -9c …/worker-hybrid.js \| wc -c` |
| **Hybrid gesamt** (emb + hybrid + Worker + Wissen) | **3 054 733** | Summe der Zeilen |

## 4. Abgleich mit dem Tor (§11 und §9.5)

| Schwelle | MiniSearch | Neo | Embedding | Hybrid |
| --- | --- | --- | --- | --- |
| Top-1 ≥ 85 % | ✗ 42,9 | ✗ 46,4 | ✗ 53,6 | ✗ **69,6** |
| „unbekannt“ ≥ 80 % | ✗ 0,0 | ✗ 72,2 | ✓ 88,9 | ✓ 83,3 |
| ≥ 10 Punkte über MiniSearch (Top-1) | – | ✗ +3,6 | ✓ +10,7 | ✓ +26,8 |
| Median < 50 ms bei 4× Drosselung | (✓) 0,17 | (✓) 0,02 | (✓) 0,38 | (✓) 0,04 |
| Neo < 500 KB komprimiert | – | ✓ 223 KB | – | – |
| Embeddings < 15 MB gzip | – | – | ✓ 2,6 MB | ✓ 3,1 MB |
| Läuft in Chromium, Firefox, WebKit | ✓ | ✓ | ✓ | ✓ |
| Läuft vom RTD-Branch-Build | ausstehend | ausstehend | ausstehend | ausstehend |
| Schwaches Android-Handy | ausstehend | ausstehend | ausstehend | ausstehend |
| **Tor bestanden** | nein | nein | nein | nein |

Quelle: Abschnitt 3 (gleiche Dateien).

**Zur Latenz.** Die 4×-Drosselung von Chromium (CDP) erreicht die Web Worker nicht. Chrome
lehnt `Emulation.setCPUThrottlingRate` für Worker ab (`drosselungArbeiter: false` in
`chatbot/poc/ergebnisse/chromium.json`). Die Worker-Zeiten von „Chromium 4×“ sind deshalb
ungedrosselt.

„(✓)“ heißt deshalb: voraussichtlich erfüllt, unter Drosselung noch nicht belegt. Ich halte
das Tor für voraussichtlich eingehalten, aus zwei Gründen:

- **Der Abstand ist groß.** Die langsamste Variante braucht 0,4 ms, das Hybrid 0,04 ms. Selbst
  ein 20- bis 100-mal langsameres Gerät bliebe unter 50 ms.
- **Der Beleg auf echter Hardware folgt.** Die Handy-Messung soll ihn liefern.

## 5. Handy-Messung – ausstehend

Diese Messung fehlt noch. Sie braucht den Push von `chatbot-poc` und den RTD-Branch-Build
(Task 9, Schritt 4). Gemessen wird dann auf einem schwachen Android-Handy (Task 9, Schritt 5).
Die Werte kommen aus `chatbot/poc/ergebnisse/handy.json` (Felder wie oben, dazu
`userAgent`). **Bis dahin stehen hier bewusst keine Zahlen.**

| Gerät / Browser | Variante | Laden ms | Median / p95 ms | Top-1 / unb. (Kontrolle: muss gleich sein) |
| --- | --- | --- | --- | --- |
| _ausstehend_ | MiniSearch | | | |
| _ausstehend_ | Neo | | | |
| _ausstehend_ | Embedding | | | |
| _ausstehend_ | Hybrid | | | |

Ebenfalls ausstehend ist der **RTD-Lauf**. Gemessen wird die Testseite unter
`…/_static/chatbot-poc/` auf dem Branch-Build, mit `POC_URL`, ohne Fremd-Anfragen.
- Lokal gegen den fertigen Sphinx-Build lief sie bereits: Build ohne Warnungen, 16 von
  16 Playwright-Tests grün (4 Browser-Projekte mit je 3 Dialog-Tests und 1 PoC-Lauf aus
  `chatbot/poc/e2e/`, per `POC_URL` gegen `docs/_build/html/_static/chatbot-poc/`).
- Die Ergebnisse vom RTD-Build kommen nach `chatbot/poc/ergebnisse/rtd-*.json`.

## 6. Die zehn häufigsten Verwechslungen (Hybrid, Messhälfte)

Insgesamt hat das Hybrid 23 Fehler, davon 3 Folgefragen. Die 20 übrigen teilen sich so auf:

- **8×:** Die richtige ID steht oben, aber ihr Score liegt unter der Schwelle von 0,38. Das
  ist keine Verwechslung, sondern fehlende Sicherheit. Beispiele: „pasword vergesen was nun“
  0,25, „Mein Vater hat kein Smartphone …“ 0,25.
- **4×:** Eine bekannte Frage landet in der Klasse `unbekannt`.
- **5×:** Ein falscher Eintrag steht oben.
- **3×:** Eine unbekannte Frage wird beantwortet.

Die zehn echten Verwechslungen mit dem höchsten Score:

| # | Frage (gekürzt) | Erwartet | Erkannt (Score) |
| --- | --- | --- | --- |
| 1 | „Mein Topf steht im Wald im Schatten und schläft schon am Nachmittag ein …“ | faq/meine-powerbank-schaltet-sich-nachts-ab-was-tun | unbekannt (0,60) |
| 2 | „wespn werden als asiatische horniss erkant, welche einstelung hilft“ | faq/der-locktopf-erkennt-wespen-… | problem/wespen-oder-europaeische-hornissen-… (0,53) |
| 3 | „Wie weit reicht das Bluetooth vom Topf …?“ | unbekannt | faq/wie-funktioniert-die-uebernahme-der-daten-mit-der-app (0,43) |
| 4 | „kann man in hornetlog die schrift größer machen …“ | unbekannt | problem/unscharfe-bilder-… (0,42) |
| 5 | „Wie bring ich den Topf in mein WLAN daheim?“ | faq/wie-richte-ich-das-wlan-des-locktopfs-ein | unbekannt (0,41) |
| 6 | „Hält das Gehäuse einen richtigen Platzregen aus?“ | unbekannt | faq/aus-welchem-material-drucke-ich-die-teile (0,39) |
| 7 | „… Bastelanleitung mit Stückliste und den STL-Dateien?“ | faq/wo-finde-ich-die-aufbauanleitung | faq/ist-hivora-sense-open-source (0,33) |
| 8 | „… Kamerasystem für den Lockstoffbehälter komplett kaufen …“ | faq/kann-ich-hivora-sense-fertig-kaufen | unbekannt (0,30) |
| 9 | „Was passiert, wenn die Micro-SD voll ist? …“ | faq/welche-sd-karte-brauche-ich | unbekannt (0,19) |
| 10 | „Kann ich mir einen Bereich um meine Bienenstände einrichten …“ | faq/was-sind-beobachtungszonen | faq/wo-stelle-ich-den-locktopf-ein (0,18) |

Quelle: `chatbot/poc/ergebnisse/chromium.json`, `varianten.hybrid.fehler` (in Firefox und
WebKit identisch: je 23 Einträge).

Was die Verwechslungen zeigen:

- **Die Klasse `unbekannt` zieht bekannte Fragen an** (Zeilen 1, 5, 8, 9). Die
  Negativbeispiele liegen thematisch zu nah an echten Einträgen. „Wie bring ich den Topf in
  mein WLAN?“ darf nicht als unbekannt enden.
- **Inhaltliche Doppelungen im Vault:** Zeile 2 trifft das passende `problem` statt des
  gleichwertigen `faq`. Hier fehlt das Paar in `auch_richtig`, oder die beiden Einträge
  gehören im Vault zusammengelegt.
- **Unbekannte Fragen mit Hivora-Bezug** (Zeilen 3, 4, 6) bekommen den thematisch nächsten
  Eintrag. Das ist das gefährlichste Fehlerbild: Der Bot gibt eine geprüfte, aber unpassende
  Antwort.

**YAML-Durchlauf (Task 8): bestanden.** Der YAML-Block der Dialogseite bleibt nach
`hivora-excerpt` byteidentisch, und die ausgelesenen Schritte sind vorher und nachher gleich.
Das gilt für die Beispielseite und für den echten Entwurf „Locktopf offline“.
Quelle: `chatbot/tests/test_dialogs.py::test_excerpt_keeps_yaml_block`, grün für beide Fälle
(`[fixture]` und `[vault-draft]`); hivora-agentur braucht keine Änderung. Der Auszug verwirft nur das
Frontmatter-Feld `grundlage:`, das Dialoge nicht brauchen.

## 7. Zusatzanalyse: dreistufige Antwort (offline, nicht Teil des Tors)

Das Design sieht Stufen vor (§6.2, §9.2):

- **direkt antworten:** Score ≥ oberer Schwelle;
- **„Meintest du …?“:** die ersten drei Einträge als Vorschläge, wenn der Score zwischen
  unterer und oberer Schwelle liegt;
- **„weiß ich nicht“:** darunter, oder wenn `unbekannt` gewinnt.

Die Simulation läuft für das Hybrid mit dem Python-Pfad, der nachweislich dieselben Scores
liefert wie der Browser:

- Paritätstest auf den ausgelieferten Dateien: Abweichung < 1e-8.
- Die bekannten Browser-Werte (0,38 / 69,6 / 75,0 / 83,3) reproduziert er exakt.

**Die Regel wurde vor dem Blick auf die Messhälfte festgelegt, nur auf der Kalibrierhälfte:**

- **obere Schwelle** = die vorhandene kalibrierte Schwelle (`evaluate.kalibriere`), also
  **0,38**;
- **untere Schwelle** = der kleinste Wert, bei dem auf der Kalibrierhälfte noch mindestens
  80 % der unbekannten Fragen in „weiß ich nicht“ landen. Das ergibt **0,23**. So wird das
  Vorschlagsband so breit wie möglich, ohne die 80-%-Marke für „unbekannt“ zu reißen.
  - Das Beispiel im Auftrag sprach vom „höchsten Wert“. Ich habe den kleinsten genommen, weil
    nur er das Band maximal breit macht; ein höherer Wert ist nur strenger.
  - **Die untere Schwelle ist wacklig.** Sie hängt an 18 unbekannten Kalibrierfragen; eine
    einzige Frage mehr oder weniger über der Grenze verschiebt sie deutlich.

| Messhälfte | Anteil | Anzahl |
| --- | --- | --- |
| Bekannte Fragen (n = 56): direkt und richtig | 69,6 % | 39 |
| richtiger Eintrag unter den Vorschlägen | 7,1 % | 4 |
| Vorschläge ohne den richtigen Eintrag | 0,0 % | 0 |
| direkt **falsch** beantwortet | 1,8 % | 1 |
| „weiß ich nicht“, obwohl es eine Antwort gibt | 21,4 % | 12 |
| **geholfen (direkt + Vorschlag)** | **76,8 %** | 43 |
| Unbekannte Fragen (n = 18): „weiß ich nicht“ (richtig) | 83,3 % | 15 |
| bekamen Vorschläge | 0,0 % | 0 |
| direkt **falsch** beantwortet | 16,7 % | 3 |
| Direkte Antworten insgesamt richtig | 39 von 43 = 90,7 % | |

Zum Vergleich auf der Kalibrierhälfte (in der Stichprobe, auf der die Schwellen gewählt
wurden, also optimistisch):

- bekannte Fragen: 70,8 % direkt richtig, 13,9 % über Vorschläge;
- unbekannte Fragen: 83,3 % richtig, 16,7 % bekamen Vorschläge, 0 direkt.

Weitere Kennzahlen aus derselben Datei:

- **Rangfolge ohne Schwelle:** Auf der Messhälfte steht bei 47 von 56 bekannten Fragen
  (83,9 %) der richtige Eintrag ganz oben, bei 53 von 56 (94,6 %) unter den ersten drei. Von
  den 12 „weiß ich nicht“-Fällen hätten 5 oben und 9 unter den ersten drei richtig gelegen,
  allerdings mit Scores unter 0,23.
- **Sensitivität, nachträglich ausgewertet:** Mit 0,23 als einziger Schwelle, also
  zweistufig, kalibriert als „möglichst viele direkte Antworten bei unbekannt ≥ 80 %“, käme
  die Messhälfte auf **75,0 %** Top-1 (42 von 56). Davon wären 2 direkt falsch, und
  „unbekannt“ läge unverändert bei 83,3 %.

Quelle: `chatbot/poc/ergebnisse/offline/stufen-hybrid.json`, erzeugt mit
`.venv/bin/python -m pipeline.stufen poc/public/artefakte/test.de.json poc/public/artefakte poc/ergebnisse/offline/stufen-hybrid.json`
(Skript `chatbot/pipeline/stufen.py`, Test `chatbot/tests/test_stufen.py`). Felder:
`messung`, `kalibrierung`, `bekannt_roh`, `messung_nur_tief`. Prozente sind aus den Anzahlen
gerechnet.

**Lesart:**

- **Die Stufen helfen wenig.** Das Vorschlagsband bringt auf der Messhälfte nur
  +7 Punkte. Die meisten verfehlten bekannten Fragen haben Scores unter 0,23, also im
  selben Bereich wie unbekannte Fragen.
- **Der Engpass ist die Trennung zwischen „bekannt, aber unsicher“ und „unbekannt“.** Die
  Rangfolge selbst ist es weniger.
- **Was die Stufen schaffen:** Falsche direkte Antworten bei bekannten Fragen sind selten
  (1 von 56).
- **Offenes Problem:** Die drei falsch beantworteten unbekannten Fragen haben alle Scores
  ≥ 0,38. Keine Schwelle fängt sie ab, ohne viele richtige Antworten zu opfern.

## 8. Empfehlung und Entscheidung

### Die Regel aus §5 Punkt 6, wörtlich angewendet

- Keine Variante besteht alle Schwellen. Nach §11 gilt: „Ergebnis mit Mario besprechen, bevor
  weitergebaut wird.“
- Die Technikwahl lässt sich trotzdem treffen. Zwischen Neo (46,4 %) und der Embedding-Familie
  liegt **kein Gleichstand**:
  - Embedding 53,6 % und Hybrid 69,6 %;
  - Hybrid vor Neo: 23 Punkte, weit außerhalb des Rauschens.
- Die Regel „bei Gleichstand Neo“ greift also nicht. **Falls weitergebaut wird, dann mit dem
  Hybrid.**

### Meine Empfehlung

Ich empfehle **(a)**, mit einer kurzen Vorstufe aus (d).

- **Weiter mit dem Hybrid und den drei Stufen.** Dazu legst du das Qualitätsziel neu und
  ausdrücklich fest, und zwar in Größen, die zur Oberfläche passen. Zum Beispiel:
  - direkte Antworten zu ≥ 90 % richtig;
  - ≥ 80 % der bekannten Fragen werden geholfen;
  - „unbekannt“ ≥ 80 %.
- **Bevor Plan 2 startet,** wird der Testsatz deutlich vergrößert, auf mindestens 300 Fragen
  mit mindestens 60 unbekannten.
- **Der Start geschieht als gekennzeichnete Beta.**

Warum:

- Der technische Teil ist weitgehend gelöst. Größe, Browser und lokale Auslieferung funktionieren; Tempo auf schwacher Hardware und der RTD-Lauf sind noch zu belegen.
- Die Qualität ist nah genug, um nützlich zu sein: 77 % geholfen und 91 % richtige direkte
  Antworten.
- Die Schwächen sind benennbar und angehbar. Es ist kein Grundsatzproblem.

Das Risiko liegt woanders:

- Ein neues Ziel nach den Messwerten zu setzen, ist ein Verschieben der Torpfosten. Das muss
  deine bewusste Entscheidung sein, nicht meine.
- Mit 18 unbekannten Testfragen ist die wichtigste Zahl, wie oft der Bot bei Unbekanntem
  danebenliegt, nur auf ±17 Punkte bekannt.

### Optionen

| Option | Inhalt | Kosten | Risiko |
| --- | --- | --- | --- |
| **(a) Weiter mit Hybrid + drei Stufen** | Plan 2 (Phasen 1–5) mit neu festgelegtem Qualitätsziel; Pilot als Beta, Daumen hoch/runter lokal mitzählen | 17–25 PT laut Design §13 (Phasen 1–5); dazu ~1 PT größerer Testsatz | Jede ~6. unbekannte Frage mit Hivora-Bezug bekommt eine falsche, aber geprüfte Antwort; jede ~5. bekannte Frage endet mit „weiß ich nicht“ |
| **(b) Nur Textsuche als v1** | MiniSearch über Einträge und Abschnitte, als Suchergebnisliste statt Chat | ca. 3–5 PT (meine Schätzung: Widget schlank, keine Pipeline für Training) | 42,9 % Top-1 und **0 %** „unbekannt“: Sie liefert immer etwas. Als Chat wirkt das falsch. Gegenüber der vorhandenen Sphinx-Suche bringt sie wenig, nur die Vault-Einträge kommen dazu |
| **(c) Pausieren** | Branch bleibt lokal, nichts geht live | 0 | Trainingsdaten hängen an Eintrags-IDs und veralten mit dem Vault; ein Neustart braucht mindestens neue Daten |
| **(d) Noch eine Verbesserungsrunde** | gezielte Hebel, s. u., dann neue Messung | 1–3 PT je Hebel | Wieder Auswahl auf kleiner Stichprobe; Ausgang offen. 85 % Top-1 bei ≥ 80 % unbekannt halte ich ohne die beiden ersten Hebel für unwahrscheinlich |

Hebel für (d), sortiert nach meiner Einschätzung der Wirkung auf Top-1:

1. **Fragen nah an echten Nutzerfragen.**
   - Die stärksten Fehler betreffen Umgangssprache und Tippfehler, etwa „kwellcode vom kamera
     topf“ oder „wie kom ich in die einstelungen“. Dazu kommen Fragen, die das Problem
     beschreiben statt es zu benennen, etwa „schläft am Nachmittag ein“ für die Powerbank.
   - Beste Quelle wären echte Support-Mails und Forenbeiträge, umformuliert. Wörtliche
     Übernahme ginge nicht: `train.de.json` wird ausgeliefert und ist öffentlich.
2. **Die Klasse `unbekannt` entschärfen.** Weniger oder fernere Negativbeispiele, oder
   `unbekannt` nur über Schwelle und Abstand zum Zweitplatzierten entscheiden. Damit wären 4
   von 20 Fehlern direkt adressiert. Dazu käme die Kalibrierung „Top-1 maximieren bei
   unbekannt ≥ 80 %“; die Sensitivität oben zeigt dafür etwa +5 Punkte.
3. **Größerer Testsatz**, vor allem mehr unbekannte Fragen. Das erhöht die Trefferquote
   nicht, macht aber Schwelle und Entscheidung belastbar.
4. **Doppelte Einträge im Vault** zusammenlegen oder als `auch_richtig` markieren, zum
   Beispiel Wespen-FAQ und Wespen-Problem.
5. **Größeres Embedding-Modell** oder ein **echter Satz-Encoder über ONNX** (Transformers.js).
   - Das versteht Bedeutung statt Wortbestandteilen und würde bei Umschreibungen am meisten
     bringen.
   - Gängige kleine mehrsprachige Encoder liegen aber auch quantisiert nach meiner Kenntnis
     über 15 MB gzip. Unter dem Limit bliebe nur ein stark verkleinertes Modell, und ob das
     reicht, müsste erst gemessen werden.
   - Das ist der teuerste Hebel und der mit dem größten Risiko.

### Offene Punkte für dich, unabhängig von der Entscheidung

- **Push und RTD.** Der Push von `chatbot-poc` ist freizugeben. Danach kommen der
  RTD-Branch-Build (Task 9, Schritt 4) und die Handy-Messung (Schritt 5), die Abschnitt 5
  füllt.
- **Dialogseite freigeben:** `04-Anleitungen/dialog-locktopf-offline.md` steht auf
  `freigabe: intern` (Entwurf). Dazu gehört:
  - Den Typ `Dialog` ins Vault-Schema aufnehmen (`Hivora/CLAUDE.md` kennt in
    `04-Anleitungen/` nur Anleitung und Playbook).
  - `index.md` und `log.md` im Vault nachziehen.
  - Bei der Freigabe muss der `sources:`-Block der Seite vom Auszug entfernt werden. Die
    Prüfung im Export fängt ihn sonst ab.
- **Schritt „Wo fehlt dir dein Locktopf?“ bestätigen.** Er führt in den App-Zweig und ist
  eine eigene Ergänzung, nicht aus dem Playbook. Bitte bestätige, dass er in den Dialog
  „offline“ gehört.
- **Zwei Prüfungen des Playbooks sind nicht abgedeckt**, „Schnelltest“ und
  „LED/Startfehler“. Dafür fehlen Einträge, weil die Art `anleitung` noch nicht gebaut ist.
- **Offene Probleme** (Stand ≠ gelöst) zeigt die PoC-Seite noch roh. Die Darstellung „bekannt,
  das Hivora-Team ist dran“ (§7.2) kommt erst im Widget.
- **Zurückgestellte Kleinigkeiten, die du kennen solltest:**
  - **Hart codierte Schwelle:** `HYBRID_SCHWELLE` 0,38 steht fest in `dialogseite.ts`.
  - **Dialogschritt:** Im Schritt „Strom“ fehlt die Option „Weiß ich nicht“.
  - **Neo-Modell:** Es ist verlustbehaftet verkleinert (Gewichte < 0,75 genullt).
  - **Fremd-Anfragen:** Die Prüfung auf Anfragen an fremde Herkünfte sieht in Firefox und
    WebKit keine Worker-Anfragen.
  - **Ergebnisdateien:** Der normale Playwright-Lauf überschreibt `poc/ergebnisse/*.json`.
  - **Toolchain:** Auf R.A.L.F. fehlt scikit-learn; der Hybrid-Export lief auf dem Mac.
  - **`tools/llm.py`:** Die Datei liegt nur untracked im Haupt-Checkout und muss auf `main`
    landen, bevor die Pipeline anderswo läuft.
  - **Wissenslücke:** `problem/lockstoff-becher…` hat ein Symptom, aber keine Lösung.
  - **„Gelöst“-Regel:** Einträge mit Stand „Im gemeldeten Fall gelöst“ gelten als offen.
  - **Folgefragen:** Sie sind ohne Gesprächskontext ungelöst (Hybrid 0 von 3) und erst in
    Plan 2 messbar.
