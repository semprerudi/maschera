"""Word direkt maskieren: die Platzhalter in die Datei, Formatierung bleibt
(seit 3.0.0, P30-2).

Teil von `core/dokumente/`. Zwei Schritte, beide im Leseprozess (`leser.py`),
weil beide unbekanntes XML lesen; dazwischen laeuft die Kette im Dienst:

1. `lesetext(roh)`: der Text, den die Kette sieht. Vorne steht der Text des
   Dokumentkoerpers, Zeichen fuer Zeichen wie beim Einlesen (`docx_teiltext`,
   dieselbe Funktion); dahinter, je durch eine Leerzeile getrennt, alles, was
   sonst noch Text traegt: Kopf- und Fusszeilen, Fuss- und Endnoten,
   Kommentare, die Ersatzfassung von Textfeldern (`mc:Fallback`), geloeschter
   Text der Aenderungsverfolgung, Feldbefehle, Alternativtexte, SmartArt,
   Diagrammbeschriftungen und Link-Adressen. So bekommt derselbe Name im
   Briefkopf und im Text denselben Platzhalter, und das Woerterbuch ist eines.

2. `schreiben(roh, spannen)`: dieselbe Karte noch einmal gebaut (sie haengt
   nur an den Bytes), dann wird in den Originalbytes nur der Inhalt der
   betroffenen Textelemente ersetzt. Der Platzhalter steht im ersten Lauf, den
   der Wert beruehrt, und traegt dessen Formatierung; die uebrigen Zeichen des
   Werts fallen weg. Alles andere bleibt Byte fuer Byte.

Ohne Erkennung, aber immer entfernt oder geleert: Autor, Firma und die
anderen Dokumenteigenschaften, Autoren und Kuerzel der Kommentare und der
Aenderungsverfolgung, Dokumentvariablen, Datenbindungen samt ihren Daten
(`customXml`, sonst schriebe Word beim Oeffnen den Klartext zurueck in das
gebundene Feld), das Vorschaubild der ersten Seite und der Ordner der
Dokumentvorlage.

Bilder (seit 3.0.0): PNG und JPEG liest die Texterkennung (`ocr.py`). Ihr
Text kommt als eigener Abschnitt ans Ende des Lesetexts, sodass ein Name auf
einem eingefuegten Ausweis oder Briefkopf denselben Platzhalter bekommt wie
im Text. Beim Schreiben wird jeder Wert im Bild selbst geschwaerzt, mit
demselben Werkzeug wie beim PDF (schwarzer Balken, der Platzhalter weiss
darauf, Bildpunkte darunter ersetzt), und das Bild wird in seinem Format neu
geschrieben, ohne seine Angaben (EXIF). Danach liest die Texterkennung das
neue Bild nach; steht ein Wert noch darin, meldet es `nachlese.befund`. Ein Bild
ohne Wert bleibt Byte fuer Byte.

Was nicht maskiert werden kann, wird gemeldet, nicht verschwiegen: Bilder
ohne erkannten Text (Fotos, Unterschriften) und in anderen Formaten,
eingebettete Dateien (auch die Tabellen hinter Diagrammen), Makros.
"""

from __future__ import annotations

import io
import posixpath
import re
import zipfile
from dataclasses import dataclass, field
from typing import Any

from core.dokumente import docx as dx
from core.dokumente import nachlese, ocr, schwarz, xmlbaum
from core.dokumente.paket import Paket
from core.dokumente.paket import lokal as _lokal
from core.hinweise import Abbruch, Hinweis, hinweis
from core.textform import absaetze_straffen, straffen_mit_karte, wert_spannen

W = dx.W
W_STRICT = dx.W_STRICT
MC_FALLBACK = dx.MC + "Fallback"
XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"

# Die Wurzeln der Teile, die WordprocessingML-Absaetze tragen.
_WORDTEILE = {"document", "hdr", "ftr", "footnotes", "endnotes", "comments",
              "glossaryDocument"}
# Text in anderen Teilen (SmartArt, Formen, Formeln, Diagramme): nach lokalem
# Namen und Namensraum. `c:v` sind die zwischengespeicherten Werte eines
# Diagramms, dort stehen Beschriftungen wie Namen.
_TEXT_ANDERS = set(dx.TEXT_ANDERS) | {
    "{http://schemas.openxmlformats.org/drawingml/2006/chart}v",
    "{http://purl.oclc.org/ooxml/drawingml/chart}v"}
# Im Word-Teil: verborgener Text, der nicht in den gelesenen Text eingeht.
_VERBORGEN = ("delText", "instrText")
# Attribute mit freiem Text, die mitmaskiert werden (Alternativtexte, einfache
# Felder).
_ATTR_TEXT = {"docPr": ("descr", "title", "name"), "fldSimple": ("instr",)}
# Attribute mit Namen von Personen: ersetzt, nicht erkannt.
_PERSONENATTR = {"author": "MASCHERA", "initials": "M", "userId": ""}
# Eigenschaften, die bleiben: Daten und Zaehler sagen nichts ueber Personen.
_EIGENSCHAFT_BLEIBT = {"created", "modified", "revision", "TotalTime", "Pages",
                       "Words", "Characters", "Lines", "Paragraphs",
                       "CharactersWithSpaces", "DocSecurity", "ScaleCrop",
                       "LinksUpToDate", "SharedDoc", "HyperlinksChanged",
                       "AppVersion", "Application",
                       # PowerPoint und Excel (seit 3.0.0-test.26): Zaehler
                       # wie die von Word. Leer waren sie ungueltig, und
                       # PowerPoint oeffnete die Datei nicht mehr
                       # (Rueckmeldung 15.12.2026).
                       "Slides", "Notes", "HiddenSlides", "MMClips"}
# Typen, die nicht leer sein duerfen (xsd:int, xsd:boolean, xsd:dateTime).
# Leer macht die Datei ungueltig; geleert wird deshalb zu einem neutralen
# Wert. In `app.xml` bleiben Zahlen ganz: es sind Zaehler (Folien je
# Abschnitt), und `HeadingPairs` muss zu `TitlesOfParts` passen.
_VT_ZAHL = {"i1", "i2", "i4", "i8", "int", "ui1", "ui2", "ui4", "ui8", "uint",
            "r4", "r8", "decimal", "cy", "error"}
_DATUM_NEUTRAL = b"1970-01-01T00:00:00Z"
_ODF_NEUTRAL = {"float": b"0", "percentage": b"0", "currency": b"0",
                "date": b"1970-01-01", "time": b"PT0S", "boolean": b"false"}


def _neutral(teil: str, name: str) -> bytes | None:
    """Was statt des Inhalts hineinkommt; None heisst: bleibt stehen."""
    if name in ("filetime", "date", "lastPrinted"):
        return _DATUM_NEUTRAL
    if name in _VT_ZAHL:
        return None if teil.lower().endswith("app.xml") else b"0"
    if name == "bool":
        return None if teil.lower().endswith("app.xml") else b"false"
    return b""
_TRENNER = set("\n\t -")
_THUMB = re.compile(r"^docprops/thumbnail\.[a-z]+$")
# Alles unter `customXml/` ausser den Beziehungen: Daten der Bindungen und
# eigene Teile eines Programms. Bis 12.12.2026 nur `item*.xml`
# (Gegenpruefung G3).
_CUSTOMXML = re.compile(r"^customxml/(?!_rels/).*\.xml$")
# Teile, die als XML nachgelesen werden.
# Was die Gesamtnachlese liest. `.svg` seit 3.0.0 (Gegenlese R3): Text in
# einem SVG-Bild blieb sonst stehen, ohne dass es jemand sah.
_XMLTEILE = (".xml", ".rels", ".vml", ".svg")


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


def _w(wurzel: Any) -> str:
    return W_STRICT if wurzel.tag.startswith(W_STRICT) else W


def _preserve_bei(roh: bytes, k: Any, w: str) -> int:
    """Nur Textelemente von WordprocessingML verwerfen Leerzeichen am Rand
    ohne `xml:space`; DrawingML behaelt sie."""
    if not k.tag.startswith(w) or k.get(XML_SPACE) == "preserve":
        return -1
    m = re.match(rb"<[^\s/>]+", roh[k.a0:k.a1])
    return k.a0 + (m.end() if m else 0)


def _ausrichten(text: str, knoten: list[Any], teil: str, roh: bytes,
                w: str) -> list[Stelle]:
    """Die Textelemente in der Reihenfolge, in der der Leser sie verwendet
    hat, im Text wiederfinden. Zwischen zwei Elementen stehen nur Trenner, die
    der Leser selbst setzt (Umbruch, Tabulator, Leerzeichen, Bindestrich).
    Findet sich ein Element nicht so, stimmt die Karte nicht: Abbruch statt
    einer Datei, in der ein Wert an der falschen Stelle ersetzt wuerde."""
    stellen, pos = [], 0
    for k in knoten:
        t = k.text or ""
        vorn = hinten = ""
        i = _finden(text, t, pos)
        if i < 0:
            # Der Leser streift den Rand einer Tabellenzelle ab (Meldung
            # 21.12.2026: eine Word-Datei mit Leerzeichen am Zellenrand gab es
            # nur noch als Text). Der Rest des Elements muss dann genau dort
            # stehen; der abgestreifte Leerraum bleibt in der Datei.
            kern = t.strip()
            vorn = t[:len(t) - len(t.lstrip())]
            hinten = t[len(t.rstrip()):]
            i = _finden(text, kern, pos) if kern else pos
            t = kern
        if i < 0:
            raise Abbruch("Word-Datei: Text und Datei passen nicht zusammen",
                          schluessel="docx_karte")
        stellen.append(Stelle(teil, k.a1, k.e0, t, i,
                              preserve_bei=_preserve_bei(roh, k, w),
                              lauf=schwarz.lauf(roh, k), vorn=vorn, hinten=hinten))
        pos = i + len(t)
    return stellen


def _finden(text: str, t: str, pos: int) -> int:
    """Wo `t` nach `pos` steht, wenn dazwischen nur Trenner des Lesers liegen;
    sonst -1."""
    i = text.find(t, pos)
    if i < 0 or any(c not in _TRENNER for c in text[pos:i]):
        return -1
    return i


def _gefuehrt(wurzel: Any, w: str, roh: bytes, teil: str
              ) -> tuple[str, list[Stelle]]:
    """Text eines Teils mit dem Leser von `docx.py`, dazu die Stellen."""
    dx.SPUR = []
    try:
        text, _ = dx.docx_teiltext(wurzel, w, set())
        spur = dx.SPUR
    finally:
        dx.SPUR = None
    return text, _ausrichten(text, spur, teil, roh, w)


def _zeilen(teile: list[list[Any]], teil: str, roh: bytes, w: str,
            attr: str | None = None) -> tuple[str, list[Stelle]]:
    """Je Gruppe eine Zeile aus den Texten der Knoten (oder eines Attributs)."""
    zeilen: list[str] = []
    stellen: list[Stelle] = []
    pos = 0
    for gruppe in teile:
        zeile = ""
        for k in gruppe:
            if attr is None:
                t = k.text or ""
                st = Stelle(teil, k.a1, k.e0, t, pos + len(zeile),
                            preserve_bei=_preserve_bei(roh, k, w))
            else:
                lage = xmlbaum.attr_lage(roh, k, attr)
                if lage is None:
                    continue
                t = _attr_wert(k, attr)
                st = Stelle(teil, lage[0], lage[1], t, pos + len(zeile),
                            attr=True)
            if t:
                stellen.append(st)
                zeile += t
        if zeile.strip():
            zeilen.append(zeile)
            pos += len(zeile) + 1
        else:
            stellen = [s for s in stellen if s.pos < pos]
    return "\n".join(zeilen), stellen


def _attr_wert(k: Any, name: str) -> str:
    for a, v in k.attrib.items():
        if _lokal(a) == name:
            return str(v)
    return ""


def _wordteil(karte: Karte, teil: str, roh: bytes, wurzel: Any,
              koerper: bool) -> None:
    w = _w(wurzel)
    gedeckt: set[int] = set()

    def nimm(text: str, stellen: list[Stelle]) -> None:
        for s in stellen:
            gedeckt.add(s.a if not s.attr else -s.a)
        karte.abschnitt(text, stellen)

    if koerper:
        body = wurzel.find(w + "body")
        if body is not None:
            text, stellen = _gefuehrt(body, w, roh, teil)
            nimm(text, stellen)
            karte.koerper = len(karte.text)
    else:
        nimm(*_gefuehrt(wurzel, w, roh, teil))
    # Die Ersatzfassung von Textfeldern liest der Leser nicht (sonst stuende
    # der Text doppelt da). Sie traegt denselben Text und wird ebenso ersetzt.
    for fb in (k for k in wurzel.iter() if k.tag == MC_FALLBACK):
        nimm(*_gefuehrt(fb, w, roh, teil))
    # Geloeschter Text und Feldbefehle: je Absatz eine Zeile.
    absaetze = [k for k in wurzel.iter() if k.tag == w + "p"]
    for name in _VERBORGEN:
        gruppen = []
        for p in absaetze:
            gruppe = []
            stapel = list(reversed(p.kinder))
            while stapel:
                k = stapel.pop()
                if k.tag == w + "p":
                    continue
                if k.tag == w + name:
                    gruppe.append(k)
                stapel.extend(reversed(k.kinder))
            gruppen.append(gruppe)
        nimm(*_zeilen(gruppen, teil, roh, w))
    for k in wurzel.iter():
        namen = _ATTR_TEXT.get(_lokal(k.tag))
        for n in namen or ():
            if _attr_wert(k, n).strip():
                nimm(*_zeilen([[k]], teil, roh, w, attr=n))
    _rest(karte, teil, roh, wurzel, w, gedeckt)


def _rest(karte: Karte, teil: str, roh: bytes, wurzel: Any, w: str,
          gedeckt: set[int]) -> None:
    """Jedes Textelement, das noch keine Stelle hat, als eigene Zeile. Die
    Sicherung dafuer, dass ein Ort, an den oben niemand gedacht hat, nicht
    unmaskiert in der Datei bleibt."""
    ziele = {w + "t", w + "delText", w + "instrText"} | _TEXT_ANDERS
    uebrig = [[k] for k in wurzel.iter()
              if k.tag in ziele and k.a1 not in gedeckt and (k.text or "").strip()]
    if uebrig:
        karte.abschnitt(*_zeilen(uebrig, teil, roh, w))


def _anderer_teil(karte: Karte, teil: str, roh: bytes, wurzel: Any) -> None:
    """SmartArt, Formen, Diagramme: je Absatz (`a:p`) eine Zeile, dann der
    Rest."""
    gruppen = []
    gedeckt: set[int] = set()
    for p in (k for k in wurzel.iter() if _lokal(k.tag) == "p"):
        gruppe = []
        stapel = list(reversed(p.kinder))
        while stapel:
            k = stapel.pop()
            if _lokal(k.tag) == "p":
                continue
            if k.tag in _TEXT_ANDERS:
                gruppe.append(k)
            stapel.extend(reversed(k.kinder))
        gruppen.append(gruppe)
    text, stellen = _zeilen(gruppen, teil, roh, W)
    gedeckt.update(s.a for s in stellen)
    karte.abschnitt(text, stellen)
    _rest(karte, teil, roh, wurzel, W, gedeckt)


def _personen(karte: Karte, teil: str, roh: bytes, wurzel: Any) -> None:
    """Autoren, Kuerzel, Benutzerkennungen ersetzen; Datenbindungen und
    Dokumentvariablen leeren."""
    for k in wurzel.iter():
        for a in list(k.attrib):
            ersatz = _PERSONENATTR.get(_lokal(a))
            if ersatz is None or k.attrib[a] == ersatz:
                continue
            lage = xmlbaum.attr_lage(roh, k, _lokal(a))
            if lage is not None:
                karte.aendern(teil, lage[0], lage[1], ersatz.encode())
        name = _lokal(k.tag)
        if name == "dataBinding":
            karte.aendern(teil, k.a0, k.e1, b"")
        elif name == "docVar":
            lage = xmlbaum.attr_lage(roh, k, "val")
            if lage is not None:
                karte.aendern(teil, lage[0], lage[1], b"")


def _leeren(karte: Karte, teil: str, wurzel: Any,
            bleibt: set[str] = frozenset()) -> None:  # type: ignore[assignment]
    """Den Text aller Blaetter leeren (Eigenschaften, Daten der Bindungen).

    Zahlen, Ja/Nein und Daten werden nicht leer, sondern neutral
    (`_neutral`): ein leeres `<vt:i4/>` oder `<Slides></Slides>` ist
    ungueltig, und PowerPoint verweigerte die ganze Datei.
    """
    for k in wurzel.iter():
        name = _lokal(k.tag)
        if k.kinder or not k.a1 < k.e0 or name in bleibt:
            continue
        if teil.lower().startswith("docprops/"):
            neu = _neutral(teil, name)
        elif name == "user-defined":
            # OpenDocument: der Typ steht im Attribut `meta:value-type`.
            art = next((v for a, v in k.attrib.items() if a.endswith("}value-type")), "")
            neu = _ODF_NEUTRAL.get(art, b"")
        else:
            neu = b""
        if neu is not None:
            karte.aendern(teil, k.a1, k.e0, neu)


def _beziehungen(karte: Karte, teil: str, roh: bytes, wurzel: Any) -> None:
    """Link-Ziele maskieren, Vorlagenordner kuerzen, Vorschaubild abmelden."""
    ziele = []
    for k in wurzel.iter():
        if _lokal(k.tag) != "Relationship":
            continue
        ziel = k.get("Target") or ""
        typ = (k.get("Type") or "").rsplit("/", 1)[-1]
        lage = xmlbaum.attr_lage(roh, k, "Target")
        if lage is None:
            continue
        if typ == "thumbnail" or _THUMB.match(ziel.lstrip("/").lower()):
            karte.aendern(teil, k.a0, k.e1, b"")
        elif typ == "attachedTemplate":
            # Nur die Endung bleibt: der Ordner fehlt ohnehin, und der Name
            # trug den Namen der Akte (Gegenpruefung Gemini 20.12.2026, G5).
            endung = re.split(r"[\\/]", ziel)[-1].rpartition(".")[2][:5]
            kurz = "Vorlage." + re.sub(r"[^A-Za-z0-9]", "", endung or "dotx")
            karte.aendern(teil, lage[0], lage[1],
                          xmlbaum.attr_maskieren(kurz).encode())
        elif (k.get("TargetMode") or "").lower() == "external" and ziel.strip():
            ziele.append([k])
    if ziele:
        karte.abschnitt(*_zeilen(ziele, teil, roh, W, attr="Target"))


def _karte(roh: bytes, anzeige: str) -> tuple[Karte, Paket]:
    paket = Paket(roh, anzeige, "docx")
    karte = Karte()
    if not paket.hat("word/document.xml"):
        raise Abbruch(f"ZIP ohne word/document.xml: {anzeige}",
                      schluessel="docx_ohne_dokument")
    namen = sorted(paket.namen, key=lambda n: (n.lower() != "word/document.xml",
                                               n.lower()))
    medien: list[str] = []
    for teil in namen:
        klein = teil.lower()
        if _THUMB.match(klein):
            karte.weg.add(teil)
            continue
        if not klein.endswith((".xml", ".rels")):
            if klein.startswith("word/media/"):
                medien.append(teil)
            elif klein.startswith(("word/embeddings/", "word/activex/")) \
                    or "afchunk" in klein or klein.endswith(".bin"):
                _melde(karte, "t_einbettungen")
            continue
        daten = paket.bytes(teil)
        try:
            wurzel = xmlbaum.lesen(daten)
        except Abbruch as e:
            raise Abbruch(f"{teil}: {e}", schluessel=e.schluessel) from None
        if klein.endswith(".rels"):
            _beziehungen(karte, teil, daten, wurzel)
        elif klein.startswith("docprops/"):
            _leeren(karte, teil, wurzel, _EIGENSCHAFT_BLEIBT)
        elif _CUSTOMXML.match(klein):
            _leeren(karte, teil, wurzel)
        elif klein.startswith("word/"):
            _personen(karte, teil, daten, wurzel)
            if _lokal(wurzel.tag) in _WORDTEILE and wurzel.tag.startswith(
                    (W, W_STRICT)):
                _wordteil(karte, teil, daten, wurzel,
                          koerper=klein == "word/document.xml")
            else:
                _anderer_teil(karte, teil, daten, wurzel)
    for teil in medien:
        _bild_lesen(karte, paket, teil)
    return karte, paket


_BILDARTEN = ocr.BILDARTEN


# Bildangaben, die nichts zum Bild beitragen und Personen tragen koennen:
# PNG Text, Zeit und EXIF; JPEG EXIF und XMP (APP1), IPTC (APP13) und
# Kommentar. Farbprofil (iCCP, APP2) und JFIF/Adobe bleiben, sonst kaeme
# das Bild in anderen Farben zurueck.
_PNG_WEG = {b"tEXt", b"zTXt", b"iTXt", b"eXIf", b"tIME"}
_JPEG_WEG = {0xE1, 0xED, 0xFE}


def angaben_entfernen(daten: bytes) -> bytes:
    """Ein PNG oder JPEG ohne Angaben, die Bildpunkte Byte fuer Byte gleich.
    Fuer Bilder, die nicht geschwaerzt werden (Gegenpruefung Gemini
    12.12.2026, G5): bis dahin trugen sie Kamera, Ort und Zeit unveraendert
    in die maskierte Datei. Was sich nicht sauber lesen laesst, kommt
    unveraendert zurueck; der Hinweis «Bilder» meldet es weiter."""
    if daten.startswith(b"\x89PNG\r\n\x1a\n"):
        aus, i = [daten[:8]], 8
        while i + 12 <= len(daten):
            n = int.from_bytes(daten[i:i + 4], "big")
            art = daten[i + 4:i + 8]
            ende = i + 12 + n
            if ende > len(daten):
                return daten
            if art not in _PNG_WEG:
                aus.append(daten[i:ende])
            i = ende
            if art == b"IEND":
                return b"".join(aus) + daten[i:]
        return daten
    if daten.startswith(b"\xff\xd8"):
        aus, i = [daten[:2]], 2
        while i + 4 <= len(daten) and daten[i] == 0xFF:
            marke = daten[i + 1]
            if marke == 0xDA:            # Bilddaten bis zum Schluss
                return b"".join(aus) + daten[i:]
            n = int.from_bytes(daten[i + 2:i + 4], "big")
            ende = i + 2 + n
            if n < 2 or ende > len(daten):
                return daten
            if marke not in _JPEG_WEG:
                aus.append(daten[i:ende])
            i = ende
        return daten
    return daten


# Office legt ein Vektorbild (SVG) zweimal ab: als SVG, das angezeigt wird,
# und als PNG, das nur aeltere Programme zeigen. Gelesen und geschwaerzt wird
# das PNG; blieb das SVG verknuepft, zeigte PowerPoint oder Word weiter das
# Original (Meldung 18.12.2026: Logo in einer .potx nicht maskiert).
_SVG_EXT = re.compile(rb'<(?P<p>[\w.-]+:)?ext\s+uri="\{96DAC541-7B7A-43D3-8B79-37D633B846F1\}"'
                      rb"\s*>.*?</(?P=p)ext\s*>", re.S)
_BLIP = re.compile(rb"<(?P<p>[\w.-]+:)?blip\b(?P<attr>[^>]*?)(?<!/)>(?P<innen>.*?)"
                   rb"</(?P=p)blip\s*>", re.S)
_EINBETTUNG = re.compile(rb'\b[\w.-]+:embed="([^"]+)"')
_BEZIEHUNG = re.compile(rb"<(?:[\w.-]+:)?Relationship\b[^>]*>")
_LEERES_SVG = b'<svg xmlns="http://www.w3.org/2000/svg"/>'


def _ziele(paket: Paket, teil: str) -> dict[str, str]:
    """Kennung -> Teil im Paket, aus den Beziehungen eines Teils."""
    ordner, name = posixpath.split(teil)
    rels = posixpath.join(ordner, "_rels", name + ".rels")
    if rels not in paket.namen:
        return {}
    aus: dict[str, str] = {}
    for m in _BEZIEHUNG.finditer(paket.bytes(rels)):
        el = m.group(0)
        kennung = re.search(rb'\bId="([^"]+)"', el)
        ziel = re.search(rb'\bTarget="([^"]+)"', el)
        if not kennung or not ziel or b'TargetMode="External"' in el:
            continue
        z = ziel.group(1).decode()
        pfad = z.lstrip("/") if z.startswith("/") else \
            posixpath.normpath(posixpath.join(ordner, z))
        aus[kennung.group(1).decode()] = pfad
    return aus


def svg_zum_ersatzbild(karte: Karte, paket: Paket) -> None:
    """Zu jedem geschwaerzten PNG oder JPEG: das SVG daneben ausklinken und
    leeren, damit Office das geschwaerzte Ersatzbild zeigt. Vor
    `bilder_ohne_angaben` aufrufen: danach stehen auch ungeschwaerzte Bilder
    in `karte.ersetzt`."""
    geschwaerzt = {t for t in karte.ersetzt if t.lower().endswith(tuple(_BILDARTEN))}
    if not geschwaerzt:
        return
    for teil in paket.namen:
        if not teil.lower().endswith(".xml") or teil in karte.weg:
            continue
        daten = karte.ersetzt.get(teil) or paket.bytes(teil)
        if b"96DAC541" not in daten:
            continue
        ziele = _ziele(paket, teil)
        for m in _BLIP.finditer(daten):
            e = _EINBETTUNG.search(m.group("attr"))
            if not e or ziele.get(e.group(1).decode()) not in geschwaerzt:
                continue
            for x in _SVG_EXT.finditer(m.group("innen")):
                karte.aendern(teil, m.start("innen") + x.start(),
                              m.start("innen") + x.end(), b"")
                svg = _EINBETTUNG.search(x.group(0))
                ziel = ziele.get(svg.group(1).decode()) if svg else None
                if ziel and ziel in paket.namen:
                    karte.ersetzt[ziel] = _LEERES_SVG


def bilder_ohne_angaben(karte: Karte, paket: Paket) -> None:
    """Jedes PNG und JPEG, das nicht geschwaerzt wurde, ohne Angaben."""
    for teil in paket.namen:
        if teil in karte.ersetzt or teil in karte.weg:
            continue
        if not teil.lower().endswith(tuple(_BILDARTEN)):
            continue
        daten = paket.bytes(teil)
        neu = angaben_entfernen(daten)
        if neu != daten:
            karte.ersetzt[teil] = neu


def _bild_lesen(karte: Karte, paket: Paket, teil: str) -> None:
    """Text in einem Bild: erkannt und angehaengt. Was keinen Text traegt
    oder kein PNG/JPEG ist, wird gemeldet."""
    art = next((a for e, a in _BILDARTEN.items() if teil.lower().endswith(e)),
               None)
    if art is None or not ocr.verfuegbar():
        _melde(karte, "t_fotos")
        return
    try:
        pdf, _, text, _ = ocr.bild_lesen(paket.bytes(teil), art)
        pdf.close()
    except Abbruch:
        raise
    except Exception:  # noqa: BLE001 (ein Bild, das MuPDF nicht liest)
        _melde(karte, "t_fotos")
        return
    if not text.strip():
        _melde(karte, "t_fotos")
        return
    karte.bild(Bild(teil, art, text))


def _melde(karte: Karte, schluessel: str) -> None:
    if schluessel not in karte.nicht:
        karte.nicht.append(schluessel)


def _straffen_mit_karte(text: str) -> tuple[str, list[int]]:
    """`straffen_mit_karte` mit dem Abbruch fuer Word. Ein Wagenruecklauf
    kommt in Word nur als `&#13;` vor."""
    try:
        return straffen_mit_karte(text)
    except ValueError:
        raise Abbruch("Word-Datei: Straffung weicht ab",
                      schluessel="docx_karte") from None


def lesetext(roh: bytes, anzeige: str = "eingabe.docx") -> tuple[str, int, list[Hinweis]]:
    """Schritt 1: der Text fuer die Kette (ungestrafft) und die Laenge des
    Koerpers im GESTRAFFTEN Text. Bis dorthin ist er derselbe wie beim
    Einlesen."""
    karte, _ = _karte(roh, anzeige)
    koerper = len(absaetze_straffen(karte.text[:karte.koerper]))
    return karte.text, koerper, _hinweise(karte)


def _hinweise(karte: Karte) -> list[Hinweis]:
    if not karte.nicht:
        return []
    deutsch = ", ".join(dx.TEIL_NAMEN[k] for k in karte.nicht)
    return [hinweis("docx_nicht_maskiert",
                    f"In der Word-Datei NICHT maskiert: {deutsch}",
                    teile=karte.nicht)]


def schreiben(roh: bytes, spannen: list[tuple[int, int, str]],
              anzeige: str = "eingabe.docx",
              woerterbuch: dict[str, str] | None = None) -> tuple[bytes, list[Hinweis]]:
    """Schritt 2: die maskierte Datei. `spannen` sind (Anfang, Ende,
    Platzhalter) im gestrafften Lesetext, wie die Kette sie liefert.
    `woerterbuch`: dazu jeder Wert, auch einer, der im Lesetext nicht steht;
    er wird in Attributen ersetzt und in der Nachlese gesucht."""
    karte, paket = _karte(roh, anzeige)
    gestrafft, alt = _straffen_mit_karte(karte.text)
    weg: set[int] = set()
    anker: dict[int, str] = {}
    im_bild: dict[int, list[tuple[int, int, str]]] = {}
    for s, e, ph in spannen:
        if not (0 <= s < e <= len(alt)):
            raise Abbruch("Spanne ausserhalb des Textes", schluessel="docx_karte")
        quellen = [alt[i] for i in range(s, e)]
        nr = next((i for i, b in enumerate(karte.bilder)
                   if b.pos <= quellen[0] < b.pos + len(b.text)), None)
        if nr is not None:
            b = karte.bilder[nr]
            im_bild.setdefault(nr, []).append(
                (quellen[0] - b.pos, quellen[-1] + 1 - b.pos, ph))
            continue
        weg.update(quellen)
        anker[quellen[0]] = ph
    for nr, stellen in im_bild.items():
        b = karte.bilder[nr]
        karte.ersetzt[b.teil] = _bild_schwaerzen(paket.bytes(b.teil), b, stellen)
    for st in karte.stellen:
        bereich = range(st.pos, st.pos + len(st.text))
        if not any(i in weg for i in bereich):
            continue
        neu = []
        for j, c in enumerate(st.text):
            i = st.pos + j
            if i in anker:
                ph = schwarz.anzeige(anker[i])
                neu.append(schwarz.MARKE_AUF + ph + schwarz.MARKE_ZU
                           if st.lauf is not None else ph)
            elif i not in weg:
                neu.append(c)
        text = st.vorn + "".join(neu) + st.hinten
        if st.lauf is not None and schwarz.hat_marke(text):
            roh_neu, rand = schwarz.geteilt(text, st.lauf)
        else:
            roh_neu = (xmlbaum.attr_maskieren(text) if st.attr
                       else xmlbaum.maskieren(text)).encode()
            rand = text != text.strip()
        karte.aendern(st.teil, st.a, st.b, roh_neu)
        if st.preserve_bei >= 0 and rand:
            karte.aendern(st.teil, st.preserve_bei, st.preserve_bei,
                          b' xml:space="preserve"')
    # Ein Platzhalter, dessen erstes Zeichen kein Element traf (ein Trenner):
    # an das naechste Zeichen des Werts haengen waere geraten. Stattdessen
    # gilt: jeder Wert hat mindestens ein Zeichen in einem Element, und dort
    # beginnt er; `anker` liegt deshalb immer auf einem Elementzeichen, wenn
    # die Spanne mit einem Wortzeichen beginnt. Sonst Abbruch.
    belegt = {st.pos + j for st in karte.stellen for j in range(len(st.text))}
    if any(i not in belegt for i in anker):
        raise Abbruch("Ein Platzhalter faellt auf keinen Lauf",
                      schluessel="docx_karte")
    wb = {ph: gestrafft[s:e] for s, e, ph in spannen}
    wb.update(woerterbuch or {})
    _attribute_ueberall(karte, paket, wb)
    svg_zum_ersatzbild(karte, paket)
    bilder_ohne_angaben(karte, paket)
    datei = _zip_neu(roh, paket, karte, wb)
    gesamtnachlese(datei, wb, "docx_nachlese", _EIGENSCHAFT_BLEIBT)
    return datei, _hinweise(karte)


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


def attr_ersetzt(text: str, wb: dict[str, str]) -> str | None:
    """Der Attributwert mit Platzhaltern, oder None, wenn kein Wert darin
    steht. Ohne Hervorhebung: ein Attribut kennt keine. Werte aus reinen
    Ziffern bleiben aussen vor (`_ohne_zahlen`)."""
    spannen = wert_spannen(text, _ohne_zahlen(wb), leerraum=True)
    if not spannen:
        return None
    aus, i = [], 0
    for a, b, ph in spannen:
        aus += [text[i:a], schwarz.anzeige(ph)]
        i = b
    return "".join(aus) + text[i:]


def attribute_ersetzen(karte: Karte, teil: str, roh: bytes, wurzel: Any,
                       wb: dict[str, str], erledigt: Any = None) -> None:
    """Jeder Wert des Woerterbuchs in jedem Attribut des Teils, ausser in
    reinen Zahlen und ausser in `erledigt(element, lokaler Name)`. Was eine
    andere Aenderung schon beruehrt, bleibt: die Nachlese sieht es dann.

    Bis 12.12.2026 nur benannte Attribute (Alternativtexte, Felder). Werte
    standen danach in Formularfeldern, Inhaltssteuerelementen, eigenen
    Eigenschaften, Folien- und Feldnamen (Gegenpruefung G3, G4, Qwen 1a-2)."""
    belegt = karte.fest.get(teil, [])
    for k in wurzel.iter():
        for voll, wert in k.attrib.items():
            name = _lokal(voll)
            if not wert or _ist_zahl(wert) or (erledigt and erledigt(k, name)):
                continue
            neu = attr_ersetzt(wert, wb)
            if neu is None:
                continue
            lage = xmlbaum.attr_lage(roh, k, name)
            if lage is None or any(a < lage[1] and lage[0] < b or a == b and
                                   lage[0] <= a <= lage[1] for a, b, _ in belegt):
                continue
            karte.aendern(teil, lage[0], lage[1], xmlbaum.attr_maskieren(neu).encode())


def _erledigt(k: Any, name: str) -> bool:
    n = _lokal(k.tag)
    return (name in _ATTR_TEXT.get(n, ()) or name in _PERSONENATTR
            or n == "Relationship")


def _attribute_ueberall(karte: Karte, paket: Paket, wb: dict[str, str]) -> None:
    paket.gelesen = 0       # die Grenze gilt je Durchgang, wie in `_zip_neu`
    for teil in paket.namen:
        if teil in karte.weg or not teil.lower().endswith((".xml", ".rels")):
            continue
        daten = paket.bytes(teil)
        attribute_ersetzen(karte, teil, daten, xmlbaum.lesen(daten), wb, _erledigt)


def _alles_text(k: Any) -> str:
    """Der Text unter `k` in Dokumentreihenfolge, ohne den eigenen `tail`."""
    aus = [k.text or ""]
    for kind in k.kinder:
        aus += [_alles_text(kind), kind.tail or ""]
    return "".join(aus)


_ABSAETZE = {"p", "si", "is", "h"}


def gesamtnachlese(neu: bytes, wb: dict[str, str], schluessel: str,
                   bleibt: frozenset[str] | set[str] = frozenset()) -> None:
    """Die fertige Datei Teil fuer Teil lesen, unabhaengig vom Maskierer: jeder
    Text, jeder Absatz am Stueck und jedes Attribut (ausser reinen Zahlen),
    auch in den Eigenschaften. Steht ein Wert des Woerterbuchs darin, gibt es
    keine Datei. Bis 12.12.2026 las die Nachlese mit demselben Maskierer nach
    und war blind fuer alles, was er nicht kennt (Gegenpruefung G3, G4).

    Ausgenommen: in den Eigenschaften die Elemente in `bleibt` (Daten,
    Zaehler, Programm, absichtlich stehen gelassen) und in Attributen Werte
    aus reinen Ziffern, wie beim Ersetzen."""
    from urllib.parse import unquote

    from core.dokumente.paket import KOPF_ELEMENTE, kopf_getarnt, vml_lesbar
    werte = {ph: w for ph, w in wb.items() if w.strip()}
    attr_werte = _ohne_zahlen(wb)
    if not werte:
        return
    with zipfile.ZipFile(io.BytesIO(neu)) as z:
        for teil in z.namelist():
            klein = teil.lower()
            if not klein.endswith(_XMLTEILE):
                continue
            daten = z.read(teil)
            if klein.endswith(".vml"):
                daten = vml_lesbar(daten)
            wurzel = xmlbaum.lesen(daten)
            for notiz in xmlbaum.kommentare(daten):
                for sp in wert_spannen(notiz, werte, leerraum=True):
                    nachlese.befund(
                        f"In der maskierten Datei stand noch ein Wert ({teil})",
                        schluessel=schluessel, platzhalter=sp[2].strip("[]"), teil=teil)
            zaehler = klein.startswith("docprops/") or klein == "meta.xml"
            for k in wurzel.iter():
                stuecke = []
                if not (zaehler and (_lokal(k.tag) in bleibt
                                     or _neutral(klein, _lokal(k.tag)) != b"")):
                    stuecke = [t for t in (k.text, k.tail) if t]
                if _lokal(k.tag) in KOPF_ELEMENTE and k.text:
                    # Excel-Kopfzeile: roh hat «&LHans» keine Wortgrenze.
                    stuecke.append(kopf_getarnt(k.text))
                if _lokal(k.tag) in _ABSAETZE or (
                        klein.endswith(".svg") and _lokal(k.tag) == "text"):
                    # SVG seit 3.1.0: ein Name ueber zwei `<tspan>` verteilt.
                    stuecke.append(_alles_text(k))
                treffer = [sp for s in stuecke for sp in wert_spannen(s, werte, leerraum=True)]
                treffer += [sp for v in k.attrib.values() if not _ist_zahl(v)
                            for w in {v, unquote(v)}
                            for sp in wert_spannen(w, attr_werte, leerraum=True)]
                if treffer:
                    # Platzhalter und Teil, nie der Wert (seit 3.0.0-test.24):
                    # ohne die Datei war sonst nicht zu finden, was stehen
                    # blieb (Rueckmeldung 14.12.2026, Word im Buero).
                    # Seit 3.0.0-test.26 bricht das nur noch ausserhalb von
                    # `nachlese.melden()` ab; in der App kommt die Datei mit
                    # einer Warnung je Platzhalter.
                    for sp in treffer:
                        nachlese.befund(
                            f"In der maskierten Datei stand noch ein Wert ({teil})",
                            schluessel=schluessel, platzhalter=sp[2].strip("[]"), teil=teil)


def _svg_ersetzen(daten: bytes, wb: dict[str, str]) -> bytes:
    """Werte im Text eines SVG-Bilds (`<text>`, `<tspan>`, `<title>`) durch
    ihre Platzhalter (seit 3.1.0, Gm-G5). Ein SVG mit geschwaerztem PNG daneben
    ist schon leer (`svg_zum_ersatzbild`); eines ohne blieb stehen und wurde nur
    gemeldet. Nur Text zwischen den Tags, keine Attribute: Pfade und Masse
    bestehen aus Zahlen. Werte aus reinen Ziffern bleiben aussen vor, wie in
    Attributen. Ein Wert, der ueber zwei Textknoten verteilt ist, bleibt
    stehen; die Nachlese meldet ihn dann weiter."""
    import html
    if not wb:
        return daten

    def ein(m: re.Match[bytes]) -> bytes:
        try:
            klar = html.unescape(m.group(1).decode("utf-8"))
        except UnicodeDecodeError:
            return m.group(0)
        neu = attr_ersetzt(klar, wb)
        if neu is None:
            return m.group(0)
        return b">" + xmlbaum.maskieren(neu).encode("utf-8") + b"<"
    return re.sub(rb">([^<>]+)<", ein, daten)


def _prozent_ersetzen(daten: bytes, wb: dict[str, str]) -> bytes:
    """Werte in Prozent-Schreibweise (`von%20Gunten` in einem Link-Ziel):
    entschluesselt gesucht, wieder verschluesselt geschrieben. Die Kette
    liest das Ziel, wie es steht, und fand den Namen mit `%20` nicht
    (Gegenpruefung Gemini 20.12.2026, G5)."""
    from urllib.parse import quote, unquote
    if b"%" not in daten or not wb:
        return daten
    try:
        wurzel = xmlbaum.lesen(daten)
    except Abbruch:
        return daten
    aenderungen = []
    for k in wurzel.iter():
        for voll, wert in k.attrib.items():
            klar = unquote(wert) if "%" in wert else wert
            if klar == wert:
                continue
            neu = attr_ersetzt(klar, wb)
            lage = xmlbaum.attr_lage(daten, k, _lokal(voll))
            if neu is None or lage is None:
                continue
            neu = quote(neu, safe=":/?#[]@!$&'()*+,;=~")
            aenderungen.append((lage[0], lage[1], xmlbaum.attr_maskieren(neu).encode()))
    return _anwenden(daten, aenderungen) if aenderungen else daten


def _zip_neu(roh: bytes, paket: Paket, karte: Karte,
             wb: dict[str, str] | None = None) -> bytes:
    # Die Grenze fuer das ganze Paket gilt je Durchgang; gelesen wurde schon
    # einmal fuer die Karte.
    paket.gelesen = 0
    aus = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(roh)) as alt, \
            zipfile.ZipFile(aus, "w") as neu:
        for info in alt.infolist():
            if info.filename in karte.weg:
                continue
            daten = karte.ersetzt.get(info.filename) or paket.bytes(info.filename)
            aenderungen = karte.fest.get(info.filename)
            if aenderungen:
                daten = _anwenden(daten, aenderungen)
            if info.filename.lower().endswith(_XMLTEILE):
                daten = _prozent_ersetzen(xmlbaum.ohne_kommentare(daten), wb or {})
            if info.filename.lower().endswith(".svg"):
                daten = _svg_ersetzen(daten, wb or {})
            ziel = zipfile.ZipInfo(info.filename, info.date_time)
            ziel.compress_type = info.compress_type
            ziel.external_attr = info.external_attr
            neu.writestr(ziel, daten)
    return aus.getvalue()


def _anwenden(daten: bytes, aenderungen: list[tuple[int, int, bytes]]) -> bytes:
    """Von hinten nach vorne, damit die Lagen davor gueltig bleiben. Zwei
    Aenderungen, die sich ueberschneiden, sind ein Fehler der Karte."""
    reihe = sorted(aenderungen, key=lambda x: (x[0], x[1]), reverse=True)
    grenze = len(daten) + 1
    for a, b, neu in reihe:
        if b > grenze:
            raise Abbruch("Zwei Aenderungen ueberschneiden sich",
                          schluessel="docx_karte")
        daten = daten[:a] + neu + daten[b:]
        grenze = a
    return daten


def _bild_schwaerzen(daten: bytes, bild: Bild,
                     stellen: list[tuple[int, int, str]]) -> bytes:
    """Die Werte im Bild schwaerzen; das Bild in seinem Format, in seiner
    Groesse, ohne Angaben. `stellen` liegen im erkannten Text des Bilds."""
    import pymupdf

    from core.dokumente import pdf_maske
    pdf, seite, text, textseite = ocr.bild_lesen(daten, bild.art)
    try:
        if text != bild.text:
            raise Abbruch("Die Texterkennung las das Bild anders",
                          schluessel="docx_karte")
        t, lage = pdf_maske._seite_karte(seite, textseite)
        if t != text:
            raise Abbruch("Die Zeichen im Bild liessen sich nicht zuordnen",
                          schluessel="docx_karte")
        flach = [None if x is None else (0, x[0], x[1]) for x in lage]
        werte = {text[a:b] for a, b, _ in stellen}
        beschriftung = []
        for a, b, ph in stellen:
            von, bis = pdf_maske._ganze_woerter(text, a, b)
            for i, (_, r, _z) in enumerate(pdf_maske._rechtecke(flach, von, bis)):
                r = pdf_maske._breiter(r)
                seite.add_redact_annot(r, fill=(0, 0, 0), cross_out=False)
                if i == 0:
                    beschriftung.append((r, ph))
        seite.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_PIXELS,
                               graphics=pymupdf.PDF_REDACT_LINE_ART_NONE,
                               text=pymupdf.PDF_REDACT_TEXT_REMOVE)
        for r, ph in beschriftung:
            pdf_maske._beschriften(seite, r, ph)
        groesse = pymupdf.Pixmap(daten)
        matrix = pymupdf.Matrix(groesse.width / seite.rect.width,
                                groesse.height / seite.rect.height)
        pix = seite.get_pixmap(matrix=matrix, alpha=False)
        neu: bytes = (pix.tobytes("png") if bild.art == "png"
                      else pix.tobytes("jpeg", jpg_quality=92))
    finally:
        pdf.close()
    pruef, _, nachher, _ = ocr.bild_lesen(neu, bild.art)
    pruef.close()
    if pdf_maske._werte_im_text(pdf_maske._PLATZHALTER.sub(" ", nachher), werte):
        nachlese.befund("Im geschwaerzten Bild stand noch ein Wert", schluessel="docx_nachlese",
                        teil=bild.teil)
    return neu
