"""Die Bruecke im eigenen Fenster gegen das installierte pywebview.

    python3 tests/test_bruecke.py

Eigene Datei, weil nur sie pywebview braucht: fehlt es, meldet nur sie
«uebersprungen». Die Punktnummern sind die aus `test_fenster.py`, woraus diese Datei seit 3.1.0
herausgeloest ist (Gegenpruefung G20).
"""
import os
import re
import sys
import tempfile
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent

# VOR jedem Import aus `core`: nie die Einstellungen des Anwenders.
_temp = tempfile.TemporaryDirectory()
os.environ["XDG_CONFIG_HOME"] = _temp.name

sys.path.insert(0, str(WURZEL))
sys.path.insert(0, str(WURZEL / "tools"))

failures: list[str] = []


def check(ok: bool, msg: str) -> None:
    if not ok:
        failures.append(msg)
        print(f"   FEHL {msg}")


print("39. Bruecke im eigenen Fenster ohne new Function (CSP script-src 'self')")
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

print()
if failures:
    print(f"{len(failures)} Pruefung(en) fehlgeschlagen.")
    raise SystemExit(1)
print("Bruecke in Ordnung.")
