"""Viele Werte in einem Text finden, ohne den Text je Wert neu abzusuchen.

Eine Tabelle mit 10 000 Zeilen hat ueber 20 000 Werte. Je Wert ein Suchlauf
durch den ganzen Text dauerte Minuten (gemessen 23.12.2026). Hier geht ein
einziger Lauf ueber die Woerter des Texts und folgt ihnen in einem Baum, dessen
Aeste die Woerter der Werte sind. Das genuegt, weil Werte nur an Wortgrenzen
gelten: jedes Wort eines Werts steht im Text als ganzes Wort. Alle Woerter und
nicht nur das erste: sonst traefe jede Telefonnummer mit «079» jede andere. Das
Muster des Werts entscheidet danach an dieser einen Stelle (Leerraum, Punkte);
gefunden wird dasselbe wie mit `re.finditer`.
"""
from __future__ import annotations

import re
from collections.abc import Iterable, Iterator, Mapping
from functools import cached_property, lru_cache

# Was ein Wort ausmacht: beim Erkennen gehoert `_` dazu, in Dateien nicht.
MIT_STRICH = r"\w"
OHNE_STRICH = r"[^\W_]"


class _Ast:
    """Eine Stelle im Wortbaum: wie es weitergeht und welche Werte hier enden,
    je mit dem Abstand vom Anfang des Werts zu seinem ersten Wort."""

    __slots__ = ("weiter", "enden")

    def __init__(self) -> None:
        self.weiter: dict[str, _Ast] = {}
        self.enden: list[tuple[int, int]] = []


class Suchplan:
    """Die Werte als Wortbaum. Die Nummer eines Werts ist seine Stelle in
    `werte`; die Reihenfolge bestimmt der Aufrufer."""

    def __init__(self, werte: Iterable[str], zeichen: str = OHNE_STRICH, leerraum: bool = True) -> None:
        self._zeichen = zeichen
        self._wort = re.compile(zeichen + "+")
        self._kerne: list[str] = []
        self._muster: dict[int, re.Pattern[str]] = {}
        self._wurzel = _Ast()
        self._ohne_wort: list[tuple[int, str]] = []     # nur Zeichen: «***»
        for nr, wert in enumerate(werte):
            teile = wert.split() if leerraum else [wert]
            self._kerne.append(r"\s+".join(re.escape(t) for t in teile))
            if not teile or not teile[0]:
                continue
            erstes = self._wort.search(teile[0])
            if erstes is None:
                self._ohne_wort.append((nr, teile[0]))
                continue
            ast = self._wurzel
            for wort in self._wort.findall(wert):
                ast = ast.weiter.setdefault(wort, _Ast())
            ast.enden.append((nr, erstes.start()))      # «+41 …»: eins davor

    def _muster_zu(self, nr: int) -> re.Pattern[str]:
        muster = self._muster.get(nr)
        if muster is None:
            z = self._zeichen
            muster = self._muster[nr] = re.compile(f"(?<!{z}){self._kerne[nr]}(?!{z})")
        return muster

    def treffer(self, text: str) -> Iterator[tuple[int, list[tuple[int, int]]]]:
        """Je Wert, der vorkommt: seine Nummer (aufsteigend) und alle Stellen."""
        stellen: dict[int, list[int]] = {}
        woerter = [(m.start(), m[0]) for m in self._wort.finditer(text)]
        for i, (ort, wort) in enumerate(woerter):
            ast, j = self._wurzel.weiter.get(wort), i
            while ast is not None:
                for nr, davor in ast.enden:
                    if ort >= davor:
                        stellen.setdefault(nr, []).append(ort - davor)
                j += 1
                ast = ast.weiter.get(woerter[j][1]) if j < len(woerter) else None
        ohne = {nr for nr, anfang in self._ohne_wort if anfang in text}
        for nr in sorted(ohne.union(stellen)):
            muster = self._muster_zu(nr)
            aus: list[tuple[int, int]] = []
            if nr in ohne:
                aus = [m.span() for m in muster.finditer(text)]
            for ort in stellen.get(nr, ()):
                if (not aus or ort >= aus[-1][1]) and (t := muster.match(text, ort)):
                    aus.append(t.span())
            if aus:
                yield nr, aus

    def kommt_vor(self, text: str) -> bool:
        return next(self.treffer(text), None) is not None


class Werte(dict[str, str]):
    """Ein Woerterbuch (Platzhalter -> Wert), das sich nicht mehr aendert und
    seinen Suchplan behaelt. Je Attribut einer Tabelle wird einmal gesucht; schon
    das Woerterbuch jedes Mal zu vergleichen, kostete dort Minuten."""

    # Fuer `dokumente/karte.py`: dieselben Werte, wie sie in Attributen gelten.
    attribute: tuple[Werte, Werte] | None = None

    def _fest(self, *_a: object, **_k: object) -> None:
        raise TypeError("Werte aendert sich nicht; ein neues Woerterbuch bauen")

    __setitem__ = __delitem__ = update = pop = popitem = clear = setdefault = _fest  # type: ignore[assignment]

    @cached_property
    def reihe(self) -> list[tuple[str, str]]:
        """Der laengste Wert zuerst, ohne leere; bei gleicher Laenge der ohne
        Umbruch. Stand eine Nummer im PDF ueber zwei Zeilen, kaeme sie sonst in
        der Textdatei daneben mit einem Umbruch zurueck."""
        return sorted(((ph, w) for ph, w in self.items() if w.strip()), key=lambda x: (-len(x[1]), "\n" in x[1]))

    @cached_property
    def _plaene(self) -> dict[bool, Suchplan]:
        return {}

    def plan(self, leerraum: bool) -> Suchplan:
        if leerraum not in self._plaene:
            self._plaene[leerraum] = Suchplan((w for _, w in self.reihe), leerraum=leerraum)
        return self._plaene[leerraum]


@lru_cache(maxsize=8)
def _gemerkt(paare: tuple[tuple[str, str], ...]) -> Werte:
    return Werte(paare)


def fest(woerterbuch: Mapping[str, str]) -> Werte:
    """Als `Werte`. Auch wer ein gewoehnliches Woerterbuch mitbringt, baut die
    Muster nicht bei jedem Aufruf neu, bezahlt aber jedes Mal den Vergleich."""
    return woerterbuch if isinstance(woerterbuch, Werte) else _gemerkt(tuple(woerterbuch.items()))
