"""PDF-Stroeme lesen, ohne MuPDF: Werte, Filter auspacken, Objektstroeme.

Helfer der Wache in `pdf.py`; entschieden wird dort.
"""

from __future__ import annotations

import re
import zlib
from typing import Any

_PDF_ZEICHEN = rb"[^\s\x00/\[\]<>()%{}]"
_PDF_HEX = re.compile(rb"#([0-9A-Fa-f]{2})")
_PDF_LEER = rb"[\s\x00]"
# Ein String ohne Verschachtelung. Ein `%` darin ist kein Kommentar: `(100%)`
# loeschte sonst den Rest der Zeile samt `/Filter` (Gegenpruefung 27.11.2026).
_PDF_STRING = re.compile(rb"\((?:[^()\\]|\\.)*\)", re.S)
_PDF_LEXEM = re.compile(rb"[(%]|\bstream(?:\r\n|\r|\n)")


def _pdf_klartext(daten: bytes) -> bytes:
    """Die Datei ohne Strings, Kommentare und Strominhalte, in EINEM Durchgang.

    Drei Suchmuster nacheinander liessen sich gegeneinander ausspielen: ein
    Kommentar `% (` vor einem String mit `%` loeschte das Woerterbuch samt
    Filter, ein `]` in einem Kommentar beendete das Filter-Array, und ein
    `trailer << /Encrypt >>` im INHALT eines Stroms galt als Verschluesselung
    (Gegenpruefung 28.11.2026). Von links nach rechts gelesen wie von MuPDF:
    was in einem String steht, ist kein Kommentar, was in einem Kommentar
    steht, kein String, und ein Strominhalt ist keines von beiden.
    """
    aus = bytearray()
    i, n = 0, len(daten)
    while i < n:
        m = _PDF_LEXEM.search(daten, i)
        if not m:
            aus += daten[i:]
            break
        aus += daten[i:m.start()]
        j = m.start()
        if daten[j:j + 1] == b"%":
            ende = j
            while ende < n and daten[ende] not in b"\r\n":
                ende += 1
            aus += b" "
            i = ende
        elif daten[j:j + 1] == b"(":
            tiefe, k = 0, j
            while k < n:
                c = daten[k]
                if c == 0x5C:          # Backslash
                    k += 2
                    continue
                if c == 0x28:
                    tiefe += 1
                elif c == 0x29:
                    tiefe -= 1
                    if tiefe == 0:
                        break
                k += 1
            aus += b" "
            i = k + 1
        else:                          # stream … endstream ueberspringen
            ende = daten.find(b"endstream", m.end())
            aus += b" stream "
            i = n if ende < 0 else ende
    return bytes(aus)


_PDF_TOKEN = re.compile(
    rb"[\s\x00]+|%[^\r\n]*|<<|>>|[\[\]{}]|/" + _PDF_ZEICHEN + rb"*|"
    + _PDF_ZEICHEN + rb"+|.", re.S)
_ZAHL = re.compile(rb"[+-]?\d+")
_UNLESBAR = object()
_FEHLER = object()
# Bildfilter: MuPDF liest einen Objektstrom nicht durch sie, und ihr Ergebnis
# ist kein Text. Danach wird nicht weiter ausgepackt.
_PDF_BILDFILTER = frozenset({b"/DCTDecode", b"/DCT", b"/CCITTFaxDecode", b"/CCF",
                             b"/JBIG2Decode", b"/JPXDecode"})


def _naechstes(daten: bytes, i: int) -> re.Match[bytes] | None:
    """Das naechste Lexem ab `i`, ohne Leerraum und Kommentare."""
    m = _PDF_TOKEN.match(daten, i)
    while m is not None and m.group(0)[:1] in b" \t\r\n\f\x00%":
        m = _PDF_TOKEN.match(daten, m.end())
    return m


def _wert(daten: bytes, i: int, tiefe: int = 0) -> tuple[Any, int]:
    """Ein PDF-Wert ab `i`, gelesen wie von MuPDF.

    Name (bytes mit `/`, #xx aufgeloest), ganze Zahl, Liste, dict, Verweis
    (`("R", n)`) oder None fuer `null`. Strings und alles andere sind
    `_UNLESBAR`, ein Wert ohne Bedeutung fuer die Filter. `_FEHLER` heisst:
    das ist kein Woerterbuch, das MuPDF so lesen wuerde.
    """
    m = _naechstes(daten, i)
    if m is None or tiefe > 64:
        return _FEHLER, len(daten)
    t, i = m.group(0), m.end()
    if t == b"(":
        s = _PDF_STRING.match(daten, m.start())
        if s is None:
            # Verschachtelte Klammern: von Hand zaehlen.
            ebene, j = 0, m.start()
            while j < len(daten):
                c = daten[j]
                if c == 0x5C:
                    j += 2
                    continue
                ebene += (c == 0x28) - (c == 0x29)
                j += 1
                if ebene == 0:
                    return _UNLESBAR, j
            return _FEHLER, len(daten)
        return _UNLESBAR, s.end()
    if t == b"<<":
        aus: dict[bytes, Any] = {}
        while True:
            m = _naechstes(daten, i)
            if m is None:
                return _FEHLER, len(daten)
            if m.group(0) == b">>":
                return aus, m.end()
            if not m.group(0).startswith(b"/"):
                return _FEHLER, m.end()
            schluessel = _PDF_HEX.sub(lambda h: bytes([int(h[1], 16)]), m.group(0))
            v, i = _wert(daten, m.end(), tiefe + 1)
            if v is _FEHLER:
                return _FEHLER, i
            aus[schluessel] = v      # wie MuPDF: der letzte gewinnt
    if t == b"<":
        ende = daten.find(b">", i)
        return (_UNLESBAR, ende + 1) if ende >= 0 else (_FEHLER, len(daten))
    if t == b"[":
        liste: list[Any] = []
        while True:
            m = _naechstes(daten, i)
            if m is None:
                return _FEHLER, len(daten)
            if m.group(0) == b"]":
                return liste, m.end()
            v, i = _wert(daten, i, tiefe + 1)
            if v is _FEHLER:
                return _FEHLER, i
            liste.append(v)
    if t.startswith(b"/"):
        return _PDF_HEX.sub(lambda h: bytes([int(h[1], 16)]), t), i
    if t == b"null":
        return None, i
    if _ZAHL.fullmatch(t):
        r = _PDF_VERWEIS.match(daten, m.start())
        return (("R", int(r[1])), r.end()) if r else (int(t), i)
    if t in (b">>", b"]"):
        return _FEHLER, i
    return _UNLESBAR, i


def _stromwoerterbuch(roh: bytes, strom: int) -> dict[bytes, Any] | None:
    """Das Woerterbuch direkt vor dem Schluesselwort `stream` bei `strom`.

    Zuerst ab dem letzten `obj`, der gewoehnliche Fall. Ein `obj` in einem
    String des Woerterbuchs verkuerzte das; dann wird weiter vorne gesucht:
    das erste `<<`, dessen Woerterbuch genau vor `stream` endet. None: vor
    diesem `stream` steht kein Woerterbuch, MuPDF liest dort keinen Strom.
    """
    def versuch(ab: int) -> dict[bytes, Any] | None:
        v, ende = _wert(roh, ab)
        if isinstance(v, dict) and _leer_ab(roh, ende) == strom:
            return v
        return None
    obj = roh.rfind(b"obj", 0, strom)
    start = roh.find(b"<<", max(0, obj), strom)
    if start >= 0 and (d := versuch(start)) is not None:
        return d
    fenster = max(0, strom - 65536)
    k = roh.find(b"<<", fenster, strom)
    while k >= 0:
        if k != start and (d := versuch(k)) is not None:
            return d
        k = roh.find(b"<<", k + 2, strom)
    return None


def _lzw(daten: bytes, frueh: int) -> bytes:
    """LZWDecode wie in PDF: 9 bis 12 Bit, 256 leert, 257 endet."""
    aus = bytearray()
    tabelle = [bytes([i]) for i in range(256)] + [b"", b""]
    breite, puffer, bits, vorher = 9, 0, 0, b""
    for byte in daten:
        puffer, bits = (puffer << 8) | byte, bits + 8
        while bits >= breite:
            bits -= breite
            code = (puffer >> bits) & ((1 << breite) - 1)
            if code == 256:
                tabelle, breite, vorher = tabelle[:258], 9, b""
                continue
            if code == 257:
                return bytes(aus)
            if code < len(tabelle):
                eintrag = tabelle[code]
            elif code == len(tabelle) and vorher:
                eintrag = vorher + vorher[:1]
            else:
                return bytes(aus)
            aus += eintrag
            if len(aus) > _PDF_AUSGEPACKT:
                return bytes(aus[:_PDF_AUSGEPACKT])
            if vorher and len(tabelle) < 4096:
                tabelle.append(vorher + eintrag[:1])
            vorher = eintrag
            if len(tabelle) + frueh >= (1 << breite) and breite < 12:
                breite += 1
    return bytes(aus)


def _lauflaenge(daten: bytes) -> bytes:
    aus, i = bytearray(), 0
    while i < len(daten) and len(aus) <= _PDF_AUSGEPACKT:
        n = daten[i]
        if n == 128:
            break
        if n < 128:
            aus += daten[i + 1:i + 2 + n]
            i += n + 2
        else:
            aus += daten[i + 1:i + 2] * (257 - n)
            i += 2
    return bytes(aus)


def _flate(daten: bytes) -> bytes:
    """Wie MuPDF: bei einem Fehler zaehlt, was bis dahin ausgepackt war."""
    d, aus = zlib.decompressobj(), bytearray()
    try:
        for a in range(0, len(daten), 1 << 16):
            aus += d.decompress(daten[a:a + (1 << 16)], _PDF_AUSGEPACKT - len(aus))
            if len(aus) >= _PDF_AUSGEPACKT or d.eof:
                break
    except zlib.error:
        pass
    return bytes(aus)


def _ascii_hex(daten: bytes) -> bytes:
    ziffern = re.sub(rb"[\s\x00]", b"", daten.split(b">")[0])
    gut = re.match(rb"[0-9A-Fa-f]*", ziffern)
    ziffern = gut.group(0) if gut else b""
    if len(ziffern) % 2:
        ziffern += b"0"
    return bytes.fromhex(ziffern.decode())


def _ascii85(daten: bytes) -> bytes:
    import base64
    teil = re.sub(rb"[\s\x00]", b"", daten.split(b"~>")[0])
    # Bis zum ersten fehlerhaften Fuenfer: was davor stand, liest auch MuPDF.
    while teil:
        try:
            return base64.a85decode(teil + b"~>", adobe=True)
        except ValueError:
            teil = teil[:-1]
    return b""


def _praediktor(daten: bytes, parameter: dict[bytes, Any],
                genug: Any = None) -> bytes | None:
    """`/Predictor` 2 (TIFF, 8 Bit) und 10 bis 15 (PNG, alle fuenf Zeilenarten).

    None, wo diese Wache anders lesen koennte als MuPDF: TIFF mit anderer
    Bittiefe, ungueltige Werte, eine PNG-Zeilenart ueber 4 (Gegenpruefung
    7.12.2026, O8-G6: Paeth fehlte, und ein unlesbarer Strom galt als
    harmlos). `genug(bisher)` darf frueh abbrechen, sobald entschieden ist,
    dass der Strom nicht gelesen werden muss.
    """
    art = parameter.get(b"/Predictor", 1)
    if art in (None, 1) or (isinstance(art, int) and 2 < art < 10) or art is _UNLESBAR:
        return daten
    farben = parameter.get(b"/Colors", 1)
    tiefe = parameter.get(b"/BitsPerComponent", 8)
    spalten = parameter.get(b"/Columns", 1)
    if not all(isinstance(w, int) for w in (art, farben, tiefe, spalten)):
        return None
    if art > 15 or tiefe not in (1, 2, 4, 8, 16) or not 1 <= farben <= 32 or spalten < 1:
        return None
    bpp = max(1, (farben * tiefe + 7) // 8)
    breite = (farben * tiefe * spalten + 7) // 8
    if art == 2:
        if tiefe != 8:
            return None
        aus = bytearray()
        for a in range(0, len(daten), breite):
            z = bytearray(daten[a:a + breite])
            for x in range(bpp, len(z)):
                z[x] = (z[x] + z[x - bpp]) & 255
            aus += z
            if genug is not None and genug(aus):
                break
        return bytes(aus)
    aus, vorher = bytearray(), bytes(breite)
    for a in range(0, len(daten), breite + 1):
        typ = daten[a]
        z = bytearray(daten[a + 1:a + 1 + breite])
        n = len(z)
        if typ > 4:
            return None
        if not any(z) and (typ < 2 or not any(vorher)):
            pass                     # Leere Flaeche: bleibt null, ohne Schleife
        elif typ == 2 and not any(z):
            z = bytearray(vorher[:n])
        elif typ == 1:
            for x in range(bpp, n):
                z[x] = (z[x] + z[x - bpp]) & 255
        elif typ == 2:
            z = bytearray((u + o) & 255 for u, o in zip(z, vorher, strict=False))
        elif typ == 3:
            for x in range(n):
                z[x] = (z[x] + ((z[x - bpp] if x >= bpp else 0) + vorher[x]) // 2) & 255
        elif typ == 4:
            for x in range(n):
                li = z[x - bpp] if x >= bpp else 0
                ob = vorher[x]
                lo = vorher[x - bpp] if x >= bpp else 0
                p = li + ob - lo
                pa, pb, pc = abs(p - li), abs(p - ob), abs(p - lo)
                z[x] = (z[x] + (li if pa <= pb and pa <= pc else ob if pb <= pc else lo)) & 255
        aus += z
        vorher = bytes(z) + bytes(breite - n)
        if genug is not None and genug(aus):
            break
    return bytes(aus)


def _strom_auspacken(kopf: dict[bytes, Any], daten: bytes,
                     genug: Any = None) -> bytes | None:
    """Ein Strom nach seinen Filtern, so wie MuPDF ihn liest.

    Gemessen am 8.12.2026 an PyMuPDF: `/Filter` oder `/F`, `/DecodeParms`
    oder `/DP`; ein Array von Parametern gilt nur fuer ein Array von Filtern,
    ein Woerterbuch nur fuer einen einzelnen Namen; ein unbekannter Filter
    laesst den Strom unveraendert. None, wo diese Wache nicht sicher gleich
    liest: ein Verweis als Filter oder Parameter, ein Praediktor, den
    `_praediktor()` nicht kennt.
    """
    filter_ = kopf.get(b"/Filter", kopf.get(b"/F"))
    parameter = kopf.get(b"/DecodeParms", kopf.get(b"/DP"))
    if isinstance(filter_, bytes):
        kette = [(filter_, parameter)]
    elif isinstance(filter_, list):
        kette = [(f, parameter[i] if isinstance(parameter, list) and i < len(parameter)
                  else None) for i, f in enumerate(filter_)]
    elif filter_ is None or filter_ is _UNLESBAR:
        return daten
    else:
        return None
    for f, p in kette:
        # Ein Verweis (Tupel), ein Woerterbuch oder ein Array als Filter:
        # nicht gemessen, also abweisen. Bis 2.8 warf ein Woerterbuch hier
        # `TypeError` (gefunden mit tools/fuzz_leser.py); abgewiesen wurde es
        # nur zufaellig. `null` bleibt ein unbekannter Filter wie gemessen
        # (Punkt 3 in tests/test_varianten.py).
        if isinstance(f, (tuple, dict, list)) or (isinstance(p, tuple) and f in (
                b"/FlateDecode", b"/Fl", b"/LZWDecode", b"/LZW")):
            return None
        if f in _PDF_BILDFILTER:
            return daten
        if f in (b"/FlateDecode", b"/Fl", b"/LZWDecode", b"/LZW"):
            if f in (b"/FlateDecode", b"/Fl"):
                daten = _flate(daten)
            else:
                frueh = p.get(b"/EarlyChange", 1) if isinstance(p, dict) else 1
                daten = _lzw(daten, 1 if frueh != 0 else 0)
            if isinstance(p, dict):
                ergebnis = _praediktor(daten, p, genug)
                if ergebnis is None:
                    return None
                daten = ergebnis
        elif f in (b"/ASCIIHexDecode", b"/AHx"):
            daten = _ascii_hex(daten)
        elif f in (b"/ASCII85Decode", b"/A85"):
            daten = _ascii85(daten)
        elif f in (b"/RunLengthDecode", b"/RL"):
            daten = _lauflaenge(daten)
    return daten


_ZAHLZEICHEN = frozenset(b"+-.0123456789")


def _objektstrom_anfang(daten: bytes | bytearray, i: int) -> tuple[bool | None, int]:
    """Ab `i` (hinter Leerraum und Kommentaren): beginnt hier ein Kopf, den
    MuPDF als Objektstrom liest? Gibt den Entscheid und die Stelle, bis zu
    der gelesen ist.

    MuPDF liest erst Paare ganzer Zahlen. Eine Zahl, auf die unmittelbar
    etwas anderes als Leerraum, Kommentar oder ein weiteres Zahlzeichen
    folgt, ist kein solcher Kopf: das trennt ein Bild mit einer Flaeche vom
    Grauwert 53 (`5555…`) von einem Objektstrom, ohne es ganz auszupacken.
    """
    n = len(daten)
    if i >= n:
        return None, i
    if daten[i] not in _ZAHLZEICHEN:
        return False, i
    j = i
    while j < n and daten[j] in _ZAHLZEICHEN:
        j += 1
    if j >= n:
        return None, i
    return daten[j] in b" \t\r\n\f\x00%", i


def _als_objektstrom(daten: bytes) -> bool:
    """Koennte MuPDF diesen Inhalt als Objektstrom lesen?

    Ueber Leerraum UND Kommentare hinweg, wie MuPDF: `%c` vor dem Kopf liess
    einen Objektstrom an `_PDF_OBJSTM_KOPF` vorbei (8.12.2026, gemessen).
    Im Zweifel ja.
    """
    entscheid, _ = _objektstrom_anfang(daten, _leer_ab(daten, 0))
    return entscheid is not False


def _kein_objektstrom() -> Any:
    """Fuer `_praediktor(genug=…)`: True, sobald feststeht, dass der Strom
    kein Objektstrom sein kann.

    Merkt sich, wie weit gelesen ist. Von vorn zu suchen waere bei einem Bild
    mit schwarzem Kopf (lauter Nullbytes, also Leerraum) quadratisch.
    """
    stand = 0

    def genug(bisher: bytearray) -> bool:
        nonlocal stand
        i, n = stand, len(bisher)
        while i < n:
            c = bisher[i]
            if c in b" \t\r\n\f\x00":
                i += 1
            elif c == 0x25:
                ende = [k for k in (bisher.find(b"\r", i), bisher.find(b"\n", i)) if k >= 0]
                if not ende:
                    break
                i = min(ende)
            else:
                entscheid, i = _objektstrom_anfang(bisher, i)
                stand = i
                return entscheid is False
        stand = i
        return False
    return genug


_PDF_VERWEIS = re.compile(rb"[+]?(\d+)" + _PDF_LEER + rb"+[+]?(\d+)"
                          + _PDF_LEER + rb"+R(?!" + _PDF_ZEICHEN + rb")")
# `stream` endet mit CRLF, LF oder einem blossen CR: MuPDF nimmt alle drei.
# Nur `\r?\n` uebersah den dritten (Gegenpruefung 27.11.2026).
_PDF_STROM = re.compile(rb"\bstream(?:\r\n|\r|\n)")
_PDF_AUSGEPACKT = 64 * 1_000_000


def _filterwert(daten: bytes, ab: int) -> bytes:
    """Der Wert nach einem Filterschluessel: ein Array ganz, sonst kurz."""
    i = ab
    while i < len(daten) and daten[i] in b" \t\r\n\f\x00":
        i += 1
    if daten[i:i + 1] == b"[":
        # Bis zur passenden Klammer, ueber Strings und innere Arrays hinweg:
        # `[(]) 7 0 R]` und `[[] 7 0 R]` endeten sonst vor dem Verweis. Ohne
        # Laengengrenze: 4100 Leerzeichen vor dem Verweis liessen ihn sonst
        # hinter dem Ende stehen (Gegenpruefung 28.11.2026).
        tiefe, j, ende = 0, i, len(daten)
        while j < ende:
            c = daten[j:j + 1]
            if c == b"(":
                m = _PDF_STRING.match(daten, j)
                j = m.end() if m else j + 1
                continue
            if c == b"[":
                tiefe += 1
            elif c == b"]":
                tiefe -= 1
                if tiefe == 0:
                    return daten[i:j + 1]
            j += 1
        return daten[i:ende]
    # Nur ein Verweis an dieser Stelle zaehlt. Nach einem Namen geht das
    # Woerterbuch weiter: `/Filter /FlateDecode /Length 7 0 R` ist gesund.
    t = _PDF_VERWEIS.match(daten, i)
    return t.group(0) if t else b""


def _objektstrom_inhalt(daten: bytes, ab: int,
                        bis: int | None = None) -> bytes | None:
    """Einen Flate-Strom ausgepackt, oder None, wenn es keiner ist."""
    try:
        return zlib.decompressobj().decompress(
            memoryview(daten)[ab:bis], _PDF_AUSGEPACKT)
    except zlib.error:
        return None


def _in_stromkopf(daten: bytes, ab: int) -> bool:
    """Steht die Stelle `ab` direkt im Woerterbuch eines Stroms?

    Von `ab` vorwaerts bis zum Ende des Woerterbuchs, in dem sie steht, dann
    muss `stream` folgen. Strings und Kommentare werden uebersprungen, ein
    `obj` darin verkuerzt nichts. Ein verschachteltes Woerterbuch
    (`/DecodeParms<</F …>>`) zaehlt nicht: dort liest MuPDF keinen Filter.
    """
    tiefe, i, n = 0, ab, len(daten)
    while i < n:
        c = daten[i:i + 1]
        if c == b"(":
            ebene, i = 1, i + 1
            while i < n and ebene:
                if daten[i:i + 1] == b"\\":
                    i += 2
                    continue
                if daten[i:i + 1] == b"(":
                    ebene += 1
                elif daten[i:i + 1] == b")":
                    ebene -= 1
                i += 1
            continue
        if c == b"%":
            while i < n and daten[i:i + 1] not in (b"\r", b"\n"):
                i += 1
            continue
        if daten.startswith(b"<<", i):
            tiefe, i = tiefe + 1, i + 2
            continue
        if daten.startswith(b">>", i):
            if tiefe == 0:
                return _PDF_STROM.match(daten, _leer_ab(daten, i + 2)) is not None
            tiefe, i = tiefe - 1, i + 2
            continue
        if c == b"<":
            ende = daten.find(b">", i)
            i = ende + 1 if ende >= 0 else n
            continue
        i += 1
    return False


def _leer_ab(daten: bytes, i: int) -> int:
    """Leerraum UND Kommentare ueberspringen: `>> %c\nstream` ist ein Strom."""
    while i < len(daten):
        if daten[i] in b" \t\r\n\f\x00":
            i += 1
        elif daten[i:i + 1] == b"%":
            while i < len(daten) and daten[i] not in b"\r\n":
                i += 1
        else:
            break
    return i
