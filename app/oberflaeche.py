#!/usr/bin/env python3
"""Die Oberflaeche von MASCHERA.

    python3 app/oberflaeche.py --ohne-modell
    python3 app/oberflaeche.py --model runs/ch-v71f

**Kein zweiter Server.** `app.py` baut dieselbe Anwendung wie `serve.py`
und haengt die Auslieferung der Oberflaeche daran. Ein Codepfad, eine
Sperre, ein Laeufer — ein eigener Server mit eigener Kette waere eine
zweite Wahrheit darueber, was maskiert wird.

`serve.py` bleibt fuer sich lauffaehig: Serverbetrieb ohne Oberflaeche, und
`tests/test_api.py` prueft den nackten Kern.

## Was hier NICHT hineinkommt

**Nichts wird von aussen nachgeladen.** Kein Framework von einem CDN,
keine Schriften von Google. Ein Werkzeug, das damit wirbt, dass der Text
das Geraet nicht verlaesst, darf beim Oeffnen keine Verbindung nach aussen
aufbauen — schon der Abruf verraet einer fremden Stelle, dass und wann
jemand MASCHERA benutzt. `tests/test_app.py` prueft das an jeder
ausgelieferten Datei.

**Keine Erkennung im Browser.** Browserseitige Regexe als Rueckfall waeren
genau der Fall, vor dem `docs/API_OBERFLAECHE.md` bei `ohne_modell`
warnt: eine Maskierung mit gruener Anzeige, die keine ist.
"""
from __future__ import annotations

import sys
from pathlib import Path


WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))
# ⚠️ ZUERST, vor jedem fremden Import: Telemetrie und Netz der Bibliotheken
# aus. Begruendung und Liste in `core/umgebung.py`.
from core import umgebung  # noqa: E402
umgebung.abschotten()
sys.path.insert(0, str(WURZEL / "app"))

from flask import Flask, jsonify, redirect, request, send_from_directory  # noqa: E402

from core import einstellungen  # noqa: E402
from dienst_waechter import SITZUNG_COOKIE  # noqa: E402
from serve import Zustand, baue  # noqa: E402
from typing import TYPE_CHECKING  # noqa: E402

if TYPE_CHECKING:
    from flask.typing import ResponseReturnValue

OBERFLAECHE = Path(__file__).resolve().parent / "static"


def baue_mit_oberflaeche(z: Zustand, statisch: Path | None = None,
                         sitzung: str | None = None) -> Flask:
    """Den Kern aus `serve.py`, dazu die Auslieferung der Oberflaeche.

    `sitzung`: der Schluessel des Fensters (seit 2.8.0). Mit ihm braucht jede
    Anfrage an `/api/` das Cookie, das `/?sitzung=<schluessel>` einmal setzt;
    siehe `nur_mit_sitzung()` in `dienst_waechter.py`.
    """
    app = baue(z)
    app.config["SITZUNG"] = sitzung
    ordner = Path(statisch or OBERFLAECHE)

    @app.get("/")
    def wurzel() -> ResponseReturnValue:
        """Die Oberflaeche — mit dem gewaehlten Thema schon im `<html>`.

        Nicht einfach `send_from_directory`: die Farbwahl steht auf der Platte,
        und das Skript erfaehrt sie erst, wenn `GET /api/einstellungen` zurueck
        ist. Bis dahin stuende die Seite in der Systemfarbe, und wer «dunkel»
        gewaehlt hat, saehe den Startbildschirm hell aufblitzen.

        Kein zweiter Speicherort dafuer: `localStorage` waere eine Kopie der
        Einstellung, die niemand nachfuehrt. Die Datei bleibt die einzige
        Quelle; sie wird hier nur frueher gelesen.

        Ist das Thema «automatisch», wird nichts gesetzt — nur ohne Attribut
        greift `prefers-color-scheme` im Blatt.
        """
        # Der Schluessel kommt EINMAL in der Adresse und wird sofort zum
        # Cookie: HttpOnly (kein Skript liest ihn), SameSite=Strict (keine
        # fremde Seite schickt ihn mit). Die Umleitung nimmt ihn aus der
        # Adresszeile und dem Verlauf.
        soll = app.config.get("SITZUNG")
        angeboten = request.args.get("sitzung")
        if soll and angeboten is not None:
            import hmac
            weiter = redirect("/", code=303)
            if hmac.compare_digest(angeboten.encode(), soll.encode()):
                weiter.set_cookie(SITZUNG_COOKIE, soll, httponly=True,
                                  samesite="Strict", path="/")
            return weiter
        roh = (ordner / "index.html").read_text(encoding="utf-8")
        try:
            thema = einstellungen.lade().get("thema", "automatisch")
        except Exception:  # noqa: BLE001, die Wurzelseite kommt auch ohne lesbare Einstellungen
            thema = "automatisch"
        if thema in ("hell", "dunkel"):
            roh = roh.replace("<html lang=", f'<html data-thema="{thema}" lang=', 1)
        return app.response_class(roh, mimetype="text/html")

    @app.get("/<path:datei>")
    def statische_datei(datei: str) -> ResponseReturnValue:
        # `/api/…` gehoert NICHT hierher, auch nicht als 404. Diese Route nimmt
        # jeden Pfad an und ist auf GET beschraenkt; `POST /api/senden` passte damit
        # auf die Regel, aber nicht auf die Methode, und Flask antwortete mit 405
        # statt 404. 405 hiesse «es gibt ihn, nur nicht so» — den Endpunkt gibt es
        # aber nicht.
        if datei == "api" or datei.startswith("api/"):
            return jsonify({"fehler": f"Kein Endpunkt: /{datei}"}), 404
        # `send_from_directory` weist Pfade ausserhalb des Ordners ab —
        # `../../etc/passwd` kommt hier nicht durch. Selbst zusammensetzen
        # waere die haeufigste Art, genau das kaputtzumachen.
        return send_from_directory(ordner, datei)

    # Damit auch POST, PUT und DELETE auf unbekannte `/api/`-Pfade 404 geben
    # und nicht 405. Ohne diese Regel haengt die Antwort davon ab, ob die
    # Oberflaeche mitlaeuft — derselbe Aufruf, zwei Ergebnisse.
    @app.route("/api/<path:rest>",
               methods=["POST", "PUT", "DELETE", "PATCH"])
    def unbekannter_endpunkt(rest: str) -> ResponseReturnValue:
        return jsonify({"fehler": f"Kein Endpunkt: /api/{rest}"}), 404

    return app


def main() -> int:
    # Ablauf, Argumente und Warnungen in `dienst_start.py`, gemeinsam mit
    # `app/serve.py` (seit 2.7.0).
    import dienst_start
    return dienst_start.starten(
        "MASCHERA: Kern und Oberflaeche.", baue_mit_oberflaeche, "/",
        vorpruefung=lambda: None if (OBERFLAECHE / "index.html").is_file()
                   else f"Keine Oberflaeche unter {OBERFLAECHE}")


if __name__ == "__main__":
    raise SystemExit(main())
