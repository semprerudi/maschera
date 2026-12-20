# MASCHERA 3.0.0

**MASCHERA now gives you whole documents back masked, in their own format, not just text.** Detection also masks more identifiers in full, and the packages are smaller.

Website: [www.maschera.ch](https://www.maschera.ch)

## The most important changes

- **Whole documents, masked in their own format.** Word, PDF, images, PowerPoint, Excel and OpenDocument, templates included. Formatting stays, every placeholder is highlighted in black. In PDFs and images the value gets a black bar and is removed, not just covered.
- **With tags or redacted.** With tags, the answer of an AI can be restored. Redacted, the file is meant for people and can no longer be restored.
- **Hidden places too.** Headers and footers, comments, tracked changes, slide masters, notes and text in images are masked; author and company are removed. At the end MASCHERA reads the finished file again and warns if a value is still in it.
- **Images and scans** (PNG, JPEG, BMP, TIFF, GIF) are read with text recognition.
- **Better detection.** Shipment numbers, foreign VAT numbers, a weekday before a date, words with a hyphen, and month with year are now masked in full. Measured the way the app works: 27 instead of 36 leaks on 2000 practice texts, 0 instead of 3 on the gold documents.
- **For other programs:** an API and an MCP server. AI tools such as Claude Desktop can use MASCHERA and only ever see masked text.
- **Smaller packages without PyTorch**, same results.
- **Easier to use:** two views instead of five steps. "Mask" shows the original next to the masked text with its vocabulary; often the work ends there. "Continue with AI" shows prompt, answer and final text. You switch at the top, where a green tick marks a finished step, and "Add to prompt" takes you straight to the second view. In narrow windows "Text" and "Vocabulary" are two tabs, notices are banners in three colours, and the help explains both views and, for every format, what happens to your file. The coloured main buttons sit below their card, and the Tab key follows the page as you see it.
- **For organisations:** the server log only names the kind of error, never a piece of text.

All changes: [CHANGELOG.md](https://github.com/semprerudi/maschera/blob/main/CHANGELOG.md) (in German).

<!-- UNTEN -->

---

# MASCHERA 3.0.0

**MASCHERA gibt Ihnen jetzt ganze Dokumente maskiert zurück, im eigenen Format, nicht nur Text.** Die Erkennung maskiert zudem mehr Kennungen ganz, und die Pakete sind kleiner.

Webseite: [www.maschera.ch](https://www.maschera.ch)

## Das Wichtigste

- **Ganze Dokumente, maskiert im eigenen Format.** Word, PDF, Bilder, PowerPoint, Excel und OpenDocument, samt Vorlagen. Die Formatierung bleibt, jeder Platzhalter ist schwarz hinterlegt. In PDF und Bildern bekommt der Wert einen schwarzen Balken und wird entfernt, nicht nur verdeckt.
- **Mit Tags oder geschwärzt.** Mit Tags lässt sich die Antwort einer KI zurückwandeln. Geschwärzt ist die Datei für Menschen gedacht und lässt sich nicht mehr zurückwandeln.
- **Auch versteckte Stellen.** Kopf- und Fusszeilen, Kommentare, Änderungen, Folienmaster, Notizen und Text in Bildern werden maskiert, Autor und Firma entfernt. Zum Schluss liest MASCHERA die fertige Datei nochmals und warnt, wenn noch ein Wert darin steht.
- **Bilder und Scans** (PNG, JPEG, BMP, TIFF, GIF) werden mit Texterkennung gelesen.
- **Bessere Erkennung.** Sendungsnummern, ausländische Mehrwertsteuernummern, ein Wochentag vor einem Datum, Wörter mit Bindestrich sowie Monat und Jahr werden jetzt ganz maskiert. Gemessen wie die App arbeitet: 27 statt 36 Lecks auf 2000 Übungstexten, 0 statt 3 auf den Golddokumenten.
- **Für andere Programme:** eine Schnittstelle und ein MCP-Server. KI-Werkzeuge wie Claude Desktop können MASCHERA nutzen und sehen dabei nur maskierten Text.
- **Kleinere Pakete ohne PyTorch**, mit denselben Ergebnissen.
- **Einfacher zu bedienen:** zwei Ansichten statt fünf Schritte. «Maskieren» zeigt das Original neben dem maskierten Text mit seinem Vokabular; oft ist die Arbeit damit fertig. «Mit KI weiterarbeiten» zeigt Prompt, Antwort und finalen Text. Gewechselt wird oben, ein grüner Haken zeigt den erledigten Schritt, und «In Prompt übernehmen» führt direkt in die zweite Ansicht. Im schmalen Fenster sind «Text» und «Vokabular» zwei Reiter, Meldungen stehen als Banner in drei Farben, und die Hilfe erklärt beide Ansichten und je Format, was mit Ihrer Datei passiert. Die farbigen Hauptknöpfe stehen unter ihrer Karte, und die Tabulatortaste folgt der Seite, wie man sie sieht.
- **Für Organisationen:** Das Protokoll des Servers nennt nur noch die Art eines Fehlers, nie ein Stück Text.

Alle Änderungen: [CHANGELOG.md](https://github.com/semprerudi/maschera/blob/main/CHANGELOG.md).

**Fehler gefunden?** Bitte ein [Issue](https://github.com/semprerudi/maschera/issues)
eröffnen. Nie ein echtes Dokument oder echte Namen hineinkopieren.

Prüfsummen in `SHA256SUMS`, SBOMs (SPDX) liegen bei.
