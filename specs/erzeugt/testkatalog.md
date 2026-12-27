<!-- Erzeugt von tools/specs_bauen.py aus dem Code. Nicht von Hand aendern. -->

# Testkatalog

Jede Prüfung mit ihren Punkten. Die Kennung `T-<DATEI>-<PUNKT>` ist stabil, solange der Punkt seine Nummer behält. Unter jedem Punkt steht, woran er anschlägt (die Fehlermeldung der Prüfung; `…` ist ein Wert, der erst zur Laufzeit feststeht).

| Prüfung | Punkte | Meldungen |
|---|---:|---:|
| `tests/test_alignment.py` | 9 | 21 |
| `tests/test_api.py` | 77 | 564 |
| `tests/test_app.py` | 28 | 128 |
| `tests/test_bedienung.py` | 4 | 23 |
| `tests/test_befunde.py` | 7 | 8 |
| `tests/test_browser.py` | 21 | 71 |
| `tests/test_bruecke.py` | 1 | 8 |
| `tests/test_ch_checksums.py` | 4 | 10 |
| `tests/test_dist_frisch.py` | 4 | 4 |
| `tests/test_dokumente_buero.py` | 37 | 227 |
| `tests/test_dokumente_docx.py` | 21 | 98 |
| `tests/test_evaluate.py` | 9 | 27 |
| `tests/test_felder.py` | 5 | 12 |
| `tests/test_fenster.py` | 21 | 171 |
| `tests/test_gold_berufe.py` | 3 | 14 |
| `tests/test_gold_ersetzen.py` | 7 | 17 |
| `tests/test_gold_markup.py` | 7 | 15 |
| `tests/test_goldpfad.py` | 7 | 10 |
| `tests/test_grafikpaket.py` | 6 | 26 |
| `tests/test_groessen.py` | 3 | 11 |
| `tests/test_inference.py` | 49 | 179 |
| `tests/test_injector.py` | 10 | 18 |
| `tests/test_jslint.py` | 2 | 3 |
| `tests/test_labelvertrag_eingefroren.py` | 5 | 8 |
| `tests/test_langes_dokument.py` | 4 | 8 |
| `tests/test_mail.py` | 16 | 91 |
| `tests/test_masking.py` | 12 | 21 |
| `tests/test_mischdateien.py` | 4 | 15 |
| `tests/test_modell.py` | 22 | 105 |
| `tests/test_oberflaeche.js` | 149 | 888 |
| `tests/test_pack.py` | 4 | 18 |
| `tests/test_patterns.py` | 17 | 31 |
| `tests/test_pdf_archiv.py` | 3 | 12 |
| `tests/test_randfaelle.py` | 11 | 35 |
| `tests/test_rauschen.py` | 7 | 15 |
| `tests/test_rechenwerk.py` | 5 | 22 |
| `tests/test_regressionen.py` | 1 | 14 |
| `tests/test_release.py` | 6 | 48 |
| `tests/test_rueckweg.py` | 9 | 38 |
| `tests/test_scan_lagen.py` | 4 | 19 |
| `tests/test_scan_pdf.py` | 26 | 140 |
| `tests/test_scan_tabellen.py` | 2 | 17 |
| `tests/test_schnittstelle.py` | 5 | 59 |
| `tests/test_schreibweisen.py` | 1 | 0 |
| `tests/test_schriften.py` | 6 | 15 |
| `tests/test_specs.py` | 16 | 55 |
| `tests/test_streuung.py` | 4 | 12 |
| `tests/test_textarten.py` | 8 | 11 |
| `tests/test_typen.py` | 0 | 0 |
| `tests/test_user_rules.py` | 14 | 61 |
| `tests/test_varianten.py` | 7 | 28 |
| `tests/test_verpackung.py` | 25 | 173 |
| `tests/test_vertrauen.py` | 9 | 17 |
| `tests/test_vorlieben.py` | 7 | 18 |
| **Summe** | **751** | **3659** |

## `tests/test_alignment.py`

Test der Ausrichtung Zeichenspanne <-> BIO (SPEC §11).

### T-ALIGNMENT-1: Grundfall

- erstes Token falsch
- zweites Token falsch
- Sonderzeichen muessen -100 bekommen, nicht O
- Spanne ohne Token
- Round-Trip Grundfall: …

### T-ALIGNMENT-2: Subword-Schnitt mitten in einer Entitaet

- Testaufbau falsch
- BIO-Folge falsch: …
- Decode liefert …

### T-ALIGNMENT-3: Grenzkonflikt wird gezaehlt, nicht verschwiegen

- Grenzkonflikt nicht erkannt: …

### T-ALIGNMENT-4: Zwei gleiche Tags nebeneinander bleiben getrennt

- zwei Entitaeten verschmolzen: …
- Decode verschmilzt sie wieder

### T-ALIGNMENT-5: Unbekanntes Tag wird laut, nicht still

- unbekanntes Tag muesste KeyError werfen

### T-ALIGNMENT-6: SentencePiece-Muster: Leerraum als eigenes Token

- Testaufbau falsch
- Leerraum-Token bricht die Entitaet: …
- Betrag zerfaellt: …
- Leerraum zwischen Entitaeten muesste O sein: …
- zwei Namen verschmolzen

### T-ALIGNMENT-6B: Echte Zefix-Namensformen

- Testaufbau falsch
- Zefix-Name verstuemmelt: … -> …

### T-ALIGNMENT-7: Round-Trip ueber das echte Trainingsset

- … von … Beispielen scheitern am Round-Trip

### T-ALIGNMENT-8: Wortweise Tokenisierung (ohne Subwords) als Gegenprobe

- … Beispiele scheitern bei wortweiser Tokenisierung

## `tests/test_api.py`

Die Endpunkte aus `specs/07_api.md`.

### T-API-1: Zustand

- zustand …
- Dienstname fehlt
- 47 Tags erwartet, …
- Labelvertrag-Fingerabdruck fehlt
- ohne_modell nicht gemeldet
- ohne Modell ohne Hinweis, das ist eine Leckquelle
- max_mb … passt nicht zu MAX_UPLOAD
- die Hilfe bekaeme eine Null als Obergrenze

### T-API-2: Tags

- 47 Tags erwartet, …
- Tag ohne Bezeichnung, leerer Menueeintrag in der Oberflaeche
- Endpunkt und Pack uneins ueber die Schwelle: …
- CANTON nicht tag_only
- AHVN13 ohne Pruefsumme
- NATIONALITY nicht bspd
- Sprache fehlt in der Antwort
- `haeufig` nicht wie der Pack: …
- `farbe` je Tag nicht wie der Pack
- …: 47 Tags erwartet
- …: Tag ohne Bezeichnung
- …: … ist …, erwartet …
- unbekannte Sprache nicht abgewiesen, sie faellt sonst still auf Deutsch

### T-API-3: Maskieren

- anonymisieren …
- Original nicht unveraendert zurueck
- AHV-Nummer nicht maskiert
- Platzhalter [AHVN13_1] fehlt
- Zeichenzahl falsch
- Fundstellen != spans
- Hinweis ohne Modell fehlt
- einer Fundstelle fehlen Felder aus API_OBERFLAECHE.md
- eine AHVN13 erwartet, …
- AHVN13 aus …
- Positionen zeigen nicht ins ORIGINAL
- Vertrauen bei Muster nicht null

### T-API-3B: Vertrauen wird richtig zugeordnet

- ausgedehnte Modellspanne ohne Vertrauen: …
- Regextreffer traegt eine Modellzahl: …

### T-API-4: Rueckwandeln

- Woerterbuch leer
- AHV-Nummer nicht zurueckgeschrieben
- Mailadresse nicht zurueckgeschrieben
- nichts ersetzt
- unerwartet offen: …
- erfundener Platzhalter nicht gemeldet
- erfundener Platzhalter still entfernt
- abweichende Schreibweise nicht gemeldet

### T-API-5: Ohne Woerterbuch, endgueltig

- Woerterbuch trotz woerterbuch=false gefuellt
- Nummerierung fehlt trotzdem
- fehlende Umkehrbarkeit nicht gemeldet

### T-API-6: Klartext-Tags und bsPD

- EMAIL trotz `ohne` maskiert
- nicht ersetztes Tag traegt einen Platzhalter
- Klartext-Spanne traegt nicht `klartext: true`
- ohne Woerterbuch gilt eine ersetzte Spanne als Klartext
- bsPD im Klartext ohne auch_bspd durchgelassen
- auch_bspd wirkt nicht
- unbekanntes Tag nicht abgewiesen

### T-API-7: Leerer und fehlender Text

- leerer Text nicht abgewiesen
- fehlender Text nicht abgewiesen

### T-API-8: Datei statt Text

- Datei …
- Datei nicht maskiert
- Kodierung nicht gemeldet: …
- UTF-8 loest einen Kodierungshinweis aus
- unlesbares Format nicht abgewiesen

### T-API-8A: Ein boesartiger Dateiname bricht nichts auf und stuerzt nicht ab

- Dateiname … ergibt …, der Server stuerzt an einem Namen ab, statt ihn abzuweisen
- Dateiname …: Antwort ist kein JSON (…), der Vertrag sagt JSON

### T-API-8B: /api/lesen liest, und maskiert NICHT

- lesen …
- der gelesene Text stimmt nicht mit dem Original ueberein
- lesen hat trotzdem maskiert
- lesen liefert ein Woerterbuch
- lesen liefert Fundstellen
- Kodierung nicht gemeldet: …
- unlesbares Format nicht abgewiesen
- leere Datei nicht abgewiesen
- leere Datei ohne Begruendung abgewiesen
- ohne Datei nicht abgewiesen

### T-API-9: Eigene Regeln

- gute Regeln abgelehnt: …
- Speichern nennt die Zahl der Regeln nicht: …
- Regeldatei nicht geschrieben
- eine Regel erwartet, …
- Regeltag falsch
- Warnung zum Messergebnis fehlt
- eigene Regel greift nicht: …
- regeln=false wirkt nicht
- angenommen trotz …
- abgelehnte Regeln haben die Datei ueberschrieben

### T-API-10: Kein /api/senden

- /api/senden existiert, solange die Anbieterfrage offen ist, darf es das nicht

### T-API-10B: Ein fremder Wirtsname kommt nicht durch

- der eigene Rechner wird abgewiesen: …
- fremder Wirt … bekommt … statt 403
- die Absage traegt keinen Schluessel zum Uebersetzen
- der eingetragene Wirt wird abgewiesen
- 127.0.0.1 faellt heraus, sobald MASCHERA_WIRT gesetzt ist, dann scheitert der HEALTHCHECK im Abbild
- mit gesetztem MASCHERA_WIRT kommt jeder durch
- lokal unter …: … statt …
- `*` schaltet die Pruefung nicht ab
- `*` wirkt nicht
- IPv6 in Klammern falsch zerlegt
- Port nicht abgeschnitten
- nicht kleingeschrieben

### T-API-11: Klartext-Vorlieben lesen und schreiben

- GET /api/vorlieben -> …
- Feld `…` fehlt
- PUT -> …: …
- nicht gespeichert
- beim Lesen kommt etwas anderes zurueck als beim Schreiben
- Tippfehler durchgelassen: …
- abgelehnte Liste hat die bestehende ueberschrieben
- bsPD ohne auch_bspd durchgelassen
- bsPD mit auch_bspd -> …
- bsPD nicht ausgewiesen
- Zeichenkette statt Liste durchgelassen
- fehlendes Feld durchgelassen

### T-API-12: Vorlagen

- vorlagen …
- frische Ablage nicht leer
- keine Warnung, ein Prompt kann Personendaten enthalten
- speichern …
- nicht beide gespeichert
- Reihenfolge nicht erhalten
- … durchgelassen
- eine abgelehnte Liste hat die bestehenden Vorlagen ueberschrieben
- Leeren ging nicht

### T-API-13: Einstellungen

- Vorgabeadresse fehlt
- Vorgabeport …
- Claude fehlt
- ohne Datei als kaputt gemeldet: …
- verdorbene Datei … nicht gemeldet
- verdorbene Datei liefert nicht die Vorgabe
- die Vorgabe der Dienste ist nicht alphabetisch: …
- Mistral fehlt in der Vorgabe: …
- gewaehlt ist nicht Claude, sondern …
- Schriftvorgabe fehlt
- speichern …
- Port nicht als Zahl uebernommen
- Fensterschalter nicht gespeichert
- Vorgabe fuer `dokument_tags` nicht True
- `dokument_tags` nicht gespeichert
- … durchgelassen
- eine abgelehnte Einstellung hat die bestehende ueberschrieben
- Schrifteinstellung nicht gespeichert
- gewaehlter Dienst nicht gespeichert
- verwaister Dienst nicht ersetzt

### T-API-14: Die schnelle Zeilennummer sagt dasselbe wie die langsame

- … Abweichung(en) bei der Zeilennummer

### T-API-15: Der Fortschritt ist abfragbar, waehrend gerechnet wird

- /api/fortschritt -> …
- /api/fortschritt ohne `…`
- es laeuft nichts, und trotzdem meldet er `aktiv`
- /api/fortschritt nimmt die Sperre, dann wartet er bis zum Schluss
- die Antwort traegt die gemessene Dauer nicht mehr

### T-API-16: Das Modell wird im Konstruktor geladen

- `…` steht nicht mehr in Zustand.__init__, laedt das Modell noch jemand?
- in Zustand.__init__ steht ein `return`, dahinter wird nichts mehr geladen

### T-API-17: Die Schriftgroessen haben vier Verwalter, die sich einig sind

- kein Auswahlfeld fuer die Schriftgroesse im HTML
- keine GROESSEN in app/static/js/einstellungen.js
- das Auswahlfeld bietet …, der Server nimmt …
- app/static/js/ kennt …, der Server nimmt …
- API_OBERFLAECHE.md nennt …, der Server nimmt …
- … Sprachgruppen statt 2 (Kopf, Willkommen)
- ein Sprachknopf steht ausserhalb der Sprachgruppen
- die Flaggenknoepfe bieten …, der Server nimmt …
- der Startbildschirm kennt …, der Server nimmt …
- PUT sprache=it -> …
- die Sprache kommt anders zurueck, als sie geschrieben wurde
- unbekannte Sprache durchgelassen: …
- die Ablehnung traegt den falschen Schluessel: …
- die abgelehnte Sprache hat die bestehende ueberschrieben
- Schriftgroesse … steht im Feld, der Server weist sie ab

### T-API-18: Jeder Hinweis-Schluessel steht in allen vier Sprachen

- core/dokumente/ hat nur … Teile
- zu wenige Schluessel gefunden: …
- … Hinweistabellen statt vier
- Sprachtabelle … ohne: …
- Sprachtabelle … hat unbenutzte: …

### T-API-19: Jeder Meldungs-Schluessel steht in allen vier Sprachen

- zu wenige Schluessel gefunden: …
- … Meldungstabellen statt vier
- Sprachtabelle … ohne: …
- Sprachtabelle … hat unbenutzte: …
- Sprachtabelle …, …: Platzhalter … statt …
- … setzt den Text einer Ausnahme als Wert ein
- … bricht ohne Schluessel ab, `Abbruch` nehmen
- eine Meldung setzt noch `{grund}` ein
- zu kurzes Wort nicht mit eigenem Schluessel: …
- kaputtes YAML ohne Zeile: …
- kaputtes PDF traegt Fremdtext in die Oberflaeche: …
- die Antwort nennt einen temporaeren Pfad: …
- die Antwort traegt mehr als den eigenen Satz: …
- kaputtes DOCX ohne eigenen Schluessel: …
- kaputtes … ohne eigenen Schluessel: …
- .xls ohne Hinweis auf .xlsx: …
- .doc kam ohne Hinweis auf .docx zurueck: …
- .odt kam nicht durch den Dienst: … …

### T-API-20: Der Einstellungsdialog schickt JEDES Feld zurueck

- sichereEinstellungen() in app/static/js/einstellungen.js nicht gefunden
- sichereEinstellungen() schickt … nicht mit, der Server setzt das Feld beim Schliessen des Dialogs auf die Vorgabe
- die Probe kennt … nicht wie die Vorgabe
- «…» steht in der Probe auf dem Vorgabewert und beweist nichts
- der abweichende Stand liess sich nicht schreiben
- «…» hat das Schliessen des Einstellungsdialogs nicht ueberlebt: … statt …

### T-API-21: Jede Wahlliste hat EINEN Verwalter

- die Oberflaeche bietet unter «…» gar nichts an
- … bietet …, der Server nimmt …
- kein … in app/static/js/einstellungen.js
- app/static/js/ kennt fuer … …, der Server nimmt …
- die Oberflaeche kennt den Fenstermodus «…» nicht
- serve.py schreibt die Themenliste ein zweites Mal aus
- alte Schrift «sans» wird abgewiesen statt umgesetzt, lade() verwirft dann alle Einstellungen

### T-API-21B: Die Hilfe hat in allen vier Sprachen denselben Bau

- HILFE_… fehlt in seiten.js
- die vier Hilfetexte sind verschieden gebaut: …, (Absaetze, Ueberschriften). Wer eine Sprache aendert, aendert alle vier, sonst steht in dreien etwas Ueberholtes

### T-API-21C: Die Anwendertexte siezen, in JEDER Sprache

- …: nichts zu pruefen gefunden, ist der Anwendertext umgezogen?
- Anwendertext duzt: …, entschieden ist durchgehend siezen (Sie, vous; italienisch Grundform, weder tu noch Lei), und eine halb geduzte Oberflaeche liest sich wie aus zwei Haenden

### T-API-22: Die Hilfe nennt keine Formate, die der Server ablehnt

- … Formatzeilen in seiten.js, genau vier erwartet, eine Sprache nennt andere Formate oder gar keine
- die Hilfe nennt …, der Server weist sie ab, und der Anwender sucht den Fehler bei sich
- die Hilfe verschweigt den Leseweg «…» ganz
- Hilfe … nennt nicht: …
- die Sprachfassungen nennen verschiedene Formate: …

### T-API-23: Nach Updates suchen: eine feste Adresse, nur die Nummer, nur auf POST

- neuere Fassung nicht erkannt: … …
- die Antwort reicht eine Adresse von GitHub weiter
- gleiche Fassung gilt als neuer: …
- eine AELTERE Fassung gilt als neuer
- ohne Netz kein 503 mit Schluessel: …
- unlesbare Antwort … nicht abgewiesen: …
- gefragt wurde nicht die feste Adresse: …
- feste Adresse unerwartet: …
- GET /api/neueste antwortet …, gefragt: …
- adressen.json: Eintrag «neueste» fehlt oder zeigt woanders hin: …
- die CSP oeffnet GitHub fuer das Fenster: …

### T-API-24: Jeder Endpunkt des Servers steht im Vertrag

- nicht in API_OBERFLAECHE.md: …

### T-API-25: MASCHERA_WIRT=* meldet sich laut, auf allen drei Startwegen

- MASCHERA_WIRT=* warnt nicht
- ein benannter Wirt loest die Warnung aus
- ohne Variable warnt wirt_warnung (dafuer gibt es die andere)
- … gibt die Warnung nicht aus: …
- app/wsgi.py gibt die Warnung nicht aus: …

### T-API-26: Der Name einer hochgeladenen Datei wird nie zum Pfad

- der Dienst legt das Dokument wieder auf die Platte oder nennt es beim Namen des Anwenders
- …: …

### T-API-27: Ohne Dienst wird nicht gespeichert, aber eine alte Datei laedt

- leere Dienstliste gespeichert: …
- falscher Schluessel: …
- eine alte Datei mit leerer Dienstliste verliert beim Laden die Schrift

### T-API-28: Eine Testfassung liegt VOR der gleichnamigen fertigen

- ist_neuer(…, …) ist nicht …
- der Vorabteil geht beim Lesen verloren

### T-API-29: Das GitHub-Abfragelimit heisst nicht «nicht erreichbar»

- HTTP … (Rest …): … … statt …

### T-API-30: Jedes Feld einer echten Antwort steht im Vertrag

- 07_api.md: Abschnitt … fehlt
- …: keine Objektantwort
- …: Feld `…` steht nicht im Vertrag

### T-API-31: Gegenpruefung 27.11.2026: fremde Seiten, falsche Typen, Herkunft

- /api/neueste mit …: …
- /api/anonymisieren mit …: …
- /api/vorlieben mit …: …
- eine fremde Seite loest die Abfrage bei GitHub aus
- eigene Seite … abgewiesen: …
- GET von fremder Seite abgewiesen: das Lesen schuetzt CORS
- … …: …
- Fehlermeldung verraet den Pfad: …
- AHV: …
- Telefon: …
- eigene Regel: …

### T-API-32: Jeder schreibende Endpunkt ueberlebt falsche Typen (kein 500)

- zu wenige schreibende Endpunkte gefunden: …
- … … …: …
- … … …: … ohne Schluessel

### T-API-33: `auch_bspd` als Text: «false» ist nein, auch bei den Vorlieben

- kein besonders schuetzenswertes Tag im Pack
- auch_bspd=… gilt als ja: …
- Vorlieben zuruecksetzen: …

### T-API-34: Gespeicherte, bestaetigte Klartext-Tags blockieren das Maskieren nicht

- bestaetigt speichern: …
- Maskieren mit gespeicherter Vorliebe: … …
- mitgeschicktes ohne ohne Bestaetigung: …

### T-API-35: Leere Mail mit eigenem Grund; kaputte Einstellungsdateien

- leere Mail: … …
- … liegt nicht im Temporaerordner
- … mit [] in der Datei: …
- …: kaputte Datei nicht gemeldet
- Maskieren mit [] in …: …
- …: heile oder fehlende Datei als kaputt gemeldet

### T-API-36: Gegenpruefung 28.11.2026: kaputter Origin, ohne-Typen, kurze Pfade, Einstellungen, Regeldatei

- kaputter Origin: …
- ohne=…: …
- … nennt den Heimordner
- …: … …
- YAML-Verweise: … …
- GET /api/regeln mit falschem Feldtyp: 500
- Maskieren mit falschem Feldtyp in der Regeldatei: 500

### T-API-37: Gegenpruefung 28.11.2026 (mittel): Ziffern, Kopfzeilen, Regeldatei, Cache, Schalter

- …: …
- Regeldatei nicht UTF-8: …
- kein eigener Grund: …
- YAML-Text in der Antwort: …
- Grund: …
- … ohne no-store
- auch_bspd=… gilt als ja: …
- auch_bspd='oui' gilt nicht: …

### T-API-38: Gesamtanalyse 1.12.2026: eine Datei je Anfrage, ehrlicher Hinweis ohne Woerterbuch

- …: zwei Dateien nicht abgewiesen: … …
- …: zwei Dateien unter einem Feld nicht abgewiesen: …
- eine Datei abgewiesen: …
- Hinweis verspricht Anonymisierung: …
- Uebertriebene Zusage steht noch da: …
- Impressum nennt … nicht in allen Sprachen
- Origin in Grossbuchstaben als fremd abgewiesen: …
- fremder Origin nicht abgewiesen: …
- paket unbekannt: …
- system zu genau oder mit Pfad: …
- rechnet ohne Modell: …
- serve.py reicht das Rechenwerk nicht weiter
- straffen: …
- ein Text ohne Leerzeilen wurde veraendert
- ein Absatz wurde angetastet
- Leerzeilen nicht zusammengefasst: …
- Spanne zeigt nicht in den gestrafften Text: …
- Lesen strafft nicht: …

### T-API-39: Einstellungen nur fuer den Anwender lesbar (Ge16)

- …: nicht geschrieben, Rechte nicht pruefbar
- …: Rechte … statt 0o600
- eigener Ordner … statt 0o700
- eine schon vorhandene offene Datei blieb offen
- Inhalt falsch oder Ersatzdatei liegen geblieben
- ein gescheiterter Schreibvorgang hat die alte Datei verdorben
- nach dem Fehler liegt eine Ersatzdatei herum
- ein fremder Ordner wurde umgestellt

### T-API-40: Im Fenster gehoert die Schnittstelle der eigenen Oberflaeche (Qwen G8)

- … … ohne Schluessel: …
- ein falscher Schluessel kam durch
- der richtige Schluessel in der Kopfzeile wurde abgewiesen
- die Oberflaeche selbst braucht keinen Schluessel
- ein falscher Schluessel in der Adresse setzte ein Cookie
- nach dem Schluessel keine Umleitung ohne ihn: … …
- Cookie ohne HttpOnly oder SameSite=Strict: …
- mit dem Cookie wird die Schnittstelle weiter abgewiesen
- mit dem Cookie wird POST abgewiesen
- ohne Schluessel gebaut wird trotzdem verlangt
- das Einmal-Token enthaelt den Schluessel
- Einmal-Token setzte kein Cookie: … …
- ein Einmal-Token galt zweimal
- ein erfundenes Einmal-Token setzte ein Cookie
- ein abgelaufenes Einmal-Token setzte ein Cookie
- fenster.py gibt dem Browser wieder den Schluessel statt eines Einmal-Tokens

### T-API-41: Die letzten technischen Fehler, ohne Text, nur lokal (Gemini Ge24)

- nicht genau die letzten fuenf Fehler: …
- ein Ereignis traegt mehr als Zeit, Schluessel und Art: …
- der Lesefehler fehlt in den Ereignissen: …
- ein Ereignis nennt Dateiname oder Pfad: …
- unter fremdem Namen sichtbar: …

### T-API-42: Antworten haben die Schluessel ihrer Form (app/antwortformen.py)

- …: keine Antwort zum Vergleichen
- …: Schluessel weichen ab, zu viel …, fehlt …

### T-API-43: Ein hochgeladenes Dokument beruehrt die Platte nicht (O8-G5)

- …: … …
- … (… Bytes): temporaere Datei angelegt: …
- PUT /api/regeln prueft die Regeln wieder ueber eine temporaere Datei

### T-API-44: Jeder Benutzer hat eigene Einstellungen (MASCHERA_BENUTZER_KOPF, seit 2.9.0)

- … ohne Benutzer: …, nicht abgelehnt
- ungueltiger Benutzer …: …
- Anna speichert Vorlage: …
- Bert sieht Annas Vorlage
- Annas Klartext-Vorliebe gilt auch fuer Bert
- Annas Regel gilt auch fuer Bert
- Anna sieht ihre eigene Vorlage nicht
- Gross- und Kleinschreibung trennt dieselbe Person
- Annas Klartext-Vorliebe wirkt beim Maskieren nicht
- Annas Klartext-Vorliebe wirkt bei Bert
- Annas Vorlagen nicht in ihrem Ordner
- eine Vorlage liegt im gemeinsamen Ordner
- Sammelordner der Benutzer fuer andere Konten lesbar
- Pfadtrick im Benutzernamen: …
- UTF-8-Name … abgewiesen: …
- «mirković» und «mirkovic» teilen sich einen Ordner
- «mirković» findet die eigene Vorlage nicht
- Latin-1-Name falsch gelesen
- «nicolà» und «nicolÃ» teilen sich einen Ordner
- Kelvin-«Kurt» teilt sich den Ordner von «kurt»
- HEALTHCHECK im Dockerfile nicht gefunden
- Gesundheitspruefung mit Benutzerkopf scheitert: …
- fester Regelpfad mit Benutzern gestartet: …
- Abbruch ohne Grund: …
- ohne MASCHERA_BENUTZER_KOPF nicht wie vorher: …

### T-API-45: Zentrale Vorgaben der IT (MASCHERA_VORGABEN, seit 2.9.0)

- /api/zustand nennt die Vorgaben nicht: …
- Update-Suche trotz Vorgabe: …, gefragt …
- Pflicht-Tag als Vorliebe gespeichert: …
- Pflicht-Tag als `ohne` angenommen: …
- alte Vorliebe fuer einen Pflicht-Tag wird als gesetzt gemeldet
- Pflicht-Tag blieb aus alter Vorliebe Klartext: …
- Hinweis nennt einen Pflicht-Tag als Klartext: …
- zentrale Regel greift nicht (regeln=…)
- eigene Regel mit Kennung der IT angenommen: …
- eigene Regel mit Platzhalter der IT angenommen: …
- eigene Regel mit gleicher Kennung hebt die zentrale auf
- GET /api/regeln nennt die Regeln der IT nicht: …
- gespeicherte Kollision still uebergangen: …
- Editor zeigt die Kollision nicht: …
- Editor nennt bei der Kollision die Regeln der IT nicht: …
- Dienste der IT nicht gemeldet: …
- eigene Dienste trotz Vorgabe: …, …
- feste Dienste in die eigenen Einstellungen geschrieben: …
- fehlerhafte Vorgabe gestartet: …
- …: Abbruch mit …
- unlesbarer Vorgabenordner gestartet
- unlesbarer Ordner: Abbruch mit …
- unlesbarer Ordner: roher …
- eigener Ordner hebt die Vorgabe am Systemort auf: …
- MASCHERA_VORGABEN ohne Ordner gestartet
- ohne Ordner: falscher Abbruch
- ohne Vorgaben gilt etwas als vorgegeben

### T-API-46: Die Referenzbriefe der Pakete stimmen mit diesem Stand (tests/referenz_mac)

- Referenzbrief … weicht ab (tools/paket/referenz_pruefen.py --anlegen): soll … ist …

### T-API-47: Kein Text in der Konsole, auch nicht bei einem Fehler (seit 2.10.0)

- Lesen mit Ausnahme: …
- Rueckwandeln mit Ausnahme: …, …
- /v1/unmask mit Ausnahme: …
- die Konsole nennt die Art des Fehlers nicht mehr
- Text der Ausnahme in der Konsole: …
- Flask schreibt einen ganzen Fehlerbericht in die Konsole
- Text der Ausnahme in der Antwort
- fehlerart erkennt ValueError nicht
- fehlerart: MemoryError
- fehlerart gibt Text weiter: …

### T-API-48: Eigene Regeln ein und aus, ohne sie zu loeschen; Beispiel ohne Datei (seit 2.10.0)

- ohne Datei: beispiel/an …/…
- die zwei Beispiele stehen nicht im Feld
- Beispiel ohne Datei angewendet: …
- Einschalten: …
- eingeschaltet nicht angewendet: …
- Ausschalten: …
- Datei nach dem Ausschalten
- ausgeschaltet trotzdem angewendet: …
- GET nach dem Ausschalten: …
- `an: "nein"` angenommen
- `active: nein` in der Datei angenommen

### T-API-49: Word direkt maskieren: ein Lauf, ein Woerterbuch, Koerper wie beim Lesen

- Word direkt: … …
- Koerper weicht vom gelesenen Text ab: … / …
- Name nicht im Woerterbuch oder nicht im Text: …
- /api/dokument: … …
- … steht noch in der Word-Datei
- die Kopfzeile hat nicht denselben Platzhalter
- der Platzhalter steht nicht schwarz im ersten, fetten Lauf
- die Datei folgt den Aenderungen von Hand nicht
- ein Woerterbuch, das keines ist, wurde angenommen
- Text als Word angenommen: …

### T-API-50: PDF direkt schwaerzen: Wert aus dem Inhalt entfernt, nicht nur verdeckt

- E-Mail oder AHV nicht im Woerterbuch: …
- /api/dokument PDF: … …
- … steht noch in einem Strom der PDF-Datei
- Lesezeichen, Angaben, Anhang, Notiz oder Link noch da
- Platzhalter nicht auf beiden Seiten: …
- Nachbartext beschaedigt: …
- das PDF folgt den Aenderungen von Hand nicht: …
- ZIP als Dokument angenommen: …

### T-API-51: Gescannte Seite: Texterkennung beim Lesen, Balken im Bild beim Schwaerzen

- Sprachdaten der Texterkennung fehlen oder sind veraendert
- Scan nicht erkannt: …
- Hinweis auf die Texterkennung fehlt: …
- Scan nicht geschwaerzt: … …
- … steht noch in der Datei (Textebene?)
- … steht noch in den Bildpunkten: …
- … ist im geschwaerzten Bild noch lesbar: …
- Nachbartext oder Platzhalter fehlt: …
- digitale Seite falsch geschwaerzt: …
- eine Stelle mit falschem Wert wurde geschwaerzt
- falscher Abbruch: …
- ohne Sprachdaten wurde ein Scan geschwaerzt
- ohne Sprachdaten falscher Abbruch: …

### T-API-52: Bilder in Word: Text erkannt, im Bild geschwaerzt, Bild ohne Wert unberuehrt

- AHV aus dem Bild nicht im Woerterbuch: … …
- der Bildtext steht im Koerper statt dahinter
- das Bild ohne Text wird nicht gemeldet: …
- /api/dokument mit Bild: … …
- das Bild mit Wert ist unveraendert oder kein PNG mehr
- das geschwaerzte Bild hat eine andere Groesse
- AHV im Bild noch lesbar oder Nachbartext weg: …
- ein Bild ohne Wert wurde veraendert

### T-API-53: Bild auf einer Textseite im PDF: gelesen, gemeldet, im Bild geschwaerzt

- Bildtext nicht hinter dem Seitentext: …
- Hinweis auf gelesene Bilder fehlt: …
- Bild auf Textseite nicht geschwaerzt: … …
- … im Bild noch lesbar: … / …
- Seitentext oder Nachbarwort im Bild beschaedigt: … / …

### T-API-54: Bilddateien: gelesen, im Bild geschwaerzt, als Bild zurueck (FA-080)

- … nicht gelesen: … …
- …: Hinweis bild_erkannt fehlt: …
- … nicht geschwaerzt: … … …
- …: Groesse …x… statt …x…
- …: … im Bild noch lesbar: …
- …: Nachbarwort beschaedigt: …
- …: Angaben der Datei kommen mit
- Bild ohne Text nicht als leerer Befund gemeldet: … …
- TIFF mit zwei Seiten: … …
- TIFF nicht als PDF zurueck: … … …
- TIFF: … Seiten zurueck
- TIFF Seite …: …
- TIFF mit 16 Bit nicht abgewiesen: … …
- WebP nicht mit bild_format abgewiesen: … …

### T-API-55: PowerPoint, Excel, OpenDocument maskiert als Datei (FA-081)

- PowerPoint nicht maskiert: … …
- Folie nicht maskiert: …
- … nicht maskiert: … …
- …: nicht maskiert: …

### T-API-56: Ohne Tags: Word mit Block, PDF mit leerem Balken, `tags` nur 0 oder 1

- Word ohne Tags: … …
- Word: Platzhalter lesbar: …
- Word: kein schwarzer Block auf Schwarz
- Word: ein Wert steht noch in der Datei
- PDF ohne Tags: …
- PDF ohne Tags: Platzhalter oder Wert im Text: …
- PDF mit Tags: kein Platzhalter im Balken
- `tags=ja` angenommen: …

### T-API-57: Gegenpruefung 12.12.2026: Nebenstellen in Word, PDF gedreht, umbrochen, am Rand

- Word mit Nebenstellen: … …
- Word: Wert in …
- Word: Inhaltssteuerelement nicht ersetzt
- PDF senkrecht: Rest des Werts stehen geblieben: …
- PDF: Name ueber den Zeilenumbruch stehen geblieben: …
- PDF: Text ausserhalb der Seite steht noch in der Datei: …

### T-API-58: Der Name der Datei, die zurueckgeht: wie die abgelegte, mit Endung (seit 3.0.0)

- /api/dokument …: …
- mit Tags: …
- geschwaerzt: …

### T-API-59: Fehler melden nur auf der Teststufe mit Meldefach (seit 3.0.0-test.24)

- ohne Meldefach: …
- zustand meldet ein Formular ohne Meldefach
- eine Release-Fassung nimmt Meldungen an
- Teststufe mit Fach nimmt nichts an
- zustand: `teststufe` ohne Testumgebung folgt nicht der Fassung
- Testumgebung mit Release: Melden ist aus
- Testumgebung: zustand meldet Teststufe oder Meldefach nicht
- MASCHERA_TESTSTUFE=0 macht eine Teststufe
- Release-Fassung: /api/meldung ist nicht 404
- Nichtbild: … …
- nach Abweisung liegt etwas im Fach
- leere Meldung: …
- kaputtes Protokoll: …
- gueltige Meldung: … …
- … Ordner im Fach statt einem
- Inhalt der Meldung: …
- Protokoll ohne Fassung oder Oberflaeche
- der Bildname steht in der Meldung
- Meldung nur mit Dateien: … …
- … neue Ordner statt einem
- Testdateien im Fach: …
- Testdatei veraendert abgelegt
- zu viele Dateien: …
- zu viele Bilder: …

### T-API-60: Bleibt ein Wert stehen, kommt die Datei trotzdem, mit Warnung (seit 3.0.0-test.26)

- Rest haelt die Datei zurueck: … …
- Kopf traegt den Wert: …
- Kopf nennt Platzhalter und Teil nicht: …
- Kopf ohne Rest gesetzt
- direkter Aufruf bricht nicht mehr ab
- falscher Abbruch: …

### T-API-61: PDF: Haftnotiz mit Popup, Fotoangaben und Ebenennamen gehen nicht mit

- nicht geschwaerzt: …
- … steht noch in der Datei
- Rest gemeldet (X-Maschera-Rest)
- das Foto ist kein JPEG mehr
- Ebene: …
- Nachlese blind fuer …

### T-API-62: Bild: die Nachlese sucht jeden Wert des Woerterbuchs, nicht nur die gefundenen

- Wert im Bild, nicht unter den Stellen: Nachlese still
- falscher Abbruch: …
- der Dienst gibt dem Bild das Woerterbuch nicht mit

### T-API-63: Word: Leerzeichen am Rand einer Tabellenzelle (Meldung 21.12.2026)

- Word mit Zellenrand nur als Text: …
- /api/dokument: … …
- Name blieb in der Tabelle
- Rand der Zelle nicht erhalten: …

### T-API-64: PDF: Alternativtexte, Ziele und Programmdaten gehen nicht mit (seit 3.1.0)

- …: die Probe traegt den Namen nicht
- Nachlese blind fuer …
- …: Name noch in der Datei (…)
- …: Rest gemeldet

### T-API-65: Ein halbes Emoji im Text bringt den Dienst nicht zu Fall (seit 3.1.0)

- …: … bei einem halben Emoji
- …: ganzes Emoji verloren

### T-API-66: Jede Anfrage hat ihren eigenen Stand, und Abbrechen beendet sie (seit 3.1.0)

- fremder Stand sichtbar: …
- der Stand bleibt stehen
- eine ungueltige Kennung geht durch
- Abbruch ohne Lauf
- eine abgesagte Anfrage rechnet trotzdem: …
- der Lauf ist unbekannt
- der Leser lief weiter: …
- ein Unterprozess des Lesers lebt noch
- die Rechnung im Dienst laeuft weiter
- nach den Laeufen bleibt etwas im Speicher

### T-API-67: 80 MB: jede Grenze hinter dem Upload traegt sie (seit 3.1.0)

- Uploadgrenze: …
- der Proxy schneidet vor MASCHERA ab
- Zeitgrenze des Lesers passt nicht zwischen Vorgabe und Oberflaeche
- ein Buero-Paket voller Bilder passt nicht
- Bild und XML teilen eine Grenze
- Bilder haben keine Grenze
- PDF: Text …, Bilder …: …
- Bild …: …
- Bild …: erst ausgepackt, dann abgewiesen

### T-API-68: Ein grosses Woerterbuch geht mit der Datei durch (seit 3.5.0)

- Woerterbuch zu klein fuer die Probe
- 25 000 Werte: … …

### T-API-69: Ein PDF mit Passwort laesst sich oeffnen (seit 3.5.0)

- …: …
- …: nach dem Oeffnen nicht lesbar: …
- …: nicht geschwaerzt
- falsches Passwort: … …
- Word nimmt ein Passwort an
- Unsinn als PDF
- Passwort in der Befehlszeile: …

### T-API-70: Eine bearbeitete Datei zurueckwandeln (seit 3.5.0)

- … …
- Kopf: …
- Name: …
- …: … …

### T-API-71: Textdateien maskiert im eigenen Format, Word ganz gelesen (seit 3.5.0)

- …: … …
- …: …
- Bild als HTML: …
- ganz: …
- kaputtes Word: anderer Grund

## `tests/test_app.py`

Auslieferung der Oberflaeche, C1.

### T-APP-1: Die Seite kommt an

- / antwortet …
- falscher Typ: …
- Titel fehlt

### T-APP-2: Umlaute kommen als UTF-8 an

- kein charset=utf-8 im Content-Type
- keine Sonderzeichen in der Seite, nichts geprueft
- Mojibake in der Seite, Kodierung stimmt nicht

### T-APP-3: Die Endpunkte sind daneben weiter erreichbar

- … antwortet …
- Dienstname fehlt
- ohne_modell nicht gemeldet

### T-APP-4: `/api/senden` bleibt 404, auch mit Oberflaeche

- … /api/senden antwortet … statt 404
- … /api/gibtesnicht antwortet … statt 404

### T-APP-5: Unbekannte Datei gibt 404, kein Ausbruch aus dem Ordner

- fehlende Datei nicht 404
- … liefert eine Datei ausserhalb von static/

### T-APP-6: Nichts wird von aussen nachgeladen

- …:… laedt von aussen: …
- keine Oberflaechendateien gefunden
- … Stellen sind als «nach-aussen-erlaubt» markiert, erlaubt ist genau eine (die Portpruefung)

### T-APP-7: Keine Kette im Browser

- … enthaelt …, die Attrappe des Entwurfs

### T-APP-8: `serve.py` laeuft weiter ohne Oberflaeche

- Kern antwortet nicht
- der nackte Kern liefert eine Oberflaeche aus

### T-APP-9: Die Schriften werden ausgeliefert

- keine Schriftdateien gefunden
- /schriften/… -> …
- /maschera.css -> …
- falscher Typ fuer CSS: …
- …: andere Datei als in HERKUNFT.md

### T-APP-10: Die Oberflaechenlogik wird ausgeliefert

- /js/… -> …
- falscher Typ: …
- ein fremder Eintrag fuer .js gewinnt: ……
- ruft /api/anonymisieren nicht auf
- die Oberflaeche benutzt innerHTML
- die Oberflaeche benutzt outerHTML
- die Oberflaeche benutzt insertAdjacentHTML

### T-APP-11: Maskieren laeuft ueber die Kette, nicht im Browser

- /api/anonymisieren -> …
- AHV-Nummer nicht maskiert
- AHVN13 fehlt, gefunden: …
- IBAN fehlt, gefunden: …

### T-APP-12: Jeder Platzhalter passt auf das Muster der Oberflaeche

- … Platzhalter im Text, … Spannen
- Platzhalter passt nicht aufs Muster: …
- app/static/js/ kennt das Platzhaltermuster nicht

### T-APP-13: Woerterbuch und Kennzahlen kommen mit

- kein Woerterbuch
- Woerterbuch leer
- Woerterbucheintrag … steht nicht im Original
- Zeichenzahl … statt …

### T-APP-14: Jede Kennung, die das JS anspricht, steht im HTML

- JS spricht an, HTML hat nicht: …

### T-APP-15: Logo und Startbildschirm werden ausgeliefert

- /maske.svg -> …
- /maske.svg kommt nicht als SVG
- … zeigt nicht auf maske.svg
- Kopfzeile zeigt nicht auf maske.svg
- … liegt noch in app/static/
- kein Startbildschirm im HTML
- es gibt wieder eine Prozentzahl beim Laden

### T-APP-16: Die Oberflaeche sagt, wo die Grenze verlaeuft

- … LOKAL-Plaketten, seit 2.1 keine
- kein Lokalzeiger im Kopf
- … ONLINE-Plaketten, sie sind zum Sendeknopf gewandert
- Spalte 3 ist nicht abgesetzt
- der Sendeknopf sagt im Tooltip nicht, dass der Text das Geraet verlaesst
- … Sprachen mit ONLINE-Hinweis statt 4
- der Hinweis nennt den Dienst nicht oder an mehr als einer Stelle

### T-APP-17: Beim Schliessen wird vor Datenverlust gewarnt

- keine Warnung beim Schliessen
- keine Rueckfrage vor «Neu» und «Beispiel»

### T-APP-18: Einseitenanwendung: keine feste Hoehe im Raster

- … setzt min-height: …px, das schiebt den Inhalt aus dem Fenster
- … hat kein min-height: 0
- die Seite selbst darf nicht rollen

### T-APP-19: Nach aussen heisst es MASKIERUNG

- …: die Zeile mit … fehlt
- …: «Maskierung» fehlt in: …
- …: dort steht noch «Pseudonymisierung»
- dist/AppDir/maschera.desktop traegt noch das alte Wort, die AppImage ist aelter als die Quelle
- appimage_bauen.fish schreibt keine `X-AppImage-Version` in den Eintrag, Gearlever zeigt dann keine Fassung an
- die Fassung steht im Bauskript als feste Zeichenkette statt aus `fassung.fish`, siehe test_verpackung.py Punkt 7
- appimage_bauen.fish sieht die geschriebene Fassung nicht nach, ein Tippfehler faende erst der Anwender in Gearlever
- der Startbildschirm kennt nicht genau die vier Bediensprachen
- …: der Startbildschirm fuehrt andere Saetze als de, fehlt …, zuviel …
- …: der Startbildschirm nennt das Werkzeug nicht, …
- der Startbildschirm liefert die Vorlage … unersetzt aus
- der ausgelieferte Startbildschirm (…) nennt das Werkzeug nicht

### T-APP-6B: Das Onboarding traegt gueltiges Skript und alle vier Sprachen

- das Onboarding liefert die Vorlage … unersetzt aus
- die eingebetteten Saetze sind kein gueltiges JSON: …
- das Onboarding traegt … statt vier Sprachen, dann faellt der Schalter auf eine leere Sprache
- das Skript des Onboardings parst nicht: …

### T-APP-20: Das Browsersymbol ist erzeugt, nicht gemalt

- app/static/favicon.ico fehlt, `fish tools/favicon_bauen.fish`
- favicon.ico ist aelter als maske.svg, neu bauen mit `fish tools/favicon_bauen.fish`
- favicon.ico ist kein ICO
- nur … Kantenlaenge(n), fuer die Schreibtischverknuepfung braucht es die grossen
- der SVG-Verweis fehlt
- der ICO-Verweis fehlt
- das ICO steht vor dem SVG, dann nimmt es auch ein Browser, der das SVG koennte
- /favicon.ico kommt nicht
- /adressen.json kommt nicht
- /versionshinweise.json kommt nicht (Burgermenue, seit 2.5)

### T-APP-21: Jede Antwort traegt die Sicherheitskopfzeilen

- …: keine Content-Security-Policy
- …: `X-Content-Type-Options: nosniff` fehlt
- die Policy erlaubt Inline-Code oder eval, dann schuetzt sie nichts
- script-src ist …, erwartet nur 'self'
- object-src ist nicht 'none'
- frame-ancestors ist nicht 'none', die Seite liesse sich einbetten
- connect-src erlaubt den eigenen Dienst nicht
- connect-src erlaubt Ziele ausserhalb der Maschine: …
- die Portpruefung auf 127.0.0.1 waere gesperrt
- Inline-Stil im HTML, `style-src 'self'` sperrt ihn still
- ein <style>-Block im HTML
- ein Inline-Skript im HTML
- ein on…=-Attribut im HTML
- ein CSS-Selektor haengt am `style`-Attribut, seit der Policy eine Markierung, die still verschwinden kann

### T-APP-22: Knoepfe, Kaesten und Fenster tragen EINE Rundung

- `--radius-…` ist nicht 6px wie die anderen Rundungen
- `…`, eine eigene Rundung neben `--radius-md`

### T-APP-23: Die Maske traegt auf dunklem Grund, in der App und als Symbol

- maske.svg: Flaeche oder Rand tragen ihre Klasse nicht mehr
- maske.svg folgt dem dunklen System nicht
- maske.svg kennt … nicht
- maske.svg: die Ziele #hell/#dunkel fehlen
- die Kopfzeile folgt der Wahl «…» nicht
- die Bilder der Maske folgen der Farbwahl nicht
- das Symbol ist nicht quadratisch
- das Symbol hat keinen Platz fuer den Rand
- das Symbol hat keinen hellen Aussenrand
- … zeichnet das Symbol nicht ueber core/symbol.py
- fenster.py: Ablagefach oder Fenster zeichnen die rohe Maske

### T-APP-24: Der WSGI-Einstieg verhaelt sich, wie er sagt (Gesamtanalyse G17)

- wsgi ohne Modellangabe lief an: rc=…
- wsgi mit unbekanntem Pack lief an: rc=…
- wsgi ohne Modell antwortet nicht wie erwartet: rc=… … …

### T-APP-25: app/ ist ein Paket, ohne Suchpfad-Eingriffe

- app/__init__.py fehlt
- app/…:…: «…» ohne Paketnamen, richtig: from app import …
- app/…: Suchpfad-Eingriff «…», erlaubt ist nur der Stamm unter `if not __package__:`
- app/…: mehr als ein Startzweig

### T-APP-26: Die Systemskizze der Hilfe stammt aus ihrem Bauer

- skizze/… weicht ab: python3 tools/systemskizze.py
- /skizze/… kommt nicht
- … laesst sich nicht anhalten
- in app/static/skizze/ liegt eine fremde Datei

### T-APP-27: core/ laedt sich nicht im Kreis (seit 3.1.0)

- Ladekreis: die Pruefung sieht kaum Importe
- Ladekreis in core/: …

## `tests/test_bedienung.py`

Mit der Maus und fuer Vorleseprogramme (seit 3.5.0), in einem echten Browser.

### T-BEDIENUNG-1: Mit der Maus: Datei hineinziehen, Rechtsklick korrigiert (seit 3.5.0)

- …: «…» steht nicht in 02
- …: das Menue ragt hinaus: …
- …: nachmaskieren: …
- …: die leere Suche sagt nichts
- …: die Rubrik klappt nicht
- …: Typ wechseln: …
- …: entfernen: …
- …: das Menue bleibt offen

### T-BEDIENUNG-2: Fuer Vorleseprogramme und schwache Augen: Namen, Alternativtexte, Kontrast (seit 3.5.0)

- … …, …: …
- nur … Texte gemessen

### T-BEDIENUNG-3: Das Vokabular mit Passwort sichern und wieder oeffnen (seit 3.5.0)

- …: das Passwort steht lesbar da
- Dateiname: …
- die Datei verraet etwas ueber den Inhalt
- kaputte Vokabulardatei: …
- ohne Passwort fehlt der Klartext
- nach dem Abbrechen steht noch eine Frage da
- eine veraenderte Datei wurde eingelesen
- …: nicht abgewiesen

### T-BEDIENUNG-4: Ueberschriften und der Sprung zum Text, ohne Maus (seit 3.5.0)

- Ueberschriften der Hauptansicht: …
- der Sprunglink steht dauernd da
- der Zeiger steht beim Oeffnen nicht im Textfeld
- der Sprunglink erscheint nicht
- der Sprunglink fuehrt nicht ins Textfeld

## `tests/test_befunde.py`

Zwei gemessene Befunde: Gesetzesdatum und die `&`-Spanne.

### T-BEFUNDE-1: Gesetzesdaten: Stufe 2 schweigt, TEILWEISE behoben

- Gesetzesdatum maskiert: … in …

### T-BEFUNDE-2: Echte Daten werden maskiert, hier waere ein Ausfall ein LECK

- LECK, … nicht gefunden in …

### T-BEFUNDE-3: Beides im selben Text

- erwartet zwei echte Daten, gefunden …

### T-BEFUNDE-4: `&` bricht die Firmenspanne nicht mehr

- … nicht gefunden, sondern …

### T-BEFUNDE-5: Das Muster greift nicht ueber den Namen hinaus

- greift ueber den Namen hinaus: … in …

### T-BEFUNDE-6: Firmen OHNE Bindeglied haengen weiter am Modell

- unerwartet doch von Stufe 2 gefunden: …, dann gehoert der Kommentar in patterns.yaml korrigiert

### T-BEFUNDE-7: Ein Tag OHNE Schwelle bricht die Vertrauensliste nicht

- kein einziges Tag ohne Schwelle, dann misst diese Pruefung nichts mehr und die Begruendung oben ist veraltet
- Vertrauensliste bricht bei …: …

## `tests/test_browser.py`

Die Oberflaeche in einem echten Browser (seit 2.7.0, Gesamtanalyse G17).

### T-BROWSER-1: Die Seite laedt ohne Fehler, alle Teile sind da

- nur … Skripte geladen: …
- Konsole meldet: …

### T-BROWSER-2: Was `hidden` traegt, ist wirklich unsichtbar

- beim Start sichtbar trotz hidden: …
- im Einstellungsdialog sichtbar trotz hidden: …

### T-BROWSER-3: Die Tabulatortaste bleibt im offenen Dialog (G9)

- Fokus verliess den Dialog: …
- mit Shift+Tab verliess der Fokus den Dialog

### T-BROWSER-4: Mit der Tastatur traegt jedes Element im Dialog einen Rahmen

- kein sichtbarer Fokusrahmen an …
- kein Adressfeld erreicht, die Probe prueft nichts
- nach dem Schliessen sichtbar trotz hidden: …

### T-BROWSER-5: Beispiel maskieren, auch ohne Modell bleibt keine Pruefziffer offen

- keine Pruefsummen-Platzhalter im Ergebnis: …
- eine AHV-Nummer steht im Klartext
- Konsole nach dem Maskieren: …

### T-BROWSER-6: Auf dem Handy rollt nichts seitwaerts

- …: …
- auf dem Handy sichtbar trotz hidden: …

### T-BROWSER-7: Vier Sprachen und dunkel: nichts rollt seitwaerts, nichts Verstecktes zeigt sich

- …, dunkel: …
- …, dunkel: sichtbar trotz hidden: …
- dunkel gewuenscht, Hintergrund ist …
- Konsole nach dem Sprachwechsel: …

### T-BROWSER-8: Lage am Bildschirm: Einpflegen rechts, Sendehinweis ganz lesbar

- «Vokabular einpflegen» steht nicht rechts: …
- Zeichen und Wort nicht 8 px auseinander: …
- …, …: Sendeknopf ohne Hinweis im Tooltip: …

### T-BROWSER-9: Erster Start in der Sprache des Geraets, Kopf lesbar, Punkte gross genug (seit 3.1.0)

- …: die Oberflaeche beginnt in «…»
- …: Kontrast … unter 4.5
- Punkte im Willkommen zu klein: …

### T-BROWSER-10: Nach dem Neuladen gilt, was gespeichert ist (seit 3.1.0)

- der erste Start folgt nicht dem Geraet
- die gewaehlte Sprache ist nach dem Neuladen weg
- die lesbaren Typen sind nach dem Neuladen nicht geladen
- nach dem Neuladen fehlt, dass Firmen lesbar bleiben

### T-BROWSER-11: Zwei Anwender zugleich, einer bricht ab (seit 3.1.0)

- der Scan war schon fertig, die Probe misst nichts
- der Server liest nach «Abbrechen» weiter
- gemeinsame Kennungen: …

### T-BROWSER-12: «Rückgängig» steht dort, wo entfernt wurde (seit 3.1.0)

- …: erreichbar sind …
- …: der Eintrag kam nicht zurueck

### T-BROWSER-13: Handy: wischen, Tabelle ohne Worttrennung, Meldeformular, Video sofort abgewiesen (seit 3.5.0)

- …: Seiten nach dem Wischen …
- …: die Tabelle ist breiter als ihr Feld
- …: getrenntes Wort in …
- …: Umbruch nicht nach dem Komma: …
- …: Meldeformular passt nicht auf den Schirm: …
- …: Meldung …
- die Datei ging trotzdem an den Server
- alt.doc: kein Ausweg genannt: …

### T-BROWSER-14: Handy: Passwortfrage fuer ein PDF, fett ist der ganze erste Satz (seit 3.5.0)

- …: fett ist nur …
- …: … px Leere unter dem Feld
- …: kein Fokus im verdeckten Feld
- …: das Passwort bleibt im Feld liegen

### T-BROWSER-15: Mit der Tastatur in jeden Dialog und zurueck (seit 3.5.0)

- nur … Punkte im Menue
- …: der Fokus steht nicht im Dialog
- …: Tab verlaesst den Dialog
- …: nach Escape offen: …
- …: der Fokus steht danach auf … statt …

### T-BROWSER-16: Eine bearbeitete Datei kommt mit den echten Werten zurueck (seit 3.5.0)

- … …: Knopf …
- … …: der Fuss von 04 laeuft … px ueber
- … …: …

### T-BROWSER-17: WebP wird im Browser zu PNG, mehrere Dateien werden ein Text (seit 3.5.0)

- …
- drei Dateien: …

### T-BROWSER-18: Sehr schmale Handys: nichts ragt hinaus, in vier Sprachen (seit 3.5.0)

- … …: …
- … …: der Schritt 2 endet bei …

### T-BROWSER-19: Fuenf Formate zusammen: maskiert im ZIP und wieder zurueck (seit 3.5.0)

- nicht genau ein Eintrag fuer dieselbe Adresse
- das ZIP ist kaputt
- im ZIP: …
- …: …
- zurueck: …
- HTML oder Text nicht Byte fuer Byte wie vorher

### T-BROWSER-20: PDF, gesperrtes PDF, Bild, Mail und Text in einem ZIP (seit 3.5.0)

- im ZIP: …
- …: …
- die Meldung nennt das gesperrte PDF nicht

### T-BROWSER-21: Langsames Netz: der Balken zeigt das Uebertragen, hin und zurueck (seit 3.5.0)

- Hochladen nicht gezeigt: …
- die Datei kam nicht heil zurueck: …
- Abholen nicht gezeigt: …
- nach dem Uebertragen nicht neu gezeichnet: …
- nach dem Abbruch: …

## `tests/test_bruecke.py`

Die Bruecke im eigenen Fenster gegen das installierte pywebview.

### T-BRUECKE-39: Bruecke im eigenen Fenster ohne new Function (CSP script-src 'self')

- api.js der installierten pywebview baut die Bruecke noch mit new Function
- Ersatz ruft _checkValue/_jsApiCallback nicht mit dem Namen
- einrichten() meldet keinen Erfolg
- eingehaengte load_js_files liefert …
- ohne util meldet einrichten() Erfolg
- fenster.py richtet die Bruecke nicht vor webview.start ein
- CSP erlaubt unsafe-eval
- create_window ohne text_select=True: pywebview sperrt sonst die Textauswahl per Inline-Stil

## `tests/test_ch_checksums.py`

Testsuite für die Prüfsummen (SPEC §5).

### T-CH-CHECKSUMS-1: Bekannte Vektoren

- … … müsste gültig sein
- … … müsste ungültig sein (…)
- kein einziger UID-Körper mit Prüfergebnis 10 gefunden

### T-CH-CHECKSUMS-2: Round-Trip, … Nummern je Typ

- …: … von … generierten Nummern fielen durch
- …: unformatierte Schreibweise fällt durch

### T-CH-CHECKSUMS-3: Mutation: eine Ziffer ändern, … Versuche je Typ

- …: … von … Einzelziffer-Fehlern nicht erkannt

### T-CH-CHECKSUMS-4: Transposition: Nachbarziffern tauschen, … Versuche je Typ

- UID müsste alle Transpositionen erkennen (Modulo 11)
- IBAN müsste alle Transpositionen erkennen (Modulo 97)
- QR-Referenz unter Erwartung: … %
- AHVN13 unter Erwartung: … %

## `tests/test_dist_frisch.py`

Ist `dist/` aelter als der Bauplan, der es erzeugt hat?.

### T-DIST-FRISCH-1: Ist der Bauplan da?

- fehlt: …

### T-DIST-FRISCH-2: Passt der Fingerabdruck zu den Dateien in dist/?

- dist/ wurde nach dem Bauen veraendert: … python3 packs/ch/nomenclatures/build.py --build

### T-DIST-FRISCH-3: Behoerdennamen ohne Ortsnamen

- Ortsnamen in den Behoerdenwerten: … Der Ortsname gehoert in einen eigenen {CITY}-Slot. Sonst erfasst das Muster nur den Teil ohne Ort, und jeder Wert wird zum Teiltreffer.

### T-DIST-FRISCH-4: Vertragen die Werkzeuge, die dist/ durchgehen, den Inhalt?

- Nomenklatur ohne meta/entries: … Traegt eine Datei den Vertrag nicht, gehoert sie nicht nach dist/ oder braucht einen Unterstrich.

## `tests/test_dokumente_buero.py`

Excel, PowerPoint und OpenDocument einlesen (seit 2.10.0, S14).

### T-DOKUMENTE-BUERO-1: Endungen angemeldet, alte Formate und Passwortschutz abgewiesen

- … fehlt in ALLE
- .xls/.ppt in ALLE
- … nicht abgewiesen
- …: falsche Absage …
- …: OLE2 (Passwortschutz) nicht erkannt

### T-DOKUMENTE-BUERO-2: Excel: Zellen an ihrer Stelle, Datum als Datum, Lautschrift weg

- Blattueberschrift fehlt: …
- geteilter Text oder Lauf falsch: …
- Lautschrift (rPh) mitgelesen
- Datum nicht umgewandelt oder Spalte verschoben: …
- eigenes Datumsformat/Zeit: …
- Zahl, Wahrheitswert oder Text im Zahlformat falsch: …
- ISO-Datum oder Formelwert: …
- Zaehlung fehlt: …
- Datumsbasis 1904 nicht beachtet: …
- Strict Open XML nicht gelesen: …

### T-DOKUMENTE-BUERO-3: Excel: Ausgeblendetes mitgelesen, Nebenteile gemeldet

- Ausgeblendetes nicht gelesen: …
- ausgeblendetes Blatt ohne Ueberschrift
- Textfeld auf dem Blatt fehlt: …
- Blatt, Zeile und Spaltenbereich nicht je einmal gezaehlt: …
- gemeldet: …
- nicht als gelesen genannt: …
- Eigenschaften gemeldet, werden aber geleert: …
- Kopf- und Fusszeile nicht gelesen: … …
- Steuercodes nicht entfernt: …
- leere Mappe nicht als leer gemeldet: … …

### T-DOKUMENTE-BUERO-4: PowerPoint: Reihenfolge der Praesentation, Tabellen, Notizen

- Folientext weicht ab: … statt …
- Folien nicht gezaehlt: …
- ausgeblendete Folie nicht gezaehlt: …
- gelesen und trotzdem gemeldet: …
- Master gelesen und trotzdem gemeldet: …
- Hinweis vorlagen_gelesen fehlt: …
- Folienmaster nur mit Platzhaltern gelesen: … …

### T-DOKUMENTE-BUERO-5: OpenDocument Text: Absatz, Leerzeichen, Fussnote, Aenderung, Tabelle

- Text weicht ab: …
- Kopfzeile nicht als gelesen gemeldet: …
- gelesene Kopfzeile noch gemeldet: …
- Nebenstellen: …
- Eigenschaften gemeldet, werden aber geleert: …
- Tabelle nicht gezaehlt: …

### T-DOKUMENTE-BUERO-6: OpenDocument Tabelle und Praesentation, Wiederholungen ohne Ausrollen

- leere Wiederholungen ausgerollt, Absage …
- Tabelle weicht ab: …
- eine Million leerer Zeilen ausgerollt: … s
- ausgeblendetes Blatt und Zeile nicht gezaehlt: …
- Kommentar an der Zelle nicht genannt
- Praesentation weicht ab: …
- ausgeblendete Folie nicht gezaehlt: …

### T-DOKUMENTE-BUERO-7: Grenzen: doppelt, Bombe, DTD, Tiefe, kaputt, leer, verschluesselt

- doppelter Teilname nicht abgewiesen
- Teil ueber der Grenze gelesen
- Summe der Teile ueber der Grenze gelesen
- gefaelschte Groessenangabe nicht abgefangen
- DTD gelesen
- DTD in UTF-16 gelesen
- 1000 Ebenen in einem Absatz gelesen
- 1000 Ebenen Gruppen in einer Folie gelesen
- kaputtes XML ohne eigene Absage
- kein ZIP
- ZIP ohne Mappe nicht abgewiesen
- ZIP ohne Praesentation nicht abgewiesen
- ZIP ohne content.xml nicht abgewiesen
- verschluesseltes ODF nicht erkannt

### T-DOKUMENTE-BUERO-8: Ueber den eigenen Leseprozess, wie im Dienst

- Excel kam nicht durch den Leseprozess: …
- odt: …
- kaputte .pptx ohne Absage
- Absage kam nicht aus dem Leseprozess: …

### T-DOKUMENTE-BUERO-9: Tabellenblaetter mit Kopfzeile: «Bezeichnung: Wert»

- Excel nicht als «Bezeichnung: Wert»: …
- zweispaltiges Formular als Kopfzeile genommen: …
- Zahlenzeile als Kopf: …
- Kopfzeile ohne Daten verschwunden: …
- .ods nicht als «Bezeichnung: Wert»: …
- Tabelle in einem Text umgeformt: …

### T-DOKUMENTE-BUERO-10: Bilder in Excel, PowerPoint, OpenDocument: Text erkannt, Fotos gemeldet

- …: Bildtext fehlt: …
- …: Hinweis bilder_gelesen fehlt: …
- …: das leere Bild nicht als Foto gemeldet: …

### T-DOKUMENTE-BUERO-11: PowerPoint maskiert als Datei, ueber das Woerterbuch (FA-081)

- … steht noch in der Datei
- Platzhalter nicht schwarz im ersten, fetten Lauf: …
- Wortgrenze oder Alternativtext falsch: …
- Firma im Folienmaster nicht ersetzt
- Kommentarautor nicht ersetzt
- Lesetext der neuen Datei: …
- Bild nicht geschwaerzt: …
- die Nachlese laesst eine unmaskierte Datei durch
- falscher Abbruch: …

### T-DOKUMENTE-BUERO-12: Excel maskiert als Datei (FA-081)

- Werte in der Datei: …
- Zahl oder Datum nicht zu Text: …
- Formeln falsch (umbenannt, geteilte weg): …
- Blatt oder Name nicht umbenannt
- Berechnungskette oder Verweis darauf noch da
- Platzhalter nicht im ersten, fetten Lauf
- Autor oder Person nicht ersetzt
- Lesetext: …

### T-DOKUMENTE-BUERO-13: OpenDocument maskiert als Datei (FA-081)

- Werte in der Datei: …
- gemischter Inhalt falsch ersetzt: …
- Zahl nicht zu Text: …
- Blatt oder Formel nicht umbenannt: …
- Kommentarautor ersetzt, Datum der Eigenschaften behalten
- Einstellungen nicht umbenannt
- Vorschau- oder Ersatzbild noch da
- mimetype nicht mehr zuerst
- die Nachlese laesst eine unmaskierte Datei durch
- falscher Abbruch: …

### T-DOKUMENTE-BUERO-14: Umbruch mitten im Wert, alte Formularfelder (VML)

- Lesetext ohne Zelle mit Umbruch oder Formularfeld: …
- Werte in der Datei: …
- Formularfeld falsch maskiert: …
- Zelle mit zwei Absaetzen: …

### T-DOKUMENTE-BUERO-15: Ohne Tags: echt geschwaerzt, fester Block, schwarz auf Schwarz

- der Schalter steht nach `ohne_tags` nicht wieder auf Tags
- der Schalter gilt auch fuer einen fremden Auftrag
- …: Platzhalter lesbar: …
- …: kein Block in der Datei
- …: Werte in der Datei: …
- PowerPoint: der Block ist nicht schwarz auf Schwarz
- OpenDocument: die Vorlage ist nicht schwarz auf Schwarz
- Excel: das Blatt traegt nicht den Block als Namen

### T-DOKUMENTE-BUERO-16: Werte in Nebenstellen: Attribute, Vorlage, Benutzerfeld; Nachlese unabhaengig

- PowerPoint: Wert in Nebenstelle: …
- PowerPoint: Folienname nicht ersetzt oder Programmversion verloren
- OpenDocument: …
- OpenDocument: Datum zerstoert (Wert «12» in einem Attribut ersetzt)
- Nachlese sieht einen Wert in einem unbekannten Attribut nicht
- Nachlese ohne Platzhalter und Teil: …
- Nachlese traegt den Wert: …
- Nachlese meldet zwei getrennte Elemente als einen Wert
- Nachlese sieht einen Wert ueber zwei Laeufe nicht
- Nachlese weist ein Datum in den Eigenschaften wegen einer Hausnummer ab

### T-DOKUMENTE-BUERO-17: Bilder ohne Treffer: ohne EXIF, Text und Kommentar, Bildpunkte gleich

- …: Angaben nicht entfernt oder Bild veraendert
- kaputtes JPEG nicht unveraendert zurueck
- PowerPoint: Bildangaben in der maskierten Datei
- OpenDocument: Bildangaben in der maskierten Datei
- Word: Bildangaben in der maskierten Datei

### T-DOKUMENTE-BUERO-18: Eigenschaften bleiben gueltig: Zahlen, Ja/Nein und Daten nie leer

- app.xml: … leer oder fehlt
- app.xml: Zahl in HeadingPairs leer
- core.xml: lastPrinted leer
- custom.xml: Zahl, Ja/Nein oder Datum nicht neutral: …
- Eigenschaften tragen noch einen Wert
- meta.xml: typisierte Eigenschaft leer: …

### T-DOKUMENTE-BUERO-19: Master, Kopf- und Fusszeilen: gelesen, also auch in der Datei ersetzt

- nicht gelesen: … …
- PowerPoint-Master nicht ersetzt: …
- Excel-Kopfzeile nicht ersetzt oder Codes verloren: …

### T-DOKUMENTE-BUERO-20: Vorlagen: gelesen wie ihr Format, maskiert als Vorlage

- … wird nicht gelesen
- Vorlage nicht gelesen: …
- Vorlage nicht maskiert oder Teile veraendert

### T-DOKUMENTE-BUERO-21: Logo als SVG mit PNG daneben: das geschwaerzte PNG wird gezeigt

- SVG neben dem geschwaerzten Bild noch verknuepft: …
- das SVG neben dem geschwaerzten Bild nicht geleert, oder das andere veraendert

### T-DOKUMENTE-BUERO-22: Excel-Kopfzeile mit Farbcode; Text in einem SVG wird ersetzt und nachgelesen

- Farbcode im Lesetext: …
- Kopfzeile mit … nicht ersetzt: …
- Wert im SVG nicht ersetzt oder Pfad veraendert: …
- ersetzter Wert trotzdem gemeldet: …
- verteilter Wert im SVG nicht gemeldet: …

### T-DOKUMENTE-BUERO-23: Kommentare, Links mit %20, lange Nummern in Attributen, Formeln in Gueltigkeit

- PowerPoint: Kommentar, Link oder Nummer: …
- Link nicht sauber wieder verschluesselt: …
- Grenze fuer kurze Zahlen verschoben
- Excel: Name in Gueltigkeit oder bedingter Formatierung: …
- Word: Vorlage: …
- Nachlese sieht einen Wert im Kommentar nicht
- Nachlese sieht einen Wert mit %20 nicht
- Nachlese sieht eine AHV-Nummer am Stueck nicht

### T-DOKUMENTE-BUERO-24: Excel: Lautschrift (rPh) haengt sich nicht an den Zellentext (Meldung 21.12.2026)

- Excel: Name blieb ueber die Lautschrift stehen
- Excel: Zelle nicht ersetzt oder Lautschrift noch da

### T-DOKUMENTE-BUERO-25: Dokumenteigenschaften: kein Hinweis, weil die Datei sie leert (Meldung 21.12.2026)

- …: Name aus den Eigenschaften blieb in …

### T-DOKUMENTE-BUERO-26: Namen als Kennung, weiche Trennzeichen, Seriendruck, unbekannte Teile (seit 3.1.0)

- Word: Name blieb in …
- Word: das weiche Trennzeichen blieb neben dem Platzhalter
- Word: ein unbekannter Teil wird nicht gemeldet
- Excel: Name als Kennung blieb
- Excel: der neue Tabellenname ist fuer Excel ungueltig
- Nachlese blind fuer einen Namen als Kennung

### T-DOKUMENTE-BUERO-27: Excel, PowerPoint und OpenDocument bleiben gueltig: Bezuege, Zahlenformate, Tabellen, Diagramme

- … Tags: Link-Ziel ungueltig …
- … Tags: Sprungziel im Blatt ersetzt
- … Tags: Zellbezug ersetzt
- … Tags: Formel zerstoert
- … Tags: Kopfzeile zu lang
- … Tags: Titel zu lang
- … Tags: Tabellenkopf … …
- … Tags: Zahlenformat
- … Tags, …: Text als Diagrammzahl
- … Tags, …: Diagrammbezug
- … Tags: Pivot ungueltig
- … Tags: Pivot-Werte nicht gemeldet oder falsche Warnung …
- ODS: Bereich ungueltig
- ODS: Name einer Formatvorlage ersetzt
- ODS: Datum blieb versteckt im Feld

### T-DOKUMENTE-BUERO-28: Word, Excel, PowerPoint und OpenDocument melden, wie weit sie sind (seit 3.1.0)

- …: kein laufender Stand: … bis …
- …: Schritte …
- …: ein grosser Teil bewegt den Balken nicht (…)
- Muster werden je Aufruf neu gebaut (…)
- gemerkte Muster finden anderes

### T-DOKUMENTE-BUERO-29: Daten anderer Programme (customXml) fallen ganz weg, samt Abmeldung (seit 3.1.0)

- …: Wert in den fremden Daten
- …: Verweis ins Leere …
- …: Huelle blieb …
- …: zu viel abgemeldet

### T-DOKUMENTE-BUERO-30: Jedes Bild wird einmal gelesen, mehrere zugleich, mit demselben Ergebnis (seit 3.1.0)

- der Dienst merkt sich Bildtexte ueber die Anfrage hinaus
- …: … statt 3 Lesungen (zwei Bilder, ein geschwaerztes)
- vorgelesene Bilder werden noch einmal gelesen (…)
- zugleich gelesen ergibt etwas anderes
- Word: in einem Zug entsteht eine andere Datei als in zwei Schritten
- PowerPoint: zugleich gelesen entsteht eine andere Datei
- Word: Name im Bild nicht geschwaerzt

### T-DOKUMENTE-BUERO-31: Nach einem Platzhalter bleibt der Rest des Laufs lesbar (seit 3.1.0)

- Tags …: der Rest steht im schwarzen Lauf: …
- Tags …: Platzhalter falsch hinterlegt
- leerer Lauf ohne Grund

### T-DOKUMENTE-BUERO-32: Unbekannte Teile werden gemeldet, nicht still kopiert (seit 3.1.0)

- …: Meldung ohne Grund
- …: … beim Einlesen nicht gemeldet
- …: … nach dem Maskieren nicht gemeldet: …
- …: Fehlalarm

### T-DOKUMENTE-BUERO-33: Grosse Excel-Tabellen: gleichzeitig ersetzt, und Zellnummern sind keine Werte (seit 3.5.0)

- Fehlalarm der Kontrolle: …
- 12 000 Zellen brauchten … s
- ein Wert blieb in der Tabelle
- die letzte Zeile fehlt
- .ods: … s, …
- Stelle …: falsch beurteilt
- Zelle …: falsch beurteilt
- je Zelle die ganze Liste durchgegangen (…-mal)
- .ods: ein Wert blieb im Text oder im Attribut
- die Nummer eines eigenen Platzhalters gilt als Wert

### T-DOKUMENTE-BUERO-34: OpenDocument: Tabellenvorschau, doppelter Alternativtext, Jahr im Zeitstempel (seit 3.5.0)

- …: brach ab: …
- …: Rest gemeldet: …
- …: ein Wert blieb
- Vorschau oder Verweis blieb
- Alternativtext, Zeitstempel oder Postleitzahl falsch
- Feld … nicht gelesen
- Feld … falsch ersetzt
- Feld …: brach ab: …

### T-DOKUMENTE-BUERO-35: Word und PowerPoint: geklebte Woerter und die QuickInfo eines Links (seit 3.5.0)

- …: gelesen …
- …: der Name blieb
- QuickInfo blieb: …

### T-DOKUMENTE-BUERO-36: Ein Name, der nur in einer Nebenstelle steht, kommt in den Text und ist danach weg (seit 3.5.0)

- …: nicht gelesen …
- …: Zahlenreihe oder Autor im Text
- …: … blieb in …

### T-DOKUMENTE-BUERO-37: Namen in Formeln, Bedingungen, Auswahllisten und Pivot-Tabellen (seit 3.5.0)

- …: nicht gelesen …
- …: ein Zahlenformat steht im Text
- …: … blieb in …

## `tests/test_dokumente_docx.py`

DOCX einlesen, ohne neue Abhaengigkeit, ohne Word, ohne Beispieldatei.

### T-DOKUMENTE-DOCX-1: Endung ist angemeldet, .doc ausdruecklich nicht

- .docx fehlt in ALLE
- .doc steht in ALLE, landete im Textzweig
- .doc fehlt bei den alten Endungen

### T-DOKUMENTE-DOCX-2: Laeufe werden zusammengezogen, nicht zerschnitten

- Laeufe zerschnitten: …

### T-DOKUMENTE-DOCX-3: Tabellenzeilen behalten Etikett und Wert auf EINER Zeile

- 2 Zeilen erwartet, …: …
- Etikett und Wert getrennt: …
- Wert nicht in derselben Zeile wie der Anker
- Tabellen nicht gemeldet

### T-DOKUMENTE-DOCX-4: Umbruch und Tabulator im Absatz bleiben erhalten

- Umbruch verloren: …

### T-DOKUMENTE-DOCX-5: Kopf- und Fusszeilen werden GEMELDET, nicht verschwiegen

- Kopfzeilen nicht gemeldet: …
- Fusszeilen nicht gemeldet: …
- Auslassung nicht als solche benannt

### T-DOKUMENTE-DOCX-6: Ohne Kopfzeilen keine Warnung

- warnt ohne Grund: …

### T-DOKUMENTE-DOCX-7: Leeres Dokument sagt, dass es leer ist

- unerwarteter Text: …
- leeres Dokument schweigt: …

### T-DOKUMENTE-DOCX-8: Kaputte Datei bricht ab statt zu raten

- kaputte .docx wurde stillschweigend gelesen
- Meldung nennt das alte Format nicht: …

### T-DOKUMENTE-DOCX-9: ZIP ohne document.xml wird erkannt

- ZIP ohne word/document.xml wurde gelesen

### T-DOKUMENTE-DOCX-10: .doc wird vor dem Textzweig abgefangen

- .doc wurde als Text gelesen
- Meldung nennt den Ausweg nicht: …

### T-DOKUMENTE-DOCX-11: lies() liefert format 'docx' und die Hinweise

- … Dokumente statt 1
- format …
- Text kam nicht durch
- kennung …

### T-DOKUMENTE-DOCX-11B: Zwei Bomben werden abgewiesen, nicht ausgepackt

- eine DTD im Dokumentteil wird gelesen statt abgewiesen
- abgewiesen, aber mit falschem Grund: …
- eine DTD hinter einem langen Kommentar wird gelesen
- eine DTD in … wird gelesen
- …: abgewiesen, aber mit falschem Grund: …
- kaputtes XML wird gelesen
- falscher Grund: …
- kaputtes XML stuerzt ab: …
- …: wird gelesen
- …: falscher Grund: …
- …: stuerzt ab: …
- die Groessengrenze wirkt nicht
- die Wache weist auch gewoehnliche ab

### T-DOKUMENTE-DOCX-12: Echte Word-Dateien in beispiele/, falls vorhanden

- …: nichts gelesen
- …: Nullbytes im Text, falsch gelesen
- …: format …

### T-DOKUMENTE-DOCX-13: Gegenpruefung 27.11.2026: Bombe mit falscher Groesse, Huellen, Endnoten

- die Datei mit gefaelschter Groesse wird gelesen
- gefaelschte Groesse: … MB ausgepackt statt stueckweise
- Text in <w:sdt> faellt still weg: …
- Endnoten werden nicht gemeldet: …
- leere Fussnoten, Endnoten oder Angaben werden gemeldet: …
- Fussnote mit anderem Praefix verschwiegen: …
- ohne <w:body>: Hinweis ist kein Objekt: …

### T-DOKUMENTE-DOCX-14: Gegenpruefung 28.11.2026 (Schwerpunkt word)

- innere Tabelle doppelt: …
- 50 verschachtelte Tabellen vervielfachen den Text: …
- 1500 verschachtelte sdt werden gelesen
- falscher Grund: …
- 1500 verschachtelte sdt: RecursionError
- Zelle im Formularfeld fehlt: …
- Textfeld verklebt oder doppelt: …
- geschuetzter Bindestrich verschluckt: …
- Strict Open XML gilt als leer
- zwei word/document.xml werden gelesen
- ein kaputter Deflate-Strom wird gelesen
- kaputter Deflate-Strom stuerzt ab: …
- … nicht gemeldet: …
- Eigenschaften noch gemeldet: …
- geloeschter Text im Auszug: …
- lies(): …

### T-DOKUMENTE-DOCX-15: Gegenpruefung 28.11.2026: Feldbefehle, Formeln, Strict-Formen, Teile, Schreibweise

- Formeltext fehlt: …
- … nicht gemeldet: …
- Text in einer Strict-Form fehlt
- word/Document.xml neben word/document.xml wird gelesen
- falscher Grund: …
- Textfeld klebt am Folgetext: …

### T-DOKUMENTE-DOCX-16: Letzte Gegenpruefung 28.11.2026: Absaetze in Formen und Formeln, Tabelle im Textfeld

- Form klebt: …
- Tabelle im Textfeld: …

### T-DOKUMENTE-DOCX-17: Gegenpruefung 28.11.2026 (mittel): Document.xml, Beziehungen, Autoren, Alternativtexte

- einziges word/Document.xml abgewiesen
- … (…) nicht gemeldet: …
- docVar in UTF-16 gemeldet, wird aber geleert: …
- Autor bei w:ins nicht gemeldet: …
- Alternativtext nicht gemeldet: …
- Stile als nicht gelesen gemeldet: …

### T-DOKUMENTE-DOCX-18: Ein Teil, der sich nicht entpacken laesst, wird gemeldet

- Rumpf nicht gelesen: …
- unlesbarer Teil nicht gemeldet: …
- heile Datei falsch gemeldet: …

### T-DOKUMENTE-DOCX-19: Word liest ueber den gemeinsamen Paketleser (S14, seit 3.0.0)

- docx.py oeffnet wieder selbst ein ZIP
- doppelte Kopfzeile nicht abgewiesen
- falscher Schluessel: …

### T-DOKUMENTE-DOCX-20: Word muss die maskierte Datei oeffnen: feste Formen, eindeutige Namen, gueltige Ziele

- … Tags: Nachlese meldet …
- … Tags: Sprachangabe veraendert
- … Tags: Datum
- … Tags: Auswahlliste … …
- … Tags: Titel zu lang
- … Tags: Link-Ziel ungueltig …
- Sprungmarke im Lesetext: …
- … Tags: Sprungmarke ersetzt
- … Tags: Name einer Sprungmarke ungueltig …
- … Tags: Laufnummer ersetzt
- … Tags: Kennung in einem Textattribut bleibt stehen
- … Tags: Formkopie nicht sauber entfernt
- … Tags: Bearbeiter einer Formataenderung bleibt stehen
- … Tags: Personen doppelt
- … Tags: Formatierung in falscher Reihenfolge

## `tests/test_evaluate.py`

Test der Auswertung (SPEC §4, §11).

### T-EVALUATE-1: Perfekte Vorhersage

- Leckrate muesste 0 sein: …
- F1 muesste 1 sein: …

### T-EVALUATE-2: Gewichtung: AHV-Nummer verpasst vs. Kanton verpasst

- AHV-Leck zu leicht gewichtet: …
- CANTON ist tag_only und kann gar nicht lecken: …

### T-EVALUATE-3: Teiltreffer schuetzt teilweise

- Teiltreffer muesste zwischen 0 und Vollverlust liegen: …

### T-EVALUATE-3B: Umetikettierung ist KEIN Leck

- Umetikettierung darf nicht als Leck zaehlen: …
- Tagtreue muss trotzdem als Fehler in Precision/Recall erscheinen

### T-EVALUATE-4: Uebermaskierung wird getrennt ausgewiesen

- Uebermaskierung darf die Leckrate nicht erhoehen
- Uebermaskierung nicht gezaehlt: …

### T-EVALUATE-5: Grundlinie: nur Regex, ohne Modell, auf 300 Beispielen

- Leckrate muss zwischen 0 und 1 liegen
- Regex muesste AHVN13 fast vollstaendig finden: …

### T-EVALUATE-6: Je Dokument: die Gesamtzahl verdeckt den Einzelfall

- Leckzahl darf sich nicht aendern: … vs …
- ein leichtes Dokument muss die Leckrate verduennen, sonst misst dieser Test nicht, was er soll
- je_dokument nennt nicht beide Dokumente
- Gruppierungen fehlen
- Spaltenkollision: …

### T-EVALUATE-7: Schwellen: Budget als Vorgabe, Tag als begruendete Ausnahme

- die drei Budgets muessen gesetzt bleiben
- ein P-Tag muss den Budgetwert tragen
- Ausnahme … = … ist identisch mit Budget …. Eine Ausnahme, die nichts aendert, ist keine, streichen statt eintragen.
- Schwellen-Ausnahme … ist in taxonomy.yaml nicht mit einer Messung begruendet
- … Ausnahmen, ab hier ist das Budget keine Vereinfachung mehr, sondern eine Liste
- Anfuehrungszeichen als Leck gezaehlt: …
- ein offener Buchstabe wurde nicht als Leck gezaehlt
- Aufteilung falsch: Art …, zu viel …

### T-EVALUATE-8: Das Kalibrierwerkzeug waehlt nach Leckgewicht, nicht nach Leckzahl

- waehlt nach Leckzahl statt Gewicht: …
- bei Gleichstand gewinnt nicht die niedrigere Schwelle
- bei gleichem Gewicht entscheidet nicht die Uebermaskierung

## `tests/test_felder.py`

Beschriftete Felder und Tabellenspalten (`core/felder.py`), ohne Modell.

### T-FELDER-1: Beschriftung und Wert, in vier Sprachen und allen Lagen (seit 3.5.0)

- …: …

### T-FELDER-2: Spalten einer Tabelle ohne Beschriftung je Wert (seit 3.5.0)

- Trenner …: …
- zwei Spalten: …

### T-FELDER-3: Was keine Angabe ist, bleibt stehen (seit 3.5.0)

- …: …

### T-FELDER-4: Vorrang: Muster und eigene Regeln bleiben, das Modell weicht (seit 3.5.0)

- ohne Modell: …
- eine falsche Art des Modells bleibt stehen
- eigene Regel verdraengt: …
- Beruf im Klartext deckt auf, was das Modell als Namen sah
- ein schon verdeckter Name wechselt die Art
- Firmen im Klartext: …
- die Kette laesst Werte stehen: …

### T-FELDER-5: Ganze Firmennamen mit Punkt, und Angaben ohne Doppelpunkt (seit 3.5.0)

- …: …

## `tests/test_fenster.py`

Das eigene Fenster: Adresse, Port und dass die Wahl bleibt.

### T-FENSTER-0: Ohne eigenen Punkt

- die Pruefung zeigt auf …, das ist NICHT das temporaere Verzeichnis. Abbruch, bevor etwas geschrieben wird.

### T-FENSTER-1: `belegt` prueft BINDEN, nicht Antworten

- Port … ist gebunden und gilt trotzdem als frei
- der Grund ist unbrauchbar: …

### T-FENSTER-2: `naechster_freier` ueberspringt den belegten

- kein freier Port in 50 Schritten gefunden
- der Vorschlag … ist genau der belegte Port
- der Vorschlag … liegt nicht oberhalb
- der Vorschlag … ist selbst nicht frei
- der deutsche Qt-Dialog fuer den Port ist wieder da

### T-FENSTER-3: Die Wahl ueberlebt die Sitzung

- die Vorgabe ist nicht 127.0.0.1:4141, sondern …:…
- nach dem Sichern steht …, erwartet 5099
- die Adresse ging verloren: …
- beim Sichern von Adresse und Port sind die Dienste verschwunden

### T-FENSTER-4: Ein unmoeglicher Port wird abgewiesen

- Port … wurde angenommen

### T-FENSTER-5: Der Start nimmt den gespeicherten Port, weicht aus und sichert

- kein freier Port fuer die Probe
- der gespeicherte Port … wird nicht genommen: …
- bei belegtem Port … wird nicht ausgewichen: …
- der ausgewichene Port … wurde nicht gesichert, in der Datei steht …
- mit MASCHERA_PORT auf einen belegten Port wird nicht ausgewichen
- eine Uebersteuerung durch MASCHERA_PORT wurde gespeichert
- fenster.py laesst sich noch einen zufaelligen Port geben, dann horcht der Dienst jedes Mal woanders, und die Einstellung des Anwenders bewirkt nichts

### T-FENSTER-11: Der Prozess heisst maschera und nicht python

- benenne() bricht ab: …
- der Kernname ist …, erwartet 'maschera', `killall maschera` findet den Prozess sonst nicht
- benenne() konnte gar nichts setzen
- app/… heisst als Prozess …, nicht 'maschera', `killall python` trifft dann alles andere mit: …
- app/fenster.py benennt den Prozess nicht

### T-FENSTER-15: Die Zwischenablage toetet das Fenster nicht mehr

- nichts gerichtet: …
- nur … Antworten
- … bekommt …, keine Aufzaehlung, daran stirbt der Prozess beim Kopieren
- … bekommt eine nackte Zahl
- die Zwischenablage ist verweigert, dann scheitert `writeText` still, und der Anwender fuegt nichts ein
- … ist erlaubt, Kamera, Mikrofon und Ort gehoeren verweigert

### T-FENSTER-16: Das Herunterladen tut im eigenen Fenster etwas

- Qt kennt `setPath` wieder, dann ist der Eingriff zu pruefen
- Qt kennt `…` nicht mehr, der Eingriff ist ueberholt
- nichts gerichtet: …
- der Download wurde nicht angenommen: …
- falsches Verzeichnis: …
- falscher Dateiname: …
- der Vorschlag traegt nicht den echten Namen: …
- der Dialogtitel steht in keiner der vier Sprachen: …
- abgebrochen wurde nicht abgebrochen: …
- trotz Abbruch wurde ein Ziel gesetzt
- der Speicherdialog kennt nicht die vier Bediensprachen

### T-FENSTER-17: Das Ablagefach, und was ohne Ablagefach passiert

- das Ablagefach ist vorgabemaessig aus
- das schmale Fenster ist nicht die Vorgabe
- unerwartete Fenstermodi: …
- der Widget-Modus ist zu schmal fuer einen Satz: …
- der Widget-Modus oeffnet mit …, gemessen braucht die Oberflaeche …
- der Widget-Modus rechnet Rahmen und Rollbalken nicht mit, dann ist der Inhalt schmaler als gemessen
- … ist nicht die Summe aus … und …, eine dritte Zahl ist die, die man beim naechsten Mal vergisst
- der Widget-Zweig ist nicht mehr zu finden
- der Widget-Modus setzt keine Untergrenze
- das Widget-Fenster laesst sich auf … ziehen, obwohl es mit … oeffnet, darunter kommt der waagrechte Rollbalken
- das Ablagefach kennt nicht die vier Bediensprachen
- tray_moeglich() meldet ein Ablagefach ohne QApplication
- TRAY_WORTE[…] fuehrt … Woerter, erwartet sind Beenden und Fenster zeigen
- TRAY_WORTE[…] traegt ein leeres Wort
- tray_bauen bricht ab: …
- Ablagefach …: Eintraege …, erwartet «…» und «…»
- Ablagefach …: Eintraege und Linksklick rufen …, erwartet zeigen, beenden, zeigen
- das Ablagefach raet wieder am Schreibtisch herum, der Eintrag steht ueberall, dann braucht es keine Erkennung
- ohne Ablagefach wird das Schliessen abgefangen, dann ist die App weg, ohne Fenster und ohne Symbol
- mit Ablagefach schliesst das X trotzdem
- «Beenden» aus dem Ablagefach wird abgefangen, die App laesst sich dann nur ueber den Prozessmanager loswerden
- `main()` haengt nichts an `closing`
- `main()` fragt beim Schliessen nicht, ob es ein Ablagefach gibt
- ohne Ablagefach gibt `main()` das Schliessen nicht frei
- `main()` versteckt das Fenster nicht
- `main()` fragt den Beendenwunsch nicht ab, «Beenden» versteckt das Fenster dann nur
- der Beendenwunsch wird erst nach dem Verstecken gefragt
- `tray_richten()` richtet kein __init__ mehr ein
- der Beenden-Eintrag merkt den Wunsch nicht vor
- `tray_bauen` wird nicht mehr aufgerufen
- `tray_bauen` bekommt … Argumente statt vier: …
- der Beenden-Rueckruf ist … statt `beenden`, zeigt er auf `self.close`, laeuft er in den Behandler und versteckt nur
- `tray_bauen()` nicht gefunden
- das Ablagefachsymbol hoert auf keinen Klick
- der einfache Linksklick wird nicht ausgewertet
- der Rueckruf ist nicht festgemacht, Python raeumt ihn ab, und die Verbindung stirbt lautlos mit ihm
- das Rechtsklickmenue kennt … Eintraege, erwartet sind Beenden und Fenster zeigen
- ein sichtbares Fenster wird beim Klick nicht versteckt
- es wird minimiert statt versteckt, unter Wayland kommt ein minimiertes Fenster ueber das Ablagefach nicht zurueck
- das versteckte Fenster kommt beim Klick nicht zurueck
- das Fenster kommt zurueck, aber nicht nach vorne
- ein minimiertes Fenster wird beim Klick noch weiter versteckt
- die Lage wird vor dem Verstecken nicht gemerkt
- die gemerkte Lage wird beim Zeigen nicht wiederhergestellt
- eine andere Lage kam zurueck: …
- die Lage wird gesetzt, bevor das Fenster wieder da ist
- das Symbol des Ablagefachs fehlt

### T-FENSTER-18: Die Ausgabe ueberlebt einen weggebrochenen Leser

- der Prozess starb mit …, obwohl nur die Ausgabe weggebrochen ist: …
- BrokenPipeError kam trotzdem durch: …
- ohne `ausgabe.sichern()` laeuft es auch durch, dann prueft dieser Punkt nichts
- `main()` nicht gefunden
- `main()` sichert die Ausgabe nicht, bevor es druckt

### T-FENSTER-19: Nur EIN MASCHERA

- ohne laufende App meldet `laeuft_schon()` trotzdem eine
- der Horcher ist nicht gestartet
- mit laufendem Horcher wird die laufende App nicht erkannt
- der zweite Start hat sich gemeldet, das Fenster erfaehrt es nicht
- eine tote Sockeldatei gilt als laufende App, dann startet MASCHERA nach einem Absturz nie wieder
- die tote Sockeldatei wird nicht weggeraeumt
- `main()` fragt nicht, ob schon eine laeuft
- die Frage nach der laufenden App kommt erst nach der Portpruefung, dann fragt der Dialog wieder nach einem anderen Port
- Sockel hat … statt 0600
- Horcher in einem offenen Ordner gestartet
- Verbindung in einen offenen Ordner gilt als laufende App
- Rueckfall nicht im eigenen Ordner: …

### T-FENSTER-20: Das Fenster traegt die Maske, nicht das W

- `symbol_richten()` fehlt
- das Fenstersymbol kommt nicht aus der Maske
- das Fenster selbst bekommt kein Symbol
- die Anwendung bekommt kein Symbol, in der Fensterliste steht weiter das W
- `symbol_richten()` wird nie gerufen

### T-FENSTER-21: Der Startbildschirm kennt den Dunkelmodus

- der Startbildschirm hat keinen dunklen Zweig, er blitzt weiss auf
- die Systemwahl schlaegt hier die ausdrueckliche Wahl «hell»
- «dunkel» laesst sich hier nicht erzwingen
- die zwei Einhaengepunkte des Startbildschirms tragen verschiedene Marken
- … Farbliteral(e) im Startbildschirm ausserhalb der Marken: …
- die hellen Werte des Startbildschirms haben sich verschoben

### T-FENSTER-23: Die Bruecken zur Seite zeigen nur ihre Methoden

- die Bruecke traegt oeffentliche Felder: …, pywebview reicht sie an die Seite weiter und steigt in sie hinein
- die Bruecke bietet der Seite … an, erwartet sind holen, im_browser, neustart, spaeter, sprache, weiter
- die kleine Bruecke traegt oeffentliche Felder
- die kleine Bruecke bietet … an
- Windows startet nicht die .exe neu
- die AppImage startet das Python im verschwindenden Einhaengepunkt oder behaelt den alten Modellpfad
- ein alter --nach-pid wird weitergereicht
- warte_auf_ende erkennt einen beendeten Prozess nicht
- warte_auf_ende haelt einen laufenden Prozess fuer beendet

### T-FENSTER-24: Unter Windows: Infobereich und Hervorholen ohne Qt

- das Symbol laeuft nicht an (`run_detached` fehlt)
- das Symbol traegt nicht den Titel
- das Menue sagt …, erwartet «Fenster zeigen», «Beenden» in der Bediensprache
- der Linksklick holt das Fenster nicht hervor
- «Fenster zeigen» tut …
- «Beenden» merkt den Wunsch nicht vor, der Schliessbehandler versteckte dann nur
- «Beenden» laesst das Symbol im Infobereich stehen
- «Beenden» schliesst das Fenster nicht
- ein zweiter Start holt das Fenster unter Windows nicht hervor
- der Horchfaden endet nicht mit dem Programm

### T-FENSTER-28: Der Hilfsprozess der Standardbibliothek wird erkannt, fremder Code nicht

- der Tracker-Aufruf wird nicht erkannt: …, …
- ein fremder Aufruf wurde angenommen: …
- eine fremde Art wurde nicht abgewiesen
- nicht jede Art erreicht den Leser: …
- windows_start.py fuehrt Text aus (exec/eval)

### T-FENSTER-27: Was das AppRun an fenster.py weitergibt, kennt fenster.py

- die Optionen von fenster.py nicht gefunden: …
- AppRun gibt … an fenster.py weiter, das kennt es nicht
- MASCHERA_PORT=4242 wird nicht gelesen
- MASCHERA_PORT=… gilt als Portnummer
- ohne Variable gilt ein Port

### T-FENSTER-30: Herunterladen ist im eigenen Fenster eingeschaltet

- fenster.py schaltet ALLOW_DOWNLOADS nicht ein; jeder Download-Knopf tut still nichts
- ALLOW_DOWNLOADS wird erst nach create_window gesetzt; der Slot ist dann schon (nicht) verbunden
- pywebview kennt … nicht mehr; der Schalter wirkt nicht

### T-FENSTER-31: Keine Telemetrie von Bibliotheken

- …: beim ersten fremden Import fehlten Schalter: …
- AppRun setzt ORT_DISABLE_TELEMETRY nicht
- Dockerfile setzt ORT_DISABLE_TELEMETRY nicht
- core/laeufer.py schaltet die Telemetrie von onnxruntime nicht ab
- core/laeufer.py laedt das Modell ohne use_kernels=False
- …: pymupdf in einer aufgeloesten Liste zieht onnxruntime nach
- requirements-pdf.txt: pymupdf ohne Untergrenze >=2.2 (Brotli 1.2.1, CVE-2026-111497)
- requirements-pdf-macos-intel.txt traegt nicht genau pymupdf==1.28.2
- dependabot.yml: unter /tools/paket fehlt pymupdf >=2 in ignore (kein Intel-Rad)
- die Intel-Liste fuer PyMuPDF steht nicht genau einmal, nur im Intel-Job, mit --no-deps --only-binary
- …: … statt … Installationen von requirements-pdf.txt mit --no-deps
- Flatpak installiert mit Aufloesung: PyMuPDF holte die Zusatzpakete
- Flatpak traegt nicht PyMuPDF 2.x
- Flatpak traegt die Zusatzpakete von PyMuPDF
- Flatpak: onnxruntime nicht genau einmal
- …: Rueckgriff auf `import fitz` (nur `fitz` hatten Fassungen vor 1.24)
- …: pywebview nicht auf >=6.2.1,<7 festgelegt (…)

### T-FENSTER-36: Gesamtanalyse 1.12.2026 (G10): Startfehler im Fenster maskiert, mit CSP

- Fehlertext als HTML eingesetzt: …
- Fehlertext fehlt oder anders maskiert
- Fehlerseite ohne eigene CSP
- ein Abbruch beim Start erscheint nicht im Fenster
- main setzt den Fehlertext wieder selbst ins HTML

## `tests/test_gold_berufe.py`

Nachmarkieren von Berufen im Testset (`tools/gold_berufe.py`).

### T-GOLD-BERUFE-1: Finden: laengste Form, ganze Woerter, Koeder, eigene Suche

- Projektleiterin fehlt: …
- Weber nicht als Koeder: …
- «Amtschefin» darf nicht als «Amtschef» treffen: …
- --suche greift nicht: …

### T-GOLD-BERUFE-2: Eintragen: neu, umtaggen, teilen, teilweise

- Teilen falsch: … …
- Umtaggen falsch
- Neu falsch
- Teilweise Ueberlappung wurde veraendert

### T-GOLD-BERUFE-3: Ganzer Durchgang: Sicherung, Schreiben, q, Koeder bleibt

- a.json falsch: …
- `geprueft` veraendert
- keine Sicherung von a.json
- Sicherung ist nicht der alte Stand
- nach q wurde b.json trotzdem veraendert
- Zaehlung falsch: …

## `tests/test_gold_ersetzen.py`

Werte in Golddokumenten ersetzen, die Spannen muessen mitwandern.

### T-GOLD-ERSETZEN-1: Laengengleiche Ersetzung laesst alle Spannen stehen

- Abbruch: …
- PHONE verschoben
- FULLNAME verschoben

### T-GOLD-ERSETZEN-2: Laengenverschiedene Ersetzung verschiebt korrekt

- Abbruch: …
- PHONE steht falsch: …
- FULLNAME steht falsch: …
- EMAIL nicht mitgewachsen: …

### T-GOLD-ERSETZEN-3: Kuerzere Ersetzung ebenso

- Abbruch: …
- PHONE verschoben

### T-GOLD-ERSETZEN-4: Halbe Ueberlappung bricht ab und schreibt nicht

- halbe Ueberlappung wurde durchgelassen
- Meldung nennt den Grund nicht: …
- Datei wurde trotz Abbruch geaendert

### T-GOLD-ERSETZEN-5: --probe schreibt nicht

- Abbruch: …
- --probe hat geschrieben

### T-GOLD-ERSETZEN-6: --zeigen-tag listet nur das gefragte Tag

- EMAIL nicht gezeigt
- PHONE mitgezeigt, obwohl nicht gefragt

### T-GOLD-ERSETZEN-7: Nicht gefundener Suchtext wird gemeldet, nicht verschwiegen

- Abbruch: …

## `tests/test_gold_markup.py`

Gold aus markiertem Text, Schritt 12.

### T-GOLD-MARKUP-1: Zerlegung: Spannen aus Markierungen

- unerwartete Befunde: …
- Text falsch: …
- 3 Spannen erwartet, …
- Spanne sitzt daneben: …

### T-GOLD-MARKUP-2: Wachen gegen Fehler in der Markierung

- haette melden muessen: …

### T-GOLD-MARKUP-3: Text ohne Markierung ergibt keine Spannen

- unerwartete Spannen
- Text veraendert

### T-GOLD-MARKUP-4: Die Verdachtswache greift nicht ueber Zeilenumbrueche

- Verdacht spannt ueber Zeilenumbruch: …
- Name auf einer Zeile nicht mehr gefunden: …
- Verdacht spannt ueber Tabulator: …
- Deutscher Satzanfang als Namensverdacht: …

### T-GOLD-MARKUP-5: Gruss- und Anredeformeln loesen keinen Namensverdacht aus

- Formeln kommen durch die Wache: …
- Frageanfaenge kommen durch: …

### T-GOLD-MARKUP-6: Ein echter Name wird davon NICHT verschluckt

- Name nicht mehr gefunden: …

### T-GOLD-MARKUP-7: HARMLOS traegt keine Doppelten

- Doppelte in HARMLOS: …

## `tests/test_goldpfad.py`

Wo die Golddokumente liegen, eine Stelle, allgemein, und laut, wenn leer.

### T-GOLDPFAD-1: MASCHERA_GOLD gesetzt, gilt

- MASCHERA_GOLD nicht befolgt: …
- Hinweis, obwohl das Verzeichnis da ist
- gold_schreiben folgt MASCHERA_GOLD nicht

### T-GOLDPFAD-2: Ohne Variable: der Datenordner des Programms

- Vorgabeort ist …, erwartet …
- der Vorgabeort ist nicht `daten("gold")`

### T-GOLDPFAD-3: Ein leerer Ort meldet sich

- leerer Ort fuer … bleibt still oder nennt die Variable nicht

### T-GOLDPFAD-4: Nie im Projektbaum

- …(…) zeigt in den Projektbaum: …

### T-GOLDPFAD-5: Unbekannte Art wird abgelehnt, nicht stillschweigend gebaut

- …('ch', …) haette abbrechen muessen

### T-GOLDPFAD-6: Der Pfad steht nur an EINER Stelle

- tools/… baut den Goldpfad selbst (…), core.pfade.gold_lesen()/gold_schreiben() benutzen

### T-GOLDPFAD-7: Kein Ordneraufbau eines Rechners im Aufloeser

- core/pfade.py enthaelt …, ein Ort, den es nur auf einer bestimmten Maschine gibt

## `tests/test_grafikpaket.py`

Das Windows-Testpaket mit Grafikkarte: DirectML drin, das normale Paket unveraendert.

### T-GRAFIKPAKET-1: Die Sperrliste ist die normale, nur mit DirectML statt onnxruntime

- windows.txt: das normale Paket traegt nicht genau onnxruntime
- windows-grafikkarte.txt: nicht genau onnxruntime-directml
- die Listen unterscheiden sich auch in …

### T-GRAFIKPAKET-2: Der Bau nimmt genau das onnxruntime seiner Variante

- laufzeit_pruefen(grafikkarte=…) bei …: …
- Testpaket ohne DirectML.dll geht durch
- DirectML.dll am falschen Ort geht durch
- DirectML.dll neben onnxruntime wird abgewiesen
- das normale Paket nimmt DirectML.dll mit
- main() prueft die Laufzeit oder DirectML.dll nicht
- ein Testpaket liesse sich als normales signieren

### T-GRAFIKPAKET-3: Eigener Installer neben dem normalen

- normaler Installer: … ist … statt …
- Testpaket: … wie im normalen Installer (…)
- die Installer unterscheiden sich in mehr als Name, Ordner und Kennung
- windows_bauen.py sucht …, Inno schreibt ….exe
- windows_bauen.py sagt Inno die Variante nicht

### T-GRAFIKPAKET-4: Auf GitHub nur auf Knopfdruck, nie im Release

- der Schalter ist nicht aus als Vorgabe
- der Release-Lauf koennte das Testpaket bauen
- release.yml kennt das Testpaket
- der Job laeuft ohne den Schalter
- der Job sieht Geheimnisse
- Job windows-grafikkarte: es fehlt «…»
- der normale Windows-Job kennt die Variante

### T-GRAFIKPAKET-5: Lizenzen: MIT-Text aus dem Modulordner und die Bedingungen von DirectML

- drittlizenzen bei …: Lizenztext oder Bedingungen von DirectML stimmen nicht

### T-GRAFIKPAKET-6: Die Testanleitung erklaert jeden Grund, den das Programm nennen kann

- Gruende ohne Satz oder Satz ohne Grund: …
- GRAFIKKARTE-TESTLISTE.md erklaert «…» nicht
- die Anleitung nennt das Programm oder den Notweg nicht

## `tests/test_groessen.py`

Die Oberflaeche in zwoelf Bildschirmgroessen (seit 3.0.0-test.48).

### T-GROESSEN-1: Fuenfzehn Bildschirmgroessen, je beide Ansichten und vier Sprachen

- …: Beispiel oder Maskieren nicht klickbar (…)
- …, …, …: Abstand Karte zu Hauptknopf, …
- …, …, …: …
- …: kein Knopf fuer 30 Dateien
- …, 30 Dateien, …: …
- …, …, …: Karten oder Knoepfe nicht auf einer Linie: …
- …, …: Karten enden je Ansicht anders: …

### T-GROESSEN-2: Die offene Lasche endet genau am Rand bzw. Ring der Karte

- Lasche ohne Ring: …
- Lasche mit Ring: …
- Linie unter … bei Faktor …: …

### T-GROESSEN-3: Waehrend des Wartens ist der Rest der Seite gesperrt

- Sperre …x…: …

## `tests/test_inference.py`

Test der Stufenzusammenfuehrung (SPEC §3, §4).

### T-INFERENCE-1: Schwelle aus dem Fehlerbudget

- ORG traegt denselben Wert wie ein gewoehnliches P-Tag, dann ist die Ausnahme wirkungslos und gehoert gestrichen
- ORG …: erwartet …, erhalten …
- …: erwartet …, erhalten …

### T-INFERENCE-2: Stufe-1-Override in beide Richtungen

- gueltige AHV-Nummer muss auch ohne Modell maskiert werden
- ungueltige Pruefziffer ohne Etikett muss verworfen werden, trotz p=0.99
- Grund nicht vermerkt: …
- ungueltige Pruefziffer MIT AHV-Etikett muss maskiert werden

### T-INFERENCE-3: Stufenvorrang bei Ueberlappung

- Stufe 1 muss Stufe 2 schlagen: …

### T-INFERENCE-4: Vollstaendiger Durchlauf mit Attrappe

- nackte Nachnamen muessen propagiert werden
- AHV-Nummer nicht maskiert
- Heimatort muss maskiert werden
- Gebuehr-Decoy faelschlich maskiert

### T-INFERENCE-5: Ohne Modell laeuft Stufe 1+2 weiter

- AHV-Nummer muss auch ohne Modell weg
- ohne Modell bleiben Namen im Klartext, erwartet

### T-INFERENCE-6: Zusammenfuehrung mit einem PERFEKTEN Modell

- Zusammenfuehrung verliert Spannen, der Wert steht unmaskiert da: …
- Zusammenfuehrung weitet Spannen aus, kein Leck, der Wert bleibt maskiert, aber die Grenzen wandern und der Platzhalter frisst Nachbartext: …
- … Faelle, in denen der Plan nicht der festen Ueberlappung entspricht, z. B. …

### T-INFERENCE-Z41: Eine lange Tabelle wird zwischen zwei Zeilen geschnitten (seit 3.5.0)

- Z41: der Plan laesst Token aus oder sprengt das Fenster (Breite …)
- Z41: mehr Fenster als vorher (Breite …)
- Z41: eine Zeile steht in keinem Fenster ganz (Breite …)
- Z41: spart nichts, … statt …
- Z41: Fliesstext wird am Zeilenende geschnitten

### T-INFERENCE-Z: Zwei Koepfe: alte Labels wie das Ausgangsmodell, neue nur dazu

- mit kopf_alt muessen es zwei Paesse sein
- Pass alt weicht vom Modell mit nur den alten Zeilen ab
- Pass neu liefert ein altes Label
- ohne kopf_alt ein Pass

### T-INFERENCE-Z2: Zerstueckelte Titel werden eine Spanne, Namen und Orte nicht

- Titelteile nicht zusammengefuegt: …
- Orte zusammengefuegt: …
- ueber einen Zeilenumbruch zusammengefuegt: …

### T-INFERENCE-Z3: Satzzeichen am Rand von JOBTITLE/FAMILYROLE fallen weg, alte Tags bleiben

- Klammern nicht abgeschnitten: …
- «-/» und Komma nicht abgeschnitten: …
- Abkuerzungspunkt abgeschnitten: …
- eigene Klammer abgeschnitten: …
- Doppelpunkt nicht abgeschnitten: …
- altes Tag veraendert: …
- Spanne ohne Buchstaben blieb: …
- spannen_aus_paessen saeubert die Raender nicht (beide Laeufer gehen dort durch)

### T-INFERENCE-Z4: Alte Tags gewinnen gegen JOBTITLE/FAMILYROLE, auch gegen laengere Spannen

- die laengere neue Spanne verdraengt die Strasse: …
- eine ueberlappende neue Spanne blieb neben der alten stehen: …

### T-INFERENCE-Z5: Eine auslaendische IBAN aus dem Modell bleibt maskiert

- DE-IBAN verworfen: …
- eine IBAN mit falscher Pruefziffer gilt

### T-INFERENCE-Z6: Der nicht ueberdeckte Rest einer verlorenen Spanne bleibt maskiert

- Rest der Autonummer im Klartext: …
- die laengere Spanne gewinnt nicht mehr: …

### T-INFERENCE-Z7: Eine Familienrolle vor einem Namen behaelt ihren Rest

- «fille» im Klartext: …
- der Name verliert: …

### T-INFERENCE-Z8: Ein Stueck eines Aktenzeichens wird zur ganzen Nummer, ein blosses Satzzeichen faellt weg

- Aktenzeichen nicht ganz: …
- ein blosser Strich wurde als Aktenzeichen behalten
- der Punkt am Satzende gehoert zum Aktenzeichen

### T-INFERENCE-Z9: Rand, Rollenkuerzel, Personenkuerzel und Form der Modelltreffer

- …: … fehlt in …
- ein blosser Punkt wurde maskiert
- «Der» allein wurde maskiert
- der Nachname «Le» neben einem Vornamen fiel weg
- das Kuerzel «ET» fiel weg
- «Traktanden» allein wurde maskiert
- «TRAKTANDEN:» wurde maskiert
- «Procès-verbal» allein wurde maskiert
- die Feldbezeichnung «Vorsitz» wurde maskiert
- ein Firmenname mit Gliederungswort fiel weg

### T-INFERENCE-Z10: Ein Beruf behaelt gegen ORG seinen ungedeckten Rest (seit 2.7.0)

- die ORG-Spanne wurde angetastet: …
- Rest des Berufs im Klartext: …

### T-INFERENCE-Z11: Ein Name nach einem Titel ist eine Person, auch wenn das Modell ORG sagt

- «…» steht mit ORG/JOBTITLE im Klartext da: …
- Treffer beginnt mit einem Punkt: …
- «…» ist nicht mehr …: …

### T-INFERENCE-Z12: Jede Anrede, voll und abgekuerzt, in vier Sprachen, mit ORG und JOBTITLE im Klartext

- Namen nach Anrede im Klartext (…): …
- Rest aus Kleinwoertern: …
- Anrede als eigener Treffer: …
- «Professorin» als Funktion fiel weg
- der Nachname «Herr» fiel weg

### T-INFERENCE-Z13: Eine ORG-Kette «Name, Funktion, Firma» gibt den Namen frei (seit 2.9.0, M1)

- «…» steht mit ORG im Klartext da: …
- belegter Name blieb ORG: …
- belegter Doppelname steht mit ORG im Klartext da: …
- belegter Name mitten in ORG steht im Klartext da: …
- ein einzelnes belegtes Wort teilt die Firma: …
- Name nach «Mmes» im Klartext: …
- Amt geteilt: …

### T-INFERENCE-Z14: Anrede im Briefkopf, abgekuerzte Anrede als Vorname, Person vor «of … AG» (seit 2.9.0, O8-G12)

- Anrede «…» maskiert: …
- Name lesbar: …
- «Hrn.» als Vorname: …
- Initiale «M.» lesbar: …
- «…» mit ORG im Klartext lesbar: …
- Firma nicht mehr ORG: …
- Firma mit Personennamen geteilt: …

### T-INFERENCE-Z15: Eine Kette fuer Dienst und Werkzeuge: core/kette.py (seit 2.10.0, O8-G2)

- Aktionen falsch zusammengesetzt: ORG=… X_KUNDE=…
- eigene Regel maskiert nicht
- Kette strafft nicht: …
- Positionen ausserhalb des gestrafften Texts
- … setzt die Kette wieder selbst zusammen
- … baut die Aktionen wieder selbst
- vorhersage traegt den Namen nicht weiter: …
- nur_merge rechnet nicht mehr den alten Weg ohne Propagation
- … misst nicht ueber kette.vorhersage

### T-INFERENCE-Z16: Sendungsnummern und auslaendische Mehrwertsteuernummern mit Etikett (seit 2.10.0)

- nicht ganz als CASE_ID: … in …
- MWST-Nummer ohne Etikett maskiert
- naechstes Wort mitgenommen

### T-INFERENCE-Z17: Ein Wochentag vor einem Datum ist selbst ein Datum, eigene Stelle (seit 2.10.0)

- Wochentag nicht als eigenes Datum: …
- Wochentag ohne Datum maskiert: …

### T-INFERENCE-Z18: Ein Bindestrich zwischen Buchstaben haelt das Wort zusammen (seit 2.10.0)

- Bindestrich-Wort nur teilweise: …
- ueber freistehenden Strich ausgedehnt: …
- ueber Ergaenzungsstrich ausgedehnt: …

### T-INFERENCE-Z19: Ein Monat nach einem Zeitwort ist kein Name (seit 2.10.0, S8-B1)

- Monat als … maskiert: … -> …
- Vorname ohne Zeitwort verloren: …
- Hinweiswort maskiert: …

### T-INFERENCE-Z20: Orte und Vornamen, die das Modell halb trifft (seit 2.10.0, S8-B1)

- Ort nach «und»: …
- Ort nach «et»: …
- kleines Wort nach «und» als Ort: …
- Ort mit «an der»: …
- Ort mit «près»: …
- zwei Orte verschmolzen: …
- zweiter Vorname offen: …
- «und» als Vorname: …

### T-INFERENCE-Z21: Bindewort und Zimmerzahl sind keine Personendaten (seit 2.10.0, S8-B1)

- Bindewort als … maskiert: … -> …
- Zimmerzahl als … maskiert: …
- Personendatum verloren: … -> …

### T-INFERENCE-Z22: Nachname mit Partikel bleibt Person, auch wenn das Modell ORG sagt (G18)

- … nicht als Person: …
- … noch unter ORG: …
- Firma mit «von» geteilt: …

### T-INFERENCE-Z23: Monat und Jahr ohne Tag sind ein Datum, auch wenn das Modell sie zerlegt (seit 3.0.0)

- … nicht ganz als DATE: …
- kein Datum, trotzdem DATE: … …

### T-INFERENCE-Z24: «z.H. Frau T. Meier»: Initiale nach Anrede ist Person, «z.H. Frau» faellt weg (seit 3.1.0)

- … nicht als Person: …
- Anrede … bleibt ORG: …
- … steht mit ORG im Klartext da: …
- Kuerzel wurde Person: …

### T-INFERENCE-Z25: Initiale vor einem gefundenen Namen gehoert dazu (seit 3.1.0)

- Initiale bleibt stehen: …
- Anrede «M.» mitmaskiert: …
- Initiale ohne Anrede mitgenommen: …

### T-INFERENCE-Z26: Ein Name, den das Modell fuer eine Firma haelt, bleibt mit Firmen im Klartext maskiert (seit 3.1.0)

- Name als Firma bleibt offen: …
- eine Firma im Klartext wurde maskiert: …
- ohne Klartext-Art aendert sich der Tag: …
- Name in einer Firmenspanne bleibt offen: …
- Firma oder Kuerzel maskiert: …
- eine nackte Zahl wurde als Firma maskiert: …
- Personengewicht falsch: …

### T-INFERENCE-Z27: Dieselbe Person bekommt im ganzen Text denselben Platzhalter (seit 3.1.0)

- Rueckfuehrung falsch: …
- Brief de: …
- Brief it: …
- Martin ist einmal Vor- und einmal Nachname: bleibt
- Teil eines Vornamens mit Bindestrich steht offen: …
- Vornamen im Klartext decken einen Namen auf: …

### T-INFERENCE-Z28: Das Alter in Klammern hinter einem Namen (seit 3.1.0)

- Alter hinter dem Namen bleibt offen: …
- eine andere Zahl in Klammern wurde maskiert: …
- Alter im Klartext gewaehlt, trotzdem maskiert: …

### T-INFERENCE-Z29: Ausweiskategorie nach dem Etikett, Webadresse als Ganzes (seit 3.1.0)

- Kategorie offen: …
- keine Kategorie, trotzdem maskiert: …
- Webadresse nur in Teilen maskiert: …
- Webadressen im Klartext decken die Firma auf: …
- ein fehlendes Leerzeichen gilt als Webadresse

### T-INFERENCE-Z30: Verteiltes Gewicht und Vorname vor Nachname (seit 3.1.0)

- … …, Person …: …
- Vorname vor dem Nachnamen offen: …
- Firma mit Anhang als Name maskiert: …
- ein Firmenwort vor einem Namen gilt als Vorname: …

### T-INFERENCE-Z31: Ein Ort, den das Modell fuer eine Firma haelt, bleibt mit Firmen im Klartext maskiert (seit 3.1.0)

- Ort als Firma offen: …
- mehr als der Ort maskiert: …
- Orte sind im Klartext gewollt, trotzdem maskiert: …
- ohne Klartext-Art aendert sich der Tag: …

### T-INFERENCE-Z32: Personen zwischen Firmen in einem einzigen Treffer (seit 3.1.0)

- Person in der Firmenkette offen: …
- eine sichtbare Firma ging verloren: …

### T-INFERENCE-Z33: Grosse Tabellen: die Suche je Treffer geht nicht durch alle Token (seit 3.5.0)

- … Treffer statt 20000
- falsches Vertrauen
- Personengewicht am falschen Treffer
- 20000 Treffer brauchten … s

### T-INFERENCE-Z34: Gesperrt geschriebene Namen liest das Modell am Stueck (seit 3.5.0)

- Sperrung in …: …
- Karte falsch: …
- gesperrter Name offen: …
- Wert steht so nicht im Text
- Umgebung verschoben

### T-INFERENCE-Z35: Eine nackte Zahl bei einem Mengenwort ist keine Nummer (seit 3.5.0)

- … als …: …
- Aktennummer mit Etikett offen

### T-INFERENCE-Z36: Adressen mit der Hausnummer voran und mit Nummernwort sind ganz verdeckt (seit 3.5.0)

- …: … statt …

### T-INFERENCE-Z37: Zeitmarken in Untertiteln bleiben, die Uhrzeit im Text nicht (seit 3.5.0)

- …: … statt …

### T-INFERENCE-Z38: Feldnamen in JSON, XML, YAML und INI bleiben lesbar, ihre Werte nicht (seit 3.5.0)

- …: … statt …

### T-INFERENCE-Z39: Der hintere Teil von «Odermatt-Knie» ist eine Sache, der von «Meier-Zumsteg» ein Name (seit 3.5.0)

- …: …
- das Doppelwort blieb offen: …

### T-INFERENCE-Z40: Eine umgebrochene Nummer ist dieselbe Nummer (seit 3.5.0)

- zwei Nummern statt einer: …
- der Umbruch kommt nicht zurueck
- in einer Datei gilt die umgebrochene Fassung

### T-INFERENCE-Z42: Name vor «de Firma SA» und Spitaeler, wenn Firmen im Klartext bleiben (seit 3.5.0)

- … wird …

### T-INFERENCE-Z43: «von Muster Bau AG» ist eine Firma, «von Baden AG» ein Heimatort; Beschriftungen bleiben lesbar (seit 3.5.0)

- … wird …
- Firmen im Klartext: «Muster Bau AG» trotzdem verdeckt
- Firmen im Klartext: … wird …

## `tests/test_injector.py`

Test des Injektors (SPEC §8, §11).

### T-INJECTOR-1: Vollstaendigkeit

- unersetzte Slots: …

### T-INJECTOR-2: Round-Trip: sitzen die Spannen zeichengenau?

- … Spannen mit Rand- oder Leerzeichenfehler
- … ueberlappende Spannen

### T-INJECTOR-3: Decoys duerfen keine Spanne beruehren

- … Decoys ueberlappen mit Spannen
- nur … % der Beispiele haben Decoys

### T-INJECTOR-4: Erzeugte Identifikatoren bestehen ihre Pruefsumme

- …: … ungueltige im Trainingsset

### T-INJECTOR-5: Kohaerenz von PLZ und Ort innerhalb einer Adresse

- … von … Adressen mit unpassender PLZ/Ort-Kombination: …

### T-INJECTOR-6: Vielfalt der Namen

- nur … verschiedene Nachnamen
- haeufigster Name macht … % aus
- mit echten Nomenklaturen erwartet man viele Namen, gefunden: …
- der Notvorrat muss divers besetzt bleiben, gefunden: …

### T-INJECTOR-7: Gegenprobe: Recognizer gegen die Wahrheit des Injektors

- …: Recognizer findet nur … % der gesetzten

### T-INJECTOR-8: Schlaegt der Recognizer auf Decoys an?


### T-INJECTOR-9: Beide Namensreihenfolgen kommen vor

- keine einzige Vorlage schreibt Register-Reihenfolge
- keine einzige Vorlage schreibt natuerliche Reihenfolge
- Reihenfolge zu einseitig: … % Register-Reihenfolge

### T-INJECTOR-10: Berufe: {KOEDER} ist FULLNAME, jeder Koeder auch ein Beruf

- Probevorlage mit {KOEDER} liess sich nicht fuellen
- {KOEDER} muss FULLNAME taggen, ist …
- … Koeder fehlen in der Berufsliste: sie wuerden nur als Name gelernt

## `tests/test_jslint.py`

ESLint ueber die Oberflaeche (seit 2.8.0, Gemini Ge10, Qwen Qw2).

### T-JSLINT-1: Jeder Teil der Oberflaeche ist im Linter, und die Fassung ist fest

- index.html laedt zu wenige Teile: …
- tools/eslint.config.mjs nennt nicht eslint@…
- tools/eslint.config.mjs prueft no-undef oder no-redeclare nicht

### T-JSLINT-2: ESLint findet nichts


## `tests/test_labelvertrag_eingefroren.py`

Der Labelvertrag ist EINGEFROREN.

### T-LABELVERTRAG-EINGEFROREN-1: Der Hash des Labelvertrags

- Der Labelvertrag hat sich geaendert. eingefroren: … jetzt: … Damit ist JEDES bisher trainierte Modell unbrauchbar, der Ausgabekopf hat eine andere Groesse. War das Absicht? Dann den Grund festhalten, das Modell neu trainieren und den Hash HIER nachfuehren.

### T-LABELVERTRAG-EINGEFROREN-2: Umfang

- … Tags statt …
- … Labels statt …

### T-LABELVERTRAG-EINGEFROREN-3: Was NICHT eingefroren ist, bleibt aenderbar

- Tag mit Budget, aber ohne Schwelle: …
- eine Schwelle stammt weder aus einem Budget noch aus einer eingetragenen Ausnahme
- CANTON ist tag_only, auch `action` ist nicht eingefroren

### T-LABELVERTRAG-EINGEFROREN-4: Benutzerspezifische Tags stehen AUSSERHALB

- X_-Tags im Labelvertrag: …

### T-LABELVERTRAG-EINGEFROREN-5: Neue Tags sind ANGEHAENGT, nicht eingefuegt

- die ersten … Labels sind nicht mehr der Vertrag …: ein Tag wurde eingefuegt, umsortiert oder umbenannt

## `tests/test_langes_dokument.py`

Lange Dokumente: das Modell muss den SCHLUSS sehen, nicht nur den Kopf.

### T-LANGES-DOKUMENT-1: Der Quelltext schaltet die Abschneidung ab

- OnnxScorer schaltet die Abschneidung des Tokenizers nicht ab, alles ab Token 512 sieht das Modell nie
- OnnxScorer holt die Offsets MIT Sondertoken, dann zeigen sie auf Stellen, die es im Text nicht gibt
- Die gemeinsame Schleife (`_Laeufer`) setzt die Sondertoken nicht je FENSTER. Werden sie einmal fuer den ganzen Text gesetzt und danach geschnitten, bekommt jedes Fenster ausser dem ersten eine Eingabeform, die das Modell im Training nie gesehen hat

### T-LANGES-DOKUMENT-2: Der Tokenizer schneidet den Text nicht mehr ab

- der Tokenizer liefert … Token, abgeschnitten
- roh …, im Scorer …, no_truncation wirkt nicht

### T-LANGES-DOKUMENT-3: Ein Name am SCHLUSS wird gefunden, von jedem Laeufer

- …: das Vorkommen bei Zeichen … wurde NICHT gefunden, getroffen: …. Genau hier steht bei einer Mail die Signatur
- …: nur … von 3 Vorkommen gefunden

### T-LANGES-DOKUMENT-4: Beide Laeufer sehen dasselbe

- … findet am Schluss nichts

## `tests/test_mail.py`

Der Mail-Einleser: nur der Textinhalt, und nichts, was nur so aussieht.

### T-MAIL-1: Eine gewoehnliche Mail: Kopf und Rumpf, sonst nichts

- der Absender fehlt im Text
- der Betreff fehlt im Text
- der Rumpf fehlt im Text
- technische Kopfzeilen stehen im Text
- unerwartete Hinweise: …

### T-MAIL-2: ⚠️ Binaeres nach dem Textende wird abgeschnitten UND gemeldet

- der lesbare Teil ist mit weggefallen
- der Binaerteil steht noch im Text: …
- es wurde abgeschnitten, aber nicht gemeldet, ein leerer Befund ist keine Entwarnung
- es blieben … Zeichen stehen, erwartet unter 400

### T-MAIL-3: Ein Anhang wird uebersprungen, der Text bleibt

- der Textteil fehlt
- der Anhang steht im Text
- der uebersprungene Anhang wird nicht gemeldet

### T-MAIL-4: HTML wird entkleidet und als solches gemeldet

- der HTML-Text fehlt
- die HTML-Entitaet wurde nicht aufgeloest
- die Auszeichnung steht noch im Text
- der HTML-Rueckfall wird nicht gemeldet

### T-MAIL-5: ⚠️ Eine Mail OHNE Textteil erfindet keinen

- eine Mail ohne Textteil wird nicht gemeldet: …
- aus einem Bild wurde Text: …
- der fehlende Rumpf wird nicht gemeldet

### T-MAIL-6: ⚠️ Ein Outlook-.msg wird als OLE2 erkannt und gelesen

- …: ein kaputtes OLE2 wurde gelesen
- …: die Absage sagt nicht, was zu tun ist: …: …
- …: unerwartete Ausnahme …: …
- der UTF-16-Rumpf kommt nicht zurueck
- der Betreff kommt nicht zurueck
- eine fehlende Eigenschaft liefert nicht leer
- die 8-Bit-Fassung kommt falsch zurueck: …
- der Betreff steht nicht im Text: …
- der Absender fehlt
- der Rumpf fehlt
- unerwartete Hinweise: …
- der fehlende Textrumpf wird nicht gemeldet: …
- der Betreff ging mit verloren
- `serve.py` faengt `SystemExit` aus den Einlesern nicht, eine Absage wird dort zur 500

### T-MAIL-7: Echter Text wird NICHT angetastet

- … wurde angetastet: … Zeichen weg

### T-MAIL-8: ⚠️ .mbox, das dritte Format auf der Liste, nie geprueft

- eine mbox mit zwei Nachrichten ergab …
- das Format heisst nicht mbox
- beide Nachrichten tragen dieselbe Kennung
- die Nachrichten sind nicht durchnummeriert: …
- der Betreff steht nicht in der Kennung
- die Rumpftexte sind vertauscht oder fehlen
- die Absenderadresse fehlt im Text, sie waere unmaskierbar
- eine leere mbox erfindet Nachrichten
- eine .eml unter .mbox-Namen wird stillschweigend gelesen, dann haengt das Ergebnis am Dateinamen statt am Inhalt
- filter_document laeuft ueber eine leere Sammeldatei wortlos hinweg
- der Server meldet eine textlose Datei nicht mehr

### T-MAIL-9: Gegenpruefung 27.11.2026: alle Textteile, weitergeleitete Mail, .msg-Datum

- zweiter Klartextteil fehlt: …
- weitergeleitete Mail fehlt: …
- Klartext hinter HTML verworfen: … …
- .msg-Datum nicht gelesen: …

### T-MAIL-10: Reply-To, Sender und Bcc; Binaeres ohne Endung

- Kopfzeilen fehlen: …
- …: Binaeres als Text gelesen
- …: falscher Grund …
- UTF-16 mit BOM gilt als binaer

### T-MAIL-11: Gegenpruefung 28.11.2026 (Schwerpunkt mail)

- weitergeleitete HTML-Mail fehlt: …
- Kalender fehlt: …
- namenloser Anhang still: …
- zweite To- oder Resent-Zeile fehlt: …
- 8-Bit-Kopfzeile: …
- HTML … -> …
- cp1252 als iso-8859-1: …
- gemischte Kodierung: …
- gemischt ohne Hinweis: …
- Binaeres im ersten Teil schneidet den zweiten ab: …
- base64-Weiterleitung: …
- .mbox mit BOM: …
- .msg: … fehlt in …
- .msg: Exchange-Pfad statt SMTP: …
- .msg: Anhang nicht gemeldet: …

### T-MAIL-12: Gegenpruefung 28.11.2026: HTML5-Kopf, Attribute, Alternativen, Berichte, Kopfzeilen

- HTML5 ohne </head> verliert den Rumpf
- Attribute fehlen: …
- leerer Klartext verdraengt HTML: …
- Kalender in alternative fehlt: …
- Unzustellbarkeitsmeldung: …
- gemischte Kopfzeile oder Umschlag: …
- QP-Weiterleitung verliert Kopf oder Rumpf: …

### T-MAIL-13: Letzte Gegenpruefung 28.11.2026: benannter Klartext, rfc822-headers, ungeschlossener Titel

- benannter Klartext verliert den Rumpf: …
- rfc822-headers: …
- ungeschlossener Titel verschluckt den Rumpf
- … fehlt: …
- Visitenkarte in alternative fehlt: …
- QP-Kopf nicht entschluesselt: …

### T-MAIL-14: Gegenpruefung 28.11.2026 (mittel): .eml mit UTF-8-BOM

- .eml mit BOM roh gelesen: …
- Anhang nicht gemeldet: …

### T-MAIL-15: Gegenpruefung 5.12.2026 (G3): unlesbare Weiterleitung wird gemeldet

- unlesbare Weiterleitung ohne Hinweis: …
- mbox weicht von mailbox ab (… statt …): …
- Inhalt der falsch erklaerten HTML-Seite fehlt: …
- HTML-Seite als text/plain bleibt roh: …
- Klartext wurde entkleidet: …
- sieht_aus_wie_html(…) nicht …
- 200 000 Kommentaranfaenge brauchen ueber 2 s

### T-MAIL-16: UTF-8 mit falscher Angabe des Zeichensatzes (seit 3.5.0)

- … als … falsch gelesen

## `tests/test_masking.py`

Test von Maskierung, Propagation und Rückführung.

### T-MASKING-0: Ohne eigenen Punkt

- Rueckfuehrung ist nicht zeichengenau

### T-MASKING-1: Round-Trip zeichengenau: …


### T-MASKING-1B: Jeder Platzhalter des Packs passt auf PLACEHOLDER_RE

- nicht rueckwandelbar: …
- … wird faelschlich als Platzhalter gelesen
- zu wenig propagiert: …
- nacktes 'Meier' steht noch im maskierten Text

### T-MASKING-2: Propagation: … zusaetzliche Spannen, kein 'Meier' mehr im Text: …

- Meier-Varianten haben verschiedene Gruppennummern: …
- Rita Bertschi muesste eine eigene Nummer haben

### T-MASKING-3: Koreferenz: Meier-Varianten …, zweite Person …

- Heimatort steht noch im Klartext
- Heimatort-Platzhalter fehlt
- Wohnort wurde nicht maskiert

### T-MASKING-4: Heimatort und Wohnort beide maskiert: …

- Rechtsverweis wurde angetastet

### T-MASKING-5: Rechtsverweis unberuehrt: OK

- unbekannter Platzhalter muesste stehen bleiben
- strict=True haette werfen muessen

### T-MASKING-6: Erfundener Platzhalter: bleibt stehen, strict wirft: …

- Round-Trip ueber Zeilenumbruch fehlgeschlagen

### T-MASKING-7: Zeilenumbruch in Entitaet: …

- … Abweichung(en) zwischen bisect und Durchlauf

### T-MASKING-8: Belegung: bisect == Durchlauf in 1200 Faellen: …

- Wortsuche findet anderes: … …
- nur … Funde verglichen
- … Muster gebaut statt nur der vorkommenden
- Werte laesst sich aendern, der gemerkte Suchplan waere falsch
- Weiterverfolgen: …

### T-MASKING-9: Viele Werte in einem Lauf, … Funde wie bisher: …


### T-MASKING-12: Belegung.luecken: die freien Stuecke einer Spanne

- …

## `tests/test_mischdateien.py`

Gemischte Dateien ganz durch den Dienst: Text, Bilder und Tabellen (seit 3.5.0).

### T-MISCHDATEIEN-1: Lesen, maskieren, bauen und zurueck: kein Name offen, Bilder und Tabellen heil

- … …: …
- …: kein Name im Woerterbuch

### T-MISCHDATEIEN-2: Die Probedateien sind jedes Mal dieselben

- zwei Laeufe, zwei Dateien: Messungen nicht vergleichbar

### T-MISCHDATEIEN-3: Die Pruefung selbst schlaegt an

- ein unmaskiertes PDF faellt nicht auf
- ein schwarzes Foto faellt nicht auf
- ein unmaskiertes Word faellt nicht auf
- ein halbes Word faellt nicht auf
- ein anderer Text faellt nicht auf
- die Zeile eines Bilds gilt als stehen gebliebener Wert

### T-MISCHDATEIEN-4: Langsamer oder nicht

- …: nicht … Befund(e)
- verglichen wird nicht mit der letzten gruenen Fassung
- verglichen wird nicht mit der letzten Fassung
- die Grenze fuer geschwaerzte Fotos stimmt nicht
- ein offener Name gilt als Fleck
- der Nachweis gilt fuer einen roten oder fremden Stand

## `tests/test_modell.py`

Das Nachladen des Modells, ohne Netz, ohne Fenster, ohne 1,2 GB.

### T-MODELL-1: Ein vollstaendiges Modell wird gefunden, ein halbes nicht

- ein LEERES Verzeichnis gilt als Modell
- vier von fuenf Dateien gelten als vollstaendiges Modell, dann startet das Werkzeug in ein Modell hinein, das es nicht gibt
- fuenf von fuenf gelten NICHT als Modell

### T-MODELL-2: Geholt wird nur auf Befehl, und dann vollstaendig

- nach dem Holen fehlt etwas
- … kam anders an, als es abgeschickt wurde
- die Anzeige sah nicht alle Dateien: …

### T-MODELL-3: Eine falsche Pruefsumme bleibt NICHT liegen

- eine falsche Pruefsumme wurde angenommen
- abgewiesen, aber mit falschem Grund: …
- die verworfene Datei liegt trotzdem da
- eine `.teil`-Datei ist liegengeblieben
- das halbe Verzeichnis gilt als fertiges Modell, beim naechsten Start liefe die Erkennung darauf los

### T-MODELL-4: Eine fehlende Quelle bricht ab, statt Leeres abzulegen

- eine unerreichbare Quelle wurde nicht gemeldet
- `.teil` liegengeblieben
- leeres Verzeichnis gilt als Modell

### T-MODELL-5: Ein Abbruch mittendrin laesst nichts Halbes zurueck

- der Abbruch wurde nicht beachtet
- anderer Grund als Abbruch: …
- `.teil` nach Abbruch liegengeblieben
- nach Abbruch gilt es als Modell

### T-MODELL-6: Ein zweiter Anlauf holt nur, was fehlt

- der zweite Anlauf blieb unvollstaendig
- die grosse Datei wurde ein zweites Mal geholt, obwohl sie stimmte

### T-MODELL-7: `pruefe()` findet eine veraenderte Datei

- ein sauberes Modell wird bemaengelt: …
- eine veraenderte Datei faellt nicht auf

### T-MODELL-8: Das Manifest im Pack ist lesbar und deckt alle Pflichtdateien

- das Manifest kennt nicht alle Pflichtdateien: …
- die Quelle hat keine Stelle fuer den Dateinamen: …
- die Quelle zeigt nicht auf einen festen Commit: …
- …: das Modell … liegt noch nicht auf Hugging Face (Commit aus Nullen)
- das Manifest meldet … Bytes, das ist kein Modell dieser Bauart

### T-MODELL-9: Der Ort ist NICHT ~/.config/

- das Modell landet unter .config: …
- das Modell landet nicht im Datenverzeichnis: …

### T-MODELL-9B: Ein Netzfehler sagt, wo zu suchen ist

- …: …
- HTTP … steht nicht im Satz: …
- ein Ausfall ohne HTTP-Antwort wird nicht als solcher benannt
- 404 bekommt denselben Satz wie 401, dann sagt er nichts

### T-MODELL-9C: Jeder geworfene Schluessel steht in allen vier Sprachen

- core/modell.py wirft keine Schluessel mehr, dann steht die Uebersetzung wieder still
- …: fuer … gibt es keinen Satz, der Anwender saehe den deutschen Rohtext
- fuer … gibt es einen Satz, aber niemand wirft sie
- HTTP … -> …, erwartet …
- der deutsche Satz zu HTTP … nennt die Zahl nicht

### T-MODELL-10: Die Windows-Wege laufen, auf dieser Maschine nachgeprueft

- …: es laeuft schon, bevor etwas horcht
- …: der Horcher kam nicht auf
- …: der laufende Horcher wird nicht erkannt, dann gehen zwei Fenster auf
- …: das Zeichen kam nicht an, das erste Fenster kaeme nicht nach vorne
- der Windows-Weg schreibt keine Portnummer hin
- eine Portdatei ohne Horcher gilt als laufende Anwendung
- die Leiche wurde nicht weggeraeumt, `horche()` koennte danach nicht binden

### T-MODELL-11: Die Orte stimmen auf beiden Plattformen

- Windows: die Einstellungen landen nicht in APPDATA: …
- Windows: die Einstellungen landen in ~/.config, dort sucht kein Windows-Programm, und keine Sicherung erfasst es
- Windows: das Modell landet im wandernden Profil: …
- XDG_CONFIG_HOME wird unter Windows ignoriert, dann greift keine Wache mehr an den Einstellungen vorbei

### T-MODELL-12: Ein Modell wird nur aus safetensors und ohne Hub-Rechenkerne geladen

- …: from_pretrained ohne use_safetensors=True
- …: from_pretrained ohne use_kernels=False
- nur … Aufrufe gefunden, 2+ erwartet, dann sucht die Wache an der falschen Stelle

### T-MODELL-13: Die Referenz der Mac-Pakete gehoert zum ausgelieferten Modell

- tests/referenz_mac/referenz.json gehoert zu …, ausgeliefert wird …. Neu anlegen: tools/paket/referenz_pruefen.py --anlegen (Server ohne eigene Regeln)

### T-MODELL-14: Gegenpruefung 28.11.2026: ein Download bricht ab, sobald er groesser ist als angekuendigt

- ein zu grosser Download wird angenommen
- falscher Grund: …
- vor dem Abbruch … Bytes gelesen

### T-MODELL-15: Gesamtanalyse 1.12.2026 (G11): Vertrag streng, kleine Dateien beim Start

- label_hash=…: … statt …
- echtes Modell als beschaedigt gemeldet
- fehlende Gewichte nicht gemeldet
- ausgetauschte Gewichte nicht erkannt
- echte Gewichte als beschaedigt gemeldet
- Aenderung nicht erkannt: …
- falsche config.json nicht erkannt: …
- fremder Modellname geprueft

### T-MODELL-16: Strategiebericht S4: das Modell kommt nur ueber https (Probeserver: 127.0.0.1)

- Manifest-Quelle nicht https: …
- …: geholt statt abgewiesen
- …: falscher Grund …
- trotz Abweisung etwas geschrieben

### T-MODELL-17: Ein ONNX-Modell startet nur mit stimmenden Pruefsummen (seit 2.10.0, S12)

- ohne Pruefsummen nicht abgelehnt: …
- frisch geschrieben, trotzdem Schaden: …
- ausgetauschte Gewichte nicht bemerkt
- fehlende Datei nicht bemerkt
- app/serve.py startet ONNX ungeprueft
- app/serve.py laedt ONNX, bevor die kleinen Dateien gegen das Manifest geprueft sind
- build_release.py schreibt keine Pruefsummen

### T-MODELL-18: Ohne torch wird das ONNX-Modell geholt, daneben und geprueft (seit 3.0.0, S12)

- mit torch trotzdem ONNX gewaehlt
- ohne torch nicht ONNX: …
- vor dem Holen schon gefunden
- Groesse falsch
- falscher Ort: …
- nach dem Holen nicht gefunden: …
- Pruefsummen nach dem Holen falsch: …
- Probe falsch gebaut
- getauschte Gewichte samt Liste nicht bemerkt: …
- klein prueft die grosse Datei oder uebersieht die Liste
- klein uebersieht einen getauschten Tokenizer
- gross prueft mehr als die Gewichte
- nach dem Zuruecklegen Schaden
- mit torch das nachgeholte ONNX genommen
- halber ONNX-Teil angenommen
- app/fenster.py sucht ohne den ONNX-Weg

### T-MODELL-19: Die Wortschatz-Tabelle wird halb so gross und rechnet dasselbe (seit 3.5.0)

- eine nicht gerundete Tabelle wurde mit Verlust halbiert
- Abbruch ohne Weg: …
- Abbruch liess eine andere Datei zurueck
- nach dem Halbieren andere Ergebnisse
- nicht kleiner: … -> …
- Dateien heissen anders als im Manifest

### T-MODELL-20: Reisst die Verbindung ab, geht der Download an derselben Stelle weiter (seit 3.5.0)

- 503 und 429: …, …
- Abriss: …, …
- Abriss ohne Range: …, …
- immer Abriss: …, …, …
- 404 nochmals versucht: …, …
- ohne Verbindung: …
- Abbruch in der Pause: …, …
- wartet, obwohl es nichts zu warten gibt

## `tests/test_oberflaeche.js`

Die Oberflaechenlogik gegen eine strenge DOM-Attrappe.

### T-OBERFLAECHE-0: Ohne eigenen Punkt

- kein Horcher auf ablage/drop
- Element … nicht auffindbar
- kein Horcher auf …/…

### T-OBERFLAECHE-1: Alle Knoepfe sind verdrahtet

- … hat keinen Horcher

### T-OBERFLAECHE-2: Der Startbildschirm wird verborgen, nicht entfernt

- Startbildschirm wurde entfernt statt verborgen
- start-lage ist nach dem Start nicht mehr erreichbar

### T-OBERFLAECHE-3: «Beispiel» fuellt Spalte 1 und schaltet MASKIEREN frei

- Zeichenzahl steht auf …
- MASKIEREN bleibt gesperrt

### T-OBERFLAECHE-4: MASKIEREN ruft die Kette, nicht den Browser

- keine Anfrage an /api/anonymisieren
- Text nicht mitgeschickt
- Woerterbuch nicht angefordert

### T-OBERFLAECHE-5: Kein Vokabularschalter, keine Plakette «Lokal»

- der Schalter des Vokabulars ist wieder im HTML
- die Plakette «Lokal» steht wieder an einer Kachel

### T-OBERFLAECHE-6: Jeder Lauf verlangt ein Woerterbuch

- die Anfrage verlangt kein Woerterbuch

### T-OBERFLAECHE-7: «Kopieren und öffnen» sendet nichts, sondern oeffnet

- «Kopieren und öffnen» hat eine Anfrage an den Server geschickt
- window.open …x aufgerufen statt einmal
- keine Fenstergroesse angegeben
- ohne noopener geoeffnet
- Zwischenablage traegt nicht Prompt und Anhang

### T-OBERFLAECHE-8: Spalte 3 ist immer da, kein Ein- und Ausklappen mehr

- Schiene oder Klappknopf wieder im HTML
- das Blatt kennt die Klappe wieder
- die Uebernahme setzt wieder `drei`

### T-OBERFLAECHE-9: Zurueck geht es ueber 04, ohne Schalter «Weg zurück»

- der Schalter «Weg zurück» oder sein Feld ist wieder im HTML
- kein Aufruf von /api/zurueckwandeln
- Bereich 05 bleibt leer

### T-OBERFLAECHE-10: Nicht zugeordnete Platzhalter werden ANGEZEIGT

- der offene Platzhalter steht nirgends in der Anzeige
- der Hinweis des Servers wird verschwiegen

### T-OBERFLAECHE-11: Der Sendeknopf flackert nicht zwischen drei Texten

- nach dem Klick steht «…»
- Neuzeichnen ueberschreibt zu «…»

### T-OBERFLAECHE-12: Einstellungen: oeffnen, Tags, Regeln

- Einstellungen gehen nicht auf
- die YAML-Regeln werden nicht geladen
- CANTON laesst sich umlegen, obwohl es tag_only ist
- NATIONALITY ist nicht als bsPD gekennzeichnet
- der Farbpunkt in der Tagwolke ist ungefaerbt
- bsPD ohne ⚠, der gestrichelte Rand las sich wie ein hoeherer Knopf
- die Bezeichnung fehlt im Knopf, 45 Abkuerzungen sind keine Wahl
- … Gruppen gezeichnet, mindestens 2 erwartet
- ORG hat keinen Schalter
- ORG im Klartext ohne Hinweis auf lesbare Namen: …
- nach Nein trotzdem gespeichert
- nach Ja wird ORG nicht gespeichert

### T-OBERFLAECHE-13: Abgelehnte Regeln werden GEMELDET, nicht verschluckt

- der Grund steht nicht da: …
- die Ablehnung sieht aus wie Erfolg

### T-OBERFLAECHE-14: Kontextmenue: Maske entfernen und Tag setzen

- die Attrappe liefert keinen Platzhalter zum Korrigieren
- maskeEntfernen meldet Misserfolg
- der Platzhalter steht noch im Text
- der Originalwert wurde nicht eingesetzt
- der Woerterbucheintrag lebt weiter
- wertMaskieren meldet Misserfolg
- der Wert steht noch im Klartext
- keine Fundstelle mit der Quelle «manuell»
- eine Handmaskierung traegt ein Vertrauen

### T-OBERFLAECHE-15: Maskieren trifft nur ganze Woerter

- «Berner» wurde zerlegt: …
- beide «Bern» haetten ersetzt werden muessen: …
- «Meiers» wurde zerlegt: …

### T-OBERFLAECHE-16: Mehrteilige Namen gehen als Ganzes

- nicht maskiert: …
- Reste geblieben: …

### T-OBERFLAECHE-16B: Von Hand maskieren laesst bestehende Platzhalter heil

- Platzhalter beschaedigt: …
- [ORG_1] beschaedigt: …

### T-OBERFLAECHE-17: Der Rand zeigt auf Arbeit, nicht auf Sicherheit

- model ist nicht ausgezogen: …
- checksum ist nicht zurueckgenommen: …
- regex ist nicht zurueckgenommen: …
- manuell hebt sich nicht ab: …

### T-OBERFLAECHE-18: Ein Platzhalter wird nie zweimal vergeben

- ein Platzhalter kommt doppelt vor

### T-OBERFLAECHE-19: Mehrfaches Zeichnen bricht nicht ab


### T-OBERFLAECHE-20: Das Vokabular ueberlebt einen Rundlauf

- Kennung fehlt in der Datei
- der maskierte Text fehlt in der Datei
- … statt … Eintraege
- der maskierte Text kam nicht mit
- ein Wert hat sich beim Rundlauf veraendert
- alte Spannen ueberlebten das Einlesen

### T-OBERFLAECHE-21: Eine fehlerhafte Datei wird GANZ abgewiesen

- … wurde durchgelassen
- eine gueltige Datei wurde abgewiesen
- VOK_PH_RE merkt sich lastIndex
- Vornamensform abgewiesen
- Benutzerregel abgewiesen
- Anhang durchgelassen

### T-OBERFLAECHE-22: Kein Beschriftungsschluessel doppelt

- …: I18N nicht gefunden
- …: nur … Schluessel gefunden
- …: doppelter Schluessel …

### T-OBERFLAECHE-23: Vorlagen: filtern, waehlen, loeschen

- … Vorlagen geladen, 1 erwartet
- Vorlage fehlt in der Liste
- kein Papierkorb neben dem Eintrag
- kein Hinweis, dass nichts passt
- das Feld selbst wurde nicht gefuellt
- die Wahl wurde nicht gemerkt, sie ist der Namensvorschlag beim naechsten Speichern
- Menue blieb offen

### T-OBERFLAECHE-24: Ein neuer Dienst ist SOFORT im Sendeknopf

- Menue hat … Eintraege, … erwartet

### T-OBERFLAECHE-25: Abgelehnte Einstellungen schliessen den Dialog NICHT

- Dialog schloss trotz abgelehnter Einstellungen
- Dialog schloss auch mit gueltigem Stand nicht

### T-OBERFLAECHE-26: Jeder Tag hat eine Gruppe, und die Gruppen kommen vom Pack

- … Tags in den Gruppen des Packs, 47 erwartet
- Gruppen der Oberflaeche … != Pack
- GRUPPE_VON ordnet nicht wie der Pack
- «Haeufig» kommt nicht vom Pack: …
- eigene Farben kommen nicht vom Pack: …
- oberflaeche.yaml nennt Paletten, die grund.js nicht kennt: …

### T-OBERFLAECHE-27: Der gewaehlte Dienst wird sofort gemerkt

- Dienst ist …
- der Wechsel wurde nicht gesichert

### T-OBERFLAECHE-28: Keine festen Pixel fuer Groessen im CSS

- … feste Groesse(n): …
- … Wortmarken in --font-marke, 5 erwartet
- die Wortmarke steht nicht mehr in Barlow Condensed
- die Wurzelgroesse haengt nicht an --skala

### T-OBERFLAECHE-29: Ablegen LIEST, es maskiert nicht

- Ablegen hat trotzdem maskiert (/api/anonymisieren gerufen)
- Spalte 1 traegt nicht den gelesenen Text
- Bereich 02 ist gefuellt, obwohl nur gelesen wurde
- MASKIEREN ist nach dem Ablegen nicht bereit

### T-OBERFLAECHE-30: Getippter Text ueberlebt ein Ablegen nicht ungefragt

- keine Rueckfrage vor dem Verwerfen
- der getippte Text ist weg, obwohl abgelehnt wurde
- nach Ja wurde nicht gelesen

### T-OBERFLAECHE-31: Die Oberflaeche schickt keine Datei mehr an die Kette

- eine Datei geht anders als ueber maskiereWord (als=docx) an /api/anonymisieren
- Stellen bauen ein FormData, sechs erwartet (lesen, entsperren, Word maskieren, Word holen, Rueckweg, Meldung)
- ablegen() maskiert

### T-OBERFLAECHE-32: Die Fassung bleibt sichtbar, und ohne Attrappe

- die nachgebaute Titelleiste ist zurueck
- der APP/WEB-Umschalter ist zurueck, er blendete nur die Attrappe ein und aus
- kein Element `version` mehr im HTML
- im HTML steht eine feste Fassungsnummer

### T-OBERFLAECHE-33: Zahnrad und Einklappen fluchten am rechten Rand

- Innenabstand nicht gefunden: Kopfzeile …, Bereich …
- Kopfzeile haelt rechts …, .bereich-kopf …, das Zahnrad flieht nicht mehr mit «Einklappen»
- das Zahnrad steht wieder vor den Sprachknoepfen, also nicht aussen

### T-OBERFLAECHE-34: Der Knopf «Vokabular einpflegen» steht links

- der Fuss von 04 ist nicht linksbuendig
- `.weit` schiebt den Knopf weiter nach rechts

### T-OBERFLAECHE-35: Beim Ziehen dunkelt die Seite ab, die Flaeche bleibt hell

- kein Element `ziehschleier` im HTML
- kein Horcher auf dem Dokument fuer `dragover`
- `dragover` mit Datei wird nicht verhindert
- der Schleier bleibt verborgen
- der Koerper traegt die Klasse `zieht` nicht
- auch gezogener Text wird verhindert, das ist zu viel
- ein Ablegen neben der Flaeche wird nicht verhindert, der Browser oeffnet die Datei und die Oberflaeche ist weg
- der Schleier bleibt nach dem Ablegen
- die Klasse `zieht` bleibt am Koerper haengen
- der Schleier faengt Zeiger ab
- `[hidden]` ist nicht mit `display: none` abgesichert, eine spaetere `display`-Regel schlaegt es sonst

### T-OBERFLAECHE-36: Der Fortschritt zeigt Gemessenes, nicht Gefuehltes

- niemand fragt /api/fortschritt
- der Fortschritt wird mit setInterval geholt
- kein Element `lauf` im HTML
- der Balken bleibt verborgen
- ohne Zahl taeuscht der Balken eine Strecke vor
- mit Zahl wandert der Balken immer noch
- statt 23%
- restWort rundet auf null Sekunden
- der Balken bleibt nach dem Lauf stehen
- eine spaete Meldung macht den Balken wieder sichtbar, genau der Fehler beim Beispieltext
- auch eine spaete Meldung MIT Zahlen zeigt den Balken wieder
- … steht …x, viermal erwartet

### T-OBERFLAECHE-37: Leeren und Kopieren sind sichtbar und sagen, was sie tun

- die Knoepfe stehen wieder auf weissem Grund
- der Rand ist wieder zu blass
- kein gruenes Zeichen beim Kopieren
- kein rotes Zeichen beim Leeren
- nur … Knoepfe im Feld gefunden
- … leert, traegt aber nicht \`loeschen\`
- … kopiert, traegt aber nicht \`kopieren\`
- … oeffnet das Feld, traegt aber nicht `bearbeiten`
- … faerbt sich rot, leert aber nichts
- … faerbt sich gruen, oeffnet aber nichts
- «Bearbeiten» traegt wieder eine eigene Dauerfarbe
- `.imfeld.bearbeiten.aktiv` steht vor `.imfeld.aktiv`, bei gleicher Spezifitaet gewinnt dann das Grau

### T-OBERFLAECHE-38: Die dritte Spalte fuellt sich nicht von selbst

- es wurde gar nicht maskiert
- der maskierte Text steht in Spalte 3, ohne dass jemand uebernommen hat
- der gemessene Wert landet nicht in `--rollbalken`
- nach der Uebernahme steht der Text immer noch nicht da
- nach einem neuen Lauf steht der alte Text weiter in Spalte 3
- «Neu» nimmt die Uebernahme nicht zurueck
- … Sprachen mit hinausLeer statt 4

### T-OBERFLAECHE-39: Der Dienstname im Sendeknopf ist fett, und kein HTML

- … fette Teile im Sendeknopf statt genau einem
- der fette Teil ist leer
- nur … Stueck(e) im Knopf, der Text um den Namen fehlt
- es gibt wieder eine `innerHTML`-Stelle in der Oberflaeche

### T-OBERFLAECHE-40: Zwei Stufen: drei Spalten oder alles untereinander

- die feste Mindestbreite von 980 px ist zurueck
- … Umbruchpunkte, mindestens 1 erwartet
- ein Umbruchpunkt steht in … statt in em
- dem Kasten … fehlt die Kennung
- … hat order …, … erwartet
- nebeneinander wird gesprungen, dort sieht man den naechsten Kasten ohnehin
- untereinander wird NICHT gesprungen (…)
- die Bewegung haengt wieder an `behavior: "smooth"`
- es gibt keine eigene Bewegung mehr
- die Bewegung bremst nicht ab (kubisch auslaufend)
- ohne `requestAnimationFrame` gibt es keinen Rueckfall
- der Klappknopf des Vokabulars ist wieder im HTML
- das Blatt kann das Vokabular wieder zuklappen

### T-OBERFLAECHE-41: «Neu» leert das GANZE Formular, und fragt vorher

- «Neu» fragt nicht nach
- trotz Nein wurde der Prompt geleert
- Spalte 1 nicht geleert
- der maskierte Text blieb stehen
- der Prompt blieb stehen
- die Antwort aus 04 blieb stehen
- der finale Text blieb stehen
- «Prompt & maskierter Text» steht nach «Neu» nicht offen
- die Hinweistafel in 02 blieb offen
- offene Rubriken im Rechtsklickmenue ueberleben «Neu»
- Suchwort oder Filter ueberleben «Neu»
- die vergroesserte Kachel bleibt nach «Neu» gross
- allesLeeren() setzt Suchwort oder Vorlagenfilter nicht zurueck
- die gewaehlte Vorlage steht noch im Feld
- das Prompt-FELD wurde nicht geleert, nur der Zustand
- die Vorlagenliste ist verschwunden
- die Regel fuer den unteren «Neu» ist zu unspezifisch, `button.tat` gewinnt dann
- der Knopf unten leert nicht dasselbe wie der oben
- nach «Neu» steht die Seite auf … statt oben

### T-OBERFLAECHE-42: Der Speichern-Knopf schrumpft, ohne stumm zu werden

- es gibt keinen Behaelter, dann misst die Regel das Fenster statt den Platz

### T-OBERFLAECHE-43: Der Abstand der Feldknoepfe haengt am Rollbalken

- `.feldknoepfe` gibt es nicht mehr
- die alte geratene Zahl ist zurueck
- die Breite wird nicht mehr gemessen

### T-OBERFLAECHE-44: Die Kopfzeile wirft einen Schatten, sobald gerollt ist

- niemand horcht auf das Rollen des Rasters
- am Seitenanfang wirft die Kopfzeile schon einen Schatten
- nach dem Rollen fehlt der Schatten
- der Schatten bleibt haengen, wenn wieder ganz oben
- gestapelt fehlt der Schatten nach dem Rollen der Seite
- gestapelt bleibt der Schatten haengen
- die Klasse `gerollt` wirft keinen Schatten
- gestapelt rollt weiterhin das Raster, der Fuss bleibt kleben
- die Kopfzeile hat keinen Stapelkontext, der Schatten liegt dann unter dem Inhalt

### T-OBERFLAECHE-45: Tooltip mit dem Wort nur, wenn das Wort versteckt ist

- nur … Knoepfe gefunden, die Attrappe liefert wohl keine
- knopf-neu fehlt oder hat einen eigenen Titel
- das Wort steht da und wird trotzdem als Tooltip wiederholt
- ein gekuerzter Knopf hat keinen Tooltip
- der Tooltip bleibt, wenn das Wort wieder steht

### T-OBERFLAECHE-46: Gedreht wird nur, was eine Richtung meint

- es wird wieder JEDES Zeichen in einem `.tat`-Knopf gedreht
- die Drehung haengt nicht an `.richtung`
- … Zeichen als Richtung ausgezeichnet, 3 erwartet
- der Pfeil des Ausklappmenues gilt wieder als Richtungspfeil

### T-OBERFLAECHE-47: Hinweise des Servers folgen der Sprache der Oberflaeche

- unter it steht der deutsche Satz
- kein Rueckfall auf `text`
- alte Form verschwindet
- Schluessel nicht lesbar

### T-OBERFLAECHE-48: Das Kontextmenue bleibt beim Aufklappen, wo es ist

- die Hoechstbreite kommt nicht aus dem CSS, zwei Verwalter
- das Neuzeichnen beim Aufklappen haelt die Lage nicht fest
- `lageBehalten` wird nicht ausgewertet
- nach dem Festnageln wird nicht neu gemessen
- das Feldmenue erbt die Breite des Tagmenues

### T-OBERFLAECHE-49: Das Feldmenue trifft ein Wort auch ohne Markierung

- Wortanfang trifft nicht
- Wortende trifft nicht
- das getroffene Wort wird nicht markiert, keine Rueckmeldung
- die Sinnbilder werden nicht ueber createElementNS gebaut

### T-OBERFLAECHE-50: Der Sendeknopf sagt im Tooltip, dass der Text das Geraet verlaesst

- …: der Tooltip beginnt nicht mit «Verlaesst Ihr Geraet»: …
- …: der Tooltip nennt den Dienst nicht: …
- der Hinweis steht wieder als eigene Zeile ueber dem Sendeknopf

### T-OBERFLAECHE-51: Die Hoehe misst, was auf dem Handy wirklich da ist

- body misst nicht in dvh, oder ohne Rueckfall auf vh
- Reihenfolge der Rueckfaelle stimmt nicht
- der unterste Fuss haelt keinen Abstand zur Gestenleiste

### T-OBERFLAECHE-52: Der Gruppenkopf teilt seinen Klassennamen mit niemandem

- der Gruppenkopf traegt wieder `offen`
- das CSS kennt `aufgeklappt` nicht
- die alte Regel auf `.offen` steht noch da
- die rote Warnbox hat ihren Rand verloren, dann stimmt die Erklaerung von 8.6 nicht mehr

### T-OBERFLAECHE-53: Der reservierte Rollbalkenstreifen steht nur, wo er wirkt

- das Tagmenue hat keinen Streifen, dann springt es beim Aufklappen wieder
- die Klasse wird nicht gesetzt und wieder weggenommen
- die Vorlagenliste kennt `rollend` nicht

### T-OBERFLAECHE-54: Der Rollbalken laesst die runden Ecken frei

- die Laufbahn ist nicht durchsichtig
- der Griff ist nicht gerundet
- Firefox bekommt keine durchsichtige Laufbahn
- die Balkenbreite wurde angetastet, `--rollbalken` stimmt dann nicht mehr
- `scrollbar-width: thin` aendert die Breite in Firefox

### T-OBERFLAECHE-55: Bereich 05 ist ein Feld, und was drin steht, wird kopiert

- Bereich 05 ist kein Textfeld
- Bereich 02 ist nicht anwaehlbar
- … ohne Namen fuer Bildschirmleser (…)
- Dienste: Feld ohne Namen fuer Bildschirmleser oder fest deutsch
- Vokabular: Wertfeld oder Kreuz ohne Namen fuer Bildschirmleser
- `finalText()` fehlt
- Herunterladen nimmt nicht den Feldinhalt
- Kopieren nimmt nicht den Feldinhalt
- der doppelte Kopieren-Knopf in 05 ist wieder da

### T-OBERFLAECHE-56: Die Meldungen unter 02 stehen auf einer Zeile

- die Meldungen werden nicht zusammengezogen
- die Warnung hat ihre eigene Zeile verloren
- die Textsuche auf den Satzanfang steht wieder da
- es wird nicht nach dem Schluessel gefragt

### T-OBERFLAECHE-57: Das Burgermenue holt seine Adressen aus EINER Datei

- die Adressdatei ist leer
- … fehlt in …
- die Oberflaeche weiss nicht, wo sie laeuft
- der Eintrag `selbst` haengt nicht am eigenen Fenster
- «Im Browser oeffnen» ist im Fenster wieder ein Verweis auf die eigene Adresse
- der Knopf ruft die Bruecke nicht
- … hat kein Zeichen in adressen.json
- … zeigt auf das Zeichen «…», das es in MENUEBILDER nicht gibt
- das Zeichen «…» wird von keinem Eintrag benutzt
- das Zeichen «…» hat keine Pfade
- «…» traegt etwas anderes als einen Pfad: …
- das Burgermenue baut keine <…> mehr, die Wache ist alt
- <…>-Eintraege im Burgermenue faerben sich beim Ueberfahren nicht

### T-OBERFLAECHE-58: Die rote Spalte spricht rot, ausser bei den Feldknoepfen

- der Farbblock der roten Spalte fehlt
- der aktive Rahmen traegt wieder eine feste Farbe
- ohne Spalte fehlt die gruene Vorgabe fuer --fokus
- fehlt
- die Feldknoepfe werden mitgefaerbt, sie sollen grau bleiben
- -Regel nimmt den gruenen Knopf nicht aus
- die hover-Regel nimmt den roten Hauptknopf nicht aus

### T-OBERFLAECHE-59: Der Startbildschirm richtet die zwei Zeilen aneinander aus

- die zwei Zeilen im Startbildschirm sind nicht linksbuendig
- der Satz im Startbildschirm fehlt

### T-OBERFLAECHE-60: Jeder deutsche Text im HTML hat einen Setzer im Skript

- Platzhalter ohne Setzer: …, …

### T-OBERFLAECHE-61: Jedes Schreibfeld hat ein Rechtsklickmenue

- niemand horcht auf den Rechtsklick
- bekommt kein Menue
- ein Klick auf ein Kind des Feldes findet das Feld nicht
- bekommt faelschlich ein Menue
- der maskierte Text bekommt das falsche Menue
- ein schreibgeschuetztes Feld bekommt ein Menue, das nichts kann
- im eigenen Fenster oeffnet der Rechtsklick kein Menue
- das Browsermenue wird nicht unterdrueckt, es kaemen zwei
- im Browser kommt unser Menue, und sein «Einfuegen» kann dort nicht wirken
- im Browser wird das native Menue unterdrueckt, damit ist das einzige funktionierende Einfuegen weg
- `feldSetzen` gibt den Fokus nicht ans Feld zurueck

### T-OBERFLAECHE-62: Hilfe und Impressum liegen im Paket, nicht im Netz

- … fehlt in adressen.json
- … fuehrt nicht auf den Einseiter «…», sondern auf …
- … traegt noch eine Adresse nach draussen
- die Seite «…» fehlt
- … kennt … statt der vier Bediensprachen
- …/… ist leer
- …: … und … tragen denselben Text
- …/… hat die Blockfolge … statt …
- seiteZeigen() fehlt
- Kopfstueck oder Zeichner stehen nicht mehr unter der Wache
- der Einseiter wird ueber innerHTML gebaut
- die Hilfe hat Karten, Merkkasten, Inhaltsverzeichnis oder Skizze verloren
- die Hilfe geht nicht auf
- die Hilfe hat keinen Titel
- die Hilfe ist leer
- …: das Kopfstueck steht nicht zuoberst
- …: keine Maske im Kopfstueck
- …: die Wortmarke lautet «…»
- …: kein Untertitel im Kopfstueck
- …: der Untertitel steht nicht auf zwei Zeilen
- nur … fette Stellen in der Hilfe, Knoepfe und Befehle sollen hervorstehen
- im fetten Stueck steht Markup: …
- der Fliesstext der Hilfe ist beim Fettsetzen abhanden gekommen
- die Seite laesst sich nicht schliessen

### T-OBERFLAECHE-63: Bereich 02 laesst sich von Hand korrigieren

- die Rueckwandlung sucht die Platzhalter nicht mehr im Text, dann traegt das Bearbeiten von Bereich 02 nicht mehr
- zeichneMaskiert() baut die Plaketten nicht mehr aus dem Text
- das Schreibfeld in Bereich 02 fehlt
- Bereich 02 wird ueber contenteditable bearbeitet
- der Knopf «Bearbeiten» hat keinen Horcher
- der Knopf schaltet nicht ein
- das Schreibfeld bekommt den maskierten Text nicht
- beide Ansichten stehen gleichzeitig da
- der Knopf schaltet nicht aus
- nach dem Bearbeiten stehen … Plaketten statt 1

### T-OBERFLAECHE-64: Was das Skript versteckt, versteckt auch das CSS

- nur … versteckte Elemente gefunden, die Wache sieht das Skript nicht mehr
- «…» wird im Skript versteckt, aber … setzt `display:`, das Attribut `hidden` verliert dagegen, und das Element bleibt stehen

### T-OBERFLAECHE-65: Der Sprung landet, wo der Kasten steht

- der Sprung verdoppelt den Rollstand: … statt 800
- der Sprung landet auf … statt auf 1100
- der Sprung nach oben landet auf … statt auf 300
- mit klebender Kopfzeile landet der Sprung auf … statt auf 1010 (1100 minus 90 Kopfzeile)
- springeZu() unterscheidet die Rollwurzel nicht mehr
- die Rollwurzel wird wieder wie ein rollendes Element gerechnet
- laufen() nicht gefunden
- nach einer Meldung springt laufen() nicht zurueck zu 01
- laufen() springt vor dem Lauf nicht mehr ganz nach unten
- laufen() springt …-mal statt genau einmal, der Sprung gehoert VOR den Lauf, nicht dahinter

### T-OBERFLAECHE-66: Der Speichern-Knopf kuerzt in zwei Stufen

- der Speichern-Knopf fehlt
- der Speichern-Knopf hat kein Zeichen
- der Speichern-Knopf traegt … Textstueck(e) statt zwei, dann gibt es keine mittlere Stufe
- die Dialogfusszeile ist kein Behaelter, die Stufen greifen nicht
- der Speichern-Knopf steht nicht in der Fusszeile
- … Stufe(n) statt zwei
- die Stufen stehen in der falschen Reihenfolge: …

### T-OBERFLAECHE-67: Die Fusszeile bricht zwischen den Aussagen, nicht in ihnen

- …: die Fusszeile spricht noch von einem Upload, …
- …: die Fusszeile hat … Stuecke statt drei
- die deutsche Fusszeile nennt die Dienste gar nicht mehr
- die Fusszeile steht in … Knoten statt in drei, dann bricht sie wieder irgendwo
- die Stuecke tragen ihre Klasse nicht
- die Stuecke halten nicht zusammen
- die Fassungsnummer bricht wieder in «v0.9.5-» und «beta»

### T-OBERFLAECHE-68: Markdown-entwertete Platzhalter werden zurueckgeholt

- entwertet zurueckgeholt: …
- … statt 2 gemeldet
- ein Rueckstrich ausserhalb eines Platzhalters wurde angefasst: …
- es wurde etwas gemeldet, wo nichts war
- ein heiler Platzhalter wurde angefasst
- ein heiler Text wird als kaputt gemeldet
- entwertete Reste nicht erkannt: …
- das Feld traegt den reparierten Text nicht
- zerschlagener Platzhalter nicht ergaenzt: …
- gemeldet wurde …
- ein unbekannter Platzhalter wurde erfunden: …
- der Bericht aus dem Gebrauch wird nicht aufgefangen: …
- es steht noch eine Entwertung im Text: …

### T-OBERFLAECHE-71: Die Obergrenze steht im Server, nicht in der Hilfe

- MAX_UPLOAD steht nicht mehr in app/serve.py oder app/dienst_*.py
- /api/zustand nennt die Obergrenze nicht, die Hilfe kann sie dann nur erfinden
- die Hilfe auf … nennt die Obergrenze nicht
- die Hilfe auf … schreibt die Zahl aus, zweiter Verwalter
- seiten.js traegt eine ausgeschriebene Groesse
- die Obergrenze erscheint nicht in der gezeigten Hilfe
- die Luecke `{mb}` steht ungefuellt in der Hilfe
- ohne Serverantwort erscheint eine Zahl, die niemand kennt

### T-OBERFLAECHE-72: Keine Farbe steht unterhalb der Tokenschicht

- die Tokenschicht ist nicht mehr zu finden
- nur … Marken in der Tokenschicht, 30+ erwartet
- Papierflaeche und Schrift-auf-Farbe sind wieder eine Marke
- `--auf-farbe` wird als Flaeche benutzt, das ist die Schrift
- `--papier` wird als Schrift benutzt, das ist die Flaeche
- ist verschwunden, die Zuordnung gehoert ins Skript
- nur … Farbverweise im Skript, 66+ erwartet

### T-OBERFLAECHE-73: Der Dunkelmodus kennt jede Marke, die es hell gibt

- der Systemzweig des Dunkelmodus fehlt
- die ausdrueckliche Wahl «dunkel» fehlt
- der Systemzweig laesst sich von der ausdruecklichen Wahl «hell» nicht ueberstimmen
- nur … Farbmarken gefunden, 100+ erwartet
- «automatisch» entfernt das Attribut nicht, dann greift die Systemwahl nie
- » kennt das Skript nicht
- auf die Farbwahl horcht niemand
- die Farbwahl wirkt nicht sofort, man muesste den Dialog schliessen, um sie zu sehen

### T-OBERFLAECHE-74: Eine Meldung erscheint dort, wo der Anwender steht

- der Dialog zeigt nicht seinen eigenen Kanal
- … Stellen setzen …, genau eine erwartet
- eine Meldung bei geschlossenem Dialog erscheint nicht in 05
- eine Meldung bei offenem Dialog erscheint nicht im Dialog
- eine Meldung bei offenem Dialog landet hinter dem Dialog
- der Platz fuer die Meldung fehlt im Dialog
- die Meldung haengt an `hidden`, das ist die display-Falle
- «Einfuegen» steht im Browser da und kann dort nicht wirken

### T-OBERFLAECHE-75: Jeder Dialog startet oben, jeder Knopf traegt sein Zeichen

- es gibt keine gemeinsame Stelle, die einen Dialog von oben zeigt
- der Inhalt des Dialogs startet nicht oben
- die Huelle startet nicht oben, bei einem Dialog, der hoeher ist als das Fenster, bleibt der Rollstand stehen
- ein Dialog wird an `dialogVonOben` vorbei sichtbar gemacht
- das Zeichen «…» fehlt in KNOPFBILDER

### T-OBERFLAECHE-76: Die Felder, die es dreimal erwischt hat

- die Regel fuer … ist fort
- … setzt keine Flaeche, es nimmt die Browservorgabe (weiss) und steht im Dunkelmodus als weisser Kasten da
- … setzt keine Schriftfarbe, dann rechnet der Browser sie gegen seine eigene Flaeche, nicht gegen unsere
- das Suchfeld setzt seine Platzhalterfarbe nicht

### T-OBERFLAECHE-70: Einpflegen geht mehr als einmal

- erster Durchgang: …
- zweiter Durchgang kommt nicht an, Bereich 05 zeigt weiter «…»
- die eigene Bearbeitung wird bei der naechsten Zeichnung ueberschrieben: …
- in Bereich 05 fehlt der Papierkorb
- der Papierkorb leert Bereich 05 nicht
- der Papierkorb in 05 leert auch Bereich 04

### T-OBERFLAECHE-69: Der Seitenquelltext bleibt knapp und englisch

- gar keine Kommentare, die Wache prueft nichts
- … von … Zeichen sind Kommentar (… %), knapp heisst unter 12 %
- zu lang (… Zeichen): ……
- nicht englisch: ……
- eine lange Begruendung im Quelltext: ……

### T-OBERFLAECHE-77: Das Ablagefach wird nur angeboten, wo es eines gibt

- unter Linux im eigenen Fenster fehlt ein Fensterschalter
- unter Windows fehlt der Schalter fuer den Infobereich
- unter macOS steht der Schalter fuer den Infobereich, es gibt keinen
- unter Windows fehlt der Schalter fuer das schmale Fenster
- im Browser stehen Fensterschalter

### T-OBERFLAECHE-78: Kein Fehlertext des Browsers in der Oberflaeche

- eine begruendete Absage verliert ihren eigenen Satz

### T-OBERFLAECHE-79: Rueckfragen im eigenen Dialog, nie im Browserdialog

- der Dialog geht nicht auf
- der Fragetext fehlt
- «Abbrechen» nicht in der Sprache
- eine Ja/Nein-Frage zeigt ein Eingabefeld
- Nein gilt nicht als Nein
- Ja gilt nicht als Ja
- Escape bestaetigt
- Markieren mit Loslassen daneben schliesst den Dialog
- ein Klick daneben bestaetigt
- die erste Frage haengt
- die zweite Frage antwortet nicht
- die Eingabe zeigt kein Feld
- der Vorschlag steht nicht im Feld
- die Eingabe kommt nicht zurueck
- Abbrechen liefert trotzdem einen Namen
- : das Neuladen des Browsers laeuft los
- : trotz Nein neu geladen
- nach Ja nicht neu geladen

### T-OBERFLAECHE-80: Neue Adresse: Speichern & neu starten statt Pruefen

- der neue Port wurde nicht gespeichert
- gespeichert, aber nicht neu gestartet
- im Browser nicht gespeichert oder doch neu gestartet
- im Browser fehlt der Satz, ab wann es gilt

### T-OBERFLAECHE-81: «Kopieren und öffnen» geht unter macOS und Windows wie ein Menue-Link

- …: kein einzelner Verweis angeklickt: …
- …: der Verweis ist kein <a target="_blank" rel="noopener …">
- …: zusaetzlich window.open aufgerufen (…x), Dienst doppelt
- …: Reihenfolge … statt kopieren, verweis, (erst dann) mikro, der Verweis kommt nach einem await, und dann ist die Nutzergeste verbraucht
- …: nichts kopiert
- Linux: window.open sollte bleiben, kein Verweis angeklickt werden
- im Browser: window.open sollte bleiben, kein Verweis angeklickt werden

### T-OBERFLAECHE-82: Die Dienste stehen alphabetisch, im Menue und in den Einstellungen

- das Dienstmenue ist nicht alphabetisch: …
- die Einstellungen sind nicht alphabetisch: …
- Entfernen traf den falschen Eintrag: …

### T-OBERFLAECHE-83: Ein Ablegen ohne Datei (Apple Mail) meldet sich, statt zu schweigen

- keine Meldung beim Ablegen ohne Datei: «…»
- die Meldung zeigt wieder die technischen Typen
- die Typen der Quelle stehen nicht im Protokoll
- drop_ohne_datei fehlt in …
- drop_ohne_datei nennt in … nicht alle Dateiarten

### T-OBERFLAECHE-84: «Nach Updates suchen» fragt nur auf Klick und zeigt das Ergebnis im Fenster

- fetch(/api/neueste) steht …-mal in app/static/js/ statt einmal
- die Oberflaeche fragt GitHub selbst
- schon das Zeichnen des Menues fragt GitHub
- gefragt wurde nicht genau einmal per POST: …
- keine Meldung «neuere Fassung»: «…»
- der Verweis zur Download-Seite fehlt oder ist kein echter Link
- keine Meldung «neueste Fassung»: «…»
- ohne Netz keine verstaendliche Meldung: «…»
- ohne Netz fehlt der Verweis zur Download-Seite

### T-OBERFLAECHE-85: Das Vokabular entfernt eine Maske im ganzen Dokument

- Kopf der Tabelle: …
- keine Taste «Entfernen» in der Zeile [ORG_1]
- nicht ueberall entfernt: …
- Woerterbuch falsch: …
- eine ANDERE Maske ging mit weg

### T-OBERFLAECHE-86: Karten mit Abstand, dreispaltig wie untereinander

- dreispaltig gap …rem statt >= 0.75rem
- die Kachel ist keine Karte mehr (Rundung)
- gestapelt zu wenig Abstand: …

### T-OBERFLAECHE-87: Einstellungen: Abbrechen, Escape, Hintergrund, und der Fehler beim Abschnitt

- im Kopf des Einstellungsdialogs steht noch ein Knopf
- Abbrechen und Speichern stehen nicht zusammen in der Fusszeile
- «Abbrechen» fehlt in einer Sprache
- Abbrechen schliesst den Dialog nicht
- Abbrechen nimmt den geaenderten Dienstnamen nicht zurueck (flache Kopie?)
- Abbrechen laesst die Farbwahl stehen
- Abbrechen laesst die getippte Adresse stehen
- Abbrechen hat gespeichert
- Escape der Rueckfrage schliesst auch die Einstellungen
- Escape schliesst den Dialog nicht
- Escape nimmt nicht zurueck
- Klick auf den Hintergrund schliesst nicht
- Klick auf den Hintergrund hat gespeichert statt abgebrochen
- eine leere Zeile verhindert das Speichern
- die leere Zeile ging mit zum Server
- ohne Dienst gespeichert und geschlossen
- der Dienstfehler steht wieder unter Server
- der Dialog rollt nicht zur Meldung
- das leere Adressfeld ist nicht markiert
- der Name ist markiert, obwohl er da ist
- nach dem Abbrechen fehlen die Dienste
- die Markierung bleibt nach dem Abbrechen haengen

### T-OBERFLAECHE-88: Der Ring folgt dem Ablauf, zwei Ansichten statt fuenf Schritte (seit 3.0.0-test.37)

- Schritt … statt …
- nach dem Sprung zu 02 steht nicht die Ansicht «Maskieren»
- ein Sprung zu 03 oeffnet die KI-Ansicht nicht
- ein Sprung zu 01 fuehrt nicht zurueck
- in der Ansicht «…» steht … weiter da (untereinander)
- Reste der fuenf Schrittpillen sind zurueck
- in der KI-Ansicht traegt «Maskieren» keinen Haken
- der gezeigte Schritt traegt den Haken statt seines Kreises
- untereinander sind Prompt und Vorschau nicht gleich hoch, oder 03 waechst ueber 4/5
- die Vorschau folgt dem Wechsel zwischen schmal und breit nicht

### T-OBERFLAECHE-89: Suchfelder mit Lupe, ein Kreuz fuer alles, Tooltips je Sprache

- … Suchfelder im HTML, mindestens 3 erwartet
- [^
- das Suchfeld im Klappmenue hat keine Lupe
- app/static/lupe.svg fehlt
- der doppelte Kopierknopf fuer «Das geht hinaus» ist zurueck
- ein Kreuz steht wieder als Schriftzeichen statt gezeichnet
- …: kein Tooltip fuer …
- wird wieder ausgeblendet statt deaktiviert
- startet wieder versteckt
- springt wieder ohne den Schritt aufzuheben
- Einpflegen hebt den angetippten Schritt nicht auf
- «Beispiel» laesst den vorigen Durchgang stehen
- nach «Beispiel» steht der Ablauf nicht am Anfang mit dem Beispiel in 01
- die Kopfzeile gibt den Schriftzug nicht mehr zuletzt auf
- die Hinweise von 02 stehen nicht mehr gleich unter dem Kopf
- Vorlagen stehen nicht mehr neben dem Titel «Prompt»
- Leeren und Kopieren stehen nicht mehr unter dem Promptfeld
- maske-test.svg hat nicht mehr dieselben Pfade wie maske.svg
- hat keinen Knopf zum Vergroessern
- die grosse Kachel oder ihr Grund ist nicht mehr gesetzt
- «Beispiel» leuchtet beim ersten Start nicht mehr

### T-OBERFLAECHE-90: 2.2: Willkommensschirm, Hintergrund, schwarze Schrift, grosse Ablage

- schliesst nicht ueber hintergrundSchliesst()
- ein Dialog prueft am Hintergrund wieder nur das Ziel des Klicks
- #ablage-gross fehlt im HTML
- die grosse Ablage geht beim Ziehen nicht auf oder nicht zu
- die grosse Ablage nimmt keine Datei an
- Willkommen nicht in vier Sprachen
- statt 8 Seiten
- : Vergleich weicht von maschera.ch ab
- : Seite 2 nennt nicht alle Dateiformate
- traegt einen Gedankenstrich
- ist der deutsche Text
- .webp
- der Willkommensschirm steht nicht im Burgermenue
- der Start zeigt den Willkommensschirm nicht ohne Marke
- die Bildflaeche ist nicht mehr voll breit
- die Bilder des Willkommensschirms werden wieder zugeschnitten
- hell und dunkel der Willkommensbilder oder der Skizze wechseln nicht mehr
- der Willkommensschirm geht nicht auf
- Weiter blaettert nicht
- Blaettern laeuft ueber den Anfang hinaus
- Escape schliesst den Willkommensschirm nicht

### T-OBERFLAECHE-91: Seit 23.10.2026: Kopf und Schrittleiste geben nach Platz nach, die Ablage nach Ereignissen

- kopfEinpassen(): Reihenfolge nicht lokal, Spruch, Sprache, Marke
- der Spruch darf umbrechen; dann merkt die Messung nicht, dass er nicht passt
- das Netz der Ablage ist kuerzer als 1.5 s; still gehaltene Dateien fallen wieder heraus
- ueber der grossen Ablage laeuft die Uhr wieder
- die Maske auf der Schlussseite steht wieder ueber ein gap (cqi meint dort das Fenster)
- die Buehne des Willkommensschirms rollt beim Blaettern wieder waagrecht

### T-OBERFLAECHE-92: Seit 25.10.2026: Sprachwahl im Willkommensschirm, «Speichert nichts» auf dem Server

- die Sprachwahl steht nicht oben rechts im Willkommensschirm neben dem Kreuz
- der Kopf traegt die gemeinsame Klasse der Sprachwahl nicht
- der offene Willkommensschirm zeichnet sich bei einem Sprachwechsel nicht neu
- auf einem Server steht wieder «100% lokal»
- «Speichert nichts» fehlt in einer Sprache
- : Seite 3 hat keinen eigenen Titel und Text fuer den Server
- : Servertext mit Gedankenstrich
- .webp
- Seite 3 zeigt auf dem Server das lokale Bild

### T-OBERFLAECHE-93: Seit 26.10.2026: Vorlagenmenue bleibt offen, auch auf dem Handy; Vokabular hochladen liest ein

- das Rollen der Schrittleiste schliesst das Vorlagenmenue wieder
- rollt der Kasten, und der Knopf bleibt sichtbar, geht das Menue zu
- rollt die Seite, und der Knopf bleibt sichtbar, geht das Menue zu
- nur die Hoehe aendert sich (Tastatur, Adressleiste), das Menue geht zu
- der Knopf ist aus dem Fenster gerollt, das Menue steht irgendwo im Raum
- der Knopf ist unsichtbar, das Menue rutscht nach links oben
- neue Breite, das Menue bleibt offen
- mit dem Finger setzt das Vorlagenmenue den Fokus ins Suchfeld
- mit der Maus steht der Fokus nicht im Suchfeld
- «Übernahme» setzt den Fokus mit Rollen: der Sprung zu 03 wird zurueckgeworfen
- kopfEinpassen stellt den Ueberlauf nicht zurueck
- «Vokabular hochladen» oeffnet die Dateiwahl nicht
- das hochgeladene Vokabular wurde nicht uebernommen
- der maskierte Text aus der Datei fehlt
- das Dateifeld wird nicht geleert; dieselbe Datei loest beim zweiten Mal nichts aus
- das eingelesene Vokabular erscheint erst beim naechsten zufaelligen Neuzeichnen
- die gespeicherte Vorlage steht erst nach dem naechsten Neuzeichnen in der Auswahl

### T-OBERFLAECHE-94: Seit 28.10.2026: Tab folgt dem Arbeitsweg, Pfeile durch die Nebenknoepfe

- Strg-Tab wird abgefangen
- tabWeg haengt an keinem keydown
- pfeilWeg haengt an keinem keydown
- die Ablage hat keinen Tab-Halt fuer die Pfeilgruppe

### T-OBERFLAECHE-95: Seit 25.11.2026: Vokabular natuerlich sortiert, «Neu» direkt unter 01 (seit 3.0.0-test.37)

- «Neu» steht nicht direkt unter 01
- untereinander steht «Neu» in der Maskierung zweimal
- der obere «Neu» steht nicht zuerst in der Zeile des Umschalters
- der obere «Neu» fragt nicht nach wie die anderen
- der untere «Neu» ist kein Hauptknopf (nicht gruen)
- anl-markiert blendet das Wort aus, solange das Menue offen ist
- der zweite «Übernahme in Prompt» ist noch da

### T-OBERFLAECHE-96: Seit 27.11.2026: Versionshinweise, Knopftipp oben, Vokabularfuss einzeilig, Kachelhoehe

- «Versionshinweise» fuehrt nicht auf den eigenen Dialog
- der Menuepunkt oeffnet versionenZeigen nicht
- versionshinweise.json hat weniger als 20 Fassungen
- versionshinweise.json: … ohne …
- Teststufe …: versionshinweise.json hat keinen Entwurf fuer … (RELEASE-NOTES nachfuehren, dann mpy tools/versionshinweise.py --entwurf)
- Release …: versionshinweise.json traegt noch einen Entwurf
- versionenZeigen kennzeichnet einen Entwurf nicht
- versionshinweise.json steht nicht neueste zuerst
- versionshinweise.json traegt Release-Beiwerk (Pruefsummen, Lizenz, Issues)
- der Leser der Versionshinweise fehlt oder nutzt innerHTML
- die Versionshinweise kommen nicht aus dem eigenen Paket
- der Knopftipp steht nicht ueber dem Element
- kein Element #knopftipp
- knopftippEinrichten wird nie aufgerufen
- Herunter- und Hochladen im Vokabular tragen keinen Rang
- der Fuss des Vokabulars bricht um oder kuerzt nicht aufs Zeichen
- gestapelt rollt 03 nicht innen
- Entfernen im Vokabular umgeht die Rueckfrage
- «Neu» laesst das Bearbeitungsfeld von 02 stehen
- IPv6 ohne Klammern in der Portpruefung
- der Umschalter der Ansichten steht nicht in der Mitte
- die Kachel des aktuellen Schritts bekommt kein .dran
- die Flaeche der Bedienung ist zu niedrig fuer das Menue
- ein breites Blatt zieht die anderen Blaetter mit

### T-OBERFLAECHE-97: Seit 27.11.2026: Leerknoepfe wie in 01, gestapelt ohne Typspalte

- die schwarze Schrift in 03/04 trifft auch die Leerknoepfe
- deaktivierte Leerknoepfe in 03/04 sehen anders aus als in 01
- die Typspalte des Vokabulars traegt keine Klasse vok-typ

### T-OBERFLAECHE-98: Gegenpruefung 28.11.2026 (mittel): «Neu» leert alles, halbe Platzhalter, Endungen

- nach «Neu» steht der letzte Tipp noch im DOM
- nach «Neu» bleibt der bearbeitete Endtext
- nach «Neu» steht der Endtext noch im Feld
- nach «Neu» bleiben die zuletzt gesetzten Tags im Sitzungsspeicher
- PLACE\\_OF\\_ORIGIN\\_1] nicht repariert: …
- \\[FULLNAME\\_1 nicht gemeldet: …
- heile Platzhalter oder gewoehnlicher Text als Rest gemeldet
- Vokabular mit [FULLNAME_1aa] abgewiesen

### T-OBERFLAECHE-99: Gesamtanalyse 1.12.2026 (G9): Tab bleibt im offenen Dialog, Fokusrahmen mit Tastatur

- Tab am letzten Knopf des Dialogs verlaesst den Dialog
- Shift-Tab am ersten Knopf des Dialogs verlaesst den Dialog
- Tab aus der Seite hinter dem Dialog landet nicht im Dialog
- Tab setzt data-tastatur nicht
- kein Fokusrahmen fuer die randlosen Textfelder
- Systeminfo nennt ein Rechenwerk ohne Angabe
- Systeminfo nennt Fehler, obwohl keine gemeldet sind
- «Fehler melden» oeffnet keinen Dialog oder hat keine Vorlage und keinen Sicherheitsweg
- «Systeminfo» steht noch als eigener Eintrag im Menue
- «Fehler melden»: Warnung fehlt oder die Systeminfo geht in die Adresse
- die GitHub-Vorlage fehler.yml fehlt oder hat kein Feld fuer die Systeminfo
- das Vorlagenmenue zeigt eine kaputte Datei nicht an
- die Einstellungen zeigen eine kaputte Klartextdatei nicht an
- die Einstellungen zeigen eine kaputte einstellungen.json nicht an
- die Kachelhoehe ist nicht auf 3 zu 5 begrenzt

### T-OBERFLAECHE-100: Umbau Schritt 4: die Oberflaeche in Teilen, ein Einstieg

- index.html laedt …, unter js/ liegen …
- maschera.js liegt wieder da: zwei Quellen fuer dieselbe Oberflaeche
- … beginnt nicht mit Kopf und "use strict"
- … hat … Zeilen; ueber … ist es wieder ein Monolith
- ausliefern.fish: Muster ui_neu nicht gefunden
- ausliefern.fish zaehlt … nicht als Oberflaeche
- start() steht nicht am Ende des letzten Teils
- … wird importiert
- start() wird nicht genau einmal gerufen

### T-OBERFLAECHE-101: Seit 2.9.0: Vorgaben der IT sperren und zeigen

- ohne Vorgabe fehlt «Nach Updates suchen»
- «Nach Updates suchen» steht da, obwohl die IT es abgeschaltet hat
- ein Pflicht-Tag laesst sich in den Klartext umlegen
- ein freies Tag ist gesperrt
- feste Dienste lassen sich bearbeiten oder entfernen
- feste Dienste: «Hinzufuegen» offen oder kein Hinweis
- ohne Vorgabe bleiben die Dienste gesperrt
- der Hinweis faellt ohne eigene Sprache nicht auf Englisch zurueck
- der Hinweis traegt keinen sicheren Verweis
- der Hinweis steht nach dem Neuzeichnen doppelt da
- ohne Vorgabe bleibt ein Hinweis stehen
- «Entfernen» hebt die Maske eines Pflicht-Tags auf
- ein Pflicht-Platzhalter laesst sich in einen freien Tag umwandeln
- «Entfernen» wirkt bei einem freien Tag nicht mehr

### T-OBERFLAECHE-102: Seit 2.10.0: die Regeln der IT stehen ueber den eigenen (D9-D8)

- zwei Regeln der IT, aber der Kasten fehlt oder zeigt nicht beide
- die Bezeichnung einer Regel der IT wird nicht als Text gesetzt
- ohne Regeln der IT steht der Kasten trotzdem da
- eine Antwort ohne «zentral» zeigt einen leeren Kasten
- der Einstellungsdialog zeigt die Regeln der IT aus /api/regeln nicht

### T-OBERFLAECHE-103: Seit 2.10.0: Meldungen unter 01 wechseln die Sprache mit

- das X schliesst das Banner nicht

### T-OBERFLAECHE-104: Seit 2.10.0: Lesen zeigt den Laufbalken, Ablegen ausserhalb von 01 beginnt neu

- #warten fehlt oder steht schon da
- x)
- 01 traegt nicht die Datei
- der Laufbalken stand waehrend des Lesens nicht da
- Laufbalken oder Lauf bleibt nach dem Lesen stehen
- nach «Nein» trotzdem gelesen oder geleert

### T-OBERFLAECHE-105: Seit 3.0.0: ferne Ablage so gross wie die in 01, Dialog beim Herunterladen

- #rumpf01 fehlt im HTML
- #warten fehlt im HTML
- kein Dialog, waehrend das PDF entsteht
- Dialog bleibt nach dem Herunterladen stehen
- der Dialog meldet den Fehler nicht, wo geklickt wurde
- «Schliessen» macht den Fehlerdialog nicht zu
- ein abgelegtes Bild wird nicht als Datei gemerkt
- Bild: kein Knopf «Bild»
- PowerPoint: nicht gemerkt oder kein Knopf
- : falsche Beschriftung des Knopfs
- : Tooltip passt nicht zum Format
- der Splitknopf steht nicht links von «In Prompt uebernehmen» unter dem Kasten
- : tippDokument unvollstaendig

### T-OBERFLAECHE-106: Seit 3.0.0-test.19: Splitknopf «mit Tags» oder «geschwaerzt», gemerkt

- das alte Haekchen steht noch im HTML
- Vorgabe ist nicht «mit Tags»
- kein Splitknopf nach einer Word-Datei
- mit Tags steht links nicht «Word mit Tags»
- kurzer Text des Splitknopfs fehlt
- ….… fehlt oder ist zu lang
- Splitknopf nicht voll gruen, «In Prompt» nicht voll rot, oder «Bearbeiten» gruen
- das Quadrat des Splitknopfs ist nicht weiss wie beim Sendeknopf
- der Pfeil erklaert die Wahl nicht
- der Pfeil oeffnet das Menue nicht
- die Wahl wird nicht gemerkt oder das Menue bleibt offen
- links steht nicht die gemerkte Wahl
- im Menue ist nicht die gemerkte Wahl markiert
- zurueck auf «mit Tags» geht nicht
- Splitknopf oder Menue bleiben ohne Datei stehen

### T-OBERFLAECHE-107: Seit 3.0.0-test.19: ein Ladedialog fuer jede Wartezeit, Abbrechen, Zeitgrenze

- ein alter Balken steht noch im HTML
- mehr als ein Laufbalken im HTML
- dreispaltig nicht in der Kachel
- Maskieren ohne Signal oder ohne Dialog
- der Dialog sagt nicht, dass maskiert wird
- Abbrechen bricht nicht ab oder der Dialog bleibt stehen
- kein Satz «Abgebrochen»
- keine Zeitgrenze von 15 Minuten gestellt
- nach der Zeitgrenze kein eigener Satz

### T-OBERFLAECHE-108: Seit 3.0.0-test.20: eigener Rollbalken der Seite, einspaltig

- keine Schiene, oder sie ist fuer Vorleser sichtbar
- auf der Schiene stehen wieder Marken
- der Griff rechnet beim Ziehen sein Mass neu
- die Schiene wird nie eingerichtet
- fussEinpassen gibt nicht zurueck, was nichts gebracht hat

### T-OBERFLAECHE-109: Seit 3.0.0-test.24: Fehler melden auf der Teststufe, Protokoll ohne Inhalt

- ohne Meldefach bietet die Oberflaeche das Formular an
- mit Meldefach fehlt das Formular
- die erlaubten Werte einer Fehlerantwort haben sich geaendert
- die Bildvorschau im Meldeformular braucht eine CSP-Ausnahme
- «Fehler melden» oeffnet auf der Teststufe nicht das Formular

### T-OBERFLAECHE-110: Seit 3.0.0-test.26: Datei immer geliefert, Warnung mit Ort und Haftung

- ….… fehlt
- ….dokumentRest traegt wieder die Liste
- ….teilNamen.… fehlt
- der Satz zur Haftung fehlt in einer Sprache
- restStellen nennt den Ort im PDF nicht
- die Stellen nennen den Pfad statt des Namens
- holeDokument liest den Kopf nicht
- nach dem Herunterladen erscheint keine Warnung mit Stellen
- der Word-Knopf verschwindet, wenn der Server das Original reinigt

### T-OBERFLAECHE-111: Seit 3.0.0-test.26: nur eine Ablage, Schiene ueber der Fusszeile

- die ferne Ablage erscheint nicht
- die grosse Ablage in 01 waechst trotzdem: zwei Ablagen
- der Koerper traegt `zieht-fern` nicht, die kleine Ablage steht ueber der Kopfzeile
- `zieht-fern` bleibt nach dem Ziehen
- die Rollschiene endet nicht ueber der Fusszeile
- die Hoehe der Fusszeile wird nicht gemessen

### T-OBERFLAECHE-112: Seit 3.0.0-test.26: Zeichen in der Ablage, Testdateien im Meldeformular

- ablage-zeichen[^
- die kleine Ablage bewegt sich
- Testdateien gehen nicht mit
- die Dateiwahl laesst nur Bilder zu
- eine Meldung nur mit Datei gilt als leer
- die Groesse einer Testdatei wird falsch angezeigt
- meldung_dateien fehlt in …

### T-OBERFLAECHE-113: Seit 3.0.0-test.28: Reiter «Maskiert | Vokabular», je die ganze Karte

- die Reiterleiste steht nicht vor der Karte 02
- der Reiter «Vokabular» schaltet nicht um
- das Vokabular steht in 02
- Herunter- und Hochladen des Vokabulars ohne Buch und Pfeil
- die Schiene zeigt die verdeckte Karte 02
- untereinander fehlt die Seite zu den Reitern in der Bedienung
- nebeneinander zeigt die Bedienung die Reiterseite
- nebeneinander fehlt eine Kachel
- der Reiter «Maskiert» schaltet nicht zurueck
- vor den Kacheltiteln stehen wieder Nummern
- M4 19\.5v-15A2\.5[^
- untereinander fehlt dem Vokabular der gruene Ring von 02
- nebeneinander fehlt dem Vokabular der Ring des Kastens
- «+» statt ausgeschrieben im Splitknopf (…)
- Bedienung in … ohne vierte Seite
- «Text herunterladen» fehlt in …
- Beispiel der Reiterseite in … hat nicht fuenf verschiedene Tags
- die Reiterleiste steht auch nebeneinander
- die Reiter blenden die andere Karte nicht aus
- nach dem Maskieren bleibt der Reiter «Vokabular» offen
- der Reiter zaehlt die Eintraege nicht
- zu langes Wort wird nicht durch die Endung ersetzt
- PowerPoint wird nicht ausgeschrieben, obwohl es passt

### T-OBERFLAECHE-114: Seit 3.0.0-test.28: eigener breiter Balken in den Feldern

- ohne Ueberlauf steht eine Schiene da
- die Feldschiene ist nicht breit genug
- die Feldschiene hat keine Gegenregel zu hidden
- die Felder mit eigener Schiene und die ohne eingebauten Balken sind nicht dieselben
- die Feldschiene wird nicht eingerichtet
- die Feldschiene nutzt innerHTML

### T-OBERFLAECHE-115: Seit 3.0.0-test.34: grosse Kachel fuellt das Fenster, Reiter wie ein Knopf

- die grosse Kachel hat kein height: auto und bleibt so hoch wie im Stapel
- der Reiter traegt wieder Ohren, die in die Karte uebergehen
- die Meldungen sind nicht schwarz beschriftet oder anders gerundet als die Ablage
- Zeichen oder Kreuz der Meldungen sind wieder farbig
- die Abstaende um die Meldungen sind nicht mehr gleich

### T-OBERFLAECHE-116: Seit 3.0.0-test.39: Pfeile sind gezeichnet, nie Schriftzeichen

- die Hilfe zeichnet den Pfeil im Menuepfad nicht mehr
- in der Hilfe steht der Pfeil wieder als Text

### T-OBERFLAECHE-117: Seit 3.0.0-test.40: Abstaende nur aus Stufen, seit test.41 im ganzen Stilblatt


### T-OBERFLAECHE-118: Seit 3.0.0-test.49: der Griff rollt nach dem Bildschirm, kein dauernder Wisch-Horcher

- der Griff rechnet mit `clientY`: haelt der Finger, rollt die Seite mit der Adressleiste
- )
- `tagmenuWischAn` fehlt
- der Wisch-Horcher haengt doppelt
- bei zugem Menue verhindert der Finger das Rollen der Seite
- der Wisch-Horcher nimmt sich nach dem Schliessen nicht weg
- `--fusshoehe` wird bei jedem Bild des Rollens neu geschrieben
- die Messanzeige `?rolltest` fehlt

### T-OBERFLAECHE-119: Seit 3.0.0-test.51: das Ende des Rollwegs wird beim Ziehen neu gemessen, kein Rand fuer die Leiste

- der in JavaScript gemessene Rand ist zurueck (test.50, Meldung 19.12.2026)
- der Griff haelt am Ende fest, das beim Anfassen galt

### T-OBERFLAECHE-120: Seit 3.0.0-test.52: eigene Spruenge enden, wo Firefox die Seite enden laesst

- `seitenEnde` oder `grosseHoehe` fehlt
- ist die grosse Hoehe kleiner als das Fenster, gilt nicht das Fenster
- der Messkasten `100lvh` fehlt
- der Rollbalken rechnet sein Ende nicht mit `seitenEnde`
- `springeZu` kappt den Sprung nicht bei `seitenEnde`
- ein Sprung ans Ende rechnet mit `scrollHeight` statt mit `seitenEnde`

### T-OBERFLAECHE-121: Seit 3.0.0-test.54: beim Lesen ein Banner nur, wo es etwas zu tun gibt; Schritt 2 erst nach dem Maskieren

- Banner statt einem
- der Sammelbanner mit Texterkennung ist nicht hervorgehoben
- leseHinweiseZeigen fasst nicht zusammen
- die einzelnen Hinweise stehen nicht hinter «Details» oder wechseln die Sprache nicht
- : ein Satz des Sammelbanners fehlt
- Excel, PowerPoint, OpenDocument: ungelesene Teile sind ruhig, obwohl ein Name dort stehen bleibt
- : ein Wort der Sammelzeile fehlt
- : ein Hinweis mit Handlung schreit noch
- Schritt 2 ist ohne maskierten Text frei
- Schritt 2 hat keinen Klick-Horcher
- ein Tippen auf den gesperrten Schritt 2 wechselt doch die Ansicht
- der gesperrte Schritt 2 sagt nicht, was zuerst kommt
- nach dem Maskieren bleibt Schritt 2 gesperrt

### T-OBERFLAECHE-122: Seit 3.0.0-test.54: breit zwei Dokumentknoepfe statt Splitknopf, Schritte in der Mitte

- die zwei Dokumentknoepfe fehlen oder stehen nicht im Kasten des Splitknopfs
- breit stehen nicht die zwei Knoepfe statt des Splitknopfs
- die zwei Knoepfe merken die Wahl nicht oder laden nichts herunter
- die zwei Knoepfe sind nicht beschriftet

### T-OBERFLAECHE-123: Seit 3.0.0-test.54: jeder Hauptknopf unter seiner Karte, nicht in ihrem Fuss

- … steht nicht in der Leiste unter …
- … ist untereinander nicht an … gebunden
- nebeneinander stehen die Leisten von 03 und 04 nicht unter ihren Karten

### T-OBERFLAECHE-124: Seit 3.0.0-test.56: Rot nur als Akzent in 03 und 04, Blitz ueber den ganzen Kasten

- --bx-… ist in der Karte nicht grau
- der rote Akzent (Ring, Punkt) ist in der Karte weg
- der rote Punkt vor dem Titel fehlt
- der Blitz nach der Uebernahme trifft nur den Kopf

### T-OBERFLAECHE-125: Seit 3.0.0-test.57: kein Flackern beim Laden, Einpflegen gruen

- das HTML kommt ohne Ansicht
- der Startbildschirm geht vor dem ersten Zeichnen weg
- «Vokabular einpflegen» ist nicht gruen

### T-OBERFLAECHE-126: Seit 3.0.0-test.57: Tooltips kurz, kein Handbuch

- Tooltip … (…) ist zu lang: …
- Tooltip tippDokument.… (…) ist zu lang

### T-OBERFLAECHE-127: Seit 3.0.0-test.57: jedes rote Kreuz kraeftig rot mit weissem Zeichen

- Kreuz nicht voll rot: …

### T-OBERFLAECHE-128: Seit 3.0.0-test.57: Text/Vokabular wechseln springt ans Ende wie das Maskieren

- der Reiterwechsel springt auf den Reiter statt ans Ende
- das Maskieren springt nicht mehr ans Ende

### T-OBERFLAECHE-129: Seit 3.0.0-test.57: «Neu beginnen» links neben «Kopieren», 05 passt am Ende ganz

- «Neu beginnen» steht nicht links von «Kopieren» unter 05
- «Neu beginnen» steht nicht links aussen
- 05 ist am Ende hoeher als der Platz unter der Schrittleiste

### T-OBERFLAECHE-130: Seit 3.0.0-test.57: untereinander der Rollschatten unter der Schrittleiste

- die Schrittleiste erfaehrt nicht, dass gerollt ist

### T-OBERFLAECHE-131: Seit 3.0.0-test.57: die grosse Ablage nie ueber Kopfzeile und Schrittleiste

- die grosse Ablage waechst ueber die Kopfzeile hinaus

### T-OBERFLAECHE-132: Seit 3.0.0-test.57: untereinander Luft zwischen Schrittleiste und erster Karte

- die Schrittleiste deckt den Ring der ersten Karte oben ab

### T-OBERFLAECHE-133: Seit 3.0.0-test.57: Tooltip «Vorlage speichern» ein klarer Satz

- tplWarnung (…) nennt eine Platte oder ist zu lang
- der Tooltip setzt «Speichern» noch davor

### T-OBERFLAECHE-134: Seit 3.0.0-test.58: nichts im Inhalt liegt ueber der Schrittleiste (4)


### T-OBERFLAECHE-135: Seit 3.0.0-test.58: Einpflegen springt sofort ans Ende, die Zeile passt mit 05 ins Bild

- das Einpflegen springt erst am Schluss ans Ende, die Animation laeuft ungesehen
- 05 wird nicht kuerzer, wenn die Zeile «eingepflegt» darueber steht

### T-OBERFLAECHE-136: Seit 3.0.0-test.58: die ferne Ablage misst eine sichtbare Karte, wenn 01 ausgeblendet ist


### T-OBERFLAECHE-137: Seit 3.0.0-test.59: das Vorlagenmenue steht symmetrisch zur Karte

- das Vorlagenmenue laeuft rechts bis an den Fensterrand statt symmetrisch zur Karte

### T-OBERFLAECHE-138: Seit 3.0.0-test.59: rote und gruene Ringe gleich dick

- der rote Ring sitzt anders als der gruene (eigenes inset)

### T-OBERFLAECHE-139: Seit 3.0.0-test.61: «Prompt & maskierter Text» auch nebeneinander offen im Fluss


### T-OBERFLAECHE-140: Seit 3.0.0-test.61: Tab in der sichtbaren Reihenfolge, Hauptknoepfe unter der Karte inbegriffen

- der untere «Neu» kommt nicht vor «Kopieren»
- «In Prompt übernehmen» in der Bedienung ist halb breit und schneidet ab
- von der Schrittleiste aus faellt Tab in die Reihenfolge des Quelltexts

### T-OBERFLAECHE-141: Seit 3.0.0-test.62: Hilfe und Bedienung zeigen das Fenster, wie es ist

- die Hilfe beschreibt noch die orange gestrichelte Zone
- die Hilfe verweist auf einen nummerierten Schritt
- die Hilfe beschreibt einen Hinweis, den es am Knopf nicht mehr gibt
- die Beschriftungen fehlen in texte_*.js
- [^
- die Reiter der Bedienung sind keine Laschen wie in der App

### T-OBERFLAECHE-142: Seit 3.1.0: was lesbar hinausgeht, steht ueber dem Sendeknopf

- auf dem Handy fehlt «Verlaesst Ihr Geraet»
- die Zeile steht da, obwohl alles maskiert wird
- mit der Maus steht der Satz doppelt (Tooltip und Zeile)

### T-OBERFLAECHE-143: Seit 3.1.0: Einstellungen gelten nach dem Neuladen, jeder Lauf hat seine Kennung, ein Schritt zurueck

- der Hinweis folgt der Einstellung statt dem letzten Lauf
- der Hinweis nennt, was der Lauf maskiert hat
- kein «Rückgängig» nach dem Entfernen
- «Rückgängig» stellt nicht alles her
- kein «Rückgängig» im Vokabular
- «Rückgängig» verwirft eine Aenderung im Vokabular
- «Rückgängig» wuerde eine neuere Aenderung verwerfen
- eine Kennung ausserhalb eines Laufs
- der Lauf traegt keine Kennung
- Abbrechen beendet die Arbeit auf dem Server nicht
- die Kennung bleibt nach dem Lauf stehen
- erster Start: nicht vier Seiten
- kein Weg zu allen Seiten
- im Menue nicht alle Seiten

### T-OBERFLAECHE-144: Seit 3.5.0: ein PDF mit Passwort fragt danach und legt sich dann selbst ab

- die geoeffnete Fassung ist nicht die abgelegte Datei
- nach dem richtigen Passwort steht noch ein Fehler da
- das Passwort steht lesbar im Feld
- das Passwort bleibt im Feld liegen
- ein Name wird verdeckt eingegeben

### T-OBERFLAECHE-145: Seit 3.5.0: eine bearbeitete Datei kommt mit den echten Werten zurueck

- ohne Vokabular ist der Knopf frei
- ohne Vokabular geht eine Datei hinaus
- mit Vokabular ist der Knopf grau
- der Text in 04 ist nicht mehr da

### T-OBERFLAECHE-146: Seit 3.5.0: mehrere Dateien auf einmal werden ein Text, keine geht wortlos verloren

- der Dateiname steht im Text
- eine einzelne Datei gilt als abgelegt

### T-OBERFLAECHE-147: Seit 3.5.0: mehrere Dateien kommen maskiert in einem ZIP, und bearbeitet wieder zurueck

- der Knopf bleibt nach einer Aenderung in 01
- gleiche Namen

## `tests/test_pack.py`

Der Pack ist ein Parameter, kein fester Name (seit 2.8.0, Gemini Ge4, Opus G2).

### T-PACK-1: Kein fester Packname in Kern, Dienst und Werkzeugen

- nur … Dateien gefunden, Suchpfad falsch?
- …: fester Pack …, `packs.aktiv()`, `load_pack()` oder `pack.get_injector()` nehmen
- Ausnahme … gibt es nicht mehr, streichen

### T-PACK-2: Der Lader findet Packs selbst und kennt eine Vorgabe

- AVAILABLE … statt …
- die Vorgabe steht nicht vorne
- ohne MASCHERA_PACK nicht die Vorgabe
- load_pack() ohne Namen laedt nicht die Vorgabe
- ein unbekannter Pack aus MASCHERA_PACK wurde still angenommen
- der Pack liefert keinen Dokumentgenerator ueber get_injector()

### T-PACK-3: Der Dienst folgt MASCHERA_PACK

- serve.py mit MASCHERA_PACK=xx lief an: …

### T-PACK-4: Die Wortlisten der Nachbearbeitung kommen aus dem Pack, auch aus einem zweiten

- core.woerter.… ist nicht die Liste des Packs
- der erste Pack verwirft «Zorp»
- der zweite Pack bekommt die Leerwoerter des ersten
- die Webendungen kommen nicht aus dem Pack
- ein Tippfehler im Namen einer Liste faellt nicht auf
- core/nachbearbeitung/ nicht gefunden, die Pruefung liefe ueber nichts
- core/….py laedt den Pack beim Import
- core/….py traegt wieder eine Wortliste (Zeile …)

## `tests/test_patterns.py`

Test der Regex-Recognizer (SPEC §3 Stufe 1 und 2).

### T-PATTERNS-1: Treffer in vier Sprachen

- … Positivfaelle nicht erkannt: …

### T-PATTERNS-2A: Amtliche Form mit einer falschen Ziffer, ohne Etikett (seit 3.5.0)

- …: … bleibt offen

### T-PATTERNS-2: Decoys und Negativanker


### T-PATTERNS-2B: Behoerdenmuster: der Name endet, wo der Satz weitergeht


### T-PATTERNS-2C: Firmenmuster greift nicht auf das Wort davor ueber

- Firmenmuster frisst das Wort davor: … in …
- Behoerdenmuster: … nicht sauber abgegrenzt -> …
- Behoerdenmuster frisst weiter: …
- … faelschlich erkannt in … (…)

### T-PATTERNS-3: Falsch-Positiv-Rate der Pruefsummen auf Zufallsziffern

- EAN-13-Trefferquote unerwartet
- Luhn-Trefferquote unerwartet

### T-PATTERNS-9: USERNAME, Etikett gegen Paarschreibweise

- USERNAME … -> …, erwartet …

### T-PATTERNS-10: IPADDRESS, Uhrzeit gegen IPv6

- IPADDRESS … -> …, erwartet …

### T-PATTERNS-11: ORG, Behoerdennamen viersprachig

- ORG … -> …, erwartet …

### T-PATTERNS-12: Katalog der Merkmale, verankerte Auspraegungen

- … … -> …, erwartet …

### T-PATTERNS-13: Gegenpruefung 27.11.2026: Schreibweisen, die durchrutschten

- … nicht erkannt: … -> …
- …: Rest im Klartext … -> …
- zu viel maskiert: … -> …

### T-PATTERNS-14: Gegenpruefung 28.11.2026: weitere Schreibweisen

- … nicht erkannt: … -> …
- …: Rest … im Klartext -> …
- Menge oder Ort: … -> …
- zu viel maskiert: … -> …

### T-PATTERNS-15: Letzte Gegenpruefung 28.11.2026: typografische Striche, GLN gruppiert, IBAN mit / und drei Zeilen

- … nicht erkannt: … -> …
- …: Rest … im Klartext -> …

### T-PATTERNS-16: Umbau Schritt 5: Kern und Dienst importieren keinen Pack fest

- …: fester Pack-Bezug …
- …: Schweizer Tag … im Code statt im Pack
- taxonomy.yaml traegt schwere/kennung/weiterverfolgen nicht wie vorher die Listen im Kern
- validate() meldet Befunde
- Adapter ohne NAME/PACK_DIR
- Adapter liefert die Pruefsummen nicht
- IBAN-Pruefung im Kern falsch

### T-PATTERNS-17: Datum und Zeit auf Plakaten (seit 3.5.0)

- …: …

### T-PATTERNS-18: Tabellen: keine Nummer ueber zwei Spalten, keine mitten in einer Zahl (seit 3.5.0)

- … …: …

### T-PATTERNS-19: Name in einem sozialen Netz (seit 3.5.0)

- …: …

## `tests/test_pdf_archiv.py`

PDF/A bleibt PDF/A, und keine Angabe des Originals kommt dabei mit.

### T-PDF-ARCHIV-1: Vermerk, Farbprofil und eingebettete Schrift bleiben

- Teil …: Vermerk fehlt
- Teil …: Farbprofil fehlt
- Teil …: Schrift nicht eingebettet
- Teil …: Platzhalter fehlt

### T-PDF-ARCHIV-2: Kein Text aus Metadaten, Farbabsicht oder Profil kommt mit

- Teil …: der Name steht noch in der Datei
- Profil nicht geleert
- abgeschnittenes Profil angenommen
- beliebige Daten als Profil angenommen
- fremde Metadaten gelten als eigener Vermerk
- Nachlese laesst fremde Metadaten durch
- ein gewoehnliches PDF gibt sich als PDF/A aus

### T-PDF-ARCHIV-3: veraPDF

- PDF/A-…b: …

## `tests/test_randfaelle.py`

Seltene Wege, die bis 3.5.0 keine Pruefung ging.

### T-RANDFAELLE-1: PDF: Zeichenketten mit Escapes, Klammern und ungeraden Hexziffern

- …: … bis …
- … wird …
- unlesbarer Strom geht durch: …

### T-RANDFAELLE-2: OpenDocument: Betraege rechnen nach dem Rueckweg wieder

- Betrag: …
- Text oder Telefonnummer wurde zur Zahl
- die Formel behaelt ihr altes Ergebnis: …
- 12000 Betraege dauern … s

### T-RANDFAELLE-3: Der angegebene Zeichensatz: HTML, Mail und Kontakte

- iso-8859-15: …
- Kopf: …
- Name nur mit dem richtigen Zeichensatz lesbar: …
- JSON in cp1252: …
- … mit …: …
- … mit …: … s

### T-RANDFAELLE-4: Mail: eine weitergeleitete Nachricht in base64

- innere Mail fehlt: …

### T-RANDFAELLE-5: Schwarze Hinterlegung: an der richtigen Stelle zwischen den Eigenschaften

- offenes Element angenommen

### T-RANDFAELLE-6: Der Dienst: Rueckfall bei Word, Absagen je Art, `ohne` als Text, Mailbox

- …: …
- …: kein Hinweis
- …: … …
- …: die Absage nennt den Wert
- `ohne` als Text: …
- Mailbox: …

### T-RANDFAELLE-7: MCP: eine falsche Gegenseite beendet die Bruecke nicht

- … …: …
- Dienst weg
- Argumente … gehen durch
- params als Liste
- initialize mit Liste
- unbekannte Methode

### T-RANDFAELLE-8: Eigene Regeln lassen sich nicht speichern (Platte voll, Ordner gesperrt)

- … …

### T-RANDFAELLE-9: Maskieren: Ueberlappung, Namensteile, dieselbe Angabe in zwei Schreibweisen

- Pruefziffer vor Laenge: …
- die laengere Stelle gilt: …
- Teile: …

### T-RANDFAELLE-10: Lange Kopfzeilen einer Mail: schnell, vollstaendig, entschluesselt (seit 3.5.0)

- ……: … s, …
- lange Empfaengerliste: …

### T-RANDFAELLE-11: Erkennungsmuster: lange Woerter und Zahlenreihen kosten keine Minuten (seit 3.5.0)

- … mal viele: … s
- …: …

## `tests/test_rauschen.py`

Rauschen und Haltezone, zwei Lehren aus der Auswertung.

### T-RAUSCHEN-1: Rauschen erzeugt echte Tippfehlerarten

- zu wenig Vielfalt: …
- die gemessene Vertauschung 'Pasqaule' kommt nicht vor
- Versalien fehlen (Formulare in Grossschrift)
- aufgeloester Umlaut fehlt: …

### T-RAUSCHEN-2: Der erste Buchstabe bleibt unangetastet

- …: Anfangsbuchstabe veraendert -> …

### T-RAUSCHEN-3: Kurze Werte bleiben unberuehrt

- … wurde veraendert

### T-RAUSCHEN-4: Pruefsummen-Tags werden NICHT verrauscht

- … steht in VERRAUSCHBAR

### T-RAUSCHEN-5: Halterzone: Training und Auswertung teilen keinen Wert

- Ueberschneidung: …
- zusammen nicht vollstaendig
- Halterzone ist … %, erwartet rund 10 %
- 'ORG@de' wird nicht geteilt, Sprachzusatz nicht abgeschnitten? Ueberschneidung: …
- 'ORG@de' liefert eine leere Zone
- ORG-Ziehungen teilen … Wert(e) ueber die Zonen

### T-RAUSCHEN-6: Geschlossene Listen bleiben ganz

- … wurde aufgeteilt

### T-RAUSCHEN-7: Die Trennung ist reproduzierbar

- andere Reihenfolge ergibt eine andere Halterzone

## `tests/test_rechenwerk.py`

Das Rechenwerk: Grafikkarte nur, wenn sie dasselbe rechnet und schneller ist. Ohne Karte pruefbar: eine Attrappe steht fuer onnxruntime.

### T-RECHENWERK-1: Die Grafikkarte rechnet nur, wenn sie taugt

- gute Karte nicht genommen: …
- DirectML ohne die verlangten Einstellungen
- Karte «…» wird genommen
- «…» ohne Grund: …

### T-RECHENWERK-2: Faellt die Karte aus, rechnet der Prozessor dasselbe Fenster nach

- die Karte taugte beim Start
- ein Fenster ging verloren oder ist anders
- kein Wechsel: … …

### T-RECHENWERK-3: Abschalten, kein Netz, kein Pack ohne Karte

- MASCHERA_RECHENWERK=cpu gilt nicht
- ein Anbieter im Netz wird gebraucht
- Azure steht in der Liste

### T-RECHENWERK-4: Der Prozessor rechnet mit fester Fadenzahl (seit 3.5.0)

- vier Faeden auf zwei Kernen: …
- ein zugeteilter Kern zaehlt als mehrere
- ohne /sys keine Null
- Fadenzahl … nicht gesetzt

### T-RECHENWERK-5: Die Auskunft nennt, wer rechnet und warum (seit 4.0.0)

- Karte «…»: …
- «…»: Zeiten …
- «…»: kein gueltiges JSON: …
- der Text des Treibers steht in der Auskunft: …
- die Art des Fehlers fehlt
- Ausfall: …
- Paket ohne Karte: …
- der Schalter steht nicht in der Auskunft

## `tests/test_regressionen.py`

Regressionen: bekannte Fehlerklassen von PII-Erkennern.

### T-REGRESSIONEN-0: Ohne eigenen Punkt

- … IBAN nicht gefunden
- … IBAN nur teilweise erfasst, der gefaehrliche Fall
- … Falsch-Positive auf Prosa
- … von … Dokumenten haben Daten in falscher Reihenfolge
- unplausible Geburtsjahre: …
- benachbarte Slots mit gleichem Tag muessten gemeldet werden
- verschiedene Tags nebeneinander sind KEIN Befund
- Slots mit Trenntext duerfen nicht gemeldet werden
- eigene Vorlagen verletzen die Regel: …
- literaler Escape muesste gemeldet werden
- Normalisierung behebt es nicht
- Normalisierung erzeugt keinen echten Umbruch
- … Platzhalter kleben an einem Wortzeichen: …
- amount-Decoys nicht einheitlich: …

## `tests/test_release.py`

Der Weg vom Commit zum Release: Pruefungen, Signatur, Uebergabe der Bauten.

### T-RELEASE-37: Gesamtanalyse 1.12.2026 (G5): ruff mit festen Regeln und festem Job

- pyproject.toml: ruff prueft nicht alle vereinbarten Klassen: …
- pyproject.toml: unbegruendete Ausnahmen in ruff: …
- tests.yml: kein Job ruff mit fester Fassung aus sperre/werkzeuge.txt
- ausliefern.fish liest die ruff-Fassung nicht aus sperre/werkzeuge.txt

### T-RELEASE-40: Testlaeufer: --nur waehlt aus, --streng macht Uebersprungenes zum Fehler

- ohne --streng: rc=…, …
- mit --streng: rc=… statt 1
- --nur waehlte nicht genau eine Pruefung
- --neben verschluckt ein Ergebnis: rc=…
- --neben liess Pruefungen aus: …
- run_tests.py: ALLEIN fehlt
- ALLEIN nennt …, die es nicht gibt

### T-RELEASE-45: Die Pruefungen laufen auf den Fassungen, die ausgeliefert werden

- tests.yml: Jobs … statt tests, ruff, neueste, firefox
- tests.yml, Job tests: sperre/….txt nicht mit --require-hashes
- tests.yml, Job tests: torch nicht ohne Index aus dem geprueften Download
- tests.yml, Job tests: installiert noch aus einer offenen Liste
- tests.yml, Job tests: Fassungsabgleich nicht direkt vor den Pruefungen (…)
- tests.yml: der Fassungsabgleich liest nicht alle drei Sperrlisten oder haelt nicht an
- tests.yml, Job …: haelt den Lauf an (continue-on-error fehlt)
- tests.yml, Job …: laeuft auch im Release
- tests.yml, Job neueste: installiert nicht die neuesten Fassungen
- …: pip install ohne Pruefsumme: …

### T-RELEASE-48: Windows wird im Release mit Certum signiert, das Geheimnis nur im Signier-Job

- pakete.yml: kein Job windows-signieren in der Umgebung signatur nach dem Bau
- pakete.yml: ein CERTUM-Geheimnis ausserhalb von windows-signieren
- pakete.yml: windows-signieren meldet nicht an oder signiert nicht
- release.yml signieren: …, Kapitel 12 sagt …
- certum_anmelden.ps1: Installer ohne Pruefsumme oder Signaturpruefung
- certum_anmelden.ps1: Geheimnis oder Code in der Ausgabe
- certum_anmelden.ps1: tippt, ohne zu pruefen, ob SimplySign vorne ist
- Workflow: Inno Setup ohne feste Fassung
- pakete.yml: ein Windows-Job holt Inno Setup nicht ueber inno_setup.ps1
- inno_setup.ps1: ohne feste Fassung, Fassungspruefung oder Signaturpruefung
- inno_setup.ps1: Aussteller von ISCC.exe nicht geprueft
- windows_bauen.py: Signatur ohne Zeitstempel oder ohne Nachpruefung
- maschera.iss: Installer oder Deinstallierer unsigniert

### T-RELEASE-50: Was release.yml nach dem Bau liest, raeumt der Bau nicht weg

- release.yml liest dist/AppDir, baut aber ohne MASCHERA_APPDIR_BEHALTEN
- appimage_bauen.fish raeumt AppDir auch mit MASCHERA_APPDIR_BEHALTEN weg
- inno_setup.ps1: Fassung nur aus ProductVersion oder nur am Anfang verglichen
- maschera.iss sucht das Modell unter …, windows_bauen.py legt es unter … ab
- release.yml ruft pakete.yml mit signieren, aber ohne secrets: inherit
- Signier-Job bekommt nicht alles, was maschera.iss liest: … gegen …
- Signier-Job laedt den Ordner nicht nach dist/windows-bau
- certum_anmelden.ps1: TOTP nicht aus totp.ps1 oder ohne Selbsttest vor dem ersten Code
- TOTP-Rechnung doppelt oder wieder mit -shl (Typregeln von PowerShell)
- totp.ps1: Normwerte … stimmen nicht
- totp.ps1: nicht drei Verfahren im Selbsttest
- certum_anmelden.ps1: Zertifikat ohne @(...) zugewiesen, .Count scheitert unter StrictMode

### T-RELEASE-51: Windows: ohne Zutun ohne Administratorrechte, fuer den ganzen Rechner nur per Befehl

- Rechte des Installers: …
- WINDOWS.md nennt den Befehl fuer Organisationen nicht

## `tests/test_rueckweg.py`

Eine bearbeitete Datei zurueckwandeln (seit 3.5.0, `core/dokumente/rueckweg.py`).

### T-RUECKWEG-1: Word: ueber Laeufe verteilt, ohne schwarzen Grund, der Rest Byte fuer Byte

- ein unberuehrter Absatz ist veraendert
- verteilter Platzhalter: …
- Sonderzeichen oder Umbruch im Wert
- Hinterlegung: …
- gezaehlt …, unbekannt …
- Kopfzeile

### T-RUECKWEG-2: Word: hin und zurueck ergibt denselben Text

- nicht maskiert, die Probe taugt nichts
- anders: …
- schwarzer Grund bleibt

### T-RUECKWEG-3: Excel: Betrag und Datum rechnen wieder, Blattname und Bezug, Text bleibt Text

- fehlt: …
- Mappe: …
- Telefon
- 1904: …

### T-RUECKWEG-4: OpenDocument und PowerPoint

- Text: …
- Link: …

### T-RUECKWEG-5: Text, falsche Datei, kaputte Datei

- …
- cp1252
- …: keine Absage
- …: …

### T-RUECKWEG-6: OpenDocument und Excel: hin und zurueck ergibt denselben Text

- …: nicht maskiert
- …: … statt …
- schwarzer Grund in OpenDocument

### T-RUECKWEG-7: Formeln neben einem Blattnamen, Platzhalter nur in Attributen (seit 3.5.0)

- …: Formel …
- …: …
- nur im Blattnamen: nicht gezaehlt
- nur im Alternativtext: nicht gezaehlt

### T-RUECKWEG-8: Ein Wert mit Sonderzeichen macht CSV, YAML, XML und HTML nicht kaputt (seit 3.5.0)

- CSV mit Strichpunkt: …
- CSV mit Komma
- TSV
- YAML: gewoehnlicher Wert unveraendert
- YAML
- XML mit Steuerzeichen
- HTML-Link: …

### T-RUECKWEG-9: Sammlungen in YAML, Skript mit Leerraum, Blattnamen in OpenDocument und Pivot (seit 3.5.0)

- YAML …: …
- HTML …: …
- ODS …: …
- ODS zurueck …: …
- Excel …: …

## `tests/test_scan_lagen.py`

Scans in jeder Lage: schief, quer, auf dem Kopf, blass.

### T-SCAN-LAGEN-1: Schief, quer, auf dem Kopf, im Schatten, blass (seit 3.1.0)

- Texterkennung fehlt, Punkt 15 nicht pruefbar
- …: nicht gelesen …
- …: Drehvermerk der Seite geaendert
- …: Wert blieb lesbar
- …: neben den Balken verschwand …

### T-SCAN-LAGEN-2: Scan und Bild in einem Zug, Seiten zugleich gelesen, gleiches Ergebnis (seit 3.1.0)

- zugleich gelesen steht ein anderer Text da
- der Prueftext enthaelt die Werte nicht
- PDF: in einem Zug entsteht etwas anderes als in zwei Schritten
- Bild: in einem Zug entsteht etwas anderes als in zwei Schritten
- ein gescheiterter Teilprozess laesst Seiten aus
- Fortschritt zaehlt … statt 5 Seiten
- verteilt wurden die Seiten …

### T-SCAN-LAGEN-3: Quer eingefuegte Bilder in einer Textseite, auch mit Drehvermerk (seit 3.1.0)

- Bild …, Vermerk …: nicht gelesen
- Drehvermerk geaendert
- Bild …, Vermerk …: Balken im Text falsch
- Bild …, Vermerk …: … der Seite geaendert
- eine der zwei Stellen fehlt

### T-SCAN-LAGEN-4: Ein einzelner Name im Bild, in jeder Lage (seit 3.1.0)

- …, … Grad: nicht gelesen
- eine Buchstabenfolge auf dem Kopf gilt als Name

## `tests/test_scan_pdf.py`

Ein gescanntes PDF ohne Textebene, der stille Nullbefund.

### T-SCAN-PDF-1: Der Leser meldet den leeren Scan

- unerwarteter Text: …
- keine Warnung, nur: …
- die Warnung nennt den Grund nicht

### T-SCAN-PDF-2: Ein PDF MIT Textebene wird normal gelesen

- Text nicht gelesen: …
- warnt ohne Grund: …

### T-SCAN-PDF-3: Der Endpunkt reicht die Warnung durch, statt sie zu ersetzen

- Status … statt 400
- die Meldung nennt den Grund nicht: …
- die Warnung des Lesers wurde durch die kurze Fassung ersetzt
- keine Hinweise im Fehlerkoerper

### T-SCAN-PDF-4: Ein lesbares PDF laeuft normal durch

- Status …: …
- AHV-Nummer nicht maskiert
- gefunden: …

### T-SCAN-PDF-5: Die Oberflaeche zeigt den Grund, nicht nur den Status

- die Oberflaeche liest die Hinweise aus dem Fehlerkoerper nicht
- die Oberflaeche kennt das Feld `hinweise` im Fehlerfall nicht

### T-SCAN-PDF-6: Brotli erreicht MuPDF nicht: die rohe Datei

- Laenge geaendert: …
- nicht ueberschrieben: …
- nicht erkannt: …

### T-SCAN-PDF-7: Gewoehnliche PDF fallen nicht durch

- zu Unrecht: …
- aehnliche Namen werden ueberschrieben
- Binaerdaten werden veraendert
- Binaerdaten loesen die Wache aus
- ein Name, der mit /Xb beginnt, loest aus
- XML in einem Anhang loest aus
- Text oder Flate loest aus
- nicht erkannt: …

### T-SCAN-PDF-8: Der ganze Weg: echtes MuPDF, je Fall ein Prozess

- …: …
- … erreicht den Decoder: MuPDF haengt
- gesundes PDF …: …
- Status …
- Antwort …

### T-SCAN-PDF-9: Der PDF-Leser laeuft in einem eigenen Prozess (seit 2.5.1)

- ein haengender Leser haelt den Dienst fest
- falscher Grund: …
- ein abgestuerzter Leser liefert Text
- der Leser ignoriert PYTHONPATH: …
- Text fehlt: …
- Hinweis … fehlt: …
- Metadaten landen im Text

### T-SCAN-PDF-10: Gegenpruefung 28.11.2026: verschachtelte Strings, lange Arrays, Koeder

- nicht erkannt: …
- … fehlt: …

### T-SCAN-PDF-11: Letzte Gegenpruefung 28.11.2026: Kommentare um Strings, Hex-Namen, Koeder im Strom

- nicht erkannt: …
- … fehlt: …

### T-SCAN-PDF-12: Der Balken kennt die Seiten (seit 3.0.0-test.19)

- nicht 2 x (1 + 4) Meldungen: …
- nicht steigend von 0 bis 999: …
- erster Durchgang endet nicht bei der Haelfte: …
- nach dem Lauf wird die Anzeige nicht zurueckgesetzt
- nach dem Lauf meldet noch jemand
- /api/lesen meldet die Seiten nicht: … …
- nach /api/lesen steht die Anzeige noch auf «laeuft»
- /api/dokument meldet nicht steigend bis zum Schluss: … …
- /api/dokument nennt die Schritte nicht: …
- die Seiten fehlen in der Meldung
- Stand: …
- nach /api/dokument steht die Anzeige noch auf «laeuft»

### T-SCAN-PDF-13: Nach dem Schwaerzen bleibt der Rest der Zeile stehen (seit 3.0.0-test.48)

- …: Wert steht noch im Text
- …: «Frau» rueckt von … nach …
- Rueckstrich, q/Q oder Kommentar falsch: …
- Zerleger greift ins Bild oder laesst danach liegen: …
- zwei Byte je Zeichen: …
- unbekannte Codierung zerlegt: …

### T-SCAN-PDF-14: Der Leserbefehl nimmt nur feste Arten und keinen Pfad wie eine Option (seit 3.1.0)

- Leserbefehl nimmt … …
- stdin-Lauf geht nicht mehr

### T-SCAN-PDF-18: Die Gliederung fuer Vorleseprogramme bleibt, ihre Texte nicht (seit 3.1.0)

- Gliederung falsch: …
- ein Name steht noch im Strukturbaum
- Texte stehen noch im Strukturbaum
- Lage oder Sprache fehlen
- Verbindung zur Seite fehlt: …

### T-SCAN-PDF-20: Kein Name in versteckten Angaben eines PDF (seit 3.1.0)

- …: Name noch in der Datei
- eine erlaubte Einstellung ging verloren
- …: Verweis verloren
- die Ebene ist nicht mehr umschaltbar
- die Nachlese uebersieht einen PDF-Namen
- ein Schriftname gilt als Rest
- ein Name der Norm gilt als Rest
- die Nachlese uebersieht einen kurzen PDF-Namen

### T-SCAN-PDF-21: Ein Brotli-Name zufaellig in Bilddaten haelt nichts auf, als Filter schon (seit 3.1.0)

- …: die Bilddaten wurden veraendert
- …: die Bytes fuer weitere Leser weichen ab
- …: nicht geschwaerzt
- …: das Original erreicht MuPDF
- …: gilt als unveraendert
- …: …
- …: geschwaerzt statt abgewiesen
- der Koeder: Seite nicht gelesen
- der Koeder bringt einen Brotli-Filter zu MuPDF

### T-SCAN-PDF-22: Woerter ueber zwei Zeilen werden im PDF wieder ganz, auch fuer Balken und Nachlese (seit 3.5.0)

- … wird …
- …: Stellen passen nicht
- gelesen: …
- nach dem Schwaerzen: …
- Nachlese meldet …
- Fehlalarm an der Trennstelle: …

### T-SCAN-PDF-23: Die Schlusskontrolle liest jedes Bild einmal, auch schmale Streifen (seit 3.5.0)

- Streifen in Lage …: der Name wird nicht gelesen
- falsche Lagen fuer einen Streifen
- dasselbe Bild … mal gelesen
- der Name im Streifen bleibt unbemerkt: …
- gelesene Lagen: …
- Streifen auf einer Scanseite: nicht gelesen

### T-SCAN-PDF-24: Platzhalter bleiben in ihrem Balken und liegen nicht aufeinander (seit 3.5.0)

- Platzhalter: …
- … laeuft aus dem Balken
- aufeinander liegende Balken falsch beurteilt

### T-SCAN-PDF-25: PDF mit Passwort sagt es, und Platzhalter stehen in der Folge des Textes (seit 3.5.0)

- PDF mit Passwort wurde gelesen
- Passwort: …
- nur gegen Aendern gesperrtes PDF: nicht gelesen
- Folge: …

### T-SCAN-PDF-26: Hinter einem Link bleibt nichts, auch wenn die Gliederung ihn nennt (seit 3.5.0)

- Rest gemeldet: …
- ein Link steht noch in der Datei
- die Gliederung ging verloren

### T-SCAN-PDF-29: Formulare mit einem Kaestchen je Buchstabe (seit 3.5.0)

- Kaestchen …: … nicht gelesen: …
- Kaestchen …: … liegt falsch: … …
- Kaestchen …: Raender als Schrift gelesen: …
- Reihe nicht erkannt: …
- zweistellige Zahlen im Kalender zusammengerueckt
- drei Kaestchen sind noch keine Reihe

### T-SCAN-PDF-30: Auf einer Textseite liest die Texterkennung nur, wo etwas steht (seit 3.5.0)

- … steht … mal im gelesenen Text
- der Name liegt falsch: …
- nicht nur die Flaechen gelesen: …
- eine leere Seite hat Flaechen
- ein stehendes Rechteck («I») gilt als Balken
- ein Balken gilt als Schrift
- helle Schrift in einem Balken faellt weg
- Bilder falsch zusammengefasst

### T-SCAN-PDF-31: Zeichensalat aus einem Foto kommt nicht in den Text, Listen und Kuerzel schon (seit 3.5.0)

- eine Namensliste gilt als verstreut
- Kuerzel gelten als verstreut
- Schnipsel kreuz und quer gelten als Text
- … im Foto faellt mit dem Rauschen weg
- drei Schnipsel gelten als Text
- … faellt weg
- ein leeres Bild ist kein Rauschen
- zwei Stuecke, beide so gross wie das Bild, gelten als Text
- ein Stueck so gross wie das Bild liegt ueber anderen und gilt als Text
- ein kleiner Name unter einem Riesenstueck faellt weg
- zwei schraege kurze Woerter fallen weg
- ein Name zwischen Schnipseln faellt weg (…)
- ein erfundenes Wort haelt den Zeichensalat fest
- bei wenigen Stuecken entscheidet der zweite Blick
- der Salat aus dem Portraet gilt als Text
- Salat faellt nicht je Flaeche weg
- ein Foto ohne Schrift hat Text

### T-SCAN-PDF-32: Die Suche nach Linien rechnet am Stueck dasselbe wie Punkt fuer Punkt (seit 3.5.0)

- Laeufe in …x… falsch
- Maske aus Laeufen in …x… falsch
- um … Punkte verbreitert: falsch
- Linie bleibt, oder Balken und Streifen fallen weg

## `tests/test_scan_tabellen.py`

Schiefe Scans in jedem Winkel und gescannte Tabellen.

### T-SCAN-TABELLEN-1: Schiefe Scans in jedem Winkel, Schraffuren stoeren nicht (seit 3.5.0)

- … Grad, Schraffur …: …
- … Grad: Balken an der falschen Stelle
- Foto mit 18 Grad: …
- 45 Grad sieht ohne Zeilen scharf aus: …
- 45 Grad: Balken … Punkt hoch statt rund 12
- Zeichensalat: …

### T-SCAN-TABELLEN-2: Gescannte Tabellen mit Linien und kleine Logos werden gelesen (seit 3.5.0)

- Tabelle …: … von 20 Namen, …
- Tabellenbild im Text: …
- Tabellenbild geschwaerzt: …, …
- Gestreifte Tabelle: … von 24 Namen
- Titel oder Unterstrichenes: …
- Formular …: …
- Schrift fuer eine Linie gehalten
- Logos: …
- Logos: Name noch lesbar oder Text weg
- Zeichensalat noch einmal gelesen
- Franzoesisch nicht mit seiner Sprache zuerst gelesen

## `tests/test_schnittstelle.py`

Die Schnittstelle fuer andere Programme: `/v1` und die MCP-Bruecke (seit 2.10.0, S11).

### T-SCHNITTSTELLE-1: /v1 antwortet in der Form, die /v1/openapi.json beschreibt

- /v1/mask: … …
- /v1/mask Felder … != OpenAPI
- /v1/mask stats …
- Fundstellen haben nicht die Felder von Entity
- ein Wert blieb im maskierten Text: …
- `text` einer Fundstelle passt nicht zu start/end
- /v1/analyze Felder …
- /v1/analyze gibt Woerterbuch oder Text mit
- /v1/unmask Felder …
- Rueckwandlung stimmt nicht
- nicht_gefunden: …
- /v1/status Felder …
- /v1/status nennt nicht alle Typen
- /v1/openapi.json fehlt oder unvollstaendig
- Datei mit keep=PHONE: …
- /v1 ohne Cache-Control: no-store

### T-SCHNITTSTELLE-2: Fehler unter /v1 in einer Form, auch die der Wachen

- …: … …
- …: Form der Oberflaeche statt /v1

### T-SCHNITTSTELLE-3: Im Fenster ist /v1 zu, bis der Anwender den Schalter einschaltet

- Vorgabe ist nicht aus: …
- der Sitzungsschluessel oeffnet /v1
- Zustand meldet im Fenster keinen Schalter
- Zustand meldet ohne Fenster einen Schalter
- Einschalten ohne Sitzungsschluessel ging durch
- Schluessel sieht falsch aus: …
- mit Schluessel abgewiesen: …
- mit Schluessel keine Maskierung
- falscher Schluessel nicht mit 401 abgewiesen
- ohne Schluessel bei eingeschaltetem Schalter
- der Schluessel steht im Klartext in der Datei, oder kein Fingerabdruck
- /api/einstellungen: an=… hash=…
- ein PUT der Einstellungen schaltete die Schnittstelle aus
- ein neuer Schluessel ersetzt den alten nicht
- Ausschalten scheitert
- nach dem Ausschalten gilt der Schluessel noch
- ohne Fenster laesst sich der Schalter setzen
- ohne Fenster ist /v1 nicht wie /api offen

### T-SCHNITTSTELLE-4: MCP: zum Modell geht nur maskierter Text, nie ein Wert

- initialize: …
- Werkzeuge: …
- mask_file: …
- mask_text: …
- unmask_to_file: …
- Datei falsch zurueckgewandelt
- Klartextdatei fuer andere lesbar: …
- eine bestehende Datei wurde ueberschrieben
- ein relativer Pfad wurde angenommen
- unbekannte mask_id schrieb eine Datei
- unmask_to_file schrieb …
- eine .md wurde abgewiesen
- mask_file las … aus einem versteckten Ordner
- MASCHERA_MCP_ORDNER: … … …
- MASCHERA_MCP_ORDNER=… gibt jeden Ordner frei
- ohne freigegebene Ordner kein Hinweis
- die Bruecke kennt eine andere Uploadgrenze
- eine zu grosse Datei wird gelesen
- zu grosse Datei: …
- unbekannte Methode
- ein Wert ging an das Modell: ……
- Woerterbuch oder Original in einer Ausgabe der Bruecke

### T-SCHNITTSTELLE-5: MCP spricht UTF-8, auch wenn die Pipe einen anderen Zeichensatz meint (Windows)

- Umlaute verstuemmelt: …

## `tests/test_schreibweisen.py`

Schreibweisen: einzelne Formen, die nicht durchrutschen duerfen, MIT Modell.

### T-SCHREIBWEISEN-1: Jede Schreibweise ist ganz maskiert


## `tests/test_schriften.py`

Schriften, vorhanden, lokal, und was sie abdecken.

### T-SCHRIFTEN-1: Die Schriftdateien liegen da

- … woff2 statt 10
- … KB, mehr als erwartet

### T-SCHRIFTEN-2: Lizenz und Herkunft sind dabei

- OFL.txt fehlt, die Lizenz verlangt sie
- OFL.txt enthaelt nicht den Lizenztext
- HERKUNFT.md fehlt

### T-SCHRIFTEN-3: Jede @font-face-Regel zeigt auf eine vorhandene Datei

- maschera.css fehlt
- … @font-face-Regeln statt 10
- @font-face zeigt ins Leere: …
- … liegt herum, wird aber von keiner Regel benutzt

### T-SCHRIFTEN-4: Kein Verweis nach aussen in der CSS

- maschera.css laedt Schriften von Google

### T-SCHRIFTEN-5: Abdeckung des amtlichen Zeichensatzes

- … nicht lesbar: …
- …: unbekannte Schrift, in LUECKEN eintragen
- …: U+… … fehlt und steht nicht in LUECKEN, im amtlichen Zeichensatz seit 11.11.2024
- …: U+… … steht in LUECKEN, ist aber vorhanden, Eintrag streichen

### T-SCHRIFTEN-6: Die vier Sprachen kommen vollstaendig durch

- … fehlen: …

## `tests/test_specs.py`

Der Anforderungskatalog in `specs/` bleibt wahr.

### T-SPECS-1: Alle Kapitel sind da

- specs/….md fehlt
- ein Kapitel in specs/ ist nicht in der Liste KAPITEL

### T-SPECS-2: Die erzeugten Teile sind aktuell

- specs/erzeugt/… ist veraltet: python3 tools/specs_bauen.py

### T-SPECS-3: Jede Kennung ist einmal vergeben

- … doppelt: …, …

### T-SPECS-4: Jeder Verweis zeigt auf etwas

- … nennt …, das es nicht gibt

### T-SPECS-5: Jede Anforderung hat eine Pruefung oder sagt, dass sie keine hat

- …: «…» nennt keine Pruefung

### T-SPECS-6: Keine toten Links

- …: Link … zeigt ins Leere

### T-SPECS-7: Kein Gedankenstrich in den Texten

- …: Gedankenstrich in «…»

### T-SPECS-8: Jeder Endpunkt und jedes Tag ist beschrieben

- 07_api.md beschreibt … nicht
- 06_erkennung.md nennt … nicht

### T-SPECS-9: Jeder neue Pruefpunkt gehoert zu einer Anforderung

- … steht in keiner Anforderung: in specs/ eintragen
- … ist jetzt zugeordnet: aus der Altliste streichen
- … gibt es nicht mehr: aus der Altliste streichen

### T-SPECS-10: Ein Release ohne Durchsicht des Katalogs haelt an

- Kapitel geaendert wird abgewiesen
- Release ohne Kapitel laeuft durch
- Erzeugtes zaehlt als Durchsicht
- die begruendete Zeile wirkt nicht
- die Zeile eines aelteren Release gilt mit
- die Zeile ohne Grund gilt

### T-SPECS-11: SECURITY.md nennt die Fassungsreihe des Release

- alte Fassungsreihe in SECURITY.md laeuft durch
- die englische Zeile wird nicht verlangt

### T-SPECS-12: Die Werte im Text sind die Werte im Code

- … nennt … nicht mehr, der Code schon
- 06_erkennung.md nennt das Tag …, das es nicht gibt
- …: Text Stufe …, Code Stufe …
- …: Text …, Code …
- …: Text Budget …, Code …
- 06_erkennung.md fuehrt … Tags in den Stufen, es sind …
- 10_oberflaeche.md: ein Element des Tab-Wegs fehlt
- 10_oberflaeche.md: der Tab-Weg steht in anderer Folge als ARBEITSWEG
- 10_oberflaeche.md: das Burgermenue weicht von adressen.json ab
- 13_sicherheit.md nennt … nicht
- train.py …=…, Katalog …
- 08 fuehrt die Zeile … nicht
- train.py: … nicht mehr gefunden

### T-SPECS-13: Niemand verweist auf ein Dokument, das nur noch Wegweiser ist

- nur … Wegweiser unter docs/ erkannt
- … verweist auf …, das nur noch Wegweiser ist

### T-SPECS-14: Das englische Bedrohungsmodell haelt Schritt mit Kapitel 13

- Kapitel 13 nennt nur … Pruefungen, die Suche greift nicht
- docs/THREAT_MODEL.md nennt … aus Kapitel 13 nicht
- docs/THREAT_MODEL.md ist ein Wegweiser geworden

### T-SPECS-15: Datenblatt und Serveranleitung: vier Sprachen, bestehende Pruefungen, aktuelle Fassung

- VERSION in app/serve.py nicht gefunden
- docs/… und docs/… nennen verschiedene Pruefungen: …
- docs/… nennt …, das es nicht gibt
- die acht Dokumente nennen verschiedene Fassungen: …
- Datenblatt und Serveranleitung nennen …, VERSION ist weiter

### T-SPECS-16: Paketgroessen und Windows-Signatur: ueberall dieselbe Angabe

- Kapitel 12 uneinig: …
- …: … … statt … wie in Kapitel 12
- Kapitel 12 ohne Groesse: …
- README.de.md nennt keine Leckrate mehr
- docs/….md: Leckrate … statt … wie im README
- …: andere PyMuPDF als in der Sperrliste (…)
- release-unten.md: … … statt …
- …: … … statt …
- …: Windows-Installer noch als unsigniert beschrieben
- WINDOWS.md nennt eine andere Fassung als Kapitel 12 (…)
- …: Windows-Installer als signiert beschrieben, Kapitel 12 sagt nicht signiert

## `tests/test_streuung.py`

Was `tools/streuung.py` zusagt, als Pruefung statt als Kommentar.

### T-STREUUNG-1: Die Schwellen des Urteils

- Δ unter σ gilt nicht als aufgeloest
- Δ genau auf σ gilt nicht als aufgeloest
- Δ zwischen einem und zwei σ ist schwach
- Δ ueber zwei σ ist deutlich
- σ = 0 darf keine Division ergeben, sondern eine Auskunft
- ein unaufgeloester Unterschied darf nicht als 'kein Unterschied' ausgegeben werden

### T-STREUUNG-2: Keine Leckwerte in der Ausgabe

- tools/streuung.py benutzt .… in Zeile … anders als in len(), Leckwerte koennten in die Ausgabe geraten

### T-STREUUNG-3: Die Wache gegen σ-Vielfache bei zu wenigen Laeufen

- aus zwei Laeufen werden Vielfache ausgegeben: …
- aus drei Laeufen fehlen die Vielfachen: …

### T-STREUUNG-4: Kein zweiter Lader fuer die Golddokumente

- streuung.py holt die Golddokumente nicht ueber eval_documents.lade_gold()
- streuung.py entscheidet selbst ueber `geprueft`, diese Regel gehoert in lade_gold() und nur dorthin
- streuung.py sucht die Golddateien selbst zusammen statt ueber lade_gold()

## `tests/test_textarten.py`

Dateien, die Umlaute und Umbrueche als Zeichenfolgen schreiben (seit 3.5.0, `core/dokumente/textarten.py`).

### T-TEXTARTEN-1: RTF: Umlaute, Tabellen, Kopfzeile, Fussnote, Textfeld, Kommentar

- ein .doc ohne RTF wird gelesen
- Grund: …

### T-TEXTARTEN-2: Ein kaputtes oder boesartiges RTF haelt nichts auf

- …
- dauert … s

### T-TEXTARTEN-3: JSON, XML, HTML

- JSON: …

### T-TEXTARTEN-4: Kalender und Kontakt: umbrochene Zeilen, =C3=BC


### T-TEXTARTEN-5: Outlook ohne Textrumpf: HTML, dann gepacktes RTF

- …

### T-TEXTARTEN-6: Zurueck in JSON, HTML und CSV: das Format bleibt gueltig

- JSON

### T-TEXTARTEN-7: Die Dateiwahl bietet an, was gelesen wird


### T-TEXTARTEN-8: Maskiert im eigenen Format: HTML, JSON, XML, CSV und Text (`text_maske.py`)

- ein Bild als .txt geht ungeprueft hinaus
- Grund: …
- eine lange Kontaktdatei haelt auf: … s
- kaputte Dateien halten auf: … s

## `tests/test_typen.py`

Die Typangaben in core/, app/ und packs/ passen zueinander (seit 2.7.0).

## `tests/test_user_rules.py`

Eigene Regeln des Anwenders, Schritt 11.

### T-USER-RULES-1: Etikett, Wortliste, Kollisionen

- 2 Regeln erwartet, …
- Dossiernummer nicht maskiert
- Projektname nicht maskiert
- Nummer blieb im Klartext
- Gebuehr faelschlich maskiert

### T-USER-RULES-2: Wachen gegen Fehleingaben

- haette abbrechen muessen: …
- …: abgelehnt mit …, erwartet …

### T-USER-RULES-2B: Die alten deutschen Schluessel werden gelesen, aber gemeldet

- die alte Datei wurde nicht gelesen: … Regeln
- die Bezeichnung ging verloren: …
- nicht gemeldet: … (gemeldet: …)
- die englische Datei meldet Altlasten: …

### T-USER-RULES-3: Benutzertags koennen nie ins Training gelangen

- Benutzertag steht in der Taxonomie

### T-USER-RULES-4: MASCHERA_REGELN zeigt auf die Regeln

- MASCHERA_REGELN wurde nicht gelesen, Regeln still weg

### T-USER-RULES-5: Eigene Regeln: Wettbewerb ueber die Laenge, keine Stufe

- die Probe-Regel trifft nicht wie erwartet: …
- Modellspanne …: gewonnen hat …, erwartet […]

### T-USER-RULES-5B: Ein altes `stage` bricht nichts, und wird gemeldet

- `…: 1` bricht die Regeldatei
- `…` wird nicht gemeldet (gemeldet: …)
- `…: 1` wirkt noch, die Regel hat Stufe …

### T-USER-RULES-6: Gegenpruefung 27.11.2026: Platzhalter, Abstand in Woertern, letter_digits

- Platzhalter mit Ziffer vorne angenommen: …
- doppelter Platzhalter angenommen: …
- Abstand zaehlt Zeichen statt Woerter: …
- vier Woerter dazwischen sollten nicht mehr reichen: …
- letter_digits zieht 2 ab: …

### T-USER-RULES-7: Wortlisten mit Satzzeichen am Rand; die Datei muss `rules:` tragen

- Wortliste: …
- … still als leere Regeln gelesen: …
- … ist gueltig und leer, wurde abgewiesen
- Kollision mit der IT angenommen: …
- falscher Grund: …

### T-USER-RULES-8: Gegenpruefung 28.11.2026: Wertformen, Grossschreibung, not_after, Backtracking, Typen

- alphanumeric min 4 oder ein Wert je Etikett: …
- digits_grouped ueber den Zeilenumbruch: …
- to_end_of_line zerschnitten: …
- ignore_case bei regex wirkungslos: …
- not_after greift danach oder in Teilwoertern: …
- not_after davor wirkt nicht mehr
- (a+)+b wird angenommen
- id mit Unterstrich ohne placeholder abgelehnt
- fullname neben FULLNAME angenommen
- falscher Feldtyp ist kein Abbruch
- YAML-Verweise angenommen

### T-USER-RULES-9: Letzte Gegenpruefung 28.11.2026: letter_digits, to_end_of_line, digits_grouped min 1

- letter_digits greift ueber den Zeilenumbruch: …
- letter_digits: …
- to_end_of_line laesst ein Ende stehen: …
- digits_grouped min 1: …

### T-USER-RULES-10: Gegenpruefung 28.11.2026 (mittel): Leertreffer, Backtracking, Kollisionen, negative Abstaende

- Leertreffer … angenommen: …
- Backtracking … angenommen: …
- Pruefung von … dauerte … s
- gewoehnliches Muster … abgelehnt: …
- Pruefung gewoehnlicher Muster zu langsam
- Rechner stockt einmal (Ablesung …), Regel abgelehnt: …
- Fall/fall angenommen: …
- … angenommen: …
- leerer Regelsatz veraendert Text

### T-USER-RULES-11: Gesamtanalyse 1.12.2026 (G13): wiederholte Stuecke, harte Zeitgrenze beim Anwenden

- … angenommen: …
- Pruefung von … zu langsam
- langsame Regel nicht abgebrochen: …
- Abbruch erst nach … s
- gewoehnliche Regel trifft nicht mehr
- anonymisieren faengt den Abbruch einer Regel nicht

### T-USER-RULES-12: Beispiel und Anleitung in der Oberflaeche (seit 2.10.0)

- Beispiel: …
- Anleitung in … statt 4 Sprachen
- Anleitung ohne Wertform …

## `tests/test_varianten.py`

Variantengeneratoren: alle Kombinationen statt einzelner Faelle.

### T-VARIANTEN-1: Nummern: jede Art, jedes Trennzeichen, vier Sprachen

- Generator: falsche AHV-Pruefziffer ist gueltig
- Generator: … ohne gueltige Pruefziffer
- Nummer … (Gruppen …, Vorsatz …) mit Trenner …: … Ziffern im Klartext

### T-VARIANTEN-1B: Unsichtbare Zeichen in Nummern, an jeder Stelle

- U+… bleibt im Text (…, Stelle …)
- U+…: die Karte zeigt auf andere Zeichen
- U+…: Wert in der Datei nicht gefunden (…)
- ein Verbinder mit Bedeutung wurde entfernt

### T-VARIANTEN-2: Mails: Verschachtelung, Kodierung, Zeichensatz, Textart

- Mail … … … …: …
- Mail … … … …: Name fehlt in …

### T-VARIANTEN-3: PDF: jede Schreibweise des Brotli-Filters wird abgewiesen

- PDF-Varianten: Zeitgrenze, eine Form erreicht den Decoder
- PDF-Varianten: kein Ergebnis: …
- PDF nicht abgewiesen: … -> …
- PDF faelschlich abgewiesen: …

### T-VARIANTEN-4: Aktenzeichen: jede Form, jedes Etikett, jeder Trenner, vier Sprachen

- Aktenzeichen hinter … mit Trenner …: … Ziffern im Klartext
- Datum als Aktenzeichen: …

### T-VARIANTEN-5: PDF-Stroeme: jede Packart wird gelesen wie von MuPDF

- PDF-Strom nicht abgewiesen: …
- PDF-Strom faelschlich abgewiesen: …
- Unlesbarer Strom durchgelassen: …
- Gewoehnliches Bild abgewiesen: …
- Abgleich mit MuPDF: kein Ergebnis
- Liest anders als MuPDF: … (… statt … Bytes)
- Abgleich: … von … gelesen

### T-VARIANTEN-6: Fuzzer: Saatfaelle und Funde aus tools/fuzz_leser.py

- Fuzzer-Saat: …
- PDF mit Woerterbuch als Filtername wird nicht abgewiesen
- kaputter Absender fehlt im Text: …
- kaputter Content-Type (…): keine Absage mail_kaputt
- ZIP mit ungueltigem Eintragsnamen: keine Absage docx_kaputt
- kaputte .msg: keine Absage msg_unlesbar

## `tests/test_verpackung.py`

Die Pakete: was hineinkommt, was draussen bleibt, welche Fassungen.

### T-VERPACKUNG-6: Der Vorgabeport hat GENAU EINEN Verwalter

- in tools/paket/ wurde KEINE Portangabe gefunden, die Muster greifen nicht mehr, und dann prueft dieser Punkt nichts

### T-VERPACKUNG-7: Die Fassungsnummer hat GENAU EINEN Verwalter

- keine VERSION in app/serve.py

### T-VERPACKUNG-8: Beide Bauwege sehen nach, dass torch die CPU-Fassung ist

- appimage_bauen.fish exportiert nicht ueber onnx_bauen.fish oder sieht nicht nach, dass torch und transformers fehlen
- Dockerfile sieht nicht nach, dass torch und transformers im Abbild fehlen
- … sieht nicht nach, ob torch die CPU-Fassung ist, ein Fehlgriff waere unsichtbar, weil CUDA-torch laeuft und nur 2 GB schwerer ist
- … liest `torch.__version__` nicht, dann prueft es etwas anderes als die eingebaute Fassung

### T-VERPACKUNG-9: Qt wird ueber `qtpy` geholt, nie direkt

- Qt wird direkt geholt statt ueber `qtpy`: …, damit haengt die Bindung an dieser Zeile und nicht an QT_API, und die Anwendung laeuft teils auf der einen, teils auf der anderen

### T-VERPACKUNG-10: Kein Name wird vor seinem Import im selben Rumpf benutzt

- hier wird ein Name vor seinem Import im selben Rumpf benutzt, das ist ein UnboundLocalError, und zwar erst zur Laufzeit und nur in dem Zweig, der ihn erreicht: …

### T-VERPACKUNG-12: Der Dienst importiert nichts aus tools/, keine Verpackung nimmt etwas daraus mit

- app/ importiert aus tools/: …
- … legt tools/ noch auf den Suchpfad
- … nimmt noch … aus tools/ mit
- draussen.txt fuehrt nur … Eintraege, geleert?
- draussen.txt laesst die Generatoren samt injector.py nicht draussen
- der Windows-Zwischenstand enthaelt …
- Windows nimmt tools/ noch mit
- Windows nimmt den Dokumentleser oder den Mitschreiber nicht mit
- Bytecode im Windows-Zwischenstand: …
- … laesst … nicht weg, Werkstattdateien fahren zum Anwender (siehe draussen.txt)
- … liefert … nicht mit
- … liefert die Lizenzen der Bibliotheken nicht mit
- … nennt sich in der ERSTEN Fassungsangabe …, app/serve.py sagt …, zwei Fassungen fuer ein Paket
- keine Fassungsangabe in tools/paket/ gefunden, metainfo.xml traegt eine, die Suche greift nicht mehr
- SECURITY.md nennt …, VERSION … gehoert zu …

### T-VERPACKUNG-13: Wer aus der Maske ein Symbol macht, legt sie aufs Quadrat

- … macht aus maske.svg ein Symbol, legt sie aber nicht aufs Quadrat, es wird in der Leiste verzogen, und das meldet niemand als Fehler
- nur … Stelle(n) gefunden, die aus der Maske ein Symbol machen, erwartet sind mindestens fuenf; die Suche greift nicht mehr

### T-VERPACKUNG-14: Kein Bauskript ueberschreibt die Einstellungen des Anwenders


### T-VERPACKUNG-22: Flatpak und Abbild fuehren dieselben Pakete

- torch oder transformers wieder in requirements-flatpak.txt
- andere Pakete: nur im Abbild …, nur im Flatpak …
- …: Abbild …, Flatpak …
- PyQt steht in requirements-flatpak.txt, es kommt aus dem BaseApp, ein zweites waeren 525 MB doppelt
- pywebview[qt] im Flatpak zieht PyQt6 nach
- die Index-Zeilen (CPU-torch) unterscheiden sich

### T-VERPACKUNG-25: Kein Paket nimmt Pickle-Dateien aus dem Modellordner mit

- windows_bauen.MODELL_DRAUSSEN fuehrt nicht alle Endungen: …
- Dockerfile setzt MASCHERA_ONNX nicht
- Dockerfile exportiert nicht runs/… oder nimmt onnx/… nicht ins Abbild
- .dockerignore laesst runs/…/ nicht in den Bau-Kontext
- .dockerignore laesst … im Modellordner nicht weg
- appimage_bauen.fish loescht … im Modellordner nicht
- onnx_zusammenstellen bricht bei einem sauberen Export ab: …
- der ONNX-Ordner im Paket enthaelt …
- onnx_zusammenstellen baut weiter, obwohl eine Datei von pruefsummen.json abweicht

### T-VERPACKUNG-26: Der macOS-Bau teilt die Listen mit Windows, die Workflows sind zahm

- macos_bauen.py benutzt … nicht, dann laufen die Listen von Windows und macOS auseinander
- tools/paket/macos-symbol-1024.png fehlt
- das macOS-Symbol misst …x…
- macos_bauen.py gibt PyInstaller kein Symbol mit (--icon, iconutil)
- unerwartete Workflows: …
- …: ein Job laeuft auf einem *-latest-Laeufer
- … darf mehr als lesen: …
- … nutzt pull_request_target, das liehe Beitraegen von aussen Geheimnisse und Schreibrechte
- …: nur … Actions gefunden, die Wache sucht an der falschen Stelle
- …: Action nicht auf einen Commit festgenagelt: …
- scorecard.yml: Jobs oder Rechte anders: …
- scorecard.yml: andere Ausloeser: …
- scorecard.yml greift auf Geheimnisse zu
- publiccode.yml laeuft nicht nur bei Aenderung der Datei: …
- publiccode.yml: Pruefer fehlt oder kommentiert Pull Requests
- publiccode.yml: checkout behaelt die Anmeldung
- publiccode.yml: maintenance.contacts fehlt
- publiccode.yml: intendedAudience.countries ohne CH
- publiccode.yml: description.….genericName (veraltet)
- publiccode.yml: description.….shortDescription ueber 150
- publiccode.yml: description.….features ueber 100
- der Paket-Workflow startet nicht nur von Hand: …
- release.yml startet nicht nur bei einem Tag: …
- release.yml legt auch im Probelauf ein Release an
- release.yml pusht das Abbild auch im Probelauf
- release.yml setzt im Job docker schon Namen auf das Abbild
- release.yml benennt das Abbild nicht erst nach dem Release
- release.yml: Job abbild setzt :latest nicht oder signiert nicht
- release.yml: Job abbild haengt keine geprüfte Herkunftsangabe an
- release.yml: Job docker hat noch das Recht zum Signieren
- release.yml: SHA256SUMS wird nicht signiert
- release.yml: keine geprueften Herkunftsnachweise fuer alle Dateien
- release.yml: keine SBOM fuer …
- Flatpak: Ballast nicht entfernt
- Flatpak-SBOM ohne onnxruntime oder pymupdf: …
- release.yml: keine Liste fuer die Flatpak-SBOM
- release.yml: kein Job tests aus tests.yml
- release.yml: Job … baut ohne gruene Pruefungen
- Dockerfile: Grundabbild nicht auf einen Digest festgelegt: …
- release.yml: Container-Abbild nicht auf einen Digest festgelegt: …
- release.yml: trivy fehlt, ohne feste Fassung, Pruefsumme oder Abbruch
- release.yml baut das Abbild ohne `pull: true`
- der Testlauf startet bei etwas anderem als Push, Pull Request und dem Release: …
- tests.yml: Job tests oder ruff fehlt
- dependabot.yml hat keinen pip-Eintrag mehr
- dependabot.yml: pip … hebt die Untergrenze auf die neueste Fassung an

### T-VERPACKUNG-29: Die Bauten holen das neueste Python, nicht das, was gerade daliegt

- bauen.fish: `docker build` ohne `--pull`
- appimage_bauen.fish: kein `uv python upgrade`

### T-VERPACKUNG-32: Kein Zusatzindex: torch einzeln vom CPU-Index, alles andere von PyPI

- zu wenige Paketlisten gefunden: …
- …: «…» setzt eine weitere Paketquelle; sie gaelte fuer jedes Paket der Liste
- …: --extra-index-url
- …: torch vom CPU-Index MIT Abhaengigkeiten: …
- …: holt das torch-Rad nicht einzeln vom CPU-Index

### T-VERPACKUNG-33: Mac-Pakete: Minimum je Architektur, Intel ohne torch

- macos_bauen.py: MINIMUM nicht gefunden
- pakete.yml: Job … fehlt
- pakete.yml …: MACOSX_DEPLOYMENT_TARGET nicht …
- pakete.yml …: keine Pruefung der Programmdateien fuer …
- pakete.yml …: kein Vergleich mit der Referenz
- pakete.yml …: Rauchtest bricht den Lauf nicht ab
- requirements-macos-intel.txt traegt …
- requirements-macos-intel.txt: onnxruntime nicht fest auf 1.23.2
- pakete.yml: ONNX-Export ohne strengen Vergleich mit torch
- pakete.yml: Export prueft nicht mit derselben onnxruntime wie das Paket
- pakete.yml: Intel-Modell nicht als unbeschnittenes FP32 exportiert
- …: Export ohne --tabelle-halb
- release.yml: das Intel-DMG kommt nicht ins Release
- fenster.py: suche_onnx steht nicht vor der Suche nach runs/
- macho_pruefen weist ein passendes Buendel zurueck: …
- macho_pruefen uebersieht ein zu hohes Minimum
- macho_pruefen uebersieht die falsche Architektur
- macho_pruefen uebersieht die Info.plist
- macho_pruefen liest fette Dateien oder Java-Klassen falsch: …

### T-VERPACKUNG-34: Windows-Rauchtest haelt das Release an; Windows und Mac bauen ohne torch

- pakete.yml: Windows-Rauchtest haelt das Release nicht an (…)
- pakete.yml: der Windows-Rauchtest vergleicht nicht mit der Referenz
- release.yml ruft pakete.yml nicht auf
- windows_bauen.onnx_quelle bricht bei torch oder transformers nicht ab
- windows_bauen.py oder macos_bauen.py ruft onnx_quelle nicht auf
- …: baut weiter ohne onnxruntime in der Importliste
- …: nennt torch noch ausserhalb der Abbruchpruefung
- pakete.yml …: baut nicht aus dem ONNX-Export
- pakete.yml …: installiert noch torch
- pakete.yml …: Rauchtest prueft nicht, dass mit ONNX gerechnet wird
- pakete.yml …: MCP wird nicht gemessen

### T-VERPACKUNG-35: Gegenpruefung 28.11.2026 (gering): kein Zugriffsprotokoll, vier Schalter, pip weg

- das Abbild schreibt ein Zugriffsprotokoll (NFA-031)
- … setzt … nicht
- die AppImage behaelt pip
- das Flatpak bringt gunicorn mit, startet aber nie den Dienst
- windows_bauen.importe liest die Werkstattdateien aus draussen.txt mit

### T-VERPACKUNG-38: AppImage: Update-Angabe im GitHub-Format, damit Paketmanager die Quelle kennen

- appimage_bauen.fish setzt keine gh-releases-zsync-Angabe
- release.yml baut die AppImage nicht mit der GitHub-Adresse

### T-VERPACKUNG-41: Ballast der Python-Umgebung: eine Liste, beide Bauwege lesen sie

- ballast.txt ist leer
- das Dockerfile liest ballast.txt nicht
- appimage_bauen.fish liest ballast.txt nicht
- … importiert …, das ballast.txt aus dem Paket nimmt

### T-VERPACKUNG-42: Eingefrorene Pakete lassen `kernels` draussen

- AUSSCHLIESSEN nennt kernels nicht
- windows_bauen.py gibt AUSSCHLIESSEN und ballast.txt nicht an PyInstaller
- macos_bauen.py gibt AUSSCHLIESSEN und ballast.txt nicht an PyInstaller
- ballast_module liest ballast.txt falsch: …
- das Dockerfile laesst kernels drin
- appimage_bauen.fish laesst kernels drin
- das Flatpak bringt kernels mit

### T-VERPACKUNG-43: Der Container ist gehaertet, in beiden Compose-Dateien

- …: nicht schreibgeschuetzt
- …: /tmp ohne noexec,nosuid,nodev
- …: ohne no-new-privileges
- …: Faehigkeiten nicht abgelegt

### T-VERPACKUNG-44: Docker und AppImage installieren nur aus Sperrlisten mit Pruefsummen

- sperre/…: nicht von sperren.fish erzeugt
- sperre/…: Zeile ohne feste Fassung: …
- sperre/…: … Paket(e) ohne Pruefsumme
- sperre/: unerwartete oder fehlende Listen: …
- sperre/… traegt nicht genau torch in der CPU-Fassung: …
- sperre/macos-intel-numpy.txt traegt nicht das numpy der Intel-Liste (… Eintraege)
- sperre/… traegt mehr als PyMuPDF
- sperre/…: … gehoert nicht hinein
- sperre/…: … aus … fehlt
- sperre/…: …==… verletzt «…» aus …
- …: liest sperre/… nicht
- …: installiert noch aus einer offenen Liste
- …: zu wenige pip-Aufrufe gefunden (…)
- …: pip ohne Pruefsummen: …

### T-VERPACKUNG-46: Das Flatpak traegt dieselben Fassungen wie die Sperrlisten

- flatpak-python-deps.json: nur … Raeder
- Flatpak: Rad ohne lesbare Fassung: …
- Flatpak: … steht in keiner Sperrliste
- Flatpak: … … statt … wie in den Sperrlisten
- flatpak_deps.py: ohne Vorgabe aus den Sperrlisten oder ohne WEGLASSEN

### T-VERPACKUNG-47: Das AUR-Paket bekommt Fassung und Pruefsumme, nie SKIP

- aur_vorbereiten: Fassung, pkgrel oder Pruefsumme nicht ersetzt
- aur_vorbereiten: PKGBUILD ohne sha256sums ging still durch

### T-VERPACKUNG-49: Ausgeliefert wird, was geprueft ist: gemeinsame Pakete mit gleicher Fassung

- sperre/…: anders als geprueft (Paket, Fassung, geprueft): …
- sperren.fish: die ausgelieferten Listen sind nicht gegen die gepruefte gesperrt

### T-VERPACKUNG-50: Kein Dienst davor bricht einen grossen Scan ab; was beim Bau mitlaeuft, ist aktuell (seit 3.5.0)

- Dockerfile: …
- Dockerfile: gunicorn oeffnet eine Steuerschnittstelle, die niemand braucht
- docs/….md: …
- release.yml: cosign ohne feste Fassung nimmt die Vorgabe der Aktion
- …: die Uebungstexte von Wikinews verlangen eine Quellenangabe

## `tests/test_vertrauen.py`

Vertrauensaufloesung: `Mitschreiber.vertrauen_zu`.

### T-VERTRAUEN-1: Exakter Treffer kommt unveraendert durch

- exakter Schluessel liefert nicht den abgelegten Wert

### T-VERTRAUEN-2: Ausgedehnte Spanne behaelt ihren Wert

- ausgedehnte Modellspanne kommt mit … statt 0.31 an

### T-VERTRAUEN-3: Bei mehreren ueberlappenden gilt die unsicherste

- nimmt … statt der unsichersten 0.42

### T-VERTRAUEN-4: Regex erbt keine Modellzahl

- regex-Fundstelle traegt … statt None
- checksum-Fundstelle traegt … statt None
- propagation-Fundstelle traegt … statt None
- rule-Fundstelle traegt … statt None

### T-VERTRAUEN-5: Umtypisierte Modellspanne behaelt ihren Wert

- umtypisierte Spanne kommt mit … statt 0.91 an
- eigene Art verliert gegen fremde: … statt 0.95

### T-VERTRAUEN-6: Beruehrung ohne Ueberlappung zaehlt nicht

- angrenzende Spanne uebernimmt …

### T-VERTRAUEN-7: Kein Wert vorhanden, kein Absturz

- leerer Mitschreiber liefert nicht None

### T-VERTRAUEN-8: Bericht und API benutzen dieselbe Aufloesung

- serve.py loest den Schluessel wieder selbst auf statt ueber Mitschreiber.vertrauen_zu
- serve.py ruft Mitschreiber.vertrauen_zu nicht auf
- filter_document.py schlaegt wieder roh nach
- filter_document.py ruft Mitschreiber.vertrauen_zu nicht auf

### T-VERTRAUEN-9: Gegenpruefung 27.11.2026: gleich viele Spannen, neues Dokument

- erster Lauf
- Wert des vorigen Dokuments: …

## `tests/test_vorlieben.py`

Klartext-Vorlieben: Wachen und getrennte Ausweisung.

### T-VORLIEBEN-1: Der Pfad zeigt nicht ins Projekt

- schreibt ausserhalb von XDG_CONFIG_HOME: …
- Vorlieben liegen im Projektbaum, sie wuerden ueber Git und rsync auf jede Maschine wandern

### T-VORLIEBEN-2: Unbekannte Tags werden abgelehnt, nicht ignoriert

- 'DATUM' (Tippfehler) wurde angenommen
- Meldung nennt das falsche Tag nicht

### T-VORLIEBEN-3: bspd-Tags brauchen --auch-bspd

- zu wenige bspd-Tags in der Taxonomie: …
- … ohne --auch-bspd angenommen
- mit --auch-bspd muss es durchgehen

### T-VORLIEBEN-4: Speichern und Laden

- gelesen: …

### T-VORLIEBEN-5: Ein abgeschaltetes Tag verschwindet NICHT aus der Auswertung

- ohne Ausschluss muss CITY als Leck zaehlen
- ein bewusst offenes Tag ist kein Leck
- der Wert fehlt in im_klartext: …
- Tags fehlen: …
- der Bericht verschweigt, dass ein Tag abgeschaltet ist

### T-VORLIEBEN-6: Ein bewusst offenes Tag ist keine Uebermaskierung

- erwartet 2 Uebermaskierungen: …
- ORG offen -> nur CITY darf uebrig bleiben: …
- falsches Tag: …

### T-VORLIEBEN-7: Die Pfade folgen XDG_CONFIG_HOME auch nach dem Import (G4)

- … bleibt beim alten Ort: …
- MASCHERA_REGELN gilt nicht
