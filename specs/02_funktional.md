# Funktionale Anforderungen

Jede Anforderung nennt ihre Prüfungen aus dem [Testkatalog](erzeugt/testkatalog.md).
Das Verhalten im Einzelnen steht in den Fachkapiteln.

## Dokumente einlesen

### FA-001 Text einfügen und Dateien lesen

MASCHERA nimmt eingefügten Text sowie PDF, DOCX, TXT, MD, LOG, CSV, JSON, EML, MSG
und MBOX an. Eine Binärdatei mit fehlender oder falscher Endung wird abgewiesen, Text in
UTF-16 mit Kennung (BOM) richtig gelesen (seit 2.5.1). Eine Datei je Anfrage: kommen
mehrere, gibt es 400 statt still nur die erste (seit 2.6.0). Vor der Erkennung werden
Leerzeilen zusammengefasst: höchstens eine am Stück, auch Zeilen aus Leerzeichen; die
Antwort trägt diesen Text als `original`, und 01 zeigt ihn danach (seit 2.7.0). Prüfung: T-API-8,
T-DOKUMENTE-DOCX-1, T-MAIL-1, T-MAIL-6, T-MAIL-8, T-MAIL-10, T-API-38.

### FA-002 Ablegen liest nur

Eine abgelegte Datei wird zu Text, maskiert wird erst auf Knopfdruck. Getippter Text
wird nicht ungefragt ersetzt. Prüfung: T-OBERFLAECHE-29, T-OBERFLAECHE-30.

### FA-003 Scan ohne Textebene

Ein leeres Ergebnis ist ein Fehler mit Begründung. Prüfung: T-SCAN-PDF-1,
T-SCAN-PDF-3, T-SCAN-PDF-5, T-API-7.

### FA-004 Mail

Mails liefern Kopf (`Date`, `From`, `Sender`, `Reply-To`, `To`, `Cc`, `Bcc`,
`Resent-*`, `Subject`, jede Zeile auch mehrfach) und Text. Gelesen wird rekursiv: je
`multipart/alternative` der Klartext, dazu jede andere Fassung mit Wörtern, die im
Klartext fehlen (seit 2.5.1), sonst jeder Textteil, weitergeleitete Mails samt
Kopf, auch als HTML oder base64, dazu Kalender und Visitenkarten. Teile ohne Text werden
als Anhang gemeldet, auch ohne Namen. HTML liest der Parser der Standardbibliothek. Alle Klartextteile kommen mit, eine weitergeleitete Mail
samt ihren Kopfzeilen auch; HTML nur, wenn es keinen Klartext gibt, entkleidet und
gemeldet. Anhänge fallen weg, Binäres nach dem Textende wird abgeschnitten und gemeldet.
Eine Mail ohne Textteil erfindet keinen. Bei `.msg` kommen Datum und Absenderadresse
dazu. Eine leere Mail nennt ihren Grund, eine `.eml` mit UTF-8-BOM wird als Mail gelesen.
Lässt sich eine weitergeleitete Mail nicht entschlüsseln, läuft ihr Rohtext weiter und der
Hinweis `mail_innen_unlesbar` sagt es (seit 2.8.0). Ein Generator prüft alle Verschachtelungen bis zur Tiefe zwei mit drei Kodierungen und zwei
Zeichensätzen. Prüfung: T-MAIL-2, T-MAIL-3, T-MAIL-4, T-MAIL-5,
T-MAIL-9, T-MAIL-11, T-MAIL-12, T-MAIL-13, T-MAIL-14, T-MAIL-15, T-API-35, T-API-36, T-VARIANTEN-2.

### FA-005 Word

Tabellen behalten Etikett und Wert auf einer Zeile; eine innere Tabelle folgt einmal nach
ihrer Zeile, nicht doppelt. Text in Inhaltssteuerelementen (`w:sdt`), auch ganze Zellen,
und in Textfeldern wird gelesen, ein Absatz je Zeile, ohne die zweite Fassung aus
`mc:Fallback`. Strict Open XML wird gelesen. Kopf- und Fusszeilen, Kommentare, Fuss- und
Endnoten, Dokumenteigenschaften, eingebettete Dateien, Diagramme, Bilder, gelöschter
Text und Feldbefehle werden gemeldet, auch bei abweichender Schreibweise der Teilnamen.
`.doc` wird abgewiesen, ZIP-Bomben ebenso, auch mit gefälschter Grössenangabe, dazu zwei
gleichnamige `word/document.xml`, mehr als 200 Ebenen Schachtelung und eine DTD an jeder
Stelle des Dokumentteils, auch in UTF-16. Kaputtes XML, verschlüsselte oder beschädigte
ZIP brechen mit Meldung ab. Seit 2.5.1 liest ein eigener Prozess mit Zeitgrenze, unter
Linux und in Docker auch mit Speichergrenze, wie bei PDF. Prüfung: T-DOKUMENTE-DOCX-3, T-DOKUMENTE-DOCX-5,
T-DOKUMENTE-DOCX-10, T-DOKUMENTE-DOCX-11B, T-DOKUMENTE-DOCX-13, T-DOKUMENTE-DOCX-14,
T-DOKUMENTE-DOCX-15, T-DOKUMENTE-DOCX-16, T-DOKUMENTE-DOCX-17, T-DOKUMENTE-DOCX-18. Ein Teil,
der sich nicht entpacken lässt, wird als nicht gelesen gemeldet (seit 2.6.0). Formeln und Formen (auch Strict) werden gelesen; einfache Felder,
Datenbindungen, Bausteine, Dokumentvariablen und Link-Ziele gemeldet. Der Hauptteil darf
`word/Document.xml` heissen. Die Beziehungen werden ohne Rücksicht auf die Schreibweise und
auch in UTF-16 gelesen: jedes externe Ziel, Kopf- und Fusszeilen unter jedem Dateinamen,
Autoren der Änderungsverfolgung und Alternativtexte von Bildern werden gemeldet.
### FA-006 Sicher hochladen

Ein Dateiname wird nie zum Pfad. Prüfung: T-API-26, T-APP-5.

### FA-007 Keine PDF mit Brotli

Ein PDF mit Brotli-Filter wird abgewiesen, bevor MuPDF den Filter erreicht. Die Meldung
sagt in vier Sprachen, was man tun kann: neu speichern oder den Text einfügen. Gesunde
PDF bleiben lesbar. Seit 2.5.1 liest ein eigener Prozess mit Zeitgrenze (Speichergrenze unter Linux und in Docker), und
PyMuPDF ab 2.2 bringt Brotli 1.2.1 mit. Seiten nur mit Bild, Notizen, Anhänge und
Metadaten (auch XMP), Mail-Links und Autoren von Markierungen werden gemeldet, eine gescannte
Seite auch neben einer Seitenzahl. Ein Generator prüft die Schreibweisen des Filters
(Name, Schlüssel, Trenner, Wertform, Ort) und dieselben Formen mit gewöhnlichem Filter,
ein zweiter jede Packart eines Objektstroms (seit 2.9.0, [EN-033](15_entscheide.md)).
Prüfung: T-SCAN-PDF-6, T-SCAN-PDF-7, T-SCAN-PDF-8,
T-SCAN-PDF-9, T-SCAN-PDF-10, T-SCAN-PDF-11, T-VARIANTEN-3, T-VARIANTEN-5.

## Erkennen

### FA-010 Drei Stufen

Prüfsummen, Muster mit Kontextankern und Modell laufen zusammen, jede Stufe mit
ihrer Aufgabe. Prüfung: T-INFERENCE-2, T-INFERENCE-3, T-INFERENCE-4, T-INFERENCE-6.

### FA-011 47 Tags in vier Sprachen

Der Labelvertrag umfasst 47 Tags und 95 BIO-Labels, de, fr, it, en sind gleichwertig.
Neue Tags werden angehängt, nie eingefügt.
Prüfung: T-LABELVERTRAG-EINGEFROREN-1, T-LABELVERTRAG-EINGEFROREN-2,
T-LABELVERTRAG-EINGEFROREN-5, T-PATTERNS-1,
T-PATTERNS-11, T-PATTERNS-13, T-PATTERNS-14, T-PATTERNS-15. Beträge auch mit Punkt als
Tausendertrenner, mit einer Dezimalstelle und mit «Frs.» (seit 2.5.1). Ein Generator prüft
jede Nummernart mit gültiger Prüfziffer, jedem üblichen Trennzeichen und Etiketten in vier
Sprachen: danach steht keine Ziffer mehr im Text. Prüfung: T-VARIANTEN-1. Aktenzeichen
jeder Form («526.4-1441/3/2/1», «VB.2026.00412», «1C_123/2026») hinter ihrem Etikett
werden ganz maskiert, auch auf der Zeile darunter; trifft das Modell nur ein Stück einer
Kennung, wird es auf die ganze Nummer ausgedehnt, und ein blosser Strich oder
Schrägstrich fällt weg (seit 2.7.0). Prüfung: T-VARIANTEN-4, T-INFERENCE-Z8.
Modelltreffer verlieren Satzzeichen am Rand; ein Treffer ohne Buchstaben und Ziffern fällt
weg. Rollenkürzel (PL, TPL, GPL, PO, BO, PM, SM, BA) sind `JOBTITLE`, ein Kürzel aus zwei
bis vier Grossbuchstaben direkt nach einem Namen ist `FULLNAME`; ein `EMAIL` ohne «@» bleibt
nie `EMAIL` (seit 2.7.0). Ein Artikel, eine Anrede oder ein allgemeines Personenwort allein
wird nicht maskiert, ausser direkt neben einem Namen; in Grossbuchstaben gilt es als Kürzel
(seit 2.7.0). Prüfung: T-INFERENCE-Z9. Ein Name nach einem Titel oder einer Anrede
(«Dr.», «Prof.», «Maître», «Avv.», «Herr») ist `FULLNAME`, auch wenn das Modell `ORG`
oder `JOBTITLE` sagt; der Rest des Treffers behält seine Art, ein Firmenwort («GmbH»,
«Consulting») lässt ihn ganz. Ein `ORG`-Treffer aus ein bis zwei Wörtern direkt nach einem
Vornamen ist `FULLNAME`, ein Kürzel aus den Anfangsbuchstaben des Namens davor auch dann,
wenn es ein Rollenkürzel ist («Beatrix Ammann (BA)»). Ein Punkt am Anfang eines Treffers
fällt weg (seit 2.7.0). Prüfung: T-INFERENCE-Z11. Seit 2.8.0 zählen auch abgekürzte
Anreden («M.», «MM.», «Fr.», «Hr.», «Hrn.», «RA», «Sigg.», «Messrs.»), genau in dieser
Schreibweise; nach einer Anrede in der Mehrzahl geht der Name über «und», «et», «e», «and»
weiter («MM. Dubois et Favre»). Eine Anrede, die das Modell allein als `ORG` oder `JOBTITLE`
meldet, wird nicht maskiert, auch direkt neben einem Namen. Prüfung: T-INFERENCE-Z12, eine
Achse aus 41 Formen in vier Sprachen mal zwei Klartext-Arten.
Seit 2.9.0 wird eine `ORG`-Kette mit Komma («Ingénieur Fahi Forini, MLC Immobilien AG»,
«XLMed, Germain Esnault») an den Kommas geteilt: ein Teil ohne Firmen- oder Amtswort, der
mit zwei Namenswörtern endet, wird `GIVENNAME` und `FULLNAME`, der Rest bleibt `ORG`. Nicht
als Name gelten Wörter mit Punkt, ein Lauf nur aus Grossbuchstaben und zwei Wörter hinter
einem weiteren gross geschriebenen Wort, das weder Titel noch Funktion ist. Steht der Name
allein vorn und folgt keine Firma und kein Amt, wird nur geteilt, wenn der Nachname im
Dokument anderswo als Person erkannt ist. Ämter und Abteilungen («Kantonspolizei Bern,
Abteilung Verkehr») bleiben ganz. Besteht ein `ORG`-Treffer nur aus Wörtern, die das
Dokument anderswo als Person kennt («Rapporto su Ferrari-Bodmer», weiter unten «la signora
Ferrari-Bodmer»), ist er `FULLNAME`. Gemessen an 2000 Übungstexten: Namen unter `ORG` von 368
auf 262, Lecks gleich, F1 0.900 auf 0.899, Gold in vier Arten ohne neues Leck. Prüfung:
T-INFERENCE-Z13.
Seit 2.9.0 bleibt eine Anrede auch dann lesbar, wenn das Modell sie mit dem Namen als eine
`ORG`-Spanne liefert («Madame Sandrine Pittet-Rochat» im Adressblock); vorher stand sie im
ganzen Brief als `[ORG_1]`. Eine abgekürzte Anrede, die das Modell als Vornamen meldet
(«Hrn.», «Mme», «Sig.»), bleibt lesbar; ein einzelner Buchstabe («M.») bleibt maskiert, er
kann eine Initiale sein. In «Mr John Smith of Example Holding AG» wird die Person vor dem
Verbindungswort (of, at, von, bei, de, du, des, chez, di, del, della, presso) zu `FULLNAME`,
die Firma bleibt `ORG`; eine Firma mit Personennamen («Étude de Maître Favre SA») bleibt
ganz. Gemessen an 2000 Übungstexten: ein Leck mehr, und es ist die Anrede «Monsieur» in
einer Goldspanne, die Anrede und Namen zusammen als `ORG` führt; Gold ohne neues Leck.
Prüfung: T-INFERENCE-Z14.

### FA-012 Prüfsummen entscheiden

Eine gültige Prüfsumme maskiert ohne Modell, eine ungültige verwirft auch einen
Modelltreffer. Prüfung: T-CH-CHECKSUMS-1, T-CH-CHECKSUMS-2, T-CH-CHECKSUMS-3,
T-CH-CHECKSUMS-4, T-INFERENCE-2.

### FA-013 Schwelle je Fehlerbudget

Jeder Tag hat eine Schwelle aus seinem Budget, Ausnahmen sind begründet. Prüfung:
T-INFERENCE-1, T-EVALUATE-7.

### FA-014 Dokument-Propagation

Ein erkannter Name, eine Organisation oder eine Strasse (`FULLNAME`, `GIVENNAME`, `ORG`,
`HEALTHCARE_ORG`, `STREET`) wird an jeder weiteren Stelle maskiert, in derselben
Schreibweise. Andere Formen (Versalien, Genitiv) fängt das Modell. Prüfung: T-MASKING-2,
T-MASKING-3.

### FA-015 Lange Dokumente

Das Modell liest in überlappenden Fenstern und sieht das ganze Dokument. Prüfung:
T-LANGES-DOKUMENT-1, T-LANGES-DOKUMENT-3.

### FA-016 Decoys bleiben stehen

Rechtsverweise, Fristen und Schwellen sind keine Personendaten. Prüfung:
T-PATTERNS-2, T-MASKING-5, T-BEFUNDE-1, T-BEFUNDE-2.

### FA-017 Eigene Regeln

Der Anwender erklärt eigene Bezeichner mit Etikett oder Wortliste. Sie stehen
ausserhalb des Labelvertrags. Ein Platzhalter beginnt mit einem Buchstaben und gehört
genau einer Regel. `max_distance` zählt die Wörter zwischen Etikett und Wert. Ein
Eintrag einer Wortliste darf mit Satzzeichen beginnen oder enden («Dr.», «C++»). Die
Regeldatei trägt oben `rules:`; eine blosse Liste wird abgewiesen. Prüfung:
T-USER-RULES-1, T-USER-RULES-2, T-USER-RULES-3, T-USER-RULES-5, T-USER-RULES-6,
T-USER-RULES-7, T-USER-RULES-8, T-USER-RULES-9, T-API-9. «Bis Zeilenende» reicht bis
zum Ende der Zeile. Zu einem Etikett gehört ein Wert, der erste danach. Ein Muster, das
leeren Text trifft, wird abgewiesen, ebenso eines, das bei wiederholten Zeichen
exponentiell rechnet, Platzhalter, die sich nur in der Schreibweise unterscheiden, und
negative Abstände (seit 2.5.1, T-USER-RULES-10). Eigene Regeln laufen mit dem Paket
`regex` und brechen je Regel und Text nach 2 s ab; die Anfrage bekommt dann 400 mit
`regel_zu_langsam`, der Dienst läuft weiter. Die Vorprüfung beim Speichern wiederholt
auch Stücke aus zwei bis vier Zeichen des Musters (seit 2.6.0, T-USER-RULES-11). Meldungen nennen nie den Text einer
Ausnahme; eine Regeldatei, die nicht UTF-8 ist, gibt 400 statt 500 (T-API-37).
`ignore_case` gilt auch für `regex`, `not_after` nur davor, auf derselben Zeile und als
ganzes Wort. Geschachtelte Quantoren und YAML-Verweise werden abgewiesen, ein falscher
Feldtyp ist eine Absage und kein Absturz.

### FA-018 Klartext-Tags

Der Anwender nimmt Tags dauerhaft oder je Lauf von der Ersetzung aus. Tags mit
`bspd` brauchen eine ausdrückliche Bestätigung; «false», «0» und «nein» als Text
bestätigen nichts, auch nicht in den anderen Sprachen oder als Liste; was weder wahr noch
falsch ist, gilt als die sichere Vorgabe. Gespeicherte, beim Speichern bestätigte Tags gelten beim Maskieren ohne
neue Rückfrage. Prüfung: T-API-6, T-API-11, T-API-33, T-API-34, T-API-37,
T-VORLIEBEN-2, T-VORLIEBEN-3, T-VORLIEBEN-5. Wer `ORG` oder `JOBTITLE` dauerhaft im Klartext lässt,
bekommt vorher einen Hinweis: Das Modell zieht manche Namen in einen Treffer «Name,
Funktion, Firma», und diese Namen bleiben dann lesbar. Auf 2000 Übungstexten mit beiden im
Klartext waren es 375 Namensteile, mit Vorgaben keiner (seit 2.8.0, G13). Seit 2.9.0 teilt eine
Regel solche Ketten (T-INFERENCE-Z13); es bleiben weniger, aber nicht keine. Ein Nein speichert
nichts. Prüfung: T-OBERFLAECHE-12.

## Maskieren

### FA-020 Platzhalter und Wörterbuch

Jeder Wert wird zu einem Platzhalter `[TAG_n]`, das Wörterbuch ordnet ihn zu. Der
Weg zurück ist zeichengenau. Prüfung: T-MASKING-1, T-MASKING-1B, T-APP-12, T-API-3.

### FA-021 Ohne Wörterbuch

Ein Lauf ohne Wörterbuch ist möglich und lässt sich nicht zurückwandeln, die Antwort sagt
das. Sie nennt ihn nicht «anonymisiert»: was übersehen wurde, steht weiter im Text (seit
2.6.0). Prüfung: T-API-5, T-API-38.

### FA-022 Korrektur von Hand

Plaketten lassen sich entfernen, umtaggen oder im ganzen Dokument zurücknehmen.
Wörter lassen sich maskieren, nur als ganze Wörter. Der Text ist bearbeitbar.
Von Hand maskiert wird nur im Klartext zwischen den Platzhaltern. Prüfung: T-OBERFLAECHE-14,
T-OBERFLAECHE-15, T-OBERFLAECHE-16, T-OBERFLAECHE-16B, T-OBERFLAECHE-18,
T-OBERFLAECHE-63, T-OBERFLAECHE-85.

### FA-023 Herkunft sichtbar

Jede Stelle zeigt Quelle und Sicherheit. Der Rand zeigt auf Arbeit, nicht auf
Sicherheit. Prüfung: T-OBERFLAECHE-17, T-VERTRAUEN-1, T-VERTRAUEN-4, T-VERTRAUEN-8,
T-VERTRAUEN-9.

### FA-024 Fortschritt

Der Balken zeigt Gemessenes. Prüfung: T-API-15, T-OBERFLAECHE-36.

### FA-025 Vokabular sichern

Das Wörterbuch lässt sich herunterladen und wieder einlesen. Eine fehlerhafte Datei
wird ganz abgewiesen. Prüfung: T-OBERFLAECHE-20, T-OBERFLAECHE-21.

## Weitergeben

### FA-030 Nichts wird gesendet

Es gibt keinen Sendeendpunkt. Der Text geht über die Zwischenablage, der Dienst wird
geöffnet, eingefügt wird von Hand. Prüfung: T-API-10, T-APP-4, T-OBERFLAECHE-7,
T-OBERFLAECHE-81.

### FA-031 Vorlagen

Benannte Prompts lassen sich speichern, filtern, wählen und löschen. Prüfung:
T-API-12, T-OBERFLAECHE-23.

### FA-032 Dienste

Die Liste der Dienste ist veränderbar und alphabetisch. Ein neuer Dienst steht sofort
im Sendeknopf, ohne Dienst wird nicht gespeichert. Prüfung: T-OBERFLAECHE-24,
T-OBERFLAECHE-27, T-OBERFLAECHE-82, T-API-27.

### FA-033 Warnung an der Grenze

Am Sendeknopf steht immer, dass der Text das Gerät verlässt. Prüfung:
T-OBERFLAECHE-50, T-APP-16.

## Zurückholen

### FA-040 Antwort zurückwandeln

Platzhalter in der Antwort werden zu Werten. Prüfung: T-API-4, T-OBERFLAECHE-70.

### FA-041 Nicht zugeordnete Platzhalter

Sie werden angezeigt und nie still ersetzt. Prüfung: T-MASKING-6, T-OBERFLAECHE-10.

### FA-042 Umgeschriebene Platzhalter

Die Oberfläche nimmt die Markdown-Entwertung `\[X\_1\]` zurück, eine andere
Schreibweise wird gemeldet und nicht ersetzt. Prüfung: T-OBERFLAECHE-68.

## Oberfläche

### FA-050 Sechs Kacheln entlang des Wegs

Prüfung: T-OBERFLAECHE-1, T-OBERFLAECHE-8, T-OBERFLAECHE-86, T-OBERFLAECHE-88.

### FA-051 Vier Bediensprachen

Alle Texte und Hinweise folgen der Sprache der Oberfläche, ein Schlüssel je Sprache.
Prüfung: T-OBERFLAECHE-22, T-OBERFLAECHE-47, T-OBERFLAECHE-60, T-API-18, T-API-19,
T-MODELL-9C.

### FA-052 Willkommensschirm

Fünf Seiten und Schluss, abwählbar, im Menü wieder erreichbar. Prüfung:
T-OBERFLAECHE-90, T-OBERFLAECHE-92.

### FA-053 Beispiel

Ein erfundener Text lässt sich laden. Prüfung: T-OBERFLAECHE-3.

### FA-054 Neu

«Neu» leert das ganze Formular und fragt vorher. Beim Schliessen wird vor
Datenverlust gewarnt. Prüfung: T-OBERFLAECHE-41, T-APP-17.

### FA-055 Suchen und Vergrössern

Rechtsklickmenü, Einstellungen und Vokabular sind durchsuchbar, jede Kachel lässt
sich vergrössern. Prüfung: T-OBERFLAECHE-89.

### FA-056 Einstellungen

Abbrechen nimmt zurück, ein Fehler steht beim Abschnitt. Einstellungen, Vorlagen,
Klartext-Vorlieben und Regeln liegen am Ort nach XDG, bestimmt beim Zugriff und nicht beim
Laden des Programms (seit 2.7.0). Auf einem Server hinter einem Anmelde-Proxy hat seit
2.9.0 jeder Benutzer seine eigenen: `MASCHERA_BENUTZER_KOPF` nennt die Kopfzeile mit dem
Benutzernamen, die Dateien liegen dann in `benutzer/<name>/` (siehe [07 API](07_api.md)).
Prüfung: T-API-13, T-API-20, T-API-44, T-OBERFLAECHE-12,
T-OBERFLAECHE-25, T-OBERFLAECHE-87, T-VORLIEBEN-7.

### FA-076 Zentrale Vorgaben der IT

Seit 2.9.0 legt die IT in einem Ordner, den Benutzer nicht ändern können, fest: Update-Suche
aus, Tags, die nie im Klartext bleiben, einen Hinweis mit Verweis, die erlaubten KI-Dienste und
Regeln, die für alle gelten. Eine fehlerhafte Vorgabe bricht den Start ab. Die Oberfläche zeigt
Update-Suche, Pflicht-Tags, Dienste und Hinweis als Sperre, nicht erst als Absage; die zentralen
Regeln nennt `GET /api/regeln` (`zentral`), die Oberfläche zeigt sie noch nicht (2.10.0) (siehe [07 API](07_api.md) und
[10 Oberfläche](10_oberflaeche.md)). Für die IT der Organisation gibt es ein Datenblatt
IT-Sicherheit und eine Serveranleitung, beide deutsch und englisch (`docs/DATENBLATT.md`,
`docs/DATASHEET.md`, `docs/SERVERBETRIEB.md`, `docs/SERVER_SETUP.md`), seit 2.9.2 (nachgereicht) auch
französisch und italienisch (`docs/FICHE_TECHNIQUE.md`, `docs/SCHEDA_TECNICA.md`,
`docs/GUIDE_SERVEUR.md`, `docs/GUIDA_SERVER.md`); bei Abweichung gilt die deutsche Fassung. Prüfung: T-API-45,
T-OBERFLAECHE-101, T-SPECS-15.

### FA-057 Eigene Dialoge

Rückfragen laufen im eigenen Dialog. Prüfung: T-OBERFLAECHE-79.

### FA-058 Hilfe und Impressum im Paket

Das Impressum nennt die Datenquellen der Namenslisten und die Werke Dritter in allen
vier Sprachen (seit 2.6.0). Prüfung: T-OBERFLAECHE-62, T-API-38.

### FA-059 Auftritt auf GitHub

Beide READMEs beginnen mit Logo, einem Satz, Badges, einer Vorschau der App dreispaltig und
einspaltig auf gleicher Höhe, dem Link zur Webseite und Download-Knöpfen. Die Bilder liegen
in `docs/bilder/`. `tools/schirmbilder.py --app` erneuert sie. `ohne Prüfung` im öffentlichen
Stand, die interne Veröffentlichungswache hält die Bilder und die Knöpfe fest.

## Fenster und Betrieb

### FA-060 Eigenes Fenster

Das Fenster trägt Dienst und Oberfläche und beendet beides zusammen. Nur ein
MASCHERA läuft. Prüfung: T-FENSTER-19, T-FENSTER-20, T-FENSTER-21.

### FA-061 Portwahl

Vorgabe `127.0.0.1:4141`. Ist er belegt, weicht MASCHERA ohne Rückfrage auf den nächsten
freien der folgenden 50 Ports aus und sichert die Wahl sofort, kein Zufallsport. Prüfung:
T-FENSTER-1, T-FENSTER-2, T-FENSTER-3, T-FENSTER-4, T-FENSTER-5.

### FA-062 Tray und Seitenleiste

Prüfung: T-FENSTER-17, T-FENSTER-24, T-OBERFLAECHE-77.

### FA-063 Modell holen

Fehlt das Modell, fragt der erste Start. Es wird vollständig und geprüft geholt, ein
Abbruch lässt nichts Halbes liegen. Prüfung: T-MODELL-1, T-MODELL-2, T-MODELL-3,
T-MODELL-5, T-MODELL-6, T-MODELL-7, T-MODELL-12, T-MODELL-14. Ein Download, der grösser
wird als angekündigt, bricht sofort ab.

### FA-064 Nach Updates suchen

Nur auf Klick, eine feste Adresse, nur die Fassungsnummer. Prüfung: T-API-23,
T-API-28, T-API-29, T-OBERFLAECHE-84.

### FA-065 Serverbetrieb

Hinter einem Reverse Proxy mit benanntem Wirt, unter gunicorn über `app/wsgi.py`. Ohne
Angabe zum Modell bricht der Einstieg ab, ein unbekannter Pack scheitert (seit 2.7.0 am
Verhalten geprüft). Prüfung: T-API-25, T-APP-8, T-APP-24.

### FA-066 Kommandozeile

`tools/filter_document.py` maskiert Dateien ohne Oberfläche. `ohne Prüfung` als
eigener Punkt, die Kette dahinter prüfen T-INFERENCE-4 und T-VERTRAUEN-8.

## Modellbau und Messung

### FA-070 Trainingsdaten

Der Injektor erzeugt Beispiele aus Vorlagen und Nomenklaturen. Spannen sitzen
zeichengenau, Decoys bleiben ohne Label. Nachnamen, die zugleich
Berufsbezeichnungen sind (`{KOEDER}`), werden als `FULLNAME` getaggt; jeder
solche Nachname steht auch in der Berufsliste, damit das Modell beide Rollen
am Kontext lernt. Prüfung:
T-INJECTOR-1, T-INJECTOR-2, T-INJECTOR-3, T-INJECTOR-4, T-INJECTOR-5,
T-INJECTOR-10, T-ALIGNMENT-7.

### FA-071 Rauschen und Haltezone

Prüfung: T-RAUSCHEN-1, T-RAUSCHEN-4, T-RAUSCHEN-5, T-RAUSCHEN-7.

### FA-072 Auswertung

Leckrate gewichtet, Klassen getrennt, je Dokument. Prüfung: T-EVALUATE-2,
T-EVALUATE-3B, T-EVALUATE-4, T-EVALUATE-6, T-VORLIEBEN-6.

### FA-073 Streuung

Prüfung: T-STREUUNG-1, T-STREUUNG-3.

### FA-074 Eigene Golddokumente

Werkzeuge legen ein eigenes Testset an, ausserhalb des Projektbaums. Prüfung:
T-GOLDPFAD-3, T-GOLDPFAD-4, T-GOLD-MARKUP-2, T-GOLD-ERSETZEN-4.

### FA-075 Berufe und Familienbeziehungen im Testset nachmarkieren

`tools/gold_berufe.py` zeigt Fundstellen von Berufsbezeichnungen (mit `--tag
FAMILYROLE` von Familienbeziehungen) im eigenen Terminal und trägt das Tag auf
Tastendruck ein: neu, umgetaggt oder aus
einer umschliessenden Spanne herausgeteilt. Vor dem ersten Schreiben legt es
eine Sicherung an. `eval_documents.py --berufe` und `--familie` listen dieselben
Stellen nur mit Position. Prüfung: T-GOLD-BERUFE-1, T-GOLD-BERUFE-2, T-GOLD-BERUFE-3.
