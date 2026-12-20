"""Fortschritt beim Lesen und Schwaerzen von Seiten (seit 3.0.0-test.19).

Ein gescanntes PDF braucht je Seite eine Texterkennung, und beim Schwaerzen
laeuft sie zweimal: fuer die Karte der Zeichen und fuer die Nachlese. Vorher
wanderte der Balken dabei minutenlang ohne Aussage (Rueckmeldung 13.12.2026).

Gemeldet wird, was feststeht: die Zahl der Seiten eines Durchgangs, bevor er
beginnt. Ein Durchgang ist eine Schleife ueber die Seiten (`seiten()`); wie
viele es in einer Anfrage sind, sagt der Endpunkt (`lauf(..., anzahl)`). Der
Stand geht als Promille an denselben Melder wie die Fenster des Modells und
erscheint unter `/api/fortschritt`. Ohne `lauf()` tut `seiten()` nichts: die
Kommandozeile und die Tests rechnen ohne Anzeige.

⚠️ Gelesen und geschwaerzt wird in einem EIGENEN PROZESS
(`leser._prozess`). Dort gibt es keinen Melder; der Leser schreibt seine
Seiten als Zeilen mit `MARKE` auf stderr (`kind_kanal`), und der Dienst
reicht sie ueber `bruecke()` an den Lauf der Anfrage weiter. Ohne diesen Weg
kam von den Seiten nichts an (gemessen 13.12.2026).

Je Anfrage, nicht global: zwei Anfragen zugleich mischen ihre Seiten nicht.
Geschrieben wird nichts, und es stehen keine Inhalte darin, nur Zahlen.
"""
from __future__ import annotations

import threading
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from typing import TextIO

Melder = Callable[[int, int, str], None]

MARKE = "MASCHERA-SEITEN "

_lokal = threading.local()
_kanal: TextIO | None = None


class _Lauf:
    """Der Stand einer Anfrage. Ein Objekt und kein Fadenspeicher, damit der
    Faden, der den Leser abhoert, denselben Stand weiterfuehrt."""

    def __init__(self, melder: Melder, anzahl: int) -> None:
        self.melder, self.nr, self.anzahl = melder, 0, max(1, anzahl)
        self.sperre = threading.Lock()

    def seiten(self, von: int) -> Callable[[int], None]:
        with self.sperre:
            nr = self.nr
            self.nr += 1

        def melde(n: int) -> None:
            anteil = (nr + min(n, von) / von) / self.anzahl
            # Nie 1000: nach der letzten Seite kommt noch das Zusammensetzen.
            self.melder(min(999, int(anteil * 1000)), 1000, "seiten")
        melde(0)
        return melde


@contextmanager
def lauf(melder: Melder, aus: Callable[[], None], anzahl: int) -> Iterator[None]:
    """Fuer die Dauer einer Anfrage melden; `anzahl` Durchgaenge erwartet.
    Danach in jedem Fall `aus()`, sonst stuende die Anzeige auf «laeuft»."""
    _lokal.lauf = _Lauf(melder, anzahl)
    try:
        yield
    finally:
        _lokal.lauf = None
        aus()


def _still(n: int) -> None:
    return None


def seiten(von: int) -> Callable[[int], None]:
    """Beginnt einen Durchgang ueber `von` Seiten. Die Rueckgabe meldet,
    wie viele davon fertig sind."""
    if von <= 0:
        return _still
    kanal = _kanal
    if kanal is not None:
        kanal.write(f"{MARKE}S {von}\n")
        kanal.flush()

        def zeile(n: int) -> None:
            kanal.write(f"{MARKE}N {n}\n")
            kanal.flush()
        return zeile
    stand: _Lauf | None = getattr(_lokal, "lauf", None)
    return stand.seiten(von) if stand is not None else _still


def kind_kanal(strom: TextIO) -> None:
    """Im Leseprozess: Seiten als Zeilen auf `strom` statt an einen Melder."""
    global _kanal
    _kanal = strom


def bruecke() -> Callable[[str], None] | None:
    """Im Dienst, vor dem Start des Leseprozesses: nimmt dessen Zeilen (ohne
    `MARKE`) und fuehrt damit den Lauf DIESER Anfrage weiter. Ohne Lauf
    `None`."""
    stand: _Lauf | None = getattr(_lokal, "lauf", None)
    if stand is None:
        return None
    jetzt: list[Callable[[int], None]] = [_still]

    def weiter(zeile: str) -> None:
        teile = zeile.split()
        if len(teile) != 2 or not teile[1].isdigit():
            return
        if teile[0] == "S" and int(teile[1]) > 0:
            jetzt[0] = stand.seiten(int(teile[1]))
        elif teile[0] == "N":
            jetzt[0](int(teile[1]))
    return weiter
