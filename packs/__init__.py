"""Pack-Loader (SPEC §12). Ein Pack traegt die gesamte Laenderlogik.

    from packs import load_pack
    PACK = load_pack("ch")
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
    def get_generators(self) -> dict[str, Callable]: ...
    def validate(self) -> list[str]: ...

AVAILABLE = ("ch",)


def aktiv() -> str:
    """Der Pack dieses Laufs fuer Werkzeuge ohne eigene Angabe: `MASCHERA_PACK`,
    sonst `ch`. Dieselbe Variable liest `app/wsgi.py`."""
    return os.environ.get("MASCHERA_PACK", "ch")


def load_pack(name: str = "ch") -> ModuleType:
    if name not in AVAILABLE:
        raise ValueError(f"unbekannter Pack {name!r}, verfügbar: {AVAILABLE}")
    return importlib.import_module(f"packs.{name}.adapter")
