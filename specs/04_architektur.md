# Architektur

MASCHERA ist ein lokaler Python-Dienst mit einer Weboberfläche ohne
Fremdbibliotheken. Das eigene Fenster, der Browser und der Serverbetrieb zeigen
dieselbe Oberfläche und sprechen denselben Dienst an.

## Komponenten

```mermaid
flowchart TB
  subgraph hülle[Hülle]
    F["Eigenes Fenster<br>app/fenster.py, pywebview"]
    B["Browser<br>app/oberflaeche.py"]
    W["Serverbetrieb<br>app/wsgi.py, Docker"]
    X["Andere Programme und KI<br>/v1, MCP: app/mcp_bruecke.py"]
  end
  UI["Oberfläche<br>app/static: index.html, maschera.css,<br>app/static/js/, seiten.js"]
  API["Flask-Kern<br>app/serve.py"]
  subgraph kette[Kette in core/]
    D["Datei lesen<br>core/dokumente/"]
    R["Stufe 1 und 2<br>recognizers.py, detectors.py"]
    M["Stufe 3 Modell<br>inference.py"]
    U["Eigene Regeln<br>user_rules.py"]
    G["Zusammenführen<br>inference.merge"]
    K["Maskieren und Wörterbuch<br>masking.py"]
  end
  Z["Datei maskiert zurück<br>core/dokumente: docx_maske, buero_maske,<br>pdf_maske, bild, ocr, schwarz"]
  P["Country Pack<br>packs/ch"]
  E["Einstellungen des Anwenders<br>Regeln, Vorlieben, Vorlagen"]
  H["Modellgewichte<br>runs/ oder Datenordner"]
  F --> UI
  B --> UI
  W --> UI
  UI -->|"nur /api/*"| API
  X -->|"nur /v1/*"| API
  API --> D --> G
  API --> R --> G
  API --> M --> G
  API --> U --> G
  G --> K
  API -->|"/api/dokument, mit dem Wörterbuch"| Z
  R --> P
  M --> P
  K --> P
  M --> H
  API <-->|"nur auf ausdrücklichen Befehl"| E
```

Die Oberfläche erkennt nichts selbst. Sie liest, zeigt und kopiert; jede
Erkennung läuft im Dienst. Aus dem Dienst führt kein Weg zu einem Sprachmodell:
Der Text verlässt MASCHERA nur über die Zwischenablage des Anwenders, eine
heruntergeladene Datei oder, seit 3.0.0, über `/v1` an ein Programm, das der
Anwender selbst angebunden hat. Über MCP sieht die KI nur maskierten Text; das
Wörterbuch bleibt in `app/mcp_bruecke.py` auf dem Gerät.

**Datei zurück (seit 3.0.0).** `POST /api/dokument` bekommt die Datei noch einmal
und das Wörterbuch, wie es in 02 steht. Gelesen und geschrieben wird im eigenen
Leseprozess (`leser.py`): Word über `docx_maske`, Excel, PowerPoint und
OpenDocument über `buero_maske`, PDF über `pdf_maske`, Bilder über `bild`; Text
in Bildern liest `ocr`, die schwarze Hervorhebung oder der Block ohne Tags kommt
aus `schwarz`. Textdateien ersetzt `text_maske` ohne eigenen Prozess (FA-085). Jede fertige Datei wird nachgelesen, bevor sie hinausgeht.

**Bearbeitete Datei mit den echten Werten (seit 3.5.0).** `POST /api/dokument-zurueck` ist der Gegenweg:
`rueckweg.py` ersetzt die Platzhalter in den Originalbytes, im selben eigenen Leseprozess und mit
denselben Grenzen für Grösse und Auspacken (FA-083).

## Exakte Regeln der Kette

Die Reihenfolge in `filter_text`: Regeln erkennen, Modell, `merge`, `mask`.

**Fenster.** 512 Token, davon 510 nutzbar (Sondertoken je Fenster), Überlappung 128,
Schritt 382. Die Abschneidung des Tokenizers ist aus. Liegt ein Token in zwei Fenstern,
gewinnt die Vorhersage mit der höheren Sicherheit. Das Vertrauen einer Spanne ist das
Minimum über alle Token, die sie überschneiden, nicht nur die enthaltenen.

Gesperrt geschriebene Wörter («Z u m s t e g», mindestens vier einzelne Buchstaben mit je einem
Leerzeichen) liest das Modell am Stück; die Spannen zeigen auf den unveränderten Text (seit
3.5.0, T-INFERENCE-Z34).

**`merge`, in dieser Folge:**

1. Modelltreffer unter der Schwelle ihres Tags fallen weg. Ein Tag ohne Schwelle läuft
   durch.
2. Modellspannen werden auf Wortgrenzen ausgedehnt, nie verworfen, höchstens 50 Zeichen
   je Seite. Wortzeichen sind Buchstaben, Ziffern, `_`, `'` und `’`; ein Bindestrich zwischen
   zwei Buchstaben hält das Wort zusammen («arrière-grand-père», seit 3.0.0, T-INFERENCE-Z18),
   ein freistehender oder Ergänzungsstrich nicht. Kennungen
   (`CASE_ID`, `PATIENT_ID`, `ZSR_RCC`, `IDDOC`, `INSURANCE_CARD`) werden zusätzlich über
   Punkt, Strich und Schrägstrich hinweg auf die ganze Nummer ausgedehnt; eine Spanne nur
   aus Satzzeichen fällt weg (seit 2.7.0). Danach `formen_pruefen`: Satzzeichen am Rand
   weg (ein Punkt nur am Anfang), Namen nach einem Titel als `FULLNAME`, Rollenkürzel als
   `JOBTITLE`, Personenkürzel nach einem Namen als `FULLNAME`; eine Art mit falscher Form
   (`EMAIL` ohne «@») bleibt maskiert und wird `FULLNAME`, wenn sie ein Kürzel ist. Ein
   Name, der nur ein Monat ist und nach einem Zeitwort steht («seit Juli», «depuis août»),
   fällt weg, ebenso Hinweiswörter wie «heimatberechtigt» und «geb.» (seit 3.0.0,
   T-INFERENCE-Z19). Danach `orte_und_vornamen`, das nur mehr maskiert: ein Ort auf
   «und/et» verliert das Wort und das grosse Wort danach wird auch ein Ort («Zug und
   Stans»), zwei Orte mit Ortsteilen dazwischen werden einer («Büren an der Aare»), ein
   grosses Wort zwischen Vor- und Nachname wird ein Vorname (seit 3.0.0, T-INFERENCE-Z20).
   Ein Bindewort («and», «et») als Firma, Funktion oder Rolle fällt auch zwischen zwei
   Namen weg, eine nackte Zahl hinter einem Mengenwort oder vor einer Einheit («Kilometerstand 49889»,
   «7069 Stück») ist keine Akten- oder Postleitzahl (seit 3.5.0, T-INFERENCE-Z35,
   T-PATTERNS-14), eine Zahl vor einem Zimmerwort («3½-Zimmer») ist kein Alter (seit 3.0.0,
   T-INFERENCE-Z21). Nach dem Zusammenführen gleicht `namen_angleichen` Vor- und Nachnamen
   im ganzen Text an, damit eine Person einen Platzhalter hat (seit 3.1.0, T-INFERENCE-Z27).
   Eine Nummer, die am Zeilenende umbricht, bekommt denselben Platzhalter mit Variante (seit 3.5.0, T-INFERENCE-Z40).
   `strassen_ganz` macht Adressen vollständig (seit 3.5.0, T-INFERENCE-Z36): eine Hausnummer
   vor der Strasse («8 bis, rue du Lac», «12 High Street») und hinter einer erkannten Strasse
   das Fehlende («Nr. 8», «16/3», «12-14»). `zeitmarken_frei` lässt die Zeitmarken von
   Untertiteln stehen (seit 3.5.0, T-INFERENCE-Z37). `beschriftete_felder` (`core/felder.py`) verdeckt, was
   neben einer bekannten Beschriftung oder in einer solchen Spalte steht (seit 3.5.0, FA-088). `feldnamen_frei` lässt einen Beruf oder eine
   Verwandtschaft stehen, wenn es der Name eines Feldes ist (`"kundin": …`, seit 3.5.0, T-INFERENCE-Z38).
   `sachwoerter` lässt den hinteren Teil eines Doppelworts lesbar, wenn er im Text eine Sache ist: neben «zwei Knie»
   und «linkes Knie» verdeckt «Odermatt-Knie» nur sich selbst (seit 3.5.0, T-INFERENCE-Z39).
   Die Wortlisten stehen in `packs/ch/nachbearbeitung.yaml`.
3. Muster laufen, eigene Regeln kommen dazu. Bei gleicher Länge gewinnt die eigene Regel
   vor dem Packmuster (seit 2.7.0), sonst die längere Spanne.
4. Ein Modelltreffer auf einem Stufe-1-Tag ohne gültige Prüfsumme fällt weg.
5. Alle Spannen werden sortiert und der Reihe nach behalten, wenn ihre Stelle frei ist.
   Sortiert wird nach: Stufe 1 zuerst, alle anderen gleich; dann die angehängten Tags
   `JOBTITLE` und `FAMILYROLE` hinter allen anderen (seit 2.5, siehe Kapitel 06); dann
   längere Spanne zuerst; dann Quelle (Muster und Regel vor Modell). Was nur zum Teil
   überdeckt ist, behält seinen freien Rest (seit 2.5.1); die angehängten Tags nur neben
   einem Namen und bei höchstens drei Wörtern.

Die Länge steht vor der Quelle: Sonst schlüge ein kurzer Mustertreffer eine längere,
richtige Modellspanne, und ein Rest bliebe im Klartext.

**`mask`, in dieser Folge:**

1. Überlappungen auflösen, Vorrang: Stufe 1, 2, 3, dann Länge. Unbekannte Tags zählen
   als Stufe 9.
2. Propagation, dann erneut Überlappungen auflösen.
3. Nur Tags mit Aktion `mask` werden ersetzt. `ohne` und Vorlieben setzen Tags auf
   `tag_only`.
4. Gruppen bilden nach (Tag, kanonischer Wert), in der Reihenfolge des ersten Auftretens.
5. Je Tag zählt eine Nummer ab 1. Der kanonische Wert bekommt die Basisnummer, weitere
   Formen derselben Gruppe `a`, `b` und so weiter: `[FULLNAME_1]`, `[FULLNAME_1a]`.
6. Ersetzt wird von hinten nach vorne.

Ohne Wörterbuch läuft alles gleich, nur das Wörterbuch bleibt leer. Die Nummern sagen
weiter, dass zwei Stellen dieselbe Person sind.

**Propagation.** Sie gilt für `FULLNAME`, `GIVENNAME`, `ORG`, `HEALTHCARE_ORG` und
`STREET`, ohne Schwelle: Jede Spanne, die `merge` behalten hat, zählt. `BUILDINGNUM`
bewusst nicht, «12» sammelte jede 12 ein.

1. Der ganze Wert wird an Wortgrenzen gesucht, gross und klein genau, Leerraum im Wert
   passt auf beliebigen Leerraum, also auch auf Zeilenumbrüche.
2. Danach werden bei `FULLNAME`, `ORG` und `HEALTHCARE_ORG` die Teile gesucht, getrennt an
   Leerraum und Bindestrich, nur bei mehrteiligen Werten, ab 3 Zeichen und mit grossem
   Anfang. Das nackte «Meier» wird so Variante von «Hans Meier».
3. Belegte Stellen bleiben, wie sie sind. Bei zwei Personen mit gleichem Nachnamen fällt
   ein nackter Nachname an die erste.

**Rückwandlung.** Ein Regex-Durchgang über den Text, deshalb spielt die Reihenfolge von
`[X_1]` und `[X_1a]` keine Rolle. Unbekannte Platzhalter bleiben stehen und kommen nach
`nicht_gefunden`. Unterscheidet sich einer nur in Gross- und Kleinschreibung, steht er
dort **und** bekommt den Hinweis `schreibweise`, ersetzt wird er nicht. Die Oberfläche
nimmt vorher im Browser die Markdown-Entwertung `\[FULLNAME\_2\]` zurück, nur innerhalb
von Platzhaltern. Das ist Dekodieren, nicht Raten. Ein fett gesetzter Platzhalter
`**[FULLNAME_1]**` wird normal ersetzt, die Sternchen bleiben.

## Module

| Ort | Aufgabe |
|---|---|
| `core/recognizers.py`, `core/detectors.py` | Stufe 1 und 2: Muster, Anker, Prüfsummen, Erkenner ohne Regex |
| `core/laeufer.py` | das Modell laufen lassen: Fenster über lange Texte, beide Läufer (ONNX, torch) |
| `core/rechenwerk.py` | womit das ONNX-Modell rechnet: Grafikkarte, wenn sie da ist und taugt, sonst Prozessor |
| `core/nachbearbeitung/`, `core/felder.py`, `core/woerter.py` | die Regeln nach dem Modell, nach Thema geteilt (seit 4.0.0): `grenzen` (ganze Wörter und Kennungen), `wortarten` (Titel, Anrede, Firma, Menge), `formen` (Ränder, leere Funde, Ketten), `angleichen` (über den ganzen Text), `klartext` (Namen und Orte in Arten, die lesbar bleiben); die Wortlisten dazu aus `packs/<pack>/nachbearbeitung.yaml`, als Argument übergeben, nicht beim Import geladen (seit 3.1.0, T-PACK-4) |
| `core/inference.py` | die drei Stufen zusammenführen: Schwellen, Vorrang (`merge`), der ganze Durchlauf (`filter_text`) |
| `core/kette.py` | die Kette, wie das Produkt sie laufen lässt: Leerzeilen straffen, Aktionen (Pack, dann eigene Regeln, dann `ohne`), `filter_text` mit den Schwellen des Packs. Dienst, `filter_document.py` und `mess_nfa.py` rufen nur sie (seit 3.0.0, Prüfung T-INFERENCE-Z15). Die Messung (`eval_documents.py`, `mess_synthetisch.py`) läuft seit 3.0.0 über `vorhersage()`: derselbe Weg mit Propagation, nur ohne Straffung, weil die Goldspannen auf den Originaltext zeigen; `--nur-merge` rechnet den alten Weg ohne Propagation |
| `core/dokumente/` | Dateien lesen: `gemeinsam`, `mail`, `pdf` (Wache, mit `pdf_strom`), `leser` (eigener Prozess mit Zeitgrenze), `docx`, `paket` (gehärteter Leser für Büropakete: ZIP, Grössengrenzen, keine DTD, Tiefengrenze), `xlsx`, `pptx`, `odf` (seit 3.0.0), Einstieg `lies()` in `__init__`. Dateien maskiert zurück (seit 3.0.0): `docx_maske`, `buero_maske`, `pdf_maske`, `bild`, `ocr` (Texterkennung), `aufrecht` (Seite dafür drehen und aufhellen, seit 3.1.0), `schwarz` (Hervorhebung, Block ohne Tags), `formel` (Werte in Formeln, Zahlenformaten und Diagrammen, seit 3.1.0), `xmlbaum` (Stellen im XML) |
| `core/dokumente/karte.py`, `paketmaske.py`, `bildangaben.py` | Gemeinsam für alle Büroformate (seit 3.1.0): welches Zeichen aus welchem Element stammt und die Regeln für Attribute; das Paket maskiert neu schreiben samt Nachlese; Angaben aus Bildern nehmen |
| `core/dokumente/pdf_zeichen.py`, `nachlese.py` | Zeilen eines PDF aus den einzelnen Zeichen, bevor geschwärzt wird; was nach dem Maskieren einer Datei noch lesbar blieb, gesammelt für die Meldung (`X-Maschera-Rest`) |
| `core/fortschritt.py` | der Stand je Seite und Bild, je Anfrage eine Kennung, und das Beenden des Leseprozesses bei «Abbrechen» (seit 3.1.0) |
| `core/wortsuche.py` | viele Werte in einem Lauf finden (Wortbaum), seit 3.5.0: der Aufwand wächst mit dem Text, nicht mit Text mal Werten (T-MASKING-9) |
| `core/textform.py` | Leerzeilen straffen und Werte im Text finden (`wert_spannen`), für Kette und Dateien gleich |
| `core/vorgaben.py`, `core/umgebung.py` | zentrale Vorgaben der IT; Schalter vor jedem fremden Import |
| `core/mitschreiber.py` | behält die Vertrauenswerte des Modells für die Anzeige |
| `app/serve.py` | Fassung, Zustand des Dienstes, der Durchlauf, `baue()` setzt die Teile zusammen |
| `app/dienst_waechter.py` | vor und nach jedem Endpunkt: Wirtsname, fremde Seiten, Sicherheitskopfzeilen |
| `app/dienst_system.py`, `dienst_maskieren.py`, `dienst_einstellungen.py`, `dienst_start.py` | die Endpunkte in drei Gruppen (seit 2.7.0), der gemeinsame Start |
| `app/dienst_antworten.py`, `dienst_hilfen.py`, `antwortformen.py` | Fehler und Absagen; Hilfen ohne Zustand; Antwortformen als Typen |
| `app/dienst_v1.py`, `v1_openapi.py`, `mcp_bruecke.py` | die Schnittstelle `/v1` für andere Programme, ihre Beschreibung, die MCP-Brücke (seit 3.0.0) |
| `app/dienst_meldung.py` | das Rückmeldefach, nur auf der Teststufe |
| `app/fenster.py` | eigenes Fenster: Start, Dienst, `main`; die Teile in `fenster_start.py` (Startseite, Berechtigungen), `fenster_tray.py` (Infobereich, Neustart), `fenster_modell.py` (Modell holen), `fenster_port.py`, `fenster_bruecke.py` (pywebview ohne `new Function`) (seit 2.7.0) |
| `core/masking.py` | Überlappungen, Propagation, Platzhalter, Wörterbuch, `restore` |
| `core/user_rules.py` | Eigene Regeln des Anwenders |
| `core/vorlieben.py`, `core/vorlagen.py`, `core/einstellungen.py` | Die drei übrigen Einstellungsdateien |
| `core/pfade.py` | Ablageorte für Einstellungen, Modell, Gold |
| `core/modell.py` | Modell finden und auf Befehl holen, Prüfsummen |
| `core/neueste.py` | «Nach Updates suchen», nur auf Klick |
| `core/hinweise.py` | Hinweise mit Schlüssel, damit sie übersetzbar bleiben |
| `core/einmalig.py`, `core/prozess.py`, `core/ausgabe.py`, `core/symbol.py` | Betrieb des Fensters: nur ein Prozess, Prozessname, Ausgabe, Symbol |
| `core/alignment.py`, `core/evaluate.py` | Ausrichtung auf BIO, Auswertung |
| `core/pruefsummen.py` | Prüfsummen, die in jedem Land gelten (IBAN, seit 2.7.0) |
| `app/oberflaeche.py` | Liefert die Oberfläche aus und stellt das Thema ein |
| `app/wsgi.py` | Einstieg für einen richtigen WSGI-Server |
| `app/static/` | Oberfläche, Schriften, Willkommensbilder |
| `packs/ch/` | Alles Länderspezifische als Daten |
| `tools/` | Trainingsdaten, Messung, Gold, Pakete, Release |

Die Module in `core/dokumente/` einzeln:

| Modul | Aufgabe |
|---|---|
| `gemeinsam.py`, `paket.py`, `leser.py` | Endungen und Kodierung; gehärteter ZIP-Leser; eigener Leseprozess mit Grenzen |
| `docx.py`, `xlsx.py`, `pptx.py`, `odf.py`, `mail.py`, `textarten.py` | je Format zu Text |
| `nebentexte.py` | Kommentare, Fussnoten, Links, Bildbeschreibungen und Diagramme ans Ende des Texts |
| `pdf_strom.py` | Ströme und Objekte eines PDF ohne MuPDF lesen, für die Wache in `pdf.py` (seit 4.0.0) |
| `pdf.py`, `pdf_maske.py`, `pdf_zeichen.py`, `pdf_archiv.py` | PDF prüfen, schwärzen, Zeichen kürzen, PDF/A erhalten |
| `ocr.py`, `aufrecht.py`, `bildflaechen.py`, `kaestchen.py`, `luecken.py`, `bild.py`, `bildangaben.py` | Texterkennung: gerade stellen, Bildflächen, Kästchenformulare, übergangene Schrift; Bilddateien und ihre Angaben |
| `docx_maske.py`, `buero_maske.py`, `paketmaske.py`, `karte.py`, `formel.py`, `schwarz.py`, `text_maske.py` | maskiert im eigenen Format schreiben |
| `rueckweg.py` | Platzhalter in einer bearbeiteten Datei durch die Werte ersetzen |
| `xmlbaum.py`, `nachlese.py` | Stellen im XML; was nach dem Maskieren noch lesbar blieb |

Die Oberfläche in `app/static/js/`:

| Modul | Aufgabe |
|---|---|
| `haupt.js`, `start.js` | Einstieg; Start, Willkommen, Anleitung |
| `grund.js`, `ansicht.js` | Zustand, Anfragen und Lesen der Dateien; Zeichnen, Schritte, Springen, Sprache |
| `lauf.js`, `warten.js` | vom Ablegen über das Maskieren bis zur Datei; Balken, Restzeit, Abbrechen (seit 4.0.0) |
| `rollbalken.js`, `tastenweg.js`, `grosskachel.js` | Rollbalken der Seite; Tab und Pfeile; eine Kachel gross zeigen (seit 4.0.0) |
| `maskentext.js`, `karten.js`, `kontext.js` | maskierter Text und Tipps; Vokabular, Hinweise und Beschriftung zeichnen; Kontextmenü (geteilt seit 4.0.0) |
| `vokabular.js`, `leeren.js` | Vokabular sichern und einlesen; einpflegen, verwerfen, neu beginnen |
| `dateien.js` | mehrere Dateien, bearbeitete Dateien, Bilder, die nur der Browser kennt |
| `verbinde.js`, `ablage.js`, `verbinde_dialoge.js`, `verbinde_senden.js` | Ereignisse: ein Abschnitt je Thema, angemeldet in fester Folge (geteilt seit 4.0.0) |
| `menue.js`, `einstellungen.js`, `meldung.js` | Menü und Seiten; Einstellungen; Fehler melden auf der Teststufe |
| `texte_de.js`, `texte_fr.js`, `texte_it.js`, `texte_en.js`, `texte.js` | Beschriftungen, eine Datei je Sprache (seit 4.0.0); `texte.js` führt sie zusammen |
| `sinnbilder.js`, `feldschiene.js` | Symbole; Rollbalken der Felder |

## Architekturprinzipien

1. **Erkennen und Maskieren sind zwei Achsen.** Ein Tag kann erkannt werden,
   ohne ersetzt zu werden. Die Maskierungspolitik liegt in `ACTION_MAP`
   (Daten), nicht in den Trainingsdaten, änderbar ohne Neutraining.
2. **Prüfsummen schlagen das Modell**, aber nur wo sie mathematisch
   beweisend sind.
3. **Das neuronale Modell ist die Recall-Engine, die Regex die
   Precision-Garantie.**
4. **Alles Länderspezifische ist Daten, kein Code** (siehe Country Pack unten).
5. **Das Modell ist notwendig.** `--ohne-modell` ist eine Messhilfe, kein
   Betriebszustand: ohne Modell bleibt jeder Name im Klartext.

## Die Kette: drei Stufen und eine Zusammenführung

| Stufe | was sie tut | wer entscheidet |
|---|---|---|
| **1, Prüfsummen** | AHV, UID, IBAN, QR, Luhn, GLN | die Mathematik, kompromisslos |
| **2, Muster** | Regexe mit viersprachigen Kontextankern | der Anker, nicht die Form allein |
| **3, Modell** | ein feinabgestimmtes mmBERT je Pack | die Konfidenz gegen eine Schwelle |
| **merge** | führt die drei zusammen, löst Überlappungen | Stufe 1 schlägt 2 schlägt 3 |

Drei Eigenschaften dieser Anordnung sind wichtig und nicht offensichtlich:

**Stufe 2 kann hinzufügen, nicht verbieten.** Ein Muster, das schweigt,
verhindert nichts, das Modell liefert dieselbe Spanne trotzdem. Wer eine
Erkennung *unterdrücken* will, muss das im Training tun oder in `merge`, und
`merge` ist der empfindlichste Teil der Kette.

**Das Modell ist notwendig, nicht optional.** `--ohne-modell` ist kein
Betriebszustand. Ohne Stufe 3 leckt jeder Personenname, den kein Muster
kennt, und Personennamen sind bewusst *kein* Stufe-2-Muster, weil ein
Muster für «Grossbuchstabe, dann Kleinbuchstaben» in einem deutschen Text
jedes Substantiv trifft.

**Dokument-Propagation ist der grösste Recall-Gewinn im System.** Sobald ein
String irgendwo mit hoher Konfidenz als `FULLNAME` erkannt wurde, wird jedes
weitere Vorkommen desselben Strings maskiert, auch das nackte «Meier» im
Verteiler, in der Tabelle, im Unterschriftenblock. Anreden (`Herr`, `Frau`,
`Monsieur`, `Avv.`) sind dabei **Merkmal, nicht Label**: sie werden auf `O`
trainiert, weil in einem echten Dokument der Name viermal steht und die
Anrede einmal.

**Lange Dokumente werden ganz gesehen.** Das Modell liest in Fenstern von
512 Token mit Überlappung. Beide Läufer, torch für Messungen, ONNX als
Alternative, müssen die Abschneidung des Tokenizers abschalten, sonst sieht
das Modell nur den Kopf. `tests/test_langes_dokument.py` baut dafür ein
Dokument, das lang genug ist.

### Grafikkarte oder Prozessor (Pakete mit Grafikkarte in Arbeit)

Beim Laden rechnet eine vorhandene Grafikkarte (CUDA, DirectML, Core ML) zwei feste Proben, ein
volles und ein kurzes Fenster, gegen den Prozessor. Sie übernimmt nur, wenn keine Wahrscheinlichkeit
mehr als 0.005 abweicht und das volle Fenster mindestens 1.5-mal schneller geht. Sonst, und bei
jedem Fehler des Treibers, bleibt es beim Prozessor, ohne Rückfrage (T-RECHENWERK-1). Fällt sie
während der Arbeit aus, rechnet der Prozessor dasselbe Fenster nach und bleibt zuständig
(T-RECHENWERK-2). `MASCHERA_RECHENWERK=cpu` schaltet sie ab; der Azure-Anbieter von onnxruntime
wird nie benutzt, er rechnet im Netz (T-RECHENWERK-3). Unter Linux rechnet der Prozessor mit einem Faden je
physischem Kern, der dem Dienst zusteht (T-RECHENWERK-4). Überlässt man die Zahl onnxruntime, bindet es seine
Hilfsfäden an Kerne, den Hauptfaden aber nicht: in 4 von 11 Starts blieb die Erkennung dauerhaft rund 50 % langsamer,
mit fester Zahl in keinem.

Wer rechnet und warum, steht seit 4.0.0 in der Systeminfo unter «Fehler melden» (`rechnet` in
`GET /api/zustand`, T-RECHENWERK-5). Für Windows ist ein Testpaket mit DirectML vorbereitet
([12](12_pakete_release.md)). Noch offen: Messung auf echten Geräten unter Windows und macOS, und ein
Treiber, der den ganzen Prozess abstürzen lässt statt einen Fehler zu melden.

## Country Pack

```
packs/
└─ ch/
   ├─ pack.yaml            Manifest: Version, Sprachen, Backbone, Labelvertrag
   ├─ taxonomy.yaml        47 Tags: Stufe, Aktion, Budget, BIO-Index, Schwellen
   ├─ patterns.yaml        Regex + Kontextanker, viersprachig
   ├─ macros.yaml          Expansionen + Kopplungsregeln
   ├─ bezeichnungen.yaml   Tagnamen in vier Sprachen
   ├─ nachbearbeitung.yaml Wortlisten und Tag-Gruppen der Nachbearbeitung (seit 2.8.0)
   ├─ texterkennung.yaml   Woerter fuer die Texterkennung: Lage, Etiketten (seit 3.1.0)
   ├─ oberflaeche.yaml     «Häufig» im Kontextmenü, eigene Platzhalterfarben (seit 2.8.0)
   ├─ modell.json          woher das Modell kommt, Grösse, Prüfsummen
   ├─ validators/          Prüfsummen
   ├─ generators/          Identifikatoren; injector.py erzeugt Trainingsdaten
   ├─ nomenclatures/
   │  ├─ build.py          raw → normalisiert, reproduzierbar
   │  ├─ raw/              (nicht im Repository) Downloads
   │  └─ dist/             (nicht im Repository)
   ├─ templates/           de/ fr/ it/ en/
   ├─ eval/                nur Wegweiser; das Testset liegt ausserhalb
   └─ adapter.py
```

### Adapter-Interface

Als Typ steht sie seit 2.7.0 in `packs/__init__.py` (`Pack`, ein `Protocol`); der Kern
annotiert seine `pack`-Parameter damit.

```python
def get_tags()          -> tuple[Tag, ...]      # in der eingefrorenen Reihenfolge
def get_labels()        -> tuple[str, ...]      # BIO-Liste, stabile Reihenfolge
def get_label_hash()    -> str                  # Fingerabdruck des Labelvertrags
def get_bezeichnungen(sprache) -> dict[str, str]
def get_gruppen()        -> dict[str, list[str]] # Gruppe -> Tags (seit 2.7.0)
def get_actions()       -> dict[str, str]       # mask | tag_only
def get_thresholds()    -> dict[str, float]     # aus Budget, Ausnahmen je Tag
def get_placeholders()  -> dict[str, str]
def validate()          -> list[str]            # Befunde, leer = in Ordnung
def get_validators()    -> dict[str, Callable]  # Tag -> Prüfsumme (seit 2.7.0)
def get_generators()    -> dict[str, Callable]  # Tag -> Generator, nur Training
def get_injector()      -> ModuleType           # Dokumentgenerator, nur Training (seit 2.8.0)
def get_nachbearbeitung() -> dict[str, frozenset[str]]  # Wortlisten (seit 2.8.0)
def get_texterkennung() -> dict[str, Any]  # Sprachen und Buchstabenpaare (seit 3.1.0)
def get_oberflaeche()   -> dict                 # haeufig, farben (seit 2.8.0)
NAME: str                                       # Kürzel, gleich dem Verzeichnis
SPRACHEN: tuple[str, ...]                       # Sprachen des Packs
PACK_DIR: Path                                  # Verzeichnis des Packs
```

Ein Pack ist ein Ordner unter `packs/` mit `adapter.py`; `packs.AVAILABLE` findet
ihn selbst. Der Name des mitgelieferten Packs steht einmal, als `packs.VORGABE`.
Dienst, Fenster und Werkzeuge nehmen `MASCHERA_PACK`, sonst die Vorgabe
(`packs.aktiv()`). `tests/test_pack.py` weist ein festes `"ch"` in Kern, Dienst und
Werkzeugen zurück; ausgenommen sind benannte Werkzeuge, die es nur für die Schweiz
gibt (Handelsregister, AHV-Nummer, die öffentliche Spezifikation).

### Drei Fallen

1. **Labelreihenfolge einfrieren.** Die BIO-Indexreihenfolge ist Vertrag.
   Neue Tags **anhängen, nie einfügen**, sonst passen alte Checkpoints
   stillschweigend nicht mehr. Reihenfolge explizit in `taxonomy.yaml`.
2. **Checkpoint kennt den Pack.** In jedem Modellordner: Pack-Version und
   Hash der Labelliste, beim Laden geprüft. Ohne das lädt man irgendwann ein
   Modell mit falschem Mapping und bekommt plausibel aussehenden Unsinn,
   nichts stürzt ab.
3. **Nomenklaturen nicht ins Repository.** `build.py` erzeugt sie
   reproduzierbar; verteilt wird der Bauplan, nicht die Daten.
