# MASCHERA 3.1.0

**MASCHERA now reads crooked, rotated and pale scans, masks names with a title and an initial in full, and redacted files keep fewer hidden traces.** The Windows installer is signed.

Website: [www.maschera.ch](https://www.maschera.ch)

## The most important changes

- **Scans and photos.** Pages that lie sideways or upside down, are crooked, in shadow or printed pale are read and redacted. On 60 test pages, 535 of 540 details were read correctly, 383 before. A rotated page takes 3 to 10 seconds. Pictures placed sideways in a PDF letter, such as an ID card, are read too.
- **Names with a title.** "Attn. Ms T. Miller", "Mme T. Rochat" and the same in German and Italian are masked as one person, initial included, no longer as a company. In "Ms Miller" further down, the same person keeps the same placeholder. If you leave companies in clear text, far fewer names and places stay visible; in return, some more companies are masked.
- **Fewer hidden traces.** Redacted PDFs lose sticky notes, photo details (EXIF), layer names and names in image descriptions and form remains. The structure that screen readers use (headings, lists, tables) stays, without its texts. In Office files XML comments are removed, and names in links, in validation formulas and in SVG images are replaced; in Excel the phonetic guide is removed. The final check reports each of these places.
- **Word files with a table cell that starts or ends with a space** are masked in their own format again.
- **Masked Word files open reliably.** Technical details such as language, dates of changes, picture numbers and the jump marks of a table of contents stay untouched and no longer fill the vocabulary, links remain valid addresses, and entries of drop-down lists stay distinct. The name of an editor in tracked formatting changes no longer stays hidden in the file.
- **Masked Excel, PowerPoint and OpenDocument files stay valid.** Cell references, number formats, table headers and chart figures are no longer damaged when a masked value such as a house number or a country code also occurs there. A date in an OpenDocument field no longer stays hidden, and a value left in the cache of an Excel pivot table is reported.
- **In your language from the start.** On first start MASCHERA uses the language of the device (German, French, Italian or English).
- **You see how far it is.** While a file is being built, the bar shows the measured progress and the step, for a PDF also the page. Masked Office files, above all those with images, and redacted scans are built several times faster, and leftover data of other programs is removed, so add-ins in Word no longer report invalid metadata.
- **Larger files, real cancel.** Files up to 80 MB instead of 25, so longer scans go through, and large scans are no longer refused by mistake when they are redacted. On your own server, allow the container 6 GB of memory for this. "Cancel" now also stops the work on the server.
- **Quicker to use.** Ctrl+Enter masks the text and restores the values, a removed mask comes back with "Undo", and the first start shows four pages instead of eight.
- **A calmer screen.** After reading a file there is one notice with one sentence, the details fold out below. The dialog after a download is shorter, the three cards end at the same height, and while a file is being built the rest of the page is locked. Help, section 01, shows an animated sketch of how MASCHERA works.
- **Better language model.** Names next to a company, in capitals or with the surname first, and small places are found far more often. On 2000 practice texts 16 instead of 28 of 31,168 details stay readable.
- **See what stays readable.** If you leave types such as companies in clear text, they are listed directly above the send button. On phones, the note that the text leaves your device is now visible too. The welcome screen compares MASCHERA with three other tools.
- **Windows installer signed** (Certum). Organisations can install it silently for all accounts of a computer (`/ALLUSERS /VERYSILENT`).
- **Security and accessibility:** an email made of open HTML comments no longer holds up the server, and a small PDF whose picture unpacks to hundreds of megabytes is refused at once; the MCP tool `unmask_to_file` only writes text files and never into a startup folder; screen readers name the placeholder of every vocabulary field.

All changes: [CHANGELOG.md](https://github.com/semprerudi/maschera/blob/main/CHANGELOG.md) (in German).

<!-- UNTEN -->

---

# MASCHERA 3.1.0

**MASCHERA liest jetzt auch schiefe, gedrehte und blasse Scans, maskiert Namen mit Anrede und Initiale ganz, und geschwärzte Dateien behalten weniger versteckte Reste.** Der Windows-Installer ist signiert.

Webseite: [www.maschera.ch](https://www.maschera.ch)

## Das Wichtigste

- **Scans und Fotos.** Seiten, die quer oder auf dem Kopf liegen, schief, im Schatten oder blass gedruckt sind, werden gelesen und geschwärzt. Auf 60 Testseiten wurden 535 von 540 Angaben richtig gelesen, vorher 383. Eine gedrehte Seite dauert 3 bis 10 Sekunden. Auch Bilder, die in einem PDF-Brief quer eingefügt sind, etwa ein Ausweis, werden gelesen.
- **Namen mit Anrede.** «z.H. Frau T. Meier», «Mme T. Rochat» und dasselbe auf Italienisch und Englisch werden als eine Person maskiert, samt Initiale, nicht mehr als Firma. Weiter unten bei «Frau Meier» behält dieselbe Person denselben Platzhalter. Wer Firmen im Klartext lässt, sieht viel weniger offene Namen und Orte; dafür werden etwas mehr Firmen mitmaskiert.
- **Weniger versteckte Reste.** Geschwärzte PDF verlieren Haftnotizen, Bildangaben (EXIF), Namen von Ebenen sowie Namen in Bildbeschreibungen und Formularresten. Die Struktur für Bildschirmleser (Überschriften, Listen, Tabellen) bleibt erhalten, ohne ihre Texte. In Office-Dateien fallen XML-Kommentare weg, und Namen in Links, in Formeln der Gültigkeitsprüfung und in SVG-Bildern werden ersetzt; in Excel fällt die Lautschrift weg. Die Nachlese meldet jede dieser Stellen.
- **Word-Dateien mit einer Tabellenzelle, die mit einem Leerzeichen beginnt oder endet,** werden wieder im eigenen Format maskiert.
- **Maskierte Word-Dateien lassen sich zuverlässig öffnen.** Technische Angaben wie Sprache, Änderungsdatum, Bildnummern und die Sprungmarken eines Inhaltsverzeichnisses bleiben unberührt und füllen das Vokabular nicht mehr, Links bleiben gültige Adressen, und Einträge von Auswahllisten bleiben verschieden. Der Name eines Bearbeiters in nachverfolgten Formatänderungen bleibt nicht mehr versteckt in der Datei.
- **Maskierte Dateien aus Excel, PowerPoint und OpenDocument bleiben gültig.** Zellbezüge, Zahlenformate, Tabellenköpfe und Diagrammzahlen werden nicht mehr beschädigt, wenn ein maskierter Wert wie eine Hausnummer oder ein Länderkürzel auch dort vorkommt. Ein Datum in einem Feld von OpenDocument bleibt nicht mehr versteckt stehen, und ein Wert, der im Zwischenspeicher einer Pivot-Tabelle von Excel bleibt, wird gemeldet.
- **Von Anfang an in Ihrer Sprache.** Beim ersten Start gilt die Sprache des Geräts (Deutsch, Französisch, Italienisch oder Englisch).
- **Sie sehen, wie weit es ist.** Während eine Datei entsteht, zeigt der Balken den gemessenen Stand und den Schritt, bei einem PDF auch die Seite. Maskierte Office-Dateien, vor allem solche mit Bildern, und geschwärzte Scans entstehen mehrfach schneller, und Daten anderer Programme fallen ganz weg, damit Zusatzprogramme in Word keine ungültigen Metadaten mehr melden.
- **Grössere Dateien, richtiges Abbrechen.** Dateien bis 80 MB statt 25, damit gehen auch längere Scans durch, und grosse Scans werden beim Schwärzen nicht mehr irrtümlich abgelehnt. Auf einem eigenen Server braucht der Container dafür 6 GB Arbeitsspeicher. «Abbrechen» beendet die Arbeit jetzt auch auf dem Server.
- **Schneller bedient.** Ctrl+Enter maskiert den Text und setzt die Werte wieder ein, eine entfernte Maske kommt mit «Rückgängig» zurück, und der erste Start zeigt vier statt acht Seiten.
- **Ruhigere Oberfläche.** Nach dem Einlesen einer Datei steht ein einziger Hinweis mit einem Satz, die Einzelheiten klappen darunter auf. Der Dialog nach dem Herunterladen ist kürzer, die drei Karten enden auf derselben Höhe, und während eine Datei entsteht, ist der Rest der Seite gesperrt. In der Hilfe zeigt Abschnitt 01 eine bewegte Skizze, wie MASCHERA arbeitet.
- **Besseres Sprachmodell.** Namen neben einer Firma, in Grossbuchstaben oder mit dem Nachnamen zuerst und kleine Orte werden viel öfter gefunden. In 2000 Übungstexten bleiben 16 statt 28 von 31 168 Angaben lesbar.
- **Sie sehen, was lesbar bleibt.** Lassen Sie Arten wie Firmen im Klartext, stehen sie direkt über dem Sendeknopf. Auf dem Handy ist jetzt auch der Hinweis sichtbar, dass der Text Ihr Gerät verlässt. Der Willkommensschirm vergleicht MASCHERA mit drei anderen Werkzeugen.
- **Windows-Installer signiert** (Certum). Organisationen können ihn ohne Fenster für alle Konten eines Rechners installieren (`/ALLUSERS /VERYSILENT`).
- **Sicherheit und Barrierefreiheit:** Eine Mail aus lauter offenen HTML-Kommentaren hält den Server nicht mehr auf, und ein kleines PDF, dessen Bild sich zu Hunderten Megabyte auspackt, wird sofort abgewiesen; das MCP-Werkzeug `unmask_to_file` schreibt nur Textdateien und nie in einen Autostart-Ordner; Bildschirmleser nennen zu jedem Feld im Vokabular den Platzhalter.

Alle Änderungen: [CHANGELOG.md](https://github.com/semprerudi/maschera/blob/main/CHANGELOG.md).

**Fehler gefunden?** Bitte ein [Issue](https://github.com/semprerudi/maschera/issues)
eröffnen. Nie ein echtes Dokument oder echte Namen hineinkopieren.

Prüfsummen in `SHA256SUMS`, SBOMs (SPDX) liegen bei.
