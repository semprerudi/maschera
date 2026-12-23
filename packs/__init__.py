"""Pack-Loader (SPEC §12). Ein Pack traegt die gesamte Laenderlogik.

    from packs import load_pack
    PACK = load_pack()              # der aktive Pack, sonst VORGABE
"""

from __future__ import annotations

import importlib
import os
from collections.abc import Callable
from pathlib import Path
from types import ModuleType
from typing import Any, Protocol


class Pack(Protocol):
    """Die Schnittstelle eines Packs, wie der Kern sie benutzt (seit 2.7.0).

    Ein Adaptermodul (`packs/<name>/adapter.py`) erfuellt sie; `specs/04`
    beschreibt sie. Als Typ fuer `pack`-Parameter im Kern, damit sichtbar
    ist, was ein zweiter Pack liefern muss.
    """
    NAME: str
    PACK_DIR: Path
    SPRACHEN: tuple[str, ...]

    def get_tags(self) -> tuple[Any, ...]: ...
    def get_labels(self) -> tuple[str, ...]: ...
    def get_label_hash(self) -> str: ...
    def get_bezeichnungen(self, sprache: str = "de") -> dict[str, str]: ...
    def get_actions(self) -> dict[str, str]: ...
    def get_thresholds(self) -> dict[str, float]: ...
    def get_placeholders(self) -> dict[str, str]: ...
    def get_gruppen(self) -> dict[str, list[str]]: ...
    def get_validators(self) -> dict[str, Callable[[str], bool]]: ...
    def get_generators(self) -> dict[str, Callable[..., Any]]: ...
    def get_injector(self) -> ModuleType: ...
    def get_nachbearbeitung(self) -> dict[str, frozenset[str]]: ...
    def get_texterkennung(self) -> dict[str, Any]: ...
    def get_oberflaeche(self) -> dict[str, Any]: ...
    def validate(self) -> list[str]: ...


# Der Name des mitgelieferten Packs steht HIER und sonst nirgends im Code
# (seit 2.8.0, Gemini Ge4, Opus G2). Dienst, Fenster und Werkzeuge nehmen
# ihn ueber `aktiv()`; `tests/test_pack.py` weist ein festes `"ch"`
# ausserhalb von `packs/` zurueck.
VORGABE = "ch"

# Ein Pack ist ein Ordner mit `adapter.py`. Gefunden, nicht aufgezaehlt: ein
# zweiter Pack braucht keine Codeaenderung hier.
_HIER = Path(__file__).resolve().parent
AVAILABLE = tuple(sorted(
    (d.name for d in _HIER.iterdir()
     if d.is_dir() and (d / "adapter.py").is_file()),
    key=lambda n: (n != VORGABE, n)))


def aktiv() -> str:
    """Der Pack dieses Laufs ohne eigene Angabe: `MASCHERA_PACK`, sonst
    `VORGABE`. Dieselbe Variable liest `app/wsgi.py`."""
    return os.environ.get("MASCHERA_PACK") or VORGABE


def load_pack(name: str | None = None) -> ModuleType:
    """Den Adapter eines Packs laden; ohne Namen den aktiven."""
    if name is None:
        name = aktiv()
    if name not in AVAILABLE:
        raise ValueError(f"unbekannter Pack {name!r}, verfügbar: {AVAILABLE}")
    return importlib.import_module(f"packs.{name}.adapter")
