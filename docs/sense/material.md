---
produkt: sense
thema: Material
zusammenfassung: "Welches Material brauche ich für den Aufbau eines Hivora-Sense-Locktopfs?"
stand: "2026-11-09"
---

# Material

Dieser Abschnitt listet auf, welches Material für den Aufbau eines
Hivora-Sense-Locktopfs benötigt wird und wo es bezogen werden kann. Der Fokus
liegt auf einem einfachen, nachbaubaren Aufbau mit handelsüblichen Komponenten,
die nicht angelötet werden müssen.

## Benötigte Teile

Für einen einfachen Aufbau werden voraussichtlich folgende Komponenten benötigt:

:::{note}
Die angegebenen Links sind nur Beispiele. Ein Kauf bei Amazon und Seeed
unterstützt das Projekt.
:::

- Ein Behälter für den Locktopf (Urinbecher)

  - Apotheke
  - [Amazon.de](https://amzn.to/4uyTTnX)

- **Seeed Studio XIAO ESP32-S3 Sense**

  - [Seeed Studio](https://www.seeedstudio.com/XIAO-ESP32S3-Sense-p-5639.html?sensecap_affiliate=ZEBpOxG&referring_service=link) – Promo Code: TURU7V1M
  - [Amazon.de](https://amzn.to/4uWFQJw)
  - [Reichelt](https://www.reichelt.de/de/de/shop/produkt/xiao_esp32s3_sense_wifi_bt_kamera_ov3660_ohne_header-358353)
  - [AliExpress](https://de.aliexpress.com/item/1005010129797593.html)

- USB-C-Kabel

  - [Amazon.de](https://amzn.to/4gdnuPU)

- Stromversorgung, zum Beispiel USB-Netzteil, Powerbank oder Solarlösung

- microSD-Karte

  - [Amazon.de](https://amzn.to/4gdnuPU)

- Gehäuse oder 3D-Druckteile

  - [Thingiverse](https://www.thingiverse.com/thing:7349629) (kostenlos)
  - [Printables](https://www.printables.com/model/1714933-hivora-sense-ai-asian-hornet-bait-station) (kostenlos)

- optional Kabelbinder oder anderes Befestigungsmaterial

:::{note}
Beim **Seeed Studio XIAO ESP32-S3 Sense** sind alle Teile (Hauptplatine,
Kameraplatine, Kühlkörper, WiFi-Antenne) enthalten – mit Ausnahme der
SD-Karte.
:::

## Benötigte Werkzeuge

Je nach Aufbau können hilfreich sein:

- 3D-Drucker oder Zugriff auf gedruckte Teile
- Computer mit Internetzugang und USB-C-Anschluss oder Adapter
- Smartphone oder Laptop zum Testen der Verbindung

Kein 3D-Drucker? Kein Problem! In Deutschland gibt es unzählige Vereine, Maker
Spaces oder andere Organisationen mit Zugang zu 3D-Druckern. Solche Orte findet
man auf der Karte unter <https://maker-faire.de/makerspaces/>.

## 3D-Druck

:::{note}
Für den Außeneinsatz sind Materialien wie **PETG** oder **ASA** meist besser
geeignet als PLA. PLA kann sich bei Wärme verformen und ist langfristig
draußen weniger robust.

Außerdem sollten **helle Farben** (z. B. Weiß, Gelb, Hellgrün oder Hellgrau)
gewählt werden. Schwarze Teile heizen sich in der Sonne so stark auf, dass
sich Dach und Ständer verformen können und die Kamera den Docht aus dem Blick
verliert.
:::

:::{important}
Für den Ständer gibt es zwei Varianten, passend zum verbauten Kameramodul
(siehe {ref}`kamera-revision`):

- **Rev. A** (ältere Kamera OV2640): Standard-Ständer
- **Rev. B** (neuere Kamera OV3660): `stand_REV_B.stl` – etwas kürzer, damit
  die Kamera näher am Docht sitzt und das größere Sichtfeld ausgeglichen wird

Neu gekaufte Module sind in der Regel Rev. B.
:::

Ergänzend gibt es einen kleinen **Aufsteller**, da der hohe Aufbau den
Schwerpunkt des Locktopfs verlagert und ein leichter Becher sonst schnell
umkippt. Für Gläser mit 250 g gibt es zusätzlich einen passenden Deckelring
(`Deckel_Ring_Neutralglas_250.stl`). Alle Dateien liegen bei den übrigen
Druckteilen.

Ständer und Gehäuseteile müssen mit Support gedruckt werden. Beim Dach wird ein
Brim von 5 mm empfohlen, um eine bessere Haftung am Druckbett zu erhalten.

Orientierungshilfe zum Ausrichten der Teile auf dem Druckbett des 3D-Druckers:

```{image} /_assets/sense/02-bildschirmfoto-2026-06-12-um-22-48-50.jpeg
:alt: Orientierung der Teile auf dem Druckbett
:width: 80%
```

Die Druckdateien stehen kostenlos auf [Thingiverse](https://www.thingiverse.com/thing:7349629) und [Printables](https://www.printables.com/model/1714933-hivora-sense-ai-asian-hornet-bait-station)
zur Verfügung.
