"""Einen Einstieg wirklich starten und wieder beenden (seit 2.7.0, G17).

Fuer Pruefungen, die frueher den Quelltext nach `prozess.benenne()` oder
`print(wirt_warnung()` durchsuchten. Hier zaehlt, was der Prozess TUT: er
wird mit `--ohne-modell` auf einem freien Port gestartet, in einem leeren
Konfigurationsordner (nichts vom Anwender wird gelesen), bis seine Adresse
in der Ausgabe steht. Zurueck kommen Ausgabe und Kernname aus `/proc`.
"""
from __future__ import annotations

import os
import signal
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent


def _freier_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def starte(einstieg: str, env: dict | None = None,
           frist: float = 90.0) -> tuple[str, str | None]:
    """(Ausgabe bis zur Adresszeile, Kernname oder None ohne /proc)."""
    with tempfile.TemporaryDirectory() as konf:
        umgebung = {k: v for k, v in os.environ.items()
                    if not k.startswith("MASCHERA_")}
        umgebung.update({"XDG_CONFIG_HOME": konf, "PYTHONUNBUFFERED": "1",
                         "CUDA_VISIBLE_DEVICES": ""})
        umgebung.update(env or {})
        p = subprocess.Popen(
            [sys.executable, str(WURZEL / einstieg), "--ohne-modell",
             "--port", str(_freier_port())],
            cwd=WURZEL, env=umgebung, stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT, text=True)
        zeilen: list[str] = []
        name = None
        try:
            ende = time.time() + frist
            while time.time() < ende:
                z = p.stdout.readline()
                if not z:
                    break
                zeilen.append(z)
                if "http://" in z:
                    comm = Path(f"/proc/{p.pid}/comm")
                    name = comm.read_text().strip() if comm.exists() else None
                    break
        finally:
            # SIGINT wie Ctrl+C: Python endet geordnet, und coverage schreibt
            # seine Daten noch (bei SIGTERM nicht, dann stuende 0 %).
            p.send_signal(signal.SIGINT)
            try:
                p.wait(timeout=10)
            except subprocess.TimeoutExpired:
                p.kill()
                p.wait(timeout=10)
        return "".join(zeilen), name
