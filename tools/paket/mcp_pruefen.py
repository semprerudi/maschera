#!/usr/bin/env python3
"""Spricht das eingefrorene Paket MCP ueber Ein- und Ausgabe? (seit 2.10.0)

    python tools/paket/mcp_pruefen.py <programm>

Startet `<programm> --mcp`, schickt `initialize` und `tools/list` und
erwartet die drei Werkzeuge `mask_file`, `mask_text` und `unmask_to_file`.
Ein Server muss dafuer nicht laufen: der Handschlag fragt ihn nicht.

Gedacht fuer Windows und macOS, wo PyInstaller ein Fensterprogramm baut
(`--windowed`). Ob ein solches Programm die Pipes eines Clients wie Claude
Desktop bekommt, laesst sich auf Linux nicht messen; der Workflow
`pakete.yml` misst es nach dem Bau. Rueckgabe 0 = die Antworten kamen.
"""
from __future__ import annotations

import json
import subprocess
import sys

ERWARTET = {"mask_file", "mask_text", "unmask_to_file"}


def pruefe(programm: str, wartezeit: float = 60.0) -> list[str]:
    """Leere Liste = MCP antwortet ueber stdout. Sonst, was fehlt."""
    anfragen = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize",
         "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                    "clientInfo": {"name": "mcp_pruefen", "version": "1"}}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
    ]
    eingabe = "".join(json.dumps(a) + "\n" for a in anfragen)
    try:
        lauf = subprocess.run([programm, "--mcp"], input=eingabe, text=True,
                              capture_output=True, timeout=wartezeit,
                              encoding="utf-8")
    except subprocess.TimeoutExpired:
        return [f"keine Antwort in {wartezeit:.0f} s"]
    antworten = {}
    for zeile in lauf.stdout.splitlines():
        try:
            n = json.loads(zeile)
        except ValueError:
            return [f"Zeile ist kein JSON: {zeile[:80]}"]
        antworten[n.get("id")] = n
    fehler = []
    if "result" not in antworten.get(1, {}):
        fehler.append("keine Antwort auf initialize")
    werkzeuge = {w.get("name") for w in
                 antworten.get(2, {}).get("result", {}).get("tools", [])}
    if werkzeuge != ERWARTET:
        fehler.append(f"Werkzeuge {sorted(werkzeuge)} statt {sorted(ERWARTET)}")
    if fehler and lauf.stderr:
        fehler.append("stderr: " + lauf.stderr.strip()[-300:])
    return fehler


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    fehler = pruefe(sys.argv[1])
    for f in fehler:
        print(f"   FEHL  {f}")
    if not fehler:
        print("   OK    MCP antwortet ueber stdout: " + ", ".join(sorted(ERWARTET)))
    return 1 if fehler else 0


if __name__ == "__main__":
    sys.exit(main())
