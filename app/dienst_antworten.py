"""Antworten des Dienstes: Fehler, Absagen, Warnungen, der JSON-Koerper.

Seit 2.7.0 eine eigene Datei, vorher geschachtelt in `serve.baue()`
(Gesamtanalyse 1.12.2026, G3). Eine Stelle fuer alle Endpunkte.
"""
from __future__ import annotations

import sys

from flask import jsonify, request

from core.hinweise import Abgelehnt
from dienst_hilfen import LEERER_BEFUND
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from flask.typing import ResponseReturnValue


def begruendet(e: BaseException, vorsatz: str, *, schluessel: str) -> ResponseReturnValue:
    """Ein Abbruch, dessen Begruendung in die Oberflaeche darf.

    Traegt die Ausnahme einen eigenen Schluessel (`core.hinweise.Abbruch`),
    geht DER an die Oberflaeche, samt Werten — der Satz dazu steht in vier
    Sprachen in `app/static/js/texte.js`. Sonst der allgemeine `schluessel` OHNE den
    Text der Ausnahme: der stammt aus einer Bibliothek oder vom
    Betriebssystem, ist englisch oder in der Sprache des Systems und traegt
    mitunter einen temporaeren Pfad.

    ⚠️ Bis 1.0.1 blieb dieser Text in `fehler` («fuer die Kommandozeile und
    die API»). Bei der Docker-Fassung im Netz verriet das Serverpfade an
    jeden Aufrufer; CodeQL meldete es (`py/stack-trace-exposure`). Jetzt
    steht er im Protokoll des Servers (Standardfehlerausgabe) und nicht
    mehr in der Antwort. Nur `Abbruch` mit eigenem Schluessel traegt
    seinen Satz weiter — der ist von uns geschrieben.
    """
    eigener = getattr(e, "schluessel", None)
    if eigener:
        return fehler(f"{vorsatz}: {e}", schluessel=eigener,
                      **getattr(e, "werte", {}))
    print(f"{vorsatz}: {type(e).__name__}: {e}", file=sys.stderr,
          flush=True)
    return fehler(vorsatz, schluessel=schluessel)

def fehler(nachricht: str, code: int = 400,
           hinweise: list[dict] | None = None,
           schluessel: str | None = None, **werte: Any) -> ResponseReturnValue:
    """Fehlerantwort. `hinweise` traegt mit, was der Leser gemeldet hat.

    Ein gescanntes PDF ohne Textebene ergaebe sonst nur «Der Text ist leer.»
    — und wer die kurze Fassung liest, haelt die Datei fuer kaputt. Richtig
    ist: die Datei ist in Ordnung, MASCHERA sieht nur nichts davon, und ein
    leerer Befund heisst NICHT, dass keine Personendaten drin sind.

    `fehler` bleibt der deutsche Satz; daneben stehen `fehler_schluessel` und
    `fehler_werte` fuer den, der uebersetzen kann.
    """
    koerper: dict[str, object] = {"fehler": nachricht}
    if schluessel:
        koerper["fehler_schluessel"] = schluessel
        koerper["fehler_werte"] = werte
    if hinweise:
        koerper["hinweise"] = hinweise
    return jsonify(koerper), code

def leer(hinweise: list[dict]) -> ResponseReturnValue:
    """Antwort auf einen leeren Text — mit dem Grund des Lesers.

    Die Meldung des Lesers wird weitergereicht, nicht ueberschrieben. Sie
    nennt den Grund — Scan ohne Textebene, leeres Dokument, ungelesene
    Kopfzeilen — und sagt ausdruecklich, dass ein leerer Befund keine
    Entwarnung ist. Eine Stelle fuer `/api/lesen` und `/api/anonymisieren`,
    und der Schluessel wandert mit, damit Hinweis und Fehlerzeile in
    derselben Sprache stehen.
    """
    h = next((h for h in hinweise
              if h["schluessel"] in LEERER_BEFUND), None)
    if h:
        return fehler(h["text"], hinweise=hinweise,
                      schluessel=h["schluessel"], **h["werte"])
    return fehler("Der Text ist leer.", hinweise=hinweise,
                  schluessel="text_leer")

def abgelehnt(e: Abgelehnt, code: int = 400) -> ResponseReturnValue:
    """Eine Ablehnung aus `core` zur Fehlerantwort machen — eine Stelle fuer
    alle schreibenden Endpunkte, damit keiner den Schluessel vergisst.
    """
    # `werte` traegt nie `hinweise`; mypy kennt die Schluessel nicht.
    return fehler(str(e), code, schluessel=e.schluessel, **e.werte)  # type: ignore[arg-type]

def warnung(*, schluessel: str, text: str, **werte: object) -> dict:
    """Der Warnungsteil einer Antwort, zum Auffalten mit `**`.

    Eine Warnung steht NEBEN einem Fehler, nicht an seiner Stelle:
    `GET /api/regeln` schickt beides, wenn die gespeicherte Regeldatei kaputt
    ist. Deshalb `warnung_schluessel` und `fehler_schluessel` getrennt.
    """
    return {"warnung": text, "warnung_schluessel": schluessel,
            "warnung_werte": werte}


def json_objekt() -> dict:
    """Der JSON-Koerper, wenn er ein Objekt ist, sonst ein leeres.

    `get_json() or {}` liess eine Liste `[1]` durch, und `.get()` darauf
    war ein Absturz mit 500 statt einer Absage mit 400. Mit einem leeren
    Objekt meldet jeder Endpunkt sein fehlendes Feld selbst.
    """
    daten = request.get_json(silent=True)
    return daten if isinstance(daten, dict) else {}
