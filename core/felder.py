"""Beschriftete Felder: «Konfession: reformiert», «Âge<Tab>45», eine Spalte «Alter».

Steht die Beschriftung daneben, ist die Art der Angabe bekannt. Das Modell liess
solche Werte trotzdem oft stehen, wenn der Satz drumherum fehlt (gemessen am
26.12.2026: 15 von 20 Konfessionen und 16 von 30 «Âge» in Tabellen).

Die Beschriftungen je Art stehen im Pack (`nachbearbeitung.yaml`, `felder`).
Zwei Formen:

- Beschriftung und Wert in derselben Zelle («Alter: 45»), in der naechsten, auf
  der naechsten Zeile oder als einzige zwei Zellen einer Zeile («Alter<Tab>45»);
- eine Kopfzeile («Name<Tab>Lohn»), und darunter Zeilen mit gleich vielen Zellen (Tabelle in Word
  oder PowerPoint, CSV). Excel schreibt die Spalte schon vor jeden Wert.
"""
from __future__ import annotations

import re
from collections.abc import Callable, Iterator
from functools import lru_cache
from typing import NamedTuple

from core.masking import Span
from core.woerter import HAUSNUMMER, Woerter, _oder

_JAHR = r"(?:1[89]|20)\d{2}"
_GELD = r"(?:CHF|Fr\.|EUR|€|Franken|francs|franchi)"
_TAUSEND = r"\d{1,3}(?:['’., \u00a0]?\d{3})+(?:[.,](?:\d{2}|[-–]{1,2}))?"
# «Lohn 6200» ohne Doppelpunkt: ab tausend, keine Jahreszahl («Lohn 2024»), und
# danach ist der Eintrag zu Ende oder es folgt, worauf er sich bezieht.
_BETRAG = (rf"[ \u00a0]((?!(?:19|20)\d{{2}}(?![\d.,'’]|[ \u00a0]?{_GELD})){_TAUSEND})(?![\d%])"
           r"(?=[ \u00a0]*(?:$|[\t/|,;)]|\.(?!\d)|(?:brutto|netto|bruts?|nets?|lord[oi]|nett[oi]|gross|pro|par|al|per|im|mtl)\b))")
# Was der Wert sein muss, damit die Regel greift. Gruppe 1 wird verdeckt.
_ZAHLEN: dict[str, re.Pattern[str]] = {
    "AGE": re.compile(r"(1[01]\d|120|\d{1,2})(?![\d.,'’/:-]*\d)(?:[ \u00a0][^\W\d]{1,9}\.?)?$"),
    "DATE": re.compile(rf"({_JAHR}|\d{{1,2}}[./-]\d{{1,2}}[./-](?:{_JAHR}|\d{{2}})|{_JAHR}-\d{{2}}-\d{{2}}"
                       rf"|(?:\d{{1,2}}(?:\.|er|st|nd|rd|th|°)?[ \u00a0])?[^\W\d]{{3,9}}\.?[ \u00a0]{_JAHR})$"),
    "ZIPCODE": re.compile(r"((?:[A-Z]{1,2}-)?\d{4,5})(?=$|[ \u00a0][^\W\d])"),
    "BUILDINGNUM": re.compile(HAUSNUMMER + "$"),
    "AMOUNT": re.compile(rf"((?:{_GELD}[ \u00a0]?)?(?:{_TAUSEND}"
                         r"|\d{3}(?:[.,][-–]{1,2})?|\d{1,3}[.,]\d{2})"
                         rf"(?:[ \u00a0]?{_GELD})?)$"),
}
_STRASSE = re.compile(rf"([^\W\d][^\t\n:;,\d]{{2,40}}?)[ \u00a0]{HAUSNUMMER}(?=$|,)")
_KONTO = re.compile(r"([\w.@+-]{2,40})$")
# Hier genuegt, dass der Wert verdeckt ist, gleich unter welcher Art: «Stein» als
# Nachname und als Name ist dieselbe Person, und die Kennung ist oft genauer.
# Dazu kommt jede Art mit eigener Form aus dem Pack (`feldformen`).
_NUR_LUECKEN = frozenset({"FULLNAME", "GIVENNAME", "USERNAME", "STREET", "BUILDINGNUM", "ZIPCODE", "CITY", "ORG",
                          "AMOUNT"})
# Alle uebrigen Arten: ein kurzer Eintrag aus Woertern, kein Satz.
_WORTE = re.compile(r"([^\W\d][^\t\n:;?!|<>{}\[\]]{0,39})$")
_LEER = re.compile(r"(?:ja|nein|oui|non|s[iì]|yes|none|k\. ?a\.?|n/?a|unbekannt|keine angaben?|online\b.*|offen|inconnue?s?|sconosciut[oa]|unknown|nicht zutreffend|non applicable|non applicabile|not applicable|siehe\b.*|voir\b.*|vedi\b.*|see\b.*)$",
                   re.I)
_OHNE_ZIFFER = frozenset({"RELIGION", "MARITALSTATUS", "NATIONALITY", "SEX", "GIVENNAME", "FULLNAME"})
# «Kinder: keine», «Kinder: gratis» ist kein Vorname.
_NIEMAND = re.compile(r"(?:keine?|aucune?|pas d.*|nessuno|gratis|gratuit|frei|free|no)\b", re.I)
_TRENNER = ("\t", ";", "|", ",")


class _Felder(NamedTuple):
    bekannt: dict[str, str]                 # Beschriftung -> Art
    leer: frozenset[str]                    # erstes Wort eines Hinweises statt eines Werts
    formen: dict[str, re.Pattern[str]]      # Art -> Form des Werts
    betrag: re.Pattern[str] | None          # «Lohn 6200», Gruppe 1 ist die Zahl


@lru_cache(maxsize=4)
def _felder(felder: frozenset[tuple[str, str]], leer: frozenset[str],
            formen: frozenset[tuple[str, str]]) -> _Felder:
    geld = frozenset(w for w, tag in felder if tag == "AMOUNT")
    return _Felder(dict(felder), leer, {**_ZAHLEN, **{tag: re.compile(form) for tag, form in formen}},
                   re.compile(rf"(?<![\w-])(?:{_oder(geld)}){_BETRAG}", re.I) if geld else None)


def _satz(roh: str) -> bool:
    """«Wird von der Leitung ergänzt.» ist kein Eintrag, «CSS Versicherung AG.» schon:
    dort ist jedes Wort gross geschrieben."""
    return roh.endswith(".") and len(roh.split()) > 2 and any(w[0].islower() for w in roh.split())


def _schluessel(roh: str) -> str:
    """«Âge (années) *» -> «âge»: ohne Zusatz in Klammern und ohne Sternchen."""
    if len(roh) > 80:                   # keine Beschriftung, und lange Luecken kosten Zeit
        return ""
    return re.sub(r"\s*\([^()]*\)|[*\"]", "", roh).strip().lower().replace("'", "’")


def _wert(tag: str, text: str, a: int, b: int, felder: _Felder) -> tuple[int, int] | None:
    """Die Stelle des Werts in text[a:b], oder None, wenn dort keiner steht."""
    while a < b and text[a] in ' \u00a0"':
        a += 1
    while b > a and text[b - 1] in ' \u00a0"\r,':
        b -= 1
    roh = text[a:b]
    m = (felder.formen.get(tag) or (_KONTO if tag == "USERNAME" else _WORTE)).match(roh)
    if not m:
        return None
    if tag == "GIVENNAME" and _NIEMAND.match(roh):
        return None
    if tag not in felder.formen and roh.split()[0].lower().rstrip(".,") in felder.leer:
        return None
    if tag in _OHNE_ZIFFER and any(c.isdigit() for c in roh):       # «Religion»: «Zimmer 3» im Stundenplan
        return None
    if tag not in felder.formen and (len(roh.split()) > 4 or _LEER.match(roh) or _schluessel(roh) in felder.bekannt
                                     or _satz(roh)):
        return None
    # Der Punkt am Ende des Satzes gehoert nicht zum Namen: «CSS» und «CSS.» sind dieselbe Kasse.
    ende = m.end(1) - (tag not in felder.formen and m[1].endswith("."))
    return a + m.start(1), a + ende


def _werte(tag: str, text: str, a: int, b: int, felder: _Felder) -> Iterator[tuple[str, int, int]]:
    """Wie `_wert`, mit der Art. Eine Adresse sind zwei: Strasse und Hausnummer."""
    if tag == "STREET":
        if m := _STRASSE.match(text[a:b].strip()):
            a = text.index(m[0], a)
            yield "STREET", a + m.start(1), a + m.end(1)
            yield "BUILDINGNUM", a + m.start(2), a + m.end(2)
    elif w := _wert(tag, text, a, b, felder):
        yield tag, *w


def _zellen(zeile: str, ort: int, trenner: str) -> list[tuple[int, int]]:
    aus = []
    for teil in zeile.split(trenner):
        aus.append((ort, ort + len(teil)))
        ort += len(teil) + 1
    return aus


def _spalten(text: str, zellen: list[tuple[int, int]], bekannt: dict[str, str]) -> dict[int, str]:
    """Die bekannten Spalten einer Kopfzeile, leer, wenn es keine ist. Bei zwei
    Zellen («Name<Tab>Lohn») muss die zweite eine Beschriftung sein."""
    werte = [text[a:b].strip() for a, b in zellen]
    if len(werte) < 2 or (len(werte) == 2 and _schluessel(werte[1]) not in bekannt):
        return {}
    if any(len(w) > 40 or any(c.isdigit() for c in w) or ":" in w for w in werte):
        return {}
    return {i: bekannt[k] for i, w in enumerate(werte) if (k := _schluessel(w)) in bekannt}


def _notizen(text: str, listen: Woerter, felder: _Felder) -> Iterator[tuple[str, int, int]]:
    """Angaben ohne Doppelpunkt: «Tel. Studer / Lohn 6200 / verh. / 48 J.»."""
    kurz, ort = dict(listen.kurzangaben), 0
    for zeile in text.split("\n"):
        anfang, ort = ort, ort + len(zeile) + 1
        betraege = [("AMOUNT", anfang + m.start(1), anfang + m.end(1))
                    for m in felder.betrag.finditer(zeile)] if felder.betrag else []
        yield from betraege
        if len(zeile) > 400:            # ein Absatz, keine Notiz
            continue
        stellen = []
        for m in re.finditer(r"[^/,;|\t]+", zeile):
            stueck = m[0].strip()
            a = anfang + m.start() + m[0].find(stueck)
            if tag := kurz.get(stueck.lower()):
                stellen.append((tag, a, a + len(stueck)))
            elif (jahre := listen.alter_kurz.fullmatch(stueck)) and int(jahre[1]) <= 120:
                stellen.append(("AGE", a, a + jahre.end(1)))
        if len({tag for tag, _, _ in [*stellen, *betraege]}) > 1:
            yield from stellen


def finde(text: str, listen: Woerter) -> Iterator[tuple[str, int, int]]:
    """Art, Anfang und Ende jeder Angabe, die ihre Art selbst nennt, geordnet."""
    felder = _felder(listen.felder, listen.feldhinweise, listen.feldformen)
    ende = 0
    # Eine Beschriftung mit Doppelpunkt geht vor.
    for tag, a, b, _ in sorted([*((*t, 0) for t in _beschriftet(text, felder)), *((*t, 1) for t in _notizen(text, listen, felder))],
                               key=lambda t: (t[1], t[3])):
        if a >= ende:
            yield tag, a, b
            ende = b


def _beschriftet(text: str, felder: _Felder) -> Iterator[tuple[str, int, int]]:
    """Werte neben einer Beschriftung oder unter einer Kopfzeile."""
    bekannt = felder.bekannt
    if not bekannt:
        return
    spalten: dict[int, str] = {}
    trenner, breite, ort = "\t", 0, 0
    wartet = None                       # «Konfession:», der Wert steht darunter
    for zeile in text.split("\n"):
        anfang, ort = ort, ort + len(zeile) + 1
        if spalten:
            zellen = _zellen(zeile, anfang, trenner)
            if len(zellen) == breite and not (trenner == "," and ", " in zeile) \
                    and not (breite == 2 and _schluessel(text[slice(*zellen[0])]).rstrip(": ") in bekannt):
                for i, tag in spalten.items():
                    yield from _werte(tag, text, *zellen[i], felder)
                continue
            spalten = {}
        zellen = _zellen(zeile, anfang, "\t")
        if wartet and len(zellen) == 1:
            yield from _werte(wartet, text, *zellen[0], felder)
        wartet = None
        if len(zellen) == 2 and (t := bekannt.get(_schluessel(text[slice(*zellen[0])]).rstrip(": "))):
            if werte := list(_werte(t, text, *zellen[1], felder)):
                yield from werte
                continue
        for nr, (a, b) in enumerate(zellen):
            davor, doppelpunkt, dahinter = text[a:b].partition(":")
            if not doppelpunkt or len(davor) > 60 or not (t := bekannt.get(_schluessel(davor))):
                continue
            von, bis = a + len(davor) + 1, b
            if not dahinter.strip():    # «Alter:<Tab>45<Tab>Beruf:<Tab>Koch»
                if nr + 1 == len(zellen):
                    wartet = t if nr == 0 else None
                    continue
                von, bis = zellen[nr + 1]
            yield from _werte(t, text, von, bis, felder)
        for z in _TRENNER:
            if zeile.count(z) >= (1 if z == "\t" else 2) and not (z == "," and ", " in zeile):    # sonst Fliesstext
                kopf = _zellen(zeile, anfang, z)
                spalten, trenner, breite = _spalten(text, kopf, bekannt), z, len(kopf)
                if spalten:
                    break


def _verdeckt(text: str, a: int, b: int, drin: list[Span], listen: Woerter) -> bool:
    """Liegt alles unter einer Spanne, bis auf Titel, Bindewoerter und Zeichen?"""
    offen = "".join(" " if any(s.start <= i < s.end for s in drin) else text[i] for i in range(a, b))
    return all(w.lower() in listen.titel or w.lower() in listen.bindewoerter
               for w in re.findall(r"[^\W_]+", offen))


def beschriftete_felder(text: str, spans: list[Span], listen: Woerter,
                        im_klartext: Callable[[str], bool] = lambda _: False) -> list[Span]:
    """Beschriftete Werte ganz und unter ihrer Art verdecken (seit 3.5.0).

    Muster und eigene Regeln bleiben, wie sie sind. Laesst der Anwender die Art
    im Klartext, aendert sich nichts: was das Modell darin sah, koennte ein Name
    sein.
    """
    neu: list[Span] = []
    weg: set[int] = set()
    geordnet = sorted(spans, key=lambda s: s.start)
    i = 0
    luecken = _NUR_LUECKEN | {tag for tag, _ in listen.feldformen}
    for tag, a, b in finde(text, listen):
        if im_klartext(tag):
            continue
        while i < len(geordnet) and geordnet[i].end <= a:
            i += 1
        drin, k = [], i
        while k < len(geordnet) and geordnet[k].start < b:
            drin.append(geordnet[k])
            k += 1
        if tag in luecken and _verdeckt(text, a, b, drin, listen):
            continue
        # Eine Jahreszahl hielt das Muster fuer Postleitzahlen fuer eine. Bleibt die
        # Art eines Treffers im Klartext, deckt er nichts zu.
        fest = [s for s in drin if not (s.source == "model" and im_klartext(s.tag)) and (s.start < a or s.end > b
                or (s.source != "model" and not (tag == "DATE" and s.tag == "ZIPCODE")))]
        weg |= {id(s) for s in drin if s not in fest}
        ort = a
        for s in [*fest, Span(tag, b, b)]:
            stueck = text[ort:s.start].strip()
            if ort < s.start and stueck:
                von = text.index(stueck, ort)
                neu.append(Span(tag, von, von + len(stueck), source="model"))
            ort = max(ort, s.end)
    if not neu:
        return spans
    return sorted([s for s in spans if id(s) not in weg] + neu, key=lambda s: s.start)
