---
produkt: sense
thema: Einführung
gilt_fuer: "Hivora Sense (Variante Rastung liegend)"
zusammenfassung: "Was ist Hivora Sense und wie erkennt der Locktopf Hornissen?"
stand: "2026-12-10"
---

# Einführung

```{image} /_assets/sense/de/montage/titelbild.webp
:alt: Rendering des fertig aufgebauten Hivora Sense: Becher im Standfuß, darauf Deckel und Deckelring, dahinter der Ständer mit Kameragehäuse und kuppelförmigem Dach über dem Docht
:width: 70%
```

**Hivora Sense** ist der digitale Beobachtungs-Locktopf mit lokaler Edge-KI zur
Echtzeit-Erkennung der Asiatischen Hornisse (*Vespa velutina*) an Locktöpfen.

Edge-KI bedeutet, dass die KI-Auswertung direkt am Gerät („am Rand“ des
Netzwerks) stattfindet:

- Bilder und Sensordaten werden lokal verarbeitet.
- Erkennungsereignisse werden in Echtzeit erzeugt.
- Der Bedarf an permanenter Cloud-Konnektivität wird reduziert.
- Datenschutz und Reaktionsgeschwindigkeit werden verbessert.

Dieses Zusammenspiel aus lokaler Inferenz, Sensorik und optionaler Cloud-Anbindung ermöglicht ein robustes Monitoring auch in netzwerktechnisch eingeschränkten Umgebungen.

## Was ist ein Locktopf und wie hilft Hivora Sense?

Ein **Locktopf** (oft auch Dochttopf genannt) ist ein bewährtes Hilfsmittel bei
der Suche nach Nestern der invasiven **Asiatischen Hornisse (*Vespa velutina*)**.
Er enthält einen Lockstoff, der über einen Docht nach oben gezogen wird und die
Hornissen anzieht. Ziel ist es, die Tiere an einer festen Futterstelle zu
beobachten, um von dort aus über die Flugrichtung ihr Nest zu finden. Wie ein
Dochttopf grundsätzlich funktioniert, beschreibt die
[Velutina Army](https://velutina-army.de/locktopf/).

**Hivora Sense** ergänzt den Locktopf um eine kleine Kamera mit
**automatischer Erkennung**. Anstatt stundenlang selbst vor dem Topf zu sitzen
und auf die Hornisse zu warten, übernimmt die Technik das für Sie:

- **Automatische Erkennung:** Die Kamera schaut von oben auf den Docht und
  erkennt per KI-Modell automatisch, ob eine Asiatische Hornisse zu sehen ist.
- **Digitale Dokumentation:** Sobald eine Asiatische Hornisse landet, wird ein
  Foto gemacht und die Sichtung mit Zeitstempel gespeichert.
- **Überwachung rund um die Uhr:** Sie erfahren genau, wie oft und zu welchen
  Zeiten die Hornissen den Topf anfliegen – auch wenn Sie gerade nicht vor Ort
  sind.

Hivora Sense ist ein reines Beobachtungsgerät: Die Tiere nehmen am Docht
Lockstoff auf und
fliegen wieder ab.

## Aufbau von Hivora Sense im Überblick

Hivora Sense besteht aus einem handelsüblichen 100-ml-Becher mit Schraubdeckel,
einem Docht und einigen 3D-gedruckten Teilen: Standfuß, Deckelring, Ständer,
Kameragehäuse aus zwei Hälften und Dach. Die Kamera ist ein Seeed Studio
XIAO ESP32-S3 Sense. Gelötet wird nichts.

Der Aufbau folgt diesen Seiten:

1. {doc}`/sense/material`: Was Sie drucken und kaufen müssen.
2. {doc}`/sense/3d-druck`: Wie Sie die Teile drucken.
3. {doc}`/sense/kamera-vorbereiten`: Antenne, Platinen, SD-Karte und Kühlkörper
   der Kamera zusammenstecken.
4. {doc}`/sense/montage`: Hivora Sense Schritt für Schritt zusammenbauen.
5. {doc}`/sense/lockstoff`: Den Lockstoff anmischen und einfüllen.
6. {doc}`/sense/software`: Firmware installieren und Hivora Sense einrichten.

Hilfe bei Problemen finden Sie unter {doc}`/sense/fehlersuche`.

## Grenzen der aktuellen Ausbaustufe von Hivora Sense

Der Fokus liegt auf einem möglichst einfachen, nachvollziehbaren und
nachbaubaren Aufbau mit handelsüblichen Komponenten. Weil nicht jeder ein
Technik-Profi ist, wurde bewusst auf Komponenten verzichtet, die angelötet
werden müssten. Das Thema Stromversorgung ist noch offen; Hivora Sense wird
derzeit über ein USB-C-Kabel versorgt, zum Beispiel aus einem USB-Netzteil oder
einer Powerbank. In dieser Ausbaustufe wird zudem noch kein LoRa unterstützt –
dies ist jedoch geplant.

:::{note}
Das Projekt lebt vom Mitmachen: Verbesserungen, bessere Gehäuse, stabilere
Stromversorgung oder andere praktische Anpassungen können und sollen im
[Hivora Community Forum](https://hivora.discourse.group/) geteilt werden. Die
Anleitung wird auf Basis von Praxiserfahrungen weiterentwickelt.
:::
