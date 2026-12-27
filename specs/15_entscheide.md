# Entscheide

Jeder Entscheid mit Grund. Eine Kennung wird nie neu vergeben.

### EN-001 Was als `ORG` zählt

`ORG` bezeichnet eine **Stelle, der eine Person zugeordnet werden kann**,
Arbeitgeber, Behörde, Verein, Firma, Amtsstelle. Getaggt wird, was über die
Zugehörigkeit auf eine Person zurückführt.

**Nicht** getaggt werden Namen von Registern, Anwendungen und Systemen
(`SAP`, `EasyGov`, `ePortal`, `Zefix`, `Sedex`). Zwei Begründungen, die je
für sich tragen:

1. Ein Registername identifiziert niemanden. Er benennt ein Werkzeug, und
   ein System hat keine Angehörigen.
2. In einem IT-Ticket ist der Anwendungsname der Sachinhalt. Wer ihn
   maskiert, macht das Ticket unbrauchbar, ohne dass jemand geschützt wäre.

Faustregel im Zweifelsfall: *Kann jemand dort angestellt sein?* Ja → `ORG`.
Nein → stehen lassen.

Im Training teilen sich zwei Listen die `ORG`-Plätze: rund 190
Behördennamen je Sprache und rund 20 000 Firmennamen aus dem
Handelsregister (`GETEILT` in `packs/ch/generators/injector.py`). Verdeckte die
Behördenliste die Firmen, sähe das Modell als `ORG` nur Ämter, und hielte
«Šarić & Partner GmbH» für einen Personennamen.

### EN-002 Übermaskierung ist kein Leck

Ein unterdrücktes Datum ist immer teurer als eines zuviel. Die Kette ist
durchgehend so gebaut, bei einem Zielkonflikt gewinnt der Recall.

Das hat eine Grenze, und der `ORG`-Entscheid oben ist sie: wo Übermaskierung
den **Zweck des Dokuments** kostet, wiegt sie doch. Der Merksatz entbindet
nicht vom Nachdenken.

### EN-003 Die Schwellen sind gemessen, nicht gesetzt

`tools/kalibriere_schwellen.py` **setzt keine Schwelle.** Es zeigt für jedes
Tag die Kurve: bei welchem Wert wie viele Lecks entstehen und wie viel
übermaskiert wird. Welcher Punkt richtig ist, ist eine fachliche
Entscheidung, bei `RELIGION` wiegt ein Leck schwerer als bei `TIME`. Dafür
gibt es die Budgets `R`/`A`/`P`, und deshalb schlägt das Werkzeug vor und
schreibt nichts.

⚠️ Tags unter fünf Belegen werden weggelassen. Eine Schwelle auf einer
einzigen Goldspanne ist geraten, nicht gemessen; die Belegzahl steht
deshalb in jeder Zeile.

### EN-004 Eine Form je Sprache

Schweizer Amtsbegriffe haben je Amtssprache **eine** richtige Form (eCH).
Eine unbekannte Sprache führt zu einem Fehler, nicht zu einem stillen
Rückfall auf Deutsch. Eine deutsche Ausprägung in einem französischen
Dokument ist keine Näherung, sondern falsch.

### EN-005 Keine medizinischen Inhaltstags

Der Vertrag kennt keine Tags für Diagnosen, Medikamente oder Behandlungen.
Eine Pathologie ohne Identität ist kein Personendatum; wer sie maskiert,
macht den Arztbericht unbrauchbar, ohne jemanden zu schützen, dieselbe
Überlegung wie beim `ORG`-Entscheid.

Was schützt, ist die **Kennnummer**, über die eine Person zurückgeholt
werden kann. Besonders schützenswert (`bspd`, Klartext nur mit ausdrücklicher
Bestätigung) sind die Kennnummern und Stellen, die eine Gesundheits- oder
Versicherungsbeziehung verraten: `INSURANCE_CARD`, `PATIENT_ID`,
`SOCIAL_INSURANCE`, `INSURANCE_POLICY` und `HEALTHCARE_ORG`.

`ZSR_RCC`, `GLN` und `AHVN13` sind es **nicht**, maskiert werden sie trotzdem.
GLN und ZSR bezeichnen Leistungserbringer, nicht Patientinnen; die AHV-Nummer
ist ein allgemeiner Identifikator und nach revDSG Art. 5 Bst. c für sich kein
besonders schützenswertes Datum. Bis 2.5.0 nannte dieser Abschnitt die drei
fälschlich mit; die Taxonomie führte sie nie so (Gegenprüfung 27.11.2026,
Entscheid des Anwenders 28.11.2026: der Katalog wird korrigiert, nicht die
Taxonomie).

### EN-006 Warum es mehrere Verpackungen gibt und keine `.deb`

Sie unterscheiden sich vor allem in **einer** Frage: fährt das Modell mit (0,9 GB)
oder wird es beim ersten Start geholt? Die Liste steht in
[12 Pakete und Release](12_pakete_release.md).

**Kein `.deb`**, und der Grund ist gemessen. Debian und Ubuntu paketieren
`flask`, `yaml`, `pymupdf`, `olefile`, `qtpy` und `PyQt6-WebEngine`,
**PyTorch, `transformers` und `tokenizers` nicht**. Ein `.deb` könnte seine
Hauptabhängigkeit also nicht aus dem System beziehen. Das Flatpak deckt
Debian, Ubuntu, Fedora und openSUSE in **einem** Bauweg.

Ein Paket, das seine Bibliotheken mit dem System teilt, ist kleiner, und
erbt jede Fassungsverschiebung zwischen zwei Paketquellen: liegt eine
Bibliothek in einer anderen Fassung vor als die, gegen die PyTorch gebaut
wurde, startet die Anwendung nicht. **Wer sich Bibliotheken teilt, teilt
auch die Unstimmigkeiten.** AppImage und Flatpak können diesen Fehler nicht
haben, weil sie nichts teilen.

### EN-007 Das Modell wird geholt, aber erst gefragt

Wo das Modell nicht mitfährt, **fragt der erste Start**: er nennt Quelle,
Grösse und Ziel, und «Später» schliesst die Anwendung, ohne etwas zu laden.
Wer nur über WLAN laden will und gerade nicht darin ist, soll nicht vor
vollendete Tatsachen gestellt werden. Danach läuft alles ohne Netz.

Im Flatpak ist `--share=network` deshalb die einzige heikle Erlaubnis, und
sie steht sichtbar am Paket. Sie wird für **einen** Vorgang gebraucht,
nicht fürs Maskieren, nicht fürs Öffnen eines Dienstes, nicht für
Statistik.

### EN-008 Kein Zugriff auf das Heimatverzeichnis

Das Flatpak erhält **kein** `--filesystem=home`. Dokumente kommen über das
Dateiauswahl-Portal herein, das ausserhalb des Sandkastens läuft und genau
die eine gewählte Datei hereinreicht. Damit ist «es liest nur, was du ihm
gibst» keine Zusage mehr, sondern eine Eigenschaft.

### EN-009 Eine Quelle für die Fassung

`VERSION` in `app/serve.py` ist die einzige Quelle, weil sie früher an sechs
Stellen stand. Die Bauskripte lesen sie mit `tools/paket/fassung.fish`.

### EN-010 Die Zahl steigt bei jeder Auslieferung

Die dritte Stelle steigt immer. Eine Zahl, die zwei verschiedene Stände
bezeichnet, ist in einem Fehlerbericht wertlos.

### EN-011 Testfassungen vor dem Release

Rückmelderunden laufen als `X.Y.Z-test.N` auf einer eigenen Testinstanz. Nur ein
fertiger Stand wird Release. Die Testinstanz trägt immer die neueste Fassung, nach einem
Release dessen Stand, und bleibt dabei gelb und mit «Fehler melden» (Entscheid 23.12.2026).

### EN-012 Ausgeliefert wird die torch-Kette (bis 2.9, abgelöst durch EN-039)

Der ONNX-Läufer int8 ist viel kleiner, leckte im Vergleich am selben Testset aber
mehr. Übermaskierung ist kein Leck, ein Leck schon. Deshalb fuhr torch mit. Der Grund galt
für int8; ONNX FP32 rechnet dieselben Zahlen wie torch ([EN-039](#en-039-appimage-und-docker-abbild-rechnen-mit-onnx-fp32-seit-2100)).

### EN-013 `ch-v63b` bleibt das Arbeitsmodell (bis 2.4, abgelöst durch EN-038)

Andere Läufe waren auf einzelnen Grössen besser. Die Schwellen sind aber auf
`ch-v63b` kalibriert, und richtig eingestellt liess es weniger Lecks als der Herausforderer. Ein
Wechsel verlangt neue Kalibrierung und mehrere Keime.

### EN-014 Keine Epochenänderung

Zwei Epochen brachten im Mittel über vier Keime weder bessere Werte noch weniger
Lecks, `ORG` wurde schlechter. Es bleiben drei.

### EN-015 Sequenzlänge 512

Der längste Trainingssatz hat 285 Token, bei 256 fielen Beispiele weg. Weil je
Stapel aufgefüllt wird, kostet 512 keinen Speicher.

### EN-016 Haltezone

Ein Zehntel der Nomenklaturwerte bleibt für die Auswertung reserviert. Nur so
lässt sich sehen, ob das Modell die Form gelernt hat statt der Liste.

### EN-017 Modell von einem festen Commit

Das Modell kommt von einem festen Commit auf Hugging Face, nie von `main`, und
jede Datei wird gegen ihre Prüfsumme geprüft.

### EN-018 Vokabular immer an

Der Schalter für das Vokabular ist weg. Wer es nicht braucht, arbeitet mit der
Antwort des KI-Werkzeugs weiter.

### EN-019 Grün heisst lokal, Rot heisst hinaus

Die Farbe sagt, ob man noch auf dem Gerät arbeitet. Die Spalte «hinaus» trägt
Rot, am Sendeknopf steht, dass der Text das Gerät verlässt.

### EN-020 Schriften

IBM Plex Sans und Mono für alles, nur die Wortmarke in Barlow Condensed. Die
Schriften liegen im Paket, nichts wird nachgeladen.

### EN-021 Knöpfe im Fuss der Kachel

Hauptknöpfe stehen im Fuss, nicht im Textfeld. Wird es eng, verlieren zuerst die
Nebenknöpfe ihr Wort.

### EN-022 Kopf nach Platz

Wird es eng, fällt zuerst «100% lokal», dann der Spruch, dann wird die Sprachwahl
zur Auswahlliste, zuletzt fällt der Schriftzug.

### EN-023 Tab folgt dem Arbeitsweg

Tab geht nur über Felder, Hauptknöpfe und die Vorlagenwahl, von 01 bis 05, «Neu» zuletzt. Nebenknöpfe erreicht man
mit den Pfeiltasten. Die Reihenfolge der Arbeit ist wichtiger als die Reihenfolge
im Quelltext.

### EN-024 Willkommensschirm mit Bildern der echten Oberfläche

Stärken standen sonst nur auf der Webseite. Die Bilder kommen aus der App und
werden vor dem Release neu aufgenommen, wenn sich die Oberfläche geändert hat.

### EN-025 Marken im Fenster liegen in den Einstellungen

Das eigene Fenster vergisst den Browserspeicher. Marken wie «nicht mehr anzeigen»
liegen dort in den Einstellungen, im Browser und auf dem Server im `localStorage`,
damit sich Anwender eines Servers keine Marke teilen.

### EN-026 Ein Befehl für das Release

Der Start des Befehls gibt jeden Schritt darin frei. Er prüft zuerst alles, was
sich prüfen lässt, und hält beim ersten Fehler an. GitHub baut alle Pakete.

### EN-027 Kein Cache für den Flatpak-Bau

Der Flatpak-Bau dauert rund 20 Minuten, davon 10 für `flatpak build-bundle`. Ein
Cache spart 2 bis 3 Minuten und bringt eine weitere Fehlerquelle in den
Release-Lauf.

### EN-028 Nur eine Paketquelle

Eine zusätzliche Paketquelle erlaubt Dependency Confusion. torch kommt einzeln
ohne Abhängigkeiten, alles andere nur von PyPI.

### EN-029 Keine Telemetrie, auch nicht fremde

MASCHERA enthielt über eine Abhängigkeit ungewollt eine Bibliothek, die beim Laden
eine Verbindung zu einem Telemetrie-Dienst öffnete. Dokumente liefen nie durch sie.
Sie ist entfernt, die Telemetrie wird an jedem Start abgeschaltet, und die
Abhängigkeit, die sie brachte, ist begrenzt. Seit 2.5.1 kommt PyMuPDF 2.x zurück, aber
nur als Kern: `requirements-pdf.txt` wird überall mit `--no-deps` installiert, und die
Zusatzpakete mit onnxruntime fehlen (siehe EN-033, `tests/test_fenster.py` Punkt 31).

### EN-030 Bestehende Geschichte auf GitHub

Der öffentliche Stand wächst durch normale Commits ohne Force-Push. Für den Zweig
`main` gilt ein Regelsatz dagegen.

### EN-031 Erkennen und Maskieren getrennt

Ein Tag kann erkannt werden, ohne ersetzt zu werden. Die Politik liegt in Daten,
sie lässt sich ohne Neutraining ändern.

### EN-032 Der Katalog wird bei jedem Release nachgeführt

`SPEC.md` stand vom 26.9. bis 30.10.2026 still, ohne dass etwas anschlug. Eine Maschine
sieht nicht, ob ein Satz stimmt, aber ob jemand hingesehen hat. Deshalb hält ein
Release ohne geändertes Kapitel an, und «unverändert» muss begründet sein. Eine
Sperrklinke hält neue Prüfpunkte an Anforderungen.

### EN-033 Brotli-Filter werden überschrieben, nicht gesucht

PyMuPDF bringt Brotli 1.2.0 statisch mit, das einen Schreibzugriff ausserhalb des Puffers
hat (CVE-2026-111497), und keine Fassung enthält den Fix. Mit harmlosen Proben gemessen
dekodiert MuPDF `/Filter` und `/F`, `BrotliDecode` und die Kurzform `Br`, als Name, im
Array, indirekt, mit `#xx` im Namen, in Objektströmen schon beim Öffnen und in
Inline-Bildern beim Textauszug. Ein kaputter Strom lässt es zudem hängen.

Die erste Fassung suchte Schlüssel und Wert. Eine Gegenlese fand vier Wege darum herum.
Deshalb werden jetzt drei Stufen genutzt:

1. Vor dem Öffnen wird jeder Brotli-Name in der Datei durch einen gleich langen,
   unbekannten Namen ersetzt, wo immer er steht. Ohne Namen gibt es keinen Filter.
2. Vor dem Öffnen wird jeder Objektstrom selbst ausgepackt und gelesen, denn ein Name darin
   steht nicht im Klartext der Datei, und liegt der Katalog in einem Strom, der darauf
   zeigt, dekodiert schon `open()`. Ein Objektstrom, der nicht Flate ist, wird abgewiesen,
   ebenso ein indirekter `/Filter` und ein indirektes `/F`, dessen Ziel nicht in der Datei
   steht. Seit 2.9.0 wird zudem jeder Strom mit Filter so ausgepackt, wie MuPDF ihn liest
   (Flate, LZW, RunLength, ASCIIHex, ASCII85, Prädiktor TIFF und PNG mit allen fünf
   Zeilenarten, Parameter je Filter), und nach Brotli-Namen durchsucht, sobald er ein
   Objektstrom sein könnte, auch wenn er mit Leerraum oder einem Kommentar beginnt. Was
   die Wache nicht sicher gleich lesen kann (ein Verweis als Filter oder Parameter, eine
   unbekannte PNG-Zeilenart, TIFF mit anderer Bittiefe als 8), wird abgewiesen statt
   durchgelassen. Ein Abgleich mit MuPDF selbst hält fest, dass beide dasselbe lesen.
3. Nach dem Öffnen werden alle Objekte und danach alle Ströme geprüft, vor dem Textauszug.
   So fallen auch Inline-Bilder und PDF auf, die wirklich Brotli nutzen. Die Ströme einer
   Seite werden zusätzlich zusammen geprüft, denn für MuPDF sind sie ein Strom: Ein
   Inline-Bild kann über die Grenze laufen. Das fand die wöchentliche Prüfung in 2.3.0.

Seit 3.1.0 öffnen Lesen und Schwärzen auf demselben Weg (`pdf_oeffnen`). In vielen Megabyte
Bilddaten kommt die Zeichenfolge `/Br` zufällig vor; ein Scan von 76 MB wurde deshalb gelesen, aber
nicht geschwärzt, und beim Lesen drei Bytes im Bild überschrieben. MuPDF bekommt weiterhin immer die
entschärfte Fassung. Erst im geprüft offenen Dokument werden die ursprünglichen Bildbytes
zurückgelegt, danach folgt dieselbe Prüfung noch einmal. Liegt ein Fund ausserhalb eines Bildes,
lehnt das Schwärzen ab. Ein erster Entwurf öffnete stattdessen das Original, wenn jeder Fund in
Stromdaten zu liegen schien; die Gegenprüfung täuschte ihn mit einer Datei von 600 Bytes
(T-SCAN-PDF-21).
   Geprüft wird ab dem ersten `BI` bis zum Ende, damit ein `EI` in einem String die Suche
   nicht vorzeitig beendet.

Ein gültiges PDF mit indirektem Filter wird damit abgewiesen, ebenso ein Strom mit
Inline-Bild und einer Ressource namens `/Br`. Das ist selten, und die
Meldung sagt, was man tun kann. Die Wache fällt erst weg, wenn PyMuPDF einen Decoder ab
Brotli 1.2.1 mitbringt **und** ein kaputter Strom nicht mehr hängt. Das neue Brotli allein
genügt nicht: PyMuPDF 2.1 bringt Brotli 1.2.1 mit, hängt aber mit einem kaputten Strom
weiter wie 1.28.2 (gemessen am 7.11.2026, ohne Wache, beide nach 20 s abgebrochen).

**Nachtrag 2.5.1 (27./28.11.2026).** Zwei Gegenprüfungen durch ein zweites Modell fanden
acht Wege an der Vorprüfung vorbei (Köder für `/F`, Prädiktor im Objektstrom, `stream` mit
CR, `%` in einem String, `]` in einem String, leeres Array, Kommentar vor `stream`,
`%/Encrypt` als Kommentar). Alle sind geschlossen, aber das Muster ist klar: Eine Prüfung
mit Suchmustern liest PDF anders als MuPDF, und wo beide auseinandergehen, kommt ein
Angriff durch. Entscheid des Anwenders: zwei Schichten dahinter.

1. **PyMuPDF ab 2.2**, nur der Kern (`--no-deps`, EN-029). Darin Brotli 1.2.1 ohne den
   Schreibzugriff; dazu MuPDF 1.28.6 mit der Korrektur von CVE-2026-112036.
   **Ausnahme Intel-Mac** (Entscheid 28.11.2026, nach dem ersten Release-Lauf): PyMuPDF 2.x
   hat kein Rad für macOS x86_64. Das Intel-Paket trägt deshalb 1.28.2 wie in 2.5.0
   (`tools/paket/requirements-pdf-macos-intel.txt`, nur als Rad), ohne diese Korrektur;
   dort schützen die Vorprüfung und der eigene Prozess mit Zeitgrenze. Dieselbe Fassung
   trägt CVE-2026-120752 (nur über `add_freetext_annot` erreichbar, MASCHERA schreibt keine
   Anmerkungen) und CVE-2026-112036 (Signaturfelder, als erreichbar angenommen; ein Absturz
   trifft nur den Leseprozess), dazu CVE-2026-82035 und CVE-2026-3029 (Pfad-Traversal im
   Kommandozeilenwerkzeug von PyMuPDF, nicht erreichbar). Alle vier stehen mit Begründung im
   Kopf der Datei (seit 2.8.0).
2. **Eigener Prozess** für jedes PDF, mit 300 s Zeitlimit (seit 3.1.0 je MB acht Sekunden mehr, höchstens 840 s) und 3 GB Adressraum (Linux;
   macOS setzt es nicht durch, Windows kennt es nicht). Ein kaputter Strom lässt auch 2.2
   noch hängen (gemessen am 28.11.2026, ohne Wache, nach 20 s abgebrochen); jetzt bricht
   der Leser ab und nicht der Dienst. Dazu höchstens 256 MB ausgepackter Inhalt in
   `pdf_pruefen()`, Bilder seit 3.1.0 getrennt gezählt (6 GB Bildpunkte, nacheinander gelesen):
   ein Scan mit 30 Seiten kam vorher nicht durch. Ein einzelnes Bild über 300 MB wird vor dem
   Auspacken abgewiesen, nach Kopf und nach gezählter Länge (T-API-67).

Die Wache bleibt als erste Schicht. Ihre bekannten Fehlalarme bleiben auch: `/Br` in
unkomprimiertem Text wird zu `/~b`, und ein Stromkopf mit `/Br` in einem String wird
abgewiesen. Beides ist selten und verliert keine Personendaten.

**Bekannte Grenze:** Verschlüsselte PDF. Ihre Ströme sind vor dem Öffnen nicht lesbar, und
Formulare mit Rechteschutz sind häufig, deshalb gilt dort nur die Regel für indirekte
Filter. Ein Objektstrom ohne `/ObjStm` in einem anderen Filter als Flate fällt ebenfalls
nicht auf. Der Ersatzname `/~b` kommt in echten PDF nicht vor.

### EN-034 Bilder werden nur ersetzt, wenn sie anders aussehen

Die Fotos trugen Fassung und Laufzeit, deshalb galt jedes Bild bei jedem Release als
geändert. Beide fehlen jetzt in der Aufnahme. Verglichen wird das Aussehen mit 2 %
Farbtoleranz und bis zu 500 abweichenden Pixeln, denn zwei Läufe unterscheiden sich auch
ohne Änderung um bis zu rund 300 Pixel. Eine winzige Änderung, etwa ein einzelnes Zeichen,
kann darunter bleiben und wird dann erst mit der nächsten grösseren Änderung ersetzt.
Der Halt vor dem Release vergleicht einen Fingerabdruck der Oberfläche statt Commit-Zeiten.

### EN-035 Der ganze Check läuft vor dem Release

2.3.0 ging hinaus, und erst die Wochenroutine fand die Umgehung der Brotli-Wache. Deshalb
läuft derselbe Check vor jedem Release auf dem Stand, der hinausgeht. Der Nachweis gilt für
genau einen Commit, jede weitere Änderung verlangt ihn neu.

### EN-036 Der Kopf der GitHub-Seite

Zuerst zählt, was MASCHERA ist und wie es aussieht: Logo, ein Satz, Vorschau, Webseite,
Download. Die Vorschau ist ein einziges Bild, weil zwei Bilder auf dem Handy nicht gleich
hoch blieben. Die Knöpfe führen zum Abschnitt auf der Webseite, dort stehen die Hinweise zum
Modell und zu den fehlenden Signaturen. Aussagen wie «GDPR by design» stehen nicht in den
Badges: Das sind Rechtsaussagen ohne Beleg, und MASCHERA ersetzt die eigene Prüfung nicht.

### EN-037 Intel-Macs rechnen mit ONNX FP32

Für macOS x86_64 gibt es kein aktuelles torch mehr: das letzte Rad ist 2.2.2, nur bis Python
3.12, und transformers 5 verlangt torch 2.6. Das Intel-Paket rechnet deshalb dieselben
Gewichte als ONNX FP32 mit onnxruntime 1.23.2, dem letzten x86_64-Rad, dessen Bibliothek macOS 13.4
verlangt. Gemessen am 23.11.2026 auf dem Golddokument-Testset und auf 200 synthetischen
Fällen: dieselben Lecks und Übermaskierungen, jede Zeile je Dokument gleich, kein
Vertrauenswert kippt an einer Schwelle. INT8 schied aus, weil 7 % der Token ein anderes
Label bekamen. Der Export entsteht im Workflow und wird dort streng gegen torch geprüft
(`tools/onnx_vergleich.py`). Gebaut wird auf `macos-15-intel`, dem letzten x86_64-Runner von
GitHub, bis etwa August 2027. Danach endet der Intel-Bau, sofern sich kein anderer Weg
findet. Apple-Chips blieben bis 2.9 bei torch, seit 3.0.0 rechnen sie gleich ([EN-039](#en-039-appimage-und-docker-abbild-rechnen-mit-onnx-fp32-seit-2100)).

Seit 2.9.0 angekündigt (Strategiebericht S18), in beiden README: Das letzte Release vor
dem Ende der Intel-Runner ist das letzte für Intel-Macs, bleibt herunterladbar und bekommt
keine Korrekturen mehr. Der Weg danach ist das Docker-Abbild. Mitentscheidend ist
PyMuPDF 1.28.2 mit zwei offenen Lücken, das sich für x86_64 nicht ersetzen lässt.

### EN-038 `ch-v71f` wird das Arbeitsmodell (seit 2.5)

`ch-v71f` setzt `ch-v63b` fort, statt von vorn zu trainieren: der Kopf bekommt
`JOBTITLE` und `FAMILYROLE`, `ch-v63b` hält als Lehrer das alte Verhalten fest
(Gewicht 4), nur Namen in Protokollköpfen dürfen von `ORG` zu Personen umlernen.
Ein Neulauf von vorn leckte bei mehreren Keimen mehr als `ch-v63b`. An den
Golddokumenten: 6 Lecks wie `ch-v63b`, Micro-F1 0.757 statt 0.736. In einem
Dokument stehen dafür zwei kleine neue Teilstücke statt einer Kennung. Der
Anwender hat das als Ausnahme angenommen (25.11.2026), weil Namen in
Protokollköpfen sonst als Organisation offen blieben (Prüfset `protokoll`: 6
offene Namen statt 28 beim Vorläufer `ch-v70`). EN-014 gilt für Läufe von vorn; das Weiterlernen braucht 2 Epochen.

### EN-039 AppImage und Docker-Abbild rechnen mit ONNX FP32 (seit 3.0.0)

Dieselben Gewichte wie [EN-037](#en-037-intel-macs-rechnen-mit-onnx-fp32), als ONNX FP32 mit
onnxruntime 1.23.2 statt mit torch (Strategiebericht S12, Schritt 2). Gemessen mit
`ch-v71f` auf derselben Maschine: Golddokumente und 2000 synthetische Fälle mit genau
denselben Zahlen wie torch, 1157 Spannen gleich, grösste Wertdifferenz 1.1e-05, kein
Vertrauenswert kippt an einer Schwelle. Die AppImage wird dadurch 1429 statt 1629 MB
gross, torch, transformers und ihre Abhängigkeiten fallen weg; sympy, mpmath,
huggingface_hub und hf_xet kommen mit onnxruntime und tokenizers, werden nie geladen und
gehen als Ballast hinaus (`tools/paket/ballast.txt`).
Exportiert wird bei jedem Bau aus den Sperrlisten (`tools/paket/onnx_bauen.fish`, im
Dockerfile die Stufe `onnx`): Gewichte gegen das Manifest, Export, Prüfsummen für jede
Datei, dann streng gegen torch. Ohne `pruefsummen.json` oder mit einer abweichenden Datei
startet der Dienst nicht. Seit 3.0.0-test.5 (Schritt 3) rechnen auch Windows und Mac arm64
so, aus demselben Export wie das Intel-Paket (Job `onnx-export` in `pakete.yml`). Die Bauten
nehmen den ganzen ONNX-Ordner mit und prüfen ihn gleich gegen `pruefsummen.json`, damit der
Bau abbricht und nicht der Start; der Rauchtest prüft, dass das Paket mit ONNX rechnet.
Flatpak und Arch folgten, als die ONNX-Fassung auf Hugging Face lag, weil sie das Modell
beim ersten Start dort holen (seit 3.0.0-test.9).

### EN-040 `ch-v74b` wird das Arbeitsmodell (seit 3.1.0)

Bleiben Firmen im Klartext, stand ein Name neben einer Firma zu oft offen. `ch-v74b` setzt
`ch-v71f` mit 6000 Zusatzbeispielen für diese Formen fort ([08](08_synthese_training.md)).
Zwei Keime (1291, 4711) ergaben fast dieselben Zahlen; genommen wurde 4711. Gegen `ch-v71f`:
synthetisch 18 statt 28 Lecks, Micro-F1 0.910 statt 0.900; Golddokumente 0 wie bisher, 0.718
statt 0.712; Protokoll-Prüfset 0.791 statt 0.762; Wikipedia 45 statt 49 von 770 lesbar; eigene
Testsätze für die schwachen Stellen: Firma 8 statt 57 von 700, Name 2 statt 52 von 400, Ort 4
statt 13 von 200. Diese Testsätze ähneln den Zusatzvorlagen, sie zeigen den Gewinn zu günstig.
Ohne die Regeln aus T-INFERENCE-Z29 bliebe je Keim eine Goldspanne offen; die Regeln entstanden
an diesen zwei Stellen, die Golddokumente sind dafür kein unabhängiger Test mehr. Mit den
Erkennungsregeln aus der Gegenprüfung vom 22.12.2026 (T-INFERENCE-Z30) sind es synthetisch
16 Lecks und Micro-F1 0.909, sonst dieselben Zahlen. Frühere
Versuche (`ch-v72a`, `ch-v72b`, `ch-v73a`, `ch-v73b`) leckten auf den Golddokumenten und
wurden verworfen.

### EN-041 `ch-v83` wird das Arbeitsmodell (seit 3.5.0)

`ch-v74b` maskierte in Tabellen und Zeitungstexten viele gewöhnliche Zahlen und Wörter und liess
in Tabellen 426 von 5351 Angaben offen. `ch-v83` setzt es in mehreren Schritten fort
([08](08_synthese_training.md)), zum ersten Mal auch mit veröffentlichten Texten (Wikinews, Namen
ersetzt) statt nur mit erzeugten. Gegen `ch-v74b`: synthetisch 12 statt 16 Lecks, Micro-F1 0.936
statt 0.909; Golddokumente 0 wie bisher, 0.772 statt 0.718 (im Bereich des Zufalls bei neun
Dokumenten); Protokoll-Prüfset 1 Leck wie bisher; Wikipedia 54 statt 45 von 770 lesbar, im Kern 2 statt
4 von 533. Verworfen wurden Zwischenstände, die in den Golddokumenten eine Aktennummer offen
liessen. Dazu gehört die Schwelle `CASE_ID: 0.30`: sie wurde an einem Golddokument gefunden, die
Golddokumente sind für Aktennummern damit kein unabhängiger Test mehr. Eine eigene Probe mit 260
Nummern in Sätzen ausserhalb des Trainings ergab keine offene.

Die Wortschatz-Tabelle liegt in den Paketen als fp16 (`--tabelle-halb`, T-MODELL-19), verlustfrei,
weil sie vor dem Messen gerundet wurde. Das ONNX-Modell ist damit 0.87 statt 1.27 GB gross.

### EN-042 Vokabular mit Passwort, freiwillig (seit 3.5.0)

Die gesicherte Vokabulardatei war der einzige Ort, an dem MASCHERA die echten Werte lesbar ablegt. Entscheid
vom 25.12.2026: Ein Passwort schützt sie, bleibt aber freiwillig, denn ein vergessenes macht den Text für immer
unumkehrbar. Verworfen: der Schlüsselbund des Betriebssystems (die Datei ginge nur auf demselben Gerät auf) und
ein Endpunkt im Server (das Wörterbuch soll ihn beim Sichern nie erreichen). PBKDF2 statt Argon2, weil Browser
nur PBKDF2 mitbringen.
