# Nichtfunktionale Anforderungen

Status: `verbindlich` ist durch Prüfung oder Grundsatz festgelegt, `gemessen` ist ein
aus der Messung aufgerundeter Sollwert, `offen` wartet auf einen Entscheid.

**Referenzprofil der Messung:** Intel Core Ultra 9, 16 logische Kerne, 12 Rechenfäden,
62 GB Speicher, nur CPU, torch 2.14, Modell `ch-v63b`, 30.10.2026 (`ch-v74b` hat dieselbe Bauart und Grösse). Text: das
synthetische Beispiel der App, mehrfach aneinandergehängt, Median aus drei Läufen.
⚠️ Die Laufzeiten hängen stark vom Zustand des Rechners ab: Unter fremder Last und im
Energieprofil «balanced» wurde derselbe Lauf mit 12 Rechenfäden rund zehnmal langsamer,
mit 6 Fäden blieb er bei den Werten unten (31.10.2026). Paketgrössen stammen vom
aktuellen Release. `python3 tools/mess_nfa.py --model runs/ch-v83
--release <Tag>` misst erneut und vergleicht mit den Sollwerten hier.

## Leistung

### NFA-001 Modell laden

Sollwert unter 10 s. Gemessen 5.5 s. Status `gemessen`, `ohne Prüfung`.

### NFA-002 Kurzer Text

500 Zeichen unter 1 s. Gemessen 0.13 s. Status `gemessen`, `ohne Prüfung`.

### NFA-003 Dokument

5000 Zeichen unter 3 s. Gemessen 1.3 s. Status `gemessen`, `ohne Prüfung`.

### NFA-004 Langes Dokument

25 000 Zeichen unter 15 s. Gemessen 7.4 s. Die Dauer wächst etwa linear. Status
`gemessen`, `ohne Prüfung`.

### NFA-005 Keine Grafikkarte

Die Anwendung läuft auf der CPU. Status `verbindlich`. Prüfung: T-VERPACKUNG-8.

### NFA-006 Keine Sperre bei langen Läufen

Fortschritt und Oberfläche bleiben während eines Laufs abfragbar. Status
`verbindlich`. Prüfung: T-API-15.

### NFA-007 Grosse gemischte Dateien

Vor jeder Teststufe und jedem Release laufen erfundene Dateien mit Text, Bildern und Tabellen ganz durch den
Dienst (seit 3.5.0): ein PDF mit 40 Seiten, davon einige gescannt, Word mit 100 Seiten, PowerPoint mit 60 Folien,
Excel mit 10 000 Zeilen und fünf gemischte Dateien zusammen. `tools/mischdateien.py` baut sie jedes Mal gleich,
`tools/mess_dateien.py` misst und prüft. Rot ist:

- ein erfundener Name oder eine Nummer steht noch in der Datei oder ist in einem Bild nicht gedeckt,
- mehr als 5 % der Fotos ohne Schrift haben einen schwarzen Fleck; einzelne werden gemeldet,
- ein Bild, eine Tabelle, eine Folie oder ein gewöhnlicher Satz fehlt, oder die Datei geht nicht auf,
- nach dem Zurückwandeln steht nicht derselbe Text da,
- ein Schritt oder der Arbeitsspeicher liegt mehr als 30 % über der letzten grünen Fassung auf demselben Rechner,
  auch bei der besten von drei Messungen.

Klein und ohne Modell läuft dasselbe bei jeder Änderung. Status `verbindlich`. Prüfung: T-MISCHDATEIEN-1,
T-MISCHDATEIEN-2, T-MISCHDATEIEN-3, T-MISCHDATEIEN-4.

## Speicher und Grösse

### NFA-010 Arbeitsspeicher

Spitze unter 2 GB im Lauf über 25 000 Zeichen. Gemessen 1.65 GB. Status `gemessen`,
`ohne Prüfung`.

### NFA-011 Paket mit Modell

AppImage, Windows und macOS unter 2 GB. Gemessen am 27.12.2026: AppImage rund 1.1 GB,
Windows und macOS rund 0.9 GB, das Intel-Paket rund 0.8 GB. Status
`gemessen`, `ohne Prüfung`. Die Aufteilung steht in
[12 Pakete](12_pakete_release.md).

### NFA-012 Paket ohne Modell

Flatpak unter 0.5 GB. Gemessen rund 0.2 GB. Status `gemessen`, `ohne Prüfung`.

### NFA-013 Modell

In den Paketen rund 0.9 GB (ONNX), als Gewichte für PyTorch 1.2 GB. Grösse und Prüfsummen stehen in `packs/ch/modell.json`. Status
`verbindlich`. Prüfung: T-MODELL-8.

### NFA-014 Kein Ballast in der Python-Umgebung

Teile der Python-Umgebung, die MASCHERA nie lädt, stehen einmal in
`tools/paket/ballast.txt`; Docker-Abbild und AppImage entfernen sie (seit 2.7.0). Seit
3.0.0 sind das sympy, mpmath, huggingface_hub und hf_xet (rund 95 MB, mitgebracht von
onnxruntime und tokenizers); der eigene Code darf keines davon importieren
(T-VERPACKUNG-41). Die eingefrorenen Pakete für Windows und macOS lassen zudem `kernels` weg
(`AUSSCHLIESSEN` in `tools/paket/windows_bauen.py`): transformers bringt es mit, es lädt
Rechenkerne aus dem Netz nach, und ohne seine Datendateien startete das Paket nicht. Seit
2.8.0 entfernen auch Docker-Abbild und AppImage `kernels` nach der Installation; das Flatpak
ist auf eine transformers-Fassung ohne `kernels` festgelegt. Das Modell lädt überall mit
`use_kernels=False`, und `core/umgebung.py` setzt `USE_HUB_KERNELS=NO`.
Status `verbindlich`. Prüfung: T-VERPACKUNG-41, T-VERPACKUNG-42.

## Erkennungsgüte

### NFA-020 Vorrang für Lecks

Ein Leck wiegt schwerer als eine Übermaskierung. Bei einem Zielkonflikt gewinnt der
Recall. Verliert eine Spanne beim Überlappen, bleibt ihr nicht überdeckter Rest unter
ihrem Tag maskiert (seit 2.5.1). `JOBTITLE` und `FAMILYROLE` behalten ihren Rest nur neben
einem Namen (`GIVENNAME`, `FULLNAME`) und bei höchstens drei Wörtern. Eine Sammlung
einzelner Schreibweisen in vier Sprachen wird mit Modell geprüft und wächst mit jedem
Befund. Für die Klassen, die immer wieder in neuer Spielart auftraten (Nummern, Mails,
PDF-Filter), erzeugen Generatoren alle Kombinationen. Status `verbindlich`. Prüfung:
T-EVALUATE-2, T-EVALUATE-4, T-INFERENCE-Z6, T-MASKING-12, T-SCHREIBWEISEN-1,
T-VARIANTEN-1, T-VARIANTEN-2, T-VARIANTEN-3, T-VARIANTEN-5.

### NFA-021 Fehlerbudgets

Schwellen `R` 0.30, `A` 0.50, `P` 0.70, Ausnahmen je Tag mit Messung. Das Werkzeug
`tools/kalibriere_schwellen.py` schlägt nach dem Leckgewicht vor, wie die Leckrate
rechnet, nicht nach der blossen Zahl der Lecks (seit 2.7.0). Status `verbindlich`.
Prüfung: T-INFERENCE-1, T-EVALUATE-7, T-EVALUATE-8.

### NFA-022 Leckrate synthetisch

Unter 0.1 % der Spannen im Befehl aus dem README. Gemessen am 27.12.2026 mit `ch-v83`
(Kette mit Propagation): unter 0.01 % gewichtet, 13 Lecks bei 31 168 Spannen (0.04 % ungewichtet),
davon 8 in `JOBTITLE` und eines in `FAMILYROLE`; ohne die zwei Tags 4 Lecks bei 27 322
Spannen (0.01 % ungewichtet). Am 23.12.2026 mit `ch-v74b` (3.1.0) waren es 16 Lecks. Am 10.12.2026 mit dem Modell von 3.0.0 waren es 0.04 % und
27 Lecks. Am 3.12.2026 mit 2.7.0 waren es
35 Lecks, davon 17 in den zwei seit 2.5 angehängten Tags `JOBTITLE` (10) und `FAMILYROLE`
(7); ohne sie 18 Lecks bei 27 322 Spannen (0.07 % ungewichtet). Mit 2.5.1 waren es 0.15 % gewichtet und 398 Lecks, davon 351 in den zwei
neuen Tags (seit 2.7.0 zählen Satzzeichen nicht mehr, und ein Beruf verliert gegen eine
Organisation seinen Rest nicht mehr). Erfüllt nach der gewichteten Leckrate, die das README
nennt, und ohne die zwei angehängten Tags; über alle Spannen ungewichtet waren es mit
2.7.0 0.11 % (35 bei 31 168). Bis 2.4 waren
es 0.02 % (`ch-v63b`, älterer Erzeuger, nicht vergleichbar). Status `gemessen`, `ohne Prüfung`.

### NFA-023 Leckrate an Dokumenten

Ein Sollwert fehlt. Zahlen an Golddokumenten stehen nur dort, wo sie schon öffentlich
sind. Status `offen`, `ohne Prüfung`.

### NFA-024 Prüfsummen ohne Fehlalarm

Auf Prosa und Zufallsziffern keine falschen Treffer der Stufe 1. Status `verbindlich`.
Prüfung: T-PATTERNS-3, T-CH-CHECKSUMS-3.

## Datenschutz

### NFA-030 Lokal

Dokumente verlassen das Gerät nicht über MASCHERA. Status `verbindlich`. Prüfung:
T-API-10, T-APP-4, T-APP-6, T-APP-7.

### NFA-031 Nichts wird aufbewahrt

Kein Dokumentinhalt, kein Wörterbuch, kein Protokoll im Dienst, auch kein
Zugriffsprotokoll im Abbild. Antworten der Schnittstelle tragen `Cache-Control: no-store`
(seit 2.5.1). Auf die Konsole gehen bei einem Fehler nur Schlüssel und Art der Ausnahme,
nie ihr Text (seit 3.0.0). Status `verbindlich`.
Prüfung: T-APP-11, T-VORLIEBEN-1, T-MODELL-9, T-API-37, T-API-47, T-VERPACKUNG-35.

### NFA-032 Keine Telemetrie

Keine Verbindung ohne Klick oder Zustimmung, auch nicht aus Bibliotheken. Jeder Starter
setzt die vier Schalter gegen Telemetrie und Nachladen schon vor dem ersten Import. Status
`verbindlich`. Prüfung: T-FENSTER-31, T-VERPACKUNG-35.

### NFA-033 Kein Nachladen

Keine Schriften, Skripte oder Bilder von aussen. Status `verbindlich`. Prüfung:
T-APP-6, T-SCHRIFTEN-4.

## Sicherheit

### NFA-040 Kopfzeilen

Jede Antwort trägt Content Security Policy, `nosniff`, `no-referrer`. Status
`verbindlich`. Prüfung: T-APP-21.

### NFA-041 Wirtsprüfung

Unbekannte `Host`-Namen werden abgewiesen. Status `verbindlich`. Prüfung: T-API-25.

### NFA-042 Modell nur als safetensors

Status `verbindlich`. Fehlt der Labelvertrag, bricht auch der torch-Läufer ab. Beim Start
werden Vertrag, Tokenizer und Konfiguration des Manifest-Modells gegen ihre Prüfsummen
gehalten; die Gewichte nur bei der Prüfung (seit 2.6.0). Geholt wird nur über https;
`http:`, `file:` und `ftp:` werden abgewiesen, bevor etwas geschrieben wird (seit 2.9.0).
Seit 3.0.0 trägt ein exportiertes ONNX-Modell `pruefsummen.json` (Grösse und sha256 jeder
Datei); der Dienst prüft beim Start die kleinen Dateien vor dem Laden (seit 3.1.0 auch beim torch-Modell),
die Gewichte daneben, und startet bei einer
Abweichung oder ohne die Datei nicht ([EN-039](15_entscheide.md)).
Prüfung: T-MODELL-12, T-VERPACKUNG-25, T-MODELL-15, T-MODELL-16, T-MODELL-17.
Ab 3.5.0 kann die Wortschatz-Tabelle als fp16 im Paket liegen (rund 390 MB weniger). Die Werte
werden vor dem Messen gerundet (`tools/tabelle_runden.py`), der Export bricht ab, wenn das
Halbieren etwas veränderte. Prüfung: T-MODELL-19.

### NFA-043 Eine Paketquelle

Status `verbindlich`. Prüfung: T-VERPACKUNG-32.

### NFA-083 Feste Pakete mit Prüfsummen

Docker, AppImage und die Pakete für Windows und macOS installieren ihre
Python-Abhängigkeiten nur aus den Sperrlisten in `tools/paket/sperre/`: jede
Fassung fest, jedes Rad mit sha256, `--require-hashes --no-deps`. Erzeugt werden
sie mit `tools/paket/sperren.fish` aus den Listen `requirements-*.txt`, deren
Grenzen sie einhalten müssen; ohne `--hoch` behält das Skript die Fassungen, mit
`--hoch` stuft es auf die neuesten. Die ausgelieferten Listen werden gegen die Liste
der Prüfungen (`linux-onnx.txt`) gesperrt: ein Paket in beiden hat dieselbe Fassung,
ausgeliefert wird also, was geprüft ist (seit 17.12.2026, `T-VERPACKUNG-49`; tokenizers
1.0 wäre sonst ungeprüft in alle Pakete gekommen und hätte die Erkennung beim Start
abbrechen lassen). Die SBOM der Pakete für Windows und macOS kommt aus
dem, was PyInstaller eingepackt hat (`tools/paket/sbom_liste.py`), nicht aus der
Bauumgebung. Das Docker-Abbild trägt einen mit cosign signierten Herkunftsnachweis
(SLSA), seit 2.9.0 auch jede Datei des Release, gleich im Release-Ablauf geprüft (S5). Seit 2.8.0. Die Prüfungen auf GitHub laufen auf genau diesen Fassungen:
der Job `tests` installiert wie das Dockerfile und hält an, wenn ein Werkzeug für die
Prüfungen ein Paket der Sperrliste verschiebt. Ein zweiter Job prüft die neuesten
Fassungen von PyPI, warnt nur und läuft nicht im Release. Seit 3.0.0 installieren auch
die Werkzeuge der Workflows (uv, ruff, Playwright, mypy, fonttools, brotli) aus
Sperrlisten (`sperre/werkzeuge.txt`, `sperre/pruefen.txt`, diese gegen die Paketliste
aufgelöst), und vorab geladene Räder (torch, numpy) werden über `--find-links` gegen
ihre Sperrliste installiert; jedes `pip install` ausser im Job `neueste` trägt
`--require-hashes` (T-RELEASE-45). Das Flatpak löst im
KDE-SDK selbst auf, mit den Sperrlisten als Vorgabe; jedes Rad trägt deren Fassung,
`kernels` bleibt draussen (seit 2.9.0, O8-G4). `publiccode.yml` (Standard 0.4, mit
Kontakt und Zielland Schweiz) prüft bei jeder Änderung der Prüfer des Standards in einem
eigenen Workflow, nur lesend und ohne Kommentare (seit 2.9.0, S3).
OpenSSF Scorecard bewertet das Repository wöchentlich und bei jedem Push, das
Abzeichen steht in beiden README; der Job darf nur Befunde hochladen und das Ergebnis
mit OIDC veröffentlichen (seit 2.9.0, S6).
Das AUR-Paket bekommt Fassung und Prüfsumme des Release-Tarballs eingesetzt, nie
`SKIP`; fehlt die Zeile in der Vorlage, bricht `aur_vorbereiten.py` ab (seit 3.0.0, S9).
Status `verbindlich`. Prüfung: T-VERPACKUNG-44, T-VERPACKUNG-26, T-RELEASE-45, T-VERPACKUNG-46, T-VERPACKUNG-47.

### NFA-044 Kein Text wird Code

Kein `innerHTML` mit Serverdaten, kein `eval`, kein Inline-Skript. Status `verbindlich`.
Auch die Fehlerseite des Desktop-Fensters, die am Server vorbeigeht, maskiert den
Fehlertext und trägt eine eigene CSP (seit 2.6.0). Die Brücke von pywebview im eigenen
Fenster kommt ohne `new Function` aus, damit die CSP kein `'unsafe-eval'` braucht; die
Textauswahl wird ausdrücklich erlaubt statt per Inline-Stil gesperrt (seit 2.7.0).
Prüfung: T-OBERFLAECHE-39, T-APP-21, T-OBERFLAECHE-62, T-FENSTER-36, T-BRUECKE-39.

### NFA-045 Aktuelle Abhängigkeiten

Bekannte Lücken gelten vor dem Release als Fehler, die Bauten holen das neueste
Python 3.13. Status `verbindlich`. Prüfung: T-VERPACKUNG-29.

### NFA-046 Kein bekannt verwundbarer Decoder

Gibt es für eine Lücke in einer Bibliothek keine Fassung mit Fix, kommen Eingaben nicht
an die betroffene Stelle. Status `verbindlich`. Prüfung: T-SCAN-PDF-6, T-SCAN-PDF-8.

### NFA-086 Leser unter Zufallseingaben

Was MASCHERA selbst zerlegt (PDF-Wache, Mail und mbox, `.msg`, Word, HTML,
Kodierung, seit 3.0.0 Excel, PowerPoint und OpenDocument), lehnt eine kaputte Eingabe mit einer eigenen Begründung ab und nicht mit
einer fremden Ausnahme; die würde zu «Datei nicht lesbar» ohne Ausweg. Eine Eingabe bis
64 KB braucht höchstens 5 s. `tools/fuzz_leser.py` beschiesst die Leser mit atheris, in
einem eigenen Lauf; jeder Fund wird Saatfall, und die Suite schickt alle Saatfälle ohne
atheris durch jeden Leser (seit 2.9.0). Den Text einer PDF liest MuPDF in einem
eigenen Prozess; er ist nicht Teil davon. Status `verbindlich`. Prüfung: T-VARIANTEN-6.

## Bedienbarkeit

### NFA-050 Tastatur

Der ganze Arbeitsweg lässt sich ohne Maus gehen; im offenen Dialog bleibt die
Tabulatortaste im Dialog, und der fokussierte Knopf trägt einen Rahmen (seit 2.7.0 im
Browser geprüft). Status `verbindlich`. Seit 3.5.0 bekommt jeder Dialog beim Öffnen
den Fokus, Escape schliesst ihn, und der Fokus kehrt zum Knopf zurück, von dem er kam.
Prüfung: T-OBERFLAECHE-94, T-BROWSER-3, T-BROWSER-4, T-BROWSER-15.

### NFA-051 Barrierefreiheit

Ziel ist WCAG 2.2 Stufe AA (Entscheid vom 30.10.2026). Das ist ein Ziel und keine
Zusage: Eine vollständige Prüfung gegen die Norm hat noch nicht stattgefunden. Vorhanden sind
Tastaturweg, `aria`-Angaben, `prefers-reduced-motion`, Skalierung 70 bis 140 %. Automatisch geprüft
sind drei Teile der Norm: Namen aller Bedienelemente (4.1.2), Alternativtexte (1.1.1) und Kontrast
(1.4.3), hell und dunkel. Mit einem Vorleseprogramm ist noch nicht getestet. Jede Kachel hat eine Überschrift, der Zeiger steht beim Öffnen im Textfeld, und der erste Link der Seite führt dorthin zurück (seit 3.5.0). Prüfung: T-BEDIENUNG-2, T-BEDIENUNG-4.

### NFA-057 Im Browser geprüft

Die Seite läuft in einem echten Browser (Chromium über Playwright, `tests/test_browser.py`)
ohne Fehler in der Konsole; was `hidden` trägt, ist unsichtbar; das Beispiel wird maskiert;
auf 375 px Breite rollt nichts seitwärts, in allen vier Sprachen und im Dunkelmodus; der Hinweis am Sendeknopf ist ganz lesbar (seit 2.7.0). Ohne Playwright meldet sich die
Prüfung als übersprungen. Status `verbindlich`. Prüfung: T-BROWSER-1, T-BROWSER-2, T-BROWSER-7, T-BROWSER-8,
T-BROWSER-5, T-BROWSER-6.

### NFA-087 Bildschirmgrössen

Die Oberfläche ist in fünfzehn Grössen bedienbar: Handy hoch (360 × 740, 390 × 844,
412 × 915), dasselbe unter der Adressleiste des Browsers (360 × 560, 375 × 553) und sehr schmal (320 × 568), Handy quer (740 × 360, 844 × 390, 915 × 412), Tablet hoch und quer
(768 × 1024, 1024 × 768) und PC (1280 × 800, 1304 × 1040, 1440 × 900, 1920 × 1080). In jeder
Grösse, in beiden Ansichten und allen vier Sprachen ragt nichts seitlich hinaus,
das Originaltextfeld und das Antwortfeld zeigen mindestens acht Zeilen (unter 600 Punkten Höhe
vier), die
Kopfzeile belegt höchstens ein Viertel der Höhe, kein Knopf ragt aus dem Fenster
oder überlappt einen anderen und keine Beschriftung ist abgeschnitten. Unter
30em Höhe (Handy quer) rollen Kopfzeile und Schrittleiste mit, und jede Karte ist
mindestens 25rem hoch (seit 3.0.0-test.48). Die Prüfung steht in der Prüfreihe,
läuft also vor jeder Teststufe. Nebeneinander enden seit 3.1.0 (Meldung 21.12.2026) die
drei Karten in beiden Ansichten auf derselben Höhe, und ihre Hauptknöpfe stehen auf
einer Linie, auch wenn ein Hinweis darunter umbricht. Untereinander endet die offene
Lasche genau am Rand der Karte, mit Ring genau am Ring, ohne Nase (T-GROESSEN-2).
Status `verbindlich`. Prüfung: T-GROESSEN-1, T-GROESSEN-2.

### NFA-052 Skalierbare Grössen

Alle Grössen in `rem`. Status `verbindlich`. Prüfung: T-OBERFLAECHE-28.

### NFA-053 Breiten

Nutzbar ab 378 px Inhalt, ohne waagrechten Rollbalken. Status `verbindlich`. Prüfung:
T-OBERFLAECHE-40, T-OBERFLAECHE-51, T-OBERFLAECHE-91.

### NFA-054 Hell und dunkel

Jede Marke gibt es in beiden Themen. Status `verbindlich`. Prüfung: T-OBERFLAECHE-72,
T-OBERFLAECHE-73, T-APP-23.

### NFA-055 Einheitliche Formen

Eine Rundung je Art von Element. Status `verbindlich`. Prüfung: T-APP-22.

### NFA-056 Bedienung mit dem Finger

Auf dem Handy bleibt die Seite nach einem Sprung dort, wo der Sprung hinführt, und
Menüs bleiben offen, wenn die Tastatur aufgeht oder sich die Adressleiste ein- und
ausblendet. Mit dem Finger setzt MASCHERA keinen Cursor ungefragt in ein Textfeld,
damit die Tastatur nur kommt, wenn man sie holt. Seit dem Handytest vom 20.11.2026 (Android
mit Firefox). Status `verbindlich`. Prüfung: T-OBERFLAECHE-93.

## Kompatibilität

### NFA-060 Plattformen

Linux x86_64 (AppImage, Flatpak, Arch), Windows x64, macOS arm64 und Intel (x86_64),
Docker. Status `verbindlich`. Prüfung: T-VERPACKUNG-12, T-VERPACKUNG-22, T-VERPACKUNG-26.

### NFA-061 Zeichensatz

Der amtliche Zeichensatz der Personenregister wird angezeigt. Status `verbindlich`.
Prüfung: T-SCHRIFTEN-5, T-SCHRIFTEN-6.

### NFA-063 macOS-Minimum je Architektur

Das Mac-Paket für Apple-Chips läuft ab macOS 14, das für Intel ab macOS 13.4. Beide nennen ihr
Minimum in der Info.plist, damit macOS einen zu alten Mac meldet, statt dass die App
wortlos nicht startet. Nach dem Bau prüft der Workflow jede Programmdatei im Bündel auf
Architektur und Minimum und bricht bei einer Abweichung ab. Das Intel-Paket trägt kein
torch und rechnet mit onnxruntime 1.23.2; beide Pakete maskieren vier Referenzbriefe wie
abgelegt ([EN-037](15_entscheide.md)). Die Referenz nennt das Modell, mit dem sie
angelegt wurde; es muss das ausgelieferte aus `packs/ch/modell.json` sein (seit
27.11.2026). Seit dem 23.11.2026. Status `verbindlich`.
Im Release-Lauf hält auch ein Windows-Programm, das nicht startet, das Release an (seit 2.5.1,
Entscheid 28.11.2026); im Handlauf bleibt es ein Messwert. Seit 2.8.0 maskiert auch das
Windows-Paket im Rauchtest die vier Referenzbriefe, und eine Abweichung hält das Release an
wie ein Fehlstart. Seit 3.0.0 bauen Windows und beide Macs ohne torch: der Bau bricht ab,
wenn torch oder transformers in der Bauumgebung liegt oder onnxruntime fehlt, und der
Rauchtest prüft, dass das Paket mit ONNX rechnet. Ob `MASCHERA --mcp` als Fensterprogramm
über Ein- und Ausgabe antwortet, misst der Workflow nach dem Bau von Windows und Mac arm64
(`tools/paket/mcp_pruefen.py`, eine Warnung, kein Halt). Seit 2.9.2
vergleicht auch die Testsuite die vier Referenzbriefe mit dem Modell der Referenz, damit eine
veraltete Referenz vor dem Tag auffällt und nicht erst im Release-Lauf. Prüfung:
T-VERPACKUNG-33, T-VERPACKUNG-34, T-MODELL-13, T-API-46.

### NFA-062 Browser

Ein aktueller Browser mit OKLCH und `color-mix`. Eine Untergrenze fehlt. Die Prüfreihe benutzt Chromium;
auf GitHub laufen Bildschirmgrössen und Bedienung zusätzlich in Firefox, ohne ein Release aufzuhalten.
`MASCHERA_PRUEFBROWSER=firefox` oder `webkit` misst die Bildschirmgrössen mit den Engines von Firefox und Safari.
Von Hand gemessen am 25.12.2026 mit Firefox 162 und WebKitGTK 2.54: alle Grössen, beide Ansichten und vier Sprachen
ohne Befund. Status `offen`, `ohne Prüfung`.

## Wartbarkeit

### NFA-070 Prüfbar ohne Modell

In einem frischen Klon ohne Modell, GPU und Downloads laufen 35 von 44 Prüfungen durch; zwei
brauchen das Modell, drei die gebaute Nomenklatur, eine pywebview, zwei Playwright mit Chromium,
eine ESLint über `npx`, und alle neun melden sich als übersprungen. Nachgezählt im öffentlichen Stand
am 23.12.2026.
Ein Quellexport ohne `.git` genügt.
Status `verbindlich`, `ohne Prüfung`.

### NFA-071 Eine Quelle

Fassung, Port, Goldpfad und Wahllisten haben je einen Verwalter. Status `verbindlich`.
Prüfung: T-VERPACKUNG-6, T-VERPACKUNG-7, T-GOLDPFAD-6, T-API-21.

### NFA-072 Länderspezifisches ist Daten

Status `verbindlich`. Prüfung: T-LABELVERTRAG-EINGEFROREN-3, T-USER-RULES-3.

### NFA-073 Katalog bleibt aktuell

Kein verfolgter Text verweist auf ein Dokument unter `docs/`, das nur noch Wegweiser
nach `specs/` ist (seit 2.9.0, O8-G9). Status `verbindlich`. Prüfung: T-SPECS-1,
T-SPECS-2, T-SPECS-3, T-SPECS-4, T-SPECS-5, T-SPECS-6, T-SPECS-7, T-SPECS-8, T-SPECS-12,
T-SPECS-13.

### NFA-075 Katalog bei jedem Release

Vor jedem Release wird `specs/` nachgeführt. Ohne geändertes Kapitel hält das Release
an, ausser das CHANGELOG sagt mit `Katalog unverändert: <Grund>`, warum. `SECURITY.md`
nennt die aktuelle Fassungsreihe. Jeder neue Prüfpunkt gehört zu einer Anforderung; die
Altliste `tests/specs_altliste.txt` darf nur schrumpfen. Status `verbindlich`. Prüfung:
T-SPECS-9, T-SPECS-10, T-SPECS-11.

### NFA-074 Testfassung vor Release

Status `verbindlich`, `ohne Prüfung`.

### NFA-076 Statische Prüfung

`ruff` prüft bei jedem Push die Fehlerklassen `F` und `E9` (Regeln in `pyproject.toml`,
Fassung im Workflow fest). Weitere Regeln kommen dazu, wenn ihr Bestand abgebaut ist
(seit 2.6.0). Seit 2.7.0 dazu `E402` und `BLE001`, beide nur mit Begründung am Ort, und
`RUF100`, das ein `noqa` meldet, das nichts mehr unterdrückt. Dazu `ANN`: jede Signatur in `app/`, `core/` und
`packs/` trägt Typen; `Any` bleibt erlaubt, wo eine Bibliothek keine liefert. Ob sie
zueinander passen, prüft mypy (`tests/test_typen.py`, ohne mypy übersprungen). Seit 2.8.0
dazu `B` (Bugbear) und `PLE` (Fehlerklassen von Pylint), jeder Treffer einzeln entschieden;
ausgenommen bleibt B904, Begründung in `pyproject.toml`. Seit 2.9.0 dazu `S` (Bandit): im
ausgelieferten Code ist jeder Treffer am Ort entschieden und begründet, für Prüfungen und
Werkzeuge gelten benannte Ausnahmen. Ebenfalls seit 2.9.0 prüft mypy `core/` mit
`--disallow-any-generics`: kein blosses `dict`, `list` oder `set`, und ein Hinweis hat
seine Form an einem Ort (`core.hinweise.Hinweis`), die auch die Antworten der
Schnittstelle verwenden. Status `verbindlich`. Prüfung: T-RELEASE-37.

### NFA-084 Linter für die Oberfläche

ESLint prüft `seiten.js` und die Teile unter `app/static/js/` mit den Fehlerklassen aus
`eslint:recommended` (`tools/eslint.config.mjs`, Fassung fest). Die Teile sind
Module: ein vergessener oder überflüssiger Import und eine Funktion, die niemand benutzt, sind
Fehler. Nennt ein Import einen Namen, den der andere Teil nicht hergibt, bricht die
Konfiguration ab. Die benutzten Browser-Schnittstellen stehen ausdrücklich in einer Liste.
Seit 2.8.0, Module seit 3.1.0. Status `verbindlich`. Prüfung: T-JSLINT-1, T-JSLINT-2.

### NFA-077 Oberfläche in Teilen

Die Oberfläche liegt in Teilen unter `app/static/js/`: native ES-Module ohne Bündler, jeder
nennt seine Importe und Exporte. Die Liste steht nur in `index.html`; Prüfungen und Werkzeuge
lesen sie dort (`tools/oberflaeche_quelle.py`, `tests/oberflaeche_quelle.js`). Jeder Teil wird
geladen, keiner hat mehr als 1200 Zeilen (bis 3.5.0: 1600), keine Funktion mehr als 170 ohne Kommentare (seit 4.0.0, `tools/eslint.config.mjs`). `start()` ruft allein der Einstieg
`haupt.js`, den kein anderer Teil importiert (seit 2.7.0, Module seit 3.1.0). Der Dienst liefert
`.js` immer als `text/javascript`, auch wenn Windows es anders eingetragen hat (T-APP-10). Status `verbindlich`. Prüfung: T-OBERFLAECHE-100.

### NFA-085 Dienst als Paket

`app/` ist ein Python-Paket mit `__init__.py`; seine Module importieren sich als
`from app import …`. Einen Eingriff in den Suchpfad gibt es nur in den Einstiegen
(`serve`, `oberflaeche`, `fenster`, `wsgi`), nur beim Start als Datei und nur für den
Projektstamm; mit `python -m app.<name>` und unter gunicorn entfällt er (seit 2.9.0,
Gegenprüfung O8-G8). Status `verbindlich`. Prüfung: T-APP-25.
In `core/` gibt es keinen Ladekreis zwischen Modulen, auch nicht über Importe in Funktionen (T-APP-27).

### NFA-078 Country Pack über den Lader

Kern und Dienst importieren keinen Pack fest. Länderlogik (Prüfsummen, Generatoren,
Verzeichnis) kommt über `packs.load_pack()` und den Adapter; was in jedem Land gleich
gilt, wie die IBAN nach ISO 13616, liegt im Kern (`core/pruefsummen.py`). Was der Kern
je Tag wissen muss, steht als Feld in `taxonomy.yaml`: `schwere` (Gewicht eines Lecks),
`kennung` (bis ans Ende der Nummer dehnen), `weiterverfolgen` (`wert` oder `teile`); kein
Schweizer Tagname steht im Code von `core/` und `app/`. Die Gruppen der Oberfläche
kommen aus `gruppen:` in `taxonomy.yaml` über `/api/tags` (T-OBERFLAECHE-26). Der Generator für Übungstexte
liegt im Pack (`generators/injector.py`, über `get_injector()`). Seit 2.8.0 steht der
Name des Packs einmal, als `packs.VORGABE`; Packs werden als Ordner gefunden, und Dienst,
Fenster und Werkzeuge nehmen `MASCHERA_PACK`, sonst die Vorgabe. Die Wortlisten der
Nachbearbeitung (`nachbearbeitung.yaml`) sowie «Häufig» und die Platzhalterfarben der
Oberfläche (`oberflaeche.yaml`) sind Daten des Packs.
Status `verbindlich`. Prüfung: T-PATTERNS-16, T-PACK-1, T-PACK-2, T-PACK-3, T-PACK-4.

### NFA-079 Testläufer

`tools/run_tests.py` startet jede Prüfdatei als eigenes Programm. `--nur MUSTER` wählt
aus, `--abdeckung` misst die Abdeckung von `app`, `core` und `packs` mit `coverage`,
auch in Unterprozessen (Einstellungen in `pyproject.toml`), `--streng` macht eine
übersprungene Prüfung zum Fehler. `--neben N` startet N Prüfungen zugleich; was Zeit misst oder
einen Browser bedient (`ALLEIN`), läuft danach allein (seit 4.0.0). Ohne `--streng` bleibt Überspringen erlaubt, weil
der CI Modell und Namenslisten fehlen; `ausliefern.fish` ruft ihn mit `--streng`
(seit 2.7.0). Status `verbindlich`. Prüfung: T-RELEASE-40.

## Betrieb

### NFA-080 Support

Unterstützt wird die aktuelle Fassungsreihe. Erste Antwort auf eine Sicherheitsmeldung
innert 7 Tagen. Status `verbindlich`, `ohne Prüfung`.

### NFA-082 Vertrag und Antwort

Jedes Feld einer echten Antwort steht im Vertrag ([07 API](07_api.md)). Die Antworten
von `/api/anonymisieren`, `/api/zurueckwandeln` und `/api/zustand` haben seit 2.9.0
eine feste Form als Typ (`app/antwortformen.py`, O8-G10); mypy prüft die Stellen, die sie
bauen, und eine echte Antwort trägt genau ihre Schlüssel. Status `verbindlich`.
Prüfung: T-API-30, T-API-24, T-API-42.

### NFA-081 Offline

Ist das Modell da, läuft alles ohne Netz. Status `verbindlich`. Prüfung: T-APP-6.
