---
produkt: sense
thema: FAQ
gilt_fuer: "Hivora Sense (Variante Rastung liegend)"
zusammenfassung: "Was sind häufige Fragen zum Aufbau und Betrieb von Hivora Sense?"
stand: "2026-12-11"
---

# Häufige Fragen zu Hivora Sense

Hier findest du kurze Antworten auf häufige Fragen zu Hivora Sense. Ausführliche
Hilfe bei Problemen steht unter {doc}`/sense/fehlersuche`.

## Fängt Hivora Sense Hornissen?

Nein. Hivora Sense ist ein Beobachtungsgerät. Die Hornissen nehmen am Docht Lockstoff auf,
die Kamera erkennt sie und speichert ein Foto. Danach fliegen die Tiere wieder
ab. Mehr dazu unter {doc}`/sense/einfuehrung`.

## Muss ich für Hivora Sense löten?

Nein. Die Kamera-Elektronik des Seeed Studio XIAO ESP32-S3 Sense wird nur
zusammengesteckt (siehe {doc}`/sense/kamera-vorbereiten`), alle anderen Teile
werden gesteckt, gedreht oder mit einem Kabelbinder fixiert (siehe
{doc}`/sense/montage`).

## Brauche ich einen eigenen 3D-Drucker für Hivora Sense?

Nein. Viele Vereine und Maker Spaces haben 3D-Drucker. Solche Orte findest du
auf der Karte unter <https://maker-faire.de/makerspaces/>. Welche Teile gedruckt
werden, steht unter {doc}`/sense/material`.

## Welchen Lockstoff verwende ich für Hivora Sense?

Den Lockstoff mischst du selbst aus hochprozentigem Schwarzbier, lieblichem
Weißwein und Himbeersirup zu gleichen Teilen. Die Anleitung steht unter
{doc}`/sense/lockstoff`.

## Was bedeutet die blinkende LED an Hivora Sense?

Die kleine LED auf der Hauptplatine des XIAO ESP32-S3 Sense zeigt den Zustand von Hivora Sense an.
Langsames Blinken heißt zum Beispiel, dass Hivora Sense sein eigenes WLAN
geöffnet hat. Alle Blinkmuster erklärt der Abschnitt {ref}`status-led`.

## Warum ist Hivora Sense nachts nicht erreichbar?

Wird es dunkel, geht Hivora Sense in den Nachtmodus und ruht bis zum Morgen.
In der Cloud erscheint der Locktopf dann als „offline“. Das ist normal und kein
Fehler. Details stehen unter {doc}`/sense/fehlersuche`.

## Funktioniert Hivora Sense ohne WLAN?

Ja. Ohne WLAN speichert Hivora Sense die Bilder auf der SD-Karte. Du holst sie
mit der HornetLog App per Bluetooth ab oder über die Galerie im eigenen WLAN des
Locktopfs. Die Einrichtung beschreibt {doc}`/sense/software`.

## Wie lange läuft Hivora Sense mit einer Powerbank?

Mit einer Powerbank mit 20.000 mAh läuft Hivora Sense erfahrungsgemäß bis zu
fünf Tage. Wähle in den Einstellungen den Ruhezustand „Peripherie aus“,
damit sich die Powerbank nicht abschaltet. Mehr dazu unter
{doc}`/sense/fehlersuche`.
