"""Die Karte einer Datei: welches Zeichen des Texts aus welchem Element stammt,
und was an dessen Stelle kommt. Dazu die Regeln fuer Werte in Attributen.

Grundlage fuer Word (`docx_maske.py`), fuer Excel, PowerPoint und OpenDocument
(`buero_maske.py`) und fuer Formeln (`formel.py`); kennt keines davon.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import quote

from core.dokumente import schwarz
from core.dokumente.paket import lokal as _lokal
from core.hinweise import Abbruch
from core.textform import wert_spannen
from core.wortsuche import Werte, fest
XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"


@dataclass
class Stelle:
    """Ein Stueck Text in einer Datei, das im Lesetext ab `pos` steht."""
    teil: str
    a: int                  # Bytes des Inhalts bzw. des Attributwerts
    b: int
    text: str
    pos: int = 0
    attr: bool = False
    # Wo ` xml:space="preserve"` einzufuegen waere (nach dem Elementnamen),
    # -1, wenn es schon da ist oder das Element es nicht braucht.
    preserve_bei: int = -1
    # Der Lauf um das Textelement: dort wird ein Platzhalter schwarz
    # hinterlegt (`schwarz.py`). None ausserhalb von Laeufen.
    lauf: schwarz.Lauf | None = None
    # Leerraum am Rand des Elements, den der Leser weggelassen hat (Rand
    # einer Tabellenzelle, `strip()`): er steht nicht im Lesetext, bleibt in
    # der Datei unveraendert stehen und zaehlt nicht zu `text`.
    vorn: str = ""
    hinten: str = ""


@dataclass
class Bild:
    """Ein Bild mit erkanntem Text, der im Lesetext ab `pos` steht."""
    teil: str
    art: str                # "png" oder "jpeg"
    text: str
    pos: int = 0


@dataclass
class Karte:
    text: str = ""
    koerper: int = 0                     # Laenge des Koerpers im Lesetext
    stellen: list[Stelle] = field(default_factory=list)
    # Feste Aenderungen je Teil: (von, bis, neue Bytes)
    fest: dict[str, list[tuple[int, int, bytes]]] = field(default_factory=dict)
    weg: set[str] = field(default_factory=set)        # Teile, die entfallen
    nicht: list[str] = field(default_factory=list)     # nicht maskiert
    bilder: list[Bild] = field(default_factory=list)
    # Geschwaerzte Bilder fuer die Nachlese: Bild, neue Datei, Werte
    nachzulesen: list[tuple[Bild, bytes, set[str]]] = field(default_factory=list)
    ersetzt: dict[str, bytes] = field(default_factory=dict)  # ganze Teile neu
    _abschnitte: list[str] = field(default_factory=list)

    def abschnitt(self, text: str, stellen: list[Stelle]) -> None:
        """Einen Abschnitt hinten anhaengen, mit Leerzeile davor."""
        if not text.strip():
            return
        basis = sum(len(a) + 2 for a in self._abschnitte)
        for s in stellen:
            s.pos += basis
        self.stellen.extend(stellen)
        self._abschnitte.append(text)
        self.text = "\n\n".join(self._abschnitte)

    def bild(self, bild: Bild) -> None:
        """Den erkannten Text eines Bilds hinten anhaengen."""
        if not bild.text.strip():
            return
        bild.pos = sum(len(a) + 2 for a in self._abschnitte)
        self.bilder.append(bild)
        self._abschnitte.append(bild.text)
        self.text = "\n\n".join(self._abschnitte)

    def aendern(self, teil: str, a: int, b: int, neu: bytes) -> None:
        self.fest.setdefault(teil, []).append((a, b, neu))


def _attr_wert(k: Any, name: str) -> str:
    for a, v in k.attrib.items():
        if _lokal(a) == name:
            return str(v)
    return ""

# Sprungmarken, die Word selbst anlegt: Inhaltsverzeichnis, Querverweise.
_WORDMARKE = r"_(?:Toc|Ref|Hlk|Hlt|GoBack|Hlnk)\w*"


def _melde(karte: Karte, schluessel: str) -> None:
    if schluessel not in karte.nicht:
        karte.nicht.append(schluessel)


def _ist_zahl(wert: str) -> bool:
    """Eine kurze Zahl: Masse, Zaehler, Hausnummer, Postleitzahl. Ein Wert
    wie eine Postleitzahl steht sonst in jedem dritten Attribut.

    Ab neun Ziffern nicht mehr (Gegenpruefung Gemini 20.12.2026, G4): eine
    AHV-Nummer ohne Punkte oder eine Telefonnummer am Stueck ist eine
    Kennung, und Masse in Office-Dateien haben hoechstens acht Ziffern."""
    w = wert.strip()
    return w.isdigit() and len(w) < 9


def _ohne_zahlen(wb: dict[str, str]) -> dict[str, str]:
    """Fuer Attribute: Werte aus reinen Ziffern nicht. Eine Hausnummer «12»
    steht sonst in jedem Datum (`w:date="2026-12-12"`) und zerstoerte es."""
    return {ph: w for ph, w in wb.items() if w.strip() and not _ist_zahl(w)}
_KENNUNG = str.maketrans("_.", "  ")


def _attr_werte(wb: dict[str, str]) -> tuple[Werte, Werte]:
    """Die Werte fuer Attribute und ihre Schreibweise als Kennung, einmal je
    Woerterbuch (`Werte` aendert sich nicht und behaelt sie)."""
    werte = fest(wb)
    if werte.attribute is None:
        ohne = _ohne_zahlen(werte)
        werte.attribute = (Werte(ohne), Werte({
            ph: k for ph, w in ohne.items() if len((k := w.translate(_KENNUNG)).split()) > 1}))
    return werte.attribute


def attr_spannen(text: str, wb: dict[str, str]) -> list[tuple[int, int, str]]:
    """Die Werte in einem Attribut, auch in der Schreibweise einer Kennung:
    `Rudolf_Zumsteg` als Textmarke, `Rudolf.Zumsteg` in einem Pfad."""
    werte, kennungen = _attr_werte(wb)
    spannen = wert_spannen(text, werte, leerraum=True)
    if any(c in text for c in "_."):
        belegt = [(a, b) for a, b, _ in spannen]
        spannen += [s for s in wert_spannen(text.translate(_KENNUNG), kennungen, leerraum=True)
                    if not any(a < s[1] and s[0] < b for a, b in belegt)]
    return sorted(spannen)

# Attribute, deren Inhalt eine feste Form hat. Ein Platzhalter darin macht die
# Datei fuer Word unlesbar: «CH» im Woerterbuch wurde in jeder Sprachangabe
# ersetzt (`de-CH` -> `de-[COUNTRY_1]`), «IT» in `it-IT`, ein Datum in
# `w:date` (Meldung vom 22.12.2026: «Word oeffnet die Datei nicht mehr»).
_FESTE_FORM = re.compile(
    r"[a-z]{2,3}(-[A-Za-z0-9]{2,8})+"                      # Sprache
    r"|-?\d{4,}-\d\d-\d\d(T[\d:.]+(Z|[+-]\d\d:\d\d)?)?"    # Datum
    r"|\{?[0-9A-Fa-f]{8}(-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}\}?"
    r"|" + _WORDMARKE +
    r"|(https?://(schemas|purl|www\.w3)\.|urn:).*")        # Namensraum

# Schriften, Programmkennungen, Namensraeume und Praefixe, nie Freitext.
_FESTE_NAMEN = {"uri", "Requires", "Ignorable", "ProgID", "progId", "classid",
                "typeface", "ascii", "hAnsi", "eastAsia", "cs", "PartName",
                "ContentType", "Extension",
                # OpenDocument: Sprache und Land einzeln (`fo:country="CH"`)
                "language", "country", "script", "language-asian", "country-asian",
                "language-complex", "country-complex", "font-name", "font-family",
                # Excel: Zellbezuege; «A1» ist auch eine Autobahn
                "r", "ref", "sqref", "spans", "activeCell", "topLeftCell"}

# Schluesselwoerter (`left`, `auto`, `dateTime`) stehen in `val` und `type`.
_SCHLUESSELWORT = re.compile(r"[a-z][A-Za-z]*")
_VAL_FREITEXT = {"alias", "tag", "name", "default", "helpText", "statusText",
                 "listEntry", "docVar", "lvlText", "category", "description",
                 "style", "styleId", "pStyle", "rStyle", "tblStyle", "basedOn",
                 "next", "link", "aliases", "result", "caption", "separator"}

# Laufnummern von Bildern, Absaetzen und Feldern: Office vergibt sie zufaellig
# und bis zehn Ziffern lang. `_ist_zahl` schuetzt nur bis acht, und
# `docPr id="[IDDOC_1]"` machte die Datei unlesbar (zweiter Befund vom 22.12.2026).
_LAUFNUMMER = re.compile(r"[-+]?[0-9A-Fa-f]+")

# Die Kopie einer Form als base64: entfaellt, siehe `attribute_ersetzen`.
FORMKOPIE = "gfxdata"


def _laufnummer(element: str, name: str, wert: str) -> bool:
    if name == "userId" or not _LAUFNUMMER.fullmatch(wert):
        return False
    return (name in ("id", "spid", "x", "y", "cx", "cy") or name.endswith("Id")
            or name.startswith("rsid")
            or (name == "val" and element not in _VAL_FREITEXT))


def feste_form(element: str, name: str, wert: str) -> bool:
    """Ob dieses Attribut nie einen Platzhalter bekommen darf."""
    return (name in _FESTE_NAMEN or _FESTE_FORM.fullmatch(wert) is not None
            or _laufnummer(element, name, wert)
            or (element == "font" and name == "name")
            or (name in ("val", "type") and element not in _VAL_FREITEXT
                and _SCHLUESSELWORT.fullmatch(wert) is not None))


def attr_ersetzt(text: str, wb: dict[str, str]) -> str | None:
    """Der Attributwert mit Platzhaltern, oder None, wenn kein Wert darin
    steht. Ohne Hervorhebung: ein Attribut kennt keine. Werte aus reinen
    Ziffern bleiben aussen vor (`_ohne_zahlen`).

    Ohne Tags traegt der Block hier eine Nummer: Auswahllisten, Textmarken,
    Formatvorlagen und Eigenschaften muessen verschiedene Namen haben, und
    zweimal derselbe Block macht die Datei ungueltig."""
    spannen = attr_spannen(text, wb)
    if not spannen:
        return None
    nummer = {ph: i for i, ph in enumerate(wb, 1)}
    aus, i = [], 0
    for a, b, ph in spannen:
        aus += [text[i:a], ph if schwarz.tags() else f"{schwarz.BLOCK}{nummer[ph]}"]
        i = b
    return "".join(aus) + text[i:]


def ziel_gueltig(ziel: str) -> str:
    """Ein Link-Ziel mit Platzhaltern als gueltige Adresse. Eckige Klammern im
    Rechnernamen (`https://[URL_1]/`) bedeuten IPv6, und Word lehnt dann die
    ganze Datei ab."""
    def auf(s: str) -> str:
        return quote(s, safe="%:/?#@!$&'()*+,;=~\\ ")
    m = re.match(r"([A-Za-z][\w+.-]*://)([^/?#]*)(.*)", ziel, re.S)
    if not m:
        return auf(ziel)
    rechner = m[2] if re.fullmatch(r"[\w.:@-]*", m[2], re.A) else "maskiert.invalid"
    return m[1] + rechner + auf(m[3])


def _anwenden(daten: bytes, aenderungen: list[tuple[int, int, bytes]]) -> bytes:
    """Von hinten nach vorne, damit die Lagen davor gueltig bleiben. Zwei
    Aenderungen, die sich ueberschneiden, sind ein Fehler der Karte."""
    reihe = sorted(aenderungen, key=lambda x: (x[0], x[1]), reverse=True)
    grenze = len(daten) + 1
    for a, b, _ in reihe:
        if b > grenze:
            raise Abbruch("Zwei Aenderungen ueberschneiden sich",
                          schluessel="docx_karte")
        grenze = a
    # In einem Zug: je Aenderung neu zusammengesetzt, kopierte eine Tabelle mit
    # 50 000 Zellen ihre Megabytes fuenfzigtausendmal.
    stuecke, bis = [], 0
    for a, b, neu in reversed(reihe):
        stuecke += [daten[bis:a], neu]
        bis = b
    return b"".join(stuecke) + daten[bis:]
