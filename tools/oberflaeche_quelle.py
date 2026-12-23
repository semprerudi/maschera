"""Die Module der Oberflaeche, in der Reihenfolge von `index.html`.

Die Liste steht nur in `index.html`; wer den Quelltext der Oberflaeche
liest (Pruefungen, Katalog, Messung), holt ihn hier, damit es keine zweite
Liste gibt, die still veraltet.
"""
from __future__ import annotations

import re
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
_SKRIPT = re.compile(r'<script type="module" src="(js/[^"]+\.js)"></script>')


def js_dateien(wurzel: Path = WURZEL) -> list[Path]:
    """Die Teile, wie `index.html` sie nennt. Leer ist ein Fehler, kein Befund."""
    html = (wurzel / "app/static/index.html").read_text(encoding="utf-8")
    teile = [wurzel / "app/static" / s for s in _SKRIPT.findall(html)]
    if not teile:
        raise SystemExit("index.html laedt keine Teile aus app/static/js/")
    return teile


def js_text(wurzel: Path = WURZEL) -> str:
    """Alle Teile hintereinander."""
    return "\n".join(p.read_text(encoding="utf-8") for p in js_dateien(wurzel))
