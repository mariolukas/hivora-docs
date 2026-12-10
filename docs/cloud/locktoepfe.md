---
produkt: cloud
thema: Locktöpfe verwalten
gilt_fuer: "Hivora Cloud 1.80.1"
zusammenfassung: "Wie füge ich Hivora Sense Locktöpfe in der Hivora Cloud hinzu, passe sie an und entferne sie?"
stand: "2026-12-10"
---

# Locktöpfe in der Hivora Cloud verwalten

Unter **Meine Locktöpfe** verwalten Sie in der Hivora Cloud alle Hivora Sense
Locktöpfe, die mit Ihrem Konto verbunden sind. Von hier aus fügen Sie Locktöpfe
hinzu, übernehmen vorbereitete Locktöpfe, ändern Namen und Einstellungen und
entfernen Locktöpfe wieder.

## Die Liste „Meine Locktöpfe“

Öffnen Sie im Menü links **Meine Locktöpfe**. Die Liste **Locktöpfe** zeigt je
Hivora Sense Locktopf:

:::{list-table}
:header-rows: 1
:widths: 30 70

- - Spalte
  - Bedeutung
- - **Name**
  - Der Name, den Sie vergeben haben, und darunter die Geräte-ID (zum Beispiel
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
Cloud nur, wenn Ihr Plan die Erkennungsdetails enthält. Unter **Filter** stellen
Sie ein, ob die Liste alle, nur aktive oder nur widerrufene Locktöpfe zeigt.
Voreingestellt ist **Nur aktive**.

```{image} /_assets/cloud/locktoepfe-liste.webp
:alt: Seite Meine Locktöpfe in der Hivora Cloud mit drei Demo-Locktöpfen, ihren Spalten Status, Erkennungen heute, Erkennungen gesamt, Letzter Kontakt und Erstellt sowie Aktions-Symbolen; die Schaltfläche „Locktopf hinzufügen“ ist hervorgehoben.
:width: 100%
```

Die Symbole rechts in jeder Zeile bedeuten, von links nach rechts:

- **Auge**: öffnet die **Locktopf-Sichtungen** dieses Locktopfs.
- **Pfeil aus dem Kasten**: **Im lokalen Netzwerk öffnen**. Öffnet die Seite des
  Locktopfs, wenn Ihr Computer im selben WLAN ist wie der Locktopf. Das Symbol
  erscheint erst, wenn der Locktopf schon einmal Kontakt zur Hivora Cloud hatte.
- **Stift**: öffnet **Locktopf anpassen**.
- **Chip**: **Software installieren**. Überträgt die Software über ein USB-Kabel
  aus dem Browser auf den Locktopf, wie unter {doc}`/sense/software` beschrieben.
- **Papierkorb**: **Locktopf entfernen**.

Ist für einen Locktopf eine neuere Software verfügbar, zeigt die Liste den Hinweis
**Update verfügbar** mit der Versionsnummer.

## Einen Locktopf zur Hivora Cloud hinzufügen

1. Klicken Sie unter **Meine Locktöpfe** auf **Locktopf hinzufügen**.
2. Wählen Sie, wie Sie starten:
   - **Neuen Locktopf einrichten**, wenn Sie das ESP32-S3-Kameramodul selbst
     gekauft haben und es noch keine Hivora-Software hat. Sie vergeben Name und
     Standort, installieren die Software und richten die Verbindung ein. Den
     ganzen Ablauf beschreibt {doc}`/sense/software`.
   - **Vorbereiteter Locktopf mit QR-Code**, wenn das Kameramodul schon
     vorbereitet ist, zum Beispiel aus einem Workshop. Wie es weitergeht, steht
     im nächsten Abschnitt.
3. Klicken Sie auf **Weiter**.

```{image} /_assets/cloud/locktoepfe-hinzufuegen.webp
:alt: Dialog „Locktopf hinzufügen“ der Hivora Cloud mit den zwei Möglichkeiten „Neuen Locktopf einrichten“ und „Vorbereiteter Locktopf mit QR-Code“ sowie den Schaltflächen Abbrechen und Weiter.
:width: 70%
```

## Einen vorbereiteten Locktopf in der Hivora Cloud übernehmen

Vorbereitete Hivora Sense Locktöpfe, etwa aus einem Workshop, tragen einen
Aufkleber mit QR-Code, **Geräte-ID** und **PIN**.

1. Wählen Sie im Dialog **Locktopf hinzufügen** die Möglichkeit
   **Vorbereiteter Locktopf mit QR-Code** und klicken Sie auf **Weiter**.
2. Klicken Sie auf **QR-Code scannen** und halten Sie den QR-Code des Aufklebers
   vor die Kamera. Alternativ tippen Sie **Geräte-ID (SSID)** und **PIN** vom
   Aufkleber ab.
3. Klicken Sie auf **Locktopf übernehmen**.
4. Im zweiten Schritt vergeben Sie einen Namen und legen fest, ob der Locktopf
   **Zum öffentlichen Lagebild beitragen** soll.

```{image} /_assets/cloud/locktoepfe-uebernehmen.webp
:alt: Schritt 1 von 2 „Locktopf übernehmen“ in der Hivora Cloud mit dem Hinweis zum Aufkleber, der Schaltfläche „QR-Code scannen“ und den Feldern Geräte-ID (SSID) und PIN.
:width: 70%
```

Den Standort eines vorbereiteten Locktopfs legen Sie nicht in der Hivora Cloud
fest, sondern am Locktopf selbst: Verbinden Sie sich mit seiner Seite und tragen
Sie ihn dort ein.

## Einen Locktopf in der Hivora Cloud anpassen

Klicken Sie in der Liste **Meine Locktöpfe** auf das Stift-Symbol des Locktopfs.
Der Dialog **Locktopf anpassen** hat drei Reiter.

Im Reiter **Einstellungen**:

- Ändern Sie den **Name**n des Locktopfs.
- Unter **Locktopf-ID** kopieren Sie die Geräte-ID. Das Schlüssel-Symbol daneben
  ist **Secret rotieren**: Die Hivora Cloud erzeugt ein neues Geräte-Secret, das
  bisherige wird sofort ungültig, und das neue wird nur einmal angezeigt.
- Darunter sehen Sie **Status**, **Letzter Kontakt**, **Erstellt**,
  **Installierte Software** und **Kamera-Revision**.
- Mit dem Schalter **Zum öffentlichen Lagebild beitragen** erlauben Sie
  anonymisierte Beiträge zur Karte, ohne Bilder und ohne genaue Standorte.

Übernehmen Sie Änderungen mit **Speichern**.

```{image} /_assets/cloud/locktoepfe-anpassen.webp
:alt: Dialog „Locktopf anpassen“ der Hivora Cloud im Reiter Einstellungen mit Name, Locktopf-ID, Status, Letzter Kontakt, Erstellt, Installierte Software, Kamera-Revision und dem Schalter „Zum öffentlichen Lagebild beitragen“.
:width: 70%
```

## Einen Locktopf ohne WLAN mit der HornetLog App koppeln

Ein Hivora Sense Locktopf kann ohne WLAN arbeiten. Seine Aufnahmen holen Sie dann
mit der HornetLog App vor Ort ab und synchronisieren sie in die Hivora Cloud.

1. Öffnen Sie in der Liste **Meine Locktöpfe** mit dem Stift-Symbol den Dialog
   **Locktopf anpassen** und wählen Sie den Reiter **Offline-Betrieb**.
2. Öffnen Sie in der HornetLog App **Mehr** und dann
   **Meine Hivora Sense Locktöpfe** und tippen Sie auf **+**.
3. Scannen Sie mit der App den QR-Code im Reiter **Offline-Betrieb**. Alternativ
   geben Sie **Geräte-ID** und **PIN** von dieser Seite in der App ein.

```{image} /_assets/cloud/locktoepfe-offline-betrieb.webp
:alt: Reiter Offline-Betrieb im Dialog „Locktopf anpassen“ der Hivora Cloud mit dem QR-Code zum Koppeln mit der HornetLog App sowie Geräte-ID und PIN zur manuellen Eingabe.
:width: 70%
```

## Einen Locktopf mit dem WLAN verbinden

Der Reiter **WLAN-Betrieb** im Dialog **Locktopf anpassen** führt Schritt für
Schritt durch die WLAN-Verbindung eines Hivora Sense Locktopfs. Hatte der
Locktopf schon Kontakt zur Hivora Cloud, öffnen Sie die Schritte mit
**WLAN neu einrichten**.

1. Trennen Sie den Locktopf kurz vom Strom und stecken Sie ihn wieder ein.
2. Der Locktopf öffnet ein eigenes WLAN (Hotspot). Verbinden Sie Ihr Smartphone
   oder Ihren Laptop damit. **Netzwerkname (SSID)** und **Passwort** stehen im
   Reiter und lassen sich kopieren.
3. Rufen Sie im Browser die Adresse auf, die der Reiter anzeigt.
4. Wechseln Sie auf der Seite des Locktopfs zum Reiter „Netzwerk“ und verbinden
   Sie den Locktopf mit Ihrem WLAN.
5. Nach dem nächsten Neustart meldet sich der Locktopf automatisch bei der Hivora
   Cloud.

Hatte der Locktopf schon Kontakt zur Hivora Cloud, zeigt der Reiter außerdem die
Adresse, unter der Sie den Locktopf in Ihrem WLAN erreichen, und die
**Hotspot-Zugangsdaten** für den Fall, dass der Locktopf nicht mehr im WLAN
erreichbar ist. Nach dem Einstecken ist der Hotspot etwa 5 Minuten lang
verfügbar; verbinden Sie sich in dieser Zeit nicht, geht der Locktopf wieder in
den Ruhezustand. Mehr zum Betrieb im WLAN steht unter {doc}`/sense/software`.

## Einen Locktopf aus der Hivora Cloud entfernen

1. Klicken Sie in der Liste **Meine Locktöpfe** auf das Papierkorb-Symbol des
   Locktopfs.
2. Bestätigen Sie die Frage **Locktopf entfernen?** mit **Entfernen**.

Der Locktopf wird aus Ihrer Verwaltung entfernt und kann keine neuen Erkennungen
mehr übermitteln. Öffentliche Sichtungen, die er schon gemeldet hat, bleiben für
das allgemeine Lagebild erhalten.

## Die Locktopf-Statistik in der Hivora Cloud

Unter **Locktopf-Statistik** im Menü links sehen Sie Kennzahlen zu Ihren Hivora
Sense Locktöpfen. Oben rechts wählen Sie den Zeitraum, zum Beispiel
**Letzte 30 Tage**.

- Die Kacheln zeigen die Zahl Ihrer aktiven **Locktöpfe** sowie
  **Erkennungen heute**, **Erkennungen im Zeitraum** und
  **Erkennungen gesamt**.
- **Top Locktöpfe nach Erkennungen** listet Ihre Locktöpfe nach der Zahl der
  Erkennungen, jeweils mit der Zahl der App-Meldungen im Umkreis von 1 km in den
  letzten 7 Tagen.
- **Erkennungen pro Tag** zeigt den Verlauf im gewählten Zeitraum.

Die Statistik zählt Rohmeldungen: Mehrfacherkennungen desselben Tiers und Bilder,
die später aussortiert werden, sind enthalten.

```{image} /_assets/cloud/locktoepfe-statistik.webp
:alt: Seite Locktopf-Statistik der Hivora Cloud mit den Kacheln Locktöpfe, Erkennungen heute, Erkennungen im Zeitraum und Erkennungen gesamt, der Liste Top Locktöpfe nach Erkennungen und dem Diagramm Erkennungen pro Tag.
:width: 100%
```
