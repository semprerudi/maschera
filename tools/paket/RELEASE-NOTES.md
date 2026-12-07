# MASCHERA 2.8.0

**Traceable packages, the app window locked to itself, and names after short salutations recognised.** The Windows, macOS, AppImage and Docker packages now install only pinned Python packages with checksums and carry the licences of everything inside; Windows and macOS take their parts list from the package itself. Detection is as accurate as in 2.7.0 (35 leaks on 2000 practice texts, 6 on the gold documents).

Website: [www.maschera.ch](https://www.maschera.ch)

## Detection

- **Names after abbreviated salutations** ("M. Lenoir", "Fr. Meier", "Hrn. Zbinden", "RA Kurt Bühler") are a person, even when the model calls them an organisation. Until now they stayed readable as soon as organisations were set to stay in plain text. After a plural salutation this also holds for the second name ("MM. Dubois et Favre", "Herren Meier und Graf").
- A salutation the model marks on its own as an organisation ("Frau", "Monsieur") stays readable. In a letterhead, where the model takes salutation and name as one organisation, the salutation can still become an organisation placeholder; no name leaks.
- If a forwarded e-mail inside a message cannot be decoded, a notice says so. Until now its raw text went on without a word, and the names in it were not checked.

## Interface

- Before organisations or job titles are left in plain text, a notice explains that the model sometimes pulls a name into a match "name, function, company", and that such names then stay readable.
- If the settings file cannot be read, the settings say so instead of quietly using the defaults.
- More professional wording in menus, messages, help, imprint, welcome screen and start window, in all four languages.
- "Report an issue" lists the last five technical errors in the system info: time, key and type, never their text. They stay in memory and appear only on your own computer.

## Security and packages

- **In the app window, the interface belongs to the app alone:** every start creates a session key, and other programs on the same computer are turned away. Server and browser use stay as they were.
- **Pinned packages with checksums:** Windows, macOS, AppImage and Docker install their Python dependencies only from lock files (`tools/paket/sperre/`); the Flatpak was already pinned with checksums. The same build no longer picks up different packages on different days, and a swapped file would stop the build.
- The SBOM of Windows and macOS lists what is inside the package, not the whole build environment. The Docker image carries a signed provenance (SLSA); the README shows how to check it.
- Windows, macOS, AppImage and Docker carry the licence texts of all bundled libraries in `lizenzen-dritter.txt`; in the Flatpak they are in the metadata of each library.
- Rules, templates, preferences and settings are readable only by you, and are written in one step: if writing is interrupted, the old file stays whole.
- The local service no longer answers to the address `0.0.0.0`; on Linux and macOS a foreign web page could reach it that way.
- The start checks the model weights against the manifest as well, not only the small files. The Intel Mac package, which runs an ONNX model, is covered by `SHA256SUMS` instead.
- For the Intel Mac package, the source code lists every known issue of its PyMuPDF 1.28.2 together with whether MASCHERA can reach it.

## Inside

- The findings of the whole-code reviews by **Google Gemini Neon** (in Antigravity), **Qwen3.8-27B** (local, in Unsloth Studio) and **Claude Opus 5.5** were reproduced and fixed with **Claude Code (Anthropic, Claude Opus 5.5)**, each with its own test.
- The document reader, the window start and the country pack are split into smaller, named parts. ESLint now checks the interface, ruff checks more rule classes, and several checks call the code instead of searching its text.
- The README shows the workflow as a short animation.
- The website has a new page in four languages on protecting documents before pasting them into ChatGPT & Co.: [www.maschera.ch/en/protect-documents-chatgpt/](https://www.maschera.ch/en/protect-documents-chatgpt/).

Details: [CHANGELOG.md](CHANGELOG.md).

<!-- UNTEN -->

---

# MASCHERA 2.8.0

**Nachvollziehbare Pakete, das Fenster nur für sich selbst, und Namen nach abgekürzten Anreden erkannt.** Die Pakete für Windows, macOS, AppImage und Docker installieren nur noch fest vorgegebene Python-Pakete mit Prüfsumme und tragen die Lizenzen von allem, was darin steckt; Windows und macOS nehmen ihre Stückliste aus dem Paket selbst. Die Erkennung ist so genau wie in 2.7.0 (35 Lecks auf 2000 Übungstexten, 6 auf den Golddokumenten).

## Erkennung

- **Namen nach abgekürzten Anreden** («M. Lenoir», «Fr. Meier», «Hrn. Zbinden», «RA Kurt Bühler») gelten als Person, auch wenn das Modell sie für eine Organisation hält. Bisher blieben sie lesbar, sobald Organisationen im Klartext bleiben sollten. Nach einer Anrede in der Mehrzahl gilt das auch für den zweiten Namen («MM. Dubois et Favre», «Herren Meier und Graf»).
- Eine Anrede, die das Modell allein als Organisation erkennt («Frau», «Monsieur»), bleibt lesbar. Im Briefkopf, wo das Modell Anrede und Name zusammen für eine Organisation hält, kann die Anrede noch zu einem Organisations-Platzhalter werden; ein Name bleibt dabei nicht offen.
- Lässt sich eine weitergeleitete Mail nicht entschlüsseln, sagt ein Hinweis das. Bisher lief ihr Rohtext wortlos weiter, und die Namen darin waren nicht geprüft.

## Oberfläche

- Bevor Organisationen oder Funktionen im Klartext bleiben, erklärt ein Hinweis: Das Modell zieht manche Namen in einen Treffer «Name, Funktion, Firma», und diese Namen bleiben dann lesbar.
- Lässt sich die Datei mit den Einstellungen nicht lesen, sagen die Einstellungen das, statt still die Vorgaben zu nehmen.
- Professionellere Formulierungen in Menüs, Meldungen, Hilfe, Impressum, Willkommen und Startfenster, in allen vier Sprachen.
- «Fehler melden» nennt in der Systeminfo die letzten fünf technischen Fehler: Uhrzeit, Schlüssel und Art, nie ihren Text. Sie liegen nur im Speicher und erscheinen nur auf Ihrem eigenen Rechner.

## Sicherheit und Pakete

- **Im Fenster gehört die Schnittstelle nur der eigenen Oberfläche:** Jeder Start erzeugt einen Sitzungsschlüssel, andere Programme auf demselben Rechner werden abgewiesen. Server- und Browserbetrieb bleiben, wie sie waren.
- **Feste Pakete mit Prüfsumme:** Windows, macOS, AppImage und Docker installieren ihre Python-Abhängigkeiten nur noch aus Sperrlisten (`tools/paket/sperre/`); das Flatpak war schon mit Prüfsummen festgelegt. Derselbe Bau holt nicht mehr an zwei Tagen verschiedene Pakete, und eine ausgetauschte Datei hält den Bau an.
- Die SBOM von Windows und macOS nennt, was im Paket liegt, nicht die ganze Bauumgebung. Das Docker-Abbild trägt einen signierten Herkunftsnachweis (SLSA); das README zeigt die Prüfung.
- Windows, macOS, AppImage und Docker tragen die Lizenztexte aller mitgelieferten Bibliotheken in `lizenzen-dritter.txt`; im Flatpak stehen sie in den Metadaten der einzelnen Bibliotheken.
- Regeln, Vorlagen, Vorlieben und Einstellungen sind nur noch für Sie lesbar und werden in einem Schritt geschrieben: Bricht das Schreiben ab, bleibt die alte Datei ganz.
- Der lokale Dienst antwortet nicht mehr auf die Adresse `0.0.0.0`; unter Linux und macOS konnte eine fremde Webseite ihn darüber erreichen.
- Der Start prüft auch die Gewichte des Modells gegen das Manifest, nicht nur die kleinen Dateien. Das Intel-Mac-Paket mit seinem ONNX-Modell ist stattdessen über `SHA256SUMS` gedeckt.
- Für das Intel-Mac-Paket nennt der Quellcode alle bekannten Lücken seiner PyMuPDF 1.28.2 und ob MASCHERA sie erreicht.

## Unter der Haube

- Die Befunde der Gesamtprüfungen durch **Google Gemini Neon** (in Antigravity), **Qwen3.8-27B** (lokal, in Unsloth Studio) und **Claude Opus 5.5** wurden mit **Claude Code (Anthropic, Claude Opus 5.5)** nachgestellt und behoben, jeder mit einer eigenen Prüfung.
- Dokumentleser, Fensterstart und Länderpaket sind in kleinere, benannte Teile zerlegt. ESLint prüft jetzt die Oberfläche, ruff mehr Regelklassen, und mehrere Prüfungen rufen den Code auf, statt seinen Text zu durchsuchen.
- Das README zeigt den Ablauf als kurze Animation.
- Die Webseite hat eine neue Seite in vier Sprachen dazu, wie man Dokumente vor ChatGPT & Co. schützt: [www.maschera.ch/dokumente-vor-chatgpt-schuetzen/](https://www.maschera.ch/dokumente-vor-chatgpt-schuetzen/).

**Fehler gefunden?** Bitte ein [Issue](https://github.com/semprerudi/maschera/issues)
eröffnen. Nie ein echtes Dokument oder echte Namen hineinkopieren.

Windows-Installer und macOS-Apps sind weiter nicht signiert. Prüfsummen in
`SHA256SUMS`, SBOMs (SPDX) liegen bei.
