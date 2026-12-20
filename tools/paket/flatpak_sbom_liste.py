#!/usr/bin/env python3
"""Paketfassungen fuer die SBOM des Flatpak.

    python tools/paket/flatpak_sbom_liste.py --aus sbom/flatpak/requirements.txt

Seit 3.0.0 (Gegenpruefung Gemini 12.12.2026, G21). Die anderen Pakete
bekommen ihre SBOM aus dem, was eingepackt wurde; das Flatpak installiert
genau die Dateien aus `flatpak-python-deps.json`, jede mit Pruefsumme. Aus
ihren Namen entsteht eine Anforderungsliste (`name==fassung`), die syft im
Job `release` liest. Weniger als `MINDESTENS` Eintraege bricht ab: eine
fast leere SBOM saehe aus wie eine kleine.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

QUELLE = Path(__file__).with_name("flatpak-python-deps.json")
MINDESTENS = 10
# Rad: name-fassung-…whl; Quellpaket: name-fassung.tar.gz
_NAME = re.compile(r"^(?P<n>[A-Za-z0-9_.]+?)-(?P<v>[0-9][^-]*?)(?:-.*\.whl|\.tar\.gz|\.zip)$")


def liste(quelle: Path = QUELLE) -> list[str]:
    daten = json.loads(quelle.read_text(encoding="utf-8"))
    aus = set()
    for s in daten.get("sources", []):
        datei = str(s.get("url", "")).rsplit("/", 1)[-1]
        m = _NAME.match(datei)
        if m is None:
            raise SystemExit(f"Unbekannte Quelle im Flatpak: {datei!r}")
        name = re.sub(r"[-_.]+", "-", m["n"]).lower()
        aus.add(f"{name}=={m['v']}")
    if len(aus) < MINDESTENS:
        raise SystemExit(f"Nur {len(aus)} Pakete; die SBOM waere falsch")
    return sorted(aus)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--aus", type=Path, required=True)
    a = p.parse_args()
    a.aus.parent.mkdir(parents=True, exist_ok=True)
    zeilen = liste()
    a.aus.write_text("\n".join(zeilen) + "\n", encoding="utf-8")
    print(f"{len(zeilen)} Pakete nach {a.aus}", file=sys.stderr)


if __name__ == "__main__":
    main()
