# Änderungen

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
