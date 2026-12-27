"""Wo auf einer Textseite etwas zu lesen ist, das kein Text ist (seit 3.5.0).

PyMuPDF liest mit `full=False` nicht nur die Bilder: es zeichnet die ganze
Seite ohne ihren Text neu und schickt alles durch die Texterkennung. Bei einem
Zeitungsartikel mit Portraet und Skizze dauerte das 2 statt 0,35 Sekunden, und
in der Skizze fehlte eine Zeile (Meldung 25.12.2026). Hier werden die Flaechen
gesucht, auf denen ueberhaupt etwas steht: Bilder und gezeichnete Schrift.
`ocr.py` liest jede fuer sich.
"""
from __future__ import annotations

from typing import Any

from core.dokumente import luecken

# Zelle in Bildpunkten bei 300 dpi, und ab welchem Unterschied sie nicht leer ist.
_ZELLE = 8
_LEER_BIS = 10
# So viele Zellen Abstand gehoeren noch zur selben Zeichnung (rund 4 mm): ihre
# Buchstaben und Zeilen bleiben beisammen.
_NAH = 6
# Naeher liegen zwei Flaechen aneinander: ein Bild in Streifen, Schrift, die ueber
# den Rand eines Bilds laeuft. Zwei Bilder nebeneinander liest jedes fuer sich.
_BERUEHRT = 2
# Duenner ist eine Zierlinie (rund 1 mm).
_DUENN = 2
# Kuerzer ist kein Balken, sondern vielleicht ein Strich eines Buchstabens.
_BALKEN = 24
# Bei mehr Flaechen oder fast voller Seite ist die Seite am Stueck schneller.
_HOECHSTENS = 12
_VOLL = 0.7

Kasten = tuple[int, int, int, int]


def flaechen(bild: Any, rahmen: list[tuple[float, float, float, float]]) -> list[Kasten]:
    """Die Flaechen in Bildpunkten, von oben nach unten. `bild`: Zeilen x Spalten
    x Farben, ohne den Text der Seite; `rahmen`: wo Bilder liegen."""
    import numpy as np
    hoch, breit = bild.shape[:2]
    h, b = -(-hoch // _ZELLE), -(-breit // _ZELLE)
    voll = np.pad(bild, ((0, h * _ZELLE - hoch), (0, b * _ZELLE - breit), (0, 0)), mode="edge")
    # Zuerst die Zeilen, dann die Spalten: in einem Schritt dauerte es zehnmal so lang.
    streifen = voll.reshape(h, _ZELLE, -1)
    hell, dunkel = (s.reshape(h, b, _ZELLE, -1) for s in (streifen.max(axis=1), streifen.min(axis=1)))
    maske = ((hell.max(axis=2).astype(int) - dunkel.min(axis=2)) > _LEER_BIS).any(axis=2)
    bilder: list[Kasten] = []
    for x0, y0, x1, y1 in rahmen:
        x0, y0, x1, y1 = max(0, x0), max(0, y0), min(breit, x1), min(hoch, y1)
        if x0 >= x1 or y0 >= y1:
            continue
        k = (int(x0) // _ZELLE, int(y0) // _ZELLE, -(-int(x1) // _ZELLE), -(-int(y1) // _ZELLE))
        maske[k[1]:k[3], k[0]:k[2]] = False
        bilder.append((k[0], k[1], max(k[0] + 1, k[2]), max(k[1] + 1, k[3])))
    # `gedehnt` dehnt nach rechts und unten: der Kasten geht danach zurueck.
    kaesten = [(x0, y0, max(x0 + 1, x1 - _NAH), max(y0 + 1, y1 - _NAH))
               for x0, y0, x1, y1 in luecken.flecken(luecken.gedehnt(maske, _NAH, _NAH))]
    kaesten = [k for k in kaesten if not _nur_balken(
        bild[max(0, k[1] - 1) * _ZELLE:(k[3] + 1) * _ZELLE, max(0, k[0] - 1) * _ZELLE:(k[2] + 1) * _ZELLE])]
    kaesten = [k for k in _vereint(bilder + kaesten) if min(k[2] - k[0], k[3] - k[1]) > _DUENN]
    ganz: Kasten = (0, 0, breit, hoch)
    if (len(kaesten) > _HOECHSTENS
            or sum((c - a) * (d - e) for a, e, c, d in kaesten) > _VOLL * h * b):
        return [ganz]
    return [(max(0, (x0 - 1) * _ZELLE), max(0, (y0 - 1) * _ZELLE),
             min(breit, (x1 + 1) * _ZELLE), min(hoch, (y1 + 1) * _ZELLE))
            for x0, y0, x1, y1 in sorted(kaesten, key=lambda k: (k[1], k[0]))]


def _nur_balken(teil: Any) -> bool:
    """Nur einfarbige, liegende Rechtecke: schwarze Balken einer geschwaerzten
    Seite, Linien, Farbfelder. Darin steht nichts. Ein stehendes Rechteck kann ein
    «I» sein und zaehlt nicht dazu."""
    import numpy as np
    grund = teil[0, 0].astype(int)
    tinte = (np.abs(teil.astype(int) - grund) > _LEER_BIS).any(axis=2)
    # Viele Laeufe: Schrift oder eine Zeichnung, das Zaehlen lohnt sich nicht.
    if np.count_nonzero(tinte[:, 1:] != tinte[:, :-1]) > 8 * len(tinte):
        return False
    for x0, y0, x1, y1 in luecken.flecken(tinte):
        innen = teil[y0 + 2:y1 - 2, x0 + 2:x1 - 2].reshape(-1, teil.shape[2])
        if x1 - x0 < 1.2 * (y1 - y0) or x1 - x0 < _BALKEN or (
                len(innen) and (innen.max(axis=0).astype(int) - innen.min(axis=0)).max() > _LEER_BIS):
            return False
    return True


def _vereint(kaesten: list[Kasten]) -> list[Kasten]:
    """Kaesten, die sich beruehren, werden einer: sonst laese die Erkennung
    dieselbe Schrift zweimal oder zerschnitten."""
    n = _BERUEHRT
    aus: list[Kasten] = []
    for k in kaesten:
        while treffer := next((a for a in aus if a[0] <= k[2] + n and k[0] <= a[2] + n
                               and a[1] <= k[3] + n and k[1] <= a[3] + n), None):
            aus.remove(treffer)
            k = (min(k[0], treffer[0]), min(k[1], treffer[1]),
                 max(k[2], treffer[2]), max(k[3], treffer[3]))
        aus.append(k)
    return aus
