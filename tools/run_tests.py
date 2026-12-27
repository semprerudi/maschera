#!/usr/bin/env python3
"""Alle Pruefungen nacheinander.

    python3 tools/run_tests.py                  alle
    python3 tools/run_tests.py --nur fenster    nur, wessen Name oder Pfad passt
    python3 tools/run_tests.py --streng         Uebersprungenes ist ein Fehler
    python3 tools/run_tests.py --abdeckung      dazu die Abdeckung (coverage)

Seit 2.7.0 mit Schaltern (Gesamtanalyse G18). Ein eigener Laeufer statt
pytest bleibt: jede Pruefdatei ist ein Programm, das man auch einzeln
startet, und «uebersprungen» wird an der Ausgabe erkannt, nicht geraten.
"""
import argparse
import os
import shutil
import subprocess, sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SUITE = [
    ("Labelvertrag",  "tools/check_taxonomy.py"),
    ("Pruefsummen",   "tests/test_ch_checksums.py"),
    ("Maskierung",    "tests/test_masking.py"),
    ("Muster",        "tests/test_patterns.py"),
    ("Befunde 1 + 6", "tests/test_befunde.py"),
    ("Injektor",      "tests/test_injector.py"),
    ("Ausrichtung",   "tests/test_alignment.py"),
    ("Auswertung",    "tests/test_evaluate.py"),
    ("Inferenz",      "tests/test_inference.py"),
    ("Felder",        "tests/test_felder.py"),
    ("Regressionen",  "tests/test_regressionen.py"),
    ("Eigene Regeln", "tests/test_user_rules.py"),
    ("Modell holen",  "tests/test_modell.py"),
    ("Goldpfad",      "tests/test_goldpfad.py"),
    ("Pack",          "tests/test_pack.py"),
    ("Gold-Markierung", "tests/test_gold_markup.py"),
    ("Gold-Berufe",     "tests/test_gold_berufe.py"),
    ("Klartext-Vorlieben", "tests/test_vorlieben.py"),
    ("dist frisch",     "tests/test_dist_frisch.py"),
    ("Rauschen+Zone",   "tests/test_rauschen.py"),
    ("Vertrag gefroren", "tests/test_labelvertrag_eingefroren.py"),
    ("Vertrauen",       "tests/test_vertrauen.py"),
    ("DOCX",            "tests/test_dokumente_docx.py"),
    ("Bueroformate",    "tests/test_dokumente_buero.py"),
    ("Mail",            "tests/test_mail.py"),
    ("Scan-PDF",        "tests/test_scan_pdf.py"),
    ("Scans in jeder Lage", "tests/test_scan_lagen.py"),
    ("Scans mit Tabellen", "tests/test_scan_tabellen.py"),
    ("API-Endpunkte",   "tests/test_api.py"),
    ("Schnittstelle /v1 und MCP", "tests/test_schnittstelle.py"),
    ("Oberflaeche",     "tests/test_app.py"),
    ("Schriften",       "tests/test_schriften.py"),
    ("Gold-Ersetzung",  "tests/test_gold_ersetzen.py"),
    ("Streuung",        "tests/test_streuung.py"),
    ("Langes Dokument", "tests/test_langes_dokument.py"),
    ("Schreibweisen",   "tests/test_schreibweisen.py"),
    ("Varianten",       "tests/test_varianten.py"),
    ("PDF/A",           "tests/test_pdf_archiv.py"),
    ("Rueckweg",        "tests/test_rueckweg.py"),
    ("Textarten",       "tests/test_textarten.py"),
    ("Randfaelle",      "tests/test_randfaelle.py"),
    ("Gemischte Dateien", "tests/test_mischdateien.py"),
    ("Rechenwerk",      "tests/test_rechenwerk.py"),
    ("Fenster",         "tests/test_fenster.py"),
    ("Bruecke",         "tests/test_bruecke.py"),
    ("Verpackung",      "tests/test_verpackung.py"),
    ("Release",         "tests/test_release.py"),
    ("Katalog specs/",  "tests/test_specs.py"),
    ("Oberflaechenlogik", "tests/test_oberflaeche.js"),
    ("Browser",           "tests/test_browser.py"),
    ("Bedienung",         "tests/test_bedienung.py"),
    ("Bildschirmgroessen", "tests/test_groessen.py"),
    ("Typen",             "tests/test_typen.py"),
    ("JS-Linter",         "tests/test_jslint.py"),
]

# Pruefungen der eigenen Arbeitsumgebung werden nicht veroeffentlicht. Sie
# stehen in `tools/pruefungen_intern.txt` («Name | Pfad» je Zeile); liegt
# die Datei da, laufen sie mit. Liegt `tools/intern.txt` da, die Liste aber
# nicht, bricht der Laeufer ab: sonst fehlten sie still.
_INTERN = ROOT / "tools" / "pruefungen_intern.txt"
if _INTERN.is_file():
    for _z in _INTERN.read_text(encoding="utf-8").splitlines():
        if _z.strip() and not _z.lstrip().startswith("#"):
            _n, _p = (t.strip() for t in _z.split("|", 1))
            SUITE.append((_n, _p))
elif (ROOT / "tools" / "intern.txt").is_file():
    raise SystemExit("tools/pruefungen_intern.txt fehlt in der "
                     "Arbeitsumgebung — die internen Pruefungen fielen weg")

# Eine Pruefung, die sich selbst ueberspringt, gibt 0 zurueck und stuende
# sonst als `OK` in der Liste — «alle bestanden», waehrend eine fehlte.
# Erkannt wird es an der AUSGABE, nicht am Rueckgabewert, und zwar an einer
# eigenen Zeile: sie faengt mit `UEBERSPRUNGEN` an. Nach dem blossen Wort
# zu suchen traefe auch Pruefungen, die ueber das Ueberspringen SPRECHEN.
MARKER = "UEBERSPRUNGEN"


def uebersprungen(ausgabe: str) -> bool:
    """Hat sich die Pruefung selbst ausgelassen? Nur die Marke zaehlt."""
    return any(z.lstrip().startswith(MARKER) for z in ausgabe.splitlines())

# ⚠️ Spaltenbreite aus den Namen berechnen, nicht raten. Mit fest
# eingetragenen 14 Zeichen brach die Pfadspalte bei jedem laengeren Namen
# aus — «Klartext-Vorlieben», «Oberflaechenlogik», «Veroeffentlichung» —,
# und eine Liste, die man nicht senkrecht lesen kann, liest niemand.
BREITE = max(len(n) for n, _ in SUITE)
# «UEBER» statt «UEBERSPRUNGEN»: das lange Wort haette die Markenspalte auf
# 13 Zeichen aufgeblasen und alles nach rechts geschoben. Was uebersprungen
# wurde, steht ohnehin nochmals ausgeschrieben unter der Liste.
MARKE = 5

ap = argparse.ArgumentParser(description="Alle Pruefungen nacheinander")
ap.add_argument("--nur", metavar="MUSTER",
                help="nur Pruefungen, deren Name oder Pfad MUSTER enthaelt")
ap.add_argument("--streng", action="store_true",
                help="eine uebersprungene Pruefung zaehlt als Fehler")
ap.add_argument("--abdeckung", action="store_true",
                help="Python-Pruefungen unter coverage, Bericht am Ende")
ARGS = ap.parse_args()
if ARGS.nur:
    _m = ARGS.nur.lower()
    SUITE = [(n, p) for n, p in SUITE if _m in n.lower() or _m in p.lower()]
    if not SUITE:
        raise SystemExit(f"keine Pruefung passt auf {ARGS.nur!r}")

# Abdeckung: jede Python-Pruefung laeuft unter `coverage run -p`, die
# Teildaten landen in einem Wegwerfordner und werden am Ende vereint.
# Gemessen werden `app`, `core` und `packs`, auch in Unterprozessen
# (Einstellungen in `pyproject.toml`).
ABDECKUNG = None
if ARGS.abdeckung:
    try:
        import coverage  # noqa: F401
    except ImportError:
        raise SystemExit("--abdeckung braucht `coverage` "
                         "(requirements-dev.txt): pip install coverage")
    ABDECKUNG = tempfile.mkdtemp(prefix="maschera-abdeckung-")

fails = []
sprung = []
for name, path in SUITE:
    # ⚠️ `.js` braucht node. Fehlt es, wird die Pruefung UEBERSPRUNGEN
    # gemeldet und nicht stillschweigend als OK gezaehlt.
    if path.endswith(".js"):
        if shutil.which("node") is None:
            print(f"  {'UEBER':<{MARKE}} {name:<{BREITE}} {path}")
            sprung.append((name, "node nicht installiert"))
            continue
        befehl = ["node", path]
    elif ABDECKUNG and not path.endswith("test_typen.py"):
        # Quelle, Teildaten und Unterprozesse stehen in pyproject.toml.
        # Ohne die Typpruefung: sie startet mypy, und `patch = subprocess`
        # mass dessen Laeufe mit, ueber eine Minute fuer null Zeilen
        # Anwendungscode (Gegenpruefung Gemini 4.12.2026, G20).
        befehl = [sys.executable, "-m", "coverage", "run", path]
    else:
        befehl = [sys.executable, path]
    umgebung = dict(os.environ)
    if ABDECKUNG:
        umgebung["COVERAGE_FILE"] = os.path.join(ABDECKUNG, ".coverage")
    r = subprocess.run(befehl, cwd=ROOT, capture_output=True, text=True,
                       env=umgebung)
    ok = r.returncode == 0
    weg = ok and uebersprungen(r.stdout)
    marke = "UEBER" if weg else ("OK" if ok else "FEHL")
    print(f"  {marke:<{MARKE}} {name:<{BREITE}} {path}")
    if weg:
        # Der Grund steht in der Zeile mit der Marke, nicht in der ersten
        # (Gegenpruefung 27.11.2026: dort stand die Ueberschrift von Punkt 1).
        # Und die eingerueckten Zeilen DARUNTER: endet die Marke mit einem
        # Doppelpunkt, steht der Grund dort, und die Zusammenfassung zeigte
        # bis 2.7.0 nur «NICHT VOLLSTAENDIG GELAUFEN:» und nichts danach
        # (Gegenpruefung 5.12.2026, G15).
        _zeilen = r.stdout.splitlines()
        _i = next((i for i, z in enumerate(_zeilen)
                   if z.lstrip().startswith("UEBERSPRUNGEN")), None)
        if _i is None:
            grund = r.stdout.strip().splitlines()[0]
        else:
            grund = _zeilen[_i].strip()
            for _z in _zeilen[_i + 1:]:
                if not _z.startswith((" ", "\t")) or not _z.strip():
                    break
                grund += "\n      " + _z.strip()
        sprung.append((name, grund))
    elif not ok:
        fails.append((name, r.stdout[-1500:] + r.stderr[-800:]))

if ABDECKUNG:
    _cf = {**os.environ, "COVERAGE_FILE": os.path.join(ABDECKUNG, ".coverage")}
    subprocess.run([sys.executable, "-m", "coverage", "combine", "-q"],
                   cwd=ROOT, env=_cf, check=False)
    print()
    subprocess.run([sys.executable, "-m", "coverage", "report",
                    "--skip-empty", "--sort=cover"], cwd=ROOT, env=_cf,
                   check=False)
    shutil.rmtree(ABDECKUNG, ignore_errors=True)

print()
if sprung:
    for name, grund in sprung:
        print(f"  {name}: {grund}")
    print()
if fails:
    for name, out in fails:
        print(f"--- {name} ---\n{out}\n")
    print(f"{len(fails)} von {len(SUITE)} fehlgeschlagen.")
    raise SystemExit(1)
if sprung:
    print(f"{len(SUITE) - len(sprung)} von {len(SUITE)} Pruefungen bestanden, "
          f"{len(sprung)} uebersprungen.")
    print("Eine uebersprungene Pruefung hat NICHTS geprueft.")
    # Ohne `--streng` bleibt es bei 0: in der CI fehlen Modell und
    # Namenslisten absichtlich, und dort ist Ueberspringen erwartet. Auf der
    # Entwicklungsmaschine vor einer Auslieferung ist es ein Fehler.
    raise SystemExit(1 if ARGS.streng else 0)
print(f"Alle {len(SUITE)} Pruefungen bestanden.")
