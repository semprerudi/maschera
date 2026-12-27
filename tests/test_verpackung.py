"""Die Pakete: was hineinkommt, was draussen bleibt, welche Fassungen.

    python3 tests/test_verpackung.py

AppImage, Flatpak, Docker, Windows, macOS, AUR. Hier darf Text gelesen werden:
die Bauskripte laufen nur auf der Zielmaschine. Die Punktnummern sind die aus `test_fenster.py`, woraus diese Datei seit 3.1.0
herausgeloest ist (Gegenpruefung G20).
"""
import os
import re
import re as _re
import sys
import tempfile
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent

# VOR jedem Import aus `core`: nie die Einstellungen des Anwenders.
_temp = tempfile.TemporaryDirectory()
os.environ["XDG_CONFIG_HOME"] = _temp.name

sys.path.insert(0, str(WURZEL))
sys.path.insert(0, str(WURZEL / "tools"))

from core import einstellungen as est

failures: list[str] = []


def ohne_kommentare(text: str) -> str:
    """Quelltext ohne Kommentare und ohne Doku-Zeichenketten.

    Eine Wache, die eine Zeichenkette im Quelltext sucht, trifft sonst die
    Kommentarzeile, die erklaert, warum sie dort nicht stehen darf — und
    verbietet ihre eigene Begruendung.
    """
    import re as _r
    t = _r.sub(r'"""[\s\S]*?"""', "", text)
    t = _r.sub(r"\'\'\'[\s\S]*?\'\'\'", "", t)
    return _r.sub(r"(?m)\s#.*$|^\s*#.*$", "", t)


def check(ok: bool, msg: str) -> None:
    if not ok:
        failures.append(msg)
        print(f"   FEHL {msg}")


print("6. Der Vorgabeport hat GENAU EINEN Verwalter")
# Die Zahl steht an genau einer Stelle. Wer den Vorgabeport aendern
# will, soll nicht neun Fundstellen suchen muessen — und solange er nicht
# geaendert wird, sieht neunfach dasselbe aus wie einmal.
#
# ⚠️ ZWEI Faelle, und sie brauchen zwei verschiedene Regeln:
#
#   Quelltext (py/js/html)  darf die Zahl NICHT ausfuehrbar enthalten.
#                           Er kann `VORGABE_PORT` lesen.
#   Verpackung (Dockerfile, EXPOSE und Portabbildungen brauchen eine
#   compose, AppRun)        Zahl — Docker kennt kein Python. Sie duerfen
#                           sie tragen, muessen aber die AKTUELLE sein.

QUELLE_DATEI = WURZEL / "core" / "einstellungen.py"
PORT = est.VORGABE_PORT


def ohne_erklaerung(text: str, py: bool) -> list[tuple[int, str]]:
    """Zeilen ohne Kommentare und ohne Zeichenkettenbloecke."""
    zeilen, im_block, marke = [], False, ""
    for nr, roh in enumerate(text.splitlines(), 1):
        z = roh.strip()
        if py:
            if im_block:
                if marke in z:
                    im_block = False
                continue
            for m in ('"""', "'''"):
                if z.startswith(m):
                    if z.count(m) == 1:
                        im_block, marke = True, m
                    z = ""
                    break
        if z.startswith(("#", "//", "*", "<!--")):
            continue
        if z:
            zeilen.append((nr, z))
    return zeilen


suender = []
for ort in ("app", "core"):
    for pfad in sorted((WURZEL / ort).rglob("*")):
        if (not pfad.is_file() or pfad == QUELLE_DATEI
                or "__pycache__" in str(pfad)
                or pfad.suffix not in {".py", ".js", ".html"}):
            continue
        for nr, z in ohne_erklaerung(pfad.read_text(encoding="utf-8"),
                                     pfad.suffix == ".py"):
            if re.search(rf"\b{PORT}\b", z):
                suender.append(f"{pfad.relative_to(WURZEL)}:{nr}  {z[:55]}")

check(not suender,
      f"der Vorgabeport {PORT} steht ausfuehrbar an {len(suender)} "
      f"Stellen im Quelltext. Er gehoert aus "
      f"`core.einstellungen.VORGABE_PORT` gelesen:\n      "
      + "\n      ".join(suender[:6]))

# Die Verpackung: jede Portzahl darin MUSS die aktuelle sein.
MUSTER = (
    r"EXPOSE\s+(\d+)",
    r"127\.0\.0\.1:(\d+):(\d+)",
    r"server\.port=(\d+)",
    r'"--port",\s*"(\d+)"',
    r"127\.0\.0\.1:(\d+)/api",
)
falsch, gefunden = [], 0
for pfad in sorted((WURZEL / "tools" / "paket").rglob("*")):
    if not pfad.is_file():
        continue
    if pfad.suffix not in {".yaml", ".yml"} and pfad.name not in {
            "Dockerfile", "AppRun"}:
        continue
    text = pfad.read_text(encoding="utf-8")
    for nr, z in enumerate(text.splitlines(), 1):
        if z.strip().startswith("#"):
            continue
        for muster in MUSTER:
            for treffer in re.finditer(muster, z):
                for zahl in treffer.groups():
                    gefunden += 1
                    if int(zahl) != PORT:
                        falsch.append(
                            f"{pfad.relative_to(WURZEL)}:{nr}  {zahl} "
                            f"statt {PORT}")

check(gefunden > 0,
      "in tools/paket/ wurde KEINE Portangabe gefunden — die Muster "
      "greifen nicht mehr, und dann prueft dieser Punkt nichts")
check(not falsch,
      f"die Verpackung nennt einen anderen Port als "
      f"`VORGABE_PORT` ({PORT}):\n      " + "\n      ".join(falsch[:6]))
if not suender and not falsch:
    print(f"   OK   {PORT} nur in core/einstellungen.py, "
          f"{gefunden} Portangaben in tools/paket/ stimmen ueberein")


print("\n7. Die Fassungsnummer hat GENAU EINEN Verwalter")
# Dieselbe Frage wie beim Vorgabeport: die Nummer steht in
# `app/serve.py`, und die Bauskripte lesen sie dort mit
# `tools/paket/fassung.fish`. Jede zweite Stelle faellt erst auf, wenn
# jemand die Nummer erhoeht.
QUELLE_V = WURZEL / "app" / "serve.py"
# Datenblatt und Serveranleitung nennen den Docker-Tag der Fassung, damit eine
# IT ihn kopieren kann. Das ist gewollt eine zweite Stelle, und sie hat ihren
# eigenen Verwalter: T-SPECS-15 schlaegt an, sobald sie hinter VERSION
# zurueckfaellt (Release 2.9.0, beide Pruefungen widersprachen sich sonst).
SERVERDOKU_V = {WURZEL / "docs" / n for n in
                ("DATENBLATT.md", "DATASHEET.md", "FICHE_TECHNIQUE.md", "SCHEDA_TECNICA.md",
                 "SERVERBETRIEB.md", "SERVER_SETUP.md", "GUIDE_SERVEUR.md", "GUIDA_SERVER.md")}

_t = QUELLE_V.read_text(encoding="utf-8")
_m = _re.search(r'^VERSION = "([^"]+)"', _t, _re.M)
check(_m is not None, "keine VERSION in app/serve.py")
FASSUNG = _m.group(1) if _m else ""

fund = []
for ort in ("app", "core", "tools", "tests", "docs", "specs"):
    for pfad in sorted((WURZEL / ort).rglob("*")):
        if (not pfad.is_file() or pfad == QUELLE_V or pfad in SERVERDOKU_V
                or "__pycache__" in str(pfad)
                or pfad.suffix not in {".py", ".js", ".html", ".yaml",
                                       ".yml", ".fish", ".md"}
                and pfad.name not in {"Dockerfile", "AppRun"}):
            continue
        # Eine Geschichtsangabe («seit 2.5.1», «Nachtrag 2.5.1») ist keine
        # zweite Quelle der Fassung, sondern ein Datum im Text. Sie stand
        # beim Release jedes Mal an Dutzenden Stellen in specs/ und
        # Kommentaren (2.5.1: 41) und musste vorher umgeschrieben werden.
        # Ausgenommen ist nur genau diese Form; jede andere Nennung zaehlt.
        # Auf dem ganzen Text, nicht je Zeile: «seit» am Zeilenende und die
        # Nummer auf der naechsten war beim Release 2.8.0 fuenfmal ein Halt.
        _ganz = _re.sub(rf"(?i)\b(?:seit|since|from|nachtrag|bis|ab)(\s+){_re.escape(FASSUNG)}\b",
                        lambda m: "\n" * m.group(1).count("\n"),
                        pfad.read_text(encoding="utf-8"))
        # `"openapi": "3.1.0"` nennt die Fassung der NORM. Sie ist nur zufaellig
        # gleich wie die von MASCHERA 3.1.0.
        _ganz = _re.sub(r'"openapi": "[\d.]+"', "", _ganz)
        for nr, z in enumerate(_ganz.splitlines(), 1):
            if FASSUNG in z and not z.strip().startswith(("#", "//", "*")):
                fund.append(f"{pfad.relative_to(WURZEL)}:{nr}  {z.strip()[:50]}")

check(not fund,
      f"die Fassung {FASSUNG} steht ausfuehrbar an {len(fund)} weiteren "
      f"Stellen. Die Bauskripte lesen sie mit "
      f"`tools/paket/fassung.fish`:\n      " + "\n      ".join(fund[:5]))
if not fund:
    print(f"   OK   {FASSUNG} nur in app/serve.py")



print("\n8. Beide Bauwege sehen nach, dass torch die CPU-Fassung ist")
# Seit 28.10.2026 kommt das torch-Rad einzeln vom CPU-Index (Punkt 32).
# Nachgesehen wird trotzdem: ein Tippfehler in einem Bauweg holte sonst
# still die CUDA-Fassung von PyPI.
#
# ⚠️ Und ein Fehlgriff waere UNSICHTBAR: die CUDA-Fassung laeuft. Sie
# bringt nur ueber 2 GB Bibliotheken mit, die keine GPU je benutzt.
#
# Geprueft wird die BEZIEHUNG und nicht ein Wortlaut: jeder Bauweg, der
# `requirements` einliest, muss danach `+cpu` nachsehen.
# Seit 2.10.0 (S12) holt torch nur noch der Export: die Stufe `onnx` im
# Dockerfile und `onnx_bauen.fish` fuer die AppImage. Die AppImage selbst
# muss nachsehen, dass KEIN torch hineingeraten ist.
_app8 = ohne_kommentare((WURZEL / "tools/paket/appimage_bauen.fish").read_text(encoding="utf-8"))
check("onnx_bauen.fish" in _app8 and "usr/lib/python/torch" in _app8
      and "usr/lib/python/transformers" in _app8,
      "appimage_bauen.fish exportiert nicht ueber onnx_bauen.fish oder sieht nicht nach, "
      "dass torch und transformers fehlen")
_dock8 = ohne_kommentare((WURZEL / "tools/paket/Dockerfile").read_text(encoding="utf-8"))
check("('torch', 'transformers')" in _dock8 and "MASCHERA_ONNX=onnx/ch-v83" in _dock8,
      "Dockerfile sieht nicht nach, dass torch und transformers im Abbild fehlen")
for _datei in ("onnx_bauen.fish", "Dockerfile"):
    _q = (WURZEL / "tools" / "paket" / _datei).read_text(encoding="utf-8")
    _code = ohne_kommentare(_q)
    check("+cpu" in _code,
          f"{_datei} sieht nicht nach, ob torch die CPU-Fassung ist — "
          f"ein Fehlgriff waere unsichtbar, weil CUDA-torch laeuft und "
          f"nur 2 GB schwerer ist")
    check("torch.__version__" in _code,
          f"{_datei} liest `torch.__version__` nicht — dann prueft es "
          f"etwas anderes als die eingebaute Fassung")
if not failures:
    print("   OK   Export bricht ohne `+cpu` ab; AppImage und Abbild ohne torch")

print("\n9. Qt wird ueber `qtpy` geholt, nie direkt")
# `requirements-appimage.txt` legt die Bindung mit `QT_API=pyqt6` fest,
# damit die Wahl nicht von der Reihenfolge abhaengt. Ein direktes
# `from PyQt6` uebergeht diese Wahl: liefe die Anwendung auf PySide6,
# stuerzten genau die Stellen ab, die direkt importieren — und das sind
# typischerweise die Dialoge, also das, was im Fehlerfall erscheint.
#
# Geprueft wird die EIGENSCHAFT ueber `app/`, nicht einzelne Stellen.
_qt_direkt = []
for _p in sorted((WURZEL / "app").glob("*.py")):
    for _nr, _z in enumerate(_p.read_text(encoding="utf-8").splitlines(), 1):
        if _z.lstrip().startswith("#"):
            continue
        if _re.search(r"^\s*(from|import)\s+(PyQt6|PySide6)\b", _z):
            _qt_direkt.append(f"{_p.name}:{_nr}")
check(not _qt_direkt,
      f"Qt wird direkt geholt statt ueber `qtpy`: {', '.join(_qt_direkt)} — "
      f"damit haengt die Bindung an dieser Zeile und nicht an QT_API, und "
      f"die Anwendung laeuft teils auf der einen, teils auf der anderen")
if not failures:
    _ueber = sum(z.count("from qtpy")
                 for z in (WURZEL / "app" / "fenster.py")
                 .read_text(encoding="utf-8").splitlines()
                 if not z.lstrip().startswith("#"))
    print(f"   OK   {_ueber} Zugriffe, alle ueber qtpy")

print("\n10. Kein Name wird vor seinem Import im selben Rumpf benutzt")
# Ein Import IRGENDWO im Rumpf macht den Namen fuer die GANZE Funktion
# lokal — auch fuer die Zeilen davor. Die Folge ist ein
# `UnboundLocalError`, und zwar erst zur Laufzeit und nur in dem Zweig,
# der die Zeile erreicht. Liegt der Zweig im ersten Start ohne Modell,
# sieht ihn keine Pruefung, die mit Modell laeuft.
#
# Geprueft wird die KLASSE: in `app/` und `core/` muss ueberall dort, wo
# eine Funktion selbst importiert, der Import VOR jeder Benutzung stehen.
# Diese Dateien importieren absichtlich spaet — `serve` zieht torch nach,
# der Startbildschirm soll vorher dastehen —, also ist das Muster hier
# haeufig.
import ast as _ast


def _eigener_rumpf(knoten):
    """Alle Knoten der Funktion OHNE verschachtelte Funktionen/Klassen."""
    for kind in _ast.iter_child_nodes(knoten):
        if isinstance(kind, (_ast.FunctionDef, _ast.AsyncFunctionDef,
                             _ast.ClassDef)):
            continue
        yield kind
        yield from _eigener_rumpf(kind)


_zu_frueh = []
for _d in sorted(list((WURZEL / "app").glob("*.py"))
                 + list((WURZEL / "core").rglob("*.py"))):
    _baum = _ast.parse(_d.read_text(encoding="utf-8"))
    for _f in [n for n in _ast.walk(_baum)
               if isinstance(n, (_ast.FunctionDef, _ast.AsyncFunctionDef))]:
        _importiert = {}
        _benutzt = {}
        for _k in _eigener_rumpf(_f):
            if isinstance(_k, (_ast.Import, _ast.ImportFrom)):
                for _a in _k.names:
                    if _a.name == "*":
                        continue
                    _n = (_a.asname or _a.name).split(".")[0]
                    _importiert.setdefault(_n, _k.lineno)
            elif isinstance(_k, _ast.Name) and isinstance(_k.ctx, _ast.Load):
                _benutzt.setdefault(_k.id, _k.lineno)
        for _n, _zeile in _importiert.items():
            if _n in _benutzt and _benutzt[_n] < _zeile:
                _zu_frueh.append(
                    f"{_d.name}:{_benutzt[_n]} benutzt {_n!r}, "
                    f"importiert erst in Zeile {_zeile} ({_f.name})")
check(not _zu_frueh,
      "hier wird ein Name vor seinem Import im selben Rumpf benutzt — das "
      "ist ein UnboundLocalError, und zwar erst zur Laufzeit und nur in "
      f"dem Zweig, der ihn erreicht: {'; '.join(_zu_frueh[:4])}")
if not failures:
    print("   OK   app/ und core/ durchgesehen, kein Name vor seinem Import")

print("\n12. Der Dienst importiert nichts aus tools/, keine Verpackung nimmt etwas daraus mit")
# Bis 2.6.0 holte `app/serve.py` Dokumentleser, Mitschreiber und torch-
# Laeufer aus `tools/`, und jede Verpackung musste genau diese drei Dateien
# mitnehmen; `evaluate_model` erst im Rumpf von `Zustand.__init__`, also nur
# STATISCH zu finden. Seit 2.7.0 liegen sie in `core/` (Gesamtanalyse G1).
# Geprueft wird weiter statisch, auch verzoegerte Importe.
import ast as _ast7g
_tools = {_p.stem for _p in (WURZEL / "tools").glob("*.py")}
_noetig = set()
for _d in sorted((WURZEL / "app").glob("*.py")):
    for _k in _ast7g.walk(_ast7g.parse(_d.read_text(encoding="utf-8"))):
        if isinstance(_k, _ast7g.ImportFrom) and _k.module and _k.level == 0:
            _n = _k.module.split(".")[0]
            if _n in _tools:
                _noetig.add(_n + ".py")
        elif isinstance(_k, _ast7g.Import):
            for _a in _k.names:
                _n = _a.name.split(".")[0]
                if _n in _tools:
                    _noetig.add(_n + ".py")
check(not _noetig, f"app/ importiert aus tools/: {sorted(_noetig)}")
for _d in sorted((WURZEL / "app").glob("*.py")):
    check('WURZEL / "tools"' not in ohne_kommentare(_d.read_text(encoding="utf-8")),
          f"{_d.name} legt tools/ noch auf den Suchpfad")
# Keine Verpackung kopiert noch einzelne Dateien aus `tools/`.
_verpackungen = ["Dockerfile", "ch.maschera.Maschera.yml", "windows_bauen.py",
                 "macos_bauen.py", "appimage_bauen.fish"]
if (WURZEL / "tools" / "paket" / "PKGBUILD").is_file():
    _verpackungen.append("PKGBUILD")
for _verpackung in _verpackungen:
    _code = ohne_kommentare((WURZEL / "tools" / "paket" / _verpackung).read_text(encoding="utf-8"))
    if _verpackung == "Dockerfile":
        # Nur das Abbild, nicht die Stufe `onnx` (seit 2.10.0): der Export
        # braucht `evaluate_model.py` fuer den strengen Vergleich, und von
        # dort kommt nur das ONNX-Modell ins Abbild.
        _code = _code.rsplit("\nFROM ", 1)[-1]
    _mit = [n for n in ("dokumente.py", "filter_document.py", "evaluate_model.py") if n in _code]
    check(not _mit, f"{_verpackung} nimmt noch {_mit} aus tools/ mit")

# Und was draussen bleibt. Die Liste steht EINMAL, in
# `tools/paket/draussen.txt`. Bis 0.9.58 trug jede Verpackung ihre eigene:
# der Server liess alles weg, Flatpak und Arch nahmen Vorlagen und `eval/`
# mit, Windows alles samt 52 Werkzeugen.
_draussen = [_z.strip() for _z in (WURZEL / "tools/paket/draussen.txt")
             .read_text(encoding="utf-8").splitlines()
             if _z.strip() and not _z.strip().startswith("#")]
# Sechs seit 2.7.0: `core/injector.py` ist nach `packs/ch/generators/`
# gezogen und geht mit `packs/*/generators` hinaus, ohne eigene Zeile.
check(len(_draussen) >= 6,
      f"draussen.txt fuehrt nur {len(_draussen)} Eintraege — geleert?")
check("packs/*/generators" in _draussen,
      "draussen.txt laesst die Generatoren samt injector.py nicht draussen")
# Windows liest die Liste selbst — also AUSFUEHREN und nachsehen, was im
# Zwischenstand liegt. Ein Blick in den Quelltext saehe nur, dass die
# Liste genannt wird, nicht dass sie wirkt (Gegenprobe gemacht).
import importlib.util as _ilu
import tempfile as _tf
_spec = _ilu.spec_from_file_location(
    "_windows_bauen", WURZEL / "tools/paket/windows_bauen.py")
_wbm = _ilu.module_from_spec(_spec)
_spec.loader.exec_module(_wbm)
with _tf.TemporaryDirectory() as _tmp:
    _ziel = Path(_tmp) / "maschera"
    _wbm.zusammenstellen(_ziel)
    _drin = [_e for _e in _draussen if list(_ziel.glob(_e))]
    check(not _drin, f"der Windows-Zwischenstand enthaelt {_drin}")
    check(not (_ziel / "tools").exists(), "Windows nimmt tools/ noch mit")
    check((_ziel / "core" / "dokumente" / "leser.py").is_file()
          and (_ziel / "core" / "mitschreiber.py").is_file(),
          "Windows nimmt den Dokumentleser oder den Mitschreiber nicht mit")
    _cache = [str(_p) for _p in _ziel.rglob("__pycache__")]
    check(not _cache, f"Bytecode im Windows-Zwischenstand: {_cache[:2]}")
_hand = ["appimage_bauen.fish", "ch.maschera.Maschera.yml", "../../.dockerignore"]
if (WURZEL / "tools/paket/PKGBUILD").is_file():
    _hand.append("PKGBUILD")
for _verpackung in _hand:
    _code = ohne_kommentare((WURZEL / "tools/paket" / _verpackung)
                            .read_text(encoding="utf-8"))
    # Der Eintrag ohne das Pack-Muster: `packs/*/eval` steht in jeder
    # Verpackung mit anderem Vorsatz, aber immer mit `/*/eval`. Als ganzes
    # Wort — «eval» steckt sonst schon in `evaluate_model.py`.
    _fehlt = [_e for _e in _draussen
              if not re.search(r"(?<![\w.])" + re.escape(_e.split("*/")[-1])
                               + r"(?![\w])", _code)]
    check(not _fehlt, f"{Path(_verpackung).name} laesst {_fehlt} nicht weg "
          "— Werkstattdateien fahren zum Anwender (siehe draussen.txt)")

# Und die Lizenztexte fahren mit. Das gebaute Paket steht unter AGPL-3.0;
# bis 0.9.65 trug nur Arch den Text, Flatpak nur MIT, AppImage, Windows
# und Docker keinen.
for _verpackung in ("appimage_bauen.fish", "ch.maschera.Maschera.yml",
                    "Dockerfile", "maschera.iss", "macos_bauen.py") + (
        ("PKGBUILD",) if (WURZEL / "tools/paket/PKGBUILD").is_file() else ()):
    _code = ohne_kommentare((WURZEL / "tools/paket" / _verpackung)
                            .read_text(encoding="utf-8"))
    if _verpackung == "maschera.iss":
        _code = re.sub(r"(?m)^\s*;.*$", "", _code)
    _fehlt = [n for n in ("LICENSE-AGPL-3.0.txt", "LIZENZ.md")
              if n not in _code]
    check(not _fehlt, f"{_verpackung} liefert {_fehlt} nicht mit")
# Seit 2.8.0 (Ge26) auch die Lizenzen der Bibliotheken, erzeugt beim Bau.
# Flatpak und Arch nicht: dort bringt jedes Paket seine Metadaten selbst mit.
for _verpackung in ("appimage_bauen.fish", "Dockerfile", "maschera.iss", "macos_bauen.py",
                    "windows_bauen.py"):
    _code = ohne_kommentare((WURZEL / "tools/paket" / _verpackung).read_text(encoding="utf-8"))
    if _verpackung == "maschera.iss":
        _code = re.sub(r"(?m)^\s*;.*$", "", _code)
    check("lizenzen-dritter.txt" in _code and (
              _verpackung == "maschera.iss" or "drittlizenzen" in _code),
          f"{_verpackung} liefert die Lizenzen der Bibliotheken nicht mit")

# ⚠️ Jede Fassung, die eine Verpackung nennt, ist die aus
# `app/serve.py`. `<release version=…>` in der metainfo ist fuer Flathub
# der Ort, an dem der Anwender die Fassung SIEHT.
#
# Gesucht wird nach ZUWEISUNGEN (`pkgver=…`, `version="…"`), nicht nach
# der Zahl im Fliesstext. Arch vertraegt keinen Bindestrich in `pkgver`,
# dort gilt dieselbe Zahl ohne ihn.
#
# ⚠️ NUR VERFOLGTE DATEIEN. `tools/paket/.env` gehoert dem Anwender und
# ist ignoriert; sie mitzupruefen hiesse, auf einer fremden Maschine rot
# zu werden.
# Ohne `.git` (Quellexport, Pruefordner der Gegenpruefung) die Dateien unter
# `tools/paket/` selbst, ohne `.env`: ein Export traegt keine ignorierten
# Dateien, aber eine Maschine kann eine angelegt haben (Gegenpruefung 27.11.2026).
import subprocess as _sp7g
_git7g = _sp7g.run(["git", "ls-files"], cwd=WURZEL, capture_output=True, text=True)
if _git7g.returncode == 0:
    _verfolgt = _git7g.stdout.split()
else:
    _verfolgt = sorted(str(_p.relative_to(WURZEL)) for _p in (WURZEL / "tools" / "paket").rglob("*")
                       if _p.is_file() and _p.name != ".env")
_v = (WURZEL / "app" / "serve.py").read_text(encoding="utf-8")
_soll = _re.search(r'^VERSION = "([^"]+)"', _v, _re.M).group(1)
_verkuendet = 0
for _rel in _verfolgt:
    if not _rel.startswith("tools/paket/"):
        continue
    # ⚠️ DIE ERSTE ANGABE JE DATEI, NICHT JEDE. Eine AppStream-Datei
    # fuehrt zu Recht eine Geschichte: `<releases>` listet die frueheren
    # Fassungen, neueste zuerst. Geprueft gehoert, was eine Datei als IHRE
    # EIGENE Fassung angibt — die erste.
    for _z in (WURZEL / _rel).read_text(
            encoding="utf-8", errors="replace").splitlines():
        _mv = _re.search(r'(?:^\s*\w*ver(?:sion)?=|version=")'
                         # Vorabteil mit Punkt (`2.0.0-test.1`, Teststufe)
                         r'"?(\d+\.\d+\.\d+-?[A-Za-z]*(?:\.\d+)?)', _z)
        if not _mv:
            continue
        _verkuendet += 1
        check(_mv.group(1).replace("-", "") == _soll.replace("-", ""),
              f"{_rel} nennt sich in der ERSTEN Fassungsangabe "
              f"{_mv.group(1)}, app/serve.py sagt {_soll} — zwei "
              f"Fassungen fuer ein Paket")
        break
check(_verkuendet >= 1,
      "keine Fassungsangabe in tools/paket/ gefunden — metainfo.xml traegt "
      "eine, die Suche greift nicht mehr")
# SECURITY.md nennt die unterstuetzte Reihe (`2.7.x`). Sie stand auf 2.5.x,
# waehrend README und VERSION schon 2.7.0 sagten (Gegenpruefung 4.12.2026,
# G27). Jede Reihe, die SECURITY.md nennt, ist die von VERSION.
_reihe = ".".join(_soll.split("-")[0].split(".")[:2]) + ".x"
_sec = (WURZEL / "SECURITY.md").read_text(encoding="utf-8")
_genannt = set(_re.findall(r"\b\d+\.\d+\.x\b", _sec))
check(_genannt == {_reihe},
      f"SECURITY.md nennt {sorted(_genannt)}, VERSION {_soll} gehoert zu {_reihe}")
if not failures:
    print(f"   OK   {len(_noetig)} tools/-Dateien in "
          f"{len(_verpackungen)} Verpackungen, "
          f"{_verkuendet} Fassungsangaben gleich {_soll}")

print("\n13. Wer aus der Maske ein Symbol macht, legt sie aufs Quadrat")
# `maske.svg` ist 1278x1506. Ein Symbolthema rechnet mit einem Quadrat,
# und eine nicht quadrierte Maske steht verzogen in Leiste und
# Ablagefach — ein Fehler, den niemand meldet, weil nichts abstuerzt.
#
# Geprueft wird als EIGENSCHAFT ueber den ganzen Baum: was die Maske
# anfasst UND daraus ein Symbol macht, muss quadrieren. Ausgenommen sind
# `app/static/`, `site/bilder/` und `tests/` — dort wird sie als Bild
# eingebettet (die Webseite traegt seit 2.0 eine Kopie von `maske.svg`)
# beziehungsweise nur besprochen. Seit 2.7.0 (Schritt 3) auch
# `app/fenster_start.py`: die Startseite bettet die Maske als <svg> ins
# HTML, wie `app/static/`; das Symbol baut `fenster_tray.py`.
_symbol = []
for _rel in _verfolgt:
    if _rel.startswith(("app/static/", "site/bilder/", "tests/")):
        continue
    if _rel == "app/fenster_start.py":
        continue
    _q = (WURZEL / _rel).read_text(encoding="utf-8", errors="replace")
    if "maske.svg" not in _q:
        continue
    _symbol.append(_rel)
    # Drei Wege, alle quadratisch: die gemeinsame Rechnung, das Werkzeug
    # darueber, oder eine ausdruecklich quadratische Zielflaeche beim
    # Rendern.
    _eckig = ("quadratisch" in _q
              or "symbol_quadrat" in _q
              or _re.search(r"--page-width (\S+) --page-height \1", _q)
              or _re.search(r"-extent \{?(\S+?)\}?x\{?\1\}?", _q))
    check(bool(_eckig),
          f"{_rel} macht aus maske.svg ein Symbol, legt sie aber nicht "
          f"aufs Quadrat — es wird in der Leiste verzogen, und das "
          f"meldet niemand als Fehler")
check(len(_symbol) >= 5,
      f"nur {len(_symbol)} Stelle(n) gefunden, die aus der Maske ein "
      f"Symbol machen — erwartet sind mindestens fuenf; die Suche greift "
      f"nicht mehr")
if not failures:
    print(f"   OK   {len(_symbol)} Stellen, alle aufs Quadrat gelegt")

print("\n14. Kein Bauskript ueberschreibt die Einstellungen des Anwenders")
# Die Datei `.env` traegt Wirtsnamen und Middlewares, die der Anwender
# eingetragen hat. Ein Bauskript, das sie mit `>` neu schreibt, loescht
# das — und meldet dabei «geschrieben». Ein Werkzeug, das etwas zerstoert
# und OK meldet, ist schlimmer als eines, das abbricht.
import re as _re2

_gefahr = []
for _p in sorted((WURZEL / "tools" / "paket").glob("*.fish")):
    for _nr, _z in enumerate(
            _p.read_text(encoding="utf-8").splitlines(), 1):
        if _z.strip().startswith("#"):
            continue
        # `>` auf eine .env, aber nicht auf eine Zwischendatei wie
        # `.env.neu` — die wird gleich darauf umbenannt und ist der
        # richtige Weg.
        if _re2.search(r">\s*\S*\.env\s*$", _z):
            _gefahr.append(f"{_p.name}:{_nr}  {_z.strip()[:60]}")

check(not _gefahr,
      "ein Bauskript schreibt mit `>` direkt auf eine .env und loescht "
      "damit, was der Anwender dort eingetragen hat:\n      "
      + "\n      ".join(_gefahr))
if not _gefahr:
    print("   OK   keine .env wird ueberschrieben")


print("\n22. Flatpak und Abbild fuehren dieselben Pakete")
# `requirements-flatpak.txt` kann `requirements-paket.txt` nicht mit `-r`
# einbinden (der Bau im Sandkasten sieht die Datei nicht). Damit stehen die
# Pakete an zwei Orten. Erlaubt sind genau die Unterschiede, die die
# Flatpak-Datei selbst begruendet: `pywebview` OHNE `[qt]` und `qtpy`
# kommen dazu, PyQt kommt aus dem BaseApp und steht nirgends.


def _pakete(pfad: Path) -> dict[str, str]:
    """Name -> Schranke, ohne Kommentare, Extras und Index-Zeilen."""
    aus = {}
    for z in pfad.read_text(encoding="utf-8").splitlines():
        z = z.split("#", 1)[0].strip()
        if not z or z.startswith("-"):
            continue
        m = _re.match(r"([A-Za-z0-9_.-]+)(\[[^\]]*\])?\s*(.*)$", z)
        if m:
            aus[m.group(1).lower()] = m.group(3).replace(" ", "")
    return aus


def _indizes(pfad: Path) -> list[str]:
    return sorted(z.strip() for z in pfad.read_text(encoding="utf-8")
                  .splitlines() if z.strip().startswith("--"))


_paket_dir = WURZEL / "tools" / "paket"
_abbild = _pakete(_paket_dir / "requirements-paket.txt")
_flatpak = _pakete(_paket_dir / "requirements-flatpak.txt")
_nur_flatpak = {"pywebview", "qtpy", "setuptools"}
# gunicorn nur im Abbild: das Flatpak startet das Fenster, nie den Dienst.
_nur_abbild = {"gunicorn"}
# Seit 3.0.0 rechnet auch das Flatpak mit onnxruntime (S12); die Ausnahme
# fuer torch und transformers ist weg, und keines der beiden darf zurueck.
check(not ({"torch", "transformers"} & set(_flatpak)),
      "torch oder transformers wieder in requirements-flatpak.txt")
check(set(_flatpak) - _nur_flatpak == set(_abbild) - _nur_abbild,
      f"andere Pakete: nur im Abbild "
      f"{sorted(set(_abbild) - set(_flatpak) - _nur_abbild)}, nur im Flatpak "
      f"{sorted(set(_flatpak) - set(_abbild) - _nur_flatpak)}")
for _name, _schranke in _abbild.items():
    if _name in _flatpak:
        check(_flatpak[_name] == _schranke,
              f"{_name}: Abbild {_schranke!r}, Flatpak {_flatpak[_name]!r}")
check(not any(n.startswith("pyqt") for n in _flatpak),
      "PyQt steht in requirements-flatpak.txt — es kommt aus dem BaseApp, "
      "ein zweites waeren 525 MB doppelt")
check("[qt]" not in ohne_kommentare(
          (_paket_dir / "requirements-flatpak.txt").read_text(
              encoding="utf-8")),
      "pywebview[qt] im Flatpak zieht PyQt6 nach")
check(_indizes(_paket_dir / "requirements-paket.txt")
      == _indizes(_paket_dir / "requirements-flatpak.txt"),
      "die Index-Zeilen (CPU-torch) unterscheiden sich")
if not failures:
    print(f"   OK   {len(_abbild)} Pakete gleich, dazu {sorted(_nur_flatpak)}")


print("\n25. Kein Paket nimmt Pickle-Dateien aus dem Modellordner mit")
# ⚠️ `runs/ch-v83/training_args.bin` ist eine Pickle-Datei. Docker
# (`COPY runs/ch-v83/`), AppImage (`cp -a`) und Windows (`--add-data`)
# kopierten das ganze Verzeichnis; ausgeschlossen war nur `checkpoint-*`.
# Die Datei wird zur Laufzeit nicht gelesen (`core/modell.py`, `PFLICHT`),
# kann aber beim Oeffnen Code ausfuehren — im Paket hat sie nichts verloren.
#
# Wie Punkt 12: Windows wird AUSGEFUEHRT (auf einem kleinen Modellordner),
# die beiden anderen Verpackungen statisch gelesen — und zwar jede Endung
# einzeln, damit eine vergessene auffaellt.
_endungen25 = ["*.bin", "*.pt", "*.pth", "*.pkl", "*.ckpt", "*.pickle"]
check(all(_e in _wbm.MODELL_DRAUSSEN for _e in _endungen25)
      and "checkpoint-*" in _wbm.MODELL_DRAUSSEN,
      f"windows_bauen.MODELL_DRAUSSEN fuehrt nicht alle Endungen: "
      f"{_wbm.MODELL_DRAUSSEN}")
_docker25 = (WURZEL / ".dockerignore").read_text(encoding="utf-8")
_appimage25 = ohne_kommentare((WURZEL / "tools/paket/appimage_bauen.fish")
                              .read_text(encoding="utf-8"))
# Der Modellordner kommt aus dem Dockerfile, nicht aus dieser Datei: stuende
# er hier fest, wuerde ein neues Modell (ch-v66, 25.11.2026) die Sperre in
# `.dockerignore` am alten Namen pruefen und gruen bleiben, waehrend die
# Pickle-Datei des neuen ins Abbild reist.
import re as _re25
# Seit 2.10.0 (S12) rechnet das Abbild mit ONNX: `runs/<name>` geht nur in
# die Stufe `onnx`, ins Abbild kommt das exportierte `onnx/<name>`.
_df25 = (WURZEL / "tools/paket/Dockerfile").read_text(encoding="utf-8")
_mod25 = _re25.search(r"ENV MASCHERA_ONNX=onnx/(\S+)", _df25)
check(_mod25 is not None, "Dockerfile setzt MASCHERA_ONNX nicht")
_mod25 = _mod25.group(1) if _mod25 else "?"
check(f"COPY runs/{_mod25}/ runs/{_mod25}/" in _df25
      and f"COPY --from=onnx --chown=maschera:maschera /onnx/{_mod25}/ onnx/{_mod25}/" in _df25,
      f"Dockerfile exportiert nicht runs/{_mod25} oder nimmt onnx/{_mod25} nicht ins Abbild")
check(f"!runs/{_mod25}/" in _docker25,
      f".dockerignore laesst runs/{_mod25}/ nicht in den Bau-Kontext")
for _e in _endungen25:
    check(f"runs/{_mod25}/{_e}" in _docker25,
          f".dockerignore laesst {_e} im Modellordner nicht weg")
    check(f"-name '{_e}'" in _appimage25,
          f"appimage_bauen.fish loescht {_e} im Modellordner nicht")
# Seit 2.10.0 (S12 Schritt 3) bauen Windows und beide Macs aus dem
# ONNX-Ordner (`onnx_zusammenstellen`): der GANZE Ordner ohne Pickle, danach
# gegen `pruefsummen.json`. Bis 2.10.0-test.4 nahm der Mac-Bau eine feste
# Auswahl ohne `pruefsummen.json`, und das Paket waere beim Start
# abgebrochen. Ausgefuehrt auf einem kleinen Ordner, mit Gegenprobe.
from core import modell as _modell25
import contextlib, io
with _tf.TemporaryDirectory() as _tmp25:
    _q25 = Path(_tmp25) / "onnx"
    _q25.mkdir()
    for _n in ("model.onnx", "model.onnx.data", "tokenizer.json",
               "tokenizer_config.json", "pack.json"):
        (_q25 / _n).write_bytes(_n.encode())
    _modell25.schreibe_pruefsummen_onnx(_q25, herkunft="probe")
    (_q25 / "checkpoint-100").mkdir()
    for _n in ("training_args.bin", "x.pt", "x.pth", "x.pkl", "x.ckpt",
               "x.pickle", "checkpoint-100/optimizer.pt"):
        (_q25 / _n).write_bytes(b"x")
    _ziel25 = Path(_tmp25) / "ziel"
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            _wbm.onnx_zusammenstellen(_q25, _ziel25)
    except SystemExit as _e25:
        check(False, f"onnx_zusammenstellen bricht bei einem sauberen Export ab: {_e25}")
    _drin25 = sorted(_p.name for _p in _ziel25.rglob("*") if _p.is_file())
    check(_drin25 == ["model.onnx", "model.onnx.data", "pack.json", "pruefsummen.json",
                      "tokenizer.json", "tokenizer_config.json"],
          f"der ONNX-Ordner im Paket enthaelt {_drin25}")
    # Gegenprobe: eine veraenderte Datei bricht den Bau ab.
    (_q25 / "tokenizer.json").write_bytes(b"anders")
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            _wbm.onnx_zusammenstellen(_q25, Path(_tmp25) / "ziel2")
        _brach25 = False
    except SystemExit:
        _brach25 = True
    check(_brach25, "onnx_zusammenstellen baut weiter, obwohl eine Datei von "
          "pruefsummen.json abweicht")
if not failures:
    print("   OK   Docker, AppImage, Windows und Mac lassen Pickle und Checkpoints weg; "
          "der ONNX-Ordner kommt ganz und geprueft ins Paket")

print("\n26. Der macOS-Bau teilt die Listen mit Windows, die Workflows sind zahm")
# ⚠️ `macos_bauen.py` ist neu und auf einem Mac noch nicht gemessen. Was sich
# pruefen laesst, ohne einen Mac zu haben, ist die EIGENSCHAFT, an der ein
# Fehler am teuersten waere:
#   1. Der Bau benutzt die Zusammenstellung des Windows-Baus — dieselben
#      Listen, dieselbe Pickle-Sperre. Eine zweite, abgeschriebene Liste
#      bliebe beim naechsten Aendern zurueck (so war es bei den Paketen bis
#      0.9.58).
#   2. JEDER Workflow darf nur lesen, und jede Action ist auf einen Commit
#      festgenagelt. Eine Marke wie `@v4` laesst sich verschieben.
#   3. Der macOS-Workflow startet nur von Hand (er holt 1,2 GB und braucht
#      rund eine Stunde); der Testlauf nur bei Push und Pull Request — nie
#      `pull_request_target`, das Beitraegen von aussen Geheimnisse und
#      Schreibrechte liehe.
_mac = ohne_kommentare((WURZEL / "tools/paket/macos_bauen.py")
                       .read_text(encoding="utf-8"))
for _name in ("wb.zusammenstellen(", "wb.onnx_zusammenstellen(",
              "wb.onnx_quelle()", "wb.ballast_module()", "wb.importe()", "wb.DATEN"):
    check(_name in _mac, f"macos_bauen.py benutzt {_name} nicht — dann "
          "laufen die Listen von Windows und macOS auseinander")
# Das macOS-Paket traegt ein Symbol. Ohne `--icon` zeigt macOS das allgemeine
# einer App (der erste Test sah eine Diskette) — und der Bau meldet trotzdem
# «FERTIG». Geprueft: die Vorlage ist da und 1024 × 1024, und der Bau uebergibt
# ein `.icns` an PyInstaller.
_png = WURZEL / "tools/paket/macos-symbol-1024.png"
check(_png.is_file(), "tools/paket/macos-symbol-1024.png fehlt")
if _png.is_file():
    _kopf = _png.read_bytes()[:24]
    _b, _h = int.from_bytes(_kopf[16:20], "big"), int.from_bytes(_kopf[20:24], "big")
    check((_b, _h) == (1024, 1024), f"das macOS-Symbol misst {_b}x{_h}")
check('"--icon"' in _mac and "iconutil" in _mac and "symbol_bauen(" in _mac,
      "macos_bauen.py gibt PyInstaller kein Symbol mit (--icon, iconutil)")
_wfs = sorted((WURZEL / ".github" / "workflows").glob("*.yml")) \
    if (WURZEL / ".github" / "workflows").is_dir() else []
if not _wfs:
    print("   HINWEIS kein .github/workflows/ — Punkt 26 prueft nur den Bau")
else:
    import yaml as _yaml26
    # Genau diese Workflows. `abbild-signieren.yml` (Signatur von Hand nach
    # Digest) ist seit 2.9.0 weg: release.yml signiert jedes Abbild selbst,
    # ein zweiter Weg mit `packages: write` war nur noch Angriffsflaeche
    # (O8-G18). Ein neuer Workflow braucht hier einen Eintrag und Pruefungen.
    # `publiccode.yml` seit 2.9.0 (S3): nur der Pruefer des Standards.
    # `scorecard.yml` seit 2.9.0 (S6): OpenSSF Scorecard.
    check({_wf.name for _wf in _wfs} == {"pakete.yml", "publiccode.yml", "release.yml",
                                         "scorecard.yml", "tests.yml"},
          f"unerwartete Workflows: {sorted(_wf.name for _wf in _wfs)}")
    for _wf in _wfs:
        _w = _yaml26.safe_load(_wf.read_text(encoding="utf-8"))
        # Feste Laeufer, kein `*-latest` (Gegenpruefung Gemini 20.12.2026, G13).
        check(all(not str(_j.get("runs-on", "")).endswith("-latest")
                  for _j in (_w.get("jobs") or {}).values()),
              f"{_wf.name}: ein Job laeuft auf einem *-latest-Laeufer")
        _aus = _w.get(True, _w.get("on"))   # YAML liest `on` als True
        _ausl = set(_aus if isinstance(_aus, (list, dict)) else [_aus])
        check(_w.get("permissions") == {"contents": "read"},
              f"{_wf.name} darf mehr als lesen: {_w.get('permissions')}")
        check("pull_request_target" not in _ausl,
              f"{_wf.name} nutzt pull_request_target — das liehe Beitraegen "
              "von aussen Geheimnisse und Schreibrechte")
        _text26 = _wf.read_text(encoding="utf-8")
        _uses = re.findall(r"^\s*-?\s*uses:\s*(\S+)", _text26, re.M)
        check(len(_uses) >= 2, f"{_wf.name}: nur {len(_uses)} Actions "
              "gefunden — die Wache sucht an der falschen Stelle")
        for _u in _uses:
            # `./.github/workflows/…` ist ein Workflow DIESES Repositorys,
            # vom selben Commit wie der aufrufende; nichts zu verschieben.
            if _u.startswith("./.github/workflows/"):
                continue
            check(re.fullmatch(r"[\w./-]+@[0-9a-f]{40}", _u) is not None,
                  f"{_wf.name}: Action nicht auf einen Commit festgenagelt: "
                  f"{_u}")
        if _wf.name == "scorecard.yml":
            # Ein Job, genau diese Rechte: Befunde nach Security, Ergebnis mit
            # OIDC veroeffentlichen. Nichts am Code, kein Paket, kein Geheimnis.
            _sc26 = _w.get("jobs", {})
            check(list(_sc26) == ["analyse"]
                  and _sc26["analyse"].get("permissions") == {
                      "contents": "read", "actions": "read",
                      "security-events": "write", "id-token": "write"},
                  f"scorecard.yml: Jobs oder Rechte anders: {_sc26}")
            check(_ausl == {"branch_protection_rule", "schedule", "push"},
                  f"scorecard.yml: andere Ausloeser: {_aus}")
            check("secrets." not in _text26, "scorecard.yml greift auf Geheimnisse zu")
        if _wf.name == "publiccode.yml":
            # Nur wenn sich die Datei aendert, ohne Kommentar am Pull Request
            # und ohne mitgegebene Anmeldung.
            _pc26 = _w.get("jobs", {}).get("pruefen", {}).get("steps", [])
            check(_ausl == {"push", "pull_request"}
                  and all("publiccode.yml" in _aus[k].get("paths", []) for k in _ausl),
                  f"publiccode.yml laeuft nicht nur bei Aenderung der Datei: {_aus}")
            check(any(str(st.get("uses", "")).startswith("italia/publiccode-parser-action@")
                      and st.get("with", {}).get("comment-on-pr") in (None, False, "false")
                      for st in _pc26),
                  "publiccode.yml: Pruefer fehlt oder kommentiert Pull Requests")
            check(all(st.get("with", {}).get("persist-credentials") is False
                      for st in _pc26 if str(st.get("uses", "")).startswith("actions/checkout@")),
                  "publiccode.yml: checkout behaelt die Anmeldung")
            # Was der Pruefer verlangt und hier schon fehlte: Kontakte bei
            # `community`, Zielland Schweiz (S3, 8.12.2026).
            _pcd = _yaml26.safe_load((WURZEL / "publiccode.yml").read_text(encoding="utf-8"))
            _wart = _pcd.get("maintenance", {})
            check(_wart.get("type") not in ("community", "internal")
                  or all(k.get("name") for k in _wart.get("contacts") or [{}]),
                  "publiccode.yml: maintenance.contacts fehlt")
            # Grossbuchstaben: kleine Laendercodes meldet der Pruefer als veraltet.
            check("CH" in (_pcd.get("intendedAudience", {}).get("countries") or []),
                  "publiccode.yml: intendedAudience.countries ohne CH")
            # `genericName` ist veraltet und hoechstens 35 Zeichen lang; die
            # fr- und it-Fassung waren laenger, und der Lauf vom 8.12.2026 war
            # rot, ohne dass es jemand sah (Wartungsbericht 12.12.2026).
            for _spr, _bes in (_pcd.get("description") or {}).items():
                check("genericName" not in _bes,
                      f"publiccode.yml: description.{_spr}.genericName (veraltet)")
                check(len(_bes.get("shortDescription", "")) <= 150,
                      f"publiccode.yml: description.{_spr}.shortDescription ueber 150")
                check(all(len(_f) <= 100 for _f in _bes.get("features", [])),
                      f"publiccode.yml: description.{_spr}.features ueber 100")
        if _wf.name == "pakete.yml":
            # Von Hand, oder als Teil von `release.yml` (`workflow_call`).
            check(_ausl == {"workflow_dispatch", "workflow_call"},
                  f"der Paket-Workflow startet nicht nur von Hand: {_aus}")
        if _wf.name == "release.yml":
            # Nur ein Tag `v*` loest ein Release aus, kein Push auf main.
            # Von Hand gestartet ist es ein Probelauf: dann darf weder das
            # Release entstehen noch das Abbild nach GHCR gehen.
            check(_ausl == {"push", "workflow_dispatch"}
                  and _aus.get("push") == {"tags": ["v*"]},
                  f"release.yml startet nicht nur bei einem Tag: {_aus}")
            _jobs26 = _w.get("jobs", {})
            check(_jobs26.get("release", {}).get("if")
                  == "github.event_name == 'push'",
                  "release.yml legt auch im Probelauf ein Release an")
            _schritte26 = {_st.get("id"): _st for _st in _jobs26.get("docker", {})
                           .get("steps", []) if _st.get("id")}
            _bau26 = _schritte26.get("bau", {})
            _probe26 = _schritte26.get("probe", {})
            check(_bau26.get("if") == "github.event_name == 'push'"
                  and _probe26.get("if") == "github.event_name != 'push'"
                  and _probe26.get("with", {}).get("load") is True
                  and "push" not in _probe26.get("with", {})
                  and "outputs" not in _probe26.get("with", {}),
                  "release.yml pusht das Abbild auch im Probelauf")
            # G21 (Gesamtanalyse 1.12.2026): im Job `docker` geht das Abbild
            # nur unter seinem Digest hinaus. Namen und Signatur kommen im
            # Job `abbild`, und der wartet auf das Release.
            check("push-by-digest=true" in str(_bau26.get("with", {}).get("outputs", ""))
                  and "tags" not in _bau26.get("with", {}),
                  "release.yml setzt im Job docker schon Namen auf das Abbild")
            _abbild26 = _jobs26.get("abbild", {})
            check("release" in _abbild26.get("needs", [])
                  and _abbild26.get("if") == "github.event_name == 'push'",
                  "release.yml benennt das Abbild nicht erst nach dem Release")
            _lauf26 = " ".join(_st.get("run", "") for _st in _abbild26.get("steps", []))
            check(":latest" in _lauf26 and "cosign sign" in _lauf26 and "cosign verify" in _lauf26,
                  "release.yml: Job abbild setzt :latest nicht oder signiert nicht")
            # G10 (seit 2.8.0): signierte Herkunftsangabe am Abbild, geprueft.
            check("cosign attest --yes --type slsaprovenance1" in _lauf26
                  and "cosign verify-attestation --type slsaprovenance1" in _lauf26,
                  "release.yml: Job abbild haengt keine geprüfte Herkunftsangabe an")
            check("id-token" not in _jobs26.get("docker", {}).get("permissions", {}),
                  "release.yml: Job docker hat noch das Recht zum Signieren")
            # G15 (seit 2.6.0): trivy haelt vor dem Benennen an, mit fester
            # Fassung und Pruefsumme statt einer Action.
            _tr26 = next((_st for _st in _jobs26.get("docker", {}).get("steps", [])
                          if "trivy" in str(_st.get("name", ""))), {})
            _env26 = _tr26.get("env", {})
            # SHA256SUMS signiert und SBOM fuer alle Pakete (seit 2.6.0).
            _rel26 = " ".join(_st.get("run", "") + str(_st.get("with", {}))
                              for _st in _jobs26.get("release", {}).get("steps", []))
            check("cosign sign-blob" in _rel26 and "cosign verify-blob" in _rel26
                  and _jobs26.get("release", {}).get("permissions", {}).get("id-token") == "write",
                  "release.yml: SHA256SUMS wird nicht signiert")
            # S5/O8-G7 (seit 2.9.0): Herkunftsnachweis fuer jede Datei des
            # Release, gleich danach geprueft.
            _attest26 = [_st for _st in _jobs26.get("release", {}).get("steps", [])
                         if str(_st.get("uses", "")).startswith("actions/attest-build-provenance@")]
            check(len(_attest26) == 1 and _attest26[0].get("with", {}).get("subject-path") == "aus/*"
                  and "gh attestation verify" in _rel26
                  and _jobs26.get("release", {}).get("permissions", {}).get("attestations") == "write",
                  "release.yml: keine geprueften Herkunftsnachweise fuer alle Dateien")
            for _art26 in ("windows", "macos-arm64", "macos-x86_64", "flatpak"):
                check(f"-{_art26}.spdx.json" in _rel26, f"release.yml: keine SBOM fuer {_art26}")
            # G21 (12.12.2026): das Flatpak laesst den Ballast weg wie Docker
            # und AppImage, und seine SBOM kommt aus den gepruefsummten Raedern.
            _fy26 = (WURZEL / "tools/paket/ch.maschera.Maschera.yml").read_text(encoding="utf-8")
            check("tools/paket/ballast.txt" in _fy26, "Flatpak: Ballast nicht entfernt")
            sys.path.insert(0, str(WURZEL / "tools/paket"))
            import flatpak_sbom_liste as _fs26
            _ls26 = _fs26.liste()
            check(any(x.startswith("onnxruntime==") for x in _ls26)
                  and any(x.startswith("pymupdf==") for x in _ls26),
                  f"Flatpak-SBOM ohne onnxruntime oder pymupdf: {_ls26[:5]}")
            check("flatpak_sbom_liste.py" in _rel26, "release.yml: keine Liste fuer die Flatpak-SBOM")
            # G21 (Gegenpruefung 4.12.2026): kein Paket ohne gruene
            # Pruefungen auf dem Tag. Jeder Bau wartet auf `tests`, und
            # `tests` ist die Testsuite samt ruff aus tests.yml.
            check(_jobs26.get("tests", {}).get("uses") == "./.github/workflows/tests.yml",
                  "release.yml: kein Job tests aus tests.yml")
            for _bau in ("pakete", "appimage", "flatpak", "docker"):
                _n26 = _jobs26.get(_bau, {}).get("needs", [])
                check("tests" in (_n26 if isinstance(_n26, list) else [_n26]),
                      f"release.yml: Job {_bau} baut ohne gruene Pruefungen")
            # Das Grundabbild auf einem Digest, nicht nur auf dem Tag.
            _df26 = (WURZEL / "tools/paket/Dockerfile").read_text(encoding="utf-8")
            _from26 = re.findall(r"^FROM (\S+)", _df26, re.M)
            check(_from26 and all(re.search(r"@sha256:[0-9a-f]{64}$", _f) for _f in _from26),
                  f"Dockerfile: Grundabbild nicht auf einen Digest festgelegt: {_from26}")
            # G16 (12.12.2026): auch jedes Container-Abbild eines Jobs.
            _bild26 = [str(j.get("container", {}).get("image", "")) for j in _jobs26.values()
                       if isinstance(j.get("container"), dict)]
            check(_bild26 and all(re.search(r"@sha256:[0-9a-f]{64}$", b) for b in _bild26),
                  f"release.yml: Container-Abbild nicht auf einen Digest festgelegt: {_bild26}")
            check(re.fullmatch(r"\d+\.\d+\.\d+", str(_env26.get("TRIVY_FASSUNG", "")))
                  and re.fullmatch(r"[0-9a-f]{64}", str(_env26.get("TRIVY_SHA256", "")))
                  and "sha256sum -c" in _tr26.get("run", "")
                  and "--exit-code 1" in _tr26.get("run", ""),
                  "release.yml: trivy fehlt, ohne feste Fassung, Pruefsumme oder Abbruch")
            check("pull: true" in _text26,
                  "release.yml baut das Abbild ohne `pull: true`")
        if _wf.name == "tests.yml":
            # `workflow_call`: der Job `tests` in release.yml ruft ihn auf
            # (G21, Gegenpruefung 4.12.2026).
            check(_ausl == {"push", "pull_request", "workflow_call"},
                  f"der Testlauf startet bei etwas anderem als Push, "
                  f"Pull Request und dem Release: {_aus}")
            check({"ruff", "tests"} <= set(_w.get("jobs", {})),
                  "tests.yml: Job tests oder ruff fehlt")
# 4. Dependabot hebt Untergrenzen NICHT auf die neueste Fassung an. Die
#    Untergrenzen in den Requirements sind die kleinste Fassung ohne bekannte
#    Luecke; ohne `increase-if-necessary` machte Dependabot am ersten Tag
#    zehn Pull Requests, die genau das zunichte machten (3.10.2026).
_dep = WURZEL / ".github" / "dependabot.yml"
if _dep.is_file():
    import yaml as _yaml26b
    _d = _yaml26b.safe_load(_dep.read_text(encoding="utf-8"))
    _pip = [_u for _u in _d.get("updates", [])
            if _u.get("package-ecosystem") == "pip"]
    check(len(_pip) >= 1, "dependabot.yml hat keinen pip-Eintrag mehr")
    for _u in _pip:
        check(_u.get("versioning-strategy") == "increase-if-necessary",
              f"dependabot.yml: pip {_u.get('directory')} hebt die "
              "Untergrenze auf die neueste Fassung an")
if not failures:
    print(f"   OK   gemeinsame Listen; {len(_wfs)} Workflows: nur lesen, "
          "Actions gepinnt, richtige Ausloeser")

print("\n29. Die Bauten holen das neueste Python, nicht das, was gerade daliegt")
# Docker und AppImage bauen auf einer Python-Fassung, die nicht aus den
# Requirements kommt. Ohne `--pull` bzw. `uv python upgrade` bleibt jeder
# Bau beim zuletzt geholten Stand — 1.0.3 lag als AppImage auf 3.13.15,
# als die Luecke in `zipfile` schon in 3.13.16 behoben war (11.10.2026).
_bauen29 = (WURZEL / "tools" / "paket" / "bauen.fish").read_text(encoding="utf-8")
check(re.search(r"^\s*docker build [^\n]*--pull", _bauen29, re.M) is not None,
      "bauen.fish: `docker build` ohne `--pull`")
_app29 = (WURZEL / "tools" / "paket" / "appimage_bauen.fish").read_text(encoding="utf-8")
check(re.search(r"^uv python upgrade ", _app29, re.M) is not None,
      "appimage_bauen.fish: kein `uv python upgrade`")
if not failures:
    print("   OK   docker build --pull, uv python upgrade")

print("\n32. Kein Zusatzindex: torch einzeln vom CPU-Index, alles andere von PyPI")
# Befund Lockpick, 28.10.2026: `--extra-index-url download.pytorch.org` in
# den Paketlisten ERGAENZTE PyPI fuer JEDES Paket, und pip nimmt die
# hoechste Fassung aus beiden Quellen. Der PyTorch-Index fuehrt Kopien
# fremder Pakete; das ist Dependency Confusion. Jetzt holen die Bauwege das
# torch-Rad einzeln, ohne Abhaengigkeiten, und geben es als Datei mit.
_vor32 = len(failures)
_listen32 = sorted(set(WURZEL.glob("requirements*.txt"))
                   | set((WURZEL / "tools/paket").glob("requirements*.txt")))
check(len(_listen32) >= 4, f"zu wenige Paketlisten gefunden: {_listen32}")
for _f32 in _listen32:
    for _z32 in _f32.read_text(encoding="utf-8").splitlines():
        _z32 = _z32.split("#", 1)[0].strip()
        check(not re.match(r"(--extra-index-url|--index-url|-i\s|--find-links|-f\s)", _z32),
              f"{_f32.relative_to(WURZEL)}: «{_z32}» setzt eine weitere Paketquelle; "
              f"sie gaelte fuer jedes Paket der Liste")
# In den Bauwegen: nirgends ein Zusatzindex, und wo torch vom CPU-Index
# kommt, nur ohne Abhaengigkeiten.
_bau32 = ["tools/paket/Dockerfile", "tools/paket/appimage_bauen.fish",
          "tools/paket/onnx_bauen.fish",
          ".github/workflows/tests.yml", ".github/workflows/pakete.yml",
          ".github/workflows/release.yml"]
for _f32 in _bau32:
    _q32 = re.sub(r"(^|\s)#.*$", "", (WURZEL / _f32).read_text(encoding="utf-8"), flags=re.M)
    check("--extra-index-url" not in _q32, f"{_f32}: --extra-index-url")
    # Fortgesetzte Zeilen zusammenziehen, dann jeden pip-Aufruf ansehen.
    _q32 = re.sub(r"\\\n\s*", " ", _q32)
    for _aufruf in re.findall(r"pip[3]? (?:install|download)[^\n&]*", _q32):
        # Als ganze Adresse gesucht, nicht als Teilwort: so meint die Zeile
        # genau den CPU-Index (CodeQL py/incomplete-url-substring-sanitization).
        if re.search(r"https://download\.pytorch\.org/whl/cpu\b", _aufruf):
            check("--no-deps" in _aufruf,
                  f"{_f32}: torch vom CPU-Index MIT Abhaengigkeiten: {_aufruf.strip()[:90]}")
for _f32 in ("tools/paket/Dockerfile", "tools/paket/onnx_bauen.fish",
             ".github/workflows/tests.yml"):
    _q32 = (WURZEL / _f32).read_text(encoding="utf-8")
    check("torch-*.whl" in _q32 and "download.pytorch.org/whl/cpu" in _q32,
          f"{_f32}: holt das torch-Rad nicht einzeln vom CPU-Index")
if len(failures) == _vor32:
    print(f"   OK   {len(_listen32)} Paketlisten ohne weitere Quelle, torch einzeln und ohne Abhaengigkeiten")

print("\n33. Mac-Pakete: Minimum je Architektur, Intel ohne torch")
# Seit dem 23.11.2026. Gemessen am DMG 2.3.3: torch-Teile verlangten
# macOS 14, die Info.plist nannte nichts, das README sagte «M1 oder neuer».
# Das Minimum steht an drei Stellen (MINIMUM in macos_bauen.py,
# MACOSX_DEPLOYMENT_TARGET je Job, macho_pruefen danach) und muss gleich sein.
_vor33 = len(failures)
_mb33 = (WURZEL / "tools/paket/macos_bauen.py").read_text(encoding="utf-8")
_min33 = re.search(r'^MINIMUM = \{"arm64": "([\d.]+)", "x86_64": "([\d.]+)"\}', _mb33, re.M)
check(_min33 is not None, "macos_bauen.py: MINIMUM nicht gefunden")
_wf33 = (WURZEL / ".github/workflows/pakete.yml").read_text(encoding="utf-8")
if _min33:
    for _job33, _arch33, _soll33 in (("macos", "arm64", _min33[1]),
                                     ("macos-intel", "x86_64", _min33[2])):
        _block33 = re.search(rf"^  {re.escape(_job33)}:\n(.*?)(?=^  [a-z][a-z0-9-]*:\n|\Z)",
                             _wf33, re.M | re.S)
        check(_block33 is not None, f"pakete.yml: Job {_job33} fehlt")
        if _block33:
            _b33 = _block33[1]
            check(f'MACOSX_DEPLOYMENT_TARGET: "{_soll33}"' in _b33,
                  f"pakete.yml {_job33}: MACOSX_DEPLOYMENT_TARGET nicht {_soll33}")
            check(f"macho_pruefen.py dist/macos-bau/dist/MASCHERA.app --arch {_arch33}" in _b33,
                  f"pakete.yml {_job33}: keine Pruefung der Programmdateien fuer {_arch33}")
            check("referenz_pruefen.py" in _b33,
                  f"pakete.yml {_job33}: kein Vergleich mit der Referenz")
            check("continue-on-error" not in re.split(r"\n      - ", _b33.split("Rauchtest und Referenz", 1)[-1], maxsplit=1)[0],
                  f"pakete.yml {_job33}: Rauchtest bricht den Lauf nicht ab")
# Intel: ohne torch und transformers, onnxruntime fest auf 1.23.2 (das letzte
# x86_64-Rad), und der Export im CI prueft streng gegen torch.
_intel33 = (WURZEL / "tools/paket/requirements-macos-intel.txt").read_text(encoding="utf-8")
_pak33 = {re.split(r"[<>=!\[ ]", z.split("#")[0].strip())[0].lower()
          for z in _intel33.splitlines() if z.split("#")[0].strip()}
check(not ({"torch", "transformers"} & _pak33),
      f"requirements-macos-intel.txt traegt {sorted({'torch','transformers'} & _pak33)}")
check(re.search(r"^onnxruntime==1\.23\.2\b", _intel33, re.M) is not None,
      "requirements-macos-intel.txt: onnxruntime nicht fest auf 1.23.2")
check("onnx_vergleich.py --torch runs/ch-v83 --onnx onnx-fp32 --streng" in _wf33,
      "pakete.yml: ONNX-Export ohne strengen Vergleich mit torch")
# Seit 2.8.0 steht die Fassung in den Sperrlisten (Punkt 44): beide gleich.
_ort33 = [re.search(r"^onnxruntime==(\S+)", (WURZEL / "tools/paket/sperre" / _n).read_text(encoding="utf-8"), re.M)
          for _n in ("linux-onnx.txt", "macos-intel.txt", "macos.txt", "windows.txt",
                     "linux-paket.txt", "linux-appimage.txt")]
check(all(_ort33) and {_m[1] for _m in _ort33} == {"1.23.2"}
      and "sperre/linux-onnx.txt" in _wf33,
      "pakete.yml: Export prueft nicht mit derselben onnxruntime wie das Paket")
check("--no-quantize" in _wf33 and "--no-trim" in _wf33,
      "pakete.yml: Intel-Modell nicht als unbeschnittenes FP32 exportiert")
# Seit 3.5.0 (T-MODELL-19): die Wortschatz-Tabelle als fp16, auf JEDEM Bauweg.
# Fehlt der Schalter an einem, ist ein Paket 390 MB groesser als die anderen.
for _weg33 in (".github/workflows/pakete.yml", "tools/paket/Dockerfile", "tools/paket/onnx_bauen.fish"):
    _bau33 = re.sub(r"\\\n\s*", " ", ohne_kommentare((WURZEL / _weg33).read_text(encoding="utf-8")))
    _zeilen33 = [z for z in _bau33.splitlines() if "build_release.py --checkpoint" in z]
    check(bool(_zeilen33) and all("--tabelle-halb" in z for z in _zeilen33),
          f"{_weg33}: Export ohne --tabelle-halb")
_rel33 = (WURZEL / ".github/workflows/release.yml").read_text(encoding="utf-8")
check("aus/MASCHERA-latest-x86_64.dmg" in _rel33,
      "release.yml: das Intel-DMG kommt nicht ins Release")
# Die App findet ein mitgeliefertes ONNX-Modell vor jeder Suche nach `runs/`.
_fe33 = "\n".join(_p.read_text(encoding="utf-8") for _p in [WURZEL / "app" / "fenster.py", *sorted((WURZEL / "app").glob("fenster_*.py"))])
_p_onnx, _p_man = _fe33.find("suche_onnx("), _fe33.find("_treffer = _modell.gefunden(")
check(0 < _p_onnx < _p_man, "fenster.py: suche_onnx steht nicht vor der Suche nach runs/")
# Der Leser der Programmdateien erkennt, was er erkennen soll.
import importlib.util as _ilu33, plistlib as _pl33, struct as _st33, tempfile as _tf33
_sp33 = _ilu33.spec_from_file_location("_macho33", WURZEL / "tools/paket/macho_pruefen.py")
_mp33 = _ilu33.module_from_spec(_sp33)
_sp33.loader.exec_module(_mp33)
def _mo33(cpu, minos):
    lc = _st33.pack("<IIIIII", 0x32, 24, 1, (minos[0] << 16) | (minos[1] << 8), 0, 0)
    return _st33.pack("<IiIIIIII", 0xFEEDFACF, cpu, 0, 2, 1, len(lc), 0, 0) + lc
def _app33(wurzel, teile, ls):
    a = Path(wurzel) / "X.app"
    (a / "Contents/MacOS").mkdir(parents=True)
    for i, (c, m) in enumerate(teile):
        (a / f"Contents/MacOS/b{i}").write_bytes(_mo33(c, m))
    (a / "Contents/Info.plist").write_bytes(_pl33.dumps({"LSMinimumSystemVersion": ls}))
    return a
import contextlib as _cl33, io as _io33
with _tf33.TemporaryDirectory() as _d33, _cl33.redirect_stdout(_io33.StringIO()):
    _gut = _mp33.pruefe(_app33(_d33 + "/g", [(0x01000007, (10, 13)), (0x01000007, (13, 0))], "13.0"), "x86_64", "13.0")
    _hoch = _mp33.pruefe(_app33(_d33 + "/h", [(0x01000007, (14, 0))], "13.0"), "x86_64", "13.0")
    _arch = _mp33.pruefe(_app33(_d33 + "/a", [(0x0100000C, (11, 0))], "13.0"), "x86_64", "13.0")
    _plist = _mp33.pruefe(_app33(_d33 + "/p", [(0x01000007, (12, 0))], "12.0"), "x86_64", "13.0")
    # Fett (zwei Teile, einer arm64) und eine Java-Klasse mit derselben Magie.
    _fett_app = _app33(_d33 + "/f", [], "13.0")
    _x, _a = _mo33(0x01000007, (13, 0)), _mo33(0x0100000C, (11, 0))
    _kopf = _st33.pack(">II", 0xCAFEBABE, 2) + _st33.pack(">iIIII", 0x01000007, 3, 64, len(_x), 0) \
        + _st33.pack(">iIIII", 0x0100000C, 0, 64 + len(_x), len(_a), 0)
    (_fett_app / "Contents/MacOS/fett").write_bytes(_kopf + b"\0" * (64 - len(_kopf)) + _x + _a)
    (_fett_app / "Contents/MacOS/Klasse.class").write_bytes(_st33.pack(">IHH", 0xCAFEBABE, 0, 65) + b"\0" * 20)
    _fett = _mp33.pruefe(_fett_app, "x86_64", "13.0")
check(_gut == [], f"macho_pruefen weist ein passendes Buendel zurueck: {_gut}")
check(any("verlangt macOS 14.0" in f for f in _hoch), "macho_pruefen uebersieht ein zu hohes Minimum")
check(any("Architektur arm64" in f for f in _arch), "macho_pruefen uebersieht die falsche Architektur")
check(any("LSMinimumSystemVersion" in f for f in _plist), "macho_pruefen uebersieht die Info.plist")
check(any("fett: Architektur arm64" in f for f in _fett) and len(_fett) == 1,
      f"macho_pruefen liest fette Dateien oder Java-Klassen falsch: {_fett}")
if len(failures) == _vor33:
    print(f"   OK   arm64 ab {_min33[1]}, Intel ab {_min33[2]} ohne torch; Pruefung der Programmdateien greift")

print("\n34. Windows-Rauchtest haelt das Release an; Windows und Mac bauen ohne torch")
# Entscheid 28.11.2026: im Release-Lauf (Aufruf aus release.yml) haelt ein
# gescheiterter Start an, nur der Handlauf bleibt ein Messwert.
_vor34 = len(failures)
_pak34 = (WURZEL / ".github/workflows/pakete.yml").read_text(encoding="utf-8")
_rauch34 = re.search(r"- name: Rauchtest \(haelt im Release an\)\n\s+continue-on-error: (.+)", _pak34)
check(_rauch34 is not None and _rauch34[1].strip() == "${{ github.event_name == 'workflow_dispatch' }}",
      f"pakete.yml: Windows-Rauchtest haelt das Release nicht an ({_rauch34[1] if _rauch34 else 'fehlt'})")
# Seit 2.8.0 (Ge22) auch dort die Referenzbriefe, und eine Abweichung haelt an.
_win34 = _pak34.split("- name: Rauchtest (haelt im Release an)", 1)[-1].split("upload-artifact", 1)[0]
check("referenz_pruefen.py http://127.0.0.1:4141 || ref=1" in _win34
      and '[ "$ref" = 0 ] || {' in _win34 and "exit 1; }" in _win34.split('[ "$ref" = 0 ]', 1)[-1],
      "pakete.yml: der Windows-Rauchtest vergleicht nicht mit der Referenz")
check("uses: ./.github/workflows/pakete.yml" in (WURZEL / ".github/workflows/release.yml").read_text(encoding="utf-8"),
      "release.yml ruft pakete.yml nicht auf")
_wb34 = (WURZEL / "tools/paket/windows_bauen.py").read_text(encoding="utf-8")
_mb34 = (WURZEL / "tools/paket/macos_bauen.py").read_text(encoding="utf-8")
# Seit 2.10.0 (S12 Schritt 3): Windows und beide Macs rechnen mit ONNX. Der
# Bau bricht ab, wenn torch oder transformers in der Umgebung liegt (sonst
# naehme die Importliste es mit), und wenn onnxruntime fehlt.
_wbo34 = ohne_kommentare(_wb34)
_mbo34 = ohne_kommentare(_mb34)
check(re.search(r'for fremd in \("torch", "transformers"\):\s*if importlib\.util\.find_spec\(fremd\) is not None:\s*raise SystemExit', _wbo34) is not None,
      "windows_bauen.onnx_quelle bricht bei torch oder transformers nicht ab")
check(re.search(r"def main\(\).*?quelle = onnx_quelle\(grafikkarte\)", _wbo34, re.S) is not None
      and "onnx_quelle = wb.onnx_quelle()" in _mbo34,
      "windows_bauen.py oder macos_bauen.py ruft onnx_quelle nicht auf")
for _n34, _q34 in (("windows_bauen.py", _wbo34), ("macos_bauen.py", _mbo34)):
    check('if "onnxruntime" not in liste:\n        raise SystemExit' in _q34,
          f"{_n34}: baut weiter ohne onnxruntime in der Importliste")
    check("torch" not in re.sub(r"TORCH_FREMD|\(\"torch\", \"transformers\"\)", "", _q34),
          f"{_n34}: nennt torch noch ausserhalb der Abbruchpruefung")
# Im Workflow: beide Jobs warten auf den Export, bauen daraus und pruefen im
# Rauchtest, dass das Paket mit ONNX rechnet; kein torch-Index mehr.
for _job34 in ("macos", "windows"):
    _b34 = re.search(rf"^  {_job34}:\n(.*?)(?=^  [a-z][a-z0-9-]*:\n|\Z)", _pak34, re.M | re.S)
    _b34 = _b34[1] if _b34 else ""
    check("needs: onnx-export" in _b34 and "MASCHERA_ONNX: onnx-fp32" in _b34
          and "name: onnx-fp32" in _b34,
          f"pakete.yml {_job34}: baut nicht aus dem ONNX-Export")
    check(not [z for z in _b34.splitlines() if "pip " in z and "torch" in z]
          and "download.pytorch.org" not in _b34,
          f"pakete.yml {_job34}: installiert noch torch")
    check('''"modell": *"[^"]*onnx''' in _b34,
          f"pakete.yml {_job34}: Rauchtest prueft nicht, dass mit ONNX gerechnet wird")
    check("mcp_pruefen.py" in _b34, f"pakete.yml {_job34}: MCP wird nicht gemessen")
if len(failures) == _vor34:
    print("   OK   Rauchtest mit Referenz im Release scharf; Windows und Mac ohne torch, "
          "aus dem ONNX-Export, im Rauchtest mit ONNX")

print("\n35. Gegenpruefung 28.11.2026 (gering): kein Zugriffsprotokoll, vier Schalter, pip weg")
_vor35 = len(failures)
_pk35 = WURZEL / "tools" / "paket"
check("--access-logfile" not in ohne_kommentare((_pk35 / "Dockerfile").read_text(encoding="utf-8")),
      "das Abbild schreibt ein Zugriffsprotokoll (NFA-031)")
for _datei35 in ("Dockerfile", "AppRun", "windows_start.py", "maschera-start"):
    _q35 = (_pk35 / _datei35).read_text(encoding="utf-8")
    for _s35 in ("ORT_DISABLE_TELEMETRY", "HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE",
                 "HF_HUB_DISABLE_TELEMETRY"):
        check(_s35 in _q35, f"{_datei35} setzt {_s35} nicht")
check("site-packages/pip" in ohne_kommentare((_pk35 / "appimage_bauen.fish").read_text(encoding="utf-8")),
      "die AppImage behaelt pip")
check("gunicorn" not in _pakete(_pk35 / "requirements-flatpak.txt")
      and "gunicorn" not in (_pk35 / "flatpak-python-deps.json").read_text(encoding="utf-8"),
      "das Flatpak bringt gunicorn mit, startet aber nie den Dienst")
_wb35 = (_pk35 / "windows_bauen.py").read_text(encoding="utf-8")
check("for muster in draussen():" in _wb35.split("def importe", 1)[-1].split("\ndef ", 1)[0],
      "windows_bauen.importe liest die Werkstattdateien aus draussen.txt mit")
if len(failures) == _vor35:
    print("   OK   kein Zugriffsprotokoll, Schalter in allen Startern, pip und gunicorn weg, Importe ohne Werkstatt")

print("\n38. AppImage: Update-Angabe im GitHub-Format, damit Paketmanager die Quelle kennen")
# Rueckmeldung 2.12.2026: Gear Lever und der CachyOS-Paketinstaller merkten
# sich die GitHub-Quelle nicht. Sie lesen `gh-releases-zsync|…`, nicht
# `zsync|https://…`.
_vor38 = len(failures)
_ai38 = (WURZEL / "tools/paket/appimage_bauen.fish").read_text(encoding="utf-8")
check('"gh-releases-zsync|$gh[2]|$gh[3]|latest|$STABIL.zsync"' in _ai38 and '-u "$ANGABE"' in _ai38,
      "appimage_bauen.fish setzt keine gh-releases-zsync-Angabe")
_rw38 = (WURZEL / ".github/workflows/release.yml").read_text(encoding="utf-8")
check(re.search(r"MASCHERA_UPDATE_URL: https://github\.com/[^/]+/[^/]+/releases/latest/download\s", _rw38),
      "release.yml baut die AppImage nicht mit der GitHub-Adresse")
if len(failures) == _vor38:
    print("   OK   gh-releases-zsync aus der GitHub-Adresse")

print("\n41. Ballast der Python-Umgebung: eine Liste, beide Bauwege lesen sie")
# G22: torch/test und torch/include (rund 170 MB) lagen in Abbild und
# AppImage, geladen werden sie nie. Die Liste steht EINMAL; ein Eintrag,
# den es in der installierten Fassung nicht mehr gibt, waere still wirkungslos.
_vor41 = len(failures)
_bl41 = [z.strip() for z in (WURZEL / "tools/paket/ballast.txt").read_text(encoding="utf-8").splitlines()
         if z.strip() and not z.lstrip().startswith("#")]
check(_bl41, "ballast.txt ist leer")
check("/bau/ballast.txt" in (WURZEL / "tools/paket/Dockerfile").read_text(encoding="utf-8"),
      "das Dockerfile liest ballast.txt nicht")
check("tools/paket/ballast.txt" in (WURZEL / "tools/paket/appimage_bauen.fish").read_text(encoding="utf-8"),
      "appimage_bauen.fish liest ballast.txt nicht")
# Was als Ballast weggeht, darf der eigene Code nie importieren (seit 2.10.0:
# sympy, mpmath, huggingface_hub, hf_xet). Ein Import faende das Modul im
# Paket nicht, und zwar erst beim Anwender.
_mod41 = {_e.removesuffix(".py") for _e in _bl41 if "/" not in _e}
for _p41 in sorted([*(WURZEL / "core").rglob("*.py"), *(WURZEL / "app").glob("*.py")]):
    _q41 = ohne_kommentare(_p41.read_text(encoding="utf-8"))
    for _m41 in _mod41:
        check(not re.search(rf"^\s*(?:from|import)\s+{_m41}\b", _q41, re.M),
              f"{_p41.relative_to(WURZEL)} importiert {_m41}, das ballast.txt aus dem Paket nimmt")
# Ob die Eintraege in der CPU-Fassung der Pakete stehen, laesst sich hier
# nicht pruefen (die Entwicklungsumgebung hat eine andere torch-Fassung);
# gemessen wird es am gebauten Abbild (UEBERGABE v602).
if len(failures) == _vor41:
    print(f"   OK   {len(_bl41)} Eintraege, Dockerfile und AppImage lesen sie")

print("\n42. Eingefrorene Pakete lassen `kernels` draussen")
# Release-Lauf 4.12.2026: transformers zieht `kernels`, PyInstaller packte es
# ohne seine Datendateien ein, und Windows und Mac arm64 starteten nicht.
# Beide Bauwege lesen dieselbe Liste in windows_bauen.py.
_vor42 = len(failures)
_wb42 = (WURZEL / "tools/paket/windows_bauen.py").read_text(encoding="utf-8")
_mb42 = (WURZEL / "tools/paket/macos_bauen.py").read_text(encoding="utf-8")
_m42 = re.search(r"^AUSSCHLIESSEN = \(([^)]*)\)", _wb42, re.M)
check(_m42 and '"kernels"' in _m42.group(1), "AUSSCHLIESSEN nennt kernels nicht")
# Seit 2.10.0 dazu `ballast.txt` (sympy, mpmath, huggingface_hub, hf_xet).
check('for modul in (*AUSSCHLIESSEN, *ballast_module()):\n        argumente += ["--exclude-module", modul]' in _wb42,
      "windows_bauen.py gibt AUSSCHLIESSEN und ballast.txt nicht an PyInstaller")
check('for modul in (*wb.AUSSCHLIESSEN, *wb.ballast_module()):\n        argumente += ["--exclude-module", modul]' in _mb42,
      "macos_bauen.py gibt AUSSCHLIESSEN und ballast.txt nicht an PyInstaller")
check(_wbm.ballast_module() == ["sympy", "isympy", "mpmath", "huggingface_hub", "hf_xet"],
      f"ballast_module liest ballast.txt falsch: {_wbm.ballast_module()}")
# Seit 2.8.0 auch Docker und AppImage (Gemini-Bericht 5.12.2026): dort lief
# es dank `use_kernels=False` harmlos mit, aber ohne Grund. Flatpak ist auf
# eine transformers-Fassung ohne `kernels` festgelegt (flatpak-python-deps).
_df42 = (WURZEL / "tools/paket/Dockerfile").read_text(encoding="utf-8")
_ai42 = (WURZEL / "tools/paket/appimage_bauen.fish").read_text(encoding="utf-8")
_fp42 = (WURZEL / "tools/paket/flatpak-python-deps.json").read_text(encoding="utf-8")
# Seit 2.10.0 traegt das Abbild kein transformers mehr, und die Pruefung im
# Dockerfile bricht ab, wenn es doch hineingeraet; `kernels` haengt daran.
check("('torch', 'transformers')" in _df42 and "kernels" not in
      (WURZEL / "tools/paket/sperre/linux-paket.txt").read_text(encoding="utf-8"),
      "das Dockerfile laesst kernels drin")
check("rm -rf $BAU/usr/lib/python/kernels $BAU/usr/lib/python/kernels-*.dist-info" in _ai42,
      "appimage_bauen.fish laesst kernels drin")
check("kernels" not in _fp42, "das Flatpak bringt kernels mit")
if len(failures) == _vor42:
    print("   OK   Windows, macOS, Docker und AppImage ohne kernels, Flatpak hat es nicht")

print("\n43. Der Container ist gehaertet, in beiden Compose-Dateien")
# Gegenpruefung Gemini 5.12.2026 (Ge16): `/tmp` war beschreibbar UND
# ausfuehrbar, der einzige solche Ort im schreibgeschuetzten Container.
# Die Haertung stand bis dahin nur in den Dateien, in keiner Pruefung.
_vor43 = len(failures)
# `compose.traefik.yaml` nennt den eigenen Server und bleibt im oeffentlichen
# Paket zurueck (`oeffentlich_paket.py`); dort wird nur `compose.yaml` geprueft.
_arbeitsbaum43 = (WURZEL / "tools" / "intern.txt").is_file()
for _c43 in ("tools/paket/compose.yaml", "tools/paket/compose.traefik.yaml"):
    if not (WURZEL / _c43).is_file() and not _arbeitsbaum43 and "traefik" in _c43:
        continue
    _t43 = (WURZEL / _c43).read_text(encoding="utf-8")
    check(re.search(r"^\s*read_only: true", _t43, re.M), f"{_c43}: nicht schreibgeschuetzt")
    _tmp43 = re.search(r"^\s*- /tmp:(\S+)", _t43, re.M)
    check(_tmp43 and {"noexec", "nosuid", "nodev"} <= set(_tmp43.group(1).split(",")),
          f"{_c43}: /tmp ohne noexec,nosuid,nodev")
    check("no-new-privileges:true" in _t43, f"{_c43}: ohne no-new-privileges")
    check(re.search(r"cap_drop:\s*\n\s*- ALL", _t43), f"{_c43}: Faehigkeiten nicht abgelegt")
if len(failures) == _vor43:
    print("   OK   read_only, /tmp noexec/nosuid/nodev, no-new-privileges, cap_drop ALL")

print("\n44. Docker und AppImage installieren nur aus Sperrlisten mit Pruefsummen")
# Seit 2.8.0 (G8, Ge12): die Listen `requirements-*.txt` nennen nur
# Untergrenzen, und derselbe Bau zog an zwei Tagen verschiedene Pakete.
# `tools/paket/sperren.fish` erzeugt daraus die Sperrlisten; die Bauwege
# installieren mit `--require-hashes --no-deps`. Hier: jede Sperrliste
# traegt Pruefsummen, deckt ihre Quellliste ab und erfuellt deren Grenzen,
# und kein pip-Aufruf in den Bauwegen geht an ihr vorbei.
from packaging.requirements import Requirement as _Req44
from packaging.utils import canonicalize_name as _kn44
_vor44 = len(failures)
_sp44 = WURZEL / "tools/paket/sperre"

def _sperre44(name):
    """{paket: fassung} und die Zahl der Pakete ohne Pruefsumme."""
    _t = (_sp44 / name).read_text(encoding="utf-8")
    check(_t.startswith("# ERZEUGT von tools/paket/sperren.fish"),
          f"sperre/{name}: nicht von sperren.fish erzeugt")
    _bloecke = re.split(r"\n(?=[a-z0-9])", re.sub(r"(?m)^#.*\n?", "", _t).strip())
    _pakete, _ohne = {}, 0
    for _b in _bloecke:
        _m = re.match(r"([A-Za-z0-9_.\-]+)==(\S+)", _b)
        check(_m is not None, f"sperre/{name}: Zeile ohne feste Fassung: {_b[:60]}")
        if _m:
            _pakete[_kn44(_m[1])] = _m[2]
            _ohne += "--hash=sha256:" not in _b
    check(_ohne == 0, f"sperre/{name}: {_ohne} Paket(e) ohne Pruefsumme")
    return _pakete

def _quelle44(pfad, gesehen=None):
    """Die Anforderungen einer Liste, mit `-r` aufgeloest."""
    _anf = []
    for _z in pfad.read_text(encoding="utf-8").splitlines():
        _z = _z.split("#", 1)[0].strip()
        if _z.startswith("-r "):
            _anf += _quelle44(pfad.parent / _z[3:].strip())
        elif _z:
            _anf.append(_Req44(_z))
    return _anf

# Sperrliste, Quellliste, wo torch herkommt (None: in der Liste selbst,
# "": gar nicht), was nicht hinein darf.
_plan44 = (
    ("linux-paket.txt", "tools/paket/requirements-paket.txt", "", ("torch", "transformers", "pymupdf")),
    ("linux-appimage.txt", "tools/paket/requirements-appimage.txt", "", ("torch", "transformers", "pymupdf")),
    ("linux-onnx.txt", "tools/paket/requirements-onnx-export.txt", "linux-torch.txt", ("torch", "pymupdf")),
    ("windows.txt", "tools/paket/requirements-windows.txt", "", ("torch", "transformers", "pymupdf")),
    # Fuer 4.0.0: `onnxruntime-directml` ersetzt dort `onnxruntime`.
    ("windows-grafikkarte.txt", "tools/paket/requirements-windows-grafikkarte.txt", "",
     ("torch", "transformers", "pymupdf", "onnxruntime")),
    ("macos.txt", "tools/paket/requirements-macos.txt", "", ("torch", "transformers", "pymupdf")),
    ("macos-intel.txt", "tools/paket/requirements-macos-intel-bau.txt", "", ("torch", "pymupdf")),
    ("pdf.txt", "requirements-pdf.txt", "", ()),
    ("pdf-macos-intel.txt", "tools/paket/requirements-pdf-macos-intel.txt", "", ()),
    # Seit 3.0.0 (Scorecard PinnedDependencies): die Werkzeuge der Workflows.
    ("werkzeuge.txt", "tools/paket/requirements-werkzeuge.txt", "", ("torch", "transformers", "pymupdf")),
    ("pruefen.txt", "tools/paket/requirements-pruefen.txt", "", ("torch", "transformers", "pymupdf")),
)
_alle44 = {_n: _sperre44(_n) for _n in sorted(p.name for p in _sp44.glob("*.txt"))}
check(set(_alle44) == {_p[0] for _p in _plan44} | {"linux-torch.txt", "macos-intel-numpy.txt"},
      f"sperre/: unerwartete oder fehlende Listen: {sorted(_alle44)}")
for _t44 in ("linux-torch.txt",):
    _s44 = _alle44.get(_t44, {})
    check(list(_s44) == ["torch"] and "+cpu" in _s44.get("torch", ""),
          f"sperre/{_t44} traegt nicht genau torch in der CPU-Fassung: {_s44}")
_np44 = _alle44.get("macos-intel-numpy.txt", {})
check(list(_np44) == ["numpy"] and _np44.get("numpy") == _alle44.get("macos-intel.txt", {}).get("numpy"),
      # Ohne den Inhalt in der Meldung: CodeQL #19 las ihn als privates
      # Datum (py/clear-text-logging-sensitive-data, Fehlalarm im Test).
      f"sperre/macos-intel-numpy.txt traegt nicht das numpy der Intel-Liste "
      f"({len(_np44)} Eintraege)")
for _n44 in ("pdf.txt", "pdf-macos-intel.txt"):
    check(list(_alle44.get(_n44, {})) == ["pymupdf"], f"sperre/{_n44} traegt mehr als PyMuPDF")
for _n44, _q44, _tq44, _fremde44 in _plan44:
    _s44 = _alle44.get(_n44, {})
    for _fremd44 in ("kernels", *_fremde44):
        check(_fremd44 not in _s44, f"sperre/{_n44}: {_fremd44} gehoert nicht hinein")
    for _r44 in _quelle44(WURZEL / _q44):
        if _r44.name == "onnxruntime" and "onnxruntime" in _fremde44:
            continue                    # mit Absicht ersetzt, siehe oben
        if _kn44(_r44.name) == "torch" and _tq44:
            _fass44 = _alle44.get(_tq44, {}).get("torch", "").split("+")[0] or None
        else:
            _fass44 = _s44.get(_kn44(_r44.name))
        check(_fass44 is not None, f"sperre/{_n44}: {_r44.name} aus {_q44} fehlt")
        if _fass44 is not None:
            check(_r44.specifier.contains(_fass44, prereleases=True),
                  f"sperre/{_n44}: {_r44.name}=={_fass44} verletzt «{_r44}» aus {_q44}")
# Die Bauwege: jeder pip-Aufruf mit Pruefsummen oder ohne Index, und keine
# offene Liste mehr. Der Testlauf (tests.yml) baut nichts, was ausgeliefert
# wird, und bleibt offen.
for _f44, _soll44, _mind44 in (
                      ("tools/paket/Dockerfile",
                       ("linux-paket.txt", "linux-onnx.txt", "linux-torch.txt", "pdf.txt"), 3),
                      ("tools/paket/appimage_bauen.fish", ("linux-appimage.txt", "pdf.txt"), 2),
                      ("tools/paket/onnx_bauen.fish",
                       ("linux-onnx.txt", "linux-torch.txt", "pdf.txt"), 3),
                      (".github/workflows/pakete.yml",
                       ("macos.txt", "linux-onnx.txt", "linux-torch.txt", "macos-intel.txt",
                        "macos-intel-numpy.txt", "pdf-macos-intel.txt", "windows.txt",
                        "windows-grafikkarte.txt", "pdf.txt"), 3)):
    _q44 = re.sub(r"(^|\s)#.*$", "", (WURZEL / _f44).read_text(encoding="utf-8"), flags=re.M)
    _q44 = re.sub(r"\\\n\s*", " ", _q44)
    for _sp in _soll44:
        check(f"sperre/{_sp}" in _q44, f"{_f44}: liest sperre/{_sp} nicht")
    check(not re.search(r"-r\s+\S*requirements", _q44),
          f"{_f44}: installiert noch aus einer offenen Liste")
    _aufrufe44 = re.findall(r"pip[3]? (?:install|download)[^\n&]*", _q44)
    check(len(_aufrufe44) >= _mind44, f"{_f44}: zu wenige pip-Aufrufe gefunden ({len(_aufrufe44)})")
    for _a44 in _aufrufe44:
        check("--require-hashes" in _a44 or "--no-index" in _a44,
              f"{_f44}: pip ohne Pruefsummen: {_a44.strip()[:90]}")
if len(failures) == _vor44:
    print(f"   OK   {len(_alle44)} Sperrlisten, {sum(map(len, _alle44.values()))} Pakete mit sha256, "
          f"Docker, AppImage und pakete.yml ohne offene Liste")

print("\n46. Das Flatpak traegt dieselben Fassungen wie die Sperrlisten")
# Das Flatpak loest im KDE-SDK selbst auf (`flatpak_deps.py`). Bis 2.8 frei:
# es blieb bei transformers 5.21 und zwanzig anderen alten Fassungen stehen,
# als die anderen Pakete laengst 5.26 trugen (O8-G4). Seither mit den
# Sperrlisten als Vorgabe; hier steht, dass das Ergebnis dazu passt.
import json
import urllib.parse
_vor46 = len(failures)
_norm46 = lambda n: re.sub(r"[-_.]+", "-", n).lower()
_soll46: dict[str, str] = {}
# Seit 3.0.0 (S12) ohne torch: dieselben Listen wie die AppImage. Nur
# setuptools, das Bauwerkzeug fuer `proxy_tools`, steht allein in der Liste
# des Exports und kommt von dort.
for _n46, _v46 in re.findall(r"(?m)^(setuptools)==(\S+)",
                             (WURZEL / "tools/paket/sperre/linux-onnx.txt").read_text(encoding="utf-8")):
    _soll46[_n46] = _v46
for _l46 in ("linux-appimage", "pdf"):
    for _n46, _v46 in re.findall(r"(?m)^([A-Za-z0-9_.\-]+)==(\S+)",
                                 (WURZEL / f"tools/paket/sperre/{_l46}.txt").read_text(encoding="utf-8")):
        _soll46[_norm46(_n46)] = _v46
_fpj46 = json.loads((WURZEL / "tools/paket/flatpak-python-deps.json").read_text(encoding="utf-8"))
_raeder46 = [q.get("dest-filename") or urllib.parse.unquote(q["url"].rsplit("/", 1)[-1])
             for q in _fpj46["sources"]]
check(len(_raeder46) >= 30, f"flatpak-python-deps.json: nur {len(_raeder46)} Raeder")
for _r46 in _raeder46:
    _m46 = re.match(r"([A-Za-z0-9_.]+?)-(\d[^-]*?)(?:-|\.tar\.gz$)", _r46)
    if not _m46:
        check(False, f"Flatpak: Rad ohne lesbare Fassung: {_r46}")
        continue
    _n46, _v46 = _norm46(_m46.group(1)), _m46.group(2)
    check(_n46 in _soll46, f"Flatpak: {_n46} steht in keiner Sperrliste")
    check(_soll46.get(_n46, _v46) == _v46,
          f"Flatpak: {_n46} {_v46} statt {_soll46.get(_n46)} wie in den Sperrlisten")
_fpd46 = (WURZEL / "tools/paket/flatpak_deps.py").read_text(encoding="utf-8")
check('WEGLASSEN = frozenset({"kernels"})' in _fpd46 and "-c $T/vorgabe.txt" in _fpd46,
      "flatpak_deps.py: ohne Vorgabe aus den Sperrlisten oder ohne WEGLASSEN")
if len(failures) == _vor46:
    print(f"   OK   {len(_raeder46)} Raeder im Flatpak, jedes in der Fassung der Sperrlisten")

print("\n47. Das AUR-Paket bekommt Fassung und Pruefsumme, nie SKIP")
# `aur_vorbereiten.py` ersetzt drei Zeilen der Vorlage. Fehlt eine, darf es
# nicht still ein PKGBUILD mit `sha256sums=('SKIP')` schreiben (S9, 2.10.0).
_vor47 = len(failures)
if (WURZEL / "tools/paket/PKGBUILD").is_file():
    import importlib.util as _iu47
    _sp47 = _iu47.spec_from_file_location(
        "aur47", WURZEL / "tools/paket/aur_vorbereiten.py")
    _aur47 = _iu47.module_from_spec(_sp47)
    _sp47.loader.exec_module(_aur47)
    _vl47 = (WURZEL / "tools/paket/PKGBUILD").read_text(encoding="utf-8")
    _aus47 = _aur47.pkgbuild(_vl47, "9.8.7", "ab" * 32)
    check("\npkgver=9.8.7\n" in _aus47 and "\npkgrel=1\n" in _aus47
          and f"sha256sums=('{'ab' * 32}')" in _aus47 and "SKIP" not in _aus47,
          "aur_vorbereiten: Fassung, pkgrel oder Pruefsumme nicht ersetzt")
    try:
        _aur47.pkgbuild(_vl47.replace("sha256sums=", "#sha256sums="), "9.8.7", "ab" * 32)
        check(False, "aur_vorbereiten: PKGBUILD ohne sha256sums ging still durch")
    except SystemExit:
        pass
    if len(failures) == _vor47:
        print("   OK   PKGBUILD mit Fassung und Pruefsumme; fehlende Zeile bricht ab")

print("\n49. Ausgeliefert wird, was geprueft ist: gemeinsame Pakete mit gleicher Fassung")
# 17.12.2026: tokenizers stieg in allen Paketen auf 1.0.0, waehrend die
# Pruefungen auf 0.23 liefen (dort haelt transformers es unten). 1.0 kennt
# `no_truncation()` nicht mehr, die Erkennung waere beim Start abgestuerzt,
# und jede Pruefung war gruen. Jedes Paket, das in einer ausgelieferten
# Sperrliste UND in der Liste der Pruefungen steht, hat dieselbe Fassung;
# `sperren.fish` sperrt die ausgelieferten deshalb gegen sie (`-c`).
_vor49 = len(failures)
_geprueft49 = _sperre44("linux-onnx.txt")
for _n49 in ("linux-paket.txt", "linux-appimage.txt", "windows.txt",
             "windows-grafikkarte.txt", "macos.txt", "macos-intel.txt"):
    _p49 = _sperre44(_n49)
    _ab49 = {k: (v, _geprueft49[k]) for k, v in _p49.items()
             if k in _geprueft49 and _geprueft49[k] != v}
    check(not _ab49, f"sperre/{_n49}: anders als geprueft (Paket, Fassung, geprueft): {_ab49}")
_sf49 = (WURZEL / "tools/paket/sperren.fish").read_text(encoding="utf-8")
check("set -l GEPRUEFT -c $ZIEL/linux-onnx.txt" in _sf49
      and _sf49.index("sperre linux-onnx.txt") < _sf49.index("sperre linux-paket.txt"),
      "sperren.fish: die ausgelieferten Listen sind nicht gegen die gepruefte gesperrt")
if len(failures) == _vor49:
    print("   OK   sechs Sperrlisten der Pakete mit den Fassungen der Pruefungen")

print("\n50. Kein Dienst davor bricht einen grossen Scan ab; was beim Bau mitlaeuft, ist aktuell (seit 3.5.0)")
# gunicorn und der Proxy gaben nach 300 s auf, der Leser darf 840 s rechnen
# (Gegenpruefung 26.12.2026, G15).
from core.dokumente.leser import PDF_ZEITLIMIT_GROSS

_vor50 = len(failures)
_docker50 = re.search(r'"--timeout", "(\d+)"', (WURZEL / "tools/paket/Dockerfile").read_text(encoding="utf-8"))
check(bool(_docker50) and int(_docker50[1]) > PDF_ZEITLIMIT_GROSS, f"Dockerfile: {_docker50 and _docker50[0]}")
check('"--no-control-socket"' in (WURZEL / "tools/paket/Dockerfile").read_text(encoding="utf-8"),
      "Dockerfile: gunicorn oeffnet eine Steuerschnittstelle, die niemand braucht")
for _n50 in ("SERVERBETRIEB", "SERVER_SETUP", "GUIDE_SERVEUR", "GUIDA_SERVER"):
    _p50 = re.search(r"UPSTREAM_TIMEOUT: (\d+)s", (WURZEL / f"docs/{_n50}.md").read_text(encoding="utf-8"))
    check(bool(_p50) and int(_p50[1]) > PDF_ZEITLIMIT_GROSS, f"docs/{_n50}.md: {_p50 and _p50[0]}")
_rel50 = (WURZEL / ".github/workflows/release.yml").read_text(encoding="utf-8")
check(_rel50.count("uses: sigstore/cosign-installer@") == len(re.findall(r"cosign-installer@\S+.*\n\s+with:\n\s+cosign-release: v", _rel50)),
      "release.yml: cosign ohne feste Fassung nimmt die Vorgabe der Aktion")
for _n50 in ("LIZENZ.md", "app/static/seiten.js"):
    _l50 = (WURZEL / _n50).read_text(encoding="utf-8")
    check(_l50.count("Wikinews") >= (4 if _n50.endswith("js") else 1) and "CC BY 2.5" in _l50 and "CC BY 4.0" in _l50,
          f"{_n50}: die Uebungstexte von Wikinews verlangen eine Quellenangabe")
if len(failures) == _vor50:
    print("   OK   Zeitlimits ueber dem des Lesers, cosign fest, Wikinews genannt")

print()
if failures:
    print(f"{len(failures)} Pruefung(en) fehlgeschlagen.")
    raise SystemExit(1)
print("Verpackung in Ordnung.")
