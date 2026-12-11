---
produkt: cloud
thema: Workshop-Pool
gilt_fuer: "Hivora Cloud 1.80.1"
zusammenfassung: "Wie bereite ich in der Hivora Cloud Hivora Sense Locktöpfe für einen Workshop vor und wie übernehmen die Teilnehmenden sie?"
stand: "2026-12-11"
---

# Locktöpfe für einen Workshop vorbereiten

Wenn dein Verein einen Bau-Workshop für Hivora Sense Locktöpfe veranstaltet,
bereitest du die Kameramodule in der Hivora Cloud vorab in einem
**Workshop-Pool** vor: Du legst die Locktöpfe an, überträgst die Software auf
die Kameramodule und druckst für jeden Locktopf einen Aufkleber. Die
Teilnehmenden übernehmen ihren Locktopf später mit dem QR-Code auf dem
Aufkleber in ihr eigenes Konto.

## Was ein Workshop-Pool in der Hivora Cloud ist

Ein Workshop-Pool besteht aus vorbereiteten Hivora Sense Locktöpfen, die die
Hivora Cloud auf Vorrat anlegt. Die Hivora Cloud nennt das Anlegen **minten**.
Jeder Locktopf im Pool bekommt eine Geräte-ID (zum Beispiel `hivora-xxhynptp`)
und eine PIN.

- Solange niemand einen Pool-Locktopf übernommen hat, gehört er zu dem Konto,
  das ihn angelegt hat. Er steht dort in der Liste **Pool-Geräte (offen)** mit
  dem Hinweis **Offen**, aber nicht unter **Meine Locktöpfe**.
- Der Aufkleber eines Pool-Locktopfs trägt einen QR-Code sowie Geräte-ID und
  PIN. Mit dem QR-Code übernimmt eine Teilnehmerin oder ein Teilnehmer den
  Locktopf in das eigene Konto.
- Nach der Übernahme verschwindet der Locktopf aus der Pool-Liste und erscheint
  unter **Meine Locktöpfe** der Person, die ihn übernommen hat.

## Wer in der Hivora Cloud einen Workshop-Pool anlegen darf

Den Menüpunkt **Locktopf Pools** siehst du in der Hivora Cloud mit einer dieser
Rollen:

:::{list-table}
:header-rows: 1
:widths: 30 70

- - Rolle
  - Was gilt
- - **Operations-Admin**
  - Verwalterinnen und Verwalter eines Vereins dürfen Workshop-Pools anlegen
    und ihre eigenen Pool-Locktöpfe verwalten.
- - **Werkstatt-Organisator**
  - Diese Rolle ist nur für Workshop-Pools gedacht: anlegen und die eigenen
    Pool-Locktöpfe verwalten. Sie gilt als Rolle in einem Verein. Die
    Plattform-Administration von Hivora vergibt sie; in der Mitgliederverwaltung
    des Vereins steht sie nicht zur Auswahl.
:::

Mit **Operations-Mitglied** und ohne Vereinsrolle erscheint der Menüpunkt nicht.
Jede Person sieht in der Pool-Liste nur die Pool-Locktöpfe, die sie selbst
angelegt hat. Wie Rollen im Verein funktionieren, beschreibt
{doc}`/cloud/verein`.

Du findest den Workshop-Pool im Menü links unter **Plattform-Administration**
und **Infrastruktur** als **Locktopf Pools**. Die Seite heißt
**Workshop-Pool vorbereiten**.

```{image} /_assets/cloud/workshop-pool-menue.webp
:alt: Seite „Workshop-Pool vorbereiten“ der Hivora Cloud mit den Bereichen „Pool minten“, „Filter“ und „Pool-Geräte (offen)“; im Menü links ist unter Plattform-Administration und Infrastruktur der Eintrag „Locktopf Pools“ hervorgehoben.
:width: 100%
```

## Einen Workshop-Pool in der Hivora Cloud anlegen

Halte die Kameramodule und ein USB-Datenkabel bereit, bevor du den Pool
anlegst: Die Daten zum Übertragen auf die Kameramodule zeigt die Hivora Cloud
nur direkt nach dem Anlegen an (siehe nächster Abschnitt).

1. Öffne im Menü links **Locktopf Pools**.
2. Trag unter **Pool minten** bei **Anzahl** ein, wie viele Locktöpfe du
   anlegen möchtest (1 bis 200).
3. Trag bei Bedarf ein **Namenspräfix (optional)** ein, zum Beispiel den
   Namen des Workshops. Die Locktöpfe heißen dann „Präfix 1“, „Präfix 2“ und so
   weiter. Ohne Präfix bekommen sie keinen Namen, nur ihre Geräte-ID.
4. Optional: Trag bei **Workshop-WLAN SSID (optional)** den Namen eines
   WLANs am Workshop-Ort ein und bei **Workshop-WLAN Passwort** sein Passwort
   (mindestens 8 Zeichen). Die Locktöpfe verbinden sich nach dem Start dann
   sofort mit diesem WLAN, ohne dass jemand vor Ort ihre Einrichtungsseite
   öffnen muss.
5. Klick auf **Pool minten**.

```{image} /_assets/cloud/workshop-pool-minten.webp
:alt: Bereich „Pool minten“ der Hivora Cloud mit den Feldern Anzahl (4), Namenspräfix (Demo-Workshop), Workshop-WLAN SSID (Demo-Workshop-WLAN) und Workshop-WLAN Passwort mit einem Beispielwert; die Schaltfläche „Pool minten“ ist hervorgehoben.
:width: 100%
```

Die Hivora Cloud meldet, wie viele Locktöpfe sie angelegt hat. Darunter
erscheint die Liste **Frisch geminted** mit Geräte-ID und PIN jedes neuen
Locktopfs und der Schaltfläche **Flashen (Firmware + NVS)**. Die neuen
Locktöpfe stehen außerdem in der Liste **Pool-Geräte (offen)**.

## Die Kameramodule für den Workshop-Pool flashen

Beim Flashen überträgt die Hivora Cloud die Locktopf-Software und die
Geräte-Einstellungen über ein USB-Kabel auf ein Kameramodul. Das funktioniert
nur in **Google Chrome** oder **Microsoft Edge** auf einem Computer, nicht auf
iPhone, iPad und nicht in Firefox. Wie das Kameramodul zusammengebaut wird,
beschreibt {doc}`/sense/kamera-vorbereiten`; die Software-Installation im
Allgemeinen {doc}`/sense/software`.

Es gibt zwei Wege:

- **Direkt nach dem Anlegen** mit **Flashen (Firmware + NVS)** in der Liste
  **Frisch geminted**. Dabei kommen die beim Anlegen erzeugten
  Geräte-Einstellungen auf das Kameramodul, einschließlich des Workshop-WLANs.
  Die PIN bleibt die beim Anlegen erzeugte. Die Liste **Frisch geminted**
  verschwindet, sobald du die Seite verlässt oder neu lädst.
- **Später** mit **Programmieren** in der Liste **Pool-Geräte (offen)**. Dabei
  erzeugt die Hivora Cloud einen neuen Geräteschlüssel und damit eine neue PIN.
  Das Workshop-WLAN wird auf diesem Weg nicht übertragen. Ein Etikett, das du
  vorher gedruckt hast, passt danach nicht mehr.

So flashst du ein Kameramodul:

1. Schließ das Kameramodul mit einem USB-Datenkabel an den Computer an.
2. Klick bei dem Locktopf auf **Flashen (Firmware + NVS)** oder auf
   **Programmieren**. Der Dialog **Software auf den Locktopf installieren**
   öffnet sich und zeigt den **Ausgewählten Locktopf**.
3. Prüfe, ob unter **Browser-Prüfung** der Hinweis
   **Browser ist geeignet** steht.
4. Klick auf **Installation starten**.
5. Wähle im Fenster des Browsers den USB-Anschluss des Kameramoduls aus
   und bestätige die Verbindung.
6. Warte, bis der Dialog **Installation abgeschlossen.** meldet, und
   klick auf **Schließen**.

```{image} /_assets/cloud/workshop-pool-flashen.webp
:alt: Dialog „Software auf den Locktopf installieren“ der Hivora Cloud für den Pool-Locktopf Demo-Workshop 3 mit Browser-Prüfung „Browser ist geeignet“, den aufklappbaren Bereichen „USB-Treiber unter Windows“ und „Software-Details“ und dem Hinweis „Beim Flashen wird ein frischer Geräteschlüssel geschrieben – Etikett danach drucken.“
:width: 60%
```

Nach einer erfolgreichen Installation hakt die Hivora Cloud den Locktopf in der
Pool-Liste als **provisioniert** ab. Unter Windows zeigt der Dialog zusätzlich
**USB-Treiber unter Windows**: Für das Kameramodul XIAO ESP32-S3 ist dort kein
Treiber nötig. Hilfe bei Fehlern während der Übertragung gibt
{doc}`/sense/fehlersuche`.

## Etiketten für den Workshop-Pool drucken

Jeder Pool-Locktopf braucht einen Aufkleber. Die Hivora Cloud erzeugt dafür
Etiketten im Format 54 × 25 mm. Jedes Etikett zeigt einen QR-Code, die
Adresse hivora.eu, unter **WLAN** die Geräte-ID und darunter die **PIN**. Die
Geräte-ID ist zugleich der Name des eigenen WLANs, das der Locktopf zur
Einrichtung öffnet; die PIN ist dessen Passwort.

```{image} /_assets/cloud/workshop-etikett-dymo.webp
:alt: Etikett eines Demo-Pool-Locktopfs aus der Hivora Cloud mit QR-Code links und rechts den Angaben Hivora Sense, https://hivora.eu, WLAN hivora-xxhynptp und einer achtstelligen PIN.
:width: 50%
```

Mehrere Etiketten auf einmal:

1. Wähle in der Liste **Pool-Geräte (offen)** die Locktöpfe mit den
   Kästchen links aus oder klick auf **Alle auswählen**.
2. Klick auf **Etiketten (Dymo) exportieren** oder auf
   **Etiketten (A4) exportieren**. Die Hivora Cloud lädt eine PDF-Datei
   herunter.
3. Drucke die PDF-Datei aus.

```{image} /_assets/cloud/workshop-pool-liste.webp
:alt: Liste „Pool-Geräte (offen)“ der Hivora Cloud mit vier ausgewählten Demo-Pool-Locktöpfen, dem Zähler „2 von 4 provisioniert“, den Kästchen „provisioniert“, dem Hinweis „Offen“ und der Schaltfläche „Programmieren“ in jeder Zeile; die Schaltfläche „Etiketten (Dymo) exportieren“ ist hervorgehoben.
:width: 100%
```

Die Dymo-Datei enthält ein Etikett pro Seite in Originalgröße für eine
Etikettenrolle 54 × 25 mm. Die A4-Datei setzt bis zu 33 Etiketten auf ein
A4-Blatt (3 Spalten, 11 Reihen) mit feinen Schnittlinien, zum Ausschneiden
oder für Aufkleberpapier. Eine Datei enthält höchstens 200 Etiketten.

```{image} /_assets/cloud/workshop-etiketten-a4.webp
:alt: Oberer Teil eines A4-Etikettenbogens aus der Hivora Cloud mit vier Etiketten von Demo-Pool-Locktöpfen in zwei Reihen, jeweils mit QR-Code, WLAN-Name und PIN, getrennt durch feine Schnittlinien.
:width: 100%
```

Ein einzelnes Etikett: Bei Locktöpfen, die als **provisioniert** abgehakt sind,
stehen in der Zeile zwei Symbole. Der Drucker (**Etikett drucken**) öffnet
direkt den Druckdialog des Browsers, der Pfeil nach unten
(**Etikett herunterladen**) lädt das Etikett als PDF-Datei herunter.

:::{important}
Hast du einen Locktopf mit **Programmieren** geflasht, hat er eine neue PIN.
Drucke sein Etikett erst danach.
:::

## Den Workshop-Pool in der Hivora Cloud im Blick behalten

In der Liste **Pool-Geräte (offen)** siehst du alle Pool-Locktöpfe, die du
angelegt hast und die noch niemand übernommen hat.

- Mit dem Kästchen **provisioniert** hakst du ab, welche Kameramodule fertig
  vorbereitet sind. Nach einer erfolgreichen Installation setzt die Hivora Cloud
  den Haken selbst. Über der Liste steht, wie viele Locktöpfe provisioniert sind,
  zum Beispiel „2 von 4 provisioniert“.
- **Aktualisieren** lädt die Liste neu, zum Beispiel nachdem Teilnehmende ihre
  Locktöpfe übernommen haben.

Öffne **Filter**, um die Liste einzugrenzen:

- **Name**: zeigt nur Locktöpfe, deren Name so beginnt, zum Beispiel mit dem
  Namenspräfix eines Workshops.
- **Von** und **Bis**: zeigt nur Locktöpfe, die in diesem Zeitraum angelegt
  wurden.
- **Status**: **Alle**, **Einrichtung ausstehend** (der Locktopf hat sich noch
  nie bei der Hivora Cloud angemeldet), **Aktiv** (er hat sich mindestens einmal
  angemeldet) oder **Widerrufen** (er ist gesperrt).

**Zurücksetzen** hebt alle Filter wieder auf.

```{image} /_assets/cloud/workshop-pool-filter.webp
:alt: Aufgeklappter Filterbereich der Seite „Workshop-Pool vorbereiten“ in der Hivora Cloud mit den Feldern Name, Von, Bis und Status.
:width: 100%
```

Einen Pool-Locktopf widerrufen oder löschen kannst du in der Pool-Liste nicht.
Das kann nur die Plattform-Administration von Hivora.

## Einen Workshop-Locktopf als Teilnehmerin oder Teilnehmer übernehmen

Als Teilnehmerin oder Teilnehmer eines Workshops übernimmst du deinen Hivora
Sense Locktopf mit dem QR-Code auf seinem Aufkleber in dein Hivora-Cloud-Konto.

1. Scanne den QR-Code auf dem Aufkleber mit der Kamera deines Smartphones
   oder Tablets. Die Seite **Locktopf übernehmen** der Hivora Cloud öffnet sich
   und zeigt die Geräte-ID.
2. Bist du noch nicht angemeldet, klick auf **Anmelden** oder, wenn du
   noch kein Konto hast, auf **Registrieren**. Die Daten vom Aufkleber bleiben
   24 Stunden auf diesem Gerät gespeichert.
3. Nach der Anmeldung kommst du automatisch auf die Seite
   **Locktopf übernehmen** zurück, und die Hivora Cloud übernimmt den Locktopf.
   Wenn du dich neu registrierst, übernimmt die Hivora Cloud den Locktopf schon
   mit der Registrierung.
4. Die Seite meldet, dass der Locktopf deinem Konto hinzugefügt wurde. Klick
   auf **Zu meinen Locktöpfen**.

```{image} /_assets/cloud/workshop-uebernehmen.webp
:alt: Seite „Locktopf übernehmen“ der Hivora Cloud nach dem Scannen eines Aufklebers, ohne Anmeldung: Geräte-ID des Demo-Pool-Locktopfs, die hervorgehobenen Schaltflächen Anmelden und Registrieren, der Hinweis zur Speicherung für 24 Stunden und der Bereich „HornetLog-App installieren“ mit App Store und Google Play.
:width: 50%
```

Auf einem Smartphone zeigt die Seite zuerst den Hinweis, die HornetLog App zu
installieren. Mit der App koppelst du den Locktopf direkt am Gerät und siehst
seine Sichtungen.

Ohne QR-Scan geht es auch über **Meine Locktöpfe** und
**Locktopf hinzufügen** mit **Vorbereiteter Locktopf mit QR-Code**. Dort tippst
du Geräte-ID und PIN vom Aufkleber ab, wie in {doc}`/cloud/locktoepfe`
beschrieben.

Gut zu wissen:

- Sichtungen, die der Locktopf vor der Übernahme gemacht hat, gehen mit auf dein
  Konto über.
- Bestätige die E-Mail-Adresse deines neuen Kontos. Ist sie 14 Tage nach
  der Übernahme noch nicht bestätigt, geht der Locktopf zurück in den
  Workshop-Pool.
- Meldet die Seite „Dieser Locktopf kann nicht übernommen werden“, stimmt der
  Code nicht oder jemand hat den Locktopf bereits übernommen.
