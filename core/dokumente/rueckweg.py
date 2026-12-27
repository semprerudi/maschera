"""Eine Bearbeitung zurueckwandeln: Platzhalter in einer Datei durch die
Werte ersetzen (seit 3.5.0).

Der Gegenweg zu `docx_maske.py` und `buero_maske.py`: eine maskierte Datei
ging an ein KI-Werkzeug und kommt bearbeitet zurueck. Ersetzt wird in den
Originalbytes, wie dort: was kein Platzhalter ist, bleibt Byte fuer Byte.

Hier geht es nicht um Lecks, sondern um Vollstaendigkeit: ein Platzhalter
darf ueber mehrere Laeufe verteilt sein (`[FULLNAME` und `_1]`), denn so
zerlegen ihn Word und andere Programme beim Speichern. Gesucht wird deshalb
je Absatz ueber alle Textelemente. Die schwarze Hinterlegung faellt am Lauf
weg, sonst staende der Name weiss auf Schwarz.
"""

from __future__ import annotations

import html
import io
import json
import re
import zipfile
from bisect import bisect_left, bisect_right
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from datetime import date
from typing import Any
from urllib.parse import quote, unquote

from core.dokumente import formel, xmlbaum
from core.dokumente.karte import _anwenden
from core.dokumente.paket import Paket
from core.dokumente.paket import lokal as _lokal
from core.dokumente.xlsx import _Mappe
from core.hinweise import Abbruch
from core.masking import PLACEHOLDER_RE

# Absatz, Zelltext: hoechstens so weit reicht ein Platzhalter.
_ABSATZ = {"p", "h", "si", "is"}
_ODF = (".odt", ".ods", ".odp", ".ott", ".ots", ".otp")
_EXCEL = (".xlsx", ".xlsm", ".xltx", ".xltm")
# Ein Blattname darf keine eckigen Klammern tragen: dort steht `FULLNAME_1`.
_NACKT = re.compile(r"(?<![A-Za-z0-9])[A-Z][A-Z0-9]*(?:_[A-Z][A-Z0-9]*)*_\d+[a-z]*(?![A-Za-z0-9_])")
_BLATT_VERBOTEN = re.compile(r"[\[\]:*?/\\]")
_BEZUG = {"f", "definedName", "formula", "formula1", "formula2", "oldFormula"}
_ZAHL = re.compile(r"-?(?:0|[1-9]\d{0,14})(?:\.\d+)?")
# In XML 1.0 verboten.
_UNGUELTIG = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]")


@dataclass
class Ergebnis:
    datei: bytes = b""
    ersetzt: int = 0
    fehlend: set[str] = field(default_factory=set)


@dataclass
class _Stueck:
    """Ein Stueck Text zwischen zwei Tags."""
    a: int
    b: int
    text: str
    knoten: Any


def _stuecke(wurzel: Any, gemischt: bool) -> Iterator[tuple[int, _Stueck]]:
    """Alle Textstuecke mit der Kennung ihres Absatzes. `gemischt`: Text steht
    auch zwischen den Elementen (OpenDocument); in OOXML ist das Einrueckung."""
    stapel: list[tuple[Any, int, int]] = [(wurzel, 0, 0)]
    while stapel:
        k, gruppe, i = stapel.pop()
        if i == 0:
            if _lokal(k.tag) in _ABSATZ:
                gruppe = id(k)
            if k.text and (gemischt or not k.kinder):
                yield (gruppe or id(k), _Stueck(k.a1, k.kinder[0].a0 if k.kinder else k.e0, k.text, k))
        elif gemischt and k.kinder[i - 1].tail:
            yield (gruppe or id(k), _Stueck(k.kinder[i - 1].e1, k.kinder[i].a0 if i < len(k.kinder) else k.e0,
                                   k.kinder[i - 1].tail, k))
        if i < len(k.kinder):
            stapel.append((k, gruppe, i + 1))
            stapel.append((k.kinder[i], gruppe, 0))


# Wo ein Blattname fuer sich steht: das Blatt selbst, die Quelle einer
# Pivot-Tabelle, die Ansicht je Blatt in `settings.xml`.
_BLATTNAME = {("sheet", "name"), ("table", "name"), ("worksheetSource", "sheet"), ("config-item-map-entry", "name")}


def _fuer_xml(wert: str, zeilen: bool) -> str:
    wert = _UNGUELTIG.sub("", wert)
    return wert if zeilen else re.sub(r"\s*\n\s*", " ", wert)


class _Schreiber:
    def __init__(self, paket: Paket, endung: str, wb: dict[str, str]) -> None:
        self.paket, self.endung, self.wb = paket, endung, wb
        self.odf = endung in _ODF
        self.aus = Ergebnis()
        self.blaetter = self._blaetter()
        self.aus.ersetzt += len(self.blaetter)
        self.mappe = _Mappe(paket) if endung in _EXCEL else None

    # -- Blattnamen ---------------------------------------------------------

    def _blaetter(self) -> dict[str, str]:
        if self.endung not in _EXCEL and self.endung not in (".ods", ".ots"):
            return {}
        teile = ([n for n in self.paket.namen if re.fullmatch(r"xl/workbook\d*\.xml", n, re.I)]
                 if self.endung in _EXCEL else ["content.xml"])
        tag = "sheet" if self.endung in _EXCEL else "table"
        namen = [next((v for a, v in k.attrib.items() if _lokal(a) == "name"), "")
                 for t in teile if self.paket.hat(t)
                 for k in xmlbaum.lesen(self.paket.bytes(t)).iter() if _lokal(k.tag) == tag]
        belegt, aus = {n.lower() for n in namen}, {}
        for alt in namen:
            neu = _NACKT.sub(self._nackt, alt)
            if neu == alt:
                continue
            neu = _BLATT_VERBOTEN.sub("", _fuer_xml(neu, False)).strip("' ")[:31]
            if neu and neu.lower() not in belegt:
                belegt.add(neu.lower())
                aus[alt] = neu
        return aus

    def _nackt(self, m: re.Match[str]) -> str:
        """`FULLNAME_1` zum Wert. Aus «LOHN_Zumsteg» wurde beim Maskieren
        `LOHN_FULLNAME_1`: der laengste bekannte Schluss gilt."""
        teile = m[0].split("_")
        for i in range(len(teile) - 1):
            if (wert := self.wb.get("[" + "_".join(teile[i:]) + "]")) is not None:
                return "_".join([*teile[:i], wert])
        return m[0]

    def _bezuege(self, text: str) -> str:
        trenner, davor = (".", formel.VOR_BLATT_ODF) if self.odf else ("!", formel.VOR_BLATT)
        for alt, neu in self.blaetter.items():
            zitiert = "'" + neu.replace("'", "''") + "'" + trenner
            text = text.replace("'" + alt.replace("'", "''") + "'" + trenner, zitiert)
            text = zitiert.join(re.split(davor + re.escape(alt + trenner), text))
        return text

    # -- Platzhalter --------------------------------------------------------

    def _treffer(self, text: str) -> list[tuple[int, int, str]]:
        aus = []
        for m in PLACEHOLDER_RE.finditer(text):
            if m[0] in self.wb:
                aus.append((m.start(), m.end(), self.wb[m[0]]))
            elif m[1].isupper():
                self.aus.fehlend.add(m[0])
        return aus

    def _einsetzen(self, text: str, formel: bool = False) -> str:
        """Die Platzhalter in einem Attribut oder einer Formel. Dort steht der
        Wert in Anfuehrungszeichen; seine eigenen werden verdoppelt."""
        treffer = self._treffer(text)
        self.aus.ersetzt += len(treffer)
        for a, b, wert in reversed(treffer):
            wert = _fuer_xml(wert, False)
            text = text[:a] + (wert.replace('"', '""') if formel else wert) + text[b:]
        return text

    def _attribut(self, k: Any, name: str, wert: str) -> str:
        art, ort = _lokal(k.tag), _lokal(name)
        if (art, ort) in _BLATTNAME and wert in self.blaetter:
            return self.blaetter[wert]
        if ort in ("Target", "href") and "%5B" in wert.upper():
            def ziel(m: re.Match[str]) -> str:
                ph = unquote(m[0])
                self.aus.ersetzt += ph in self.wb
                return quote(self.wb.get(ph, ph), safe="@:/?&=+.,;~-")
            return re.sub(r"%5B[A-Za-z][A-Za-z0-9_]*_\d+[a-z]*%5D", ziel, wert, flags=re.I)
        if "[" in wert:
            wert = self._einsetzen(wert, ort in ("formula", "condition"))
        if self.blaetter and (ort in ("location", "ref", "condition", "table-name") or wert.startswith(("of:", "#"))
                              or any(w in ort for w in ("formula", "address", "range"))):
            wert = self.blaetter.get(wert, self._bezuege(wert))
        return wert

    def teil(self, name: str, roh: bytes) -> bytes:
        wurzel = xmlbaum.lesen(roh)
        aend: list[tuple[int, int, bytes]] = []
        for k in wurzel.iter():
            for a, v in k.attrib.items():
                neu = self._attribut(k, a, v)
                if neu != v and (lage := xmlbaum.attr_lage(roh, k, _lokal(a))):
                    aend.append((*lage, xmlbaum.attr_maskieren(neu).encode()))
        gruppen: dict[int, list[_Stueck]] = {}
        for g, s in _stuecke(wurzel, self.odf):
            gruppen.setdefault(g, []).append(s)
        hell: dict[int, Any] = {}
        for folge in gruppen.values():
            self._absatz(roh, folge, aend, hell)
        for k in hell.values():
            aend += self._ohne_schwarz(roh, k)
        if self.endung in _EXCEL and "/worksheets/" in name.lower():
            self._zahlen(roh, wurzel, aend)
        elif self.endung in (".ods", ".ots") and name == "content.xml":
            self._odf_zahlen(roh, wurzel, aend)
        elif self.mappe and name == self.mappe.haupt:
            # Die gespeicherten Ergebnisse stammen aus der maskierten Fassung.
            for k in wurzel.iter():
                if _lokal(k.tag) == "calcPr" and not any(_lokal(a) == "fullCalcOnLoad" for a in k.attrib):
                    i = k.a0 + roh[k.a0:k.a1].index(b"calcPr") + len(b"calcPr")
                    aend.append((i, i, b' fullCalcOnLoad="1"'))
        return _anwenden(roh, sorted(set(aend))) if aend else roh

    def _absatz(self, roh: bytes, folge: list[_Stueck], aend: list[tuple[int, int, bytes]],
                hell: dict[int, Any]) -> None:
        s = folge[0]
        bezug = _lokal(s.knoten.tag) in _BEZUG
        if len(folge) == 1 and (bezug or s.text in self.blaetter):
            # Erst die Blattnamen, dann die Platzhalter der Formel selbst.
            neu = self.blaetter.get(s.text) or self._bezuege(s.text)
            if bezug:
                neu = self._einsetzen(neu, True)
            if neu != s.text:
                aend.append((s.a, s.b, xmlbaum.maskieren(neu).encode()))
            return
        text = "".join(s.text for s in folge)
        if "[" not in text:
            return
        treffer = self._treffer(text)
        self.aus.ersetzt += len(treffer)
        pos = 0
        for s in folge:
            von, bis = pos, pos + len(s.text)
            pos = bis
            teile: list[str] = []
            i = von
            for a, b, wert in treffer:
                if b <= von or a >= bis:
                    continue
                teile.append(text[i:max(a, i)])
                if a >= von:            # der Wert steht, wo der Platzhalter beginnt
                    teile.append(_fuer_xml(wert, self.endung in _EXCEL))
                i = min(b, bis)
                hell[id(s.knoten)] = s.knoten
            if i == von and not teile:
                continue
            fertig = "".join(teile) + text[i:bis]
            aend.append((s.a, s.b, xmlbaum.maskieren(fertig).encode()))
            if (_lokal(s.knoten.tag) == "t" and fertig != fertig.strip() and "drawingml" not in s.knoten.tag
                    and not any(a.endswith("}space") for a in s.knoten.attrib)):
                aend.append((s.knoten.a1 - 1, s.knoten.a1 - 1, b' xml:space="preserve"'))

    # -- Schwarze Hinterlegung ----------------------------------------------

    def _ohne_schwarz(self, roh: bytes, k: Any) -> list[tuple[int, int, bytes]]:
        if self.odf:
            if _lokal(k.tag) == "span" and any(_lokal(a) == "style-name" and v in self.schwarze
                                               for a, v in k.attrib.items()):
                return [(k.a0, k.a1, b""), (k.e0, k.e1, b"")]
            return []
        r = k.eltern
        rpr = next((x for x in r.kinder if _lokal(x.tag) == "rPr"), None) if r is not None else None
        if rpr is None:
            return []

        def farbe(x: Any) -> str:
            werte = [v for y in x.iter() for a, v in y.attrib.items() if _lokal(a) in ("val", "fill")]
            return next((v.upper() for v in werte if v.upper() not in ("CLEAR", "SOLID", "AUTO")), "")
        grund = [x for x in rpr.kinder if _lokal(x.tag) in ("highlight", "shd") and farbe(x) in ("BLACK", "000000")]
        schrift = [x for x in rpr.kinder if _lokal(x.tag) in ("color", "solidFill") and farbe(x) in ("FFFFFF", "BG1")]
        return [(x.a0, x.e1, b"") for x in grund + schrift] if grund else []

    schwarze: frozenset[str] = frozenset()

    def vorlagen(self, roh: bytes) -> None:
        """Die Zeichenvorlagen mit schwarzem Grund; LibreOffice benennt die
        eigene beim Speichern um."""
        namen = set()
        for k in xmlbaum.lesen(roh).iter():
            if _lokal(k.tag) == "style" and any(
                    _lokal(a) == "background-color" and v == "#000000"
                    for x in k.kinder if _lokal(x.tag) == "text-properties" for a, v in x.attrib.items()):
                namen |= {v for a, v in k.attrib.items() if _lokal(a) == "name"}
        self.schwarze = self.schwarze | namen

    # -- Zahlen -------------------------------------------------------------

    def _zahlen(self, roh: bytes, wurzel: Any, aend: list[tuple[int, int, bytes]]) -> None:
        """Eine maskierte Zahl oder ein Datum steht als Text in der Zelle. Sie
        werden wieder, was sie waren, sonst rechnet keine Formel mehr damit."""
        neu: dict[int, tuple[int, int, bytes]] = {}
        for c in wurzel.iter():
            if self.mappe is None or _lokal(c.tag) != "c" or any(_lokal(x.tag) == "f" for x in c.kinder):
                continue
            typ = next((v for a, v in c.attrib.items() if _lokal(a) == "t"), "")
            if typ not in ("s", "inlineStr"):
                continue
            ph = self.mappe.wert(c).strip()
            wert = self._zellwert(c, self.wb.get(ph, ""), typ == "inlineStr" or ph.startswith("[AMOUNT_"))
            if not wert:
                continue
            kopf = roh[c.a0:c.a1].decode()
            praefix = m[1] if (m := re.match(r"<([\w.-]+:)?c\b", kopf)) and m[1] else ""
            kopf = re.sub(r"\s+t\s*=\s*([\"'])(?:inlineStr|s)\1", "", kopf)
            neu[c.a0] = (c.a0, c.e1, f"{kopf}<{praefix}v>{wert}</{praefix}v></{praefix}c>".encode())
        if neu:
            anfaenge = sorted(neu)
            aend[:] = [x for x in aend if (i := bisect_right(anfaenge, x[0])) == 0
                       or x[0] >= neu[anfaenge[i - 1]][1]]
            aend += neu.values()

    def _zellwert(self, c: Any, wert: str, zahl: bool) -> str:
        """Was als Zahl in die Zelle gehoert, oder "" fuer Text."""
        if m := re.fullmatch(r"(\d\d)\.(\d\d)\.(\d{4})", wert):
            stil = next((v for a, v in c.attrib.items() if _lokal(a) == "s"), "0")
            formate = self.mappe.formate if self.mappe else []
            if not (stil.isdigit() and int(stil) < len(formate) and formate[int(stil)][:2] == (True, False)):
                return ""
            try:
                tag = date(int(m[3]), int(m[2]), int(m[1]))
            except ValueError:
                return ""
            tage = (tag - (date(1904, 1, 1) if self.mappe and self.mappe.basis1904 else date(1899, 12, 30))).days
            return str(tage) if tage > 60 else ""
        return wert if zahl and _ZAHL.fullmatch(wert) else ""

    def _odf_zahlen(self, roh: bytes, wurzel: Any, aend: list[tuple[int, int, bytes]]) -> None:
        """Dasselbe in OpenDocument, nur fuer Betraege: dort steht nicht mehr,
        ob die Zelle vorher Text war. Formeln verlieren dann ihr gespeichertes
        Ergebnis: LibreOffice rechnet sonst nicht neu."""
        vorher = len(aend)
        # Mit `bisect`, nicht je Zelle durch alle Aenderungen: 4000 Betraege
        # brauchten so 3 s, 40 000 Minuten (Durchsicht 25.12.2026).
        anfaenge = sorted(x[0] for x in aend)

        def beruehrt(a: int, b: int) -> bool:
            i = bisect_left(anfaenge, a)
            return i < len(anfaenge) and anfaenge[i] < b

        for c in wurzel.iter():
            if _lokal(c.tag) != "table-cell" or not any(
                    _lokal(a) == "value-type" and v == "string" for a, v in c.attrib.items()):
                continue
            ph = "".join(s.text for _g, s in _stuecke(c, True)).strip()
            wert = self.wb.get(ph, "") if ph.startswith("[AMOUNT_") else ""
            if not _ZAHL.fullmatch(wert):
                continue
            kopf = roh[c.a0:c.a1].decode()
            neu = re.sub(r"(\s)(calcext):value-type=([\"'])string\3", r'\1\2:value-type="float"', kopf)
            # `wert` ist geprueft eine Zahl (`_ZAHL`), also ohne Rueckstrich.
            neu = re.sub(r"(\s)([\w.-]+):value-type=([\"'])string\3",
                         rf'\1\2:value-type="float" \2:value="{wert}"', neu)
            if not beruehrt(c.a0, c.a1):
                aend.append((c.a0, c.a1, neu.encode()))
        if len(aend) == vorher:
            return
        anfaenge = sorted(x[0] for x in aend)
        for c in wurzel.iter():
            if (_lokal(c.tag) == "table-cell" and any(_lokal(a) == "formula" for a in c.attrib)
                    and not beruehrt(c.a0, c.e1)):
                kopf = re.sub(r"\s[\w.-]+:(?:value|value-type|date-value|time-value)=(?:\"[^\"]*\"|'[^']*')", "",
                              roh[c.a0:c.a1].decode())
                if c.a1 == c.e1:
                    aend.append((c.a0, c.e1, kopf.encode()))
                else:
                    aend += [(c.a0, c.a1, kopf.encode()), (c.a1, c.e0, b"")]


_NICHTS = Abbruch("In der Datei steht kein Platzhalter aus dem Vokabular.",
                  schluessel="rueckweg_nichts")


# Reine Textdateien. RTF, Kalender und Kontakte fehlen: dort waere das
# Einsetzen eines Umlauts oder eines Umbruchs eine eigene Schreibweise.
TEXTARTEN = {".txt": "text/plain", ".md": "text/markdown", ".log": "text/plain", ".csv": "text/csv",
             ".tsv": "text/tab-separated-values", ".json": "application/json", ".html": "text/html",
             ".htm": "text/html", ".xml": "application/xml", ".srt": "text/plain", ".vtt": "text/vtt",
             ".yaml": "text/plain", ".yml": "text/plain", ".ini": "text/plain", ".sql": "text/plain",
             ".tex": "text/plain", ".rst": "text/plain", ".adoc": "text/plain", ".text": "text/plain"}


def _fuer_textart(wb: dict[str, str], endung: str) -> dict[str, str]:
    if endung == ".json":
        return {k: json.dumps(v, ensure_ascii=False)[1:-1] for k, v in wb.items()}
    if endung in (".html", ".htm", ".xml"):
        return {k: html.escape(_UNGUELTIG.sub("", v)) for k, v in wb.items()}
    return wb


# Eine Adresse, die beim Anklicken ein Skript startet. Ein Woerterbuch kann von
# jemand anderem kommen; in einem Link bleibt dann der Platzhalter stehen.
# Der Browser ueberliest Leerraum und Steuerzeichen in der Adresse, also auch hier.
_SKRIPT = re.compile(r"(?:javascript|vbscript|data):", re.I)
_LEERRAUM = re.compile(r"[\x00-\x20\x7f-\xa0]+")
_WERTANFANG = re.compile(r"=\s*[\"']?\s*$")
_YAML_HEIKEL = re.compile(r"""[\n"\\]|:(?:\s|$)|\s\#|^[\s\-?:,\[\]{}\#&*!|>'%@`]|\s$""")


# In einer Sammlung in einer Zeile (`{a: x, b: y}`) trennen auch Komma und Klammern.
_YAML_SAMMLUNG = re.compile(r"[,\[\]{}]")
_YAML_STUECK = re.compile(rf"""([ \t]*(?:-[ ]+)*(?:[&!*][^\s,\[\]{{}}]*[ ]+)*)((?:{PLACEHOLDER_RE.pattern}|[^,\[\]{{}}:\s]|:(?!\s)|[ \t](?!\#))+)""")
_YAML_TEILE = re.compile(r"""("(?:[^"\\]|\\.)*")|('(?:[^']|'')*')|((?:^|[ \t])\#.*)|(?:[^"'\# \t]|[ \t](?!\#))+|.""")


_YAML_ZEILE = re.compile(r"""([ ]*(?:-[ ]+)*(?:[^\s:\#"'\[{][^:\n]*:[ ]+)?)([^\n]*?)([ \t]+\#[^\n]*)?(\r?)""")


def _yaml(text: str, ein: Callable[[re.Match[str]], str]) -> str:
    """Zeile fuer Zeile. Ein Umbruch oder «: » im Wert machte sonst eine neue
    Zeile und damit einen neuen Schluessel; ein solcher Text kommt in
    Anfuehrungszeichen. In Bloecken (`|`, `>`) ist beides erlaubt."""
    def flach(m: re.Match[str]) -> str:
        return re.sub(r"\s*\n\s*", " ", ein(m))

    def in_doppelten(m: re.Match[str]) -> str:
        return json.dumps(ein(m), ensure_ascii=False)[1:-1]

    def in_einfachen(m: re.Match[str]) -> str:
        return flach(m).replace("'", "''")

    def stueck(m: re.Match[str]) -> str:
        """Ein Wert ohne Anfuehrungszeichen in einer Sammlung."""
        roh = m[2].rstrip()
        wert = PLACEHOLDER_RE.sub(ein, roh)
        if wert != roh and (_YAML_HEIKEL.search(wert) or _YAML_SAMMLUNG.search(PLACEHOLDER_RE.sub("", wert))):
            wert = json.dumps(wert, ensure_ascii=False)
        return m[1] + wert + m[2][len(roh):]

    def teil(m: re.Match[str]) -> str:
        if m[1] or m[2]:
            return PLACEHOLDER_RE.sub(in_doppelten if m[1] else in_einfachen, m[0])
        if m[3] or "[" not in m[0]:
            return PLACEHOLDER_RE.sub(flach, m[0])
        return _YAML_STUECK.sub(stueck, m[0])

    aus, block, offen = [], -1, 0
    for zeile in text.split("\n"):
        tiefe = len(zeile) - len(zeile.lstrip(" "))
        if block >= 0 and zeile.strip() and tiefe <= block:
            block = -1
        teile = _YAML_ZEILE.fullmatch(zeile) if block < 0 and not offen and "[" in zeile else None
        roh = zeile
        if teile and teile[2][:1] not in ("", '"', "'", "{", "|", ">", "&", "*", "!") \
                and not (teile[2][0] == "[" and not PLACEHOLDER_RE.match(teile[2])) \
                and not re.search(r":\s", teile[2]):           # `[CITY_1]: 12`: der Platzhalter ist der Schluessel
            wert = PLACEHOLDER_RE.sub(ein, teile[2])
            if wert != teile[2] and _YAML_HEIKEL.search(wert):
                wert = json.dumps(wert, ensure_ascii=False)
            zeile = PLACEHOLDER_RE.sub(flach, teile[1]) + wert + PLACEHOLDER_RE.sub(flach, teile[3] or "") + teile[4]
        elif "[" in zeile:
            # Innerhalb von Anfuehrungszeichen nach deren Regeln.
            zeile = PLACEHOLDER_RE.sub(flach, zeile) if block >= 0 else _YAML_TEILE.sub(teil, zeile)
        if block < 0 and (offen or re.search(r"(?:^|[:\-]\s+)[\[{]", roh)):
            # Eine Sammlung ueber mehrere Zeilen: die Klammern zaehlen, ohne Platzhalter und Text.
            nackt = _YAML_TEILE.sub(lambda m: "" if m[1] or m[2] or m[3] else m[0], PLACEHOLDER_RE.sub("", roh))
            offen = max(0, offen + sum(nackt.count(c) for c in "[{") - sum(nackt.count(c) for c in "]}"))
        if block < 0 and re.search(r"(?:^|[:\-]\s+)[|>][+\-0-9]*\s*$", zeile):
            block = tiefe
        aus.append(zeile)
    return "\n".join(aus)


def _csv(text: str, endung: str, ein: Callable[[re.Match[str]], str]) -> str:
    """Feld fuer Feld: «Muster, Hans» braucht Anfuehrungszeichen, sonst sind es
    zwei Spalten. Unberuehrte Felder bleiben, wie sie sind. Ein Wert, der mit
    `=` oder `+` beginnt, bleibt ebenfalls: «+41 …» ist eine Telefonnummer."""
    erste = re.sub(r'"[^"]*"', "", text.lstrip("\ufeff").split("\n", 1)[0])
    z = "\t" if endung == ".tsv" else max(",;\t", key=erste.count)

    def feld(m: re.Match[str]) -> str:
        roh = m[0]
        if "[" not in roh:
            return roh
        zitiert = len(roh) > 1 and roh[0] == roh[-1] == '"'
        neu = PLACEHOLDER_RE.sub(ein, roh[1:-1].replace('""', '"') if zitiert else roh)
        if zitiert or any(c in neu for c in (z, "\n", "\r")) or neu.startswith('"'):
            return '"' + neu.replace('"', '""') + '"'
        return neu
    return re.sub(rf'(?:(?<=[{z}\n\ufeff])|^)(?:"(?:[^"]|"")*"(?=[{z}\r\n]|$)|[^{z}\r\n]+)', feld, text)


def _text(roh: bytes, wb: dict[str, str], endung: str) -> Ergebnis:
    try:
        text, kodierung = ((roh.decode("utf-16"), "utf-16") if roh.startswith((b"\xff\xfe", b"\xfe\xff"))
                           else (roh.decode("utf-8"), "utf-8"))
    except UnicodeDecodeError:
        text, kodierung = roh.decode("cp1252", errors="surrogateescape"), "cp1252"
    aus = Ergebnis()

    def ein(m: re.Match[str]) -> str:
        if m[0] not in wb:
            if m[1].isupper():
                aus.fehlend.add(m[0])
            return m[0]
        wert = wb[m[0]]
        if endung in (".html", ".htm") and _WERTANFANG.search(davor := text[max(0, m.start() - 200):m.start()]):
            if _SKRIPT.match(_LEERRAUM.sub("", html.unescape(wert))):
                return m[0]
            # `<a href=[URL_1]>`: ein Leerzeichen im Wert finge ein neues Attribut an.
            if davor.rstrip()[-1] == "=" and davor.rfind("<") > davor.rfind(">") and re.search(r"[\s=`]", wert):
                wert = f'"{wert}"'
        aus.ersetzt += 1
        return wert
    if endung in (".csv", ".tsv"):
        neu = _csv(text, endung, ein)
    elif endung in (".yaml", ".yml"):
        neu = _yaml(text, ein)
    else:
        neu = PLACEHOLDER_RE.sub(ein, text)
    if not aus.ersetzt:
        raise _NICHTS
    try:
        aus.datei = neu.encode(kodierung, errors="surrogateescape" if kodierung == "cp1252" else "strict")
    except UnicodeEncodeError:
        aus.datei = neu.encode("utf-8", errors="replace")
    return aus


def einsetzen(roh: bytes, endung: str, wb: dict[str, str]) -> Ergebnis:
    """Die Datei mit den Werten. Steht kein Platzhalter des Woerterbuchs
    darin, ist das ein Fehler: es waere die falsche Datei."""
    if endung in TEXTARTEN:
        return _text(roh, _fuer_textart(wb, endung), endung)
    paket = Paket(roh, "antwort" + endung, endung.lstrip("."))
    s = _Schreiber(paket, endung, wb)
    if s.odf:
        for teil in ("content.xml", "styles.xml"):
            if paket.hat(teil):
                s.vorlagen(paket.bytes(teil))
    paket.gelesen = {True: 0, False: 0}
    aus = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(roh)) as alt, zipfile.ZipFile(aus, "w") as neu:
        for info in alt.infolist():
            daten = paket.bytes(info.filename)
            klein = info.filename.lower()
            if klein.endswith((".xml", ".rels", ".vml")) and klein != "[content_types].xml" and (
                    b"[" in daten or b"%5B" in daten or b"%5b" in daten or s.blaetter
                    or "/worksheets/sheet" in klein or klein.startswith("xl/workbook")):
                daten = s.teil(info.filename, daten)
            ziel = zipfile.ZipInfo(info.filename, info.date_time)
            ziel.compress_type = info.compress_type
            ziel.external_attr = info.external_attr
            neu.writestr(ziel, daten)
    if not s.aus.ersetzt:
        raise _NICHTS
    s.aus.datei = aus.getvalue()
    return s.aus
