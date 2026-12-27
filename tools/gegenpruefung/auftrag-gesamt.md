# Prüfauftrag: Gesamtanalyse MASCHERA (BizDevSecOps)

Du prüfst MASCHERA als zweites, unabhängiges Modell. Diesmal nicht einzelne
Bereiche, sondern **das ganze Projekt**: Code, Architektur, Tests,
Dokumentation, Bau- und Release-Ablauf, die Auslieferung nach GitHub und
Hugging Face, den Entwicklungsprozess selbst, dazu **Strategie und Kohärenz**
des Projekts, die **Webseite** www.maschera.ch, die **Bedienbarkeit** (UX) der
App und die **Auffindbarkeit** (SEO) von Webseite, GitHub und Hugging Face.

Steht im Kopf des Berichts `Kandidat`, prüfst du den **Stand vor einem
Release**: er ist noch nicht veröffentlicht. GitHub, Hugging Face und die
Webseite zeigen dann noch die letzte Fassung; dass sie vom Kandidaten
abweichen, ist kein Befund. Abschnitt 1a nennt, was in diesem Release neu ist
und deshalb zuerst geprüft wird.

Deine Aufgabe ist, Fehler und Verbesserungen zu **finden, zu belegen und zu
gewichten**. Du behebst nichts.

## 0. Worum es eigentlich geht

MASCHERA ist ein **Übungsprojekt für BizDevSecOps**. Der Betreiber ist eine
einzelne Person, die übt, ob heutige KI-Werkzeuge ein Software-Produkt von der
Idee bis zur Auslieferung tragen können. Fast der ganze Code, die
Dokumentation, die Tests, die Workflows und die Release-Texte wurden mit einem
KI-Codierwerkzeug (Claude Code) geschrieben. Ein zweites Modell (du) prüft
gegen.

Daraus folgen zwei Fragen, die gleich wichtig sind:

1. **Das Produkt:** Ist MASCHERA nach heutiger guter Praxis gebaut, gesichert,
   getestet, dokumentiert und ausgeliefert? Was lässt sich verbessern?
2. **Der Prozess:** Liefern die KI-Werkzeuge gute Arbeit? Wo sind die
   typischen Schwächen KI-geschriebener Software sichtbar? Und taugt die
   bisherige Gegenprüfung (frühere Berichte in `berichte/`) als
   Qualitätssicherung, oder prüft sie am Wesentlichen vorbei?

Sei ehrlich und direkt. Ein Bericht, der nur bestätigt, ist wertlos. Ein
Bericht, der Probleme erfindet, ist schädlich. Gesucht ist das belegte Urteil
einer erfahrenen Fachperson.

## 1. Was MASCHERA ist

Lokale Pseudonymisierung für Schweizer Dokumente (Deutsch, Französisch,
Italienisch, Englisch). Ein Text geht durch feste Muster, eigene Regeln des
Anwenders und ein Token-Klassifikationsmodell. Gefundene Personendaten werden
durch Platzhalter ersetzt; ein Wörterbuch macht es umkehrbar. Ziel: Dokumente
gefahrlos in einen KI-Dienst kopieren und die Antwort zurückverwandeln.

| Ort | Inhalt |
|---|---|
| `app/serve.py` | Flask-Server, alle Endpunkte |
| `app/static/` | Oberfläche: `index.html`, `maschera.css`, `app/static/js/` |
| `core/` | Erkennung, Maskierung, Regeln, Einstellungen, Modell laden (Gewichte oder ONNX) |
| `core/dokumente/` | Dateien lesen und maskiert zurückgeben: Word, PDF, PowerPoint, Excel, OpenDocument, Bilder, E-Mail; Texterkennung mit mitgelieferten Sprachdaten (`tessdata/`); eigener Leseprozess (`leser.py`) |
| `packs/ch/` | Schweizer Paket: Muster, Prüfziffern, Taxonomie, Generatoren, `modell.json` |
| `tools/` | Messungen, Bau, Training, Veröffentlichung (`oeffentlich_paket.py`) |
| `tools/paket/` | Pakete: AppImage, Flatpak, Windows, macOS, Docker |
| `.github/workflows/` | Tests, Pakete, Release, Signatur |
| `tests/` | über 50 Prüfdateien, Start mit `tools/run_tests.py` |
| `specs/` | Anforderungskatalog, Kapitel 01 bis 16, gilt als Spezifikation |
| `README.md`, `README.de.md`, `SECURITY.md`, `CHANGELOG.md`, `CONTRIBUTING.md`, `docs/` | öffentliche Dokumentation; `CONTRIBUTING.md` nennt die Codierregeln des Projekts |
| `train.py`, `tools/generate_dataset.py` | Training auf synthetischen Daten |

Öffentlich:

- Code und Releases: <https://github.com/semprerudi/maschera>
- Modell: <https://huggingface.co/semprerudi> (veröffentlicht ist das Modell der letzten Fassung)
- Webseite: <https://www.maschera.ch/en/>

## 1a. Neu in 3.5.0: zuerst prüfen

Veröffentlicht ist 3.1.0; eine 3.1.1 erschien nie. Der oberste Abschnitt in `CHANGELOG.md` listet alles seit 3.1.0.
Du hast am 26.12.2026 den Stand `8e6490f` geprüft (`berichte/2026-12-26-kandidat-8e6490f-gemini-neon.md`, 23 Befunde).
Was daraus wurde, steht je Befund in `berichte/offen.md`. **Beginne mit der Tabelle «Seit deinem letzten Bericht»**, dann
prüfe das Neue seit 3.1.0 noch einmal, mit anderen Proben als beim letzten Mal.

**Seit deinem letzten Bericht geändert (noch von keinem zweiten Modell gesehen):**

| Geändert | Wo | Was zu prüfen ist |
|---|---|---|
| Behebung deiner 23 Befunde | `berichte/offen.md`, `CHANGELOG.md` | Stelle **jeden** als erledigt geführten Befund mit deinem damaligen Nachweis nach: «hält» oder «hält nicht». Hat die Behebung etwas anderes beschädigt? |
| Kommentare, Links, Auswahllisten, Diagramme, Pivot-Tabellen | `core/dokumente/nebentexte.py`, `xlsx.py`, `pptx.py`, `odf.py`, FA-081 | Ein Name, der **nur** dort steht: gelesen, maskiert, in der fertigen Datei weg? Alle drei Dateiarten. Bleiben Diagramm und Pivot-Tabelle in Office heil? |
| Rückweg nach umbenanntem Blatt | `core/dokumente/rueckweg.py` | Blattnamen mit Leerzeichen, Apostroph, Umlaut; Formeln, Diagramme und benannte Bereiche, die darauf zeigen |
| Linien in Scans finden, neu gerechnet | `core/dokumente/aufrecht.py`, T-SCAN-PDF-32 | Soll dasselbe liefern wie vorher, nur schneller. Sehr kleine, sehr schmale, ganz schwarze und ganz weisse Bilder; Absturz oder falsches Ergebnis am Bildrand |
| Sprachmodell laden mit Fortsetzen | `core/modell.py`, FA-063, T-MODELL-20 | Falsche oder fehlende Antwort auf `Range`, Datei auf dem Server dazwischen geändert, Abbruch durch den Anwender, volle Platte. Wird die Prüfsumme immer über die ganze Datei gerechnet? |
| Vokabular einlesen, Sprungmarke, Überschriften | `app/static/js/vokabular.js`, `index.html` | Beschädigte Datei, falsches Passwort, Reihenfolge der Überschriften, Tab-Reihenfolge |
| Zeitlimits und gunicorn | `tools/paket/Dockerfile`, `docs/SERVERBETRIEB.md` | Passen alle Limits auf dem Weg zusammen (Leser, gunicorn, Proxy)? |
| Scan-Prüfung in drei Dateien | `tests/test_scan_pdf.py`, `test_scan_lagen.py`, `test_scan_tabellen.py` | Ging beim Aufteilen eine Prüfung verloren? Verweisen `specs/` und `CHANGELOG.md` auf die richtigen Punkte? |
| Hilfe, Versionshinweise, READMEs, Startseite | `app/static/seiten.js`, `tools/paket/RELEASE-NOTES*.md`, `site/` | Vier Sprachen mit gleichem Inhalt? Stimmt jede Aussage mit der App überein? |

**Neu seit 3.1.0:**

| Neu | Wo | Was zu prüfen ist |
|---|---|---|
| Neues Sprachmodell `ch-v83` | `packs/ch/modell.json`, `specs/15_entscheide.md` EN-041 | Eigene Proben in vier Sprachen: Tabellen, knappe Notizen, Nachnamen, die auch Wörter sind («Winter», «Koch»), Name neben Firma, kleine Orte, auch mit ORG im Klartext. Hat es etwas verlernt? Stimmen die Zahlen in README, EN-041 und `specs/09_evaluation.md` überein? |
| Beschriftete Angaben | `core/felder.py`, Pack (`feldformen`, `feldhinweise`), FA-088 | Etiketten und Spaltentitel, die fehlen; Werte, die offen bleiben; Hinweise wie «bitte ankreuzen», die zu Unrecht maskiert werden; Tabellen mit zwei Spalten |
| Bearbeitete Datei zurückwandeln | `core/dokumente/rueckweg.py`, `POST /api/dokument-zurueck` | Word, PowerPoint, Excel, OpenDocument, Text: Kommen alle Werte richtig zurück, auch wenn die KI Text umgestellt hat? Kann ein Wert aus dem Wörterbuch XML, Formeln oder HTML einschleusen? Öffnet Office die Datei ohne Reparatur? |
| Mehrere Dateien, Rückgabe als ZIP | `app/static/js/`, `app/serve.py`, FA-084 | Gleicher Platzhalter für dieselbe Person über alle Dateien; gleiche Dateinamen, Namen mit Pfad; Personendaten in Dateinamen; eine kaputte Datei unter guten |
| Textdateien im eigenen Format | `core/dokumente/textarten.py`, `text_maske.py`, FA-085 | HTML, XML, JSON, CSV, YAML, RTF, ICS, VCF, Untertitel: Bleibt die Datei gültig? Werte in Attributen, Kommentaren, Skripten, `\u`-Schreibweise, seltenen Zeichensätzen |
| PDF mit Passwort | `POST /api/entsperren` | Wird Passwort oder geöffnete Fassung irgendwo gespeichert, gemeldet oder protokolliert? |
| Vokabular mit Passwort | Oberfläche, EN-042, FA-025 | AES-256-GCM im Browser: Schlüsselableitung, Salt, Nonce, falsches Passwort, veränderte Datei |
| Gescannte Tabellen, Formulare, Kästchen, schiefe Scans | `core/dokumente/ocr.py`, `luecken.py`, `kaestchen.py`, `aufrecht.py` | Nicht gelesene Stellen ohne Hinweis; sitzen die Balken über dem ganzen Wert? |
| Texterkennung nur auf Bildflächen, Fotokörnung | `bildflaechen.py`, `ocr.py` (T-SCAN-PDF-30, T-SCAN-PDF-31) | Beides spart Zeit. Bleibt dadurch Text in Bildern ungelesen, der vorher gefunden wurde? |
| Schlusskontrolle und Links im PDF | `pdf_maske.py`, `nachlese.py`, `pdf_archiv.py` | Werte in Linkzielen, Metadaten, PDF/A-Vermerk; meldet die Kontrolle echte Reste noch? |
| Lange Texte und grosse Tabellen schneller | `core/inference.py` (T-INFERENCE-Z41) | Gleiches Ergebnis an den Nahtstellen der Stücke? Eigene Probe: derselbe Name am Anfang, in der Mitte und am Ende |
| Mehr Kennungen und Adressformen | `packs/ch/patterns.yaml`, `core/nachbearbeitung.py` | Hausnummer voran, gesperrte Schrift, Nummern mit falscher Prüfziffer; zu Unrecht maskierte Mengen und Beträge |
| Präparierte Dateien | T-RANDFAELLE-2, T-RANDFAELLE-3 | Weitere Eingaben, die den Dienst minutenlang rechnen lassen oder den Speicher füllen, bei allen neuen Dateiarten |
| Grafikkarte | `core/rechenwerk.py` | Nur vorbereitet, die Pakete bringen sie nicht mit. Gibt es einen Weg, auf dem sie falsch rechnet und trotzdem genutzt wird? |
| Übertragen mit Fortschritt | `app/static/js/grund.js` (`sende`) | Abbruch beim Hochladen und beim Abholen, Netz bricht weg, zwei Dateien nacheinander |
| Hilfe zu den Dateiarten | `app/static/`, README, FA-083 bis FA-085 | Stimmt die Übersicht mit dem überein, was die App wirklich tut? Jede Zeile einmal ausprobieren |

Bekannt und offen, kein neuer Befund: winzige Namen in körnigen Fotos und sehr blasse Kleinschrift; einzelne unnötig
geschwärzte Fotos; schräg (nicht rechtwinklig) eingefügte Bilder in PDF-Textseiten; Beträge in Statistiken unter
«Einkommen» oder «Vermögen» werden maskiert; PyMuPDF 1.28.2 im Paket für Intel-Macs; das Modell `ch-v83` liegt noch nicht
auf Hugging Face, deshalb trägt `packs/ch/modell.json` einen Commit aus Nullen; die App wurde noch nie ganz mit einem
Vorleseprogramm bedient. Neue Folgen davon sind ein Befund.

**Der ganze Release zählt.** Abschnitt 1a kommt zuerst, ersetzt aber nichts: danach werden alle Teile A bis L
am ganzen Projekt geprüft, auch das, was seit 3.1.0 gleich geblieben ist.

**Zwei feste Stichproben (Pflicht):** (a) Jede Einstellung ändern, speichern, die Seite neu laden und
die Wirkung prüfen, nicht nur die Anzeige. (b) Zwei Dateien zugleich in zwei Fenstern einlesen und eine
abbrechen: Die andere läuft richtig zu Ende, ihr Balken zeigt nur die eigene Arbeit, und auf dem Server
bleibt kein Prozess der abgebrochenen übrig.

**Leckproben mit Dateien (Pflicht):** Baue mit fiktiven Daten je ein
Dokument in Word, PDF (mit Text und mit einer gescannten Seite), PowerPoint,
Excel (Zahl, Datum, Formel, Blattname mit Namen), OpenDocument und ein Bild.
Lies es über den Server ein, maskiere, lade die Datei über `/api/dokument`
und suche **jeden** Wert des Wörterbuchs in der fertigen Datei: in jedem
Teil des ZIP, in Attributen, in den Metadaten, im Text des PDF (`pymupdf`),
in den Bildern (Texterkennung). Jeder gefundene Wert ist ein Befund der
Schwere «hoch» oder «kritisch».

Baue die Proben **nicht minimal**, sondern so, wie echte Dateien aussehen:
gedrehter und umbrochener Text im PDF, Text am Seitenrand, Formularfelder
und Inhaltssteuerelemente in Word, Namen von Folien, Feldern und Tabellen,
die Vorlage und eigene Eigenschaften, Fotos mit EXIF ohne Text, ein Name
mit Partikel («von Gunten»). Die festen Prüfungen in `tests/` decken die
Fälle der Runde vom 12.12.2026 ab (`T-API-57`, `T-DOKUMENTE-BUERO-16`, `-17`);
suche das, was dort noch nicht steht.

## 2. Arbeitsordner und Grenzen

- Der Code liegt in `maschera/`: beim Kandidaten das öffentliche Paket des
  Commits aus dem Kopf (genau die Dateien, die nach GitHub gehen), sonst ein
  frischer Klon des Release-Tags. Du darfst dort Tests laufen lassen und
  Probedateien anlegen.
- Python: `venv/bin/python` (alle Abhängigkeiten installiert). Node: `node`.
- Das Modell liegt in `maschera/runs/`. Proben mit Erkennung laufen **mit**
  Modell (`filter_text(text, pack, scorer)`, Scorer wie in `app/serve.py`).
  Proben ohne Modell zeigen nur die festen Muster und sind so zu kennzeichnen.
- Frühere Berichte liegen in `berichte/`. **Lesen erlaubt, ändern nicht.**
  Schreibe nur in die eine Berichtsdatei, die dir genannt wurde.
- Nichts installieren, nichts hochladen, kein `git push`, keine Konten, keine
  Anmeldung. Keine Issues, Kommentare oder Pull Requests auf GitHub, nichts
  auf Hugging Face.
- **Netz nur lesend** und nur für die Teile C1, H, J und K (Lückenverzeichnisse, GitHub, Hugging
  Face, Webseite, öffentliche Seiten zu Mitbewerbern):
  öffentliche Seiten und die öffentliche GitHub-API ohne Anmeldung. Hast du
  kein Netz, überspringe die Netzteile von C1, H, J und K und nenne das in der Liste «nicht geprüft».
- Keine echten Personendaten verwenden oder erfinden, die echt aussehen
  könnten. Für Proben fiktive Namen, Adressen und Nummern.

## 3. Wie du arbeitest

### 3.1 Regeln gegen Erfundenes

- **Jeder Befund braucht einen Ort** (`Datei:Zeile`, Workflow-Schritt oder
  URL) und einen Nachweis: einen Befehl mit Ausgabe, einen zitierten
  Codeausschnitt von höchstens fünf Zeilen oder eine Rechnung.
- Lies die Stelle selbst, bevor du über sie urteilst. Kein Befund aus dem
  Dateinamen oder aus einer Vermutung über «übliche» Projekte.
- **Bevor du einen Befund schreibst, suche das Gegenteil:** gibt es einen
  Test, eine Prüfung oder einen Satz in `specs/`, der das Problem schon
  abdeckt oder bewusst so entscheidet? `specs/15_entscheide.md` enthält
  begründete Entscheide. Ein bewusster, begründeter Entscheid ist kein
  Fehler; du darfst ihn aber mit Gründen in Frage stellen (Schwere
  «Hinweis»).
- Sicherheitslücken in Paketen nur mit Quelle (CVE-Nummer und Link auf
  NVD, GitHub Advisory oder den Hersteller) und nur, wenn die betroffene
  Fassung wirklich im Projekt steht.
- «vermutet» ist erlaubt, muss aber so markiert sein. Lieber zwanzig belegte
  als hundert vermutete Befunde.

### 3.2 Behobenes nachprüfen

Für jeden Befund, der als erledigt gilt:

1. Den damaligen Nachweis unverändert wiederholen.
2. Die Geschwister prüfen: was in Excel behoben ist, auch in OpenDocument und umgekehrt; was in einer
   Sprache gilt, in allen vier; was beim Maskieren gilt, auch beim Zurückwandeln.
3. Blattnamen und Werte mit Apostroph, Leerzeichen, Umlaut und Anführungszeichen einsetzen.
4. Dieselbe Eingabe zehnmal so lang geben: die Zeit darf rund zehnmal wachsen, nicht hundertmal.

### 3.3 Reihenfolge

1. `README.md`, `specs/01_ziele.md`, `specs/04_architektur.md`,
   `specs/13_sicherheit.md`, `specs/15_entscheide.md` und `SECURITY.md`
   lesen. Notiere die zehn wichtigsten Zusagen des Projekts.
2. Alle Tests: `cd maschera; ../venv/bin/python tools/run_tests.py`.
   Ergebnis in den Bericht (bestanden, gescheitert, übersprungen, mit Grund).
   Ein Test, der hier scheitert, ist ein Befund.
3. Den Server starten (`../venv/bin/python app/serve.py --model runs/ch-v83`,
   Adresse steht in
   der Ausgabe), gezielt bedienen, danach wieder beenden.
4. Abschnitt 1a (Neues und Leckproben mit Dateien), dann die Teile A bis L
   unten nacheinander abarbeiten. **Nach jedem Teil den
   Zwischenstand in den Bericht schreiben**, damit bei einem Abbruch nichts
   verloren ist.
5. Zum Schluss die Zusammenfassung, die Rangliste und die Bewertungstabelle
   (Abschnitt 5) schreiben.

Arbeite alles in einem Zug ab, ohne Rückfrage. Reicht dein Kontext nicht für
alles, arbeite in der Reihenfolge 1a, C, C1, A, B, D, J, K, L, I, E, H, F, G ab
und nenne die ausgelassenen.

## 4. Die Teile

### A. Architektur

- Passt der Aufbau (Server, Kern, Sprachpaket, Oberfläche, Werkzeuge) zu
  einer lokalen Desktop-Anwendung mit Webschnittstelle? Wo sind die
  Grenzen zwischen den Schichten verletzt (Oberfläche mit Fachlogik, Kern
  mit Wissen über Flask, Werkzeuge, die Kernfunktionen nachbauen)?
- Grösse und Zuschnitt der Module: Welche Dateien sind zu gross oder tun zu
  viel (zum Beispiel `app/serve.py`, `app/static/js/`,
  `core/dokumente/`)? Zahlen nennen (Zeilen, Funktionen, längste
  Funktion) und einen konkreten Schnitt vorschlagen.
- Abhängigkeiten zwischen Modulen: Zyklen, globaler Zustand,
  Modulvariablen, die beim Import arbeiten.
- Erweiterbarkeit: Wie aufwendig wäre ein zweites Sprachpaket (etwa für
  Österreich)? Was ist fest auf `ch` verdrahtet?
- Stimmt `specs/04_architektur.md` mit dem Code
  überein?

### B. Code-Qualität und Codierrichtlinien

Miss gegen gängige Praxis für Python (PEP 8, PEP 257, Typannotationen,
Fehlerbehandlung) und JavaScript (moderne Sprachmittel, keine globalen
Seiteneffekte, Barrierefreiheit), **und gegen die eigenen Regeln** in
`CONTRIBUTING.md` und `specs/`: Hält sich der Code an das, was das Projekt
von sich selbst verlangt?

- Linter und Typprüfung, soweit im venv: `ruff check .` mit der
  Konfiguration des Projekts, `mypy` wie in `.github/workflows/tests.yml`.
  Ergebnis mit der Zahl der Meldungen in den Bericht.

- Typannotationen: Anteil, Lücken an öffentlichen Funktionen. Lässt sich
  `mypy` oder `pyright` sinnvoll einführen? Wenn ein Werkzeug im venv
  vorhanden ist, laufen lassen; sonst nur lesen und so markieren.
- Fehlerbehandlung: zu breite `except`, verschluckte Fehler, Fehler, die als
  leeres Ergebnis zurückkommen (das widerspricht der Zusage «ein leerer
  Befund ist keine Entwarnung»).
- Doppelter Code, tote Funktionen, nie benutzte Parameter, auskommentierter
  Code.
- Kommentare: Erklären sie das Warum, oder erzählen sie Geschichte, die ins
  CHANGELOG gehört? Stimmen sie noch mit dem Code?
- Benennung: Der Code ist auf Deutsch benannt, mit englischen Teilen
  gemischt. Bewerte das als Frage der Wartbarkeit und der Zusammenarbeit
  (nicht als Geschmack), mit einer Empfehlung.
- Formatierung und Linter: Gibt es eine Konfiguration (`ruff`, `black`,
  `eslint`) und eine Prüfung in CI? Wenn nicht, was würde ein Standardlauf
  ungefähr melden (falls ein Werkzeug vorhanden ist, laufen lassen)?
- JavaScript: Grösse der Teile unter `app/static/js/`, Zustand in globalen Variablen,
  Ereignisbehandlung, Barrierefreiheit (Tastatur, `aria-*`, Kontrast).

### C. Sicherheit (Sec)

- **Bedrohungsmodell:** Schreibe in fünf bis zehn Zeilen, wer MASCHERA
  angreifen könnte (eine Webseite im selben Browser, ein anderer lokaler
  Prozess, ein präpariertes Dokument, eine präparierte Regeldatei, ein
  manipuliertes Paket oder Modell) und prüfe, ob der Code jede dieser
  Linien abdeckt.
- Server: jeder Endpunkt mit falschen Typen, Grössen, Köpfen und fremder
  Herkunft. CSRF, `Origin`/`Host`-Prüfung, CSP, Cache-Köpfe, Grenzen.
- Dokumente lesen: DOCX, PDF, E-Mail mit kaputten, verschachtelten und sehr
  grossen Proben. Was fällt still weg?
- Zusagen im Code prüfen: kein Dokumentinhalt, kein Wörterbuch und kein
  Protokoll wird geschrieben; kein Endpunkt sendet Text an einen Dienst;
  kein Nachladen von aussen ausser den in `specs/` benannten Fällen; kein
  `innerHTML` mit Daten vom Server.
- Modell laden: Prüfsummen, Format (`safetensors`), was passiert bei einer
  manipulierten Datei?
- Lieferkette: Sind Abhängigkeiten gepinnt (Fassung und Prüfsumme)? Sind
  GitHub-Actions auf Commit gepinnt? Rechte der Workflows
  (`permissions:`), Geheimnisse, `pull_request_target`, Signatur mit
  cosign, SBOM. Vergleiche mit OpenSSF Scorecard und SLSA: welche Stufe ist
  erreicht, was fehlt zur nächsten?
- Bekannte Lücken in den Paketlisten (`requirements*.txt`,
  `tools/paket/`), nur mit Quelle.
- **Inventar aller verwendeten Module und Elemente.** Eine Tabelle mit jedem
  fremden Bestandteil, der in ein Paket oder in den Bau geht: Python-Pakete
  (`requirements*.txt`, `tools/paket/requirements-*.txt`,
  `tools/paket/sperre/*.txt`), das Flatpak-Manifest, das `PKGBUILD`, das
  Grundabbild im `Dockerfile`, die GitHub-Actions in `.github/workflows/`,
  Schriften und Bilder unter `app/static/`, die Sprachdaten der
  Texterkennung, das Modell. Spalten: Name, Fassung, Quelle, gepinnt
  (Fassung, Prüfsumme oder Commit), Lizenz, bekannte Lücken (nur mit CVE
  oder Advisory), Urteil. Gibt es fremden JavaScript-Code? Ein Element ohne
  erkennbare Herkunft oder ohne Pin ist ein Befund.

### C1. Aktuelle Sicherheitslücken (Pflicht, Netz, nur lesend)

Stichtag ist das Datum im Kopf des Berichts. Dein Trainingswissen reicht dafür nicht: **schlage jede
Lücke am Stichtag nach.** Quellen: <https://osv.dev> (API `https://api.osv.dev/v1/querybatch`, nur
Paketname und Fassung senden), GitHub Advisory Database, NVD, die CISA-Liste ausgenutzter Lücken (KEV) und die
Seiten der Hersteller. Ohne Netz: als «nicht geprüft» nennen, nichts aus dem Gedächtnis behaupten.

- **Python:** jede Zeile aus `tools/paket/sperre/*.txt` und `tools/paket/flatpak-python-deps.json` mit
  genauer Fassung abfragen, je Liste einzeln (die Pakete tragen verschiedene Fassungen).
- **Eingebettetes C und C++**, das kein Paketverzeichnis zeigt: MuPDF und seine Bibliotheken (Brotli,
  FreeType, HarfBuzz, OpenJPEG, libjpeg, zlib, Tesseract, Leptonica) in PyMuPDF; libwebp, libtiff und andere in Pillow;
  Protobuf und Abseil in onnxruntime; Qt und Chromium in QtWebEngine; WebView2 unter Windows; OpenSSL und SQLite in Python.
- **Python selbst**, das Grundabbild im `Dockerfile` (Debian), die KDE-Laufzeit im Flatpak.
- **Bauwerkzeuge:** jede GitHub-Action mit ihrem Commit, Inno Setup, PyInstaller, cosign, trivy, uv; auch gemeldete
  Übernahmen von Paketen oder Actions (Lieferkettenangriffe) der letzten sechs Monate.
- **Angriffsarten, neu seit dem letzten Release**, gegen MASCHERA gehalten: präparierte PDF, Office- und
  Mail-Dateien, lokale Server im Browser (DNS-Rebinding, Private Network Access), MCP-Server, manipulierte
  Modelldateien (safetensors, ONNX mit externen Daten).
- **Schon Bekanntes nachprüfen:** `specs/13_sicherheit.md` nennt CVE-2026-111497 (Brotli in MuPDF) und
  CVE-2026-137940 (Pillow `ImageMath`, laut Projekt nicht erreichbar). Stimmt die Begründung am Code? Gibt es
  inzwischen eine korrigierte Fassung?

Je Treffer: Kennung, Link, betroffene und enthaltene Fassung, in welchem Paket, **erreichbar in MASCHERA ja/nein
mit Codestelle**, korrigierte Fassung, Empfehlung (vor dem Release, nächste Fassung, nur dokumentieren). Schwere nach der
Erreichbarkeit, nicht nach dem CVSS-Wert allein. Schreibe auch die Zahl der abgefragten Bestandteile und die Liste
derer, für die du keine Auskunft fandest: ein leeres Ergebnis ohne Abfragezahl gilt als nicht geprüft.

### D. Tests und Qualitätssicherung (Dev)

- Was prüfen die Tests wirklich? Suche Tests, die **weniger prüfen, als ihr
  Name sagt**: Prüfungen auf Text im Quellcode statt auf Verhalten,
  Attrappen, die alles durchlassen, Tests ohne Gegenprobe.
- Abdeckung: Welche wichtigen Wege haben keinen Test? Wenn `coverage` im
  venv ist, messen; sonst schätzen und so markieren.
- Testaufbau: Eigener Testläufer statt `pytest`. Bewerte Vor- und Nachteile
  für dieses Projekt.
- Messungen der Erkennungsgüte (`tools/mess_*.py`, `specs/09_evaluation.md`):
  Sind die Zahlen in README und `specs/` reproduzierbar? Wenn möglich einen
  Lauf nachstellen und vergleichen.
- Eigene Leckproben **mit Modell** in allen vier Sprachen, auch in langen
  Dokumenten: Namen, Adressen, AHV-Nummer, IBAN, Telefon, E-Mail,
  Geburtsdatum, Beruf, Familienrollen. Ein Leck wiegt schwerer als eine
  Übermaskierung. Auch Wechselwirkungen: dieselben Proben mit Arten im
  Klartext (`excluded`, Vorlieben), denn ein Name unter der falschen Art
  steht dann offen da.
- Die Tests im **öffentlichen** Stand: `maschera/` ist das Paket, das auf
  GitHub geht. Eine Prüfung, die hier rot ist, ist ein Befund, auch wenn sie
  im Entwicklungsbaum grün wäre.

### E. Bau, Pakete und Betrieb (Ops)

- Workflows in `.github/workflows/`: Ablauf, Dauer, Wiederholbarkeit,
  Caching, Matrix. Was passiert, wenn ein Schritt halb scheitert?
- Pakete (`tools/paket/`): AppImage, Flatpak, Windows, macOS, Docker. Sind
  die Bauten reproduzierbar? Was landet in einem Paket, das nicht
  hineingehört (Testdateien, Werkzeuge, Caches)? Netz oder Telemetrie beim
  Start?
- `Dockerfile` und `compose.yaml`: Benutzer, Rechte, Read-only, Health
  Check, Grösse des Abbilds, Grundabbild gepinnt.
- Aktualisierung: Wie erfährt ein Anwender von einer neuen Fassung? Wie
  wird ein fehlerhaftes Release zurückgezogen?
- Beobachtbarkeit: Für eine lokale App ohne Protokolle. Wie würde ein
  Anwender einen Fehler melden, und reicht die Information dafür?

### F. Produkt und Geschäft (Biz)

- Versteht eine fremde Person aus README und Webseite in einer Minute, was
  MASCHERA tut, für wen es ist und wo seine Grenzen liegen?
- Sind die Zusagen ehrlich? Besonders: Pseudonymisierung statt
  Anonymisierung, Leckrate, «nichts verlässt den Rechner». Steht irgendwo
  mehr, als der Code hält?
- Lizenz (AGPL-3.0 und `LIZENZ.md`): Passt sie zum Ziel? Sind
  Drittlizenzen (Modell, Schriften, Nomenklaturen) vollständig genannt?
- Rechtliches für die Schweiz (revDSG) und die EU (DSGVO) auf Ebene der
  Aussagen in der Dokumentation, nicht als Rechtsberatung.
- Was fehlt für einen echten Einsatz in einer kleinen Organisation
  (Installation durch die IT, zentrale Regeln, Updates, Support)?

### G. Dokumentation

- Stimmen README (beide Sprachen), `SECURITY.md`, `CHANGELOG.md`, `docs/`
  und `specs/` mit dem Code überein? Paketgrössen und Signatur gleicht
  `tests/test_specs.py` Punkt 16 schon ab; melde dort nur, was die Prüfung
  übersieht. Beim Kandidaten wird die Dokumentation vor dem Release ohnehin
  nachgeführt: Zahlen, die sich mit dem Release ändern, sind kein Befund. Suche Zahlen, Endpunkte, Optionen und
  Abläufe, die nicht (mehr) stimmen.
- Ist die Dokumentation für die richtigen Leser geschrieben (Anwender,
  Entwickler, Sicherheitsprüfer)? Was fehlt (Beitragsregeln,
  Architekturbild, Einstieg für Entwickler)?
- Umfang: Gibt es Dokumentation, die mehr Last als Nutzen ist?

### H. Auslieferung nach GitHub und Hugging Face (Netz, nur lesend)

- **GitHub Release** des Tags aus dem Kopf: Sind alle Pakete da, die README
  und `specs/12_pakete_release.md` versprechen? Stimmen Prüfsummen und
  Signaturen (wenn `cosign` vorhanden ist, eine Signatur prüfen; sonst den
  Befehl aus der Dokumentation nennen und so markieren)? Stimmen die
  Release-Notes mit `CHANGELOG.md` überein?
- **GitHub Repositorium:** Stimmt der Stand auf `main` mit dem Tag überein?
  Einstellungen, die öffentlich sichtbar sind: `SECURITY.md`, Lizenz,
  Beschreibung, Themen, Regelsatz für `main`, offene Dependabot-PRs,
  offene Code-Scanning-Hinweise (nur was ohne Anmeldung sichtbar ist).
- **Hugging Face:** Modellkarte gegen `packs/ch/modell.json`: gleicher
  Commit, gleiche Dateien, gleiche Prüfsummen? Sind Messzahlen,
  Trainingsdaten, Grenzen und Lizenz in der Karte ehrlich und vollständig
  (vergleiche mit gängigen Vorlagen für Modellkarten)?
- **Webseite:** Stimmen Fassung, Zahlen und Bildschirmfotos mit dem Release
  überein? Funktionieren die Links?
- Beim Kandidaten: Prüfe das Veröffentlichte (letzte Fassung) und nenne,
  was mit dem Kandidaten nachgeführt werden muss (Modellkarte, Webseite,
  README auf GitHub). Das ist eine Liste, keine Befunde.
- Liefern die KI-Werkzeuge das richtig aus? Nenne jede Stelle, an der
  GitHub, Hugging Face, Webseite und Code voneinander abweichen.

### I. Der Prozess: KI-gestützte Entwicklung und Gegenprüfung

- **Typische Schwächen KI-geschriebener Software**, gezielt gesucht:
  Übervorsicht und Überbau (Prüfungen, die nie anschlagen können, doppelte
  Absicherungen), Tests, die den Code nachsprechen statt Verhalten zu
  prüfen, Kommentare mit Gesprächsgeschichte, inkonsistente Muster zwischen
  Dateien, plausibel klingende, aber falsche Zahlen in der Dokumentation,
  Sonderfälle statt allgemeiner Lösungen. Je Schwäche Beispiele mit Ort.
- **Was gut gemacht ist**, ebenfalls mit Ort. Ohne diesen Teil lässt sich
  der Bericht nicht kalibrieren.
- **Frühere Gegenprüfungen** in `berichte/`: Lies die letzten Berichte und
  das Register `berichte/offen.md`; dort steht je Befund, ob und wie er
  umgesetzt wurde (die Berichte selbst tragen keine Auswertung). Welche Befundklassen kehren wieder? Welche
  Bereiche hat keine Gegenprüfung je angesehen? Prüft die Gegenprüfung
  Randfälle, während grössere Fragen (Architektur, Lieferkette, Produkt)
  liegen bleiben? Ist der Auftrag (`tools/gegenpruefung/auftrag.md`)
  selbst gut gestellt? Schlage konkrete Änderungen am Prüfprozess vor.
- **Erledigtes nachstellen:** In `berichte/offen.md` stehen Befunde
  früherer Runden als `erledigt`; das heisst zunächst nur «umgesetzt».
  Nimm alle erledigten der Klasse `erkennung` und mindestens zehn weitere,
  quer über die Klassen, stelle sie mit dem Nachweis aus ihrem Bericht gegen
  diesen Stand nach und schreibe je Kennung eine Zeile «hält» oder «hält
  nicht». Was nicht hält, wird ein eigener Befund mit Verweis auf die alte
  Kennung.
- **Reifegrad:** Ordne das Projekt je Säule (Biz, Dev, Sec, Ops) auf einer
  Skala von 1 (Ad hoc) bis 5 (optimiert) ein, mit je zwei Sätzen
  Begründung. Vergleiche mit dem, was ein kleines professionelles Team
  ausliefern würde.

### J. Strategie und Kohärenz

- **Strategie:** Was will MASCHERA sein (Werkzeug für Einzelne, Server für
  Organisationen, Bibliothek, Vorzeigeprojekt)? Lies dazu README, Webseite,
  `specs/01_ziele.md`, `specs/15_entscheide.md` und `CHANGELOG.md` der letzten
  Fassungen. Passt das, was gebaut wird, zu diesem Ziel? Wo verzettelt sich
  das Projekt (Pakete, Plattformen, Funktionen), wo fehlt etwas Wesentliches?
  Nenne die drei Dinge, die der Betreiber als Nächstes tun sollte, und die drei,
  die er lassen sollte, je mit Begründung.
- **Positionierung:** Womit konkurriert MASCHERA (andere Pseudonymisierer,
  eingebaute Funktionen der KI-Dienste, Microsoft Presidio, kommerzielle
  Werkzeuge)? Was ist das echte Alleinstellungsmerkmal, und kommt es in
  Webseite, README und Modellkarte zuerst?
- **Kohärenz:** Sagen App, Hilfe, Versionshinweise, README (de/en), Webseite
  (vier Sprachen), Release-Notes, Modellkarte und `specs/` dasselbe? Gesucht
  sind Widersprüche bei Zahlen (Leckrate, Paketgrössen, Sprachen, Tags,
  Formate), Begriffen (Pseudonymisierung, Maskieren, Platzhalter, Wörterbuch),
  Namen von Knöpfen und Ansichten, Anrede (de «Sie», fr «vous», it ohne Lei
  und ohne tu) und Versprechen. Je Widerspruch beide Stellen nennen.
- **Begriffe und Ton:** Ist die Sprache für Laien verständlich? Wo steht
  Fachjargon, wo fehlt eine Erklärung?

### K. Webseite www.maschera.ch (Netz, nur lesend)

Prüfe die vier Sprachfassungen (`/`, `/fr/`, `/it/`, `/en/`) und die
Unterseiten, die von dort verlinkt sind. Der Quelltext der Seite liegt nicht im
öffentlichen Repository; prüfe das, was der Server ausliefert.

- **Inhalt:** Versteht man in zehn Sekunden, was MASCHERA ist, für wen, was es
  kostet und wie man es installiert? Stimmen Fassung, Zahlen, Downloads und
  Bildschirmfotos mit dem Release auf GitHub? Funktionieren alle Links und
  Downloads (HTTP-Status je Link)?
- **SEO, technisch:** `<title>` und `meta description` je Sprache (Länge,
  Schlüsselbegriffe wie «anonymisieren», «pseudonymisieren», «KI», «Datenschutz»,
  «ChatGPT»), `hreflang` mit `x-default`, `canonical`, `robots.txt`,
  `sitemap.xml` (alle Sprachen, gültig), strukturierte Daten (JSON-LD,
  `SoftwareApplication`), Open Graph und Twitter-Karten, Überschriftenfolge
  (genau ein `h1`), Alternativtexte der Bilder, sprechende URLs.
- **SEO, inhaltlich:** Nach welchen Suchanfragen würde jemand MASCHERA suchen
  (de, fr, it, en)? Deckt die Seite sie ab? Fehlen Inhalte, die Suchende
  erwarten (Anleitung, Vergleich, häufige Fragen, Datenschutzerklärung)?
  Auffindbarkeit in KI-Suchen (klar zitierbare Sätze, Fakten, FAQ).
- **Leistung:** Seitengrösse, Bildformate und -grössen, Anzahl Anfragen,
  Schriften, Caching-Header, Komprimierung. Wenn `lighthouse` oder ein
  Headless-Browser verfügbar ist, die Werte messen; sonst aus den Antworten
  schätzen und so kennzeichnen.
- **Zugänglichkeit (WCAG 2.2 AA):** Kontraste, Tastaturbedienung, Fokus,
  Sprachattribut, Bewegung (`prefers-reduced-motion`), Textgrösse.
- **Sicherheit der Seite:** HTTPS, HSTS, `Content-Security-Policy` und die
  übrigen Sicherheitskopfzeilen, eingebundene fremde Dienste (Tracker,
  Schriften von Dritten). Die Seite wirbt mit Datenschutz: lädt sie selbst
  etwas von Dritten?
- **Recht:** Impressum und Datenschutzerklärung nach Schweizer Recht vorhanden
  und auffindbar (Hinweis, keine Rechtsberatung).

### L. Bedienbarkeit der App (UX)

Starte den Server (Schritt 3.2.3) und bediene die App im Browser, wenn ein
Headless-Browser verfügbar ist (Playwright, Chromium); sonst aus `index.html`,
`maschera.css`, `app/static/js/` und den Bildschirmfotos auf der Webseite.

- **Erster Eindruck:** Versteht eine Person ohne Vorwissen, was zu tun ist
  (Willkommen, leeres Feld, erster Klick)? Wie viele Schritte bis zum ersten
  maskierten Text, bis zur maskierten Datei, bis zur zurückverwandelten Antwort?
- **Heuristiken nach Nielsen:** Rückmeldung bei langen Läufen, Fehlermeldungen
  in Alltagssprache mit Ausweg, Rückgängig, Konsistenz der Begriffe, Erkennen
  statt Erinnern. Je Befund die Stelle in der App.
- **Fehler mit Folgen:** Wo kann eine Person aus Versehen etwas Unmaskiertes
  kopieren oder einen übersehenen Namen nicht bemerken? Wie deutlich zeigt die
  App, was sie **nicht** gefunden haben könnte?
- **Handy und schmale Fenster:** Layout bei 375 px, Hochformat und Querformat,
  Tastatur auf dem Handy, Ziehen und Ablegen von Dateien.
- **Zugänglichkeit (WCAG 2.2 AA):** Tab-Reihenfolge, sichtbarer Fokus,
  Beschriftungen für Bildschirmleser, Kontraste hell und dunkel, Zoom auf 200 %.
- **Sprachen:** Alle vier Fassungen der Oberfläche: fehlende oder abgeschnittene
  Texte, falsche Anrede, Mischsprache.
- Schlage die fünf Änderungen vor, die die Bedienung am meisten verbessern
  würden, je mit Aufwand.

## 5. Der Bericht

**Die ersten Zeilen der Berichtsdatei bleiben, wie sie sind** (Titel,
`Pruefer:`, `Datum:`, `Commit:`, `Schwerpunkt:`). Du schreibst darunter, in
dieser Reihenfolge:

1. **Zusammenfassung** in fünf bis acht Sätzen auf Deutsch: Gesamturteil,
   die drei grössten Risiken, die drei grössten Stärken.
2. **Testergebnis** (bestanden, gescheitert, übersprungen, mit Grund).
   Dazu die **Leckproben mit Dateien** aus 1a: je Format eine Zeile (Format,
   Zahl der Werte im Wörterbuch, davon in der fertigen Datei gefunden, wo).
3. **Die zehn wichtigsten Zusagen** aus Schritt 3.2.1, je mit «hält»,
   «hält nicht» oder «nicht geprüft» und Verweis auf den Befund.
4. **Befunde**, je Teil ein Abschnitt (`## A. Architektur` usw.), fortlaufend
   nummeriert über alle Teile. Je Befund genau dieser Block:

   ```
   ### G<Nummer> (<Teil>): <Titel in einem Satz>
   - Art: Fehler | Risiko | Verbesserung | Hinweis
   - Schwere: kritisch | hoch | mittel | gering
   - Aufwand: klein (unter 1 h) | mittel (1 Tag) | gross (mehr)
   - Ort: <Datei>:<Zeile> oder URL
   - Klasse: <Stichwort, das über Durchgänge gleich bleibt, z. B. lieferkette,
     doku-zahl, architektur-schicht, nummer-schreibweise>
   - Befund: <was falsch oder verbesserbar ist, zwei bis vier Sätze>
   - Nachweis: <Befehl oder Eingabe und was herauskommt, oder Zitat>
   - Massstab: <welche gute Praxis, welcher Standard, welche Zusage>
   - Sicherheit: belegt (selbst ausgeführt) | gelesen | vermutet
   - Vorschlag: <ein bis zwei Sätze>
   ```

   «Art» trennt: **Fehler** (tut nicht, was es soll), **Risiko** (kann
   schaden, wenn etwas eintritt), **Verbesserung** (funktioniert, ginge
   besser), **Hinweis** (Frage an einen bewussten Entscheid).

5. **Stärken**: zehn Dinge, die gut gelöst sind, je mit Ort.
6. **Rangliste**: die fünfzehn Befunde, die zuerst angegangen werden
   sollten, sortiert nach Nutzen geteilt durch Aufwand, je eine Zeile.
7. **Bewertungstabelle**:

   | Säule | Reife 1 bis 5 | Begründung in einem Satz |
   |---|---|---|
   | Biz | | |
   | Dev | | |
   | Sec | | |
   | Ops | | |
   | UX | | |
   | Webseite und SEO | | |
   | KI-Prozess | | |

8. **Strategie in Kürze** (aus Teil J): drei Dinge tun, drei lassen.
   Dazu je fünf Vorschläge für UX (Teil L) und SEO (Teil K), nach Nutzen
   sortiert.
9. **Urteil über die KI-Werkzeuge** in fünf bis zehn Sätzen: Wo haben sie
   gute Arbeit geliefert, wo nicht, und was sollte ein Mensch bei diesem
   Vorgehen immer selbst prüfen?
10. **Nicht geprüft**: was du ausgelassen hast und warum (Kontext, Netz,
   fehlendes Werkzeug, Zeit).
11. **Eigene Grenzen**: welche deiner Aussagen am unsichersten sind.

Regeln für den Bericht:

- Keine Stilfragen ohne Bezug auf Wartbarkeit, Sicherheit oder Richtigkeit.
- Keine Befunde, die nur sagen «könnte man mit Werkzeug X machen», ohne zu
  zeigen, welches Problem das löst.
- Fasse gleichartige Stellen zu einem Befund mit Ortsliste zusammen, statt
  zehn Befunde zu schreiben.
- Schreibe den Zwischenstand nach jedem Teil in die Datei.
