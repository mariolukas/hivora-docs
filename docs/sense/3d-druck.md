---
produkt: sense
thema: 3D-Druck
gilt_fuer: "Hivora Sense (Variante Rastung liegend)"
zusammenfassung: "Wie drucke ich die Teile von Hivora Sense auf dem 3D-Drucker?"
stand: "2026-12-11"
---

# 3D-Druck

Diese Seite beschreibt, wie Sie die Druckteile von Hivora Sense drucken. Welche
Teile und Dateien Sie brauchen, steht unter {doc}`/sense/material`.

## Filament und Farbe für Hivora Sense

Für den Außeneinsatz sind **PETG** oder **ASA** besser geeignet als PLA. PLA
kann sich bei Wärme verformen und ist draußen langfristig weniger robust.

Wählen Sie **helle Farben**, zum Beispiel Weiß, Gelb, Hellgrün oder Hellgrau.
Schwarze Teile heizen sich in der Sonne so stark auf, dass sich Dach und Ständer
verformen können und die Kamera den Docht aus dem Blick verliert.

## Kameragehäuse und Ständer liegend drucken

Das Kameragehäuse und der Ständer von Hivora Sense sind für den liegenden Druck
ohne Stützstrukturen konstruiert:

1. Legen Sie beide Gehäusehälften **liegend auf ihre Außenseite** auf das
   Druckbett. Die Dateien mit `_Drucklage` sind bereits so ausgerichtet.
2. Legen Sie den Ständer (`Staender_Rast_liegend_Drucklage.stl`) **liegend auf
   die Seite**.
3. Drucken Sie ohne Stützstrukturen. An der Hinterkante des Schwalbenschwanzes
   der Gehäusehälften setzt der Slicer eventuell einen kleinen Stützpunkt. Das
   ist in Ordnung.

Drucken Sie die Gehäusehälften mit `_Kuehl` im Namen
(`Kameragehaeuse_links_liegend_Kuehl_Drucklage.stl` und
`Kameragehaeuse_rechts_liegend_Kuehl_Drucklage.stl`). Sie haben oben eine
Öffnung für den Kühlkörper, den Sie bei der Montage durch diese Öffnung auf die
XIAO-Platine kleben. Als Alternative gibt es die Hälften ohne `_Kuehl` mit einer
kleineren Öffnung oben. Drucken Sie beide Hälften aus derselben Ausführung.

:::{warning}
Die fertige Druckplatte `Rast_liegend_Buildplate.3mf` enthält noch die älteren
Gehäusehälften. Laden Sie stattdessen die STL-Dateien der beiden Hälften und
ordnen Sie sie im Slicer selbst auf dem Druckbett an.
:::

## Dach drucken

Drucken Sie das Dach von Hivora Sense (`Dach_Rast.stl`) mit einem Brim von etwa
5 mm. So haftet es besser auf dem Druckbett.

## Passung von Gehäuse und Ständer prüfen

Das Kameragehäuse von Hivora Sense rastet mit einer kleinen Rastnase in der Nut
des Ständers ein. Die beiden Gehäusehälften halten über eine Federzunge oben an
der linken Hälfte zusammen. Wie stramm beides sitzt, hängt vom Drucker und vom
Filament ab. Sitzt das Gehäuse zu locker oder zu stramm im Ständer, melden Sie
das bitte im [Hivora Community Forum](https://hivora.discourse.group/).
