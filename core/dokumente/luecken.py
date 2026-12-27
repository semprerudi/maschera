"""Schrift, die die Texterkennung auf einer Seite uebergangen hat (seit 3.5.0).

Tesseract sucht Absaetze. Kurze, verstreute Schrift daneben laesst es weg: die
Sponsorenreihe unter einem Plakat, ein Logo im Briefkopf, weisse Schrift in
einem farbigen Feld. Der Name stand dann lesbar im Bild und wurde weder
erkannt noch gemeldet (24.12.2026).

Hier werden Stellen gesucht, die nach Schrift aussehen und auf denen kein
gelesenes Wort liegt. Sie kommen ausgeschnitten, schwarz auf weiss, untereinander
auf ein Blatt; das liest `ocr.py` in einem Durchgang und legt den Text an seinen
Platz zurueck.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

# Zelle, in der auf Kanten geprueft wird (Bildpunkte bei 300 dpi, ein Drittel mm).
_ZELLE = 4
# Unterschied zwischen hell und dunkel in einer Zelle, ab dem sie eine Kante hat.
_KANTE = 45
# So viele Zellen Abstand gehoeren noch zur selben Zeile, quer und hoch.
_NAH_QUER, _NAH_HOCH = 6, 1
# Enger, wenn ein Fleck zu hoch ist: dann haengt meist ein Rahmen daran.
_ENG_QUER = 3
# Hoehe und Breite einer Stelle in Zellen: von 4 Punkt Schrift bis zu einem Logo.
_HOCH = (4, 60)
_BREIT = (8, 400)
# Mehr Stellen sind ein Foto oder ein Muster, keine Logos.
_HOECHSTENS = 80
_RAND = 24                  # Bildpunkte um jeden Ausschnitt auf dem Blatt
_BLATTBREITE = 1800
# Kleine Schrift wird auf dem Blatt vergroessert, bis eine Stelle so hoch ist.
_ZIELHOEHE = 48


@dataclass(frozen=True)
class Stelle:
    """Ein Ausschnitt: wo er im Bild liegt und wo auf dem Blatt."""
    bild: tuple[int, int, int, int]
    blatt: tuple[int, int, int, int]


def gelesen(woerter: list[str]) -> bool:
    """Steht in der Zeile etwas Lesbares: ein Wort oder eine Zahl ab drei
    Zeichen, oder mindestens drei kurze? Sonst ist es Zeichensalat."""
    gut = [w for w in woerter if sum(c.isalnum() for c in w) >= max(2, 0.7 * len(w))]
    return len(gut) >= 3 or any(sum(c.isalnum() for c in w) >= 3 for w in gut)


def gedehnt(maske: Any, quer: int, hoch: int) -> Any:
    aus = maske.copy()
    for i in range(1, quer + 1):
        aus[:, i:] |= maske[:, :-i]
    zeilen = aus.copy()
    for i in range(1, hoch + 1):
        aus[i:, :] |= zeilen[:-i, :]
    return aus


def flecken(maske: Any) -> list[tuple[int, int, int, int]]:
    """Die umschreibenden Rechtecke (x0, y0, x1, y1) zusammenhaengender
    Zellen, ueber die Laeufe je Zeile verbunden."""
    import numpy as np
    eltern: list[int] = []
    kasten: list[list[int]] = []

    def wurzel(i: int) -> int:
        while eltern[i] != i:
            eltern[i] = eltern[eltern[i]]
            i = eltern[i]
        return i

    vorige: list[tuple[int, int, int]] = []
    for y, zeile in enumerate(maske):
        wechsel = np.flatnonzero(np.diff(np.concatenate(([0], zeile.view(np.int8), [0]))))
        jetzt = []
        k = 0
        for a, b in zip(wechsel[::2].tolist(), wechsel[1::2].tolist(), strict=True):
            nr = len(eltern)
            eltern.append(nr)
            kasten.append([a, y, b, y + 1])
            while k < len(vorige) and vorige[k][1] <= a:
                k += 1
            j = k
            while j < len(vorige) and vorige[j][0] < b:
                andere, eigene = wurzel(vorige[j][2]), wurzel(nr)
                if andere != eigene:
                    eltern[eigene] = andere
                    p, q = kasten[andere], kasten[eigene]
                    kasten[andere] = [min(p[0], q[0]), min(p[1], q[1]), max(p[2], q[2]), max(p[3], q[3])]
                j += 1
            jetzt.append((a, b, nr))
        vorige = jetzt
    return [(k[0], k[1], k[2], k[3]) for i, k in enumerate(kasten) if eltern[i] == i]


def stellen(grau: Any, gelesen: list[tuple[float, float, float, float]]
            ) -> list[tuple[int, int, int, int]]:
    """Wo im Bild noch Schrift stehen koennte. `gelesen`: die Rechtecke der
    schon erkannten Woerter, in Bildpunkten."""
    h, b = (n // _ZELLE for n in grau.shape)
    if h < 4 or b < 4:
        return []
    zellen = grau[:h * _ZELLE, :b * _ZELLE].reshape(h, _ZELLE, b, _ZELLE)
    kante = (zellen.max(axis=(1, 3)).astype(int) - zellen.min(axis=(1, 3))) > _KANTE
    for x0, y0, x1, y1 in gelesen:
        kante[max(0, int(y0) // _ZELLE - 1):int(y1) // _ZELLE + 2,
              max(0, int(x0) // _ZELLE - 1):int(x1) // _ZELLE + 2] = False
    # Lange gerade Linien sind Rahmen und Balkenkanten: sie verbaenden ein Logo
    # mit seinem Feld.
    for achse in (kante, kante.T):
        for zeile in achse:
            _linien_weg(zeile)
    orte: list[tuple[float, tuple[int, int, int, int]]] = []
    for kasten in flecken(gedehnt(kante, _NAH_QUER, _NAH_HOCH)):
        x0, y0, x1, y1 = kasten
        if _wie_schrift(kante, kasten):
            orte.append(_ort(kante, kasten, _NAH_QUER, _NAH_HOCH))
        elif y1 - y0 > _HOCH[0] and x1 - x0 > _BREIT[0]:
            # Ein Wort neben einem Zeichen, das am Rahmen haengt: enger teilen.
            feiner = [(x0 + a, y0 + b_, x0 + c, y0 + d) for a, b_, c, d
                      in flecken(gedehnt(kante[y0:y1, x0:x1], _ENG_QUER, 0))]
            passend = [k for k in feiner if _wie_schrift(kante, k)]
            if len(passend) <= _HOECHSTENS:
                orte += [_ort(kante, k, _ENG_QUER, 0) for k in passend]
    # Zu viele: ein Foto oder ein Muster. Die dichtesten sind am ehesten Schrift.
    orte = sorted(orte, key=lambda o: -o[0])[:_HOECHSTENS]
    aus: list[tuple[int, int, int, int]] = []
    for _, (x0, y0, x1, y1) in orte:
        if not any(x0 < c and a < x1 and y0 < d and b_ < y1 for a, b_, c, d in aus):
            aus.append((x0, y0, x1, y1))
    return [(max(0, x0 - 1) * _ZELLE, max(0, y0 - 1) * _ZELLE,
             min(b, x1 + 1) * _ZELLE, min(h, y1 + 1) * _ZELLE)
            for x0, y0, x1, y1 in sorted(aus, key=lambda o: (o[1], o[0]))]


def _wie_schrift(kante: Any, kasten: tuple[int, int, int, int]) -> bool:
    x0, y0, x1, y1 = kasten
    return bool(_HOCH[0] <= y1 - y0 <= _HOCH[1] and _BREIT[0] <= x1 - x0 <= _BREIT[1]
                and x1 - x0 > 1.2 * (y1 - y0) and kante[y0:y1, x0:x1].mean() > 0.25)


def _ort(kante: Any, kasten: tuple[int, int, int, int], quer: int, hoch: int
         ) -> tuple[float, tuple[int, int, int, int]]:
    """Wie dicht die Stelle ist, und ihr Kasten ohne die Dehnung."""
    x0, y0, x1, y1 = kasten
    x1, y1 = max(x0 + 1, x1 - quer), max(y0 + 1, y1 - hoch)
    return float(kante[y0:y1, x0:x1].mean()), (x0, y0, x1, y1)


# Ab so vielen Zellen am Stueck ist eine Kante eine Linie, kein Buchstabe.
_LINIE = 40


def _linien_weg(zeile: Any) -> None:
    import numpy as np
    wechsel = np.flatnonzero(np.diff(np.concatenate(([0], zeile.astype(np.int8), [0]))))
    for a, b in zip(wechsel[::2], wechsel[1::2], strict=True):
        if b - a >= _LINIE:
            zeile[a:b] = False


def blatt(grau: Any, orte: list[tuple[int, int, int, int]]) -> tuple[Any, list[Stelle]]:
    """Die Ausschnitte untereinander, schwarz auf weiss, und ihre Lage."""
    import numpy as np
    streifen, aus, y = [], [], _RAND
    for x0, y0, x1, y1 in orte:
        stueck = grau[y0:y1, x0:x1].astype(np.float32)
        grund = float(np.median(stueck))
        unten, oben = (float(w) for w in np.percentile(stueck, (2, 98)))
        # Die Schrift ist, was weiter vom Grund weg liegt.
        fern = unten if grund - unten >= oben - grund else oben
        if abs(fern - grund) < 20:
            continue
        schrift = np.clip((stueck - grund) / (fern - grund), 0, 1)
        mal = 1 if y1 - y0 >= _ZIELHOEHE else 2
        mal = 1 if (x1 - x0) * mal > _BLATTBREITE - 2 * _RAND else mal
        neu = 255 - (schrift * 255).astype(np.uint8)
        neu = neu.repeat(mal, axis=0).repeat(mal, axis=1)[:, :_BLATTBREITE - 2 * _RAND]
        hoch, breit = neu.shape
        zeile = np.full((hoch + 2 * _RAND, _BLATTBREITE), 255, np.uint8)
        zeile[:hoch, _RAND:_RAND + breit] = neu
        streifen.append(zeile)
        aus.append(Stelle((x0, y0, x0 + breit // mal, y1), (_RAND, y, _RAND + breit, y + hoch)))
        y += hoch + 2 * _RAND
    if not aus:
        return None, []
    return np.concatenate([np.full((_RAND, _BLATTBREITE), 255, np.uint8), *streifen]), aus
