# Prüfauftrag: Nachprüfung MASCHERA vor dem Release 3.1.0

Du prüfst MASCHERA als zweites, unabhängiges Modell. Die letzte Gesamtanalyse ist ausgewertet und
umgesetzt. Diesmal zählt nur, **was seither anders ist**: Halten die Korrekturen, und hat der Umbau
etwas beschädigt? Eine zweite Gesamtanalyse ist nicht gesucht.

Der Code wurde mit einem KI-Werkzeug (Claude Code) geschrieben. Du findest, belegst und gewichtest;
du behebst nichts. Ein Bericht, der nur bestätigt, ist wertlos. Einer, der Probleme erfindet, schadet.

## 1. Was MASCHERA ist

Lokale Pseudonymisierung für Schweizer Dokumente (Deutsch, Französisch, Italienisch, Englisch). Feste
Muster, eigene Regeln und ein Sprachmodell finden Personendaten, Platzhalter ersetzen sie, ein
Vokabular macht es umkehrbar. Der schlimmste Fehler ist ein **Leck**: ein Wert, der in der
maskierten Ausgabe oder Datei noch steht. Zu viel Maskiertes ist lästig, aber kein Leck.

## 2. Was im Ordner liegt

| Ort | Inhalt |
|---|---|
| `maschera/` | der neue Stand (Commit im Kopf des Berichts), samt Modell in `runs/` |
| `vorher/` | der Stand der letzten Gesamtanalyse, zum Vergleichen, mit demselben Modell |
| `aenderungen.diff` | alle Änderungen dazwischen |
| `venv/bin/python` | Python mit allen Abhängigkeiten |
| `berichte/` | frühere Berichte; `offen.md` ist das Register, Abschnitt «Gemini zum Kandidaten» |

Grenzen: Nichts installieren, nichts hochladen, keine Konten, keine Anmeldung, keine Issues oder
Kommentare. Netz nur lesend. Schreibe nur in deine eine Berichtsdatei; Proben und Skripte legst du
in `maschera/` oder `vorher/` an. Nur erfundene Personen, Adressen und Nummern.

## 3. Was zu prüfen ist, in dieser Reihenfolge

Schreibe nach jedem Teil den Zwischenstand in den Bericht.

### N1. Tests

`cd maschera; ../venv/bin/python tools/run_tests.py`. Bestanden, gescheitert, übersprungen, mit Grund.

### N2. Halten die Korrekturen?

Gehe die Befunde G1 bis G30 des Berichts `2026-12-22-kandidat-38062ec-gemini-gesamt.md` durch, ausser
G23, G25, G26 und G28 (bewusst nicht umgesetzt). Stelle jeden mit dem Nachweis von damals nach, **und
mit einer abgewandelten Eingabe**: ein anderes Dateiformat, eine andere Sprache, eine andere
Schreibweise. Eine Korrektur, die nur den gemeldeten Fall trifft, ist ein Befund. Das Ergebnis kommt
in eine Tabelle: Befund, behoben ja oder nein, womit geprüft.

### N3. Hat der Umbau das Verhalten geändert?

Drei grosse Umbauten sollten innen aufräumen und aussen nichts ändern:

| Umbau | Wo |
|---|---|
| Erkennung in vier Dateien, Wortlisten aus dem Länderpaket | `core/inference.py`, `laeufer.py`, `nachbearbeitung/`, `woerter.py`, `packs/ch/nachbearbeitung.yaml` |
| Dateien: gemeinsame Bausteine in eigenen Modulen, keine Ladekreise | `core/dokumente/` (`karte.py`, `paketmaske.py`, `bildangaben.py`, `ocr.py`, `leser.py`, `schwarz.py`) |
| Oberfläche aus nativen Modulen, ein Einstieg | `app/static/js/` (`haupt.js`), `index.html` |

- **Erkennung:** mindestens 300 eigene, verschiedene Sätze und Briefe in vier Sprachen durch `vorher/`
  und `maschera/` schicken und die Treffer vergleichen. Unterschiede sind nur dort richtig, wo das
  `CHANGELOG.md` sie nennt.
- **Dateien:** je zwei realistische Proben in Word, PDF (Text und Scan), PowerPoint, Excel,
  OpenDocument und als Bild, mit und ohne Platzhalter, durch beide Stände. Suche **jeden** Wert des
  Vokabulars in der fertigen Datei: in jedem Teil des ZIP, in Attributen, Metadaten, im PDF-Text, in
  Bildern (Texterkennung).
- **Zugleich:** zwei Anfragen gleichzeitig mit verschiedenen Einstellungen (mit und ohne Platzhalter,
  verschiedene Sprache). Vermischt sich etwas?
- **Oberfläche:** im echten Browser alle Knöpfe, Menüs, Tastenkürzel und Dialoge in beiden Ansichten
  bedienen, hell und dunkel, eine schmale und eine breite Seite. Jede Meldung in der Konsole ist ein
  Befund. Jede Einstellung ändern, neu laden, die Wirkung prüfen.

### N4. Neues, das noch niemand geprüft hat

| Neu | Wo | Was zu prüfen ist |
|---|---|---|
| Orte bei Firmen im Klartext | `core/nachbearbeitung/klartext.py` (`orte_im_klartext`), Liste `vor_ort` | ORG im Klartext lassen: Welche Orte bleiben lesbar? Welche Firmen werden zu Unrecht verdeckt? |
| Dateien bis 80 MB | `app/dienst_hilfen.py`, `core/dokumente/paket.py`, `pdf.py` | Füllt ein präpariertes PDF oder ZIP Speicher oder Platte? |
| Ein Öffnen für Lesen und Schwärzen, Brotli-Wache gelockert | `core/dokumente/pdf.py` (`pdf_oeffnen`, `_nur_in_stromdaten`), EN-033 | **Wichtig:** Erreicht ein Brotli-Filter MuPDF, wenn der Name so versteckt ist, dass er als Bilddaten gilt? Nur harmlose, kaputte Proben, je Fall ein eigener Prozess mit Zeitgrenze |
| Abbrechen beendet die Arbeit auf dem Server | `core/fortschritt.py`, `/api/abbruch` | Kann jemand fremde Arbeit sehen oder abbrechen? Bleibt ein Prozess übrig? |
| «Rückgängig», Ctrl+Enter, kurzes Willkommen | `app/static/js/` | Stimmen Text, Vokabular und Hinweise nach mehrfachem Entfernen und Zurückholen? |
| MCP: versteckte Ordner gesperrt, eigene Ordner | `app/mcp_bruecke.py`, `MASCHERA_MCP_ORDNER` | Umgehung über Verweise, `..`, Gross- und Kleinschreibung |
| PDF: Gliederung, Sprache, Ebenen | `core/dokumente/pdf_maske.py` | Trägt noch ein Eintrag einen Wert? Bleibt das PDF gültig? |

### N5. Aktuelle Sicherheitslücken

Nur was seit dem 22.12.2026 veröffentlicht wurde: die festen Fassungen in `tools/paket/sperre/*.txt`,
`requirements*.txt`, `flatpak-python-deps.json` und im Dockerfile gegen OSV, NVD und GitHub
Advisories halten. Nur mit Kennung und Link, und nur, wenn die betroffene Fassung wirklich im Projekt
steht.

### N6. Stimmen die Texte?

`CHANGELOG.md` (oberster Abschnitt), `README.md`, `README.de.md`, `specs/03`, `specs/04`, `specs/15` und
`tools/paket/RELEASE-NOTES*.md` gegen den Code und gegeneinander: Zahlen, Dateinamen, Zusagen.

Bekannt und offen, kein neuer Befund: schräg eingefügte Bilder in PDF-Textseiten, die lange Funktion
`registriere`, PyMuPDF 1.28.2 im Paket für Intel-Macs, Qt WebEngine 6.11.2 im Flatpak, nie ganz mit
einem Vorleseprogramm bedient. GitHub und die Webseite zeigen noch 3.0.0; auch das ist kein Befund.

## 4. Regeln gegen Erfundenes

- Jeder Befund braucht einen Ort (`Datei:Zeile`) und einen Nachweis: Befehl mit Ausgabe, Zitat von
  höchstens fünf Zeilen oder eine Rechnung.
- **Suche zuerst das Gegenteil:** Deckt ein Test, ein Satz in `specs/` oder ein Entscheid in
  `specs/15_entscheide.md` den Punkt schon ab?
- Prüfe, ob der Fehler auch in `vorher/` auftritt, und schreibe es dazu. Nur so ist klar, ob er neu ist.
- «vermutet» ist erlaubt, muss aber so dastehen. Lieber fünf belegte als dreissig vermutete Befunde.

## 5. Der Bericht

Die ersten Zeilen der Berichtsdatei bleiben, wie sie sind. Darunter, auf Deutsch:

1. **Urteil in fünf Sätzen:** Kann der Kandidat hinaus? Was spricht dagegen?
2. **Testergebnis** und je Dateiformat eine Zeile (Werte im Vokabular, davon in der Datei gefunden, wo).
3. **Tabelle zu N2.**
4. **Befunde**, fortlaufend, je mit diesem Block:

   ```
   ### N<Nummer> (<Teil>): <Titel in einem Satz>
   - Schwere: kritisch | hoch | mittel | gering
   - Neu seit dem letzten Bericht: ja | nein
   - Ort: <Datei>:<Zeile>
   - Klasse: <Stichwort, das über Durchgänge gleich bleibt>
   - Befund: <zwei bis vier Sätze>
   - Nachweis: <Befehl oder Eingabe und was herauskommt>
   - Sicherheit: belegt (selbst ausgeführt) | gelesen | vermutet
   - Vorschlag: <ein bis zwei Sätze>
   ```

5. **Nicht geprüft**, mit Grund.

«kritisch» und «hoch» halten das Release auf, also nur für Lecks, Datenverlust, Absturz im normalen
Gebrauch oder eine ausnutzbare Lücke. Alles andere kommt in die nächste Fassung.
Die Zeile `Ausgewertet:` schreibst du nicht; sie kommt vom Betreiber.
