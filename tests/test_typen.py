"""Die Typangaben in core/, app/ und packs/ passen zueinander (seit 2.7.0).

ruff verlangt, dass jede Signatur Typen traegt (ANN, `pyproject.toml`).
Ob sie stimmen, prueft erst mypy. Beim ersten Lauf fand es 115 Stellen,
darunter falsche Angaben, die nie aufgefallen waren (Hinweise als Text
erklaert, waren Woerterbuecher).

Drei Aufrufe, je Bereich einer, damit ein Befund seinen Bereich nennt.

`core` laeuft seit 2.9.0 mit `--disallow-any-generics` (O8-G10): kein
blosses `dict`, `list` oder `set` mehr. Ein Hinweis ist `core.hinweise.Hinweis`
und kein freies Woerterbuch; vorher fiel ein umbenanntes Feld erst in der
Oberflaeche auf. `app` folgt, wenn die Antworten typisiert sind.

Ohne mypy meldet sich die Pruefung als uebersprungen.
"""
from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent

if importlib.util.find_spec("mypy") is None:
    print("UEBERSPRUNGEN: mypy nicht installiert (requirements-dev.txt).")
    raise SystemExit(0)

GEMEINSAM = ["--ignore-missing-imports", "--no-error-summary",
             "--cache-dir", os.devnull]
LAEUFE = [
    ("core", WURZEL, ["core", "--disallow-any-generics"], {}),
    # `app` als Paket seit 2.9.0 (O8-G8); vorher lief mypy im Ordner
    # selbst, mit dem Stamm als MYPYPATH.
    ("app", WURZEL, ["app", "--disallow-any-generics"], {}),
    ("packs", WURZEL, ["packs", "--explicit-package-bases", "--disallow-any-generics"], {}),
]

failures: list[str] = []
for name, ort, ziele, env in LAEUFE:
    print(f"{name}")
    r = subprocess.run([sys.executable, "-m", "mypy", *GEMEINSAM, *ziele],
                       cwd=ort, env={**os.environ, **env},
                       capture_output=True, text=True)
    befunde = [z for z in r.stdout.splitlines() if ": error:" in z]
    if r.returncode != 0 or befunde:
        failures.append(name)
        for z in befunde[:20] or (r.stdout + r.stderr).splitlines()[-10:]:
            print(f"   FEHL {z}")
    else:
        print("   OK   ohne Befund")

print()
if failures:
    print(f"{len(failures)} Bereich(e) mit Typbefunden: {', '.join(failures)}")
    raise SystemExit(1)
print("Typen in core, app und packs passen.")
