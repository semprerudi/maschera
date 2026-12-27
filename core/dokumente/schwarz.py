"""Platzhalter schwarz hinterlegt (seit 3.0.0).

In Word und PowerPoint steht ein Platzhalter in einem eigenen Lauf mit
schwarzer Texthervorhebung und weisser Schrift, damit man in der maskierten
Datei sofort sieht, was ersetzt wurde. Weiss und nicht «automatisch»: eine
ausdruecklich schwarz gesetzte Schrift waere auf Schwarz unsichtbar.

Ein Textelement mit Platzhaltern wird dazu an den Platzhaltern geteilt:
der Lauf wird geschlossen und mit derselben Formatierung neu geoeffnet. So
bleibt der Rest des Laufs, wie er war.

Ohne Tags (Haekchen in 02 aus, Feld `tags=0` an `/api/dokument`) steht statt
des Platzhalters ein fester Block `BLOCK`, schwarz auf Schwarz: echt
geschwaerzt, gleich lang fuer jeden Wert, damit die Laenge nichts verraet,
und nicht mehr umkehrbar. In PDF und Bildern bleibt der Balken ohne Schrift.
Der Schalter gilt fuer den ganzen Prozess; geschrieben wird je Auftrag in
einem eigenen Leseprozess (`leser.py`), der ihn vorher setzt.

`MARKE_AUF` und `MARKE_ZU` umschliessen einen Platzhalter im neuen Text,
bevor er zu Bytes wird. Beide Zeichen sind in XML 1.0 verboten und koennen
deshalb in keinem gelesenen Text stehen.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from typing import Any

from core.dokumente import xmlbaum
from core.dokumente.paket import lokal as _lokal

BLOCK = "\u2588" * 6
# Je Auftrag, nicht je Prozess: zwei Auftraege in zwei Faeden stoeren sich nicht.
_tags: ContextVar[bool] = ContextVar("tags", default=True)


def tags() -> bool:
    """Ob die Platzhalter in der Datei sichtbar sind."""
    return _tags.get()


def tags_setzen(an: bool) -> None:
    _tags.set(bool(an))


@contextmanager
def ohne_tags(aus: bool = True) -> Iterator[None]:
    """Fuer Pruefungen im selben Prozess: ohne Tags schreiben, danach zurueck."""
    marke = _tags.set(not aus)
    try:
        yield
    finally:
        _tags.reset(marke)


def anzeige(platzhalter: str) -> str:
    """Was in der Datei an der Stelle des Werts steht."""
    return platzhalter if tags() else BLOCK


def _schrift() -> str:
    """Weiss auf Schwarz mit Tags, ohne Tags Schwarz auf Schwarz."""
    return "FFFFFF" if tags() else "000000"


MARKE_AUF = "\x00"
MARKE_ZU = "\x01"

W_NS = ("http://schemas.openxmlformats.org/wordprocessingml/2006/main",
        "http://purl.oclc.org/ooxml/wordprocessingml/main")
A_NS = ("http://schemas.openxmlformats.org/drawingml/2006/main",
        "http://purl.oclc.org/ooxml/drawingml/main")

# Reihenfolge in `w:rPr` (CT_RPr): was nach `color` bzw. `highlight` kommt.
_W_NACH_COLOR = ("spacing", "w", "kern", "position", "sz", "szCs", "highlight",
                 "u", "effect", "bdr", "shd", "fitText", "vertAlign", "rtl", "cs",
                 "em", "lang", "eastAsianLayout", "specVanish", "oMath", "rPrChange")
_W_NACH_HIGHLIGHT = _W_NACH_COLOR[_W_NACH_COLOR.index("u"):]


_QUICKINFO = re.compile(rb"""\s+tooltip\s*=\s*(?:"[^"]*"|'[^']*')""")


@dataclass
class Lauf:
    """Ein Textelement in einem Lauf: Art (`w` oder `a`), Praefix der
    Elemente (`w:`) und die Formatierung des Laufs als Bytes. `folgt`: im
    selben Lauf steht noch etwas nach dem Textelement (Tabulator, Text)."""
    art: str
    praefix: str
    rpr: bytes
    folgt: bool = False


def _ns(tag: str) -> str:
    return tag[1:].split("}", 1)[0] if tag.startswith("{") else ""


def lauf(roh: bytes, t: Any) -> Lauf | None:
    """Der Lauf um ein Textelement `t`, oder None, wenn es keiner ist."""
    r = t.eltern
    if _lokal(t.tag) != "t" or r is None or _lokal(r.tag) != "r" or r.tag[:-1] != t.tag[:-1]:
        return None
    ns = _ns(t.tag)
    art = "w" if ns in W_NS else "a" if ns in A_NS else ""
    if not art:
        return None
    m = re.match(rb"<([^\s/>:]+:)?t[\s/>]", roh[t.a0:t.a1 + 1])
    praefix = (m.group(1) or b"").decode() if m else ""
    rpr = next((k for k in r.kinder if _lokal(k.tag) == "rPr"), None)
    folgt = r.kinder[-1] is not t
    if rpr is None:
        return Lauf(art, praefix, b"", folgt)
    # Die Kopie fuer die neuen Laeufe ohne `rPrChange`: sie truege den Namen
    # des Bearbeiters unmaskiert und dieselbe Nummer ein zweites Mal.
    aus, ab = b"", rpr.a0
    for k in rpr.kinder:
        if _lokal(k.tag) == "rPrChange":
            aus, ab = aus + roh[ab:k.a0], k.e1
        elif _lokal(k.tag).startswith("hlink"):
            # Die QuickInfo eines Links in PowerPoint: die Kopie truege den
            # unmaskierten Wert ein zweites Mal (24.12.2026).
            aus, ab = aus + roh[ab:k.a0] + _QUICKINFO.sub(b"", roh[k.a0:k.a1]), k.a1
    return Lauf(art, praefix, aus + roh[ab:rpr.e1], folgt)


def _w_schwarz(rpr: bytes, p: str) -> bytes:
    farbe = f'<{p}color {p}val="{_schrift()}"/>'
    hervor = f'<{p}highlight {p}val="black"/>'
    if not rpr or re.fullmatch(rb"<[^>]*/>", rpr):
        return f"<{p}rPr>{farbe}{hervor}</{p}rPr>".encode()
    s = rpr.decode("utf-8")
    kopf_ende = s.index(">") + 1
    fuss = s.rindex("<")
    innen = s[kopf_ende:fuss]
    # Nur die oberste Ebene, nicht die alte Formatierung in `rPrChange`.
    wechsel = innen.find(f"<{p}rPrChange")
    vorn, hinten = (innen, "") if wechsel < 0 else (innen[:wechsel], innen[wechsel:])
    vorn = re.sub(rf"<{re.escape(p)}(color|highlight)\b[^>]*/>", "", vorn)
    innen = vorn + hinten

    def einsetzen(text: str, neu: str, vor: tuple[str, ...]) -> str:
        # Erweiterungen (`w14:ligatures`) stehen am Schluss, auch nach `color`.
        lagen = [m.start() for m in [re.search(rf"<(?!/|{re.escape(p)})", text)] if m]
        lagen += [m.start() for n in vor
                 for m in [re.search(rf"<{re.escape(p)}{n}[\s/>]", text)] if m]
        i = min(lagen) if lagen else len(text)
        return text[:i] + neu + text[i:]

    innen = einsetzen(innen, farbe, _W_NACH_COLOR)
    innen = einsetzen(innen, hervor, _W_NACH_HIGHLIGHT)
    return (s[:kopf_ende] + innen + s[fuss:]).encode()


def _element_am_anfang(text: str, p: str, namen: tuple[str, ...]) -> tuple[str, str]:
    """Ein Element am Anfang von `text`, wenn es einen der Namen traegt:
    (Element, Rest)."""
    m = re.match(rf"<{re.escape(p)}({'|'.join(namen)})\b[^>]*?(/?)>", text)
    if not m:
        return "", text
    if m.group(2):
        return text[:m.end()], text[m.end():]
    ende = f"</{p}{m.group(1)}>"
    j = text.find(ende, m.end())
    if j < 0:
        return "", text
    return text[:j + len(ende)], text[j + len(ende):]


def _a_schwarz(rpr: bytes, p: str) -> bytes:
    fuellung = f'<{p}solidFill><{p}srgbClr val="{_schrift()}"/></{p}solidFill>'
    hervor = f'<{p}highlight><{p}srgbClr val="000000"/></{p}highlight>'
    if not rpr:
        return f"<{p}rPr>{fuellung}{hervor}</{p}rPr>".encode()
    s = rpr.decode("utf-8")
    if re.fullmatch(r"<[^>]*/>", s):
        return (s[:-2].rstrip() + f">{fuellung}{hervor}</{p}rPr>").encode()
    kopf_ende = s.index(">") + 1
    fuss = s.rindex("<")
    innen = s[kopf_ende:fuss]
    # CT_TextCharacterProperties: ln, Fuellung, Effekte, highlight, ...
    linie, innen = _element_am_anfang(innen, p, ("ln",))
    _, innen = _element_am_anfang(
        innen, p, ("noFill", "solidFill", "gradFill", "blipFill", "pattFill", "grpFill"))
    effekt, innen = _element_am_anfang(innen, p, ("effectLst", "effectDag"))
    alt_hervor, rest = _element_am_anfang(innen, p, ("highlight",))
    innen = rest if alt_hervor else innen
    return (s[:kopf_ende] + linie + fuellung + effekt + hervor + innen + s[fuss:]).encode()


def schwarz_rpr(l: Lauf) -> bytes:
    return _w_schwarz(l.rpr, l.praefix) if l.art == "w" else _a_schwarz(l.rpr, l.praefix)


def hat_marke(text: str) -> bool:
    return MARKE_AUF in text


def ohne_marke(text: str) -> str:
    return text.replace(MARKE_AUF, "").replace(MARKE_ZU, "")


def stuecke(text: str) -> list[tuple[str, bool]]:
    """Der Text in Stuecke zerlegt: (Text, ist Platzhalter)."""
    aus: list[tuple[str, bool]] = []
    for teil in re.split(f"({MARKE_AUF}[^{MARKE_ZU}]*{MARKE_ZU})", text):
        if teil.startswith(MARKE_AUF):
            aus.append((teil[1:-1], True))
        elif teil:
            aus.append((teil, False))
    return aus


def geteilt(text: str, l: Lauf) -> tuple[bytes, bool]:
    """Der neue Inhalt eines Textelements: der Text bis zum ersten
    Platzhalter bleibt im alten Element, danach je Stueck ein eigener Lauf.
    Zweiter Wert: ob das alte Element `xml:space="preserve"` braucht."""
    p = l.praefix
    zu = f"</{p}t></{p}r>"
    leer = ' xml:space="preserve"' if l.art == "w" else ""
    teile = stuecke(text)
    erst = "" if not teile or teile[0][1] else teile.pop(0)[0]
    aus = [xmlbaum.maskieren(erst)]
    # Endet das Element auf einen Platzhalter und geht der Lauf danach weiter
    # («Name<Tab>Rest» in einem Lauf), bekaeme der Rest die schwarze
    # Formatierung und waere ohne Tags unlesbar: noch ein Lauf wie vorher.
    if l.folgt and teile and teile[-1][1]:
        teile.append(("", False))
    schwarz = schwarz_rpr(l).decode("utf-8")
    normal = l.rpr.decode("utf-8")
    for t, platzhalter in teile:
        aus.append(f"{zu}<{p}r>{schwarz if platzhalter else normal}<{p}t{leer}>")
        aus.append(xmlbaum.maskieren(t))
    # Das letzte Stueck schliesst das alte `</w:t></w:r>`.
    return "".join(aus).encode(), erst != erst.strip()
