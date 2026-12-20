"""Die Schnittstelle fuer andere Programme: `/v1` (seit 2.10.0, S11).

Englisch und versioniert, damit ein KI-Gateway, ein Skript oder der
MCP-Server (`tools/mcp_maschera.py`) eine feste Form hat, unabhaengig davon,
wie die eigene Oberflaeche ihre Felder nennt. `/api/…` bleibt die
Schnittstelle der Oberflaeche und darf sich aendern; `/v1/…` nicht ohne
neue Nummer.

Gerechnet wird NICHTS hier. Maskieren und Zurueckwandeln gehen durch
dieselben Funktionen wie `/api/anonymisieren` und `/api/zurueckwandeln`
(`maskiere`, `zurueck` in `app/dienst_maskieren.py`), mit allen Pruefungen:
Vorgaben der IT, besonders schuetzenswerte Tags, eigene Regeln, Laufzeit.
Diese Datei uebersetzt nur Felder.

Zugang: im eigenen Fenster nur mit dem Schluessel aus den Einstellungen
(«Schnittstelle fuer andere Programme», vorgabemaessig aus), als
`Authorization: Bearer msk_…`. Ohne Fenster (Server, `--im-browser`) gilt
dasselbe wie fuer `/api/`: dort entscheidet der Anmelde-Proxy. Die Wache
steht in `app/dienst_waechter.py`.

Nichts wird geschrieben, auch hier nicht: das Woerterbuch geht mit der
Antwort zum Aufrufer und kommt mit `/v1/unmask` zurueck.
"""
from __future__ import annotations

import json
from collections.abc import Callable
from typing import TYPE_CHECKING, Any, cast

from flask import Flask, jsonify, request

from app.antwortformen import MaskierAntwort, ZurueckAntwort
from app.dienst_antworten import json_objekt

if TYPE_CHECKING:
    from flask import Response
    from flask.typing import ResponseReturnValue
    from app.antwortformen import Hinweis
    from app.serve import Zustand

# Englischer Feldname -> Feld von `/api/anonymisieren`.
FELDER = {
    "keep": "ohne",
    "dictionary": "woerterbuch",
    "rules": "regeln",
    "allow_sensitive": "auch_bspd",
}


def fehlerform_v1(roh: dict[str, Any]) -> dict[str, Any]:
    """Ein Fehlerkoerper der Oberflaechen-Schnittstelle in der Form von
    `/v1`: `{"error": {"code", "message", "details"}}`.

    `code` ist der feste Schluessel, auf den sich ein Programm verlassen
    kann; `message` ist der deutsche Satz der Oberflaeche.
    """
    fehler: dict[str, Any] = {
        "code": roh.get("fehler_schluessel") or "error",
        "message": roh.get("fehler", ""),
        "details": roh.get("fehler_werte") or {},
    }
    if roh.get("hinweise"):
        fehler["notes"] = [_hinweis(h) for h in roh["hinweise"]]
    return {"error": fehler}


def _hinweis(h: Hinweis) -> dict[str, Any]:
    return {"code": h["schluessel"], "message": h["text"],
            "details": h["werte"]}


def _stellen(a: MaskierAntwort) -> list[dict[str, Any]]:
    return [{
        "type": s["tag"],
        "start": s["start"],
        "end": s["end"],
        "text": a["original"][s["start"]:s["end"]],
        "placeholder": s["platzhalter"],
        "kept": s["klartext"],
        "source": s["quelle"],
        "score": s["vertrauen"],
        "sensitive": s["bspd"],
    } for s in a["spans"]]


def registriere(app: Flask, z: Zustand,
                maskiere: Callable[[Any, str, list[Hinweis]],
                                   MaskierAntwort | ResponseReturnValue],
                datei_lesen: Callable[[list[Hinweis]],
                                      tuple[str | None, ResponseReturnValue | None]],
                zurueck: Callable[[Any, Any],
                                  ZurueckAntwort | ResponseReturnValue]) -> None:

    @app.after_request
    def v1_fehler(antwort: Response) -> Response:
        """Jede Fehlerantwort unter `/v1/` in der Form von `/v1`, auch die der
        Wachen (Wirt, fremde Seite, Benutzer, Schluessel, Dateigroesse). Eine
        Stelle statt einer Umformung je Endpunkt, die beim naechsten Waechter
        wieder fehlte."""
        if not request.path.startswith("/v1/") or antwort.status_code < 400:
            return antwort
        roh = antwort.get_json(silent=True)
        if isinstance(roh, dict) and "fehler" in roh:
            antwort.set_data(json.dumps(fehlerform_v1(roh), ensure_ascii=False))
        return antwort

    def _maskieren() -> MaskierAntwort | ResponseReturnValue:
        """Text aus JSON oder Datei (`multipart`, Feld beliebig), dann der
        gemeinsame Weg."""
        hinweise: list[Hinweis] = []
        daten: dict[str, Any]
        if request.files:
            text, fehlschlag = datei_lesen(hinweise)
            if fehlschlag is not None:
                return fehlschlag
            roh: dict[str, Any] = dict(request.form)
            # Im Formular kommt `keep` als Text; JSON als Liste ist auch recht.
            if isinstance(roh.get("keep"), str) and roh["keep"].lstrip().startswith("["):
                try:
                    roh["keep"] = json.loads(roh["keep"])
                except ValueError:
                    pass
        else:
            roh = json_objekt()
            text = roh.get("text")
            if not isinstance(text, str):
                return _feld_fehlt("text")
        daten = {FELDER[k]: v for k, v in roh.items() if k in FELDER}
        ergebnis = maskiere(daten, text or "", hinweise)
        if not isinstance(ergebnis, dict):
            return ergebnis
        return ergebnis

    @app.post("/v1/mask")
    def v1_maskieren() -> ResponseReturnValue:
        roh = _maskieren()
        if not isinstance(roh, dict):
            return roh
        # `ResponseReturnValue` umfasst selbst `dict`; die Pruefung oben
        # trennt Fehlerantwort (Tupel) und Ergebnis, mypy sieht das nicht.
        a = cast(MaskierAntwort, roh)
        k = a["kennzahlen"]
        return jsonify({
            "masked": a["maskiert"],
            "original": a["original"],
            "entities": _stellen(a),
            "mapping": a["woerterbuch"],
            "notes": [_hinweis(h) for h in a["hinweise"]],
            "stats": {
                "characters": k["zeichen"],
                "masked_characters": k["maskiert"],
                "entities": k["fundstellen"],
                "mapping_entries": k["woerterbucheintraege"],
                "duration_ms": k["dauer_ms"],
            },
        })

    @app.post("/v1/analyze")
    def v1_finden() -> ResponseReturnValue:
        """Nur die Fundstellen, ohne maskierten Text und ohne Woerterbuch.
        Fuer ein Programm, das selbst ersetzen will."""
        roh = _maskieren()
        if not isinstance(roh, dict):
            return roh
        # `ResponseReturnValue` umfasst selbst `dict`; die Pruefung oben
        # trennt Fehlerantwort (Tupel) und Ergebnis, mypy sieht das nicht.
        a = cast(MaskierAntwort, roh)
        return jsonify({
            "text": a["original"],
            "entities": _stellen(a),
            "notes": [_hinweis(h) for h in a["hinweise"]],
        })

    @app.post("/v1/unmask")
    def v1_zurueck() -> ResponseReturnValue:
        daten = json_objekt()
        e = zurueck(daten.get("text"), daten.get("mapping"))
        if not isinstance(e, dict):
            return e
        return jsonify({
            "text": e["text"],
            "replaced": e["ersetzt"],
            "not_found": e["nicht_gefunden"],
            "notes": [_hinweis(h) for h in e["hinweise"]],
        })

    @app.get("/v1/status")
    def v1_zustand() -> ResponseReturnValue:
        from app.serve import VERSION
        return jsonify({
            "service": "maschera",
            "version": VERSION,
            "api": 1,
            "model": not z.ohne_modell,
            "entity_types": sorted(t.tag for t in z.pack.get_tags()),
        })

    @app.get("/v1/openapi.json")
    def v1_beschreibung() -> ResponseReturnValue:
        from app.serve import VERSION
        from app.v1_openapi import beschreibung
        return jsonify(beschreibung(VERSION,
                                    sorted(t.tag for t in z.pack.get_tags())))


def _feld_fehlt(feld: str) -> ResponseReturnValue:
    from app.dienst_antworten import fehler
    return fehler(f"Feld `{feld}` fehlt oder ist kein Text.",
                  schluessel="feld_text")
