"""Antworten des Dienstes: Fehler, Absagen, Warnungen, der JSON-Koerper.

Seit 2.7.0 eine eigene Datei, vorher geschachtelt in `serve.baue()`
(Gesamtanalyse 1.12.2026, G3). Eine Stelle fuer alle Endpunkte.
"""
from __future__ import annotations

import json
import re
import sys
import time
from collections import deque

from flask import jsonify, request

from core.hinweise import Abgelehnt, Hinweis
from app.dienst_hilfen import LEERER_BEFUND
from typing import TYPE_CHECKING, Any, cast

if TYPE_CHECKING:
    from flask.typing import ResponseReturnValue


# Die letzten technischen Fehler, fuer «Fehler melden» (seit 2.8.0, Gemini
# Ge24). Wer MASCHERA per Doppelklick startet, hat kein Terminal, und was
# auf stderr steht, ist fuer ihn verloren. Hier steht nur, was ein
# Fehlerbericht braucht: Uhrzeit, der eigene Schluessel, die Art der
# Ausnahme. NIE ihr Text: der stammt aus einer Bibliothek und kann einen
# Pfad oder einen Dateinamen tragen. Nur im Speicher, weg mit dem Prozess.
_EREIGNISSE: deque[dict[str, str]] = deque(maxlen=5)


def merke(schluessel: str, e: BaseException) -> None:
    """Einen technischen Fehler fuer die Systeminfo festhalten."""
    _EREIGNISSE.append({"zeit": time.strftime("%H:%M:%S"),
                        "schluessel": schluessel,
                        "art": type(e).__name__})


def konsole(zeile: str) -> None:
    """Eine Zeile fuer die Konsole des Dienstes.

    Die einzige Stelle, an der der Dienst waehrend der Arbeit etwas
    ausgibt. Die Zeile nennt nie einen Wert aus der Anfrage: kein Text der
    Ausnahme, kein Dateiname, kein Pfad aus der Adresse.
    """
    print(zeile, file=sys.stderr, flush=True)


def ereignisse() -> list[dict[str, str]]:
    """Die festgehaltenen Fehler, der aelteste zuerst."""
    return list(_EREIGNISSE)


def begruendet(e: BaseException, vorsatz: str, *, schluessel: str) -> ResponseReturnValue:
    """Ein Abbruch, dessen Begruendung in die Oberflaeche darf.

    Traegt die Ausnahme einen eigenen Schluessel (`core.hinweise.Abbruch`),
    geht DER an die Oberflaeche, samt Werten — der Satz dazu steht in vier
    Sprachen in `app/static/js/texte_*.js`. Sonst der allgemeine `schluessel` OHNE den
    Text der Ausnahme: der stammt aus einer Bibliothek oder vom
    Betriebssystem, ist englisch oder in der Sprache des Systems und traegt
    mitunter einen temporaeren Pfad.

    ⚠️ Bis 1.0.1 blieb dieser Text in `fehler` («fuer die Kommandozeile und
    die API»). Bei der Docker-Fassung im Netz verriet das Serverpfade an
    jeden Aufrufer; CodeQL meldete es (`py/stack-trace-exposure`). Nur
    `Abbruch` mit eigenem Schluessel traegt seinen Satz weiter, der ist von
    uns geschrieben.

    ⚠️ Auch die Konsole bekommt den Text NICHT (seit 2.10.0). Bis dahin stand
    er dort, und im Serverbetrieb sammelt Docker die Konsole auf der Platte.
    Die Meldung einer Bibliothek kann einen Dateinamen oder ein Stueck des
    gelesenen Textes tragen. In die Konsole gehen nur Vorsatz, Schluessel und
    Art der Ausnahme, wie in `merke` (T-API-47).
    """
    eigener = getattr(e, "schluessel", None)
    eigener_satz = getattr(e, "text", None)
    if eigener and isinstance(eigener_satz, str):
        return fehler(f"{vorsatz}: {eigener_satz}", schluessel=eigener,
                      **getattr(e, "werte", {}))
    konsole(f"{vorsatz} ({schluessel}): {type(e).__name__}")
    merke(schluessel, e)
    return fehler(vorsatz, schluessel=schluessel)

def fehler(nachricht: str, code: int = 400,
           hinweise: list[Hinweis] | None = None,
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

def leer(hinweise: list[Hinweis]) -> ResponseReturnValue:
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
    return fehler(e.text, code, schluessel=e.schluessel, **e.werte)  # type: ignore[arg-type]

def warnung(*, schluessel: str, text: str, **werte: object) -> dict[str, Any]:
    """Der Warnungsteil einer Antwort, zum Auffalten mit `**`.

    Eine Warnung steht NEBEN einem Fehler, nicht an seiner Stelle:
    `GET /api/regeln` schickt beides, wenn die gespeicherte Regeldatei kaputt
    ist. Deshalb `warnung_schluessel` und `fehler_schluessel` getrennt.
    """
    return {"warnung": text, "warnung_schluessel": schluessel,
            "warnung_werte": werte}


_HALBES_ZEICHEN = re.compile("[\ud800-\udfff]")


def json_objekt() -> dict[str, Any]:
    """Der JSON-Koerper, wenn er ein Objekt ist, sonst ein leeres.

    `get_json() or {}` liess eine Liste `[1]` durch, und `.get()` darauf
    war ein Absturz mit 500 statt einer Absage mit 400. Mit einem leeren
    Objekt meldet jeder Endpunkt sein fehlendes Feld selbst.

    Ein halbes Zeichen (`\\ud83d` ohne sein Gegenstueck, wenn ein Programm ein
    Emoji mitten durchschneidet) wird zu U+FFFD: es laesst sich nicht als UTF-8
    schreiben, und der ganze Text scheiterte daran mit 500.
    """
    daten = request.get_json(silent=True)
    if not isinstance(daten, dict):
        return {}
    if b"\\ud" in request.get_data(cache=True).lower():
        daten = json.loads(_HALBES_ZEICHEN.sub("\ufffd", json.dumps(daten, ensure_ascii=False)))
    return cast(dict[str, Any], daten)
