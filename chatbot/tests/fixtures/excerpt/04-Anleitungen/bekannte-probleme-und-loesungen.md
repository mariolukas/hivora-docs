---
type: Playbook
title: Bekannte Probleme und Lösungen
description: Fehlerbilder rund um Hivora Sense und HornetLog aus dem Community-Forum — Symptom, betroffene Version, Lösung oder Stand „offen", getrennt nach Antworten des Hivora-Teams und Nutzerberichten.
tags: [support, fehlerbilder, hivora-sense, hornetlog, forum, synchronisation, kamera]
freigabe: öffentlich
resource: https://hivora.discourse.group/
---

# Bekannte Probleme und Lösungen

Fehlerbilder, die Nutzerinnen und Nutzer im
[Community-Forum](https://hivora.discourse.group/) gemeldet haben, mit dem
Stand der Lösung (Stand 19.11.2026).

**So ist die Seite zu lesen:**

- **Lösung (Hivora-Team)** — vom Hivora-Team im Forum bestätigt oder in den
  Versionshinweisen der Gerätesoftware als behoben genannt.
- **Nutzerbericht** — Tipp oder Erfahrung, die nur andere Nutzer im Forum
  geteilt haben. Nicht vom Hivora-Team geprüft; in Antworten nur als „andere
  Nutzer berichten …" weitergeben.
- **offen** — im Forum gemeldet, keine Lösung bekannt.

Grundsätzlich gilt: Zuerst die aktuelle Gerätesoftware und die aktuelle App
installieren. Viele der folgenden Fehler sind in neueren Versionen
behoben. Wie das Update geht, steht in der
[Support-FAQ](/04-Anleitungen/support-faq.md).

## Synchronisation mit der App

### Synchronisation bricht ab oder scheitert dauerhaft

| | |
| --- | --- |
| **Symptom** | Die Synchronisation mit der App bricht am Ende ab oder klappt gar nicht mehr; die App meldet zwischendurch „0 Aufnahmen". |
| **Betroffen** | Gerätesoftware bis 1.5.x mit vielen Bildern auf der SD-Karte, App vor 1.6.0 |
| **Ursache** | Fehler in Gerätesoftware und App, der mit zunehmend voller SD-Karte auftrat. Ein Abbruch am Ende deutet nicht zwingend auf Feuchtigkeit oder einen Defekt hin. |
| **Lösung (Hivora-Team)** | App 1.6.0 und Gerätesoftware 1.6.0 zusammen beheben das Problem. Neue Aufnahmen werden in Tagesordnern abgelegt; die App bekommt ihre Liste sofort. Statt „0 Aufnahmen" meldet das Gerät jetzt, dass das Verzeichnis noch aufgebaut wird. Bricht es danach weiterhin ab, bitte beim Hivora-Team melden. |
| **Stand** | behoben ab 1.6.0; ein Nutzer bestätigt, dass die Synchronisation danach sehr gut läuft. |

Vorher schon gemildert: Version 1.5.1 machte die Synchronisation bei gut
gefüllter Karte zuverlässiger.

### Synchronisation und Live-Bild in der App gehen nicht, obwohl der Locktopf im WLAN ist

| | |
| --- | --- |
| **Symptom** | Am PC ist das Live-Bild des Locktopfs zu sehen, die App zeigt die aktuelle Version an, aber „Sync" und „Live" funktionieren nicht. PC, Handy und Locktopf sind im selben WLAN. |
| **Betroffen** | gemeldet mit App und Gerätesoftware 1.6.0 auf einem Android-Smartphone (Oktober 2026) |
| **Ursache** | ein Fehler in der App, vom Hivora-Team bestätigt |
| **Workaround (Hivora-Team)** | Über das WLAN die Einstellungsseite des Locktopfs öffnen, im Bereich „Netzwerk" unten „WLAN vergessen" klicken. Danach ist der Locktopf nicht mehr im WLAN, lässt sich aber wieder über die App synchronisieren. |
| **Stand** | **offen** (Stand 09.11.2026): noch nicht behoben, kein Termin. Bis dahin den Workaround nutzen. |

Rückfragen, die das Hivora-Team in diesem Fall gestellt hat, stehen unten unter
[Was bei Sync-Problemen erfragt wird](#was-bei-sync-problemen-erfragt-wird).

### Nach einigen Minuten an der Powerbank weder Synchronisation noch Live-Bild

| | |
| --- | --- |
| **Symptom** | Nach dem Anschließen an eine Powerbank klappen Synchronisation und Live-Bild, nach höchstens 10 Minuten nicht mehr; die Powerbank zeigt weiter Versorgung an. |
| **Betroffen** | gemeldet mit Gerätesoftware 1.5.2, Rev. B |
| **Lösung (Hivora-Team)** | sollte mit Gerätesoftware 1.6.0 behoben sein |
| **Stand** | nicht bestätigt; tritt es mit Gerätesoftware 1.6.0 oder neuer weiter auf, bitte beim Hivora-Team melden. |

Hinweis: Das Einrichtungs-WLAN schließt sich nach 5 Minuten ohne Zugriff von
selbst und lässt sich über die App per Bluetooth oder durch einen Neustart
wieder öffnen.

### Nur ein Bild wird synchronisiert

| | |
| --- | --- |
| **Symptom** | Beim Synchronisieren kommt immer nur ein Bild an, obwohl ständig Insekten am Topf sind. Locktopf am Netzteil, 128-GB-SD-Karte. |
| **Betroffen** | Version nicht genannt (Oktober 2026) |
| **Ursache** | Der Locktopf kann die SD-Karte nicht nutzen. Ohne nutzbare Karte läuft er weiter, merkt sich aber immer nur das letzte Bild; genau dieses eine Bild kommt beim Synchronisieren an. Zwei Gründe: Karten ab 64 GB sind ab Werk als exFAT formatiert, das kann der Locktopf nicht lesen; oder die Karte selbst macht Probleme, vor allem No-Name-Karten und sehr große Karten, auch wenn sie am Rechner laufen. |
| **Prüfen** | In der Galerie der Einstellungsseite fehlt die Zeile „Bilder auf der Karte: …", in der App fehlt die Anzeige des freien Speichers, und im Bereich „Log" steht `SD mount failed` bzw. `failed to mount card (13)`. |
| **Lösung (Hivora-Team)** | 1. Noch nicht abgeholte Bilder vorher sichern, denn beim Formatieren wird alles auf der Karte gelöscht. 2. Karte am Rechner als **FAT32** formatieren. Windows bietet FAT32 bei Karten über 32 GB nicht an; dafür braucht es ein Zusatzprogramm wie „guiformat" (FAT32 Format) oder Rufus. Am Mac: Festplattendienstprogramm, Format „MS-DOS-Dateisystem (FAT)". 3. Karte einsetzen und den Locktopf kurz vom Strom trennen. 4. In der Galerie prüfen, ob jetzt „Bilder auf der Karte: …" erscheint. 5. Klappt es nicht, eine andere Karte nehmen, am besten eine Markenkarte mit höchstens 32 GB; die ist ab Werk FAT32. Das reicht: Mit den Voreinstellungen speichert der Locktopf höchstens 30 Bilder pro Stunde. |
| **Stand** | Gelöst. Beim meldenden Nutzer hat eine 32-GB-Karte das Problem behoben (11.11.2026). Wird die Karte erkannt und kommt trotzdem nur ein Bild an, bitte mit der Version der Gerätesoftware beim Hivora-Team melden. |

### Locktöpfe erscheinen nicht in der App (Android)

| | |
| --- | --- |
| **Symptom** | Selbst gebaute Locktöpfe sind eingerichtet, erscheinen aber in der App auf einem Android-Telefon nicht, obwohl der Nutzer auf hivora.eu angemeldet ist. |
| **Betroffen** | gemeldet per Mail im September 2026, Versionen unbekannt |
| **Hinweis** | Die App hat keine Anmeldung; ein Konto auf hivora.eu bringt die Locktöpfe nicht in die App. Jeder Locktopf wird in der App einmal mit Geräte-ID und PIN aus den Hotspot-Zugangsdaten auf hivora.eu gekoppelt. Ob das hier die Ursache war, ist nicht bestätigt. |
| **Stand** | Noch keine bestätigte Lösung. Bitte melde dich beim Hivora-Team. |

### Synchronisation nur mit Strom

Die App kann den Locktopf nur synchronisieren, wenn er mit Strom versorgt ist,
zum Beispiel über eine Powerbank. Das ist so gewollt: Kamera und
Elektronik brauchen Strom.

## Strom und Betrieb

### Locktopf nachts „offline"

Kein Fehler: Im Nachtmodus ruht der Locktopf, ist dann weder per WLAN noch per
App erreichbar und erscheint auf hivora.eu als offline. Morgens kann es bis zu
45 Minuten dauern, bis er wieder arbeitet. Eine fälschliche
„offline"-Anzeige tagsüber wurde mit 1.5.0 behoben.

