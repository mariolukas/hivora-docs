---
produkt: sense
thema: 3D-Druck
gilt_fuer: "Hivora Sense (Variante Rastung liegend)"
zusammenfassung: "Wie drucke ich die Teile von Hivora Sense auf dem 3D-Drucker?"
stand: "2026-12-11"
---

# 3D-Druck

Diese Seite beschreibt, wie du die Druckteile von Hivora Sense druckst. Welche
Teile und Dateien du brauchst, steht unter {doc}`/sense/material`.

## Filament und Farbe für Hivora Sense

Für den Außeneinsatz sind **PETG** oder **ASA** besser geeignet als PLA. PLA
kann sich bei Wärme verformen und ist draußen langfristig weniger robust.

Wähle **helle Farben**, zum Beispiel Weiß, Gelb, Hellgrün oder Hellgrau.
Schwarze Teile heizen sich in der Sonne so stark auf, dass sich Dach und Ständer
verformen können und die Kamera den Docht aus dem Blick verliert.

## Kameragehäuse und Ständer liegend drucken

Das Kameragehäuse und der Ständer von Hivora Sense sind für den liegenden Druck
ohne Stützstrukturen konstruiert:

1. Leg beide Gehäusehälften **liegend auf ihre Außenseite** auf das
   Druckbett. Die Druckdateien sind bereits so ausgerichtet.
2. Leg den Ständer **liegend auf die Seite**.
3. Drucke ohne Stützstrukturen. An der Hinterkante des Schwalbenschwanzes
   der Gehäusehälften setzt der Slicer eventuell einen kleinen Stützpunkt. Das
   ist in Ordnung.

Nimm für das Gehäuse genau die beiden Dateien, die unter
{doc}`/sense/material` stehen. Diese Gehäusehälften haben oben eine Öffnung,
durch die du bei der Montage den Kühlkörper auf die XIAO-Platine klebst. Im
Ordner liegen auch ältere Gehäusehälften, deren Öffnung zu klein für den
Kühlkörper ist. Verwende sie nicht mehr.

## Alle Teile auf einer Druckplatte

Für den Bambu Lab A1 mini gibt es eine fertige Druckplatte mit allen
Druckteilen von Hivora Sense: `Hivora_Sense_Druckplatte_A1mini.3mf`. Sie
enthält Dach, Standfuß, Deckelring, Ständer und die beiden Gehäusehälften,
jeweils schon richtig ausgerichtet. Eingestellt sind PETG und eine
Schichthöhe von 0,16 mm, das Dach hat einen Brim von 5 mm. Der Druck dauert
etwa drei Stunden und braucht rund 65 g Filament.

```{image} /_assets/sense/3d-druck/druckplatte.webp
:alt: Rendering der Druckplatte: Dach als Halbkugel mit der Wölbung nach oben, Standfuß mit dem Becherhalter nach oben, Deckelring umgedreht mit den Ösen auf dem Druckbett, Ständer und beide Gehäusehälften liegend mit der Innenseite nach oben auf dem quadratischen Druckbett
:width: 80%
```

Hast du noch die ältere Kamera OV2640, nimm die Druckplatte
`Hivora_Sense_Druckplatte_A1mini_REV_A.3mf`. Sie enthält statt des normalen
Ständers den längeren Ständer für die OV2640. Er liegt schräg auf der Platte,
weil er sonst nicht darauf passt.

```{image} /_assets/sense/3d-druck/druckplatte-rev-a.webp
:alt: Rendering der Druckplatte für die Kamera OV2640: gleiche Teile wie oben, der längere Ständer liegt schräg rechts unten, die beiden Gehäusehälften liegen links und rechts davon
:width: 80%
```

Den Deckelring druckst du umgedreht, sodass seine Ösen auf dem Druckbett
liegen. Druckst du auf einem anderen Drucker, richte die Teile so aus wie im
Bild.
Die ältere Druckplatte `Rast_liegend_Buildplate.3mf` enthält noch die alten
Gehäusehälften. Verwende sie nicht mehr.

## Dach drucken

Drucke das Dach von Hivora Sense (`Dach_Rast.stl`) mit einem Brim von etwa
5 mm. So haftet es besser auf dem Druckbett.

## Passung von Gehäuse und Ständer prüfen

Das Kameragehäuse von Hivora Sense rastet mit einer kleinen Rastnase in der Nut
des Ständers ein. Die beiden Gehäusehälften halten oben über einen Haken an der
linken Hälfte zusammen, der unter eine Lippe der rechten Hälfte greift. Wie stramm beides sitzt, hängt vom Drucker und vom
Filament ab. Sitzt das Gehäuse zu locker oder zu stramm im Ständer, melde
das bitte im [Hivora Community Forum](https://hivora.discourse.group/).
