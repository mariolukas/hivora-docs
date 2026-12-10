---
produkt: sense
thema: Aufbau
gilt_fuer: "Hivora Sense (Variante Rastung liegend)"
zusammenfassung: "Wie bereite ich die Kamera-Elektronik des Hivora Sense vor dem Einbau ins Gehäuse vor?"
stand: "2026-12-10"
---

# Kamera vorbereiten

Bevor die Kamera in das Gehäuse von Hivora Sense kommt, stecken Sie die
Elektronik des **Seeed Studio XIAO ESP32-S3 Sense** zusammen. Dafür brauchen Sie
kein Werkzeug und keinen Lötkolben. Danach geht es weiter mit der
{doc}`/sense/montage`.

## Teile der Kamera bereitlegen

Legen Sie alle Teile des XIAO ESP32-S3 Sense bereit. Bis auf die microSD-Karte
sind alle Teile im Lieferumfang:

- kleine Hauptplatine mit USB-C-Buchse
- Kameraplatine mit Kamera und SD-Kartenslot
- Kühlkörper
- WLAN-Antenne (flache Antenne mit Kabel)
- microSD-Karte (nicht im Lieferumfang)

```{image} /_assets/sense/de/kamera/xiao-esp32-s3-sense-lieferumfang.jpeg
:alt: Einzelteile des XIAO ESP32-S3 Sense nebeneinander: microSD-Karte, Hauptplatine mit USB-C-Buchse, Kameraplatine mit Kamera, Kühlkörper und flache WLAN-Antenne mit Kabel
:width: 90%
```

## Schutzfolie von der Kameralinse entfernen

Im Auslieferungszustand klebt auf der Linse der Kamera eine kleine Schutzfolie.
Ziehen Sie diese Folie ab. Mit Folie bleibt das Bild von Hivora Sense unscharf.

```{image} /_assets/sense/de/kamera/schutzfolie-auf-der-linse.jpeg
:alt: Kameraplatine des XIAO ESP32-S3 Sense in der Verpackung, ein Pfeil zeigt auf die grüne Schutzfolie an der Kameralinse
:width: 50%
```

## WLAN-Antenne an die Hauptplatine stecken

1. Legen Sie die Hauptplatine so hin, dass die USB-C-Buchse nach unten zeigt.
2. Setzen Sie den runden Stecker der WLAN-Antenne auf den Anschluss an der
   oberen rechten Ecke der Hauptplatine.
3. Drücken Sie den Stecker mit leichtem Druck auf, bis er fest sitzt.

```{image} /_assets/sense/de/kamera/wlan-antenne-anstecken.jpeg
:alt: Hauptplatine des XIAO ESP32-S3 Sense mit USB-C-Buchse unten, ein Pfeil zeigt auf den Antennenstecker oben rechts
:width: 60%
```

## Hauptplatine und Kameraplatine zusammenstecken

Hauptplatine und Kameraplatine haben je einen Steckverbinder. Stecken Sie beide
Platinen mit sanftem Druck aufeinander, bis sie fest verbunden sind.

```{image} /_assets/sense/de/kamera/platinen-zusammenstecken.jpeg
:alt: Kameraplatine und Hauptplatine nebeneinander, ein gebogener Pfeil zeigt, wie die beiden Steckverbinder aufeinandergesteckt werden
:width: 60%
```

```{image} /_assets/sense/de/kamera/platinen-gestapelt.jpeg
:alt: Die zusammengesteckten Platinen des XIAO ESP32-S3 Sense mit Kamera oben und angeschlossener WLAN-Antenne
:width: 60%
```

## microSD-Karte einstecken

Schieben Sie die microSD-Karte in den Slot unter der Kamera. Die Karte ragt
danach sichtbar aus dem Slot heraus. Der Slot ist nicht dafür gemacht, die Karte
ganz zu versenken.

```{image} /_assets/sense/de/kamera/sd-karte-einstecken.jpeg
:alt: Zusammengesteckte Platinen des XIAO ESP32-S3 Sense, Pfeile zeigen auf den Slot unter der Kamera und die halb eingesteckte microSD-Karte
:width: 60%
```

## Kühlkörper aufkleben

Kleben Sie den Kühlkörper auf die Hauptplatine des XIAO ESP32-S3 Sense.
Montieren Sie den Kühlkörper unbedingt, denn in der Sommersonne wird es im
Gehäuse sehr warm. Im Gehäuse sitzt der Kühlkörper oben in der Öffnung.

```{image} /_assets/sense/de/kamera/kuehlkoerper-altes-gehaeuse.jpeg
:alt: Kühlkörper oben in der Öffnung eines geschlossenen grünen Kameragehäuses, daneben die WLAN-Antenne
:width: 50%
```

:::{note}
Dieses Foto zeigt noch das ältere Kameragehäuse. Beim aktuellen Gehäuse haben
die Hälften mit `_Kuehl` im Dateinamen oben eine passende Öffnung für den
Kühlkörper (siehe {doc}`/sense/3d-druck`).
:::

Die vorbereitete Elektronik legen Sie danach in die rechte Gehäusehälfte. Das
beschreibt die {doc}`/sense/montage` ab dem Schritt „Elektronik einlegen“.
