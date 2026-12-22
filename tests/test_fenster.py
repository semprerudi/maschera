"""Das eigene Fenster: Adresse, Port und dass die Wahl bleibt.

    python3 tests/test_fenster.py

`app/fenster.py` nimmt Adresse und Port aus
`~/.config/maschera/einstellungen.json` — derselben Datei, die die
Oberflaeche aendert. Zwei Wege zu derselben Einstellung, von denen einer
den anderen nicht kennt, waeren die Fehlerklasse «eine Datei, zwei
Verwalter». Dazu kommen die Verpackungen, das Ablagefach und der Start.

⚠️ **Diese Pruefung schreibt NIE nach `~/.config/maschera/`.** Sie lenkt
`XDG_CONFIG_HOME` in ein temporaeres Verzeichnis um, BEVOR `core.pfade`
geladen wird. Dort liegen Regeln und Vorlagen des Anwenders, und die
gehen eine Pruefung nichts an.
"""
import os
import re as _re
import socket
import sys
import threading
import tempfile
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent

# ⚠️ VOR jedem Import aus `core`. `core/pfade.py` liest `XDG_CONFIG_HOME`
# beim Aufruf, aber `core.einstellungen` bestimmt `PFAD` beim IMPORT.
# Wird die Umlenkung danach gesetzt, schreibt die Pruefung in die Datei
# des Anwenders — genau das, was sie nicht darf.
_temp = tempfile.TemporaryDirectory()
os.environ["XDG_CONFIG_HOME"] = _temp.name

sys.path.insert(0, str(WURZEL))
sys.path.insert(0, str(WURZEL / "tools"))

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


import importlib.util

_spec = importlib.util.spec_from_file_location(
    "fenster", WURZEL / "app" / "fenster.py")
fenster = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(fenster)

from core import einstellungen as est

check(str(est.pfad()).startswith(_temp.name),
      f"die Pruefung zeigt auf {est.pfad()} — das ist NICHT das temporaere "
      f"Verzeichnis. Abbruch, bevor etwas geschrieben wird.")
if failures:
    raise SystemExit(1)


print("1. `belegt` prueft BINDEN, nicht Antworten")
# ⚠️ «Antwortet dort jemand» waere die falsche Frage: ein Port kann von
# einem Dienst gehalten werden, der nicht antwortet — und dann scheitert
# der Start trotzdem. Deshalb wird hier ein Port belegt, aber NICHT
# gelauscht: `bind` ohne `listen`. Ein Verbindungsversuch liefe ins Leere,
# `bind` schlaegt fehl.
halter = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
halter.bind(("127.0.0.1", 0))
BELEGT = halter.getsockname()[1]

grund = fenster.belegt("127.0.0.1", BELEGT)
check(grund is not None,
      f"Port {BELEGT} ist gebunden und gilt trotzdem als frei")
check(grund is None or "use" in grund.lower() or "addr" in grund.lower(),
      f"der Grund ist unbrauchbar: {grund!r}")
print(f"   OK   {BELEGT} belegt: {grund}")


print("\n2. `naechster_freier` ueberspringt den belegten")
vorschlag = fenster.naechster_freier("127.0.0.1", BELEGT - 1)
check(vorschlag is not None, "kein freier Port in 50 Schritten gefunden")
check(vorschlag != BELEGT,
      f"der Vorschlag {vorschlag} ist genau der belegte Port")
check(vorschlag is None or vorschlag > BELEGT - 1,
      f"der Vorschlag {vorschlag} liegt nicht oberhalb")
check(fenster.belegt("127.0.0.1", vorschlag) is None,
      f"der Vorschlag {vorschlag} ist selbst nicht frei")
print(f"   OK   ab {BELEGT - 1} vorgeschlagen: {vorschlag}")
halter.close()

# ⚠️ Und der Start NIMMT ihn, ohne Dialog. Der Qt-Dialog, der vorher
# fragte, war nur deutsch, und unter Windows gibt es kein Qt: dort brach
# der Start bei belegtem Port wortlos ab. Geprueft wird das VERHALTEN (seit
# 2.8.0, G14): `Start.adresse_waehlen` laeuft gegen einen belegten Port und
# muss ausweichen und die Wahl sichern. Siehe Punkt 5 fuer den Ablauf.
check(not hasattr(fenster, "frage_nach_adresse"),
      "der deutsche Qt-Dialog fuer den Port ist wieder da")


print("\n3. Die Wahl ueberlebt die Sitzung")
# ⚠️ Das ist der Punkt, um den es geht. Ein Dialog, der jedes Mal
# dieselbe Frage stellt, ist keine Einstellung, sondern eine Belaestigung.
vorher = est.lade()
check(vorher["port"] == 4141 and vorher["adresse"] == "127.0.0.1",
      f"die Vorgabe ist nicht 127.0.0.1:4141, sondern "
      f"{vorher['adresse']}:{vorher['port']}")
est.speichere({**vorher, "adresse": "127.0.0.1", "port": 5099})
nachher = est.lade()
check(nachher["port"] == 5099,
      f"nach dem Sichern steht {nachher['port']}, erwartet 5099")
check(nachher["adresse"] == "127.0.0.1",
      f"die Adresse ging verloren: {nachher['adresse']}")
# Die uebrigen Felder duerfen nicht verlorengehen — `speichere` schreibt
# die GANZE Datei, nicht nur zwei Felder.
check(nachher.get("dienste") == vorher.get("dienste"),
      "beim Sichern von Adresse und Port sind die Dienste verschwunden")
print("   OK   4141 -> 5099, gesichert und wieder gelesen")


print("\n4. Ein unmoeglicher Port wird abgewiesen")
# Der Dreher im Dialog ist auf 1-65535 begrenzt, aber die Datei laesst
# sich von Hand aendern. `pruefe` muss halten.
for schlecht in (0, 65536, -1, "abc", None):
    try:
        est.speichere({**vorher, "port": schlecht})
        check(False, f"Port {schlecht!r} wurde angenommen")
    except (est.Abgelehnt, TypeError, ValueError):
        pass
print("   OK   5 unmoegliche Werte abgewiesen")


print("\n5. Der Start nimmt den gespeicherten Port, weicht aus und sichert")
# Bis 2.7 suchte dieser Punkt die Woerter «einstellungen» und «speichere»
# im Quelltext; ein Kommentar haette gereicht (Gegenpruefung G14). Jetzt
# laeuft `Start.adresse_waehlen` wirklich, im Browserzweig, damit die
# Pruefung auf ein laufendes Fenster aussen vor bleibt.
import argparse as _ap5
_alt5 = est.lade()
_frei5 = fenster.naechster_freier("127.0.0.1", 47310)
check(_frei5 is not None, "kein freier Port fuer die Probe")
est.speichere({**_alt5, "adresse": "127.0.0.1", "port": _frei5})
_s5 = fenster.Start(_ap5.Namespace(im_browser=True))
os.environ.pop("MASCHERA_PORT", None)
check(_s5.adresse_waehlen() is None and _s5.port == _frei5
      and _s5.adresse == f"http://127.0.0.1:{_frei5}/",
      f"der gespeicherte Port {_frei5} wird nicht genommen: {_s5.port}")
# Belegt: ausweichen, ohne Dialog, und die neue Wahl steht danach in der Datei.
_halter5 = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
_halter5.bind(("127.0.0.1", _frei5))
_halter5.listen(1)
try:
    _s5b = fenster.Start(_ap5.Namespace(im_browser=True))
    check(_s5b.adresse_waehlen() is None and _s5b.port != _frei5
          and _s5b.port > 0,
          f"bei belegtem Port {_frei5} wird nicht ausgewichen: {_s5b.port}")
    check(est.lade()["port"] == _s5b.port,
          f"der ausgewichene Port {_s5b.port} wurde nicht gesichert, "
          f"in der Datei steht {est.lade()['port']}")
    # Eine Uebersteuerung gilt nur fuer diesen Start und wird nie gesichert.
    _vor5 = est.lade()["port"]
    os.environ["MASCHERA_PORT"] = str(_frei5)
    _s5c = fenster.Start(_ap5.Namespace(im_browser=True))
    check(_s5c.adresse_waehlen() is None and _s5c.port != _frei5,
          "mit MASCHERA_PORT auf einen belegten Port wird nicht ausgewichen")
    check(est.lade()["port"] == _vor5,
          "eine Uebersteuerung durch MASCHERA_PORT wurde gespeichert")
finally:
    os.environ.pop("MASCHERA_PORT", None)
    _halter5.close()
    est.speichere(_alt5)
# Das Verbot bleibt eine Quelltextpruefung: dort ist sie stark (G14).
QUELLE = "\n".join(_p.read_text(encoding="utf-8") for _p in [WURZEL / "app" / "fenster.py", *sorted((WURZEL / "app").glob("fenster_*.py"))])
check("bind((\"127.0.0.1\", 0))" not in QUELLE
      and "bind(('127.0.0.1', 0))" not in QUELLE,
      "fenster.py laesst sich noch einen zufaelligen Port geben, dann "
      "horcht der Dienst jedes Mal woanders, und die Einstellung des "
      "Anwenders bewirkt nichts")
print(f"   OK   nimmt {_frei5}, weicht bei belegtem Port aus und sichert, "
      f"Uebersteuerung bleibt ungesichert")


print("\n6. Der Vorgabeport hat GENAU EINEN Verwalter")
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
import re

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
check("('torch', 'transformers')" in _dock8 and "MASCHERA_ONNX=onnx/ch-v71f" in _dock8,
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
                 + list((WURZEL / "core").glob("*.py"))):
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

print("\n11. Der Prozess heisst maschera und nicht python")
# Heisst der Prozess `python`, laesst er sich nur mit `killall python`
# beenden — und das trifft jedes andere Python auf der Maschine mit. Bei
# einem Werkzeug im Ablagefach, dessen X nur versteckt, ist das der
# naheliegende Weg.
#
# ⚠️ GEPRUEFT WIRD DAS ERGEBNIS, nicht die Absicht: der Kernname aus
# `/proc/PID/comm` NACH dem Aufruf. Ein Test, der nur nachsieht, ob
# `benenne()` aufgerufen wird, meldete gruen, auch wenn `prctl` scheitert.
#
# ⚠️ Und er prueft ihn im UNTERPROZESS. Im Laeufer selbst waere der Name
# danach dauerhaft geaendert.
import subprocess as _sp7f
_r7f = _sp7f.run(
    [sys.executable, "-c",
     "import sys; sys.path.insert(0, %r);"
     "from core import prozess;"
     "print(prozess.benenne(), prozess.kernname())" % str(WURZEL)],
    capture_output=True, text=True, cwd=str(WURZEL))
check(_r7f.returncode == 0, f"benenne() bricht ab: {_r7f.stderr.strip()[:120]}")
_teile = _r7f.stdout.split()
if sys.platform.startswith("linux"):
    check(len(_teile) == 2 and _teile[1] == "maschera",
          f"der Kernname ist {_teile[1:] or ['?']}, erwartet 'maschera' — "
          f"`killall maschera` findet den Prozess sonst nicht")
    check(_teile[0] != "nichts",
          "benenne() konnte gar nichts setzen")
else:
    print("   --   kein Linux, `/proc` gibt es nicht")

# ⚠️ Und JEDER Einstieg muss ihn rufen. Drei Einstiege, drei Prozesse:
# das Fenster, die Oberflaeche und der nackte Kern. Wer einen vergisst,
# hat auf genau dem Weg wieder ein `python`.
#
# Seit 2.7.0 fuer app.py und serve.py am Verhalten: gestartet, und der
# Kernname aus `/proc` muss `maschera` sein (`tests/start_probe.py`). Das
# Fenster braucht einen Bildschirm; dort bleibt es beim Quelltext.
sys.path.insert(0, str(WURZEL / "tests"))
from start_probe import starte as _starte11
for _e in ("oberflaeche.py", "serve.py"):
    _aus11, _name11 = _starte11(f"app/{_e}")
    if sys.platform.startswith("linux"):
        check(_name11 == "maschera",
              f"app/{_e} heisst als Prozess {_name11!r}, nicht 'maschera' — "
              f"`killall python` trifft dann alles andere mit: {_aus11[-200:]!r}")
check("prozess.benenne()" in ohne_kommentare(
          (WURZEL / "app" / "fenster.py").read_text(encoding="utf-8")),
      "app/fenster.py benennt den Prozess nicht")
if not failures:
    print("   OK   Kernname 'maschera', drei Einstiege rufen es")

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


print("\n15. Die Zwischenablage toetet das Fenster nicht mehr")
# pywebview uebergibt `setFeaturePermission` eine Zahl, PyQt6 verlangt
# eine Aufzaehlung — der Prozess stirbt dann beim Kopieren mit
# `TypeError`, ohne Dialog. `fenster.berechtigungen_richten()` ersetzt
# die Methode. Diese Pruefung braucht KEIN Fenster: sie ersetzt die
# Methode wie beim Start und ruft sie an einer Attrappe auf.
#
# ⚠️ Die Attrappe ist streng — sie merkt sich, was ankommt, und die
# Pruefung sieht nach. Eine grosszuegige Attrappe verschluckte genau
# diesen Fehler.
try:
    import webview  # noqa: F401
    from webview.platforms import qt as _schicht
    from qtpy.QtWebEngineCore import QWebEnginePage as _Seite
except ImportError as e:
    print(f"   uebersprungen — keine Qt-Schicht ({e})")
else:
    _vorher = len(failures)
    _meldung = fenster.berechtigungen_richten()
    check("erlaubt" in _meldung, f"nichts gerichtet: {_meldung}")

    class _Attrappe:
        def __init__(self):
            self.gesehen = []

        def setFeaturePermission(self, url, merkmal, regel):
            self.gesehen.append((merkmal, regel))

    _a = _Attrappe()
    _fn = _schicht.BrowserView.WebPage.onFeaturePermissionRequested
    for _merkmal in (_Seite.Feature.ClipboardReadWrite,
                     _Seite.Feature.MediaVideoCapture,
                     _Seite.Feature.MediaAudioCapture,
                     _Seite.Feature.Geolocation):
        _fn(_a, None, _merkmal)

    check(len(_a.gesehen) == 4, f"nur {len(_a.gesehen)} Antworten")
    for _merkmal, _regel in _a.gesehen:
        # DER Punkt: keine Zahl.
        check(isinstance(_regel, _Seite.PermissionPolicy),
              f"{_merkmal} bekommt {type(_regel).__name__}, keine "
              f"Aufzaehlung — daran stirbt der Prozess beim Kopieren")
        check(not isinstance(_regel, int) or hasattr(_regel, "name"),
              f"{_merkmal} bekommt eine nackte Zahl")

    _regeln = dict(_a.gesehen)
    check(_regeln[_Seite.Feature.ClipboardReadWrite]
          is _Seite.PermissionPolicy.PermissionGrantedByUser,
          "die Zwischenablage ist verweigert — dann scheitert `writeText` "
          "still, und der Anwender fuegt nichts ein")
    # ⚠️ Bewusste Abweichung von pywebview, das Kamera und Mikrofon von
    # sich aus ERLAUBT. Ein Werkzeug, das nichts sendet, hat dort nichts
    # zu suchen.
    for _merkmal in (_Seite.Feature.MediaVideoCapture,
                     _Seite.Feature.MediaAudioCapture,
                     _Seite.Feature.Geolocation):
        check(_regeln[_merkmal]
              is _Seite.PermissionPolicy.PermissionDeniedByUser,
              f"{_merkmal} ist erlaubt — Kamera, Mikrofon und Ort "
              f"gehoeren verweigert")
    # Das OK nur, wenn wirklich nichts anschlug.
    if len(failures) == _vorher:
        print("   OK   Zwischenablage erlaubt, Kamera/Mikrofon/Ort "
              "verweigert, keine nackte Zahl")





print("\n16. Das Herunterladen tut im eigenen Fenster etwas")
# Dieselbe Klasse wie beim vorigen Punkt: pywebview ruft eine
# Qt5-Schnittstelle auf.
#
#     download.setPath(path)      ->  gibt es in Qt6 nicht
#     setDownloadDirectory/Name   ->  gibt es
#
# Ohne den Eingriff tut «Herunterladen» im eigenen Fenster nichts, im
# Browser schon.
#
# ⚠️ Auch diese Pruefung braucht KEIN Fenster. Die Attrappe ist streng:
# was sie nicht kennt, wirft — und `setPath` kennt sie ausdruecklich
# NICHT, denn genau der Aufruf ist der Fehler.
try:
    from webview.platforms import qt as _schicht2
except ImportError as e:
    print(f"   uebersprungen — keine Qt-Schicht ({e})")
else:
    from qtpy.QtWebEngineCore import QWebEngineDownloadRequest as _Anfrage

    # 1. Die Schnittstelle selbst — bevor irgendetwas gerichtet wird.
    check(not hasattr(_Anfrage, "setPath"),
          "Qt kennt `setPath` wieder — dann ist der Eingriff zu pruefen")
    for _name in ("setDownloadDirectory", "setDownloadFileName",
                  "downloadFileName", "accept", "cancel"):
        check(hasattr(_Anfrage, _name),
              f"Qt kennt `{_name}` nicht mehr — der Eingriff ist ueberholt")

    _meldung2 = fenster.downloads_richten()
    check("setPath" in _meldung2, f"nichts gerichtet: {_meldung2}")

    class _AnfrageAttrappe:
        def __init__(self, name):
            self._name = name
            self.ordner = None
            self.datei = None
            self.zustand = None

        def downloadFileName(self):
            return self._name

        # ⚠️ ABSICHTLICH NICHT DA: `setPath`. Ruft es jemand wieder auf,
        # wirft diese Attrappe — statt es zu verschlucken.
        def setDownloadDirectory(self, o):
            self.ordner = o

        def setDownloadFileName(self, d):
            self.datei = d

        def accept(self):
            self.zustand = "angenommen"

        def cancel(self):
            self.zustand = "abgebrochen"

    _fn2 = _schicht2.BrowserView.on_download_requested

    class _DialogAttrappe:
        """Der Dateidialog, ohne Anzeige. `antwort` steuert ihn."""
        antwort = ""

        @staticmethod
        def getSaveFileName(eltern, titel, vorschlag):
            _DialogAttrappe.gesehen = (titel, vorschlag)
            return (_DialogAttrappe.antwort, "")

    import qtpy.QtWidgets as _widgets
    _echt = _widgets.QFileDialog
    _widgets.QFileDialog = _DialogAttrappe
    try:
        # a) Der Anwender waehlt einen Ort.
        _DialogAttrappe.antwort = "/tmp/irgendwo/mein-vokabular.json"
        _a2 = _AnfrageAttrappe("maschera-vokabular-klartext-2026-09-01.json")
        _fn2(None, _a2)
        check(_a2.zustand == "angenommen",
              f"der Download wurde nicht angenommen: {_a2.zustand}")
        check(_a2.ordner == "/tmp/irgendwo",
              f"falsches Verzeichnis: {_a2.ordner}")
        check(_a2.datei == "mein-vokabular.json",
              f"falscher Dateiname: {_a2.datei}")

        # ⚠️ DER NAMENSVORSCHLAG kommt aus `downloadFileName()` und NICHT
        # aus dem Verweis. Die Oberflaeche laedt ueber `blob:`, und dessen
        # Pfad ist eine nackte UUID — der Anwender haette die angeboten
        # bekommen.
        _titel, _vorschlag = _DialogAttrappe.gesehen
        check(_vorschlag.endswith("maschera-vokabular-klartext-"
                                  "2026-09-01.json"),
              f"der Vorschlag traegt nicht den echten Namen: {_vorschlag}")
        check(_titel in fenster.SPEICHERN_UNTER.values(),
              f"der Dialogtitel steht in keiner der vier Sprachen: {_titel}")

        # b) Der Anwender bricht ab — dann ABBRECHEN, nicht haengen lassen.
        _DialogAttrappe.antwort = ""
        _a3 = _AnfrageAttrappe("egal.txt")
        _fn2(None, _a3)
        check(_a3.zustand == "abgebrochen",
              f"abgebrochen wurde nicht abgebrochen: {_a3.zustand}")
        check(_a3.ordner is None and _a3.datei is None,
              "trotz Abbruch wurde ein Ziel gesetzt")
    finally:
        _widgets.QFileDialog = _echt

    # ⚠️ Die vier Sprachen, wie ueberall.
    check(set(fenster.SPEICHERN_UNTER) == {"de", "fr", "it", "en"},
          "der Speicherdialog kennt nicht die vier Bediensprachen")

print("   OK   Ziel ueber Verzeichnis und Name, Abbruch bricht ab")


print("\n17. Das Ablagefach — und was ohne Ablagefach passiert")
# Ablagefach, X versteckt statt schliesst, Widget-Modus.
#
# ⚠️ DER GEFAEHRLICHE TEIL IST NICHT DAS ABLAGEFACH, SONDERN SEIN FEHLEN.
# Unter GNOME gibt es ohne AppIndicator-Erweiterung keines. Versteckt sich
# die App dorthin, wo kein Symbol erscheint, ist sie WEG. Deshalb prueft
# dieser Punkt vor allem den Fall «kein Ablagefach».
from core import einstellungen as _E

# Seit 0.9.58 sind Ablagefach und Widget vorgabemaessig AN (Wunsch des
# Anwenders: sie sollen ab dem ersten Start wirken). Das ist nur deshalb
# vertretbar, weil `beim_schliessen` ohne Symbol das Schliessen freigibt —
# das prueft der Rest dieses Punkts.
check(_E.VORGABE["tray"] is True,
      "das Ablagefach ist vorgabemaessig aus")
check(_E.VORGABE["fenstermodus"] == "widget",
      "das schmale Fenster ist nicht die Vorgabe")
check(_E.FENSTERMODI == ("voll", "widget"),
      f"unerwartete Fenstermodi: {_E.FENSTERMODI}")
# ⚠️ 380 px. Unter etwa 340 passt in Maschera kein lesbarer Satz — das
# Werkzeug lebt von Textfeldern, und 150 px waeren eine Attrappe.
check(_E.WIDGET_BREITE >= 340,
      f"der Widget-Modus ist zu schmal fuer einen Satz: {_E.WIDGET_BREITE}")
# ⚠️ UND ER MUSS DIE GEMESSENE GRENZE HALTEN. 378 ist die kleinste Breite
# ohne waagrechten Rollbalken, am laufenden Dienst gemessen.
check(_E.WIDGET_BREITE >= _E.GEMESSENE_MINDESTBREITE,
      f"der Widget-Modus oeffnet mit {_E.WIDGET_BREITE}, gemessen braucht "
      f"die Oberflaeche {_E.GEMESSENE_MINDESTBREITE}")
# ⚠️ UND DER RAHMEN GEHOERT DAZU. Die gemessene Zahl ist die des
# INHALTS, `create_window` bekommt die des FENSTERS. Ohne Rahmen und
# Rollbalken bliebe der Inhalt unter der gemessenen Breite.
check(_E.WIDGET_RAHMEN > 0,
      "der Widget-Modus rechnet Rahmen und Rollbalken nicht mit — dann ist "
      "der Inhalt schmaler als gemessen")
check(_E.WIDGET_BREITE == _E.GEMESSENE_MINDESTBREITE + _E.WIDGET_RAHMEN,
      f"{_E.WIDGET_BREITE} ist nicht die Summe aus "
      f"{_E.GEMESSENE_MINDESTBREITE} und {_E.WIDGET_RAHMEN} — eine dritte "
      "Zahl ist die, die man beim naechsten Mal vergisst")
# ⚠️ Die Untergrenze des Fensters darf nicht unter die Oeffnungsbreite
# fallen — sonst laesst es sich unter die gemessene Grenze ziehen.
_m_widget = _re.search(r"breite = einstellungen\.WIDGET_BREITE(.*?)on_top=True",
                       "\n".join(_p.read_text(encoding="utf-8") for _p in [WURZEL / "app" / "fenster.py", *sorted((WURZEL / "app").glob("fenster_*.py"))]), _re.S)
check(_m_widget is not None, "der Widget-Zweig ist nicht mehr zu finden")
if _m_widget:
    _mg = _re.search(r"min_size=\((\w+|\d+),", _m_widget.group(1))
    check(_mg is not None, "der Widget-Modus setzt keine Untergrenze")
    if _mg:
        _wert = _mg.group(1)
        _zahl = int(_wert) if _wert.isdigit() else _E.WIDGET_BREITE
        check(not _wert.isdigit() or _zahl >= _E.WIDGET_BREITE,
              f"das Widget-Fenster laesst sich auf {_zahl} ziehen, obwohl "
              f"es mit {_E.WIDGET_BREITE} oeffnet — darunter kommt der "
              "waagrechte Rollbalken")

check(set(fenster.TRAY_WORTE) == {"de", "fr", "it", "en"},
      "das Ablagefach kennt nicht die vier Bediensprachen")

# ⚠️ Ohne QApplication gibt es kein Ablagefach — und `tray_moeglich()`
# muss das SAGEN und nicht werfen. Diese Pruefung laeuft ohne Anzeige,
# also ist genau das hier der Normalfall.
check(fenster.tray_moeglich() is False,
      "tray_moeglich() meldet ein Ablagefach ohne QApplication")

# ⚠️ ZWEI WOERTER JE SPRACHE, und BEIDE beschriften etwas: «Beenden» und
# «Fenster zeigen».
#
# Geprueft wird nicht die ZAHL allein, sondern dass jedes Wort auch
# gesetzt wird. Woerter zu fuehren, die nichts beschriften, ist dieselbe
# Klasse wie eine Zusage im Kommentar.
_quelle_f = "\n".join(_p.read_text(encoding="utf-8") for _p in [WURZEL / "app" / "fenster.py", *sorted((WURZEL / "app").glob("fenster_*.py"))])
for _spr, _worte in fenster.TRAY_WORTE.items():
    check(len(_worte) == 2,
          f"TRAY_WORTE[{_spr}] fuehrt {len(_worte)} Woerter — erwartet "
          "sind Beenden und Fenster zeigen")
    for _w in _worte:
        check(_w.strip(), f"TRAY_WORTE[{_spr}] traegt ein leeres Wort")

# ⚠️ UND BEIDE WERDEN GESETZT. Ein gefuehrtes Wort, das nichts
# beschriftet, sieht nach Pflege aus und ist keine. Seit 2.8.0 (G14) baut
# ein eigener Prozess das Symbol wirklich, mit Qt ohne Bildschirm
# (`offscreen`), in jeder Sprache, und loest beide Eintraege aus. Eigener
# Prozess, weil `tray_moeglich()` oben ohne QApplication geprueft wird.
import json as _js17
import subprocess as _sp17
_probe17 = r"""
import json, sys
sys.path.insert(0, sys.argv[1])
from qtpy.QtWidgets import QApplication
from qtpy.QtCore import QObject
from app import fenster_tray as ft
app = QApplication([])
aus = {}
for spr in ft.TRAY_WORTE:
    gerufen = []
    halter = QObject()
    tray = ft.tray_bauen(halter, lambda: gerufen.append("zeigen"),
                         lambda: gerufen.append("beenden"), spr)
    akt = tray.contextMenu().actions()
    for a in akt:
        a.trigger()
    tray.activated.emit(tray.ActivationReason.Trigger)
    aus[spr] = {"texte": [a.text() for a in akt], "gerufen": gerufen}
print(json.dumps(aus))
"""
_qt17 = _sp17.run([sys.executable, "-c", _probe17, str(WURZEL)],
                  capture_output=True, text=True, timeout=120,
                  env={**os.environ, "QT_QPA_PLATFORM": "offscreen"})
if _qt17.returncode != 0 and "No module named" in _qt17.stderr:
    print("   UEBER Qt fehlt in dieser Umgebung, Ablagefach nicht gebaut")
else:
    check(_qt17.returncode == 0,
          f"tray_bauen bricht ab: {_qt17.stderr.strip()[-300:]}")
    _aus17 = _js17.loads(_qt17.stdout.strip().splitlines()[-1]) if _qt17.returncode == 0 else {}
    for _spr, (_beenden17, _zeigen17) in fenster.TRAY_WORTE.items():
        _e17 = _aus17.get(_spr, {})
        check(_e17.get("texte") == [_zeigen17, _beenden17],
              f"Ablagefach {_spr}: Eintraege {_e17.get('texte')}, erwartet "
              f"«{_zeigen17}» und «{_beenden17}»")
        check(_e17.get("gerufen") == ["zeigen", "beenden", "zeigen"],
              f"Ablagefach {_spr}: Eintraege und Linksklick rufen "
              f"{_e17.get('gerufen')}, erwartet zeigen, beenden, zeigen")

# ⚠️ UND DER EINTRAG STEHT UEBERALL. Ihn nur dort zu setzen, wo der
# Klick das Fenster nicht hervorholt, hiesse, den Schreibtisch ueber
# `XDG_CURRENT_DESKTOP` zu erraten. Liegt die Vermutung falsch, ist die
# App unerreichbar. Ein Eintrag, den man nicht anklickt, kostet eine
# Zeile.
check("XDG_CURRENT_DESKTOP" not in ohne_kommentare(_quelle_f),
      "das Ablagefach raet wieder am Schreibtisch herum — der Eintrag "
      "steht ueberall, dann braucht es keine Erkennung")

# Das X: mit Ablagefach versteckt es, ohne schliesst es. Nachgebaut, weil
# der echte Weg ein Fenster braeuchte.
#
# ⚠️ DREI FAELLE, NICHT ZWEI. Am selben Behandler haengt auch «Beenden».
# Ein Nachbau, der nur den Ausloeser «X» kennt, bliebe gruen ueber einem
# Behandler, der JEDES Schliessen abbricht — die App liesse sich dann nur
# noch ueber den Prozessmanager beenden.
_versteckt = []

def _beim_schliessen(hat_fach, beenden_gewuenscht=False):
    """Derselbe Entscheid wie in `main()` — hier ohne Fenster."""
    if beenden_gewuenscht:
        return True
    if not hat_fach:
        return True
    _versteckt.append(True)
    return False

check(_beim_schliessen(False) is True,
      "ohne Ablagefach wird das Schliessen abgefangen — dann ist die App "
      "weg, ohne Fenster und ohne Symbol")
check(_beim_schliessen(True) is False and _versteckt,
      "mit Ablagefach schliesst das X trotzdem")
check(_beim_schliessen(True, True) is True,
      "«Beenden» aus dem Ablagefach wird abgefangen — die App laesst sich "
      "dann nur ueber den Prozessmanager loswerden")

# ⚠️ Und dass `main()` diesen Entscheid WIRKLICH so faellt, statt ihn nur
# hier nachzubauen: eine Pruefung, die ihre eigene Nachbildung prueft,
# ist keine. Deshalb der Blick in den Quelltext.
_quelle = "\n".join(_p.read_text(encoding="utf-8") for _p in [WURZEL / "app" / "fenster.py", *sorted((WURZEL / "app").glob("fenster_*.py"))])
_m_schliessen = _re.search(r"def beim_schliessen\(\)(?:\s*->\s*\w+)?:(.*?)fenster\.events",
                           _quelle, _re.S)
check(_m_schliessen is not None, "`main()` haengt nichts an `closing`")
if _m_schliessen:
    _rumpf = _m_schliessen.group(1)
    check("tray_moeglich()" in _rumpf,
          "`main()` fragt beim Schliessen nicht, ob es ein Ablagefach gibt")
    check("return True" in _rumpf,
          "ohne Ablagefach gibt `main()` das Schliessen nicht frei")
    # ⚠️ VERSTECKEN, nicht minimieren. Ein minimiertes Fenster kommt unter
    # Wayland ueber das Ablagefach nicht zuverlaessig zurueck; ein
    # verstecktes schon. Ein Fenster, das zurueckkommt, ist mehr wert als
    # eines, das seine Stelle behaelt.
    check("hide()" in _rumpf, "`main()` versteckt das Fenster nicht")
    # ⚠️ Und ZUERST. Steht die Abfrage hinter dem Verstecken, ist sie
    # wirkungslos — der Behandler hat dann schon `False` gegeben.
    check("BEENDEN.is_set()" in _rumpf,
          "`main()` fragt den Beendenwunsch nicht ab — «Beenden» versteckt "
          "das Fenster dann nur")
    check(_rumpf.index("BEENDEN.is_set()") < _rumpf.index("hide()"),
          "der Beendenwunsch wird erst nach dem Verstecken gefragt")

# ⚠️ DER MENUEEINTRAG DARF NICHT MEHR AUF `self.close` ZEIGEN. Genau das
# war die Falle: `close()` laeuft in den Behandler, der abbricht.
_m_tray = _re.search(
    r"def tray_richten\(.*?def __init__\(self(?::\s*\w+)?, fenster(?::\s*\w+)?\)(?:\s*->\s*\w+)?:(.*?)sicht\.__init__ =",
    _quelle, _re.S)
check(_m_tray is not None, "`tray_richten()` richtet kein __init__ mehr ein")
if _m_tray:
    _rt = _m_tray.group(1)
    check("BEENDEN.set()" in _rt,
          "der Beenden-Eintrag merkt den Wunsch nicht vor")
    # ⚠️ Der DRITTE Parameter von `tray_bauen` ist der Beenden-Rueckruf.
    # Er muss der eigene Weg sein, nicht `self.close` — das liefe in den
    # Behandler und versteckte nur.
    #
    # Geprueft ueber die ARGUMENTE und nicht ueber einen Textausschnitt: der
    # Aufruf traegt selbst eine Klammer (`fenster_umschalten(self)`), an der
    # ein einfaches `[^)]*`-Muster abbricht und gruen meldet.
    _m_aufruf = _re.search(r"tray_bauen\((.*?)\)\s*$", _rt, _re.S | _re.M)
    check(_m_aufruf is not None, "`tray_bauen` wird nicht mehr aufgerufen")
    if _m_aufruf:
        _args = [a.strip() for a in _re.split(r",(?![^(]*\))",
                                              _m_aufruf.group(1))]
        check(len(_args) == 4,
              f"`tray_bauen` bekommt {len(_args)} Argumente statt vier: "
              f"{_args}")
        check(len(_args) == 4 and _args[2] == "beenden",
              "der Beenden-Rueckruf ist "
              f"{_args[2] if len(_args) > 2 else '?'} statt `beenden` — "
              "zeigt er auf `self.close`, laeuft er in den Behandler und "
              "versteckt nur")

# ⚠️ DER LINKSKLICK. Ohne diese Verbindung hoert das Symbol auf keinen
# Klick, und die Attrappe bliebe daruber gruen.
_m_bauen = _re.search(r"def tray_bauen\(.*?\n    return tray", _quelle, _re.S)
check(_m_bauen is not None, "`tray_bauen()` nicht gefunden")
if _m_bauen:
    _rb = _m_bauen.group(0)
    check("tray.activated.connect" in _rb,
          "das Ablagefachsymbol hoert auf keinen Klick")
    check("ActivationReason.Trigger" in _rb,
          "der einfache Linksklick wird nicht ausgewertet")
    check("tray._geklickt" in _rb,
          "der Rueckruf ist nicht festgemacht — Python raeumt ihn ab, und "
          "die Verbindung stirbt lautlos mit ihm")
    # ⚠️ ZWEI EINTRAEGE IM MENUE: «Beenden» und «Fenster zeigen». Ein
    # dritter waere einer, den niemand braucht.
    check(_rb.count("menu.addAction") == 2,
          f"das Rechtsklickmenue kennt {_rb.count('menu.addAction')} "
          "Eintraege, erwartet sind Beenden und Fenster zeigen")

# Der Umschalter, ohne Qt geprueft — mit einer Attrappe statt eines Fensters.
class _FensterAttrappe:
    def __init__(self, sichtbar=True, klein=False):
        self.sichtbar, self.klein, self.getan = sichtbar, klein, []
        self.lage = None
    def saveGeometry(self):
        self.getan.append("saveGeometry")
        return b"LAGE"
    def restoreGeometry(self, roh):
        self.lage = roh
        self.getan.append("restoreGeometry")
    def isVisible(self):
        return self.sichtbar
    def isMinimized(self):
        return self.klein
    def hide(self):
        self.sichtbar = False
        self.getan.append("hide")
    def showMinimized(self):
        self.klein = True
        self.getan.append("showMinimized")
    def showNormal(self):
        self.sichtbar, self.klein = True, False
        self.getan.append("showNormal")
    # Die Attrappe kennt nur, was `fenster_umschalten` benutzen darf, und
    # wirft bei allem anderen. Eine, die jedem Zugriff ein Objekt liefert,
    # verschluckte einen Wechsel des Rueckwegs.
    def show(self):
        self.sichtbar, self.klein = True, False
        self.getan.append("show")
    def windowState(self):
        self.getan.append("windowState")
        return 0
    def setWindowState(self, wert):
        self.zustand = wert
        self.klein = False
        self.getan.append("setWindowState")
    def raise_(self):
        self.getan.append("raise_")
    def activateWindow(self):
        self.getan.append("activateWindow")

# ⚠️⚠️ VERSTECKEN — UND DIE FRAGE IST ABGESCHLOSSEN.
#
# `showMinimized()` kam unter Wayland nicht zurueck, auch nicht mit
# `windowState`. Andere Qt-Anwendungen mit Ablagefach verhalten sich
# dort genauso: es ist die Wayland-Sperre (xdg-activation), nicht dieser
# Code. Das Ablagefach ist deshalb ein Schalter fuer sichtbar/unsichtbar;
# das Verkleinern gehoert der Fensterleiste.
#
# ⚠️ DIESE WACHE HAELT DEN ENTSCHEID, NICHT NUR DAS VERHALTEN. Wer wieder
# auf `showMinimized()` geht, wird rot und liest hier, warum es nicht
# geht.
_w = _FensterAttrappe(sichtbar=True)
check(fenster.fenster_umschalten(_w) == "versteckt" and not _w.sichtbar,
      "ein sichtbares Fenster wird beim Klick nicht versteckt")
check("hide" in _w.getan and "showMinimized" not in _w.getan,
      "es wird minimiert statt versteckt — unter Wayland kommt ein "
      "minimiertes Fenster ueber das Ablagefach nicht zurueck")
check(fenster.fenster_umschalten(_w) == "gezeigt" and _w.sichtbar,
      "das versteckte Fenster kommt beim Klick nicht zurueck")
# ⚠️ Und es kommt NACH VORNE. Ohne das steht es hinter dem, was gerade
# vorne ist: der Anwender klickt, etwas passiert, und er sieht es nicht.
check("raise_" in _w.getan and "activateWindow" in _w.getan,
      "das Fenster kommt zurueck, aber nicht nach vorne")
# Minimiert zaehlt als «weg», nicht als «sichtbar».
_wk = _FensterAttrappe(sichtbar=True, klein=True)
check(fenster.fenster_umschalten(_wk) == "gezeigt",
      "ein minimiertes Fenster wird beim Klick noch weiter versteckt")

# ⚠️ DIE LAGE WIRD GEMERKT UND WIEDERHERGESTELLT. `hide()` nimmt die
# Flaeche weg, und beim naechsten `showNormal()` entscheidet der
# Fenstermanager neu — ohne gemerkte Lage steht das Fenster danach in
# der Bildschirmmitte.
#
# ⚠️ Geprueft wird, dass GEFRAGT und WIEDERHERGESTELLT wird — nicht, dass
# das Fenster danach an einer bestimmten Stelle steht. Unter Wayland
# entscheidet darueber der Fenstermanager, und eine Pruefung, die etwas
# zusichert, das das Protokoll nicht hergibt, waere eine falsche Zusage.
_wl = _FensterAttrappe(sichtbar=True)
fenster.fenster_umschalten(_wl)          # verstecken
check("saveGeometry" in _wl.getan,
      "die Lage wird vor dem Verstecken nicht gemerkt")
fenster.fenster_umschalten(_wl)          # zeigen
check("restoreGeometry" in _wl.getan,
      "die gemerkte Lage wird beim Zeigen nicht wiederhergestellt")
check(_wl.lage == b"LAGE", f"eine andere Lage kam zurueck: {_wl.lage!r}")
# ⚠️ Und in dieser Reihenfolge: auf ein unsichtbares Fenster wirkt
# `restoreGeometry` nicht.
check(_wl.getan.index("showNormal") < _wl.getan.index("restoreGeometry"),
      "die Lage wird gesetzt, bevor das Fenster wieder da ist")

# Das Symbol muss es geben — sonst steht ein leerer Fleck im Ablagefach.
check((WURZEL / "app" / "static" / "maske.svg").is_file(),
      "das Symbol des Ablagefachs fehlt")

print("   OK   aus als Vorgabe, vier Sprachen, X versteckt, Beenden beendet")


print("\n18. Die Ausgabe ueberlebt einen weggebrochenen Leser")
# Haengt ein Starter eine Pipe an die Ausgabe und geht, waehrend das
# Modell laedt, wirft der naechste `print` einen `BrokenPipeError`.
# `laden_und_starten()` faengt jede Ausnahme und zeigt sie als
# Fehlerseite — das Werkzeug stirbt dann, weil es nicht drucken kann.
#
# ⚠️ ECHT GEPRUEFT, nicht nachgebaut: ein eigener Prozess, dessen Leser
# wirklich weggeht. Eine Attrappe, die `BrokenPipeError` wirft, pruefte
# nur, dass wir `BrokenPipeError` abfangen — nicht, dass der Fall damit
# erledigt ist.
import subprocess
import textwrap

_prog = textwrap.dedent(f"""
    import sys, time
    sys.path.insert(0, {str(WURZEL)!r})
    from core import ausgabe
    ausgabe.sichern()
    print("erste Zeile"); sys.stdout.flush()
    time.sleep(0.4)                      # der Leser geht
    print("zweite Zeile"); sys.stdout.flush()
    print("dritte Zeile"); sys.stdout.flush()
    sys.exit(0)
""")
_p = subprocess.Popen([sys.executable, "-c", _prog],
                      stdout=subprocess.PIPE, stderr=subprocess.PIPE)
_p.stdout.close()
_p.wait(timeout=15)
_stderr = _p.stderr.read().decode(errors="replace")
_p.stderr.close()
check(_p.returncode == 0,
      f"der Prozess starb mit {_p.returncode}, obwohl nur die Ausgabe "
      f"weggebrochen ist:\n      {_stderr.strip()[:300]}")
check("BrokenPipeError" not in _stderr,
      f"BrokenPipeError kam trotzdem durch:\n      {_stderr.strip()[:300]}")

# Und die Gegenprobe im selben Lauf: OHNE die Sicherung muss es sterben.
_ohne = _prog.replace("ausgabe.sichern()", "pass")
_q = subprocess.Popen([sys.executable, "-c", _ohne],
                      stdout=subprocess.PIPE, stderr=subprocess.PIPE)
_q.stdout.close()
_q.wait(timeout=15)
_qerr = _q.stderr.read().decode(errors="replace")
_q.stderr.close()
check(_q.returncode != 0 or "BrokenPipeError" in _qerr,
      "ohne `ausgabe.sichern()` laeuft es auch durch — dann prueft dieser "
      "Punkt nichts")

# ⚠️ Und `main()` muss sie ALS ERSTES rufen. Danach waere zu spaet: die
# ersten Zeilen sind genau die, die beim Laden gedruckt werden.
_m_main = _re.search(r"def main\(\) -> int:(.*?)args, ap = argumente\(\)",
                     _quelle, _re.S)
check(_m_main is not None, "`main()` nicht gefunden")
if _m_main:
    check("ausgabe.sichern()" in _m_main.group(1),
          "`main()` sichert die Ausgabe nicht, bevor es druckt")
if not failures:
    print("   OK   Leser weg, Prozess laeuft weiter (und ohne Sicherung nicht)")


print("\n19. Nur EIN MASCHERA")
# Ein Doppelklick mehr darf kein zweites Fenster oeffnen. Die
# Portpruefung allein genuegt nicht: sie merkt den vergebenen Port und
# folgert «nimm einen anderen» — jedes Fenster suchte sich dann seinen
# eigenen Port.
from core import einmalig

_sockel = Path(_temp.name) / "probe.sock"

check(einmalig.laeuft_schon(_sockel) is False,
      "ohne laufende App meldet `laeuft_schon()` trotzdem eine")

_gesehen = threading.Event()
_faden = einmalig.horche(_gesehen.set, _sockel)
check(_faden is not None, "der Horcher ist nicht gestartet")
check(einmalig.laeuft_schon(_sockel) is True,
      "mit laufendem Horcher wird die laufende App nicht erkannt")
check(_gesehen.wait(3.0),
      "der zweite Start hat sich gemeldet, das Fenster erfaehrt es nicht")

# ⚠️ EINE LEICHE DARF NICHT SPERREN. Der Sockel ueberlebt einen Absturz;
# waere schon die DATEI das Merkmal, liesse sich MASCHERA danach nie mehr
# starten. Deshalb wird verbunden und nicht nachgesehen — dieselbe
# Ueberlegung wie bei `belegt()`, das bindet statt anzuklopfen.
_tot = Path(_temp.name) / "leiche.sock"
_tot.touch()
check(einmalig.laeuft_schon(_tot) is False,
      "eine tote Sockeldatei gilt als laufende App — dann startet "
      "MASCHERA nach einem Absturz nie wieder")
check(not _tot.exists(), "die tote Sockeldatei wird nicht weggeraeumt")

# Und `main()` fragt VOR dem Modell.
if _m_main is not None:
    _vor_modell = _quelle[_quelle.index("def adresse_waehlen("):]
    check("laeuft_schon()" in _vor_modell,
          "`main()` fragt nicht, ob schon eine laeuft")
    check(_vor_modell.index("laeuft_schon()") < _vor_modell.index("belegt(wirt, port)"),
          "die Frage nach der laufenden App kommt erst nach der Portpruefung "
          "— dann fragt der Dialog wieder nach einem anderen Port")
# G12 (Gesamtanalyse 1.12.2026): der Sockel liegt in einem privaten Ordner
# und hat 0600. Ein Ordner, der anderen offensteht, zaehlt nicht.
import stat as _stat19
if os.name != "nt":
    check(_stat19.S_IMODE(_sockel.stat().st_mode) == 0o600,
          f"Sockel hat {oct(_stat19.S_IMODE(_sockel.stat().st_mode))} statt 0600")
    _offen = Path(_temp.name) / "offen"
    _offen.mkdir()
    _offen.chmod(0o777)
    try:
        einmalig._horche_auf(_offen / "x.sock", False)
        check(False, "Horcher in einem offenen Ordner gestartet")
    except OSError:
        pass
    check(einmalig._verbinde(_offen / "x.sock", False) is None,
          "Verbindung in einen offenen Ordner gilt als laufende App")
    _xdg = os.environ.pop("XDG_RUNTIME_DIR", None)
    try:
        _r19 = einmalig.sockelpfad()
    finally:
        if _xdg is not None:
            os.environ["XDG_RUNTIME_DIR"] = _xdg
    check(_r19.parent.name == f"maschera-{os.getuid()}" and _r19.name == "maschera.sock",
          f"Rueckfall nicht im eigenen Ordner: {_r19}")
if not failures:
    print("   OK   erkannt, gemeldet, Leiche raeumt sich weg, Sockel privat")


print("\n20. Das Fenster traegt die Maske, nicht das W")
# «W» ist pywebviews eigenes Symbol; das Fenster soll die Maske tragen.
_m_symbol = _re.search(r"def symbol_richten\(\).*?return \"Maske als",
                       _quelle, _re.S)
check(_m_symbol is not None, "`symbol_richten()` fehlt")
if _m_symbol:
    _rs = _m_symbol.group(0)
    check("maske.svg" in _rs, "das Fenstersymbol kommt nicht aus der Maske")
    # ⚠️ BEIDES. Das eine traegt die Titelleiste, das andere die
    # Fensterliste; wer nur eines setzt, hat das «W» noch woanders.
    check("self.setWindowIcon" in _rs,
          "das Fenster selbst bekommt kein Symbol")
    check("anwendung.setWindowIcon" in _rs,
          "die Anwendung bekommt kein Symbol — in der Fensterliste steht "
          "weiter das W")
check("symbol_richten()" in _quelle.split("def symbol_richten")[0]
      or "symbol_richten())" in _quelle,
      "`symbol_richten()` wird nie gerufen")
if not failures:
    print("   OK   Maske am Fenster und an der Anwendung")

print("\n21. Der Startbildschirm kennt den Dunkelmodus")
# Dieser Bildschirm ist eigenes HTML in Python. Er wird weder von
# `maschera.css` gespeist noch von den Wachen in `test_oberflaeche.js`
# erfasst — die lesen das Blatt und das Skript. Ohne eigenen dunklen
# Zweig blitzt er weiss auf, bevor die dunkle Oberflaeche kommt.
_seite = fenster.startseite()
_stil = _seite[_seite.index("<style>"):_seite.index("</style>")]

check("prefers-color-scheme: dark" in _stil,
      "der Startbildschirm hat keinen dunklen Zweig — er blitzt weiss auf")
check(':root:not([data-thema="hell"])' in _stil,
      "die Systemwahl schlaegt hier die ausdrueckliche Wahl «hell»")
check(':root[data-thema="dunkel"]' in _stil,
      "«dunkel» laesst sich hier nicht erzwingen")

# ⚠️ ZWEI EINHAENGEPUNKTE, EINE LISTE — wie im Blatt. Zwei Listen waeren
# zwei Verwalter, und die eine bliebe beim naechsten Farbwechsel zurueck.
_marken = lambda t: set(_re.findall(r"(--[a-z]+):", t))
_i = _stil.index("prefers-color-scheme: dark")
_j = _stil.index(':root[data-thema="dunkel"]')
check(_marken(_stil[_i:_j]) == _marken(_stil[_j:]),
      "die zwei Einhaengepunkte des Startbildschirms tragen verschiedene "
      "Marken")

# ⚠️ Und KEINE Farbe ausserhalb der Markenschicht. Sonst bleibt beim
# naechsten Knopf wieder eine hell zurueck.
_ohne_marken = _re.sub(r"--[a-z]+:\s*#[0-9a-f]{3,6}", "", _stil)
_rest = _re.findall(r"#[0-9a-fA-F]{3,6}\b", _ohne_marken)
check(not _rest,
      f"{len(_rest)} Farbliteral(e) im Startbildschirm ausserhalb der "
      f"Marken: {sorted(set(_rest))[:4]}")

# Die helle Fassung ist unveraendert — das Aufraeumen sieht man nicht.
check("--grund:#fff" in _stil and "--schrift:#1d1f20" in _stil,
      "die hellen Werte des Startbildschirms haben sich verschoben")
if not failures:
    print("   OK   zwei Einhaengepunkte, eine Liste, keine Farbe daneben")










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


print("\n23. Die Bruecken zur Seite zeigen nur ihre Methoden")
# pywebview macht jedes oeffentliche Feld eines `js_api`-Objekts fuer die
# Seite erreichbar und steigt dafuer hinein. Ein oeffentliches Feld mit dem
# Fensterobjekt gaebe der Seite `load_url` und `evaluate_js` — und unter
# Windows (WinForms) laeuft das Hineinsteigen endlos
# (`native.AccessibilityObject.Bounds.Empty.Empty…`): das Fenster reagiert
# nicht mehr, und der Prozess waechst, bis der Speicher voll ist.
#
# Geprueft wird am echten Objekt, nicht am Quelltext: jedes Feld, das nicht
# mit `_` beginnt, ist ein Fehler — auch eines, das heute harmlos ist.
import threading as _th23
_b = fenster.Onboarding({}, Path(_temp.name), _th23.Event())
_b._fenster = object()
_offen = sorted(n for n in vars(_b) if not n.startswith("_"))
check(not _offen,
      f"die Bruecke traegt oeffentliche Felder: {_offen} — pywebview reicht "
      f"sie an die Seite weiter und steigt in sie hinein")
_methoden = sorted(n for n in dir(_b)
                   if not n.startswith("_") and callable(getattr(_b, n)))
check(_methoden == ["holen", "im_browser", "neustart", "spaeter", "sprache", "weiter"],
      f"die Bruecke bietet der Seite {_methoden} an, erwartet sind "
      f"holen, im_browser, neustart, spaeter, sprache, weiter")
# Die kleine Bruecke der laufenden Oberflaeche: `neustart` und seit 2.8.0
# `im_browser` (der Browser braucht den Sitzungsschluessel des Fensters).
_k = fenster.Bruecke()
_k._fenster = object()
check(not [n for n in vars(_k) if not n.startswith("_")],
      "die kleine Bruecke traegt oeffentliche Felder")
_km = sorted(n for n in dir(_k)
             if not n.startswith("_") and callable(getattr(_k, n)))
check(_km == ["im_browser", "neustart"], f"die kleine Bruecke bietet {_km} an")

# Der Nachfolger startet auf demselben Weg — und wartet auf den Vorgaenger.
_nb = fenster.neustart_befehl
check(_nb(["C:/m/fenster.py", "--x"], "C:/M/MASCHERA.exe", True, None, 7)
      == ["C:/M/MASCHERA.exe", "--x", "--nach-pid", "7"],
      "Windows startet nicht die .exe neu")
check(_nb(["/tmp/.mount_x/fenster.py", "--model", "/tmp/.mount_x/m", "--y"],
          "/tmp/.mount_x/python3", False, "/opt/M.AppImage", 8)
      == ["/opt/M.AppImage", "--y", "--nach-pid", "8"],
      "die AppImage startet das Python im verschwindenden Einhaengepunkt "
      "oder behaelt den alten Modellpfad")
check(_nb(["app/fenster.py", "--nach-pid", "3", "--z"], "/usr/bin/python3",
          False, None, 9)
      == ["/usr/bin/python3", "app/fenster.py", "--z", "--nach-pid", "9"],
      "ein alter --nach-pid wird weitergereicht")
_tot = subprocess.Popen([sys.executable, "-c", "pass"])
_tot.wait()
check(fenster.warte_auf_ende(_tot.pid, frist=2) is True,
      "warte_auf_ende erkennt einen beendeten Prozess nicht")
check(fenster.warte_auf_ende(os.getpid(), frist=0.5) is False,
      "warte_auf_ende haelt einen laufenden Prozess fuer beendet")
if not failures:
    print(f"   OK   {', '.join(_methoden)} und neustart — kein Feld; "
          "Nachfolger auf drei Wegen")


print("\n24. Unter Windows: Infobereich und Hervorholen ohne Qt")
# Unter Windows baut `pystray` das Symbol, und `zeigen_windows()` liest den
# Wunsch eines zweiten Starts. Geprueft an strengen Attrappen: `pystray`
# und `PIL` werden fuer diesen Punkt ersetzt, das Fenster merkt sich, was
# mit ihm geschah.
import time
import types as _ty24


class _Fenster24:
    def __init__(self):
        self.getan = []

    def show(self):
        self.getan.append("show")

    def restore(self):
        self.getan.append("restore")

    def destroy(self):
        self.getan.append("destroy")


class _Icon24:
    def __init__(self, name, bild, titel, menu):
        self.menu, self.titel, self.gestoppt, self.laeuft = menu, titel, False, False

    def run_detached(self):
        self.laeuft = True

    def stop(self):
        self.gestoppt = True


_pystray = _ty24.SimpleNamespace(
    Icon=_Icon24,
    Menu=lambda *eintraege: list(eintraege),
    MenuItem=lambda wort, rueckruf, default=False: (wort, rueckruf, default))
_pil = _ty24.ModuleType("PIL")
_pil.Image = _ty24.SimpleNamespace(open=lambda pfad: ("bild", str(pfad)))
_vorher24 = {n: sys.modules.get(n) for n in ("pystray", "PIL")}
sys.modules["pystray"], sys.modules["PIL"] = _pystray, _pil
try:
    _f = _Fenster24()
    fenster.BEENDEN.clear()
    _icon = fenster.tray_windows_bauen(_f, "it")
    check(_icon.laeuft, "das Symbol laeuft nicht an (`run_detached` fehlt)")
    check(_icon.titel == fenster.TITEL, "das Symbol traegt nicht den Titel")
    _worte = [e[0] for e in _icon.menu]
    check(_worte == list(reversed(fenster.TRAY_WORTE["it"])),
          f"das Menue sagt {_worte}, erwartet «Fenster zeigen», «Beenden» "
          f"in der Bediensprache")
    check([e[2] for e in _icon.menu] == [True, False],
          "der Linksklick holt das Fenster nicht hervor")
    _icon.menu[0][1](_icon, None)
    check(_f.getan == ["show", "restore"],
          f"«Fenster zeigen» tut {_f.getan}")
    _icon.menu[1][1](_icon, None)
    check(fenster.BEENDEN.is_set(),
          "«Beenden» merkt den Wunsch nicht vor — der Schliessbehandler "
          "versteckte dann nur")
    check(_icon.gestoppt, "«Beenden» laesst das Symbol im Infobereich stehen")
    check(_f.getan[-1] == "destroy", "«Beenden» schliesst das Fenster nicht")

    # Ein zweiter Start holt das Fenster hervor.
    fenster.BEENDEN.clear()
    _g = _Fenster24()
    _faden = fenster.zeigen_windows(_g)
    fenster.ZEIGEN.set()
    for _ in range(40):
        if "show" in _g.getan:
            break
        time.sleep(0.05)
    check("show" in _g.getan,
          "ein zweiter Start holt das Fenster unter Windows nicht hervor")
    fenster.BEENDEN.set()
    _faden.join(timeout=2)
    check(not _faden.is_alive(), "der Horchfaden endet nicht mit dem Programm")
finally:
    for _n, _m in _vorher24.items():
        if _m is None:
            sys.modules.pop(_n, None)
        else:
            sys.modules[_n] = _m
    fenster.BEENDEN.clear()
    fenster.ZEIGEN.clear()
if not failures:
    print("   OK   Symbol, zwei Eintraege, Beenden beendet, zweiter Start holt hervor")

print("\n25. Kein Paket nimmt Pickle-Dateien aus dem Modellordner mit")
# ⚠️ `runs/ch-v71f/training_args.bin` ist eine Pickle-Datei. Docker
# (`COPY runs/ch-v71f/`), AppImage (`cp -a`) und Windows (`--add-data`)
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

print("\n28. Der Hilfsprozess der Standardbibliothek wird erkannt, fremder Code nicht")
# ⚠️ Unter macOS stand beim Start `fenster.py: error: unrecognized arguments: -B
# -S -I -c from multiprocessing.resource_tracker import main;main(5)`:
# `multiprocessing` startet seinen Tracker ueber die eigene Programmdatei, und
# im eingefrorenen Programm kommen die Argumente bei `fenster.py` an. Erkannt
# wird GENAU dieser eine Aufruf; er wird aufgerufen, nicht als Text ausgefuehrt.
# Wer die Programmdatei mit eigenem Code in `-c` startet, bekommt ihn nicht
# ausgefuehrt — das waere ein Weg, Namen und Rechte dieser App zu borgen.
import importlib.util as _ilu28
_sp28 = _ilu28.spec_from_file_location(
    "_windows_start", WURZEL / "tools/paket/windows_start.py")
_ws = _ilu28.module_from_spec(_sp28)
_sp28.loader.exec_module(_ws)      # startet NICHT: nur als Hauptprogramm
_aufrufe = []
_ok = _ws.hilfsprozess(["x", "-B", "-S", "-I", "-c",
                        "from multiprocessing.resource_tracker import main;main(5)"],
                       tracker=_aufrufe.append)
check(_ok is True and _aufrufe == [5],
      f"der Tracker-Aufruf wird nicht erkannt: {_ok}, {_aufrufe}")
for _fremd in (
        ["x", "-B", "-S", "-I", "-c", "import os;os.system('echo boese')"],
        ["x", "-B", "-S", "-I", "-c",
         "from multiprocessing.resource_tracker import main;main(5);import os"],
        ["x", "-B", "-S", "-I", "-c",
         "from multiprocessing.resource_tracker import main;main(__import__('os'))"],
        ["x", "-c", "from multiprocessing.resource_tracker import main;main(5)"],
        ["x"], ["x", "--model", "m"], []):
    _aufrufe.clear()
    check(_ws.hilfsprozess(_fremd, tracker=_aufrufe.append) is False
          and not _aufrufe, f"ein fremder Aufruf wurde angenommen: {_fremd}")
# Jede Art des Leseprozesses kommt im eingefrorenen Programm an. Bis 3.0.0
# liess `leser()` nur pdf und docx durch: Excel, PowerPoint und OpenDocument
# brachen in den Paketen fuer Windows und macOS ab.
import sys as _sys28
_sys28.path.insert(0, str(WURZEL))
from core import dokumente as _dok28
_gelesen28 = []
_alt28 = _dok28.lese_kind
_dok28.lese_kind = lambda art, pfad: _gelesen28.append(art) or 0
try:
    for _art28 in _dok28.LESER_ARTEN + _dok28.MASKE_ARTEN:
        try:
            _ws.leser(["x", "--maschera-lesen", _art28, "-"], WURZEL)
        except SystemExit:
            pass
    try:
        _ws.leser(["x", "--maschera-lesen", "boese", "-"], WURZEL)
    except SystemExit as _e28:
        check(_e28.code == 2, "eine fremde Art wurde nicht abgewiesen")
finally:
    _dok28.lese_kind = _alt28
check(_gelesen28 == list(_dok28.LESER_ARTEN + _dok28.MASKE_ARTEN),
      f"nicht jede Art erreicht den Leser: {_gelesen28}")
_q = (WURZEL / "tools/paket/windows_start.py").read_text(encoding="utf-8")
check("exec(" not in ohne_kommentare(_q) and "eval(" not in ohne_kommentare(_q),
      "windows_start.py fuehrt Text aus (exec/eval)")
if not failures:
    print("   OK   genau der Tracker-Aufruf, nichts anderes, kein exec")

print("\n27. Was das AppRun an fenster.py weitergibt, kennt fenster.py")
# ⚠️ Bis 1.0.1 gab das `AppRun` `MASCHERA_PORT` als `--port` weiter — eine
# Option, die `fenster.py` nicht hat. Wer die Variable setzte, bekam einen
# Abbruch von argparse; der Kommentar im Skript versprach das Gegenteil.
# Geprueft wird die EIGENSCHAFT: jede `--option` im Aufruf von `fenster.py`
# gibt es dort. Und die Uebersteuerung selbst, am echten Aufruf.
_optionen = set(re.findall(r'add_argument\(\s*"(--[\w-]+)"',
                           "\n".join(_p.read_text(encoding="utf-8") for _p in [WURZEL / "app" / "fenster.py", *sorted((WURZEL / "app").glob("fenster_*.py"))])))
check({"--model", "--im-browser"} <= _optionen,
      f"die Optionen von fenster.py nicht gefunden: {sorted(_optionen)}")
_apprun = ohne_kommentare((WURZEL / "tools/paket/AppRun").read_text(encoding="utf-8"))
_aufruf = _apprun[_apprun.index("fenster.py"):]
_gegeben = set(re.findall(r"(?<![\w-])(--[\w-]+)", _aufruf))
check(_gegeben <= _optionen,
      f"AppRun gibt {sorted(_gegeben - _optionen)} an fenster.py weiter — "
      f"das kennt es nicht")
check(fenster.port_uebersteuerung({"MASCHERA_PORT": "4242"}) == 4242
      and fenster.port_uebersteuerung({"MASCHERA_PORT": " 4242 "}) == 4242,
      "MASCHERA_PORT=4242 wird nicht gelesen")
for _schlecht in ("", "abc", "0", "70000", "-5", "42.5"):
    check(fenster.port_uebersteuerung({"MASCHERA_PORT": _schlecht}) is None,
          f"MASCHERA_PORT={_schlecht!r} gilt als Portnummer")
check(fenster.port_uebersteuerung({}) is None, "ohne Variable gilt ein Port")
if not failures:
    print("   OK   AppRun gibt nur bekannte Optionen weiter; MASCHERA_PORT gelesen")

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

print("\n30. Herunterladen ist im eigenen Fenster eingeschaltet")
# Feedback 26.10.2026: in der AppImage taten alle Download-Knoepfe nichts.
# pywebview 6 verbindet `downloadRequested` nur mit `ALLOW_DOWNLOADS`, und
# die Vorgabe ist `False`.
_vor30 = len(failures)
_quelle30 = "\n".join(_p.read_text(encoding="utf-8") for _p in [WURZEL / "app" / "fenster.py", *sorted((WURZEL / "app").glob("fenster_*.py"))])
_setzen30 = _quelle30.find('for _schalter in ("ALLOW_DOWNLOADS", "OPEN_EXTERNAL_LINKS_IN_BROWSER"):')
_fenster30 = _quelle30.find("webview.create_window(")
check(_setzen30 > 0 and re.search(r'webview\.settings\[_schalter\] = True', _quelle30) is not None,
      "fenster.py schaltet ALLOW_DOWNLOADS nicht ein; jeder Download-Knopf tut still nichts")
check(0 < _setzen30 < _fenster30,
      "ALLOW_DOWNLOADS wird erst nach create_window gesetzt; der Slot ist dann schon (nicht) verbunden")
try:
    import webview as _wv30
    for _k30 in ("ALLOW_DOWNLOADS", "OPEN_EXTERNAL_LINKS_IN_BROWSER"):
        check(_k30 in _wv30.settings,
              f"pywebview kennt {_k30} nicht mehr; der Schalter wirkt nicht")
except ImportError:
    pass
if len(failures) == _vor30:
    print("   OK   ALLOW_DOWNLOADS vor create_window, pywebview kennt beide Schalter")

print("\n31. Keine Telemetrie von Bibliotheken")
# Befund 26.10.2026: PyMuPDF 2.0 zog onnxruntime 1.31 nach, und dessen
# Laden oeffnete HTTPS zu Microsoft (1DS). Zwei Hebel: der Schalter vor jedem
# fremden Import an JEDEM Einstieg, und PyMuPDF unter 2.
_vor31 = len(failures)
# Seit 2.7.0 am Verhalten (G17): jeder Einstieg wird in einem sauberen
# Unterprozess geladen, und ein Importhaken haelt beim ERSTEN Paket, das
# weder aus der Standardbibliothek noch von MASCHERA kommt, fest, ob die
# Schalter aus `core/umgebung.py` schon gesetzt sind. Die Textsuche davor
# sah nur, ob die Zeile vor der ersten `import`-Zeile stand.
from core.umgebung import SCHALTER as _sch31
_haken31 = """
import os, sys, runpy
EIGEN = {"app", "core", "packs", "serve", "__future__", "_distutils_hack"}
SCH = %r
class Haken:
    def find_spec(self, name, pfad=None, ziel=None):
        kopf = name.split(".")[0]
        if (kopf not in sys.stdlib_module_names and kopf not in EIGEN
                and not kopf.startswith(("dienst_", "fenster_"))
                and not hasattr(Haken, "erst")):
            Haken.erst = (name, sorted(k for k in SCH if os.environ.get(k) != SCH[k]))
        return None
sys.meta_path.insert(0, Haken())
# wsgi laeuft unter gunicorn als Paketmodul `app.wsgi`, die anderen als Datei.
if sys.argv[1].endswith("wsgi.py"):
    runpy.run_module("app.wsgi", run_name="pruefung")
else:
    runpy.run_path(sys.argv[1], run_name="pruefung")
print("ERST", getattr(Haken, "erst", ("keiner", [])))
""" % (_sch31,)
for _f31 in ("app/oberflaeche.py", "app/fenster.py", "app/serve.py", "app/wsgi.py"):
    _env31 = {k: v for k, v in os.environ.items() if k not in _sch31 and not k.startswith("MASCHERA_")}
    _env31["MASCHERA_OHNE_MODELL"] = "1"
    _r31 = _sp7f.run([sys.executable, "-c", _haken31, _f31], cwd=WURZEL, env=_env31,
                     capture_output=True, text=True, timeout=180)
    _zeile31 = next((z for z in _r31.stdout.splitlines() if z.startswith("ERST ")), "")
    check(_r31.returncode == 0 and _zeile31.endswith(", [])"),
          f"{_f31}: beim ersten fremden Import fehlten Schalter: {_zeile31 or _r31.stderr[-300:]!r}")
check(re.search(r"^export ORT_DISABLE_TELEMETRY=1$",
                (WURZEL / "tools/paket/AppRun").read_text(encoding="utf-8"), re.M) is not None,
      "AppRun setzt ORT_DISABLE_TELEMETRY nicht")
check(re.search(r"^ENV ORT_DISABLE_TELEMETRY=1$",
                (WURZEL / "tools/paket/Dockerfile").read_text(encoding="utf-8"), re.M) is not None,
      "Dockerfile setzt ORT_DISABLE_TELEMETRY nicht")
check("ort.disable_telemetry_events()" in (WURZEL / "core/inference.py").read_text(encoding="utf-8"),
      "core/inference.py schaltet die Telemetrie von onnxruntime nicht ab")
# Release-Lauf 4.12.2026: transformers 5.26 schaltet die Hub-Kerne ohne
# Angabe ein. Das Laden des Modells sagt deshalb ausdruecklich nein.
check(re.search(r"AutoModelForTokenClassification\.from_pretrained\([^)]*use_kernels=False",
                (WURZEL / "core/inference.py").read_text(encoding="utf-8")) is not None,
      "core/inference.py laedt das Modell ohne use_kernels=False")
# Seit 2.5.1 (EN-033): PyMuPDF ab 2.2 bringt Brotli 1.2.1 ohne den Schreibfehler
# (CVE-2026-111497), verlangt aber Zusatzpakete mit onnxruntime. Deshalb steht es
# in KEINER aufgeloesten Liste, sondern allein in `requirements-pdf.txt`, und
# jeder Installationsweg nimmt diese Liste mit --no-deps.
for _f31 in ("requirements.txt", "tools/paket/requirements-paket.txt",
             "tools/paket/requirements-flatpak.txt",
             "tools/paket/requirements-macos-intel.txt",
             "tools/paket/requirements-appimage.txt"):
    check(re.search(r"^pymupdf", (WURZEL / _f31).read_text(encoding="utf-8"), re.M) is None,
          f"{_f31}: pymupdf in einer aufgeloesten Liste zieht onnxruntime nach")
_z31 = re.search(r"^pymupdf([^\s#]*)", (WURZEL / "requirements-pdf.txt").read_text(encoding="utf-8"), re.M)
_unten31 = re.search(r">=\s*(\d+)\.(\d+)", _z31.group(1)) if _z31 else None
check(_unten31 is not None and (int(_unten31[1]), int(_unten31[2])) >= (2, 2),
      "requirements-pdf.txt: pymupdf ohne Untergrenze >=2.2 (Brotli 1.2.1, CVE-2026-111497)")
# Das Intel-Mac-Paket nimmt seit 2.5.1 eine eigene Liste: PyMuPDF 2.x hat kein
# Rad fuer macOS x86_64. Sie traegt genau 1.28.2 und wird nur ohne
# Abhaengigkeiten und nur als Rad installiert; jede andere Stelle bleibt bei >=2.2.
_intel31 = (WURZEL / "tools/paket/requirements-pdf-macos-intel.txt").read_text(encoding="utf-8")
check(re.search(r"^pymupdf==1\.28\.2$", _intel31, re.M) is not None,
      "requirements-pdf-macos-intel.txt traegt nicht genau pymupdf==1.28.2")
# Dependabot schlug am 5.12.2026 2.2 fuer die Intel-Liste vor, ohne Intel-Rad.
# Unter tools/paket bleibt PyMuPDF deshalb unter 2, in der Wurzel nur unter 3.
_dep31 = (WURZEL / ".github/dependabot.yml").read_text(encoding="utf-8")
_paket31 = _dep31.split('directory: "/tools/paket"', 1)[1].split("package-ecosystem", 1)[0]
check(re.search(r'dependency-name: "pymupdf"\s*\n\s*versions: \[">=2"\]', _paket31) is not None,
      "dependabot.yml: unter /tools/paket fehlt pymupdf >=2 in ignore (kein Intel-Rad)")
_pk31 = (WURZEL / ".github/workflows/pakete.yml").read_text(encoding="utf-8")
check(len(re.findall(r"pip install --require-hashes --no-deps --only-binary=:all: -r tools/paket/sperre/pdf-macos-intel\.txt", _pk31)) == 1
      and "pdf-macos-intel" not in _pk31.split("  macos-intel:", 1)[0]
      and "pdf-macos-intel" not in _pk31.split("  macos-intel-rosetta:", 1)[1],
      "die Intel-Liste fuer PyMuPDF steht nicht genau einmal, nur im Intel-Job, mit --no-deps --only-binary")
for _f31, _soll31 in ((".github/workflows/pakete.yml", 3), (".github/workflows/tests.yml", 2),
                      ("tools/paket/Dockerfile", 2), ("tools/paket/appimage_bauen.fish", 1)):
    # Fortgesetzte Zeilen zusammengezogen; seit 2.8.0 lesen Docker und
    # AppImage die Sperrliste `sperre/pdf.txt` (Punkt 44).
    _q31 = re.sub(r"\\\n\s*", " ", (WURZEL / _f31).read_text(encoding="utf-8"))
    _n31 = len(re.findall(r"--no-deps[^\n]*(?:requirements-pdf|sperre/pdf|/bau/pdf)\.txt", _q31))
    check(_n31 == _soll31, f"{_f31}: {_n31} statt {_soll31} Installationen von requirements-pdf.txt mit --no-deps")
_fp31 = (WURZEL / "tools/paket/flatpak-python-deps.json").read_text(encoding="utf-8")
check("pip3 install --no-index --no-deps" in _fp31,
      "Flatpak installiert mit Aufloesung: PyMuPDF holte die Zusatzpakete")
check(re.search(r"pymupdf-2\.\d+[^\"]*\.whl", _fp31) is not None, "Flatpak traegt nicht PyMuPDF 2.x")
# onnxruntime traegt das Flatpak seit 3.0.0 selbst (S12), in der Fassung der
# AppImage; ueber PyMuPDF darf trotzdem nichts nachkommen.
check(not re.search(r"pymupdf_layout|pymupdf-layout|pymupdf4llm", _fp31),
      "Flatpak traegt die Zusatzpakete von PyMuPDF")
check(len(re.findall(r"onnxruntime-[\d.]+-", _fp31)) == 1,
      "Flatpak: onnxruntime nicht genau einmal")
for _f31 in (*sorted(str(_d.relative_to(WURZEL)) for _d in (WURZEL / "core/dokumente").glob("*.py")),
              "tests/test_scan_pdf.py"):
    check(not re.search(r"^\s*import fitz", (WURZEL / _f31).read_text(encoding="utf-8"), re.M),
          f"{_f31}: Rueckgriff auf `import fitz` (nur `fitz` hatten Fassungen vor 1.24)")
# pywebview festgelegt (6.x schaltete Downloads still ab). Seit 2.8.0
# stehen die Bauten auf GitHub in eigenen Listen statt in pakete.yml.
for _f31 in ("tools/paket/requirements-appimage.txt", "tools/paket/requirements-flatpak.txt",
             "tools/paket/requirements-windows.txt", "tools/paket/requirements-macos.txt",
             "tools/paket/requirements-macos-intel-bau.txt"):
    # Ohne Kommentare: dort steht «pywebview» auch als Wort.
    _q31 = re.sub(r"(^|\s)#.*$", "", (WURZEL / _f31).read_text(encoding="utf-8"), flags=re.M)
    _angaben31 = re.findall(r"(?:^|[\s\"])(pywebview(?:\[qt\])?[<>=][^\s\"]*|pywebview(?=\s))", _q31, re.M)
    check(_angaben31 and all(">=6.2.1,<7" in a for a in _angaben31),
          f"{_f31}: pywebview nicht auf >=6.2.1,<7 festgelegt ({_angaben31})")
if len(failures) == _vor31:
    print("   OK   Schalter an vier Einstiegen (am Verhalten), AppRun, Dockerfile; pymupdf >=2.2 nur mit --no-deps; pywebview festgelegt")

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
check("onnx_vergleich.py --torch runs/ch-v71f --onnx onnx-fp32 --streng" in _wf33,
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
check(re.search(r"def main\(\).*?quelle = onnx_quelle\(\)", _wbo34, re.S) is not None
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

print("\n36. Gesamtanalyse 1.12.2026 (G10): Startfehler im Fenster maskiert, mit CSP")
_vor36 = len(failures)
_seite36 = fenster.startfehler_html(RuntimeError("<script>alert(1)</script> & <img src=x onerror=y>"))
check("<script>" not in _seite36 and "<img" not in _seite36,
      f"Fehlertext als HTML eingesetzt: {_seite36[-160:]}")
check("&lt;script&gt;" in _seite36, "Fehlertext fehlt oder anders maskiert")
check("Content-Security-Policy" in _seite36 and "default-src 'none'" in _seite36,
      "Fehlerseite ohne eigene CSP")
import inspect as _insp
_haupt36 = _insp.getsource(fenster.Start.laden_und_starten)
# Ein `Abbruch` (fehlerhafte Vorgabe der IT) ist ein SystemExit und lief an
# `except Exception` vorbei: der Faden endete wortlos (D2). Echt aufgerufen.
from core.hinweise import Abbruch as _Abbruch36


class _Fenster36:
    def __init__(self) -> None:
        self.html: str | None = None

    def load_html(self, h: str) -> None:
        self.html = h

    def load_url(self, _u: str) -> None:
        pass


_s36 = fenster.Start(_ap5.Namespace(model="x", onnx=None, ohne_modell=False, pack="ch"))


def _wirft36(_sitzung: str) -> None:
    raise _Abbruch36("Zentrale Vorgaben ungueltig: Probe", schluessel="vorgaben_ungueltig")


_s36.dienst_starten = _wirft36  # type: ignore[method-assign]
_f36 = _Fenster36()
try:
    _s36.laden_und_starten(_f36)
except SystemExit:
    pass
check(_f36.html is not None and "Zentrale Vorgaben ungueltig" in _f36.html,
      "ein Abbruch beim Start erscheint nicht im Fenster")
check("load_html(startfehler_html(e))" in _haupt36 and "f\"pre-wrap'>{e}" not in _haupt36,
      "main setzt den Fehlertext wieder selbst ins HTML")
if len(failures) == _vor36:
    print("   OK   <script> maskiert, CSP default-src 'none'")

print("\n37. Gesamtanalyse 1.12.2026 (G5): ruff mit festen Regeln und festem Job")
_vor37 = len(failures)
import tomllib as _toml37
_py37 = _toml37.loads((WURZEL / "pyproject.toml").read_text(encoding="utf-8"))
_wahl37 = set(_py37.get("tool", {}).get("ruff", {}).get("lint", {}).get("select", []))
check({"F", "E9", "E402", "BLE001", "RUF100", "ANN", "B", "PLE"} <= _wahl37,
      f"pyproject.toml: ruff prueft nicht alle vereinbarten Klassen: {_wahl37}")
# Seit 2.8.0 (G5): ausgenommen ist nur, was begruendet ist.
_aus37 = set(_py37.get("tool", {}).get("ruff", {}).get("lint", {}).get("ignore", []))
check(_aus37 <= {"ANN401", "B904"}, f"pyproject.toml: unbegruendete Ausnahmen in ruff: {_aus37}")
import yaml as _yaml37
_tw37 = _yaml37.safe_load((WURZEL / ".github/workflows/tests.yml").read_text(encoding="utf-8"))
_lauf37 = " ".join(_st.get("run", "") for _st in _tw37.get("jobs", {}).get("ruff", {}).get("steps", []))
# Seit 3.0.0 aus der Sperrliste mit Pruefsumme (Scorecard), die ruff fest traegt.
_wz37 = (WURZEL / "tools/paket/sperre/werkzeuge.txt").read_text(encoding="utf-8")
check(re.search(r"--require-hashes[^\n]*sperre/werkzeuge\.txt", _lauf37)
      and re.search(r"(?m)^ruff==\d+\.\d+\.\d+ ", _wz37) and "ruff check" in _lauf37,
      "tests.yml: kein Job ruff mit fester Fassung aus sperre/werkzeuge.txt")
# ausliefern.fish laesst lokal dieselbe Fassung laufen und muss sie dort
# lesen, wo tests.yml sie holt (bis 3.0.0 suchte es in tests.yml und hielt).
# Im oeffentlichen Paket fehlt ausliefern.fish (es nennt den Server).
_ausf37 = WURZEL / "tools/ausliefern.fish"
if _ausf37.exists():
    check("ruff==[0-9.]+' < tools/paket/sperre/werkzeuge.txt"
          in _ausf37.read_text(encoding="utf-8"),
          "ausliefern.fish liest die ruff-Fassung nicht aus sperre/werkzeuge.txt")
if len(failures) == _vor37:
    print("   OK   F, E9, E402, BLE001, RUF100, ANN, B, PLE; Job ruff mit fester Fassung")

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

print("\n39. Bruecke im eigenen Fenster ohne new Function (CSP script-src 'self')")
# Befund 3.12.2026: `_createApi` brach an der eigenen CSP mit einem
# EvalError ab; `pywebview.api.neustart` fehlte, `pywebviewready` kam nie.
_vor39 = len(failures)
from app import fenster_bruecke as _fb39
try:
    import webview as _wv39
    _api39 = Path(_wv39.__file__).parent / "js" / "api.js"
except ImportError:
    _api39 = None
if _api39 is None or not _api39.exists():
    print("   UEBERSPRUNGEN  pywebview fehlt, gegen die Fassung nichts geprueft")
else:
    _js39, _ok39 = _fb39.ohne_eval(_api39.read_text(encoding="utf-8"))
    check(_ok39 and "new Function" not in _js39,
          "api.js der installierten pywebview baut die Bruecke noch mit new Function")
    check("_jsApiCallback(name," in _js39 and "_checkValue(name," in _js39,
          "Ersatz ruft _checkValue/_jsApiCallback nicht mit dem Namen")
# Das Einhaengen am Verhalten, ohne Bildschirm: eine Attrappe von
# `webview.util` liefert Text mit der Stelle, und nach `einrichten()` kommt
# er ohne `new Function` zurueck; ein zweites `einrichten()` haengt nicht
# doppelt ein, und ohne `util.load_js_files` meldet es sich mit False.
import types as _ty39
_roh39 = "x = new Function(sanitize_params(params), funcBody);"
_wv39 = _ty39.SimpleNamespace(util=_ty39.SimpleNamespace(load_js_files=lambda *a, **k: (_roh39, "ende")))
check(_fb39.einrichten(_wv39) and _fb39.einrichten(_wv39), "einrichten() meldet keinen Erfolg")
_js39b, _ende39 = _wv39.util.load_js_files(None, "qtwebengine")
check("new Function" not in _js39b and _ende39 == "ende" and _js39b.count("_jsApiCallback") == 1,
      f"eingehaengte load_js_files liefert {_js39b[:80]!r}")
check(_fb39.einrichten(_ty39.SimpleNamespace()) is False, "ohne util meldet einrichten() Erfolg")
_qs39 = (WURZEL / "app/fenster.py").read_text(encoding="utf-8")
check("fenster_bruecke.einrichten(webview)" in _qs39
      and _qs39.index("fenster_bruecke.einrichten(webview)") < _qs39.index("webview.start("),
      "fenster.py richtet die Bruecke nicht vor webview.start ein")
_csp39 = (WURZEL / "app/dienst_waechter.py").read_text(encoding="utf-8")
check("unsafe-eval" not in _csp39, "CSP erlaubt unsafe-eval")
check(len(re.findall(r"create_window\((?:(?!create_window).)*?text_select=True,\n", _qs39, re.S)) == 2,
      "create_window ohne text_select=True: pywebview sperrt sonst die Textauswahl per Inline-Stil")
if len(failures) == _vor39:
    print("   OK   Bruecke ohne eval, CSP bleibt streng")

print("\n40. Testlaeufer: --nur waehlt aus, --streng macht Uebersprungenes zum Fehler")
# Gesamtanalyse G18: ein Lauf mit uebersprungenen Pruefungen endete mit 0
# und sah in der CI gruen aus. Dort ist das gewollt (kein Modell, keine
# Namenslisten), vor einer Auslieferung nicht. Am Verhalten geprueft: ohne
# `node` im Pfad wird die Oberflaechenpruefung uebersprungen.
_vor40 = len(failures)
import subprocess as _sp40
import tempfile as _tf40
with _tf40.TemporaryDirectory() as _leer40:
    _env40 = {**os.environ, "PATH": _leer40}
    _lauf40 = lambda *a: _sp40.run(
        [sys.executable, str(WURZEL / "tools/run_tests.py"), "--nur", "Oberflaechenlogik", *a],
        cwd=WURZEL, env=_env40, capture_output=True, text=True)
    _mild40, _streng40 = _lauf40(), _lauf40("--streng")
check(_mild40.returncode == 0 and "uebersprungen" in _mild40.stdout,
      f"ohne --streng: rc={_mild40.returncode}, {_mild40.stdout[-200:]!r}")
check(_streng40.returncode == 1, f"mit --streng: rc={_streng40.returncode} statt 1")
check("Alle 1 Pruefungen" not in _mild40.stdout and "1 uebersprungen" in _mild40.stdout,
      "--nur waehlte nicht genau eine Pruefung")
if len(failures) == _vor40:
    print("   OK   --nur waehlt aus, Ueberspringen ist mit --streng ein Fehler")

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
                        "pdf.txt"), 3)):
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

print("\n45. Die Pruefungen laufen auf den Fassungen, die ausgeliefert werden")
# Bis 2.8 installierte der Testjob die Untergrenzen, also das Neueste von PyPI:
# gruene Pruefungen sagten nichts ueber das Paket, und transformers 5.26 kam
# mit `kernels` erst am Release 2.7.0 an (Gegenpruefung, O8-G4). Seit 2.9.0
# installiert der Job `tests` wie `tools/paket/Dockerfile`; ein zweiter Job
# `neueste` prueft das Neueste, warnt nur und laeuft nicht im Release.
_vor45 = len(failures)
_ty45 = re.sub(r"\\\n\s*", " ", (WURZEL / ".github/workflows/tests.yml").read_text(encoding="utf-8"))
_jobs45 = re.split(r"(?m)^  (?=[a-z][a-z0-9_-]*:\s*$)", _ty45.split("\njobs:\n", 1)[1])
_job45 = {j.split(":", 1)[0]: j for j in _jobs45 if j.strip()}
check(set(_job45) == {"tests", "ruff", "neueste"},
      f"tests.yml: Jobs {sorted(_job45)} statt tests, ruff, neueste")
_t45 = _job45.get("tests", "")
for _liste45 in ("linux-torch", "linux-onnx", "pdf"):
    check(re.search(r"--require-hashes[^\n]*sperre/" + _liste45 + r"\.txt", _t45) is not None,
          f"tests.yml, Job tests: sperre/{_liste45}.txt nicht mit --require-hashes")
check(re.search(r"pip install --require-hashes --no-deps --no-index --find-links /tmp/torch\s+"
                r"-r tools/paket/sperre/linux-torch\.txt", _t45) is not None,
      "tests.yml, Job tests: torch nicht ohne Index aus dem geprueften Download")
check(not re.search(r"requirements(-paket|-pdf)?\.txt", _t45),
      "tests.yml, Job tests: installiert noch aus einer offenen Liste")
_schritte45 = re.findall(r"- name: ([^\n]+)", _t45)
check("Fassungen wie im Paket" in _schritte45 and _schritte45[-1] == "Pruefungen"
      and _schritte45.index("Fassungen wie im Paket") == len(_schritte45) - 2,
      f"tests.yml, Job tests: Fassungsabgleich nicht direkt vor den Pruefungen ({_schritte45})")
check(all(f"sperre/{_l}" in _t45 for _l in ("linux-onnx.txt", "linux-torch.txt", "pdf.txt"))
      and "sys.exit(1 if falsch else 0)" in _t45,
      "tests.yml: der Fassungsabgleich liest nicht alle drei Sperrlisten oder haelt nicht an")
_n45 = _job45.get("neueste", "")
check("continue-on-error: true" in _n45, "tests.yml, Job neueste: haelt den Lauf an (continue-on-error fehlt)")
check("if: github.event_name == 'pull_request' || github.ref == 'refs/heads/main'" in _n45,
      "tests.yml, Job neueste: laeuft auch im Release")
check("--require-hashes" not in _n45 and "requirements-onnx-export.txt" in _n45,
      "tests.yml, Job neueste: installiert nicht die neuesten Fassungen")
# Seit 3.0.0 (Scorecard PinnedDependencies): jedes `pip install` in den
# Workflows prueft Pruefsummen. Ausgenommen nur der Job `neueste`, der mit
# Absicht das Neueste holt und nur warnt.
for _wf45 in sorted((WURZEL / ".github/workflows").glob("*.yml")):
    _q45 = re.sub(r"\\\n\s*", " ", _wf45.read_text(encoding="utf-8"))
    if _wf45.name == "tests.yml":
        _q45 = "\n".join(v for k, v in _job45.items() if k != "neueste")
    for _z45 in re.findall(r"\bpip3? install\b[^\n]*", _q45):
        check("--require-hashes" in _z45,
              f"{_wf45.name}: pip install ohne Pruefsumme: {_z45.strip()[:80]}")
if len(failures) == _vor45:
    print("   OK   Job tests aus drei Sperrlisten mit Abgleich, Job neueste warnt nur, nicht im Release")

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

print("\n48. Windows wird im Release mit Certum signiert, das Geheimnis nur im Signier-Job")
# Seit 3.0.0 (S10). Der Bau laeuft ohne Geheimnis; nur `windows-signieren`
# steht in der Umgebung `signatur`. Das Anmeldeskript prueft den Installer
# von SimplySign doppelt und gibt weder Geheimnis noch Code aus.
_vor48 = len(failures)
_pk48 = (WURZEL / ".github/workflows/pakete.yml").read_text(encoding="utf-8")
_jobs48 = re.split(r"(?m)^  (?=[a-z][a-z0-9-]*:\n)", _pk48.split("\njobs:\n", 1)[1])
_job48 = {j.split(":", 1)[0]: j for j in _jobs48 if j.strip()}
_sig48 = _job48.get("windows-signieren", "")
check("environment: signatur" in _sig48 and "needs: windows" in _sig48
      and "if: inputs.signieren" in _sig48,
      "pakete.yml: kein Job windows-signieren in der Umgebung signatur nach dem Bau")
check(all("secrets.CERTUM" not in j for n, j in _job48.items() if n != "windows-signieren"),
      "pakete.yml: ein CERTUM-Geheimnis ausserhalb von windows-signieren")
check("--signieren" in _sig48 and "certum_anmelden.ps1" in _sig48,
      "pakete.yml: windows-signieren meldet nicht an oder signiert nicht")
_rel48 = (WURZEL / ".github/workflows/release.yml").read_text(encoding="utf-8")
# Ob der Release-Lauf signiert, sagt Kapitel 12; release.yml folgt ihm
# (3.0.0 ging unsigniert hinaus, weil die Anmeldung bei Certum scheiterte).
_k12_48 = (WURZEL / "specs/12_pakete_release.md").read_text(encoding="utf-8")
_soll48 = "true" if re.search(r"seit \d+\.\d+\.\d+ signiert", _k12_48) else "false"
_ist48 = (_yaml37.safe_load(_rel48)["jobs"]["pakete"].get("with") or {}).get("signieren")
check(str(_ist48).lower() == _soll48,
      f"release.yml signieren: {_ist48}, Kapitel 12 sagt {_soll48}")
_ps48 = (WURZEL / "tools/paket/certum_anmelden.ps1").read_text(encoding="utf-8")
check("Get-FileHash" in _ps48 and "Get-AuthenticodeSignature" in _ps48
      and re.search(r"\$Summe = '[0-9A-F]{64}'", _ps48) is not None,
      "certum_anmelden.ps1: Installer ohne Pruefsumme oder Signaturpruefung")
check(not re.search(r"Write-(Host|Output)[^\n]*\$(Otpauth|Email|schluessel|teile\['secret'\])", _ps48)
      and not re.search(r"Write-(Host|Output)[^\n]*\(Code ", _ps48),
      "certum_anmelden.ps1: Geheimnis oder Code in der Ausgabe")
# G7 (12.12.2026): Inno Setup nur in fester Fassung, nirgends ungepinnt.
check(not re.search(r"choco install innosetup(?![^\n]*--version)", _pk48 + _rel48),
      "Workflow: Inno Setup ohne feste Fassung")
check(all("inno_setup.ps1" in _job48.get(n, "") for n in ("windows", "windows-signieren")),
      "pakete.yml: ein Windows-Job holt Inno Setup nicht ueber inno_setup.ps1")
_in48 = (WURZEL / "tools/paket/inno_setup.ps1").read_text(encoding="utf-8")
check(re.search(r"\$Fassung = '\d+\.\d+\.\d+'", _in48) is not None
      and "--version=$Fassung" in _in48 and "Get-AuthenticodeSignature" in _in48
      and "throw \"Inno Setup: Fassung" in _in48,
      "inno_setup.ps1: ohne feste Fassung, Fassungspruefung oder Signaturpruefung")
# Gegenpruefung Gemini 20.12.2026 (G14): auch WER signiert, und vor der Ausgabe.
_sg48 = re.search(r"Subject -notmatch '([^']+)'\) \{\s*throw", _in48)
check(_sg48 is not None
      and re.search(_sg48.group(1), "CN=Pyrsys B.V., O=Pyrsys B.V., S=Noord-Holland, C=NL")
      and not re.search(_sg48.group(1), "CN=Boese, O=Pyrsys BXVX, C=DE")
      and _in48.index("Subject -notmatch") < _in48.index("Write-Output \"Inno Setup $ist"),
      "inno_setup.ps1: Aussteller von ISCC.exe nicht geprueft")
_wb48 = (WURZEL / "tools/paket/windows_bauen.py").read_text(encoding="utf-8")
check('"/tr", ZEITSTEMPEL' in _wb48 and '"verify", "/pa", "/tw"' in _wb48,
      "windows_bauen.py: Signatur ohne Zeitstempel oder ohne Nachpruefung")
_iss48 = (WURZEL / "tools/paket/maschera.iss").read_text(encoding="utf-8")
check("SignTool=maschera" in _iss48 and "SignedUninstaller=yes" in _iss48,
      "maschera.iss: Installer oder Deinstallierer unsigniert")
if len(failures) == _vor48:
    print("   OK   Signier-Job nach dem Bau, Geheimnis nur dort, Installer doppelt geprueft, Zeitstempel")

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
             "macos.txt", "macos-intel.txt"):
    _p49 = _sperre44(_n49)
    _ab49 = {k: (v, _geprueft49[k]) for k, v in _p49.items()
             if k in _geprueft49 and _geprueft49[k] != v}
    check(not _ab49, f"sperre/{_n49}: anders als geprueft (Paket, Fassung, geprueft): {_ab49}")
_sf49 = (WURZEL / "tools/paket/sperren.fish").read_text(encoding="utf-8")
check("set -l GEPRUEFT -c $ZIEL/linux-onnx.txt" in _sf49
      and _sf49.index("sperre linux-onnx.txt") < _sf49.index("sperre linux-paket.txt"),
      "sperren.fish: die ausgelieferten Listen sind nicht gegen die gepruefte gesperrt")
if len(failures) == _vor49:
    print("   OK   fuenf ausgelieferte Sperrlisten mit den Fassungen der Pruefungen")

print("\n50. Was release.yml nach dem Bau liest, raeumt der Bau nicht weg")
# Probelauf 3.0.0 (20.12.2026): seit v737 loeschte appimage_bauen.fish
# `dist/AppDir`, und glibc-Pruefung und SBOM in release.yml fanden nichts.
# Lokal lief das nie, auf GitHub erst beim naechsten Release. Dazu: die
# Fassung von Inno Setup kommt nicht allein aus ProductVersion (dort 0.0.0.0).
_vor50 = len(failures)
_rel50 = (WURZEL / ".github/workflows/release.yml").read_text(encoding="utf-8")
_bau50 = (WURZEL / "tools/paket/appimage_bauen.fish").read_text(encoding="utf-8")
if "dist/AppDir" in _rel50:
    _schritt50 = _yaml37.safe_load(_rel50)["jobs"]["appimage"]["steps"]
    _env50 = next((st.get("env", {}) for st in _schritt50
                   if "appimage_bauen.fish" in st.get("run", "")), {})
    check("MASCHERA_APPDIR_BEHALTEN" in _env50,
          "release.yml liest dist/AppDir, baut aber ohne MASCHERA_APPDIR_BEHALTEN")
    check(re.search(r"case AppDir\s+set -q MASCHERA_APPDIR_BEHALTEN; and continue", _bau50),
          "appimage_bauen.fish raeumt AppDir auch mit MASCHERA_APPDIR_BEHALTEN weg")
check("FileVersion" in _in48 and "DisplayVersion" in _in48 and ".StartsWith(" not in _in48,
      "inno_setup.ps1: Fassung nur aus ProductVersion oder nur am Anfang verglichen")
# Der Installer nimmt das Modell dort, wo windows_bauen.py es ablegt
# (Probelauf 3.0.0: maschera.iss suchte noch unter runs\, «No files found»).
_wbz50 = re.search(r'maschera/(\w+)/\{MODELL\}', _wb48)
_iss50 = re.findall(r'_internal\\maschera\\(\w+)\\\*', _iss48)
check(_wbz50 is not None and _iss50 and set(_iss50) == {_wbz50.group(1)},
      f"maschera.iss sucht das Modell unter {_iss50}, windows_bauen.py legt es unter "
      f"{_wbz50.group(1) if _wbz50 else '?'} ab")
# Der Signier-Job laeuft in pakete.yml, aufgerufen aus release.yml: ohne
# `secrets: inherit` sind die Geheimnisse der Umgebung dort leer.
_pak50 = _yaml37.safe_load(_rel50)["jobs"]["pakete"]
check(_pak50.get("with", {}).get("signieren") is not True
      or _pak50.get("secrets") == "inherit",
      "release.yml ruft pakete.yml mit signieren, aber ohne secrets: inherit")
# Was maschera.iss aus dist/windows-bau liest, muss der Signier-Job mitbekommen:
# er schnuert den Installer neu, ohne den Bau (Probelauf 20.12.2026: die
# Drittlizenzen fehlten, ISCC brach ab).
_iss50 = (WURZEL / "tools/paket/maschera.iss").read_text(encoding="utf-8")
_pak50 = (WURZEL / ".github/workflows/pakete.yml").read_text(encoding="utf-8")
_hoch50 = re.search(r"name: MASCHERA-Windows-ordner\n\s+path: \|\n((?:\s+dist/\S+\n)+)", _pak50)
_pfade50 = set(re.findall(r"dist/windows-bau/(\S+)", _hoch50.group(1))) if _hoch50 else set()
_iss_bau50 = set(re.findall(r'Source: "\.\.\\\.\.\\dist\\windows-bau\\([^"]+)"', _iss50))
check(_hoch50 is not None and "dist/MASCHERA" in _pfade50
      and {x.replace("\\", "/") for x in _iss_bau50} <= _pfade50,
      f"Signier-Job bekommt nicht alles, was maschera.iss liest: {_iss_bau50} gegen {_pfade50}")
check(re.search(r"name: MASCHERA-Windows-ordner\n\s+path: dist/windows-bau\n", _pak50) is not None,
      "Signier-Job laedt den Ordner nicht nach dist/windows-bau")
# Die TOTP-Rechnung (20.12.2026): in PowerShell lieferte sie fuer die Normwerte
# 38197582 statt 46119246, und Certum lehnte jede Anmeldung ab. Seither in
# totp.ps1, vom Anmeldeskript eingebunden und vor dem ersten Code gegen RFC 6238
# geprueft; Python rechnet hier dieselben Normwerte nach, damit die Tabelle stimmt.
_cert50_vorab = (WURZEL / "tools/paket/certum_anmelden.ps1").read_text(encoding="utf-8")
_totp = (WURZEL / "tools/paket/totp.ps1").read_text(encoding="utf-8")
check(". (Join-Path $PSScriptRoot 'totp.ps1')" in _cert50_vorab
      and _cert50_vorab.index("Totp-Selbsttest") < _cert50_vorab.index("Base32-Bytes $teile"),
      "certum_anmelden.ps1: TOTP nicht aus totp.ps1 oder ohne Selbsttest vor dem ersten Code")
check("function Base32-Bytes" not in _cert50_vorab and "-shl" not in _totp,
      "TOTP-Rechnung doppelt oder wieder mit -shl (Typregeln von PowerShell)")
import base64 as _b64t, hmac as _hmt, struct as _stt
for _v, _sec, _a, _b in re.findall(r"'(SHA\d+)'\s*= @\('([A-Z2-7]+)', '(\d{8})', '(\d{8})'\)", _totp):
    _k = _b64t.b32decode(_sec + "=" * (-len(_sec) % 8))
    def _c(z, _k=_k, _v=_v):
        h = _hmt.new(_k, _stt.pack(">Q", z), _v.lower()).digest(); o = h[-1] & 15
        return str((_stt.unpack(">I", h[o:o + 4])[0] & 0x7FFFFFFF) % 10**8).zfill(8)
    check(_c(1) == _a and _c(37037036) == _b, f"totp.ps1: Normwerte {_v} stimmen nicht")
check(len(re.findall(r"'(SHA\d+)'\s*= @\(", _totp)) == 3, "totp.ps1: nicht drei Verfahren im Selbsttest")
# certum_anmelden.ps1 laeuft unter StrictMode: ein Funktionsergebnis, dessen
# .Count gelesen wird, steht in @(...), sonst ist es leer $null.
_cert50 = (WURZEL / "tools/paket/certum_anmelden.ps1").read_text(encoding="utf-8")
check("StrictMode" in _cert50 and re.search(r"=\s*Zertifikat\)", _cert50) is None
      and "@(Zertifikat)" in _cert50,
      "certum_anmelden.ps1: Zertifikat ohne @(...) zugewiesen, .Count scheitert unter StrictMode")
if len(failures) == _vor50:
    print("   OK   AppDir bleibt im Release-Bau; Inno-Fassung genau; Modellpfad im Installer stimmt")

print()
if failures:
    print(f"{len(failures)} Pruefung(en) fehlgeschlagen.")
    raise SystemExit(1)
print("Fenster, Adresse, Port und Berechtigungen in Ordnung.")
