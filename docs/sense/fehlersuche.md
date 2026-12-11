---
produkt: sense
thema: Fehlersuche
gilt_fuer: "Hivora Sense (Variante Rastung liegend)"
zusammenfassung: "Was tue ich, wenn der Hivora-Sense-Locktopf nicht wie erwartet funktioniert?"
stand: "2026-12-11"
---

# Problembehebung

Dieser Abschnitt fasst häufige Probleme und Lösungsansätze rund um Aufbau,
Installation und Betrieb des Hivora-Sense-Locktopfs zusammen.

(status-led)=

## Die Status-LED verstehen

Der Locktopf zeigt seinen Zustand über eine kleine LED auf der Hauptplatine des XIAO ESP32-S3 Sense an.
Damit lässt sich ohne Computer und ohne App erkennen, ob alles in Ordnung ist –
ein Blick auf den Locktopf genügt.

:::{list-table}
:header-rows: 1
:widths: 32 40 28

- - Was die LED macht
  - Was das bedeutet
  - Was zu tun ist
- - **Aus**
  - Alles in Ordnung. Der Locktopf beobachtet und wartet auf Besuch. Das ist
    der normale Zustand im Betrieb – auch nachts.
  - Nichts. Alles läuft.
- - **Kurz aufblitzen** (einmal, sehr kurz)
  - Es wurde eine Asiatische Hornisse erkannt und ein Bild gespeichert.
  - Nichts. Praktisch beim Ausrichten der Kamera: So sieht man sofort, ob
    der Locktopf wirklich auslöst.
- - **Langsames Blinken** (gemächlich, etwa im Sekundentakt)
  - Der Locktopf hat sein eigenes WLAN geöffnet. In diesem Zustand kann man
    sich mit ihm verbinden, um ihn einzurichten oder Bilder abzuholen.
  - Nichts, wenn der Locktopf gerade eingerichtet wird. Das eigene WLAN wird
    bei jedem Start automatisch geöffnet.
- - **Dreimal kurz blinken, danach bleibt sie aus**
  - Es ist dunkel geworden: Der Locktopf geht in den Nachtmodus und ruht bis
    zum Morgen.
  - Nichts. Am nächsten Morgen wacht der Locktopf von selbst wieder auf.
- - **Schnelles, hektisches Dauerblinken**
  - Störung beim Start – der Locktopf konnte zum Beispiel die Kamera nicht
    in Betrieb nehmen. In diesem Zustand wird **nicht** überwacht.
  - Stromversorgung kurz trennen und wieder herstellen. Blinkt es danach
    erneut schnell, siehe {ref}`status-led-fehler`.
:::

:::{note}
Die LED sitzt auf der Hauptplatine des XIAO ESP32-S3 Sense im Kameragehäuse. Ihr Licht
siehst du durch die drei Lichtschlitze seitlich am Kameragehäuse, unter dem
Dach. Solche Lichtschlitze gibt es auf beiden Seiten des Gehäuses. Das Licht
ist schwach: Schau von nahem und von schräg unten unter das Dach.

```{image} /_assets/sense/montage/led-fenster.webp
:alt: Rendering von schräg unten unter das Dach von Hivora Sense: ein oranger Pfeil zeigt auf die drei kleinen waagerechten Lichtschlitze seitlich am Kameragehäuse, durch die das Licht der LED zu sehen ist
:width: 70%
```

Eine zusätzliche, dauerhaft leuchtende rote LED direkt daneben ist die
Betriebs- bzw. Ladeanzeige des Moduls – sie sagt nichts über den Zustand der
Software aus.
:::

Wenn mehrere Dinge gleichzeitig zutreffen, hat die Störungsanzeige immer
Vorrang: Blinkt die LED schnell, bleibt auch das kurze Aufblitzen bei
Erkennungen aus. Ansonsten unterbricht ein Aufblitzen das langsame Blinken nur
ganz kurz, danach blinkt die LED wie zuvor weiter.

(status-led-fehler)=

## Schnelles Dauerblinken – was tun?

Blinkt die LED nach einem Neustart weiterhin schnell, hilft folgende
Reihenfolge:

1. Sitzt die Kamera richtig? Das flache Kamerakabel muss sauber und vollständig
   im Steckplatz des Moduls stecken (siehe {doc}`/sense/kamera-vorbereiten`).
2. Ist die Stromversorgung stabil? Ein schwaches Netzteil oder ein reines
   Ladekabel ohne Datenleitungen kann einen Fehlstart verursachen.
3. Hilft beides nicht, die Software über den Cloud-Installer erneut
   installieren (siehe {doc}`/sense/software`).

(serielle-tastenkuerzel)=

## Tastenkürzel im seriellen Monitor

Für die Fehlersuche am Schreibtisch lässt sich der Locktopf per USB an den
Computer hängen und über einen seriellen Monitor (115200 Baud) beobachten. Dort
schreibt die Firmware mit, was sie gerade tut – und einzelne Tastendrücke
schalten Funktionen sofort um, ohne die Software neu zu installieren und ohne
den Umweg über das Einrichtungs-WLAN.

Die Taste wird einfach in das Monitorfenster getippt, **ohne Enter**. Groß- und
Kleinschreibung spielt keine Rolle.

:::{list-table}
:header-rows: 1
:widths: 12 30 58

- - Taste
  - Schaltet um
  - Wozu das gut ist
- - `w`
  - WLAN an/aus
  - Schaltet Funk komplett ab: eigenes WLAN geschlossen, Verbindung zum
    Heimnetz getrennt. Beim Wiedereinschalten verhält sich der Locktopf wie
    nach einem Neustart.
- - `b`
  - Bluetooth an/aus
  - Bluetooth wird für die HornetLog App gebraucht. Ausschalten gibt Speicher
    frei – hilfreich, wenn der Locktopf unter Last instabil wirkt.
- - `c`
  - Kamera an/aus
  - Legt den Bildsensor schlafen. Solange die Kamera aus ist, wird auch nicht
    erkannt.
- - `k`
  - Erkennung an/aus
  - Schaltet nur die KI-Erkennung ab. Kamera und Live-Bild laufen weiter –
    praktisch zum Ausrichten der Kamera ohne ständige Auslöser.
- - `d`
  - Ausführliche Protokolle an/aus
  - Zeigt zusätzlich die laufende Erkennung mit Einzelwerten. Standardmäßig
    aus, weil es sehr viel Text erzeugt.
- - `r`
  - Neustart
  - Startet den Locktopf neu, ohne die Stromversorgung zu trennen.
- - `s`
  - Status anzeigen
  - Eine Zeile mit dem Zustand aller Funktionen und dem freien Speicher.
    Erste Anlaufstelle, wenn etwas nicht wie erwartet läuft.
- - `h` oder `?`
  - Hilfe
  - Zeigt diese Tastenliste erneut an (sie erscheint auch einmal beim Start).
:::

:::{note}
Keine dieser Umschaltungen wird gespeichert. Nach einem Neustart oder nach
dem Trennen der Stromversorgung ist wieder alles im Normalzustand.
:::

Ist der Locktopf gerade im Nachtmodus (siehe {ref}`status-led`), wecken die
Tasten `w`, `b`, `c` und `k` ihn auf, statt etwas umzuschalten. `d`,
`r`, `s` und `h` funktionieren wie gewohnt. Ruht der Locktopf im
stromsparenden Tiefschlaf, reagiert er auf gar keine Taste – dann weckt ihn nur
ein Druck auf den BOOT-Taster des Kameramoduls.

## Erste Beobachtungen prüfen

Nach der ersten Inbetriebnahme sollte regelmäßig geprüft werden:

- Sind Bilder verwertbar?
- Gibt es Fehlalarme?
- Ist der Lockstoff noch vorhanden?
- Beschlägt die Kamera?
- Bleibt die Stromversorgung stabil?
- Ist das Gehäuse dicht?
- Muss die Kamera neu ausgerichtet werden?

Erfahrungen aus dem Außeneinsatz sind besonders wertvoll. Wenn du etwas
beobachtest, teile es gerne im [Hivora Community Forum](https://hivora.discourse.group/).

## Software-Installation

- **Serieller Port nicht sichtbar**: USB-Kabel (Datenkabel, nicht nur Ladekabel)
  und Browserrechte für WebSerial prüfen.
- **Flash-Vorgang fehlgeschlagen**: Verbindung trennen, Gerät neu starten und
  den Vorgang erneut ausführen.
- **Keine Gerätedaten nach dem Flash**: Baudrate und Board-Profil im Installer
  verifizieren.
- **Browser unterstützt WebSerial nicht**: Ein aktuelles Chromium-basiertes
  Release verwenden (empfohlen: Google Chrome).
- **Mehrere Geräte in der Portauswahl**: Alle anderen USB-Geräte vom Computer
  trennen, sodass nur noch das Kameramodul übrig bleibt.

## XIAO ESP32-S3 nicht mehr erreichbar (Firmware-Recovery)

In seltenen Fällen kann es vorkommen, dass ein Seeed Studio XIAO ESP32-S3 Sense
nach fehlgeschlagenen Flash-Versuchen weder unter Windows noch unter macOS
zuverlässig erkannt wird. Abhilfe schafft dann eine Wiederherstellung über den
browserbasierten Meshtastic-Flasher (Community-Tipp von *Einhorndg*, siehe
[Original-Beitrag im Hivora-Forum](https://hivora.discourse.group/t/aufbauanleitung-hivora-sense-locktopf/12/8)):

1. Mit **Google Chrome** den Meshtastic-Flasher öffnen:
   <https://flasher.meshtastic.org>
2. Das Seeed-Studio-XIAO-ESP32-S3-Modul mit **gedrücktem BOOT-Taster**
   (sehr klein) per USB anschließen.
3. „Zielgerät auswählen“ aufrufen. Der *Seeed Studio XIAO ESP32-S3* findet sich
   ganz unten in der Abteilung „Eigenbaugeräte“.
4. Eine Firmware auswählen (z. B. die aktuell vorgeschlagene Beta) und den
   Anweisungen folgen.
5. Modul von USB trennen, nach ca. 5 Sekunden mit **gedrückter BOOT-Taste**
   wieder einschalten.
6. Anschließend über [hivora.eu](https://hivora.eu/) einen neuen Locktopf
   anlegen und die Hivora-Sense-Firmware erneut installieren.

## Hardware / Aufbau

- **Gerät startet nicht**: Stromversorgung und USB-C-Kabel kontrollieren
  (Datenkabel verwenden).
- **Kein Bild / schlechte Bildqualität**: Prüfen, ob die Schutzfolie von der
  Linse entfernt wurde und das Kameragehäuse in der Nut des Ständers
  eingerastet ist.
- **Kamera beschlägt / Kondensation**: Auf ausreichende Belüftung und Dichtheit
  des Gehäuses achten.
- **WLAN-Verbindung instabil**: Festen Sitz des Antennensteckers auf der
  Hauptplatine prüfen und ob die flache Antenne im Antennenclip am Gehäuse
  sitzt (siehe {ref}`montage-antenne`).
- **Keine Sichtungen auf der SD-Karte**: Prüfen, ob die SD-Karte korrekt im Slot
  unter dem Kameramodul sitzt (sie ragt sichtbar heraus).
- **Dach oder Ständer verformen sich in der Sonne**: Schwarze Druckteile werden
  im Sommer sehr heiß, das Dach neigt sich nach vorne und die Kamera verliert
  den Docht aus dem Blick. Teile in einer hellen Farbe aus PETG oder ASA drucken
  (siehe {doc}`/sense/3d-druck`) und den Kühlkörper der Kamera unbedingt
  montieren (siehe {ref}`montage-kuehlkoerper`).
- **Locktopf kippt um**: Der hohe Aufbau verlagert den Schwerpunkt. Der
  Standfuß hat zwei Bohrungen, mit denen er sich auf einer Unterlage
  festschrauben lässt.
- **Lockstoff ist schnell leer**: Vor allem ab Hochsommer trinken Wespen einen
  kleinen Urinbecher teils innerhalb eines Tages leer. Den Füllstand dann
  häufiger prüfen und nachfüllen (siehe {doc}`/sense/lockstoff`).
- **Kameragehäuse sitzt zu locker oder zu stramm im Ständer**: Die Passung der
  Rastnase hängt vom Drucker und vom Filament ab. Bitte im
  [Hivora Community Forum](https://hivora.discourse.group/) melden.
- **USB-C-Kabel drückt gegen das Dach**: Steife Kabel üben eingesteckt Druck
  auf das Dach aus. Das Kabel muss in der Kabeltasche des Dachs liegen. Ein
  dünnes, abgewinkeltes USB-C-Kabel schafft zusätzlich Abhilfe.

(kamera-revision)=

## Kameramodul und Bildqualität

Seeed Studio hat beim XIAO ESP32-S3 Sense mehrfach das Kameramodul gewechselt.
Welche Kamera verbaut ist, hat großen Einfluss auf das Bild und damit auf die
Erkennung:

:::{list-table}
:header-rows: 1
:widths: 18 22 60

- - Revision
  - Kamera
  - Hinweise
- - **Rev. A**
  - OV2640
  - Ältere Module.
- - **Rev. B**
  - OV3660
  - Größeres Sichtfeld. Benötigt ggf. eine Fokus-Einstellung (siehe unten).
- - –
  - OV5640 (Fixfokus)
  - Neueste Module, die Seeed inzwischen mit dem XIAO ESP32-S3 Sense
    ausliefert. Das mitgelieferte OV5640-Modul hat immer einen festen Fokus,
    keinen Autofokus. Wird von der aktuellen Firmware unterstützt.
- - –
  - OV5640 (Autofokus)
  - Wird von Seeed nur als separates Zubehör verkauft, nicht mit dem
    XIAO ESP32-S3 Sense. Wird von der aktuellen Firmware unterstützt.
:::

Die Revision wird in der HornetLog App nach einer Synchronisation in der
Locktopf-Kachel angezeigt (z. B. „Rev. B – FW 1.6.0“). Sie steht außerdem auf
dem Flachbandkabel der Kamera.

Der Ständer muss zur Kamera passen. Für Rev. B und die OV5640-Module nimmst du
den normalen Ständer, für Rev. A (OV2640) den längeren Ständer für die OV2640
(siehe {doc}`/sense/material`). Mit dem falschen Ständer sitzt die Kamera im
falschen Abstand zum Docht und Hornissen werden schlechter erkannt.

Die beiden OV5640-Varianten sind nur an der Bauform zu unterscheiden: Das
Kameramodul mit Autofokus ist länger als das mit festem Fokus. Eine
Kennzeichnung auf dem Flachbandkabel gibt es bisher nicht.

- **Keine Bilder, Hornissen werden nicht erkannt**: Die neueste Firmware
  installieren (siehe {doc}`/sense/software`) und im Live-Bild prüfen, ob der
  Docht scharf und mittig im Bild ist.
- **Bild ist unscharf**: Zuerst prüfen, ob die Schutzfolie von der Linse
  entfernt wurde – das wird erstaunlich oft vergessen. Danach den Fokus wie
  unter {ref}`fokus-einstellen` beschrieben anpassen.
- **Bild ist spiegelverkehrt oder gedreht**: Die Bildrichtung (spiegeln,
  drehen) lässt sich in der Weboberfläche des Locktopfs im Tab „Kamera“
  einstellen.
- **Bild ist violett überstrahlt**: Deutet auf ein defektes Kameramodul hin,
  z. B. nach Überhitzung. Kamera tauschen.
- **Live-Bild prüfen**: Die aktuelle HornetLog App zeigt ein Live-Bild der
  Kamera. Alternativ ist es in der Weboberfläche des Locktopfs im Tab
  „Kamera“ zu sehen. So lässt sich die Ausrichtung auf den Docht kontrollieren.

(fokus-einstellen)=

### Fokus der Kamera einstellen

Die Linse der OV3660-Kamera lässt sich durch Drehen scharf stellen. Dafür gibt
es ein druckbares Werkzeug in zwei Größen sowie eine Einspannung für das
Kameramodul ([Forumsbeitrag mit den Dateien](https://hivora.discourse.group/t/schlechte-bildqualitaet-falsche-bestimmung-keine-synchonisation-moeglich/37/5)):

- Die **große Version** ragt über das Kameragehäuse hinaus und lässt sich auch
  im montierten Zustand gut drehen.
- Die **kleinere Version** funktioniert ebenfalls im montierten Zustand, ist
  aber etwas schwerer zu drehen.
- Die **Einspannung** hält das ausgebaute Kameramodul fest, damit es beim
  Drehen an der Linse nicht beschädigt wird. Ist die Kamera im Gehäuse
  eingebaut, wird sie nicht benötigt.

Vorgehen:

1. Das Live-Bild der Kamera öffnen (App oder Weboberfläche).
2. Das Werkzeug auf die Linse setzen und vorsichtig drehen. Beim ersten Drehen
   ist ein leichter Widerstand zu spüren, da die Linse mit einem Klebepunkt
   fixiert ist. Ein leises Knacken beim Aufbrechen des Klebepunkts ist normal.
3. Die Linse in kleinen Schritten hinein- oder herausdrehen und nach jedem
   Schritt das Live-Bild kontrollieren, bis der Docht scharf ist.

## Erkennung

- **Wespen oder Europäische Hornissen werden als Asiatische Hornisse
  erkannt**: Fehlerkennungen kommen bei so kleinen KI-Modellen vor. Das Modell
  wird laufend mit den eingesandten Bildern nachtrainiert und kommt mit neuen
  Firmware-Versionen auf den Locktopf. Falsch erkannte Bilder bitte **nicht
  löschen**, sondern synchronisieren – gerade sie helfen beim Training.
- **Empfindlichkeit anpassen**: Im Tab „KI“ der Weboberfläche lassen sich die
  Empfindlichkeit (Vorsichtig, Normal, Empfindlich), die Anzahl der Bilder pro
  Stunde und die gespeicherten Arten einstellen. Abgewählte Arten werden weder
  gespeichert noch gemeldet.
- **Tiere sind schlecht im Bild**: Den Docht weiter in den Deckel ziehen, sodass
  er nur 2–3 mm herausragt. Die Tiere laufen dann flach darüber und sind in voller Länge im Bild.
  Alternativ kann ein Streifen Schwammtuch durch zwei Löcher im Deckel gezogen
  werden, der flach auf dem Deckel aufliegt.
- **Hunderte gleiche Sichtungen durch ein totes Tier oder Präparat**: Ab
  Firmware 1.6.0 speichert der Locktopf keine weiteren Bilder mehr, wenn alle
  erkannten Objekte 90 Sekunden an derselben Stelle bleiben. Firmware
  aktualisieren.

## Synchronisation mit der App

- **Synchronisation bricht ab oder dauert sehr lange**: Bei vielen Bildern auf
  der SD-Karte gab es in älteren Versionen Probleme. Firmware **und** HornetLog
  App auf mindestens Version 1.6.0 aktualisieren – beides zusammen behebt das
  Problem.
- **„Index wird aufgebaut“ nach einem Update**: Ab Firmware 1.6.0 legt der
  Locktopf Aufnahmen in Tagesordnern ab und baut nach dem Update einmalig einen
  Index auf. Bestehende Aufnahmen bleiben erhalten. Die Meldung verschwindet von
  selbst.
- **Sync und Live-Bild in der App funktionieren nicht, obwohl der Locktopf im
  WLAN ist**: Ein bekannter Fehler der App, vor allem unter Android. Bis zur
  Behebung hilft folgender Workaround: In der Weboberfläche des Locktopfs im Tab
  „Netzwerk“ auf „WLAN vergessen“ klicken. Der Locktopf ist dann nicht mehr im
  WLAN, die Synchronisation über die App funktioniert aber wieder.
- **Nach einigen Minuten sind Sync und Live-Bild nicht mehr möglich**: In
  Firmware 1.6.0 behoben. Firmware aktualisieren.
- **Locktopf wird in der App nicht gefunden**: Bluetooth und Standort am
  Smartphone einschalten und der App die Berechtigungen „Geräte in der Nähe“
  und „Standort“ erteilen. Nachts ruht der Locktopf und ist nicht erreichbar
  (siehe unten).

## WLAN- und Offline-Betrieb

Einen eigenen Schalter für WLAN- oder Offline-Betrieb gibt es nicht. Der Modus
ergibt sich aus den gespeicherten WLAN-Zugangsdaten:

- Nach jedem Start öffnet der Locktopf sein eigenes Einrichtungs-WLAN (Name =
  Gerätekennung, Weboberfläche unter <http://192.168.4.1>).
- Wird im Tab „Netzwerk“ ein Heim-WLAN eingetragen, verbindet sich der
  Locktopf damit, schließt das Einrichtungs-WLAN und meldet Sichtungen an die
  Cloud.
- Für den **Offline-Betrieb** im selben Tab das gespeicherte Netz vergessen
  (oder gar keins eintragen). Bilder landen dann nur auf der SD-Karte und werden
  über die Galerie im Einrichtungs-WLAN oder per App abgeholt.
- Das Einrichtungs-WLAN schließt sich nach 5 Minuten ohne Zugriff von selbst.
  Wieder öffnen lässt es sich über die App per Bluetooth oder durch einen
  Neustart.
- **WLAN-Passwort wird nicht akzeptiert**: In der Weboberfläche lässt sich das
  Passwort über das Augen-Symbol sichtbar machen, um Tippfehler zu erkennen.

## Stromversorgung und Nachtmodus

Der Locktopf misst jede Minute die Helligkeit. Wird es dunkel, geht er in den
Nachtmodus und prüft danach alle 45 Minuten, ob es wieder hell ist. Morgens kann
es daher bis zu 45 Minuten dauern, bis er wieder aktiv ist. Von Hand lässt er
sich mit dem BOOT-Taster wecken.

- **Locktopf nachts nicht erreichbar oder in der Cloud „offline“**: Das ist im
  Nachtmodus normal und kein Fehler. Steht der Locktopf sehr schattig und
  schläft schon tagsüber ein, die Helligkeitsschwelle in den Einstellungen
  senken oder den Nachtmodus abschalten.
- **Powerbank schaltet sich ab und der Locktopf bleibt aus**: Viele Powerbanks
  schalten ihren Ausgang ab, wenn kaum Strom fließt. In den Einstellungen den
  Ruhezustand „Peripherie aus“ (Standard) statt „Tiefschlaf“ wählen.
  „Tiefschlaf“ eignet sich nur für Netzteile oder Solarregler mit
  Dauerausgang.
- **Wie lange hält eine Powerbank?** Mit einer Powerbank mit 20.000 mAh läuft
  der Locktopf erfahrungsgemäß bis zu fünf Tage.

## Weitere Hilfe

Lässt sich ein Problem nicht beheben, kann ein Issue im Projekt-Repository
angelegt werden: <https://github.com/mariolukas/hivora-sense>

Weiterer Austausch und Hilfe ist im [Hivora Community Forum](https://hivora.discourse.group/) möglich.
