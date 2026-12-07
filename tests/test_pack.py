"""Der Pack ist ein Parameter, kein fester Name (seit 2.8.0, Gemini Ge4, Opus G2).

    python3 tests/test_pack.py

`specs/04` verspricht: alles Laenderspezifische ist Daten im Pack. Bis 2.7
stand `"ch"` trotzdem an 32 Stellen in Kern, Dienst und Werkzeugen, und
mehrere Werkzeuge mit `--pack` importierten `packs.ch.…` fest: die Option
bewirkte dort nichts. Der Name steht jetzt einmal, als `packs.VORGABE`.

Gelesen wird der Syntaxbaum, nicht der Text: Kommentare und Hilfetexte
duerfen den Pack nennen, Code nicht.
"""
from __future__ import annotations

import ast
import os
import subprocess
import sys
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))

failures: list[str] = []


def check(ok: bool, msg: str) -> None:
    if not ok:
        failures.append(msg)
        print(f"   FEHL {msg}")


# Werkzeuge, die von Natur aus zum Schweizer Pack gehoeren. Je mit Grund;
# eine Zeile ohne Grund ist keine Ausnahme, sondern ein Loch.
AUSNAHMEN = {
    "tools/fetch_zefix.py": "holt das Schweizer Handelsregister, gibt es nur fuer ch",
    "tools/nachbessern_v55.py": "einmalige Nachbesserung der ch-Vorlagen vom 9.8.2026",
    "tools/add_placeholders.py": "einmalige Ergaenzung der ch-Taxonomie",
    "tools/mess_zeichensatz.py": "misst die AHV-Nummer, ein Schweizer Merkmal",
    "tools/specs_bauen.py": "die oeffentliche Spezifikation beschreibt den ch-Pack",
}


def fundstellen(datei: Path) -> list[str]:
    baum = ast.parse(datei.read_text(encoding="utf-8"))
    aus = []
    for k in ast.walk(baum):
        if isinstance(k, ast.Constant) and isinstance(k.value, str):
            if k.value == "ch" or "packs/ch/" in k.value:
                # Ein Docstring oder eine Meldung, die einen Befehl zeigt,
                # ist kein Code. Gezaehlt wird, was als Wert wirkt.
                if "\n" in k.value or k.value.startswith(("python3 ", "  ", "\n")):
                    continue
                aus.append(f"{k.lineno}: {k.value!r}")
        elif isinstance(k, ast.ImportFrom) and (k.module or "").startswith("packs.ch"):
            aus.append(f"{k.lineno}: from {k.module} import …")
        elif isinstance(k, ast.Import):
            aus += [f"{k.lineno}: import {a.name}" for a in k.names
                    if a.name.startswith("packs.ch")]
    return aus


print("1. Kein fester Packname in Kern, Dienst und Werkzeugen")
dateien = [*sorted((WURZEL / "core").rglob("*.py")), *sorted((WURZEL / "app").glob("*.py")),
           *sorted((WURZEL / "tools").glob("*.py"))]
check(len(dateien) > 60, f"nur {len(dateien)} Dateien gefunden — Suchpfad falsch?")
gezaehlt = 0
for d in dateien:
    rel = str(d.relative_to(WURZEL))
    if rel in AUSNAHMEN:
        continue
    gezaehlt += 1
    f = fundstellen(d)
    check(not f, f"{rel}: fester Pack {f[:3]} — `packs.aktiv()`, `load_pack()` "
                 f"oder `pack.get_injector()` nehmen")
# Im oeffentlichen Paket fehlen Werkzeuge, die `oeffentlich_paket.py`
# zurueckhaelt; nur im Arbeitsbaum (`tools/intern.txt`) heisst «fehlt»,
# dass die Ausnahme veraltet ist.
_arbeitsbaum = (WURZEL / "tools" / "intern.txt").is_file()
for rel in AUSNAHMEN:
    check((WURZEL / rel).is_file() or not _arbeitsbaum,
          f"Ausnahme {rel} gibt es nicht mehr — streichen")
if not failures:
    print(f"   OK   {gezaehlt} Dateien ohne festen Pack, {len(AUSNAHMEN)} benannte Ausnahmen")

print("\n2. Der Lader findet Packs selbst und kennt eine Vorgabe")
_vor = len(failures)
import packs

_ordner = sorted(d.name for d in (WURZEL / "packs").iterdir()
                 if d.is_dir() and (d / "adapter.py").is_file())
check(sorted(packs.AVAILABLE) == _ordner, f"AVAILABLE {packs.AVAILABLE} statt {_ordner}")
check(packs.AVAILABLE[0] == packs.VORGABE, "die Vorgabe steht nicht vorne")
_alt = os.environ.pop("MASCHERA_PACK", None)
check(packs.aktiv() == packs.VORGABE, "ohne MASCHERA_PACK nicht die Vorgabe")
check(packs.load_pack().NAME == packs.VORGABE, "load_pack() ohne Namen laedt nicht die Vorgabe")
os.environ["MASCHERA_PACK"] = "xx"
try:
    packs.load_pack()
    check(False, "ein unbekannter Pack aus MASCHERA_PACK wurde still angenommen")
except ValueError:
    pass
finally:
    if _alt is None:
        os.environ.pop("MASCHERA_PACK", None)
    else:
        os.environ["MASCHERA_PACK"] = _alt
check(hasattr(packs.load_pack().get_injector(), "generate"),
      "der Pack liefert keinen Dokumentgenerator ueber get_injector()")
if len(failures) == _vor:
    print(f"   OK   {packs.AVAILABLE}, Vorgabe {packs.VORGABE}, unbekannt -> Fehler")

print("\n3. Der Dienst folgt MASCHERA_PACK")
# Am Verhalten: der Kommandozeilenstart mit einem unbekannten Pack muss
# scheitern. Nahm er still den Schweizer Pack, wirkte die Variable nicht.
_vor = len(failures)
r = subprocess.run([sys.executable, str(WURZEL / "app/serve.py"), "--ohne-modell",
                    "--port", "1"], cwd=WURZEL, capture_output=True, text=True, timeout=120,
                   env={**os.environ, "MASCHERA_PACK": "xx"})
check(r.returncode != 0 and "unbekannter Pack" in (r.stdout + r.stderr),
      f"serve.py mit MASCHERA_PACK=xx lief an: {(r.stdout + r.stderr)[-300:]!r}")
if len(failures) == _vor:
    print("   OK   unbekannter Pack aus der Umgebung bricht den Start ab")

print("\n4. Die Wortlisten der Nachbearbeitung kommen aus dem Pack")
# Bis 2.7 standen Anreden, Titel, Gliederungswoerter und Rollenkuerzel als
# Listen in `core/inference.py`. Geprueft wird, dass der Kern GENAU die
# Mengen des Packs benutzt, nicht eine Kopie daneben.
_vor = len(failures)
import core.inference as _inf

_nb = packs.load_pack().get_nachbearbeitung()
for _name, _schl in [("LEERWOERTER", "leerwoerter"), ("GLIEDERWOERTER", "gliederwoerter"),
                     ("TITEL", "titel"), ("TITEL_FORM", "titel_form"),
                     ("FIRMENWOERTER", "firmenwoerter"), ("ROLLENKUERZEL", "rollenkuerzel"),
                     ("_ANREDEN", "anreden"), ("_MEHRZAHL", "mehrzahl"), ("_UND", "und"),
                     ("_TITEL_KLEIN", "titel_klein"), ("NACHRANG", "tags_nachrang"),
                     ("ZUSAMMENHAENGEND", "tags_zusammenhaengend"), ("NAMENSTAGS", "tags_namen")]:
    check(getattr(_inf, _name) is _nb[_schl],
          f"core.inference.{_name} ist nicht die Liste des Packs ({_schl})")
_baum = ast.parse((WURZEL / "core/inference.py").read_text(encoding="utf-8"))
_lang = [k.lineno for k in ast.walk(_baum) if isinstance(k, ast.Constant)
         and isinstance(k.value, str) and len(k.value.split()) > 12 and "\n" in k.value
         and k.value.strip().split()[0].islower() and not k.value.lstrip().startswith(("Ein", "Die"))
         and all(len(w) < 20 for w in k.value.split())
         and k.lineno not in {n.body[0].lineno for n in ast.walk(_baum)
                              if isinstance(n, (ast.FunctionDef, ast.ClassDef, ast.Module))
                              and n.body and isinstance(n.body[0], ast.Expr)}]
check(not _lang, f"core/inference.py traegt wieder eine Wortliste (Zeile {_lang[:3]})")
if len(failures) == _vor:
    print(f"   OK   {len(_nb)} Listen aus packs/{packs.VORGABE}/nachbearbeitung.yaml")

print()
if failures:
    print(f"{len(failures)} Pruefung(en) fehlgeschlagen.")
    raise SystemExit(1)
print("Der Pack ist ein Parameter.")
