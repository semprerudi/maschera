# Pakete und Release

## Paketformen

| Paket | Grösse | Modell | Für wen |
|---|---|---|---|
| AppImage x86_64 | rund 1,1 GB | fährt mit | Linux, eine Datei ohne Installation, mit zsync-Aktualisierung; die Update-Angabe steht seit 2.6.0 als `gh-releases-zsync`, damit Gear Lever und der CachyOS-Paketinstaller die GitHub-Quelle kennen (T-VERPACKUNG-38) |
| Flatpak x86_64 | rund 0,2 GB, dazu die KDE-Laufzeit | wird nach Zustimmung geholt, 0,9 GB | Debian, Ubuntu, Fedora, openSUSE und andere |
| Windows-Installer x64 | rund 0,9 GB | fährt mit | Windows 11, ohne Administratorrechte, seit 3.1.0 signiert (Certum) |
| macOS arm64 | rund 0,9 GB | fährt mit | Macs mit Apple-Chip ab macOS 14, nicht signiert |
| macOS Intel | rund 0,8 GB | fährt mit, als ONNX FP32 | Intel-Macs ab macOS 13.4, nicht signiert, onnxruntime statt torch ([EN-037](15_entscheide.md)), PyMuPDF 1.28.2 statt 2.3 ([EN-033](15_entscheide.md)) |
| Docker | rund 2,3 GB | fährt mit | Betrieb als Dienst, Port nur auf `127.0.0.1` |
| Arch | Bauanleitung, vorerst nur im Entwicklungsbaum und nicht im veröffentlichten Quellcode; `aur_vorbereiten.py` setzt Fassung und Prüfsumme eines Releases ein und erzeugt `.SRCINFO` für das AUR | wird nach Zustimmung geholt | `tools/paket/PKGBUILD`, System-Python |

Python 3.13 in allen Bauten ausser Arch. Seit 3.0.0 rechnen AppImage, Docker, Windows und
beide Macs ohne torch, mit onnxruntime 1.23.2 und dem Modell als ONNX FP32
([EN-039](15_entscheide.md)); seit 3.0.0-test.9 auch Flatpak und Arch. Sie tragen das Modell
nicht und holen es beim ersten Start als ONNX FP32 von Hugging Face (Ordner `onnx/` im
Modell-Repositorium, fester Commit): ein Paket ohne torch holt das Modell aus dem
`onnx`-Teil von `packs/ch/modell.json`, legt es unter `<name>-onnx` neben die Gewichte und
schreibt dort die Prüfsummen aus dem Manifest, gegen die `app/serve.py` beim Start prüft.
Ein Paket mit torch nimmt ein nachgeholtes ONNX-Modell nicht. Eingetragen wird der Teil mit
`tools/modell_manifest.py --onnx`. Das Flatpak braucht dafür setuptools als Bauwerkzeug
(für `proxy_tools`), das früher über torch mitkam. Prüfung: T-MODELL-18.
Die AppImage verlangt höchstens glibc 2.35 (gemessen 2.34, aus den PyQt6-Rädern) und läuft
damit ab Ubuntu 22.04 und Debian 12. Die glibc des Bau-Rechners reist nicht mit; der
Release-Lauf prüft die Grenze nach dem Bau. Die Paketlisten stehen in
[abhaengigkeiten.md](erzeugt/abhaengigkeiten.md).

**Testpaket für Windows mit Grafikkarte** (in Arbeit für 4.0.0, noch auf keiner Karte gemessen):
`windows_bauen.py --grafikkarte` nimmt `onnxruntime-directml` 1.24.4 statt `onnxruntime` und bringt
`DirectML.dll` mit; jede andere Fassung ist die des normalen Pakets. Das Rad ist 25 MB gross statt 13 MB.
Es hat eigenen Namen, Ordner und eigene Kennung, steht also neben einem normalen MASCHERA, und ist nicht
signiert. Auf GitHub baut es nur der Schalter `grafikkarte` in `pakete.yml`, nie ein Release. Der Bau
bricht ab, wenn zwei Fassungen von onnxruntime in der Umgebung liegen oder `DirectML.dll` fehlt
(T-GRAFIKPAKET-1, T-GRAFIKPAKET-2, T-GRAFIKPAKET-3, T-GRAFIKPAKET-4,
T-GRAFIKPAKET-5, T-GRAFIKPAKET-6). Anleitung für den Test: `tools/paket/GRAFIKKARTE-TESTLISTE.md`.
Vor einer Auslieferung offen: `DirectML.dll` steht unter Lizenzbedingungen von Microsoft und ist nicht
quelloffen, das Paket sonst unter AGPL-3.0; und die Bedingungen erlauben der Datei, Nutzungsdaten zu
senden, das ist am Testgerät nachzumessen.

| Bauweg | Anleitung |
|---|---|
| Linux und Docker | `tools/paket/LIESMICH.md`, `appimage_bauen.fish`, `Dockerfile` |
| Flatpak | `tools/paket/ch.maschera.Maschera.yml`, `flatpak_deps.py` |
| Windows | `tools/paket/WINDOWS.md`, `windows_bauen.py`, `maschera.iss` |
| macOS | `tools/paket/MACOS.md`, `macos_bauen.py` |

Alle Verpackungen teilen dieselben Listen (`DATEN`, `WERKZEUGE`,
`tools/paket/draussen.txt`). `T-VERPACKUNG-12` und `T-VERPACKUNG-26` halten das fest. gunicorn und der Proxy der Serveranleitung warten länger als der Leser
für einen grossen Scan (900 s gegen 840 s), und `cosign` hat eine feste Fassung (T-VERPACKUNG-50).
Trainingsartefakte und Pickle-Dateien fahren nicht mit (`T-VERPACKUNG-25`).

## Release

Das Vorgehen als Diagramm steht in [05 Abläufe](05_ablaeufe.md).

**Windows-Signatur (seit 3.1.0).** Das erste Release der Fassung 3 ging unsigniert hinaus: die TOTP-Rechnung in PowerShell
lieferte falsche Codes, und Certum lehnte die Anmeldung ab («Invalid user name or token»). Seither
rechnet `tools/paket/totp.ps1` und prüft sich vor dem ersten Code gegen die Normwerte von RFC 6238.
Der Release-Lauf signiert `MASCHERA.exe`, den Installer
und den Deinstallierer mit dem Certum-Zertifikat (Open Source Code Signing, Schlüssel in
der Cloud bei SimplySign), SHA-256 mit Zeitstempel von `time.certum.pl`, und prüft die
Signatur danach mit `signtool verify`. Das geschieht in einem eigenen Job
`windows-signieren` nach Bau und Rauchtest; nur er steht in der GitHub-Umgebung
`signatur` mit `CERTUM_EMAIL` und `CERTUM_OTPAUTH`, der Bau sieht sie nie. Die Umgebung
lässt seit 3.0.0 nur Tags `v*` zu, nicht `main` (Einstellung auf GitHub).
`tools/paket/certum_anmelden.ps1` installiert SimplySign Desktop nur mit stimmender
Prüfsumme und gültiger Signatur von Asseco/Certum und gibt weder Geheimnis noch Code aus.
Ein Lauf von Hand von `pakete.yml` ohne `signieren` bleibt unsigniert. Eine Probe von `release.yml`
(`workflow_dispatch`) signiert nicht und legt kein Release an. Vor dem Tippen in das Anmeldefenster
prüft das Skript, ob es vorne ist, und schliesst einen von selbst gestarteten Browser. Prüfung: T-RELEASE-48.

Was `release.yml` nach dem Bau liest, bleibt liegen: `MASCHERA_APPDIR_BEHALTEN` lässt
`dist/AppDir` für die glibc-Prüfung und die SBOM stehen, lokal räumt der Bau es weg. Inno Setup
meldet seine Fassung über FileVersion oder den Uninstall-Eintrag, nicht über ProductVersion
(dort `0.0.0.0`), und muss genau 6.7.1 sein. Prüfung: T-RELEASE-50.

Der Windows-Installer legt MASCHERA ohne Administratorrechte in den Benutzerordner. Seit 3.1.0
nimmt er über die Befehlszeile `/ALLUSERS` an (erhöhte Sitzung, mit `/VERYSILENT` ohne Fenster)
und installiert für alle Konten nach `C:\Program Files\MASCHERA`. Eine MSI gibt es nicht: Intune
und SCCM verteilen die signierte EXE. Prüfung: T-RELEASE-51.

1. Vor dem Release wird der Diff seit dem letzten Release durchgegangen: `specs/`, README
   und `SECURITY.md` nachführen, neue oder geänderte Anforderungen eintragen, dann
   `python3 tools/specs_bauen.py --html`. Ohne geändertes Kapitel steht im CHANGELOG
   `Katalog unverändert: <Grund>`, sonst hält das Release an ([NFA-075](03_nichtfunktional.md)).
   Dazu `VERSION`, `CHANGELOG.md`, Metainfo, `PKGBUILD` (nur im Entwicklungsbaum) und
   `tools/paket/RELEASE-NOTES.md` auf die neue Fassung, Willkommensbilder mit
   `tools/schirmbilder.py --app` erneuern, falls sich die Oberfläche änderte. Das
   erneuert auch die Bilder des README in `docs/bilder/`.
2. Der ganze Check der Wochenroutine läuft vorher auf dem Stand, der hinausgeht: Bau auf der
   Testinstanz, Paketprüfung, eingebaute Bibliotheken, Abbild, Alarme, Proben gegen den
   laufenden Dienst. Ohne diesen Nachweis für den aktuellen Commit hält das Release an.
   Eine frische Sitzung liest vor dem Release den Diff gegen die betroffenen Kapitel und
   sucht Widersprüche. `tools/mess_nfa.py` misst die Sollwerte erneut, `tools/mess_dateien.py`
   schickt grosse gemischte Dateien durch den Testdienst ([NFA-007](03_nichtfunktional.md)).
3. Prüfen: Fassung ist keine Testfassung, Baum sauber, Tag frei, alle Prüfungen grün.
4. Öffentlichen Stand als normalen Commit nach GitHub schieben. Dort läuft `release.yml` zuerst
   als Probe ohne Nummer; erst wenn sie grün ist, folgt der Tag. Seit 2.9.0
   listet der Commit jede Baunummer seit dem letzten Release mit ihrem Titel
   (`tools/commitliste.py`), geprüft mit denselben Sperrmustern wie die Dateien
   (`tools/verboten.py`); ein Titel mit Interna steht nur als Nummer da.
5. Der Tag löst `.github/workflows/release.yml` aus: Tag gegen `VERSION` prüfen,
   Pakete bauen (`pakete.yml` für macOS arm64 und Intel und für Windows; für alle drei
   exportiert ein Linux-Job das Modell als ONNX FP32 und prüft es gegen torch),
   Modell mit Prüfsumme holen,
   Docker-Abbild nach GHCR nur unter seinem Digest, trivy hält bei einer Lücke mit
   Korrektur an, SBOM für AppImage, Docker, Flatpak (seit 3.0.0), Windows und beide Mac-Pakete, `SHA256SUMS`
   mit cosign signiert, Release anlegen. Erst danach bekommt das Abbild die Namen `:X.Y.Z` und
   `:latest` und wird mit cosign signiert, dazu ein signierter
   Herkunftsnachweis (seit 2.8.0, NFA-083), seit 2.9.0 auch für jede Datei des Release;
   scheitert ein Paket, geht kein Abbild unter
   einem Namen hinaus (seit 2.6.0, T-VERPACKUNG-26).
6. Der Server zieht das signierte Abbild.
   Willkommensbilder und Bildschirmfotos enthalten weder Fassung noch Laufzeit. Ersetzt
   wird nur, was anders aussieht; hochgeladen nur, was sich an der Seite geändert hat.
7. Bildschirmfotos der Webseite nur, wenn sich die Oberfläche änderte. Hochladen nur,
   wenn sich `site/` änderte, IndexNow nur bei geändertem Seitentext;
   gemeldet wird jede Adresse aus `sitemap.xml` (seit 2.9.0).
8. Zum Abschluss zeigt der Lauf, was auf GitHub offen ist: Issues, Pull Requests, Alarme und
   gescheiterte Läufe auf `main`. Pull Requests werden nie auf GitHub gemergt, die Änderung
   kommt in den internen Stand, sonst weicht `main` vom öffentlichen Stand ab.

Der öffentliche Stand entsteht mit `tools/oeffentlich_paket.py`. Es lässt Internes weg
und prüft das fertige Paket.

### Ein Release zurückziehen

Zeigt sich nach der Veröffentlichung ein schwerer Fehler (seit 2.6.0 beschrieben,
Gesamtanalyse G21/G23):

1. Das vorherige Release wieder zum neuesten machen: `gh release edit vVORHER --latest`.
   Die Download-Adressen `releases/latest/download/MASCHERA-latest-*` und die
   zsync-Aktualisierung der AppImage zeigen damit wieder auf die alten Dateien.
2. Das fehlerhafte Release als Vorabfassung markieren (`gh release edit vX.Y.Z
   --prerelease`), nicht löschen: wer es schon hat, findet die Erklärung dort.
3. `:latest` auf GHCR zurück auf das vorherige Abbild:
   `docker buildx imagetools create --tag ghcr.io/semprerudi/maschera:latest
   ghcr.io/semprerudi/maschera:VORHER`. Dessen Signatur gilt weiter, sie hängt am Digest.
4. In den Release-Text des fehlerhaften Releases und als Issue: was falsch ist und was
   zu tun ist.
5. Die Korrektur kommt als neue Fassung; die Nummer steigt, ein Tag wird nie
   wiederverwendet, sobald ein Release darunter öffentlich war.

## Woraus eine AppImage besteht

⚠️ **Die Aufteilung unten ist Geschichte.** Sie stammt aus einer Messung bei 1,55 GB,
als die Pakete noch PyTorch mitbrachten. Seit dem Wechsel auf ONNX (EN-039) rechnet
ONNX Runtime (rund 20 MB), PyTorch braucht es nur noch beim Bauen für den Export; die
Posten PyTorch, sympy und networkx fehlen in den Paketen. Sie steht hier als Herleitung
dieses Entscheids («Der grosse Hebel»). Die aktuellen Grössen stehen oben
(Gegenprüfung Gemini 20.12.2026, G22).

**Heute** (gemessen am 26.12.2026): 1,1 GB als Datei, 1,9 GB entpackt. Das Modell `ch-v83` als ONNX 834 MB,
PyQt6 mit Qt 539 MB, PyMuPDF 116 MB, Python 90 MB, numpy 65 MB, ONNX Runtime 53 MB, tokenizers 12 MB.

Die Messung von damals, an der AppImage für x86-64:

### Und die anderen Verpackungen

Diese Aufstellung gilt **nur** für die AppImage, sie ist die einzige, in
der alles in einer Datei steckt. Zum Vergleich:

| | Paket | Modell | Bibliotheken |
|---|---|---|---|
| **AppImage** | rund 1,1 GB | fährt mit | eigene |
| **Flatpak** | rund 0,2 GB | wird geholt | eigene, plus Laufzeit von Flathub |
| **Docker** | rund 2,3 GB | fährt mit | eigene |

⚠️ **Hier steht bewusst keine Fassungsnummer.** Sie hat genau eine Quelle
(`app/serve.py`), und `tests/test_verpackung.py` Punkt 7 hält das fest, eine
Zahl in einem Dokument wäre die zweite und bliebe beim nächsten Erhöhen
zurück. Die Werte unten ändern sich mit jeder neuen Abhängigkeit, nicht
mit jeder Fassung.

| | |
|---|---|
| **Die AppImage** | **1,55 GB**, komprimiert, eine Datei |
| Entpackt im Betrieb | 2,86 GB |

Die AppImage ist ein zusammengepresstes Dateisystem: sie wird beim Start
eingehängt und nicht ausgepackt. Die 1,55 GB sind das, was auf die Platte
kommt; die 2,86 GB sind die Summe der Dateien darin.

---

### Die Hauptposten

| Posten | entpackt | Anteil | wofür |
|---|---:|---:|---|
| **Das Modell** `ch-v83` | 1206 MB | 41 % | die Erkennung selbst |
| **PyTorch** (CPU) | 712 MB | 24 % | rechnet das Modell |
| **PyQt6 / Qt 6** | 515 MB | 18 % | das Fenster |
| **Python-Unterbau** | 104 MB | 4 % | eigener Python 3.13 |
| **transformers** | 97 MB | 3 % | lädt Modell und Tokenizer |
| **sympy** | 65 MB | 2 % | Abhängigkeit von PyTorch |
| **numpy** (+ `numpy.libs`) | 65 MB | 2 % | Zahlenfelder |
| **PyMuPDF** | 64 MB | 2 % | liest PDF |
| **networkx** | 15 MB | 0,5 % | Abhängigkeit von PyTorch |
| **hf_xet** | 12 MB | 0,4 % | Abhängigkeit von `huggingface_hub` |
| **tokenizers** | 10 MB | 0,3 % | zerlegt Text in Token |
| Kleinteile | 59 MB | 2 % | `pygments`, `huggingface_hub`, `mpmath`, `regex`, `yaml`, `rich`, `pywebview`, `setuptools`, … |
| **MASCHERA selbst** | **1,2 MB** | 0,04 % | `app`, `core`, `packs` |

⚠️ **Der eigene Code ist ein Tausendstel des Pakets.** Alles andere ist
Modell und Unterbau. Das ist der Preis dafür, dass nichts das Gerät
verlässt: ein Werkzeug, das eine fremde Schnittstelle fragt, wäre ein paar
Megabyte gross, und würde bei jedem Dokument genau das tun, was hier
verhindert werden soll.

---

### Was die einzelnen Teile tun

#### Das Modell: 1206 MB

`runs/ch-v83`, ein **ModernBERT** zur Token-Klassifikation. Es liest den
Text und sagt für jedes Token, ob es Teil eines Personendatums ist und
welcher Art.

| Datei | | |
|---|---:|---|
| `model.safetensors` | 1173 MB | die Gewichte: 308 Mio Parameter als `float32` |
| `tokenizer.json` | 33 MB | der Wortschatz, 256 000 Einträge |
| `config.json`, `pack.json` | < 1 MB | Bauart und der Labelvertrag, 47 Tags |

⚠️ **Zwei Drittel der Gewichte sind der Wortschatz.** 256 000 Token mal 768
Dimensionen sind allein 197 Mio Parameter; der eigentliche Rechenteil ist
mit rund 111 Mio deutlich kleiner. Das Modell ist mehrsprachig ausgelegt,
während MASCHERA vier Sprachen und einen amtlich begrenzten Zeichensatz
braucht.

#### PyTorch: 712 MB

Die Rechenmaschine, die das Modell ausführt. **Nur die CPU-Fassung**, die
CUDA-Fassung wäre um ein Vielfaches grösser, und eine Grafikkarte wird
nicht vorausgesetzt.

| | |
|---|---|
| `libtorch_cpu.so` | **414 MB**, eine einzige Datei, die gesamte Rechenschicht |
| `torch/test` | 82 MB, die Selbsttests von PyTorch |
| `torch/include` | 36 MB, Kopfdateien für C++-Erweiterungen |
| `torch/_inductor` | 20 MB, der Übersetzer für `torch.compile` |

#### PyQt6 und Qt 6 bis 515 MB

Das Fenster. MASCHERA läuft im Browser **und** als eigenes Fenster; für das
Fenster sorgt `pywebview` auf PyQt6.

| | |
|---|---|
| `libQt6WebEngineCore.so.6` | **194 MB**, die Anzeigeschicht, ein eingebettetes Chromium |
| `Qt6/translations` | 53 MB, Qt-Übersetzungen in alle Sprachen |
| `Qt6/resources` | 24 MB, Zeichensätze und Daten der Anzeigeschicht |
| `Qt6/plugins` | 20 MB, Bildformate, Eingabemethoden, Fenstersystem |

⚠️ Die Oberfläche ist HTML und wird ohnehin gebraucht, im Browser rendert
sie der Browser des Anwenders, im eigenen Fenster diese Schicht. Sie ist der
Preis dafür, dass es **eine** Oberfläche für beide Wege gibt statt zweier.

#### Die kleineren, und warum sie da sind

| | |
|---|---|
| **transformers** | lädt Modell und Tokenizer und führt die Klassifikation aus |
| **tokenizers** | zerlegt den Text in Token, die schnelle Rust-Umsetzung |
| **PyMuPDF** | liest PDF; die eingebaute Texterkennung (Tesseract) liest Scans und Bilder mit den mitgelieferten Sprachdaten (`core/dokumente/tessdata/`). Ein Scan, in dem auch sie keinen Text findet, wird abgewiesen |
| **numpy** | Zahlenfelder, Unterbau von PyTorch |
| **PyYAML** | liest die Packs, Nomenklaturen, Muster, Schwellen |
| **pywebview** | verbindet die HTML-Oberfläche mit dem Qt-Fenster |
| **sympy**, **networkx**, **mpmath** | Abhängigkeiten von PyTorch für Symbolrechnen und Graphen. Beim reinen Anwenden eines Modells laufen sie nicht |
| **huggingface_hub**, **hf_xet** | kommen mit `transformers`. ⚠️ Im Betrieb **abgeschaltet**: `AppRun` setzt `HF_HUB_OFFLINE` und `TRANSFORMERS_OFFLINE`, sonst fragte `transformers` bei jedem Start nach draussen |
| **pygments**, **rich** | Textausgabe, Abhängigkeiten der Werkzeuge |

Nicht dabei: **Flask** ist winzig, und der Server läuft mit. Schriften
liegen bei: zehn Dateien, 200 KB.

---

### Was sich einsparen liesse

Ehrlich gerechnet, ohne dass die Anwendung etwas verliert:

| | entpackt | |
|---|---:|---|
| `torch/test` | 82 MB | Selbsttests von PyTorch |
| `Qt6/translations` | 53 MB | die Oberfläche bringt ihre vier Sprachen selbst mit |
| `torch/include` | 36 MB | nur für das Übersetzen eigener C++-Teile |
| `sympy` + `networkx` + `mpmath` | 84 MB | laufen beim Anwenden eines Modells nicht |
| `hf_xet` | 12 MB | Beschleuniger für Downloads, die es hier nicht gibt |
| **zusammen** | **rund 265 MB** | entpackt, also grob 130 bis 150 MB in der AppImage |

⚠️ **Jeder dieser Posten ist eine Abhängigkeit, keine Datei zum Löschen.**
Wer sie herausnimmt, muss prüfen, dass kein Pfad sie doch berührt, ein
Paket, das erst beim zwanzigsten Dokument abstürzt, ist teurer als 130 MB.

#### Der grosse Hebel wäre ein anderer

Das Modell nach **ONNX** zu geben und mit `int8` zu quantisieren, statt
PyTorch mitzuliefern:

| | heute | mit ONNX |
|---|---:|---:|
| Modell | 1206 MB | rund 310 MB |
| Rechenmaschine | 712 MB (PyTorch) | rund 20 MB (ONNX Runtime) |

Den Wortschatz auf vier Sprachen zu beschneiden brächte weniger, als die
Rechnung verspricht, und kostet Sicherheit: ein Name in einer Schrift, die
beim Beschneiden wegfiel, wäre danach still nicht mehr maskierbar.

⚠️ **Das ist kein Umschalten, sondern eine Messreihe.** Quantisierung
verändert die Ausgabe, die Schwellen sind kalibriert und der Labelvertrag
ist eingefroren. Jede Fassung braucht eine neue Messung gegen die
Golddokumente, und für ein Werkzeug, bei dem ein übersehener Name teurer
ist als ein zu viel maskierter, ist das die Bedingung, nicht die Kür.
