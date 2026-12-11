---
produkt: sense
thema: Material
gilt_fuer: "Hivora Sense (Variante Rastung liegend)"
zusammenfassung: "Welche Druckteile, Kaufteile und Werkzeuge brauche ich für den Aufbau von Hivora Sense?"
stand: "2026-12-11"
---

# Material und Stückliste

Diese Seite listet alles auf, was du für den Aufbau eines Hivora Sense
brauchst: die Druckteile, die Kaufteile und das Werkzeug. Gelötet wird nichts.

## Druckteile von Hivora Sense

Diese Teile druckst du selbst oder lässt sie drucken. Wie du sie auf dem
Druckbett ausrichtest, steht unter {doc}`/sense/3d-druck`.

:::{list-table}
:header-rows: 1
:widths: 25 60 15

- - Bild
  - Teil und Druckdatei
  - Anzahl
- - ![Rendering des Standfußes: runde Bodenplatte mit zwei Bohrungen und einer Aufnahme für den Becher](/_assets/sense/montage/teile/standfuss.webp){w=120px}
  - **Standfuß**

    `Standfuss.stl`
  - 1
- - ![Rendering des Deckelrings: Ring mit Halter für den Ständer an der Rückseite](/_assets/sense/montage/teile/deckelring.webp){w=120px}
  - **Deckelring**

    `Deckelring_Standard.stl`
  - 1
- - ![Rendering des Ständers: senkrechter Pfosten mit Gabel oben und Nut für das Kameragehäuse](/_assets/sense/montage/teile/staender.webp){w=120px}
  - **Ständer**

    `Staender_Rast_liegend_Drucklage.stl`
  - 1
- - ![Rendering der linken Hälfte des Kameragehäuses mit den Lichtschlitzen für die LED](/_assets/sense/montage/teile/kameragehaeuse_links.webp){w=120px}
  - **Kameragehäuse, linke Hälfte**

    `Kameragehaeuse_links_liegend_Kuehl_Drucklage.stl`
  - 1
- - ![Rendering der rechten Hälfte des Kameragehäuses mit Antennenclip](/_assets/sense/montage/teile/kameragehaeuse_rechts.webp){w=120px}
  - **Kameragehäuse, rechte Hälfte (mit Antennenclip)**

    `Kameragehaeuse_rechts_liegend_Kuehl_Drucklage.stl`
  - 1
- - ![Rendering des Dachs: Halbkugel als Wetterschutz über der Kamera](/_assets/sense/montage/teile/dach.webp){w=120px}
  - **Dach**

    `Dach_Rast.stl`
  - 1
:::

Nimm für das Gehäuse genau die beiden Dateien aus der Tabelle. Diese
Gehäusehälften haben oben eine Öffnung, durch die du den Kühlkörper der Kamera
auf die XIAO-Platine klebst. Im Ordner liegen auch ältere Gehäusehälften, deren
Öffnung zu klein für den Kühlkörper ist. Verwende sie nicht mehr.

## Kaufteile für Hivora Sense

:::{note}
Die angegebenen Links sind nur Beispiele. Ein Kauf bei Amazon und Seeed
unterstützt das Projekt.
:::

:::{list-table}
:header-rows: 1
:widths: 22 33 10 35

- - Bild
  - Teil
  - Anzahl
  - Hinweis
- - ![Rendering des Bechers: transparenter, sich nach unten verjüngender Becher](/_assets/sense/montage/teile/becher.webp){w=120px}
  - Becher (100-ml-Urinbecher)
  - 1
  - Erhältlich in der Apotheke oder bei [Amazon.de](https://amzn.to/4uyTTnX).
- - ![Rendering des Becherdeckels: flacher runder Schraubdeckel mit Schlitz in der Mitte](/_assets/sense/montage/teile/becherdeckel.webp){w=120px}
  - Becherdeckel (Schraubdeckel des Bechers)
  - 1
  - Gehört zum Becher. Der Docht steckt in einem Schlitz in der Mitte des Deckels.
- - ![Rendering des Dochts: grüner Streifen aus Schwammtuch mit Rautenmuster](/_assets/sense/montage/teile/docht.webp){w=120px}
  - Docht aus Schwammtuch
  - 1
  - Ein Streifen, den du aus einem Schwammtuch (Spültuch) schneidest. Richtwert aus dem 3D-Modell: etwa 1 cm breit und 7–8 cm lang, passend zum Schlitz im Deckel. Er reicht vom Becherboden bis knapp über den Deckel.
- - ![Rendering der Elektronik: XIAO-Platine mit aufgesteckter Kameraplatine](/_assets/sense/montage/teile/elektronik.webp){w=120px}
  - Seeed Studio XIAO ESP32-S3 Sense
  - 1
  - Hauptplatine, Kameraplatine mit Kamera, Kühlkörper (10 × 10 mm, selbstklebend) und WLAN-Antenne sind im Lieferumfang.
:::

:::{note}
Der Ständer muss zur Kamera passen. Der Ständer aus der Tabelle ist für die
Kameras OV3660 und OV5640. Neue XIAO ESP32-S3 Sense werden mit der OV5640
geliefert. Für die ältere OV2640 gibt es einen eigenen Ständer
(`Staender_Rast_liegend_REV_A_Drucklage.stl`). Er ist 20,5 mm länger, damit die
Kamera im richtigen Abstand zum Docht sitzt. Welche Kamera verbaut ist, steht
unter {ref}`kamera-revision`.
:::

Bezugsquellen für den **Seeed Studio XIAO ESP32-S3 Sense**:

- [Seeed Studio](https://www.seeedstudio.com/XIAO-ESP32S3-Sense-p-5639.html?sensecap_affiliate=ZEBpOxG&referring_service=link) – Promo Code: TURU7V1M
- [Amazon.de](https://amzn.to/4uWFQJw)
- [Reichelt](https://www.reichelt.de/de/de/shop/produkt/xiao_esp32s3_sense_wifi_bt_kamera_ov3660_ohne_header-358353)
- [AliExpress](https://de.aliexpress.com/item/1005010129797593.html)

Außerdem brauchst du:

- **microSD-Karte** für die Aufnahmen, zum Beispiel bei
  [Amazon.de](https://amzn.to/4gdnuPU). Sie ist beim XIAO ESP32-S3 Sense nicht
  dabei.
- **USB-C-Kabel** als Datenkabel, nicht nur als Ladekabel, zum Beispiel bei
  [Amazon.de](https://amzn.to/4gdnuPU). Ein dünnes, abgewinkeltes Kabel drückt
  weniger gegen das Dach.
- **Kabelbinder**, um den Deckelring am Deckel zu fixieren.
- **Stromversorgung**, zum Beispiel USB-Netzteil oder Powerbank.

## Selbst gemacht: Lockstoff für Hivora Sense

Den Lockstoff mischst du selbst an. Zutaten und Mischung stehen unter
{doc}`/sense/lockstoff`.

## Werkzeug für den Aufbau von Hivora Sense

- 3D-Drucker oder Zugang zu gedruckten Teilen
- Schere oder Seitenschneider für den Kabelbinder
- Computer mit Internetzugang und USB-C-Anschluss oder Adapter, um die Firmware
  zu installieren (siehe {doc}`/sense/software`)
- Smartphone oder Laptop zum Testen der Verbindung

Kein 3D-Drucker? In Deutschland gibt es viele Vereine, Maker Spaces und andere
Orte mit Zugang zu 3D-Druckern. Solche Orte findest du auf der Karte unter
<https://maker-faire.de/makerspaces/>.
