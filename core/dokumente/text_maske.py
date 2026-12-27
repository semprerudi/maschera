"""Textdateien maskiert im eigenen Format (seit 3.5.0): HTML bleibt HTML, JSON
bleibt gueltiges JSON, eine CSV behaelt ihre Kodierung.

Wie bei `buero_maske.py` wird jeder Wert des Woerterbuchs ueberall ersetzt, an
Wortgrenzen (`textform.wert_spannen`). Gesucht wird im lesbaren Text, ersetzt
in der Quelle: ein `Lesetext` merkt sich zu jedem Stueck, wo es in der Datei
steht. So wird ein Name gefunden, der als `M&uuml;ller` oder ueber zwei Tags
verteilt dasteht, und alles andere bleibt Zeichen fuer Zeichen.

RTF, Kalender, Kontakte und Mails schreiben Text in eigenen Zeichenfolgen; von
ihnen gibt es den maskierten Lesetext als `.txt` (`ALS_TEXT`).
"""

from __future__ import annotations

import html
import re
from bisect import bisect_right
from collections.abc import Callable, Iterator, Mapping

from core.dokumente import nachlese, schwarz
from core.dokumente.gemeinsam import (
    _HTML_BEKANNT, _HTML_BLOCK, _HTML_STUMM, MAILENDUNGEN, SAMMELENDUNGEN, TEXTENDUNGEN, entschluessle, zeichensatz_erlaubt)
from core.dokumente.textarten import RTF_KOPF, json_lesbar
from core.masking import Span
from core.nachbearbeitung import feldnamen_frei
from core.textform import absaetze_straffen, wert_spannen

ALS_TEXT = MAILENDUNGEN | SAMMELENDUNGEN | {"", ".rtf", ".doc", ".dot", ".ics", ".vcf"}
ENDUNGEN = TEXTENDUNGEN | ALS_TEXT
_FELDER = {".json", ".xml", ".yaml", ".yml", ".ini"}
_NACH_ZEILEN = {".csv", ".tsv"}
# Attribute, die ein Mensch liest. In den uebrigen (`width="5"`) waere eine
# kurze Zahl aus dem Woerterbuch fast immer etwas anderes.
_ATTR_TEXT = {"title", "alt", "value", "placeholder", "label", "summary", "aria-label"}

_FLUCHT = re.compile(r"&(?:#\d{1,7}|#[xX][0-9A-Fa-f]{1,6}|[A-Za-z][A-Za-z0-9]{1,30});?")
_FLUCHT_ADRESSE = re.compile(_FLUCHT.pattern + r"|%[0-9A-Fa-f]{2}")
_TAG = re.compile(r"""</?([A-Za-z][^\s/>]*)((?:[^<>"']|"[^"]*"|'[^']*')*+)>""")
_TAG_KAPUTT = re.compile(r"</?([A-Za-z][^\s/>]*)([^<>]*+)>")
_ATTR = re.compile(r"""(?<![^\s"'/])([^\s=/>"']++)\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>"']+))""")
_JSON = re.compile(r'"(?:[^"\\]|\\.)*+(?:"|\\?\Z)|-?\d[\d.eE+-]*', re.S)
_JSON_FLUCHT = re.compile(r"\\(?:u[dD][89abAB][0-9A-Fa-f]{2}\\u[dD][c-fC-F][0-9A-Fa-f]{2}|u[0-9A-Fa-f]{4}|.)", re.S)
_JSON_KURZ = {"n": "\n", "t": "\t", "r": "\r", "b": " ", "f": " ", '"': '"', "\\": "\\", "/": "/"}


class Lesetext:
    """Lesbarer Text aus Stuecken der Quelle. `eins`: Zeichen fuer Zeichen
    gleich; sonst gehoert das Stueck als Ganzes zu seiner Stelle. Ein Stueck
    ohne Stelle (a < 0) ist Geruest und bleibt stehen."""

    def __init__(self) -> None:
        self.teile: list[str] = []
        self.anfang: list[int] = []
        self.lage: list[tuple[int, int, bool, bool]] = []
        self.laenge = 0

    def dazu(self, text: str, a: int = -1, b: int = -1, eins: bool = False, zahl: bool = False) -> None:
        if text:
            self.anfang.append(self.laenge)
            self.teile.append(text)
            self.lage.append((a, b, eins, zahl))
            self.laenge += len(text)

    def ganz(self) -> str:
        return "".join(self.teile)

    def stellen(self, von: int, bis: int) -> Iterator[tuple[int, int, bool]]:
        i = bisect_right(self.anfang, von) - 1
        while i < len(self.anfang) and self.anfang[i] < bis:
            a, b, eins, zahl = self.lage[i]
            if a >= 0:
                if eins:
                    start = self.anfang[i]
                    a, b = a + max(0, von - start), a + min(len(self.teile[i]), bis - start)
                yield a, b, zahl
            i += 1


def _entziffert(lt: Lesetext, quelle: str, a: int, b: int, prozent: bool = False) -> None:
    """`quelle[a:b]` mit aufgeloesten `&uuml;` und, in Adressen, `%C3%BC`."""
    pos, muster = a, _FLUCHT_ADRESSE if prozent else _FLUCHT
    while m := muster.search(quelle, pos, b):
        lt.dazu(quelle[pos:m.start()], pos, m.start(), True)
        ende, zeichen = m.end(), html.unescape(m[0])
        if m[0][0] == "%":
            # Ein Zeichen sind in UTF-8 ein bis vier Bytes.
            for n in range(1, 5):
                stueck = quelle[m.start():min(b, m.start() + 3 * n)]
                try:
                    zeichen = bytes.fromhex(stueck.replace("%", "")).decode("utf-8")
                except ValueError:
                    continue
                ende = m.start() + len(stueck)
                break
        lt.dazu(zeichen, m.start(), ende)
        pos = ende
    lt.dazu(quelle[pos:b], pos, b, True)


def _schlicht(quelle: str) -> list[tuple[Lesetext, bool]]:
    lt = Lesetext()
    lt.dazu(quelle, 0, len(quelle), True)
    return [(lt, True)]


def _json(quelle: str) -> list[tuple[Lesetext, bool]]:
    lt, pos = Lesetext(), 0
    for m in _JSON.finditer(quelle):
        lt.dazu(quelle[pos:m.start()])
        a, b = m.span()
        pos = b
        if m[0][0] != '"':
            lt.dazu(m[0], a, b, zahl=True)
            continue
        lt.dazu('"')
        i, ende = a + 1, b - 1 if b - a > 1 and quelle[b - 1] == '"' else b     # ohne Schluss: kaputtes JSON
        for f in _JSON_FLUCHT.finditer(quelle, i, ende):
            lt.dazu(quelle[i:f.start()], i, f.start(), True)
            lt.dazu(_JSON_KURZ.get(f[0][1:]) or json_lesbar(f[0]), f.start(), f.end())
            i = f.end()
        lt.dazu(quelle[i:ende], i, ende, True)
        lt.dazu(quelle[ende:b])
    lt.dazu(quelle[pos:])
    return [(lt, True)]


def _tag(quelle: str, i: int) -> re.Match[str] | None:
    return _TAG.match(quelle, i) or _TAG_KAPUTT.match(quelle, i)


def _attribute(quelle: str, m: re.Match[str]) -> Iterator[tuple[str, int, int]]:
    for a in _ATTR.finditer(quelle, m.start(2), m.end(2)):
        nr = a.lastindex or 1
        if nr > 1:
            yield a[1].lower(), a.start(nr), a.end(nr)


def _xml(quelle: str) -> list[tuple[Lesetext, bool]]:
    lt, pos = Lesetext(), 0
    while (i := quelle.find("<", pos)) >= 0:
        _entziffert(lt, quelle, pos, i)
        for auf, zu, lesen in (("<!--", "-->", True), ("<![CDATA[", "]]>", True), ("<?xml ", "?>", False),
                                ("<?", "?>", True), ("<!", ">", False)):
            if quelle.startswith(auf, i):
                ende = quelle.find(zu, i + len(auf))
                ende = len(quelle) if ende < 0 else ende
                lt.dazu(auf)
                if lesen:
                    lt.dazu(quelle[i + len(auf):ende], i + len(auf), ende, True)
                else:
                    lt.dazu(quelle[i + len(auf):ende])
                lt.dazu(zu)
                pos = min(len(quelle), ende + len(zu))
                break
        else:
            m = _tag(quelle, i)
            if m is None:
                lt.dazu("<", i, i + 1, True)
                pos = i + 1
                continue
            j = i
            for _name, a, b in _attribute(quelle, m):
                lt.dazu(quelle[j:a])
                _entziffert(lt, quelle, a, b)
                j = b
            lt.dazu(quelle[j:m.end()])
            pos = m.end()
    _entziffert(lt, quelle, pos, len(quelle))
    return [(lt, True)]


def _html(quelle: str) -> list[tuple[Lesetext, bool]]:
    """Der sichtbare Text als ein Stueck, wie ihn `html_zu_text` zeigt; dazu
    Titel, Skripte, Kommentare und jedes Attribut fuer sich."""
    haupt, pos = Lesetext(), 0
    offen: set[str] = set()             # Tags, die nie mehr schliessen
    aus: list[tuple[Lesetext, bool]] = [(haupt, True)]

    def neben(a: int, b: int, entziffern: bool, alles: bool, prozent: bool = False) -> None:
        lt = Lesetext()
        if entziffern:
            _entziffert(lt, quelle, a, b, prozent)
        else:
            lt.dazu(quelle[a:b], a, b, True)
        if lt.laenge:
            aus.append((lt, alles))

    while (i := quelle.find("<", pos)) >= 0:
        _entziffert(haupt, quelle, pos, i)
        if quelle.startswith("<!--", i):
            ende = quelle.find("-->", i)
            ende = len(quelle) if ende < 0 else ende
            neben(i + 4, ende, True, False)
            pos = min(len(quelle), ende + 3)
            continue
        if quelle.startswith(("<!", "<?"), i):
            ende = quelle.find(">", i)
            pos = len(quelle) if ende < 0 else ende + 1
            continue
        m = _tag(quelle, i)
        name = m[1].lower() if m else ""
        if m is None or not (name in _HTML_BEKANNT or name in _HTML_STUMM):
            # `<hans@example.ch>` ist Text, ebenso ein einzelnes «<».
            ende = m.end() if m else i + 1
            haupt.dazu(quelle[i:ende], i, ende, True)
            pos = ende
            continue
        for attr, a, b in _attribute(quelle, m):
            neben(a, b, True, attr in _ATTR_TEXT, attr in ("href", "src", "action", "cite"))
        pos = m.end()
        if name in _HTML_BLOCK:
            haupt.dazu("\n")
        if name in ("script", "style", "title") and m[0][1] != "/" and name not in offen:
            zu = re.compile(rf"</{name}\s*>", re.I).search(quelle, pos)
            if zu:
                neben(pos, zu.start(), name == "title", name == "title")
                pos = zu.end()
            else:
                offen.add(name)
    _entziffert(haupt, quelle, pos, len(quelle))
    return aus


_LESER: dict[str, Callable[[str], list[tuple[Lesetext, bool]]]] = {
    ".json": _json, ".xml": _xml, ".html": _html, ".htm": _html}


def _woerterbuecher(wb: Mapping[str, str], endung: str) -> list[Mapping[str, str]]:
    """In JSON und XML zeigt 01 `\\n` und `&amp;` geschrieben; so steht es
    dann auch im Wert. Gesucht wird beides."""
    if endung == ".json":
        zwei = {k: _JSON_FLUCHT.sub(lambda m: _JSON_KURZ.get(m[0][1:], m[0]), v) for k, v in wb.items() if "\\" in v}
    elif endung == ".xml":
        zwei = {k: html.unescape(v) for k, v in wb.items() if "&" in v}
    else:
        zwei = {}
    return [wb, zwei] if zwei else [wb]


def _laengere(eins: list[tuple[int, int, str]], zwei: list[tuple[int, int, str]]) -> list[tuple[int, int, str]]:
    """Beide Listen ohne Ueberschneidung, der laengere Treffer zuerst."""
    aus: list[tuple[int, int, str]] = []
    for f in sorted(eins + zwei, key=lambda f: (f[0], -f[1])):
        if not aus or f[0] >= aus[-1][1]:
            aus.append(f)
        elif f[1] - f[0] > aus[-1][1] - aus[-1][0]:
            aus[-1] = f
    return aus


def _suchen(text: str, endung: str, wbs: list[Mapping[str, str]], alles: bool) -> list[tuple[int, int, str]]:
    funde: list[tuple[int, int, str]] = []
    for nr, wb in enumerate(wbs):
        neu = []
        for a, b, ph in wert_spannen(text, wb, leerraum=True):
            stueck = text[a:b]
            if not alles and not any(c.isalpha() for c in stueck) and sum(c.isdigit() for c in stueck) < 5:
                continue
            if endung in _NACH_ZEILEN and "\n" in stueck and "\n" not in wb[ph]:
                continue            # zwei Zeilen der Tabelle, nicht ein Wert
            neu.append((a, b, ph))
        funde = _laengere(funde, neu) if nr else neu
    if endung in _FELDER and funde:
        spans = [Span(re.sub(r"_\d+[a-z]*\]?$", "", ph).lstrip("["), a, b, source="model") for a, b, ph in funde]
        bleibt = {(s.start, s.end) for s in feldnamen_frei(text, spans)}
        funde = [f for f in funde if f[:2] in bleibt]
    return funde


def ersetzen(quelle: str, endung: str, wb: Mapping[str, str]) -> str:
    """Die Quelle mit Platzhaltern; wie sie aussehen, sagt `schwarz.anzeige`."""
    lesen, wbs = _LESER.get(endung, _schlicht), _woerterbuecher(wb, endung)
    aend: list[tuple[int, int, str]] = []
    for lt, alles in lesen(quelle):
        for von, bis, ph in _suchen(lt.ganz(), endung, wbs, alles):
            neu = schwarz.anzeige(ph)
            for a, b, zahl in lt.stellen(von, bis):
                aend.append((a, b, f'"{neu}"' if zahl and neu else neu))
                neu = ""
    aus, pos = [], 0
    for a, b, neu in sorted(aend):
        if a < pos:                 # zwei Werte in derselben Zahl
            continue
        aus += [quelle[pos:a], neu]
        pos = b
    fertig = "".join(aus) + quelle[pos:]
    for lt, alles in lesen(fertig):
        for _a, _b, ph in _suchen(lt.ganz(), endung, wbs, alles):
            nachlese.befund("In der maskierten Datei stand noch ein Wert", schluessel="text_nachlese",
                            platzhalter=ph.strip("[]"), ort="text")
    return fertig


def _entschluesselt(roh: bytes, endung: str) -> tuple[str, str]:
    if roh.startswith((b"\xff\xfe", b"\xfe\xff")):
        return roh.decode("utf-16", errors="replace"), "utf-16"
    text, kodierung = entschluessle(roh)
    if kodierung.startswith("utf-8"):
        return text, "utf-8-sig" if roh.startswith(b"\xef\xbb\xbf") else "utf-8"
    if endung in (".html", ".htm") and (
            m := re.search(rb"<meta[^>]{0,200}charset\s*=\s*[\"']?([\w-]{2,20})", roh[:4096], re.I)) \
            and zeichensatz_erlaubt(m[1].decode("ascii", "replace")):
        try:
            kodierung = m[1].decode("ascii")
            text = roh.decode(kodierung)
            if text.encode(kodierung) == roh:
                return text, kodierung
        except (LookupError, UnicodeError):
            pass
        text, kodierung = entschluessle(roh)
    return text, kodierung


def text_maskieren(roh: bytes, endung: str, wb: Mapping[str, str], tags: bool = True) -> tuple[bytes, str]:
    """Die maskierte Datei und ihre Endung. Wirft `Abbruch`, wo `lies_daten`
    es tut: was sich nicht lesen laesst, geht nicht ungeprueft hinaus."""
    from core.dokumente import lies_daten
    gelesen = lies_daten(roh, "eingabe" + endung)
    with schwarz.ohne_tags(not tags):
        if endung in ALS_TEXT or roh.startswith(RTF_KOPF):
            return ersetzen(absaetze_straffen(gelesen[0].text), ".txt", wb).encode("utf-8", "replace"), ".txt"
        text, kodierung = _entschluesselt(roh, endung)
        neu = ersetzen(text, endung, wb)
    try:
        return neu.encode(kodierung), endung
    except UnicodeEncodeError:
        pass
    # Der schwarze Block fehlt in cp1252.
    if endung in (".html", ".htm", ".xml"):
        return neu.encode(kodierung, "xmlcharrefreplace"), endung
    if endung == ".json":
        return neu.encode(kodierung, "backslashreplace"), endung
    return neu.encode("utf-8-sig", "replace"), endung
