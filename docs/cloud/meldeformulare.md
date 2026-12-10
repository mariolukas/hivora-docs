---
produkt: cloud
thema: Meldeformulare
gilt_fuer: "Hivora Cloud 1.80.1"
zusammenfassung: "Wie legt unser Verein in der Hivora Cloud ein Meldeformular für Sichtungen und Nester an?"
stand: "2026-12-10"
---

# Meldeformulare in der Hivora Cloud anlegen

Mit einem Meldeformular melden Bürgerinnen und Bürger Sichtungen der
Asiatischen Hornisse und Nestfunde direkt an Ihren Verein. Sie legen das
Formular in der Hivora Cloud an und binden es auf der Webseite Ihres Vereins
ein. Nestmeldungen aus dem Formular landen in der Nestliste des Vereins
({doc}`/cloud/nester`).

Meldeformulare verwalten Personen mit der Rolle **Operations-Admin** eines
Vereins. Andere Mitglieder sehen den Menüeintrag nicht.

## Die Meldeformulare eines Vereins in der Hivora Cloud

Öffnen Sie im Menü links unter **Verwaltung** den Eintrag **Meldeformulare**.
Die Seite listet unter **Konfigurierte Meldeformulare** alle Formulare Ihres
Vereins mit **Name**, **Status**, **Domains** und dem Zeitpunkt der letzten
Änderung.

```{image} /_assets/cloud/meldeformulare-liste.webp
:alt: Seite Meldeformulare in der Hivora Cloud mit dem Demo-Formular „Demo-Vereinswebsite“, Status active, zwei erlaubten Domains und den Aktionssymbolen; die Schaltfläche „Meldeformular erstellen“ ist hervorgehoben.
:width: 100%
```

Die Symbole rechts in jeder Zeile:

- **Auge**: **Vorschau** des Formulars, siehe {doc}`/cloud/formular-einbinden`.
- **Stift**: **Bearbeiten** öffnet alle Einstellungen des Formulars.
- **Spitze Klammern**: **Einbetten** zeigt den Code für Ihre Webseite, siehe
  {doc}`/cloud/formular-einbinden`.
- **Papierkorb**: **Löschen** entfernt das Formular endgültig. Eingebundene
  Formulare auf Webseiten funktionieren danach nicht mehr.

## Ein Meldeformular in der Hivora Cloud erstellen

Klicken Sie auf der Seite **Meldeformulare** auf **Meldeformular erstellen**.
Ein Assistent führt in fünf Schritten durch die Einstellungen. Mit **Weiter**
kommen Sie zum nächsten Schritt, mit **Zurück** zum vorherigen.

### Schritt 1: Formular-Typ

Wählen Sie **Meldeformular**. Damit melden Bürgerinnen und Bürger Sichtungen
oder Nester direkt im eingebundenen Formular.

```{image} /_assets/cloud/meldeformulare-typ.webp
:alt: Assistent Meldeformular erstellen in der Hivora Cloud, Schritt 1 Formular-Typ, mit den Karten Meldeformular und Statistik-Dashboard; die Karte Meldeformular ist hervorgehoben.
:width: 100%
```

Der zweite Typ, **Statistik-Dashboard**, zeigt statt eines Formulars
Kennzahlen zu Sichtungen und Nestern an; diese Anleitung behandelt ihn nicht.

### Schritt 2: Allgemein

1. **Interner Name**: ein Name, an dem Sie das Formular in der Liste erkennen,
   zum Beispiel „Vereinswebsite“. Pflichtfeld.
2. **Öffentlicher Titel**: die Überschrift über dem Formular auf Ihrer
   Webseite.
3. **Sprache**: die Sprache des Formulars auf der Webseite.
4. **Einleitungstext**: ein kurzer Text, den das Formular oben anzeigt.

```{image} /_assets/cloud/meldeformulare-allgemein.webp
:alt: Assistent Meldeformular erstellen in der Hivora Cloud, Schritt 2 Allgemein, mit den Feldern Interner Name, Öffentlicher Titel, Sprache und Einleitungstext.
:width: 100%
```

### Schritt 3: Inhalt

1. Legen Sie unter **Was kann gemeldet werden?** fest, was das Formular
   anbietet: **Hornissen-Sichtung**, **Nest-Meldung** oder beides. Mindestens
   eine Option ist nötig.
2. Lassen Sie **Standort verpflichtend** eingeschaltet, wenn jede Meldung eine
   Position auf der Karte haben muss.

```{image} /_assets/cloud/meldeformulare-inhalt.webp
:alt: Assistent Meldeformular erstellen in der Hivora Cloud, Schritt 3 Inhalt, mit den angehakten Optionen Hornissen-Sichtung und Nest-Meldung und dem eingeschalteten Schalter Standort verpflichtend.
:width: 100%
```

### Schritt 4: Domains

Tragen Sie unter **Erlaubte Domains** die Adresse der Webseite ein, auf der
das Formular erscheinen soll, eine Domain pro Zeile, zum Beispiel
`www.mein-imkerverein.de`. Das Formular lädt nur auf diesen Webseiten.

```{image} /_assets/cloud/meldeformulare-domains.webp
:alt: Assistent Meldeformular erstellen in der Hivora Cloud, Schritt 4 Domains, mit der erfundenen Domain www.demo-imkerverein.example im Feld Erlaubte Domains.
:width: 100%
```

### Schritt 5: Design

Unter **Brand-Farben** passen Sie **Primärfarbe**, **Sekundärfarbe** und
**Akzent-Hintergrund** an die Farben Ihres Vereins an. Tragen Sie einen
Farbwert im Format `#RRGGBB` ein oder wählen Sie ihn über das Farbfeld. Mit
**Auf Standard zurücksetzen** kehren Sie zum Hivora-Orange zurück.

```{image} /_assets/cloud/meldeformulare-design.webp
:alt: Assistent Meldeformular erstellen in der Hivora Cloud, Schritt 5 Design, mit den Farbfeldern Primärfarbe, Sekundärfarbe und Akzent-Hintergrund in den Standardfarben.
:width: 100%
```

Klicken Sie zum Schluss auf **Meldeformular erstellen**. Das neue Formular
erscheint in der Liste mit dem Status **Entwurf** (in der Liste als `draft`).

## Ein Meldeformular in der Hivora Cloud aktivieren

Ein Formular erscheint auf Ihrer Webseite erst, wenn es aktiv ist.

1. Klicken Sie in der Zeile des Formulars auf **Bearbeiten** (Stift).
2. Wechseln Sie auf die Registerkarte **Allgemein**.
3. Wählen Sie im Bereich **Verwaltung** unter **Status** den Eintrag
   **Aktiv**.
4. Klicken Sie auf **Speichern**.

```{image} /_assets/cloud/meldeformulare-status.webp
:alt: Dialog Meldeformular bearbeiten in der Hivora Cloud, Registerkarte Allgemein, Bereich Verwaltung mit dem hervorgehobenen Auswahlfeld Status (Aktiv) und dem Einbettungsschlüssel samt Schaltfläche „Schlüssel rotieren“.
:width: 100%
```

**Aktiv** lässt sich erst wählen, wenn die Stammdaten Ihres Vereins vollständig
sind. Fehlt dort etwas, zeigt die Seite **Meldeformulare** den Hinweis
**Organisationsstammdaten unvollständig** mit den fehlenden Angaben. Über
**Stammdaten jetzt vervollständigen** kommen Sie zur Seite **Stammdaten**.

Die übrigen Status: **Entwurf** für ein Formular in Vorbereitung,
**Deaktiviert**, um ein Formular vorübergehend abzuschalten, und
**Archiviert** für ein Formular, das nicht mehr gebraucht wird. In keinem
dieser Status lädt das Formular auf der Webseite.

## Ein Meldeformular in der Hivora Cloud ändern

1. Klicken Sie in der Zeile des Formulars auf **Bearbeiten** (Stift).
2. Wählen Sie oben die Registerkarte: **Formular-Typ**, **Allgemein**,
   **Inhalt**, **Domains** oder **Design**. Sie enthalten dieselben Felder wie
   der Assistent.
3. Klicken Sie auf **Speichern**.

Ein schon eingebundenes Formular lädt seine Einstellungen bei jedem Aufruf der
Webseite neu aus der Hivora Cloud. Sie müssen den Code auf Ihrer Webseite
deshalb nicht ändern.

## Den Einbettungsschlüssel eines Meldeformulars in der Hivora Cloud erneuern

Jedes Formular hat einen **Einbettungsschlüssel**, über den Ihre Webseite das
Formular lädt. Sie finden ihn im Dialog **Meldeformular bearbeiten** auf der
Registerkarte **Allgemein** im Bereich **Verwaltung**.

Mit **Schlüssel rotieren** erzeugen Sie sofort einen neuen Schlüssel, zum
Beispiel wenn das Formular ungewollt auf fremden Seiten auftaucht. Danach
funktioniert das eingebundene Formular erst wieder, wenn Sie den Code auf Ihrer
Webseite durch den neuen ersetzen ({doc}`/cloud/formular-einbinden`).
