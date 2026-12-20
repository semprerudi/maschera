# Vergleich mit anderen Werkzeugen

Rechnet die Tabelle «Compared with other tools» im README nach: MASCHERA,
Presidio, GLiNER PII und OpenAI Privacy Filter auf denselben Texten.

| Satz | Inhalt | Personendaten (Kern) |
|---|---|---|
| `wiki` | 40 Wikipedia-Biografien von Schweizer Persönlichkeiten, je 10 auf de, fr, it, en | 533 |
| `frei` | 16 Schweizer Alltagsdokumente, für diesen Test geschrieben, in keiner Vorlage | 201 |
| `synthetisch` | 300 Übungstexte aus der Haltezone (Keim 99) | 2981 |

## MASCHERA

```sh
python3 tools/vergleich/saetze.py wiki
python3 tools/vergleich/saetze.py frei
python3 tools/vergleich/saetze.py synthetisch   # braucht die Nomenklaturen
python3 tools/vergleich/fremde.py auswerten wiki
```

Ohne eigene Regeln und ohne Vorlieben, Modell `runs/ch-v71f` (`--model`
für ein anderes). Ergebnisse unter `runs/vergleich/`, nicht verfolgt.

## Die anderen Werkzeuge

In einer eigenen Umgebung, nicht in der von MASCHERA. Gemessen wurde mit
Python 3.12 und:

| Paket | Fassung |
|---|---|
| presidio-analyzer | 2.2.366 |
| spacy mit de_core_news_lg, fr_core_news_lg, it_core_news_lg, en_core_web_lg | 3.8.18, Modelle 3.8.0 |
| gliner (Modell `urchade/gliner_multi_pii-v1`, Schwelle 0.5) | 0.2.30 |
| opf (github.com/openai/privacy-filter, Modell `openai/privacy-filter`) | 0.1.0 |
| torch (CPU) | 2.15.0 |
| transformers | 5.22.2 |

```sh
python fremde.py laufen wiki presidio
python fremde.py laufen wiki gliner
python fremde.py laufen wiki opf
python fremde.py auswerten wiki
```

Die Modelle (zusammen rund 10 GB) lädt das jeweilige Werkzeug selbst.

## Wie gezählt wird

Gleich für alle und ohne Rücksicht auf die Bezeichnung: ein Personendatum
ist geschützt, wenn jedes Zeichen ausser Leerraum in einer vorhergesagten
Spanne liegt. Die Markierungsregeln stehen in `saetze.py` und in
`specs/09_evaluation.md`; sie waren festgelegt, bevor markiert wurde.
Markiert hat Claude, das auch den Code von MASCHERA geschrieben hat.

## Lizenz der Daten

`daten/wikipedia.json` enthält Auszüge aus der Wikipedia unter
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Zu jedem
Text stehen Titel, ein Link auf die verwendete Fassung (`quelle`) und auf
die Versionsgeschichte mit den Autorinnen und Autoren (`autoren`).
Geändert: als Klartext abgerufen und auf rund 1300 Zeichen gekürzt; die
Markierung (`markierung`) ist hinzugefügt. Diese Datei steht unter
CC BY-SA 4.0, nicht unter der MIT-Lizenz des übrigen Projekts.

`daten/frei.txt` gehört zum Projekt (MIT). Namen, Adressen und Nummern
darin sind erfunden; AHV- und IBAN-Nummern setzt `saetze.py` mit gültiger
Prüfziffer ein.
