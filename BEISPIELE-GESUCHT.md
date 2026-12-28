# Beispiele gesucht — Sonderfälle, die ich selbst nicht prüfen konnte

Das TradingJournal verarbeitet die Berichte, die Interactive Brokers (IBKR) als **Flex Query**
(XML) liefert. Geprüft ist alles, was in meinen eigenen Konten bisher vorgekommen ist. Einige
Ereignisse sind dort aber **noch nie aufgetreten** — für sie weiß ich weder sicher, wie IBKR sie in
der XML-Datei darstellt, noch, ob das Journal sie richtig verarbeitet.

Hier hilft die Gemeinschaft: Wer einen dieser Fälle schon einmal im eigenen Konto hatte, kann mit
einer Beschreibung oder — noch besser — mit der **anonymisierten XML-Datei des betreffenden Tages**
viel bewirken. Schon eine Antwort auf eine einzelne Frage unten hilft.

> [!CAUTION]
> Flex-Query-Dateien enthalten vollständige Handelsdaten. **Vor dem Teilen die Kontonummer
> überall ersetzen** (z. B. durch `U1234567`, bei Paper-Konten `DU1234567`) — sie steht im Kopf
> jedes Tagesberichts und an jedem Trade. Trade-IDs, Kurse und Mengen bitte lassen, sonst ist der
> Fall nicht nachvollziehbar. Die genaue Anleitung steht im technischen Handbuch,
> [Bekannte Grenzen und offene Fragen](docs/handbuch/technik/90-bekannte-grenzen.md), Abschnitt
> „Mithelfen“.

**Wohin?** Am besten ins Forum, in dem das TradingJournal vorgestellt wurde. Mit GitHub-Konto geht
es auch als Issue im Repository
[TradingJournal-Weaver](https://github.com/mike-1140/TradingJournal-Weaver) — dafür gibt es die
Vorlage [„Beispiel für ungetesteten Fall“](https://github.com/mike-1140/TradingJournal-Weaver/issues/new?template=beispiel.yml).

---

## Übersicht

| Nr. | Fall | Bisher gesehen | Dringlichkeit |
|---|---|---|---|
| 1 | Forward Split während einer offenen Option oder eines Spreads | einmal, mit offenem Spread | **hoch** — verfälscht Positionen |
| 2 | Forward Split und `SS`-Split bei Aktien | nur Reverse Splits | mittel |
| 3 | Teil-Zuteilung (z. B. 2 von 5 verkauften Puts) | nie | niedrig — Code angepasst, Bestätigung mit echten Daten fehlt |
| 4 | Vorzeitige Zuteilung des verkauften Beins eines Spreads | bei einer einzelnen Option ja, bei einem Spread nie | mittel |
| 5 | Ausübung eigener Optionen mit Aktienlieferung | bei Puts im Spread ja, bei Calls nie | mittel |
| 6 | Spin-off, Delisting und andere Kapitalmaßnahmen | Symbolwechsel und Übernahme (Bargeld, Aktien + Bargeld) ja, Rest nie | mittel — hält die Verarbeitung an |
| 7 | Rolls und schließende Combo-Orders: Feld `openCloseIndicator` | ja, aber Feld ungeprüft | mittel |
| 8 | Futures und Optionen auf Futures | nie | niedrig |
| 9 | Konto mit anderer Basiswährung als EUR | nie | niedrig |
| 10 | Schritt `enrich` ohne Marktdaten-Abo | nie, mein Konto hat ein Abo | mittel — betrifft nur Delta und IV-Rang |
| 11 | Reverse Split mit offener Option | einmal, mit offenem Spread | niedrig — Bestätigung mit weiteren Daten |

---

## 1. Forward Split während einer offenen Option oder eines Spreads

**Worum es geht:** Bei einem Split passt die Börse laufende Optionen an — je nach Verhältnis
ändern sich Anzahl, Ausübungspreis, Multiplikator oder Symbol des Kontrakts (bei krummen
Verhältnissen entstehen oft „angepasste“ Kontrakte mit Sondersymbol wie `XYZ1`, die z. B. nur
noch 50 statt 100 Aktien liefern, oder 50 Aktien plus Bargeld). Das Journal
erkennt den Split, stellt aber **offene Options-Positionen nicht auf den neuen Kontrakt um**. Ein
späterer Verfall oder Rückkauf unter dem neuen Kontrakt würde dann eine falsche Gegenposition
eröffnen.

**Bisher gesehen** — der einzige Fall: TQQQ, Forward Split 2:1 am 20.11.2025 (Paper-Konto), mit
offenem Bull Put Spread 75/85, 1 Kontrakt. Im Abschnitt *Kapitalmaßnahmen* standen genau zwei
Options-Zeilen mit derselben `actionID`:

```xml
<CorporateAction type="FS" actionID="160563833" reportDate="20/11/2025" assetCategory="OPT"
  symbol="TQQQ 251219P00037500" quantity="1"  multiplier="100" underlyingSymbol="TQQQ"
  description="TQQQ(US74347X8314) SPLIT 2 FOR 1 (TQQQ 251219P00037500, TQQQ 19DEC25 37.5 P, )" />
<CorporateAction type="FS" actionID="160563833" reportDate="20/11/2025" assetCategory="OPT"
  symbol="TQQQ 251219P00042500" quantity="-1" multiplier="100" underlyingSymbol="TQQQ"
  description="TQQQ(US74347X8314) SPLIT 2 FOR 1 (TQQQ 251219P00042500, TQQQ 19DEC25 42.5 P, )" />
```

Das passt nicht zum erwarteten Bild „alter Kontrakt raus, neuer Kontrakt rein“: Je Bein gibt es
genau eine Zeile, das Symbol trägt schon den neuen Ausübungspreis (37,5 und 42,5), und `quantity`
ist nur der **Zuwachs** (+1 beim gekauften, −1 beim verkauften Bein). Der Verfall am 19.12. kam
dann mit je 2 Kontrakten. Ob IBKR das bei anderen Verhältnissen und bei einer einzelnen Option
genauso meldet, ist offen.

**Fragen:**

1. Welche Zeilen liefert IBKR im Abschnitt *Kapitalmaßnahmen* für eine **einzelne offene Option**
   bei einem Split? Ebenfalls nur der Zuwachs?
2. Wie sieht der **neue Kontrakt** bei krummen Verhältnissen aus (z. B. 3:2): geänderter
   Multiplikator oder ein Sondersymbol (z. B. `TQQQ1`)?
3. Bei einem Spread oder mehreren Positionen mit **mehr als zwei Beinen**: alle Zeilen mit
   derselben `actionID`?
4. Wie meldet IBKR später den **Verfall, die Zuteilung oder den Rückkauf** des angepassten
   Kontrakts — unter welchem Symbol und mit welcher Menge?

**Was hilft:** die XML-Datei des Split-Tags und die des späteren Verfalls bzw. Rückkaufs, dazu
kurz die Position vor dem Split (z. B. „Bull Put Spread 42,5/37,5, 1 Kontrakt“).

---

## 2. Forward Split und `SS`-Split bei Aktien

**Worum es geht:** Geprüft sind nur **Reverse Splits** (Zusammenlegung, Typ `RS`). Für sie liefert
IBKR ein Paar mit derselben `actionID`: die alten Aktien mit negativer Menge und Symbol-Endung
`.OLD`, die neuen mit positiver Menge. Das Journal rechnet für die Typen `RS`, `FS` (Forward Split)
und `SS` gleich: Faktor = neue Menge ÷ alte Menge.

**Bisher gesehen** (Reverse Split 1:50):

```xml
<CorporateAction type="RS" actionID="150790904" assetCategory="STK" symbol="APDN"     quantity="30" ... />
<CorporateAction type="RS" actionID="150790904" assetCategory="STK" symbol="APDN.OLD" quantity="-1500" ... />
```

**Fragen:**

1. Liefert IBKR bei einem **Forward Split** (z. B. 2:1, 4:1) dasselbe Paar aus `.OLD`- und neuer
   Zeile?
2. Was bedeutet der Typ **`SS`** genau, und wie sieht er in der XML aus?
3. Was passiert mit **Bruchteilen** (z. B. 3:2-Split bei ungerader Stückzahl): eigene Zeile mit
   Barausgleich?

**Was hilft:** die XML-Datei des Split-Tags.

---

## 3. Teil-Zuteilung

**Worum es geht:** Ein einzelner Kontrakt wird immer **ganz** zugeteilt — bei normalen
US-Aktienoptionen also immer 100 Aktien je Kontrakt, nie 50. Gemeint ist hier, dass von einer
**Position aus mehreren Kontrakten** nur ein Teil zugeteilt wird. Beispiel: 5 Puts verkauft, nur 2
werden zugeteilt — es kommen 200 Aktien ins Depot, die übrigen 3 Puts bleiben offen bzw. verfallen.
Die Börse lost kontraktweise aus; es kann also jeden beliebigen Teil der Kontrakte treffen.
(Kontrakte mit z. B. 50 Aktien gibt es nur nach einer Kapitalmaßnahme, siehe Fall 1.)

Bei einer Zuteilung verbindet das Journal die Option mit dem gelieferten Aktien-Trade. Ist nur ein
Teil der Kontrakte einer Position betroffen, übernimmt der Code den Status *Assigned* inzwischen
auch für die Teilmenge (vorher stand dort *Closed*) — mit echten IBKR-Daten einer
Teil-Zuteilung ist das aber noch nicht geprüft.

**Fragen:**

1. Wie meldet IBKR eine Teil-Zuteilung: ein Eintrag im Abschnitt *Optionsausübungen,
   -zuteilungen und -fälligkeiten* mit der Teilmenge, und die restlichen Kontrakte verfallen oder
   bleiben offen in einem eigenen Eintrag?
2. Kommt der Aktien-Trade als eigene Zeile mit derselben Menge × Multiplikator?

**Was hilft:** die XML-Datei des Zuteilungstags.

---

## 4. Vorzeitige Zuteilung des verkauften Beins eines Spreads

**Worum es geht:** Bei einem Credit-Spread kann das verkaufte Bein **vor dem Verfall** zugeteilt
werden (bei Calls oft vor einem Dividendentermin). Dann liegen plötzlich Aktien im Depot, während
das gekaufte Bein noch läuft. Zuteilungen am Verfallstag sind geprüft, vorzeitige nur bei einer
einzelnen Option (siehe unten), nicht bei einem Spread.

**Bisher gesehen** — vorzeitige Zuteilung eines **Covered Calls** (kein Spread): OMEX, Call mit
Ausübungspreis 2 und Verfall 17.10.2025, zugeteilt am **14.10.2025**; ein zweiter Call (Ausübungspreis
3, Verfall 21.11.2025) lief weiter und verfiel später. In der XML sieht das genauso aus wie eine
Zuteilung am Verfallstag — je zwei Zeilen in zwei Abschnitten:

```xml
<!-- Abschnitt Optionsausübungen, -zuteilungen und -fälligkeiten -->
<OptionEAE date="14/10/2025" transactionType="Assignment" symbol="OMEX  251017C00002000" quantity="1" ... />
<OptionEAE date="14/10/2025" transactionType="Sell"       symbol="OMEX"                  quantity="-100" tradePrice="2" ... />

<!-- Abschnitt Trades: automatische Buchungen, Kennzeichen notes="A" -->
<Trade transactionType="BookTrade" assetCategory="OPT" symbol="OMEX  251017C00002000" buySell="BUY"
       quantity="1"    tradePrice="0" openCloseIndicator="C" notes="A" ... />
<Trade transactionType="BookTrade" assetCategory="STK" symbol="OMEX" buySell="SELL"
       quantity="-100" tradePrice="2" openCloseIndicator="C" notes="A" ... />
```

Das Journal hat das richtig verarbeitet: Option als zugeteilt (*Assigned*), Aktien zum
Ausübungspreis verkauft, der zweite Call blieb als eigene Position offen.

**Fragen:**

1. Ist die Darstellung bei einem **Spread** dieselbe — und wie meldet IBKR das gekaufte Bein, das
   danach noch läuft?
2. Was zeigt das Journal danach in der Spreads-Ansicht und in der Kampagne — ist der Spread noch
   offen, und wird das verbliebene Bein richtig weitergeführt?

**Was hilft:** die XML-Datei des Zuteilungstags und die der späteren Glattstellung.

---

## 5. Ausübung eigener Optionen mit Aktienlieferung

**Worum es geht:** Wer eine **gekaufte** Option selbst ausübt (Exercise), bekommt bzw. liefert
Aktien. Geprüft ist bisher nur die Ausübung des gekauften Puts in einem Put-Spread, bei der
gleichzeitig der verkaufte Put zugeteilt wurde: Option und Aktien-Trade kommen als `BookTrade` mit
`notes="Ex"`. Die Verknüpfung zwischen ausgeübter Option und Aktien-Trade fehlt dabei heute
(siehe [Roadmap](ROADMAP.md)). Für gekaufte Calls und einzeln ausgeübte Optionen fehlen Daten.

**Fragen:**

1. Steht im Abschnitt *Optionsausübungen* der Typ `Exercise`, und kommt der Aktien-Trade als
   eigene Zeile mit Hinweis auf die Ausübung?
2. Gibt es Unterschiede zwischen ausgeübten **Calls** (Aktien kommen) und **Puts** (Aktien gehen)?

**Was hilft:** die XML-Datei des Ausübungstags.

---

## 6. Spin-off, Delisting und andere Kapitalmaßnahmen

**Worum es geht:** Eigens behandelt werden Splits, Umbenennungen mit neuer ISIN (Typ `IC`) und
Übernahmen (Typ `TC`) gegen Bargeld oder gegen ein neues Papier. Jeder andere Typ hält die Verarbeitung an, damit nichts
falsch gebucht wird — bis die Behandlung ergänzt ist, bleiben die Daten dann liegen.

**Bisher gesehen:**

```xml
<!-- Umbenennung: Paar mit gleicher actionID, gleiche Stückzahl, neue conid -->
<CorporateAction type="IC" actionID="180708511" assetCategory="STK" symbol="AOMC" quantity="16" ... />
<CorporateAction type="IC" actionID="180708511" assetCategory="STK" symbol="OMEX" quantity="-16" ... />
<!-- Übernahme gegen Bargeld: eine Zeile, proceeds = Abfindung -->
<CorporateAction type="TC" actionID="177825328" assetCategory="STK" symbol="CBZ" quantity="-182" proceeds="10010" ... />
<!-- Übernahme gegen Aktien + Bargeld: Paar mit gleicher actionID, neues Papier mit proceeds 0 -->
<CorporateAction type="TC" actionID="180979240" assetCategory="STK" symbol="CHMI" quantity="-134" proceeds="124.62" ... />
<CorporateAction type="TC" actionID="180979240" assetCategory="STK" symbol="MITT" quantity="41.0442" proceeds="0" ... />
```

**Fragen:**

1. Welcher **Typ** (`type`) steht in der XML für Spin-off und Delisting? Wie sieht eine Fusion mit mehreren neuen Papieren oder mit offenen Optionen aus?
2. Kommen die Zeilen als Paar (alt raus, neu rein) mit derselben `actionID`?
3. Bei einem **Spin-off**: Wie wird der Einstandspreis zwischen alter und neuer Aktie aufgeteilt —
   steht das in der XML?
4. Was passiert mit **Optionen** auf die betroffene Aktie?

**Was hilft:** die XML-Datei des Ereignistags. Auch eine reine Beschreibung („Fusion von A und B,
1 A-Aktie wurde zu 0,8 B-Aktien“) mit dem `type` aus der XML hilft schon.

---

## 7. Rolls und schließende Combo-Orders: das Feld `openCloseIndicator`

**Worum es geht:** Ein Roll als Combo-Order (alte Option zurückkaufen, neue verkaufen) wird heute
als Calendar- oder Diagonal-Spread erkannt, und das Zurückkaufen eines Spreads per Combo erscheint
als „umgekehrter“ Spread. Abhilfe wäre, Beine, die eine bestehende Position **schließen**, vor der
Erkennung herauszufiltern. Dafür gibt es in der XML das Feld `openCloseIndicator` (`O` = eröffnend,
`C` = schließend).

**Frage:** Füllt IBKR `openCloseIndicator` bei **allen Beinen** einer Combo-Order zuverlässig —
auch bei Rolls, bei denen ein Bein schließt und eines eröffnet? Gibt es Fälle mit leerem Feld oder
`C;O`?

**Was hilft:** die XML-Datei eines Tages mit einem Roll per Combo-Order.

---

## 8. Futures und Optionen auf Futures

**Worum es geht:** Der Import ist für Aktien, Aktien- und Indexoptionen sowie Devisentausch gebaut
und mit solchen Daten geprüft. Futures (`FUT`) und Optionen auf Futures (`FOP`) kamen nie vor.

**Frage:** Wer Futures handelt: Läuft der Import durch, und stimmen Positionen und Ergebnis? Wenn
nicht — welche Fehlermeldung erscheint im Protokoll?

**Was hilft:** eine XML-Datei mit einem Future-Trade (Eröffnung und Schließung).

---

## 9. Konto mit anderer Basiswährung als EUR

**Worum es geht:** Alle Umrechnungen sind mit **EUR als Basiswährung** geprüft (Beträge in
Handelswährung, zusätzlich in EUR über den Wechselkurs `fxRateToBase`, den IBKR je Trade liefert).
Bei einem Konto in USD, CHF oder GBP sind die Werte zwar ebenfalls vorhanden, aber nicht geprüft —
und Spalten wie „EUR“ wären dann falsch beschriftet.

**Frage:** Wer ein Konto mit anderer Basiswährung hat: Zeigt das Journal plausible Werte, und
welche Stellen sind irreführend beschriftet?

**Was hilft:** eine Beschreibung mit Screenshot (Beträge dürfen geschwärzt sein).

---

## 10. Schritt `enrich` ohne Marktdaten-Abo

**Worum es geht:** Der optionale Schritt `enrich` holt historische Minutenkurse des Basiswerts und
die IV-Historie aus der TWS und berechnet daraus Delta, IV, IVR und IVP. Mein Konto hat ein
Marktdaten-Abo, deshalb kann ich nicht prüfen, ob es auch ohne geht. Der Code kommt damit klar,
wenn nichts zurückkommt (die Werte bleiben leer, in `trade_greeks.error` steht ein Hinweis), aber
welche Antwort IBKR dann gibt, weiß ich nicht.

**Fragen:**

1. Liefert die TWS **ohne Marktdaten-Abo** die Werte, oder bleiben sie leer? Unterscheidet sich das
   zwischen Aktien und Indizes (SPX)?
2. Funktioniert es im **Paper-Modus**, wenn die Marktdaten des Echtgeld-Kontos nicht freigegeben
   sind?

**Was hilft:** ein Lauf von `python -m src.enrich_greeks --seit JJJJ-MM-TT` und die Texte aus der
Spalte `error` der Tabelle `trade_greeks`, dazu kurz, welche Abos das Konto hat.

---

## 11. Reverse Split mit offener Option

**Worum es geht:** Bei einer Zusammenlegung ändert sich der Kontrakt anders als beim Forward
Split: Die Anzahl bleibt gleich, die Option liefert weniger Aktien, unter einem Sondersymbol.

**Bisher gesehen** (Reverse Split 1:25, Put-Spread offen bis zum Verfall): IBKR bucht für die
Optionen **keine** Kapitalmaßnahme. Der Kontrakt behält seine `conid` und seinen Strike, heißt
danach aber `XYZ1 …` und liefert 4 statt 100 Aktien. Zuteilung und Ausübung kamen als 4 Aktien zum
Preis Strike × 100 / 4. Das Journal hat das richtig verbucht. Ein zweites Beispiel, etwa mit
einem Call oder einem anderen Verhältnis, würde das bestätigen.

**Fragen:**

1. Liefert IBKR auch bei dir keine Zeilen im Abschnitt *Kapitalmaßnahmen* für die offene Option?
2. Wie heißt der angepasste Kontrakt, und wie viele Aktien liefert er — auch bei krummen
   Verhältnissen (Bruchteile, Barausgleich für Reste)?
3. Unter welchem Symbol und mit welcher Menge kommt später der Verfall, die Zuteilung oder der
   Rückkauf?

**Was hilft:** die XML-Datei des Split-Tags und die des späteren Verfalls bzw. Rückkaufs, dazu
kurz die Position vor dem Split.
