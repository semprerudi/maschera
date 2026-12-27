# Evaluation

## Evaluation

| Set | Ort | Zweck |
|---|---|---|
| **Synthetisch** | aus der Haltezone erzeugt (`tools/mess_synthetisch.py`) | reproduzierbar mit denselben Namenslisten, Erzeuger, Keim und Code-Stand; ohne gebaute Listen bricht die Messung ab (seit 2.6.0) |
| **Dokument-Testset** | lokal, nie im Repository | echte Dokumentarten, Personendaten durch Nomenklaturwerte ersetzt |

**Wer nur auf synthetischen Daten aus dem eigenen Generator misst, misst,
ob das Modell den Generator gelernt hat.** Deshalb beide:

    synthetisch   = misst genau, sieht nur die eigene Welt
    Golddokument  = misst grob, sieht die Wirklichkeit

Das Dokument-Testset enthält echte Dokumente, auch nach dem Ersetzen der
Werte bleibt ihre Struktur schützenswert. Es wird nicht veröffentlicht;
nur seine Zahlen. Siehe [09 Evaluation](09_evaluation.md).

**Der Report weist die Fehlerbudget-Klassen getrennt aus** ([06 Erkennung](06_erkennung.md))
und nennt die **Leckrate**, den gewichteten Anteil der Entitäten, die
maskiert werden müssten und es nicht wurden, mit der absoluten Zahl
daneben. Gezählt werden nur offene Buchstaben und Ziffern; Leerraum und seit 2.7.0 auch
Satzzeichen neben einem Platzhalter (Anführungszeichen, Bindestrich, Komma) sind kein Leck.
Die Zahlen bis 2.6.0 zählten Satzzeichen mit und sind deshalb etwas höher.

## Messen

Die Kennzahlen des ausgelieferten Modells stehen im README, mit beiden
Messgeräten: der reproduzierbaren synthetischen Messung
(`tools/mess_synthetisch.py`) und den Golddokumenten, die niemand
nachrechnen kann, weil sie echte Personendaten enthalten. Wie sich jeder
ein eigenes Testset anlegt, steht in [09 Evaluation](09_evaluation.md).

Zwei Regeln für das Lesen dieser Zahlen:

**Eine Gesamtzahl misst die Mischung des Testsets, nicht die Kette.**
Kommen leichtere Dokumente dazu, steigt der Micro-F1, ohne dass sich etwas
verbessert hat. Vergleichbar ist nur die Tabelle je Dokument, und nur am
selben Testset, wer eine Maildomain in einem Golddokument ersetzt, hat ein
anderes Testset.

**Gemessen wird der Weg des Produkts.** Seit 3.0.0 rechnen beide Messgeräte
über `core/kette.py` `vorhersage()`: Modell, Muster, eigene Regeln, Schwellen und
Propagation wie in der App, nur ohne das Straffen der Leerzeilen, weil die
Goldspannen auf den Originaltext zeigen. Bis 2.9 lief die Messung über `merge()`
allein, ohne Propagation; `--nur-merge` rechnet diesen Weg, damit ältere Zahlen
nachprüfbar bleiben. Zahlen aus beiden Wegen sind nicht vergleichbar.

**Ein kleines Testset löst wenig auf.** `tools/streuung.py` sagt, ob ein
Unterschied grösser ist als das Rauschen zwischen Läufen.

### Die Schwellen sind gemessen, nicht gesetzt

`tools/kalibriere_schwellen.py` **setzt keine Schwelle.** Es zeigt für jedes
Tag die Kurve: bei welchem Wert wie viele Lecks entstehen und wie viel
übermaskiert wird. Welcher Punkt richtig ist, ist eine fachliche
Entscheidung, bei `RELIGION` wiegt ein Leck schwerer als bei `TIME`. Dafür
gibt es die Budgets `R`/`A`/`P`, und deshalb schlägt das Werkzeug vor und
schreibt nichts.

⚠️ Tags unter fünf Belegen werden weggelassen. Eine Schwelle auf einer
einzigen Goldspanne ist geraten, nicht gemessen; die Belegzahl steht
deshalb in jeder Zeile.

### Vergleich mit anderen Werkzeugen (seit 3.0.0, S8)

Dezember 2026, MASCHERA mit `ch-v83` (gemessen am 24.12.2026, davor 0.8 und 0.5 % mit `ch-v74b`) gegen Presidio (Standard, spaCy `*_lg`),
GLiNER `urchade/gliner_multi_pii-v1` (Schwelle 0.5) und den OpenAI Privacy Filter
(Bibliothek `opf`, Viterbi-Decoder), alle lokal auf der CPU. Gezählt wird ohne Rücksicht
auf die Bezeichnung: eine Angabe ist geschützt, wenn jedes Zeichen ausser Leerraum
verdeckt ist.

| Angaben ganz oder teilweise lesbar | MASCHERA | GLiNER | Presidio | OpenAI |
|---|---|---|---|---|
| 40 Wikipedia-Biografien (533) | 0.4 % | 11.8 % | 17.1 % | 82.6 % |
| 16 Alltagsdokumente (201) | 0 % | 21.4 % | 30.8 % | 12.9 % |
| 300 synthetische Dokumente (2981) | 0.0 % | 6.8 % | 27.4 % | 14.8 % |
| Zu viel verdeckt, Wikipedia | 30.7 % | 6.2 % | 4.8 % | 1.2 % |

Regeln, vor dem Markieren festgelegt. **Muss verdeckt sein:** Personennamen und Teile
davon, Daten mit Tag oder Monat, Gemeinden und Städte, Strassen, E-Mail, Telefon, AHV,
IBAN, Organisationen. **Darf, muss nicht:** Jahreszahlen allein, Kantone, Länder,
Regionen, Behörden als Amt, Berufe, Familienrollen, Uhrzeiten, Herkunftswörter. Die
Zeile «zu viel verdeckt» zählt nur Zeichen ausserhalb beider Gruppen.

Die synthetischen Dokumente stammen aus der Haltezone (Keim 99) und haben für MASCHERA
einen Heimvorteil: die Satzvorlagen kennt das Modell aus dem Training. Der OpenAI-Filter
lässt Personen des öffentlichen Lebens nach seiner Modellkarte absichtlich stehen; das
erklärt die 82.6 % im Wikipedia-Satz. Die Regeln `orte_und_vornamen` und «Monat nach
Zeitwort» (Kapitel 04) sind nach Fehlern auf dem Wikipedia-Satz entstanden; vorher blieben
dort 1.5 % lesbar. Beide Sätze halfen bei der Auswahl von
`ch-v83` unter mehreren Kandidaten. Für MASCHERA sind sie damit keine unabhängigen Tests mehr.
Von allen 770 markierten Angaben des Wikipedia-Satzes, Organisationen eingeschlossen, sind 54 nicht
ganz verdeckt; meist bleibt nur das Gattungswort stehen («Universität [CITY_1]»), sechs Wörter
bleiben ganz lesbar (etwa «UNESCO»).

Nachrechnen: Texte, Markierungen und Skripte liegen in `tools/vergleich/` (Wikipedia-Texte
mit Quelle, Fassung und Lizenz CC BY-SA 4.0). `saetze.py <satz>` baut einen Satz samt
Vorhersage von MASCHERA, `fremde.py laufen <satz> <werkzeug>` lässt ein fremdes Werkzeug
laufen (eigene Umgebung), `fremde.py auswerten <satz>` druckt die Tabelle.

## Golddokumente: ein eigenes Testset anlegen

Golddokumente sind echte Dokumente mit von Hand geprüften Spannen. Sie
messen, was synthetische Daten nicht messen können: ob die Kette mit
Dokumentarten zurechtkommt, die keine Vorlage kennt.

    synthetisch   = misst genau, sieht nur die eigene Welt
    Golddokument  = misst grob, sieht die Wirklichkeit

**Das Testset wird nicht mitgeliefert.** Auch mit ersetzten Werten bleibt
die Struktur eines echten Dokuments schützenswert. Wer an eigenen
Dokumenten messen will, legt sich ein eigenes Set an, die Werkzeuge dafür
sind hier beschrieben.

---

### Wo die Dokumente liegen

```
<gold>/<pack>/real/      die Golddokumente (JSON)
<gold>/<pack>/markup/    die markierten Fassungen (Text)
<gold>/<pack>/berufe/    Prüfset Berufe (seit 2.5)
<gold>/<pack>/familie/   Prüfset Familienrollen (seit 2.5)
<gold>/<pack>/protokoll/ Prüfset Protokollköpfe (seit 2.5, synthetisch)
```

Die Arten stehen in `core/pfade.ARTEN`. `eval_documents.py --art ART` misst eine davon,
`--ohne TAG` lässt Tags im Klartext (für «Namen bei ORG offen» im Prüfset `protokoll`:
`--art protokoll --ohne ORG`), `--lecks-ohne-wert` zeigt jedes Leck mit Ort, offenen
Zeichen und den Vorhersagen dort, ohne den Wert.

`<gold>` ist:

1. `MASCHERA_GOLD`, falls gesetzt.
2. Sonst der Datenordner des Programms: `~/.local/share/maschera/gold`
   (bzw. `$XDG_DATA_HOME/maschera/gold`, unter Windows `LOCALAPPDATA`).

Aufgelöst wird der Pfad in `core/pfade.py` (`gold_lesen()`,
`gold_schreiben()`): kein Werkzeug baut ihn selbst.
`tests/test_goldpfad.py` hält das fest.

**Ausserhalb des Projektbaums, und das ist Absicht.** Alles, was über den
Baum geht, `git add -A`, ein Tar, ein zu weit gefasster Suchlauf , ,
erreicht die Dokumente so strukturell nicht.

**Ein leerer Ort meldet sich.** Findet ein Werkzeug kein Testset, sagt es,
wo es gesucht hat. Eine Messung über ein leeres Verzeichnis, die «0 Lecks»
meldet, wäre der gefährlichste Befund überhaupt.

---

### `real/`: das Dateiformat

Eine Datei je Dokument, `<id>.json`:

| Feld | Bedeutung |
|---|---|
| `id` | Kennung, zugleich Dateiname, z. B. `de-brief-001` |
| `lang` | `de`, `fr`, `it`, `en` |
| `doctype` | z. B. `mailverlauf`, `formular` |
| `herkunft` | woher das Dokument stammt |
| `geprueft` | siehe unten |
| `text` | der volle Text |
| `spans` | `{tag, start, end, wert}`, die Goldspannen |
| `zu_pruefen` | Restverdacht aus `restverdacht()`, noch nicht entschieden |

**`geprueft: false` heisst: zählt nicht.** `tools/eval_documents.py`
überspringt solche Dateien, ausser mit `--auch-ungeprueft`. Ein Vorschlag
der eigenen Kette ist kein Massstab für dieselbe Kette, sonst prüfte das
Modell sich selbst.

`tools/kalibriere_schwellen.py` meldet beide leeren Fälle getrennt: keine
Datei, und Dateien-aber-keine-`geprueft`.

---

### `markup/`: die markierten Fassungen

`.txt`-Dateien, in denen die Spannen als Markierungen im Text stehen und die
Werte **bereits durch erfundene ersetzt sind**:

    Von: [[FULLNAME:Hasli]] [[GIVENNAME:Leopold]] <[[EMAIL:l.h@example.ch]]>

---

### Der Weg von einem Dokument zum Gold

**Wer ersetzt, weiss die Spannen.** Markieren und Ersetzen geschehen in
einem Durchgang; die Spannen ergeben sich aus den Einsetzpositionen.

```sh
# Öffentliche Musterbriefe holen (EDÖB) — oder eigene Dokumente nehmen
python3 tools/hole_musterbriefe.py --liste
python3 tools/hole_musterbriefe.py --holen

# Vormarkieren — die Kette schlägt vor
python3 tools/gold_from_markup.py --vormarkieren <datei> \
    --model runs/ch-v83 --out <datei>.markiert.txt

# Im Editor, in EINEM Durchgang:
#    Tags korrigieren UND die Werte durch erfundene ersetzen

# Anlegen — die Spannen stimmen konstruktionsbedingt
python3 tools/gold_from_markup.py --anlegen <datei>.markiert.txt \
    --id de-brief-001 --lang de --doctype mailverlauf

# Messen
python3 tools/eval_documents.py --model runs/ch-v83
```

Vor dem Anlegen läuft `restverdacht()` über den unmarkierten Text. Findet es
etwas, das nach einem Personendatum aussieht, bricht das Werkzeug ab, statt
es still ins Testset zu schreiben.

Werte nachträglich ersetzen: `tools/gold_ersetzen.py`, die Spannen wandern
mit.

Beim Ersetzen gilt: **erfundene, aber plausible Schweizer Werte.** Steht
Unsinn im Dokument, misst das Testset an etwas, das so nie vorkommt.

---

### Wie viel ein kleines Testset aussagt

Wenig Feines. Ein Testset aus einer Handvoll Dokumenten löst Unterschiede
von wenigen Hundertsteln Micro-F1 nicht auf, und eine Gesamtzahl über
verschieden schwere Dokumente misst auch die Mischung des Sets.
`tools/eval_documents.py` weist deshalb jedes Dokument einzeln und nach
Sprache und Dokumenttyp aus, und `tools/streuung.py` sagt, ob ein
Unterschied grösser ist als das Rauschen.

Golddokumente kommen aus der Welt oder sie taugen nicht, deshalb wächst
ein solches Set langsam und von Hand.
