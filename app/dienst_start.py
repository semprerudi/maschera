"""Der Start von der Kommandozeile, fuer `app/oberflaeche.py` und `app/serve.py`.

Bis 2.7.0 stand derselbe Ablauf zweimal da, Zeile fuer Zeile: dieselben
Argumente, dieselbe Pflicht zu einem Modell, dieselben Warnungen fuer einen
Dienst, der nicht nur lokal erreichbar ist. Zwei Verwalter fuer eine Sache;
eine Warnung, die nur in einer Kopie nachgetragen wird, fehlt in der
anderen. Die beiden Einstiege unterscheiden sich nur darin, was sie bauen
(mit oder ohne Oberflaeche) und welche Adresse sie am Ende nennen.
"""
from __future__ import annotations

from typing import Any

import argparse
import os
from collections.abc import Callable


def starten(beschreibung: str, baue_app: Callable[..., Any], pfad: str,
            vorpruefung: Callable[[], str | None] | None = None) -> int:
    """Argumente lesen, Zustand bauen, ankuendigen, Flask starten.

    `pfad` haengt an der Adresse, die am Ende steht (`/` oder `/api/zustand`).
    `vorpruefung` gibt einen Grund zurueck, wenn der Start keinen Sinn hat.
    """
    # So frueh wie moeglich: wer den Prozess sucht, sucht ihn meist, weil
    # etwas haengt — dann ist er womoeglich noch gar nicht fertig gestartet.
    from core import einstellungen, prozess
    prozess.benenne()

    ap = argparse.ArgumentParser(description=beschreibung)
    ap.add_argument("--model", default=None, help="Trainingsordner")
    ap.add_argument("--onnx", default=None,
                    help="Release-Ordner mit model.onnx")
    ap.add_argument("--ohne-modell", action="store_true",
                    help="nur Stufe 1 und 2, Namen bleiben im Klartext")
    ap.add_argument("--pack", default=None,
                    help="Pack, sonst MASCHERA_PACK, sonst packs.VORGABE")
    ap.add_argument("--max-length", type=int, default=512)
    ap.add_argument("--regeln", default=None,
                    help="eigene Regeln, Vorgabe ~/.config/maschera/regeln.yaml")
    ap.add_argument("--host", default="127.0.0.1")
    # ⚠️ Aus `core.einstellungen`, nicht als Zahl hier. Siehe dort.
    ap.add_argument("--port", type=int, default=einstellungen.VORGABE_PORT)
    args = ap.parse_args()
    from packs import aktiv
    args.pack = args.pack or aktiv()

    if not (args.model or args.onnx or args.ohne_modell):
        ap.error("Entweder --model, --onnx oder --ohne-modell angeben.")
    if vorpruefung is not None:
        grund = vorpruefung()
        if grund:
            ap.error(grund)

    from app.serve import VERSION, Zustand, wirt_warnung
    z = Zustand(args.pack, args.model, args.onnx, args.max_length, args.regeln)
    app = baue_app(z)

    print(f"MASCHERA {VERSION} · Pack {args.pack} · "
          f"Labelvertrag {z.pack.get_label_hash()[:8]}")
    if z.ohne_modell:
        print("  ⚠ OHNE MODELL: Namen, Daten und Adressen bleiben im "
              "Klartext.")
    else:
        print(f"  Modell {z.modellname}")
    if args.host != "127.0.0.1":
        print(f"  ⚠ Erreichbar auf {args.host}, nicht nur lokal. Ein "
              f"Werkzeug, das Personendaten\n"
              f"    verarbeitet, gehoert hinter eine Anmeldung.")
        # Und der NAME gehoert dazu. Die Wirtspruefung laesst nur die Namen der
        # eigenen Maschine durch; wer unter einem anderen Namen ankommt, bekommt
        # 403. Das muss beim Start dastehen und nicht erst im Zugriffsprotokoll.
        if not (os.environ.get("MASCHERA_WIRT") or "").strip():
            print("    ⚠ MASCHERA_WIRT ist nicht gesetzt. Unter einem "
                  "anderen Namen als\n"
                  "      127.0.0.1 antwortet der Dienst mit 403.")
    if wirt_warnung():
        print(wirt_warnung())
    print(f"  http://{args.host}:{args.port}{pfad}", flush=True)

    # `threaded=True`, damit `/api/zustand` waehrend eines Laufs antwortet.
    # Die Kette selbst ist durch `z.sperre` serialisiert.
    app.run(host=args.host, port=args.port, threaded=True, debug=False)
    return 0
