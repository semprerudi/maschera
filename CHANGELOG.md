# Änderungen

## 3.5.1 (27.12.2026; enthält alles aus 3.1.1 und 3.5.0, die nicht separat erschienen)

- **Neues Sprachmodell `ch-v83`:** In Tabellen und knappen Notizen bleiben viel weniger Angaben offen,
  und Nachnamen wie «Winter» oder «Koch» werden besser von den gewöhnlichen Wörtern unterschieden.
  Zahlen und gewöhnliche Wörter werden seltener unnötig maskiert (EN-041). Trainiert erstmals auch
  mit Texten von Wikinews, in denen Namen, Firmen, Orte und Daten ersetzt sind.
- **Beschriftete Angaben** wie «Konfession: reformiert», «Âge: 45» oder eine Spalte «Alter» werden jetzt zuverlässig
  maskiert, in vier Sprachen, ebenso Personal-, Kunden- und Policennummern, Lohn, Benutzername und Ausweisart. Das Modell liess sie in Tabellen und Formularen oft stehen; betroffen ist auch 3.1.0
  (FA-088, `core/felder.py`, T-FELDER-1 bis T-FELDER-4).
- **Excel, PowerPoint und OpenDocument: Namen in Kommentaren und Links.** Stand ein Name nur in einem Kommentar, einer
  Fussnote, einer Link-Adresse, einer Bildbeschreibung, einer Auswahlliste, einem Diagramm oder einer Pivot-Tabelle, las MASCHERA ihn nicht, und
  er blieb in der maskierten Datei. Es kam nur der Hinweis, selbst nachzusehen. Jetzt stehen diese Stellen am Ende des Texts und werden maskiert.
  Betroffen ist auch 3.1.0 (FA-081, `core/dokumente/nebentexte.py`, T-DOKUMENTE-BUERO-36).
- **Langsames Netz:** Ist eine grosse Datei unterwegs, zeigt der Balken das Übertragen in Prozent, beim Hochladen und
  beim Abholen (FA-024, T-BROWSER-21). Vorher sah es aus, als rechne MASCHERA.
- **Tastatur:** Die Adressfelder in den Einstellungen und die Felder im Vokabular zeigen jetzt deutlich, wo man ist (T-BROWSER-4).
- **Eigene Regeln:** Auf einem ausgelasteten Rechner konnte MASCHERA eine harmlose Regel als «zu langsam» ablehnen.
  Ein Verdacht wird jetzt nachgemessen (`core/user_rules.py`, T-USER-RULES-10).
- **Bearbeitete Datei zurückwandeln:** Hat die KI eine ganze Word-, PowerPoint-, Excel-, OpenDocument- oder
  Textdatei bearbeitet, setzt der neue Knopf «Datei» unter der Antwort die echten Daten darin wieder ein und
  lädt sie herunter. Die schwarze Hinterlegung verschwindet, Beträge und Daten in Excel sind wieder Zahlen
  (FA-083, `POST /api/dokument-zurueck`, T-RUECKWEG-1 bis T-RUECKWEG-9, T-API-70, T-OBERFLAECHE-145, T-BROWSER-16).
- **Mehr Dateiarten:** RTF, HTML, XML, YAML, Kalender (ICS), Kontakte (VCF), Untertitel (SRT, VTT) und
  Bilder als WebP, AVIF und auf dem Mac HEIC (FA-009, T-TEXTARTEN-1 bis T-TEXTARTEN-7, T-BROWSER-17).
- **TIFF mit mehreren Seiten**, wie sie Scanner und Fax schreiben, werden ganz gelesen und kommen als geschwärztes
  PDF zurück. Bisher wies MASCHERA sie ab. Seltene TIFF mit 16 Bit je Farbe, die verschmiert gelesen wurden,
  weist MASCHERA jetzt mit einem Hinweis ab (FA-080, T-API-54).
- **Mehrere Dateien auf einmal:** Bis zu 30 Dateien werden zusammen als ein Text gelesen, und dieselbe Person hat
  überall denselben Platzhalter. Zurück kommen alle maskiert in einem ZIP, jede im eigenen Format, und bearbeitete
  Dateien lassen sich ebenso zusammen zurückwandeln. Bisher zählte wortlos nur die erste Datei (FA-084,
  T-OBERFLAECHE-146, T-OBERFLAECHE-147, T-BROWSER-17, T-BROWSER-19). Ein PDF mit Passwort darf dabei sein,
  MASCHERA fragt danach (T-BROWSER-20).
- **Textdateien maskiert im eigenen Format:** HTML, XML, JSON, CSV, YAML und weitere Textdateien lassen sich als
  Datei herunterladen, nicht nur als Text (FA-085, T-TEXTARTEN-8, T-API-71).
- **Vokabular mit Passwort:** Die gesicherte Vokabulardatei lässt sich mit einem Passwort verschlüsseln (AES-256-GCM),
  gerechnet im Browser. Ohne Passwort bleibt sie wie bisher lesbar, mit Rückfrage. Ältere Dateien lassen sich weiter
  einlesen, geschützte erst ab 3.5.0 (FA-025, EN-042, T-BEDIENUNG-3).
- **Hilfe:** Eine Übersicht zeigt, welche Datei wie maskiert zurückkommt, welche sich mit den echten Daten
  zurückwandeln lässt und was nicht geht (T-API-22). Neu steht dort auch, was die Texterkennung bei Scans und Fotos kann,
  wo Kommentare und Diagramme erscheinen, dass ein Archiv-PDF eines bleibt und dass ein abgerissener Download weitergeht.
- Anbindung für KI-Programme (MCP): Antwortet unter der Adresse ein anderes Programm als MASCHERA, kommt eine
  Meldung. Bisher beendete sich die Anbindung (T-RANDFAELLE-7).
- **Präparierte Dateien:** Eine Mail, Webseite oder Kontaktdatei konnte einen ausgefallenen Zeichensatz angeben, mit
  dem das Einlesen über eine Stunde rechnete. MASCHERA lässt nur noch übliche Zeichensätze gelten (T-RANDFAELLE-3).
  Betroffen ist auch 3.1.0. Ebenso rechnet die Rückgabe grosser OpenDocument-Tabellen jetzt schnell (T-RANDFAELLE-2).
- **Umlaute in JSON:** Viele Programme schreiben «Müller» in JSON als `M\u00fcller`. Solche Namen wurden nicht
  erkannt und blieben stehen. Jetzt werden sie lesbar und maskiert (T-TEXTARTEN-3).
- **Outlook-Nachrichten ohne reinen Text:** Steht der Text nur als HTML oder RTF in der `.msg`, liest ihn
  MASCHERA jetzt. Bisher kam nur ein Hinweis (T-TEXTARTEN-5).
- JSON, XML, YAML und INI: Feldnamen wie `"kundin"` oder `<arbeitgeber>` bleiben lesbar, nur ihre Werte werden
  maskiert (T-INFERENCE-Z38). Vorher war rund jeder siebte Feldname verdeckt.
- **Server:** gunicorn im Docker-Abbild und der Proxy in den Anleitungen brachen nach fünf Minuten ab, obwohl ein
  grosser Scan 14 Minuten rechnen darf. Beide warten jetzt 15 Minuten. Wer den Proxy selbst eingerichtet hat, setzt
  `OAUTH2_PROXY_UPSTREAM_TIMEOUT` auf `900s` (T-VERPACKUNG-50). Die Steuerschnittstelle von gunicorn ist abgeschaltet,
  sie schrieb bei jedem Start eine Fehlerzeile ins Protokoll.
- **Tastatur und Vorleseprogramme:** Jede Kachel hat eine Überschrift, und am Anfang der Seite bietet ein Link den Sprung ins
  Textfeld an. Gesperrte Hauptknöpfe sind besser lesbar (T-BEDIENUNG-4).
- **Sprachmodell laden:** Reisst die Verbindung beim ersten Start ab, lädt MASCHERA an derselben Stelle weiter. Bisher
  begann die Datei mit 1,2 GB von vorn, und die Meldung sprach von einer Datei, die sich nicht schreiben lässt
  (FA-063, T-MODELL-20).
- Eine gekürzte Vokabulardatei meldet sich als beschädigt, statt endlos nach dem Passwort zu fragen (T-BEDIENUNG-3).
- **Erkennung nicht mehr zufällig langsam:** Unter Linux und auf dem Server rechnete das Sprachmodell nach manchen
  Starts dauerhaft rund 50 % langsamer. Die Zahl der Rechenfäden steht jetzt fest (T-RECHENWERK-4).
- **Firmen im Klartext:** Spitäler und Kliniken bleiben trotzdem verdeckt, ebenso der Name in
  «Jean-Luc Rochat de Banque Cantonale SA» (T-INFERENCE-Z42).
- **«Rechnung von Muster Bau AG»** bekommt den Platzhalter einer Firma. Bisher galt die Firma als Heimatort, weil «AG» auch
  für Aargau steht. Umgekehrt sind «Aarau und Baden AG» jetzt zwei Heimatorte und bleiben verdeckt, auch wenn
  Firmen lesbar bleiben sollen (T-INFERENCE-Z43).
- **Beschriftungen** wie «Cassa malati», «Stato civile» oder «Medico curante» bleiben lesbar; verdeckt wird der Wert daneben (T-INFERENCE-Z43).
- **Dateiname:** Trägt eine maskierte Datei einen verdeckten Namen im Dateinamen, sagt es MASCHERA nach dem
  Herunterladen (FA-084, T-OBERFLAECHE-147).
- **Knappe Notizen:** «Lohn 6200 / ref. / verh. / 48 J.» wird auch ohne Doppelpunkt maskiert (T-FELDER-5).
- **Excel und OpenDocument-Tabellen:** Namen in Formeln und bedingten Formaten werden gelesen und maskiert
  (T-DOKUMENTE-BUERO-37).
- Grosse Kontaktdateien (VCF) lesen sich schnell; eine präparierte konnte das Einlesen aufhalten (T-TEXTARTEN-8).
- Eine Mail mit einer überlangen Kopfzeile und ein Text mit sehr langen Zeichenketten oder Zahlenreihen halten MASCHERA
  nicht mehr minutenlang auf (T-RANDFAELLE-10, T-RANDFAELLE-11).
- Anbindung für KI-Programme (MCP): Ohne `MASCHERA_MCP_ORDNER` weist sie beim Start darauf hin, dass jeder nicht
  versteckte Ordner offen steht.
- Lizenz und Impressum nennen Wikinews als Quelle von Übungstexten (CC BY 2.5 und 4.0).
- Handys unter 350 Pixel Breite: «Mit KI weiterarbeiten» ragt nicht mehr aus der Kopfzeile (T-BROWSER-18).
- Für Vorleseprogramme: Die bewegte Skizze in der Hilfe hat einen Namen, und Symbolknöpfe behalten ihren, während
  der Mauszeiger darauf steht (T-BEDIENUNG-2).
- Rechtsklick im maskierten Text: Die Eingabetaste nimmt den gesuchten Eintrag auch, wenn er zusätzlich unter
  «Häufig» steht. Bisher tat sie dann nichts (T-BEDIENUNG-1).
- Untertitel: Die Zeitmarken bleiben stehen, nur der gesprochene Text wird maskiert (T-INFERENCE-Z37).
- **Adressen mit der Hausnummer voran:** «12, rue du Lac», «8 bis, avenue de la Gare» und «12 High Street» werden
  ganz verdeckt. Bisher blieb die Nummer oft stehen, manchmal die ganze Strasse. Ebenso «Bahnhofstr. Nr. 8», «16/3»
  und «12-14» (T-INFERENCE-Z36). In 1820 erfundenen Adressen blieb in 7 statt 400 etwas lesbar.
- «Skype: renate.zumsteg» und «Instagram reto_92» werden auch mitten im Satz maskiert (T-PATTERNS-19).
- **Mengen bleiben lesbar:** «Kilometerstand 49889», «Rückstellung 23922» oder «2500 Besucher» gelten nicht
  mehr als Aktennummer oder Postleitzahl (T-INFERENCE-Z35, T-PATTERNS-14). In 774 gewöhnlichen Zahlen in
  Sätzen wurden 6 statt 21 unnötig verdeckt, ohne eine neue offene Stelle.
- **Hilfe, Impressum, Versionshinweise und «Fehler melden» mit der Tastatur:** Sie bekommen beim Öffnen den
  Fokus, Tab bleibt darin, Escape schliesst sie, und danach geht es beim Menüknopf weiter (T-BROWSER-15).
- **Tippflächen und Kontrast:** Die kleinen Schalter in den Einstellungen lassen sich leichter treffen, der
  Knopf «Maskieren» ist im dunklen Design auch ohne Sprachmodell gut lesbar.
- **Vergleich mit anderen Werkzeugen neu gemessen:** Wikipedia 0.4 statt 0.8 %, Alltagsdokumente 0 statt 0.5 %.
- **Kleinere Pakete:** Das Modell in den Paketen ist rund 390 MB kleiner und rechnet dasselbe
  (T-MODELL-19, T-VERPACKUNG-33).
- PDF/A: Ein Archiv-PDF bleibt nach dem Schwärzen eines (Stufe B, PDF/A-1 bis PDF/A-3). Vorher fehlten
  danach der Vermerk, das Farbprofil und die eingebettete Schrift der Platzhalter. Aus den Metadaten und
  dem Farbprofil kommt dabei kein Text mit (T-PDF-ARCHIV-1 bis T-PDF-ARCHIV-3).
- Prüfwerkzeuge angehoben: ruff 0.17.8, playwright 1.66.1 (braucht `pyee` nicht mehr), types-PyYAML. In den Paketen ändert sich nichts.
- Wochenprüfung vom 26.12.2026: Eine Lücke in onnxruntime beim Laden fremder Modelle ist geprüft und für MASCHERA
  nicht ausnutzbar (`specs/13_sicherheit.md`), die Untergrenze für transformers im Export liegt über zwei
  weiteren Lücken, und zwei Prüfungen schlagen auf GitHub nicht mehr zufällig fehl.
- Grafikkarte: Ist eine da, prüft MASCHERA beim Start, ob sie dasselbe rechnet und schneller ist,
  und nutzt sie dann. Sonst rechnet wie bisher der Prozessor (`core/rechenwerk.py`,
  T-RECHENWERK-1 bis T-RECHENWERK-3). Die Pakete bringen die passende Fassung noch nicht mit.
- PDF mit Passwort: MASCHERA fragt danach und öffnet die Datei selbst. Bisher musste man sie zuerst
  ohne Passwort speichern. Gespeichert wird weder das Passwort noch die geöffnete Fassung
  (`POST /api/entsperren`, T-API-69, T-SCAN-PDF-25, T-OBERFLAECHE-144, T-BROWSER-14).
- Kurze Aktennummern ohne Etikett («Schaden Thun 40718») werden öfter maskiert: Die Schwelle von `CASE_ID`
  liegt neu bei 0.30 statt 0.50.
- Rückfragen: Auf dem Handy ist jetzt die ganze Frage fett, nicht nur die erste Bildschirmzeile, und
  unter einem Eingabefeld klafft kein Loch mehr (T-BROWSER-14).
- Tabellen: Eine Telefonnummer oder ein Autokennzeichen reicht nie mehr über zwei Spalten, und
  keines beginnt mitten in einer Zahl. «Oberried FR» neben «120» galt als Autonummer
  (T-PATTERNS-18).
- **PDF mit Links:** In einem PDF mit Gliederung, wie Word es erzeugt, blieb das Ziel eines Links in
  der geschwärzten Datei stehen, zum Beispiel eine E-Mail-Adresse. Zu sehen war sie nicht, aber mit
  einem PDF-Werkzeug zu lesen. MASCHERA meldete dabei einen möglichen Rest. Jetzt wird jeder Link
  geleert (T-SCAN-PDF-26). Betroffen ist 3.1.0.
- **OpenDocument-Folien mit Tabellen:** LibreOffice legt zu jeder Tabelle auf einer Folie ein
  Vorschaubild ab, das ihren ganzen Text enthält. Es blieb unverändert in der maskierten Datei, mit
  einer Meldung. Jetzt fällt es weg, LibreOffice zeichnet die Tabelle selbst (T-DOKUMENTE-BUERO-34).
- **PowerPoint:** Die QuickInfo eines Links (Text beim Zeigen mit der Maus) blieb stehen, wenn auch der
  verlinkte Text maskiert wurde (T-DOKUMENTE-BUERO-35).
- **Word:** Namen vor und nach einem Ausrichtungstabulator, in verschobenem Text und neben einer
  Lautschrift klebten zusammen und wurden nur gemeldet, nicht ersetzt (T-DOKUMENTE-BUERO-35).
- **Nummern mit Tippfehler:** Eine AHV-Nummer, UID, IBAN, QR-Referenz oder Kartennummer in der üblichen
  Schreibweise wird auch mit einer falschen Ziffer maskiert. Vorher blieb sie ohne Etikett davor ganz
  stehen, zum Beispiel in einer Tabellenspalte (T-PATTERNS-2A).
- **Gesperrte Schrift:** Namen wie «Z u m s t e g», etwa in Briefköpfen, werden erkannt. Vorher blieb
  je nach Schreibweise ein Teil offen: in 160 erfundenen Briefköpfen 61 Namen, jetzt keiner
  (T-INFERENCE-Z34).
- **Einstellungen:** Die Felder der KI-Dienste und der eigenen Regeln haben Namen für Bildschirmleser, und
  «Name» steht auch auf Französisch und Italienisch in der richtigen Sprache.
- **Gescannte Tabellen:** In einer Tabelle mit Linien las die Texterkennung fast nichts, in den Proben 0 bis
  1 von 200 Einträgen, und meldete es nicht. Die Linien werden jetzt vor dem Lesen aus der Kopie entfernt:
  200 von 200, auch in Bildern auf einer Textseite (T-SCAN-TABELLEN-2).
- **Gescannte Formulare:** Werte auf gepunkteten oder gestrichelten Linien wurden verstümmelt gelesen
  («.ZumMStegiii» statt «Zumsteg») und darum nicht erkannt. Auch diese Linien fallen vor dem Lesen weg
  (T-SCAN-TABELLEN-2).
- **Formulare mit einem Kästchen je Buchstabe:** AHV-Nummern, Daten und Namen in solchen Feldern zerfielen
  beim Lesen in einzelne, oft falsche Zeichen und blieben unbemerkt stehen. MASCHERA rückt die Buchstaben
  für das Lesen zusammen und schwärzt danach die ganzen Kästchen (T-SCAN-PDF-29).
- **Plakate und Logos:** Kleine, verstreute Schrift neben einem Text, etwa eine Sponsorenreihe oder weisse
  Schrift in einem farbigen Feld, wurde übergangen. Ein zweiter Durchgang liest solche Stellen nach
  (T-SCAN-TABELLEN-2).
- **Schiefe Scans und Fotos:** werden in jedem Winkel gelesen und geschwärzt, vorher nur bis etwa
  12 Grad (T-SCAN-TABELLEN-1). Pläne mit Schraffuren liest MASCHERA jetzt auch dann, wenn die Striche wie
  schiefe Zeilen aussehen.
- **E-Mails:** Umlaute in Mails, die ihren Zeichensatz falsch angeben, werden richtig gelesen
  («Zoë» statt «ZoÃ«», T-MAIL-16).
- **OpenDocument-Texte:** Das Feld «Titel» (Einfügen, Feldbefehl) wurde nicht gelesen, ein Name darin
  blieb unerkannt. Stand ein Name in den Feldern «Titel» oder «Autor» oder im Alternativtext eines
  Textrahmens, brach das Maskieren ab. Und eine Postleitzahl wie 2026 galt im Zeitstempel eines Kommentars als stehen geblieben
  (T-DOKUMENTE-BUERO-34).

- Die Testumgebung sagt selbst, dass sie Test ist (`MASCHERA_TESTSTUFE`): Nach einem Release
  behält sie die gelbe Kopfzeile und «Fehler melden». Bisher hing beides an `-test` in der
  Fassung (T-API-59). Für alle anderen ändert sich nichts.
- PDF: Am Zeilenende getrennte Wörter («Zusam-» / «menhang») werden wieder ganz, bevor die
  Erkennung läuft. In Zeitungsspalten galten die Bruchstücke oft als Namen, und ein getrennter
  Name hätte halb lesbar bleiben können. Doppelnamen («Meier-» / «Müller»), Ergänzungsstriche
  («Kinder-» / «und Jugendheim») und Adressen behalten ihren Strich. Der Balken deckt beide
  Zeilen, die Nachlese sucht auch über den Umbruch (T-SCAN-PDF-22).
- PDF mit vielen Bildern entstehen schneller: Die Schlusskontrolle liest jedes Bild einmal statt
  auf jeder Seite neu, mehrere zugleich und keine Lage doppelt. Zwei Seiten mit Zierlinien
  brauchten auf demselben Rechner 25 Sekunden, jetzt 15. Kein Bild fällt weg: Auch in Streifen
  von 6 Bildpunkten Höhe liest die Texterkennung Namen (T-SCAN-PDF-23).
- PDF-Seiten mit Text und Bildern: Die Texterkennung liest nur noch die Flächen, auf denen ein Bild oder eine
  Zeichnung steht. PyMuPDF las bisher die ganze Seite, und die Schlusskontrolle tat es noch zweimal. Ein
  Zeitungsartikel mit zwei Bildern brauchte auf demselben Rechner 2,8 Sekunden zum Einlesen und 7,8 für die Datei,
  jetzt 1,2 und 2,6. Auf 120 erfundenen Seiten wurde gleich viel erkannt (`bildflaechen.py`, T-SCAN-PDF-30).
- **Lange Tabellen** (Excel, CSV, Tabellen in Word) sind rund ein Fünftel schneller maskiert: Das Modell liest sie
  zeilenweise am Stück statt mit fester Überlappung (FA-015, T-INFERENCE-Z41).
- **Fotos in Dokumenten** werden schneller gelesen: Körnung wird nicht mehr in einer zweiten Sprache und in falscher
  Lage noch einmal ganz gelesen. Ein Name oder eine Nummer im Foto hält den Text weiterhin fest; bei vielen Schnipseln
  liest MASCHERA solche Stellen einzeln noch einmal, zufällige Buchstabenfolgen fallen dabei weg (T-SCAN-PDF-31).
- Bricht eine Nummer oder ein Name am Zeilenende um, hat die Stelle denselben Platzhalter wie die übrigen
  (`[PHONE_1a]` statt `[PHONE_2]`), und in anderen Dateien kommt kein Umbruch zurück (T-INFERENCE-Z40).
- **Grosse gemischte Dateien** laufen vor jeder Teststufe und jedem Release ganz durch den Dienst, klein bei jeder
  Änderung (NFA-007, T-MISCHDATEIEN-1).
- **Weniger unnötig maskiert:** Aus Fotos gelesene Buchstabenschnipsel kommen nicht mehr in den Text (T-SCAN-PDF-31).
  Und nach einem Wort wie «Odermatt-Knie» bleibt das gewöhnliche «Knie» im übrigen Text lesbar (T-INFERENCE-Z39).
- Eine Datei, die MASCHERA nicht liest (ein Video), oder eine zu grosse weist schon der Browser
  ab, statt sie zuerst hochzuladen (T-BROWSER-13). `GET /api/zustand` nennt dafür `formate` und
  `formate_alt`.
- Handy: Willkommen und Bedienung lassen sich mit dem Finger blättern. Die Vergleichstabelle
  trennt keine Wörter mehr und bricht nach dem Komma um. Das Meldeformular der Testumgebung
  passt ohne Rollen auf den Schirm (T-BROWSER-13).
- Plakate und Programme: «5. – 8. MÄRZ 26», «7.MÄRZ» und «DO — 5. März» sind jetzt ganze Daten,
  und in «9 - 16 Uhr» bleibt die 9 nicht mehr stehen (T-PATTERNS-17). Bisher las das Modell
  Stücke davon als Strasse und liess andere lesbar.
- Geschwärzte PDF: Ein Platzhalter bleibt immer in seinem Balken, auch wenn dieser schmal ist, und
  zwei liegen nie aufeinander (T-SCAN-PDF-24). Die Schlusskontrolle meldet keinen Rest mehr,
  wenn ein Wert nur als Hälfte eines getrennten Wortes vorkommt («Ein-» / «kaufen»), und keinen für
  ein einzelnes Zeichen, das die Texterkennung in einem Bild zu sehen glaubt (T-SCAN-PDF-22).
- Lange Texte und grosse Tabellen: Das Maskieren wuchs mit dem Quadrat der Länge. Eine
  Excel-Tabelle mit 3000 Zeilen brauchte auf demselben Rechner 82 Sekunden, jetzt 8; ein Word
  mit 147 000 Zeichen 16 Sekunden, jetzt 4. Gefunden wird genau dasselbe (T-INFERENCE-Z33).
- Grosse Dateien entstehen viel schneller, mit demselben Ergebnis: ein PDF mit 99 Textseiten in
  4 statt 155 Sekunden, ein Word mit 410 000 Zeichen in 0,7 statt 10, eine PowerPoint mit 100
  Folien in 0,8 statt 3. Statt je Wert den ganzen Text abzusuchen, geht ein Lauf über alle
  Werte (`core/wortsuche.py`, T-MASKING-9).
- Excel mit 10 000 Zeilen lässt sich als Datei erzeugen. Bisher brach es mit «zu gross» ab, weil
  das Wörterbuch über 500 KB hatte (T-API-68). Die Schlusskontrolle hält Zellnummern und die
  Nummer eines Platzhalters («5» in `[FULLNAME_5]`) nicht mehr für Werte
  (T-DOKUMENTE-BUERO-33).
- OpenDocument-Tabellen (`.ods`) mit 10 000 Zeilen entstehen in 10 Sekunden. Bisher waren sie nach
  zwei Minuten nicht fertig (T-DOKUMENTE-BUERO-33).
- Geschwärzte PDF: Beim Herauskopieren steht der Platzhalter des Vornamens wieder vor dem des
  Nachnamens (T-SCAN-PDF-25).
- `train.py`: `--lehrer-frei-tags` nimmt auch `O` an; dann schweigt der Lehrer in den
  genannten Vorlagen auch dort, wo nichts zu maskieren ist. Neue Zusatzvorlagen mit erfundenen
  Zeitungstexten; sie flossen in `ch-v83` ein.

## 3.1.0 (23.12.2026)

- Der Windows-Installer ist wieder signiert (Certum). In 3.0.0 rechnete das Anmeldeskript
  den Code falsch, und Certum lehnte ab; jetzt rechnet `tools/paket/totp.ps1` und prüft sich
  vor jeder Anmeldung gegen die Normwerte (T-RELEASE-50). Der Signierschritt bekommt auch die
  Lizenzliste der Fremdbibliotheken, die der Installer braucht.
- Mail: Eine Nachricht aus lauter offenen HTML-Kommentaren konnte den Server minutenlang
  aufhalten (CodeQL py/redos). Die Erkennung läuft jetzt linear (test_mail ZY).
- Geschwärzte PDF: Eine Haftnotiz blieb über ihr Popup in der Datei, wenn auf derselben
  Seite Text über den Rand ragte; Fotos ohne Text behielten EXIF und Kommentar; Ebenen
  behielten ihren Namen. Alle drei fallen jetzt weg, und die Nachlese meldet jede dieser
  Stellen (T-API-61). Ein Bild bekommt für die Nachlese jeden Wert des Wörterbuchs (T-API-62).
- Erkennung, wichtig für alle, die Firmen im Klartext lassen: Hielt das Modell einen Namen für
  eine Firma, blieb er lesbar. Jetzt zählt auch, wie nahe «Person» lag. Auf 56 von Hand
  markierten Texten bleiben 4 statt 15 von 308 Namen offen; dafür werden etwas mehr Firmen
  mitmaskiert (T-INFERENCE-Z26).
- Bleiben Firmen im Klartext, blieb auch mancher Ort lesbar: «Frau Brunner lebt in Aarau,
  E-Mail …» las das Modell als eine Firma. Der Ort wird jetzt abgetrennt und maskiert, auch hinter
  einer Firma («Helvetia Treuhand AG in Bern»). Auf 56 von
  Hand markierten Texten bleiben 7 statt 23 von 221 Orten offen (T-INFERENCE-Z31).
- Bleiben Firmen im Klartext, wird eine Person vor ihrer Firma jetzt abgetrennt («Sandro
  Bernasconi bei Muster Treuhand AG»), ebenso ein Name nach einem Titel in Grossbuchstaben
  («DR. MED. …»). Eine Foliennummer gilt nicht mehr als Firma (T-INFERENCE-Z26).
- Französisch: Der Platzhalter heisst überall «marqueur», nicht mehr an acht Stellen
  «espace réservé» oder «substitut».
- Beim ersten Start beginnt MASCHERA in der Sprache des Geräts (de, fr, it, en) statt
  immer auf Deutsch. Eine gewählte Sprache bleibt (T-BROWSER-9).
- Besser lesbar: Sprachwahl, Schritte und leeres Vokabular haben genug Kontrast, und die
  Punkte im Willkommensschirm lassen sich auf dem Handy leichter treffen.
- In der Anleitung stand unter dem offenen Reiter bei manchen Bildschirmgrössen eine feine
  Linie. Sie ist weg, wie schon in der App.
- Ein halbes Emoji im Text (ein Programm hat mitten im Zeichen abgeschnitten) ergab
  «Unerwarteter Fehler», und nichts wurde maskiert. Jetzt läuft der Text durch (T-API-65).
- Scans und Fotos: Seiten, die quer oder auf dem Kopf liegen, schief eingezogen sind, im
  Schatten fotografiert oder blass gedruckt sind, werden gelesen und geschwärzt. Bis 3.0.0
  fand die Texterkennung auf gedrehten Seiten keinen einzigen Wert. An 60 selbst gestörten
  Briefseiten in vier Sprachen liest sie jetzt 535 von 540 Angaben richtig, vorher 383. Die
  Balken folgen der Schrift, auch schräg, und der Platzhalter dreht mit (T-SCAN-LAGEN-1).
- Scans auf Französisch und Italienisch: Akzente stimmen («Hélène», «Libertà»).
- Nachkontrolle: Auf blassen Seiten las sie neben den schwarzen Balken nichts mehr und hätte
  einen übersehenen Wert nicht gemeldet. Jetzt liest sie auch dort.
- Erkennung: Ein unsichtbares Zeichen in einem Wert (weiches Trennzeichen aus Word,
  Richtungszeichen um eine kopierte Telefonnummer) trennte ihn, und AHV-Nummer, IBAN,
  Telefon oder Adresse blieben ganz stehen. Diese Zeichen fallen jetzt vor der Erkennung weg,
  in Text, Word, Excel, PowerPoint, OpenDocument und PDF (T-VARIANTEN-1B).
- Office-Dateien: Ein Name als Kennung (`Rudolf_Zumsteg` als Textmarke oder Namensbereich)
  wird ersetzt, Seriendruck-Angaben fallen weg, unbekannte Teile werden gemeldet
  (T-DOKUMENTE-BUERO-26).
- Geschwärzte PDF: Ein Name im Alternativtext eines Bildes, in einem benannten Ziel, einer
  Seitenbeschriftung, einem Formularrest oder den Daten des schreibenden Programms blieb
  ohne Warnung in der Datei. Behalten wird jetzt nur, was die Anzeige braucht, und die
  Nachlese liest jedes Textobjekt (T-API-64). Die Gliederung für Vorlesehilfen (Überschriften,
  Absätze, Listen, Tabellen) bleibt, ohne Texte und ohne eigene Namen (T-SCAN-PDF-18).
- «Verlässt Ihr Gerät» steht als Tooltip am Sendeknopf statt als eigene Zeile darüber; der
  Abstand zum Hauptknopf ist überall gleich (T-GROESSEN-1). Keine feine Linie mehr unter dem
  offenen Reiter (T-GROESSEN-2).
- Office-Dateien: XML-Kommentare fallen weg und werden nachgelesen; ein Name in
  Prozent-Schreibweise in einem Link (`Hans%20Muster`) wird ersetzt; die Vorlage einer
  Word-Datei heisst nur noch «Vorlage»; eine AHV- oder Telefonnummer am Stück wird auch in
  Attributen ersetzt; in Excel auch die Formeln der Gültigkeitsprüfung und der bedingten
  Formatierung (T-DOKUMENTE-BUERO-23).
- Erkennung mit Organisationen im Klartext: Ein Name, den das Dokument anderswo als Person
  kennt, wird auch mitten in einem Organisationstreffer maskiert; «Mmes» und «Mlles» zählen
  als Anrede (T-INFERENCE-Z13). Messung unverändert.
- MCP: `unmask_to_file` schreibt nur `.txt`, `.md`, `.csv` und `.json`, nie versteckt und
  nie in einen Autostart-Ordner (T-SCHNITTSTELLE-4).
- Paketgrössen überall richtig (Flatpak 0,2 GB, Windows 1,3 GB, macOS Apple-Chip 1,2 GB),
  geprüft für alle fünf Pakete auch auf der Release-Seite und der Webseite (T-SPECS-16).
  Datenblätter und publiccode.yml nachgeführt; der Bau prüft, wer Inno Setup signiert hat.
- Rückmeldungen vom Testserver: «Word direkt» ging nicht, wenn eine Tabellenzelle mit
  Leerzeichen begann oder endete (T-API-63). In Excel fällt die Lautschrift weg, an der ein
  Name sonst stehen blieb (T-DOKUMENTE-BUERO-24). Der Hinweis, Dokumenteigenschaften seien
  nicht gelesen, entfällt: sie werden in jedem Format geleert (T-DOKUMENTE-BUERO-25).
- Der Dialog nach dem Herunterladen ist kürzer und in normaler Schrift; die Stellen stehen
  zum Aufklappen darunter, mit Namen wie «Tabellenblatt 1» statt Dateipfaden.
- Nebeneinander enden die drei Karten auf derselben Höhe und die Knöpfe stehen auf einer
  Linie; mehr Luft um «Neu» und die Schritte; die offene Lasche hat keine Nase mehr am
  Kartenrand (T-GROESSEN-2). Die Webseite nennt auch Bilder als lesbares Format.
- Während eine Datei entsteht, ist der Rest der Seite gesperrt; nur «Abbrechen» bleibt
  bedienbar (T-GROESSEN-3).
- Nach dem Einlesen einer Datei steht statt mehrerer Hinweiskästen ein einziger mit einem Satz;
  die einzelnen Hinweise klappen unter «Details» auf.
- Erkennung: «z.H. Frau T. Meier» und dasselbe auf Französisch, Italienisch und Englisch
  wird als Person erkannt, nicht als Firma; «Frau» in der Anrede bleibt lesbar
  (T-INFERENCE-Z24). Gemessen: keine neuen Lecks.
- Erkennung: Eine Initiale vor einem Namen wird mitmaskiert, wenn eine Anrede davor steht
  («Mme T. Rochat»), auch wenn das Modell nur den Nachnamen findet (T-INFERENCE-Z25).
- Word-Dateien: Eine maskierte Datei liess sich in Word nicht mehr öffnen, wenn ein Wert wie
  «CH», «IT» oder ein Datum auch in den technischen Angaben der Datei stand (Sprache `de-CH`,
  Datum einer Änderung), wenn ein Link maskiert wurde oder ein Feldname zu lang geriet. Ohne
  Platzhalter hiessen zudem alle Einträge einer Auswahlliste gleich. Technische Angaben bleiben
  jetzt unverändert, Links sind gültige Adressen, Namen eindeutig (T-DOKUMENTE-DOCX-20). Das
  versteckte Datum eines Datumsfelds fällt weg.
- Word-Dateien mit nachverfolgten Formatänderungen: Wurde im geänderten Text ein Wert ersetzt,
  blieb der Name des Bearbeiters unsichtbar in der Datei stehen, ohne Warnung. Er fällt jetzt
  weg (T-DOKUMENTE-DOCX-20).
- Excel, PowerPoint und OpenDocument, dieselbe Klasse wie bei Word: Ein Wert wie die
  Hausnummer «12», «CH» oder «A1» wurde auch in Zellbezügen (`$A$12`), Zahlenformaten
  (`[$-de-CH]`), Druckbereichen und Diagrammzahlen ersetzt; Tabellenköpfe passten nicht mehr
  zur Kopfzelle, Kopfzeilen und Hinweistitel wurden zu lang. Alles davon ergibt eine defekte
  Datei. Neu in `core/dokumente/formel.py`. Eine Formel, die einen Wert ausserhalb einer
  Zeichenkette nennt, wird zu `#REF!` oder fällt weg. In OpenDocument blieb zudem das Datum eines
  Felds im Attribut stehen; Zahlen und Daten im Pivot-Zwischenspeicher bleiben und werden
  gemeldet (T-DOKUMENTE-BUERO-27).
- Word-Dateien mit Bildern oder alten Formen: Eine lange Bildnummer (ab neun Ziffern) galt als
  Ausweis- oder AHV-Nummer und wurde durch einen Platzhalter ersetzt; dasselbe geschah zufällig
  in der kodierten Kopie einer Form (`o:gfxdata`). Beides macht die Datei für Word unlesbar.
  Laufnummern bleiben jetzt stehen, die Kopie fällt weg, auch in PowerPoint und Excel
  (T-DOKUMENTE-DOCX-20).
- Word-Dateien mit Inhaltsverzeichnis: Die unsichtbaren Sprungmarken von Word
  (`_Toc233380547`) galten als Datum, füllten das Vokabular und wurden in der Datei durch
  Platzhalter ersetzt, die Word dort nicht annimmt. Sie bleiben jetzt unberührt; ein Name in
  einer eigenen Textmarke wird ohne Klammern ersetzt (T-DOKUMENTE-DOCX-20).
- Erkennung: Dieselbe Person hat im ganzen Text denselben Platzhalter. Bisher konnte «Markus
  Muster» im Briefkopf andere Platzhalter haben als unter dem Gruss, und «Frau T. Meier» und
  «Frau Meier» galten als zwei Personen (T-INFERENCE-Z27). Gemessen: kein Zeichen weniger
  maskiert.
- Hilfe, Abschnitt 01: eine bewegte Skizze zeigt, wie ein Text durch MASCHERA läuft und was
  auf dem Gerät bleibt; sie lässt sich anhalten (T-APP-26). Sie steht auch im README.
- Dateien: Ein Name im Text eines SVG-Bilds (etwa ein Logo in PowerPoint) wird ersetzt, nicht
  mehr nur gemeldet (T-DOKUMENTE-BUERO-22).
- Bildschirmleser: Jedes Wertfeld im Vokabular sagt, zu welchem Platzhalter es gehört.
- Sicherheit: Der Leseprozess nimmt nur feste Lesearten an, auch auf der aufrufenden Seite
  (T-SCAN-PDF-14).
- Maskierte Word-Dateien entstehen deutlich schneller: Ein Protokoll mit 138 Werten brauchte
  beim Schreiben 11,4 Sekunden, jetzt 1,8 (gleicher Rechner). Die Suchmuster werden einmal
  gebaut statt für jede Angabe der Datei neu; das Ergebnis ist dasselbe (T-DOKUMENTE-BUERO-28).
- Der Balken beim Erstellen einer Datei zeigt für jedes Format den gemessenen Stand, darunter
  den Schritt, bei PDF mit der Seite («Werte werden geschwärzt · Seite 12 von 60»). Statt
  einer geschätzten Restzeit läuft dort die verstrichene Zeit mit (T-OBERFLAECHE-36).
- Word, Excel und PowerPoint: Daten anderer Programme in der Datei (`customXml`) fallen ganz
  weg. Bisher blieb eine leere Hülle, und ein Zusatzprogramm in Word meldete beim Öffnen, die
  Metadaten seien ungültig (T-DOKUMENTE-BUERO-29).
- Ein Link mit `%20` bekommt auch ohne Tags eine gültige Adresse (T-DOKUMENTE-BUERO-27).
- Dateien mit Bildern entstehen viel schneller: Jedes Bild wird einmal gelesen statt drei- bis
  viermal, bis zu vier Bilder gleichzeitig, und ein Bildschirmfoto zuerst aufrecht. Ein
  Word-Testdokument mit fünf Bildern brauchte 39 Sekunden, jetzt 6, mit demselben Ergebnis
  (T-DOKUMENTE-BUERO-30).
- Gescannte PDF und Bilder: Bis zu vier Seiten werden gleichzeitig gelesen, und beim Schwärzen
  geht jede Seite einmal weniger durch die Texterkennung. Acht gescannte Seiten brauchten auf
  dem Testserver 189 Sekunden zum Schwärzen, jetzt 44, zum Einlesen 36, jetzt 12, mit demselben
  Ergebnis (T-SCAN-LAGEN-2).
- PDF: Ein quer oder kopfstehend eingefügtes Bild (etwa ein Ausweis in einem Brief) wird gelesen
  und geschwärzt; bisher blieb ein Name darin unerkannt (T-SCAN-LAGEN-3).
- PDF: Auf Seiten mit Drehvermerk (oft Querformat) und einem Bild sassen die schwarzen Balken an
  der falschen Stelle. Die Nachkontrolle meldete es; jetzt sitzen sie richtig (T-SCAN-LAGEN-3).
- Ein Alter in Klammern direkt hinter einem Namen («Deniz (7)») wird immer maskiert
  (T-INFERENCE-Z28).
- Gegenprüfung vom 22.12.2026, Dokumente: Ein kleines Bild mit nur einem Namen wird viel öfter
  auch quer oder auf dem Kopf gelesen (T-SCAN-LAGEN-4). In geschwärzten PDF bleiben keine Namen
  mehr in den Angaben zur Gliederung, zur Sprache und zu den Ebenen (T-SCAN-PDF-20). Unbekannte
  Teile in Word, Excel, PowerPoint und OpenDocument werden beim Einlesen gemeldet und nach dem
  Maskieren durchsucht (T-DOKUMENTE-BUERO-32).
- Gegenprüfung vom 22.12.2026, Erkennung: Ein Name, bei dem das Modell zwischen zwei Arten
  schwankt, wird maskiert statt verworfen; ein Vorname direkt vor dem Nachnamen gilt nicht mehr
  als Firma; die Ausweiskategorie wird auch in einer Tabellenzelle erkannt (T-INFERENCE-Z30).
- Dateien bis 80 MB statt 25 MB. Gescannte PDF ab etwa 22 Seiten wurden bisher auch darunter
  abgewiesen («ausgepackt grösser als 256 MB»); jetzt gehen sie durch (T-API-67). Wer einen eigenen
  Proxy davor hat, hebt dessen Grenze auf 100 MB.
- Versteckte Angaben eines PDF: Einstellungen, Ebenen und Gliederung behalten nur noch, was
  ausdrücklich erlaubt ist, und entfernte Einträge verschwinden samt Schlüssel. Kurze Namen («Hans»)
  meldet die Nachlese jetzt auch dort (T-SCAN-PDF-20).
- Bleiben Firmen im Klartext, werden Personen zwischen zwei Firmen («Banque Romande SA, et Mme Claire
  Rochat chez Migros SA») einzeln verdeckt: in 120 neuen Sätzen mit 240 Namen bleibt keiner offen, auch bei «Beat Lüthi und Muster Bau GmbH» (T-INFERENCE-Z32).
- Grosse Scans wurden gelesen, aber manchmal nicht geschwärzt («PDF mit Brotli-Kompression
  abgelehnt»): Die gesperrte Zeichenfolge kam zufällig in den Bilddaten vor, je grösser die Datei,
  desto öfter. Jetzt werden die Bilddaten erhalten, ohne dass die Sperre schwächer wird. Probe mit 76 MB und 37 Seiten:
  gelesen in 20, geschwärzt in 54 Sekunden (T-SCAN-PDF-21).
- Gegenprüfung vom 22.12.2026, Bedienung: Was lesbar hinausgeht, steht auch nach dem Neuladen über
  dem Sendeknopf, und die gewählte Sprache bleibt (T-BROWSER-10). Ctrl+Enter maskiert und setzt
  Werte ein, eine entfernte Maske lässt sich mit «Rückgängig» zurückholen, auch im Vokabular auf dem Handy, und der erste Start zeigt
  vier statt acht Seiten (T-OBERFLAECHE-143).
- «Abbrechen» beendet die Arbeit auch auf dem Server. Bisher las ein abgebrochener Scan dort
  weiter. Auf einem gemeinsamen Server zeigt der Balken nur noch die eigene Arbeit
  (T-API-66, T-BROWSER-11).
- MCP: `mask_file` liest nichts aus versteckten Ordnern; `MASCHERA_MCP_ORDNER` grenzt Lesen und
  Schreiben auf eigene Ordner ein (T-SCHNITTSTELLE-4). Dateien über 80 MB werden nicht erst gelesen. Konfiguration und Tokenizer des Modells
  werden vor dem Laden geprüft, nicht mehr daneben.
- PDF: Ein kleines PDF, dessen Bild sich zu Hunderten Megabyte auspackt, wird abgewiesen, bevor es
  Speicher braucht (T-API-67). Die Servervorlagen erlauben jetzt 6 statt 3 oder 4 GB
  Arbeitsspeicher: Ein Scan von 76 MB braucht samt Modell 5 GB.
- Anleitungen: Wer MASCHERA für alle Konten verteilt, entfernt eine selbst installierte Fassung
  zuerst; der Befehl steht in `tools/paket/WINDOWS.md`. Dort und in `docs/SERVER_SETUP.md` steht auch,
  wie die IT von neuen Fassungen erfährt. Herkunft der Schriften und Sprachdaten mit Fassung und
  Prüfsumme, veraltete Zahlen in README und Datenblättern berichtigt (T-SPECS-16).
- Innen aufgeräumt, ohne Wirkung auf das Ergebnis: `core/inference.py` ist in vier Dateien geteilt,
  und alle Wörter der Nachbearbeitung kommen aus dem Länderpaket, auch bei einem zweiten im selben
  Prozess (T-PACK-4). Geprüft an 6260 Texten: jeder Treffer gleich.
- Neues Sprachmodell `ch-v74b`: Namen neben einer Firma, in Grossbuchstaben oder mit dem Nachnamen
  zuerst und kleine Orte bleiben viel seltener stehen. Übungstexte 16 statt 28 Lecks, zusammen mit den neuen Regeln, die neun
  echten Prüfdokumente weiter ohne Leck (EN-040).
- Ausweiskategorie nach einem Formularetikett («Ausweiskategorie: B», «Permit type: L») in vier
  Sprachen; eine Webadresse wird nie mehr nur in Teilen maskiert (T-INFERENCE-Z29).
- Word ohne Tags: Stand hinter einem maskierten Wert im selben Textlauf noch etwas (ein
  Tabulator, der Rest der Zeile), war es schwarz auf schwarz. Es bleibt jetzt lesbar
  (T-DOKUMENTE-BUERO-31).
- Bleiben Arten wie Firmen im Klartext, stehen sie über dem Sendeknopf, mit der Bitte,
  nach Namen zu sehen. Auf Geräten ohne Maus steht dort auch, dass der Text das Gerät
  verlässt; bisher nur im Tooltip (T-OBERFLAECHE-142).
- Willkommen: eine Seite «Im Vergleich» mit denselben Zahlen wie auf maschera.ch
  (T-OBERFLAECHE-90).
- Windows: `setup.exe /ALLUSERS /VERYSILENT` installiert für alle Konten eines Rechners, für
  Intune, SCCM oder eine Gruppenrichtlinie. Ohne den Schalter bleibt es beim Benutzerordner
  ohne Administratorrechte (T-RELEASE-51, WINDOWS.md).
- Webseite: Die Startseite ist knapper, die ganze Funktionsliste steht auf einer eigenen
  Seite in vier Sprachen. Sie sagte noch, ein Scan ergebe einen Fehler; MASCHERA liest ihn
  seit 3.0.0. Neu steht oben, wann eine Maskierung umkehrbar ist und wann nicht (test_webseite 9b).
- Unter der Haube: `formen_pruefen()` in benannte Schritte geteilt (gleiches Ergebnis in
  17 994 Vergleichen), 49 wirkungslose CSS-Angaben entfernt, Bausteine angehoben (PyMuPDF 2.3,
  onnx 1.24.0, protobuf 7.37.1, huggingface-hub 2.8.0 und weitere).
- Unter der Haube: Auch die Dateien sind neu aufgeteilt. Was Word, Excel, PowerPoint und
  OpenDocument gemeinsam brauchen, liegt in eigenen Modulen, und kein Modul in `core/` lädt
  sich mehr im Kreis (T-APP-27). Verglichen an den Dateien der Prüfungen: vor und nach dem
  Umbau dasselbe Ergebnis. Die Prüfungen für Fenster, Pakete und Release sind getrennt; fehlt
  pywebview, gilt nur noch die eine Prüfung als übersprungen, die es braucht (T-BRUECKE-39).
- Unter der Haube: Die Oberfläche besteht jetzt aus echten Modulen statt aus Skripten, die
  sich alle Namen teilen. Jeder Teil sagt, was er von den anderen braucht. Bündler und
  Fremdbibliotheken gibt es weiterhin keine (T-JSLINT-2, T-OBERFLAECHE-100).

## 3.0.0 (20.12.2026; enthält alles aus 2.10.0, das nicht separat erschien)

- Das Hauptfenster ist einfacher: zwei Ansichten statt fünf Schritten. Oben in der Mitte
  wechseln «1 Maskieren» und «2 Mit KI weiterarbeiten»; ein erledigter Schritt trägt einen
  grünen Haken, und der Zurück-Knopf des Browsers führt aus der KI-Ansicht zurück.
  «Mit KI weiterarbeiten» ist ausgegraut, bis ein Text maskiert ist, und sagt beim
  Antippen, was zuerst kommt.
  - **Maskieren** zeigt den Originaltext und daneben einen Kasten aus maskiertem Text und
    Vokabular; oft ist die Arbeit damit fertig. Darunter lädt das Dokument maskiert
    herunter: wo Platz ist mit zwei grünen Knöpfen «Word mit Tags» und «Word geschwärzt»,
    schmal mit einem Splitknopf. «In Prompt übernehmen» (englisch «Add to prompt») nimmt
    den Text mit und wechselt zur zweiten Ansicht. Kopieren und Herunterladen des Textes
    stehen klein im Fuss der Karte.
  - **Mit KI weiterarbeiten** zeigt Promptzusammenführung, Antwort und Finaler Text
    nebeneinander. Der Kasten «Prompt & maskierter Text» steht von Anfang an offen unter
    dem Prompt und zeigt, was wirklich hinausgeht; nach dem Übernehmen leuchtet er kurz
    auf.
  - «Neu» steht oben links, am Ende der KI-Ansicht als «Neu beginnen» links neben
    «Kopieren». Die Karten tragen keine Nummern mehr.
- Ruhigere Formen und Farben: Karten, Felder und Knöpfe sind gleich rund, alle Knöpfe gleich
  hoch, Zeichen und Wort überall gleich weit auseinander. Alle Ränder und Abstände kommen
  aus einer Skala von elf Stufen. Die farbigen Hauptknöpfe (Maskieren, Alles kopieren und
  KI öffnen, Vokabular einpflegen, Kopieren) stehen unter ihrer Karte; nebeneinander sind
  alle Karten gleich hoch und alle Hauptknöpfe auf einer Linie. Die Karte, die dran ist,
  trägt einen feinen Ring, grün oder rot, beide gleich dick. Auf der KI-Seite bleibt Rot
  für das, was hinausgeht: ein Punkt vor dem Titel, der Ring und der Sendeknopf.
  «Vokabular einpflegen» ist grün, weil er die echten Werte zurückholt und nichts
  hinausschickt. Alle roten Kreuze zum Entfernen sehen gleich aus: unter der Maus kräftig
  rot mit weissem Zeichen.
- Im schmalen Fenster und auf dem Handy stehen die Karten untereinander. «Text» und
  «Vokabular» sind zwei Reiter, oben gerundete Laschen, die offene geht gerade in die
  Karte über; der Wechsel springt nicht. Jede Karte passt samt Knöpfen ins Bild, nach dem
  Maskieren und beim Einpflegen rollt die Seite ans Ende, sodass Ergebnis, Meldung und
  Knöpfe zu sehen sind. Kopfzeile und Schrittleiste bleiben oben, der Schatten erscheint
  unter der Schrittleiste, und nichts rollt über sie. Ein eigener, breiter Rollbalken mit
  Marken an den Kartengrenzen lässt sich auch mit dem Finger fassen und springt nicht
  (T-OBERFLAECHE-108). Die Bedienung zeigt die Reiter auf einer vierten Seite
  (T-OBERFLAECHE-113).
  Quer auf dem Handy rollen Kopfzeile und Schrittleiste mit, und jede Karte ist mindestens
  acht Zeilen hoch. Das Vorlagenmenü steht links und rechts gleich weit über die Karte
  hinaus. In Firefox auf dem Handy legt sich keine leere Fläche mehr über die Kopfzeile,
  und die Knöpfe ganz unten bleiben erreichbar.
- Mit der Tastatur: Tab geht in der Reihenfolge, in der man die Seite sieht, mit jedem
  Hauptknopf unter seiner Karte; die Nebenknöpfe einer Karte erreicht man mit den
  Pfeiltasten. Der Fokusrahmen trägt die Farbe der Spalte und wird nirgends abgeschnitten.
- Beim Ziehen einer Datei ist nur eine Ablage zu sehen, mit einer durchgehenden Linie und
  einem Zeichen; sie liegt nie über der Kopfzeile, ist so breit wie die Karten und
  erscheint in der Mitte, wenn vom Originaltext zu wenig zu sehen ist. Die Ablage sagt kurz
  «Datei hierher ziehen oder klicken» (T-OBERFLAECHE-111, T-OBERFLAECHE-112).
- Meldungen: nach dem Lesen einer Datei steht nur dort eine Meldung, wo es etwas zu tun
  gibt, und sie sagt zuerst, was, etwa den Text aus Bildern prüfen. Was ohnehin entfernt
  wird (Links, Angaben des Dokuments), steht ruhig in einer grauen Zeile. Meldungen sind
  Banner mit Zeichen und Kreuz, grau, orange oder rot je nach Gewicht, mit schwarzer
  Schrift (T-OBERFLAECHE-103). Hinter Dialogen liegt ein Glas-Effekt. Word meldet leere
  Fuss- und Endnoten und leere Dokumentangaben nicht mehr als ungelesen.
- Kürzere Tooltips, und nur dort, wo das Wort des Knopfs nicht zu sehen ist: die Ablage
  nennt die Arten von Dateien in einer Zeile, «Vorlage speichern» sagt, was er tut, und
  bittet, keine Personendaten darin zu speichern (T-OBERFLAECHE-45).
- Beim Neuladen steht nicht mehr kurz die ungeordnete Seite da; der Ladebildschirm bleibt,
  bis die Ansicht gezeichnet ist.
- Die Hilfe erklärt beide Ansichten mit den Namen der Karten und je Format, was mit der
  Datei passiert. Bedienung und Willkommensbilder zeigen das neue Fenster; die zweite
  Willkommensseite zeigt neben der App ein maskiertes Word mit Tags und ein ganz
  geschwärztes PDF. Willkommen und Bedienung stehen knapp über der Mitte.
- Eine Prüfung lädt die Oberfläche vor jeder Testfassung in elf Bildschirmgrössen vom
  Handy bis zum grossen Bildschirm.
- Im geschwärzten PDF rückt der Text nach einem Balken nicht mehr darunter; bisher fehlte
  dort optisch der erste Buchstabe des nächsten Worts.
- Mails, die eine HTML-Seite als reinen Text ausgeben (etwa Bestellbestätigungen), zeigt
  MASCHERA als lesbaren Text statt mit allen Tags. Das macht sie viel kürzer und das
  Maskieren entsprechend schneller.
- Italienisch spricht weder mit «tu» noch mit «Lei»: Aufforderungen stehen in der
  Grundform («Incollare il testo»), Erklärungen unpersönlich. Gilt für Oberfläche,
  Hilfe, Impressum, Willkommen und Startfenster; eine Prüfung hält es fest. Alle Ränder und Abstände, in den Karten
  wie in Dialogen und Menüs, kommen aus einer Skala von elf Stufen; breit und schmal
  ist der Rand gleich.
- Die Signatur des Windows-Installers mit Certum ist gebaut (Job `windows-signieren`),
  aber in 3.0.0 abgeschaltet: auf dem Läufer nahm SimplySign die Anmeldung nicht an.
  Installer und macOS-Apps bleiben unsigniert (T-RELEASE-48, T-SPECS-16).
- Die Hilfe ist neu gegliedert, mit Inhaltsverzeichnis: je Format, was mit der Datei
  passiert, «Mit Tags oder geschwärzt», die Platzhalter nach Gruppen und die Grenzen.
  Die Versionshinweise nennen nur noch das Wichtigste und verweisen hierher. In der App
  sind auch die älteren Fassungen gekürzt (2.5.0 bis 2.9.2 auf «Das Wichtigste», 2.0 bis
  2.4 auf Englisch so knapp wie in den anderen Sprachen), durchgehend in der Sie-Form.
  Die Hilfe ist neu gestaltet: Inhaltsverzeichnis als Kacheln, nummerierte Abschnitte,
  Tabellen im Rahmen, «Mit Tags oder geschwärzt» als zwei Karten mit Muster, Platzhalter
  als Marke und ein gelber Merkkasten «selbst nachsehen».
- Folienmaster und Layouts in PowerPoint, Kopf- und Fusszeilen in Excel und OpenDocument
  werden gelesen und maskiert. Vorher nur gemeldet: ein Amtsname, der allein im Master
  stand, blieb in der maskierten Datei stehen (T-DOKUMENTE-BUERO-19).
- Vorlagen (`.dotx`, `.xltx`, `.xltm`, `.potx`, `.ott`, `.ots`, `.otp`) werden gelesen
  und als Vorlage desselben Typs maskiert (T-DOKUMENTE-BUERO-20).
  Der Knopf heisst nach dem Programm: eine `.potx` gibt «PowerPoint mit Tags», nicht
  «OpenDocument».
- Logos in PowerPoint und Word werden maskiert: Office zeigt ein Vektorbild (SVG) und
  hält daneben ein PNG als Ersatz. Geschwärzt wurde das PNG, angezeigt blieb das SVG.
  Jetzt wird das SVG neben einem geschwärzten Bild ausgeklinkt und geleert
  (T-DOKUMENTE-BUERO-21). Steht ein Wert in einem anderen SVG, warnt die Nachlese
  (T-DOKUMENTE-BUERO-22).
- Excel-Kopfzeilen mit Schriftfarbe (`&KFF0000`, `&K01+000`) werden maskiert; vorher blieb
  der Wert ohne Warnung stehen (T-DOKUMENTE-BUERO-22).
- Die Restzeit im Fortschritt springt nicht mehr: Durchschnitt seit Beginn, erst nach
  2 Sekunden, wächst nie, fällt unter einer Sekunde weg.
- Die vergrösserte Kachel füllt untereinander das ganze Fenster; vorher endete sie auf der
  Höhe der Kachel im Stapel (T-OBERFLAECHE-115).
- Die maskierte Datei kommt immer: findet die Nachlese in Word, PDF, Bild, PowerPoint,
  Excel oder OpenDocument noch einen Wert, gibt es die Datei trotzdem, und der Dialog
  sagt nach dem Herunterladen, welcher Platzhalter wo stehen blieb, nie den Wert, und
  dass MASCHERA keine Haftung übernimmt: selbst prüfen und wenn nötig fertig schwärzen
  (Kopf `X-Maschera-Rest`, T-API-60, T-OBERFLAECHE-110).
- PowerPoint öffnet die maskierte Datei wieder: Zahlen, Wahrheitswerte und Daten in den
  Eigenschaften (Folienzahl, `lastPrinted`, eigene Eigenschaften) bekommen einen neutralen
  gültigen Wert statt eines leeren, auch in OpenDocument (T-DOKUMENTE-BUERO-18).
- Der Knopf für die maskierte Word-Datei verschwand, wenn MASCHERA beim Maskieren das
  Original bereinigte; er bleibt jetzt stehen.
- Einspaltig hat der Fuss von 02 zwei Zeilen statt drei: oben die drei Feldknöpfe
  kleiner, unten Splitknopf und «In Prompt» nebeneinander mit kurzen Texten
  («Word mit Tags», «PPTX mit Tags», ausgeschrieben statt «+»); der ganze Text steht im Tooltip.
- Kommt beim Ablegen keine Datei an, nennt die Meldung alle Dateiarten, die MASCHERA
  liest, ohne technische Typen (die stehen im Protokoll).
- Teststufe: im Meldeformular lassen sich auch Testdateien mitschicken, höchstens zehn
  (`datei` an `/api/meldung`, T-API-59).
- Eigener Rollbalken in den Feldern, 1,125rem breit, in jedem Browser gleich; Firefox
  liesse den eingebauten nicht breiter machen (`js/feldschiene.js`, T-OBERFLAECHE-114).
- Fuss von 02 schmal: Splitknopf und «In Prompt» gleich breit, «PowerPoint» und
  «geschwärzt» ausgeschrieben, «Text herunterladen» statt «Herunterladen».
- Monat und Jahr ohne Tag werden fest erkannt: «12/2026» und «09.2026» immer, die
  Kurzform «09.26» hinter einem Zeitwort («Stand», «gültig ab», «état au», «valido dal»).
  Das Modell zerlegte «Stand: 09.26» in zwei falsche Teile oder liess es stehen; Preise
  und Fassungsnummern bleiben (T-INFERENCE-Z23).

- Maskierte Stellen fallen auf: in Word, PowerPoint und OpenDocument steht jeder
  Platzhalter schwarz hinterlegt mit weisser Schrift, die übrige Formatierung bleibt.
- Gegenprüfung vor 3.0.0 umgesetzt: Werte in Nebenstellen einer Datei (Formularfelder,
  Inhaltssteuerelemente, Vorlage, eigene Eigenschaften, Folien- und Feldnamen,
  Alternativtexte) werden ersetzt, und die fertige Datei wird unabhängig vom Maskierer
  nachgelesen. Im PDF folgt der Balken der Schreibrichtung (senkrechter Text blieb zum
  Teil lesbar), ein Name über einen Zeilenumbruch wird gefunden, und Text ausserhalb der
  sichtbaren Seite wird entfernt. Nachnamen mit Partikel («von Gunten», «de la Tour»)
  bleiben Person, auch wenn Firmen ausgeschaltet sind (T-API-57, T-DOKUMENTE-BUERO-16,
  T-INFERENCE-Z22).
  Dazu die mittleren Befunde: Fotos ohne Treffer in Word, PowerPoint, Excel und
  OpenDocument verlieren EXIF, XMP und Kommentar, die Bildpunkte bleiben gleich
  (T-DOKUMENTE-BUERO-17). Ein nachgeholtes ONNX-Modell (Flatpak, Arch) muss dem Manifest
  des Programms gleichen, Graph, Tokenizer und Pack werden vor dem Laden geprüft
  (T-MODELL-18). Die zurückgewandelte Datei aus MCP ist nur für den Anwender lesbar
  (T-SCHNITTSTELLE-4). Inno Setup in fester Fassung mit Signaturprüfung, das
  Flatpak-Bauabbild auf einem Digest, das Flatpak ohne 95 MB Ballast und mit SBOM
  (T-VERPACKUNG-26, T-RELEASE-48). Text in Bildern einer Word- oder Bürodatei wird gleich
  vergrössert wie in einer abgelegten Bilddatei. README, Datenblätter, Webseite und
  Kapitel 12 nennen dieselben Paketgrössen und dieselbe Angabe zur Windows-Signatur
  (T-SPECS-16); das Architekturkapitel zeigt `/v1`, MCP und den Weg der Datei zurück.
- Splitknopf für das maskierte Dokument: links die Datei, immer ausgeschrieben («Word mit
  Tags», «PDF geschwärzt» …), hellgrün als Nebenhandlung von 02, das Quadrat mit dem Pfeil weiss wie beim
  Sendeknopf in 03 («Bearbeiten» ist grau wie seine Nachbarn), im Pfeil «mit Tags» und «geschwärzt». Mit Tags wie bisher, geschwärzt steht ein gleich langer
  schwarzer Block statt des Platzhalters, im PDF und im Bild ein leerer Balken, und die
  Datei lässt sich nicht mehr zurückwandeln. Die Wahl wird gemerkt und steht danach links
  (`dokument_tags`, `tags` an `/api/dokument`). Einspaltig stehen Splitknopf und
  «Übernahme in Prompt» je auf einer eigenen Zeile über die ganze Breite, damit der
  Splitknopf auch auf dem Handy seinen ganzen Text zeigt.
- Ein Ladedialog für jede Wartezeit: Datei lesen, maskieren, maskierte Datei erstellen.
  Er blendet sich ein und aus, steht in der Höhe mittig, in drei Spalten in der Kachel,
  die arbeitet, und hat «Abbrechen» und eine Zeitgrenze von 15 Minuten. Bei PDF zeigt
  der Balken die Seiten, beim Lesen und beim Schwärzen (`phase: "seiten"`,
  T-OBERFLAECHE-107, T-SCAN-PDF-12).
- Gestapelt hält Kachel 02 die 4/5 auch auf dem Handy, wenn die Adressleiste ein- und
  ausfährt (`svh` statt `dvh`).
- Die maskierte Datei heisst genau wie die abgelegte, mit `_masc_and_tags` oder
  `_black_no_tags` hinten (T-API-58). Den Namen selbst ändert MASCHERA nicht; wer ihn
  so nicht weitergeben will, benennt die Datei um.
- Kann das maskierte Dokument nicht erstellt werden, bleibt der Dialog stehen und sagt
  warum, dort wo geklickt wurde; vorher stand die Meldung in 01 unter der Ablage und
  blieb unbemerkt. Hält die Schlusskontrolle eine Datei zurück, nennt sie den
  Platzhalter und den Teil der Datei («FULLNAME_3, word/settings.xml»), nie den Wert
  (T-OBERFLAECHE-107, T-DOKUMENTE-BUERO-16).
- Nur auf der Teststufe: «Fehler melden» mit Text, beliebig vielen Bildschirmfotos und
  einem Protokoll ohne Inhalte, abgelegt auf dem Testserver (`POST /api/meldung`,
  T-API-59, T-OBERFLAECHE-109). Jede Fassung, die hinausgeht, antwortet mit 404.
  Bilder aus der Zwischenablage zeigen ein Vorschaubild (blieb in Firefox leer, weil die
  Sicherheitsregel der Seite es sperrte; jetzt ohne Ausnahme gezeichnet).
- Wird ein Fuss zu eng, behalten Knöpfe, deren Kürzen nichts bringt, ihr Wort: in 02
  einspaltig kürzte die zweite Zeile auch die erste.
- Word direkt maskieren: eine abgelegte `.docx` gibt es in 02 über den Knopf «Word»
  maskiert zurück, mit Formatierung. Kopf- und Fusszeilen, Fuss- und Endnoten,
  Kommentare, Textfelder, gelöschter Text, Feldbefehle, Alternativtexte, SmartArt und
  Link-Adressen werden mitmaskiert, im selben Lauf und mit einem Wörterbuch.
  Änderungen von Hand in 02 gelten auch in der Datei. Autor, Firma und die übrigen
  Eigenschaften, Autoren der Kommentare und Änderungen, Datenbindungen und das
  Vorschaubild werden entfernt. Text in PNG- und JPEG-Bildern wird erkannt und im Bild
  geschwärzt; Bilder ohne Text und eingebettete Dateien bleiben und werden gemeldet
  (FA-077, FA-079, T-API-49, T-API-52).
- PDF direkt schwärzen: nach dem Maskieren eines PDF gibt der Knopf «PDF» in 02 das
  Dokument mit schwarzen Balken zurück, der Platzhalter weiss darauf. Der Wert wird aus
  dem Seiteninhalt entfernt, nicht nur verdeckt, und das fertige PDF wird nachgelesen;
  steht noch ein Wert darin, gibt es keine Datei. Angaben, Lesezeichen, Notizen, Links,
  Formularfelder und Anhänge werden entfernt (FA-078, T-API-50).
- Texterkennung für Scans und Bilder: gescannte PDF-Seiten werden beim Einlesen mit
  Tesseract gelesen (in PyMuPDF enthalten, Sprachdaten Deutsch, Französisch, Italienisch
  und Englisch mitgeliefert, nichts wird nachgeladen) und gemeldet. Beim Schwärzen deckt
  der Balken das ganze erkannte Wort, die Bildpunkte darunter werden ersetzt, eine
  unsichtbare Textebene eines Scanners fällt weg, und die Nachlese liest auch jedes Bild
  für sich, ohne die Balken darüber. Eine erste Prüfung, die nur die gerenderte Seite
  las, hätte stehen gebliebene Bildpunkte unter dem Balken nicht bemerkt; die Gegenprobe
  hat das gezeigt (FA-079, T-API-51).
- Auch Bilder auf normalen PDF-Seiten werden gelesen, etwa ein eingefügter Ausweis in
  einem Brief: ihr Text steht in 01 am Ende der Seite, die Seite wird gemeldet, und ein
  Wert darin wird im Bild geschwärzt (FA-079, T-API-53).
- Bilddateien maskieren: PNG, JPEG, BMP, TIFF und GIF werden mit Texterkennung gelesen
  und maskiert; der Knopf «Bild» in 02 gibt das Bild geschwärzt zurück, in Originalgrösse,
  ohne EXIF, PNG und JPEG im eigenen Format, die anderen als PNG. Gesichter,
  Unterschriften und Fotos werden nicht geschwärzt, das sagt der Hinweis. WebP, HEIC und
  AVIF werden mit Begründung abgewiesen. Die Texterkennung vergrössert ein Bild fest
  zweifach statt nach der Auflösung in der Datei: ein BMP ohne Angabe wurde vierfach
  vergrössert falsch gelesen (FA-080, T-API-54).
- PowerPoint, Excel und OpenDocument als Datei maskieren: der Knopf in 02 gibt eine
  `.pptx`, `.xlsx`, `.odt`, `.ods` oder `.odp` maskiert zurück, mit Formatierung. In
  Tabellen wird eine Zahl oder ein Datum, das ein Wert ist, zu Text mit dem Platzhalter;
  eine Formel mit einem Wert fällt weg, ein Blattname mit einem Wert wird samt Verweisen
  umbenannt. Jeder Wert des Wörterbuchs wird in der ganzen Datei ersetzt,
  auch im Folienmaster, in Kommentaren, Notizen und Alternativtexten; Eigenschaften und
  Kommentarautoren werden entfernt, Text in Bildern geschwärzt. Ein Name mit Umbruch
  mitten in einer Zelle wird gefunden, und alte Formularfelder in Excel werden gelesen
  und maskiert. Die fertige Datei wird nachgelesen; steht noch ein Wert darin, gibt es
  keine Datei (FA-081, T-API-55, T-DOKUMENTE-BUERO-11 bis 14).
- Willkommensschirm mit neuer Seite 2 «Text oder ganze Datei»: welche Dateien MASCHERA
  liest und dass das Dokument maskiert im eigenen Format zurückkommt, mit geschwärzten
  Bildern. Das Bild zeigt ein abgelegtes Word-Dokument mit dem Knopf «Word». Der Satz über das Hineinziehen auf der Seite «Gebaut für schnelles
  Arbeiten» fällt weg (FA-052).
- Der Knopf für das maskierte Dokument steht jetzt als Nebenaktion gleich links von
  «Übernahme in Prompt». Sein Tooltip ist kurz und nennt nur das Format der abgelegten
  Datei, etwa «Maskierte Excel-Datei herunterladen», statt aller Formate.
- Arch-Paket: onnxruntime kommt jetzt aus dem offiziellen Repo (`python-onnxruntime`,
  etwa `python-onnxruntime-cpu`) statt aus einem AUR-Paket, dessen Bau CUDA, TensorRT
  und OpenVINO verlangte. Gebaut und mit dem ONNX-Modell geprüft.
- Excel, PowerPoint und OpenDocument: Text in PNG- und JPEG-Bildern wird beim Einlesen
  erkannt und steht am Ende, je unter dem Namen des Bilds; Fotos ohne Text werden als
  nicht gelesen gemeldet (FA-079, T-DOKUMENTE-BUERO-10).
- Word liest jetzt über denselben gehärteten Paketleser wie Excel, PowerPoint und
  OpenDocument; die Grenzen stehen an einer Stelle statt an zweien. Strenger als vorher:
  ein doppelter Teilname bricht bei jedem Teil ab, nicht nur beim Dokumentteil (S14,
  T-DOKUMENTE-DOCX-19).
- Flatpak und Arch ohne PyTorch und transformers: sie rechnen wie alle anderen Pakete mit
  onnxruntime und holen beim ersten Start das Modell als ONNX (1,27 GB) von Hugging Face,
  legen es neben die Gewichte und prüfen es bei jedem Start (S12, T-MODELL-18).
- Der Platzhalter auf einem Balken steht senkrecht genau in der Mitte und links so weit
  vom Rand wie oben und unten; vorher sass er oben an der Kante.
- Der Knopf für das maskierte Dokument heisst je nach Datei «Word» oder «PDF», der
  Endpunkt `POST /api/dokument` (vorher `/api/word`, nie veröffentlicht). Er ist
  kräftiger gezeichnet als die Nebenknöpfe und behält sein Wort am längsten; wird es eng,
  schrumpft zuerst «Bearbeiten» aufs Zeichen.
- Während das maskierte Dokument entsteht, zeigt ein kleiner Dialog «Word-Dokument wird
  erstellt …» oder «PDF wird erstellt …» mit laufendem Balken; er schliesst, sobald die
  Datei da ist oder ein Fehler kommt. Die Ablage «Hier ablegen und neu beginnen» ist so
  gross wie die Ablage in 01 (T-OBERFLAECHE-105).
- Auch die Werkzeuge der Prüf- und Releaseläufe (uv, ruff, Playwright, mypy) kommen aus
  Sperrlisten mit Prüfsummen; vorab geladene Räder werden gegen ihre Sperrliste
  installiert. Eine Wache hält fest, dass jedes `pip install` Prüfsummen verlangt,
  ausser im Job, der absichtlich das Neueste prüft (NFA-083, Scorecard).
- Abhängigkeiten aktualisiert (transformers 5.27.1, huggingface-hub 2.7.0, httpx2 und
  httpcore2 2.18.1, filelock 4.6.1 und weitere; statt der Dependabot-Vorschläge #25 bis
  #29, die das Flatpak nicht mitnahmen). Dabei gefunden: tokenizers wäre in allen
  Paketen auf 1.0.0 gestiegen, während die Prüfungen auf 0.23 liefen, und 1.0 hätte die
  Erkennung beim Start abstürzen lassen. Die ausgelieferten Sperrlisten werden seither
  gegen die Liste der Prüfungen gesperrt, eine Wache hält gleiche Fassungen fest
  (T-VERPACKUNG-49); `sperren.fish --hoch` stuft ausdrücklich hoch.
- Behoben, bevor es jemand traf: Die Pakete für Windows und macOS hätten Excel,
  PowerPoint und OpenDocument beim Einlesen abgebrochen, weil der Startcode nur PDF und
  Word an den Leseprozess liess (T-FENSTER-28).

## 2.10.0 (in Arbeit, erscheint nicht separat)

- `publiccode.yml` wieder gültig: `genericName` (veraltet, in fr und it über 35 Zeichen)
  entfernt, Ländercode `CH` gross. Die Prüfung auf GitHub war seit dem 8.12.2026 rot;
  `test_verpackung.py` Punkt 26 prüft das jetzt lokal.

- Eigene Regeln ein- und ausschalten, ohne sie zu löschen: ein Schalter unter dem
  Regelfeld, in der Datei die Zeile `active: false`. Ausgeschaltet gelten sie auch über
  `/v1` und MCP nicht; die Regeln der IT gelten weiter. Ohne eigene Regeldatei stehen
  zwei Beispiele im Feld (Dossier-Nr. und Personen-Nr.), ausgeschaltet. Ein
  alphanumerischer Wert nimmt den Satzpunkt nicht mehr mit (T-API-48). Unter dem Feld
  erklärt eine aufklappbare Anleitung die Felder einer Regel (T-USER-RULES-12).

- Webseite: vier Seiten zu Schweizer Kennungen, je in vier Sprachen: AHV-Nummer, UID,
  QR-Referenz und IBAN, mit Aufbau, Prüfziffer und einem Beispiel, wie MASCHERA sie
  maskiert. Die Startseiten verweisen darauf unter der Frage nach den Kennungen.

- Schnittstelle für andere Programme (S11): `/v1/mask`, `/v1/analyze`, `/v1/unmask`,
  `/v1/status` und `/v1/openapi.json`, englisch und versioniert, mit einer festen
  Fehlerform. Sie gehen durch dieselben Funktionen wie die Oberfläche. In der
  Desktop-App ist die Schnittstelle aus, bis sie unter Einstellungen eingeschaltet wird;
  dann gilt nur der Schlüssel, der einmal angezeigt wird, gespeichert ist sein sha256.
- MCP-Server für KI-Werkzeuge: `MASCHERA --mcp` mit `mask_file`, `mask_text` und
  `unmask_to_file`. Zum KI-Modell geht nur maskierter Text; das Wörterbuch bleibt im
  Speicher, die zurückgewandelte Antwort kommt in eine neue Datei.

- AppImage und Docker-Abbild lassen sympy, mpmath, huggingface_hub und hf_xet weg (rund
  95 MB ausgepackt). onnxruntime und tokenizers bringen sie mit, MASCHERA lädt sie nie.
- Intern: Der AppImage-Bau legt nur noch `dist/MASCHERA-latest-x86_64.AppImage` ab und
  räumt den Rest von `dist/` weg, die Bildschirmfotos entstehen im Cache.

- Jede Testversion bringt den Entwurf der Versionshinweise für das kommende Release mit.
  Er steht im Menü «Versionshinweise» zuoberst, mit der Marke «Entwurf, noch nicht
  veröffentlicht», und lässt sich so vor dem Release lesen und korrigieren.

- MCP: Die Brücke liest und schreibt immer UTF-8. Unter Windows hätten Pipes im
  Zeichensatz des Systems gelesen: Umlaute wären verstümmelt bei MASCHERA angekommen, und
  ein Name wie «Łukasz» hätte die Brücke abgebrochen.
- Sicherheit: Bei einem Fehler schreibt der Dienst nur noch Schlüssel und Art der Ausnahme
  in die Konsole, nie ihre Meldung. Bisher stand dort beim Lesen einer Datei die Meldung der
  Bibliothek, beim Rückwandeln und Maskieren der ganze Fehlerbericht von Flask und aus dem
  Leseprozess dessen letzte 500 Zeichen; jede davon konnte ein Stück Text tragen, und im
  Serverbetrieb sammelt Docker die Konsole auf der Platte. Ein ungefangener Fehler antwortet
  jetzt mit 500 und dem Schlüssel `intern` statt einer HTML-Seite.
- Erkennung: Ein Kantonskürzel am Zeilenende («Sulz AG», «Muster Treuhand AG») wird nicht
  mehr mit einer Nummer auf der nächsten Zeile zur Autonummer verbunden; vorher wurde der
  Ort dabei zerrissen. Heimatorte mit «an der» («Wangen an der Aare BE») werden erkannt.
- Erkennung nach dem Modell: «seit Juli», «depuis août», «since June» gelten nicht mehr als
  Vorname, «heimatberechtigt» und «geb.» nicht mehr als Personendatum. Neu maskiert werden
  ein Ort nach «und» («Zug und Stans»), Ortsnamen mit «an der» oder «près» als Ganzes und
  ein zweiter Vorname zwischen Vor- und Nachname («Emil Georg Bührle»). Auf den
  Wikipedia-Biografien des Vergleichs sinkt der Anteil übersehener Kerndaten von 1.5 auf
  0.8 %, auf den Golddokumenten bleibt alles gleich.
- Weniger zu viel verdeckt: eine Zimmerzahl («3½-Zimmer», «2.5-room», «4,5 pièces») gilt
  nicht mehr als Alter oder Parzelle, ein Bindewort («and», «et», «du») zwischen zwei Namen
  nicht mehr als Firma oder Funktion (T-INFERENCE-Z21).
- README und Datenblätter mit den Zahlen von 2.10.0: Übungstexte 27 statt 35 übersehene
  Angaben, Golddokumente keine der 280 statt 6, dafür mehr zu viel verdeckt (156 statt 121
  Stellen). Der Vergleich mit Presidio, GLiNER und dem OpenAI Privacy Filter lässt sich mit
  `tools/vergleich/` nachrechnen; die Wikipedia-Texte liegen dort mit Quelle und Lizenz.

- Windows-Installer und beide Mac-Pakete rechnen ebenfalls ohne PyTorch, aus demselben
  ONNX-Export. Der Bau nimmt den ganzen ONNX-Ordner mit und prüft ihn gegen seine
  Prüfsummen; bis 2.10.0-test.4 hätte das Mac-Paket ohne `pruefsummen.json` nicht gestartet.
  Der Workflow misst nach dem Bau, ob `MASCHERA --mcp` als Fensterprogramm antwortet.

- AppImage und Docker-Abbild rechnen ohne PyTorch, mit demselben Modell als ONNX: die
  AppImage ist 1429 statt 1629 MB gross. Die Ergebnisse sind dieselben, gemessen an den
  Golddokumenten, an 2000 synthetischen Fällen und an den vier Referenzbriefen im fertigen
  Paket. Das Modell wird bei jedem Bau aus den festen Paketfassungen exportiert und streng
  gegen PyTorch verglichen; jede Datei trägt eine Prüfsumme, die der Dienst beim Start
  nachrechnet. Windows, Mac und Flatpak folgen.

- Sendungsnummern («Sendungsnummer», «numéro de suivi», «tracking number») und
  Mehrwertsteuernummern aus dem Ausland («USt-IdNr.», «N° TVA», «Partita IVA», «VAT No.»)
  werden hinter ihrer Bezeichnung ganz maskiert, das Länderkürzel eingeschlossen. Bisher
  blieb bei «DE 129 735 021» das «DE» stehen.
- Wörter mit Bindestrich werden ganz maskiert, auch wenn das Modell nur einen Teil trifft
  («Arrière-grand-père», «Sister-in-law», «Farvagny-le-Petit»). In der synthetischen Messung
  27 statt 36 Lecks, bei weniger zu viel Maskiertem.
- Ein Wochentag direkt vor einem Datum wird mitmaskiert («Fri, 24 Jul 2026» im Mailkopf,
  «vendredi 24 juillet 2026»). Allein stehende Wochentage bleiben.
- Neu gelesen werden Excel (`.xlsx`, `.xlsm`), PowerPoint (`.pptx`) und OpenDocument
  (`.odt`, `.ods`, `.odp`). Tabellen kommen zeilenweise, Etikett und Wert bleiben
  nebeneinander; eine als Datum formatierte Zahl wird zum Datum (Excel speichert den
  18.03.1964 als 23454, und so erkannte niemand ein Geburtsdatum). Folien kommen in ihrer
  Reihenfolge, mit den Sprechernotizen. Ausgeblendete Blätter, Zeilen, Spalten und Folien
  werden mitgelesen und gezählt; Kommentare, Kopf- und Fusszeilen, Metadaten und Bilder
  werden gemeldet. Gelesen wird im eigenen Prozess mit denselben Grenzen wie bei Word, jetzt
  an einer Stelle (`core/dokumente/paket.py`) und zusätzlich über alle Teile eines Pakets.
  `.xls` und `.ppt` werden mit dem neuen Format als Ausweg abgewiesen (S14, FA-008).
  Hat ein Tabellenblatt eine Kopfzeile, steht jeder Wert als «Name: Muster» da: in einer
  kleinen Tabelle blieben sonst Nachnamen stehen, die auch Wörter sind.
- Intern: Die Messung rechnet jetzt den Weg der App, mit der Übertragung eines erkannten
  Namens auf seine übrigen Vorkommen (`core/kette.py` `vorhersage`). Gemessen mit ch-v71f
  auf derselben Maschine: Golddokumente 3 statt 6 Lecks, dafür 139 statt 100 Stellen zu viel maskiert;
  synthetisch 36 Lecks wie bisher, 307 statt 236 zu viel. `--nur-merge` rechnet den alten
  Weg und trifft die veröffentlichten Zahlen genau. README und Modellkarte bleiben bis zum
  nächsten Modell bei den alten Zahlen.
- Eine Datei lässt sich überall auf der Seite ablegen: weiter unten erscheint eine Ablagefläche
  in der Mitte des Fensters, nach der Rückfrage «neu beginnen» liest MASCHERA sie oben in 01 ein.
  Beim Lesen läuft derselbe Balken wie beim Maskieren. Die Meldung unter den Diensten steht
  näher am Feld (T-OBERFLAECHE-104).
- Hinweise und Fehlermeldungen unter «Originaltext» wechseln jetzt die Sprache mit. Bisher
  blieben sie in der Sprache, in der die Datei gelesen wurde.
- Wer eine alte `.doc` ablegte, las bisher nur «Format wird nicht gelesen». Der Dienst
  wies die Endung ab, bevor der Leser seine Meldung «als .docx speichern» geben konnte.
  Jetzt erreicht sie die Oberfläche, ebenso bei `.xls` und `.ppt`.
- Serverbetrieb: Benutzernamen aus dem Anmelde-Proxy werden als UTF-8 gelesen. Namen wie
  «mirković» oder «šimić» (LDAP hinter Authelia oder Authentik) wurden bisher mit 403
  abgewiesen, und von «nicolà» schnitt der Dienst die Hälfte des letzten Zeichens ab. Ein
  lesbarer Ordnername entsteht nur noch aus einem Namen, der schon ASCII ist; das
  Kelvinzeichen teilte sich sonst über die Kleinschreibung den Ordner von «k» (K9-B6).
- Die Einstellungen zeigen über «Eigene Regeln» die Regeln der IT (`regeln.yaml`) mit
  Bezeichnung und Platzhalter. Bisher erfuhr man von ihnen erst durch eine Absage beim
  Speichern, und mit abgeschalteten eigenen Regeln wirkten Regeln, die nirgends standen.
  `GET /api/regeln` nennt sie auch dann, wenn die eigene Datei an einer davon scheitert (D9-D8).
- Intern: Dienst und Werkzeuge setzen die Maskierkette an einer Stelle zusammen
  (`core/kette.py`). Dabei behoben: `tools/filter_document.py` zählte Typen aus `--ohne` in
  der Deckung als maskiert und straffte die Leerzeilen nicht wie der Dienst (O8-G2).
- Intern: drei lange Funktionen zerlegt, ohne Änderung im Verhalten. Das Lesen von Word
  trennt Hauptteil und Inventar der nicht gelesenen Teile, die eigenen Regeln bauen jede
  Art für sich, der Dienst trennt das Rechnen vom Formen der Antwort (O8-G1).

## 2.9.2 (8.12.2026)

- Nachgereicht nach dem Release, ohne neue Fassung: Datenblatt IT-Sicherheit und
  Serveranleitung auch auf Französisch und Italienisch (`docs/FICHE_TECHNIQUE.md`,
  `docs/GUIDE_SERVEUR.md`, `docs/SCHEDA_TECNICA.md`, `docs/GUIDA_SERVER.md`). Bei
  Abweichung gilt die deutsche Fassung. T-SPECS-15 verlangt in allen vier Sprachen
  dieselben Prüfkennungen und dieselbe Fassung.

- Erste ausgelieferte Fassung mit den Änderungen von 2.9.0. Die Tags v2.9.0 und v2.9.1
  stehen, beide Releases hielten aber an. 2.9.0 hielt im Rauchtest der Windows- und macOS-Pakete an: Die Referenzbriefe
  (`tests/referenz_mac/referenz.json`) zeigten noch die Maskierung von 2.8.0, und der
  italienische Brief wird seit O8-G11 besser maskiert («[GIVENNAME_2] [FULLNAME_2],
  [ORG_1]» statt «[ORG_1]»). Referenz neu angelegt; `tests/test_api.py` Punkt 46
  vergleicht sie jetzt vor jedem Release mit dem Modell, nicht erst auf GitHub.
- `tools/github_ordner.fish` übergibt die Liste der Baunummern als ein Argument; fish
  zerlegte sie, und der erste Versuch der Auslieferung brach ab (T-INTERN-24 führt die
  Zeile echt aus).
- 2.9.1 hielt in `release.yml` an ruff an (ein überflüssiges `noqa` in Punkt 46). ruff lief
  lokal nirgends; `tools/ausliefern.fish` prüft jetzt in Schritt 2 mit genau der Fassung,
  die `tests.yml` festschreibt.

## 2.9.0 (getaggt, nicht ausgeliefert)

### Für Organisationen
- **Eigene Einstellungen je Benutzer auf einem gemeinsamen Server.** Steht MASCHERA hinter
  einem Anmelde-Proxy, nennt `MASCHERA_BENUTZER_KOPF` die Kopfzeile mit dem Benutzernamen.
  Jeder Benutzer hat dann eigene Vorlagen, Regeln, Klartext-Vorlieben und Einstellungen, in
  einem eigenen Ordner mit Rechten 0700. Fehlt die Kopfzeile oder ist sie ungültig, antwortet
  der Dienst mit 403 (`benutzer_fehlt`) statt auf einen gemeinsamen Ordner zurückzufallen
  (Gemini Ge25).
- **Vorgaben der IT** aus einem schreibgeschützten Ordner (`MASCHERA_VORGABEN`, sonst
  `/etc/maschera` bzw. der Systemort): Update-Suche aus, Tags, die nie im Klartext bleiben
  dürfen, ein Hinweis mit Link, eine feste Liste von KI-Diensten und zentrale Regeln, die
  auch gelten, wenn eigene Regeln ausgeschaltet sind. Eine fehlerhafte Vorgabe bricht den
  Start ab (`vorgaben_ungueltig`), statt still nicht zu gelten. `/api/zustand` meldet die
  Vorgaben.
- Die Oberfläche zeigt die Vorgaben, statt erst beim Speichern abzusagen: «Nach Updates
  suchen» fällt weg, Pflicht-Tags stehen gesperrt in «Im Klartext lassen», feste Dienste
  lassen sich nicht bearbeiten, und der Hinweis der IT steht mit Zeichen und Verweis in
  Bereich 01, in der Sprache der Oberfläche, sonst englisch, deutsch oder die erste vorhandene. Beim Speichern bleiben die
  eigenen Dienste in der Datei stehen.
- **Datenblatt IT-Sicherheit und Serveranleitung**, deutsch und englisch
  (`docs/DATENBLATT.md`, `docs/DATASHEET.md`, `docs/SERVERBETRIEB.md`,
  `docs/SERVER_SETUP.md`): Datenflüsse, was gespeichert wird, Zugang über den Anmelde-Proxy,
  Vorgaben, Container, Lieferkette und Grenzen, mit Prüfbefehlen für die Abnahme.
- Aus der Gegenprüfung der Teststufe (8.12.2026): Die Gesundheitsprüfung des Docker-Abbilds
  schickt den Benutzerkopf mit; ohne ihn stand der Container mit `MASCHERA_BENUTZER_KOPF`
  nie auf `healthy` (B1). Eine eigene Regel mit der Kennung oder dem Platzhalter einer
  Regel der IT wird abgewiesen (`regeln_kennung_zentral`, `regel_platzhalter_zentral`),
  statt als gespeichert gemeldet und still übergangen zu werden; `GET /api/regeln` nennt
  die Regeln der IT (B2, B3). Ein Pflicht-Tag, den der Pack nur markiert (CANTON), bricht
  den Start ab (B5), ebenso ein Vorgabenordner, den der Dienst nicht lesen darf, jetzt mit
  Grund statt Traceback (B9). «Entfernen» ist für Pflicht-Tags gesperrt, im Tag-Menü und
  in der Vokabularliste (B10). Datenblatt und Serveranleitung sagen richtig, dass Mails im
  Dienst gelesen werden, und nennen das Ergebnis der Abnahmeprobe, das das Modell liefert
  (B7, B8).

### Erkennung
- Treffer «Name, Funktion, Firma» werden an den Kommas geteilt, und der Name wird eine
  Person. Eine Organisation, die nur aus bekannten Personenwörtern besteht, wird ein
  vollständiger Name. Auf 2000 Übungstexten stehen 262 statt 368 Namen unter Organisation
  (O8-G11).
- Die Anrede im Briefkopf bleibt lesbar, statt im ganzen Brief zu `[ORG_1]` zu werden;
  «Hrn.» gilt nicht mehr als Vorname, und eine Person vor «of … AG» wird ein Name
  (O8-G12, in 2.8.0 angekündigt).
- Messung: synthetisch 36 Lecks auf 31168 Goldspannen (2.8.0: 35), gewichtete Leckrate
  0.04 %, F1 0.900;
  Golddokumente 6 Lecks wie 2.8.0, Übermaskierung 121 → 100.

### Sicherheit
- Hochgeladene Dokumente berühren die Platte nicht mehr: der Upload bleibt im Speicher,
  PDF und Word gehen über stdin in den Leseprozess (O8-G5). Eigene Regeln werden aus dem
  Text geprüft, ohne temporäre Datei.
- «Im Browser öffnen» gibt dem Browser ein Einmal-Token statt des Sitzungsschlüssels, der
  sonst in der Prozessliste stand (O8-G3).
- Die PDF-Wache liest jeden Strom mit Filter so wie MuPDF (LZW, RunLength, Prädiktoren);
  was sie nicht lesen kann, wird abgewiesen statt durchgelassen (O8-G6).
- Die Dokumentleser wurden mit atheris gefuzzt; die Funde sind behoben: ein kaputter
  Mailkopf, ein ungültiger ZIP-Name, eine kaputte `.msg` und ein Wörterbuch als PDF-Filter
  geben jetzt eine Meldung in vier Sprachen statt eines Absturzes (S16).
- Modell-Download und Update-Suche laufen nur noch über https; ruff prüft die Regeln von
  Bandit im ausgelieferten Code (S4).
- Jede Datei des Release trägt einen signierten Herkunftsnachweis (SLSA), nicht nur das
  Docker-Abbild (O8-G7).

### Fehler
- Eigene Regeln in einem fremden Format (`patterns:` statt `rules:`) werden abgewiesen,
  statt still als null Regeln gespeichert zu werden, auch wenn daneben gültige Regeln
  stehen. Die Meldung beim Speichern nennt die
  Zahl der geladenen Regeln (Issue #24).
- Das Tag-Menü zeigt den Hover in eigener Farbe statt grau wie der Gruppenkopf.

### Aufbau und Prüfungen
- `app/` ist ein Paket; die Antworten der API haben eine feste Form (TypedDict), und mypy
  prüft `core/` streng (O8-G8, O8-G10).
- Die Prüfungen auf GitHub laufen auf den Fassungen, die ausgeliefert werden (aus den
  Sperrlisten); das Flatpak ist mit denselben Listen aufgelöst (O8-G4).
- publiccode.yml vollständig nach Standard 0.4 mit eigenem Prüfer; OpenSSF Scorecard als
  eigener Workflow mit Abzeichen (S3, S6).
- Englisches Bedrohungsmodell `docs/THREAT_MODEL.md` (S17).
- Das Intel-Mac-Paket endet mit dem letzten Release vor dem Ende der Intel-Runner auf GitHub
  (etwa August 2027); danach bleibt Docker (S18).
- Die Webseite sendet Sicherheits-Header (HSTS, CSP, nosniff, Frame, Referrer,
  Permissions) und hat eine `security.txt`; die Startseite zeigt den Ablauf als Szene mit
  der echten Oberfläche.

## 2.8.0 (7.12.2026)

### Erkennung
- Namen nach abgekürzten Anreden («M. Lenoir», «Fr. Meier», «Hrn. Zbinden», «RA Kurt
  Bühler») sind eine Person, auch wenn das Modell sie eine Organisation nennt. Bisher blieben
  sie lesbar, sobald Organisationen im Klartext standen; die Versionshinweise zu 2.7.0
  versprachen das schon. Nach einer Anrede in der Mehrzahl gilt das auch für den zweiten
  Namen («MM. Dubois et Favre», «Herren Meier und Graf»). Eine Prüfachse deckt 41 Formen in
  vier Sprachen ab (Gegenprüfung 5.12.2026, G6).
- Eine Anrede, die das Modell allein als Organisation erkennt («Frau», «Monsieur»), bleibt
  lesbar (G7). Im Briefkopf, wo das Modell Anrede und Name als eine Organisation liefert,
  wird die Anrede noch zu `[ORG_n]`, im ganzen Brief; kein Leck, folgt in der nächsten
  Fassung (Gegenprüfung 7.12.2026, G12).
- Bleiben nach dem Herauslösen eines Namens nur klein geschriebene Wörter übrig («M. Lenoir
  wohnt»), werden sie nicht mehr als Organisation maskiert. Messung unverändert.
- Lässt sich eine weitergeleitete Mail nicht entschlüsseln, sagt ein Hinweis das. Bisher lief
  ihr Rohtext wortlos weiter, und die Namen darin waren nicht geprüft (G3).

### Oberfläche
- Lässt sich die Datei mit den Einstellungen nicht lesen, sagen die Einstellungen das. Bisher
  galten still die Vorgaben, wie wenn es keine Datei gäbe (Gemini G7).
- Wer Organisationen oder Funktionen dauerhaft im Klartext lässt, bekommt vorher einen
  Hinweis: Das Modell zieht manche Namen in einen Treffer «Name, Funktion, Firma», und diese
  Namen bleiben dann lesbar. Auf 2000 Übungstexten waren es 375 Namensteile (G13).
- Professionellere Formulierungen in Menüs, Meldungen, Hilfe, Impressum, Willkommen und
  im Startfenster, in allen vier Sprachen. Eine Prüfung hält die Form fest und erreicht jetzt
  auch das Startfenster, dessen Texte in einer eigenen Datei stehen.
- Italienische Knöpfe und Menüpunkte stehen im Infinitiv («Segnalare un problema»,
  «Scaricare», «Cercare aggiornamenti»), wie auf Französisch und Deutsch. Die Befehlsform
  wird von der Prüfung zurückgewiesen.

- «Fehler melden» nennt in der Systeminfo die letzten fünf technischen Fehler: Uhrzeit,
  Schlüssel und Art, nie ihren Text. Wer MASCHERA per Doppelklick startet, hat kein Terminal,
  und diese Zeilen gingen bisher verloren. Sie liegen nur im Speicher und erscheinen nur
  lokal (Gemini Ge24).

### Aufbau

- Der Dokumentleser ist ein Paket statt einer Datei mit 1974 Zeilen: `core/dokumente/` mit
  je einem Teil für Gemeinsames, Mail, die PDF-Wache, den Leseprozess und Word. Alle Namen
  bleiben unter `core.dokumente` erreichbar; der Leseprozess startet aus `leser.py` (Ge1).
- Der Start des Fensters steht in benannten Schritten (Modell, Adresse, Dienst, Fenster,
  Ablagefach) statt in einer Funktion mit 428 Zeilen (G1, Ge3).
- `app/app.py` heisst jetzt `app/oberflaeche.py`. Der alte Name war derselbe wie der Ordner,
  und `from app import …` traf je nach Umgebung das Modul oder den Ordner (Ge2).
- Der Name des Länderpakets steht einmal, als `packs.VORGABE`; Packs werden als Ordner
  gefunden. Dienst, Fenster und Werkzeuge folgen `MASCHERA_PACK`. Wortlisten der
  Nachbearbeitung (Anreden, Titel, Gliederungs- und Firmenwörter, Rollenkürzel) liegen in
  `packs/ch/nachbearbeitung.yaml`, «Häufig» und die Platzhalterfarben der Oberfläche in
  `packs/ch/oberflaeche.yaml`. Werkzeuge mit `--pack` holen ihre Generatoren über den Pack.
  Messung unverändert (Ge4, Opus G2).

### Pakete
- Die Pakete für Windows, macOS, AppImage und Docker installieren ihre Python-Abhängigkeiten
  nur noch aus Sperrlisten (das Flatpak war schon mit Prüfsummen festgelegt): jede Fassung
  fest, jedes Rad mit Prüfsumme (`tools/paket/sperre/`, erzeugt von `tools/paket/sperren.fish`).
  Bisher holte derselbe Bau an zwei Tagen verschiedene Pakete, und ein ausgetauschtes Rad
  wäre nicht aufgefallen (G8, Gemini Ge12). Der Windows-Bau läuft auf einer festen
  Fassung des GitHub-Runners statt auf der jeweils neuesten und maskiert im Rauchtest dieselben
  Referenzbriefe wie beide Mac-Pakete, Zeichen für Zeichen (Gemini Ge22).
- Die SBOM von Windows und macOS kommt aus dem, was im Paket liegt, nicht mehr aus der
  ganzen Bauumgebung (G9, Gemini Ge13).
- Das Docker-Abbild trägt einen signierten Herkunftsnachweis (SLSA): welcher Workflow es
  aus welchem Commit gebaut hat. Das README zeigt die Prüfung (G10).
- Windows, macOS, AppImage und Docker tragen die Lizenztexte aller mitgelieferten
  Python-Bibliotheken in `lizenzen-dritter.txt`, erzeugt beim Bau; im Flatpak stehen sie in
  den Metadaten der einzelnen Bibliotheken. LIZENZ.md und das Impressum nennen PyTorch,
  Flask, transformers und die Schriften mit Namen (Gemini Ge26).
- Docker-Abbild und AppImage lassen das Paket `kernels` weg, wie schon Windows und macOS.
  transformers 5.26 verlangt es, MASCHERA braucht es nicht: es lädt Rechenkerne aus dem Netz
  nach, was MASCHERA ohnehin abschaltet. Auch der Export und der Vergleich des ONNX-Modells
  für den Intel-Mac laden jetzt ohne; ein Probelauf auf GitHub brach dort ab.
- Dependabot schlägt für das Intel-Mac-Paket kein PyMuPDF ab 2.0 mehr vor: Dafür gibt es kein
  Rad für macOS x86_64, der Vorschlag hätte den Bau gebrochen.

### Dokumentation
- Die Webseite hat eine erste Themenseite, «Dokumente vor ChatGPT & Co. schützen», in
  allen vier Sprachen. Jede Startseite verweist auf die Fassung ihrer Sprache. Eine Prüfung
  hält Titel, Beschreibung, Sprachverweise und Anrede fest, auch auf den Startseiten; dabei
  fiel eine französische Stelle auf, die noch duzte.
- Paketgrössen in README und auf der Webseite stimmen wieder: Windows und macOS mit
  Apple-Chip rund 1,5 GB, Flatpak rund 0,4 GB. Eine Prüfung hält README, README.de, Webseite
  und Katalog untereinander gleich (G18).
- Das README zeigt den Ablauf als kurzes GIF, auf Deutsch und Englisch, mit dem erfundenen
  Beispiel der App. `tools/demo_gif.py` nimmt es mit leerer Konfiguration neu auf. Die
  Bildschirmfotos und die Bilder des Willkommensschirms sind neu aufgenommen.

### Prüfungen
- Port-Wahl, Ablagefach und die Wache gegen σ-Vielfache werden aufgerufen, statt Wörter im
  Quelltext zu suchen: der Start läuft gegen einen belegten Port, das Ablagefach entsteht mit
  Qt ohne Bildschirm in allen vier Sprachen (Gegenprüfung G14, Qwen Qw18).
- ESLint prüft die Oberfläche (`tools/eslint.config.mjs`, feste Fassung, ohne `package.json`).
  Er fand eine nie gelesene Variable und eine überflüssige Ausnahme. Erklären zwei Teile
  denselben Namen, bricht er ab: im Browser wäre das ein Fehler beim Laden (Gemini Ge10, Qwen
  Qw2).
- ruff prüft zusätzlich Bugbear und die Fehlerklassen von Pylint. Jeder Treffer ist einzeln
  entschieden: `zip` im Kern verlangt gleich lange Seiten, ein unsichtbares Leerzeichen im
  Quelltext steht als `\u200b` da (G5). CONTRIBUTING.md beschreibt den neuen Aufbau und die
  Regeln (Qwen Qw17).
- Der Abdeckungslauf misst die Typprüfung nicht mehr mit; sie startete mypy unter coverage
  und kostete über eine Minute (Gemini G20). Zwei nie gelesene Parameter in `merge` und
  `spannen_aus_paessen` sind entfernt (Gemini G8).
- Der Testläufer zeigt bei einer übersprungenen Prüfung den ganzen Grund, nicht nur die
  Überschrift davor. Die Prüfung langer Dokumente findet den Tokenizer auch im
  Trainingsordner und läuft damit in jedem Klon mit Modell (G15).

### Sicherheit

- Im Fenster gehört die Schnittstelle nur noch der eigenen Oberfläche: Jeder Start erzeugt
  einen Sitzungsschlüssel, die Oberfläche trägt ihn als geschütztes Cookie, und andere
  Programme auf demselben Rechner bekommen 403. «Im Browser öffnen» nimmt den Schlüssel
  mit. Server- und Browserbetrieb bleiben, wie sie waren (Qwen G8).
- SECURITY.md nennt die Grenzen und den Weg, eine fehlerhafte Fassung zurückzuziehen
  (Qwen G10).
- Einstellungsdateien werden atomar geschrieben: erst eine Ersatzdatei, dann ausgewechselt.
  Bricht das Schreiben ab, bleibt die alte Datei ganz (Gemini G16).
- Der lokale Dienst antwortet nicht mehr auf den Namen `0.0.0.0`. Unter Linux und macOS
  konnte eine fremde Webseite ihn über diese Adresse erreichen (Gemini G16).
- Regeln, Vorlagen, Vorlieben und Einstellungen sind nur noch für den Anwender lesbar (Ordner
  0700, Dateien 0600). Bisher entstanden sie mit den Vorgaberechten, meist für alle Benutzer
  der Maschine lesbar. Mit `compose.yaml` ist `/tmp` im Container nicht mehr ausführbar (Ge16).
- Der Start prüft auch die Gewichte des Modells gegen das Manifest, nicht nur die kleinen
  Dateien. Die Prüfung läuft neben dem Laden und kostet kaum Zeit; ein ausgetauschtes
  Gewicht bricht den Start ab (G11). Das Intel-Mac-Paket mit seinem ONNX-Modell ist
  stattdessen über `SHA256SUMS` gedeckt.
- Für das Intel-Mac-Paket stehen alle bekannten Lücken seiner PyMuPDF 1.28.2 mit ihrer
  Erreichbarkeit im Kopf von `tools/paket/requirements-pdf-macos-intel.txt` und in EN-033;
  das README nennt die zwei, die MASCHERA erreichen kann (G22).
- Fehlermeldungen an die Oberfläche tragen nur noch den eigenen Satz, nicht den Text einer
  Ausnahme (CodeQL «Information exposure through an exception»). Eine Prüfung in den
  Oberflächentests baute einen regulären Ausdruck mit einem wirkungslosen Ersetzen (CodeQL).

## 2.7.0 (4.12.2026)

### Erkennung (Rückmeldung 2.12.2026)
- Aktenzeichen wurden oft nur in Stücken maskiert: von «526.4-1441/3/2/1» blieben die
  Ziffern stehen, verdeckt waren Strich und Schrägstrich. Trifft das Modell ein Stück einer
  Kennung, wird es jetzt auf die ganze Nummer ausgedehnt; ein blosses Satzzeichen fällt weg.
  Dazu ein Muster für jede Form hinter ihrem Etikett («Aktenzeichen», «Az.», «N° de
  dossier», «numero d'incarto» …), auch auf der Zeile darunter. Eine neue Prüfachse deckt
  540 Formen ab.
- Modelltreffer verlieren Satzzeichen am Rand («, TPL Rechtsetzung» wird «TPL Rechtsetzung»),
  und ein Treffer aus einem blossen Punkt wird nicht mehr maskiert.
- Rollenkürzel wie «PL» oder «PO» heissen Funktion (`JOBTITLE`), nicht Organisation. Ein
  Personenkürzel direkt nach einem Namen («Petra Arnold, PA») heisst Name, nicht E-Mail.
- Weniger zu viel maskiert: ein Artikel, eine Anrede oder ein allgemeines Personenwort allein
  («Der», «Le», «Mme», «Kollegin», «Consœur») wird nicht mehr maskiert, ausser direkt neben
  einem Namen («Tom Le»). Kürzel in Grossbuchstaben bleiben («ET»). Schwelle für Strassen
  0,10 statt 0,30: zwei Lecks weniger in den Übungstexten. Die Messung weist «falsche Art»
  und «wirklich zu viel» getrennt aus.
- Messung: Satzzeichen neben einem Platzhalter (Anführungszeichen, Bindestrich, Komma) zählen
  nicht mehr als Leck, nur offene Buchstaben und Ziffern. Mit 2000 Übungstexten: Leckrate
  0,14 % (347 Lecks; nach alter Zählung 403, bei 2.5.1 398), Gesamtnote 0,902 statt 0,899,
  2685 statt 2767 Stellen zu viel maskiert. Kein Buchstabe und keine Ziffer bleibt durch die
  neuen Regeln neu offen (über alle 2000 Texte verglichen).
- Ein Beruf, den das Modell erkennt, bleibt maskiert, auch wenn eine Organisation daneben
  einen Teil davon beansprucht. Vorher fiel er ganz weg und sein Anfang («Sostituto
  verificatore», «Analyste») stand im Klartext. Synthetisch sinken die Lecks von 343 auf 59
  (Leckrate 0,14 → 0,08 %), im Protokoll-Prüfset von 24 auf 20; auf den Golddokumenten
  bleibt es bei 6, mit vier Übermaskierungen mehr.
- Schwellen für Alter (0,30) und Orte (0,40), gewichtet kalibriert: ein Alter wie «(65)» hinter
  einem Namen blieb im Klartext. Synthetisch 59 → 35 Lecks, Gold und Protokolle unverändert.
- Gliederungswörter von Sitzungsunterlagen («Traktanden», «Protokoll», «Beilagen»,
  «procès-verbal», «verbale», «agenda» …) werden allein nicht mehr maskiert, auch in
  Grossbuchstaben, und Feldbezeichnungen wie «Vorsitz» auch direkt vor einem Namen. In einem
  längeren Namen bleiben sie Teil davon.
- Ein Name nach einem Titel oder einer Anrede («Dr. Marco Berset», «Prof. Elena Rossi»,
  «Maître Olivier Favre», «l'Avv. Matteo Fontana», «Herr Dr. Peter Muster») heisst Name,
  auch wenn das Modell Organisation oder Funktion sagt. Vorher war er zwar maskiert, stand
  aber ganz im Klartext, sobald Organisationen im Klartext bleiben sollten. Ebenso ein
  einzelnes Wort als Organisation direkt nach einem Vornamen, und ein Kürzel aus den
  Anfangsbuchstaben des Namens davor («Beatrix Ammann (BA)»). Ein Punkt am Anfang eines
  Treffers fällt weg. Gold 6 Lecks wie vorher, Gesamtnote 0,754 → 0,757; synthetisch 35
  Lecks wie vorher, Gesamtnote 0,899 → 0,900 (Gegenprüfung 4.12.2026).
- Die Sicherheit einer Fundstelle bleibt sichtbar, wenn ihre Art nachträglich korrigiert
  wurde (vorher leer).

### Oberfläche (Rückmeldung 2.12.2026)
- Viele Leerzeilen hintereinander, wie sie Mails und PDF mitbringen, werden zu einem Absatz
  zusammengefasst: höchstens eine Leerzeile am Stück, auch Zeilen aus blossen Leerzeichen.
  01 zeigt danach denselben Text.
- Im sehr schmalen, hohen Fenster wird eine Kachel nicht höher als im Hochformat 3 zu 5.
- «Fehler melden» öffnet einen Dialog statt GitHub: was in eine Meldung gehört, die Warnung vor
  echten Personendaten und die Systeminfo. «Kopieren und GitHub öffnen» kopiert sie und öffnet
  eine Vorlage für die Meldung; die Systeminfo geht nicht in der Adresse mit. Der eigene
  Eintrag «Systeminfo» aus 2.6.0 ist darin aufgegangen.
- Im eigenen Fenster funktioniert «Speichern und neu starten» wieder. Die Verbindung zwischen
  Fenster und Oberfläche brach an der eigenen Sicherheitsregel ab, und der Knopf sagte nur
  «gilt nach dem Neustart». Die Regel bleibt streng; geändert ist die Verbindung.

Umbau ohne sichtbare Änderung, aus der Gesamtanalyse (G1 bis G3). Dazu alles aus 2.6.0, das
nicht einzeln veröffentlicht wurde.

### Aufbau
- Dokumentleser (`core/dokumente.py`), Mitschreiber (`core/mitschreiber.py`) und torch-Läufer
  (`core/inference.py`) liegen im Kern. Der Dienst importiert nichts mehr aus `tools/`, und
  keine Verpackung nimmt einzelne Dateien daraus mit.
- `app/serve.py` ist von 1336 auf rund 400 Zeilen geschrumpft: die Wachen vor und nach jedem
  Endpunkt, die Antworthilfen und die Endpunkte in drei Gruppen (System, Maskieren,
  Einstellungen) stehen in eigenen Dateien `app/dienst_*.py`.
- `app/fenster.py` ist von 1974 auf rund 500 Zeilen geschrumpft: Startseite, Infobereich und
  Neustart, der Dialog «Modell holen» und die Portwahl stehen in `app/fenster_*.py`.
- `app/static/maschera.js` (8044 Zeilen) ist in neun Teile unter `app/static/js/` zerlegt:
  Beschriftungen, Grundlagen, maskierter Text und Kontextmenü, Einstellungen, Menü,
  Ansicht, Horcher, Vokabular, Start. Sie laufen als gewöhnliche Skripte wie vorher die
  eine Datei; die Reihenfolge steht nur in `index.html`.
- Kern und Dienst importieren den Schweizer Pack nicht mehr fest: Prüfsummen, Generatoren
  und Verzeichnis kommen über den Pack-Lader, die IBAN-Prüfung liegt als internationale
  Regel im Kern. Ein zweiter Pack bringt den Schweizer nicht mehr mit. Was der Kern je Tag
  wissen muss (Gewicht eines Lecks, Kennung, Weiterverfolgen im Dokument), steht als Feld
  in `taxonomy.yaml` statt als Liste im Code; der Generator für Übungstexte liegt im Pack.
  Auch die Gruppen der Tags (Person, Anschrift, Amtlich …) kommen aus dem Pack über
  `/api/tags`; die Oberfläche kennt keinen Tag mehr beim Namen, um ihn einzuordnen.
- `tools/kalibriere_schwellen.py` schlägt Schwellen nach dem Gewicht der Lecks vor, wie die
  Leckrate rechnet, nicht nach ihrer blossen Zahl.
- `tools/run_tests.py` kennt `--nur`, `--streng` und `--abdeckung`. Vor einer Auslieferung
  hält eine übersprungene Prüfung an, statt als bestanden zu gelten.
- Die synthetische Messung verlangt jede Namensliste, die der Fingerabdruck nennt, und gibt
  den Fingerabdruck aus; vorher lief sie mit unvollständigen Listen still weiter.
- Der Start von der Kommandozeile steht einmal (`app/dienst_start.py`) statt in `app.py` und
  `serve.py` doppelt. Geprüft wird er am Verhalten: die Einstiege werden wirklich gestartet,
  ebenso der WSGI-Einstieg für den Serverbetrieb.
- Die Abdeckung der Prüfungen ist messbar (`run_tests.py --abdeckung`, auch in
  Unterprozessen): 79 % von `app`, `core` und `packs`; am wenigsten das Desktop-Fenster.
- Die Orte von Einstellungen, Vorlagen, Klartext-Vorlieben und Regeln werden beim Zugriff
  bestimmt statt beim Laden des Programms. Die Schalter gegen Telemetrie und Netz der
  Bibliotheken stehen einmal (`core/umgebung.py`) statt in vier Einstiegen, und geprüft wird,
  dass sie beim ersten fremden Paket wirklich gesetzt sind.
- ruff prüft zusätzlich Importe nach Code, pauschale `except` und überflüssige `noqa`;
  265 veraltete Unterdrückungen sind weg, die übrigen tragen ihren Grund.
- Die Schnittstelle eines Packs steht als Typ (`packs.Pack`), und jede Signatur in `app/`,
  `core/` und `packs/` trägt Typen; ruff hält das fest, und mypy prüft, dass sie zueinander
  passen. Dabei fielen falsche ältere Angaben auf und sind korrigiert.
- Ein Release baut erst, wenn die Testsuite und ruff auf genau dem getaggten Commit grün
  sind. Vor der Auslieferung laufen die Prüfungen zusätzlich auf dem öffentlichen Stand: eine
  Oberflächenprüfung las eine Datei, die nur im Entwicklungsbaum liegt, und war in jedem
  frischen Klon rot (Gegenprüfung 4.12.2026).
- Docker-Abbild und AppImage lassen Testprogramme und Header von torch weg (rund 170 MB),
  die MASCHERA nie lädt.
- transformers 5.26 lädt ohne Angabe Rechenkerne vom Hub nach (Paket `kernels`). MASCHERA
  schaltet das ab (`use_kernels=False`, `USE_HUB_KERNELS=NO`), und die Windows- und
  Mac-Pakete lassen `kernels` ganz weg; eingefroren liess es sie nicht starten.
- Neue Prüfung im echten Browser: Konsole ohne Fehler, versteckte Teile wirklich unsichtbar,
  Tabulatortaste bleibt im Dialog, Fokusrahmen, Beispiel maskiert, Handybreite ohne
  seitliches Rollen.
- Die Sicherheitsregel nennt keine IPv6-Adresse mehr als Quelle; der Browser meldete sie bei
  jedem Laden als ungültig.

## 2.6.0 (nicht einzeln veröffentlicht)

Korrekturen aus zwei Gesamtanalysen durch zweite Modelle: Google Gemini Neon in Antigravity
und lokal Qwen3.8-27B in Unsloth Studio. Nachgestellt und umgesetzt mit Claude Code
(Claude Opus 5.5). Jeder Befund wurde am Code nachgeprüft und hat eine eigene Prüfung.

### Erkennung
- Eine AHV-Nummer mit falscher Prüfziffer wird maskiert, wenn ein AHV-Etikett auf derselben
  Zeile steht («AHV-Nr.», «N° AVS», «Sozialversicherungsnummer»). Ein Tippfehler macht sie
  nicht zu etwas anderem. Ohne Etikett entscheidet weiter die Prüfziffer.
- Eigene Regeln brechen nach 2 Sekunden je Regel und Text ab, statt den Dienst aufzuhalten
  (`(xy|xyxy)+!` kam an allen Vorprüfungen vorbei). Die Vorprüfung beim Speichern
  erkennt auch wiederholte Stücke aus mehreren Zeichen.

### Dokumente
- Word: Ein Teil, der sich nicht entpacken lässt, wird als nicht gelesen gemeldet, statt
  dass die Hinweise auf Kopfzeilen, Kommentare und Links still wegfallen.
- Mehrere Dateien in einer Anfrage werden abgewiesen, statt still nur die erste zu lesen.

### Sicherheit
- Die Fehlerseite des Desktop-Fensters setzt den Fehlertext nicht mehr als HTML ein und
  hat eine eigene Content Security Policy.
- Der torch-Läufer bricht ohne Labelvertrag ab. Beim Start werden Vertrag, Tokenizer und
  Konfiguration des Modells gegen die Prüfsummen im Manifest gehalten.
- Der Sockel für den Einmal-Start liegt in einem privaten Ordner (0700, Sockel 0600).
- Die Herkunft einer Anfrage wird ohne Rücksicht auf Gross- und Kleinschreibung verglichen.

### Oberfläche
- Ohne Wörterbuch heisst es nicht mehr «endgültig anonymisiert», und die Willkommensseite
  verspricht nicht mehr, die KI sehe deine Daten nie. Beides ist ehrlicher: was übersehen
  wurde, steht weiter im Text.
- Das Impressum nennt die Datenquellen der Namenslisten und die Werke Dritter.
- Mit der Tastatur zeigt ein Rahmen, welches Textfeld den Fokus hat; in Dialogen bleibt
  Tab im Dialog.
- Neu im Menü: «Systeminfo» für Fehlerberichte (Fassung, Paket, System, Modell; kein Text,
  kein Pfad).
- Eine kaputte Datei mit Vorlagen oder Klartext-Tags wird angezeigt, statt wie keine
  auszusehen.

### Bau und Auslieferung
- Das Docker-Abbild bekommt seine Namen erst, wenn das Release steht; trivy hält das
  Release bei einer Lücke mit Korrektur an. Das Grundabbild steht auf einem festen Digest.
- `SHA256SUMS` ist mit cosign signiert; SBOMs auch für Windows und beide Mac-Pakete.
- Die AppImage trägt ihre Update-Angabe im GitHub-Format (`gh-releases-zsync`). Gear Lever
  und der CachyOS-Paketinstaller merken sich damit die GitHub-Quelle.
- `ruff` prüft bei jedem Push.
- Die synthetische Messung bricht ohne gebaute Namenslisten ab, statt den Notvorrat zu messen.

### Dokumentation
- Neu: `CONTRIBUTING.md` und ein Vorgehen zum Zurückziehen eines Releases.
- Etwa fünfzehn Stellen, an denen Doku und Code auseinanderlagen, korrigiert.

## 2.5.1 (28.11.2026)

Korrekturen aus unabhängigen Gegenprüfungen durch ein zweites Modell, Google Gemini 4 Neon High in
Antigravity. Nachgestellt und behoben mit Claude Code (Claude Opus 5.5).
Jeder Befund wurde am Code nachgestellt und hat eine eigene Prüfung bekommen.

### Sicherheit
- PDF: PyMuPDF 2.2 mit Brotli 1.2.1, das die Lücke CVE-2026-111497 nicht mehr hat. Nur der
  Kern wird installiert, ohne die Zusatzpakete, die onnxruntime mitbrächten. Ausnahme ist das
  Intel-Mac-Paket: Für Intel-Macs gibt es PyMuPDF 2.x nicht, dort bleibt 1.28.2 wie in 2.5.0,
  geschützt durch die Vorprüfung und den eigenen Leseprozess.
- PDF werden in einem eigenen Prozess gelesen, mit Zeitgrenze, unter Linux und in Docker auch
  mit Speichergrenze. Ein Inhalt,
  der den Leser hängen lässt oder aufbläht, bricht dort mit Meldung ab.
- Eine zweite Gegenprüfung fand fünf weitere Wege an der Vorprüfung vorbei (Prozentzeichen
  in einem String, Klammern im Filter-Array, Kommentar vor `stream`, `%/Encrypt` als
  Kommentar, Prädiktor im Objektstrom). Alle geschlossen; der Schutz bleibt als zusätzliche
  Schicht.
- PDF: Seiten nur mit Bild (Scan) neben Textseiten, Notizen, eingebettete Dateien und
  Metadaten werden gemeldet statt still übergangen.
- PDF: Der Schutz gegen die Brotli-Lücke in MuPDF (CVE-2026-111497) liess sich umgehen.
  Ein Objektstrom, dessen Filter über `/F` auf ein Objekt zeigt, und ein zweiter, mit
  Prädiktor gepackter Objektstrom brachten MuPDF dazu, schon beim Öffnen Brotli zu
  entpacken. Ein Verweis mit `/F` im Kopf eines Stroms wird jetzt abgewiesen, und
  `stream` mit blossem CR wird erkannt.
- Word: Eine `.docx` mit gefälschter Grössenangabe im ZIP konnte den Arbeitsspeicher
  füllen. Der Inhalt wird jetzt stückweise mit fester Grenze ausgepackt.
- Eine fremde Webseite im selben Browser konnte Anfragen an MASCHERA schicken, etwa
  «Nach Updates suchen» oder einen langen Lauf. Lesen konnte sie die Antwort nicht.
  POST und PUT von fremden Seiten werden jetzt mit 403 abgewiesen.
- Falsche Eingaben an der API (eine Liste statt eines Objekts, Zahlen statt Tags)
  führten zu einem Absturz mit 500. Jetzt kommt eine Absage mit Grund.
- Fehlermeldungen beim Lesen von Word-Dateien nennen nur noch den Dateinamen, nicht den
  Pfad auf dem Server.
- Bei den gespeicherten Vorlieben galt `"auch_bspd": "false"` als Ja. So liessen sich
  besonders schützenswerte Tags ohne Bestätigung dauerhaft auf Klartext stellen. Jetzt
  dieselbe Lesart wie beim Maskieren.
- gunicorn ab 27.0 (CVE-2024-6827, HTTP Request Smuggling unter 23.0; dazu zwei Fehler im
  ASGI-Teil bis unter 27.0, den MASCHERA nicht nutzt). Das Flatpak trug noch 26.2.
- Hugging Face wird an allen Einstiegen ausdrücklich offline geschaltet. Gemessen hat
  MASCHERA auch vorher nicht nachgefragt; jetzt gilt es auch für Flatpak, Windows und macOS.

### Erkennung
- IBAN: auch klein geschrieben, mit ungleichen Gruppen (`CH93 00762011623852957`) und in
  der deutschen Form (`DE89 37040044 0532013000`). Eine ausländische IBAN, die das Modell
  findet, wird nicht mehr als «Prüfsumme ungültig» verworfen.
- E-Mail-Adressen mit Umlauten und Akzenten (`andré.brülhart@…`, `info@müller-bau.ch`).
  Bisher blieb der Teil vor dem ersten Umlaut stehen.
- Telefon mit `(0)` nach der Landesvorwahl (`+41 (0)44 500 12 34`).
- AHV-Nummer mit Bindestrichen oder Schrägstrichen, Kontrollschild in zwei Gruppen (`ZH 123 456`),
  Kreditkarten von Amex und Diners, Postleitzahl vor einem Ort mit Akzent (`1024 Écublens`).
- Überlappen sich zwei Funde, bleibt der nicht überdeckte Rest des unterlegenen
  maskiert. «Plaque VD 12345»: Das Modell las «Plaque VD» als Organisation, und «12345»
  blieb stehen.
- Eine feste Sammlung von Schreibweisen in vier Sprachen wird bei jedem Lauf der
  Prüfungen mit dem Modell gemessen.
- Gemessen mit dem Befehl aus dem README auf 2000 synthetischen Texten: Leckrate 0,15 %
  statt 0,16 % (398 statt 426 Lecks), F1 0,900. Die Golddokumente bleiben bei 6 Lecks.

### Dokumente
- Word wird wie PDF in einem eigenen Prozess mit Zeitgrenze gelesen (Speichergrenze unter
  Linux und in Docker). Eine
  Datei von wenigen KB konnte mit verschachtelten Tabellen oder einer Million leerer
  Elemente Gigabyte belegen.
- Word: Verschachtelte Tabellen erscheinen einmal statt vervielfacht, Zellen in
  Formularfeldern werden gelesen, Textfelder zeilenweise und nicht doppelt, ein
  geschützter Bindestrich bleibt ein Bindestrich, Strict Open XML wird gelesen.
  Dokumenteigenschaften, eingebettete Dateien, Diagramme, Bilder, gelöschter Text und
  Feldbefehle werden gemeldet; zwei gleichnamige Dokumentteile und beschädigte oder
  verschlüsselte Dateien werden abgewiesen.
- E-Mail: auch `Reply-To`, `Sender`, `Bcc` und `Resent-*`, jede Kopfzeile auch mehrfach.
  Weitergeleitete Mails werden ganz gelesen, auch als HTML oder base64; Kalender und
  Visitenkarten kommen mit, Anhänge ohne Namen werden gemeldet. HTML liest der Parser der
  Standardbibliothek: «Hans Muster <hans@example.ch>» und «< 500 CHF … >» verlieren nichts
  mehr, und Inline-Tags zerreissen keine Wörter. `iso-8859-1` wird wie Windows-1252
  gelesen, ein einzelnes falsches Byte in UTF-8 kippt nicht mehr den ganzen Text, und
  Binäres am Ende eines Teils schneidet die folgenden Teile nicht mehr mit ab.
- `.mbox` mit UTF-8-Kennung verliert die erste Nachricht nicht mehr.
- Outlook (`.msg`): `Bcc`, `Reply-To`, `Sender`, die SMTP-Adressen von Absender und
  Empfängern; jeder Anhang wird gemeldet.
- Eine leere Mail nennt ihren Grund (nur Bild, nur RTF) statt «Der Text ist leer».
- Eine Binärdatei ohne oder mit falscher Endung wird abgewiesen statt als Zeichensalat
  gelesen. Text in UTF-16 wird richtig gelesen.
- Word: Text in Inhaltssteuerelementen (Formularfelder, Deckblätter, Adressblöcke) wird
  gelesen. Endnoten werden gemeldet, wenn sie nicht gelesen werden.
- E-Mail: alle Klartextteile und weitergeleitete Mails samt Absender werden gelesen.
  HTML nur noch, wenn es keinen Klartext gibt.
- Outlook (`.msg`): Datum und Adresse des Absenders werden gelesen.

- Eine Familienrolle direkt vor einem Namen («ma fille Léa», «mon beau-frère Marc») blieb
  stehen, wenn das Modell ein Stück des Namens mit zur Rolle zählte. Jetzt bleibt die Rolle
  maskiert.

### Eigene Regeln
- Einträge einer Wortliste mit Satzzeichen am Rand («Dr.», «C++») treffen. Vorher trafen
  sie nie.
- Eine Regeldatei, die nur eine Liste ist, wird abgewiesen. Vorher galt sie still als «keine
  Regeln» und überschrieb beim Speichern die bestehende.
- Ein Platzhalter muss mit einem Buchstaben beginnen. `[2026Fall_1]` wurde vergeben, aber
  beim Zurückwandeln nicht erkannt.
- Zwei Regeln mit demselben Platzhalter werden abgewiesen. Vorher landeten beide Werte
  unter `[Fall_1]`, und das Zurückwandeln setzte den falschen ein.
- `max_distance` zählt Wörter zwischen Etikett und Wert, wie beschrieben, nicht Zeichen.
- `letter_digits` mit `min`/`max` trifft die verlangte Zahl Ziffern.

### Gegenprüfung in einem Durchgang (alle acht Bereiche)
- PDF: vier weitere Wege an der Vorprüfung vorbei geschlossen (verschachtelte Strings, lange
  Filterlisten, Köder für `/Encrypt`, Prädiktor vor `/Type`). Gescannte Seiten auch neben
  einer Seitenzahl, Mail-Links, Autoren von Markierungen und XMP-Metadaten werden gemeldet.
- Word: Formeln und Formen auch im Strict-Format werden gelesen, ein Textfeld klebt nicht
  mehr am Text danach; einfache Felder, Datenbindungen, Bausteine, Dokumentvariablen und
  Link-Ziele werden gemeldet; `word/Document.xml` neben `word/document.xml` wird abgewiesen.
- E-Mail: HTML ohne `</head>` verliert den Rumpf nicht mehr, Mail-Links und Bildtexte kommen
  mit, ein leerer Klartext verdrängt das HTML nicht, Kalender in Alternativen werden gelesen,
  Unzustellbarkeitsmeldungen lesbar, weitergeleitete Mails in quoted-printable behalten ihren
  Kopf, gemischt kodierte Kopfzeilen werden ganz entschlüsselt, dazu `Return-Path`,
  `Delivered-To` und `X-Original-To`.
- Erkennung: IBAN über `\r\n` und mit ` - `, UID klein geschrieben, QR-Referenz und
  Kreditkarte mit Punkten oder Bindestrichen, Beträge mit nachgestellter Währung («280 CHF»,
  «350.- Fr.», Euro), ZSR mit Punkt, E-Mail mit Apostroph.
- Eigene Regeln: Wertformen halten `min`/`max` und bleiben auf der Zeile, zu einem Etikett
  gehört ein Wert, `ignore_case` gilt auch für `regex`, `not_after` nur davor, geschachtelte
  Quantoren und YAML-Verweise werden abgewiesen, ein falscher Feldtyp ist eine Absage statt
  eines Absturzes, Platzhalter dürfen Unterstriche tragen und kollidieren unabhängig von der
  Schreibweise mit dem Pack.
- Server: ein kaputter `Origin` gibt 403 statt 500, `ohne` muss eine Liste sein, Antworten
  nennen Pfade ohne Heimordner, Dienste und Adresse in den Einstellungen werden genauer
  geprüft, kein Zugriffsprotokoll mehr.
- Oberfläche: Von Hand maskieren beschädigt keine bestehenden Platzhalter mehr, Entfernen im
  Vokabular fragt bei besonders schützenswerten Daten nach, «Neu» leert auch das
  Bearbeitungsfeld, zuletzt verwendete Tags gelten nur für die Sitzung.
- Pakete: Die Mac-Pakete tragen die Lizenztexte; ein Modell-Download bricht ab, sobald er
  grösser wird als angekündigt. Startet das Windows-Programm im Release-Lauf nicht, hält das
  Release an; die Fassungen mit torch brechen ab, wenn onnxruntime in der Bauumgebung liegt.

### Letzte Gegenprüfung (auch die mittleren und geringen Befunde)
- Word: ein einziger Hauptteil `word/Document.xml` wird gelesen statt abgewiesen. Link-Ziele
  werden ohne Rücksicht auf die Schreibweise und auch in UTF-16 gemeldet (`MAILTO:`, `tel:`,
  `https://`), ebenso Kopf- und Fusszeilen unter jedem Dateinamen, Autoren der
  Änderungsverfolgung und Alternativtexte von Bildern.
- E-Mail: Eine `.eml` mit UTF-8-Kennung am Anfang wird als Mail gelesen statt als Rohtext.
  In `multipart/alternative` kommt jede Fassung mit, die Wörter trägt, die in der
  gewählten fehlen; ein Klartext «Siehe HTML» liess sonst den Namen im HTML-Teil weg.
- Beträge mit Punkt als Tausendertrenner («EUR 12.500,00»), mit einer Dezimalstelle
  («CHF 125.5») und mit «Frs.» werden ganz maskiert.
- Server: Einstellungen mit «²» als Zahl, mit 100.0 als Schriftgrösse oder mit Steuerzeichen
  in einer Adresse werden abgewiesen statt mit 500 beantwortet oder gespeichert. Eine
  Regeldatei, die nicht UTF-8 ist, gibt eine Absage mit Grund; Meldungen zu Regeln nennen
  den Text des YAML-Lesers nicht mehr. Antworten der Schnittstelle tragen
  `Cache-Control: no-store`. `auch_bspd` gilt nur bei einem echten Ja; «faux», «non» oder
  eine Liste bestätigen nichts.
- Eigene Regeln: Muster, die leeren Text treffen (`foo|`), und Muster, die bei
  wiederholten Zeichen exponentiell rechnen (`(b|bb)+z`), werden abgewiesen, ebenso
  Platzhalter, die sich nur in der Schreibweise unterscheiden, und negative Abstände.
- Oberfläche: «Neu» leert auch den letzten Tipp, den bearbeiteten Endtext und die zuletzt
  gesetzten Tags. Halbe Platzhalter nach dem Einfügen werden wieder gemeldet, mehrteilige
  mit Markdown-Rückstrichen ergänzt, und Endungen wie `_1aa` gelten wie im Server.
- Pakete: Das Abbild schreibt kein Zugriffsprotokoll mehr. Alle Starter setzen die vier
  Schalter gegen Telemetrie und Nachladen. Die AppImage trägt kein pip mehr, das Flatpak
  kein gunicorn.
- Prüfungen: Variantengeneratoren erzeugen alle Kombinationen für Nummern (Art,
  Trennzeichen, Sprache), Mail-Verschachtelungen und Schreibweisen des PDF-Filters, statt
  einzelne Fälle zu prüfen.

### Oberfläche
- Untereinander ist jede Kachel fest vier Fünftel des freien Platzes hoch, leer wie
  gefüllt und bei jeder Fensterhöhe; von der nächsten ist das letzte Fünftel zu sehen.
  Was nicht passt, rollt in der Kachel. Vorher wuchs eine gefüllte Kachel über ihre
  Mindesthöhe hinaus, besonders auf hohen Handys (21:9).
- Nebeneinander stehen die fünf Schritte in der Mitte, «Neu» bleibt links.

### Behoben
- Wer ein besonders schützenswertes Tag bestätigt auf Klartext gestellt hatte, konnte
  danach nicht mehr maskieren: jeder Lauf endete mit einer Absage.
- Der Vertrauenswert einer Fundstelle konnte vom vorigen Dokument stammen, wenn beide
  gleich viele Modellspannen hatten.
- In der Oberfläche zeigen eigene Regeln wieder ihren gepunkteten Rahmen, und Treffer mit
  Prüfziffer heissen «durch Prüfziffer bestätigt».
- Die Portsuche prüft die folgenden 50 Ports, wie beschrieben, nicht 49.
- Prüfungen, die mangels gebauter Nomenklatur Teile auslassen, melden das, statt als
  bestanden zu gelten.
- Die Prüfungen laufen auch in einem Quellexport ohne `.git`.

## 2.5.0 (2026-11-27)

MASCHERA erkennt Berufs- und Funktionsbezeichnungen und Familienbeziehungen als eigene Tags.

### Neu
- Tag `JOBTITLE` (Berufsbezeichnung): «Projektleiterin», «Amtschef», «cheffe de projet»,
  «Head of Legal». Bisher erkannte das Modell solche Bezeichnungen teils als Organisation,
  teils als Namen und meist gar nicht. In «Projektleiterin, Bundesamt für Justiz» sind es
  jetzt zwei Stellen: die Funktion und die Organisation. Maskiert wie alle anderen Tags,
  in den Einstellungen unter «Person» auf Klartext umschaltbar.
- Wörter, die Beruf und Nachname zugleich sind (Schreiner, Maler, Berger, Tanner), lernt
  das Modell in beiden Rollen und entscheidet am Zusammenhang.
- Quellen der Berufsbezeichnungen: CH-ISCO-19 mit Berufsverzeichnis des Bundesamts für
  Statistik (v1.2.4), für Englisch zusätzlich ESCO. This service uses the ESCO
  classification of the European Commission. Beide Listen sind für MASCHERA angepasst
  (gefiltert und ergänzt).
- Tag `FAMILYROLE` (Familienbeziehung): Vater, Mutter, Grossmutter, Kindsvater, Ehefrau,
  Götti, auch Beistand und Vormund. In Akten der Justiz, der KESB oder der Psychiatrie
  führt die Beziehung zusammen mit dem Umfeld auf die Person. Maskiert, unter «Person»
  auf Klartext umschaltbar.
- Die neuen Tags maskieren nur zusätzlich: Das Modell entscheidet sie getrennt von den
  bisherigen, und bei einer Überschneidung hat das bisherige Tag Vorrang. Die bisherigen
  Tags erkennen weitgehend wie in 2.4; das alte Modell hielt sie beim Lernen fest, nur
  Namen in Protokollköpfen durften sich ändern.
- Rechtsklick auf ID oder Typ im Vokabular öffnet dasselbe Menü wie im maskierten
  Text: Typ ändern oder Maske entfernen. Im Menü steht ein Hinweis, dass ein anderes
  Tag den Typ ändert.
- Im Rechtsklickmenü stehen die zuletzt verwendeten Tags ganz oben.
- Neuer Dialog «Bedienung» mit kleinen Szenen: Maske setzen, Typ ändern, Maske
  entfernen, im Text und im Vokabular. Die Szenen zeigen das echte Menü und das echte
  Vokabular, der Zeiger trifft das Wort, das Wort bleibt bis zur Wahl sichtbar, und das
  Kreuz wird rot wie in der App. Der Dialog erscheint eine Sekunde nach dem
  ersten Maskieren, bis «Nicht mehr anzeigen» gesetzt ist, und steht im Burgermenü.
  Auf dem Handy ist die Szene hoch genug für das ganze Menü, und der Text läuft nicht
  mehr rechts aus dem Dialog.
- Neuer Menüpunkt «Versionshinweise»: je Fassung die Neuerungen, derselbe Text wie bei
  den Releases auf GitHub, in allen vier Sprachen. Er reist mit dem Paket; die App holt
  dafür nichts aus dem Netz.

### Geändert
- Das vergrösserte Vokabular nimmt die volle Höhe statt der vollen Breite und gleitet
  ohne Versatz in die Mitte.
- Das Vokabular sortiert die Platzhalter natürlich: `DATE_2` vor `DATE_10`.
- «Neu» steht oben vor den Schritten statt unten in 01. Im schmalen Design steht er nur
  ganz unten, grün wie die anderen Hauptknöpfe.
- Im schmalen Design steht «Leeren» in 04 links; die Hauptaktion steht rechts.
- Im schmalen Design steht «Übernahme in Prompt» auch unter dem Vokabular: wer dort
  korrigiert, geht von dort weiter, ohne zurück nach oben zu rollen. Der Fuss des
  Vokabulars bleibt eine Zeile; wird es eng, zeigen Herunter- und Hochladen nur ihr
  Zeichen.
- Im schmalen Design richtet sich die Höhe der Kacheln nach dem Fenster: in einem hohen
  Fenster stehen die aktuelle und die nächste Kachel gleich hoch ganz im Bild, in einem
  niedrigeren füllt die aktuelle den Bildschirm allein.
- Tooltips an Knöpfen erscheinen über dem Knopf statt unter dem Mauszeiger, wo der
  Zeiger sie verdeckte (etwa «Dienst wählen» in 03).
- Im schmalen Design fehlt im Vokabular die Spalte «Typ»: der Typ steht schon in der
  ID, und der Originalwert bekommt die Breite, damit man ihn lesen kann.
- Die Leeren-Knöpfe in 03 und 04 sehen aus wie in 01: dieselben Farben, beim Überfahren
  rot mit weissem Wort.
- Klammern und Satzzeichen am Rand einer Berufs- oder Familienbezeichnung gehören
  nicht mehr zur Maske («(EGBA)» wird zu «EGBA»).
- Namen in Köpfen von Sitzungsprotokollen («Vorname Nachname, PL; …») erkennt das
  Modell als Personen statt als Organisation. In einem Prüfset aus acht Protokollen
  blieben mit ORG im Klartext beim Testmodell davor 28 Namen offen, jetzt 6. Rollenkürzel (PL, PO,
  Stv. BL) gelten als Berufsbezeichnung, Fachwörter und Systemkürzel nicht.
- Nach «Übernahme in Prompt» leuchtet der Balken in 03 auf, und dort steht, dass der
  Text den Änderungen in 02 folgt; im schmalen Balken kürzer, ohne Umbruch.
- Labelvertrag: 47 Tags und 95 Labels statt 45 und 91, Hash `6abcddcc`. JOBTITLE und
  FAMILYROLE sind angehängt, die ersten 91 Labels sind unverändert. Ein Modell mit dem alten Vertrag
  lädt diese Fassung nicht.
- Neues Modell `ch-v71f` (Hugging Face `semprerudi/maschera-ch-v71f`, MIT). Es setzt
  `ch-v63b` fort, statt von vorn zu lernen. An den neun Golddokumenten: 6 Lecks wie
  bisher, Micro-F1 0.757 statt 0.736, 119 statt 95 Stellen zu viel verdeckt. Die
  Flatpak-Fassung lädt das neue Modell beim ersten Start nach Rückfrage, 1.2 GB.

## 2.4.0 (2026-11-23)

MASCHERA läuft jetzt auch auf Intel-Macs. Wie MASCHERA maskiert, bleibt gleich.

### Neu
- Mac-Paket für Intel (`MASCHERA-latest-x86_64.dmg`), ab macOS 13.4 (älteres Ventura:
  zuerst Softwareupdate). Es rechnet
  dasselbe Modell als ONNX FP32 mit onnxruntime 1.23.2, weil es PyTorch für Intel-Macs
  nicht mehr gibt. Gemessen am Golddokument-Testset und an 200 synthetischen Fällen:
  genau dieselben Lecks und Übermaskierungen wie mit PyTorch, kein Vertrauenswert kippt
  an einer Schwelle. Die Erkennung braucht rund 0,8 statt 2,5 GB Arbeitsspeicher (unter
  Linux gemessen). Gebaut wird auf
  dem letzten Intel-Runner von GitHub, den es bis etwa August 2027 gibt.
- Der Bau exportiert das Modell selbst und bricht ab, wenn ONNX an einer Schwelle anders
  entscheidet als PyTorch (`tools/onnx_vergleich.py`). Beide Mac-Pakete starten im Bau,
  maskieren vier Referenzbriefe und werden mit der abgelegten Ausgabe verglichen.

### Behoben
- Das Mac-Paket für Apple-Chips nennt sein Minimum, macOS 14 Sonoma. Bisher stand im
  README «M1 oder neuer», aber 23 Programmdateien (PyTorch, numpy) verlangen macOS 14,
  ohne dass das Paket es nannte; auf macOS 11 bis 13 konnte die App deshalb nicht
  zuverlässig starten. Jetzt meldet macOS einen zu alten Mac. Nach dem Bau prüft der Workflow jede Programmdatei auf Architektur und
  Minimum (`tools/paket/macho_pruefen.py`).

### Geändert
- PDF- und Word-Dateien bis 25 MB statt 10 MB. Darüber antwortet der Server weiter mit
  413 und nennt die Grenze.

### Sicherheit
- PyMuPDF mindestens 1.28 (CVE-2026-3308). Der Rückgriff auf den alten Modulnamen
  `fitz` fällt weg.

## 2.3.3 (2026-11-20)

Bedienung auf dem Handy. Wie MASCHERA maskiert, bleibt gleich.

### Behoben
- Handy: Die Seite sprang nach einem Schritt wieder zurück. Beim Einpassen der
  Kopfzeile wurde sie kurz breiter als der Bildschirm, der Browser zoomte heraus und
  setzte die Rollposition neu, bei jedem Neuzeichnen.
- Handy: Das Vorlagen-Menü ging im selben Augenblick zu, in dem es aufging. Die
  Tastatur, die das Suchfeld holte, verkleinerte das Fenster. Es folgt jetzt dem Knopf
  und geht erst zu, wenn der Knopf das Fenster verlässt oder sich die Breite ändert.
- Handy: Das Vorlagen-Menü war breiter als der Bildschirm und rechts abgeschnitten.
- Mit dem Finger setzt MASCHERA nach «Übernahme in Prompt» und im Vorlagen-Menü keinen
  Cursor mehr in ein Textfeld, damit nicht ungefragt die Tastatur aufgeht.

### Wartung
- docker/login-action 4.8.0, weiter auf den Commit festgelegt.

## 2.3.2 (2026-11-13)

Wichtig für die Sicherheit bei Word-Dateien. Wie MASCHERA maskiert, bleibt gleich.

### Sicherheit
- Word: Eine Dokumenttyp-Erklärung (DTD) kam an der Prüfung vorbei, hinter einem langen
  Kommentar oder in einem UTF-16 kodierten Dokument. Jetzt wird der ganze Teil in jeder
  Kodierung durchsucht, und kaputtes XML bricht mit einer Meldung ab statt mit einem
  Fehler. Gegen aufgeblähte Entities schützt zusätzlich die XML-Bibliothek selbst (seit
  Expat 2.4).

- macOS-Paket auf dem Runner `macos-15` gebaut, GitHub hat `macos-14` abgeschaltet.
- Docker: Jeder Bau holt die Sicherheitsupdates von Debian. Im Basisabbild fehlte der
  zlib-Fix aus DSA-6613-1 (CVE-2026-76844, CVE-2026-85091). MASCHERA nutzt die
  betroffene Funktion nicht.

### Behoben
- Der Befehl zum Prüfen der Signatur des Docker-Abbilds in den READMEs nannte den Tag
  einer alten Fassung und schlug deshalb fehl.

### Wartung
- GitHub-Seite mit Logo, Vorschau und Download-Knöpfen.
- Actions auf neue Fassungen, weiter auf Commits festgelegt, darunter cosign-installer 4.1.3.
- Dependabot schliesst PyMuPDF ab 2 nach Fassung aus, die bisherige Regel griff nicht.

## 2.3.1 (2026-10-31)

**Wichtig für die Sicherheit: bitte aktualisieren.** Wie MASCHERA maskiert, bleibt
gleich.

### Sicherheit
- **Die Prüfung auf Brotli-PDF war in 2.3.0 umgehbar (CVE-2026-111497).** Ein über zwei
  Inhaltsströme einer Seite verteiltes Inline-Bild erreichte den Decoder trotzdem. Jetzt
  werden die Ströme einer Seite auch zusammen geprüft, und ein Text vor dem Filter
  beendet die Suche nicht mehr vorzeitig. Objektströme werden vor dem Öffnen selbst
  gelesen, denn ein Filter konnte sich darin verstecken. Gefunden von der wöchentlichen
  Prüfung und der neuen Prüfung vor jedem Release.

### Behoben
- Eine Ressource, deren Name mit `/Xb` beginnt, konnte ein gesundes PDF abweisen.

### Wartung
- AppImage: PyQt6-WebEngine ab 6.11, damit kein altes Chromium in den Bau kommt.
- Dependabot schlägt PyMuPDF 2 nicht mehr vor, die Fassung bringt Telemetrie mit.

## 2.3.0 (2026-10-31)

**Wichtig für die Sicherheit: bitte aktualisieren.** Dazu erscheint die gesamte
Dokumentation im Repository. Wie MASCHERA maskiert, bleibt gleich.

### Sicherheit
- **PDF mit Brotli-Kompression werden abgewiesen (CVE-2026-111497).** PyMuPDF
  enthält einen Brotli-Decoder mit einer Lücke, die ein präpariertes PDF schon beim
  Auslesen des Textes erreicht. Eine Fassung mit Fix gibt es noch nicht. MASCHERA
  prüft deshalb jedes PDF, bevor es den Decoder erreicht, auch Kurzformen, indirekte
  Filter und Inline-Bilder. Ein abgewiesenes PDF speicherst du mit einem PDF-Programm
  neu, oder du fügst den Text direkt ein. Andere PDF sind nicht betroffen.
- Dependabot meldet jetzt auch Aktualisierungen der GitHub Actions.

### Neu
- **Anforderungskatalog `specs/`:** Ziele, funktionale und nichtfunktionale
  Anforderungen, Architektur, Abläufe als Diagramme, Erkennung, API, Training,
  Oberfläche, Design, Sicherheit, Entscheide und eine Anleitung für den Neubau. Dazu
  ein Testkatalog und Listen, die aus dem Code erzeugt werden. `SPEC.md` und `docs/`
  verweisen darauf.

### Wartung
- Vor jedem Release wird der Katalog nachgeführt, Prüfungen vergleichen seine Werte und
  die Felder der Schnittstelle mit dem Code.

## 2.2.3 (2026-10-28)

Bedienung mit der Tastatur und ein sicherer Bezug der Pakete. Wie MASCHERA
maskiert, bleibt gleich.

### Neu
- **Tab folgt den Schritten.** In der dreispaltigen Ansicht sprang Tab von
  01 zuerst nach 05 und hielt an jedem kleinen Knopf. Jetzt geht es nur über
  Felder und Hauptknöpfe, in der Reihenfolge der Arbeit: Originaltext,
  Maskieren, maskierter Text, Übernehmen, Vorlagen, Prompt, Senden, Antwort,
  Einpflegen, finaler Text, Kopieren, Neu. Shift-Tab geht denselben Weg
  zurück, deaktivierte Knöpfe fallen heraus.
- **Pfeiltasten durch die kleinen Knöpfe.** Hat ein Knopf einer Kachel den
  Fokus, erreichen ← und → die übrigen: Leeren, Kopieren, Herunterladen,
  Vergrössern, Beispiel, Vokabular.
- **Datei öffnen mit der Tastatur:** Die Ablage in 01 ist erreichbar, Enter
  oder Leertaste öffnet die Dateiwahl.

### Sicherheit
- **Jedes Paket aus einer Quelle.** Die Bauwege nannten den Paketindex von
  PyTorch als Zusatzquelle neben PyPI. pip hätte damit jedes Paket auch von
  dort nehmen können (Dependency Confusion). Jetzt kommt nur PyTorch selbst
  von dort, alle anderen Pakete nur von PyPI. Hinweis von Lockpick. Die
  Paketlisten sind vor und nach der Änderung gleich.

### Wartung
- PyTorch 2.15.

## 2.2.2 (2026-10-26)

**Wichtig für den Datenschutz: bitte aktualisieren.** Wie MASCHERA maskiert,
bleibt gleich.

### Behoben
- **Telemetrie einer Bibliothek abgestellt.** Die Fassungen 2.1.1 bis 2.2.1
  enthielten über PyMuPDF 2.0 ungewollt onnxruntime 1.31. Dessen Laden
  öffnete beim Start eine Verbindung zum Telemetrie-Dienst von Microsoft;
  gemessen in der Linux-AppImage. Die macOS-App enthält denselben Sammler,
  unter Windows gehen die Ereignisse in die Diagnosedaten von Windows.
  Dokumente, Texte und Wörterbücher liefen nie durch onnxruntime. 2.2.2
  schaltet die Telemetrie an jedem Start ab und hält PyMuPDF unter 2.0;
  onnxruntime ist nicht mehr in den Paketen. Die Docker-Abbilder auf
  abgeschottetem Netz waren nicht betroffen.
- **Herunterladen im App-Fenster:** Die Knöpfe zum Herunterladen (maskierter
  Text, finaler Text, Vokabular) taten unter Linux nichts. Jetzt erscheint
  wieder der Speichern-Dialog.
- **Vorlagenmenü:** In der schmalen Ansicht ging es auf und sofort wieder zu.
- **Vokabular hochladen:** Das eingelesene Vokabular erschien erst nach 10 bis
  20 Sekunden. Jetzt sofort, ebenso eine gespeicherte Vorlage.

### Neu
- **Sprachwahl im Willkommensschirm,** oben rechts neben dem Kreuz.
- **Auf einem Server** steht oben rechts «Speichert nichts» statt «100%
  lokal», mit Erklärung beim Darüberfahren. Auch Seite 2 des
  Willkommensschirms sagt dort, was auf dem Server gilt.

### Wartung
- Abhängigkeiten mit bekannten Lücken im Flatpak ersetzt (filelock,
  setuptools; certifi wird nicht mehr gebraucht).
- pywebview auf 6.2.1 bis unter 7 festgelegt.
- SECURITY.md nennt 2.2.x als unterstützte Fassung.

## 2.2.1 (2026-10-25)

Feinschliff an Kopf, Ablage und Willkommensschirm. Wie MASCHERA maskiert,
bleibt gleich.

### Geändert
- **Kopf nach Platz:** Wird es eng, fällt zuerst «100% lokal», dann der Spruch
  neben dem Logo, danach wird die Sprachwahl zur Auswahlliste und zuletzt
  fällt der Schriftzug. Vorher fielen Spruch und «100% lokal» schon, sobald die
  Kacheln untereinander standen, auch bei breitem Fenster.
- **Schrittleiste:** steht links, solange alle fünf Schritte passen; erst wenn
  sie nicht mehr passt, rollt sie mit dem aktuellen Schritt in der Mitte.
- Auf der Schlussseite des Willkommensschirms sitzt die Maske so nah am
  Schriftzug wie im Kopf der App.

### Behoben
- Die grosse Ablagefläche fiel zusammen, wenn man die Datei still darüber
  hielt. Sie bleibt jetzt offen, bis die Datei abgelegt ist oder das Fenster
  verlässt.
- Beim Blättern im Willkommensschirm erschien kurz ein waagrechter Rollbalken.

## 2.2.0 (2026-10-23)

Ein Willkommensschirm erklärt, was MASCHERA kann. Wie MASCHERA maskiert, bleibt
gleich.

### Neu
- **Willkommensschirm:** Beim Start erklären fünf Seiten mit je einem Bild der
  Oberfläche die Stärken von MASCHERA: maskieren und zurückholen, 100% lokal,
  schnelles Arbeiten als Seitenleiste, was maskiert wird, Vorlagen und eigene
  Chatbots. Die letzte Seite führt zum Beispiel oder auf www.maschera.ch.
  «Nicht mehr anzeigen» blendet ihn aus; im Menü steht er unter «Willkommen»
  jederzeit wieder.
- **Grosse Ablagefläche:** Wer eine Datei über das Fenster zieht, sieht die
  Ablage über Zeile und Textfeld von 01 wachsen und muss nicht mehr genau
  zielen.

### Geändert
- In der roten Spalte (03 und 04) ist die Schrift schwarz statt rot,
  Deaktiviertes dunkelgrau.
- Der Titel einer Kachel bricht auf schmalen Bildschirmen nicht mehr um; zuerst
  kürzt die Meldung daneben, dann die Zahl.
- «Neu» und «Beispiel» setzen auch offene Rubriken im Rechtsklickmenü,
  Suchwörter, Filter und eine vergrösserte Kachel zurück.

### Behoben
- Einstellungen, Rückfragen und Hilfe schlossen sich, wenn man in einem Feld
  Text markierte und die Maus dabei über den Rand hinauszog. Sie schliessen
  jetzt nur noch, wenn man daneben drückt und dort loslässt.
- Im eigenen Fenster leuchtete «Beispiel» bei jedem Start, weil das Fenster
  den Browserspeicher vergass. Solche Marken liegen dort jetzt in den
  Einstellungen.

## 2.1.1 (2026-10-23)

Kleiner Feinschliff an Kachel 03. Wie MASCHERA maskiert, bleibt gleich.

### Geändert
- **«Prompt & maskierter Text»** (vorher «Prompt + maskierter Text») zeigt, ob
  schon etwas übernommen ist: vorher ein leerer Kreis und blasser Text, nach
  «Übernahme in Prompt» dreht es kurz, dann steht ein Haken.
- «Neu», «Beispiel» und anderes Zurücksetzen klappen den aufgeklappten Text in
  03 und die Hinweise in 02 wieder zu.
- Auf schmalen Bildschirmen hat «Vokabular eingepflegt» einen dünnen grünen
  Rand.
- Das Docker-Abbild baut und signiert jetzt der Release-Workflow auf GitHub;
  der Prüfbefehl für die Signatur steht in der README.

## 2.1.0 – 2026-10-22

Feinschliff nach den ersten Rückmeldungen zu 2.0, getestet zusammen mit dem
UX-Architekten.

### Neu
- **Suchen:** im Rechtsklickmenü, in den Einstellungen und im Vokabular. Jedes
  Suchfeld lässt sich mit einem Kreuz leeren.
- **Kacheln vergrössern:** Jede Kachel hat oben rechts einen Knopf, der sie
  über die ganze Seite legt. Escape, derselbe Knopf oder ein Klick daneben
  bringen sie zurück.
- **Tooltip am Platzhalter:** zeigt den Originalwert und, in Worten, wodurch
  maskiert wurde, dazu die Sicherheit des Modells in Prozent.
- **Vorgaben wiederherstellen** bei den Diensten holt entfernte Standarddienste
  zurück.
- Das Einpflegen zeigt, was geschieht: Erst leuchtet das Vokabular auf, dann
  der finale Text.
- Beim ersten Start leuchtet «Beispiel», damit man MASCHERA gleich ausprobieren
  kann.

### Geändert
- **Rechtsklickmenü:** breiter und kürzer, Titel in normaler Schreibweise.
  Gruppen öffnen und schliessen einzeln, und das Menü springt dabei nicht.
- **Kachel 03 heisst «Promptzusammenführung»:** Prompt über die ganze Breite,
  Vorlagen und Speichern darüber, Kopieren und Leeren darunter. «Prompt +
  maskierter Text» lässt sich aufklappen und zeigt die Platzhalter farbig wie
  in 02. Der Sendeknopf heisst «Alles kopieren und … öffnen».
- **Knöpfe im Fuss jeder Kachel** statt im Textfeld, jeder mit genauem
  Tooltip. Wird es eng, verlieren zuerst die Nebenknöpfe ihr Wort.
- **Meldungen im Kopf der Kachel,** um die es geht, etwa Zeichenzahl, Anteil
  und Dauer in 02.
- Hauptknöpfe dunkelgrün, in der Spalte «hinaus» rot. Hellere Rottöne ohne
  Stich ins Grüne.
- Auf dem Handy bleiben Wortmarke und Sprachwahl, solange Platz ist; sonst
  wird die Sprachwahl zum Auswahlfeld. Rückfragen zeigen ihre Knöpfe
  nebeneinander.
- Einstellungen in der Reihenfolge Darstellung, Schriftart, Dienste.
- Die aktuelle Kachel bleibt umrandet.

### Entfernt
- Der Schalter «Weg zurück» in 02. Zurück geht es über 04.
- Der Schalter, um das Vokabular auszuschalten, und die Plaketten «Lokal» an
  den Kacheln.

## 2.0.1 – 2026-10-19

### Geändert
- Klarer formuliert: die Meldungen beim Holen des Modells (erster Start des
  Flatpaks), die Ausgaben beim Start und mehrere Fehlermeldungen, in allen
  vier Sprachen. Auch die Anleitungen (README) lesen sich einfacher.

## 2.0.0 – 2026-10-18

Ein neues Aussehen, entworfen zusammen mit einem UX-Architekten. Alle
Funktionen von 1.1 bleiben.

### Neu
- **Sechs Kacheln entlang des Wegs** vom Originaltext zum fertigen Text, mit
  einer **Schrittleiste** oben. Sie folgt dem Arbeitsstand; ein Klick springt
  zur Kachel und zeigt sie kurz umrandet. Auf dem Handy steht die Leiste auf
  einer Zeile, der gewählte Schritt in der Mitte.
- **Grün heisst lokal, Orange heisst hinaus.** 03 und 04 tragen einen orangen
  Rand, und am Sendeknopf steht «Verlässt dein Gerät».
- **Bewusst im Klartext gelassene Stellen** haben im maskierten Text einen
  hellgrauen Rahmen. So sieht man, dass sie erkannt und nicht übersehen wurden.
- **Vokabular nach Gruppe filtern**; die Plaketten sehen aus wie im Text.
- Der Hinweis «Platzhalter blieben stehen» lässt sich schliessen. Beim
  nächsten Einpflegen erscheint er wieder, wenn erneut etwas übrig bleibt.
- Im «Weg zurück» gibt es einen Papierkorb für das eingefügte Feld.

### Geändert
- **Schriften IBM Plex Sans und Mono** statt Barlow; nur die Wortmarke bleibt
  Barlow Condensed. Neue Farben, hell und dunkel.
- Die Maske hat im dunklen Thema überall einen weissen Saum.
- Erklärungen ohne Gedankenstriche und klarer formuliert, etwa zu Diensten
  und Klartext-Tags.
- Die Vorlagenwahl heisst «Lokale Vorlage wählen» und bleibt immer auf einer
  Zeile.
- «Nach Updates suchen» erkennt, wenn GitHub die Abfragen begrenzt, und sagt
  das, statt «nicht erreichbar» zu melden.

### Entfernt
- Die Schriftart «Serifenlos» (kaum anders als IBM Plex) und der Schalter
  «Auch für Knöpfe und Beschriftungen». Eine gespeicherte Einstellung mit
  «Serifenlos» wird zu IBM Plex; die übrigen Einstellungen bleiben.
- Das Ein- und Ausklappen der dritten Spalte.

### Für Entwickler
- `POST /api/anonymisieren`: jede Spanne trägt neu `klartext` (bewusst nicht
  ersetzt).

## 1.1.0 – 2026-10-17

Die erste Fassung mit Rückmeldungen von Testerinnen und Testern — danke!

### Geändert
- **Einstellungen** ([#11](https://github.com/semprerudi/maschera/issues/11)):
  «Abbrechen» und «Speichern & schliessen» stehen in einer eigenen Fusszeile,
  immer sichtbar, auch auf dem Handy. Escape und ein Klick neben den Dialog
  brechen ab, statt zu speichern. Abbrechen nimmt Dienste, Adresse, Farben und
  Schrift zurück (Klartext-Tags, eigene Regeln und die Fensterschalter sind
  schon beim Umlegen gespeichert).
- Ein Fehler beim Speichern steht **beim Abschnitt**, zu dem er gehört — die
  Meldung zu einem Dienst stand bisher unter «Server». Der Dialog rollt hin,
  das Feld ist rot umrandet.
- Eine ganz leere Dienstzeile fällt beim Speichern still weg. Ganz ohne Dienst
  wird nicht gespeichert, mit einer Meldung, warum.
- **Logo auf dunklem Grund:** die Maske steht im dunklen Thema in gebrochenem
  Weiss statt als greller Fleck mit dunklem Rand, der im Hintergrund verschwand.
  Das Programmsymbol (Linux, Windows, Ablagefach) hat einen schmalen hellen
  Rand und trägt so auf heller wie dunkler Leiste.
- Flatpak: Bildschirmfotos in den Software-Store-Daten; als Entwickler steht
  «MASCHERA-Projekt» statt zum zweiten Mal «MASCHERA».

### Sicherheit
- Webseite: Der Sprachwechsel wählt das Ziel aus einer festen Tabelle, statt
  die Adresse aus `localStorage` oder `data-sprache` zusammenzusetzen
  (CodeQL js/xss-through-dom #10, #11; ausnutzbar war es nicht).
- Docker: pip ist aus dem Abbild entfernt. Es wird im Betrieb nie gebraucht,
  und seine mitgelieferten Kopien von urllib3, msgpack und setuptools
  lösten bei trivy 4 HIGH aus.

## 1.0.5 – 2026-10-16

### Neu
- **Entfernen im Vokabular:** jede Zeile hat ein rotes ×. Ein Klick nimmt den
  Platzhalter im ganzen Dokument zurück — bei langen Dokumenten mit viel
  Übermaskierung schneller als über das Klappmenü im Text.
- **«Nach Updates suchen»** im Menü: fragt GitHub einmal nach der neuesten
  Fassungsnummer, nur auf Klick, über den eigenen Server. Mitgeschickt wird
  nichts. Im Docker-Betrieb (ohne Netz nach aussen) sagt es das und zeigt den
  Weg zur Download-Seite.

### Geändert
- Schmale Fenster: die Trennlinien zwischen den Bereichen sind deutlich
  dicker; nebeneinander bleiben sie dünn.

### Sicherheit (Prüfung mit einem lokalen Modell, am Code nachgeprüft)
- Das Modell wird von einem festen Commit auf Hugging Face geholt, nicht
  von `main`.
- Der Name einer hochgeladenen Datei wird nie zum Pfad (unter Windows sind
  `con.txt` oder `aux.pdf` Geräte).
- Laute Warnung beim Start, wenn `MASCHERA_WIRT=*` die Namensprüfung abschaltet.
- Kein `exec`/`eval` mehr im Projekt, mit einer Wache dagegen.

### Behoben
- Ein Zeichen ohne eigene Grössenregel stand leer da; jedes Zeichen hat jetzt
  eine Grundgrösse.

### Bekannt
- Der Windows-Installer und die macOS-App sind weiter **nicht signiert**.

## 1.0.4 – 2026-10-11

### Sicherheit
- Werkzeug ≥ 3.1.9 (CVE-2026-102598): unter **Windows** liess sich eine
  Anfrage mit einem Gerätenamen wie `NUL:` endlos hängen (lokaler DoS). Linux,
  macOS und Docker waren nicht betroffen.
- Die Bauten holen jetzt jedes Mal das neueste Python 3.13: Docker mit
  `--pull`, das AppImage mit `uv python upgrade`. Das AppImage 1.0.3 lief noch
  auf 3.13.15; 3.13.16 behebt eine Lücke in `zipfile` (CVE-2026-15310), das
  beim Lesen von Word-Dateien gebraucht wird.

### Geändert
- Was sich nicht als Datei ablegen lässt — etwa eine Nachricht direkt aus
  Apple Mail —, meldet sich jetzt in vier Sprachen, statt still nichts zu tun:
  zuerst auf den Schreibtisch ziehen, dann hierher.
- Der Windows-Installer wird jetzt wie das macOS-Paket auf GitHub gebaut
  (`.github/workflows/pakete.yml`), aus einer frischen Umgebung.

### Bestätigt
- macOS: «Kopieren und … öffnen» öffnet den Dienst auch in der App (getestet
  mit 1.0.3 am 4.10.2026).

## 1.0.3 – 2026-10-04

### Behoben
- macOS (und Windows): «Kopieren und … öffnen» öffnet den Dienst jetzt wie ein
  Link im Burgermenü. Die Anwendung startet das Kopieren, klickt im selben Zug
  einen echten Verweis an und wartet erst danach. Die Brücke zur Anwendung aus
  1.0.2 half nicht und ist wieder weg. Linux und der Browser bleiben, wie sie
  waren.
- macOS: die Fehlzeile zu `multiprocessing.resource_tracker` beim Start ist weg.
  Erkannt und aufgerufen wird genau dieser eine Aufruf der Standardbibliothek;
  Text aus den Startargumenten wird nie ausgeführt.

### Bekannt
- macOS, in der App: ob «Kopieren und … öffnen» den Dienst öffnet, ist auch
  mit dieser Änderung **nicht bestätigt** (im Server-/Browserbetrieb geht es). Der
  Text liegt in jedem Fall in der Zwischenablage; der Dienst lässt sich von Hand
  öffnen.

### Geändert
- Die Dienste stehen alphabetisch (ChatGPT, Claude, Copilot, Gemini, Mistral),
  im Pulldown und in den Einstellungen. **Mistral** ist neu in der Vorgabe.
  Gewählt bleibt Claude. Wer schon eine eigene Liste gespeichert hat, behält sie;
  angezeigt wird sie ebenfalls alphabetisch.

## 1.0.2 – 2026-10-03

Gefunden beim ersten Test auf macOS und durch CodeQL.

### Neu
- **macOS** (nur Apple-Chip, M1 oder neuer): `MASCHERA-latest-arm64.dmg`, rund
  1,4 GB, das Modell fährt mit. Gebaut auf GitHub (`.github/workflows/macos.yml`),
  auf einem Mac von Hand getestet. Nicht signiert: nach dem Ziehen in
  «Programme» einmal `xattr -dr com.apple.quarantine /Applications/MASCHERA.app`
  im Terminal.
- Die Seite www.maschera.ch zeigt macOS als Download.

### Nachträglich (3.10.2026)
- Das Docker-Abbild 1.0.2 ist mit cosign signiert; die README erklärt, wie man
  Prüfsummen und Signatur prüft.

### Behoben
- «Kopieren und … öffnen» tat unter macOS nichts: `window.open` verliert dort
  nach dem Kopieren die Nutzergeste, und pywebview baut kein Popup. Unter macOS
  und Windows öffnet jetzt die Anwendung die Adresse im Standardbrowser, und nur
  eine Adresse aus den eigenen Diensten. Linux und der Browser bleiben, wie sie
  waren.
- macOS: die App hat ein eigenes Symbol (vorher das allgemeine einer App).
- `MASCHERA_PORT` im AppImage: das Startskript gab `--port` an das Fenster
  weiter, das diese Option nicht kennt; wer die Variable setzte, bekam einen
  Abbruch. Jetzt gilt sie als Übersteuerung für diesen einen Start und wird
  nicht gespeichert.

### Sicherheit
- Antworten der lokalen Schnittstelle nennen den Text einer Bibliotheks-Ausnahme
  nicht mehr (CodeQL `py/stack-trace-exposure`). Bis 1.0.1 stand dort etwa der
  Pfad einer temporären Datei; bei der Docker-Fassung im Netz verriet das
  Serverpfade. Der Text steht im Protokoll des Servers.

### Bekannt
- macOS: die App ist nicht signiert. Unter neueren macOS-Fassungen genügt
  «Rechtsklick → Öffnen» nicht; es braucht in der Konsole
  `xattr -dr com.apple.quarantine /Applications/MASCHERA.app`.
- macOS: beim Start meldet ein Hilfsprozess eine Fehlerzeile zu
  `multiprocessing.resource_tracker`. Sie stört den Betrieb nicht.

## 1.0.1 – 2026-10-03

### Sicherheit
- Untergrenzen der Abhängigkeiten über bekannte Lücken angehoben: torch ≥ 2.13,
  transformers ≥ 5.10, Flask ≥ 3.1.3, Werkzeug ≥ 3.1.6, Jinja2 ≥ 3.1.6,
  gunicorn ≥ 22.0 (Entwicklung: onnx ≥ 1.22). Geprüft mit torch 2.14.1 (CPU),
  transformers 5.18.0 und Werkzeug 3.1.9; `pip-audit` meldet für diesen Stand
  keine bekannte Lücke.
- Das Modell wird ausschliesslich aus `model.safetensors` geladen, ohne
  stillen Rückgriff auf Pickle-Dateien.
- Trainingsartefakte (`training_args.bin`) fahren nicht mehr in AppImage,
  Windows-Paket und Docker-Abbild mit.
- Neu: `SECURITY.md` mit dem Meldeweg für Sicherheitslücken.

### Dokumentation
- Die Messtabelle in der README auf den heute reproduzierbaren Stand gebracht
  (synthetisch 13 Lecks bei 29 210 Spannen statt «0 Lecks»). Die alten Zahlen
  stammten aus einer Messung vom August; die Vorlagen und der Erzeuger haben
  sich seither geändert, und der Befehl in der README lieferte schon vor
  1.0.0 etwas anderes.
- Neu: Abschnitt «Wie es entstanden ist» (Claude Code) in beiden READMEs.

### Unverändert
- Modell `ch-v63b` und Labelvertrag `b7a96dc9`.
- Messung vor und nach dem Update identisch (CPU, torch 2.14.1): synthetisch
  13 Lecks bei 29 210 Spannen (0.02 %), Micro-F1 0.997, 84 Übermaskierungen;
  Golddokumente 6 Lecks bei 280 Spannen (1.27 %), Micro-F1 0.736,
  95 Übermaskierungen.

## 1.0.0 – 2026-09-26
- Erste öffentliche Fassung: Linux (AppImage, Flatpak), Windows, Docker.
