---
produkt: cloud
thema: Nester
gilt_fuer: "Hivora Cloud 1.80.1"
zusammenfassung: "Wie bearbeitet unser Verein gemeldete Hornissennester in der Hivora Cloud?"
stand: "2026-12-10"
---

# Nestmeldungen in der Hivora Cloud bearbeiten

In der Hivora Cloud laufen alle Nestfunde im Gebiet Ihres Vereins in einer
gemeinsamen Liste zusammen: Meldungen von Bürgerinnen und Bürgern über das
Meldeformular des Vereins und Nester, die Mitglieder selbst anlegen. Die
Bearbeitung folgt dem Pull-Prinzip: Niemand verteilt Aufgaben, sondern wer Zeit
hat, übernimmt ein Nest aus der Liste und arbeitet es bis zum Abschluss ab.

Die Nestverwaltung steht Mitgliedern eines Vereins mit den Rollen
**Operations-Admin** und **Operations-Mitglied** zur Verfügung. Welche Rolle
was darf, steht im Abschnitt {ref}`nester-rollen`.

## Die Nestliste in der Hivora Cloud

Öffnen Sie im Menü links **Nestmeldungen**. Die Seite **Nester** zeigt unter
**Gemeldete Nester** alle Nester Ihres Vereins, zuletzt aktualisierte zuerst.

```{image} /_assets/cloud/nester-liste.webp
:alt: Seite Nester in der Hivora Cloud mit vier Demo-Nestern in den Zuständen Entfernt, In Bearbeitung und Offen; beim offenen Nest ist die Schaltfläche „Übernehmen“ hervorgehoben, ein von einer anderen Person bearbeitetes Nest zeigt „Übernommen“.
:width: 100%
```

Zu jedem Nest zeigt die Liste:

:::{list-table}
:header-rows: 1
:widths: 30 70

- - Spalte
  - Bedeutung
- - **Meldung / Nest-Details**
  - Die Fallnummer des Nests (zum Beispiel **#9204**), darunter Nesttyp und
    geschätzte Höhe.
- - **Bild**
  - Eine Vorschau des ersten Fotos, sofern vorhanden. Ein Klick vergrößert es.
- - **Status**
  - Bei offenen und laufenden Nestern der Bearbeitungsstatus, bei
    abgeschlossenen Nestern das Ergebnis, zum Beispiel **Entfernt**.
- - **Bearbeiter**
  - Wer das Nest gerade bearbeitet, oder **kein Bearbeiter**.
- - **Ort/Region**
  - Postleitzahl und Ort beziehungsweise die Region des Fundorts.
- - **Aktualisiert**
  - Zeitpunkt der letzten Änderung.
:::

Rechts in jeder Zeile stehen die Aktionen:

- **Übernehmen** bei einem freien Nest, **Freigeben** bei einem Nest, das Sie
  selbst bearbeiten. Bearbeitet eine andere Person das Nest, steht dort
  **Übernommen**.
- **Position auf Karte anzeigen** (Stecknadel) zeigt den Fundort auf einer
  Karte.
- **Bearbeiten** (Stift) öffnet die Detailansicht des Nests.
- **Bestätigungsmail erneut senden** erscheint bei Meldungen aus dem
  Meldeformular, deren E-Mail-Adresse noch nicht bestätigt ist.
- **Löschen** (Papierkorb) sehen nur Operations-Admins.

## Nester in der Hivora Cloud filtern und suchen

Klappen Sie auf der Seite **Nester** den Bereich **Filter** auf.

```{image} /_assets/cloud/nester-filter.webp
:alt: Aufgeklappter Filterbereich der Nestliste in der Hivora Cloud mit dem Suchfeld, den Auswahlfeldern Workflow und Status sowie den Kontrollkästchen „Archiv/Verworfen anzeigen“ und „Nur Hauptbereich“.
:width: 100%
```

- **Suche**: sucht in Beschreibung, Referenz und Region.
- **Workflow**: zeigt nur Nester mit einem bestimmten Bearbeitungsstatus,
  zum Beispiel **Offen**.
- **Status**: zeigt nur Nester mit einem bestimmten Nest-Status, zum Beispiel
  **Entfernt**.
- **Archiv/Verworfen anzeigen**: blendet archivierte und verworfene Nester
  ein. Ohne dieses Häkchen sind sie ausgeblendet.
- **Nur Hauptbereich**: blendet Nester aus, die Ihr Verein nur sieht, weil sie
  in einem angrenzenden Gebiet liegen. Solche Nester tragen in der Liste den
  Hinweis **Einzugsbereich**.

Neben den Filtern zeigt die Hivora Cloud, wie viele Nester gefunden wurden.

## Die zwei Status eines Nests in der Hivora Cloud

Jedes Nest hat in der Hivora Cloud zwei voneinander unabhängige Status.

Der **Nest-Status** beschreibt, was mit dem Nest ist (das Ergebnis):

:::{list-table}
:header-rows: 1
:widths: 35 65

- - Nest-Status
  - Bedeutung
- - **Verdacht**
  - Ausgangszustand jeder Meldung: Das Nest ist gemeldet, das Ergebnis steht
    noch aus.
- - **Entfernt**
  - Das Nest wurde entfernt.
- - **Falschmeldung**
  - Es war kein Nest der Asiatischen Hornisse.
- - **Nicht auffindbar**
  - Vor Ort war kein Nest (mehr) zu finden.
- - **Entfernung nicht gestattet**
  - Die Eigentümerin oder der Eigentümer des Grundstücks erlaubt die
    Entfernung nicht.
- - **Auftrag anderweitig vergeben**
  - Jemand anderes entfernt das Nest, zum Beispiel eine Firma, die die
    Eigentümerin oder der Eigentümer selbst beauftragt hat.
:::

Alle Werte außer **Verdacht** sind ein Ergebnis und schließen das Nest ab.

Der **Bearbeitungsstatus** beschreibt, wie weit die Bearbeitung ist:

:::{list-table}
:header-rows: 1
:widths: 35 65

- - Bearbeitungsstatus
  - Bedeutung
- - **Offen**
  - Niemand bearbeitet das Nest. Es wartet darauf, dass jemand es übernimmt.
- - **In Bearbeitung**
  - Eine Person hat das Nest übernommen und arbeitet daran.
- - **Wartet auf Rückmeldung**
  - Die Bearbeitung ruht, zum Beispiel bis die meldende Person zurückruft.
- - **Übernimmt Schädlingsbekämpfer**
  - Das Nest ist an eine Fachfirma weitergegeben.
- - **Abgeschlossen**
  - Das Nest hat ein Ergebnis (Nest-Status). Die Hivora Cloud setzt diesen
    Status selbst.
:::

In der Liste steht pro Nest ein Status: bei offenen und laufenden Nestern der
Bearbeitungsstatus, bei abgeschlossenen das Ergebnis. Die Detailansicht zeigt
oben neben **STATUS** beide Status.

## Ein Nest in der Hivora Cloud übernehmen

Wer ein Nest bearbeiten will, übernimmt es zuerst. Vorher ist ein Nest für Sie
schreibgeschützt; Kommentare können Sie trotzdem schreiben.

1. Suchen Sie in der Liste **Gemeldete Nester** ein Nest mit dem Status
   **Offen**.
2. Klicken Sie in seiner Zeile auf **Übernehmen**.
3. Die Hivora Cloud fragt nach einem **Entfernungstermin**. Steht schon ein
   Termin fest, wählen Sie das Datum und klicken auf **Termin speichern**;
   sonst klicken Sie auf **Später**.

Das Nest steht danach auf **In Bearbeitung**, Sie sind als **Bearbeiter**
eingetragen. Erst jetzt sehen Sie die Kontaktdaten der meldenden Person; vorher
zeigt die Detailansicht den Hinweis **Kontaktdaten sind erst nach Übernahme der
Bearbeitung sichtbar.**

Ein Nest, das eine andere Person bearbeitet, zeigt **Übernommen** und lässt sich
nicht übernehmen. Nur ein Operations-Admin kann ein solches Nest an sich ziehen:
Nach einem Klick auf **Übernehmen** fragt die Hivora Cloud mit
**Bearbeitung übernehmen?** nach, und die bisherige Bearbeiterin oder der
bisherige Bearbeiter wird benachrichtigt.

Wenn Sie ein Nest nicht weiter bearbeiten, klicken Sie in seiner Zeile auf
**Freigeben**. Es steht dann wieder auf **Offen** und andere können es
übernehmen.

## Ein Nest in der Hivora Cloud ansehen und bearbeiten

Klicken Sie in der Zeile eines Nests auf **Bearbeiten** (Stift). Die
Detailansicht **Nest bearbeiten** öffnet mit der Registerkarte **Übersicht**.

```{image} /_assets/cloud/nester-uebersicht.webp
:alt: Detailansicht Nest bearbeiten eines Demo-Nests in der Hivora Cloud mit den Status Verdacht und In Bearbeitung, den Registerkarten Übersicht bis Log, den Schaltflächen Route, Anrufen und Nachricht sowie den Karten Nest-Status und Bearbeitungsstatus.
:width: 100%
```

Auf der **Übersicht** finden Sie:

- oben die Fallnummer, beide Status und den **Aktuellen Bearbeiter**,
- **Route**, **Anrufen** und **Nachricht**: Navigation zum Fundort, Anruf oder
  E-Mail an die meldende Person. Fehlen Koordinaten oder Kontaktdaten, ist die
  jeweilige Schaltfläche ausgegraut,
- **Einsatzdaten & Beschreibung**, **Bilder**, **Meldekontakt**,
  **Nest-Standort** und **Neueste Kommentare**,
- rechts die Karten **Nest-Status**, **Bearbeitungsstatus** und
  **Entfernungstermin**, sobald Sie das Nest bearbeiten.

Weitere Registerkarten:

:::{list-table}
:header-rows: 1
:widths: 30 70

- - Registerkarte
  - Inhalt
- - **Nest-Standort**
  - Position des Nests auf der Karte.
- - **Allgemein**
  - **Typ**, **Beschreibung** und **Geschätzte Höhe (m)**; mit **Speichern**
    übernehmen Sie Änderungen.
- - **Meldekontakt**
  - Adresse, E-Mail und Telefon der meldenden Person.
- - **Bilder**
  - Fotos zum Nest ansehen und hochladen.
- - **Kommentare**
  - Beobachtungen, Absprachen und Anrufe festhalten; auf Kommentare lässt sich
    antworten.
- - **Log**
  - Verlauf des Nests: wer wann übernommen, freigegeben oder den Status
    geändert hat.
:::

Steht beim Meldekontakt **Keine Kontakt-Einwilligung**, hat die meldende Person
einer Kontaktaufnahme nicht zugestimmt. Nehmen Sie dann nicht von sich aus
Kontakt auf.

## Den Bearbeitungsstatus eines Nests in der Hivora Cloud ändern

Den Bearbeitungsstatus ändern Sie nur bei einem Nest, das Sie selbst
bearbeiten.

1. Öffnen Sie das Nest mit **Bearbeiten**.
2. Klicken Sie auf der **Übersicht** in der Karte **Bearbeitungsstatus** auf
   das Auswahlfeld.
3. Wählen Sie den neuen Status. Die Hivora Cloud speichert die Änderung sofort.

```{image} /_assets/cloud/nester-bearbeitungsstatus.webp
:alt: Geöffnetes Auswahlfeld Bearbeitungsstatus in der Detailansicht eines Nests in der Hivora Cloud mit den Einträgen In Bearbeitung, Wartet auf Rückmeldung, Übernimmt Schädlingsbekämpfer und Offen.
:width: 100%
```

- **Wartet auf Rückmeldung**: wenn die Arbeit ruht, bis sich jemand meldet.
- **Übernimmt Schädlingsbekämpfer**: wenn eine Fachfirma das Nest entfernt.
  Halten Sie Firma und Termin als Kommentar fest.
- **In Bearbeitung**: wenn es nach dem Warten oder nach der Fachfirma weitergeht.
- **Offen**: gibt das Nest frei, wie **Freigeben** in der Liste.

Ein Entfernungstermin in der Karte **Entfernungstermin** hält das Nest für Sie
reserviert. Sie können ihn bis zu 14 Tage im Voraus setzen.

## Ein Nest in der Hivora Cloud abschließen

Sie schließen ein Nest ab, indem Sie sein Ergebnis setzen.

1. Öffnen Sie das Nest, das Sie bearbeiten, mit **Bearbeiten**.
2. Klicken Sie auf der **Übersicht** in der Karte **Nest-Status** auf das
   Auswahlfeld.
3. Wählen Sie das Ergebnis, zum Beispiel **Entfernt**,
   **Falschmeldung** oder **Nicht auffindbar**. Die Hivora Cloud speichert
   sofort.

```{image} /_assets/cloud/nester-neststatus.webp
:alt: Geöffnetes Auswahlfeld Nest-Status in der Detailansicht eines Nests in der Hivora Cloud mit den Einträgen Verdacht, Entfernt, Falschmeldung, Nicht auffindbar, Entfernung nicht gestattet und Auftrag anderweitig vergeben.
:width: 100%
```

Der Bearbeitungsstatus wechselt dann auf **Abgeschlossen**. Ein abgeschlossenes
Nest bleibt mit seinem Ergebnis in der Liste; es wird nicht gelöscht.

## Ein abgeschlossenes Nest in der Hivora Cloud wieder öffnen

Muss ein abgeschlossenes Nest noch einmal bearbeitet werden:

1. Öffnen Sie das Nest mit **Bearbeiten**.
2. Klicken Sie in der Karte **Bearbeitungsstatus** auf **Wieder öffnen**.
3. Bestätigen Sie die Rückfrage
   **Dieses Nest wieder öffnen? Physischer Status und Workflow werden zurückgesetzt.**

```{image} /_assets/cloud/nester-abgeschlossen.webp
:alt: Detailansicht eines abgeschlossenen Demo-Nests in der Hivora Cloud mit den Status Entfernt und Abgeschlossen; die Schaltfläche „Wieder öffnen“ in der Karte Bearbeitungsstatus ist hervorgehoben.
:width: 100%
```

Das Nest steht danach wieder auf **Verdacht** und **Offen**. Archivierte Nester
lassen sich nicht wieder öffnen.

## Ein Nest in der Hivora Cloud selbst anlegen

Finden Sie selbst ein Nest oder nimmt Ihr Verein eine Meldung am Telefon
entgegen, legen Sie das Nest selbst an.

1. Klicken Sie auf der Seite **Nester** auf **Neues Nest**. Der Assistent
   **Nest anlegen** führt in vier Schritten durch die Angaben.
2. **Position setzen**: Klicken Sie auf der Karte auf den Fundort oder ziehen
   Sie den Marker dorthin. Alternativ suchen Sie im Feld
   **Ort, Gemeinde oder Region eingeben** einen Ort und wählen einen Treffer.
   Klicken Sie auf **Weiter**.
3. **Allgemein**: Wählen Sie den **Typ**, tragen Sie eine **Beschreibung** ein
   (Pflichtfeld) und, falls bekannt, die **Geschätzte Höhe (m)**. Klicken Sie
   auf **Weiter**.
4. **Meldekontakt**: Tragen Sie die Kontaktdaten der meldenden Person ein, mit
   **E-Mail** als Pflichtfeld. Kontakte, die Sie hier eintragen, gelten als
   bestätigt; die Hivora Cloud schickt keine Bestätigungsmail. Klicken Sie auf
   **Weiter**.
5. **Bilder**: Fügen Sie bei Bedarf Fotos hinzu und klicken Sie auf
   **Nest anlegen**.

```{image} /_assets/cloud/nester-anlegen.webp
:alt: Assistent Nest anlegen in der Hivora Cloud im Schritt 2 Allgemein mit Typ, einer Demo-Beschreibung und der geschätzten Höhe.
:width: 100%
```

Erkennt die Hivora Cloud in der Nähe ein Nest, das schon gemeldet ist, zeigt sie
die möglichen Doppelungen. Prüfen Sie diese und legen Sie das Nest nur an, wenn
es wirklich ein anderes ist. Das neue Nest steht auf **Verdacht** und **Offen**
und wird wie jedes andere übernommen und bearbeitet.

## Meldungen aus dem Meldeformular in der Hivora Cloud

Meldet eine Bürgerin oder ein Bürger ein Nest über das Meldeformular Ihres
Vereins, erscheint es direkt in der Liste **Gemeldete Nester** mit dem Status
**Offen**. Die meldende Person erhält eine E-Mail, mit der sie ihre Adresse
bestätigt. Beim Meldekontakt sehen Sie, ob das geschehen ist:

- **E-Mail verifiziert**: Die Adresse ist bestätigt.
- **E-Mail nicht verifiziert**: Die Bestätigung steht noch aus. Behandeln Sie
  die Meldung mit Vorsicht. Mit **Bestätigungsmail erneut senden** in der Zeile
  des Nests schicken Sie die E-Mail noch einmal.

Wie ein Verein ein Meldeformular anlegt und auf seiner Webseite einbindet,
steht unter {doc}`/cloud/meldeformulare` und {doc}`/cloud/formular-einbinden`.

## Automatische Freigabe in der Hivora Cloud

Damit kein Nest liegen bleibt, gibt die Hivora Cloud übernommene Nester ohne
Aktivität automatisch wieder frei. In der Standardeinstellung gilt:

- **In Bearbeitung**: Freigabe nach 7 Tagen ohne Aktivität.
- **Wartet auf Rückmeldung** und **Übernimmt Schädlingsbekämpfer**: Freigabe
  erst nach 14 Tagen.
- Mit einem **Entfernungstermin** bleibt das Nest bis zu diesem Termin und
  3 Tage darüber hinaus bei Ihnen.

Das freigegebene Nest steht wieder auf **Offen**. Im **Log** des Nests ist die
Freigabe vermerkt.

## E-Mail-Benachrichtigungen zu Nestern in der Hivora Cloud

Worüber die Hivora Cloud Sie per E-Mail informiert, stellen Sie in den
Kontoeinstellungen auf der Registerkarte **Benachrichtigungen** im Bereich
**Nest-Benachrichtigungen** ein. Für jedes Ereignis, etwa **Neue Nestmeldung**,
**Neuer Kommentar** oder **Freigegeben**, wählen Sie **Sofort**,
**Sammel-E-Mail** oder **Aus**. Unter **Sammel-E-Mail-Rhythmus** legen Sie fest,
wie oft die Sammel-E-Mail kommt. Die Kontoeinstellungen beschreibt
{doc}`/cloud/konto`.

(nester-rollen)=
## Rollen in der Nestverwaltung der Hivora Cloud

:::{list-table}
:header-rows: 1
:widths: 50 25 25

- - Aktion
  - Operations-Mitglied
  - Operations-Admin
- - Nester ansehen, filtern, kommentieren
  - ja
  - ja
- - Nest übernehmen, freigeben, bearbeiten, Status ändern
  - ja
  - ja
- - Nest anlegen
  - ja
  - ja
- - Kontaktdaten der meldenden Person sehen (nach der Übernahme)
  - ja
  - ja
- - Nest übernehmen, das eine andere Person bearbeitet
  - nein
  - ja
- - Nest löschen
  - nein
  - ja
:::

Wie Rollen vergeben werden, steht unter {doc}`/cloud/verein`.

### Ein Nest in der Hivora Cloud löschen

Löschen ist nur für echte Fehleinträge gedacht. Ein Nest mit einem Ergebnis wie
**Falschmeldung** schließen Sie ab, statt es zu löschen.

1. Klicken Sie in der Zeile des Nests auf **Löschen** (Papierkorb).
2. Bestätigen Sie die Rückfrage **Nest löschen?** mit **Nest löschen**.

Ein gelöschtes Nest lässt sich nicht wiederherstellen.
