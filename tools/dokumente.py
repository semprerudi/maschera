"""Verweis: der Dokumentleser liegt seit 2.7.0 in `core/dokumente/` (seit 2.8.0 ein Paket).

Der Dienst braucht ihn und importiert nichts aus `tools/` (Gesamtanalyse
1.12.2026, G1). Die Werkzeuge und Pruefungen, die `import dokumente` mit
`tools/` im Suchpfad schreiben, bekommen hier DASSELBE Modulobjekt, nicht
eine Kopie: so wirkt auch ein Austausch einzelner Namen in einer Pruefung.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core import dokumente as _dokumente

sys.modules[__name__] = _dokumente
