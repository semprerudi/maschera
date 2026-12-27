"""Werte in Formeln, Zahlenformaten und Diagrammen, ohne sie zu zerstoeren.

Ein Platzhalter hat eckige Klammern, und die bedeuten in einer Excel-Formel
eine fremde Mappe, in einem Zahlenformat eine Farbe oder Waehrung. Bis
3.1.0-test.6 wurde aus `Daten!$A$12` mit der Hausnummer «12» im Woerterbuch
`Daten!$A$[BUILDINGNUM_1]`, aus `[$-de-CH]` `[$-de-[COUNTRY_1]]`, und aus der
Zahl 12 in einem Diagramm ein Text. Excel meldet dann eine defekte Datei.
Gefunden am 22.12.2026 bei der Suche nach Geschwistern des Word-Fehlers.
"""

from __future__ import annotations

import re

from core.dokumente import schwarz, xmlbaum
from core.dokumente.karte import _anwenden, attr_ersetzt, attr_spannen
from core.textform import wert_spannen

# Formeln als Text eines Elements, in Excel und in Diagrammen.
ELEMENTE = {"f", "definedName", "formula", "formula1", "formula2",
            "calculatedColumnFormula", "totalsRowFormula", "sqref"}
FEHLER = "#REF!"
# Was vor einem Blattnamen ohne Anfuehrungszeichen stehen darf. OpenDocument
# schreibt im selben Bezug noch einen Punkt davor: `[.Lohn.A1:.Lohn.A9]`.
VOR_BLATT = r"(?<![\w.'])"
VOR_BLATT_ODF = rf"(?:{VOR_BLATT}|(?<=[\[:]\.))"
_LITERAL = re.compile(r'("(?:[^"]|"")*")')
# Zellbezuege, ganze Zeilen und Spalten: `$A$12`, `1:1`, `$A:$B`.
_BEZUG = re.compile(r"(?<![\w$])(?:\$?[A-Z]{1,3}\$?\d{1,7}(?![\w(])"
                    r"|\$?\d{1,7}:\$?\d{1,7}(?!\w)|\$?[A-Z]{1,3}:\$?[A-Z]{1,3}(?!\w))")


def getarnt(text: str) -> str:
    """Der Text mit Leerzeichen statt der Zellbezuege, gleich lang. In
    Zeichenketten bleibt alles stehen: dort ist «A1» Text."""
    return "".join(t if i % 2 else _BEZUG.sub(lambda m: " " * len(m[0]), t)
                   for i, t in enumerate(_LITERAL.split(text)))


def ersetzt(text: str, wb: dict[str, str]) -> str | None:
    """Die Formel ohne Werte. In Zeichenketten steht der Platzhalter; ein
    Wert ausserhalb (Name eines Bereichs, Zahl) macht sie unbrauchbar: None."""
    aus = []
    for i, t in enumerate(_LITERAL.split(text)):
        if i % 2:
            a = 0
            neu = ""
            for von, bis, ph in wert_spannen(t, wb, leerraum=True):
                neu += t[a:von] + schwarz.anzeige(ph)
                a = bis
            aus.append(neu + t[a:])
        elif wert_spannen(getarnt(t), wb, leerraum=True) or attr_spannen(getarnt(t), wb):
            return None
        else:
            aus.append(t)
    return "".join(aus)


def bezug_ersetzt(text: str, wb: dict[str, str]) -> str:
    """Wie `ersetzt`, fuer Bereiche und Sprungziele: ein Wert ausserhalb der
    Zellbezuege bekommt den Platzhalter ohne Klammern."""
    aus, a = "", 0
    for von, bis, ph in wert_spannen(getarnt(text), wb, leerraum=True):
        aus += text[a:von] + schwarz.anzeige(ph).strip("[]")
        a = bis
    return aus + text[a:]


def zahlenformat(text: str, wb: dict[str, str]) -> str:
    """Nur in den Zeichenketten eines Zahlenformats steht freier Text."""
    return "".join((attr_ersetzt(t, wb) or t) if i % 2 else t
                   for i, t in enumerate(_LITERAL.split(text)))


# OpenDocument: Formatvorlagen und Verweise darauf muessen XML-Namen sein.
_STILVERWEIS = re.compile(r"(^|-)style-name$|^(page-layout|master-page)-name$")
_STILELEMENT = re.compile(r"opendocument.*\}(style|[\w-]*-style|list-style|master-page|page-layout"
                          r"|font-face|gradient|hatch|marker|stroke-dash|fill-image)$")
# Namen, die das Programm vergibt: `P1`, `Tabelle1.A1`.
_AUTOSTIL = re.compile(r"[A-Za-z]{1,4}\d+|[\w-]+\.[A-Z]{1,3}\d*")
_BEZUGSATTRIBUT = re.compile(r"address|range|formula|condition|^location$|^textlink$")


def stilname(tag: str, name: str) -> bool:
    """Ob dieses Attribut eine Formatvorlage von OpenDocument benennt."""
    return _STILVERWEIS.search(name) is not None or (
        name == "name" and _STILELEMENT.search(tag) is not None)


def autostil(tag: str, name: str, wert: str) -> bool:
    return stilname(tag, name) and _AUTOSTIL.fullmatch(wert) is not None


def pruefbar(element: str, text: str) -> str:
    """Was die Nachlese in diesem Element oder Attribut als freien Text lesen
    soll."""
    if element == "formatCode":
        return " ".join(_LITERAL.findall(text))
    if element == "currency-symbol":        # `CHF` in einem Zahlenformat
        return ""
    return getarnt(text) if element in ELEMENTE or _BEZUGSATTRIBUT.search(element) else text


def diagramm(daten: bytes, wb: dict[str, str]) -> bytes:
    """Ein Diagramm nach dem Ersetzen: ein Zahlenpunkt, der jetzt ein
    Platzhalter ist, faellt weg (Text ist dort ungueltig, eine Luecke nicht),
    und Bezuege, die einen Wert nennen, zeigen ins Leere."""
    if b"/chart" not in daten:
        return daten
    aenderungen = []
    for k in xmlbaum.lesen(daten).iter():
        name = k.tag.rsplit("}", 1)[-1]
        if "/chart" not in k.tag or k.kinder or not k.text:
            continue
        if name == "f" and "!" in k.text:
            if (neu := ersetzt(k.text, wb)) != k.text:
                aenderungen.append((k.a1, k.e0, xmlbaum.maskieren(neu or FEHLER).encode()))
        elif name == "formatCode":
            if (neu := zahlenformat(k.text, wb)) != k.text:
                aenderungen.append((k.a1, k.e0, xmlbaum.maskieren(neu).encode()))
        elif name == "v" and k.eltern is not None and k.eltern.eltern is not None \
                and k.eltern.eltern.tag.rsplit("}", 1)[-1] in ("numCache", "numLit"):
            try:
                float(k.text)
            except ValueError:
                if "[" in k.text or schwarz.BLOCK in k.text:
                    aenderungen.append((k.eltern.a0, k.eltern.e1, b""))
    return _anwenden(daten, aenderungen) if aenderungen else daten
