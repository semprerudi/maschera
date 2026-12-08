#!/usr/bin/env python3
"""WSGI-Einstieg fuer den Betrieb hinter einem richtigen Server.

    gunicorn --workers 1 --threads 8 --bind 0.0.0.0:4141 app.wsgi:anwendung

`app/oberflaeche.py` startet den Flask-Entwicklungsserver, und der ist fuer einen
Betrieb im Netz nicht gedacht. Hinter einem Reverse Proxy laeuft
MASCHERA deshalb unter gunicorn.

EIN Arbeiter, nicht mehr. Die Kette traegt eine Sperre um sich selbst —
`Zustand.sperre` —, weil der `Mitschreiber` sich die Vertrauenswerte des
letzten Laufs merkt. Zwei PROZESSE haetten jeder ihre eigene Sperre und
ihr eigenes Modell: doppelter Speicher, und die Sperre schuetzte nicht
mehr, wozu sie da ist. Faeden statt Prozesse.

Die Einstellungen kommen aus der Umgebung, weil gunicorn keine eigenen
Argumente durchreicht. Fehlt `MASCHERA_MODELL`, bricht es ab — ein
Server, der still ohne Modell laeuft, ist eine Leckquelle mit gruener
Anzeige.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path


WURZEL = Path(__file__).resolve().parent.parent
# Als Datei gestartet (`python app/wsgi.py`, die Starter der Pakete) fehlt
# der Projektstamm im Suchpfad; mit `python -m app.wsgi` oder unter
# gunicorn ist er schon da. `app/` ist seit 2.9.0 ein Paket (O8-G8),
# seine Module importieren sich als `from app import …`.
if not __package__:
    sys.path.insert(0, str(WURZEL))
# ⚠️ ZUERST, vor jedem fremden Import: Telemetrie und Netz der Bibliotheken
# aus. Begruendung und Liste in `core/umgebung.py`.
from core import umgebung  # noqa: E402
umgebung.abschotten()

# Bis 2.7 hiess das Modul `app/app.py`, wie der Ordner: `from app import …`
# war zweideutig (Ordner auf dem Suchpfad UND Namensraumpaket) und traf je
# nach Umgebung die falsche Seite. Seit 2.8.0 heisst es `oberflaeche`
# (Gemini Ge2), und die Frage stellt sich nicht mehr.
from app.oberflaeche import baue_mit_oberflaeche  # noqa: E402
from app.serve import VERSION, Zustand, wirt_warnung  # noqa: E402

_modell = os.environ.get("MASCHERA_MODELL")
_onnx = os.environ.get("MASCHERA_ONNX")
_ohne = os.environ.get("MASCHERA_OHNE_MODELL") == "1"

if not (_modell or _onnx or _ohne):
    raise SystemExit(
        "ABBRUCH: keine der Umgebungsvariablen MASCHERA_MODELL, "
        "MASCHERA_ONNX oder MASCHERA_OHNE_MODELL=1 gesetzt.\n"
        "  Ohne Modell leckt jeder Name. Das ist kein Betriebszustand.")

_zustand = Zustand(
    None,                           # MASCHERA_PACK, sonst packs.VORGABE
    _modell, _onnx,
    int(os.environ.get("MASCHERA_MAX_LENGTH", "512")),
    os.environ.get("MASCHERA_REGELN") or None,
)
anwendung = baue_mit_oberflaeche(_zustand)

print(f"MASCHERA {VERSION} unter gunicorn · "
      f"Modell {_zustand.modellname or 'KEINES'}", file=sys.stderr)
if wirt_warnung():
    print(wirt_warnung(), file=sys.stderr)
if _zustand.ohne_modell:
    print("  ⚠ OHNE MODELL: Namen, Daten und Adressen bleiben im Klartext.",
          file=sys.stderr)
