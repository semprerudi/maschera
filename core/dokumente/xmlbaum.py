"""Ein XML-Baum, der weiss, wo jedes Element in den Bytes steht (seit 3.0.0).

Teil von `core/dokumente/`. Gebraucht vom direkten Maskieren der Bueroformate
(`docx_maske.py`): dort wird nicht neu geschrieben, sondern nur der Inhalt
einzelner Textelemente in den ORIGINALBYTES ersetzt.

⚠️ Warum nicht `xml.etree` lesen und wieder schreiben: ElementTree benennt
die Praefixe um (`ns0:` statt `w:`) und laesst Namensraeume weg, die nur in
`mc:Ignorable` genannt sind. Word meldet eine solche Datei als beschaedigt.
Was hier nicht ersetzt wird, bleibt Byte fuer Byte, wie es war.

Die Knoten verhalten sich fuer die Leser wie `xml.etree.ElementTree.Element`
(`tag`, `attrib`, `get`, `text`, `tail`, `find`, Iteration ueber die Kinder),
damit `docx.py` denselben Text liefert wie beim Einlesen. Dazu die Lage in
den Bytes:

    a0          a1                 e0           e1
    <w:t a="1"> Inhalt des Elements </w:t>
    ^ Start     ^ nach dem Starttag ^ Endtag     ^ danach

Bei einem leeren Element (`<w:t/>`) ist `a1 == e0 == e1`.

⚠️ Keine DTD, keine Entities: wer diesen Baum baut, hat die Bytes vorher mit
derselben Suche geprueft wie `docx.py` (`_DTD`). Hier wird es noch einmal
verlangt, damit kein zweiter Aufrufer es vergisst.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from typing import Any
from xml.parsers import expat

from core.hinweise import Abbruch

_DTD = re.compile(rb"<!DOCTYPE|<!ENTITY", re.IGNORECASE)


class Knoten:
    """Ein Element mit Lage in den Bytes. Schnittstelle wie ElementTree."""

    __slots__ = ("tag", "attrib", "kinder", "text", "tail", "a0", "a1", "e0",
                 "e1", "eltern")

    def __init__(self, tag: str, attrib: dict[str, str], a0: int,
                 eltern: Knoten | None) -> None:
        self.tag = tag
        self.attrib = attrib
        self.kinder: list[Knoten] = []
        self.text: str | None = None
        self.tail: str | None = None
        self.a0 = a0
        self.a1 = a0
        self.e0 = a0
        self.e1 = a0
        self.eltern = eltern

    def __iter__(self) -> Iterator[Knoten]:
        return iter(self.kinder)

    def __len__(self) -> int:
        return len(self.kinder)

    def get(self, name: str, vorgabe: Any = None) -> Any:
        return self.attrib.get(name, vorgabe)

    def find(self, tag: str) -> Knoten | None:
        return next((k for k in self.kinder if k.tag == tag), None)

    def iter(self) -> Iterator[Knoten]:
        """Alle Knoten unter und mit diesem, in Dokumentreihenfolge, ohne
        Rekursion."""
        stapel = [self]
        while stapel:
            k = stapel.pop()
            yield k
            stapel.extend(reversed(k.kinder))


def _tag_ende(roh: bytes, i: int) -> int:
    """Die Stelle nach dem `>` des Tags, der bei `i` beginnt. Beachtet
    Anfuehrungszeichen: in einem Attributwert darf `>` unmaskiert stehen."""
    zitat = 0
    n = len(roh)
    while i < n:
        c = roh[i]
        if zitat:
            if c == zitat:
                zitat = 0
        elif c in (0x22, 0x27):     # " und '
            zitat = c
        elif c == 0x3E:             # >
            return i + 1
        i += 1
    raise Abbruch("Ein Tag endet nicht", schluessel="docx_xml")


def lesen(roh: bytes) -> Knoten:
    """Bytes zu Baum. Nur UTF-8: Word schreibt nichts anderes, und die
    Byte-Lagen gelten nur fuer die Bytes, die gelesen wurden."""
    if _DTD.search(roh.replace(b"\0", b"")):
        raise Abbruch("Ein Teil erklaert eine DTD", schluessel="docx_dtd")
    if roh[:2] in (b"\xff\xfe", b"\xfe\xff") or b"\0" in roh[:4]:
        raise Abbruch("Ein Teil ist nicht in UTF-8 gespeichert",
                      schluessel="docx_kodierung")
    p = expat.ParserCreate("utf-8", namespace_separator="}")
    p.SetParamEntityParsing(expat.XML_PARAM_ENTITY_PARSING_NEVER)
    p.buffer_text = True
    wurzel: list[Knoten] = []
    stapel: list[Knoten] = []
    puffer: list[str] = []
    # Wohin der gesammelte Text gehoert: `text` des offenen Knotens oder
    # `tail` des zuletzt geschlossenen (wie ElementTree).
    letzter: list[tuple[Knoten, str] | None] = [None]

    def name(n: str) -> str:
        return "{" + n if "}" in n else n

    def abgeben() -> None:
        if puffer and letzter[0] is not None:
            k, feld = letzter[0]
            setattr(k, feld, (getattr(k, feld) or "") + "".join(puffer))
        puffer.clear()

    def start(n: str, attrs: dict[str, str]) -> None:
        abgeben()
        a0 = p.CurrentByteIndex
        k = Knoten(name(n), {name(a): v for a, v in attrs.items()}, a0,
                   stapel[-1] if stapel else None)
        k.a1 = _tag_ende(roh, a0)
        if stapel:
            stapel[-1].kinder.append(k)
        else:
            wurzel.append(k)
        stapel.append(k)
        letzter[0] = (k, "text")

    def ende(n: str) -> None:
        abgeben()
        k = stapel.pop()
        if roh[k.a1 - 2:k.a1] == b"/>":
            k.e0 = k.e1 = k.a1
        else:
            k.e0 = p.CurrentByteIndex
            k.e1 = _tag_ende(roh, k.e0)
        letzter[0] = (k, "tail")

    def zeichen(t: str) -> None:
        puffer.append(t)

    p.StartElementHandler = start
    p.EndElementHandler = ende
    p.CharacterDataHandler = zeichen
    try:
        p.Parse(roh, True)
    except expat.ExpatError:
        raise Abbruch("Ein Teil ist kein lesbares XML", schluessel="docx_xml")
    if not wurzel:
        raise Abbruch("Ein Teil ist leer", schluessel="docx_xml")
    return wurzel[0]


def _kommentare(roh: bytes) -> list[tuple[int, int, str]]:
    """Jeder XML-Kommentar als (Anfang, Ende, Text) in Bytes. Liest sich der
    Teil nicht, keiner: dann liest ihn auch sonst niemand als XML."""
    p = expat.ParserCreate("utf-8")
    p.SetParamEntityParsing(expat.XML_PARAM_ENTITY_PARSING_NEVER)
    aus: list[tuple[int, int, str]] = []

    def kommentar(text: str) -> None:
        a = p.CurrentByteIndex
        aus.append((a, roh.index(b"-->", a + 4) + 3, text))

    p.CommentHandler = kommentar
    try:
        p.Parse(roh, True)
    except (expat.ExpatError, ValueError):
        return []
    return aus


def kommentare(roh: bytes) -> list[str]:
    """Der Text jedes XML-Kommentars, fuer die Nachlese."""
    return [t for _, _, t in _kommentare(roh)]


def ohne_kommentare(roh: bytes) -> bytes:
    """Der Teil ohne XML-Kommentare. Kein Office-Programm liest sie, aber sie
    reisen mit der Datei (Gegenpruefung Gemini 20.12.2026, G5: ein Name in
    einem Kommentar blieb still stehen)."""
    stellen = _kommentare(roh)
    for a, b, _ in reversed(stellen):
        roh = roh[:a] + roh[b:]
    return roh


def maskieren(text: str) -> str:
    """Text fuer den Inhalt eines Elements."""
    return (text.replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;"))


def attr_maskieren(text: str) -> str:
    return maskieren(text).replace('"', "&quot;").replace("'", "&apos;")


def attr_lage(roh: bytes, k: Knoten, name: str) -> tuple[int, int] | None:
    """Wo der WERT des Attributs mit dem lokalen Namen `name` im Starttag von
    `k` steht (ohne Anfuehrungszeichen). Die Attribute werden der Reihe nach
    gelesen, damit kein Treffer mitten in einem anderen Wert liegt; ein
    Praefix vor dem Namen ist erlaubt."""
    tag = roh[k.a0:k.a1]
    m = _NAME.match(tag)
    i = m.end() if m else len(tag)
    while True:
        a = _ATTR.match(tag, i)
        if a is None:
            return None
        if a.group(1).rsplit(b":", 1)[-1] == name.encode():
            return k.a0 + a.start(2) + 1, k.a0 + a.end(2) - 1
        i = a.end()


_NAME = re.compile(rb"<[^\s/>]+")
_ATTR = re.compile(rb"\s+([^\s=/>]+)\s*=\s*(\"[^\"]*\"|'[^']*')")
