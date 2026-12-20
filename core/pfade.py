"""Wo die Einstellungen des Anwenders, das Modell und die Golddokumente liegen.

Eine Stelle fuer alle drei Orte. Kein anderes Modul baut einen dieser Pfade
selbst — sonst gaebe es zwei Verwalter fuer denselben Ort, und einer
wuerde beim naechsten Umzug vergessen.
"""

from __future__ import annotations

import os
import re
from contextvars import ContextVar, Token
from pathlib import Path

NAME = "maschera"


# Windows hat kein `~/.config`. Es liesse sich dort anlegen, und das
# Werkzeug schriebe klaglos an einen Ort, an dem kein Windows-Programm
# etwas sucht und den keine Sicherung erfasst.
#
#   POSIX     XDG_CONFIG_HOME, sonst ~/.config
#   Windows   APPDATA (wandert mit dem Profil — Einstellungen sollen das)
#
# `XDG_CONFIG_HOME` gilt zuerst, auch unter Windows: wer sie setzt, meint
# es so, und die Pruefungen lenken damit die Einstellungen beiseite.
WINDOWS = os.name == "nt"


def _basis() -> Path:
    gesetzt = os.environ.get("XDG_CONFIG_HOME")
    if gesetzt:
        return Path(gesetzt)
    if WINDOWS:
        heim = os.environ.get("APPDATA")
        if heim:
            return Path(heim)
    return Path.home() / ".config"


# ---------------------------------------------------------------------------
# Benutzer im Serverbetrieb (seit 2.9.0, Firmenfassung)
# ---------------------------------------------------------------------------
#
# Auf einem Server teilten sich bis 2.8 alle Anwender EINEN Ordner: jeder sah
# die Vorlagen der anderen und aenderte ihre Regeln und Vorlieben mit. Seit
# 2.9.0 setzt der Dienst je Anfrage den Benutzer, den der Anmelde-Proxy in
# einer Kopfzeile nennt (`app/dienst_waechter.py`), und `konfig()` zeigt dann
# in dessen eigenen Ordner. Eine Kontextvariable und kein Parameter: so
# gilt es fuer jede Einstellungsart, auch fuer die naechste, ohne dass ein
# Modul davon wissen muss. Ohne Benutzer (Fenster, Kommandozeile, Server
# ohne Proxy-Kopfzeile) bleibt alles wie vorher.

_BENUTZER: ContextVar[str | None] = ContextVar("maschera_benutzer",
                                                default=None)
BENUTZER_ORDNER = "benutzer"
# Lesbar, wenn der Name nur aus diesen Zeichen besteht: die IT soll den
# Ordner eines Austretenden finden. Beginnt nie mit `_`, deshalb kann ein
# lesbarer Name nie wie ein Pruefsummen-Name aussehen.
_LESBAR = re.compile(r"[a-z0-9][a-z0-9._@-]{0,99}")


def benutzer() -> str | None:
    """Der Benutzer dieser Anfrage, oder None."""
    return _BENUTZER.get()


def benutzer_setzen(name: str | None) -> Token[str | None]:
    """Den Benutzer fuer diese Anfrage setzen; zurueck mit `benutzer_zurueck`."""
    return _BENUTZER.set(name)


def benutzer_zurueck(marke: Token[str | None]) -> None:
    _BENUTZER.reset(marke)


def kopf_name(roh: str) -> str:
    """Den Benutzernamen aus einer Kopfzeile, wie der Proxy ihn meinte.

    WSGI (PEP 3333) reicht Kopfzeilen als Latin-1 durch. Ein Proxy, der
    UTF-8 schickt (LDAP-Namen hinter Authelia oder Authentik), kam deshalb
    als Mojibake an: «mirković» wurde zu einem Steuerzeichen und mit 403
    abgewiesen, von «nicolà» schnitt `strip()` die Haelfte ab (K9-B6).
    Ergeben die Bytes kein UTF-8, war der Wert schon Latin-1 gemeint und
    bleibt, wie er ist. Bewusst ohne Unicode-Normalisierung: NFC und NFKC
    machen aus dem Kelvinzeichen ein ASCII-K, und zwei verschiedene Namen
    teilten sich wieder einen Ordner.
    """
    try:
        return roh.encode("latin-1").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return roh


def ordnername(name: str) -> str:
    """Der Ordnername eines Benutzers: lesbar, wenn sicher, sonst Pruefsumme.

    Klein geschrieben, weil Anmeldedienste dieselbe Person mal so, mal so
    schreiben (`Anna.Muster@firma.ch`). Alles andere, auch `..`, ein
    Schraegstrich oder ein Steuerzeichen, wird zu `_` und 40 Hexziffern:
    kein Name kann aus seinem Ordner hinausfuehren.

    Lesbar nur, wenn der Name schon VOR `lower()` ASCII war: `lower()`
    faltet das Kelvinzeichen (U+212A) zu `k`, und «Kurt» mit Kelvinzeichen
    teilte sich sonst den Ordner von «kurt» (K9-B6).
    """
    import hashlib
    klein = name.strip().lower()
    if name.strip().isascii() and _LESBAR.fullmatch(klein) and ".." not in klein:
        return klein
    return "_" + hashlib.sha256(klein.encode("utf-8")).hexdigest()[:40]


def konfig(datei: str) -> Path:
    """Der Ort einer Einstellungsdatei des Anwenders.

    Mit gesetztem Benutzer (Serverbetrieb hinter einem Anmelde-Proxy) liegt
    sie in `benutzer/<name>/` unter demselben Ordner.
    """
    wer = _BENUTZER.get()
    if wer is not None:
        return _basis() / NAME / BENUTZER_ORDNER / ordnername(wer) / datei
    return _basis() / NAME / datei


def schreibe_privat(pfad: Path, text: str) -> None:
    """Eine Einstellungsdatei schreiben, lesbar nur fuer den Anwender.

    Regeln und Vorlagen koennen Namen tragen (ein Prompt mit «Frau Muster»,
    eine Regel mit einer Dossiernummer). Bis 2.7.0 entstanden Ordner und
    Dateien mit den Vorgaberechten, auf den meisten Systemen fuer alle
    lesbar (Gegenpruefung Gemini 5.12.2026, Ge16). Jetzt: der eigene Ordner
    0700, die Datei 0600, auch wenn sie schon da war. Ein fremder Ordner
    (`--regeln` auf einen eigenen Pfad) behaelt seine Rechte. Unter Windows
    regeln Zugriffslisten das, `chmod` wirkt dort nicht.
    """
    ordner = pfad.parent
    ordner.mkdir(parents=True, exist_ok=True)
    if not WINDOWS and ordner.name == NAME:
        ordner.chmod(0o700)
    # Der Ordner eines Benutzers und der Sammelordner darueber ebenso: ein
    # Konto auf dem Server soll die Vorlagen nicht lesen koennen.
    if (not WINDOWS and ordner.parent.name == BENUTZER_ORDNER
            and ordner.parent.parent.name == NAME):
        ordner.parent.chmod(0o700)
        ordner.chmod(0o700)
    # Atomar: erst eine Ersatzdatei daneben, dann auswechseln. Bricht der
    # Vorgang ab (Platte voll, Absturz), bleibt die alte Datei ganz statt
    # einer halben, die `lade()` danach als kaputt verwirft.
    import tempfile
    fd, zwischen = tempfile.mkstemp(dir=ordner, prefix=f".{pfad.name}.",
                                    suffix=".neu")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            if not WINDOWS:
                os.fchmod(fh.fileno(), 0o600)
            fh.write(text)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(zwischen, pfad)
    except BaseException:
        Path(zwischen).unlink(missing_ok=True)
        raise


# --- Das Modell --------------------------------------------------------------
#
# Das Modell ist keine Einstellung, sondern Material des Programms: einmal
# geholt, danach unveraendert, jederzeit wieder zu holen. Deshalb
# `XDG_DATA_HOME` und nicht `XDG_CONFIG_HOME` — wer sein Heimatverzeichnis
# sichert, will 1,2 GB Gewichte nicht mit im Band haben.
#
# Und nicht ins Paketverzeichnis: `/usr/`, ein `.app`-Buendel und eine
# eingehaengte AppImage sind nur lesbar. Ein Werkzeug, das beim ersten
# Start nach root fragt, hat schon verloren.
#
# Die grossen Pakete legen das Modell weiter neben den Code (`runs/`).
# `suche()` in `core/modell.py` sieht an beiden Orten nach.


def daten(*teile: str) -> Path:
    """Der Ort fuer das, was das Programm sich selbst holt.

    Unter Windows `LOCALAPPDATA` und nicht `APPDATA`. Einstellungen
    duerfen mit einem wandernden Profil reisen, 1,2 GB Modellgewichte
    nicht — die sind maschinengebunden und jederzeit wieder zu holen. Wer
    sie ins wandernde Profil legt, schiebt sie bei jeder Anmeldung durchs
    Netz.
    """
    gesetzt = os.environ.get("XDG_DATA_HOME")
    if gesetzt:
        wurzel = Path(gesetzt)
    elif WINDOWS:
        heim = os.environ.get("LOCALAPPDATA")
        wurzel = Path(heim) if heim else Path.home() / ".local" / "share"
    else:
        wurzel = Path.home() / ".local" / "share"
    return wurzel.joinpath(NAME, *teile)


def modell(name: str) -> Path:
    """Wohin ein nachgeladenes Modell gehoert."""
    return daten("modelle", name)


# --- Golddokumente -----------------------------------------------------------
#
# Golddokumente sind echte Dokumente, und sie liegen AUSSERHALB des
# Projektbaums. Jede Operation, die ueber den Baum geht — `rglob`,
# `git add -A`, ein Tar, das Veroeffentlichungspaket —, erreicht sie so
# strukturell nicht.
#
# Der Ort:
#
#   1. `MASCHERA_GOLD`, falls gesetzt — ausdruecklich schlaegt vermutet.
#   2. Sonst der Datenordner des Programms (`daten("gold")`), derselbe
#      Grundort wie fuer ein nachgeholtes Modell.
#
# Fehlt das Verzeichnis, meldet `gold_lesen()` es. Ein stiller leerer Ort
# waere der gefaehrlichste Fall: eine Messung liefe ueber nichts und meldete
# «0 Lecks».

# `berufe` (seit 24.11.2026): eigenes Pruefset fuer JOBTITLE aus OEFFENTLICHEN
# Texten (Fachtexte, Medienmitteilungen, Inserate), Namen ersetzt. Es enthaelt
# keine unersetzten Werte und ist deshalb NICHT gesperrt, anders als `real`.
# `familie` (seit 25.11.2026): dasselbe fuer FAMILYROLE, aus veroeffentlichten,
# anonymisierten Bundesgerichtsentscheiden (Namen durch Listenwerte ersetzt).
# `protokoll` (seit 25.11.2026): synthetische Sitzungsprotokolle, von Hand im
# Stil echter Protokollkoepfe geschrieben, Namen aus der Haltezone.
ARTEN = ("real", "markup", "berufe", "familie", "protokoll")


def _gold_basis() -> Path:
    """Zur AUFRUFZEIT gelesen, nicht beim Import — sonst koennte die Pruefung
    `MASCHERA_GOLD` und `XDG_DATA_HOME` nicht setzen, ohne zu monkeypatchen.
    """
    gesetzt = os.environ.get("MASCHERA_GOLD")
    return Path(gesetzt) if gesetzt else daten("gold")


def gold_schreiben(pack: str, art: str) -> Path:
    """Der Ort, an den neue Golddokumente geschrieben werden."""
    if art not in ARTEN:
        raise ValueError(f"Art {art!r} gibt es nicht. Moeglich: {ARTEN}")
    return _gold_basis() / pack / art


def gold_lesen(pack: str, art: str) -> tuple[Path, str | None]:
    """Der Ort, von dem gelesen wird, und ein Hinweis, wenn dort nichts ist.

    Der Hinweis ist kein Schmuck: wer ihn nicht sieht, merkt erst an einer
    Messung ueber ein leeres Verzeichnis, dass der Pfad falsch war.
    """
    ort = gold_schreiben(pack, art)
    if ort.is_dir():
        return ort, None
    return ort, (f"Kein Testset unter {ort}. Liegt es woanders, "
                 f"MASCHERA_GOLD auf das Verzeichnis darueber setzen.")
