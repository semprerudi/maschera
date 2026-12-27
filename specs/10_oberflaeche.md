# Oberfläche

Eine Seite, keine Fremdbibliotheken: `index.html`, `maschera.css`, `seiten.js` und die
Teile unter `app/static/js/` (seit 2.7.0, in der Folge von `index.html`; NFA-077). Alle Kennungen stehen in [elemente.md](erzeugt/elemente.md),
alle Beschriftungen in [texte.md](erzeugt/texte.md), Hilfe und Willkommen in
[seiten.md](erzeugt/seiten.md).

![Hauptansicht](../app/static/willkommen/de/1-hell.webp)

## Aufbau

```mermaid
flowchart LR
  subgraph S1[Spalte 1]
    B1[01 Originaltext]
    B5[05 Finaler Text]
  end
  subgraph S2[Spalte 2]
    B2[02 Maskiert]
    V[Vokabular]
  end
  subgraph S3["Spalte 3: hinaus"]
    B3[03 Promptzusammenführung]
    B4[04 Antwort]
  end
  B1 --> B2 --> B3 --> B4 --> V --> B5
```

Oben stehen Kopfzeile und der Umschalter der Ansichten, unten eine Fusszeile mit
Fassung und Status. Nur 03 und 04 betreffen, was das Gerät verlässt.

## Kopfzeile

- Wortmarke MAS**CH**ERA mit Maske und Spruch. Ein Klick wirkt wie «Neu».
- Plakette «100% lokal», auf einem Server «Speichert nichts» mit Erklärung.
- Sprachwahl DE, FR, IT, EN. Bei wenig Platz eine Auswahlliste.
- Zahnrad für die Einstellungen, Burgermenü.
- In einer Testfassung «TEST» in der Mitte und gelber Grund.

Wird es eng, fällt zuerst die Plakette, dann der Spruch, dann wird die Sprachwahl
zur Auswahlliste, zuletzt fällt der Schriftzug.
Gemessen wird bei jedem Neuzeichnen. Während des Messens ragt die Kopfzeile nicht
über den Rand: Sonst wird die Seite kurz breiter, ein Handy zoomt heraus und setzt
die Rollposition neu (NFA-056).

## Zwei Ansichten

Seit 3.0.0 (test.37) zeigt das Fenster eine von zwei Ansichten, oben in der Mitte
umzuschalten; vorher standen dort fünf Schrittpillen. Der Umschalter sieht aus wie die
frühere Leiste: «1 Maskieren», ein gezeichneter Pfeil, «2 Mit KI weiterarbeiten»; der
gezeigte Schritt mit Pille und schwarzem (KI: rotem) Kreis, ein erledigter mit grünem
Haken. Pfeile sind in der ganzen Oberfläche Zeichnungen, nie Schriftzeichen; ein «→» im
Menüpfad der Hilfe zeichnet `textMitMarken()` (`T-OBERFLAECHE-116`). Oft ist die Arbeit nach dem
Maskieren fertig, die KI ist ein Weg danach. Ohne maskierten Text ist «2 Mit KI
weiterarbeiten» ausgegraut (`aria-disabled`, nicht `disabled`); ein Tippen darauf zeigt
darunter für einige Sekunden «Zuerst Text maskieren, dann geht es hier weiter.» (seit
3.0.0-test.54, `T-OBERFLAECHE-121`). Breit stehen die beiden Schritte in der Mitte des
Fensters, «Neu» liegt links ausserhalb des Flusses. Seit test.54 tragen Karten, Felder und
Knöpfe dieselbe Rundung von 6px (`--radius-md`, `--radius-karte`, `--radius-feld`,
`--radius-pille`; `test_app.py` 22). Untereinander sind «Text | Vokabular» ein Umschalter
wie die Sprachwahl, über der Karte statt als Lasche darauf. Ab 48em stehen «… mit Tags» und
«… geschwärzt» als zwei grüne Knöpfe (`.dokpaar`), darunter der Splitknopf
(`T-OBERFLAECHE-122`). Seit 3.0.0-test.55 steht jeder farbige Hauptknopf in einer Leiste
direkt unter seiner Karte (`.unterleiste`: Maskieren unter 01, der
Sendeknopf unter 03, Einpflegen unter 04, Kopieren unter 05), wie «In Prompt übernehmen»
unter 02; im Kartenfuss bleiben die grauen Nebenknöpfe (`T-OBERFLAECHE-123`). Der Abstand von der Karte zu
ihrem Hauptknopf ist nebeneinander und untereinander derselbe (`T-GROESSEN-1`). «Verlässt Ihr
Gerät» steht seit 3.1.0 mit dem Namen des Dienstes im Tooltip des Sendeknopfs (`T-OBERFLAECHE-50`). Seit 3.0.0-test.56 sind 03 und 04 weisse Karten mit grauem Rand wie
die übrigen; Rot tragen nur der Punkt vor dem Titel, der Ring am Zug und unter der Karte der
Sendeknopf. Nach dem Übernehmen leuchtet der ganze Kasten «Prompt &
maskierter Text» auf (`T-OBERFLAECHE-124`). «Vokabular einpflegen» ist seit test.57 grün;
das HTML trägt `data-ansicht="maske"` von Anfang an, und der Startbildschirm geht erst nach
dem ersten Zeichnen weg (`T-OBERFLAECHE-125`). Tooltips sagen in einem kurzen Satz, was ein
Knopf tut, höchstens 70 Zeichen in jeder Sprache; was nicht gelesen werden kann, meldet
MASCHERA beim Ablegen (`T-OBERFLAECHE-126`). Jedes rote Kreuz zum Entfernen (Vokabular,
Vorlagen, Dienste, Kontextmenü, Dateien in der Meldung) wird unter der Maus oder mit seiner
Zeile kräftig rot mit weissem Zeichen, ohne hellrote Zwischenstufe (`T-OBERFLAECHE-127`).
Untereinander springt der Wechsel zwischen Text und Vokabular wie das Maskieren ans Ende der
Seite, wo Reiter, Karte und Knöpfe ins Bild passen (`T-OBERFLAECHE-128`). Am Ende der
KI-Ansicht passt 05 samt Knopfzeile ganz ins Bild; «Neu beginnen» steht dort links neben
«Kopieren» (`T-OBERFLAECHE-129`). Untereinander zeigt der Schatten «oben geht es weiter»
unter der klebenden Schrittleiste, nicht unter der Kopfzeile (`T-OBERFLAECHE-130`). Die grosse Ablage beim Ziehen beginnt nie über Kopfzeile und
Schrittleiste; sind von 01 weniger als 160 px darunter zu sehen, erscheint die ferne Ablage
(`T-OBERFLAECHE-131`). Untereinander steht die erste Karte 0.25rem unter der Schrittleiste,
damit ihr Ring oben so dick ist wie an den anderen Seiten (`T-OBERFLAECHE-132`). Der Tooltip am Knopf «Vorlage speichern» lautet «Speichert die
Vorlage. Bitte hier keine Personendaten speichern.» (`T-OBERFLAECHE-133`). Nichts im Inhalt liegt über der Schrittleiste (Ebene 4); der
aufgeklappte Kasten in 03 liegt auf Ebene 3 (`T-OBERFLAECHE-134`). Beim Einpflegen springt die Seite untereinander sofort ans Ende;
05 wird um die Zeile «Vokabular eingepflegt» kürzer, damit sie mit 05 und den Knöpfen ins
Bild passt (`T-OBERFLAECHE-135`). Ist 01 ausgeblendet (KI-Ansicht), nimmt die ferne Ablage
die Breite einer sichtbaren Karte und die halbe Fensterhöhe (`T-OBERFLAECHE-136`). Die
Reiter «Text | Vokabular» sind seit test.59 wieder Laschen auf der Karte: oben gerundet, die
offene geht unten gerade in die Karte über und trägt am Zug deren Ring (`T-OBERFLAECHE-115`).
Ist das Vorlagenmenü breiter als der Platz neben dem Knopf, steht es links und rechts gleich
weit über die Karte hinaus (`T-OBERFLAECHE-137`). Rote und grüne Ringe sind gleich dick,
4px ab der Aussenkante (`T-OBERFLAECHE-138`). «Prompt & maskierter Text» steht auch
nebeneinander von Anfang an offen unter dem Promptfeld, im Fluss statt als Tafel
(`T-OBERFLAECHE-139`). Tab geht in der sichtbaren Reihenfolge: Kopfzeile, «Neu» und die zwei
Schritte, dann jede Karte mit ihrem Hauptknopf darunter, der untere «Neu» vor «Kopieren». Der
Fokusrahmen trägt die Farbe der Spalte und wird am Rand der Spalte nicht abgeschnitten
(`T-OBERFLAECHE-140`). Hilfe und Bedienung zeigen das Fenster, wie es ist: die Karten mit
ihren Namen statt mit Nummern, in der
Bedienung die Reiter als Laschen wie in der App (`T-OBERFLAECHE-141`).

- **Maskieren:** 01 links, daneben ein Kasten aus 02 und Vokabular, geteilt wie zwei
  Blätter mit Seitenleiste (das Vokabular ohne Typspalte). Unter 01 steht «Neu», unter
  dem Kasten rechtsbündig der Splitknopf für das Dokument und «In Prompt übernehmen».
  Kopieren und Herunterladen des Textes bleiben klein im Fuss von 02.
- **Mit KI weiterarbeiten:** 03, 04 und 05 nebeneinander. Der Einpflegen-Pfeil zeigt
  nach rechts zu 05.

Untereinander stehen dieselben Kacheln je Ansicht in einer Spalte: 01, die Reiter
«Text | Vokabular» und darunter eine Zeile mit dem Splitknopf links, wenn es ein
Dokument gibt, und «In Prompt übernehmen» rechts, beide nur so breit wie ihr Text (mit
Dokument unter 30em «In Prompt» als Kurztext). «Neu» steht (seit 3.0.0-test.45 auch nebeneinander) ganz oben links,
unter dem Logo, in der Zeile des Umschalters (`knopf-neu-oben`, Zeichen und «Neu», dunkelgrün wie «Neu beginnen» am Ende der KI-Ansicht); in jedem Knopf stehen Zeichen und Wort `--knopf-spalt` (8 px) auseinander, ein Abstand und nicht Zwischenraum plus Rand (`T-BROWSER-8`);
der «Neu» unter 01 (`#neuleiste`) ist ausgeblendet. Die Karte ist so hoch, dass Reiter, Karte, beide
Leisten und die Fusszeile zusammen ins Bild passen, und nach dem Maskieren rollt die
Seite ganz nach unten (`handlungSprung("b02", true)`); eine Meldung holt sie zurück
zu 01 (`T-OBERFLAECHE-65`, `-95`). In der KI-Ansicht 03, 04, 05 und am Ende «Neu».
Ein Sprung zu einer Kachel wählt deren Ansicht: «In Prompt übernehmen» öffnet die
KI-Ansicht, «Neu» die Maskierung (`ansichtFuer()`, `T-OBERFLAECHE-88`). Der Ring
markiert weiter die Kachel des aktuellen Schritts (nichts maskiert 0, maskiert 1,
übernommen 2, Antwort da 3, finaler Text 5); 02 und Vokabular tragen ihn gemeinsam.
«Neu» leert auch, was ausserhalb der Felder liegt: den letzten Tipp mit Klartext, den
von Hand bearbeiteten Endtext und die zuletzt gesetzten Tags im Sitzungsspeicher (seit
2.5.1, `T-OBERFLAECHE-98`). Halbe Platzhalter nach dem Einfügen werden gemeldet,
mehrteilige mit Markdown-Rückstrichen ergänzt, und Endungen wie `_1aa` gelten wie im
Server.

## Abstände

Seit 3.0.0-test.41 ist jeder Abstand im Stilblatt (`gap`, `padding`, `margin`) eine
Stufe der Skala in `:root`: `--abstand-05` 0.125rem, `-1` 0.25, `-15` 0.375, `-2` 0.5,
`-3` 0.75, `-4` 1, `-5` 1.25, `-6` 1.5, `-8` 2, `-9` 2.25 und `-12` 3rem; die Zahl
nennt Viertel-rem. Abweichende Werte wurden auf die nächste Stufe gelegt (bei
Gleichstand die grössere). Ausgenommen sind die Reiter, die auf der Karte aufliegen,
ihre Szene in der Bedienung samt Keyframes: dort ist der Abstand
Geometrie. Darauf bauen die Namen des Hauptfensters (seit test.40): `--rand` 1rem (Fensterrand, breit wie schmal),
`--spalt` 1rem (zwischen Karten nebeneinander und von der Karte zur Knopfzeile),
`--knopf-spalt` 0.5rem (zwischen Knöpfen und Knopfzeilen), `--karten-abstand`
2.25rem (untereinander zwischen Karten), `--knopf-hoehe` 1.9375rem (31 px, seit test.43 die eine Höhe aller Knöpfe: Kartenfüsse, «Maskieren», die Zeilen unter der Karte, «Neu») und `--knopf-innen`
1rem. Eine Zahl statt einer Stufe weist `T-OBERFLAECHE-117` zurück, negativ nur auf der Skala.

## Kacheln

Jede Kachel hat einen Kopf mit Nummer, Titel, Meldung, Zahl und Vergrössern, einen
Rumpf und einen Fuss mit Hauptknopf und Nebenknöpfen. Die Nebenknöpfe stehen links,
der Hauptknopf rechts oder untereinander in voller Breite darunter. Vergrössern legt die Kachel
über die Seite; Escape, derselbe Knopf oder ein Klick daneben bringen sie zurück.
Das Vokabular nimmt dabei die volle Höhe, nicht die volle Breite (seit 2.5), und
gleitet ohne Versatz in die Mitte. Die Liste ist natürlich sortiert: `DATE_2` vor
`DATE_10` (`T-OBERFLAECHE-95`, ebenso «Neu» oben links).
Untereinander stehen 02 und das Vokabular als zwei Reiter übereinander (seit
3.0.0-test.27, Feedback 16.12.2026; seit test.28 je die ganze Karte). Über den Karten die
Leiste `#reiter02` mit «Maskiert» und «Vokabular» samt Zahl der Einträge; darunter steht
die gewählte Karte genau wie nebeneinander, mit eigenem Kopf und Fuss, die andere ist
aus (`data-reiter` an `#raster`). Die untere Knopfzeile bleibt: im Reiter «Vokabular»
wandern Splitknopf und «In Prompt» aus `#fuss02` in den Fuss des Vokabulars (`#vokfuss`),
darüber klein Herunter- und Hochladen mit Buch und Pfeil; zurück, sobald «Maskiert»
offen ist oder die Karten nebeneinander stehen (Meldung 16.12.2026). Damit das Umschalten
ruhig ist, trägt untereinander auch das Vokabular «02» und den grünen Ring von 02
(`.amzug`), beide Köpfe sind gleich hoch und der Fuss steht pixelgleich. Die Schiene zeigt nur die offene Karte. Nach dem
Maskieren ist «Maskiert» offen (`T-OBERFLAECHE-113`). Seit 3.0.0-test.33 (Meldungen
17.12.2026) heissen die Reiter «Text» und «Vokabular», der Titel beider Karten ist
untereinander «02 Maskierter Text»; die Laschen beginnen bündig an der linken Kante der
Karte, die offene trägt Rand und Ring der Karte an drei Seiten und biegt mit ausgerundeten
Innenecken in deren obere Kante. Zwischen den Karten stehen untereinander 2,25rem statt
0,75rem. Der geschlossene Reiter ist weiss mit Rand, dunkler Schrift und grünem Zeichen,
beim Darüberfahren hellgrün: er muss wie ein Knopf aussehen, nicht deaktiviert (seit
test.34). Der offene Reiter trägt einen Rand von 4px in derselben deckenden Farbe wie der
Ring der Karte; im Ring (`.amzug`) hat die Karte auch ihren 1px-Rand in dieser Farbe, weil sie
den Ring an der Innenkante abschneidet (seit test.35). Die vergrösserte Kachel (`.bereich.gross`) hat `height: auto`, sonst gewinnt
untereinander die feste Kachelhöhe gegen `inset` (`T-OBERFLAECHE-115`).

Meldungen unter 01 sind seit 3.0.0-test.33 Banner (`meldungsZeile`): Zeichen, Satz, X zum
Schliessen, hell hinterlegt in drei Stufen, grau für Gelesenes, orange für Hinweise auf
Ungeprüftes oder einen leeren Befund (`WICHTIGE_HINWEISE`), rot für Fehler
(`T-OBERFLAECHE-103`). Beim Lesen einer Datei steht ein Banner nur, wo es etwas zu tun gibt,
und es nennt die Handlung zuerst («Bitte den Text … prüfen»; seit 3.0.0-test.54,
`T-OBERFLAECHE-121`). Teile, die nicht im Text stehen und die die maskierte Datei entfernt
(PDF: Links, Angaben, Anhänge, Notizen) oder mitmaskiert (Word: Kopf- und Fusszeilen und
Ähnliches), kommen zusammen in eine graue Zeile ohne «NICHT» (`leseHinweiseZeigen`). Der
Hinweis, dass das Layout beim Auslesen verloren geht, entfällt. Ungelesene Teile in Excel,
PowerPoint und OpenDocument bleiben orange: dort bliebe ein Name, der nur in ihnen steht, in
der maskierten Datei. Seit 3.1.0 (Meldung 21.12.2026: vier Kästen nach einer PowerPoint, «so
viel will niemand lesen») werden zwei und mehr Lesehinweise zu einem Banner mit einem Satz
(«Datei gelesen. Einige Teile prüfen Sie besser selbst …», orange, sobald einer zu prüfen
ist, sonst «Datei gelesen.» in Grau); die einzelnen stehen darunter hinter «Details» und
wechseln mit der Sprache (`T-OBERFLAECHE-121`). Seit 18.12.2026 tragen nur die Flächen Farbe: Schrift, Zeichen und Kreuz
sind schwarz, gerundet wie Ablage und «Beispiel» (`--radius-md`), 0.5rem Abstand darüber, dazwischen
und darunter (`test_oberflaeche.js` Punkt 115). Hinter jedem Dialog liegt ein Glas-Effekt (`backdrop-filter`). Die
Restzeit im Fortschritt ist der Durchschnitt seit Beginn, erscheint erst nach 2 Sekunden und
zwei Schritten, wächst nie und fällt unter einer Sekunde weg (`restTeil`).
Nebeneinander bleibt der Fuss des Vokabulars eine Zeile (seit 2.5): wird es eng, zeigen
zuerst Hochladen und dann Herunterladen nur noch ihr Zeichen (`T-OBERFLAECHE-96`,
ebenso Kachelhöhe, Tooltip und Versionshinweise). Gemessen wird wie in den anderen Füssen (`fussEinpassen`, `data-rang`), damit
die Länge der Wörter je Sprache zählt.

Gestapelt ist jede Kachel fest 4/5 dessen hoch, was unter Kopfzeile und Umschalter
bleibt (`--kachel-frei`), leer wie gefüllt und bei jeder Fensterhöhe (seit 2.5.1).
Gerechnet wird mit `svh`, der Höhe mit allen Leisten des Browsers (seit 3.0.0): mit
`dvh` wuchs 02 auf dem Handy, sobald die Adressleiste wegrollte. Steht
eine Kachel oben, ist von der nächsten das letzte Fünftel zu sehen. Was nicht passt,
rollt in der Kachel. Bis hinunter zu 320 Punkten Breite ragt in
keiner Sprache etwas hinaus (seit 3.5.0, T-BROWSER-18). Im sehr schmalen, hohen Fenster wird eine Kachel höchstens 5/3 so
hoch wie breit, also Hochformat 3 zu 5 (seit 2.7.0, T-OBERFLAECHE-99). In 2.5 galt eine Mindesthöhe (zwei Hälften, im niedrigen Fenster
eine ganze); gefüllt wuchs die Kachel über sie hinaus, auch auf Handys im Format 21:9.

Weil gestapelt die Seite und jede Kachel rollen, zeichnet MASCHERA dort einen eigenen
Rollbalken für die Seite (seit 3.0.0, `T-OBERFLAECHE-108`). Er steht in einem eigenen
Rand von 3rem rechts der Kacheln, die ganze Breite ist Trefferfläche; Bahn und Griff
stehen 1rem vom Fensterrand, damit sie mit dem Finger nicht neben dem Balken der Karte
liegen, und werden beim Überfahren und Ziehen breiter. Seit 3.0.0-test.43 ist die KI-Ansicht ein Eintrag im Verlauf des Browsers: «Zurück» führt in die Maskierung, ein Wechsel in der App baut ihn wieder ab. Marken auf der Schiene gibt es
seit 3.0.0-test.42 nicht mehr (Meldung 18.12.2026); beim Ziehen steht daneben der Name der Kachel, die oben
steht. Der Balken des Browsers für die Seite ist dann aus (`html[data-schiene]`).
Der Griff rollt nach der Lage des Fingers auf dem Bildschirm, nicht im Fenster (seit
3.0.0-test.49, Meldung 19.12.2026, `T-OBERFLAECHE-118`): hielt der Finger ihn unten fest,
verschob die Adressleiste von Firefox auf dem Handy das Fenster darunter, und die Seite
sprang von selbst auf und ab. Der Horcher, der bei offenem Tagmenü das Wischen auf der
Seite verhindert, hängt nur, solange das Menü offen ist. Mit `?rolltest` in der Adresse
zeigt eine kleine Tafel Rollstand, Seiten- und Fensterhöhe und die letzten Ereignisse.
Beim Ziehen bleibt das Verhältnis vom Anfassen, das Ende des Rollwegs wird neu
gemessen (seit 3.0.0-test.50, `T-OBERFLAECHE-119`): blendet Firefox auf dem Handy seine
Leiste ein, wächst der Rollweg. Ein Rand von der Höhe dieser Leiste unter der Seite
(test.50) blieb auch bei ausgeblendeter Leiste stehen und ist wieder weg. Wo MASCHERA
die Seite selbst rollt (Rollbalken, Sprünge nach «Maskieren»), endet der Weg bei
`scrollHeight` minus der grossen Fensterhöhe (`seitenEnde()`, gemessen mit einem
unsichtbaren Kasten von `100lvh`; seit 3.0.0-test.52, `T-OBERFLAECHE-120`). Gemessen
per USB an einem Handy mit Firefox auf Android: das Fenster meldet mit Leiste 760, ohne
864 Punkte, Firefox lässt die Seite aber immer bei der grossen Höhe enden. Mit der
kleinen gerechnet rollte MASCHERA 104 Punkte zu weit, und Firefox zeigte sie oben als
leere Fläche über Kopfzeile und Schrittleiste. Nur in Firefox steht unter der Seite so viel
Platz, wie die eingeblendete Leiste verdeckt (`padding-bottom: calc(100lvh - 100dvh)`,
seit 3.0.0-test.53): ohne Leiste ist er null, mit Leiste lassen sich Fusszeile und
«In Prompt übernehmen» über sie rollen.
In den rollenden Feldern der Kacheln zeichnet `js/feldschiene.js` einen eigenen Balken,
1,125rem breit, in jedem Browser gleich (seit 3.0.0-test.28, Meldung 16.12.2026: zu
dünn für ältere Augen; Firefox liesse den eingebauten nicht breiter machen). Ein Klick
springt, Ziehen rollt, `--rollbalken` ist dann seine Breite (`T-OBERFLAECHE-114`). Rad, Tastatur und Wischen
rollen die Seite wie vorher; die Schiene ist `aria-hidden`. Unten endet sie um die
Höhe der Fusszeile über dem Fensterrand (`--fusshoehe`, seit 3.0.0-test.26,
`T-OBERFLAECHE-111`), sonst lag sie am Seitenende über der Fassungsnummer.

Gestapelt fehlt im Vokabular die Spalte «Typ» (seit 2.5): der Typ steht schon in der ID,
und die Breite gehört dem Originalwert. Der Rechtsklick zum Wechseln des Typs geht auf der
ID. Die Leerknöpfe sehen in 01, 02, 03 und 04 gleich aus, auch beim Überfahren; die
schwarze Schrift der roten Spalte nimmt sie aus (`T-OBERFLAECHE-97`).

| Kachel | Inhalt | Hauptknopf |
|---|---|---|
| 01 Originaltext | Ablage, Beispiel, Warnungen, Textfeld | Maskieren |
| 02 Maskiert | Hinweise, Text mit Platzhaltern, Bearbeiten als Textfeld, Splitknopf für die Datei; untereinander Reiter «Text» und «Vokabular» | Übernahme in Prompt |
| Vokabular | Suche, Legende und Gruppenfilter, Liste, Herunterladen, Hochladen | keiner |
| 03 Promptzusammenführung | Vorlagenwahl, Speichern, Prompt, aufklappbar «Prompt & maskierter Text» (breit als Tafel über dem Rumpf, zu Beginn zu; untereinander seit 3.0.0-test.42 offen unter dem Balken als ein Kasten mit ihm, seit test.43 so hoch wie das Promptfeld, je 40 % des freien Platzes, die Kachel wächst darum), Warnung zur Zone | Alles kopieren und … öffnen, Dienstmenü daneben |
| 04 Antwort | Textfeld, Einfügen, Leeren | Vokabular einpflegen |
| 05 Finaler Text | Offene Platzhalter, Text | Kopieren |

### 01 Originaltext

- Datei wählen oder ablegen: `.pdf`, `.docx`, `.xlsx`, `.xlsm`, `.pptx`, `.odt`,
  `.ods`, `.odp`, dazu ihre Vorlagen `.dotx`, `.xltx`, `.xltm`, `.potx`, `.ott`, `.ots`,
  `.otp` (seit 3.0.0-test.33, maskiert wieder als Vorlage desselben Typs), `.txt`, `.md`, `.log`, `.csv`, `.json`, `.eml`, `.msg`, `.mbox`,
  die weiteren Textarten aus [FA-009](02_funktional.md) (`.tsv`, `.xml`, `.yaml`, `.yml`, `.html`, `.htm`,
  `.rtf`, `.ini`, `.sql`, `.tex`, `.rst`, `.adoc`, `.ics`, `.vcf`, `.srt`, `.vtt`, seit 3.5.0) und
  Bilder als `.png`, `.jpg`, `.jpeg`, `.bmp`, `.tif`, `.tiff`, `.gif` (seit 3.0.0,
  [FA-080](02_funktional.md)), dazu `.webp`, `.avif`, `.heic` und `.heif`, soweit der Browser sie kennt
  (seit 3.5.0). Word, PowerPoint, Excel, OpenDocument ([FA-081](02_funktional.md)), PDF und
  Bilder gibt der Knopf links von «Übernahme in Prompt» in 02 im eigenen Format maskiert zurück.
  Die Ablage ist mit der Tastatur erreichbar,
  Enter oder Leertaste öffnet die Dateiwahl.
- Zieht man eine Datei über das Fenster, wächst die grosse Ablagefläche über die
  Kachel. Sie bleibt offen, bis die Datei abgelegt ist oder das Fenster verlässt.
- Die grüne Ablage trägt ein Zeichen (Ablageschale mit Pfeil) vor dem Text; die grosse
  und die ferne Ablage tragen dasselbe Zeichen gross über dem Text, der Pfeil fällt sacht
  in die Schale, ohne Bewegung bei `prefers-reduced-motion` (seit 3.0.0-test.26,
  `T-OBERFLAECHE-112`).
- Was sich nicht als Datei ablegen lässt, meldet sich in vier Sprachen und nennt, welche
  Dateien MASCHERA liest; die Typen der Quelle stehen nur im Protokoll
  (`T-OBERFLAECHE-83`).
- Hinweise und Fehler unter 01 wechseln die Sprache mit, auch nach dem Lesen; jede
  Zeile dort entsteht über `meldungsZeile` (seit 3.0.0, T-OBERFLAECHE-103).
- Ein PDF mit Brotli-Kompression wird mit Begründung abgewiesen ([EN-033](15_entscheide.md)).
- «Beispiel» lädt einen erfundenen Text. Beim ersten Start leuchtet der Knopf.
- Ablegen liest nur. Maskiert wird erst auf den Knopf.
- Steht 01 beim Ziehen nicht im Bild, erscheint eine Ablagefläche in der Mitte des
  Fensters. Eine Datei, die ausserhalb von 01 abgelegt wird, fragt wie «Neu», leert alles,
  springt nach oben und wird in 01 gelesen; «Nein» lässt alles stehen. Während des Lesens
  läuft unter der Ablage derselbe Balken wie beim Maskieren in 02 (seit 3.0.0,
  T-OBERFLAECHE-104). Die Fläche ist so breit und hoch wie die grosse Ablage über
  Zeile und Textfeld von 01, höchstens so hoch, dass sie ins Fenster passt
  (T-OBERFLAECHE-105). Es ist immer nur eine Ablage zu sehen: erscheint die ferne,
  wächst die grosse in 01 nicht, und die kleine bleibt unter dem Schleier
  (`body.zieht-fern`, seit 3.0.0-test.26, `T-OBERFLAECHE-111`).

### 02 Maskiert

- Der Knopf «Word» oder «PDF» öffnet, solange die Datei entsteht, einen kleinen Dialog
  mit «Word-Dokument wird erstellt …» oder «PDF wird erstellt …» und laufendem Balken
  ohne Zahl. Er liegt über jedem anderen Dialog und schliesst, sobald die Datei da ist
  oder ein Fehler kommt (seit 3.0.0, T-OBERFLAECHE-105). Blieb in der Datei etwas
  stehen (Kopf `X-Maschera-Rest`), bleibt der Dialog nach dem Herunterladen offen und
  nennt Platzhalter und Ort, nie den Wert, mit dem Satz «MASCHERA übernimmt keine
  Haftung. Bitte prüfen Sie selbst, ob alles Nötige geschwärzt ist, und schwärzen Sie
  wenn nötig selbst fertig.» (seit 3.0.0-test.26, `T-OBERFLAECHE-110`). Reinigt der
  Server beim Maskieren das Original, bleibt der Knopf trotzdem stehen.
- Jede Fundstelle ist eine Plakette mit Gruppenfarbe. Die Quelle zeigt ihr Rand,
  siehe [11 Design](11_design.md).
- Im Klartext gelassene Stellen haben einen hellgrauen Rahmen. So sieht man, dass
  sie erkannt wurden.
- Der Tooltip nennt den Originalwert, wodurch maskiert wurde und die Sicherheit
  des Modells in Prozent.
- **Rechtsklick auf eine Plakette oder ein Wort:** Das Menü mit Suche zeigt zuerst
  die zuletzt verwendeten Tags (bis fünf, seit 2.5; seit 2.5.1 im Sitzungsspeicher,
  also nur für die laufende Sitzung, im Browser wie im eigenen Fenster), dann die häufigsten, dann
  Gruppen, die einzeln auf- und zugehen. Es springt dabei nicht. Die Zeile unter der
  Maus ist hell markenrot (`--bx-hover`), der Gruppenkopf grau, damit beides nicht
  verwechselt wird (seit 2.9.0). Man kann Tag
  wechseln, Maskierung entfernen oder ein Wort maskieren; bei einer Plakette sagt
  eine Zeile, dass ein anderes Tag den Typ ändert. Dasselbe Menü öffnet ein
  Rechtsklick auf ID oder Typ im Vokabular.
  `CANTON` ist eine eigene Gruppe «nur erkannt».
- Ein Laufbalken zeigt den gemessenen Fortschritt, keine Schätzung. Seit 3.0.0 steht
  er für jede Wartezeit (Datei lesen, maskieren, Datei erstellen) im selben kleinen
  Ladedialog: ein- und ausgeblendet (`@starting-style`, erst nach einer Viertelsekunde),
  in der Höhe mittig, gestapelt über dem Fenster, dreispaltig über der Kachel, die
  arbeitet. «Abbrechen» und nach 15 Minuten die Zeitgrenze brechen die Anfrage ab
  (`T-OBERFLAECHE-107`). Bei PDF zählt er Seiten (`T-SCAN-PDF-12`).
  Seit 3.1.0 steht darunter, was gerade geschieht («Werte werden geschwärzt · Seite 12 von
  60»), auch für Word, Excel, PowerPoint und OpenDocument (ohne Seiten). Beim
  Erstellen einer Datei steht keine Restzeit, weil die Schritte verschieden schnell sind;
  dort, und sonst bis eine Restzeit feststeht, zählt die verstrichene Zeit («seit 8 s»), damit ein stehender
  Balken nicht wie ein Absturz aussieht (`T-OBERFLAECHE-36`, `T-DOKUMENTE-BUERO-28`).
  Solange er steht, ist der Rest der Seite gesperrt (`inert`) und blasser; nur der
  Dialog bleibt bedienbar, auch wenn er in einer Kachel sitzt (seit 3.1.0, Meldung
  21.12.2026: während «PDF wird erstellt» liess sich weiterklicken; `T-GROESSEN-3`).
- Nach einer Datei steht unter 02 ein Splitknopf: links die Datei, wie zuletzt gewählt
  und immer ausgeschrieben («Word mit Tags», «Word geschwärzt»), im Pfeil «mit Tags»
  und «geschwärzt». Er ist hellgrün, die Nebenhandlung von 02, das Quadrat mit dem Pfeil weiss wie beim
  Sendeknopf in 03; «Bearbeiten» ist grau
  wie Herunterladen und Kopieren und nur gedrückt grün. Einspaltig zwei Zeilen (seit
  3.0.0-test.26, Meldung 15.12.2026): oben die Feldknöpfe, kleiner; unten Splitknopf und
  «In Prompt» nebeneinander, je genau halb (seit 3.0.0-test.27), mit kurzen Texten
  (`.kurztext`: «Word mit Tags», «Word geschwärzt», «PowerPoint mit Tags», ausgeschrieben statt «+»). Passt das Wort
  nicht in die Hälfte, steht die Endung da («PPTX geschwärzt»). Der Knopf für den Text
  heisst «Text herunterladen». Der ganze Satz steht im
  Tooltip (`--zeilen: 2`, `T-OBERFLAECHE-106`). Wird ein Fuss zu eng, kürzt `fussEinpassen` Rang um
  Rang und gibt danach jedem Rang sein Wort zurück, dessen Kürzen nichts gebracht hat.
- Hinweise stehen hinter dem Info-Knopf.

### Vokabular

Ist immer an. Jede Zeile zeigt Platzhalter und Wert, ein rotes × nimmt den
Platzhalter im ganzen Dokument zurück. Es lässt sich als Datei im Browser
herunterladen und wieder einlesen; der Dienst sieht diese Datei nie.

### 03 Promptzusammenführung

- Vorlagenmenü mit Filter, Speichern als eigene Vorlage. Das Menü liegt frei über der
  Seite, nie breiter als das Fenster, und folgt beim Rollen dem Knopf. Es geht zu,
  wenn der Knopf das Fenster verlässt oder sich die Breite ändert, nicht bei einer
  blossen Änderung der Höhe (Tastatur, Adressleiste). Mit der Maus steht der Cursor
  gleich im Filter, mit dem Finger nicht (NFA-056).
- «Übernahme in Prompt» zeigt einen leeren Kreis, dreht kurz, dann steht ein Haken.
  Der Balken leuchtet zweimal in der Farbe der Spalte auf, und daneben steht, dass
  der Text den Änderungen in 02 folgt: übernommen wird keine Kopie, sondern die
  Freigabe, den jeweils aktuellen maskierten Text mitzuschicken. Der Balken bricht nie
  um: lang, kurz oder knapp («aktuell»), je nach seiner eigenen Breite.
  Untereinander springt die Seite zu 03. Mit der Maus steht der Cursor danach im
  Prompt, ohne dass die Seite dafür rollt; mit dem Finger bleibt er weg (NFA-056).
- Der Sendeknopf kopiert Prompt und maskierten Text und öffnet den Dienst. Der
  Text wird nicht gesendet, er liegt in der Zwischenablage.
- Dienste stehen alphabetisch: ChatGPT, Claude, Copilot, Gemini, Mistral. Eigene
  Dienste kommen in den Einstellungen dazu, höchstens 20.
- Unter macOS und Windows öffnet der Klick einen echten Verweis im selben Zug, weil
  `window.open` dort die Nutzergeste verliert. Im Fenster geht er in den
  Standardbrowser.

### 04 Antwort und 05 Finaler Text

- Einpflegen zeigt, was geschieht: Erst leuchtet das Vokabular auf, dann der
  finale Text.
- Bleiben Platzhalter stehen, meldet 05 das. Der Hinweis lässt sich schliessen und
  kommt beim nächsten Einpflegen wieder, wenn erneut etwas übrig bleibt.

## Dialoge

| Dialog | Inhalt |
|---|---|
| Einstellungen | Suche, dann Darstellung, Schriftart, Allgemein (nur Fenster), Server (nur Fenster), Dienste, Klartext-Tags, Eigene Regeln. Fuss mit Abbrechen und «Speichern & schliessen» |
| Hilfe, Impressum | Aus `seiten.js`, ohne Nachladen. Die Hilfe (seit 3.0.0 neu gegliedert) beginnt mit einem Inhaltsverzeichnis (`["inhalt"]`, je Überschrift ein Knopf, der hinrollt) und erklärt in zehn nummerierten Abschnitten unter anderem je Format, was mit der Datei passiert, «Mit Tags oder geschwärzt» (zwei Karten mit Muster, `["zwei", …]`) und die Platzhalter nach Gruppen. Tabellen im Rahmen, Schritte 01 bis 05 als grüne Marke, Platzhalter im Text als Marke, der Satz «selbst nachsehen» als gelber Merkkasten (`["merke", …]`). Seit 3.1.0 steht in Abschnitt 01 die bewegte Systemskizze (`["skizze"]`, hell und dunkel je Sprache aus `tools/systemskizze.py`) mit einem Knopf zum Anhalten (`T-APP-26`); wer im System weniger Bewegung wünscht, sieht das fertige Bild. Jede Blockart muss der Zeichner kennen (`test_oberflaeche.js` Punkt 62) |
| Willkommen | Sieben Seiten und Schluss (beim ersten Start vier), Punkte, Zurück, Weiter, Sprachwahl, «Nicht mehr anzeigen» |
| Bedienung | Seit 2.5. Drei Seiten mit kleiner Szene: Maske setzen, Typ ändern oder Maske entfernen, dasselbe im Vokabular; untereinander eine vierte: die Reiter «Text» und «Vokabular» mit einem Satz aus fünf verschiedenen Tags (seit 3.0.0-test.27), seit test.33 aus den Klassen der echten Karte mit Kopf, Fuss und «In Prompt». Steht wie Willkommen knapp über der Mitte (seit test.28). Gebaut aus denselben Bausteinen wie Tagmenü und Vokabular; Zeiger und Menü stehen an der gemessenen Stelle. Erscheint eine Sekunde nach dem ersten Maskieren, bis «Nicht mehr anzeigen» gesetzt ist. Die Szene ist mindestens 18rem hoch, damit das Menü auch auf dem Handy ganz hineinpasst |
| Frage | Eigener Dialog, nie `window.confirm` |

Regeln für alle Dialoge:

- Sie schliessen nur, wenn man auf dem Hintergrund drückt **und** dort loslässt.
  Text markieren über den Rand hinaus schliesst nichts.
- Escape und ein Klick daneben brechen ab. Abbrechen nimmt Dienste, Adresse, Farben
  und Schrift zurück.
- Ein Fehler beim Speichern steht beim Abschnitt, zu dem er gehört. Der Dialog
  rollt hin, das Feld ist rot umrandet.
- Eine leere Dienstzeile fällt still weg. Ohne jeden Dienst wird nicht gespeichert.

### Einstellungen im Einzelnen

| Abschnitt | Felder |
|---|---|
| Darstellung | Farben: Automatisch, Hell, Dunkel |
| Schriftart | Familie (IBM Plex, Serifen, Feste Breite), Grösse 70 bis 140 %, Vorschau |
| Allgemein | Beim Schliessen in den Tray statt beenden, schmales Fenster immer im Vordergrund |
| Server | Adresse und Port, Prüfknopf |
| Dienste | Name und Adresse je Zeile, Vorgaben wiederherstellen |
| Klartext-Tags | Tags, die erkannt, aber nicht ersetzt werden |
| Eigene Regeln | YAML mit Prüfung und Speichern; darunter in einer Zeile der Schalter «Eigene Regeln anwenden» und «Regeln speichern». Ausgeschaltet sind Feld und Knopf gesperrt, der Text bleibt; der Schalter speichert sofort (seit 3.0.0). Ohne Regeldatei stehen zwei Beispiele im Feld. Darunter eine aufklappbare Anleitung zu den Feldern (type, labels, value_form mit jeder Form, min/max, placeholder, words) in vier Sprachen; T-USER-RULES-12 verlangt jede Wertform darin |

## Burgermenü

In dieser Reihenfolge: Willkommen, Bedienung, Hilfe, Fehler melden, Kontakt, maschera.ch,
Herunterladen, Versionshinweise, Nach Updates suchen, Quellcode auf GitHub, Impressum, Im Browser öffnen. Die Liste steht in
`app/static/adressen.json`. Hilfe, Impressum, Willkommen, Bedienung, Fehler melden und Versionshinweise liegen im Paket.

**Fehler melden** (seit 2.7.0) öffnet einen Dialog statt GitHub: was in eine Meldung gehört,
die Warnung, nie echte Personendaten einzufügen, und die Systeminfo (Fassung, Paketart,
Betriebssystem mit Prozessorart, Python, Modellname, Labelvertrag, seit 4.0.0 Grafikkarte oder Prozessor
samt Grund, Sprache der Oberfläche, aus
`GET /api/zustand`; kein Text, kein Pfad, kein Rechnername). «Kopieren und GitHub öffnen»
kopiert sie und öffnet die Vorlage `.github/ISSUE_TEMPLATE/fehler.yml`; die Systeminfo geht nicht
in der Adresse mit, nichts verlässt den Rechner vor dem Absenden. Darunter der private Weg für
Sicherheitslücken und «Kontakt» für Meldungen ohne GitHub-Konto. Auf der Testumgebung öffnet sich
stattdessen das eigene Formular ([07](07_api.md)); es passt seit 3.5.0 auf einem Handy mit 432 mal
760 Punkten ohne Rollen auf den Schirm (T-BROWSER-13).

**Tastatur** (seit 2.6.0): In einem offenen Dialog läuft Tab im Kreis und nicht in die Seite
dahinter. Wer mit Tab geht, sieht in den randlosen Textfeldern einen Rahmen; ein Mausklick
nimmt ihn wieder weg, dort bleibt es beim Schreibstrich. Prüfung: T-OBERFLAECHE-99.

**Versionshinweise** (seit 2.5) zeigen je Fassung einen Titel mit Nummer und Datum,
darunter die Punkte, neueste zuerst. Der Text ist derselbe wie bei den Releases auf
GitHub (Englisch und Deutsch), dazu Französisch und Italienisch nur für die App. Er reist
in `app/static/versionshinweise.json` mit dem Paket; die App holt nichts von aussen.
Release-Beiwerk (Downloads, Lizenz, Prüfsummen, Meldeweg) fällt weg. Gelesen wird eine
kleine Markdown-Teilmenge (Zwischentitel, Aufzählung, fett, schräg, Code), gebaut mit
`textContent`. Geführt wird die Datei von `tools/versionshinweise.py`, und
`tools/ausliefern.fish` hält an, wenn die Fassung darin in einer Sprache fehlt.
Seit 3.0.0 bringt jede Teststufe `X.Y.Z-test.N` den Entwurf für `X.Y.Z` mit
(`--entwurf`): oben, ohne Datum, mit der Marke «Entwurf, noch nicht veröffentlicht». So
lässt er sich in der App lesen und korrigieren, bevor er auf GitHub geht. Ein Release trägt
keinen Entwurf mehr; `ausliefern.fish` hält sonst an (`T-OBERFLAECHE-96`).

## Tastatur

- **Tab** folgt dem Arbeitsweg `ARBEITSWEG` in `app/static/js/tastenweg.js`, in der Folge, in
  der man die Seite sieht (seit 3.0.0-test.61): `knopf-neu-oben`, die Schritte `ansicht-maske`
  und `ansicht-ki`, dann `orig`, `knopf-maskieren`, gestapelt die Reiter `reiter-text` und `reiter-vok`,
  `maskiert` oder im Bearbeiten `maskiert-feld`, `knopf-uebernahme` `knopf-vorlagen`, `prompt`, `knopf-senden`, `antwort04`,
  `knopf-einpflegen04`, `final`, gestapelt `knopf-neu-unten` links davor, `knopf-final-kopieren`,
  dann `knopf-neu`. Die Hauptknöpfe in den Leisten unter den Karten haben den Rang ihrer Karte
  (`LEISTENRANG`).
- Ein Element zählt nur, wenn es nicht deaktiviert, nicht verborgen, ohne negativen
  `tabIndex` und sichtbar ist. Geprüft wird bei jedem Tab neu, ein eben deaktiviertes
  Element fällt also einfach heraus.
- **Shift-Tab** geht denselben Weg zurück.
- **Von einem Nebenknopf aus** (etwa nach einem Klick) geht es dort weiter, wo er in
  seiner Kachel steht. Der Rang der Kachel ist 01=1, 02 und Vokabular=2, 03=3, 04=4,
  05=5, `knopf-neu` unter 01 = 6, darin zählt die Stellung im Quelltext.
- **Am Ende** springt Tab in die Fusszeile oder, wenn dort nichts bedienbar ist, zum
  ersten Element der Kopfzeile. Shift-Tab am Anfang springt zum letzten Element der
  Kopfzeile. Vom letzten Element der Kopfzeile führt Tab auf den Anfang des Wegs, vom
  ersten der Fusszeile führt Shift-Tab auf sein Ende.
- In einem offenen Vorlagen- oder Dienstmenü gilt der normale Weg des Menüs. Mit Strg,
  Alt oder Meta bleibt Tab unberührt.
- **Pfeil links und rechts** erreichen die übrigen Knöpfe, Suchfelder und die Ablage
  einer Kachel, sobald ein Knopf oder die Ablage den Fokus hat. Die Gruppe läuft im
  Kreis in Quelltextfolge. 02 und das Vokabular sind eine Gruppe. In einem Suchfeld
  bewegen die Pfeile die Einfügemarke und springen erst am Textrand weiter, in
  Textfeldern gar nicht. Einstieg ist deshalb der Hauptknopf der Kachel.
- **Escape** schliesst Menüs, Dialoge und die vergrösserte Kachel.
- **Pfeile im Willkommen** blättern.
- **Ctrl+Enter** (Mac: Cmd+Enter) im Originaltext maskiert, in der Antwort setzt es die echten
  Werte ein (seit 3.1.0, `T-BROWSER-10`).
- **Rückgängig** steht unter dem maskierten Text, sobald eine Maske entfernt wurde, und holt sie
  zurück, solange seither nichts am Text geschah. Im Vokabular steht es dort, wo dieses den Text
  verdeckt (Handy, vergrössert); inzwischen geänderte Werte bleiben (`T-OBERFLAECHE-143`,
  `T-BROWSER-12`).
- **F5 und Strg-R** fragen im eigenen Dialog nach, solange ein Wörterbuch besteht.

Die Fokusfolge prüft `T-OBERFLAECHE-94` mit einer Attrappe, die den Fokus mitschreibt.

## Tooltips

Ein `title` wird nicht vom Browser angezeigt, sondern von einem eigenen Tooltip über
dem Element (seit 2.5): Der Browser setzt seinen unter den Mauszeiger, und der Zeiger
deckte ihn zu. Beim Hineinfahren wandert der `title` nach `data-titel` und kommt beim
Hinausfahren zurück. Fehlt oben der Platz, steht der Tooltip darunter. Nur mit Maus,
nach 450 ms; Klick, Taste und Rollen schliessen ihn.

Ein Knopf mit Zeichen und Wort bekommt sein Wort nur dann als Tooltip (und als
`aria-label`), wenn das Wort nicht zu sehen ist: gekürzt (`.kurz`), per
Behälterabfrage ausgeblendet oder durch einen kurzen Text ersetzt. Steht das Wort da,
kein Tooltip (seit 3.0.0-test.26, Entscheid 16.12.2026, `T-OBERFLAECHE-45`).
`fussEinpassen` setzt die Tooltips nach jedem Kürzen neu.

Jedes Hauptfeld (01, 02 als Kasten und als Feld, Prompt, 04, 05) trägt den Titel seines
Bereichs als Namen für Bildschirmleser (`aria-labelledby`), das Suchfeld der Vorlagen
ein übersetztes `aria-label` (seit 3.1.0, Gegenprüfung Gemini 20.12.2026, G34,
`T-OBERFLAECHE-55`).

## Ansichten nach Breite

| Ansicht | Bedingung |
|---|---|
| Nebeneinander | ab 81.25em Breite und 44em Höhe: Maskieren zwei Spalten (01, Kasten 02 und Vokabular), KI drei (03, 04, 05) |
| Gestapelt | darunter, je Ansicht eine Spalte |
| Schmal | unter 40em, Knöpfe im Fuss wachsen |
| Seitenleiste | Fenstermodus `widget`: schmal, einspaltig, immer im Vordergrund, Breite 410 px (378 Inhalt, 32 Rahmen) |

## Betriebsarten

| | Eigenes Fenster | Browser | Server |
|---|---|---|---|
| Plakette | 100% lokal | 100% lokal | Speichert nichts |
| Einstellungen Allgemein, Server | ja | nein | nein |
| Tray und Seitenleiste | ja | nein | nein |
| Marken | Einstellungen | `localStorage` | `localStorage` |
| Update-Suche | über den Dienst | über den Dienst | meldet den Weg zur Download-Seite |

### Vorgaben der IT (seit 2.9.0)

Gibt die IT zentrale Vorgaben vor (`specs/07_api.md`, «Zentrale Vorgaben der IT»), liest die
Oberfläche sie aus `/api/zustand` (`vorgaben`) und zeigt sie, statt nachher eine Absage zu
bringen:

| Vorgabe | Oberfläche |
|---|---|
| `update_suche: false` | «Nach Updates suchen» fehlt im Burgermenü |
| `pflicht_tags` | der Tag steht in «Im Klartext lassen» gesperrt da, mit dem Tooltip «Von der IT vorgegeben: wird immer maskiert»; «Entfernen» im Tag-Menü und in der Vokabularliste ist für ihn gesperrt, mit demselben Tooltip |
| `dienste` | Name, Adresse und Entfernen sind gesperrt, ebenso «Hinzufügen» und «Vorgaben wiederherstellen»; darüber steht «Von der IT vorgegeben» |
| `hinweis`, `hinweis_link` | eine ruhige Zeile mit Zeichen über dem Warnbereich in Bereich 01, der Satz in der gewählten Sprache, sonst englisch, sonst deutsch, sonst die erste vorhandene, dazu «Mehr dazu» als Verweis in einem neuen Fenster |
| `regeln.yaml` | seit 3.0.0 in den Einstellungen über dem Feld «Eigene Regeln»: «Von der IT vorgegeben, gelten immer, auch wenn Sie eigene Regeln abschalten:» mit Bezeichnung und Platzhalter je Regel (aus `zentral` von `GET /api/regeln`, auch wenn die eigene Datei scheitert); ohne zentrale Regeln verborgen. Eine eigene Regel, die mit einer zentralen kollidiert, wird mit Kennung bzw. Platzhalter abgewiesen. Prüfung: T-OBERFLAECHE-102 |

Prüfung: T-OBERFLAECHE-101.

## Zustände

- Ohne Modell: Warnung, Hauptknöpfe entsprechend gekennzeichnet.
- Startbild, bis `/api/zustand` antwortet.
- Leerer Befund: Fehler mit Begründung, nie «nichts gefunden».
- «Neu» und «Beispiel» setzen auch Rubriken, Suchwörter, Filter, vergrösserte Kachel
  und aufgeklappte Teile zurück.
- `prefers-reduced-motion` schaltet Bewegung ab.
