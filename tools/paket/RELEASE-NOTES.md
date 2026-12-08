# MASCHERA 2.9.2

**MASCHERA for organisations: one server, own settings for every user, and rules set by IT.** Behind a login proxy, every user keeps their own templates, rules and settings. IT can switch off the update check, keep chosen tags masked at all times, fix the list of AI services and add central rules, and the interface shows these rules openly. A data sheet and a server guide in German and English describe what flows where and how to check it. Detection is as accurate as in 2.8.0 (36 leaks on 2000 practice texts, 6 on the gold documents), with fewer names mistaken for organisations.

Website: [www.maschera.ch](https://www.maschera.ch)

## For organisations

- **Own settings for every user on a shared server.** If MASCHERA runs behind a login proxy, `MASCHERA_BENUTZER_KOPF` names the header that carries the user name. Every user then has their own templates, rules, plain-text preferences and settings in a folder only the service can read. Without a valid header the service refuses the request instead of falling back to a shared folder.
- **Rules set by IT** from a read-only folder (`MASCHERA_VORGABEN`, otherwise `/etc/maschera`): no update check, tags that must never stay in plain text, a notice with a link, a fixed list of AI services, and central rules that apply even when a user switches their own rules off. A faulty policy stops the start instead of being ignored.
- **The interface shows these rules** instead of only refusing on save: the update check disappears from the menu, required tags are locked (also for "Remove"), fixed services cannot be edited, and the IT notice appears above the input field, in the language of the interface.
- An own rule that uses the identifier or placeholder of an IT rule is refused when saving, instead of being reported as saved and then skipped.
- **Data sheet and server guide** in German and English ([DATASHEET.md](https://github.com/semprerudi/maschera/blob/main/docs/DATASHEET.md), [SERVER_SETUP.md](https://github.com/semprerudi/maschera/blob/main/docs/SERVER_SETUP.md)): data flows, what is stored, access through the login proxy, the container, the supply chain and the limits, with commands to check each point.

## Detection

- Matches of the form "name, function, company" are split at the commas, and the name becomes a person. On 2000 practice texts, 262 instead of 368 names are filed under organisation.
- The salutation in a letterhead stays readable instead of becoming an organisation placeholder throughout the letter, as announced with 2.8.0.

## Security

- Uploaded documents no longer touch the disk: they stay in memory and reach the reader process through a pipe.
- "Open in browser" hands the browser a one-time token instead of the session key, which could otherwise be seen in the process list.
- The PDF check reads every compressed stream the way the PDF library does. What it cannot read is rejected, not let through.
- The document readers were fuzzed. A broken e-mail header, a broken Word or Outlook file now get a clear message in four languages instead of an error.
- Model download and update check use https only.
- Every file of the release carries a signed provenance (SLSA), not only the Docker image.

## Fixes

- Own rules in a different format (`patterns:` instead of `rules:`) are now rejected instead of being saved as zero rules. The message on saving names the number of rules loaded (issue #24).

## Inside

- The findings of the reviews by **Claude Opus 5.5** (of the 2.8.0 candidate and of the overall strategy) and by **Google Gemini Neon** (in Antigravity) were reproduced and fixed with **Claude Code (Anthropic, Claude Opus 5.5)**, each with its own test.
- The checks on GitHub run on the exact package versions that are shipped. mypy checks the core strictly, and an OpenSSF Scorecard and a publiccode.yml check run on every change.
- Versions 2.9.0 and 2.9.1 were tagged but not released. For 2.9.0: the smoke test of the Windows and macOS packages stopped because its reference letters still showed the masking of 2.8.0. This version has the same content, with the reference updated and the comparison now also run before every release. For 2.9.1, the ruff style check found a superfluous directive; it now also runs before every release.
- An English threat model: [THREAT_MODEL.md](https://github.com/semprerudi/maschera/blob/main/docs/THREAT_MODEL.md).
- The Intel Mac package will end with the last release before GitHub retires its Intel runners (around August 2027); Docker remains for those Macs.

Details: [CHANGELOG.md](CHANGELOG.md).

<!-- UNTEN -->

---

# MASCHERA 2.9.2

**MASCHERA für Organisationen: ein Server, eigene Einstellungen für jeden Benutzer und Vorgaben der IT.** Hinter einem Anmelde-Proxy behält jeder Benutzer seine eigenen Vorlagen, Regeln und Einstellungen. Die IT kann die Update-Suche abschalten, bestimmte Tags immer maskieren lassen, die Liste der KI-Dienste festlegen und zentrale Regeln hinzufügen, und die Oberfläche zeigt diese Vorgaben offen. Ein Datenblatt und eine Serveranleitung auf Deutsch und Englisch beschreiben, was wohin fliesst und wie man es prüft. Die Erkennung ist so genau wie in 2.8.0 (36 Lecks auf 2000 Übungstexten, 6 auf den Golddokumenten), und weniger Namen werden für Organisationen gehalten.

## Für Organisationen

- **Eigene Einstellungen je Benutzer auf einem gemeinsamen Server.** Läuft MASCHERA hinter einem Anmelde-Proxy, nennt `MASCHERA_BENUTZER_KOPF` die Kopfzeile mit dem Benutzernamen. Jeder Benutzer hat dann eigene Vorlagen, Regeln, Klartext-Vorlieben und Einstellungen in einem Ordner, den nur der Dienst lesen kann. Ohne gültige Kopfzeile weist der Dienst die Anfrage ab, statt auf einen gemeinsamen Ordner zurückzufallen.
- **Vorgaben der IT** aus einem schreibgeschützten Ordner (`MASCHERA_VORGABEN`, sonst `/etc/maschera`): keine Update-Suche, Tags, die nie im Klartext bleiben dürfen, ein Hinweis mit Link, eine feste Liste von KI-Diensten und zentrale Regeln, die auch gelten, wenn jemand die eigenen Regeln ausschaltet. Eine fehlerhafte Vorgabe hält den Start an, statt übergangen zu werden.
- **Die Oberfläche zeigt die Vorgaben,** statt erst beim Speichern abzusagen: die Update-Suche fehlt im Menü, Pflicht-Tags sind gesperrt (auch für «Entfernen»), feste Dienste lassen sich nicht bearbeiten, und der Hinweis der IT steht über dem Eingabefeld, in der Sprache der Oberfläche.
- Eine eigene Regel mit der Kennung oder dem Platzhalter einer Regel der IT wird beim Speichern abgewiesen, statt als gespeichert gemeldet und dann übergangen zu werden.
- **Datenblatt und Serveranleitung** auf Deutsch und Englisch ([DATENBLATT.md](https://github.com/semprerudi/maschera/blob/main/docs/DATENBLATT.md), [SERVERBETRIEB.md](https://github.com/semprerudi/maschera/blob/main/docs/SERVERBETRIEB.md)): Datenflüsse, was gespeichert wird, Zugang über den Anmelde-Proxy, Container, Lieferkette und Grenzen, mit Befehlen, die jeden Punkt prüfen.

## Erkennung

- Treffer der Form «Name, Funktion, Firma» werden an den Kommas geteilt, und der Name wird eine Person. Auf 2000 Übungstexten stehen 262 statt 368 Namen unter Organisation.
- Die Anrede im Briefkopf bleibt lesbar, statt im ganzen Brief zu einem Organisations-Platzhalter zu werden, wie mit 2.8.0 angekündigt.

## Sicherheit

- Hochgeladene Dokumente berühren die Platte nicht mehr: sie bleiben im Speicher und gehen über eine Pipe in den Leseprozess.
- «Im Browser öffnen» gibt dem Browser ein Einmal-Token statt des Sitzungsschlüssels, der sonst in der Prozessliste zu sehen war.
- Die PDF-Wache liest jeden komprimierten Strom so wie die PDF-Bibliothek. Was sie nicht lesen kann, wird abgewiesen statt durchgelassen.
- Die Dokumentleser wurden gefuzzt. Ein kaputter Mailkopf, eine kaputte Word- oder Outlook-Datei geben jetzt eine klare Meldung in vier Sprachen statt eines Fehlers.
- Modell-Download und Update-Suche laufen nur noch über https.
- Jede Datei des Release trägt einen signierten Herkunftsnachweis (SLSA), nicht nur das Docker-Abbild.

## Fehler

- Eigene Regeln in einem anderen Format (`patterns:` statt `rules:`) werden jetzt abgewiesen, statt als null Regeln gespeichert zu werden. Die Meldung beim Speichern nennt die Zahl der geladenen Regeln (Issue #24).

## Unter der Haube

- Die Befunde der Prüfungen durch **Claude Opus 5.5** (des Kandidaten 2.8.0 und der Gesamtstrategie) und durch **Google Gemini Neon** (in Antigravity) wurden mit **Claude Code (Anthropic, Claude Opus 5.5)** nachgestellt und behoben, jeder mit einer eigenen Prüfung.
- Die Prüfungen auf GitHub laufen auf genau den Paketfassungen, die ausgeliefert werden. mypy prüft den Kern streng, und eine OpenSSF Scorecard und eine Prüfung der publiccode.yml laufen bei jeder Änderung.
- Die Fassungen 2.9.0 und 2.9.1 wurden getaggt, aber nicht ausgeliefert. Bei 2.9.0: Der Rauchtest der Windows- und macOS-Pakete hielt an, weil seine Referenzbriefe noch die Maskierung von 2.8.0 zeigten. Diese Fassung hat denselben Inhalt, mit nachgeführter Referenz; der Vergleich läuft jetzt auch vor jedem Release. Bei 2.9.1 fand die Stilprüfung ruff eine überflüssige Anweisung; sie läuft jetzt ebenfalls vor jedem Release.
- Ein englisches Bedrohungsmodell: [THREAT_MODEL.md](https://github.com/semprerudi/maschera/blob/main/docs/THREAT_MODEL.md).
- Das Intel-Mac-Paket endet mit dem letzten Release, bevor GitHub die Intel-Runner abschaltet (etwa August 2027); für diese Macs bleibt Docker.

**Fehler gefunden?** Bitte ein [Issue](https://github.com/semprerudi/maschera/issues)
eröffnen. Nie ein echtes Dokument oder echte Namen hineinkopieren.

Windows-Installer und macOS-Apps sind weiter nicht signiert. Prüfsummen in
`SHA256SUMS`, SBOMs (SPDX) liegen bei.
