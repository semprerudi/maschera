"""Den Dienst fuer die Browserpruefungen starten (`test_browser.py`,
`test_groessen.py`): `--ohne-modell`, leerer Konfigurationsordner, freier Port."""
from __future__ import annotations

import os
import shutil
import socket
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

WURZEL = Path(__file__).resolve().parent.parent


# Die Oberflaeche besteht aus Modulen; von aussen kommt man an ihre Namen nicht
# heran. Fuer die Pruefung liegt hier alles, was ein Teil hergibt, am Fenster:
# dasselbe Modul, kein zweiter Lauf. Erst alle holen, dann alle hinlegen: wer
# auf `z` wartet, findet auch den Rest.
_NAMEN = """document.addEventListener("DOMContentLoaded", async () => {
  const teile = await Promise.all(
    [...document.querySelectorAll('script[type="module"]')].map((s) => import(s.src)));
  for (const m of teile) {
    for (const n of Object.keys(m)) {
      Object.defineProperty(window, n, { get: () => m[n], configurable: true });
    }
  }
});"""


def mit_namen(ziel: Any) -> Any:
    """Eine neue Seite oder ein neuer Kontext, vor dem ersten `goto`."""
    ziel.add_init_script(_NAMEN)
    return ziel


def chromium(pw: Any) -> Any:
    """Der Browser von Playwright, sonst das Chromium des Systems."""
    try:
        return pw.chromium.launch()
    except Exception:
        if ort := shutil.which("chromium") or shutil.which("google-chrome"):
            return pw.chromium.launch(executable_path=ort)
        raise


def _freier_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def dienst_starten(konf: str) -> tuple[subprocess.Popen, str]:
    port = _freier_port()
    env = {k: v for k, v in os.environ.items() if not k.startswith("MASCHERA_")}
    env.update({"XDG_CONFIG_HOME": konf, "PYTHONUNBUFFERED": "1",
                "CUDA_VISIBLE_DEVICES": ""})
    p = subprocess.Popen([sys.executable, str(WURZEL / "app/oberflaeche.py"),
                          "--ohne-modell", "--port", str(port)],
                         cwd=WURZEL, env=env, stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, text=True)
    ende = time.time() + 90
    while time.time() < ende:
        z = p.stdout.readline()
        if not z:
            break
        if "http://" in z:
            return p, f"http://127.0.0.1:{port}/"
    p.kill()
    raise SystemExit(f"Dienst kam nicht hoch:\n{p.stdout.read()[-800:]}")
