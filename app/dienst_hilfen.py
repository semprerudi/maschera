"""Hilfen des Dienstes ohne Zustand: Wirtsnamen, Pfade, Wahrheitswerte,
Paketart, die Groessengrenze.

Seit 2.7.0 eine eigene Datei, vorher in `serve.py` (Gesamtanalyse G3).
`serve.py` reicht die Namen weiter, damit Werkzeuge und Pruefungen sie dort
finden wie bisher.
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

from flask import request

from core.hinweise import Hinweis, hinweis


# Mehr nimmt der Server nicht an. 80 MB seit dem 23.12.2026 (vorher 25): so
# gross werden eingescannte Dossiers und Praesentationen mit Fotos. Dieselbe
# Groesse muessen die Stellen dahinter tragen: der Proxy
# (`compose.traefik.yaml`), der Auspackschutz (`BILDER_HOECHSTENS` in
# `core/dokumente/paket.py`, `PDF_BILDER_HOECHSTENS` in `pdf.py`) und die
# Zeitgrenze des Lesers (`leser._zeitlimit`). `test_api.py` 67 haelt sie zusammen.
MAX_UPLOAD = 80 * 1024 * 1024


def gueltige_kennung(wert: object) -> str:
    """Die Kennung eines Laufs, wie sie der Browser wuerfelt; sonst leer."""
    return wert if isinstance(wert, str) and re.fullmatch(r"[0-9a-f]{32}", wert) else ""


def lauf_kennung() -> str:
    """Die Kennung dieser Anfrage aus `X-Maschera-Lauf`. Ohne sie laeuft alles,
    nur Stand und Abbruch gibt es dann nicht."""
    return gueltige_kennung(request.headers.get("X-Maschera-Lauf"))


# ---------------------------------------------------------------------------
# Unter welchem Namen dieser Dienst antwortet
# ---------------------------------------------------------------------------
#
# «Nur lokal» ist eine Aussage ueber die ADRESSE und keine ueber den
# NAMEN. Ein Angreifer laesst seinen eigenen Namen auf 127.0.0.1 zeigen
# (DNS-Rebinding); die vom Anwender besuchte Seite ruft dann
# `http://boese.example:4141/…` — fuer den Browser derselbe Ursprung, also
# ohne jede CORS-Schranke, und die Antwort ist lesbar. Zu holen gaebe es
# `GET /api/vorlagen` (Prompts, koennen Personendaten tragen) und
# `GET /api/regeln` (die Regeldatei im Rohtext).
#
# Die Schranke ist deshalb der NAME: ein Wirt, der nicht in dieser Liste
# steht, bekommt 403. Der Browser schickt den Namen mit, den er meint.
#
# Hinter einem Reverse Proxy setzt der Betreiber `MASCHERA_WIRT` auf den
# Namen, unter dem der Dienst erreichbar ist. `MASCHERA_WIRT=*` schaltet
# die Pruefung ab — ausdruecklich, mit einem Zeichen, das kein Wirtsname
# sein kann, nicht als Nebenwirkung einer leeren Variablen.
# `0.0.0.0` steht NICHT darin: es ist eine Adresse zum Binden, kein Name,
# den ein Browser fuer diesen Rechner schickt. Unter Linux und macOS
# erreicht eine fremde Seite ueber `http://0.0.0.0:4141` trotzdem den
# lokalen Dienst («0.0.0.0 Day»). Bis 2.7.0 antwortete er darauf mit 200
# (Gegenpruefung Gemini 4.12.2026, G16).
WIRTE_LOKAL = ("127.0.0.1", "localhost", "::1")


def erlaubte_wirte() -> set[str] | None:
    """Die Namen, unter denen geantwortet wird. `None` heisst: jeder."""
    gesetzt = (os.environ.get("MASCHERA_WIRT") or "").strip()
    if gesetzt == "*":
        return None
    namen = set(WIRTE_LOKAL)
    namen.update(w.strip().lower() for w in gesetzt.split(",") if w.strip())
    return namen


def benutzer_kopf() -> str | None:
    """Die Kopfzeile mit dem Benutzernamen, oder None: ein Ordner fuer alle.

    `MASCHERA_BENUTZER_KOPF` (seit 2.9.0), gesetzt vom Betreiber, wenn ein
    Anmelde-Proxy vor dem Dienst steht. Bei jeder Anfrage gelesen, wie
    `MASCHERA_WIRT`.
    """
    return (os.environ.get("MASCHERA_BENUTZER_KOPF") or "").strip() or None


def wirt_warnung() -> str | None:
    """Die Warnung beim Start, wenn `MASCHERA_WIRT=*` die Pruefung abschaltet.

    EINE Stelle fuer drei Startwege (`oberflaeche.py`, `serve.py`, `wsgi.py`). Mit `*`
    antwortet der Dienst unter JEDEM Namen — die Schranke gegen DNS-Rebinding
    ist dann weg, und das gehoert beim Start laut dastehen, nicht nur in der
    Doku (Sicherheitspruefung 16.10.2026, E6; `tests/test_api.py` Punkt 25).
    """
    if erlaubte_wirte() is not None:
        return None
    return ("  ⚠⚠ MASCHERA_WIRT=*: die Wirtspruefung ist AUS. Der Dienst "
            "antwortet unter\n"
            "     jedem Namen; eine fremde Webseite koennte ihn ueber "
            "DNS-Rebinding erreichen.\n"
            "     Nur hinter einem Proxy mit Anmeldung, der selbst den Namen "
            "prueft.")


def wirt_von(roh: str) -> str:
    """Den Wirtsnamen aus einem `Host:`-Kopf holen, ohne Port.

    IPv6 steht in Klammern — `[::1]:4141`. Ein blosses `rsplit(":", 1)`
    machte daraus `[::1`, und die Wache erkennte den Rechner selbst nicht
    mehr.
    """
    roh = (roh or "").strip().lower()
    if roh.startswith("["):
        return roh[1:roh.index("]")] if "]" in roh else roh
    return roh.rsplit(":", 1)[0] if ":" in roh else roh


# Hinweise, die als Fehlertext taugen, wenn der Text leer bleibt.
# Gefragt wird der Schluessel, nicht der Satz — ein umformulierter Satz
# kann die Auswahl nicht aendern.
# Seit 2.5.1 auch die Mail-Gruende: eine Mail nur mit Bild oder eine .msg nur
# mit RTF meldete vorher «Der Text ist leer» (Gegenpruefung 28.11.2026).
LEERER_BEFUND = {"pdf_ohne_text", "bild_ohne_text", "docx_leer", "kein_textteil",
                 "msg_ohne_textrumpf", "kein_rumpf"}


def _hinweise_ohne_modell() -> list[Hinweis]:
    return [hinweis("ohne_modell",
                    "OHNE MODELL: nur Prüfsummen und Muster. Namen, Daten "
                    "und Adressen bleiben im KLARTEXT.")]


# ---------------------------------------------------------------------------
# Die Kette einmal durchlaufen und in die Form der API bringen
# ---------------------------------------------------------------------------

def kurzpfad(pfad: str | Path) -> str:
    """Ein Pfad ohne Heimordner und ohne Programmordner, wie im API-Vertrag.

    Antworten nannten den vollen Pfad samt Benutzernamen (Gegenpruefung
    28.11.2026). `~` statt des Heimordners, relativ statt des Programmordners.
    """
    p = Path(str(pfad)).expanduser()
    wurzel = Path(__file__).resolve().parent.parent
    try:
        return str(p.resolve().relative_to(wurzel))
    except (ValueError, OSError):
        pass
    try:
        return "~/" + str(p.relative_to(Path.home()))
    except ValueError:
        return p.name


WAHR = ("true", "1", "ja", "yes", "oui", "vrai", "si", "sì", "vero", "on")


FALSCH = ("false", "0", "nein", "no", "non", "faux", "falso", "off", "")


def wahrheitswert(wert: object, vorgabe: bool = False) -> bool:
    """Ein Schalter aus JSON oder einem Formular, auch als Text in den vier
    Sprachen. Was weder wahr noch falsch ist (eine Liste, «faux» frueher,
    «vielleicht»), gilt als die VORGABE und nicht als `bool`: vorher wurde
    `["false"]` und «faux» zur Bestaetigung fuer besonders schuetzenswerte
    Tags (Gegenpruefung 28.11.2026). Die Vorgabe ist jeweils die sichere
    Seite: `auch_bspd` aus, `regeln` an."""
    if isinstance(wert, bool):
        return wert
    if isinstance(wert, int) and wert in (0, 1):
        return bool(wert)
    if isinstance(wert, str):
        w = wert.strip().lower()
        if w in WAHR:
            return True
        if w in FALSCH:
            return False
    return vorgabe


def paketart() -> str:
    """Woher dieser Dienst kommt, fuer einen Fehlerbericht."""
    if os.environ.get("APPIMAGE"):
        return "AppImage"
    if os.environ.get("FLATPAK_ID"):
        return "Flatpak"
    if getattr(sys, "frozen", False):
        return {"win32": "Windows", "darwin": "macOS"}.get(sys.platform, "gebaut")
    if Path("/.dockerenv").exists() or os.environ.get("MASCHERA_DOCKER"):
        return "Docker"
    return "Quellcode"


# ---------------------------------------------------------------------------

# Ein Dateiname aus dem Formular ist Eingabe wie jede andere. Was hier
# herauskommt, muss auf JEDEM Dateisystem anlegbar sein — mehr nicht.
#
# Es ist KEINE Bereinigung im Sinne von «unbedenklich machen». Der Ausbruch
# aus dem temporaeren Ordner ist schon durch `Path(...).name` erledigt;
# hier geht es allein darum, dass `open()` nicht wirft.
#
# 120 BYTES, nicht 120 Zeichen: die Grenze der Dateisysteme (255) zaehlt
# Bytes, und `Ähnliches.txt` traegt in UTF-8 mehr Bytes als Zeichen.
NAME_HOECHSTENS = 120


def _sicherer_name(name: str) -> str:
    """Einen anlegbaren Dateinamen daraus machen. Endung bleibt erhalten."""
    name = "".join(z for z in name if z.isprintable())
    if name in ("", ".", ".."):
        return "unbenannt"
    endung = Path(name).suffix
    if len(endung.encode("utf-8")) > NAME_HOECHSTENS:
        endung = ""
    stamm = name[:len(name) - len(endung)] if endung else name
    platz = NAME_HOECHSTENS - len(endung.encode("utf-8"))
    while len(stamm.encode("utf-8")) > platz:
        stamm = stamm[:-1]
    return (stamm + endung) or "unbenannt"


def _lies_roh(pfad: Path) -> str:
    # `replace`: eine Datei, die nicht UTF-8 ist, kommt zum Bearbeiten in den
    # Editor statt als 500 (Gegenpruefung 28.11.2026). Gespeichert wird sie
    # danach als UTF-8.
    try:
        return pfad.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""
