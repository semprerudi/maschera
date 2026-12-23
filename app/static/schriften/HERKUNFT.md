# Schriften

**IBM Plex Sans** und **IBM Plex Mono** fuer Oberflaeche und Texte (seit 2.0,
Entwurf des UX-Architekten). Copyright © 2017 IBM Corp., Reserved Font Name
«Plex» — <https://github.com/IBM/plex>. Plex Sans ist eine stufenlose Datei
(Gewicht 100–700), Plex Mono in 400 und 500. Die Dateien sind die
`latin`- und `latin-ext`-Teilmengen, wie Google Fonts sie ausliefert;
uebernommen aus dem Entwurf, nicht aus dem Netz geladen.

**Barlow Condensed** nur noch fuer die Wortmarke MAS**CH**ERA, gestaltet von
Jeremy Tribby. Copyright 2017 The Barlow Project Authors —
<https://github.com/jpt/barlow>. Barlow (die Textschrift bis 1.1) ist
entfernt.

Lizenz aller drei: **SIL Open Font License 1.1**, vollstaendiger Text in
`OFL.txt`.

## Fassungen und Prüfsummen

Die Fassung steht in der Schrift selbst (Namenstabelle, Eintrag 5). `tests/test_app.py`
vergleicht die Summen.

| Datei | Fassung | SHA-256 |
|---|---|---|
| `BarlowCondensed-400-latin-ext.woff2` | 1.408 | `1eb62753e2922d13801bed22f0a35af396035da04958d4d7fcead522fbaae4ea` |
| `BarlowCondensed-400-latin.woff2` | 1.408 | `7fff1bb22e5773f0d1a55d3093068b6dac4539e8bb3ac23fb9f0a729df2c7bb4` |
| `BarlowCondensed-600-latin-ext.woff2` | 1.408 | `aef7edf54f79a5329fbca9c065b56dcec3852c680d58cf89a9ef2db6940ca4b3` |
| `BarlowCondensed-600-latin.woff2` | 1.408 | `215a93c696f442034a46fbb382958f753fda60e30490683aeea6b235fcbb2b66` |
| `IBMPlexMono-400-latin-ext.woff2` | 2.3 | `6bc0f226a5b7884a8170e3f62c63d7675609d4631bdc5931b5cdab81821f00eb` |
| `IBMPlexMono-400-latin.woff2` | 2.3 | `08949f728dc52d528e69b1667d15c89a5686a4ee9a296ff90983985f99c380f7` |
| `IBMPlexMono-500-latin-ext.woff2` | 2.3 | `6bb06407c97584b0867a959e05e8874693bfeb8c317de190811c51598f2d99ea` |
| `IBMPlexMono-500-latin.woff2` | 2.3 | `01d285447409c8a588692162439a038b8cbd7871309ee20267b0d2d91c6e8e22` |
| `IBMPlexSans-latin-ext.woff2` | 3.201 | `d160e20920ae4d6556518d352d3af27a74e9b0de3d8fe17b1c1044fc75aa2f81` |
| `IBMPlexSans-latin.woff2` | 3.201 | `e2291e842cf5af167122a22881a740c7f2dda7716f1e8cd76680264f4a859470` |

## Warum sie hier liegen und nicht geladen werden

Ein Werkzeug, das damit wirbt, dass der Text das Gerät nicht verlässt, darf
beim Öffnen keine Verbindung nach aussen aufbauen. Schon der Abruf einer
Schrift von einem fremden Server verrät, dass und wann jemand MASCHERA
benutzt — ohne dass ein Zeichen des Dokuments übertragen würde.

`tests/test_app.py` prüft jede ausgelieferte Datei darauf.

## Welche Teilmengen und warum

Zehn Dateien, je in den Teilmengen `latin` und `latin-ext`: Plex Sans
(stufenlos), Plex Mono 400 und 500, Barlow Condensed 400 und 600.
Zusammen rund 200 KB.

⚠️ **Vietnamesisch fehlt absichtlich.** Seit dem 11.11.2024 gilt in den
Schweizer Personenregistern ein einheitlicher Zeichensatz: **ISO 8859-1 +
Latin Extended-A** (Bundesratsentscheid vom 12.5.2021, seit dem 11.11.2024
in Kraft). Was in einem Schweizer Namen stehen kann, ist damit amtlich
festgelegt: `U+0020–U+00FF` und `U+0100–U+017F`. Die beiden gewählten
Teilmengen decken genau das ab. Vietnamesisch liegt ausserhalb und hätte
37 KB für nichts gekostet.

## Abdeckung des amtlichen Zeichensatzes

Gemessen am 18.10.2026: IBM Plex Sans und Plex Mono decken **alle 319**
druckbaren Zeichen ab. Barlow Condensed 310 von 319 — das betrifft nur die
Wortmarke, keinen Personennamen. Die Luecken stehen je Schrift in
`tests/test_schriften.py`; die Pruefung schlaegt an, sobald sich etwas
aendert.
