"""Die Antwortformen der Schnittstelle, als Typen (seit 2.9.0, O8-G10).

Bis 2.8 waren die Antworten freie `dict`. Eine Umbenennung eines Feldes fiel
erst in `tests/test_oberflaeche.js` oder beim Anwender auf. Jetzt prueft mypy
die Stellen, die eine Antwort bauen, gegen diese Formen, und
`tests/test_api.py` vergleicht die Schluessel einer echten Antwort mit ihnen.
Massgeblich bleibt `specs/07_api.md`; diese Datei ist seine Form im Code.
"""

from __future__ import annotations

from typing import Any, TypedDict

# Ein Hinweis hat seine Form an EINEM Ort, `core.hinweise.Hinweis`
# (seit 2.9.0). Vorher stand hier ein freies `dict[str, Any]` und dort keine
# Form; der Kommentar verwies auf `dienst_hilfen.hinweis`, das es nicht gibt.
from core.hinweise import Hinweis

__all__ = ["Hinweis", "Kennzahlen", "MaskierAntwort", "Spanne", "Verworfen",
           "ZurueckAntwort", "ZustandAntwort"]


class Spanne(TypedDict):
    tag: str
    start: int
    end: int
    platzhalter: str | None
    klartext: bool
    quelle: str
    vertrauen: float | None
    bspd: bool
    budget: Any
    zeile: int


class Verworfen(TypedDict):
    tag: str
    text: str
    grund: str


class Kennzahlen(TypedDict):
    zeichen: int
    maskiert: int
    anteil: float
    fundstellen: int
    woerterbucheintraege: int
    dauer_ms: int


class MaskierAntwort(TypedDict):
    """`POST /api/anonymisieren`."""
    maskiert: str
    original: str
    spans: list[Spanne]
    woerterbuch: dict[str, str]
    verworfen: list[Verworfen]
    hinweise: list[Hinweis]
    ohne: list[str]             # Typen, die dieser Lauf lesbar liess
    kennzahlen: Kennzahlen


class ZurueckAntwort(TypedDict):
    """`POST /api/zurueckwandeln`."""
    text: str
    ersetzt: int
    nicht_gefunden: list[str]
    hinweise: list[Hinweis]


class ZustandAntwort(TypedDict):
    """`GET /api/zustand`."""
    dienst: str
    version: str
    pack: str
    label_hash: str
    tags: int
    modell: str | None
    ohne_modell: bool
    max_mb: int
    formate: list[str]
    formate_alt: list[str]
    hinweise: list[Hinweis]
    lokal: bool
    paket: str
    system: str
    python: str
    rechnet: dict[str, Any] | None
    ereignisse: list[Any]
    vorgaben: dict[str, Any]
    schnittstelle_schalter: bool
    meldungen: bool
    teststufe: bool
