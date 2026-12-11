---
produkt: cloud
thema: Locktöpfe verwalten
gilt_fuer: "Hivora Cloud 1.80.1"
zusammenfassung: "Wie füge ich Hivora Sense Locktöpfe in der Hivora Cloud hinzu, passe sie an und entferne sie?"
stand: "2026-12-11"
---

# Locktöpfe in der Hivora Cloud verwalten

Unter **Meine Locktöpfe** verwaltest du in der Hivora Cloud alle Hivora Sense
Locktöpfe, die mit deinem Konto verbunden sind. Von hier aus fügst du Locktöpfe
hinzu, übernimmst vorbereitete Locktöpfe, änderst Namen und Einstellungen und
entfernst Locktöpfe wieder.

## Die Liste „Meine Locktöpfe“

Öffne im Menü links **Meine Locktöpfe**. Die Liste **Locktöpfe** zeigt je
Hivora Sense Locktopf:

:::{list-table}
:header-rows: 1
:widths: 30 70

- - Spalte
  - Bedeutung
- - **Name**
  - Der Name, den du vergeben hast, und darunter die Geräte-ID (zum Beispiel
    `hivora-9ad5yfyx`).
- - **Status**
  - **Online**, wenn der Locktopf sich in den letzten 10 Minuten bei der Hivora
    Cloud gemeldet hat, sonst **Offline**. Außerdem gibt es
    **Einrichtung ausstehend** und **Widerrufen**.
- - **Erkennungen heute**, **Erkennungen gesamt**
  - Anzahl der Erkennungen des Locktopfs.
- - **Letzter Kontakt**
  - Zeitpunkt der letzten Verbindung mit der Hivora Cloud.
- - **Erstellt**
  - Datum, an dem der Locktopf angelegt wurde.
:::

Die Spalten **Erkennungen heute** und **Erkennungen gesamt** zeigt die Hivora
Cloud nur, wenn dein Plan die Erkennungsdetails enthält. Unter **Filter** stellst
du ein, ob die Liste alle, nur aktive oder nur widerrufene Locktöpfe zeigt.
Voreingestellt ist **Nur aktive**.

```{image} /_assets/cloud/locktoepfe-liste.webp
:alt: Seite Meine Locktöpfe in der Hivora Cloud mit drei Demo-Locktöpfen, ihren Spalten Status, Erkennungen heute, Erkennungen gesamt, Letzter Kontakt und Erstellt sowie Aktions-Symbolen; die Schaltfläche „Locktopf hinzufügen“ ist hervorgehoben.
:width: 100%
```

Die Symbole rechts in jeder Zeile bedeuten, von links nach rechts:

- **Auge**: öffnet die **Locktopf-Sichtungen** dieses Locktopfs.
- **Pfeil aus dem Kasten**: **Im lokalen Netzwerk öffnen**. Öffnet die Seite des
  Locktopfs, wenn dein Computer im selben WLAN ist wie der Locktopf. Das Symbol
  erscheint erst, wenn der Locktopf schon einmal Kontakt zur Hivora Cloud hatte.
- **Stift**: öffnet **Locktopf anpassen**.
- **Chip**: **Software installieren**. Überträgt die Software über ein USB-Kabel
  aus dem Browser auf den Locktopf, wie unter {doc}`/sense/software` beschrieben.
- **Papierkorb**: **Locktopf entfernen**.

Ist für einen Locktopf eine neuere Software verfügbar, zeigt die Liste den Hinweis
**Update verfügbar** mit der Versionsnummer.

## Einen Locktopf zur Hivora Cloud hinzufügen

1. Klick unter **Meine Locktöpfe** auf **Locktopf hinzufügen**.
2. Wähle, wie du startest:
   - **Neuen Locktopf einrichten**, wenn du das ESP32-S3-Kameramodul selbst
     gekauft hast und es noch keine Hivora-Software hat. Du vergibst Name und
     Standort, installierst die Software und richtest die Verbindung ein. Den
     ganzen Ablauf beschreibt {doc}`/sense/software`.
   - **Vorbereiteter Locktopf mit QR-Code**, wenn das Kameramodul schon
     vorbereitet ist, zum Beispiel aus einem Workshop. Wie es weitergeht, steht
     im nächsten Abschnitt.
3. Klick auf **Weiter**.

```{image} /_assets/cloud/locktoepfe-hinzufuegen.webp
:alt: Dialog „Locktopf hinzufügen“ der Hivora Cloud mit den zwei Möglichkeiten „Neuen Locktopf einrichten“ und „Vorbereiteter Locktopf mit QR-Code“ sowie den Schaltflächen Abbrechen und Weiter.
:width: 70%
```

## Einen vorbereiteten Locktopf in der Hivora Cloud übernehmen

Vorbereitete Hivora Sense Locktöpfe, etwa aus einem Workshop, tragen einen
Aufkleber mit QR-Code, **Geräte-ID** und **PIN**.

1. Wähle im Dialog **Locktopf hinzufügen** die Möglichkeit
   **Vorbereiteter Locktopf mit QR-Code** und klick auf **Weiter**.
2. Klick auf **QR-Code scannen** und halte den QR-Code des Aufklebers
   vor die Kamera. Alternativ tippst du **Geräte-ID (SSID)** und **PIN** vom
   Aufkleber ab.
3. Klick auf **Locktopf übernehmen**.
4. Im zweiten Schritt vergibst du einen Namen und legst fest, ob der Locktopf
   **Zum öffentlichen Lagebild beitragen** soll.

```{image} /_assets/cloud/locktoepfe-uebernehmen.webp
:alt: Schritt 1 von 2 „Locktopf übernehmen“ in der Hivora Cloud mit dem Hinweis zum Aufkleber, der Schaltfläche „QR-Code scannen“ und den Feldern Geräte-ID (SSID) und PIN.
:width: 70%
```

Den Standort eines vorbereiteten Locktopfs legst du nicht in der Hivora Cloud
fest, sondern am Locktopf selbst: Verbinde dich mit seiner Seite und trag
ihn dort ein.

## Einen Locktopf in der Hivora Cloud anpassen

Klick in der Liste **Meine Locktöpfe** auf das Stift-Symbol des Locktopfs.
Der Dialog **Locktopf anpassen** hat drei Reiter.

Im Reiter **Einstellungen**:

- Ändere den **Name**n des Locktopfs.
- Unter **Locktopf-ID** kopierst du die Geräte-ID. Das Schlüssel-Symbol daneben
  ist **Secret rotieren**: Die Hivora Cloud erzeugt ein neues Geräte-Secret, das
  bisherige wird sofort ungültig, und das neue wird nur einmal angezeigt.
- Darunter siehst du **Status**, **Letzter Kontakt**, **Erstellt**,
  **Installierte Software** und **Kamera-Revision**.
- Mit dem Schalter **Zum öffentlichen Lagebild beitragen** erlaubst du
  anonymisierte Beiträge zur Karte, ohne Bilder und ohne genaue Standorte.

Übernimm Änderungen mit **Speichern**.

```{image} /_assets/cloud/locktoepfe-anpassen.webp
:alt: Dialog „Locktopf anpassen“ der Hivora Cloud im Reiter Einstellungen mit Name, Locktopf-ID, Status, Letzter Kontakt, Erstellt, Installierte Software, Kamera-Revision und dem Schalter „Zum öffentlichen Lagebild beitragen“.
:width: 70%
```

## Einen Locktopf ohne WLAN mit der HornetLog App koppeln

Ein Hivora Sense Locktopf kann ohne WLAN arbeiten. Seine Aufnahmen holst du dann
mit der HornetLog App vor Ort ab und synchronisierst sie in die Hivora Cloud.

1. Öffne in der Liste **Meine Locktöpfe** mit dem Stift-Symbol den Dialog
   **Locktopf anpassen** und wähle den Reiter **Offline-Betrieb**.
2. Öffne in der HornetLog App **Mehr** und dann
   **Meine Hivora Sense Locktöpfe** und tippe auf **+**.
3. Scanne mit der App den QR-Code im Reiter **Offline-Betrieb**. Alternativ
   gibst du **Geräte-ID** und **PIN** von dieser Seite in der App ein.

```{image} /_assets/cloud/locktoepfe-offline-betrieb.webp
:alt: Reiter Offline-Betrieb im Dialog „Locktopf anpassen“ der Hivora Cloud mit dem QR-Code zum Koppeln mit der HornetLog App sowie Geräte-ID und PIN zur manuellen Eingabe.
:width: 70%
```

## Einen Locktopf mit dem WLAN verbinden

Der Reiter **WLAN-Betrieb** im Dialog **Locktopf anpassen** führt Schritt für
Schritt durch die WLAN-Verbindung eines Hivora Sense Locktopfs. Hatte der
Locktopf schon Kontakt zur Hivora Cloud, öffnest du die Schritte mit
**WLAN neu einrichten**.

1. Trenn den Locktopf kurz vom Strom und steck ihn wieder ein.
2. Der Locktopf öffnet ein eigenes WLAN (Hotspot). Verbinde dein Smartphone
   oder deinen Laptop damit. **Netzwerkname (SSID)** und **Passwort** stehen im
   Reiter und lassen sich kopieren.
3. Ruf im Browser die Adresse auf, die der Reiter anzeigt.
4. Wechsle auf der Seite des Locktopfs zum Reiter „Netzwerk“ und verbinde
   den Locktopf mit deinem WLAN.
5. Nach dem nächsten Neustart meldet sich der Locktopf automatisch bei der Hivora
   Cloud.

Hatte der Locktopf schon Kontakt zur Hivora Cloud, zeigt der Reiter außerdem die
Adresse, unter der du den Locktopf in deinem WLAN erreichst, und die
**Hotspot-Zugangsdaten** für den Fall, dass der Locktopf nicht mehr im WLAN
erreichbar ist. Nach dem Einstecken ist der Hotspot etwa 5 Minuten lang
verfügbar; verbindest du dich in dieser Zeit nicht, geht der Locktopf wieder in
den Ruhezustand. Mehr zum Betrieb im WLAN steht unter {doc}`/sense/software`.

## Einen Locktopf aus der Hivora Cloud entfernen

1. Klick in der Liste **Meine Locktöpfe** auf das Papierkorb-Symbol des
   Locktopfs.
2. Bestätige die Frage **Locktopf entfernen?** mit **Entfernen**.

Der Locktopf wird aus deiner Verwaltung entfernt und kann keine neuen Erkennungen
mehr übermitteln. Öffentliche Sichtungen, die er schon gemeldet hat, bleiben für
das allgemeine Lagebild erhalten.

## Die Locktopf-Statistik in der Hivora Cloud

Unter **Locktopf-Statistik** im Menü links siehst du Kennzahlen zu deinen Hivora
Sense Locktöpfen. Oben rechts wählst du den Zeitraum, zum Beispiel
**Letzte 30 Tage**.

- Die Kacheln zeigen die Zahl deiner aktiven **Locktöpfe** sowie
  **Erkennungen heute**, **Erkennungen im Zeitraum** und
  **Erkennungen gesamt**.
- **Top Locktöpfe nach Erkennungen** listet deine Locktöpfe nach der Zahl der
  Erkennungen, jeweils mit der Zahl der App-Meldungen im Umkreis von 1 km in den
  letzten 7 Tagen.
- **Erkennungen pro Tag** zeigt den Verlauf im gewählten Zeitraum.

Die Statistik zählt Rohmeldungen: Mehrfacherkennungen desselben Tiers und Bilder,
die später aussortiert werden, sind enthalten.

```{image} /_assets/cloud/locktoepfe-statistik.webp
:alt: Seite Locktopf-Statistik der Hivora Cloud mit den Kacheln Locktöpfe, Erkennungen heute, Erkennungen im Zeitraum und Erkennungen gesamt, der Liste Top Locktöpfe nach Erkennungen und dem Diagramm Erkennungen pro Tag.
:width: 100%
```
