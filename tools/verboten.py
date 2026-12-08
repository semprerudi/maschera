"""Die Sperrmuster fuer alles, was veroeffentlicht wird: eine Quelle.

Gelesen von `tests/test_veroeffentlichung.py` (Dateien) und von
`tools/commitliste.py` (der Text des oeffentlichen Release-Commits). Bis
2.9.0 stand die Liste nur im Test; ein zweites Werkzeug haette sie
abgeschrieben, und die Abschrift waere bei der naechsten Ergaenzung
stehen geblieben.

Zwei Schichten: allgemeine Muster hier, die persoenlichen (Benutzer-,
Rechner- und Personennamen) in `VERBOTEN_INTERN.txt` im Projektstamm, das
nie veroeffentlicht wird. Gesucht wird ohne Ruecksicht auf Gross- und
Kleinschreibung.
"""
from __future__ import annotations

import re
from pathlib import Path

# muster | was es findet | warum es nicht ins Repository gehoert
ALLGEMEIN = [
    (r"/home/[a-z][a-z0-9_-]*/", "absoluter Heimatpfad — bei jedem anderen falsch"),
    (r"\b192\.168\.\d+\.\d+\b", "Adresse im Heimnetz"),
]


def interne_liste(wurzel: Path) -> tuple[list, dict] | None:
    """Muster und Zeilenausnahmen aus `VERBOTEN_INTERN.txt`.

    None, wenn die Datei fehlt (das oeffentliche Paket). Eine unlesbare Zeile
    oder eine Liste ohne Muster bricht ab: ein leerer Befund ist keine
    Entwarnung.
    """
    liste = wurzel / "VERBOTEN_INTERN.txt"
    if not liste.is_file():
        return None
    muster, ausnahmen = [], {}
    for zeile in liste.read_text(encoding="utf-8").splitlines():
        if not zeile.strip() or zeile.lstrip().startswith("#"):
            continue
        teile = zeile.split("\t")
        if teile[0] == "muster" and len(teile) == 3:
            muster.append((teile[1], teile[2]))
        elif teile[0] == "ausnahme" and len(teile) == 4:
            ausnahmen[(teile[1], teile[2])] = teile[3]
        else:
            raise SystemExit(f"ABBRUCH — unlesbare Zeile in {liste}: {zeile!r}")
    if not muster:
        raise SystemExit(f"ABBRUCH — {liste} traegt kein Muster. "
                         "Ein leerer Befund ist keine Entwarnung.")
    return muster, ausnahmen


def treffer(text: str, muster: list) -> list[tuple[str, str]]:
    """Jeder Treffer als (gefundener Text, Grund)."""
    return [(m.group(0), grund) for rx, grund in muster
            for m in re.finditer(rx, text, re.IGNORECASE)]
