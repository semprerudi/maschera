# Funktionale Anforderungen

Jede Anforderung nennt ihre Prüfungen aus dem [Testkatalog](erzeugt/testkatalog.md).
Das Verhalten im Einzelnen steht in den Fachkapiteln.

## Dokumente einlesen

### FA-001 Text einfügen und Dateien lesen

MASCHERA nimmt eingefügten Text sowie PDF, DOCX, XLSX, XLSM, PPTX, ODT, ODS, ODP, TXT, MD,
LOG, CSV, JSON, EML, MSG und MBOX an (die Büroformate seit 3.0.0, FA-008). Eine Binärdatei mit fehlender oder falscher Endung wird abgewiesen, Text in
UTF-16 mit Kennung (BOM) richtig gelesen (seit 2.5.1). Eine Datei je Anfrage an den Server (die
Oberfläche schickt mehrere nacheinander, FA-084): kommen
mehrere, gibt es 400 statt still nur die erste (seit 2.6.0). Vor der Erkennung werden
Leerzeilen zusammengefasst: höchstens eine am Stück, auch Zeilen aus Leerzeichen; die
Antwort trägt diesen Text als `original`, und 01 zeigt ihn danach (seit 2.7.0). Seit 3.1.0
fallen auch unsichtbare Zeichen weg (weiche Trennzeichen, nullbreite Zeichen,
Richtungszeichen): eines davon mitten in einer AHV-Nummer liess sie sonst ganz stehen.
Verbinder in Emojis und in arabischer Schrift bleiben (T-VARIANTEN-1B). Ein halbes
Zeichen (abgeschnittenes Emoji) wird zu «�» statt zu einem Fehler (T-API-65). Prüfung: T-API-8,
T-DOKUMENTE-DOCX-1, T-MAIL-1, T-MAIL-6, T-MAIL-8, T-MAIL-10, T-API-38, T-RANDFAELLE-4, T-RANDFAELLE-6.

### FA-084 Mehrere Dateien auf einmal

Zwei bis 30 Dateien, zusammen gewählt oder abgelegt, liest die Oberfläche nacheinander und macht daraus
einen Text (seit 3.5.0). So hat dieselbe Angabe in allen Dateien denselben Platzhalter. Über jedem Teil
steht «=== Dokument 1 ===», nie der Dateiname: er trägt oft selbst einen Namen. Eine Datei, die sich nicht
lesen lässt, wird mit Namen und Grund gemeldet, die übrigen zählen trotzdem. Bis 3.1.0 galt
wortlos nur die erste.

Nach dem Maskieren lädt der Knopf «5 Dateien mit Tags» (oder «geschwärzt») ein ZIP: jede Datei maskiert im
eigenen Format, unter ihrem Namen, alle mit demselben Vokabular. Zwei gleiche Namen werden zu «a.txt» und
«a (2).txt». Das ZIP entsteht im Browser. Was sich nicht erstellen lässt, steht mit Namen und Grund in der
Meldung, die übrigen Dateien kommen trotzdem. Steht ein Wert des Vokabulars im Dateinamen («Lohn_Zumsteg.pdf»),
nennt die Meldung nach dem Herunterladen seinen Platzhalter, auch bei einer einzelnen Datei; umbenennen muss man selbst. Bei Word liest MASCHERA dafür auch Kopfzeilen und Kommentare
nach 01, sonst fehlte ein Name, der nur dort steht, im Vokabular. Wer den Text in 01 ändert, maskiert nur
noch den Text, und der Knopf verschwindet, wie bei einer einzelnen Datei.

Der Rückweg geht ebenso zusammen: unter der Antwort mehrere bearbeitete Dateien wählen, zurück kommt ein ZIP
(FA-083). Liegt ein PDF mit Passwort im Stapel, fragt MASCHERA mitten im Einlesen danach und nennt die Datei;
ohne Eingabe fehlt nur sie. Prüfung: T-OBERFLAECHE-146, T-OBERFLAECHE-147, T-BROWSER-17, T-BROWSER-19, T-BROWSER-20.

### FA-085 Textdateien maskiert im eigenen Format

Seit 3.5.0 kommt HTML als HTML zurück, JSON als gültiges JSON, dazu XML, CSV, TSV, YAML, INI, SQL, Markdown,
Untertitel und reiner Text (`core/dokumente/text_maske.py`). Jeder Wert des Vokabulars wird überall ersetzt,
alles andere bleibt Zeichen für Zeichen, auch Kodierung und Zeilenenden.

- Gefunden wird ein Wert auch als `M&uuml;ller`, `M\u00fcller` oder `%C3%BC` geschrieben und über mehrere Tags verteilt.
- HTML: ersetzt wird auch in Titel, Kommentaren, Skripten und Attributen. Zahlen unter fünf Ziffern bleiben
  in Skripten und Massen (`width="47"`) stehen, sonst wäre die Seite zerstört.
- JSON: eine maskierte Zahl wird zu Text in Anführungszeichen, damit die Datei gültig bleibt; auf dem Rückweg
  bleibt sie Text.
- Feldnamen bleiben lesbar. Steht ein Wert als Name eines XML-Elements da, wird er nicht ersetzt, sondern gemeldet.
- RTF, Kalender, Kontakte und Mails kommen im ZIP als maskierter Text (`.txt`).

Der in der Seite angegebene Zeichensatz bleibt; gelten lässt MASCHERA nur solche, die Webseiten wirklich
verwenden. Prüfung: T-TEXTARTEN-8, T-API-71, T-RANDFAELLE-3, T-RANDFAELLE-10,
T-RANDFAELLE-11 (überlange Kopfzeilen einer Mail, lange Zeichenketten in den Mustern).

### FA-009 Weitere Textarten

Seit 3.5.0 liest MASCHERA auch RTF, HTML, XML, TSV, YAML, INI, SQL, TeX, RST, ADOC, Kalender (`.ics`),
Kontakte (`.vcf`) und Untertitel (`.srt`, `.vtt`). Entscheidend ist, dass ein Name lesbar im Text steht:
nur dann wird er erkannt.

- RTF wird zu Text, mit Kopfzeilen, Fussnoten, Textfeldern und Kommentaren. Ein `.doc`, das innen RTF ist,
  geht auch.
- HTML wird zu Text wie der Rumpf einer Mail. In XML und JSON werden nur die umschriebenen Buchstaben
  lesbar (`&#252;`, `\u00fc`), das Format bleibt gültig.
- Kalender und Kontakte: umbrochene Zeilen kommen wieder zusammen, `=C3=BC` wird ein Buchstabe, und die
  Adresse steht als gewöhnliche Zeile da («Obere Gasse 5, 4600 Olten»).
- Eine Outlook-Nachricht, deren Text nur als HTML oder RTF gespeichert ist, wird gelesen.
- WebP, AVIF und, wo der Browser es kann, HEIC macht die Oberfläche auf dem Gerät zu PNG. Der Endpunkt
  selbst nimmt sie nicht an.
- Die Zeitmarken eines Untertitels bleiben lesbar (T-INFERENCE-Z37).

Prüfung: T-TEXTARTEN-1, T-TEXTARTEN-2, T-TEXTARTEN-3, T-TEXTARTEN-4, T-TEXTARTEN-5, T-TEXTARTEN-6,
T-TEXTARTEN-7, T-BROWSER-17.

### FA-002 Ablegen liest nur

Eine abgelegte Datei wird zu Text, maskiert wird erst auf Knopfdruck. Getippter Text
wird nicht ungefragt ersetzt. Prüfung: T-OBERFLAECHE-29, T-OBERFLAECHE-30.

### FA-003 Scan ohne Textebene

Ein leeres Ergebnis ist ein Fehler mit Begründung. Seit 3.0.0 liest zuerst die
Texterkennung (FA-079); leer heisst dann: auch sie fand nichts. Prüfung: T-SCAN-PDF-1,
T-SCAN-PDF-3, T-SCAN-PDF-5, T-API-7, T-RANDFAELLE-1.

### FA-004 Mail

Mails liefern Kopf (`Date`, `From`, `Sender`, `Reply-To`, `To`, `Cc`, `Bcc`,
`Resent-*`, `Subject`, jede Zeile auch mehrfach) und Text. Gelesen wird rekursiv: je
`multipart/alternative` der Klartext, dazu jede andere Fassung mit Wörtern, die im
Klartext fehlen (seit 2.5.1), sonst jeder Textteil, weitergeleitete Mails samt
Kopf, auch als HTML oder base64, dazu Kalender und Visitenkarten. Teile ohne Text werden
als Anhang gemeldet, auch ohne Namen. HTML liest der Parser der Standardbibliothek, auch einen als Klartext erklärten Teil, der mit `<!DOCTYPE html>`, `<html>`, `<head>` oder `<body>` beginnt (seit 3.0.0-test.54). Alle Klartextteile kommen mit, eine weitergeleitete Mail
samt ihren Kopfzeilen auch; HTML nur, wenn es keinen Klartext gibt, entkleidet und
gemeldet. Anhänge fallen weg, Binäres nach dem Textende wird abgeschnitten und gemeldet.
Eine Mail ohne Textteil erfindet keinen. Bei `.msg` kommen Datum und Absenderadresse
dazu. Eine leere Mail nennt ihren Grund, eine `.eml` mit UTF-8-BOM wird als Mail gelesen.
Lässt sich eine weitergeleitete Mail nicht entschlüsseln, läuft ihr Rohtext weiter und der
Hinweis `mail_innen_unlesbar` sagt es (seit 2.8.0). Ein Generator prüft alle Verschachtelungen bis zur Tiefe zwei mit drei Kodierungen und zwei
Zeichensätzen. Prüfung: T-MAIL-2, T-MAIL-3, T-MAIL-4, T-MAIL-5,
T-MAIL-9, T-MAIL-11, T-MAIL-12, T-MAIL-13, T-MAIL-14, T-MAIL-15, T-MAIL-16, T-API-35, T-API-36, T-VARIANTEN-2, T-RANDFAELLE-3.

### FA-005 Word

Tabellen behalten Etikett und Wert auf einer Zeile; eine innere Tabelle folgt einmal nach
ihrer Zeile, nicht doppelt. Text in Inhaltssteuerelementen (`w:sdt`), auch ganze Zellen,
und in Textfeldern wird gelesen, ein Absatz je Zeile, ohne die zweite Fassung aus
`mc:Fallback`. Strict Open XML wird gelesen. Kopf- und Fusszeilen, Kommentare, Fuss- und
Endnoten, Dokumenteigenschaften, eingebettete Dateien, Diagramme, Bilder, gelöschter
Text und Feldbefehle werden gemeldet, auch bei abweichender Schreibweise der Teilnamen
und seit 3.1.0 auch, wenn eine Fussnote ihren Namensraum nicht `w:` nennt.
`.doc` wird abgewiesen, ZIP-Bomben ebenso, auch mit gefälschter Grössenangabe, dazu zwei
gleichnamige `word/document.xml`, mehr als 200 Ebenen Schachtelung und eine DTD an jeder
Stelle des Dokumentteils, auch in UTF-16. Kaputtes XML, verschlüsselte oder beschädigte
ZIP brechen mit Meldung ab. Seit 2.5.1 liest ein eigener Prozess mit Zeitgrenze, unter
Linux und in Docker auch mit Speichergrenze, wie bei PDF. Prüfung: T-DOKUMENTE-DOCX-3, T-DOKUMENTE-DOCX-5,
T-DOKUMENTE-DOCX-10, T-DOKUMENTE-DOCX-11B, T-DOKUMENTE-DOCX-13, T-DOKUMENTE-DOCX-14,
T-DOKUMENTE-DOCX-15, T-DOKUMENTE-DOCX-16, T-DOKUMENTE-DOCX-17, T-DOKUMENTE-DOCX-18. Seit
3.0.0 liest Word über denselben Paketleser wie Excel, PowerPoint und OpenDocument
(`core/dokumente/paket.py`, S14), mit den Fehlerschlüsseln von Word; ein doppelter
Teilname bricht jetzt bei jedem Teil ab, und die Grenze gilt über alle Teile zusammen.
Prüfung: T-DOKUMENTE-DOCX-19. Ein Teil,
der sich nicht entpacken lässt, wird als nicht gelesen gemeldet (seit 2.6.0). Formeln und Formen (auch Strict) werden gelesen; einfache Felder,
Datenbindungen, Bausteine, Dokumentvariablen und Link-Ziele gemeldet. Der Hauptteil darf
`word/Document.xml` heissen. Die Beziehungen werden ohne Rücksicht auf die Schreibweise und
auch in UTF-16 gelesen: jedes externe Ziel, Kopf- und Fusszeilen unter jedem Dateinamen,
Autoren der Änderungsverfolgung und Alternativtexte von Bildern werden gemeldet.

### FA-078 PDF direkt schwärzen

Seit 3.0.0. Nach dem Maskieren eines abgelegten Text-PDF holt der Knopf «PDF» in 02
(`POST /api/dokument`) das PDF mit schwarzen Balken, der Platzhalter weiss darauf, gebaut
aus dem Wörterbuch, wie es in dem Moment ist. Der Wert wird aus dem Seiteninhalt
entfernt, nicht nur verdeckt; Bildpunkte unter dem Balken werden geleert, frühere
Fassungen fallen weg. Angaben, XMP, Lesezeichen, Anmerkungen, Links, Formularfelder,
Anhänge, JavaScript und Vorschaubilder werden ohne Erkennung entfernt. Text ausserhalb
der sichtbaren Seite wird entfernt, auch Zeichen, die über den Rand ragen: das Lesen
schneidet ihn ab, also kann die Kette ihn nie maskieren. Ein Wert über einen
Zeilenumbruch wird gefunden (Leerraum passt auf Leerraum), und der Balken folgt der
Schreibrichtung, auch bei senkrechtem Text. Das fertige PDF wird nachgelesen, auch
ausserhalb der sichtbaren Seite, mit jedem Wert des Wörterbuchs; steht noch einer darin,
kommt die Datei trotzdem, mit einer Warnung (siehe unten, «Datei immer mit Warnung»).
Läuft im eigenen Leseprozess. Prüfung: T-API-50, T-API-57, T-API-60.

Seit 3.1.0 (Gegenprüfung Gemini 20.12.2026, G1 bis G3): die Liste der Anmerkungen
jeder Seite fällt ganz weg, nicht nur jede Anmerkung darin; eine Haftnotiz, die beim
Entfernen am Rand den Verweis auf ihr Popup verlor, blieb sonst über das Popup in der
Datei. Ebenen behalten ihre Wirkung, heissen aber «Ebene 1», «Ebene 2» und so weiter.
Jedes JPEG verliert EXIF, XMP und Kommentar, die Bildpunkte bleiben Byte für Byte, wie
in Office-Dateien. Die Nachlese meldet jede Anmerkung in der Datei (auch ohne Seite),
jeden anderen Ebenennamen und jedes JPEG mit Angaben (T-API-61). Ein Bild bekommt für
die Nachlese ebenfalls jeden Wert des Wörterbuchs, nicht nur die gefundenen (T-API-62).
Katalog und Seiten behalten nur, was die Anzeige braucht (Erlaubnisliste): benannte Ziele,
Seitenbeschriftungen, Formularreste und Daten des schreibenden Programms fallen weg.
Jede Anmerkung (Link, Feld, Notiz) wird geleert, auch wenn die Gliederung sie nennt
(T-SCAN-PDF-26). Vom Strukturbaum bleibt die Gliederung für Vorlesehilfen
(Rolle, Reihenfolge, Lage, Sprache);
Alternativtexte, Titel, Kennungen und Zusammenfassungen fallen weg, ein eigener Rollenname
wird über die RoleMap zum Standardnamen, sonst `NonStruct`. Grenze: die Platzhalter auf den
Balken stehen nicht im Strukturbaum, eine Vorlesehilfe liest an der Stelle nichts
(T-SCAN-PDF-18). Attribute behalten nur Namen und Werte der PDF-Norm, Verweise auf
Seiteninhalt nur Seite und Nummer; die Sprache des Dokuments bleibt nur als Sprachkürzel,
von den Ebenen bleibt, ob sie sichtbar und umschaltbar sind (T-SCAN-PDF-20). Die Nachlese
liest ausserdem jedes Textobjekt und jeden längeren Namen (`/Hans_Muster`) der Datei, Namen
von Schriften ausgenommen (T-API-64, T-SCAN-PDF-20).

Der Rest einer Zeile bleibt nach dem Balken stehen, wo er war (seit 3.0.0-test.48).
PyMuPDF ab 2.0 rückt ihn beim Entfernen um das erste entfernte Zeichen nach links,
unter den Balken. Deshalb wird jede Zeichenkette im Seiteninhalt vorher in einzelne
Zeichen zerlegt (`core/dokumente/pdf_zeichen.py`): ein Byte je Zeichen bei einfachen
Schriften, zwei bei Type0 mit Identity-H/V; andere Codierungen, unlesbare Ströme und
Formulare bleiben unverändert. Prüfung: T-SCAN-PDF-13.

Gescannte Seiten (FA-079) werden ebenso geschwärzt: Balken über dem ganzen erkannten Wort
mit etwas Rand, Bildpunkte darunter ersetzt, berührte Vektorpfade entfernt, eine
unsichtbare Textebene (Texterkennung eines Scanners) auf der Seite ganz entfernt. Die
Nachlese liest auf Scanseiten zusätzlich die gerenderte Seite und jedes Bild für sich,
ohne die Balken darüber, mit der Texterkennung; steht dort ein Wert, warnt sie.
Steht an einer Stelle nicht der Wert, den das Lesen ergab, bricht das Schwärzen ab
(`pdf_karte`). Ohne Sprachdaten wird eine Scanseite abgewiesen (`pdf_scan_nicht`).
Prüfung: T-API-51.

### FA-079 Texterkennung für Scans und Bilder

Seit 3.0.0. Gescannte PDF-Seiten und PNG- und JPEG-Bilder in Word liest die
Texterkennung Tesseract, die in PyMuPDF steckt, mit den mitgelieferten Sprachdaten
Deutsch, Französisch, Italienisch und Englisch (`core/dokumente/tessdata/`,
tessdata_fast, Apache-2.0, Prüfsummen in `ocr.py`; nichts wird nachgeladen). Eine
Scanseite ist eine Seite, auf der ein Bild mehr als die halbe Fläche deckt und sichtbar
weniger als 300 Zeichen Text stehen, oder eine Seite ohne Text mit Bild oder vielen
Vektorpfaden; unsichtbarer Text zählt nicht. Seit 3.1.0 bereitet `aufrecht.py` jede Seite
vor: Schieflage in jedem Winkel (bis 3.1.0 nur bis 10 Grad, T-SCAN-TABELLEN-1), Linien von Tabellen und Formularen, auch gepunktete, entfernt (seit 3.5.0, T-SCAN-PDF-32), quer liegende und kopfstehende Seiten werden erkannt (am
Bild, bei Zweifel an einer gelesenen Probe), Schatten und blasse Schrift ausgeglichen;
Französisch und Italienisch liest ein zweiter Durchgang mit ihrer Sprache zuerst, damit die
Akzente stimmen. Schrift, die der erste Durchgang übergeht (Logos, Text in farbigen Feldern), sucht
`luecken.py` und liest sie auf einem eigenen Blatt nach (seit 3.5.0, T-SCAN-TABELLEN-2). Steht in einem Formular je Buchstabe ein Kästchen, rückt
`kaestchen.py` die Buchstaben vor dem Lesen zusammen und legt den Text danach wieder über seine Kästchen
(seit 3.5.0, T-SCAN-PDF-29). Balken und Platzhalter folgen der Richtung der Schrift, der Drehvermerk der
Seite bleibt (T-SCAN-LAGEN-1). Auf einer Textseite liest die Erkennung nur die
Flächen, auf denen ein Bild oder eine Zeichnung steht (`bildflaechen.py`, seit 3.5.0, T-SCAN-PDF-30); einfarbige
Balken und Linien zählen nicht dazu. Liegen dort nur Schnipsel kreuz und quer, wie in der Körnung eines Fotos,
kommt nichts davon in den Text; ein Wort ab fünf Buchstaben oder eine Nummer darin hält alles fest,
ab 20 Schnipseln aber nur, wenn die Stelle beim zweiten, einzelnen Lesen wieder erscheint (`aufrecht.nur_rauschen`, seit 3.5.0, T-SCAN-PDF-31). Ein Bild innerhalb einer Textseite,
das so, wie die Seite steht, nicht lesbar ist, wird in den drei anderen Lagen (90, 180, 270 Grad) geprüft und in der besten gelesen, ein Bild mit Tabellenlinien in allen vier und ganz;
schräg eingefügte Bilder nicht. Welche Lage gilt, entscheidet, wie üblich die Buchstabenfolgen
der gelesenen Wörter für die vier Sprachen sind (Tabelle im Pack, `texterkennung.yaml`): ein
Name auf dem Kopf ergibt Buchstaben, aber keine glaubhaften Wörter. Von 80 kleinen Bildern mit
nur einem Namen wurden auf dem Kopf 61 statt 37 gelesen, quer 73 bis 75 statt 45 bis 69,
aufrecht gleich viele (T-SCAN-LAGEN-4). Grenze: ein einzelnes kurzes Wort kann weiter in der
falschen Lage gelesen werden. Auf einer Seite mit Drehvermerk und Bild rechnen Lesen und
Schwärzen mit der ungedrehten Seite (T-SCAN-LAGEN-3). Lesen und Schwärzen nutzen dieselbe Funktion
(`ocr.seitentext`). Seit 3.1.0 lesen bis zu vier Prozesse die Seiten mit Scan oder Bild
zugleich (`ocr.verteilt`), und die maskierte Datei entsteht in einem Zug: einmal lesen,
schwärzen, dann die Nachlese. Scheitert ein Teilprozess, liest der Leseprozess dessen Seiten
selbst (T-SCAN-LAGEN-2). Die Nachlese liest jedes Bild der Datei für sich, seit 3.5.0 genau
einmal, auch wenn es auf jeder Seite steht, und bis zu vier zugleich; eine Scanseite liest ihr
Seitenbild selbst. Ein Streifen, in dem quer keine Zeile Platz hat (unter 16 Bildpunkten), wird
nur der Länge nach gelesen, weggelassen wird keiner (T-SCAN-PDF-23). Ein am Zeilenende
getrenntes Wort wird seit 3.5.0 vor der Erkennung wieder ganz (`trennungen_fuegen`), mit denselben
Regeln beim Lesen, Schwärzen und Nachlesen: nur zwischen Kleinbuchstaben, nicht in Adressen und
nicht vor einem Bindewort (`nach_ergaenzungsstrich` im Pack, `texterkennung.yaml`;
T-SCAN-PDF-22). Für die Nachlese zählt ein einzelnes Zeichen nur im Text der Datei, nicht in
einem gelesenen Bild. Ein Platzhalter ist so gross, dass er in seinen Balken passt, notfalls sehr
klein; liegt ein Balken zur Hälfte auf einem beschrifteten, bleibt er schwarz ohne Platzhalter
(T-SCAN-PDF-24), geschrieben in der Folge des Textes. Bei einem PDF mit Passwort zum
Öffnen meldet das Lesen `pdf_passwort`; die Oberfläche fragt seit 3.5.0 danach (verdecktes Feld),
öffnet die Datei damit und arbeitet mit der offenen Fassung weiter, nach einem falschen Passwort
fragt sie nochmals, «Abbrechen» lässt die Meldung stehen. Passwort und offene Fassung liegen nur
im Speicher; die maskierte Datei hat kein Passwort (T-API-69, T-OBERFLAECHE-144). Eines, das nur gegen Ändern gesperrt ist, wird
gelesen (T-SCAN-PDF-25). Eine erkannte Seite wird gemeldet (`pdf_erkannt`), weil falsch
erkannte Zeichen dem Filter entgehen. Auf Textseiten mit Bildern liest die Erkennung nur
die Bilder; ihr Text steht hinter dem Text der Seite, die Seite wird gemeldet
(`pdf_bildtext`), und ein Wert darin wird wie auf einer Scanseite im Bild geschwärzt und
nachgelesen. Text in Word-Bildern kommt als eigener Abschnitt
hinter den übrigen Lesetext, ins selbe Wörterbuch; beim Schreiben wird jeder Wert im Bild
geschwärzt, das Bild in Format und Grösse neu geschrieben (ohne EXIF) und nachgelesen.
Bilder ohne Wert bleiben Byte für Byte; Bilder ohne erkannten Text und andere Formate
werden gemeldet (`t_fotos`). In Excel, PowerPoint und OpenDocument liest die Erkennung die
PNG- und JPEG-Bilder beim Einlesen; ihr Text steht am Ende, je unter dem Namen des Bilds
(`bilder_gelesen`), und geht maskiert hinaus wie der übrige Text; in der maskierten Datei
(FA-081) wird ein Wert im Bild geschwärzt wie in Word. Legt Office neben dem Bild ein SVG
ab (Logos: das SVG wird angezeigt, das PNG ist nur Ersatz), verliert das SVG neben einem
geschwärzten Bild seinen Verweis und wird geleert, damit das geschwärzte Bild erscheint
(Meldung 18.12.2026, Word wie PowerPoint). Prüfung: T-API-51, T-API-52, T-API-53,
T-DOKUMENTE-BUERO-10, T-DOKUMENTE-BUERO-21.

### FA-080 Bilddateien maskieren

Seit 3.0.0. PNG, JPEG (`.jpg`, `.jpeg`), BMP, TIFF (`.tif`, `.tiff`) und GIF werden wie
eine gescannte PDF-Seite gelesen: das Bild wird zu einer einseitigen PDF-Seite, die
Texterkennung (FA-079) liest es, gemeldet mit `bild_erkannt`, ohne Text mit
`bild_ohne_text` (ein leerer Befund, also 400). Die Vergrösserung für die Erkennung ist
fest (zweifach bis 2500 Bildpunkte Kante, sonst einfach), nicht aus der Auflösung in der
Datei: ein BMP ohne Angabe wurde vierfach vergrössert falsch gelesen. Der Knopf «Bild» in
02 (`POST /api/dokument`) schwärzt über `pdf_maske.schwaerzen` samt Nachlese und gibt die
Seite in der Grösse des Originals zurück; PNG und JPEG behalten ihr Format, BMP, TIFF
und GIF kommen als PNG. Die Bildpunkte werden neu geschrieben, EXIF und andere Angaben
fallen weg; ein gedrehtes Handyfoto steht aufrecht. Ein TIFF mit mehreren Seiten (Scanner, Fax)
wird ganz gelesen und kommt als PDF mit denselben Seiten zurück (seit 3.5.0). Gesichter, Unterschriften und Fotos
werden nicht erkannt und nicht geschwärzt, das sagt der Hinweis. Abgewiesen mit Grund:
andere mehrseitige Bilder (`bild_mehrseitig`), TIFF mit 16 Bit je Farbe und Differenzen
(`bild_format`, MuPDF entpackt sie verschmiert), mehr als 60 Millionen Bildpunkte
(`bild_zu_gross`), WebP, HEIC und AVIF (`bild_format`, PyMuPDF öffnet sie nicht),
fehlende Sprachdaten (`bild_ohne_ocr`). Lesen und Schwärzen laufen im eigenen
Leseprozess mit Speichergrenze. Prüfung: T-API-54.

### FA-081 PowerPoint, Excel und OpenDocument als Datei maskieren

Seit 3.0.0. Eine abgelegte `.pptx`, `.xlsx`, `.xlsm`, `.odt`, `.ods` oder `.odp` gibt der
Knopf in 02 («PowerPoint», «Excel», «OpenDocument») maskiert zurück
(`POST /api/dokument`), mit Formatierung. Anders als bei Word (FA-077) gibt es keine Karte
vom Lesetext zur Datei: wie beim PDF wird jeder Wert des Wörterbuchs der Oberfläche überall
in der Datei ersetzt, an Wortgrenzen, der längere zuerst (`textform.wert_spannen`). So
werden auch Teile maskiert, die 01 nicht zeigt: Folienmaster, Layouts, Kommentare,
Diagramme, Alternativtexte und Namen von Formen, Link-Adressen. Seit 3.0.0-test.33 liest 01
den eigenen Text der Folienmaster und Layouts (Textfelder ausserhalb der Platzhalter und die
Platzhalter für Kopf- und Fusszeile, nicht die Musterzeilen), die Kopf- und Fusszeilen der
Excel-Blätter (ohne Steuercodes wie `&L`, `&P`) und die Kopf- und Fusszeilen samt eigenem
Text der Masterfolien in OpenDocument (`styles.xml`); sie stehen am Ende, je unter dem Namen
des Teils (`vorlagen_gelesen`, `kopf_fuss_gelesen`). Vorher wurden sie nur gemeldet, und ein
Amtsname, der allein im Folienmaster stand, kam nie ins Wörterbuch und blieb in der
maskierten Datei stehen (Meldung 17.12.2026). Seit 3.5.0 gilt dasselbe für Kommentare, Fussnoten,
gelöschten Text, Bildbeschreibungen, Auswahllisten, Diagramme, Pivot-Tabellen, Link-Adressen und Namen in
Formeln und bedingten Formaten, in Excel wie in OpenDocument
(`core/dokumente/nebentexte.py`, `nebentext_gelesen`, T-DOKUMENTE-BUERO-36, T-DOKUMENTE-BUERO-37): sie stehen am Ende unter
`## comments`, `## footnotes`, `## links` und so weiter, sofern sie nicht schon im Text vorkommen. Beim Ersetzen in Excel-Kopfzeilen zählen die
Steuercodes als Leerraum, auch die Farbe (`&KFF0000`, Thema `&K01+000`), sonst läge vor dem
Wert keine Wortgrenze (T-DOKUMENTE-BUERO-19, -22). Die Gesamtnachlese liest Kopfzeilen ebenso
und liest auch SVG-Bilder. Seit 3.1.0 wird ein Wert im Text eines SVG ersetzt wie im
Dokument (nur Text, keine Attribute); einer, der über zwei `<tspan>` verteilt ist, gibt
weiter eine Warnung, weil die Nachlese den ganzen `<text>` liest (T-DOKUMENTE-BUERO-22).
Seit 3.1.0 (Gegenprüfung Gemini 20.12.2026, G4, G5) fallen XML-Kommentare in allen
Teilen weg, und die Nachlese liest sie; ein Wert in Prozent-Schreibweise
(`Hans%20Muster` in einem Link) wird entschlüsselt gesucht, ersetzt und wieder
verschlüsselt; die Vorlage einer Word-Datei heisst nur noch «Vorlage» mit ihrer Endung;
reine Zahlen bleiben in Attributen nur bis acht Ziffern aussen vor, eine AHV-Nummer
oder Telefonnummer am Stück wird ersetzt und nachgelesen; in Excel werden auch die
Formeln der Gültigkeit (`formula1`, `formula2`) und der bedingten Formatierung
(`formula`) ersetzt (T-DOKUMENTE-BUERO-23).
Seit 3.1.0 (Meldungen vom Testserver 21.12.2026) fällt in Excel die Lautschrift (`rPh`)
weg: sie hing ohne Wortgrenze am Namen («Hans MusterHans Muster») und blieb sonst
stehen (T-DOKUMENTE-BUERO-24). Dokumenteigenschaften, eigene XML-Teile und
Dokumentvariablen werden in jedem Büroformat geleert, nicht nur gemeldet; ein Name nur
dort bleibt in keinem Teil stehen (T-DOKUMENTE-BUERO-25), und der Lesehinweis nennt sie
deshalb nicht mehr. Word direkt geht auch, wenn eine Tabellenzelle mit Leerzeichen
beginnt oder endet; diese bleiben in der Datei, wie sie waren (T-API-63).
Ein Name in der Schreibweise einer Kennung (`Rudolf_Zumsteg` als Textmarke, Tabelle oder
Namensbereich, `Rudolf.Zumsteg` in einem Pfad) wird ersetzt und nachgelesen; Namen, die Excel
nur ohne Klammern annimmt, heissen dann `FULLNAME_1`. Die Seriendruck-Angaben von Word fallen
weg, und jeder Teil einer Word-Datei, der weder XML noch Bild noch Schrift ist, wird als nicht
maskiert gemeldet (T-DOKUMENTE-BUERO-26). Seit 3.1.0
bleiben Attribute mit fester Form unverändert (Sprache, Datum, Kennung, Namensraum, Schrift),
auch wenn ein Wert darin vorkommt: `de-[COUNTRY_1]` macht eine Word-Datei unlesbar. Link-Ziele
werden als gültige Adressen geschrieben (Klammern verschlüsselt, ein maskierter Rechnername
wird `maskiert.invalid`), Feldnamen auf die Länge gekürzt, die Word annimmt, und ohne Tags
trägt der Block in Attributen eine Nummer, damit Listeneinträge und Namen verschieden bleiben.
Das versteckte Datum eines Datumsfelds fällt weg. Feldbefehle ohne freien Text und die
Sprungmarken von Word (`_Toc…`, `_Ref…`) gehen nicht in den Lesetext und werden nie ersetzt;
eigene Textmarken bekommen einen Namen ohne Klammern. Laufnummern von Bildern und Feldern
bleiben stehen, auch ab neun Ziffern; die kodierte Kopie einer Form (`gfxdata`) fällt weg. Läufe, die beim Hervorheben neu
entstehen, tragen keine nachverfolgte Formatänderung und damit keinen Bearbeiter (T-DOKUMENTE-DOCX-20).
In Excel, PowerPoint, OpenDocument und in Diagrammen jedes Formats bleiben Zellbezüge und
Zahlenformate unverändert, ersetzt wird nur in Zeichenketten; nennt eine Formel ausserhalb davon
einen Wert, wird sie `#REF!` oder fällt weg. Eine maskierte Zahl in einem Diagramm fällt als
Punkt weg. Spaltennamen einer Excel-Tabelle bleiben eindeutig und gleich der Kopfzelle, und
Kopfzeilen und Hinweise halten die Längen von Excel ein. Ein Feld in OpenDocument verliert
mit dem Text auch seinen Wert im Attribut. Zahlen und Daten im Zwischenspeicher einer
Pivot-Tabelle bleiben stehen und werden gemeldet (T-DOKUMENTE-BUERO-27).
Vorlagen (`.potx`, `.xltx`, `.xltm`, `.ott`, `.ots`, `.otp`, Word `.dotx`) werden wie ihr
Format gelesen und als Vorlage desselben Typs maskiert (T-DOKUMENTE-BUERO-20); der Knopf
heisst nach dem Programm, eine `.potx` also «PowerPoint mit Tags» (seit 3.0.0-test.45). Die Läufe eines Absatzes
werden zusammen gelesen; der Platzhalter steht im ersten Lauf, den der Wert berührt, mit
dessen Formatierung, in PowerPoint als eigener Lauf schwarz hinterlegt mit weisser Schrift,
in OpenDocument in einem `text:span` mit der Vorlage `MASCHERA_schwarz` (in Excel-Zellen
nicht: sie kennen keine Hervorhebung). Der Splitknopf (seit 3.0.0, Pfeil mit «mit Tags» und «geschwärzt»,
vorgabemässig mit Tags; die Wahl lädt sofort und wird gemerkt, im eigenen Fenster in den
Einstellungen, im Browser lokal) wählt, ob die Datei die Platzhalter zeigt oder echt geschwärzt ist: ohne Tags steht in
Word, PowerPoint, Excel und OpenDocument ein fester Block aus sechs `█`, schwarz auf
Schwarz, im PDF und im Bild ein leerer Balken; diese Datei lässt sich nicht mehr
zurückwandeln. Prüfung: T-DOKUMENTE-BUERO-15, T-API-56, T-OBERFLAECHE-106. Ohne Erkennung: Eigenschaften geleert, Autoren und Kürzel der
Kommentare ersetzt, das Vorschaubild entfernt. Text in PNG- und JPEG-Bildern wird im Bild
geschwärzt wie bei Word. Jeder Wert wird auch in jedem übrigen Attribut ersetzt
(Folien-, Feld- und Tabellennamen, eigene Eigenschaften), ausser in reinen Zahlen. Die
fertige Datei wird nachgelesen, einmal mit dem Maskierer und einmal unabhängig davon über
jeden Text, jeden Absatz und jedes Attribut, auch in den Eigenschaften; steht ein Wert
noch darin, kommt die Datei mit Warnung (`buero_nachlese`, T-DOKUMENTE-BUERO-16). Zahlen,
Wahrheitswerte und Daten in den Eigenschaften (Folienzahl, `vt:i4`, `lastPrinted`, eigene
Eigenschaften, ODF `meta:user-defined`) bekommen einen neutralen gültigen Wert statt eines
leeren, sonst öffnet PowerPoint die Datei nicht (Meldung 15.12.2026, T-DOKUMENTE-BUERO-18).
In OpenDocument wird der
gemischte Inhalt eines Absatzes gelesen (Text zwischen den Elementen); ein Leerzeichen
oder Tabulator als Element mitten in einem Wert fällt mit weg. Leerraum in einem Wert
passt in der Datei auf jeden Leerraum: eine Zelle mit Umbruch mitten im Namen liest sich
mit Leerzeichen und wird trotzdem gefunden; eine Zelle in OpenDocument mit mehreren
Absätzen wird als ein Text gelesen. Alte Formularfelder in Excel (VML) werden gelesen und
maskiert, samt Alternativtext; ein VML-Teil, der sich nicht als XML lesen lässt, hält
das Maskieren an.

Tabellen: eine Zahl oder ein Datum, das ein Wert ist, wird zu Text mit dem Platzhalter,
in OpenDocument fallen dazu die Wertattribute der Zelle weg. Eine Formel, die nach dem
Ersetzen noch einen Wert trägt, fällt weg, der angezeigte Wert bleibt; die
Berechnungskette von Excel wird entfernt (Excel baut sie neu). Ein Blattname, der ein Wert
ist, wird ohne die Klammern des Platzhalters umbenannt (Excel und LibreOffice erlauben
sie nicht), samt Verweisen in Formeln, Namen, Links, Pivot-Quellen und Einstellungen.
Grenze: umbenannt wird nur, wenn ein ganzer Wert im Blattnamen steht. Teile von Werten
(ein Nachname allein, wo der Text den ganzen Namen trägt, ein Strassenname ohne
Nummer) bleiben im Blattnamen stehen, auch wenn der Wert anderswo ersetzt ist.
OpenDocument verliert dazu das Vorschaubild und die Ersatzbilder eingebetteter Objekte
(sie zeigen ein Diagramm mit seinen Werten).

Gemessen mit Dateien aus LibreOffice (`.pptx`, `.xlsx`, `.ods`, `.odt`, `.odp`):
maskiert, wieder geöffnet, kein Wert in einem Teil, Fettdruck erhalten, eine Formel auf
das umbenannte Blatt rechnet weiter. Prüfung: T-RANDFAELLE-5, T-DOKUMENTE-BUERO-11, T-DOKUMENTE-BUERO-12,
T-DOKUMENTE-BUERO-14,
T-DOKUMENTE-BUERO-13, T-API-55, T-OBERFLAECHE-105.

### FA-077 Word direkt maskieren

Seit 3.0.0. Eine abgelegte `.docx` wird beim Maskieren als Datei an die Kette gegeben,
solange 01 unverändert den Text zeigt, den sie beim Einlesen ergab. Die Kette sieht den
Dokumentkörper und alles, was in der Datei sonst Text trägt (Kopf- und Fusszeilen, Fuss-
und Endnoten, Kommentare, Ersatzfassungen von Textfeldern, gelöschten Text, Feldbefehle,
Alternativtexte, SmartArt, Diagrammbeschriftungen, Link-Adressen), in einem Lauf und mit
einem Wörterbuch. 02 zeigt den Körper, Zeichen für Zeichen derselbe Text wie nach dem
Einlesen. Der Knopf «Word» in 02 (`POST /api/dokument`) holt die maskierte Datei, gebaut aus dem Wörterbuch,
wie es in dem Moment ist: Masken, die von Hand gesetzt, entfernt oder umbenannt wurden,
gelten auch in der Datei. Der Platzhalter steht im ersten Lauf des Werts und trägt seine
Formatierung, als eigener Lauf schwarz hervorgehoben mit weisser Schrift, damit die
maskierten Stellen beim Lesen sofort auffallen; ersetzt wird nur der Inhalt der
betroffenen Textelemente, alles andere bleibt Byte für Byte. Ohne Erkennung, immer: Dokumenteigenschaften geleert, Autoren und
Kürzel ersetzt, Dokumentvariablen geleert, Datenbindungen samt Daten entfernt,
Vorschaubild entfernt, Ordner der Vorlage gekürzt. PNG und JPEG, die nicht geschwärzt
werden, verlieren EXIF, XMP, IPTC, Textangaben und Kommentar; die Bildpunkte bleiben
Byte für Byte (auch in den übrigen Bürodateien, T-DOKUMENTE-BUERO-17). Text in Bildern liest die
Texterkennung (FA-079); Bilder ohne erkannten Text und eingebettete Dateien werden als
nicht maskiert gemeldet. Lässt sich die Datei nicht so lesen, wird der Text maskiert,
mit Hinweis. Das Lesen der Datei läuft in beiden Schritten im eigenen Leseprozess, auch
in den Paketen für Windows und macOS (T-FENSTER-28). Jeder Wert des Wörterbuchs wird
zusätzlich in jedem übrigen Attribut ersetzt (Formularfelder, Inhaltssteuerelemente,
eigene Eigenschaften), ausser in reinen Zahlen; der Name der Vorlage wird
geleert. Alles unter `customXml/` (Daten anderer Programme) fällt seit 3.1.0 in Word, Excel
und PowerPoint ganz weg, samt Beziehung und Inhaltstyp; nur ein Teil, den eine Folie beim
Namen nennt, bleibt geleert stehen (T-DOKUMENTE-BUERO-29). Teile, die kein Leser kennt
(`word/notiz.txt`, `extra/daten.json`), meldet das Einlesen in jedem Büroformat als nicht
gelesen; nach dem Maskieren sucht die Nachlese auch darin nach jedem Wert, in Bytefolgen ab fünf
Zeichen (T-DOKUMENTE-BUERO-32). Tabellen mit 10 000 Zeilen und 25 000 Werten gehen durch
(T-DOKUMENTE-BUERO-33, T-API-68). In OpenDocument fällt auch die Vorschau einer Tabelle auf einer
Folie weg (`Pictures/TablePreview…`), sie trägt den Text der Tabelle; Felder im Satz wie Titel und
Autor werden gelesen und ersetzt wie jeder Text (T-DOKUMENTE-BUERO-34). Ausrichtungstabulator,
verschobener Text und Lautschrift in Word trennen Wörter; die Formatierung eines Platzhalters in
PowerPoint trägt keine QuickInfo des ersetzten Texts (T-DOKUMENTE-BUERO-35).
Word wird seit 3.1.0 in einem Zug gelesen und geschrieben. Jedes Bild einer Büro-Datei liest die
Texterkennung dabei einmal, bis zu vier zugleich in eigenen Prozessen; gemerkt wird das nur im
Leseprozess, der mit der Anfrage endet (T-DOKUMENTE-BUERO-30). Was im selben Textlauf nach einem
Wert steht, bekommt einen eigenen Lauf in der alten Formatierung (T-DOKUMENTE-BUERO-31). Die fertige Datei wird danach unabhängig vom Maskierer gelesen:
jeder Text, jeder Absatz am Stück und jedes Attribut, auch in den Eigenschaften; steht ein
Wert darin, kommt die Datei mit Warnung (`docx_nachlese`). Prüfung: T-API-49, T-API-57,
T-OBERFLAECHE-31.

**Datei immer mit Warnung** (seit 3.0.0-test.26, Entscheid 15.12.2026: «Nichts tun und
nichts liefern ist keine Option. Die Verantwortung für die maskierten Daten ist beim User
nicht bei Maschera»). Findet die Nachlese in Word, PDF, Bild, PowerPoint, Excel oder
OpenDocument noch einen Wert, gibt `/api/dokument` die Datei trotzdem zurück und nennt im
Kopf `X-Maschera-Rest`, was stehen blieb: Platzhalter und Teil der Datei, beim PDF «im
lesbaren Text» oder «in den Angaben der Datei», nie den Wert. Nach dem Herunterladen
sagt der Dialog das und dazu: MASCHERA übernimmt keine Haftung; bitte selbst prüfen und
wenn nötig fertig schwärzen. Seit 3.1.0 (Meldung 21.12.2026: «unleserlich») steht der
Satz ohne Liste in normaler Schrift; die Stellen stehen darunter zum Aufklappen («Wo?»),
je Platzhalter eine Zeile mit allen Orten, die Teile mit Namen statt Pfad
(«Tabellenblatt 1» statt `xl/worksheets/sheet1.xml`). Wer den Maskierer direkt aufruft
(Kommandozeile, Werkzeuge), bekommt weiter einen Abbruch. Prüfung: T-API-60,
T-OBERFLAECHE-110.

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
T-SCAN-PDF-9, T-SCAN-PDF-10, T-SCAN-PDF-11, T-SCAN-PDF-21, T-VARIANTEN-3, T-VARIANTEN-5.

### FA-082 PDF/A bleibt PDF/A

Gibt sich ein PDF als PDF/A-1, 2 oder 3 aus, ist es auch nach dem Schwärzen eines, immer in Stufe B
(seit 3.5.0). `pdf_archiv.py` schreibt den Vermerk neu, behält vom Farbprofil nur die Farbwerte und
bettet die Schrift der Platzhalter ein. Texte aus den Metadaten, der Farbabsicht und dem Profil kommen
nicht mit, und die Nachlese erlaubt nur den eigenen Vermerk. Prüfung: T-PDF-ARCHIV-1, T-PDF-ARCHIV-2,
T-PDF-ARCHIV-3.

### FA-008 Excel, PowerPoint und OpenDocument

Seit 3.0.0 werden Excel (`.xlsx`, `.xlsm`), PowerPoint (`.pptx`) und OpenDocument
(`.odt`, `.ods`, `.odp`) gelesen, im eigenen Leseprozess wie Word. Hinaus geht wie bei
allen Formaten nur maskierter Text, keine bearbeitete Datei.

- **Tabellen** (Excel, `.ods`): je Blatt eine Überschrift `## <Blattname>`, je Zeile die
  Zellen mit Tabulator an ihrer Spalte. Gelesen wird der gespeicherte Wert, nicht die
  Formel. Eine als Datum formatierte Zahl wird zum Datum (`18.03.1964`), auch mit der
  Datumsbasis 1904; Lautschrift fällt weg. Textfelder auf einem Blatt kommen mit. Ist die
  erste Zeile eine Kopfzeile (mindestens drei Zellen, keine Ziffer, keine doppelt), steht
  jeder Wert als «Bezeichnung: Wert» da; gemessen maskiert das kleine Tabellen vollständig,
  in denen Namen auch Wörter sind. Ein Formular in zwei Spalten und eine Tabelle in einem
  Text bleiben, wie sie sind.
- **Präsentationen** (`.pptx`, `.odp`): je Folie `## <Nummer>` in der Reihenfolge der
  Präsentation, Textfelder und Tabellen in der Reihenfolge der Folie, die Notizen als
  Zitat (`> `) darunter. Die zweite Fassung aus `mc:Fallback` fällt weg.
- **Text** (`.odt`): je Absatz eine Zeile, Leerzeichen, Tabulatoren und Umbrüche wie
  sichtbar, Textfelder als eigene Zeile, Tabellen zeilenweise.
- **Ausgeblendete** Blätter, Zeilen, Spalten und Folien werden mitgelesen und gezählt.
- **Am Ende mitgelesen:** Kopf- und Fusszeilen, Folienmaster mit eigenem Text, seit 3.5.0 auch Kommentare,
  Fussnoten, gelöschter Text, Bildbeschreibungen, Auswahllisten, Diagramme, Pivot-Tabellen und
  Link-Adressen (FA-081).
- **Gemeldet, nicht gelesen:** Einbettungen und Bilder ohne erkannten Text.
- **Abgewiesen mit Grund in vier Sprachen:** `.xls` und `.ppt` (mit dem neuen Format als
  Ausweg), Passwortschutz, doppelte Teilnamen auch in anderer Schreibweise, ZIP-Bomben
  (je Teil und über das ganze Paket, auch mit gefälschter Grössenangabe), eine DTD auch in
  UTF-16, mehr als 200 Ebenen Schachtelung, kaputtes XML, ein Paket ohne Inhalt. Leere
  Wiederholungen in `.ods` (eine Million Zeilen) werden nie ausgerollt.

Prüfung: T-DOKUMENTE-BUERO-1, T-DOKUMENTE-BUERO-2, T-DOKUMENTE-BUERO-3,
T-DOKUMENTE-BUERO-4, T-DOKUMENTE-BUERO-5, T-DOKUMENTE-BUERO-6, T-DOKUMENTE-BUERO-7,
T-DOKUMENTE-BUERO-8, T-DOKUMENTE-BUERO-9.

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
Schrägstrich fällt weg (seit 2.7.0). Prüfung: T-VARIANTEN-4, T-INFERENCE-Z8. Hinter ihrem
Etikett werden auch Sendungsnummern und Mehrwertsteuernummern aus dem Ausland samt
Länderkürzel ganz maskiert («Ust-Id Nr.: DE 129 735 021», «N° TVA : FR 40 303 265 045»),
in vier Sprachen; ohne Etikett nicht (seit 3.0.0). Prüfung: T-INFERENCE-Z16. Seit 3.5.0 auch
die Formen von Plakaten: Zeitraum («5. bis 8. MÄRZ 26»), Monat ohne Leerraum («7.MÄRZ»), Tag nach
dem Wochentag («DO, 5. März») und der Anfang einer Zeitspanne («9 - 16 Uhr», `TIME`); ein Datum
ohne Jahr mitten im Satz bleibt beim Modell. Prüfung: T-PATTERNS-17. In Tabellen
reichen die Muster für Telefon und Autonummer seit 3.5.0 nie über einen Tabulator, und keine
Telefonnummer oder PLZ beginnt mitten in einer Zahl (T-PATTERNS-18). Hinter dem Namen eines
sozialen Netzes («Skype: renate.zumsteg») wird ein Wort mit Punkt, Unterstrich oder Ziffer als
`USERNAME` maskiert (seit 3.5.0, T-PATTERNS-19). Ein Wochentag
direkt vor einem Datum («Fri, 24 Jul 2026», «vendredi 24 juillet 2026») wird als eigenes
Datum maskiert, allein stehend nicht (seit 3.0.0). Prüfung: T-INFERENCE-Z17.
Monat und Jahr ohne Tag sind ein Datum: «12/2026» und «09.2026» mit vierstelligem Jahr
immer, die Kurzform «09.26» nur direkt hinter einem Zeitwort als ganzem Wort («Stand»,
«gültig ab», «état au», «valido dal», «as of»), damit Preise und Fassungen bleiben (seit
3.0.0). Prüfung: T-INFERENCE-Z23.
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
Seit 3.0.0 bleibt ein Nachname mit klein geschriebenem Partikel («von Gunten», «van der
Berg», «de la Tour», «d'Alessandro») Person, wenn er direkt nach einem Vornamen oder nach
Titel und Vorname steht und das Modell ihn als `ORG` liefert; ohne Namen davor macht ein
Partikel keinen Namen («Müller von Allmen AG» bleibt `ORG`). Wer `ORG` ausschaltet, las
ihn sonst im Klartext (T-INFERENCE-Z22).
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
Seit 3.1.0 (Gegenprüfung Gemini 20.12.2026, G28) auch mitten in der Spanne: zwei und mehr
Wörter hintereinander, die das Dokument anderswo als Person kennt, werden herausgelöst
(«Hans Meier ist Patient», weiter unten «Hans Meier»); ein einzelnes belegtes Wort teilt
nicht («Meier Treuhand»). «Mmes» und «Mlles» zählen als Anrede in der Mehrzahl. Gemessen
an frei, wiki und 300 Übungstexten: Lecks und Übermaskierung unverändert, auch mit `ORG`
im Klartext (T-INFERENCE-Z13).
Seit 3.1.0 (Meldung 21.12.2026) zählt eine Initiale mit Punkt nach einer Anrede zum
Namen («z.H. Frau T. Meier», «À l’att. de Mme T. Rochat», «Attn. Ms T. Meier»): die
Person wird `FULLNAME` statt Teil einer `ORG`-Zeile, und was davon übrig bleibt («z.H.
Frau», «All’att. della signora») fällt weg wie eine Anrede allein, statt als `ORG` in jede
Anrede des Briefs zu wandern. Ein Grossbuchstabe ohne Namen danach bleibt ein Kürzel.
Gemessen an frei, wiki und 300 Übungstexten: Lecks unverändert, zweimal «z. H.» weniger
übermaskiert (T-INFERENCE-Z24).
Findet das Modell nur den Nachnamen («Rochat»), gehört eine Initiale mit Punkt direkt davor
dazu, wenn vor ihr eine Anrede oder der Zeilenanfang steht (Regel 4 in
`orte_und_vornamen`, seit 3.1.0; im ganzen Beispielbrief blieb sonst «Mme T.» stehen). Ohne
Anrede bleibt sie draussen («Anhang B. Meier»), ebenso «M.», das als Monsieur selbst eine
Anrede ist. Gemessen an frei, wiki und 300 Übungstexten: kein Unterschied
(T-INFERENCE-Z25). Eine Zahl von 1 bis 110 in Klammern direkt hinter einem vom Modell gefundenen
Personennamen gilt als Alter (`AGE`), auch mit «Jahre», «ans», «anni» oder «years»; hinter Firmen und
Verweisen nicht. An frei, wiki und 1000 Übungstexten änderte das nichts (T-INFERENCE-Z28).
Ein einzelner Buchstabe nach dem Etikett eines Formulars («Ausweiskategorie: B», «Permit type: L»)
ist eine `PERMIT_TYPE`, auch wenn das Modell ihn nicht meldet. Eine Webadresse, in der mehrere
Treffer mit Lücken liegen, wird als Ganzes ein `URL`; steht `URL` im Klartext, bleiben die
einzelnen Treffer (T-INFERENCE-Z29). Das Etikett darf auch mit einem Tabulator (Tabellenzelle)
vom Buchstaben getrennt sein. Erreicht ein Treffer seine eigene Schwelle nicht, liegt auf ihm aber
genug Gewicht für einen Personennamen, wird er als Name maskiert statt verworfen; und ein einzelnes
Wort, das das Modell direkt vor einem Namen für eine Firma hält, gehört zum Namen (T-INFERENCE-Z30).
Dieselbe Person hat im ganzen Text denselben Platzhalter, seit 3.1.0 (`namen_angleichen`).
Das Modell zerlegte «Markus Muster» im Briefkopf anders als unter dem Gruss, und «Frau T.
Meier» und «Frau Meier» wurden zwei Personen. Vornamen und Initialen sind jetzt überall
`GIVENNAME`, Nachnamen `FULLNAME`; getrennt wird nur, wenn der Nachname anderswo allein
steht. Ist ein Wort je nach Stelle beides («Martin Huber», «Paul Martin»), bleibt es
unverändert, ebenso alles, wenn Vor- oder Nachnamen im Klartext bleiben sollen. Gemessen an
frei und wiki: kein Zeichen weniger maskiert, Nachnamen mit mehreren Platzhaltern von 5 auf 0
von 34 und von 4 auf 3 von 127 (T-INFERENCE-Z27).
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
T-CH-CHECKSUMS-4, T-INFERENCE-2. Ausnahme: die amtliche, gruppierte Form gilt auch mit einer
falschen Ziffer (T-PATTERNS-2A).

### FA-013 Schwelle je Fehlerbudget

Jeder Tag hat eine Schwelle aus seinem Budget, Ausnahmen sind begründet. Prüfung:
T-INFERENCE-1, T-EVALUATE-7.

### FA-014 Dokument-Propagation

Ein erkannter Name, eine Organisation oder eine Strasse (`FULLNAME`, `GIVENNAME`, `ORG`,
`HEALTHCARE_ORG`, `STREET`) wird an jeder weiteren Stelle maskiert, in derselben
Schreibweise. Andere Formen (Versalien, Genitiv) fängt das Modell. Prüfung: T-MASKING-2,
T-MASKING-3, T-RANDFAELLE-9.

### FA-088 Beschriftete Felder und Spalten

Steht die Beschriftung daneben, wird der Wert verdeckt, auch wenn das Modell ihn stehen liess
(seit 3.5.0, `core/felder.py`): Alter, Jahrgang und Geburtsdatum, Geschlecht, Zivilstand, Konfession,
Nationalität, Heimatort, Beruf, Postleitzahl, Adresse mit Nummer, Vor- und Nachname, Kinder, Ort, Wohn- und Geburtsort,
Arbeitgeber, Krankenkasse, Lohn, Ausweisart, Benutzername sowie Personal-, Kunden-, Dossier-, Patienten- und
Policennummer, in vier Sprachen (`felder` in `packs/ch/nachbearbeitung.yaml`). Erkannt werden «Alter: 45»,
Beschriftung und Wert in zwei Zellen, der Wert auf der nächsten Zeile und Tabellen mit einer Kopfzeile. Bei zwei
Spalten muss die zweite eine bekannte Beschriftung sein.

- Der Wert muss zur Art passen: eine Zahl bis 120 für das Alter, höchstens vier Wörter und 40 Zeichen
  für einen Eintrag aus Wörtern. Ein Satz bleibt stehen, ebenso «siehe Beilage» und «unbekannt».
- Hinweise wie «bitte ankreuzen», «freiwillig» oder «required» bleiben stehen (`feldhinweise` im selben Pack).
- Eine Kennung braucht mindestens drei Ziffern, ein Lohn ebenso oder zwei Stellen nach dem Komma («95.50»).
- Der Name einer Firma darf mit einem Punkt enden («Krankenkasse: CSS Versicherung AG.»): dort ist jedes Wort
  gross geschrieben, in einem Satz nicht.
- In knappen Notizen gelten auch Angaben ohne Doppelpunkt: «Lohn 6200» (ab tausend, keine Jahreszahl) und, wenn
  mindestens zwei Arten in der Zeile stehen, «verh.», «ref.» und «48 J.» zwischen Trennern (`kurzangaben` im Pack).
- Die Krankenkasse zählt zu den Gesundheitseinrichtungen und bleibt verdeckt, auch wenn Firmen im Klartext stehen (EN-005).
- Namen, Kennungen, Orte, Firmen und Beträge, die schon verdeckt sind, behalten ihre Art.
- Muster und eigene Regeln gehen vor. Lässt der Anwender die Art im Klartext, ändert die Regel nichts.

Gemessen am 26.12.2026 an erfundenen Tabellen und Formularen in vier Sprachen: vorher waren 15 von 20
Konfessionen und 16 von 30 «Âge» in Tabellen lesbar, danach kein beschrifteter Wert mehr. Prüfung:
T-FELDER-1, T-FELDER-2, T-FELDER-3, T-FELDER-4, T-FELDER-5.

### FA-015 Lange Dokumente

Das Modell liest in überlappenden Fenstern und sieht das ganze Dokument. In Tabellen endet ein
Fenster zwischen zwei Zeilen, und das nächste beginnt mit der letzten Zeile davor (seit 3.5.0): kein
Wert wird zerschnitten, und lange Listen brauchen rund ein Fünftel weniger Rechnung. Prüfung:
T-LANGES-DOKUMENT-1, T-LANGES-DOKUMENT-3, T-INFERENCE-Z41.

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
negative Abstände (seit 2.5.1, T-USER-RULES-10). Ein Verdacht auf Langsamkeit wird nachgemessen (seit 3.5.0). Eigene Regeln laufen mit dem Paket
`regex` und brechen je Regel und Text nach 2 s ab; die Anfrage bekommt dann 400 mit
`regel_zu_langsam`, der Dienst läuft weiter. Die Vorprüfung beim Speichern wiederholt
auch Stücke aus zwei bis vier Zeichen des Musters (seit 2.6.0, T-USER-RULES-11). Meldungen nennen nie den Text einer
Ausnahme; eine Regeldatei, die nicht UTF-8 ist, gibt 400 statt 500 (T-API-37).
`ignore_case` gilt auch für `regex`, `not_after` nur davor, auf derselben Zeile und als
ganzes Wort. Geschachtelte Quantoren und YAML-Verweise werden abgewiesen, ein falscher
Feldtyp ist eine Absage und kein Absturz.

Seit 3.0.0 lassen sich die eigenen Regeln ausschalten, ohne sie zu löschen: die Zeile
`active: false` oben in der Regeldatei, in der Oberfläche ein Schalter unter dem Feld.
Ausgeschaltet gelten sie nirgends, weder in der Oberfläche noch über `/v1` oder MCP;
die Regeln der IT gelten weiter. Fehlt die Regeldatei, stehen zwei Beispiele im Feld
(Dossier-Nr. und Personen-Nr., Etiketten in vier Sprachen), ausgeschaltet. Ein Wert der
Form `alphanumeric` endet nie auf Punkt oder Strich, damit der Satzpunkt draussen
bleibt. Unter dem Feld erklärt eine Anleitung die Felder (T-USER-RULES-12). Lässt
sich die Datei nicht schreiben, kommt eine Meldung mit Grund. Prüfung: T-API-48, T-RANDFAELLE-8.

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
Regel solche Ketten (T-INFERENCE-Z13). Seit 3.1.0 wird ausserdem ein Treffer einer Art im
Klartext, auf den das Modell daneben mindestens 5 % Gewicht für einen Personennamen legt, als
Name maskiert, ausser er endet auf ein Firmenwort («Livit AG»). Auf 56 von Hand markierten
Texten sanken die offenen Namen mit `ORG` im Klartext von 15 auf 4 von 308 (ONNX), dafür
werden 19 von 250 Firmen mehr berührt (T-INFERENCE-Z26). Ebenso ein Ort: Steht er im
Firmentreffer hinter einem Ortswort («lebt in Aarau», Liste `vor_ort`), wird er abgetrennt und
maskiert, auch nach der Firma selbst («Helvetia Treuhand AG in Bern») und ohne das Verb dahinter
(«in Genf sucht»). Ein Ort im Firmennamen («Banque de Genève») bleibt mit ihm lesbar.
7 statt 23 von 221 Orten bleiben offen (T-INFERENCE-Z31). Eine Person zwischen oder vor Firmen
(«Beat Lüthi und Muster Bau GmbH») wird einzeln verdeckt; in 120 neuen Sätzen mit 240 Namen
blieb keiner offen (T-INFERENCE-Z32). Die Rechenzeit wächst mit der Länge des Textes, nicht mit
ihrem Quadrat (T-INFERENCE-Z33). Seit 3.5.0 wird auch der Name in «Jean-Luc Rochat de Banque Cantonale SA»
verdeckt, wenn der Treffer mitten im Vornamen beginnt, und ein Spital oder eine Klinik, die das Modell für
eine Firma hält, bleibt als Gesundheitseinrichtung verdeckt (`gesundheitswoerter` im Pack, T-INFERENCE-Z42). «Rechnung von Muster Bau AG»
ist eine Firma, «geboren 1946, von Baden AG» ein Heimatort: hinter einem Wort und «von» zählt «… AG» nur dann als Ort, wenn
es die Aargauer Gemeinde gibt oder gab; «Aarau und Baden AG» sind zwei Orte. Beschriftungen («Cassa malati», «Stato civile»)
bleiben lesbar, die Werte daneben nicht (T-INFERENCE-Z43). Es bleiben weniger, aber nicht keine.
Ein Nein speichert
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

Ist eine Datei ab 300 KB länger als einen Augenblick unterwegs, zeigt der Balken das Übertragen in Prozent, beim
Hochladen und beim Abholen des Ergebnisses (seit 3.5.0, T-BROWSER-21). Die Prozente sind gezählte Bytes. So ist zu
sehen, ob das Netz bremst oder der Server rechnet.

### FA-025 Vokabular sichern

Das Wörterbuch lässt sich herunterladen und wieder einlesen. Eine fehlerhafte Datei
wird ganz abgewiesen, eine gekürzte geschützte Datei vor der Frage nach dem Passwort. Seit 3.5.0 fragt MASCHERA beim Sichern nach einem freiwilligen Passwort (mindestens
12 Zeichen, zweimal eingetippt) und verschlüsselt die Datei damit; leer gelassen, folgt die Warnung
vor dem Klartext wie bisher. Beim Einlesen einer geschützten Datei fragt es, bis das Passwort stimmt
oder jemand abbricht (EN-042). Prüfung: T-OBERFLAECHE-20, T-OBERFLAECHE-21, T-BEDIENUNG-3.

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

Am Sendeknopf steht immer, dass der Text das Gerät verlässt: mit der Maus im Tooltip, auf
Geräten ohne Maus als Zeile darüber. Bleiben Arten im Klartext, nennt eine zweite Zeile sie
(seit 3.1.0, T-OBERFLAECHE-142). Genannt wird, was der letzte Lauf lesbar liess, nicht, was die
Einstellungen inzwischen sagen (T-OBERFLAECHE-143, T-BROWSER-10). Prüfung:
T-OBERFLAECHE-50, T-APP-16.

## Zurückholen

### FA-040 Antwort zurückwandeln

Platzhalter in der Antwort werden zu Werten. Prüfung: T-API-4, T-OBERFLAECHE-70.

### FA-083 Eine bearbeitete Datei zurückwandeln

Hat ein KI-Werkzeug die maskierte Datei selbst bearbeitet, nimmt der Knopf «Datei» unter der Antwort
sie wieder an (seit 3.5.0): Word, PowerPoint, Excel, OpenDocument und Textdateien (`.txt`, `.md`, `.log`, `.csv`,
`.tsv`, `.json`, `.xml`, `.html`, `.htm`, `.yaml`, `.yml`, `.ini`, `.sql`, `.tex`, `.rst`, `.adoc`, `.srt`, `.vtt`). MASCHERA setzt die
Werte aus dem Vokabular ein und lädt die Datei mit der Endung `_unmasked` herunter. Der Knopf ist nur
mit einem Vokabular aktiv, auch mit einem geladenen. Der Text in 04 und 05 bleibt unberührt.
Mehrere Dateien zusammen kommen in einem ZIP zurück (FA-084).

- Ein Platzhalter wird auch gefunden, wenn das Programm ihn über mehrere Textstücke verteilt hat.
- Die schwarze Hinterlegung fällt an diesen Stellen weg. Alles andere bleibt Byte für Byte gleich.
- In Excel und `.ods` werden Beträge wieder Zahlen, in Excel auch Daten, Blattnamen und Bezüge
  stimmen wieder, und die Formeln rechnen beim Öffnen neu.
- Platzhalter, die das Vokabular nicht kennt, bleiben stehen und werden genannt.
- Ein Wert mit Komma, Anführungszeichen oder Umbruch macht CSV, YAML, JSON und XML nicht ungültig: er kommt
  in Anführungszeichen, auch in einer YAML-Sammlung (`{name: …}`), und in HTML bleibt in einem Link der
  Platzhalter stehen, wenn der Wert ein Skript wäre, auch eines mit Leerraum darin.
- Steht kein Platzhalter des Vokabulars darin, gibt es keine Datei, sondern den Grund. PDF und Bilder
  werden abgelehnt.

Prüfung: T-RUECKWEG-1, T-RUECKWEG-2, T-RUECKWEG-3, T-RUECKWEG-4, T-RUECKWEG-5, T-RUECKWEG-6, T-RUECKWEG-7, T-RUECKWEG-8, T-RUECKWEG-9, T-API-70,
T-OBERFLAECHE-145, T-BROWSER-16, T-RANDFAELLE-2.

### FA-041 Nicht zugeordnete Platzhalter

Sie werden angezeigt und nie still ersetzt. Prüfung: T-MASKING-6, T-OBERFLAECHE-10.

### FA-042 Umgeschriebene Platzhalter

Die Oberfläche nimmt die Markdown-Entwertung `\[X\_1\]` zurück, eine andere
Schreibweise wird gemeldet und nicht ersetzt. Prüfung: T-OBERFLAECHE-68.

## Oberfläche

### FA-050 Sechs Kacheln entlang des Wegs

Seit 3.0.0 in zwei Ansichten: «Maskieren» (01, 02 mit Vokabular) und «Mit KI
weiterarbeiten» (03 bis 05), oben umzuschalten. Ein Sprung zu einer Kachel wählt
deren Ansicht.

Prüfung: T-OBERFLAECHE-1, T-OBERFLAECHE-8, T-OBERFLAECHE-86, T-OBERFLAECHE-88.

### FA-051 Vier Bediensprachen

Alle Texte und Hinweise folgen der Sprache der Oberfläche, ein Schlüssel je Sprache.
Beim ersten Start gilt die Sprache des Geräts, falls MASCHERA sie spricht, sonst Deutsch
(seit 3.1.0, T-BROWSER-9). Eine gewählte Sprache bleibt nach dem Neuladen, auch wenn es die
Vorgabe ist (T-BROWSER-10).
Prüfung: T-OBERFLAECHE-22, T-OBERFLAECHE-47, T-OBERFLAECHE-60, T-API-18, T-API-19,
T-MODELL-9C.

### FA-052 Willkommensschirm

Sieben Seiten und Schluss, abwählbar, im Menü wieder erreichbar. Beim ersten Start sind es seit
3.1.0 vier (was MASCHERA tut, wo es läuft, wer entscheidet, Schluss); «Alle Funktionen» auf der
letzten zeigt den Rest (T-OBERFLAECHE-143). Seit 3.0.0 sagt Seite 2
«Text oder ganze Datei»: welche Dateien MASCHERA liest und dass Word, PowerPoint, Excel,
OpenDocument, PDF und Bilder maskiert im eigenen Format zurückkommen (FA-077 bis
FA-081). Seit 3.1.0 zeigt Seite 7 den Vergleich mit drei anderen Werkzeugen als Tabelle, mit
denselben Zahlen wie maschera.ch und mit dem Hinweis, dass MASCHERA mehr verdeckt als nötig.
Seit 3.5.0 blättert auf dem Handy auch ein waagrechter Zug mit dem Finger, hier und in der
«Bedienung»; die Tabelle trennt keine Wörter und bricht nach dem Komma um (T-BROWSER-13).
Prüfung: T-OBERFLAECHE-90, T-OBERFLAECHE-92.

### FA-053 Beispiel

Ein erfundener Text lässt sich laden. Prüfung: T-OBERFLAECHE-3.

### FA-054 Neu

«Neu» leert das ganze Formular und fragt vorher. Beim Schliessen wird vor
Datenverlust gewarnt. Prüfung: T-OBERFLAECHE-41, T-APP-17.

### FA-055 Suchen und Vergrössern

Rechtsklickmenü, Einstellungen und Vokabular sind durchsuchbar, jede Kachel lässt
sich vergrössern. Prüfung: T-OBERFLAECHE-89, T-BEDIENUNG-1.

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
Regeln nennt `GET /api/regeln` (`zentral`), und die Oberfläche zeigt sie seit 3.0.0 über den eigenen Regeln (siehe [07 API](07_api.md) und
[10 Oberfläche](10_oberflaeche.md)). Für die IT der Organisation gibt es ein Datenblatt
IT-Sicherheit und eine Serveranleitung, beide deutsch und englisch (`docs/DATENBLATT.md`,
`docs/DATASHEET.md`, `docs/SERVERBETRIEB.md`, `docs/SERVER_SETUP.md`), seit 2.9.2 (nachgereicht) auch
französisch und italienisch (`docs/FICHE_TECHNIQUE.md`, `docs/SCHEDA_TECNICA.md`,
`docs/GUIDE_SERVEUR.md`, `docs/GUIDA_SERVER.md`); bei Abweichung gilt die deutsche Fassung. Paketgrössen und Signatur stehen dort, im README und in
[12 Pakete](12_pakete_release.md) gleich. Prüfung: T-API-45,
T-OBERFLAECHE-101, T-OBERFLAECHE-102, T-SPECS-15, T-SPECS-16.

### FA-057 Eigene Dialoge

Rückfragen laufen im eigenen Dialog, fett ist die Frage, die Folge steht darunter. Prüfung:
T-OBERFLAECHE-79, T-BROWSER-14.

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

Reisst die Verbindung ab oder antwortet die Gegenstelle mit 429 oder 5xx, versucht MASCHERA es bis
zu dreimal neu und lädt an derselben Stelle weiter (seit 3.5.0). Die Prüfsumme gilt für die ganze
Datei. Ohne jede Verbindung kommt die Meldung sofort. Prüfung: T-MODELL-20.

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

### FA-067 Schnittstelle für andere Programme

Seit 3.0.0 (S11). `/v1/mask`, `/v1/analyze`, `/v1/unmask`, `/v1/status` und
`/v1/openapi.json`, englisch und versioniert, mit einer festen Fehlerform
`{"error": {"code", "message", "details"}}`. Maskieren und Zurückwandeln gehen durch
dieselben Funktionen wie `/api/anonymisieren` und `/api/zurueckwandeln`, mit allen
Prüfungen (Vorgaben der IT, besonders schützenswerte Tags, eigene Regeln). Im Fenster
ist `/v1` aus, bis der Anwender in den Einstellungen «Schnittstelle für andere
Programme» einschaltet; dann gilt nur der Schlüssel, der dabei einmal angezeigt wird
(`Authorization: Bearer msk_…`). Gespeichert ist nur sein sha256. Ohne Fenster
(Server) entscheidet der Anmelde-Proxy wie für `/api/`. Einzelheiten in
[07_api.md](07_api.md#schnittstelle-für-andere-programme-v1-seit-2100). Prüfung:
T-SCHNITTSTELLE-1, T-SCHNITTSTELLE-2, T-SCHNITTSTELLE-3.

### FA-068 MCP für KI-Werkzeuge

Seit 3.0.0 (S11). `MASCHERA --mcp` (oder `python -m app.mcp_bruecke`) ist ein
MCP-Server über Standardein- und -ausgabe, der an das laufende MASCHERA über `/v1`
weiterreicht. Drei Werkzeuge: `mask_file`, `mask_text`, `unmask_to_file`. **Zum
Modell geht nur maskierter Text** (Entscheid 9.12.2026): das Wörterbuch bleibt im
Speicher der Brücke, Zurückwandeln schreibt in eine neue Datei, die der Anwender nennt,
und meldet nur, dass sie geschrieben wurde; eine bestehende Datei wird nie
überschrieben. Antwortet unter der Adresse ein anderes Programm, kommt eine Absage, und die
Brücke läuft weiter (seit 3.5.0). Prüfung: T-SCHNITTSTELLE-4, T-RANDFAELLE-7.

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
