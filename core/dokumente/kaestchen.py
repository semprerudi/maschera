"""Formulare mit einem Kaestchen je Buchstabe (seit 3.5.0).

Tesseract liest weit auseinander stehende Buchstaben als einzelne Woerter und
verliest sie dabei: aus einer AHV-Nummer wurde «T 56: 9 2 1 7». Der Wert war
dann weder erkannt noch gemeldet (24.12.2026).

Hier werden die Reihen gefunden und die Buchstaben im Bild zusammengerueckt,
bevor gelesen wird. Danach bekommt jedes gelesene Wort die Lage seiner
Kaestchen zurueck, sonst laege der schwarze Balken daneben.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

# Hoechstens so hoch ist ein Kaestchen (Bildpunkte bei 300 dpi, gut 18 mm).
_HOCH_BIS = 220
# So weit duerfen Ober- und Unterkante einer Reihe auseinander liegen.
_GLEICH = 8
# Breite eines Kaestchens, gemessen an seiner Hoehe.
_SCHMAL, _BREIT = 0.3, 1.5
# So viele Kaestchen sind mindestens eine Reihe.
_MINDESTENS = 4


@dataclass(frozen=True)
class Reihe:
    """Eine Reihe Kaestchen: Ober- und Unterkante, je Kaestchen links und rechts."""
    oben: int
    unten: int
    kaesten: list[tuple[int, int]]


@dataclass(frozen=True)
class Umzug:
    """Eine zusammengerueckte Reihe: je Buchstabe die neue und die alte Lage und
    wie viele leere Kaestchen vor ihm stehen."""
    oben: int
    unten: int
    links: int
    rechts: int
    lagen: list[tuple[int, int, int, int, int]]


def reihen(striche: list[tuple[int, int, int]]) -> list[Reihe]:
    """Aus senkrechten Strichen (x, oben, unten) die Reihen gleicher Kaestchen."""
    einzeln: list[tuple[int, int, int]] = []
    for x, a, e in sorted(s for s in striche if s[2] - s[1] <= _HOCH_BIS):
        # Ein Strich ist mehrere Bildpunkte dick.
        if not any(x - x2 <= 6 and abs(a - a2) <= _GLEICH and abs(e - e2) <= _GLEICH
                   for x2, a2, e2 in einzeln[-60:]):
            einzeln.append((x, a, e))
    zeilen: list[list[tuple[int, int, int]]] = []
    for strich in sorted(einzeln, key=lambda s: s[1]):
        for z in zeilen:
            if abs(z[0][1] - strich[1]) <= _GLEICH and abs(z[0][2] - strich[2]) <= _GLEICH:
                z.append(strich)
                break
        else:
            zeilen.append([strich])
    aus = []
    for z in zeilen:
        if len(z) <= _MINDESTENS:
            continue
        oben, unten = min(s[1] for s in z), max(s[2] for s in z)
        aus += [Reihe(oben, unten, k) for k in _teile(sorted(s[0] for s in z), unten - oben)]
    return aus


def _teile(xs: list[int], hoch: int) -> list[list[tuple[int, int]]]:
    """Die Kaestchen einer Zeile; eine grosse Luecke trennt zwei Reihen."""
    paare = list(zip(xs, xs[1:], strict=False))
    weiten = sorted(b - a for a, b in paare if b - a >= _SCHMAL * hoch)
    if not weiten:
        return []
    weite = weiten[len(weiten) // 2]
    if weite > _BREIT * hoch:
        return []
    aus: list[list[tuple[int, int]]] = [[]]
    gleich = [0]
    for a, b in paare:
        if b - a < _SCHMAL * hoch:
            continue                    # Zwischenraum zwischen einzelnen Kaestchen
        if b - a > 1.6 * weite:
            aus.append([])
            gleich.append(0)
            continue
        aus[-1].append((a, b))
        gleich[-1] += abs(b - a - weite) <= max(4, 0.15 * weite)
    return [k for k, n in zip(aus, gleich, strict=True) if n >= _MINDESTENS]


def zusammengerueckt(grau: Any, grund: Any, gefunden: list[Reihe]) -> tuple[Any, list[Umzug]]:
    """Das Bild (schon ohne Linien) mit den Buchstaben jeder Reihe dicht
    nebeneinander, linksbuendig im ersten Kaestchen."""
    neu, umzuege = grau.copy(), []
    for r in gefunden:
        hoch = r.unten - r.oben
        dunkel = grau[r.oben:r.unten] < 0.6 * grund[r.oben:r.unten]
        inhalt = [_buchstabe(dunkel[:, a + 4:b - 1], a + 4) for a, b in r.kaesten]
        voll = [i for i in inhalt if i]
        # Mehrere Zeichen je Kaestchen: eine Tabelle oder ein Kalender.
        if len(voll) < 2 or sum(i[2] > 1 for i in voll) > 0.3 * len(voll):
            continue
        links, rechts = r.kaesten[0][0], r.kaesten[-1][1]
        flaeche = slice(r.oben, r.unten), slice(links, rechts)
        neu[flaeche] = grund[flaeche]
        x, eng, leer = links + 6, max(4, round(0.07 * hoch)), 0
        lagen: list[tuple[int, int, int, int, int]] = []
        for i, (a, b) in zip(inhalt, r.kaesten, strict=True):
            if i is None:
                leer += 1
                continue
            if leer and lagen:
                x += round(0.35 * hoch)
            breit = i[1] - i[0]
            neu[r.oben:r.unten, x:x + breit] = grau[r.oben:r.unten, i[0]:i[1]]
            lagen.append((x, x + breit, a, b, leer))
            leer = 0
            x += breit + eng
        umzuege.append(Umzug(r.oben, r.unten, links, rechts, lagen))
    return neu, umzuege


def _buchstabe(dunkel: Any, versatz: int) -> tuple[int, int, int] | None:
    """Von wo bis wo im Kaestchen Schrift steht, und aus wie vielen Teilen."""
    import numpy as np
    spalten = np.flatnonzero(dunkel.sum(axis=0) >= 2)
    if not len(spalten) or dunkel.sum() < 12:
        return None
    teile = 1 + int((np.diff(spalten) > 4).sum())
    return int(spalten[0]) + versatz, int(spalten[-1]) + 1 + versatz, teile


_BEFEHL = re.compile(rb"/(\w+) ([\d.]+) Tf|([\d.]+) Tz|(-?[\d.]+) (-?[\d.]+) Td|<([0-9A-Fa-f]*)>\s*Tj")


def zurueck(dok: Any, blatt: Any, umzuege: list[Umzug], fx: float, fy: float) -> None:
    """Jedes Wort aus einer zusammengerueckten Reihe ueber seine Kaestchen legen.
    `fx`, `fy`: Bildpunkte je Punkt des gelesenen Blatts."""
    if not umzuege:
        return
    xref = blatt.get_contents()[0]
    roh = dok.xref_stream(xref)
    hoehe = blatt.rect.height
    anfang = roh.find(b"BT")
    x = y = gross = 0.0
    weit = 100.0
    aus = [roh[:anfang]]
    zuletzt = anfang

    def ersetzt(m: re.Match[bytes]) -> bytes | None:
        breit = len(m[6]) / 4 * 0.5 * gross * weit / 100
        for u in umzuege:
            if not u.oben <= (hoehe - y - gross / 2) * fy <= u.unten:
                continue
            hier = [i for i, k in enumerate(u.lagen)
                    if min(k[1], (x + breit) * fx) - max(k[0], x * fx) > 0.4 * (k[1] - k[0])]
            if hier:
                a, b, text = u.lagen[hier[0]][2] / fx, u.lagen[hier[-1]][3] / fx, m[6]
                danach = u.lagen[hier[-1] + 1:hier[-1] + 2]
                if danach and 0 < danach[0][4] <= 2:
                    # Ein leeres Kaestchen ist ein Leerzeichen: sonst stuende
                    # jede Gruppe einer Telefonnummer auf einer eigenen Zeile.
                    text, b = text + b"0020" * danach[0][4], danach[0][2] / fx
                neu = 100 * (b - a) / (len(text) / 4 * 0.5 * gross)
                return (b"%.3f Tz %.3f 0 Td <%s> Tj %.3f 0 Td %.3f Tz"
                        % (neu, a - x, text, x - a, weit))
        return None

    for m in _BEFEHL.finditer(roh, anfang):
        if m[2]:
            gross = float(m[2])
        elif m[3]:
            weit = float(m[3])
        elif m[4]:
            x, y = x + float(m[4]), y + float(m[5])
        elif m[6]:
            neu = ersetzt(m)
            if neu is not None:
                aus += [roh[zuletzt:m.start()], neu]
                zuletzt = m.end()
    dok.update_stream(xref, b"".join([*aus, roh[zuletzt:]]))
