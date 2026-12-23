"""Die Systemskizze als animierte SVG bauen, je Sprache eine helle und eine dunkle.

    python3 tools/systemskizze.py                 nach app/static/skizze/ (Hilfe, Abschnitt 01)
    python3 tools/systemskizze.py --seite         dazu site/bilder/<sprache>/skizze.svg und
                                                  skizze-dunkel.svg fuer www.maschera.ch
    python3 tools/systemskizze.py --auto ORDNER   eine Datei je Sprache, die der
                                                  Einstellung des Geraets folgt

Alles ist reines CSS: als <img> laufen in einer SVG keine Skripte. Mit `#still`
an der Adresse steht das fertige Bild, so haelt der Knopf in der Hilfe an.

Anpassen:
    TEXTE    Beschriftungen je Sprache
    TEILE    die Plättchen: Farbe, welches Rad sie fängt, wo sie liegen
    ANTWORT  dieselben Plättchen in der Antwort der KI
    T        Länge eines Durchlaufs in Sekunden
Alle Zeitpunkte stehen in Prozent eines Durchlaufs.
"""
from __future__ import annotations

import argparse
import math
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
ZIEL = WURZEL / "app" / "static" / "skizze"
T = 26  # Sekunden je Durchlauf

TEXTE = {
    "de": {
        "titel": "So arbeitet MASCHERA",
        "geraet": "Ihr Gerät",
        "text": "Text",
        "maskiert": "maskiert",
        "raeder": ("Prüfsumme", "Muster", "Sprachmodell"),
        "presse": "Platzhalter",
        "wb": "Vokabular",
        "wb2": "nur im Arbeitsspeicher",
        "prompt": "Prompt",
        "antwort": "KI-Antwort",
        "final": "Finaler Text",
        "kizeichen": "KI",
        "ki": "KI-Dienst",
        "hin": ("Sie kopieren", "nur", "Platzhalter"),
        "hw": ("CPU rechnet", "RAM: Text und Vokabular", "GPU: aus", "Festplatte: nichts", "Protokoll: keins", "Internet: keins"),
        "aria": "Animierte Skizze: Personenangaben laufen aus einem Text durch drei Zahnräder (Prüfsumme, Muster, Sprachmodell) und werden zu Platzhaltern. Nur diese gehen als Prompt zum externen KI-Dienst. Seine Antwort kommt mit Platzhaltern zurück, läuft auf dem Gerät durch das Vokabular und wird zum finalen Text mit den echten Werten.",
    },
    "en": {
        "titel": "How MASCHERA works",
        "geraet": "Your device",
        "text": "Text",
        "maskiert": "masked",
        "raeder": ("Checksum", "Pattern", "Language model"),
        "presse": "Placeholder",
        "wb": "Vocabulary",
        "wb2": "in memory only",
        "prompt": "Prompt",
        "antwort": "AI answer",
        "final": "Final text",
        "kizeichen": "AI",
        "ki": "AI service",
        "hin": ("You copy", "placeholders", "only"),
        "hw": ("CPU works", "RAM: text and vocabulary", "GPU: off", "Disk: nothing", "Log: none", "Internet: none"),
        "aria": "Animated sketch: personal details run from a text through three gears (checksum, pattern, language model) and become placeholders. Only these go to the external AI service as a prompt. Its answer comes back with placeholders, runs through the vocabulary on the device and becomes the final text with the real values.",
    },
    "fr": {
        "titel": "Comment MASCHERA travaille",
        "geraet": "Votre appareil",
        "text": "Texte",
        "maskiert": "masqué",
        "raeder": ("Contrôle", "Motif", "Modèle d’IA"),
        "presse": "Marqueur",
        "wb": "Vocabulaire",
        "wb2": "en mémoire vive seulement",
        "prompt": "Prompt",
        "antwort": "Réponse de l’IA",
        "final": "Texte final",
        "kizeichen": "IA",
        "ki": "Service d’IA",
        "hin": ("Copie", "manuelle,", "marqueurs", "seuls"),
        "hw": ("CPU calcule", "RAM : texte et vocabulaire", "GPU : arrêté", "Disque : rien", "Journal : aucun", "Internet : aucun"),
        "aria": "Schéma animé : les données personnelles passent du texte par trois roues dentées (somme de contrôle, motif, modèle d’IA) et deviennent des marqueurs. Seuls ceux-ci vont au service d’IA externe comme prompt. Sa réponse revient avec les marqueurs, passe sur l’appareil par le vocabulaire et devient le texte final avec les vraies valeurs.",
    },
    "it": {
        "titel": "Come funziona MASCHERA",
        "geraet": "Questo dispositivo",
        "text": "Testo",
        "maskiert": "mascherato",
        "raeder": ("Controllo", "Schema", "Modello IA"),
        "presse": "Segnaposto",
        "wb": "Vocabolario",
        "wb2": "solo in memoria",
        "prompt": "Prompt",
        "antwort": "Risposta dell’IA",
        "final": "Testo finale",
        "kizeichen": "IA",
        "ki": "Servizio IA",
        "hin": ("Copia", "manuale,", "solo", "segnaposto"),
        "hw": ("CPU calcola", "RAM: testo e vocabolario", "GPU: spenta", "Disco: niente", "Registro: nessuno", "Internet: niente"),
        "aria": "Schema animato: i dati personali passano dal testo attraverso tre ingranaggi (cifra di controllo, schema, modello linguistico) e diventano segnaposto. Solo questi vanno al servizio IA esterno come prompt. La risposta torna con i segnaposto, passa sul dispositivo dal vocabolario e diventa il testo finale con i valori veri.",
    },
}

# Farben wie die Gruppen in der App (hell, dunkel)
FARBE = {
    "person": ("oklch(0.62 0.14 300)", "oklch(0.75 0.12 300)"),
    "amtlich": ("oklch(0.6 0.15 25)", "oklch(0.74 0.13 25)"),
    "kontakt": ("oklch(0.6 0.13 250)", "oklch(0.74 0.11 250)"),
    "adresse": ("oklch(0.62 0.11 195)", "oklch(0.76 0.1 195)"),
    "grau": ("oklch(0.8 0.008 85)", "oklch(0.45 0.008 85)"),
}

# Zahnräder: Mitte, Aussenradius, Zähne, Drehsinn
RAEDER = [
    ((300, 180), 40, 10, 1),
    ((353, 211), 28, 7, -1),
    ((411, 177), 46, 12, 1),
]
# Wo ein Plättchen am Rad hängen bleibt
HALT = [(300, 147), (353, 235), (411, 138)]

DOK = (50, 120)        # linke obere Ecke des Textes
MASK = (560, 120)      # der maskierte Text
ANTW = (560, 356)      # die Antwort der KI, zurück auf dem Gerät
FINAL = (50, 356)      # der finale Text
BUND = (358, 420)      # Mitte des Schlüsselbunds (Vokabular)
KI = (800, 92, 240, 420)       # KI-Dienst: links, oben, Breite, Höhe
KI_PROMPT = (889, 132, 0.62)   # der Prompt beim KI-Dienst: Lage, Verkleinerung
KI_RAD = (920, 292)
KI_ANTW = (889, 372, 0.62)
TRICHTER = (215, 140)
PRESSE = (492, 186)

# Plättchen: Gruppe, Rad (None = gewöhnliches Wort), Lage im Text (dx, dy)
TEILE = [
    ("person", 2, (12, 30)),
    ("grau", None, (50, 30)),
    ("amtlich", 0, (12, 55)),
    ("kontakt", 1, (12, 80)),
    ("grau", None, (50, 80)),
    ("adresse", 2, (12, 105)),
]
# Die Antwort: dieselben Angaben an anderer Stelle, dazu eigene Wörter der KI
ANTWORT = [
    ("grau", (12, 30)),
    ("person", (50, 30)),
    ("adresse", (12, 55)),
    ("grau", (12, 80)),
    ("amtlich", (50, 80)),
    ("kontakt", (12, 105)),
]
B, H = 32, 11  # Grösse eines Plättchens


def zahnrad(cx: float, cy: float, r: float, n: int) -> str:
    """Pfad eines Zahnrads mit n trapezförmigen Zähnen."""
    innen = r - 7
    punkte = []
    for i in range(n):
        a = 2 * math.pi * i / n
        s = 2 * math.pi / n
        for winkel, rad in ((a, innen), (a + s * 0.15, r), (a + s * 0.45, r),
                            (a + s * 0.6, innen)):
            punkte.append(f"{cx + rad * math.cos(winkel):.1f},"
                          f"{cy + rad * math.sin(winkel):.1f}")
    return "M" + " L".join(punkte) + " Z"


def kf(name: str, schritte: list[tuple[float, str]]) -> str:
    """@keyframes aus (Prozent, Deklarationen)."""
    zeilen = "".join(f"{p:g}%{{{d}}}" for p, d in schritte)
    return f"@keyframes {name}{{{zeilen}}}"


def bewegung(x: float, y: float) -> str:
    return f"transform:translate({x:.1f}px,{y:.1f}px)"


def ort(x: float, y: float, k: float = 1) -> str:
    return f"transform:translate({x:.1f}px,{y:.1f}px) scale({k:g})"


def bauen(sprache: str, art: str = "auto") -> str:
    """`art`: "hell", "dunkel" oder "auto" (folgt dem Geraet)."""
    t = TEXTE[sprache]
    css: list[str] = []
    teile: list[str] = []
    schluessel: list[str] = []

    def lauf(name: str, schritte: list[tuple[float, str]], art: str = "linear") -> None:
        """Animation der Klasse `name`. Ohne Bewegung gilt der Stand bei 95 %:
        ein fertiges Bild statt eines leeren."""
        ende = [d for p, d in schritte if p <= 95][-1]
        css.append(kf(name, schritte) + f".{name}{{{ende};animation:{name} {T}s {art} infinite}}")

    def sichtbar(name: str, von: float, bis: float, dauer: float = 1) -> None:
        lauf(name, [(0, "opacity:0"), (von, "opacity:0"), (von + dauer, "opacity:1"),
                    (bis, "opacity:1"), (bis + dauer, "opacity:0"), (100, "opacity:0")])

    def chip(gruppe: str) -> str:
        return (f'<rect class="ph s-{gruppe}" width="{B}" height="{H}" rx="3"/>'
                f'<text class="klammer t-{gruppe}" x="{B / 2}" y="8.5">[ ]</text>')

    # 1. Aus dem Text durch die Zahnräder in den maskierten Text (0 bis 32 %)
    stempel: list[float] = []
    for k, (gruppe, rad, (dx, dy)) in enumerate(TEILE):
        s = 1 + k * 3.5
        x0, y0 = DOK[0] + dx, DOK[1] + dy
        x9, y9 = MASK[0] + dx, MASK[1] + dy
        tx = TRICHTER[0] - B / 2
        weg = [(0, x0, y0), (s, x0, y0), (s + 2.2, tx, TRICHTER[1]),
               (s + 4, tx, TRICHTER[1] + 55)]
        if rad is None:
            weg += [(s + 5, 170, 262), (s + 6, 190, 284), (s + 10.8, 500, 284)]
        else:
            hx, hy = HALT[rad]
            weg += [(s + 6.2, hx - B / 2, hy - H / 2), (s + 8.4, hx - B / 2, hy - H / 2),
                    (s + 10.8, PRESSE[0] - B / 2, PRESSE[1] - H / 2)]
        weg += [(s + 13.2, x9, y9), (95, x9, y9)]
        lauf(f"w{k}", [(p, bewegung(x, y) + ";opacity:1") for p, x, y in weg]
             + [(97, bewegung(x9, y9) + ";opacity:0"), (98, bewegung(x0, y0) + ";opacity:0"),
                (100, bewegung(x0, y0) + ";opacity:1")])
        if rad is None:
            teile.append(f'<g class="w{k}"><rect class="c-{gruppe}" width="{B}" '
                         f'height="{H}" rx="3"/></g>')
            continue
        um = s + 10.8
        stempel.append(um)
        lauf(f"f{k}", [(0, "opacity:1"), (um, "opacity:1"), (um + .5, "opacity:0"),
                       (97, "opacity:0"), (98, "opacity:1"), (100, "opacity:1")])
        lauf(f"b{k}", [(0, "opacity:0"), (um, "opacity:0"), (um + .5, "opacity:1"),
                       (97, "opacity:1"), (98, "opacity:0"), (100, "opacity:0")])
        teile.append(
            f'<g class="w{k}"><rect class="c-{gruppe} f{k}" width="{B}" height="{H}" rx="3"/>'
            f'<g class="b{k}">{chip(gruppe)}</g></g>')
        # Der Schlüssel fällt von der Presse an den Bund
        winkel = math.radians(210 + len(schluessel) * 40)
        kx, ky = BUND[0] + 34 * math.cos(winkel), BUND[1] + 34 * math.sin(winkel)
        lauf(f"k{k}", [(0, bewegung(PRESSE[0], 178) + ";opacity:0"),
                       (um, bewegung(PRESSE[0], 178) + ";opacity:0"),
                       (um + .5, bewegung(PRESSE[0], 178) + ";opacity:1"),
                       (um + 4, bewegung(kx, ky) + ";opacity:1"),
                       (95, bewegung(kx, ky) + ";opacity:1"),
                       (97, bewegung(kx, ky) + ";opacity:0"), (100, bewegung(kx, ky) + ";opacity:0")])
        schluessel.append(f'<g class="k{k}"><circle class="s-{gruppe} ph" r="6.5"/>'
                          f'<circle class="c-{gruppe}" r="2.8"/></g>')

    # 2. Die Kopie geht als Prompt zur KI, durch deren Zahnrad, und kommt als
    #    Antwort auf das Gerät zurück (34 bis 68 %)
    im_rad = ort(KI_RAD[0] - 4, KI_RAD[1] - 5, 0.08)
    lauf("prompt", [(0, ort(*MASK) + ";opacity:0"), (34, ort(*MASK) + ";opacity:0"),
                    (35, ort(*MASK) + ";opacity:1"), (42, ort(*KI_PROMPT) + ";opacity:1"),
                    (46, ort(*KI_PROMPT) + ";opacity:1"), (49, im_rad + ";opacity:1"),
                    (49.5, im_rad + ";opacity:0"), (100, im_rad + ";opacity:0")], "ease-in-out")
    lauf("antwort", [(0, im_rad + ";opacity:0"), (54, im_rad + ";opacity:0"),
                     (54.5, im_rad + ";opacity:1"), (57.5, ort(*KI_ANTW) + ";opacity:1"),
                     (61, ort(*KI_ANTW) + ";opacity:1"), (68, ort(*ANTW) + ";opacity:1"),
                     (95, ort(*ANTW) + ";opacity:1"), (97, ort(*ANTW) + ";opacity:0"),
                     (100, im_rad + ";opacity:0")], "ease-in-out")
    sichtbar("kilicht", 47, 55)
    # Die Plättchen der Antwort verlassen das Blatt einzeln: ab hier zeichnet sie Teil 3
    lauf("fest", [(0, "opacity:1"), (69, "opacity:1"), (69.01, "opacity:0"),
                  (99, "opacity:0"), (100, "opacity:1")])

    # 3. Aus der Antwort durch das Vokabular in den finalen Text (69 bis 92 %)
    zurueck: list[str] = []
    for k, (gruppe, (dx, dy)) in enumerate(ANTWORT):
        s = 71 + k * 2.2
        x0, y0 = ANTW[0] + dx, ANTW[1] + dy
        x9, y9 = FINAL[0] + dx, FINAL[1] + dy
        mx, my = BUND[0] - B / 2, BUND[1] - H / 2
        lauf(f"z{k}", [(0, bewegung(x0, y0) + ";opacity:0"), (69, bewegung(x0, y0) + ";opacity:0"),
                       (69.01, bewegung(x0, y0) + ";opacity:1"), (s, bewegung(x0, y0) + ";opacity:1"),
                       (s + 4, bewegung(mx, my) + ";opacity:1"),
                       (s + 5.5, bewegung(mx, my) + ";opacity:1"),
                       (s + 9.5, bewegung(x9, y9) + ";opacity:1"), (95, bewegung(x9, y9) + ";opacity:1"),
                       (97, bewegung(x9, y9) + ";opacity:0"), (100, bewegung(x0, y0) + ";opacity:0")])
        if gruppe == "grau":
            zurueck.append(f'<g class="z{k}"><rect class="c-grau" width="{B}" height="{H}" rx="3"/></g>')
            continue
        sichtbar(f"e{k}", s + 4.4, 97, .5)
        zurueck.append(f'<g class="z{k}">{chip(gruppe)}<rect class="c-{gruppe} e{k}" '
                       f'x="-1" y="-1" width="{B + 2}" height="{H + 2}" rx="3"/></g>')
    sichtbar("bundlicht", 74, 90)

    presse = [(0.0, bewegung(0, 0))]
    for um in stempel:
        presse += [(um - .7, bewegung(0, 0)), (um, bewegung(0, 10)), (um + .7, bewegung(0, 0))]
    lauf("stempel", [*presse, (100, bewegung(0, 0))])
    lauf("cpu-an", [(0, "opacity:1")] + [
        (p, f"opacity:{1 if (p // 2) % 2 else 0.4}") for p in range(4, 29, 2)]
        + [(30, "opacity:1"), (74, "opacity:1"), (77, "opacity:.4"), (80, "opacity:1"),
           (83, "opacity:.4"), (86, "opacity:1"), (100, "opacity:1")])

    # Zahnräder
    raeder = []
    for i, ((cx, cy), r, n, sinn) in enumerate([*RAEDER, (KI_RAD, 44, 11, 1)]):
        # Jedes Rad dreht nur, solange es gebraucht wird: die drei von MASCHERA,
        # während Plättchen durchlaufen, das der KI vom Prompt bis zur Antwort.
        # Gezählt in ganzen Zähnen: so greifen die Räder ineinander, und das
        # Bild am Ende gleicht dem am Anfang.
        von, bis, zaehne = (46, 55, 4) if i == 3 else (4.5, 28, 10)
        grad = sinn * 360 / n
        raeder.append(
            f'<g{' class="extern"' if i == 3 else ""}><g class="rad r{i}"><path class="zahnrad" d="{zahnrad(cx, cy, r, n)}"/>'
            f'<circle class="nabe" cx="{cx}" cy="{cy}" r="{r * 0.32:.1f}"/></g></g>')
        rampe = zaehne / (bis - von - 1.5)  # Zähne je Prozent, An- und Auslauf je 1,5 %
        stand = [(0.0, 0.0), (von, 0.0), (von + 1.5, 0.75 * rampe),
                 (bis - 1.5, zaehne - 0.75 * rampe), (bis, zaehne), (100, zaehne)]
        kurve = ["linear", "ease-in", "linear", "ease-out", "linear", "linear"]
        lauf(f"r{i}", [(p, f"transform:rotate({z * grad:.2f}deg);animation-timing-function:{k}")
                       for (p, z), k in zip(stand, kurve, strict=True)])
        css.append(f".r{i}{{transform-box:fill-box;transform-origin:center}}")

    farben_hell = "".join(f".c-{g}{{fill:{h}}}.s-{g}{{stroke:{h}}}.t-{g}{{fill:{h}}}"
                          for g, (h, _d) in FARBE.items())
    farben_dunkel = "".join(f".c-{g}{{fill:{d}}}.s-{g}{{stroke:{d}}}.t-{g}{{fill:{d}}}"
                            for g, (_h, d) in FARBE.items())

    dunkel = "" if art == "hell" else f'''.grund{{fill:#1d1c1a}} .schrift,.klein,.gross{{fill:#e9e7e2}}
.rahmen{{fill:oklch(0.25 0.03 155);stroke:oklch(0.68 0.13 155)}} .rahmentext{{fill:oklch(0.78 0.1 155)}}
.blatt,.zahnrad,.trichter,.presse,.ph,.ki{{fill:#2a2926}} .nabe{{fill:#33312d}}
.blatt,.falz,.platz{{stroke:#6b675f}} .linie{{fill:#45423c}}
.zahnrad,.nabe,.trichter,.presse,.bund,.strich{{stroke:#a9a49a}} .stempel rect{{fill:#e9e7e2}}
.ki,.extern .zahnrad,.extern .nabe{{stroke:oklch(0.68 0.14 42)}} .kitext,.radtext{{fill:oklch(0.78 0.11 45)}}
.an{{stroke:oklch(0.74 0.14 155)}} .nie{{stroke:oklch(0.68 0.2 27)}} .kilicht{{fill:oklch(0.68 0.14 42)}} .bundlicht{{fill:oklch(0.68 0.13 155)}}
{farben_dunkel}'''
    if art == "auto":
        dunkel = f"@media (prefers-color-scheme:dark){{{{{dunkel}}}}}"

    def blatt(x: float, y: float, w: float = 100, h: float = 140) -> str:
        return (f'<path class="blatt" d="M{x},{y} h{w - 16} l16,16 v{h - 16} h{-w} Z"/>'
                f'<path class="falz" d="M{x + w - 16},{y} v16 h16"/>')

    def zeilen(x: float, y: float, dys: tuple[float, ...]) -> str:
        return "".join(f'<rect class="linie" x="{x}" y="{y + dy}" width="70" height="4" rx="2"/>'
                       for dy in dys)

    hw = t["hw"]
    # Beschriftungen auf einer Höhe: links bündig nach links, Mitte darunter, rechts nach rechts
    lage = [(314, 260, "end"), (RAEDER[1][0][0], 260, "middle"), (392, 260, "start")]
    beschriftung_raeder = "".join(
        f'<text class="klein" text-anchor="{a}" x="{x}" y="{y}">{t["raeder"][i]}</text>'
        for i, (x, y, a) in enumerate(lage))

    # Was nie im Einsatz ist, steht rot und durchgestrichen
    nie = '<path class="nie" d="M-11,-11 L11,11"/>'
    # Zwei Reihen, drei Spalten: links, was arbeitet (grün), daneben die vier roten
    hw_ort = [(64, 552), (64, 584), (318, 552), (520, 552), (520, 584), (318, 584)]
    hw_zeichen = [
        '<g class="cpu-an"><rect class="an" x="-7" y="-7" width="14" height="14" rx="2"/>'
        '<path class="an" d="M-4,-10v3M0,-10v3M4,-10v3M-4,7v3M0,7v3M4,7v3M-2.5,-2.5h5v5h-5Z"/></g>',
        '<rect class="an" x="-10" y="-6" width="20" height="9" rx="1.5"/>'
        '<path class="an" d="M-6,3v4M-2,3v4M2,3v4M6,3v4M-6,-3v3M0,-3v3M6,-3v3"/>',
        f'<rect class="nie" x="-9" y="-6" width="18" height="11" rx="2"/><circle class="nie" cx="3" cy="-.5" r="2.5"/>{nie}',
        f'<rect class="nie" x="-8" y="-7" width="16" height="14" rx="2"/><path class="nie" d="M-8,2h16"/>{nie}',
        f'<path class="nie" d="M-6,-8h8l4,4v12h-12Z"/>{nie}',
        f'<circle class="nie" r="8"/><path class="nie" d="M-8,0h16M0,-8c4,4 4,12 0,16M0,-8c-4,4 -4,12 0,16"/>{nie}',
    ]
    hardware = "".join(
        f'<g transform="translate({x},{y})">{z}<text class="klein" x="17" y="5">{h}</text></g>'
        for (x, y), z, h in zip(hw_ort, hw_zeichen, hw, strict=True))

    def inhalt(stuecke: list[tuple[str, tuple[int, int]]]) -> str:
        return "".join(f'<g transform="translate({dx},{dy})">' + (
            f'<rect class="c-grau" width="{B}" height="{H}" rx="3"/>' if g == "grau" else chip(g))
            + "</g>" for g, (dx, dy) in stuecke)

    def platz(x: float, y: float, k: float = 1) -> str:
        return f'<rect class="platz" x="{x}" y="{y}" width="{100 * k:g}" height="{140 * k:g}" rx="3"/>'

    def unter(x: float, y: float, *worte: str) -> str:
        return (f'<text class="klein mitte" x="{x}" y="{y}">'
                + "".join(f'<tspan x="{x}" dy="{17 if i else 0}">{w}</tspan>'
                          for i, w in enumerate(worte)) + "</text>")

    return f'''<svg id="still" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1064 632" role="img" aria-label="{t["aria"]}">
<title>{t["titel"]}</title>
<style>
svg{{font-family:"IBM Plex Sans",system-ui,-apple-system,"Segoe UI",sans-serif}}
.grund{{fill:#faf9f6}} .schrift,.klein,.gross{{fill:#3a3833}} .klein{{font-size:15px}} .eng{{font-size:13px}}
.gross{{font-size:17px;font-weight:600}} .mitte{{text-anchor:middle}}
.rahmen{{fill:oklch(0.97 0.02 155);stroke:oklch(0.55 0.12 155);stroke-width:2;stroke-dasharray:7 5}}
.rahmentext{{fill:oklch(0.42 0.08 155);font-size:14px;font-weight:600;letter-spacing:.04em}}
.blatt{{fill:#fff;stroke:#b9b5ad;stroke-width:1.2}} .falz{{fill:none;stroke:#b9b5ad;stroke-width:1.2}}
.linie{{fill:#e4e1da}} .zahnrad{{fill:#fff;stroke:#6f6b63;stroke-width:1.6}}
.nabe{{fill:#f1efea;stroke:#6f6b63;stroke-width:1.4}}
.trichter{{fill:#fff;stroke:#6f6b63;stroke-width:1.4}} .presse{{fill:#fff;stroke:#6f6b63;stroke-width:1.4}}
.stempel rect{{fill:#3a3833}} .ph{{fill:#fff;stroke-width:1.4;stroke-dasharray:3 2}}
.klammer{{font:500 8px "IBM Plex Mono",ui-monospace,monospace;text-anchor:middle}}
.bund{{fill:none;stroke:#6f6b63;stroke-width:2}} .pfeil{{fill:none;stroke:#8a857c;stroke-width:1.4;stroke-dasharray:5 4}}
.ki{{fill:#fff;stroke:oklch(0.5 0.14 42);stroke-width:1.6}} .kitext{{fill:oklch(0.48 0.13 45);font-size:16px;font-weight:600}}
.kilicht{{fill:oklch(0.5 0.14 42);fill-opacity:.16}} .extern .zahnrad,.extern .nabe{{stroke:oklch(0.5 0.14 42)}}
.radtext{{fill:oklch(0.48 0.13 45);font-size:14px;font-weight:700;text-anchor:middle}}
.bundlicht{{fill:oklch(0.55 0.12 155);fill-opacity:.2}} .platz{{fill:none;stroke:#b9b5ad;stroke-dasharray:3 4}}
.spitze{{fill:none;stroke:#8a857c;stroke-width:1.4}}
.strich{{fill:none;stroke:#6f6b63;stroke-width:1.4}} .an{{fill:none;stroke:oklch(0.52 0.13 155);stroke-width:1.7;stroke-linecap:round}}
.nie{{fill:none;stroke:oklch(0.55 0.2 27);stroke-width:1.7;stroke-linecap:round}}
{farben_hell}
{dunkel}
{"".join(css)}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
#still:target *{{animation:none!important}}
</style>
<rect class="grund" width="1064" height="632" rx="14"/>
<text class="gross" x="28" y="34">{t["titel"]}</text>

<rect class="rahmen" x="24" y="60" width="690" height="550" rx="16"/>
<text class="rahmentext" x="44" y="82">{t["geraet"].upper()}</text>

{blatt(*DOK)}{zeilen(DOK[0] + 12, DOK[1] + 14, (0, 110))}
<text class="klein mitte" x="{DOK[0] + 50}" y="{DOK[1] + 162}">{t["text"]}</text>

<path class="trichter" d="M{TRICHTER[0] - 26},{TRICHTER[1] - 6} h52 l-18,40 v16 h-16 v-16 Z"/>
{"".join(raeder[:3])}
{beschriftung_raeder}

<rect class="presse" x="470" y="140" width="44" height="18" rx="3"/>
<g class="stempel"><rect x="484" y="158" width="16" height="10" rx="2"/></g>
<text class="klein mitte" x="492" y="132">{t["presse"]}</text>

<circle class="bundlicht" cx="{BUND[0]}" cy="{BUND[1]}" r="50"/>
<circle class="bund" cx="{BUND[0]}" cy="{BUND[1]}" r="34"/>
{unter(BUND[0], BUND[1] + 68, t["wb"], t["wb2"])}

{blatt(*MASK)}{zeilen(MASK[0] + 12, MASK[1] + 14, (0, 110))}
{unter(MASK[0] + 50, MASK[1] + 162, t["maskiert"])}

<rect class="ki" x="{KI[0]}" y="{KI[1]}" width="{KI[2]}" height="{KI[3]}" rx="14"/>
<text class="kitext mitte" x="{KI[0] + KI[2] / 2}" y="{KI[1] + 24}">{t["ki"]}</text>
<circle class="kilicht" cx="{KI_RAD[0]}" cy="{KI_RAD[1]}" r="56"/>
{raeder[3]}<text class="radtext" x="{KI_RAD[0]}" y="{KI_RAD[1] + 4}">{t["kizeichen"]}</text>
{platz(*KI_PROMPT)}{platz(*KI_ANTW)}
<text class="klein" x="962" y="180">{t["prompt"]}</text>
{unter(920, 478, t["antwort"])}

<path class="pfeil" d="M668,176 H872"/><path class="spitze" d="M866,171 l7,5 l-7,5"/>
{unter(757, 164 - 17 * (len(t["hin"]) - 1), *t["hin"]).replace("klein", "eng schrift")}
<path class="pfeil" d="M880,424 H676"/><path class="spitze" d="M682,419 l-7,5 l7,5"/>
<path class="pfeil" d="M552,424 H414"/><path class="spitze" d="M420,419 l-7,5 l7,5"/>
<path class="pfeil" d="M302,424 H164"/><path class="spitze" d="M170,419 l-7,5 l7,5"/>

{platz(*ANTW)}
{unter(ANTW[0] + 50, ANTW[1] + 162, t["antwort"])}
{blatt(*FINAL)}{zeilen(FINAL[0] + 12, FINAL[1] + 14, (0, 110))}
{unter(FINAL[0] + 50, FINAL[1] + 162, t["final"])}

<g class="prompt">{blatt(0, 0)}{zeilen(12, 14, (0, 110))}{inhalt([(g, p) for g, _r, p in TEILE])}</g>
<g class="antwort">{blatt(0, 0)}{zeilen(12, 14, (0, 110))}<g class="fest">{inhalt(ANTWORT)}</g></g>

{"".join(schluessel)}
{"".join(teile)}
{"".join(zurueck)}

{hardware}
</svg>
'''


def dateien() -> dict[str, str]:
    """Name und Inhalt der Dateien fuer die App. `tests/test_app.py` vergleicht."""
    return {f"{s}-{art}.svg": bauen(s, art) for s in TEXTE for art in ("hell", "dunkel")}


def seitendateien() -> dict[str, str]:
    """Dasselbe fuer die Webseite, relativ zu `site/`. `tests/test_webseite.py` vergleicht."""
    return {f"bilder/{s}/skizze{'-dunkel' if art == 'dunkel' else ''}.svg": bauen(s, art)
            for s in TEXTE for art in ("hell", "dunkel")}


def schreiben(ziel: Path, inhalt: dict[str, str]) -> None:
    for name, svg in inhalt.items():
        (ziel / name).parent.mkdir(parents=True, exist_ok=True)
        (ziel / name).write_text(svg, encoding="utf-8", newline="\n")
        print(name)


def main() -> None:
    p = argparse.ArgumentParser(description="Systemskizze bauen")
    p.add_argument("--auto", type=Path, metavar="ORDNER")
    p.add_argument("--seite", action="store_true")
    a = p.parse_args()
    if a.auto:
        schreiben(a.auto, {f"ablauf-{s}.svg": bauen(s) for s in TEXTE})
        return
    schreiben(ZIEL, dateien())
    if a.seite:
        schreiben(WURZEL / "site", seitendateien())


if __name__ == "__main__":
    main()
