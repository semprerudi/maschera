# MASCHERA 2.5.1

**Security and reliability update: please upgrade.** Six independent reviews by a second AI model, **Google Gemini 4 Neon High** (in Antigravity), found weak spots in reading PDF, Word and e-mail files. Every finding was reproduced and fixed with **Claude Code (Anthropic, Claude Opus 5.5)**, each with its own test.

Website: [www.maschera.ch](https://www.maschera.ch)

## Security

- **PDF:** PyMuPDF 2.2 with Brotli 1.2.1, which no longer has the flaw CVE-2026-111497. Only the core is installed, without the extra packages that would bring onnxruntime. Exception: PyMuPDF 2.x does not exist for Intel Macs, so the Intel Mac package keeps 1.28.2 as in 2.5.0, protected by the pre-check that refuses Brotli PDF files and by the separate process. PDF and Word files are now read in a **separate process** with a time limit (and a memory limit on Linux and in Docker): a damaged or crafted file stops there, not in the app. The pre-check that refuses Brotli-compressed PDF files closes several further gaps.
- **Word:** a file with a forged size in the ZIP, or with deeply nested tables, could fill the memory. It no longer can.
- A **foreign website** open in the same browser can no longer trigger actions in MASCHERA: POST and PUT from other sites are refused.
- Wrong input at the API gives a clear refusal instead of a crash. Answers no longer contain server paths.
- If you had confirmed a **specially protected tag** as plain text, MASCHERA refused every following masking run. Fixed.

## Detection

- More spellings are masked completely: IBAN in lower case, with uneven groups, across a line break or with " - "; e-mail addresses with accents or an apostrophe; phone numbers with "(0)"; AHV numbers with hyphens or slashes; number plates in two groups; Amex and Diners cards; amounts like "280 CHF", "350.- Fr.", "EUR 12.500,00" or "Frs. 1'200.–"; QR references and UID in other notations.
- When two findings overlap, the uncovered rest stays masked. A family role right before a name ("ma fille Léa") stays masked too.
- On 2000 synthetic test cases: leak rate 0.15 % instead of 0.16 %, F1 0.900. The gold documents stay at 6 leaks.

## Documents

- **Word:** form fields, text boxes, formulas and nested tables are read correctly; Strict Open XML works. Parts that are not read (properties, embedded files, charts, images, tracked deletions, field codes) are reported.
- **E-mail:** a different version in an alternative part (plain text saying "see HTML") no longer hides the HTML text; forwarded mails are read in full, also as HTML or base64; all text parts, calendar invitations, Reply-To, Bcc and repeated headers come along; HTML is read with a proper parser. Outlook `.msg` files show date, sender address, Bcc and recipients.
- **PDF:** scanned pages next to text pages, notes, attachments, mail links and metadata are reported instead of skipped silently.
- Text files in UTF-16 are read correctly; binary files with a wrong name are refused.

## Interface

- Narrow layout: each tile is four fifths of the free height, empty or filled; the next one shows its last fifth.
- Wide layout: the five steps sit in the middle, "New" stays on the left.
- Manual masking no longer damages existing placeholders. "New" also clears the last tooltip and the edited final text.

## Tests

- Variant generators now produce every combination for numbers (type, separator, language), nested e-mails and spellings of the PDF filter, instead of checking single cases.

Details: [CHANGELOG.md](CHANGELOG.md).

<!-- UNTEN -->

---

# MASCHERA 2.5.1

**Sicherheits- und Zuverlässigkeitsupdate, bitte aktualisieren.** Sechs unabhängige Prüfungen durch ein zweites KI-Modell, **Google Gemini 4 Neon High** (in Antigravity), fanden Schwachstellen beim Lesen von PDF, Word und E-Mail. Jeder Befund wurde mit **Claude Code (Anthropic, Claude Opus 5.5)** nachgestellt und behoben, jeder mit einer eigenen Prüfung.

- **PDF:** PyMuPDF 2.2 mit Brotli 1.2.1, das die Lücke CVE-2026-111497 nicht mehr hat, nur der Kern, ohne die Zusatzpakete mit onnxruntime. Ausnahme: Für Intel-Macs gibt es PyMuPDF 2.x nicht, das Intel-Mac-Paket behält 1.28.2 wie in 2.5.0, geschützt durch die Vorprüfung gegen Brotli-PDF und den eigenen Prozess. PDF und Word werden jetzt in einem **eigenen Prozess** mit Zeitgrenze gelesen (unter Linux und in Docker auch mit Speichergrenze): Eine beschädigte oder präparierte Datei bricht dort ab, nicht in der App. Die Vorprüfung gegen Brotli schliesst weitere Lücken.
- **Word:** Eine Datei mit gefälschter Grössenangabe im ZIP oder mit tief verschachtelten Tabellen konnte den Speicher füllen. Das geht nicht mehr.
- Eine **fremde Webseite** im selben Browser kann in MASCHERA nichts mehr auslösen: POST und PUT von fremden Seiten werden abgewiesen.
- Falsche Eingaben an der API geben eine Absage statt eines Absturzes. Antworten nennen keine Serverpfade mehr.
- Wer ein **besonders schützenswertes Tag** bestätigt auf Klartext gestellt hatte, konnte danach nicht mehr maskieren. Behoben.
- **Mehr Schreibweisen** werden ganz maskiert: IBAN klein, mit ungleichen Gruppen, über einen Zeilenumbruch oder mit « - », E-Mail mit Akzent oder Apostroph, Telefon mit «(0)», AHV mit Bindestrich oder Schrägstrich, Kontrollschild in zwei Gruppen, Amex und Diners, Beträge wie «280 CHF», «350.- Fr.», «EUR 12.500,00» oder «Frs. 1'200.–», QR-Referenz und UID in weiteren Schreibweisen. Überlappen sich zwei Funde, bleibt der Rest maskiert; eine Familienrolle direkt vor einem Namen ebenso.
- Auf 2000 synthetischen Fällen: Leckrate 0,15 % statt 0,16 %, F1 0,900. Die Golddokumente bleiben bei 6 Lecks.
- **Word** liest Formularfelder, Textfelder, Formeln und verschachtelte Tabellen richtig, auch Strict Open XML, und meldet, was es nicht liest. **E-Mail** liest weitergeleitete Mails ganz, alle Textteile, Kalender, Reply-To, Bcc und mehrfache Kopfzeilen. **Outlook** zeigt Datum, Absenderadresse, Bcc und Empfänger. **PDF** meldet gescannte Seiten, Notizen, Anhänge, Mail-Links und Metadaten.
- Textdateien in UTF-16 werden richtig gelesen, Binärdateien mit falscher Endung abgewiesen.
- Schmales Design: Jede Kachel ist vier Fünftel der freien Höhe, leer wie gefüllt; von der nächsten ist das letzte Fünftel zu sehen. Breit stehen die Schritte in der Mitte, «Neu» links. Von Hand maskieren beschädigt keine Platzhalter mehr, «Neu» leert auch den letzten Tipp und den bearbeiteten Endtext.
- **Prüfungen:** Variantengeneratoren erzeugen alle Kombinationen für Nummern (Art, Trennzeichen, Sprache), verschachtelte Mails und Schreibweisen des PDF-Filters, statt einzelne Fälle zu prüfen.

**Fehler gefunden?** Bitte ein [Issue](https://github.com/semprerudi/maschera/issues)
eröffnen. Nie ein echtes Dokument oder echte Namen hineinkopieren.

Windows-Installer und macOS-Apps sind weiter nicht signiert. Prüfsummen in
`SHA256SUMS`, SBOMs (SPDX) liegen bei.
