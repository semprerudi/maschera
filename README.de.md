<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/bilder/logo-dunkel.png">
  <img src="docs/bilder/logo-hell.png" alt="MASCHERA" height="80">
</picture>

### Kostenlose Maskierung von Personendaten in Schweizer Dokumenten, auf Ihrem eigenen Gerät.

[English](README.md) · **Deutsch** · [Français](https://www.maschera.ch/fr/) · [Italiano](https://www.maschera.ch/it/)

<p>
<img src="https://img.shields.io/badge/Tags-47-1f5f3d" alt="47 Tags">
<img src="https://img.shields.io/badge/Sprachen-DE%20FR%20IT%20EN-1f5f3d" alt="Deutsch, Französisch, Italienisch, Englisch">
<img src="https://img.shields.io/badge/l%C3%A4uft%20auf-CPU-1f5f3d" alt="Läuft auf der CPU">
<img src="https://img.shields.io/badge/offline-ohne%20Konto-1f5f3d" alt="Offline, ohne Konto">
<img src="https://img.shields.io/github/v/release/semprerudi/maschera?label=Fassung&amp;color=555" alt="Aktuelle Fassung">
<a href="LIZENZ.md"><img src="https://img.shields.io/badge/Lizenz-MIT%20%2F%20AGPL--3.0-555" alt="Lizenz"></a>
<a href="https://scorecard.dev/viewer/?uri=github.com/semprerudi/maschera"><img src="https://api.scorecard.dev/projects/github.com/semprerudi/maschera/badge" alt="OpenSSF Scorecard"></a>
</p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/bilder/vorschau-de-dunkel.png">
  <img src="docs/bilder/vorschau-de-hell.png" alt="MASCHERA dreispaltig und einspaltig, mit einem erfundenen Beispiel maskiert">
</picture>

**[www.maschera.ch](https://www.maschera.ch/)**

<p>
<a href="https://www.maschera.ch/#herunterladen"><img src="https://img.shields.io/badge/Download-Windows-1f5f3d?style=for-the-badge" alt="Herunterladen für Windows"></a>
<a href="https://www.maschera.ch/#herunterladen"><img src="https://img.shields.io/badge/Download-macOS-1f5f3d?style=for-the-badge" alt="Herunterladen für macOS"></a>
<a href="https://www.maschera.ch/#herunterladen"><img src="https://img.shields.io/badge/Download-Linux-1f5f3d?style=for-the-badge" alt="Herunterladen für Linux"></a>
<a href="https://www.maschera.ch/#herunterladen"><img src="https://img.shields.io/badge/Download-Docker-1f5f3d?style=for-the-badge" alt="Herunterladen für Docker"></a>
</p>

</div>

**Freie Open-Source-Software, die Personendaten (PII) in Schweizer
Dokumenten maskiert: auf dem eigenen Gerät, auf der CPU, ohne GPU und
im Betrieb ohne Netz.** Vier Sprachen: Deutsch, Französisch,
Italienisch, Englisch.

Sie haben ein Schreiben, einen Mailverlauf oder ein PDF und wollen ein
KI-Werkzeug darüber fragen, aber die Namen, AHV-Nummern und Adressen
sollen nicht mit. MASCHERA ersetzt sie durch Platzhalter:

    Sehr geehrte Frau Brülhart       ->   Sehr geehrte Frau [FULLNAME_1]
    AHV 756.1234.5678.97             ->   AHV [AHVN13_1]
    Lindenstrasse 12, 3011 Bern      ->   [STREET_1] [BUILDINGNUM_1], [ZIPCODE_1] [CITY_1]

Den maskierten Text geben Sie dem Dienst Ihrer Wahl. Die Antwort fügen Sie
zurück ein, und MASCHERA setzt die echten Werte wieder ein.

**Oder eine ganze Datei, maskiert im eigenen Format (seit 3.0.0).** Ziehen
Sie ein Word-, PDF-, PowerPoint-, Excel- oder OpenDocument-Dokument oder ein
Bild hinein, gibt MASCHERA es maskiert zurück: Word und die
Büroformate mit Formatierung, PDF und Bilder mit schwarzen Balken; Text in
Scans und Bildern wird erkannt und ebenfalls geschwärzt. Bevor die Datei
zurückkommt, liest MASCHERA sie noch einmal; steht darin noch ein Wert,
bekommen Sie die Datei trotzdem, mit einer Warnung, wo er steht. MASCHERA
übernimmt keine Haftung: prüfen Sie die Datei selbst und schwärzen Sie wenn
nötig fertig.

Bearbeitet der KI-Dienst eine solche Datei, nimmt MASCHERA auch die
bearbeitete Word-, PowerPoint-, Excel-, OpenDocument- oder Textdatei zurück
und setzt die echten Werte wieder ein (seit 3.5.0).

<p align="center">
  <img src="docs/bilder/demo-de.gif" width="840" alt="Ein erfundener Brief als Word-Datei wird maskiert, als Word mit Platzhaltern geöffnet und in einen KI-Dienst eingefügt, und die Antwort kommt mit den echten Werten zurück">
  <br><sub>Schärfer, in vier Sprachen und im dunklen Modus: <a href="https://www.maschera.ch/#ablauf">www.maschera.ch</a></sub>
</p>

Gedacht für alle, die mit Schweizer Dokumenten arbeiten: Verwaltungen von
Bund, Kantonen und Gemeinden, Unternehmen, Kanzleien, Vereine und
Privatpersonen. Nützlich überall, wo das Datenschutzgesetz (DSG/revDSG)
oder die DSGVO gilt: Was MASCHERA findet, bleibt aus dem Text, den Sie
weitergeben. Die eigene Kontrolle ersetzt das nicht (siehe die Messungen
weiter unten).

**Die Erkennung läuft vollständig auf Ihrem Gerät.** Im Betrieb wird
nichts nachgeladen und nichts gesendet, auch keine Schriften, keine
Symbole, keine Statistik. Einen Endpunkt, der Text verschickt, gibt es
nicht und wird es nicht geben; der Weg nach draussen führt immer über
Ihre Zwischenablage.

⚠️ **Das Modell ist 0,9 GB gross, und es gibt zwei Zuschnitte.** Die
AppImage, der Windows-Installer, beide Mac-Pakete und das Docker-Abbild
tragen es mit: herunterladen,
starten, fertig. Das Flatpak holt es **einmal beim ersten
Start**: aus einer benannten Quelle, mit Prüfsumme, und erst nachdem Sie
zugestimmt haben. Wer gerade kein WLAN hat, lehnt ab und holt es ein
andermal. **Danach ist beides gleich offline.**

*maschera* ist italienisch für **Maske** und trägt die Landeskennung
**CH** in der Mitte.

- Modell: [semprerudi/maschera-ch-v83](https://huggingface.co/semprerudi/maschera-ch-v83)
- Fehler melden: [neue Meldung](https://github.com/semprerudi/maschera/issues/new?template=fehler.yml) (in der App: Menü, «Fehler melden», kopiert vorher die Systeminfo); Sicherheitslücken [vertraulich](https://github.com/semprerudi/maschera/security/advisories/new)

> ⚠️ **Pseudonymisierung, nicht Anonymisierung.** Solange das Wörterbuch
> existiert, ist der Vorgang umkehrbar, und die Daten bleiben nach revDSG
> Personendaten. Deshalb heisst der Knopf «Maskieren».

Aufbauend auf [rizzo-pii](https://github.com/Rizzo-AI-Academy/rizzo-pii)
von Simone Rizzo (MIT). Keine Verbindung zum Originalprojekt, keine
Markenrechte an "Rizzo AI Academy" beansprucht.

<p align="center">
  <img src="docs/bilder/ablauf-de.svg" width="860" alt="Animierte Skizze: Personenangaben werden auf dem Gerät zu Platzhaltern, nur diese gehen zum KI-Dienst, und das Vokabular macht aus der Antwort den finalen Text">
  <br><sub><a href="https://www.maschera.ch/so-arbeitet-maschera/">Jeden Schritt im Detail ansehen</a></sub>
</p>

### Was MASCHERA alles kann

- **Sicher:** Läuft ganz auf Ihrem Gerät · Kein Konto, kein Abo, kein Netz · Verschickt nie Text · Speichert kein Dokument und kein Protokoll · Vokabular mit Passwort verschlüsselt sichern · Freie Software, Messungen offen
- **Stark:** 47 Arten von Personendaten · Deutsch, Französisch, Italienisch, Englisch · AHV, IBAN und UID mit Prüfziffer · Nummern auch mit Tippfehler · Auch gesperrte Schrift wie «M u s t e r»
- **Alle üblichen Dateien:** Word, Excel, PowerPoint, OpenDocument · PDF, auch mit Passwort · Mails aus Outlook und Thunderbird · HTML, CSV, JSON, RTF und weitere · Office und Text im selben Format zurück
- **Mehrere Dateien:** Bis zu 30 Dateien auf einmal · Word, Excel, PDF und Bilder gemischt · Dieselbe Person, überall derselbe Platzhalter · Alle maskiert in einem ZIP zurück · Bearbeitete Dateien zusammen zurückwandeln
- **Scans und Fotos:** Schräg, quer oder auf dem Kopf · Blass gedruckt oder im Schatten fotografiert · Tabellen mit Linien · Formulare mit einem Kästchen je Buchstabe · Bilder in Word, Excel, PowerPoint und PDF
- **Praktisch:** Hineinziehen, maskiert zurückerhalten · Mit Platzhaltern oder geschwärzt · Korrigieren mit einem Rechtsklick · Auch Kommentare, Fusszeilen und Links · Wartet neben der Uhr, sofort bereit
- **Mit KI weiterarbeiten:** ChatGPT, Claude, Copilot, Gemini, Mistral · Eigene Vorlagen für Prompts · KI-Antwort zurückwandeln · Auch ganze Dateien, die die KI bearbeitet hat · Veränderte Platzhalter werden gemeldet
- **Für Organisationen:** Windows, macOS, Linux und Docker · Als Dienst im eigenen Netz · Vorgaben der IT für alle · Eigene Regeln für Ihre Nummern · Schnittstelle und MCP

### Welche Dateien gehen, hin und zurück

| Dateien | Maskiert zurück | Mit echten Daten zurück |
|---|---|---|
| Word, Excel, PowerPoint, OpenDocument, auch als Vorlage | im selben Format | ja |
| Text, HTML, CSV, JSON, XML, Markdown, YAML, Untertitel und andere Textdateien | im selben Format | ja |
| Mails (EML, MSG, MBOX), RTF, Kalender (ICS), Kontakte (VCF) | als Text (.txt) | ja, als Text |
| PDF, auch gescannt | als geschwärztes PDF | nein |
| Bilder: JPG, PNG, TIFF, GIF, BMP, WebP, AVIF, HEIC | als geschwärztes Bild, mehrseitige TIFF als PDF | nein |

**Mehrere Dateien auf einmal (seit 3.5.0)**

- Legen Sie bis zu 30 Dateien zusammen ab, auch verschiedene Arten, und
  maskieren Sie einmal. Dieselbe Person bekommt in allen Dateien denselben
  Platzhalter.
- Danach lädt der Knopf «5 Dateien mit Tags» (auf dem Handy «ZIP mit Tags»)
  alle maskiert in einem ZIP herunter, jede in ihrem Format.
- Hat die KI sie bearbeitet, entpacken Sie das ZIP und wählen unter der
  Antwort mit «Datei» alle zusammen. Zurück kommt ein ZIP mit den echten
  Daten.
- Lässt sich eine Datei nicht maskieren, nennt MASCHERA sie mit dem Grund. Die
  anderen kommen trotzdem.
- In den Prompt kommen alle Dateien als ein Text. Ändern Sie den Originaltext
  von Hand, gibt es nur noch den Text und kein ZIP.

**Was nicht geht**

- Die alten Formate .doc, .xls und .ppt: bitte zuerst als .docx, .xlsx oder
  .pptx speichern.
- Office-Dateien mit Passwort. Bei einem PDF mit Passwort fragt MASCHERA
  danach.
- Fertige ZIP-Dateien: bitte zuerst entpacken.
- HEIC-Fotos in Browsern, die das Format nicht kennen: als JPG speichern.

## Wie gut ist es?

Das mitgelieferte Modell (`runs/ch-v83`) wurde auf zwei Arten geprüft.
**Beide Ergebnisse stehen hier, auch das weniger schöne.**

| | Übungstexte (synthetisch) | echte Dokumente (Golddokumente) |
|---|---|---|
| Umfang | 2000 erzeugte Texte, 31 168 Personenangaben (Goldspannen) | 9 echte Dokumente, 280 Personenangaben (Goldspannen) |
| **Sichtbar geblieben** (Leckrate) | **0,01 %** (aufgerundet): 13 Angaben ganz oder teilweise übersehen | **0 %**: keine der 280 übersehen |
| Gesamtnote (Micro-F1, 1 = perfekt) | 0,936 | 0,769 |
| Zu viel verdeckt | 1936 Stellen | 113 Stellen |
| Kann jeder nachprüfen | **ja** | **nein** |

Die **Leckrate** ist der Anteil der Buchstaben und Ziffern aus
Personenangaben, die nach dem Maskieren noch lesbar sind. Die
**Gesamtnote** fasst zusammen, wie oft MASCHERA die richtigen Stellen
findet und wie oft es danebengreift.

**Die Übungstexte** erzeugt MASCHERA selbst, aus Mustervorlagen und
Namenslisten. Die Listen werden zuerst aus öffentlichen Schweizer Daten
gebaut (fehlen sie, bricht die Messung ab); mit denselben Listen bekommt
jeder, der den Quellcode hat, genau dieselben Zahlen:

```sh
python3 packs/ch/nomenclatures/build.py --fetch --build
python3 tools/mess_synthetisch.py --model runs/ch-v83 --n 2000
```

Die öffentlichen Quellen werden ab und zu nachgeführt. Ein frischer
Download kann die Zahlen deshalb leicht verschieben. Jede Messung nennt
einen kurzen Fingerabdruck der verwendeten Listen; Zahlen sind nur zwischen
Läufen mit demselben Fingerabdruck vergleichbar.

Die Zahlen in der Tabelle sind so mit MASCHERA 3.5.0 gemessen. Die Texte
hängen von den Vorlagen und vom Erzeuger ab: ändern sich diese, ändern sich
die Zahlen mit, und die Tabelle muss neu gemessen werden.

⚠️ **Berufe und Familienrollen zählen mit.** Diese zwei Arten kamen mit
2.5.0, und sie sind mit Absicht schwer: «Lehrer» oder «Mutter» ist oft
ein gewöhnliches Wort. Bis 2.7.0 machten sie die meisten Lecks aus, meist
das erste Wort eines Berufs, dessen Rest als Organisation maskiert war.
Seit 2.7.0 bleibt der ganze Beruf maskiert, und zusammen mit
angepassten Schwellen für Alter und Orte sanken die Lecks in den
Übungstexten von 343 auf 35. Seit 3.0.0 wird ein einmal gefundener Name
überall im Dokument verdeckt, und einige Regeln nach dem Modell verdecken
Orte und zweite Vornamen, die das Modell nur halb trifft; mit 3.5.0 bleiben 13.
Davon sind 8 Berufe und eine ist eine Familienrolle; alle übrigen
Personenangaben zusammen lecken 4-mal bei 27 322, jedes Mal eine
Organisation. Seit 2.7.0 zählen Satzzeichen
neben einem Platzhalter nicht mehr als Leck, nur Buchstaben und Ziffern.
Mit dem Modell vor 2.5.0 (0,02 %), das beide Arten nicht kannte, lassen
sich die Zahlen nicht vergleichen.

⚠️ **Die Übungstexte sind dem Modell vertraut.** Sie sind nach denselben
Vorlagen gebaut wie die Texte, mit denen es gelernt hat. Die Namen und
Nummern darin hat es allerdings nie gesehen. Es muss sie also wirklich
erkennen und kann sie nicht auswendig wissen. Echte Briefe sind trotzdem
schwieriger. Deshalb gibt es die zweite Messung.

**Die echten Dokumente** sind neun Schreiben, in denen jede
Personenangabe von Hand markiert ist. Weil sie echte Personendaten
enthalten, werden sie nicht veröffentlicht. Diese Zahl kann niemand
nachprüfen. Sie ist aber die ehrlichste. Wie Sie eigene Testdokumente
anlegen: `specs/09_evaluation.md`.

⚠️ **Neun Dokumente sind wenig.** Unterscheiden sich zwei Modelle in der
Gesamtnote um weniger als etwa 0,06, ist das bei so wenigen Dokumenten
Zufall und keine Verbesserung. Das gilt auch für den Schritt von 3.1.0
(0,718) auf 3.5.0 (0,769). Mit MASCHERA 2.7.0 blieben 6 der 280 sichtbar
(1,27 %), seit 3.0.0 keine.

**Was das für Sie heisst:** Keine übersehen in neun Dokumenten heisst
nicht keine übersehen in Ihren. Auf den Wikipedia-Texten im Vergleich
unten blieben 0,4 % sichtbar. MASCHERA nimmt Ihnen die Arbeit
ab, nicht die Verantwortung: **sehen Sie den maskierten Text an, bevor Sie ihn
weitergeben.** Dafür zeigt Bereich 02 jede Fundstelle farbig, mit ihrer
Herkunft.

⚠️ **Zu viel verdeckt ist kein Leck.** Ein Wort zu viel verdeckt macht den
Text etwas schlechter lesbar; ein Wort zu wenig gibt eine Personenangabe
preis. Im Zweifel verdeckt MASCHERA deshalb lieber zu viel.

### Im Vergleich mit anderen Werkzeugen

Im Dezember 2026 wurde MASCHERA auf denselben Texten mit drei frei
erhältlichen Werkzeugen verglichen: [Presidio](https://github.com/microsoft/presidio)
(Microsoft, Standardeinstellungen), [GLiNER PII](https://huggingface.co/urchade/gliner_multi_pii-v1)
und dem [OpenAI Privacy Filter](https://huggingface.co/openai/privacy-filter)
(mit der Bibliothek von OpenAI). Alle vier liefen lokal auf demselben Rechner.

| Personenangaben ganz oder teilweise lesbar | MASCHERA | GLiNER | Presidio | OpenAI |
|---|---|---|---|---|
| 40 Wikipedia-Biografien von Schweizer Persönlichkeiten, 533 Angaben | **0,4 %** | 11,8 % | 17,1 % | 82,6 % |
| 16 Schweizer Alltagsdokumente, 201 Angaben | **0 %** | 21,4 % | 30,8 % | 12,9 % |
| Zu viel verdeckt, Wikipedia (Anteil der verdeckten Zeichen) | 30,7 % | 6,2 % | 4,8 % | 1,2 % |

Gezählt sind Namen, Adressen, Orte, Daten, E-Mail, Telefon, AHV-Nummer
und IBAN, auf Deutsch, Französisch, Italienisch und Englisch. Eine Angabe
gilt als lesbar, wenn auch nur ein Buchstabe oder eine Ziffer sichtbar
bleibt.

⚠️ **So ist das zu lesen.** Die anderen Werkzeuge sind allgemein und
meist auf Englisch trainiert; das Ergebnis heisst «für Schweizer
Dokumente», nicht «allgemein besser». Der OpenAI-Filter lässt Personen
des öffentlichen Lebens absichtlich stehen: einen Lexikoneintrag hält er
für öffentlich. In einer Schweizer Akte sind dieselben Namen privat.
MASCHERA wiederum verdeckt im Fliesstext deutlich zu viel, vor allem
Berufe und Familienrollen («Politiker», «Sohn»), die es mit Absicht
verdeckt. Die Alltagsdokumente hat Claude für diesen Test geschrieben;
sie stehen in keiner Vorlage von MASCHERA. Die Personenangaben in beiden
Sätzen hat Claude markiert, das auch den Code von MASCHERA geschrieben
hat, nach Regeln, die vor dem Markieren festgelegt waren. Die
Wikipedia-Texte selbst stammen von anderen Autorinnen und Autoren. Einige
Regeln in MASCHERA 3.0.0 sind nach Fehlern auf den Wikipedia-Texten
entstanden (ein Monat nach «seit» als Vorname, ein zweiter Vorname blieb
lesbar); vorher blieben dort 1,5 % lesbar. Beim Modell von
3.5.0 halfen beide Sätze zudem, zwischen mehreren Kandidaten zu wählen.
Für MASCHERA sind sie deshalb keine unabhängigen Tests mehr.

Die Tabelle lässt sich nachrechnen. Texte, Markierungen und Skripte
liegen in [`tools/vergleich/`](tools/vergleich/), die Wikipedia-Texte mit
Quelle und Lizenz (CC BY-SA 4.0):

```sh
python3 tools/vergleich/saetze.py wiki
python3 tools/vergleich/fremde.py auswerten wiki
```

Die anderen Werkzeuge laufen in einer eigenen Umgebung; ihre Fassungen
stehen in [`tools/vergleich/README.md`](tools/vergleich/README.md).

## Das Modell

`ch-v83`, ein feinjustiertes **ModernBERT** (`jhu-clsp/mmBERT-base`),
22 Schichten, 308 Mio Parameter. Trainiert auf **synthetischen** Daten,
die aus den Vorlagen und Nomenklaturen dieses Repositoriums erzeugt
werden, und seit 3.5.0 auch auf veröffentlichten Nachrichten von
[Wikinews](https://www.wikinews.org/), in denen Namen, Firmen, Orte und
Daten durch erfundene ersetzt sind. Es hat nie ein vertrauliches
Dokument gesehen.

Die Gewichte liegen auf Hugging Face unter **MIT**:
[semprerudi/maschera-ch-v83](https://huggingface.co/semprerudi/maschera-ch-v83).
Sie sind nicht Teil dieses Repositoriums, denn 1,2 GB gehören nicht in Git.

**Der Grundweg ist offen.** Diese Trainingsdaten liegen nicht als
Datei bei, sie werden ERZEUGT. Vorlagen, Nomenklaturen und Erzeuger
stehen in diesem Repositorium:

```sh
python3 tools/generate_dataset.py --n 40000 --rauschen 0.08 \
        --zone training --seed 2026 --out dataset.jsonl
python3 tools/generate_dataset.py --n 2000 --rauschen 0.08 \
        --zone halten --seed 63 --out eval.jsonl
python3 train.py --data dataset.jsonl --eval-data eval.jsonl \
        --out runs/eigenes --max-length 512 --seed 4711
```

### Womit `ch-v83` trainiert wurde

`ch-v83` wurde nicht von vorn trainiert. Es setzt `ch-v74b` fort (das
Modell von 3.1.0), dieses `ch-v71f` (2.5.0 bis 3.0.0) und dieses
`ch-v63b`, das mit den Befehlen oben und dem Keim 4711 entstand.
Dazugelernt hat es in mehreren kurzen Durchgängen aus erfundenen
Tabellen, Listen, Aktennotizen und kurzen Aktennummern, aus Nachnamen,
die auch gewöhnliche Wörter sind («Winter», «Koch»), und aus
Wikinews-Texten mit ersetzten Namen. Damit nichts verloren geht, wachte
jedes Mal das vorige Modell als Lehrer (Distillation). Zwei
Zwischenstände sind gewichtete Mittel zweier Modelle.

⚠️ Die Erzeuger dieser Zusatzbeispiele liegen dem Repositorium nicht bei.
Nachbauen lässt sich `ch-v83` damit nicht; die Schritte stehen in
`specs/08_synthese_training.md`. Lizenz der Wikinews-Texte: CC BY 2.5
(deutsch, französisch) und CC BY 4.0 (italienisch, englisch).

Der letzte Durchgang, gelesen aus `training_args.bin` und dem Protokoll:

| | |
|---|---|
| Start und Lehrer | `ch-v81` (Zwischenstand), Gewicht 4 |
| Daten | 105 666 Beispiele, davon 17 000 knappe Notizen |
| Epochen | 1 |
| Lernrate | 1.0e-5, linear, warmup 0.1 |
| Stapel | 8 × 2 (Gradientensammlung) |
| Gewichtszerfall | 0.01 |
| Rechengenauigkeit | bf16 |
| max_length | 512 |
| **Keim des Trainings** | **4711** |

⚠️ **`train.py` hat als Vorgabe den Keim 2026**, der ausgelieferte Lauf
benutzte **4711**. Ohne `--seed` entsteht ein anderes Modell.

⚠️ **Der Keim des TRAININGSSATZES ist nicht veröffentlicht.**
`generate_dataset.py` legt ihn in den Kopf der `.jsonl`, aber diese Datei
gehört nicht zum Repositorium. Der Befehl oben nennt darum 2026; das ist
eine Empfehlung für den Nachbau, **keine Angabe über den ausgelieferten
Lauf**. Der Weg ist begehbar, die Spur des einen Laufs ist es nicht ganz.

⚠️ **`--zone` ist nicht optional.** Ohne sie ziehen Trainings- und
Auswertungssatz aus derselben Nomenklatur, und die Zahlen liessen sich
mit «erkennt Namen» und mit «hat die Liste auswendig» gleich gut
erklären.

⚠️ **Und derselbe Keim genügt nicht.** Ändert sich der Erzeuger, ergibt
derselbe Befehl einen anderen Datensatz. Der Code-Stand gehört zur
Angabe.

⚠️ **`--ohne-modell` ist kein Betriebszustand.** Ohne Modell greifen nur
Prüfsummen und Muster, und jeder Name geht durch. Die Kommandozeile
lässt es für Messungen zu und sagt es dabei.

## Installieren

Drei Wege unter Linux, ein Installer für Windows und zwei Datenträgerabbilder für macOS. Sie unterscheiden sich
in genau einer Frage: **fährt das Modell mit, oder wird es beim ersten
Start geholt?**

| | Paket | Modell | Für wen |
|---|---|---|---|
| **AppImage** | rund 1,1 GB | fährt mit | eine einzige ausführbare Datei; keine Installation, keine Abhängigkeiten |
| **Flatpak** | rund 0,2 GB, dazu die KDE-Laufzeit von Flathub | wird geholt, 0,9 GB | Debian, Ubuntu, Fedora, openSUSE, Arch, überall, wo Flatpak läuft |
| **Windows-Installer** | rund 0,9 GB | fährt mit | Windows 11, 64 Bit; installiert ohne Administratorrechte |
| **macOS-Abbild, Apple-Chip** | rund 0,9 GB | fährt mit | Macs mit Apple-Chip, ab macOS 14 Sonoma; nicht signiert |
| **macOS-Abbild, Intel** | rund 0,8 GB | fährt mit | Intel-Macs ab macOS 13.4 Ventura; nicht signiert |
| **Docker** | rund 2,3 GB | fährt mit | Betrieb als Dienst; Oberfläche im Browser |

Wird das Modell geholt, **fragt der erste Start vorher**: er nennt
Quelle, Grösse und Ziel, und «Später» schliesst die Anwendung wieder,
ohne etwas zu laden. Danach läuft alles ohne Netz. Die eine Ausnahme
wählen Sie selbst: «Nach Updates suchen» im Menü fragt GitHub einmal nach
der neuesten Fassungsnummer, sonst nichts, und nie ohne diesen Klick.

AppImage und Flatpak bringen ihre eigenen Bibliotheken mit und sind
dadurch unabhängig davon, was auf dem System sonst installiert ist.

### Herunterladen

Die fertigen Dateien liegen bei den
[Releases](https://github.com/semprerudi/maschera/releases/latest).

```sh
chmod +x MASCHERA-latest-x86_64.AppImage
./MASCHERA-latest-x86_64.AppImage
```

```sh
flatpak install --user MASCHERA-latest-x86_64.flatpak
flatpak run ch.maschera.Maschera
```

Das Flatpak holt die KDE-Laufzeit beim Installieren von Flathub.

Unter Windows `MASCHERA-latest-x64-setup.exe` starten. Seit 3.1.0 sind
Installer und Programm mit einem Certum-Zertifikat signiert.

Unter macOS `MASCHERA-latest-arm64.dmg` (Apple-Chip) oder
`MASCHERA-latest-x86_64.dmg` (Intel) öffnen und `MASCHERA` in *Programme* ziehen.
Welches Sie brauchen: Apple-Menü → *Über diesen Mac*. Steht dort «Chip», ist es
ein Apple-Chip, steht «Prozessor», ein Intel. Intel-Macs mit Ventura 13.0 bis 13.3
zuerst über *Softwareupdate* aktualisieren. Die App ist nicht signiert, und neuere macOS-Fassungen
lassen sie sich nicht per Rechtsklick öffnen. Einmal in *Terminal* die
Quarantäne-Markierung entfernen:

```sh
xattr -dr com.apple.quarantine /Applications/MASCHERA.app
```

Seit 3.0.0 rechnen die Pakete das Modell mit onnxruntime statt PyTorch:
Windows, beide Macs, die AppImage, Docker, das Flatpak und das Arch-Paket. Auf dem
Golddokument-Testset und auf 2000 synthetischen Fällen maskieren sie genau
gleich, sind kleiner und brauchen weniger Arbeitsspeicher.

**Ankündigung: Das Paket für Intel-Macs läuft aus.** GitHub stellt Baumaschinen für
Intel-Macs bis etwa August 2027 bereit, und schon heute trägt das Intel-Paket eine
ältere PDF-Bibliothek mit zwei offenen Lücken (unten). Das letzte Release, das bis
dahin entsteht, ist das letzte für Intel-Macs. Es bleibt herunterladbar, bekommt
aber keine Korrekturen mehr. Danach läuft MASCHERA auf Intel-Macs weiter über das
Docker-Abbild, das mit jedem Release nachgeführt wird.

Für PDF trägt das Intel-Paket eine ältere PyMuPDF (1.28.2), weil es die neue Fassung
für Intel-Macs nicht gibt. Darin sind zwei bekannte Lücken nicht geschlossen
(CVE-2026-111497, CVE-2026-112036). MASCHERA weist PDF mit dem betroffenen Filter vorher
ab und liest jedes PDF in einem eigenen Prozess mit Zeitgrenze. Drei weitere Lücken
dieser Fassung erreicht MASCHERA nicht (sie betreffen Anmerkungen schreiben und das
Kommandozeilenwerkzeug); die Begründung steht in `tools/paket/requirements-pdf-macos-intel.txt`.
Öffnen Sie auf einem Intel-Mac trotzdem nur PDF, deren Herkunft Sie kennen. **PDF
unbekannter Herkunft maskieren Sie auf einem Intel-Mac besser über das Docker-Abbild:**
es trägt die aktuelle PyMuPDF 2.3 ohne diese Lücken.

Das Paket für Apple-Chips ist bisher auf einem Mac getestet, auch «Kopieren und …
öffnen»; das Intel-Paket bisher nur im Bau auf GitHub. Nachrichten aus Apple Mail lassen sich nicht direkt ins Fenster ziehen
(Mail übergibt keine Datei); zuerst auf den Schreibtisch ziehen, dann hinein.

### Docker

Ein fertiges Abbild, rund 2,3 GB, das Modell fährt mit:

```sh
docker run -d --name maschera -p 127.0.0.1:4141:4141 \
    ghcr.io/semprerudi/maschera:3.5.0
```

Danach im Browser `http://127.0.0.1:4141` öffnen. Der Server speichert
nichts: kein Dokument, kein Wörterbuch, kein Protokoll. Wer eigene Regeln
und Einstellungen über einen Neustart behalten will, ergänzt
`-v maschera-config:/home/maschera/.config/maschera`. Hinter einem Proxy
oder unter einem anderen Namen als `127.0.0.1` gehört `MASCHERA_WIRT`
gesetzt, siehe `tools/paket/LIESMICH.md`. Für mehrere Benutzer hinter einem
Anmelde-Proxy (etwa in einer Firma) nennt `MASCHERA_BENUTZER_KOPF` die
Kopfzeile mit dem Benutzernamen; dann hat jede Person eigene Vorlagen,
Regeln und Vorlieben (seit 2.9.0). Für den Betrieb in einer Organisation, mit
Anmeldung, Vorgaben der IT und Abnahme, steht alles in
[`docs/SERVERBETRIEB.md`](docs/SERVERBETRIEB.md); für die IT-Sicherheit das
[`docs/DATENBLATT.md`](docs/DATENBLATT.md). Beide gibt es auch auf Französisch
([Serveranleitung](docs/GUIDE_SERVEUR.md), [Datenblatt](docs/FICHE_TECHNIQUE.md)) und Italienisch
([Serveranleitung](docs/GUIDA_SERVER.md), [Datenblatt](docs/SCHEDA_TECNICA.md)).

### Downloads prüfen

Jedes Release trägt `SHA256SUMS`. Neben die heruntergeladenen Dateien legen
und prüfen:

```sh
sha256sum -c --ignore-missing SHA256SUMS
```

Unter macOS gibt `shasum -a 256 MASCHERA-latest-arm64.dmg` (oder `…-x86_64.dmg`) die Summe aus, die Sie
mit der passenden Zeile in `SHA256SUMS` vergleichen.

Ab 2.7.0 ist `SHA256SUMS` selbst vom Release-Ablauf signiert (ohne eigenen Schlüssel,
mit cosign). Wer die Signatur prüft, prüft damit alle Pakete darin:

```sh
cosign verify-blob --bundle SHA256SUMS.sigstore.json \
    --certificate-identity https://github.com/semprerudi/maschera/.github/workflows/release.yml@refs/tags/vX.Y.Z \
    --certificate-oidc-issuer https://token.actions.githubusercontent.com \
    SHA256SUMS
```

Ab 2.9.0 trägt zudem jede Datei eines Release einen Herkunftsnachweis (SLSA):
welcher Ablauf sie aus welchem Commit gebaut hat. Mit der GitHub-Kommandozeile:

```sh
gh attestation verify MASCHERA-latest-x64-setup.exe --repo semprerudi/maschera
```

Das Docker-Abbild ist ab 1.0.2 signiert (ohne eigenen Schlüssel, mit
[cosign](https://github.com/sigstore/cosign)); 1.0.1 ist es nicht. Welcher Befehl gilt, hängt von
der Fassung des Abbilds ab; setzen Sie sie für `X.Y.Z` ein (`:latest` ist immer das
neueste Release, siehe den letzten Befehl). Die ersten Abbilder sind von Hand
signiert, gebunden an die `noreply`-Adresse des GitHub-Kontos, dieselbe wie auf den
Commits:

```sh
cosign verify ghcr.io/semprerudi/maschera:X.Y.Z \
    --certificate-identity 30689933+semprerudi@users.noreply.github.com \
    --certificate-oidc-issuer https://github.com/login/oauth
```

Spätere Abbilder bis 2.1.0 signierte ein eigener Workflow des Repositorys
(`abbild-signieren.yml`, seit 2.9.0 entfernt; die Signaturen bleiben gültig). Diese
prüfen Sie mit der Identität dieses Workflows:

```sh
cosign verify ghcr.io/semprerudi/maschera:X.Y.Z \
    --certificate-identity https://github.com/semprerudi/maschera/.github/workflows/abbild-signieren.yml@refs/heads/main \
    --certificate-oidc-issuer https://token.actions.githubusercontent.com
```

Ab 2.1.1 baut und signiert der Release-Workflow (`.github/workflows/release.yml`)
das Abbild, sobald eine Fassung getaggt wird, `:latest` eingeschlossen. Diese prüfen
Sie mit dem Tag in der Identität:

```sh
cosign verify ghcr.io/semprerudi/maschera:3.5.0 \
    --certificate-identity https://github.com/semprerudi/maschera/.github/workflows/release.yml@refs/tags/v3.5.0 \
    --certificate-oidc-issuer https://token.actions.githubusercontent.com
```

Ab 2.8.0 trägt das Abbild zusätzlich einen signierten Herkunftsnachweis (SLSA):
welcher Workflow es aus welchem Commit gebaut hat. So prüfen Sie ihn:

```sh
cosign verify-attestation --type slsaprovenance1 ghcr.io/semprerudi/maschera:3.5.0 \
    --certificate-identity https://github.com/semprerudi/maschera/.github/workflows/release.yml@refs/tags/v3.5.0 \
    --certificate-oidc-issuer https://token.actions.githubusercontent.com
```

Zu jedem Release gehört eine SBOM (SPDX) für das Docker-Abbild und das
AppImage (seit 1.0.1), für den Windows-Installer und beide Mac-Pakete (seit
2.7.0) und für das Flatpak (seit 3.0.0).

### Selbst bauen

```sh
fish tools/paket/appimage_bauen.fish          # AppImage
flatpak-builder --user --install \
    --state-dir bau/zustand bau/ziel \
    tools/paket/ch.maschera.Maschera.yml      # Flatpak
fish tools/paket/bauen.fish                   # Docker
```

```powershell
.\.venv\Scripts\python.exe tools\paket\windows_bauen.py   # Windows, unter Windows
```

`tools/paket/LIESMICH.md` beschreibt jeden Weg samt den Entscheiden
dahinter, auch wie das Modell für AppImage und Docker geholt wird.
`tools/paket/WINDOWS.md` beschreibt den Windows-Bau, wie er gelaufen ist;
`tools/paket/MACOS.md` beschreibt den macOS-Bau, der auf GitHub läuft (Workflow `Pakete bauen`, von Hand gestartet).

## Für andere Programme: API und MCP

Seit 3.0.0 können andere Programme MASCHERA zum Maskieren benutzen, etwa ein
KI-Gateway, ein eigenes Skript oder ein KI-Werkzeug wie Claude Desktop.

**Einschalten.** In der Desktop-App ist die Schnittstelle aus. Unter Einstellungen,
«Schnittstelle für andere Programme», schalten Sie sie ein und kopieren den Schlüssel.
Er wird nur einmal angezeigt. Auf dem Server (Docker) regelt der Anmelde-Proxy den
Zugang.

**API.** `POST /v1/mask`, `/v1/analyze`, `/v1/unmask`, `GET /v1/status`. Die
Beschreibung als OpenAPI liefert `GET /v1/openapi.json`.

```sh
curl -s http://127.0.0.1:4141/v1/mask \
  -H "Authorization: Bearer msk_…" \
  -H "Content-Type: application/json" \
  -d '{"text": "Tel. 079 123 45 67"}'
```

**MCP.** Für KI-Werkzeuge startet `MASCHERA --mcp` einen MCP-Server, der an das
laufende MASCHERA weiterreicht. Eintrag für Claude Desktop (`claude_desktop_config.json`):

```json
{ "mcpServers": { "maschera": {
    "command": "/Pfad/zu/MASCHERA-latest-x86_64.AppImage",
    "args": ["--mcp"],
    "env": { "MASCHERA_SCHLUESSEL": "msk_…" } } } }
```

Das KI-Modell bekommt **nur maskierten Text**. Das Wörterbuch bleibt auf Ihrem Gerät;
`unmask_to_file` schreibt die zurückgewandelte Antwort in eine neue Datei und sagt dem
Modell nur, dass sie geschrieben wurde. Empfohlen: in `env` zusätzlich
`"MASCHERA_MCP_ORDNER": "/Pfad/zu/Dokumente"` setzen, dann liest und schreibt die Anbindung nur
dort; ohne Angabe gilt jeder nicht versteckte Ordner. Geprüft unter Linux (AppImage und Quellcode:
`python -m app.mcp_bruecke`); Windows und Mac folgen. Einzelheiten in
[`specs/07_api.md`](specs/07_api.md).

## Sofort loslegen

```sh
python3 tools/run_tests.py
```

Fünfundfünfzig Prüfungen. Sie brauchen die Pakete aus `requirements.txt`
und `requirements-dev.txt`, aber kein Modell, keine GPU und keine weiteren
Downloads: **siebenunddreissig laufen in einem frischen Klon sofort durch.**

Zwei brauchen das Modell und sagen es; drei weitere lassen Punkte aus, solange
die Nomenklatur nicht gebaut ist
(`python3 packs/ch/nomenclatures/build.py`); die Fensterprüfung braucht
pywebview, die drei Browserprüfungen Chromium (`python -m playwright install
chromium`), und die JavaScript-Prüfung holt ESLint beim ersten Lauf über `npx`. Alles steht in der Ausgabe:
**eine übersprungene Prüfung hat nichts geprüft**, und der Läufer
zählt sie nicht als bestanden.

```sh
python3 tools/generate_dataset.py --n 20 --show
```

Erzeugt Trainingsbeispiele aus den Vorlagen und zeigt, wie das Ergebnis aussieht.

## Vollständige Beschreibung

[`specs/`](specs/README.md) ist der vollständige Anforderungskatalog: Ziele,
Anforderungen, Architektur, Abläufe, der Vertrag der Endpunkte, Training,
Oberfläche, Sicherheit und jeder Entscheid mit Begründung, dazu ein aus dem Code
erzeugter Testkatalog.

## Aufbau

```
packs/ch/          Alles Schweizspezifische
  taxonomy.yaml      47 Tags, eingefrorene BIO-Reihenfolge  <- Quelle der Wahrheit
  patterns.yaml      Regexe mit viersprachigen Kontextankern
  macros.yaml        gekoppelte Slotgruppen (@address, @person)
  pack.yaml          Manifest, Labelvertrag-Hash, Backbone
  adapter.py         Schnittstelle des Packs
  validators/        Prüfsummen (AHV, UID, QR, Luhn, GLN)
  generators/        gültige Identifikatoren; injector.py: Vorlage +
                     Nomenklatur -> Trainingsbeispiel
  nomenclatures/     build.py + Bezugsquellen (Daten NICHT im Repo)
  templates/         Vorlagen je Sprache

core/              Sprachunabhängige Mechanik
  recognizers.py     Regex + Anker + Prüfsummen
  masking.py         Maskierung, Wörterbuch, Propagation
  pruefsummen.py     Prüfsummen, die in jedem Land gelten (IBAN)
  alignment.py       Zeichenspanne <-> BIO (tokenizer-unabhängig)
  evaluate.py        Leckrate, entitätsweise Metriken
  inference.py       die drei Stufen zusammengeführt

app/               Oberfläche und Dienst
tools/             Werkzeuge
  run_tests.py         alle Prüfungen
  check_taxonomy.py    Labelvertrag
  generate_dataset.py  Trainingsset erzeugen
  verify_tokenizer.py  Tokenizer-Annahmen prüfen (braucht transformers)
  mess_synthetisch.py  die reproduzierbare Messung
  build_release.py     ONNX + INT8 (optional, nicht der Auslieferweg)
  paket/               AppImage, Flatpak, Docker


train.py           Training (braucht torch + GPU)
tests/             vierundfünfzig Prüfdateien
specs/             vollständiger Anforderungskatalog
```

## Die eine Regel

Die Reihenfolge in `taxonomy.yaml` ist Vertrag. Neue Tags anhängen, nie
einfügen, nie umsortieren. Sonst mappen alte Checkpoints still auf falsche
Labels.

## Quellenangaben

Die Nomenklaturen stammen aus offenen Verwaltungsdaten. Alle verlangen eine
Quellenangabe; sie gehört in die Modellbeschreibung und in die App, nicht nur
hierhin.

- Nachnamen, Vornamen: Bundesamt für Statistik (BFS)
- Ortschaften mit PLZ, Strassen: Bundesamt für Landestopografie (swisstopo)
- Heimatorte: Bundesamt für Justiz (BJ/EJPD), eCH-0135
- Firmennamen: Zefix, Eidgenössisches Amt für das Handelsregister (EHRA),
  über LINDAS. Nutzungsbedingungen: Provide-the-Source (freie Nutzung,
  Quellenangabe Pflicht)
- Berufsbezeichnungen: Bundesamt für Statistik (BFS), CH-ISCO-19 mit
  Berufsverzeichnis v1.2.4; für Englisch zusätzlich ESCO. This service uses
  the ESCO classification of the European Commission. Beide angepasst
  (gefiltert und ergänzt).
- Familienrollen: im Repositorium aus Wortteilen gebaut, ohne fremde Quelle

## Lizenz

**Quellcode MIT, ausgelieferte Pakete AGPL-3.0.** Welche wann gilt und
warum es zwei sind, steht in `LIZENZ.md`. Kurz: AppImage, Flatpak und
Docker-Abbild tragen PyQt6 (GPL-3) und PyMuPDF (AGPL-3) mit, der
Windows-Installer PyMuPDF; ein einziges
MIT über alles hätte etwas zugesagt, das die mitgelieferten Teile nicht
hergeben.

Die Modellgewichte stehen unter MIT.

## Wie es entstanden ist

Der Quellcode wurde mit Claude Code (Anthropic) geschrieben, unter
Anleitung und Verantwortung des Maintainers. Ab 1.0.1 tragen die Commits
eine Zeile `Co-Authored-By: Claude`.
