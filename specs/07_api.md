# API der Oberfläche

Der Vertrag zwischen der Oberfläche (`app/static/`) und dem Dienst
(`app/serve.py`). Was hier steht, liefert der Code; `tests/test_api.py`
prüft die Endpunkte gegen dieses Dokument.

**Was hier nicht steht, ist Gestaltung.** Farben, Anordnung, Schriften und
Verhalten beim Tippen gehören in die Oberfläche, nicht in den Vertrag.

---

## Die Platzhalter: englische Tagnamen in eckigen Klammern

Die Platzhalter tragen die Tagnamen selbst, damit eine französische oder
italienische Oberfläche sie nicht mitübersetzen muss.

```
[FULLNAME_1]     [GIVENNAME_1]    [ORG_1]        [CITY_1]
[STREET_1]       [ZIPCODE_1]      [AHVN13_1]     [PHONE_1]
[PLACE_OF_ORIGIN_1]               [CASE_ID_1]    [EMAIL_1]
```

46 Platzhalter für 47 Tags (`CANTON` ist `tag_only`, wird erkannt und nicht
ersetzt). Dazu die Benutzerregeln mit frei gewählten Namen: `[Dossier_1]`.

**Die eckigen Klammern sind einfach, nicht doppelt.** `[[TAG:wert]]` gehört
zum Gold-Markierungsformat und kommt in der Ausgabe nie vor.

⚠️ **Die Nummer ist stabil über das ganze Dokument.** Derselbe Wert bekommt
immer denselben Platzhalter, nur so bleibt der Text für ein Sprachmodell
verständlich. Kommt derselbe Name in einer anderen Form vor (`Hans Meier`,
später nur `Meier`), trägt die Variante einen Buchstaben: `[FULLNAME_1a]`.

### Für die farbliche Hervorhebung

```
\[([A-Za-z][A-Za-z0-9_]*)_(\d+[a-z]*)\]
```

Dasselbe Muster wie die Rückwandlung. Es passt auf `[FULLNAME_1]`,
`[PLACE_OF_ORIGIN_1]`, `[FULLNAME_1a]` und `[Dossier_1]`, aber nicht auf
`[_1]`, `[123_1]` oder `[FULLNAME]`.

Reicher wird es über die Fundstellen (`spans` unten): Sie liefern zu jedem
Platzhalter das **Tag**, die **Quelle** und das **Vertrauen**.

---

## Der Wirtsname gilt für **alle** Endpunkte

Vor jedem Endpunkt, auch vor `/api/zustand`, auch vor der Oberfläche,
wird der `Host:`-Kopf geprüft. Ein Name, der nicht dazugehört, bekommt
**403** mit dem Schlüssel `wirt_unbekannt`.

```jsonc
{ "fehler": "Dieser Dienst antwortet nicht unter dem Namen «…».",
  "fehler_schluessel": "wirt_unbekannt",
  "fehler_werte": { "wirt": "boese.example.com" } }
```

Immer erlaubt sind `127.0.0.1`, `localhost` und `::1`, sonst
schlüge der `HEALTHCHECK` des Abbilds fehl, der 127.0.0.1 ruft. Hinter
einem Reverse Proxy kommt dessen Name in **`MASCHERA_WIRT`** dazu;
`MASCHERA_WIRT=*` schaltet die Prüfung ab.
`0.0.0.0` ist seit 2.8.0 nicht mehr erlaubt: unter Linux und macOS erreichte eine fremde
Webseite den lokalen Dienst über diese Adresse.

## Benutzer hinter einem Anmelde-Proxy (seit 2.9.0)

Bis 2.8 teilten sich alle Anwender eines Servers einen Ordner: jeder sah die Vorlagen der
anderen und änderte ihre Regeln und Klartext-Vorlieben mit. Mit
**`MASCHERA_BENUTZER_KOPF`** (etwa `X-Forwarded-User`) nennt der Betreiber die Kopfzeile,
in der sein Anmelde-Proxy den Benutzernamen weiterreicht. Dann gilt:

- Vorlagen, Regeln, Klartext-Vorlieben und Einstellungen liegen je Benutzer in
  `~/.config/maschera/benutzer/<name>/`, der Sammelordner und jeder Benutzerordner mit 0700.
- Der Wert wird als UTF-8 gelesen (WSGI liefert Latin-1; ein Name wie «mirković» wurde
  bis 2.9.2 abgewiesen). Ergeben die Bytes kein UTF-8, gilt der Wert als Latin-1. Keine
  Unicode-Normalisierung.
- `<name>` ist der Name klein geschrieben, wenn er schon im Original ASCII ist und nur aus
  `a-z`, `0-9`, `.`, `_`, `@` und `-` besteht (höchstens 100 Zeichen, ohne `..`); sonst `_`
  und 40 Hexziffern seiner Prüfsumme. Kein Name führt aus dem Ordner hinaus, und keiner
  teilt sich über die Kleinschreibung (Kelvinzeichen) den Ordner eines anderen.
- Fehlt die Kopfzeile, ist sie leer, länger als 200 Zeichen oder trägt sie ein
  Steuerzeichen, antwortet **jede** Anfrage mit **403** und `benutzer_fehlt`. Es gibt
  keinen Rückfall auf den gemeinsamen Ordner: ein falsch eingerichteter Proxy fiele sonst
  nicht auf.
- Ein fester Regelpfad (`--regeln`, `MASCHERA_REGELN`) zusammen mit der Variablen bricht
  den Start ab (`benutzer_regeln_fest`): er gälte für alle.

Ohne die Variable bleibt alles wie bis 2.8. Die Kopfzeile ist nur so vertrauenswürdig wie
der Weg zum Dienst: der Proxy setzt sie selbst und überschreibt eine mitgeschickte, und
der Dienst ist nur über ihn erreichbar (`127.0.0.1:4141`). Prüfung: T-API-44.

## Zentrale Vorgaben der IT (seit 2.9.0)

Die IT legt einen Ordner fest, den Benutzer nicht ändern können: `MASCHERA_VORGABEN`,
sonst der Systemort (`/etc/maschera`, Windows `%ProgramData%\MASCHERA`, macOS
`/Library/Application Support/MASCHERA`). Darin `vorgaben.json` und, wenn gewünscht,
`regeln.yaml` im Format der eigenen Regeln.

```jsonc
{ "update_suche": false,
  "pflicht_tags": ["FULLNAME", "GIVENNAME", "AHVN13", "IBAN"],
  "hinweis": { "de": "Bitte die KI-Weisung beachten.", "en": "Please follow the AI policy." },
  "hinweis_link": "https://intranet.firma.ch/ki-weisung",
  "dienste": [ { "id": "copilot", "name": "Copilot",
                 "url": "https://copilot.firma.ch" } ] }
```

| Feld | Wirkung |
|---|---|
| `update_suche` | `false`: `POST /api/neueste` antwortet 403 `vorgabe_update_aus`, ohne zu fragen |
| `pflicht_tags` | nie Klartext. In `ohne` ausdrücklich verlangt: 400 `vorgabe_pflicht_tag`; aus gespeicherten Vorlieben fällt der Tag still weg; `PUT /api/vorlieben` damit: 400. Nur Tags, die der Pack ersetzt (`mask`); ein Tag, den er nur markiert (`tag_only`, etwa CANTON), bricht den Start ab |
| `hinweis`, `hinweis_link` | ein Satz je Sprache (höchstens 500 Zeichen) und eine `https`-Adresse, die die Oberfläche zeigt |
| `dienste` | ersetzen beim Lesen die Dienste jedes Benutzers (`dienste_fest: true`); `PUT /api/einstellungen` speichert alles andere, die Dienste darin werden nicht übernommen: gespeichert bleiben die eigenen, und sie gelten wieder, wenn die IT die Vorgabe aufhebt |
| `regeln.yaml` | gelten bei allen, auch mit `regeln: false`. Eine eigene Regel mit derselben Kennung oder demselben Platzhalter wird abgewiesen: beim Speichern 400 `regeln_kennung_zentral` bzw. `regel_platzhalter_zentral`, beim Maskieren und im Editor mit demselben Schlüssel, wenn die Datei älter ist als die Vorgabe. `GET /api/regeln` nennt die Regeln der IT in `zentral` (Kennung, Bezeichnung, Platzhalter) |

Liegt am Systemort eine Vorgabe, gilt sie, auch wenn `MASCHERA_VORGABEN` anderswohin
zeigt: auf einem Arbeitsplatz setzt der Benutzer die Variable selbst (Durchsicht
8.12.2026, D4). Die Variable ist für den Container, wo es keinen Systemort gibt. Grenze:
Im **Flatpak** ist `/etc` des Systems nicht sichtbar, Vorgaben unter `/etc/maschera`
gelten dort nicht; für Organisationen sind Docker und die Pakete ohne Sandkasten gedacht.

Gelesen wird beim Start. **Fehlerhaft heisst: der Start bricht ab** (`vorgaben_ungueltig`),
mit dem Grund in der Startmeldung: eine unlesbare Datei, ein unbekanntes Feld, ein unbekannter
Tag, ein Pflicht-Tag, den der Pack nie ersetzt, eine Adresse ohne `https`, eine ungültige Regel,
ein gesetztes `MASCHERA_VORGABEN` ohne Ordner, ein Ordner, den der Dienst nicht lesen darf. Ohne Systemort und ohne Variable gibt es keine Vorgaben, wie bis 2.8. Prüfung:
T-API-45.

## Fremde Webseiten schreiben nicht (seit 2.5.1)

Ein `POST` oder `PUT`, dessen `Sec-Fetch-Site` weder `same-origin` noch `none`
ist, bekommt **403** mit dem Schlüssel `fremde_seite`, bevor der Endpunkt läuft.
Fehlt der Kopf (ältere Webviews), entscheidet `Origin`: Er muss zum `Host:` passen.
Fehlen beide, ist es kein Browser, und es gilt die Wirtsprüfung oben. `GET` bleibt
offen; lesen kann eine fremde Seite ohnehin nicht, das verhindert CORS.

Grund: Ein einfaches Formular braucht keine CORS-Vorabfrage. Eine fremde Seite im
selben Browser konnte so «Nach Updates suchen» oder einen langen Lauf auslösen
(Gegenprüfung 27.11.2026). Prüfung: T-API-31.

## Im Fenster nur mit Sitzungsschlüssel (seit 2.8.0)

Das Fenster erzeugt bei jedem Start einen Zufallsschlüssel und öffnet die Oberfläche
einmal als `/?sitzung=<schlüssel>`. Der Dienst antwortet mit **303** auf `/` und setzt
den Schlüssel als Cookie `maschera_sitzung` (`HttpOnly`, `SameSite=Strict`); ein
falscher Schlüssel setzt keines. Danach braucht **jede** Anfrage an `/api/`, auch
`GET`, das Cookie oder die Kopfzeile `X-Maschera-Sitzung`, sonst **403** mit dem
Schlüssel `sitzung_fehlt`. «Im Browser öffnen» geht im Fenster über die Brücke
(`im_browser()`): Python öffnet den Browser seit 2.9.0 mit einem **Einmal-Token**
(`/?einmal=<token>`, eine Minute gültig, ein Aufruf, auch abgelaufen verbraucht), nie mit
dem Schlüssel, denn die Adresse wird Argument eines Prozesses und stand so in der
Prozessliste (O8-G3). Ein gültiges Token setzt das Cookie wie oben und leitet mit **303**
auf `/` um, ein falsches setzt keines. Das Skript der Seite bekommt den Schlüssel nie zu
sehen.

Ohne Fenster (Server, `--im-browser`, `serve.py`, `oberflaeche.py`) gibt es keinen
Schlüssel, und alles gilt wie oben. Grund: ein anderes Programm auf demselben Rechner
schickte ohne Browserkopfzeilen jede Anfrage durch (Qwen G8). Prüfung: T-API-40.

Ein JSON-Körper, der kein Objekt ist (etwa `[1]`), gilt als leer: Jeder Endpunkt
meldet sein fehlendes Feld mit 400. `ohne` muss eine Liste von Tags sein
(`feld_ohne`), die Werte im `woerterbuch` Text (`feld_woerterbuch`).

⚠️ **Warum das nötig ist, obwohl der Dienst nur auf 127.0.0.1 hört.**
«Nur lokal» ist eine Aussage über die **Adresse** und keine über den
**Namen**. Ein Angreifer lässt seinen eigenen Namen auf 127.0.0.1 zeigen
(DNS-Rebinding); für den Browser ist das derselbe Ursprung, also ohne
CORS-Schranke und mit lesbarer Antwort. Zu holen gäbe es
`GET /api/vorlagen` (Prompts, können Personendaten tragen) und
`GET /api/regeln` (die Regeldatei im Rohtext).

Jede Antwort trägt ausserdem eine Content-Security-Policy
(`script-src 'self'`, `style-src 'self'`, `connect-src` nur zum eigenen
Dienst und zu Loopback), `X-Content-Type-Options: nosniff` und
`Referrer-Policy: no-referrer`.

## Endpunkte

### `POST /api/lesen`

Macht eine hochgeladene Datei zu Text, und sonst nichts. Nur
`multipart/form-data`, Feld `datei`. Mit `ganz=1` (seit 3.5.0) kommt ein Word-Dokument samt Kopfzeilen,
Kommentaren und allem, was `/api/dokument` darin maskiert; so liest die Oberfläche mehrere Dateien (FA-084).

```jsonc
// Antwort
{
  "original": "Sehr geehrte Damen und Herren\n…",
  "hinweise": [                                 // nur wenn vorhanden
    { "schluessel": "kodierung", "werte": { "kodierung": "cp1252" },
      "text": "Kodierung cp1252" }
  ]
}
```

⚠️ **Ablegen liest ein, es maskiert nicht.** Maskieren ist die Handlung, um
die es in diesem Werkzeug geht; sie hat einen eigenen Knopf, weil sie eine
Entscheidung ist. Etwas, das von selbst läuft, weil eine Datei ins Fenster
gezogen wurde, ist keine Entscheidung mehr.

⚠️ **Gelesen wird im Server.** PDF und DOCX gehen im Browser ohnehin nicht,
und der leere Befund, «Scan ohne Textebene», muss aus derselben Quelle
kommen wie sonst. Ein leerer Befund ist keine Entwarnung: eine leere Datei
antwortet mit **400** und der Begründung des Lesers, nicht mit einem leeren
`original`.

⚠️ **Dieselben Wachen wie am Dateizweig von `/api/anonymisieren`**, und
zwar buchstäblich dieselbe Funktion, Formatliste, Lesen aus dem Speicher,
Mehrfachnachricht, die Meldungen des Lesers.

⚠️ **Geschrieben wird nichts.** Die Datei bleibt im Speicher, auch über 500 KB und auch
für PDF, Word und `.mbox` (seit 2.9.0, T-API-43); bis 2.8 lag sie für die Dauer des Lesens
in einem temporären Verzeichnis.

Der Dateizweig von `/api/anonymisieren` bleibt, die Kommandozeile braucht
ihn. Die Oberfläche geht ihn nicht.

### `POST /api/entsperren`

Ein PDF mit Passwort öffnen (seit 3.5.0). Multipart mit genau einer Datei und dem Feld `passwort`
(das Passwort zum Öffnen oder das des Besitzers). Antwort: dasselbe PDF ohne Passwort, das dann an
`/api/lesen` und `/api/dokument` geht. Falsches oder leeres Passwort: 400 `pdf_passwort_falsch`;
andere Endung: 400 `passwort_nur_pdf`. Gelesen wird im eigenen Prozess, das Passwort geht über
stdin und steht nie in einer Befehlszeile, einem Protokoll oder einer Antwort (T-API-69).

### `POST /api/anonymisieren`

```jsonc
// Anfrage
{
  "text": "Sehr geehrte Damen und Herren\n…",   // ODER Datei per multipart
  "ohne": ["DATE"],          // Tags im Klartext lassen, optional
  "woerterbuch": true,       // umkehrbar? Vorgabe true
  "regeln": true             // eigene Regeln anwenden, Vorgabe true
}
```

```jsonc
// Antwort
{
  "maskiert": "Sehr geehrte Damen und Herren\n… [FULLNAME_1] …",
  "original": "…",                    // unverändert zurück, für Spalte 1
  "spans": [
    {
      "tag": "FULLNAME",
      "start": 142, "end": 151,        // Positionen im ORIGINAL
      "platzhalter": "[FULLNAME_1]",
      "quelle": "model",               // checksum | regex | rule | model | propagation
                                       // rule | propagation | manuell
      "vertrauen": 0.94,               // null ausser bei `model`
      "bspd": false,                   // besonders schützenswert
      "budget": "R",                   // R | A | P | null
      "zeile": 7
    }
  ],
  "woerterbuch": { "[FULLNAME_1]": "Brülhart", "[GIVENNAME_1]": "Andrea" },
  "verworfen": [
    { "tag": "ORG", "text": "…", "grund": "unter Schwelle 0.40 (0.31)" }
  ],
  "hinweise": [
    { "schluessel": "fenster", "werte": { "token": 512 },
      "text": "Länger als ein Fenster (512 Token). Wird überlappend
               verarbeitet." }
  ],
  "ohne": ["ORG"],                     // Typen, die dieser Lauf lesbar liess
  "kennzahlen": {
    "zeichen": 4237, "maskiert": 590, "anteil": 0.137,
    "fundstellen": 52, "woerterbucheintraege": 41,
    "dauer_ms": 1240
  }
}
```

⚠️ **Ein Hinweis ist ein Objekt, kein Satz.** Er trägt drei Felder:

| Feld | |
|---|---|
| `schluessel` | der Name des Hinweises, z. B. `fenster`, `ohne_woerterbuch` |
| `werte` | was einzusetzen ist, z. B. `{ "token": 512 }`. Ein Feld als Wert ist eine **Liste von Schlüsseln** und wird selbst übersetzt |
| `text` | die deutsche Fassung, fertig gesetzt |

Ein Klient, der die Schlüssel kennt, setzt den Satz in seiner Sprache; die
Oberfläche tut das über `TEXTE[sprache].hinweise` in `app/static/js/texte_*.js`. Ein
Klient, der sie nicht kennt, die Kommandozeile, zeigt `text`. Der Server
kennt die Sprache des Betrachters nicht und soll sie nicht kennen müssen.
`tests/test_api.py` Punkt 18 weist zurück, wer einen Schlüssel im Server
anlegt und die vier Sätze vergisst.

⚠️ **Fehler und Warnungen tragen dieselben Schlüssel.** Neben dem deutschen
Satz stehen zwei weitere Felder:

```jsonc
{ "fehler": "Port ausserhalb 1–65535: 99999",
  "fehler_schluessel": "port_ausserhalb",
  "fehler_werte": { "port": "99999" } }
```

```jsonc
{ "warnung": "Wer die Regeln ändert, ändert das Messergebnis.",
  "warnung_schluessel": "regeln_gelesen",
  "warnung_werte": {} }
```

| Feld | |
|---|---|
| `fehler` / `warnung` | die deutsche Fassung, fertig gesetzt |
| `fehler_schluessel` / `warnung_schluessel` | der Name in `TEXTE[sprache].meldungen` |
| `fehler_werte` / `warnung_werte` | was einzusetzen ist |

⚠️ **Der Text einer Ausnahme steht nie in `fehler_werte`.** Eine
Begründung aus der Regelprüfung oder dem Dokumentleser kommt als eigener
Schlüssel (`regel_woerter_kurz`, `docx_kaputt` …) mit ihren Werten. Ein
Fremdtext (PDF-Bibliothek, YAML-Leser, Betriebssystem) steht nie in der
Antwort, seit 1.0.2 nur im Protokoll des Servers (Standardfehlerausgabe):
Er ist englisch oder in der Sprache des Systems und trug mitunter einen
temporären Pfad. Die Antwort trägt dann nur den allgemeinen Schlüssel.
`tests/test_api.py` Punkt 19.

Getrennte Namen und nicht ein gemeinsames `schluessel`, weil beides
zusammen vorkommt: `GET /api/regeln` schickt eine Warnung **und** einen
Fehler, wenn die gespeicherte Regeldatei kaputt ist. `tests/test_api.py`
Punkt 19 weist zurück, wer einen Schlüssel anlegt und die vier Sätze
vergisst.

⚠️ **`verworfen` ist keine Randnotiz.** Dort stehen Spannen, die das Modell
gefunden und die Schwelle abgewiesen hat. Wer wissen will, was *fast*
maskiert worden wäre, sieht es dort.

⚠️ **`woerterbuch` ist leer, wenn `"woerterbuch": false`.** Dann entsteht
keine Zuordnung, und die Maskierung ist endgültig, die Daten, aus denen
sich die Zuordnung rekonstruieren liesse, entstehen gar nicht erst.

⚠️ **Ein leerer Befund ist keine Entwarnung.** Ein gescanntes PDF ohne
Textebene ergibt null Zeichen. Der Endpunkt antwortet mit **400** und trägt
im Feld `fehler` die Meldung des Dokumentlesers samt Begründung, dazu alle
`hinweise`:

```jsonc
{ "fehler": "kein Text im PDF — vermutlich ein Scan. Ohne OCR sieht der
             Filter nichts, und ein leerer Befund heisst hier NICHT, dass
             keine Personendaten drin sind.",
  "hinweise": [ { "schluessel": "pdf_ohne_text", "werte": {},
                  "text": "…" } ] }
```

`dauer_ms` ist gemessen, nicht geschätzt, damit steht in einem
Fehlerbericht eine Zahl und nicht «es war langsam».

**Word direkt (seit 3.0.0).** Kommt eine `.docx` per multipart mit dem Feld
`als=docx`, sieht die Kette den Dokumentkörper **und** alles andere, was in der
Datei Text trägt: Kopf- und Fusszeilen, Fuss- und Endnoten, Kommentare,
Ersatzfassungen von Textfeldern, gelöschten Text der Änderungsverfolgung,
Feldbefehle, Alternativtexte, SmartArt, Diagrammbeschriftungen und Link-Adressen.
Ein Lauf, ein Wörterbuch: derselbe Name hat im Briefkopf und im Text denselben
Platzhalter. Die Antwort hat dieselbe Form wie oben, gekürzt auf den
Dokumentkörper (Zeichen für Zeichen derselbe Text wie nach `/api/lesen`), dazu
`"word": true`. Das Wörterbuch enthält auch die Werte, die nur ausserhalb des
Körpers stehen. Hinweis `docx_nicht_maskiert` nennt, was in der Datei bleibt
(Bilder, eingebettete Dateien). Lässt sich die Datei nicht so lesen, wird der
Text wie ohne `als` maskiert, mit Hinweis `word_direkt_nicht`. Nur `.docx`,
sonst 400 `als_nur_docx`.

### `POST /api/dokument`

Das maskierte Dokument im Format der abgelegten Datei (seit 3.0.0): Word,
PowerPoint, Excel und OpenDocument maskiert, PDF und Bilder geschwärzt. Endungen samt
Vorlagen: `.docx` `.dotx`, `.pptx` `.potx`, `.xlsx` `.xlsm` `.xltx` `.xltm`, `.odt` `.ods`
`.odp` `.ott` `.ots` `.otp` (`core/dokumente/gemeinsam.py`). Multipart mit der Datei und dem Feld
`woerterbuch` (JSON, Platzhalter → Wert), wie die Oberfläche es **gerade** hat:
Masken, die in 02 von Hand gesetzt, entfernt oder umbenannt wurden, gelten
auch in der Datei. Jeder Wert wird überall ersetzt, an Wortgrenzen (Buchstaben
und Ziffern), der längere zuerst. Der Platzhalter steht im ersten Lauf, den der
Wert berührt, und trägt dessen Formatierung; alles andere bleibt Byte für Byte.
Zusätzlich wird jeder Wert in jedem übrigen Attribut ersetzt, ausser in reinen
Zahlen, und die fertige Datei unabhängig vom Maskierer nachgelesen; steht ein
Wert darin, kommt die Datei trotzdem, mit dem Kopf `X-Maschera-Rest` (siehe unten).

Feld `tags` (seit 3.0.0, `1` oder `0`, Vorgabe `1`): mit Tags steht der
Platzhalter schwarz hinterlegt mit weisser Schrift, im PDF und im Bild weiss im
Balken, und die Antwort einer KI lässt sich zurückwandeln. Ohne Tags ist die
Datei echt geschwärzt: an jeder Stelle ein fester Block aus sechs `█`, schwarz
auf Schwarz und gleich lang für jeden Wert, im PDF und im Bild ein leerer
Balken. Ein anderer Wert gibt 400 (`feld_tags`).

Immer, ohne Erkennung: Autor, Firma und die übrigen Dokumenteigenschaften
geleert; Autoren und Kürzel von Kommentaren und Änderungen durch `MASCHERA`
und `M` ersetzt; Dokumentvariablen geleert; Datenbindungen und ihre Daten
(`customXml`) entfernt, sonst schriebe Word den Klartext beim Öffnen zurück;
das Vorschaubild der ersten Seite entfernt; der Ordner der Dokumentvorlage
gekürzt. Antwort: die Datei (`maschera-maskiert.docx`).

**PDF.** Die Spannen beziehen sich auf den Text, wie ihn `/api/lesen` liefert.
Jeder Wert bekommt je Zeile einen schwarzen Balken, der Platzhalter steht weiss
im ersten. Der Text unter dem Balken wird aus dem Seiteninhalt **entfernt**
(MuPDF-Redaktion), Bildpunkte darunter werden geleert; die Datei wird ohne
frühere Fassungen neu geschrieben. Immer, ohne Erkennung: Angaben und XMP,
Lesezeichen, Notizen und andere Anmerkungen, Links, Formularfelder,
eingebettete Dateien, JavaScript und Vorschaubilder entfernt. Danach wird das
fertige PDF nachgelesen, auch ausserhalb der sichtbaren Seite, mit jedem Wert
des Wörterbuchs und Leerraum flexibel; steht dort noch ein Wert, kommt die Datei
mit `X-Maschera-Rest` (`pdf_nachlese`, `ort` `text` oder `angaben`). Text ausserhalb der sichtbaren Seite wird vorher
entfernt; der Balken folgt der Schreibrichtung. Bilder bleiben, ausser unter
einem Balken. Gescannte Seiten liest die Texterkennung wie beim Einlesen
(FA-079); dort deckt der Balken das ganze erkannte Wort, und die Nachlese
liest auch jedes Bild für sich. Jede Spanne trägt den erwarteten Wert;
steht er nicht an ihrer Stelle, Abbruch `pdf_karte`. Ohne Sprachdaten wird
eine Scanseite abgewiesen (`pdf_scan_nicht`, Wert `seiten`). Bei Word wird
Text in PNG- und JPEG-Bildern im Bild geschwärzt (`docx_nachlese` im Kopf, wenn die
Texterkennung danach noch einen Wert findet). Antwort:
`maschera-maskiert.pdf` bzw. `maschera-maskiert.docx`.

**Bilder** (FA-080): `.png`, `.jpg`, `.jpeg`, `.bmp`, `.tif`, `.tiff`, `.gif`. Das Bild
wird zu einer PDF-Seite und geht den Weg einer Scanseite, samt Nachlese; zurück kommt
die Seite in der Grösse des Originals, neu geschrieben ohne EXIF. Antwort:
`maschera-maskiert.jpg` (`image/jpeg`) für JPEG, sonst `maschera-maskiert.png`
(`image/png`), für ein TIFF mit mehreren Seiten `.pdf` (seit 3.5.0). Fehler 400 `bild_nicht_geschrieben`, mit `bild_mehrseitig`,
`bild_zu_gross`, `bild_kaputt` oder `bild_ohne_ocr` aus dem Leser.

**Dateiname** (seit 3.0.0, T-API-58): genau wie die abgelegte Datei, dazu
`_masc_and_tags` (mit Tags) oder `_black_no_tags` (geschwärzt) vor der Endung, in UTF-8
über `filename*`: aus `Kündigung Hans Muster.docx` wird
`Kündigung Hans Muster_masc_and_tags.docx`. Den Namen selbst ändert MASCHERA nicht
(Entscheid 13.12.2026); wer ihn weitergibt, benennt die Datei selbst um. Die Namen
`maschera-maskiert…` oben gelten nur, wenn kein Name mitkommt.

**PowerPoint, Excel, OpenDocument** (FA-081): `.pptx`, `.xlsx`, `.xlsm`, `.odt`,
`.ods`, `.odp`, über das Wörterbuch in jedem Teil der Datei. Antwort
`maschera-maskiert` mit der Endung der abgelegten Datei. Fehler 400 `buero_nicht_geschrieben`,
wenn die Datei sich nicht schreiben lässt; ein Wert, der nach dem Ersetzen noch darin
steht, hält sie nicht zurück (`buero_nachlese` im Kopf).

**Textdateien** (FA-085, seit 3.5.0): HTML, XML, JSON, CSV und die übrigen Textformate im eigenen Format;
RTF, Kalender, Kontakte und Mails als `.txt`. Ein stehen gebliebener Wert steht als `text_nachlese` im Kopf.
Prüfung: T-API-71.

**Kopf `X-Maschera-Rest`** (seit 3.0.0-test.26, T-API-60): fehlt er, hat die Nachlese
nichts gefunden. Sonst JSON in ASCII, höchstens 50 Einträge
`{"schluessel": "docx_nachlese" | "buero_nachlese" | "pdf_nachlese" | "text_nachlese", "werte": {…}}` mit
`platzhalter` und `teil` (Word und Büroformate) oder `ort` (`text` oder `angaben`, PDF und Textdateien).
Nie der Wert selbst. Die Oberfläche zeigt daraus nach dem Herunterladen eine Warnung mit
dem Satz zur Haftung (T-OBERFLAECHE-110).

Fehler: 400 `feld_woerterbuch`, `dokument_format` (Endung, die MASCHERA nicht liest),
`mehrere_dateien`; 400 `docx_nicht_geschrieben` bzw. `pdf_nicht_geschrieben`,
`pdf_karte`, `pdf_scan_nicht`, wenn die Datei sich nicht so schreiben lässt.
`pdf_nachlese`, `docx_nachlese` und `buero_nachlese` sind seit 3.0.0-test.26 keine
Fehler von `/api/dokument` mehr, sondern Einträge im Kopf `X-Maschera-Rest`.

### `POST /api/dokument-zurueck`

Eine bearbeitete Datei mit den echten Werten (seit 3.5.0, FA-083). Multipart mit genau einer Datei
(Word, PowerPoint, Excel, OpenDocument und die Textdateien aus FA-083) und dem Feld `woerterbuch` wie bei
`/api/dokument`. Antwort: die Datei, benannt nach dem Original mit `_unmasked`, ohne `_masc_and_tags`.
Der Kopf `X-Maschera-Rueckweg` trägt `{"ersetzt": 12, "fehlend": ["[CITY_9]"]}`, nie einen Wert.

Fehler: 400 `rueckweg_format` (PDF, Bild oder andere Endung), `feld_woerterbuch` (fehlt oder leer),
`mehrere_dateien`, `rueckweg_nichts` (kein Platzhalter des Wörterbuchs in der Datei), `buero_kaputt`,
`rueckweg_nicht_geschrieben`. Prüfung: T-API-70.

### `GET /api/fortschritt?lauf=<Kennung>`

```jsonc
{ "aktiv": true, "schritt": 12, "von": 196, "phase": "modell",
  "was": "", "seite": 0, "seiten": 0 }
```

Wie weit der Durchgang mit dieser Kennung ist. Die Kennung (32 Zeichen, `0-9a-f`) würfelt der
Aufrufer und schickt sie mit der Anfrage im Kopf `X-Maschera-Lauf`; ohne sie oder mit einer
fremden ist `aktiv` falsch. Bis 3.0.0 gab es einen Stand für alle, und im Serverbetrieb zeigte
der Balken die Arbeit des Nachbarn (T-API-66). `phase` ist `"modell"`, solange
Fenster gerechnet werden, und `"maskieren"` für den Rest, Schwellen,
Überlappungen, Propagation, Ersetzen. Beim Lesen eines PDF (`/api/lesen`) und
beim Erstellen jeder Datei (`/api/dokument`, seit 3.1.0 auch Word, Excel, PowerPoint,
OpenDocument und Bilder) ist sie `"seiten"`: `schritt` in Promille von `von` = 1000
über alle Durchgänge. `was` nennt den Schritt (`lesen`, `vorbereiten`, `ersetzen`,
`schwaerzen`, `kontrolle`), `seite` und `seiten` die Stelle in einem PDF. Büroformate
kennen keine Seiten; dort zählt die Grösse der Teile, und `seiten` ist null
(T-SCAN-PDF-12, T-DOKUMENTE-BUERO-28). Der Leseprozess meldet seine Seiten auf
stderr, der Dienst reicht sie weiter (`core/fortschritt.py`). Läuft nichts, ist
`aktiv` falsch und die Zahlen sind null.

⚠️ **Die Zahl der Fenster ist bekannt, bevor gerechnet wird.** Nach dem
Tokenisieren steht sie fest: 510 nutzbare Token je Fenster, Schritt 382.
Der Balken in der Oberfläche zeigt deshalb etwas Gemessenes.

### `POST /api/abbruch`

`{ "lauf": "<Kennung>" }` beendet diesen Durchgang: den Leseprozess samt den Prozessen, die er
gestartet hat, und die Rechnung im Modell nach dem laufenden Fenster. Antwort
`{ "abgebrochen": true }`, `false`, wenn nichts mehr lief; eine Absage, die vor der Anfrage
ankommt, gilt trotzdem. Die Oberfläche ruft ihn bei «Abbrechen», an der Zeitgrenze und beim
Verlassen der Seite (T-API-66, T-BROWSER-11).

⚠️ **`/api/fortschritt` nimmt die Sperre der Kette NICHT.** Der Lauf hält sie die
ganze Zeit; wer hier wartete, bekäme die Antwort erst, wenn es nichts mehr
zu melden gibt.

Er trägt drei Zahlen und ein Wort, keinen Text, keinen Platzhalter, keinen
Wert. Der Stand lebt im Arbeitsspeicher des Prozesses.

### `POST /api/zurueckwandeln`

```jsonc
{ "text": "Die Antwort des Sprachmodells mit [FULLNAME_1] …",
  "woerterbuch": { "[FULLNAME_1]": "Brülhart" } }
```

```jsonc
{ "text": "Die Antwort … mit Brülhart …",
  "ersetzt": 12,
  "nicht_gefunden": ["[ORG_3]"],
  "hinweise": [] }
```

⚠️ **`nicht_gefunden`** ist der wichtige Teil: Sprachmodelle schreiben
Platzhalter manchmal um, aus `[FULLNAME_1]` wird `**[FULLNAME_1]**` oder
`[Fullname_1]`. Was nicht zugeordnet werden konnte, muss der Anwender
sehen, sonst verschickt er einen Brief, in dem `[FULLNAME_1]` steht.

### `GET /api/tags`

Die 47 Tags mit Bezeichnung, Platzhalter, Budget, `bspd`, `aktion` und der
aktuellen Schwelle. Für den Tag-Filter und die Legende.

Die Antwort trägt `tags`, die gewählte `sprache`, die Liste `sprachen` und den
`label_hash` des Labelvertrags. Seit 2.7.0 dazu `gruppen`, eine Liste von
`{gruppe, tags}` in der Reihenfolge der Oberfläche, und je Tag das Feld `gruppe`.
Beides kommt aus `gruppen:` in `taxonomy.yaml`; die Oberfläche kennt keinen Tag
mehr beim Namen, um ihn einzuordnen.

Seit 2.8.0 dazu `haeufig`, die Tags, die das Kontextmenü zuoberst zeigt, und je
Tag `farbe`, der Name einer Platzhalterpalette oder `null` (dann gilt die Farbe
der Gruppe). Beides kommt aus `packs/<pack>/oberflaeche.yaml`.

`GET /api/tags?sprache=fr`, `de` (Vorgabe), `fr`, `it`, `en`. Alle vier
vollständig; sie stehen in `packs/ch/bezeichnungen.yaml`. Kein
Vertragsbestandteil des Modells, ein Tag darf umbenannt werden, ohne dass
ein Checkpoint ungültig wird. `check_taxonomy.py` prüft Vollständigkeit in
allen vier Sprachen.

⚠️ **Kein Rückfall auf Deutsch, und eine unbekannte Sprache gibt 400.** Eine
französische Oberfläche mit einzelnen deutschen Einträgen sähe aus wie ein
Übersetzungsfehler statt wie ein Programmierfehler.

⚠️ **Einzelne Einträge sind mit `# ?` markiert** und ungeprüft, sie stehen
da, damit die Oberfläche läuft, nicht weil sie sicher richtig sind. Wer
Zugang zu TERMDAT hat, entscheidet sie.

### `GET|PUT /api/regeln`

Eigene Wörter und Muster (`~/.config/maschera/regeln.yaml`, Format in
`core/user_rules.py`). `GET` liefert den Dateiinhalt im Original (`yaml`)
und die gelesenen Regeln. `PUT` prüft gegen dieselbe Funktion, die später
lädt; abgelehnte Regeln lassen die bestehende Datei unberührt.

Oben in der Datei stehen nur `version` und `rules`. Eine Datei in einem anderen
Format (etwa `patterns:` statt `rules:`) wird mit 400 `regeln_form` abgewiesen, auch
wenn daneben gültige Regeln stehen,
statt still null Regeln zu ergeben; bis 2.8.0 meldete die Oberfläche dann
«Gespeichert» (Issue #24). Die Antwort auf `PUT` nennt die Zahl der geladenen
Regeln (`regeln`, und `anzahl` in `warnung_werte`), die Meldung sagt sie mit.

Der Schalter (seit 3.0.0): `GET` liefert `an` (gelten die eigenen Regeln) und
`beispiel` (es gibt noch keine Datei; dann steht in `yaml` das Beispiel mit zwei
Regeln). Die Zeile `active:` erscheint nicht in `yaml`. `PUT` nimmt `an` (true oder
false, sonst 400 `feld_an`) und schreibt sie als `active: false` oben in die Datei;
ohne `an` gilt, was im Text steht. Ausgeschaltet antwortet `PUT` mit `an: false` und
der Warnung `regeln_aus`. `active` in der Datei ist true oder false, sonst 400
`regeln_form` (T-API-48).

⚠️ **Wer sie ändert, ändert das Messergebnis**, das gehört in der
Oberfläche sichtbar gemacht, nicht in ein Untermenü versteckt.

### `GET|PUT /api/vorlieben`

Welche Tags dauerhaft im Klartext bleiben
(`~/.config/maschera/klartext.json`).

```jsonc
// GET
{ "klartext": ["DATE", "ORG"], "bspd": [], "unbekannt": [], "kaputt": false,
  "pflicht": [],                   // seit 2.9.0: von der IT, nie Klartext
  "pfad": "~/.config/maschera/klartext.json",
  "warnung": "Diese Tags bleiben dauerhaft im Klartext." }
```

```jsonc
// PUT
{ "klartext": ["DATE", "ORG"], "auch_bspd": false }
```

⚠️ **Dieselben zwei Wachen wie bei `ohne`.** Unbekannte Tags werden mit 400
abgewiesen statt ignoriert, ein Tippfehler wäre sonst eine wirkungslose
Einstellung, die als gesetzt gemeldet wird. Und besonders schützenswerte
Tags verlangen `auch_bspd`. Wäre das hier schwächer, liesse sich die Wache
umgehen, indem man einen Tag dauerhaft setzt, statt ihn einmal
mitzuschicken.

`kaputt` (seit 2.6.0): die Datei liegt da, lässt sich aber nicht lesen. Dann gilt
sie als leer, damit das Werkzeug benutzbar bleibt; gemeldet wird es trotzdem. Dasselbe
Feld tragen `GET /api/vorlagen` und seit 2.8.0 `GET /api/einstellungen`. Dort sagt
`eigene` (seit 3.1.0), ob je etwas gespeichert wurde; bei `false` beginnt die Oberfläche
in der Sprache des Geräts.

### `GET|PUT /api/vorlagen`

Benannte Prompts, die der Anwender wiederverwendet
(`~/.config/maschera/vorlagen.json`).

```jsonc
// GET und die Antwort auf PUT
{ "vorlagen": [ { "name": "Danke, 4 Wochen",
                  "text": "Antworte freundlich, aber nenne vier Wochen." } ],
  "kaputt": false,
  "pfad": "~/.config/maschera/vorlagen.json",
  "warnung": "Vorlagen liegen dauerhaft im Klartext auf der Platte." }
```

⚠️ **Ein Prompt kann Personendaten enthalten.** «Fasse den Fall Brülhart
zusammen» ist eine Vorlage wie jede andere, und läge dann dauerhaft im
Klartext auf der Platte. Verhindern lässt sich das nicht; die Warnung in
jeder Antwort ist das, was das Werkzeug tun kann.

⚠️ **Ganz oder gar nicht.** Ein leerer Name, ein leerer Text, zwei gleiche
Namen (ohne Rücksicht auf Gross- und Kleinschreibung), mehr als 50 Vorlagen,
ein Name über 80 oder ein Text über 20 000 Zeichen: die ganze Liste wird mit
400 abgewiesen, und die bestehende Datei bleibt unberührt.

### `GET|PUT /api/einstellungen`

Adresse, Port, Dienste, Darstellung, Fensterschalter
(`~/.config/maschera/einstellungen.json`).

```jsonc
{ "adresse": "127.0.0.1", "port": 4141, "eigenes_fenster": true,
  "dienst": "claude",              // der zuletzt gewählte
  "schriftgroesse": 100,           // 70 | 80 | 90 | 100 | 110 | 125 | 140
  "schriftart": "werk",            // werk | serif | mono («sans» bis 2.0, wird zu werk)
  "sprache": "de",                 // de | fr | it | en
  "thema": "automatisch",          // automatisch | hell | dunkel
  "tray": true,                    // beim Schliessen in den Infobereich
  "fenstermodus": "widget",        // voll | widget
  "marken": [],                    // beispiel | willkommen | anleitung
  "dokument_tags": true,           // seit 3.0.0: Datei mit Tags oder echt geschwärzt
  "dienste": [ { "id": "claude", "name": "Claude",
                 "url": "https://claude.ai/new" } ],
  "dienste_fest": false,           // seit 2.9.0: true, wenn die IT sie vorgibt
  "schnittstelle_an": false,       // seit 3.0.0, nur über /api/schnittstelle
  "kaputt": false }                // Datei da, aber unlesbar
```

⚠️ **`PUT` prüft das ganze Objekt** und setzt für jedes fehlende Feld die
Vorgabe ein. Wer ein einzelnes Feld ändern will, liest zuerst, ändert und
schreibt das Ganze zurück.

⚠️ **Mindestens ein Dienst** (seit 17.10.2026): `PUT` mit leerer `dienste`-Liste
→ 400 `dienste_leer`. Nur beim Speichern, `lade()` nimmt eine ältere Datei
mit leerer Liste weiter an, statt alle übrigen Werte auf die Vorgabe zu
setzen. Eine ganz leere Zeile schickt die Oberfläche gar nicht erst mit.

⚠️ **Der gewählte Dienst wird sofort gesichert**, nicht erst beim Schliessen
des Dialogs. Gibt es die Kennung nicht mehr, liefert der Server den ersten
sonst zeigte der Sendeknopf einen Namen, zu dem keine Adresse gehört.

⚠️ **`sprache` ist die Sprache der BEDIENUNG**, nicht die des Dokuments.
Welche Sprache ein Text hat, entscheidet die Kette für sich. Sie gilt beim
nächsten Start weiter, samt Startbildschirm; den zeichnet `app/fenster.py`,
bevor der Server steht, und liest die Einstellung dafür selbst.

⚠️ Hier gilt **nicht** «unbekannte Sprache → 400 statt stillem Rückfall».
Der Grundsatz sitzt an der Maskierung, wo eine falsche Amtsform ein
fachlicher Fehler ist. `PUT` lehnt eine unbekannte Bediensprache mit
`oberflaechensprache_unbekannt` ab, aber `lade()` fällt bei einer kaputten
Datei auf die Vorgabe zurück, statt das Werkzeug unbenutzbar zu machen.

⚠️ **`marken`** (seit 2.2) merkt «schon gesehen» der Oberfläche: `beispiel`
(das Leuchten von «Beispiel» ist aus), `willkommen` («Nicht mehr anzeigen»
im Willkommensschirm), seit 2.5 `anleitung` («Nicht mehr anzeigen» im Dialog
Bedienung). Nur im eigenen Fenster; dort vergisst pywebview den
Browserspeicher bei jedem Neustart. Im Browser liegen die Marken im
`localStorage`, damit sich die Nutzer eines Servers keine Marke teilen.
Unbekannte Werte fallen still weg, eine Nicht-Liste → 400 `marken_keine_liste`.

⚠️ **Adresse, Port, `tray` und `fenstermodus` gelten nur im eigenen
Fenster.** Gelesen werden sie von `app/fenster.py` beim Start; im Browser
ist die Seite bereits vom Dienst ausgeliefert, den sie einstellen würden.
Die Oberfläche blendet diese Abschnitte im Browser aus.

⚠️ **`tray` ist vorgabemässig `true`, `fenstermodus` `widget`.** Unter
GNOME gibt es ohne AppIndicator-Erweiterung kein Ablagefach; versteckte
sich die App dorthin, wäre sie **weg**. `fenster.py` fragt deshalb
`QSystemTrayIcon.isSystemTrayAvailable()`, unter Windows, ob das Symbol
von `pystray` steht: und lässt das X sonst das X sein.

⚠️ **`widget` ist kein Plattform-Widget**, sondern dasselbe Fenster schmal
(380 px) und im Vordergrund.

⚠️ **Die Schriftgrösse skaliert die ganze Oberfläche** über `--skala`; die
Schriftart gilt für die Textflächen, auf Wunsch auch für die Bedienung.

⚠️ **Nur `https://` und `http://`.** Die Adresse eines Dienstes landet in
`window.open`; ein Eintrag `javascript:…` liefe dort im Zusammenhang der
eigenen Seite, mit Zugriff auf Wörterbuch und Originaltext.

⚠️ **Kein Endpunkt, kein Modell, kein Schlüssel.** MASCHERA sendet nichts
selbst; ein Schlüsselfeld wäre eine Einstellung ohne Wirkung, und der
Schlüssel läge im Klartext auf der Platte. Die eine Ausnahme ist der eigene
Zugangsschlüssel von `/v1` (seit 3.0.0), und auch er liegt nicht im Klartext da:
in der Datei steht nur sein sha256 (`schnittstelle_hash`), und `GET` gibt nicht
einmal den heraus.

⚠️ **`schnittstelle_an` und `schnittstelle_hash` ändert `PUT` nie**
(`EIGENER_WEG` in `core/einstellungen.py`). Was der Aufrufer dafür schickt, wird
überschrieben mit dem gespeicherten Stand; geändert werden sie nur über
`/api/schnittstelle`. So schaltet das Schliessen des Dialogs die Schnittstelle
nicht aus, und ein `PUT` kann sie nicht mit einem eigenen Fingerabdruck einschalten
(T-SCHNITTSTELLE-3).

### `POST|DELETE /api/schnittstelle`

Seit 3.0.0. `POST` schaltet die Schnittstelle für andere Programme ein oder erzeugt
einen neuen Schlüssel; der alte gilt danach nicht mehr. `DELETE` schaltet aus und
vergisst den Schlüssel.

```jsonc
// POST
{ "schnittstelle_an": true, "schluessel": "msk_…" }   // nur hier, nur einmal
// DELETE
{ "schnittstelle_an": false }
```

Ohne Fenster → **409** `schnittstelle_nur_fenster`: auf dem Server schützt kein
Schlüssel `/v1`, und ein Schalter ohne Wirkung wäre eine falsche Zusage.

### `GET /api/zustand`

Läuft der Server, mit welchem Modell, unter welchem Labelvertrag.

```jsonc
{ "dienst": "maschera", "version": "x.y.z", "pack": "ch",
  "label_hash": "6abcddcc…", "tags": 47,
  "modell": "runs/ch-v83", "ohne_modell": false, "max_mb": 25,
  "formate": [".bmp", "…"], "formate_alt": [".doc", "…"],
  "hinweise": [], "lokal": true,
  "paket": "AppImage", "system": "Linux x86_64", "python": "3.13.9",
  "rechnet": { "grafikkarte": false, "anbieter": null, "grund": "keine_im_paket",
               "fehlerart": null },
  "ereignisse": [{ "zeit": "14:02:11", "schluessel": "datei_unlesbar",
                   "art": "ValueError" }],
  "vorgaben": { "aktiv": false, "update_suche": true, "pflicht_tags": [],
                "hinweis": {}, "hinweis_link": null, "dienste_fest": false,
                "regeln": 0 },
  "schnittstelle_schalter": true, "meldungen": false,
  "teststufe": false }
```

`formate` (seit 3.5.0) sind die Endungen, die `/api/lesen` liest, `formate_alt` jene, deren Absage
einen Ausweg nennt («als .docx speichern»). Alles andere und Dateien über `max_mb` weist die
Oberfläche ab, ohne sie hochzuladen; der Server prüft weiter selbst (T-BROWSER-13).

`teststufe` (seit 3.5.0) ist `true` bei einer Fassung `X.Y.Z-test.N` und auf der
Testumgebung (`MASCHERA_TESTSTUFE=1`), die nach einem Release dessen Stand behält. Dann
sind die Kopfzeile gelb und «TEST» sichtbar.

`meldungen` (seit 3.0.0-test.24) ist `true` nur auf einer Teststufe mit Meldefach, siehe
`POST /api/meldung`. Dann öffnet «Fehler melden» das eigene Formular statt des Wegs über GitHub.

`schnittstelle_schalter` (seit 3.0.0) ist `true` nur im Fenster. Dann zeigt die
Oberfläche den Abschnitt «Schnittstelle für andere Programme» in den Einstellungen.

`vorgaben` (seit 2.9.0) sagt der Oberfläche, was die IT zentral festlegt, siehe
«Zentrale Vorgaben der IT» unten.

`paket`, `system` und `python` (seit 2.6.0) füllen die Systeminfo im Dialog «Fehler melden»
(seit 2.7.0, vorher ein eigener Menüeintrag): die Paketart (AppImage, Flatpak, Windows, macOS, Docker, Quellcode),
Betriebssystem und Prozessorart ohne Fassung des Kerns, die Python-Fassung. Kein Pfad,
kein Rechnername.

`rechnet` (seit 4.0.0) sagt, ob die Grafikkarte oder der Prozessor rechnet und warum
([04](04_architektur.md)), ohne ONNX-Modell `null`: `grafikkarte` (ja oder nein), `anbieter`
(`DirectML`, `CUDA`, `Core ML` oder `null`), `grund` (`keine_im_paket`, `abgeschaltet`,
`kein_treiber`, `rechnet_anders`, `nicht_schneller`, `uebernommen`, `ausgefallen`), `fehlerart` (nur
die Art der Ausnahme) und, soweit gemessen, `ms_grafikkarte`, `ms_prozessor` und `abweichung` aus der
Probe beim Start.

`ereignisse` (seit 2.8.0) sind die letzten fünf technischen Fehler des Dienstes: Uhrzeit,
eigener Schlüssel und Art der Ausnahme, **nie** ihr Text, der einen Pfad oder Dateinamen
tragen kann. Sie liegen nur im Speicher und stehen in der Systeminfo, damit ein Fehlerbericht
auch ohne Terminal etwas sagt. Ein Fehler, den kein Endpunkt fängt, antwortet seit 3.0.0
mit 500 und dem Schlüssel `intern` (unter `/v1` als `error.code`), statt einer HTML-Seite
von Flask; in die Konsole geht dabei dieselbe Angabe ohne Text (T-API-47). Unter einem nicht lokalen Namen bleibt die Liste leer: auf einem
geteilten Server gehören die Fehler anderer nicht in die eigene Systeminfo (T-API-41).

`lokal` sagt, ob der Browser über einen lokalen Namen kommt (`127.0.0.1`,
`localhost`, `::1`). Dann zeigt die Oberfläche «100% lokal»,
sonst «Speichert nichts»: dann steht ein Server zwischen Gerät und
Erkennung, und «lokal» wäre falsch.

⚠️ Die **Portprüfung** aus den Einstellungen hängt hier: wer auf 4141
antwortet, ist noch lange nicht MASCHERA. Das Feld `dienst` ist die Antwort
auf diese Frage.

⚠️ **`ohne_modell: true` ist kein Betriebszustand.** Dann laufen nur
Prüfsummen und Muster, Namen, Daten und Adressen bleiben im Klartext. Jede
Antwort von `/api/anonymisieren` trägt in `hinweise` den Schlüssel
`ohne_modell`. Ein Server, der still ohne Modell läuft, wäre eine
Leckquelle mit grüner Anzeige.

### `POST /api/neueste`

Gibt es eine neuere Fassung? Der Server fragt **einmal** bei GitHub nach dem
neuesten Release und liest daraus nur die Fassungsnummer.

```jsonc
{ "aktuell": "x.y.z", "neueste": "x.y.z", "neuer": false }
```

Kein Körper nötig; was mitkommt, wird nicht gelesen. Die Adresse steht fest im
Server (`core/neueste.py`), die Anfrage kann keine eigene vorgeben.

| Status | `fehler_schluessel` | Wann |
|---|---|---|
| 503 | `neueste_nicht_erreichbar` | kein Netz, oder der Server darf nicht hinaus (Docker) |
| 503 | `neueste_begrenzt` | GitHub begrenzt die Abfragen (403 mit `X-RateLimit-Remaining: 0`, oder 429), ohne Anmeldung 60 je Stunde und Adresse |
| 502 | `neueste_unlesbar` | GitHub antwortet ohne lesbare Fassungsnummer |
| 403 | `vorgabe_update_aus` | die IT hat die Suche abgeschaltet (seit 2.9.0), es wird nicht gefragt |

⚠️ **Die zweite benannte Ausnahme von «kein Nachladen von aussen»** (die erste
ist das Modell im Flatpak, nach Zustimmung). Sie läuft **nur** auf Klick im
Burgermenü («Nach Updates suchen»), nie beim Start und nie im Hintergrund.
POST statt GET, damit kein `<img>` einer fremden Seite sie auslöst. Die
Oberfläche bleibt bei `connect-src` auf Loopback; gefragt wird über den
eigenen Server.

### `POST /api/meldung`

**Nur auf einer Teststufe** (seit 3.0.0-test.24, T-API-59, Rückmeldung 14.12.2026): eine
Fehlermeldung mit Text, beliebig vielen Bildschirmfotos und dem Protokoll der
Oberfläche. Der Endpunkt antwortet nur auf einer Teststufe (`-test` in der Fassung oder
`MASCHERA_TESTSTUFE=1`, seit 3.5.0) **und** wenn der Betrieb ein Meldefach nennt (`MASCHERA_MELDUNGEN`, ein vorhandener Ordner). Sonst
ein 404 wie bei `/api/senden`: jeder gewöhnliche Betrieb hat ihn nicht.

Multipart: `text` (höchstens 20 000 Zeichen), `protokoll` (JSON, höchstens 512 KB),
`bild` beliebig oft, höchstens 40 (PNG, JPEG, GIF, WebP, am Dateianfang erkannt,
nicht am Namen), `datei` beliebiger Art, höchstens 10 (Testdateien, seit
3.0.0-test.26, Meldung 15.12.2026), alles zusammen unter der Grenze des Uploads (80 MB).
Abgelegt wird je Meldung ein Ordner mit `text.md`, `protokoll.json` (Fassung, Zeit,
Browser, die Fehlerereignisse des Servers und das Protokoll der Oberfläche),
`bild-NN.<endung>` und `datei-NN-<name>`; der Name einer Bilddatei geht nicht mit, der
einer Testdatei schon, ohne Pfadteil, ohne Punkt am Anfang, nur Buchstaben, Ziffern,
`.`, `_` und `-`, höchstens 80 Zeichen.

```jsonc
{ "ok": true, "kennung": "20261214-101500-a1b2c3", "bilder": 2, "dateien": 1 }
```

| Status | `fehler_schluessel` | Wann |
|---|---|---|
| 400 | `meldung_leer` | weder Text noch Bild noch Datei |
| 400 | `meldung_text` | Text zu lang |
| 400 | `meldung_protokoll` | Protokoll zu gross oder kein JSON |
| 400 | `meldung_bilder` | mehr als 40 Bilder (`anzahl`) |
| 400 | `meldung_bildart` | ein Bild ist kein Bild |
| 400 | `meldung_dateien` | mehr als 10 Testdateien (`anzahl`) |
| 507 | `meldung_voll` | 300 Meldungen im Fach |
| 404 | `meldung_aus` | keine Teststufe oder kein Meldefach |

Das Protokoll der Oberfläche (`app/static/js/meldung.js`) führt **keine Inhalte**:
Endpunkt, Status, Dauer, Fehlerschlüssel, Dateiendung und Grösse, Fehler des
Skripts, Fenstergrösse und Sprache. Kein Text, kein Wert, kein Dateiname, kein
Wörterbuch. Von den Werten einer Fehlerantwort nur `platzhalter`, `teil`, `anzahl`,
`seiten` und `status`. Das Formular zeigt vor dem Senden, was mitgeht (T-OBERFLAECHE-109).

Auf dem Server ist das Fach ein benanntes Volumen nur der Teststufe
(`tools/paket/compose.meldungen.yaml`, von `auf_server.fish --test` dazugelegt).
`tools/meldungen.fish holen|liste|loeschen` holt die Meldungen und löscht danach
nur, was lokal vollständig liegt.

## Schnittstelle für andere Programme: `/v1` (seit 3.0.0)

Für KI-Gateways, Skripte und den MCP-Server. Englisch und **versioniert**: `/api/`
gehört der eigenen Oberfläche und darf sich ändern, `/v1/` nicht ohne neue Nummer. Die
Beschreibung als OpenAPI 3.1 liefert `GET /v1/openapi.json` (`app/v1_openapi.py`);
`tests/test_schnittstelle.py` Punkt 1 vergleicht jede Antwort mit ihr.

| Endpunkt | Zweck |
|---|---|
| `POST /v1/mask` | Text (JSON `text`) oder eine Datei (`multipart`) maskieren |
| `POST /v1/analyze` | nur die Fundstellen, ohne maskierten Text und ohne Wörterbuch |
| `POST /v1/unmask` | `text` und `mapping` → Klartext, `not_found` für Unbekanntes |
| `GET /v1/status` | Fassung, Modell geladen, die 47 Typen |
| `GET /v1/openapi.json` | diese Beschreibung |

Felder von `mask` und `analyze`: `keep` (Typen im Klartext; fehlt es, gelten die
gespeicherten Vorlieben, wie `ohne`), `dictionary`, `rules`, `allow_sensitive`. Sie
werden auf `ohne`, `woerterbuch`, `regeln` und `auch_bspd` abgebildet und laufen durch
**dieselbe Funktion** wie `/api/anonymisieren` (`maskiere` in
`app/dienst_maskieren.py`). Eine Kopie für `/v1` hätte beim nächsten Schalter eine
Lücke gehabt.

```jsonc
// POST /v1/mask
{ "masked": "Tel. [PHONE_1]", "original": "Tel. 079 …",
  "entities": [{ "type": "PHONE", "start": 5, "end": 18, "text": "079 …",
                 "placeholder": "[PHONE_1]", "kept": false, "source": "muster",
                 "score": null, "sensitive": false }],
  "mapping": { "[PHONE_1]": "079 …" },
  "notes": [{ "code": "eigene_regeln", "message": "…", "details": {} }],
  "stats": { "characters": 18, "masked_characters": 13, "entities": 1,
             "mapping_entries": 1, "duration_ms": 12 } }
```

**Fehler** haben unter `/v1/` immer die Form
`{"error": {"code": "…", "message": "…", "details": {}}}`, auch die der Wachen
(Wirtsname, fremde Seite, Benutzer, Grösse). Umgeformt wird an **einer** Stelle
(`v1_fehler` in `app/dienst_v1.py`). `code` ist derselbe Schlüssel wie
`fehler_schluessel`; `message` bleibt der deutsche Satz (T-SCHNITTSTELLE-2).

**Zugang.** Im Fenster ist `/v1/` **aus**, bis der Anwender in den Einstellungen
«Schnittstelle für andere Programme» einschaltet: dann nur mit
`Authorization: Bearer msk_…`. Ausgeschaltet → **403** `schnittstelle_aus`, falscher
oder fehlender Schlüssel → **401** `schnittstelle_schluessel`. Der Sitzungsschlüssel
des Fensters öffnet `/v1/` **nicht**: die eigene Oberfläche braucht es nicht, und so
bleibt die Tür zu, solange der Schalter aus ist. Ohne Fenster (Server,
`--im-browser`) gilt, was für `/api/` gilt: der Anmelde-Proxy entscheidet
(T-SCHNITTSTELLE-3). Antworten tragen `Cache-Control: no-store`.

**Nichts wird geschrieben**, auch hier nicht: das Wörterbuch geht mit der Antwort zum
Aufrufer und kommt mit `/v1/unmask` zurück.

### MCP: `MASCHERA --mcp`

Ein MCP-Server über Standardein- und -ausgabe (`app/mcp_bruecke.py`, nur
Standardbibliothek, kein Modell), der an das laufende MASCHERA über `/v1` weiterreicht.
Adresse aus `MASCHERA_URL` (nur `http`/`https`), sonst `127.0.0.1` und der Port aus
den Einstellungen; Schlüssel aus `MASCHERA_SCHLUESSEL`. Ein- und Ausgabe sind immer UTF-8,
auch wenn das System für Pipes einen anderen Zeichensatz vorgibt (Windows: cp1252); bis
3.0.0-test.6 kam dort «Grüsse» verstümmelt an, und «Ł» brach die Brücke ab
(T-SCHNITTSTELLE-5). Unter Windows und macOS ist die Brücke noch nicht im Paket geprüft.

| Werkzeug | Gibt dem Modell |
|---|---|
| `mask_file` | `mask_id`, die gefundenen Typen mit Anzahl, Hinweis-Schlüssel, maskierter Text |
| `mask_text` | dasselbe für einen Text |
| `unmask_to_file` | Pfad der neuen Datei, Anzahl ersetzt, nicht gefundene Platzhalter |

⚠️ **Zum Modell geht nur maskierter Text** (Entscheid 9.12.2026). Das Modell läuft
oft in der Cloud. Das Wörterbuch bleibt im Speicher der Brücke (höchstens 50, bis das
KI-Programm sie beendet) und wird nie ausgegeben; von Hinweisen geht nur der Schlüssel
mit, weil der Satz einen Wert nennen kann. `unmask_to_file` schreibt den Klartext in
eine **neue** Datei mit absolutem Pfad und überschreibt nie (Prüfung vorher und
`O_EXCL`, auch gegen einen Verweis), seit 3.0.0 nur für den Anwender lesbar (`0600`).
Einen festen Zielordner gibt es nicht. Seit 3.1.0 (Gegenprüfung Gemini 20.12.2026, G16)
schreibt es nur `.txt`, `.md`, `.csv` und `.json`, nie in einen versteckten Ordner, als
versteckte Datei oder in einen Autostart-Ordner (`Startup`, `autostart`, `LaunchAgents`):
den Text bestimmt das Modell, und eine eingeschleuste Anweisung in einem maskierten
Dokument könnte sonst eine Startdatei anlegen (T-SCHNITTSTELLE-4). `mask_file` liest ebenso
nichts aus versteckten Ordnern oder Dateien, auch nicht über einen Verweis. `MASCHERA_MCP_ORDNER`
(Ordner, getrennt wie `PATH`) grenzt Lesen und Schreiben auf diese Ordner ein; gesetzt, aber ohne Ordner, gibt sie keinen
frei. Fehlt sie, sagt die Anbindung beim Start und dem KI-Programm, dass jeder nicht versteckte Ordner offen steht
(seit 3.5.0, T-SCHNITTSTELLE-4). Eine Datei über 80 MB wird gar nicht erst gelesen. Der Dateiname einer maskierten Datei geht nicht an MASCHERA, nur die Endung. Den
Grundsatz «Nichts wird geschrieben» hält der Dienst weiter; die Datei schreibt das
Werkzeug auf den Befehl im KI-Programm (T-SCHNITTSTELLE-4).

### `POST /api/senden`: gibt es nicht

**Es wird ihn nicht geben.** Statt zu senden, legt die Oberfläche Prompt und
Anhang in die Zwischenablage und öffnet den Dienst im Browser; eingefügt
wird von Hand. So sieht der Anwender, was hinausgeht, und keine Zeile
verlässt das Gerät ohne seinen Griff zur Tastatur. `tests/test_api.py`
prüft, dass `/api/senden` mit 404 antwortet.

---

## Einzelheiten

| | |
|---|---|
| **`platzhalter` ist `null`**, nicht `", "` | bei `CANTON` und bei allem, was über `ohne` im Klartext bleibt. Auch bei `"woerterbuch": false`, dort entsteht keine Zuordnung. Der maskierte Text trägt die Nummer trotzdem |
| **`klartext` je Spanne** (seit 2.0) | `true`, wenn das Tag erkannt, aber bewusst nicht ersetzt wird: über `ohne`, die gespeicherten Vorlieben oder weil es ohnehin im Klartext bleibt (`CANTON`). Unterscheidet diese Stellen von `platzhalter: null` bei `"woerterbuch": false`. Die Oberfläche rahmt sie in 02 hellgrau |
| **`ohne` fehlt ganz ≠ `"ohne": []`** | fehlt das Feld, gelten die gespeicherten Klartext-Vorlieben, und die Antwort sagt es in `hinweise`. Steht es da, gilt genau das. Sonst wäre «diesmal wirklich alles maskieren» nicht ausdrückbar |
| **`auch_bspd`** | ohne dieses Feld weist der Server `ohne: ["NATIONALITY"]` mit 400 ab. Besonders schützenswerte Personendaten dürfen nicht über einen Schalter im Klartext landen, den man einmal umlegt |
| **`zurueckwandeln` hat `hinweise`** | steht `[FULLNAME_1]` im Wörterbuch und `[fullname_1]` im Text, wird **nicht** stillschweigend ersetzt, aber gemeldet. Stilles Beheben hiesse: der Server ersetzt etwas, das so nie vergeben wurde |
| **Ein Dokument zur Zeit** | der Läufer merkt sich die Vertrauenswerte des letzten Laufs. Zwei gleichzeitige Anfragen würden sie vermischen. `/api/zustand` und `/api/fortschritt` bleiben daneben erreichbar |
| **Nur `127.0.0.1`** | `--host 0.0.0.0` ist möglich und warnt. Der Betrieb hinter einem Reverse Proxy braucht es, der Arbeitsplatz nicht |
| **Nichts wird geschrieben** | kein Protokoll, keine Zwischendatei. Ausnahmen sind die Einstellungen des Anwenders: `PUT /api/regeln`, `/api/vorlieben`, `/api/vorlagen`, `/api/einstellungen`, alle nach `~/.config/maschera/`, alle nur auf ausdrücklichen Befehl |
| **Höchstens 80 MB** | darüber 413 (seit 3.1.0, vorher 25 MB). Gilt für jede Datei, auch PDF und Word. Der Leser hat dafür je MB acht Sekunden mehr, höchstens 14 Minuten (T-API-67) |
| **Mehrere Nachrichten in einer `.mbox`** | nur die erste wird verarbeitet, die Antwort sagt es. Stapel bleibt Sache der Kommandozeile |

---

## Das Wörterbuch sichern und einlesen

Zwei Knöpfe im Fuss des Vokabularbereichs: *Vokabular herunterladen* und
*Vokabular hochladen*.

⚠️ **Keine Bequemlichkeit.** Nichts wird auf die Platte geschrieben, nach dem
Schliessen des Fensters ist das Wörterbuch weg, und ein maskierter Text ohne
Wörterbuch lässt sich nie mehr zurückwandeln.

**Kein Endpunkt, und es soll keinen geben.** `Blob` hinaus, `FileReader`
herein; der Server sieht das Wörterbuch dabei nie. Die Datei trägt
`fassung`, `erstellt`, `label_hash`, `eintraege`, das Wörterbuch und den
maskierten Text.

⚠️ **Ohne Passwort trägt sie alle Originalwerte im Klartext**, die Umkehrung dessen, was
das Werkzeug tut. Deshalb eine Rückfrage bei jedem Sichern und ein Dateiname,
der es sagt: `maschera-vokabular-klartext-JJJJMMTT-HHMM.json`.

**Mit Passwort** (seit 3.5.0) heisst sie `maschera-vokabular-verschluesselt-…json` und trägt nur
`maschera: "vokabular-verschluesselt"`, `fassung: 1`, `verfahren`, `salz` (16 Byte), `nonce` (12 Byte) und
`daten`, alle drei in Base64. `daten` ist die Datei von oben als UTF-8, verschlüsselt mit AES-256-GCM (Prüfwert
am Ende); der Schlüssel kommt aus dem Passwort (UTF-8, NFKC) mit PBKDF2-SHA256 und 600 000 Runden. Die Runden
hängen an `fassung`, eine Angabe in der Datei zählt nicht. Gerechnet wird im Browser; das braucht `https` oder das
eigene Gerät. Ein Server ohne `https` sichert ohne Passwort.

⚠️ **Nur eigene Vokabulare laden.** Ein fremdes Vokabular bestimmt, was bei
der Rückwandlung eingesetzt wird; wer eines unterschiebt, kann einen Namen
oder Betrag im Ergebnis vertauschen.

⚠️ **Einlesen ersetzt, prüft ganz oder gar nicht** und wirft die Spannen des
alten Laufs weg. Zusammenführen erzeugte stille Kollisionen: `[FULLNAME_1]`
zweimal mit verschiedenen Werten, und die Rückwandlung setzte den falschen
ein.

---

## Die Quelle einer Fundstelle

| Quelle | Bedeutung |
|---|---|
| `checksum` | mathematisch sicher, AHV-Nummer, IBAN, UID, Karte |
| `regex` | Muster mit Anker, deterministisch |
| `rule` | eigene Regel des Anwenders |
| `model` | Vermutung des Modells, mit Vertrauen |
| `propagation` | derselbe Wert an anderer Stelle im Dokument |
| `manuell` | von Hand im Kontextmenü gesetzt oder geändert |

`manuell` entsteht nur im Browser und wird beim nächsten Lauf
überschrieben; der Server erzeugt sie nie.

### Der Randstil sagt, wo Arbeit liegt

| | Quelle | Rand |
|---|---|---|
| **prüfen** | `model`, `propagation` | ausgezogen |
| **eingegriffen** | `manuell` | ausgezogen, doppelt |
| **sicher** | `checksum`, `regex`, `rule` | gestrichelt |

Das Auge folgt der kräftigeren Linie, also zeigt sie dorthin, wo ein
Mensch hinsehen muss, nicht dorthin, wo schon alles stimmt. `manuell`
sticht hervor, obwohl dort nichts zu tun ist: wer als Zweiter draufschaut,
braucht genau diese Auskunft.

### Die Leckrate ist nicht null

Das ist der Grund, warum die dritte Spalte den ausgehenden Text zeigt,
**bevor** er in die Zwischenablage geht, und warum diese Anzeige gelesen
und nicht weggeklickt werden soll.

### Grössenordnungen

| | |
|---|---|
| Dokument | 1500 bis 4500 Zeichen typisch, mehr möglich |
| Fundstellen | 25 bis 55 pro Dokument |
| Maskierter Anteil | 13 bis 20 % der Zeichen |
| Laufzeit | wenige Sekunden auf CPU |

Ein Dokument mit 52 Fundstellen auf 4237 Zeichen heisst: **etwa alle 80
Zeichen ein Platzhalter.** Bei zu greller Einfärbung wird der Text unlesbar.
