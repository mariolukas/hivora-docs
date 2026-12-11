---
produkt: cloud
thema: Meldeformulare
gilt_fuer: "Hivora Cloud 1.80.1"
zusammenfassung: "Wie binde ich ein Meldeformular der Hivora Cloud in die Webseite unseres Vereins ein?"
stand: "2026-12-11"
---

# Ein Meldeformular der Hivora Cloud auf der Vereinswebseite einbinden

Ein Meldeformular aus der Hivora Cloud erscheint auf der Webseite deines Vereins,
wenn du ein kurzes Code-Stück (den Einbettungsschnipsel) in die Seite
einfügen. Das Formular lädt seine Einstellungen dann direkt aus der Hivora
Cloud.

Voraussetzungen:

- Das Meldeformular ist angelegt und hat den Status **Aktiv**.
- Die Adresse deiner Webseite steht im Formular unter **Erlaubte Domains**.
- Du hast die Rolle **Operations-Admin** in deinem Verein.

Wie du ein Meldeformular anlegst und aktivierst, steht unter
{doc}`/cloud/meldeformulare`.

## Den Einbettungsschnipsel in der Hivora Cloud kopieren

1. Öffne im Menü links unter **Verwaltung** den Eintrag **Meldeformulare**.
2. Klick in der Zeile des Formulars auf **Einbetten** (das Symbol mit den
   spitzen Klammern).
3. Der Dialog **Meldeformular einbetten** zeigt das **Widget-Skript**, den
   **Einbettungsschlüssel** und den **Einbettungsschnipsel**. Lass die
   Registerkarte **Einfach (1 Zeile)** ausgewählt.
4. Klick auf **Schnipsel kopieren**.

```{image} /_assets/cloud/formular-einbinden-dialog.webp
:alt: Dialog Meldeformular einbetten in der Hivora Cloud mit Widget-Skript, Einbettungsschlüssel, den Registerkarten Einfach (1 Zeile) und Erweitert und dem Einbettungsschnipsel einer lokalen Testumgebung; die Schaltfläche „Schnipsel kopieren“ ist hervorgehoben.
:width: 100%
```

Der Schnipsel ist eine einzige Zeile. Für ein Formular mit dem erfundenen
Schlüssel `wf_DemoSchluessel0000000` sieht er so aus:

```html
<script async src="https://hivora.eu/assets/widget.js?key=wf_DemoSchluessel0000000&type=report&privacy=https%3A%2F%2Fhivora.eu%2Fprivacy"></script>
```

Verwende immer den Schnipsel aus dem Dialog. Er enthält den Schlüssel
deines Formulars und die passenden Adressen.

## Den Schnipsel in die Vereinswebseite einfügen

1. Öffne die Seite deiner Webseite, auf der das Formular erscheinen soll,
   im Bearbeitungsmodus deines Webseiten-Programms.
2. Füge den Schnipsel als HTML-Code an der Stelle ein, an der das Formular
   stehen soll. Das Formular erscheint genau dort, wo der Schnipsel steht.
3. Speichere und veröffentliche die Seite.
4. Ruf die Seite im Browser auf und prüfe, ob das Formular
   erscheint.

Soll das Formular an einer anderen Stelle erscheinen als der Schnipsel, ergänzt
du im Schnipsel `data-target="#container"`. Dabei ist `#container` die ID des
HTML-Elements, in das das Formular eingesetzt wird.

```{image} /_assets/cloud/formular-einbinden-webseite.webp
:alt: Erfundene Webseite „Demo-Imkerverein“ mit eingebundenem Meldeformular der Hivora Cloud; das Formular zeigt den Titel „Hornisse oder Nest melden“, Schritt 1 Art der Meldung mit den Karten Hornisse und Nest und die Schaltfläche Weiter.
:width: 100%
```

## So melden Bürgerinnen und Bürger über das eingebundene Formular

Das Formular führt in drei Schritten durch die Meldung:

1. **Art der Meldung**: **Hornisse** (Sichtung mit Bild und Standort) oder
   **Nest** (Nestfund mit Kontakt für Rückfragen). Welche Karten erscheinen,
   legst du im Formular unter **Was kann gemeldet werden?** fest.
2. **Ort der Sichtung**: Position auf der Karte setzen oder einen Ort suchen.
3. **Details zur Meldung**: Hinweise, Bilder und bei einer Nestmeldung die
   Kontaktdaten, dazu die Einwilligung in die Datenverarbeitung.

Die Sprache des Formulars richtet sich nach der Einstellung **Sprache** im
Meldeformular, nicht nach der Sprache deiner Webseite. Unten im Formular steht
**Bereitgestellt durch hivora.eu**.

Eine Nestmeldung erscheint sofort in der Nestliste deines Vereins; die meldende
Person bestätigt ihre E-Mail-Adresse über eine Bestätigungsmail. Wie dein Verein
Nestmeldungen bearbeitet, steht unter {doc}`/cloud/nester`. Liegt der gemeldete
Ort außerhalb des Gebiets deines Vereins und der direkt angrenzenden Gemeinden,
weist das Formular die Meldung mit einem Hinweis zurück.

## Ein Meldeformular in der Hivora Cloud vorab ansehen

Bevor du das Formular einbindest, kannst du es in der Hivora Cloud ansehen.

1. Klick auf der Seite **Meldeformulare** in der Zeile des Formulars auf
   **Vorschau** (Auge).
2. Wechsle oben zwischen **Desktop** und **Mobil**, um die Darstellung auf
   großen und kleinen Bildschirmen zu sehen.
3. Schließ die Vorschau mit **Schließen**.

```{image} /_assets/cloud/formular-einbinden-vorschau.webp
:alt: Dialog Meldeformular-Vorschau in der Hivora Cloud mit den Schaltern Desktop und Mobil und dem Demo-Meldeformular „Hornisse oder Nest melden“ im ersten Schritt.
:width: 100%
```

Die Vorschau arbeitet mit Beispieldaten und sendet keine Meldungen.

## Mehrere Formulare oder eigene Platzierung: der erweiterte Schnipsel

Auf der Registerkarte **Erweitert** im Dialog **Meldeformular einbetten** steht
eine zweite Form des Schnipsels. Sie bindet das Skript einmal ein und setzt das
Formular als eigenes HTML-Element. Diese Form ist für Seiten mit mehreren
Formularen oder für eine besondere Platzierung gedacht. Der Schnipsel besteht
aus zwei Teilen:

- einem `<script>`-Element, das das Widget-Skript lädt; es genügt einmal pro
  Seite,
- einem `<hivora-report-widget>`-Element mit dem Einbettungsschlüssel
  (`embed-key`), der Adresse der Hivora Cloud (`api-base-url`) und dem Link zur
  Datenschutzerklärung (`privacy-url`). Das Formular erscheint dort, wo dieses
  Element steht.

Auch hier gilt: Kopiere den Schnipsel aus dem Dialog.

## Wenn das eingebundene Formular nicht erscheint

Zeigt deine Webseite statt des Formulars eine Fehlermeldung oder nichts, prüfe
in der Hivora Cloud unter **Meldeformulare**:

- **Status**: Das Formular muss **Aktiv** sein. Entwürfe, deaktivierte und
  archivierte Formulare laden nicht.
- **Erlaubte Domains**: Die Adresse deiner Webseite muss genau so eingetragen
  sein, wie sie im Browser steht. `www.mein-imkerverein.de` und
  `mein-imkerverein.de` sind zwei verschiedene Einträge; ist deine Webseite
  unter beiden erreichbar, trag beide ein.
- **Einbettungsschlüssel**: Wurde der Schlüssel mit **Schlüssel rotieren**
  erneuert, kopierst du den Schnipsel neu und ersetzt den alten auf deiner
  Webseite.
