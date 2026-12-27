# MASCHERA 3.5.1

**Scanned tables, forms and slanted photos are now read, large files are ready several times faster, and a gap with links in PDF files is closed.**

Website: [www.maschera.ch](https://www.maschera.ch)

## The most important changes

- **Better recognition.** A new language model misses far less in tables and short notes and tells surnames like “Winter” or “Koch” apart from ordinary words more reliably. It hides fewer ordinary numbers and words by mistake. A company such as “Muster Bau AG” is no longer taken for a place of origin, and form labels such as “Cassa malati” stay readable.
- **Smaller download.** The model in the packages is about 390 MB smaller, with the same results.
- **Edited files with the real details.** If the AI edited a whole Word, PowerPoint, Excel, OpenDocument or text file, the new “File” button below the answer puts the real details back into it and downloads it.
- **Several files at once.** Choose or drop up to 30 files. They are read as one text, and the same person gets the same placeholder everywhere. You download all of them masked in one ZIP, each in its own format, and can restore edited files together as well. Until now only the first file counted, without any notice.
- **Names in the file name.** If the file name itself contains a masked name, MASCHERA tells you after the download, so you can rename the file before passing it on.
- **Web pages and data files.** HTML, XML, JSON, CSV and other text files can be downloaded masked in their own format, not only as plain text.
- **More file types.** MASCHERA now also reads RTF, HTML, XML, YAML, calendar, contact and subtitle files, WebP and AVIF images, and Outlook messages without a plain text part. TIFF files with several pages, as written by scanners, come back as a redacted PDF.
- **Accented letters in JSON.** Many programs write “Müller” as `M\u00fcller` in JSON files. Such names were not recognised and stayed in the text. They are now masked. This affects 3.1.0: please mask such files again.
- **Details next to a label.** Age, year of birth, religion, nationality, marital status, occupation, salary, customer, staff and policy numbers and similar details in tables and forms, such as “Religion: Catholic” or a column “Age”, are now reliably masked. They often stayed readable. This affects 3.1.0: please check such files again.
- **Addresses.** A house number in front of the street, as in “12, rue du Lac” or “12 High Street”, is now masked together with the street.
- **PDF files with links.** In PDF files saved from Word, the hidden target of a link, such as an email address, could remain in the masked file. It was not visible, but could be read with a PDF tool. This affects 3.1.0: please mask such files again.
- **Scanned tables, forms and logos.** In scanned tables with ruled lines, on forms with dotted lines or one box per letter and in small logos, names were often not read and so not masked, without any notice. They are now read. This affects 3.1.0: please check such files again.
- **Slanted scans and photos.** They are read and blacked out at any angle, for example a page photographed at 45 degrees. Until now this worked up to about 12 degrees.
- **Comments and links in Excel, PowerPoint and OpenDocument.** A name that appeared only in a comment, footnote, link address, image description, drop-down list or chart was not masked; MASCHERA only asked you to check. These parts are now read and masked. This affects 3.1.0: please mask files with comments or links again.
- **Word, PowerPoint, OpenDocument and emails.** Names are now also masked in link tooltips, moved text, title and author fields and table previews. Accented letters in emails with a wrong character set are read correctly.
- **Numbers with a typing error.** An AHV number, UID, IBAN, QR reference or card number in its usual format is masked even if one digit is wrong. Until now it could remain in full, for example in a table.
- **Spaced-out letters.** Names written like “Z u m s t e g”, as in letterheads, are recognised.
- **PDF files with columns.** Words split at the end of a line are read as one word. Fewer ordinary words are masked by mistake, and a split name is covered completely.
- **Large files.** Long documents, big spreadsheets and presentations are ready several times faster. An Excel file with 10,000 rows can now be saved masked; it used to stop with an error.
- **Faster with images.** PDF pages with text and images are read about twice as fast, and the masked file is ready about three times as fast. More small text in images is recognised.
- **Fewer words masked for no reason.** Letter fragments that text recognition believes it sees in a photo are now mostly dropped, and documents with many photos are read faster. After a compound of a name and a thing, such as “Odermatt-Knie”, the ordinary word stays readable. A phone number that wraps at the end of a line keeps the same placeholder as everywhere else.
- **PDF with a password.** MASCHERA now asks for the password and opens the file itself. Neither the password nor the opened file is stored.
- **Archive PDF.** A PDF/A file stays a PDF/A file after redaction.
- **Unsupported files.** A video or a file that is too large is refused at once, without uploading it first.
- **Loading the language model.** If the connection drops at the first start, MASCHERA continues where it stopped. Until now the 1.2 GB started again from zero.
- **Slow network.** When MASCHERA runs on a server, the bar now shows how much of a large file has been transferred. Until now it looked as if MASCHERA was still computing.
- **Phone.** Swipe through the introduction with your finger. The comparison table no longer splits words.
- **Keyboard.** Help, release notes and “Report an issue” now take the focus when they open and close with Escape. The text field is ready for typing at once, a link at the top of the page leads back to it, and every tile has a heading for screen readers.
- **Posters and programmes.** Dates such as “5. – 8. MÄRZ 26” are masked as a whole. In a PDF, placeholders stay inside their black bars.
- **Vocabulary with a password.** The saved vocabulary file holds the real details. You can now encrypt it with a password. Without that password it can never be opened again.
- **Help.** A new overview shows how each type of file comes back, which files can get the real details back and what does not work. New are also notes on scans and photos, and on where comments and charts appear.
- **Your own server.** A large scan was cut off after five minutes, although it may take longer. The Docker image now waits 15 minutes. If you set up the proxy yourself, change `OAUTH2_PROXY_UPSTREAM_TIMEOUT` to `900s`.
- **Crafted files.** A manipulated email, web page or contact file could keep MASCHERA busy for more than an hour. It is now read at once. This also affects 3.1.0.

All changes: [CHANGELOG.md](https://github.com/semprerudi/maschera/blob/main/CHANGELOG.md) (in German).

<!-- UNTEN -->

---

# MASCHERA 3.5.1

**Gescannte Tabellen, Formulare und schiefe Fotos werden jetzt gelesen, grosse Dateien sind um ein Mehrfaches schneller fertig, und eine Lücke bei Links in PDF ist geschlossen.**

Webseite: [www.maschera.ch](https://www.maschera.ch)

## Das Wichtigste

- **Bessere Erkennung.** Ein neues Sprachmodell übersieht in Tabellen und knappen Notizen viel weniger und unterscheidet Nachnamen wie «Winter» oder «Koch» zuverlässiger von gewöhnlichen Wörtern. Es verdeckt seltener gewöhnliche Zahlen und Wörter. Eine Firma wie «Muster Bau AG» gilt nicht mehr als Heimatort, und Beschriftungen in Formularen wie «Cassa malati» bleiben lesbar.
- **Kleinerer Download.** Das Modell in den Paketen ist rund 390 MB kleiner, bei gleichem Ergebnis.
- **Bearbeitete Dateien mit den echten Daten.** Hat die KI eine ganze Word-, PowerPoint-, Excel-, OpenDocument- oder Textdatei bearbeitet, setzt der neue Knopf «Datei» unter der Antwort die echten Daten darin wieder ein und lädt sie herunter.
- **Mehrere Dateien auf einmal.** Sie können bis zu 30 Dateien zusammen wählen oder ablegen. MASCHERA liest sie als einen Text, und dieselbe Person bekommt überall denselben Platzhalter. Zurück bekommen Sie alle maskiert in einem ZIP, jede im eigenen Format. Bearbeitete Dateien lassen sich ebenso zusammen zurückwandeln. Bisher zählte ohne Hinweis nur die erste Datei.
- **Namen im Dateinamen.** Steht ein verdeckter Name im Namen der Datei selbst, sagt es MASCHERA nach dem Herunterladen. So können Sie die Datei umbenennen, bevor Sie sie weitergeben.
- **Webseiten und Datendateien.** HTML, XML, JSON, CSV und andere Textdateien lassen sich maskiert im eigenen Format herunterladen, nicht nur als Text.
- **Mehr Dateiarten.** MASCHERA liest jetzt auch RTF, HTML, XML, YAML, Kalender-, Kontakt- und Untertiteldateien, Bilder als WebP und AVIF sowie Outlook-Nachrichten ohne reinen Textteil. TIFF mit mehreren Seiten, wie sie Scanner schreiben, kommen als geschwärztes PDF zurück.
- **Umlaute in JSON.** Viele Programme schreiben «Müller» in JSON-Dateien als `M\u00fcller`. Solche Namen wurden nicht erkannt und blieben stehen. Jetzt werden sie maskiert. Betroffen ist 3.1.0: Bitte maskieren Sie solche Dateien neu.
- **Angaben mit Beschriftung.** Alter, Jahrgang, Konfession, Nationalität, Zivilstand, Beruf, Lohn, Kunden-, Personal- und Policennummern und ähnliche Angaben in Tabellen und Formularen, zum Beispiel «Konfession: reformiert» oder eine Spalte «Alter», werden jetzt zuverlässig maskiert. Bisher blieben sie oft lesbar. Betroffen ist 3.1.0: Bitte prüfen Sie solche Dateien nochmals.
- **Adressen.** Eine Hausnummer vor der Strasse, wie in «12, rue du Lac» oder «12 High Street», wird jetzt zusammen mit der Strasse maskiert.
- **PDF mit Links.** In PDF aus Word konnte das verborgene Ziel eines Links, zum Beispiel eine E-Mail-Adresse, in der maskierten Datei stehen bleiben. Zu sehen war es nicht, aber mit einem PDF-Werkzeug zu lesen. Betroffen ist 3.1.0: Bitte maskieren Sie solche Dateien neu.
- **Gescannte Tabellen, Formulare und Logos.** In gescannten Tabellen mit Linien, auf Formularen mit gepunkteten Linien oder einem Kästchen je Buchstabe und in kleinen Logos wurden Namen oft nicht gelesen und darum ohne Hinweis nicht maskiert. Jetzt werden sie gelesen. Betroffen ist 3.1.0: Bitte prüfen Sie solche Dateien noch einmal.
- **Schiefe Scans und Fotos.** Sie werden in jedem Winkel gelesen und geschwärzt, zum Beispiel eine mit 45 Grad fotografierte Seite. Bisher ging das bis etwa 12 Grad.
- **Kommentare und Links in Excel, PowerPoint und OpenDocument.** Ein Name, der nur in einem Kommentar, einer Fussnote, einer Link-Adresse, einer Bildbeschreibung, einer Auswahlliste oder einem Diagramm stand, wurde nicht maskiert; MASCHERA bat nur, selbst nachzusehen. Jetzt werden diese Stellen gelesen und maskiert. Betroffen ist 3.1.0: Bitte maskieren Sie Dateien mit Kommentaren oder Links neu.
- **Word, PowerPoint, OpenDocument und E-Mails.** Namen werden jetzt auch in der QuickInfo eines Links, in verschobenem Text, in den Feldern Titel und Autor und in Vorschaubildern von Tabellen maskiert. Umlaute in E-Mails mit falsch angegebenem Zeichensatz werden richtig gelesen.
- **Nummern mit Tippfehler.** Eine AHV-Nummer, UID, IBAN, QR-Referenz oder Kartennummer in der üblichen Schreibweise wird auch mit einer falschen Ziffer maskiert. Bisher konnte sie ganz stehen bleiben, zum Beispiel in einer Tabelle.
- **Gesperrte Schrift.** Namen wie «Z u m s t e g», etwa in Briefköpfen, werden erkannt.
- **PDF mit Spalten.** Am Zeilenende getrennte Wörter werden als ein Wort gelesen. So werden weniger gewöhnliche Wörter irrtümlich maskiert, und ein getrennter Name wird ganz verdeckt.
- **Grosse Dateien.** Lange Dokumente, grosse Tabellen und Präsentationen sind um ein Mehrfaches schneller fertig. Eine Excel-Datei mit 10 000 Zeilen lässt sich jetzt maskiert speichern; bisher brach das mit einem Fehler ab.
- **Schneller bei Bildern.** PDF-Seiten mit Text und Bildern sind etwa doppelt so schnell gelesen, und die maskierte Datei ist etwa dreimal so schnell fertig. Kleine Schrift in Bildern wird öfter erkannt.
- **Weniger unnötig maskiert.** Buchstabenschnipsel, die die Texterkennung in einem Foto zu sehen glaubt, fallen jetzt meistens weg, und Dokumente mit vielen Fotos sind schneller gelesen. Nach einem Wort wie «Odermatt-Knie» bleibt das gewöhnliche «Knie» lesbar. Eine Telefonnummer, die am Zeilenende umbricht, behält denselben Platzhalter wie sonst.
- **PDF mit Passwort.** MASCHERA fragt jetzt nach dem Passwort und öffnet die Datei selbst. Weder das Passwort noch die geöffnete Datei wird gespeichert.
- **Archiv-PDF.** Eine PDF/A-Datei bleibt nach dem Schwärzen eine PDF/A-Datei.
- **Nicht lesbare Dateien.** Ein Video oder eine zu grosse Datei wird sofort abgewiesen, ohne sie zuerst hochzuladen.
- **Sprachmodell laden.** Reisst die Verbindung beim ersten Start ab, lädt MASCHERA an derselben Stelle weiter. Bisher begannen die 1,2 GB von vorn.
- **Langsames Netz.** Läuft MASCHERA auf einem Server, zeigt der Balken jetzt, wie viel von einer grossen Datei schon übertragen ist. Bisher sah es aus, als rechne MASCHERA noch.
- **Handy.** Die Einführung lässt sich mit dem Finger blättern. Die Vergleichstabelle trennt keine Wörter mehr.
- **Tastatur.** Hilfe, Versionshinweise und «Fehler melden» lassen sich jetzt ganz mit der Tastatur bedienen und mit Escape schliessen. Das Textfeld ist beim Öffnen sofort bereit, ein Link am Anfang der Seite führt dorthin zurück, und jede Kachel hat eine Überschrift für Vorleseprogramme.
- **Plakate und Programme.** Daten wie «5. – 8. MÄRZ 26» werden als Ganzes maskiert. Im PDF bleiben die Platzhalter in ihren schwarzen Balken.
- **Vokabular mit Passwort.** Die gesicherte Vokabulardatei enthält die echten Daten. Sie lässt sich jetzt mit einem Passwort verschlüsseln. Ohne das Passwort lässt sie sich nie mehr öffnen.
- **Hilfe.** Eine neue Übersicht zeigt, welche Datei wie zurückkommt, welche sich mit den echten Daten zurückwandeln lässt und was nicht geht. Neu steht dort auch, was bei Scans und Fotos geht und wo Kommentare und Diagramme erscheinen.
- **Eigener Server.** Ein grosser Scan brach nach fünf Minuten ab, obwohl er länger rechnen darf. Das Docker-Abbild wartet jetzt 15 Minuten. Haben Sie den Proxy selbst eingerichtet, setzen Sie `OAUTH2_PROXY_UPSTREAM_TIMEOUT` auf `900s`.
- **Präparierte Dateien.** Eine manipulierte Mail, Webseite oder Kontaktdatei konnte MASCHERA über eine Stunde beschäftigen. Sie wird jetzt sofort gelesen. Betroffen ist auch 3.1.0.

Alle Änderungen: [CHANGELOG.md](https://github.com/semprerudi/maschera/blob/main/CHANGELOG.md).

**Fehler gefunden?** Bitte ein [Issue](https://github.com/semprerudi/maschera/issues)
eröffnen. Nie ein echtes Dokument oder echte Namen hineinkopieren.

Prüfsummen in `SHA256SUMS`, SBOMs (SPDX) liegen bei.
