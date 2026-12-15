---
type: Dialog
title: "Dialog: Locktopf wird offline angezeigt"
freigabe: öffentlich
grundlage: /04-Anleitungen/firmware-locktopf-offline-angezeigt.md
---

# Dialog: Locktopf wird offline angezeigt

Test fixture after design section 7.3. Siehe [Grundlage](/04-Anleitungen/firmware-locktopf-offline-angezeigt.md).

```yaml
start: nacht
schritte:
  nacht:
    frage: Ist bei deinem Locktopf gerade Nacht oder war es bis vor Kurzem dunkel?
    optionen:
      - {antwort: "Ja", weiter: nacht_normal}
      - {antwort: "Nein", weiter: strom}
      - {antwort: "Weiß ich nicht", weiter: strom}
  nacht_normal:
    eintrag: faq/warum-ist-der-locktopf-nachts-nicht-erreichbar-oder-offline
    ende: true
  strom:
    frage: Wie wird dein Locktopf mit Strom versorgt?
    merkt: stromversorgung
    optionen:
      - {antwort: "Powerbank", wert: powerbank, weiter: powerbank}
      - {antwort: "Netzteil", wert: netzteil, weiter: wlan}
      - {antwort: "Solar/Akku", wert: solar, weiter: wlan}
  powerbank:
    eintrag: faq/meine-powerbank-schaltet-sich-nachts-ab-was-tun
    weiter: wlan
  wlan:
    frage: Hat sich am WLAN etwas geändert, zum Beispiel ein neuer Router?
    optionen:
      - {antwort: "Ja", weiter: wlan_neu}
      - {antwort: "Nein", weiter: team}
  wlan_neu:
    eintrag: faq/wie-richte-ich-das-wlan-des-locktopfs-ein
    ende: true
  team:
    eintrag: problem/locktopf-ist-im-wlan-aber-auf-hivora-eu-kommt-nichts-an
    ende: true
```

Text below the block is for people. A second block is ignored:

```yaml
start: nicht_dieser
```
