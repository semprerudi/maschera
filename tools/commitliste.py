#!/usr/bin/env python3
"""Der Text des oeffentlichen Release-Commits: Baunummern und Aenderungen.

    python3 tools/commitliste.py X.Y.Z

Auf GitHub steht je Release ein Commit (`tools/github_ordner.fish neu`), die
interne Geschichte bleibt hier. Bis 2.9.0 trug er nur «MASCHERA X.Y.Z», und
wer wissen wollte, was dazwischen geschah, fand nichts (Strategiebericht
S19). Jetzt listet sein Text jeden internen Commit seit dem letzten Release:
die Zeile mit seiner Baunummer `vNNN`.

Die Grenze ist der juengste Commit, dessen Titel auf `, <seit>)` endet: so
tragen die Auslieferungs-Commits ihre Fassung (`(vNNN, X.Y.Z)`). Fehlt er,
bricht das Werkzeug ab, statt die ganze Geschichte zu liefern.

Jede Zeile laeuft durch die Sperrmuster aus `tools/verboten.py`, dieselben
wie fuer die Dateien. Trifft eines, steht dort nur die Baunummer mit dem
Satz, dass der Schritt intern beschrieben ist. Fehlt `VERBOTEN_INTERN.txt`,
bricht es ab: ohne die persoenliche Schicht ist nichts geprueft.
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL / "tools"))
from verboten import ALLGEMEIN, interne_liste, treffer  # noqa: E402

# Die Klammer am Ende des Titels, wenn sie eine Baunummer traegt:
# `(vNNN, X.Y.Z)`, `(vNNN)`, `(O8-G9, vNNN)`.
BAU = re.compile(r"\s*\(([^()]*\b(v\d+)\b[^()]*)\)\s*$")


def _bau(titel: str) -> int | None:
    m = BAU.search(titel)
    return int(m.group(2)[1:]) if m else None


def zeilen(seit: str, log: list[str], muster: list,
           nach_bau: int | None = None) -> list[str]:
    """`log`: Titel, der juengste zuerst. Ergebnis: Kopf, Leerzeile, Liste.

    `nach_bau` (seit 22.12.2026): die hoechste Baunummer im letzten
    oeffentlichen Commit. Dann ist die Grenze der juengste Commit mit dieser
    oder einer kleineren Nummer, nicht der Titel mit der Fassung: blieb die
    Fassung nach einem Release stehen, endete der juengste Commit selbst auf
    «, X.Y.Z)», und die Liste waere leer gewesen."""
    if nach_bau is not None:
        grenze = next((i for i, t in enumerate(log)
                       if (b := _bau(t)) is not None and b <= nach_bau), None)
    else:
        grenze = next((i for i, t in enumerate(log) if t.rstrip().endswith(f", {seit})")), None)
    if grenze is None:
        raise SystemExit(f"ABBRUCH — kein Commit endet auf «, {seit})». Ohne Grenze "
                         "wuerde die ganze Geschichte aufgelistet.")
    neu = list(reversed(log[:grenze]))
    if not neu:
        raise SystemExit(f"ABBRUCH — seit {seit} kein Commit.")
    liste, nummern, verborgen = [], [], 0
    for titel in neu:
        m = BAU.search(titel)
        bau = m.group(2) if m else ""
        if bau:
            nummern.append(int(bau[1:]))
        text = BAU.sub("", titel).strip()
        if treffer(titel, muster):
            verborgen += 1
            liste.append(f"- {bau or '?'}: intern beschrieben")
        else:
            liste.append(f"- {bau}: {text}" if bau else f"- {text}")
    if nummern:
        kopf = (f"Baunummern v{min(nummern)} bis v{max(nummern)}, {len(neu)} Commits "
                f"seit {seit}.")
    else:
        kopf = f"{len(neu)} Commits seit {seit}."
    if verborgen:
        kopf += f" {verborgen} davon nur mit Nummer: ihr Titel nennt Interna."
    return [kopf, ""] + liste


def main() -> None:
    argv = sys.argv[1:]
    nach_bau = None
    if len(argv) == 3 and argv[1] == "--nach-bau" and argv[2].isdigit():
        nach_bau = int(argv[2])
        argv = argv[:1]
    if len(argv) != 1 or not re.fullmatch(r"\d+\.\d+\.\d+(-[\w.]+)?", argv[0]):
        raise SystemExit("Aufruf: commitliste.py LETZTE_FASSUNG [--nach-bau NNN]")
    intern = interne_liste(WURZEL)
    if intern is None:
        raise SystemExit("ABBRUCH — VERBOTEN_INTERN.txt fehlt; ohne die persoenlichen "
                         "Muster ist der Text nicht geprueft.")
    log = subprocess.run(["git", "-C", str(WURZEL), "log", "--format=%s"],
                         capture_output=True, text=True, check=True).stdout.splitlines()
    print("\n".join(zeilen(argv[0], log, list(ALLGEMEIN) + intern[0], nach_bau)))


if __name__ == "__main__":
    main()
