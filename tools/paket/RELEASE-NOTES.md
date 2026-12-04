# MASCHERA 2.7.0

**Far fewer leaks, and everything from your feedback.** On 2000 practice texts, 35 personal details stay readable in whole or in part, down from 398 in 2.5.1. Two whole-code reviews by second AI models, **Google Gemini Neon** (in Antigravity) and **Qwen3.8-27B** (local, in Unsloth Studio), were reproduced and fixed with **Claude Code (Anthropic, Claude Opus 5.5)**, each finding with its own test. 2.6.0 was not released on its own; its changes are included here.

Website: [www.maschera.ch](https://www.maschera.ch)

## Detection

- **Job titles stay masked as a whole.** Until now the first word often stayed readable ("Analyste", "Sostituto verificatore") when the rest was read as an organisation.
- **Case numbers** are masked completely, not in pieces ("526.4-1441/3/2/1"), also behind their label on the next line.
- An **age** after a name ("Anna Meier (65)") and compound **place names** are masked more reliably.
- **Names after a title** ("Dr. Marco Berset", "Maître Olivier Favre", "l'Avv. Matteo Fontana") are a name even when the model calls them an organisation. Until now they were masked, but readable as soon as organisations were set to stay in plain text.
- An AHV number with a wrong check digit is masked when an AHV label stands on the same line.
- **Less masked for nothing:** articles, salutations, headings of minutes ("Traktanden", "Protokoll", "procès-verbal", "verbale", "agenda") and labels like "Vorsitz" stay readable. Role abbreviations like "PL" are a job title, initials right after a name ("Petra Arnold, PA") a name.
- On 2000 practice texts: leak rate 0.04 % (35 leaks; 2.5.1: 0.15 %, 398). The gold documents stay at 6 leaks. Punctuation next to a placeholder no longer counts as a leak.

## Interface

- **Report an issue** opens a dialog: what belongs in a report, a warning never to paste real personal data, and the system info, ready to copy into a prepared GitHub issue.
- In the app window, **Save and restart** works again.
- Long runs of blank lines from e-mails and PDFs become one paragraph break.
- With the keyboard, a frame shows which field has the focus, and Tab stays inside an open dialog.
- A damaged file with templates or plain-text tags is shown instead of looking empty.
- Without a dictionary, MASCHERA no longer says "permanently anonymised", and the welcome screen no longer promises that the AI never sees your data: whatever was missed is still in the text.

## Security and packages

- Own rules stop after 2 seconds per rule and text instead of holding up the service.
- The error page of the app window no longer inserts the error as HTML. The model's contract, tokenizer and configuration are checked against their checksums at start.
- The AppImage carries its update source in GitHub format, so Gear Lever and the CachyOS package installer remember where it came from.
- A release is built only when the test suite passes on the tagged commit.
- `SHA256SUMS` is signed with cosign; SBOMs now also for Windows and both Macs. Docker image and AppImage are about 170 MB smaller.

## Inside

- The code is split into smaller parts (service, app window, interface), the Swiss country pack is exchangeable, and every function carries types checked by mypy.
- New checks in a real browser (Chromium): no console errors, hidden parts really hidden, keyboard focus, phone width without sideways scrolling. Test coverage: 79 %.

Details: [CHANGELOG.md](CHANGELOG.md).

<!-- UNTEN -->

---

# MASCHERA 2.7.0

**Deutlich weniger Lecks, und alles aus euren Rückmeldungen.** Auf 2000 Übungstexten bleiben 35 Personenangaben ganz oder teilweise lesbar, bei 2.5.1 waren es 398. Zwei Gesamtprüfungen durch zweite KI-Modelle, **Google Gemini Neon** (in Antigravity) und **Qwen3.8-27B** (lokal, in Unsloth Studio), wurden mit **Claude Code (Anthropic, Claude Opus 5.5)** nachgestellt und behoben, jeder Befund mit einer eigenen Prüfung. 2.6.0 erschien nicht einzeln; seine Änderungen sind hier enthalten.

## Erkennung

- **Berufe bleiben ganz maskiert.** Bisher blieb oft das erste Wort lesbar («Analyste», «Sostituto verificatore»), wenn der Rest als Organisation erkannt wurde.
- **Aktenzeichen** werden ganz maskiert statt in Stücken («526.4-1441/3/2/1»), auch hinter ihrem Etikett auf der nächsten Zeile.
- Ein **Alter** hinter einem Namen («Anna Meier (65)») und zusammengesetzte **Ortsnamen** werden zuverlässiger maskiert.
- **Namen nach einem Titel** («Dr. Marco Berset», «Maître Olivier Favre», «l'Avv. Matteo Fontana») gelten als Name, auch wenn das Modell sie für eine Organisation hält. Bisher waren sie maskiert, aber lesbar, sobald Organisationen im Klartext bleiben sollten.
- Eine AHV-Nummer mit falscher Prüfziffer wird maskiert, wenn ein AHV-Etikett auf derselben Zeile steht.
- **Weniger umsonst maskiert:** Artikel, Anreden, Überschriften von Protokollen («Traktanden», «Protokoll», «procès-verbal», «verbale», «agenda») und Feldbezeichnungen wie «Vorsitz» bleiben lesbar. Rollenkürzel wie «PL» sind ein Beruf, Kürzel direkt nach einem Namen («Petra Arnold, PA») ein Name.
- Auf 2000 Übungstexten: Leckrate 0,04 % (35 Lecks; 2.5.1: 0,15 %, 398). Die Golddokumente bleiben bei 6 Lecks. Satzzeichen neben einem Platzhalter zählen nicht mehr als Leck.

## Oberfläche

- **Fehler melden** öffnet einen Dialog: was in eine Meldung gehört, die Warnung, nie echte Personendaten einzufügen, und die Systeminfo zum Kopieren in eine vorbereitete Meldung auf GitHub.
- Im eigenen Fenster funktioniert **Speichern und neu starten** wieder.
- Viele Leerzeilen aus Mails und PDF werden zu einem Absatz.
- Mit der Tastatur zeigt ein Rahmen, welches Feld den Fokus hat, und Tab bleibt im offenen Dialog.
- Eine kaputte Datei mit Vorlagen oder Klartext-Tags wird angezeigt, statt leer auszusehen.
- Ohne Wörterbuch heisst es nicht mehr «endgültig anonymisiert», und der Willkommensschirm verspricht nicht mehr, die KI sehe deine Daten nie: Was übersehen wurde, steht weiter im Text.

## Sicherheit und Pakete

- Eigene Regeln brechen nach 2 Sekunden je Regel und Text ab, statt den Dienst aufzuhalten.
- Die Fehlerseite des Fensters setzt den Fehler nicht mehr als HTML ein. Vertrag, Tokenizer und Konfiguration des Modells werden beim Start gegen ihre Prüfsummen gehalten.
- Die AppImage trägt ihre Update-Quelle im GitHub-Format: Gear Lever und der CachyOS-Paketinstaller merken sich, woher sie kommt.
- Ein Release wird nur gebaut, wenn die Testsuite auf dem getaggten Stand durchläuft.
- `SHA256SUMS` ist mit cosign signiert, SBOMs jetzt auch für Windows und beide Macs. Docker-Abbild und AppImage sind rund 170 MB kleiner.

## Unter der Haube

- Der Code ist in kleinere Teile zerlegt (Dienst, Fenster, Oberfläche), das Schweizer Länderpaket ist austauschbar, und jede Funktion trägt Typen, die mypy prüft.
- Neue Prüfungen im echten Browser (Chromium): keine Fehler in der Konsole, versteckte Teile wirklich versteckt, Tastaturfokus, Handybreite ohne seitliches Rollen. Abdeckung der Prüfungen: 79 %.

**Fehler gefunden?** Bitte ein [Issue](https://github.com/semprerudi/maschera/issues)
eröffnen. Nie ein echtes Dokument oder echte Namen hineinkopieren.

Windows-Installer und macOS-Apps sind weiter nicht signiert. Prüfsummen in
`SHA256SUMS`, SBOMs (SPDX) liegen bei.
