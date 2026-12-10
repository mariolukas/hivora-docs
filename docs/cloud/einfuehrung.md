---
produkt: cloud
thema: Einführung
zusammenfassung: "Was kann die Hivora Cloud und wie hängt sie mit Sense und HornetLog zusammen?"
stand: "2026-07-13"
---

# Hivora Cloud – Einführung

**Hivora Cloud** ist die Web-Plattform des Hivora-Systems. Sie ist unter
[hivora.eu](https://hivora.eu/) erreichbar und führt alles zusammen, was
rund um die Asiatische Hornisse (*Vespa velutina*) anfällt:

- Meldungen aus der {doc}`HornetLog App </app/hornetlog>`,
- Erkennungen der {doc}`Hivora Sense </sense/einfuehrung>` Locktöpfe,
- und die gemeinsame Arbeit im Team – in einem zusammenhängenden Lagebild.

Während **Hivora Sense** die Hardware ist, die vor Ort beobachtet, ist
**Hivora Cloud** der Ort, an dem die Ergebnisse sichtbar werden: strukturiert,
filterbar und über die Zeit auswertbar – statt in verstreuten Handyfotos.

## Was du in Hivora Cloud machen kannst

Nach dem Login stehen dir – je nach Plan und Rolle – unter anderem diese
Werkzeuge zur Verfügung:

- **Locktöpfe anlegen und verwalten:** deine Hivora Sense Locktöpfe mit dem
  Konto verbinden, Status und letzten Kontakt sehen, Software installieren und
  verfügbare Updates erkennen (siehe {doc}`/cloud/locktoepfe`).
- **Sichtungen prüfen:** Erkennungen deiner Locktöpfe mit Foto, Fundort,
  Zeitstempel und KI-Konfidenz einsehen, filtern und exportieren
  (siehe {doc}`/cloud/sichtungen`).
- **Statistiken anschauen:** Aktivität über die Zeit, Kennzahlen und die
  aktivsten Locktöpfe im Dashboard verfolgen (siehe {doc}`/cloud/sichtungen`).

Für Vereine, Kommunen und Profis kommen darüber hinaus Funktionen wie
einbettbare Meldeformulare und ein gemeinsames Nest-Management hinzu. Diese
Dokumentation konzentriert sich auf die Nutzung als **Community-Anwender**.

## So gehören die Bausteine zusammen

:::{list-table}
:header-rows: 1
:widths: 22 78

- - Baustein
  - Rolle im System
- - **Hivora Sense**
  - Beobachtet den Locktopf vor Ort und erkennt relevante Aktivität lokal
    (Edge-KI). Siehe {doc}`/sense/einfuehrung`.
- - **HornetLog App**
  - Meldet Sichtungen in Sekunden und holt im Feld die Aufnahmen der
    Locktöpfe ab – per WLAN oder offline. Siehe {doc}`/app/hornetlog`.
- - **Hivora Cloud**
  - Führt Meldungen und Erkennungen zusammen und macht sie als Lagebild
    nutzbar.
:::

## Zugang

Für die Nutzung von Hivora Cloud genügt ein kostenloses Konto auf
[hivora.eu](https://hivora.eu/?pk_campaign=doku&pk_source=docs&pk_medium=web).
Wie du dich registrierst und welche Pläne es gibt, beschreibt das Kapitel
{doc}`/cloud/konto`.

:::{note}
Wer bereits einen Hivora Sense Locktopf aufgebaut hat, hat im Rahmen der
{doc}`Software-Installation </sense/software>` in der Regel schon ein
Konto angelegt und einen ersten Locktopf verbunden. Die folgenden Kapitel
vertiefen die Verwaltung dieser Locktöpfe in der Cloud.
:::
