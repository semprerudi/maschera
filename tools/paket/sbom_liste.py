#!/usr/bin/env python3
"""Paketfassungen fuer die SBOM aus dem, was PyInstaller eingepackt hat.

    python tools/paket/sbom_liste.py --arbeit dist/windows-bau/arbeit \\
        --aus pakete-windows.txt

Seit 2.8.0 (Gesamtanalyse G9, Gemini Ge13). Vorher hielt `pakete.yml` die
Bauumgebung fest (`pip freeze`): darin standen auch PyInstaller, pip und
alles, was nur zum Bauen da war, und es fehlte der Nachweis, dass ein
Paket wirklich im Installationsprogramm liegt.

Jetzt: PyInstaller schreibt in seinen Arbeitsordner Inhaltsverzeichnisse
(`*.toc`), die jede eingepackte Datei mit ihrem Quellpfad nennen. Ein
Python-Paket der Bauumgebung steht in der Liste, wenn mindestens eine
seiner Dateien (laut `RECORD`) darin vorkommt. Mit dabei ist deshalb auch
PyInstaller selbst: seine Laufzeit-Haken liegen im Paket.

Die Ausgabe ist eine Anforderungsliste (`name==fassung`), die syft im Job
`release` liest. Findet das Werkzeug weniger als `MINDESTENS` Pakete, bricht
es ab: eine fast leere SBOM sieht aus wie eine kleine, ist aber eine
falsche.
"""
from __future__ import annotations

import argparse
import importlib.metadata as md
import os
import re
import sys
from pathlib import Path

MINDESTENS = 10

# Ein Pfad in Anfuehrungszeichen, wie ihn `repr()` in die TOC-Dateien
# schreibt. Unter Windows mit verdoppelten Rueckstrichen.
_PFAD = re.compile(r"""(['"])((?:[A-Za-z]:)?[\\/][^'"]+?)\1""")


def _norm(pfad: str) -> str:
    return os.path.normcase(os.path.realpath(pfad))


def eingepackte_pfade(arbeit: Path) -> set[str]:
    """Jeder Quellpfad, der in einer TOC-Datei unter `arbeit` steht."""
    pfade: set[str] = set()
    for toc in arbeit.rglob("*.toc"):
        text = toc.read_text(encoding="utf-8", errors="replace")
        for _q, roh in _PFAD.findall(text):
            pfade.add(_norm(roh.replace("\\\\", "\\")))
    return pfade


def pakete(pfade: set[str]) -> dict[str, str]:
    """{name: fassung} jeder Verteilung mit mindestens einer Datei im Paket."""
    gefunden: dict[str, str] = {}
    for dist in md.distributions():
        name = dist.metadata["Name"]
        if not name or not dist.files:
            continue
        for datei in dist.files:
            if _norm(str(dist.locate_file(datei))) in pfade:
                gefunden[name] = dist.version
                break
    return gefunden


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--arbeit", type=Path, required=True,
                    help="der --workpath von PyInstaller")
    ap.add_argument("--aus", type=Path, required=True)
    a = ap.parse_args(argv)
    if not a.arbeit.is_dir():
        print(f"HALT  {a.arbeit} gibt es nicht: lief PyInstaller?", file=sys.stderr)
        return 1
    pfade = eingepackte_pfade(a.arbeit)
    gefunden = pakete(pfade)
    if len(gefunden) < MINDESTENS:
        print(f"HALT  nur {len(gefunden)} Pakete in {len(pfade)} Pfaden "
              f"gefunden: {sorted(gefunden)}", file=sys.stderr)
        return 1
    zeilen = [f"{n}=={v}" for n, v in sorted(gefunden.items(), key=lambda x: x[0].lower())]
    a.aus.write_text("\n".join(zeilen) + "\n", encoding="utf-8")
    print(f"{len(zeilen)} Pakete im Paket, aus {len(pfade)} Pfaden -> {a.aus}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
