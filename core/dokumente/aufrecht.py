"""Eine gescannte Seite fuer die Texterkennung vorbereiten.

Tesseract liest nur Zeilen, die waagrecht und richtig herum stehen, und trennt
Schrift und Grund mit einer Schwelle fuer die ganze Seite. Quer eingelegte
Blaetter, Seiten auf dem Kopf und Handyfotos mit Schatten ergaben deshalb
Zeichensalat, und kein Wert wurde erkannt.

Hier steht nur, was am Bild gerechnet wird; gelesen wird in `ocr.py`. Das
Original bleibt, wie es ist: gedreht und geglaettet wird eine Kopie, und die
Lage der Zeichen rechnet `ocr.py` auf die Seite zurueck.
"""
from __future__ import annotations

import math
import re
import unicodedata
from functools import cache
from typing import Any

from packs import load_pack

# Aufloesung, mit der die Lage der Zeilen gemessen wird.
MESS_DPI = 100
# Schieflage in Grad: gesucht bis zur ersten Zahl, gedreht ab der zweiten.
_SCHIEF_BIS = 10.0
_SCHIEF_AB = 0.3
# Kachel in Bildpunkten, in der der Grund gemessen wird (gut 5 mm bei 300 dpi):
# groesser als ein Buchstabe, kleiner als ein Schattenverlauf.
_KACHEL = 64
# Dunkler als das gilt ein Grund als gewollt dunkel (weisse Schrift auf einem
# Balken) und wird nicht aufgehellt.
_GRUND_MINDESTENS = 90.0
_PUNKTE_HOECHSTENS = 150_000
# Bis zu dieser Flaeche (Quadratpunkt, ein Viertel von A4) wird die Lage am
# ganzen Bild geprueft statt an einem Ausschnitt.
_GANZ_BIS = 125_000.0


def _feld(pix: Any) -> Any:
    """Ein graues Pixmap als Feld (Zeilen x Spalten)."""
    import numpy as np
    return np.frombuffer(pix.samples, dtype=np.uint8).reshape(
        pix.height, pix.stride)[:, :pix.width]


def _grund(grau: Any) -> Any:
    """Die Helligkeit des Papiers an jeder Stelle: je Kachel der helle Wert,
    dazwischen linear."""
    import numpy as np
    h, b = grau.shape
    zeilen, spalten = max(1, h // _KACHEL), max(1, b // _KACHEL)
    ys = np.linspace(0, h, zeilen + 1).astype(int)
    xs = np.linspace(0, b, spalten + 1).astype(int)
    hell = np.array([[np.percentile(grau[ys[i]:ys[i + 1]:2, xs[j]:xs[j + 1]:2], 85)
                      for j in range(spalten)] for i in range(zeilen)], dtype=np.float32)
    ym, xm = (ys[:-1] + ys[1:]) / 2, (xs[:-1] + xs[1:]) / 2
    quer = np.stack([np.interp(np.arange(b), xm, z) for z in hell]).astype(np.float32)
    lage = np.interp(np.arange(h), ym, np.arange(zeilen))
    unten = np.floor(lage).astype(int)
    oben = np.minimum(unten + 1, zeilen - 1)
    teil = (lage - unten).astype(np.float32)[:, None]
    return quer[unten] * (1 - teil) + quer[oben] * teil


def _tinte(anteil: Any) -> float:
    """Wie dunkel die Schrift im Verhaeltnis zum Papier ist, wenn sie blass
    ist; sonst 0. Gezaehlt werden Kacheln mit Schrift, aber ohne Schwarz: auf
    einer blassen Seite mit schwarzen Balken legt Tesseract die Schwelle sonst
    zwischen Balken und Schrift und liest nichts, und die Nachlese hinter dem
    Schwaerzen waere blind."""
    import numpy as np
    h, b = (n - n % _KACHEL for n in anteil.shape)
    if not h or not b:
        return 0.0
    kacheln = anteil[:h, :b].reshape(h // _KACHEL, _KACHEL, b // _KACHEL, _KACHEL)
    tiefe = np.percentile(kacheln[:, ::2, :, ::2], 2, axis=(1, 3))
    schrift = tiefe[tiefe < 0.85]
    blass = schrift[schrift > 0.4]
    if len(blass) < 5 or len(blass) < 0.3 * len(schrift):
        return 0.0
    return float(np.median(blass))


def ausgeglichen(pix: Any) -> Any:
    """Das graue Pixmap ohne Schatten und mit kraeftiger Schrift. Eine Seite
    mit gleichmaessigem Grund und dunkler Schrift bleibt unberuehrt."""
    import numpy as np
    import pymupdf
    grau = _feld(pix)
    grund = _grund(grau)
    anteil = grau / np.maximum(grund, _GRUND_MINDESTENS)
    tinte = _tinte(anteil)
    if not tinte and float(grund.min()) > 0.85 * float(grund.max()):
        return pix
    neu = np.clip((anteil - tinte) / (1.0 - tinte) * 250.0, 0, 255).astype(np.uint8)
    return pymupdf.Pixmap(pymupdf.csGRAY, pix.width, pix.height, neu.tobytes(), 0)


def _dunkle_punkte(grau: Any) -> tuple[Any, Any]:
    import numpy as np
    grund = np.maximum(_grund(grau), 1.0)
    dunkel = grau < 0.7 * grund
    if dunkel.mean() > 0.5:         # helle Schrift auf dunklem Grund
        dunkel = ~dunkel
    ys, xs = np.nonzero(dunkel)
    schritt = max(1, len(ys) // _PUNKTE_HOECHSTENS)
    return ys[::schritt].astype(np.float32), xs[::schritt].astype(np.float32)


def _schaerfe(ys: Any, xs: Any, winkel: float) -> float:
    """Wie deutlich sich Zeilen und Zwischenraeume abheben, wenn die Seite um
    `winkel` Grad gedreht waere: am groessten, wenn die Zeilen liegen."""
    import numpy as np
    w = np.deg2rad(winkel)
    lage = ys * np.cos(w) + xs * np.sin(w)
    zahl = np.bincount((lage - lage.min()).astype(np.int64)).astype(np.float64)
    return float((np.diff(zahl) ** 2).sum()) / max(len(ys), 1)


def _schieflage(ys: Any, xs: Any) -> tuple[float, float]:
    """(Winkel, Schaerfe) der Zeilen, erst grob, dann auf ein Zehntelgrad."""
    grob = [i * 0.5 for i in range(int(-_SCHIEF_BIS * 2), int(_SCHIEF_BIS * 2) + 1)]
    bester = max(grob, key=lambda w: _schaerfe(ys, xs, w))
    fein = [bester + i * 0.1 for i in range(-4, 5)]
    bester = max(fein, key=lambda w: _schaerfe(ys, xs, w))
    schaerfe = _schaerfe(ys, xs, bester)
    if abs(bester) < _SCHIEF_AB or schaerfe < 1.1 * _schaerfe(ys, xs, 0.0):
        return 0.0, schaerfe
    return round(bester, 1), schaerfe


def dichteste_stelle(pix: Any, rahmen: Any) -> Any:
    """Ein Ausschnitt der Seite mit viel Schrift, um die Lage zu pruefen: ein
    Fuenftel der Seite, mindestens 170 Punkt. `rahmen` ist die Seite. Ein kleines Bild kommt ganz:
    ein Rand mitten im einzigen Namen macht aus ihm ein Bruchstueck."""
    import numpy as np
    import pymupdf
    kante = max(170.0, 0.2 * max(rahmen.width, rahmen.height))
    if rahmen.width * rahmen.height <= _GANZ_BIS:
        return pymupdf.Rect(rahmen)
    ys, xs = _dunkle_punkte(_feld(pix))
    if not len(ys):
        return pymupdf.Rect(rahmen)
    zelle = kante / 4
    zahl, _, _ = np.histogram2d(
        ys * (rahmen.height / pix.height), xs * (rahmen.width / pix.width),
        bins=[np.arange(0, r + zelle, zelle) for r in (rahmen.height, rahmen.width)])
    bester, ecke = -1.0, (0, 0)
    for i in range(max(1, zahl.shape[0] - 3)):
        for j in range(max(1, zahl.shape[1] - 3)):
            if (wert := float(zahl[i:i + 4, j:j + 4].sum())) > bester:
                bester, ecke = wert, (i, j)
    x, y = rahmen.x0 + ecke[1] * zelle, rahmen.y0 + ecke[0] * zelle
    return pymupdf.Rect(x, y, x + kante, y + kante) & rahmen


def drehungen(pix: Any) -> list[float]:
    """Um wie viel Grad die Seite gedreht werden koennte, das
    Wahrscheinlichste zuerst. Ob die Zeilen waagrecht oder senkrecht laufen,
    zeigt das Bild; ob sie auf dem Kopf stehen, zeigt erst der Text."""
    ys, xs = _dunkle_punkte(_feld(pix))
    if len(ys) < 50:
        return [0.0]
    liegend, a = _schieflage(ys, xs)
    stehend, b = _schieflage(-xs, ys)
    waagrecht = [liegend, liegend + 180]
    senkrecht = [stehend + 90, stehend + 270]
    return senkrecht + waagrecht if b > 1.3 * a else waagrecht + senkrecht


_WORT = re.compile(r"[^\W\d_]+")

# Zeilen und Spalten der Paartabelle: Wortgrenze, dann a bis z.
BUCHSTABEN = " abcdefghijklmnopqrstuvwxyz"


@cache
def _woerter() -> dict[str, frozenset[str]]:
    """Haeufige kurze Woerter je Sprache des Packs."""
    return dict(load_pack().get_texterkennung()["haeufig"])


@cache
def _haeufig() -> frozenset[str]:
    return frozenset().union(*_woerter().values())


@cache
def _paare() -> dict[str, int]:
    """Buchstabenpaar -> Ueblichkeit, 0 bis 9."""
    zeilen = load_pack().get_texterkennung()["paare"]
    return {a + b: int(z) for a, zeile in zip(BUCHSTABEN, zeilen, strict=True)
            for b, z in zip(BUCHSTABEN, zeile, strict=True)}


def buchstabenpaare(wort: str) -> list[str]:
    """Die Paare eines Worts mit seinen Grenzen, ohne Akzente."""
    klein = wort.lower().replace("ß", "ss").replace("œ", "oe").replace("æ", "ae")
    kern = "".join(c for c in unicodedata.normalize("NFD", klein) if c in BUCHSTABEN[1:])
    rand = f" {kern} "
    return [rand[i:i + 2] for i in range(len(rand) - 1)]


def sprache(text: str) -> str:
    """Die Sprache mit den meisten haeufigen Woertern; im Zweifel die erste."""
    woerter = [w.lower() for w in _WORT.findall(text)]
    zahl = {s: sum(w in menge for w in woerter) for s, menge in _woerter().items()}
    erste = next(iter(zahl))
    beste = max(zahl, key=lambda s: zahl[s])
    return beste if zahl[beste] > zahl[erste] else erste


_ZIFFERN = re.compile(r"[\d.'’:/+-]{4,}")
_ADRESSE = re.compile(r"[\w.+-]+@[\w.-]+")
_MAC = re.compile(r"Ma?c[A-Z][a-z]+")
# Ab dieser mittleren Ueblichkeit der Paare zaehlt ein Wort zur Haelfte, und wie
# steil der Uebergang ist. Eine Zahl beweist wenig: auf dem Kopf gelesene
# Ziffern sind wieder Ziffern. Eingestellt am 23.12.2026 an 80 Bildern mit
# einem Namen der Haltezone, als Bilddatei und auf einer Textseite. Richtig
# gelesen aufrecht 157 von 160 (vorher 157), quer 293 von 320 (vorher 206),
# auf dem Kopf 116 von 160 (vorher 59).
_PAAR_MITTE, _PAAR_BREITE, _ZIFFERN_WERT = 4.0, 0.6, 0.2


def _wortwert(stueck: str) -> float:
    """0 bis 1: wie sehr ein Wortstueck nach einem Wort aussieht."""
    kern = stueck.strip(".,;:!?()«»\"'’-")
    if _ADRESSE.fullmatch(kern):
        return 1.0
    if _ZIFFERN.fullmatch(kern):
        return _ZIFFERN_WERT
    teile = re.split(r"[-'’]", kern)
    if len(kern) < 3 or not all(
            _WORT.fullmatch(t) and (t.isupper() or t.islower() or t.istitle()
                                    or _MAC.fullmatch(t)) for t in teile):
        return 0.0
    werte = [_paare()[p] for t in teile for p in buchstabenpaare(t) if p != "  "]
    if not werte:
        return 0.0
    mittel = sum(werte) / len(werte)
    return 1.0 / (1.0 + math.exp((_PAAR_MITTE - mittel) / _PAAR_BREITE))


def guete(text: str) -> float:
    """Wie sehr ein kurzer Text nach Text aussieht: der Anteil der Zeichen in
    ueblichen Woertern, dazu die haeufigen Woerter. Quer gelesen zerfaellt
    Schrift in einzelne Zeichen, auf dem Kopf in unuebliche Buchstabenfolgen."""
    stuecke = text.split()
    if not stuecke:
        return 0.0
    treffer = sum(w.lower() in _haeufig() for w in _WORT.findall(text) if len(w) > 1)
    treffer += len(re.findall(r"\b\d{2}[.:/]\d{2}\b|\w@\w+\.\w", text))
    return (sum(len(s) * _wortwert(s) for s in stuecke) / sum(map(len, stuecke))
            + 2 * treffer / len(stuecke))


# So viel besser muss eine gedrehte Lage sein als die aufrechte: die meisten
# Bilder stehen richtig, und seltene Namen haben unuebliche Buchstabenpaare.
VORSPRUNG = 0.3

# Ab diesem Wert steht die Lage fest, ohne die anderen zu lesen.
KLAR = 1.0
