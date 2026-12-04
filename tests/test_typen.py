"""Die Typangaben in core/, app/ und packs/ passen zueinander (seit 2.7.0).

ruff verlangt, dass jede Signatur Typen traegt (ANN, `pyproject.toml`).
Ob sie stimmen, prueft erst mypy. Beim ersten Lauf fand es 115 Stellen,
darunter falsche Angaben, die nie aufgefallen waren (Hinweise als Text
erklaert, waren Woerterbuecher).

Drei Aufrufe statt einem: `app/app.py` heisst wie der Ordner `app/`, und
die Module in `app/` importieren sich ohne Paketnamen (`serve`,
`dienst_*`). Deshalb laeuft `app/` aus dem Ordner selbst, `app/wsgi.py`
(importiert `app.app` als Paket) mit dem Kern zusammen.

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
APP = sorted(p.name for p in (WURZEL / "app").glob("*.py") if p.name != "wsgi.py")
LAEUFE = [
    ("core", WURZEL, ["core"], {}),
    ("app", WURZEL / "app", APP, {"MYPYPATH": str(WURZEL)}),
    ("packs und wsgi", WURZEL, ["packs", "app/wsgi.py", "--explicit-package-bases"], {}),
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
