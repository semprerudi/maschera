"""Zentrale Vorgaben der IT, fuer Benutzer nicht aenderbar (seit 2.9.0).

    from core import vorgaben
    v = vorgaben.lade(pack)          # beim Start, einmal
    v.pflicht_tags                   # frozenset, nie Klartext

Ein Ordner, den die IT schreibgeschuetzt bereitstellt (im Container
eingehaengt, auf dem Rechner mit Verwaltungsrechten):

    vorgaben.json   was gilt, siehe `FELDER`
    regeln.yaml     Regeln fuer alle, gleiches Format wie die eigenen

Wo: `MASCHERA_VORGABEN`, sonst der Systemort (`/etc/maschera`, unter Windows
`%ProgramData%\\MASCHERA`, unter macOS `/Library/Application Support/MASCHERA`).
Fehlt der Systemort, gibt es keine Vorgaben, wie bis 2.8.

⚠️ **Fail closed.** Eine Vorgabe, die nicht gelesen werden kann, bricht den
Start ab, statt ohne sie weiterzulaufen. Wer `pflicht_tags` setzt und sich
dabei vertippt, soll es beim Start lesen, nicht nach dem ersten Leck. Ebenso
ein gesetztes `MASCHERA_VORGABEN`, das auf nichts zeigt, und ein unbekanntes
Feld: ein Tippfehler im Feldnamen waere sonst eine Vorgabe, die still nicht
gilt.

Gelesen wird einmal beim Start. Eine Aenderung gilt nach dem Neustart des
Dienstes; das steht in `tools/paket/LIESMICH.md`.
"""
from __future__ import annotations

import json
import os
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any

from core.hinweise import Abbruch

if TYPE_CHECKING:
    from core.user_rules import Regel
    from packs import Pack

DATEI = "vorgaben.json"
REGELN = "regeln.yaml"
SPRACHEN = ("de", "fr", "it", "en")
FELDER = ("update_suche", "pflicht_tags", "hinweis", "hinweis_link", "dienste")
HINWEIS_LAENGE = 500


@dataclass(frozen=True)
class Vorgaben:
    """Was die IT festlegt. Ohne Ordner: alles offen, wie bis 2.8."""

    ordner: Path | None = None
    update_suche: bool = True
    pflicht_tags: frozenset[str] = frozenset()
    hinweis: dict[str, str] = field(default_factory=dict)
    hinweis_link: str | None = None
    # None heisst: jeder Benutzer waehlt seine Dienste selbst.
    dienste: list[dict[str, Any]] | None = None
    regeln: list[Regel] = field(default_factory=list)

    @property
    def aktiv(self) -> bool:
        return self.ordner is not None

    def fuer_zustand(self) -> dict[str, Any]:
        """Was die Oberflaeche wissen muss, um zu sperren und zu zeigen."""
        return {
            "aktiv": self.aktiv,
            "update_suche": self.update_suche,
            "pflicht_tags": sorted(self.pflicht_tags),
            "hinweis": dict(self.hinweis),
            "hinweis_link": self.hinweis_link,
            "dienste_fest": self.dienste is not None,
            "regeln": len(self.regeln),
        }


def systemort() -> Path:
    if os.name == "nt":
        return Path(os.environ.get("PROGRAMDATA") or r"C:\ProgramData") / "MASCHERA"
    if sys.platform == "darwin":
        return Path("/Library/Application Support/MASCHERA")
    return Path("/etc/maschera")


def ort() -> tuple[Path, bool]:
    """Der Ordner und ob er ausdruecklich gesetzt ist.

    Liegt am Systemort eine Vorgabe, gilt sie, auch wenn
    `MASCHERA_VORGABEN` anderswohin zeigt. Die Variable setzt auf einem
    Arbeitsplatz der Benutzer selbst; ein eigener Ordner mit `{}` hob sonst
    die Vorgaben der IT wortlos auf (Durchsicht 8.12.2026, D4). Im Container
    gibt es keinen Systemort, dort setzt die IT die Variable.
    """
    sys_ort = systemort()
    try:
        belegt = (sys_ort / DATEI).is_file() or (sys_ort / REGELN).is_file()
    except OSError:
        belegt = True   # nicht lesbar: lade() meldet es mit Grund
    if belegt:
        return sys_ort, True
    gesetzt = (os.environ.get("MASCHERA_VORGABEN") or "").strip()
    if gesetzt:
        return Path(gesetzt), True
    return sys_ort, False


def _ungueltig(grund: str) -> Abbruch:
    # Der Grund steht im deutschen Satz, den der Start ausgibt und die IT
    # liest. Als Wert in eine uebersetzte Meldung gehoert er nicht: er ist
    # deutsch und nennt Pfade (`tests/test_api.py` Punkt 19).
    return Abbruch(f"Zentrale Vorgaben ungueltig: {grund}",
                   schluessel="vorgaben_ungueltig")


def lade(pack: Pack) -> Vorgaben:
    """Die Vorgaben lesen und pruefen. Wirft `Abbruch`, wenn etwas nicht stimmt."""
    ordner, ausdruecklich = ort()
    # Ein Ordner, den das Dienstkonto nicht durchsuchen darf, warf einen
    # rohen PermissionError statt des Grundes (Gegenpruefung 8.12.2026, B9).
    try:
        return _lade(pack, ordner, ausdruecklich)
    except PermissionError as e:
        raise _ungueltig(f"{ordner} fuer den Dienst nicht lesbar "
                         f"({type(e).__name__})") from e


def _lade(pack: Pack, ordner: Path, ausdruecklich: bool) -> Vorgaben:
    if not ordner.is_dir():
        if ausdruecklich:
            raise _ungueltig(f"MASCHERA_VORGABEN zeigt auf keinen Ordner "
                             f"({ordner})")
        return Vorgaben()

    datei, regeldatei = ordner / DATEI, ordner / REGELN
    if not datei.is_file() and not regeldatei.is_file():
        if ausdruecklich:
            raise _ungueltig(f"weder {DATEI} noch {REGELN} in {ordner}")
        return Vorgaben()

    roh: Any = {}
    if datei.is_file():
        try:
            roh = json.loads(datei.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, ValueError) as e:
            raise _ungueltig(f"{DATEI} nicht lesbar ({type(e).__name__})") from e
    if not isinstance(roh, dict):
        raise _ungueltig(f"{DATEI} ist kein Objekt")
    fremd = sorted(set(roh) - set(FELDER))
    if fremd:
        raise _ungueltig(f"unbekanntes Feld {', '.join(fremd)} "
                         f"(erlaubt: {', '.join(FELDER)})")

    update = roh.get("update_suche", True)
    if not isinstance(update, bool):
        raise _ungueltig("`update_suche` ist nicht true oder false")

    pflicht_roh = roh.get("pflicht_tags", [])
    if not isinstance(pflicht_roh, list) or not all(
            isinstance(t, str) for t in pflicht_roh):
        raise _ungueltig("`pflicht_tags` ist keine Liste von Tags")
    bekannt = {t.tag for t in pack.get_tags()}
    unbekannt = sorted(set(pflicht_roh) - bekannt)
    if unbekannt:
        raise _ungueltig(f"unbekannter Tag in `pflicht_tags`: "
                         f"{', '.join(unbekannt)}")
    # Ein Tag, den der Pack nur markiert und nie ersetzt (`tag_only`, etwa
    # CANTON), bliebe trotz «immer maskiert» im Klartext. Eine Vorgabe, die
    # still nicht gilt, bricht den Start ab (Gegenpruefung 8.12.2026, B5).
    aktionen = dict(pack.get_actions())
    nie = sorted(t for t in set(pflicht_roh) if aktionen.get(t) != "mask")
    if nie:
        raise _ungueltig(f"`pflicht_tags` nennt Tags, die dieses Paket nie "
                         f"ersetzt: {', '.join(nie)}")

    hinweis_roh = roh.get("hinweis", {})
    if not isinstance(hinweis_roh, dict):
        raise _ungueltig("`hinweis` ist kein Objekt mit Sprachen")
    hinweis: dict[str, str] = {}
    for sprache, text in hinweis_roh.items():
        if sprache not in SPRACHEN:
            raise _ungueltig(f"`hinweis` in unbekannter Sprache {sprache!r} "
                             f"(erlaubt: {', '.join(SPRACHEN)})")
        if (not isinstance(text, str) or not text.strip()
                or len(text) > HINWEIS_LAENGE
                or any(ord(c) < 32 for c in text)):
            raise _ungueltig(f"`hinweis.{sprache}` ist kein Satz bis "
                             f"{HINWEIS_LAENGE} Zeichen ohne Steuerzeichen")
        hinweis[sprache] = text.strip()

    link = roh.get("hinweis_link")
    if link is not None:
        # Dieselbe Wache wie fuer Dienste: die Adresse landet in einem Link,
        # `javascript:` liefe dort mit Zugriff auf Text und Woerterbuch.
        from urllib.parse import urlsplit
        if (not isinstance(link, str) or len(link) > 2000
                or not link.lower().startswith("https://")
                or any(ord(c) < 33 for c in link)
                or not urlsplit(link).hostname):
            raise _ungueltig("`hinweis_link` ist keine https-Adresse")

    dienste: list[dict[str, Any]] | None = None
    if "dienste" in roh:
        from core import einstellungen
        try:
            dienste = einstellungen._dienste(roh["dienste"])
        except einstellungen.Abgelehnt as e:
            raise _ungueltig(f"`dienste`: {e.text}") from e

    regeln: list[Regel] = []
    if regeldatei.is_file():
        from core import user_rules
        try:
            regeln = user_rules.lade(regeldatei, pack)
        except SystemExit as e:
            raise _ungueltig(f"{REGELN}: {e}") from e

    return Vorgaben(ordner=ordner, update_suche=update,
                    pflicht_tags=frozenset(pflicht_roh), hinweis=hinweis,
                    hinweis_link=link, dienste=dienste, regeln=regeln)
