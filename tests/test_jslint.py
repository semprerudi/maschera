#!/usr/bin/env python3
"""ESLint ueber die Oberflaeche (seit 2.8.0, Gemini Ge10, Qwen Qw2).

    python3 tests/test_jslint.py

Die Regeln und der Grund, warum sie ohne `package.json` auskommen, stehen
in `tools/eslint.config.mjs`. Die Fassung ist fest, wie bei ruff: eine neue
Regel in ESLint soll den Lauf nicht ueber Nacht rot machen.

Ohne npx oder ohne Netz beim ersten Lauf meldet sich die Pruefung als
UEBERSPRUNGEN, nie als bestanden.
"""
from __future__ import annotations

import re
import shutil
import subprocess
import sys
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
FASSUNG = "10.16.0"
failures: list[str] = []


def check(ok: object, was: str) -> None:
    if not ok:
        failures.append(was)
        print(f"   FEHL {was}")


print("1. Jeder Teil der Oberflaeche ist im Linter, und die Fassung ist fest")
_html = (WURZEL / "app/static/index.html").read_text(encoding="utf-8")
_teile = re.findall(r'<script type="module" src="(js/[^"]+\.js)"></script>', _html)
check(len(_teile) >= 5, f"index.html laedt zu wenige Teile: {_teile}")
_konf = (WURZEL / "tools/eslint.config.mjs").read_text(encoding="utf-8")
check(f"eslint@{FASSUNG}" in _konf, f"tools/eslint.config.mjs nennt nicht eslint@{FASSUNG}")
check('"no-undef"' in _konf and "no-redeclare" in _konf,
      "tools/eslint.config.mjs prueft no-undef oder no-redeclare nicht")
if not failures:
    print(f"   OK   {len(_teile)} Teile aus index.html, eslint {FASSUNG}")

print("\n2. ESLint findet nichts")
npx = shutil.which("npx")
if npx is None:
    print("   UEBERSPRUNGEN npx ist nicht installiert")
    raise SystemExit(0 if not failures else 1)
r = subprocess.run([npx, "--yes", f"eslint@{FASSUNG}", "-c", "tools/eslint.config.mjs",
                    "app/static/seiten.js", "app/static/js/"],
                   cwd=WURZEL, capture_output=True, text=True, timeout=600)
ausgabe = (r.stdout + r.stderr).strip()
# npm nennt je nach Lage einen anderen Code: ohne Netzschnittstelle kam
# EADDRNOTAVAIL (Release 2.8.0, frischer Klon ohne Netz), das die alte Liste
# nicht kannte, und der Lauf meldete «ESLint meldet Fehler». Gemeinsam ist
# allen die Zeile «request to <registry> failed».
_KEIN_NETZ = (r"ENOTFOUND|EAI_AGAIN|ECONNREFUSED|ECONNRESET|EADDRNOTAVAIL|ENETUNREACH"
              r"|ETIMEDOUT|request to \S+ failed|network")
if r.returncode != 0 and re.search(_KEIN_NETZ, ausgabe):
    print("   UEBERSPRUNGEN eslint liess sich nicht holen (kein Netz?)")
    raise SystemExit(0 if not failures else 1)
check(r.returncode == 0, "ESLint meldet Fehler:\n" + "\n".join(
    z for z in ausgabe.splitlines() if "npm notice" not in z))
if r.returncode == 0:
    print("   OK   keine Fehler in seiten.js und app/static/js/")

print()
if failures:
    print(f"{len(failures)} Pruefung(en) fehlgeschlagen.")
    sys.exit(1)
print("Oberflaeche ohne Linterfehler.")
