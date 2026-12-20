"""Was die Nachlese findet: abbrechen oder melden (seit 3.0.0-test.26).

Bis 3.0.0-test.25 gab es keine Datei, sobald die Nachlese in der fertigen
Datei noch einen Wert fand. Entscheid des Anwenders vom 15.12.2026:

    «Wir geben in jedem Fall das File wieder zurück und warnen den User,
    was darin nicht maskiert werden konnte. Nichts tun und nichts liefern
    ist keine Option. Die Verantwortung für die maskierten Daten ist beim
    User nicht bei Maschera.»

Deshalb zwei Arten. Ohne `melden()` bricht ein Befund ab wie bisher (die
Kommandozeile und jeder direkte Aufruf). Innerhalb von `melden()` wird er
gesammelt, die Datei entsteht, und der Aufrufer sagt dem Anwender, was
stehen blieb: Platzhalter und Teil der Datei, nie der Wert.
"""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from typing import Any, Iterator

from core.hinweise import Abbruch

_ZIEL: ContextVar[list[dict[str, Any]] | None] = ContextVar("nachlese_ziel", default=None)


@contextmanager
def melden() -> Iterator[list[dict[str, Any]]]:
    """Befunde sammeln statt abbrechen; die Liste fuellt sich im Block."""
    liste: list[dict[str, Any]] = []
    marke = _ZIEL.set(liste)
    try:
        yield liste
    finally:
        _ZIEL.reset(marke)


def sammelt() -> bool:
    """Ob gerade gesammelt wird; geht an den Kindprozess (`leser.py`)."""
    return _ZIEL.get() is not None


def uebernehmen(liste: list[dict[str, Any]]) -> None:
    """Befunde aus dem Kindprozess in die eigene Liste."""
    for e in liste or []:
        befund("", str(e.get("schluessel", "")), **dict(e.get("werte") or {}))


def befund(satz: str, schluessel: str, **werte: Any) -> None:
    """Ein Wert steht noch in der Datei. Bricht ab, ausser in `melden()`."""
    ziel = _ZIEL.get()
    if ziel is None:
        raise Abbruch(satz, schluessel=schluessel, **werte)
    eintrag = {"schluessel": schluessel, "werte": werte}
    if eintrag not in ziel:
        ziel.append(eintrag)
