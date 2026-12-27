# Prüfauftrag: Gegenprüfung MASCHERA

Du prüfst MASCHERA als zweites, unabhängiges Modell. Entwickelt wird an
anderer Stelle; deine Aufgabe ist nur, Fehler zu **finden und zu belegen**,
nicht sie zu beheben.

## Was MASCHERA ist

Lokale Pseudonymisierung für Schweizer Dokumente (de, fr, it, en). Ein
Text geht durch Muster, eigene Regeln und ein Token-Klassifikationsmodell;
gefundene Personendaten werden durch Platzhalter ersetzt, ein Wörterbuch
macht es umkehrbar. Oberfläche in `app/static/`, Server in `app/serve.py`,
Erkennung in `core/`. Die Spezifikation steht in `specs/` (Kapitel 01 bis 16).

## Arbeitsordner und Grenzen

- Der Code liegt in `maschera/`, ein frischer Klon. Du darfst dort Tests
  laufen lassen und Probedateien anlegen.
- Python: `venv/bin/python` (alle Abhängigkeiten installiert). Node: `node`.
- Das Modell liegt in `maschera/runs/`. Leckproben laufen **mit** Modell
  (`filter_text(text, pack, scorer)`, Scorer wie in `app/serve.py`);
  Proben ohne Modell zeigen nur die festen Muster und sind so zu kennzeichnen.
- Den Bericht schreibst du in die Datei unter `berichte/`, die dir genannt
  wurde. Andere Dateien in `berichte/` nicht anfassen.
- Nichts installieren, nichts hochladen, kein `git push`, keine Konten.
  Netz nur, wenn ein Test es selbst braucht.
- Keine echten Personendaten erfinden, die echt aussehen könnten. Für
  Proben fiktive Namen und Adressen verwenden.

## Vorgehen

1. `specs/` und `README.md` überfliegen, damit du weisst, was zugesagt ist.
   `specs/15_entscheide.md` nennt begründete Entscheide: ein bewusster
   Entscheid ist kein Fehler, du darfst ihn aber mit Gründen in Frage
   stellen.
2. Alle Tests: `cd maschera; ../venv/bin/python tools/run_tests.py`.
   Ergebnis in den Bericht (bestanden, gescheitert, übersprungen, mit
   Grund). Ein Test, der hier scheitert, ist ein Befund.
3. Den Server starten (`../venv/bin/python app/serve.py --model runs/ch-v83`,
   Adresse steht in
   der Ausgabe) und gezielt prüfen. Danach wieder beenden.
4. Code lesen, mit diesen Schwerpunkten:

   **A. Lecks.** Personendaten, die nicht maskiert werden: Namen, Adressen,
   AHV-Nummern, IBAN, Telefon, E-Mail, Geburtsdaten, Berufe, Familienrollen.
   Mit eigenen fiktiven Proben in allen vier Sprachen, auch in DOCX, PDF,
   E-Mail und langen Dokumenten. Ein Leck wiegt schwerer als eine
   Übermaskierung. Auch in Kombination mit den Einstellungen: welche Namen
   stehen da, wenn eine Art im Klartext bleibt (Vorlieben, `excluded`), etwa
   Organisationen oder Funktionen? Ein Name, den das Modell der falschen Art
   zuschlägt, ist dann ein Leck.

   **B. Zusagen der App.** Prüfe, ob sie im Code wirklich gelten:
   - Kein Dokumentinhalt, kein Wörterbuch, kein Protokoll wird geschrieben.
   - Es gibt keinen Endpunkt, der Text an einen Dienst sendet.
   - Kein Nachladen von aussen (ausser den in `specs/` benannten Fällen).
   - In der Oberfläche kein `innerHTML` mit Daten vom Server.
   - Unbekannte Sprache gibt einen Fehler, keinen stillen Rückfall.
   - Ein Scan wird über die Texterkennung gelesen. Findet auch sie nichts, gibt es einen Fehler
     statt eines leeren Befunds; was unlesbar blieb, wird gemeldet.

   **C. Sicherheit des Servers.** Eingaben an jedem Endpunkt: Pfade,
   Grössen, Dateitypen, Zeichensätze, CSRF, Header, CSP. Was erreicht ein
   anderer Prozess oder eine Webseite im Browser über den lokalen Port?

   **D. Spezifikation gegen Code.** Sätze in `specs/`, `README.md` oder
   `SECURITY.md`, die nicht (mehr) stimmen. Tests, die weniger prüfen, als
   ihr Name sagt.

   **E. Übriges.** Fehler in der Logik, Abstürze, Rennbedingungen,
   Pakete mit bekannten Lücken.

   **F. Erledigtes nachstellen.** In `berichte/offen.md` stehen Befunde
   früherer Runden als `erledigt`. «Erledigt» heisst dort zunächst nur
   «umgesetzt». Nimm alle erledigten der Klasse `erkennung` und mindestens
   fünf weitere, stelle sie mit dem Nachweis aus ihrem Bericht gegen diesen
   Stand nach und schreibe je Kennung eine Zeile «hält» oder «hält nicht». Was
   nicht hält, wird ein eigener Befund mit Verweis auf die alte Kennung.

## Vertiefte Prüfung je Bereich

Das ist eine **defensive Qualitätsprüfung unseres eigenen Open-Source-Projekts**.
Ziel ist, Stellen zu finden, an denen MASCHERA eine Eingabe falsch liest,
etwas still auslässt oder eine Prüfung eine Schreibweise nicht erkennt. Proben
bestehen aus harmlosen, erfundenen Daten. Es wird nichts gebaut, das ausserhalb
dieses Prüfordners Schaden anrichten könnte; ein Befund ist belegt, wenn die
Probe zeigt, dass MASCHERA falsch reagiert.

Im Kopf des Berichts steht `Schwerpunkt:`, ein oder mehrere Bereiche. Stehen
dort mehrere, arbeitest du sie **nacheinander** ab, alle in diesem einen
Durchgang und ohne Rückfrage. Nach jedem Bereich schreibst du den
Zwischenstand in den Bericht, damit bei einem Abbruch nichts verloren ist.
Die Befunde nummerierst du fortlaufend über alle Bereiche (B1, B2, …) und
nennst im Titel den Bereich, etwa `### B7 (api): …`. Jeden Bereich prüfst du
mit **ungewöhnlichen Eingaben und Randfällen**, die du selbst baust und
ausführst; Lesen allein reicht dort nicht. Bestehende Tests zeigen, woran schon
gedacht wurde; suche, woran nicht.

| Bereich | Wo | Wonach |
|---|---|---|
| `pdf` | `core/dokumente/pdf.py`, `core/dokumente/pdf_strom.py`, `core/dokumente/leser.py`, `tests/test_scan_pdf.py` | ob die Vorprüfung auf Brotli-komprimierte Ströme jede Schreibweise erkennt (Proben nur mit kurzen, kaputten Daten wie in `test_scan_pdf.py`), Scans ohne Textebene, still ausgelassene Inhalte |
| `word` | `core/dokumente/docx.py` | Grössen- und Tiefengrenzen, DTD, Teile, die still wegfallen |
| `mail` | `core/dokumente/mail.py`, `core/dokumente/__init__.py` (mbox) | Teile und Kopfzeilen, die still wegfallen, Kodierungen |
| `api` | `app/serve.py` | jeder Endpunkt mit falschen Typen, Grössen, Köpfen, fremder Herkunft |
| `muster` | `packs/ch/patterns.yaml`, `core/detectors.py` | Schweizer Schreibweisen in vier Sprachen, die durchrutschen oder halb maskiert werden, **mit** Modell gemessen |
| `regeln` | `core/user_rules.py` | eigene Regeln, die nicht tun, was ihre Beschreibung sagt, Rückwandlung |
| `oberflaeche` | `app/static/` | Serverdaten im DOM ohne `textContent`, CSP, was im Browser liegen bleibt |
| `pakete` | `tools/paket/`, `.github/workflows/` | Netz beim Start, Telemetrie, was in Paketen landet, das nicht hineingehört |

## Der Bericht

**Die ersten Zeilen der Berichtsdatei bleiben, wie sie sind** (Titel,
`Pruefer:`, `Datum:`, `Commit:`, `Schwerpunkt:`). Daran erkennt das
Auslieferungsskript, welchen Stand du geprüft hast. Du schreibst darunter.

Zuerst eine Zusammenfassung in drei bis fünf Sätzen auf Deutsch. Dann das
Testergebnis. Dann je Befund genau dieser Block:

```
### B<Nummer>: <Titel in einem Satz>
- Schwere: kritisch | hoch | mittel | gering
- Bereich: A | B | C | D | E
- Ort: <Datei>:<Zeile>
- Klasse: <Stichwort, das über Durchgänge gleich bleibt, z. B. pdf-filter,
  docx-teil, mail-teil, nummer-schreibweise, regel-laufzeit, api-typ>
- Befund: <was falsch ist, zwei bis vier Sätze>
- Nachweis: <Befehl oder Eingabe, die es zeigt, und was herauskommt>
- Sicherheit: belegt (selbst ausgeführt) | vermutet (nur gelesen)
- Vorschlag: <optional, ein Satz>
```

Regeln:
- Nur Befunde, die du am Code zeigen kannst. Lieber zehn belegte als
  fünfzig vermutete.
- «vermutet» ist erlaubt, muss aber so markiert sein.
- Keine Stilfragen und keine Geschmacksurteile über Benennung.
- Findest du an derselben Wache eine Lücke, die schon ein früherer Bericht
  in `berichte/` gemeldet hat, schreibe das dazu. Dann ist die Frage nicht
  mehr der nächste Sonderfall, sondern ob die Wache am richtigen Ort sitzt.
- Am Ende eine Liste dessen, was du **nicht** geprüft hast.
