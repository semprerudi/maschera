"""Die Bruecke von pywebview ohne `new Function` (seit 2.7.0).

pywebview baut `window.pywebview.api.*` in `js/api.js` mit
`new Function(params, funcBody)`. Unsere Content-Security-Policy
(`script-src 'self'`, `dienst_waechter.py`) verbietet das zu Recht: es ist
`eval`. Im eigenen Fenster brach `_createApi` deshalb mit einem EvalError
ab, auf allen drei Anzeigeschichten. Die Folgen, still:

- `window.pywebview.api.neustart` fehlte. «Speichern und neu starten» in
  den Einstellungen sagte nur «gilt nach dem Neustart».
- `finish.js` lief nach dem Fehler nicht weiter: kein `QWebChannel` unter
  Qt, kein Ereignis `pywebviewready`.

Statt die Richtlinie um `'unsafe-eval'` zu lockern, ersetzt dieser Eingriff
die eine Stelle durch eine gewoehnliche Funktion mit demselben Verhalten:
dieselbe Kennung, derselbe Rueckruf, dasselbe Versprechen. Die Namen der
Parameter gehen verloren; die Bruecke liest nur `arguments`.

Findet der Eingriff die Stelle nicht (neue pywebview-Fassung), sagt er es
und laesst den Text, wie er ist. Dann fehlt der Neustart wie vorher, mehr
nicht. `tests/test_fenster.py` prueft die Ersetzung gegen die installierte
pywebview-Fassung.
"""
from __future__ import annotations

import re
from typing import Any

STELLE = re.compile(
    r"new\s+Function\(\s*sanitize_params\(params\)\s*,\s*funcBody\s*\)")

ERSATZ = (
    "(function (name) {"
    " return function () {"
    " var __id = (Math.random() + '').substring(2);"
    " var promise = new Promise(function (resolve, reject) {"
    " window.pywebview._checkValue(name, resolve, reject, __id); });"
    " window.pywebview._jsApiCallback(name,"
    " Array.prototype.slice.call(arguments), __id);"
    " return promise; }; })(funcName)")


def ohne_eval(js: str) -> tuple[str, bool]:
    """Ersetzt `new Function(...)` in `api.js`; gibt Text und Erfolg."""
    neu, n = STELLE.subn(lambda _m: ERSATZ, js)
    return neu, n > 0


def einrichten(webview: Any) -> bool:
    """Haengt sich vor `webview.util.load_js_files`.

    Vor `webview.start` aufzurufen. Gibt `True`, wenn der Eingriff sitzt.
    """
    util = getattr(webview, "util", None)
    laden = getattr(util, "load_js_files", None)
    if laden is None:
        print("  ⚠ pywebview ohne util.load_js_files; die Bruecke bleibt, "
              "wie sie ist (Neustart aus dem Fenster fehlt)")
        return False
    if getattr(laden, "_maschera", False):
        return True

    def load_js_files(*a: Any, **k: Any) -> tuple[str, str]:
        js_code, finish = laden(*a, **k)
        neu, ok = ohne_eval(js_code)
        if not ok and "new Function" in js_code:
            print("  ⚠ pywebview baut die Bruecke anders als erwartet; "
                  "Neustart aus dem Fenster fehlt")
        return neu, finish

    # setattr statt Zuweisung: mypy kennt die Attribute nicht (B010).
    setattr(load_js_files, "_maschera", True)  # noqa: B010
    setattr(util, "load_js_files", load_js_files)  # noqa: B010
    return True
