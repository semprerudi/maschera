# Lizenz

MASCHERA steht unter **zwei** Lizenzen, und welche gilt, hängt davon ab,
was du in der Hand hast.

| | | |
|---|---|---|
| **Quellcode** | MIT | `LICENSE` |
| **Ausgelieferte Binärdateien** — AppImage, Flatpak, Windows-Installer, Mac-Pakete, Docker-Abbild | AGPL-3.0 | `LICENSE-AGPL-3.0.txt` |

Wer den Quellcode nimmt, ändert und weitergibt, ist unter MIT frei. Wer
ein **fertig gebautes** Paket — AppImage, Flatpak, Windows-Installer, Mac-Paket, Docker-Abbild — weitergibt oder
über ein Netz anbietet, tut das unter AGPL-3.0 — dann gehört der
Quellcode der eigenen Fassung dazu.

Das gilt auch für ein **selbst gebautes** Paket: wer aus dem Quellcode mit
`tools/paket/` baut, bündelt dieselben Bibliotheken (PyMuPDF, PyQt6), und
sein Bau fällt unter dieselbe Bedingung. MIT gilt für den Quellcode allein.

## Warum zwei

Die Binärdateien tragen Bibliotheken mit, deren Lizenzen strenger sind
als MIT — allen voran **PyQt6** (GPL-3) für das eigene Fenster unter Linux und
**PyMuPDF** (AGPL-3) für PDF. Sie zu ersetzen wäre möglich gewesen und
wurde geprüft:

- **PyQt6 → PySide6** (LGPL) ist **gestrichen**. Unter AGPL ist GPL-3
  verträglich; der Tausch hätte lizenzrechtlich nichts gewonnen.
- **PyMuPDF bleibt.** Das Schwärzen im PDF kommt als Funktion, und dafür
  gibt es keinen gleichwertigen Ersatz mit milderer Lizenz.

Ein einziges MIT über alles wäre also falsch gewesen: es hätte etwas
zugesagt, das die mitgelieferten Teile nicht hergeben.

## Das Modell

Die Gewichte sind **nicht** Teil des Quellcodes. Sie entstehen aus
synthetischen Daten, die aus den Nomenklaturen des Packs erzeugt werden,
und werden getrennt veröffentlicht. Wo sie liegen und unter welcher
Lizenz, steht im README.

⚠️ **Die Golddokumente, an denen gemessen wird, sind nicht
veröffentlichbar** — sie enthalten echte Personendaten. Damit kann
niemand die Kennzahlen an echten Dokumenten nachrechnen. Das steht offen
im README; die synthetische Messung ist dagegen vollständig
reproduzierbar.

## Übernommener Code

Teile von MASCHERA gehen auf
[rizzo-pii](https://github.com/Rizzo-AI-Academy/rizzo-pii) von Simone
Rizzo zurück, ebenfalls unter MIT: die Prüfsummen-Erkenner, die
Datumskohärenz und die Wachen der Vorlagenbank im Datenerzeuger, das
Abschalten einzelner Tags und die Vorlieben je Tag. Der
Urheberrechtsvermerk steht deshalb in `LICENSE` neben dem eigenen —
MIT verlangt, dass er jede Kopie begleitet.

Keine Verbindung zum Originalprojekt, keine Rechte an Name oder Marke
«Rizzo AI Academy» beansprucht.

## Dritte

Die mitgelieferten Bibliotheken behalten ihre eigenen Lizenzen. Die
wichtigsten: onnxruntime (MIT), Flask, Werkzeug und Jinja2
(BSD-3-Clause), tokenizers und huggingface_hub (Apache-2.0), numpy
(BSD-3-Clause), PyMuPDF (AGPL-3.0), PyQt6 (GPL-3.0) im Fenster der
AppImage und pywebview (BSD-3-Clause). PyTorch und transformers liegen
seit 3.0.0 in keinem Paket mehr; sie dienen nur noch dem Training und dem
Export des Modells. Seit 2.8.0 liegt jedem Paket die Datei
`lizenzen-dritter.txt` bei, mit Name, Fassung, Lizenz und Lizenztext
jeder mitgelieferten Python-Bibliothek; sie entsteht beim Bau aus den
Metadaten (`tools/paket/drittlizenzen.py`). Flatpak und Arch tragen die
Texte in den Metadaten der einzelnen Pakete.

Die Sprachdaten der Texterkennung (Deutsch, Französisch, Italienisch,
Englisch) stammen aus `tesseract-ocr/tessdata_fast` und liegen unter der
Apache License 2.0 (`core/dokumente/tessdata/LICENSE`); sie werden mit
ausgeliefert und nie nachgeladen.

Die Schriften IBM Plex Sans, IBM Plex Mono und Barlow Condensed liegen
unter der SIL Open Font License 1.1 (`app/static/schriften/OFL.txt`);
sie werden mit ausgeliefert und nie nachgeladen.

Das Modell baut auf `jhu-clsp/mmBERT-base` auf, ebenfalls unter MIT.
Die Namenslisten für die Übungstexte stammen aus offenen Daten des
Bundes (BFS, swisstopo, BJ/EJPD, Zefix über LINDAS), die Berufe aus
CH-ISCO-19 des BFS und für Englisch aus der ESCO-Klassifikation der
Europäischen Kommission. Alle verlangen eine Quellenangabe; sie steht im
README, auf der Modellkarte und im Impressum der Anwendung.

Ein Teil der Übungstexte stammt aus Wikinews, von den Autorinnen und
Autoren von Wikinews: Deutsch und Französisch unter CC BY 2.5,
Italienisch und Englisch unter CC BY 4.0. Die Texte sind verändert:
Namen, Firmen, Orte und Daten wurden ersetzt. Ausgeliefert werden die
Texte nicht, nur das damit trainierte Modell.
