# IBKR einrichten — Flex Queries und Kontoauszug

Damit das Journal Daten bekommt, muss im IBKR-Kundenportal einmalig festgelegt werden, **welche
Berichte** IBKR erstellt und **wie** sie zugestellt werden. Dieses Kapitel zeigt die Einrichtung
Schritt für Schritt — mit den Einstellungen, die im täglichen Betrieb funktionieren.

Insgesamt werden bis zu drei Berichte eingerichtet:

| Bericht | Zweck im Journal | Zustellung | Pflicht? |
|---|---|---|---|
| **Flex Query für E-Mail** | alle Trades, Verfall/Zuteilung von Optionen, Splits | täglich per E-Mail | ja |
| **Flex Query für Web-API** | dieselben Daten über einen zweiten, unabhängigen Kanal | Abruf mit Prüfcode | optional |
| **Kontoauszug (CSV)** | Kontostand, Cash, Tagesrendite (TWRR) fürs Dashboard | täglich per E-Mail | optional |

> [!NOTE]
> Die Bilder stammen aus dem deutschsprachigen Kundenportal (Stand Oktober 2026, Paper-Konto).
> IBKR ändert die Oberfläche gelegentlich — Bezeichnungen und Anordnung können abweichen.
> Kontonummern, Query-IDs und Prüfcodes sind in allen Bildern unkenntlich gemacht.

> [!IMPORTANT]
> Die Einrichtung gilt **je Konto**. Wer mehrere IBKR-Konten nutzt (z. B. Echtgeld, Paper,
> separates Konto für automatisierten Handel), wiederholt die Schritte im Kundenportal des
> jeweiligen Kontos — das Paper-Konto hat einen eigenen Login.

---

## 1. Wo die Einstellungen liegen

Im Kundenportal oben im Menü **Performance & Berichte** wählen und dort den Reiter **Flex
Queries** öffnen.

![Übersicht Flex Queries](img/20-ibkr-einrichten/01-flex-queries-uebersicht.jpg)

| Nr. | Element | Wofür |
|---|---|---|
| 1 | **Kontoumsatz-Flex-Query** mit **+** | neue Flex Query anlegen (Abschnitt 2) |
| 2 | **ⓘ** vor einer Query | Detailansicht mit der Query-ID (Abschnitt 3) |
| 3 | Zahnrad bei **Flex-Queries-Zustellung** | tägliche Zustellung per E-Mail (Abschnitt 4) |
| 4 | Zahnrad bei **Flex-Web-Service-Konfiguration** | Prüfcode für den Abruf per Web-API (Abschnitt 5) |

Der Reiter **Kontoauszüge** links daneben wird in Abschnitt 6 gebraucht.

## 2. Flex Query für die Trades anlegen

Über das **+** bei *Kontoumsatz-Flex-Query* eine neue Query anlegen (auf Englisch heißt sie
*Activity Flex Query*). Der Name ist frei wählbar, z. B. `money_report`.

> [!TIP]
> Am besten das **Konto bzw. Environment in den Namen** aufnehmen, z. B. `money_report`,
> `paper_report`, `autom_money_report`. Der Name erscheint im Dateinamen des Mail-Anhangs
> (`flex.<Query-ID>.money_report.<Datum>.<Datum>.xml`) und im Bericht selbst. So ist auf einen
> Blick erkennbar, von welchem Konto ein Bericht stammt — die Kontonummer steht zwar auch
> darin, aber die hat kaum jemand im Kopf. Für den Import spielt der Name keine Rolle: Die
> Zuordnung läuft immer über die Kontonummer (`accounts.toml`).

**Abschnitte** — genau diese drei auswählen (aktivierte Abschnitte erscheinen blau mit Haken):

- **Trades**
- **Optionsausübungen, -zuteilungen und -fälligkeiten**
- **Kapitalmaßnahmen**

![Abschnitt Trades](img/20-ibkr-einrichten/04-sektion-trades.jpg)

![Abschnitt Optionsausübungen, -zuteilungen und -fälligkeiten](img/20-ibkr-einrichten/03-sektion-optionsereignisse.jpg)

![Abschnitt Kapitalmaßnahmen](img/20-ibkr-einrichten/05-sektion-kapitalmassnahmen.jpg)

> [!WARNING]
> Ohne *Optionsausübungen, -zuteilungen und -fälligkeiten* bleiben verfallene oder zugeteilte
> Optionen im Journal dauerhaft offen; ohne *Kapitalmaßnahmen* werden Aktiensplits nicht
> berücksichtigt.

Beim Anklicken eines Abschnitts öffnet sich ein Fenster mit **Optionen** und der **Feldauswahl**.
In allen drei Abschnitten **„Alle auswählen“** anhaken — dann fehlt garantiert kein Feld, das
der Import braucht.

**Trades:** unter *Optionen* nur **Ausführung** (1), dann **Alle auswählen** (2).

![Feldauswahl Trades](img/20-ibkr-einrichten/06-trades-felder.jpg)

**Optionsausübungen, -zuteilungen und -fälligkeiten:** keine Optionen, nur **Alle auswählen**.

![Feldauswahl Optionsereignisse](img/20-ibkr-einrichten/07-optionsereignisse-felder.jpg)

**Kapitalmaßnahmen:** unter *Optionen* nur **Detail** (1), dann **Alle auswählen** (2).

![Feldauswahl Kapitalmaßnahmen](img/20-ibkr-einrichten/08-kapitalmassnahmen-felder.jpg)

**Zustellungskonfiguration** — weiter unten im Formular:

| Einstellung | Wert |
|---|---|
| Format | **XML** |
| Zeitraum | **Letzte n Kalendertage** |
| Anzahl der Tage | **8** (oder mehr, siehe unten) |

![Zustellungskonfiguration](img/20-ibkr-einrichten/09-zustellungskonfiguration.jpg)

Der Zeitraum von acht Tagen ist bewusst überlappend: Fällt ein Bericht aus (Feiertag,
Mail-Problem), holt der nächste die fehlenden Tage nach. Doppelt gelieferte Trades erkennt der
Import und überspringt sie. Ein ausgeschalteter Rechner ist dagegen kein Ausfall: Die Mails
warten im Postfach, bis der nächste Lauf sie abholt (siehe [Alltag mit dem
TradingJournal](70-alltag.md), Abschnitt 1).

Wer auf der sicheren Seite sein will, kann den Zeitraum auch größer wählen, z. B. **30 Tage**.
Dann überbrückt jeder Bericht entsprechend längere Ausfälle bei IBKR oder beim Mailversand.
Der Preis: Jeder Bericht enthält mehr Tage und Trades, es werden mehr Daten erzeugt und
übertragen, und die Ablageordner der eingelesenen Berichte (`processed`, `deleted`) wachsen
schneller, weil jede Datei größer ist. Die Sammeldatei (Summary) wächst dagegen nicht stärker:
IBKR liefert je Handelstag einen eigenen Teilbericht, und die Sammeldatei übernimmt jeden Tag nur
einmal.

Für Trades **vor** der Einrichtung reicht der tägliche Bericht nicht. Sie werden einmalig mit
derselben Query und einem händisch gesetzten Zeitraum abgerufen — siehe [TradingJournal-Weaver
installieren](40-weaver-installieren.md), Abschnitt 8.

**Allgemeine Konfiguration:**

| Einstellung | Wert |
|---|---|
| Datumsformat | **dd/MM/yyyy** |
| Zeitformat | **HHmmss** |
| Datum/Uhrzeit-Trennzeichen | **; (Semikolon)** |
| Gewinn und Verlust | Standard |
| Include Offsetting Trade/Cancel Pairs? | Nein |
| Wechselkurse miteinbeziehen? | Nein |
| Prüfpfadfelder einbeziehen? | Ja |
| Konto-Pseudonym anstelle der Konto-ID anzeigen? | **Nein** |
| Aufschlüsselung nach Tagen? | Ja |

![Allgemeine Konfiguration: Datum und Uhrzeit](img/20-ibkr-einrichten/10-allgemeine-konfiguration.jpg)

> [!IMPORTANT]
> Datumsformat, Zeitformat und Trennzeichen sind **Pflicht** in genau dieser Kombination
> (`23/09/2025;102924`). Mit einem anderen Format kann der Import Datum und Uhrzeit der Trades
> nicht lesen.

![Konto-Pseudonym: Nein](img/20-ibkr-einrichten/11-pseudonym.jpg)

Das Konto-Pseudonym muss auf **Nein** stehen: Der Import ordnet jeden Bericht über die
Kontonummer (die letzten vier Ziffern) einem Benutzer und Environment zu.

Mit **Weiter** erscheint eine Prüfseite mit allen Einstellungen. Dort mit **Speichern** (bei
einer bestehenden Query: **Änderungen speichern**) abschließen.

![Prüfseite mit Speichern](img/20-ibkr-einrichten/12-pruefseite-speichern.jpg)

## 3. Query-ID finden

Jede Flex Query hat eine Nummer, die **Query-ID**. Sie wird für den Abruf per Web-API gebraucht
(Abschnitt 5). Zu finden ist sie über das **ⓘ** vor der Query in der Übersicht — die
Detailansicht zeigt sie ganz oben unter *Details zu Kontoumsatz-Flex-Queries*.

![Query-ID in der Detailansicht](img/20-ibkr-einrichten/02-query-id.jpg)

## 4. Tägliche Zustellung per E-Mail

In der Übersicht beim Kasten **Flex-Queries-Zustellung** auf das Zahnrad klicken (Abschnitt 1,
Nr. 3) und auf der folgenden Seite beim Abschnitt **Zustellung von Umsatz-Flex-Queries** erneut
auf das Zahnrad.

- **Zustellungsmethode:** E-Mail (1)
- **Verschlüsselung:** Nein
- **Berichte:** die Query aus Abschnitt 2 anhaken, Format **XML** (2)

![Zustellung der Flex Query bearbeiten](img/20-ibkr-einrichten/13-zustellung-bearbeiten.jpg)

Mit **Weiter** und **Speichern** abschließen. Danach schickt IBKR den Bericht täglich per
E-Mail.

**Wann die Mails kommen** — Die Berichte zu einem Handelstag kommen **am folgenden Tag am
Nachmittag** (mitteleuropäische Zeit, meist zwischen etwa 14 und 16 Uhr, einzelne Mails auch
später). Am
**Samstag werden keine Mails verschickt**: Der Bericht für den Handelstag Freitag kommt erst am
**Montag**. Wer morgens mit den Daten vom Vortag arbeiten möchte, nutzt zusätzlich den Abruf
per Web-API (Abschnitt 5): Dort stehen sie deutlich früher bereit.

**So sieht die Mail aus** — Betreff *Activity Flex for 10/14/2026*: Das Datum ist der Handelstag
im US-Format (Monat/Tag/Jahr), nicht der Versandtag. Der Name der Flex Query steht **nicht** im
Betreff, sondern nur im Dateinamen des Anhangs. Die Mails zum Kontoauszug (Abschnitt 6) heißen
*Persönlicher Kontoauszug für …* bzw. *Customized Activity Statement for …*.

![Posteingang: Die Berichte zum 14. und 15.10. kommen jeweils am Folgetag am Nachmittag](img/20-ibkr-einrichten/20-posteingang.png)

> [!WARNING]
> Der Abruf in `TradingJournal-Weaver` **löscht die verarbeiteten IBKR-Mails endgültig aus dem
> Posteingang** — die Anhänge liegen danach in `C:\Trade_XML\…` bzw. `C:\Trade_CSV\…`. Das
> betrifft alle Mails von `donotreply@interactivebrokers.com`, deren Betreff *Activity Flex*,
> *Trade Confirmation Flex*, *Activity Statement* oder *Kontoauszug* enthält — auch solche ohne
> verwertbaren Anhang. Wer diese Mails zusätzlich aufbewahren möchte, richtet im Mailprogramm
> eine Kopie bzw. Weiterleitung in einen anderen Ordner ein.

> [!WARNING]
> IBKR schickt die Berichte **immer an die E-Mail-Adresse, die beim Anlegen des Kontos
> hinterlegt wurde** — eine eigene Empfängeradresse nur für Berichte gibt es nicht. Das Postfach,
> das der Abruf in `TradingJournal-Weaver` liest (`IMAP_USERNAME`), muss also diese Adresse sein oder die
> Mails dorthin weiterleiten. Bei einer Weiterleitung muss der Absender
> `donotreply@interactivebrokers.com` erhalten bleiben — der Abruf filtert danach.

## 5. Abruf per Web-API (optional)

Der Abruf per Web-API ist ein zweiter, unabhängiger Weg zu denselben Daten — nützlich, falls an
einem Tag keine Mail ankommt. Und er ist **schneller**: IBKR erstellt den Bericht erst bei der
Anfrage, die Daten des Vortags stehen deshalb in der Regel schon **am Morgen** bereit — auch am
Samstag für den Handelstag Freitag, an dem keine Mail kommt. Ist der Bericht bei IBKR gerade noch
in Arbeit, wartet der Abruf kurz und versucht es automatisch erneut. Dafür braucht es zwei Dinge: eine eigene Flex Query und einen
Prüfcode.

**Eigene Query:** eine zweite Flex Query anlegen, **mit genau denselben Einstellungen** wie in
Abschnitt 2 (z. B. Name `act_money_api`). Diese Query wird **nicht** für die E-Mail-Zustellung
angehakt — sie wird nur abgerufen. Ihre Query-ID wie in Abschnitt 3 ablesen.

**Prüfcode:** In der Übersicht beim Kasten **Flex-Web-Service-Konfiguration** auf das Zahnrad
klicken (Abschnitt 1, Nr. 4). IBKR nennt den Zugangsschlüssel **Prüfcode** (englisch *Token*).

![Flex-Web-Service: Prüfcode](img/20-ibkr-einrichten/14-pruefcode.jpg)

| Nr. | Element | Bedeutung |
|---|---|---|
| — | **Flex-Web-Service-Status** | muss angehakt sein |
| 1 | **Aktiver Prüfcode** | der Schlüssel für `TradingJournal-Weaver` |
| 2 | **Aktivierungszeitraum** | Gültigkeit — rund **ein Jahr** |
| 3 | **Neuen Prüfcode generieren** | erzeugt einen neuen Schlüssel, der alte wird **sofort ungültig** |

Gibt es noch keinen Prüfcode, wird er mit *Neuen Prüfcode generieren* erstellt. In
`TradingJournal-Weaver/.env` werden Prüfcode und Query-ID als Paar eingetragen:

```
IBKR_FLEX_QUERIES=Prüfcode:Query-ID
```

Mehrere Konten bzw. Queries werden durch Kommas getrennt (`Prüfcode1:QueryID1,Prüfcode2:QueryID2`).

> [!WARNING]
> Der Prüfcode **läuft nach rund einem Jahr ab**. Danach scheitert der Web-API-Abruf mit Fehler
> 1012 („Token has expired“, siehe [Fehlerbehebung und häufige Fragen](90-fehlerbehebung.md)),
> bis ein neuer Prüfcode erzeugt und in der `.env` eingetragen ist — das Ablaufdatum am besten im
> Kalender notieren. *Neuen Prüfcode generieren* nur dann klicken, wenn der alte abgelaufen
> oder kompromittiert ist. Außerdem: Viele fehlgeschlagene Abrufe kurz hintereinander können zu
> einer vorübergehenden Sperre durch IBKR führen.

> [!CAUTION]
> Der Prüfcode ist ein Zugangsschlüssel zu den Kontodaten. Er gehört nur in die `.env` (die nie
> committet wird) — nicht in Screenshots, Chats oder Support-Anfragen.

## 6. Kontoauszug (CSV) für Kontostand und Rendite

Die Tageswerte des Kontos — Nettovermögen, Cash, Tagesrendite — liefert IBKR **nicht** über Flex
Queries, sondern nur im Kontoauszug, und den **nur per E-Mail**.

> [!NOTE]
> **Der Kontoauszug ist optional** — je Konto frei wählbar. Ohne ihn funktioniert das Journal
> vollständig: Trades, Kampagnen, Gewinn/Verlust und Statistiken kommen alle aus der Flex Query.
> Es fehlen nur die Kontostands-Kacheln auf dem Dashboard: *NAV aktuell*, *NAV Änderung (Tag)*,
> *TWRR*, *Cash EUR*, *Cash USD*, *Realisiert (Tag)*, *Unrealisiert (Tag)* und der *NAV-Verlauf*
> werden dann ausgeblendet, *Max Drawdown* zeigt „Keine NAV-Daten vorhanden“. Das Portfolio
> selbst zeigt die IBKR-Weboberfläche ohnehin aktueller und ausführlicher — wer dort nachsieht,
> kann auf den Kontoauszug gut verzichten.

> [!IMPORTANT]
> Dafür muss ein **eigener, benutzerdefinierter Kontoauszug** angelegt werden. Die
> Standard-Kontoauszüge von IBKR lassen sich nicht täglich per E-Mail zustellen — nur ein
> selbst angelegter Kontoauszug kommt jeden Tag als CSV ins Postfach.

Im Menü **Performance & Berichte** den Reiter **Kontoauszüge** öffnen. Unten im Abschnitt
**Benutzerdefinierte Kontoauszüge** einen neuen Kontoauszug anlegen, Kontoauszugstyp
**Kontoauszug**.

**Abschnitte** — diese fünf werden vom Import gelesen und sind Pflicht:

- **Kontoinformationen**
- **Nettovermögenswert**
- **Cash-Bericht**
- **Übersicht: realisierter & unrealisierter G&V**
- **Übersicht Monats- & Jahresbeginn bis heute**

Weitere Abschnitte stören nicht. Die Bilder zeigen eine funktionierende Auswahl, die zusätzlich
u. a. *Trades*, *Kapitalmaßnahmen*, *MTM-Performance-Übersicht* und *Transaktionsgebühren* enthält.

![Kontoauszug: Abschnitte (1)](img/20-ibkr-einrichten/16-kontoauszug-abschnitte-a.jpg)

![Kontoauszug: Abschnitte (2)](img/20-ibkr-einrichten/17-kontoauszug-abschnitte-b.jpg)

**Einstellungen und Zustellungskonfiguration** am Ende des Formulars:

| Einstellung | Wert |
|---|---|
| Konto-ID durch Konto-Pseudonym ersetzen? | **Nein** (1) |
| Format | **CSV** (2) |
| Zeitraum | **Täglich** (2) |
| Sprache | **English** (2) |

![Kontoauszug: Format, Zeitraum, Sprache](img/20-ibkr-einrichten/18-kontoauszug-zustellung.jpg)

> [!IMPORTANT]
> Die **Sprache muss English sein**: Der Import erkennt die Abschnitte und Zeilen an ihren
> englischen Bezeichnungen (z. B. *Net Asset Value*, *Ending Cash*).

> [!NOTE]
> Im Bild steht das Pseudonym (1) auf *Ja*. Das funktioniert nur, solange für das Konto kein
> Pseudonym vergeben ist — dann setzt IBKR die teilweise maskierte Kontonummer ein. **Nein** ist
> die sichere Wahl.

**Zustellung:** zurück im Reiter **Kontoauszüge** rechts beim Kasten **Zustellung der
Kontoauszüge** auf das Zahnrad klicken.

![Kontoauszüge: Zustellung](img/20-ibkr-einrichten/15-kontoauszuege-uebersicht.jpg)

Im Abschnitt **Zustellung von täglichen, benutzerdefinierten Auszügen** über das Zahnrad
Zustellungsmethode **E-Mail** wählen und den neuen Kontoauszug mit Format **CSV** anhaken — wie
bei der Flex Query in Abschnitt 4.

![Zustellung der täglichen, benutzerdefinierten Auszüge](img/20-ibkr-einrichten/19-kontoauszug-zustellung-taeglich.jpg)

Die Mail kommt an dieselbe Konto-Adresse wie die Flex Query (Betreff *Activity Statement* bzw.
*Kontoauszug*). Die Standard-Kontoauszüge oben auf der Seite (täglich, monatlich) sind für das
Journal nicht nötig. Der **monatliche Kontoauszug lässt sich in der Zustellung allerdings nicht
abwählen** — er kommt also zusätzlich einmal im Monat per Mail, auch wenn er nicht gebraucht
wird. Enthält sein Betreff *Kontoauszug* bzw. *Activity Statement*, löscht der Abruf auch diese
Mail aus dem Posteingang (siehe Hinweis in Abschnitt 4) — wer den Monatsauszug behalten möchte,
sichert ihn vorher oder lädt ihn später im IBKR-Kundenportal herunter.

## 7. Zusammenfassung: was wohin gehört

| Aus dem Kundenportal | Eintrag in `TradingJournal-Weaver` |
|---|---|
| E-Mail-Adresse des Kontos (bzw. Postfach mit Weiterleitung) | `.env`: `IMAP_USERNAME`, `IMAP_PASSWORD`, `IMAP_SERVER` |
| Prüfcode + Query-ID der Web-API-Query | `.env`: `IBKR_FLEX_QUERIES=Prüfcode:Query-ID` |
| Kontonummer (letzte vier Ziffern) | `accounts.toml`: Zuordnung zu Benutzer und Environment |

**Checkliste je Konto:**

1. Flex Query mit *Trades*, *Optionsausübungen, -zuteilungen und -fälligkeiten*, *Kapitalmaßnahmen* — jeweils *Alle auswählen*
2. XML, letzte 8 Kalendertage (oder mehr), `dd/MM/yyyy` · `HHmmss` · `;`, Pseudonym *Nein*
3. Flex Query für die tägliche E-Mail-Zustellung angehakt
4. *(optional)* zweite, gleich eingestellte Query + Prüfcode für die Web-API, Ablaufdatum notiert
5. *(optional)* Benutzerdefinierter Kontoauszug: fünf Pflicht-Abschnitte, CSV, täglich, English, Pseudonym *Nein*
6. *(optional)* Kontoauszug für die tägliche E-Mail-Zustellung angehakt
7. Kontonummer in `accounts.toml` eingetragen
