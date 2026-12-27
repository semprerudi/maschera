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
# Schieflage in Grad: gesucht bis zur ersten Zahl, gedreht ab der zweiten. Bis
# 3.5.0 nur bis 10: ein Foto mit 15 oder 45 Grad ergab Zeichensalat (24.12.2026).
_SCHIEF_BIS = 45.0
# Darueber koennten es auch Schraffuren einer Zeichnung sein: dann bleibt die
# beste Lage bis zu diesem Winkel im Rennen.
SCHIEF_UNSICHER = 10.0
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


def feld(pix: Any) -> Any:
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
    hell = np.empty((zeilen, spalten), dtype=np.float32)
    # Gleich grosse Kacheln in einem Zug: einzeln waren es 2000 Aufrufe je Seite.
    hoch, breit = np.diff(ys), np.diff(xs)
    for dh in np.unique(hoch):
        for db in np.unique(breit):
            i, j = np.nonzero(hoch == dh)[0], np.nonzero(breit == db)[0]
            y = (ys[i][:, None] + np.arange(0, dh, 2)).ravel()
            x = (xs[j][:, None] + np.arange(0, db, 2)).ravel()
            stapel = grau[y][:, x].reshape(len(i), -1, len(j), len(range(0, db, 2)))
            hell[np.ix_(i, j)] = np.percentile(stapel, 85, axis=(1, 3))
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
    grau = feld(pix)
    grund = _grund(grau)
    anteil = grau / np.maximum(grund, _GRUND_MINDESTENS)
    tinte = _tinte(anteil)
    if not tinte and float(grund.min()) > 0.85 * float(grund.max()):
        return pix
    neu = np.clip((anteil - tinte) / (1.0 - tinte) * 250.0, 0, 255).astype(np.uint8)
    return pymupdf.Pixmap(pymupdf.csGRAY, pix.width, pix.height, neu.tobytes(), 0)


# Ab dieser Laenge (Bildpunkte bei 300 dpi) ist ein duenner gerader Strich eine
# Linie: laenger als der Balken eines T in einem grossen Titel. Ein kuerzerer
# senkrechter zaehlt, wenn er an beiden Enden an einer Linie haengt (ein Kaestchen).
_LINIE_QUER, _LINIE_HOCH, _LINIE_KASTEN = 200, 240, 40
_LINIE_DICK = 14


def _kanten(m: Any) -> tuple[Any, Any, Any]:
    """(Zeile, Anfang, Ende) jedes Laufs in der Maske. Am Stueck gesucht, mit
    einer leeren Spalte zwischen den Zeilen: Anfang und Ende wechseln sich ab."""
    import numpy as np
    h, b = m.shape
    flach = np.zeros(h * (b + 1) + 1, bool)
    flach[1:].reshape(h, b + 1)[:, :b] = m
    wechsel = np.flatnonzero(flach[1:] != flach[:-1])
    zeile, anfang = np.divmod(wechsel[::2], b + 1)
    return zeile, anfang, wechsel[1::2] - zeile * (b + 1)


def _gemalt(form: tuple[int, int], zeile: Any, anfang: Any, ende: Any) -> Any:
    """Die Maske zu Laeufen, die sich nicht ueberschneiden."""
    import numpy as np
    aus = np.zeros(form, bool)
    if len(zeile):
        oben, unten = int(zeile.min()), int(zeile.max()) + 1
        zahl = np.zeros((unten - oben, form[1] + 1), np.int8)
        zahl[zeile - oben, anfang] = 1
        zahl[zeile - oben, ende] = -1
        aus[oben:unten] = np.cumsum(zahl, axis=1, dtype=np.int8)[:, :-1] > 0
    return aus


def _laeufe(maske: Any) -> tuple[Any, Any, Any]:
    """(Zeile, Anfang, Ende) jedes Laufs; Luecken bis zwei Punkte zaehlen mit."""
    import numpy as np
    maske = np.ascontiguousarray(maske)     # eine gedrehte Maske zuerst am Stueck
    m = maske.copy()
    m[:, 1:-1] |= maske[:, :-2] & maske[:, 2:]
    m[:, 2:-1] |= maske[:, :-3] & maske[:, 3:]
    m[:, 1:-2] |= maske[:, :-3] & maske[:, 3:]
    return _kanten(m)


def _heller_daneben(grau: Any, zeile: Any, anfang: Any, ende: Any) -> Any:
    """Welche Laeufe zum groessten Teil dunkler sind als das Papier auf beiden
    Seiten. Der Rand eines grauen Streifens ist es nur auf einer, und eine Zeile
    Schrift in ihm nur an den Buchstaben: dort gingen sonst weisse Striche
    mitten durch die Namen (24.12.2026)."""
    import numpy as np
    n = grau.shape[0]
    lage, wo = np.unique(zeile, return_inverse=True)    # nur Zeilen mit einem Lauf

    def daneben(*versatz: int) -> Any:
        """Das hellere von zwei Papieren: auf dem einen steht vielleicht Schrift."""
        a, b = (grau[np.clip(lage + v, 0, n - 1)] for v in versatz)
        return np.maximum(a, b)

    nah, fern = _LINIE_DICK + 2, _LINIE_DICK + 8
    papier = np.minimum(daneben(-nah, -fern), daneben(nah, fern))
    summe = np.pad(np.cumsum(grau[lage] < 0.9 * papier, axis=1, dtype=np.int32), ((0, 0), (1, 0)))
    return summe[wo, ende] - summe[wo, anfang] >= 0.6 * (ende - anfang)


def _als_maske(grau: Any, zeile: Any, anfang: Any, ende: Any) -> Any:
    """Die Laeufe als Maske, ohne dicke Flaechen und Raender und um zwei Punkte
    verbreitert. Die Dicke zaehlt aus allen Laeufen, auch denen am Rand."""
    import numpy as np
    if not len(zeile):
        return np.zeros(grau.shape, bool)
    # Nur das Band mit den Laeufen; daneben ist die Maske leer.
    oben = max(int(zeile.min()) - _LINIE_DICK - 1, 0)
    unten = min(int(zeile.max()) + _LINIE_DICK + 2, grau.shape[0])
    form = (unten - oben, grau.shape[1])
    m = _gemalt(form, zeile - oben, anfang, ende)
    summe = np.pad(np.cumsum(m, axis=0, dtype=np.int16), ((1, 0), (0, 0)))
    lage = np.arange(form[0])
    m &= (summe[np.minimum(lage + _LINIE_DICK + 1, form[0])]
          - summe[np.maximum(lage - _LINIE_DICK, 0)]) <= _LINIE_DICK
    linie = _heller_daneben(grau, zeile, anfang, ende)
    if not linie.all():
        m &= _gemalt(form, zeile[linie] - oben, anfang[linie], ende[linie])
    aus = np.zeros(grau.shape, bool)
    aus[oben:unten] = m
    m = aus
    breit = m.copy()
    for i in (1, 2):
        breit[i:] |= m[:-i]
        breit[:-i] |= m[i:]
    return breit


# Gepunktete und gestrichelte Schreiblinien: so breit und so hoch ist ein Punkt
# hoechstens (Bildpunkte bei 300 dpi; hoeher waere es schon kleine Schrift), so
# weit weg der naechste, und so viele stehen mindestens in Folge.
_PUNKT_BREIT, _PUNKT_HOCH, _PUNKT_ABSTAND, _PUNKT_FOLGE = 45, 9, 90, 12
# Grobe Punkte duerfen so gross sein, wenn die Luecken so breit sind wie sie:
# kleine Schrift steht enger.
_PUNKT_GROB = 15
# Mehr Reihen sind ein Raster oder ein Muster.
_PUNKT_REIHEN = 600


def _geweitet(maske: Any, n: int) -> Any:
    """Um `n` Punkte nach allen Seiten verbreitert."""
    aus = maske.copy()
    for achse in (0, 1):
        quelle = aus if achse == 0 else aus.T
        breit = quelle.copy()
        # Verdoppelnd statt Punkt fuer Punkt: erst nach unten, dann nach oben.
        offen, weite = n, 1
        while offen:
            schritt = min(weite, offen)
            breit[schritt:] |= breit[:-schritt].copy()
            offen, weite = offen - schritt, weite + schritt
        offen, weite = n, 1
        while offen:
            schritt = min(weite, offen)
            breit[:-schritt] |= breit[schritt:].copy()
            offen, weite = offen - schritt, weite + schritt
        aus = breit if achse == 0 else breit.T
    return aus


def _lange_laeufe(m: Any, n: int) -> Any:
    """Punkte, die in ihrer Zeile zu einem Lauf ab `n` gehoeren."""
    z, a, e = _kanten(m)
    gut = e - a >= n
    return _gemalt(m.shape, z[gut], a[gut], e[gut])


def _punktreihen(dunkel: Any, breit: int, hoch: int, weit: bool) -> Any:
    """Maske der Punktreihen: kleine, freistehende Flecken in gleichem Abstand.
    In Formularen stehen die Werte darauf, und Tesseract las «.ZumMStegiii»
    (24.12.2026)."""
    import numpy as np
    klein = dunkel & ~_geweitet(_lange_laeufe(dunkel, breit + 1)
                                | _lange_laeufe(dunkel.T, hoch + 1).T, 3)
    reihen: list[tuple[int, int, int, float]] = []
    # Je Streifen von vier Zeilen, damit eine wellige Reihe nicht abreisst.
    for beginn in (0, 2):
        h = (dunkel.shape[0] - beginn) // 4
        streifen = klein[beginn:beginn + 4 * h].reshape(h, 4, -1).any(axis=1)
        z, a, e = _kanten(streifen)
        if len(z) < _PUNKT_FOLGE:
            continue
        mitte = (a + e) / 2
        schritt = np.where(z[1:] == z[:-1], mitte[1:] - mitte[:-1], -99.0)
        gleich = ((np.abs(schritt[1:] - schritt[:-1]) <= 3) & (schritt[1:] > 0)
                  & (schritt[1:] <= _PUNKT_ABSTAND))
        if weit:
            gleich &= schritt[1:] >= 1.9 * (e - a)[1:-1]
        wechsel = np.diff(np.pad(gleich, 1).astype(np.int8))
        for i, j in zip(np.nonzero(wechsel == 1)[0], np.nonzero(wechsel == -1)[0], strict=True):
            if j - i >= _PUNKT_FOLGE - 2:
                reihen.append((beginn + 4 * int(z[i]), int(a[i]), int(e[j + 1]),
                               float((mitte[j + 1] - mitte[i]) / (j + 1 - i))))
    weg = np.zeros(dunkel.shape, bool)
    if len(reihen) > _PUNKT_REIHEN:
        return weg                  # ein Raster oder Muster, kein Formular
    for oben, von, bis, takt in reihen:
        _eine_reihe(dunkel, weg, (oben, von, bis, takt), breit, hoch)
    return weg


def _eine_reihe(dunkel: Any, weg: Any, reihe: tuple[int, int, int, float],
                breit: int, hoch: int) -> None:
    """Eine Reihe in `weg` eintragen, wenn es wirklich Punkte sind: ganze,
    freistehende Flecken, alle gleich gross und nicht hoeher als breit. Fuesse
    und Striche kleiner Buchstaben stehen auch in gleichem Abstand."""
    import numpy as np
    oben, von, bis, takt = reihe
    y0, y1 = max(oben - 20, 0), min(oben + 24, dunkel.shape[0])
    x0 = max(int(von - 30 * takt), 0)
    x1 = min(int(bis + 30 * takt) + 1, dunkel.shape[1])
    feld_ = dunkel[y0:y1, x0:x1]
    gross = _lange_laeufe(feld_, breit + 1) | _lange_laeufe(feld_.T, hoch + 1).T
    for _ in range(12):             # alles, was an etwas Grossem haengt
        weiter = _geweitet(gross, 2) & feld_
        if (weiter == gross).all():
            break
        gross = weiter
    frei = feld_ & ~gross
    band = slice(max(oben - 4 - y0, 0), oben + 8 - y0)
    kante = np.diff(np.pad(frei[band].any(axis=0), 1).astype(np.int8))
    a, e = np.nonzero(kante == 1)[0], np.nonzero(kante == -1)[0]
    hoehen = np.array([frei[:, i:j].any(axis=1).sum() for i, j in zip(a, e, strict=True)], int)
    ganz = (e - a >= 3) & (hoehen >= 3)         # ohne die Kruemel vom JPEG
    a, e, hoehen = a[ganz], e[ganz], hoehen[ganz]
    mitte = (a + e) / 2
    drin = (mitte >= von - x0 - 1) & (mitte <= bis - x0 + 1)
    if drin.sum() < _PUNKT_FOLGE:
        return
    breite, hoehe = float(np.median((e - a)[drin])), float(np.median(hoehen[drin]))
    passt = (np.abs(e - a - breite) <= 3) & (np.abs(hoehen - hoehe) <= 3)
    if passt[drin].mean() < 0.85 or hoehe > 1.3 * breite + 2:
        return
    # Neben der Reihe, unter den Buchstaben, nur im Takt: sonst fielen die
    # Punkte in «14.03.1978» mit weg.
    versatz = np.abs((mitte - mitte[drin][0] + takt / 2) % takt - takt / 2)
    nimm = drin | ((versatz <= 3) & (np.abs(e - a - breite) <= 4))
    maske = np.zeros_like(frei)
    for i, j in zip(a[nimm], e[nimm], strict=True):
        maske[band, i:j] = frei[band, i:j]
    weg[y0:y1, x0:x1] |= _geweitet(maske, 2) & ~gross


def _einzelne_kaestchen(grau: Any, dunkel: Any, striche: list[tuple[int, int, int]] | None) -> Any:
    """Die Raender einzeln stehender Kaestchen, eines je Buchstabe. Ihre Linien
    sind so kurz wie ein grosser Buchstabe; erst eine Reihe gleicher Kaestchen
    in gleichem Abstand macht sie erkennbar."""
    import numpy as np

    from core.dokumente import kaestchen
    weg = np.zeros(grau.shape, bool)
    s, a, e = _laeufe(dunkel.T)
    lang = e - a >= _LINIE_KASTEN
    s, a, e = s[lang], a[lang], e[lang]
    if striche is None or len(s) < 8:
        return weg
    z, a2, e2 = _laeufe(dunkel)
    lang = (e2 - a2 >= _LINIE_KASTEN) & (e2 - a2 < _LINIE_QUER)
    z, a2, e2 = z[lang], a2[lang], e2[lang]
    nah = _geweitet(_gemalt(grau.shape, z, a2, e2), 4)
    rand = nah[np.maximum(a - 1, 0), s] & nah[np.minimum(e, grau.shape[0] - 1), s]
    neu = list(zip(s[rand].tolist(), a[rand].tolist(), e[rand].tolist(), strict=True))
    for r in kaestchen.reihen(neu):
        striche += [n for n in neu if abs(n[1] - r.oben) <= 8 and abs(n[2] - r.unten) <= 8]
        x0, x1 = r.kaesten[0][0] - 8, r.kaesten[-1][1] + 8
        hier = rand & (abs(a - r.oben) <= 8) & (abs(e - r.unten) <= 8) & (s >= x0) & (s <= x1)
        weg |= _als_maske(grau.T, s[hier], a[hier], e[hier]).T
        hier = (a2 >= x0) & (e2 <= x1) & ((abs(z - r.oben) <= 8) | (abs(z - r.unten) <= 8))
        weg |= _als_maske(grau, z[hier], a2[hier], e2[hier])
    return weg


def ohne_linien(pix: Any, striche: list[tuple[int, int, int]] | None = None) -> Any:
    """Das graue Pixmap ohne die Linien von Tabellen und Formularen. Mit ihnen
    haelt Tesseract die Tabelle fuer ein Bild: von 25 Zeilen las es eine, und
    brauchte dafuer sechsmal so lang (24.12.2026). In `striche` kommen die kurzen
    senkrechten zwischen zwei waagrechten Linien (x, oben, unten)."""
    import numpy as np
    import pymupdf
    grau = feld(pix)
    if min(grau.shape) < 8:
        return pix
    grund = _grund(grau)
    dunkel = grau < 0.85 * grund
    z, a, e = _laeufe(dunkel)
    lang = e - a >= _LINIE_QUER
    quer = _als_maske(grau, z[lang], a[lang], e[lang])
    s, a, e = _laeufe(dunkel.T)
    lang = e - a >= _LINIE_HOCH
    if quer.any():
        nah = quer.copy()
        for i in range(1, 5):
            nah[i:] |= quer[:-i]
            nah[:-i] |= quer[i:]
        h = grau.shape[0]
        kurz = (e - a >= _LINIE_KASTEN) & nah[np.maximum(a - 1, 0), s] & nah[np.minimum(e, h - 1), s]
        lang |= kurz
        if striche is not None:
            striche += zip(s[kurz].tolist(), a[kurz].tolist(), e[kurz].tolist(), strict=True)
    hoch = _als_maske(grau.T, s[lang], a[lang], e[lang]).T
    weg = quer | hoch | _einzelne_kaestchen(grau, dunkel & ~quer & ~hoch, striche)
    weg |= _punktreihen(dunkel, _PUNKT_BREIT, _PUNKT_HOCH, False)
    # Strenger als oben: in einem blassen Scan fliessen die Punkte sonst zusammen.
    # Bei 0,45 fielen Buchstaben von 4 Punkt mit weg.
    weg |= _punktreihen((grau < 0.6 * grund) & ~weg, _PUNKT_GROB, _PUNKT_GROB, True)
    if not weg.any():
        return pix
    neu = np.where(weg, grund.clip(0, 255), grau).astype(np.uint8)
    return pymupdf.Pixmap(pymupdf.csGRAY, pix.width, pix.height, neu.tobytes(), 0)


def _dunkle_punkte(grau: Any) -> tuple[Any, Any]:
    import numpy as np
    grund = np.maximum(_grund(grau), 1.0)
    dunkel = grau < 0.7 * grund
    if dunkel.mean() > 0.5:         # helle Schrift auf dunklem Grund
        dunkel = ~dunkel
    ys, xs = np.nonzero(dunkel)
    schritt = max(1, len(ys) // _PUNKTE_HOECHSTENS)
    ys, xs = ys[::schritt].astype(np.float32), xs[::schritt].astype(np.float32)
    # Innerhalb des Bildpunkts gestreut, jedes Mal gleich: auf ganzen Zahlen
    # ergibt eine Drehung um 45 Grad ein Raster, das schaerfer aussieht als
    # jede Zeile (Foto mit 18 Grad als 45 gelesen, 24.12.2026).
    streu = np.random.default_rng(0).random((2, len(ys)), dtype=np.float32)
    return ys + streu[0], xs + streu[1]


def _schaerfe(ys: Any, xs: Any, winkel: float) -> float:
    """Wie deutlich sich Zeilen und Zwischenraeume abheben, wenn die Seite um
    `winkel` Grad gedreht waere: am groessten, wenn die Zeilen liegen."""
    import numpy as np
    w = np.deg2rad(winkel)
    lage = ys * np.cos(w) + xs * np.sin(w)
    zahl = np.bincount((lage - lage.min()).astype(np.int64)).astype(np.float64)
    return float((np.diff(zahl) ** 2).sum()) / max(len(ys), 1)


def _schieflage(ys: Any, xs: Any, bis: float = _SCHIEF_BIS) -> tuple[float, float]:
    """(Winkel, Schaerfe) der Zeilen, erst grob, dann auf ein Zehntelgrad."""
    grob = [i * 0.5 for i in range(int(-bis * 2), int(bis * 2) + 1)]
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
    ys, xs = _dunkle_punkte(feld(pix))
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
    ys, xs = _dunkle_punkte(feld(pix))
    if len(ys) < 50:
        return [0.0]
    liegend, a = _schieflage(ys, xs)
    stehend, b = _schieflage(-xs, ys)

    def beide(winkel: float, y: Any, x: Any, dazu: float) -> list[float]:
        # Bei einem unsicheren Winkel auch die beste fast gerade Lage, jede
        # auch auf dem Kopf.
        lagen = [winkel]
        if abs(winkel) > SCHIEF_UNSICHER:
            lagen.append(_schieflage(y, x, SCHIEF_UNSICHER)[0])
        return [w + dazu for w in lagen] + [w + dazu + 180 for w in lagen]

    waagrecht = beide(liegend, ys, xs, 0.0)
    senkrecht = beide(stehend, -xs, ys, 90.0)
    return senkrecht + waagrecht if b > 1.3 * a else waagrecht + senkrecht


# Unter dieser Breite (Punkt, bei einem Bild 16 Bildpunkte) hat eine Zeile
# keinen Platz fuer ein Wort.
_ZEILE_MINDESTENS = 8.0


def unsicher(winkel: float) -> bool:
    """Weder ungefaehr waagrecht noch senkrecht: so eine Lage gilt nur, wenn
    sie klar lesbaren Text ergibt. Sonst kaeme bei einer Zeichnung Zeichensalat
    zurueck statt der Auskunft, dass kein Text zu lesen ist."""
    return abs((winkel + 45) % 90 - 45) > SCHIEF_UNSICHER


def moegliche(winkel: list[float], rahmen: Any) -> list[float]:
    """Die Lagen, in denen eine Zeile Platz hat. Ein Zierstreifen von 2140 mal
    11 Bildpunkten wurde bis 3.1.0 auch quer gelesen: zehn Sekunden fuer
    Zeilen, die hoechstens zwei Zeichen lang sein koennten (Meldung
    23.12.2026). Waagrecht liest die Texterkennung in so einem Streifen sehr
    wohl Text, schon ab 6 Bildpunkten Hoehe; ausgelassen wird er deshalb nie."""
    if min(rahmen.width, rahmen.height) >= _ZEILE_MINDESTENS:
        return winkel
    liegend = rahmen.width >= rahmen.height
    passend = [w for w in winkel if (abs((w + 90) % 180 - 90) < 45) == liegend]
    return passend or winkel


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


def _nachbarn(woerter: list[Any]) -> list[bool]:
    """Je Wort: steht auf derselben Zeile ein gleich hohes dicht daneben?"""
    kaesten = [(w[0], (w[1] + w[3]) / 2, w[2], w[3] - w[1]) for w in woerter]
    return [any(k != i and abs(m - mitte) < 0.3 * hoch and 0.6 * hoch < h < 1.6 * hoch
                and min(abs(a - x1), abs(x0 - b)) < 2.5 * hoch
                for k, (a, m, b, h) in enumerate(kaesten))
            for i, (x0, mitte, x1, hoch) in enumerate(kaesten)]


def _uebereinander(woerter: list[Any]) -> bool:
    """Lauter kurze Stuecke, und zwei davon liegen aufeinander: «St» und «ms», das
    eine so gross wie das ganze Foto (25.12.2026). Echte Woerter tun das nie, auch
    schraeg nicht: dort ueberdecken sich zwei Zeilen zu gut einem Drittel. Ist
    eines viel kleiner, kann es ein Name neben Rauschen sein."""
    def auf(a: Any, b: Any) -> bool:
        breit, hoch = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
        klein, gross = sorted(w[3] - w[1] for w in (a, b))
        flaeche = min((w[2] - w[0]) * (w[3] - w[1]) for w in (a, b))
        return gross < 4 * klein and max(0.0, breit) * max(0.0, hoch) > 0.45 * flaeche
    return (all(len(w[4]) <= 3 for w in woerter)
            and any(auf(a, b) for i, a in enumerate(woerter) for b in woerter[:i]))


def verstreut(woerter: list[Any]) -> bool:
    """Liegen die gelesenen Stuecke kreuz und quer wie in Bildrauschen? In
    Schrift hat fast jedes Wort einen gleich hohen Nachbarn auf seiner Zeile.
    Gemessen am 25.12.2026: Listen, Zahlen, Kuerzel und Initialen 0,90 bis 1,0,
    40 Lesungen koerniger Fotos 0 bis 0,64. `woerter` wie `extractWORDS`."""
    if not woerter:
        return False
    if len(woerter) < 5:
        # Zu wenige zum Zaehlen: nur einzelne Zeichen, keines neben dem anderen.
        # Ein Name hat mehr, und «SG 12» oder «A. M.» stehen nebeneinander.
        return (all(sum(c.isalnum() for c in w[4]) <= 2 for w in woerter)
                and not any(_nachbarn(woerter))) or _uebereinander(woerter)
    if sum(sum(c.isalnum() for c in w[4]) <= 2 for w in woerter) < 0.5 * len(woerter):
        return False
    return sum(_nachbarn(woerter)) < 0.75 * len(woerter)


def nur_rauschen(woerter: list[Any]) -> bool:
    """`verstreut`, und kein Stueck koennte ein Name oder eine Nummer sein
    («n BEL EN Gir A vd > PA + King ar» aus einem Portraet, 25.12.2026). Im
    Zweifel ist es Text: ein Wort ab fuenf Buchstaben genuegt, ob ueblich oder
    nicht («Imhoof»), und eines mit vier, wenn es nicht kleiner ist als die
    uebrigen. Sonst bliebe das Namensschild im Foto stehen, ohne Meldung."""
    return verstreut(woerter) and not wortaehnlich(woerter)


def wortaehnlich(woerter: list[Any]) -> list[Any]:
    """Die Stuecke, die ein Name oder eine Nummer sein koennten (`nur_rauschen`)."""
    mitte = sorted(w[3] - w[1] for w in woerter)[len(woerter) // 2]

    def echt(w: Any) -> bool:
        if re.search(r"\d{3}|\d[.:/]\d|@", w[4]):
            return True
        teile = [t for t in _WORT.findall(w[4]) if t.isupper() or t.islower() or t.istitle() or _MAC.fullmatch(t)]
        lang = max(map(len, teile), default=0)
        return lang >= 5 or (lang == 4 and w[3] - w[1] >= mitte)
    return [w for w in woerter if echt(w)]


def menge(text: str) -> float:
    """Wie viele Zeichen in ueblichen Woertern und Zahlen stehen. Anders als
    `guete` zaehlt, wie viel gelesen wurde: ein Bruchstueck gewinnt nicht."""
    return sum(len(s) * _wortwert(s) for s in text.split())


# So viel besser muss eine gedrehte Lage sein als die aufrechte: die meisten
# Bilder stehen richtig, und seltene Namen haben unuebliche Buchstabenpaare.
VORSPRUNG = 0.3

# Ab diesem Wert steht die Lage fest, ohne die anderen zu lesen.
KLAR = 1.0

# Eine Liste aus Namen und Zahlen erreicht `KLAR` nie, so richtig sie gelesen
# ist. Gemessen am 24.12.2026 an ganzen Seiten: richtig herum 0,52 bis 1,49,
# in falscher Lage hoechstens 0,38; reine Zahlen 0,42 und 0,34.
_LANG, _LANG_KLAR = 300, 0.48


def steht_fest(text: str) -> bool:
    """Ist die fast aufrechte Lage richtig, ohne die anderen zu lesen?"""
    wert = guete(text)
    return wert + VORSPRUNG > KLAR or (len(text) >= _LANG and wert >= _LANG_KLAR)
