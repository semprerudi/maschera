"""PDF-Wache: verdeckte Filter, Brotli, Verschluesselung, Groesse.

Teil von `core/dokumente/` (seit 2.8.0 aufgeteilt, Gemini Ge1).
"""

from __future__ import annotations

from typing import Any

import re
import zlib

from core.hinweise import Abbruch


# ---------------------------------------------------------------------------
# PDF
# ---------------------------------------------------------------------------

# ⚠️ KEIN BROTLI AN MUPDF (CVE-2026-111497, Schreibzugriff ausserhalb des
# Puffers im Brotli-Decoder). PyMuPDF bringt Brotli 1.2.0 statisch mit, und
# keine Fassung hat den Fix. Gemessen am 31.10.2026 mit harmlosen Proben:
# MuPDF dekodiert `/Filter` und ebenso `/F`, `BrotliDecode` und ebenso `Br`,
# als Name, im Array, indirekt, mit #xx im Namen, und in Inline-Bildern schon
# beim Textauszug. Ein kaputter Brotli-Strom laesst es zudem haengen.
#
# NICHT SUCHEN, UEBERSCHREIBEN. Die erste Fassung suchte Schluessel und Wert
# und liess sich mit Kommentaren, Strings und verschachtelten Schluesseln
# umgehen (Gegenlese 31.10.2026). Jetzt wird jeder Brotli-Name in der Datei
# durch einen gleich langen, unbekannten Namen ersetzt, wo immer er steht. Dann
# gibt es keinen Filter mehr, den MuPDF aufrufen koennte, und es braucht keinen
# Kontext. Was erst nach dem Dekodieren sichtbar wird (Objektstroeme, Inline-
# Bilder), prueft `pdf_pruefen()` nach dem Oeffnen und vor dem Textauszug.
_PDF_ZEICHEN = rb"[^\s\x00/\[\]<>()%{}]"
_PDF_NAME = re.compile(rb"/" + _PDF_ZEICHEN + rb"*")
_PDF_HEX = re.compile(rb"#([0-9A-Fa-f]{2})")
_PDF_BROTLI = (b"/Br", b"/BrotliDecode")
_PDF_ERSATZ = b"/~b"
_PDF_LEER = rb"[\s\x00]"
_PDF_KOMMENTAR = re.compile(rb"%[^\r\n]*")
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


def _verschluesselt(daten: bytes) -> bool:
    """`/Encrypt` im Trailer oder im Woerterbuch eines Xref-Stroms.

    Irgendwo in der Datei genuegte nicht: ein Koederobjekt `<</Encrypt 1>>`
    schaltete sonst die Pruefung der Objektstroeme ab (Gegenpruefung
    28.11.2026).
    """
    for t in re.finditer(rb"trailer\s*<<", daten):
        if _PDF_ENTSCHLUESSELT.search(daten, t.end(), t.end() + 4096):
            return True
    for t in re.finditer(rb"/Type\s*/XRef(?!" + _PDF_ZEICHEN + rb")", daten):
        anfang = daten.rfind(b"obj", 0, t.start())
        ende = daten.find(b"stream", t.end())
        if anfang >= 0 and ende >= 0 and _PDF_ENTSCHLUESSELT.search(daten, anfang, ende):
            return True
    return False
_PDF_FILTERSCHLUESSEL = re.compile(rb"/(Filter|F)(?!" + _PDF_ZEICHEN + rb")")
_PDF_VERWEIS = re.compile(rb"[+]?(\d+)" + _PDF_LEER + rb"+[+]?(\d+)"
                          + _PDF_LEER + rb"+R(?!" + _PDF_ZEICHEN + rb")")
# `stream` endet mit CRLF, LF oder einem blossen CR: MuPDF nimmt alle drei.
# Nur `\r?\n` uebersah den dritten (Gegenpruefung 27.11.2026).
_PDF_STROM = re.compile(rb"\bstream(?:\r\n|\r|\n)")
_PDF_OBJSTM_KOPF = re.compile(rb"[\s\x00]*\d+[\s\x00]+\d+[\s\x00]")
_PDF_ENTSCHLUESSELT = re.compile(rb"/Encrypt(?!" + _PDF_ZEICHEN + rb")")
_PDF_AUSGEPACKT = 64 * 1_000_000
_PDF_INLINE = re.compile(rb"(?<!" + _PDF_ZEICHEN + rb")BI(?=[\s\x00/%])")
_PDF_ERSETZT = re.compile(rb"/~b~*")
_PDF_NUR_NAMEN = re.compile(rb"\s*\[?\s*(?:/" + _PDF_ZEICHEN + rb"*\s*)+\]?\s*")


def _ist_brotli(name: bytes) -> bool:
    return (_PDF_HEX.sub(lambda m: bytes([int(m[1], 16)]), name)
            in _PDF_BROTLI)


def _enthaelt_brotli(daten: bytes) -> bool:
    return any(_ist_brotli(t) or _PDF_ERSETZT.fullmatch(t)
               for t in _PDF_NAME.findall(daten))


def pdf_entschaerfen(roh: bytes) -> bytes:
    """Jeden Brotli-Namen ueberschreiben, gleich lang, damit Offsets stimmen."""
    def ersatz(m: re.Match[bytes]) -> bytes:
        t = m.group(0)
        return _PDF_ERSATZ.ljust(len(t), b"~") if _ist_brotli(t) else t
    return _PDF_NAME.sub(ersatz, roh)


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


def pdf_verdeckter_filter(roh: bytes) -> bool:
    """Ein Filter, den `pdf_entschaerfen()` nicht sehen kann.

    Ein Objektstrom ist komprimiert: ein Filtername darin steht nicht im
    Klartext der Datei, und liegt der Dokumentkatalog in einem Strom, der
    darauf zeigt, dekodiert schon `open()` mit Brotli. Verweise zu verfolgen
    liess sich nicht halten (`/Filter[null 7 0 R]`, `/Filter +7 0 R`, ein Koeder
    `%7 0 obj`, Vorpruefung 31.10.2026). Deshalb wird jeder Objektstrom hier
    selbst ausgepackt und gelesen, bevor MuPDF ihn sieht. Was nicht Flate ist,
    laesst sich nicht lesen und wird abgewiesen.

    Ausnahme: verschluesselte PDF. Ihre Stroeme sind hier nicht lesbar, und
    Formulare mit Rechteschutz sind haeufig. Dort bleibt nur die Regel fuer
    indirekte Filter (EN-033, bekannte Grenze).
    """
    n = _PDF_HEX.sub(lambda m: bytes([int(m[1], 16)]), roh)
    ohne = _PDF_KOMMENTAR.sub(b"", n)
    ohne_strings = _pdf_klartext(n)
    for daten in (n, ohne, ohne_strings):
        for t in _PDF_FILTERSCHLUESSEL.finditer(daten):
            for v in _PDF_VERWEIS.finditer(_filterwert(daten, t.end())):
                if t.group(1) == b"Filter":
                    return True
                # `/F` mit Verweis im Kopf eines Stroms ist ein Filter, und ein
                # Koeder `7 0 obj` im Klartext beweist nichts: die Xref kann das
                # Objekt in einen Objektstrom legen, dessen Inhalt hier nicht
                # lesbar ist (mit Praediktor gepackt). Echte PDF tragen dort
                # keinen Verweis; eine externe Datei ist kein Fall fuer uns.
                if _in_stromkopf(daten, t.end()):
                    return True
                ziel = (rb"(?<!\d)" + v.group(1) + _PDF_LEER + rb"+" + v.group(2)
                        + _PDF_LEER + rb"+obj\b")
                if not re.search(ziel, ohne):
                    return True
    # Aus `roh`, nicht aus `n`: #xx-Aufloesen veraendert auch komprimierte Bytes,
    # und ein gesunder Strom galte sonst als unlesbar.
    for t in _PDF_STROM.finditer(roh):
        anfang = _objektstrom_inhalt(roh, t.end(), t.end() + 4096)
        if anfang is not None and _PDF_OBJSTM_KOPF.match(anfang):
            inhalt = _objektstrom_inhalt(roh, t.end())
            if inhalt is not None and _enthaelt_brotli(inhalt):
                return True
    # `/Encrypt` nur ausserhalb von Kommentaren und Strings: ein `%/Encrypt` am
    # Anfang schaltete die Pruefung sonst ab (Gegenpruefung 27.11.2026).
    if not _verschluesselt(ohne_strings):
        for t in _PDF_NAME.finditer(roh):
            if _PDF_HEX.sub(lambda m: bytes([int(m[1], 16)]), t.group(0)) != b"/ObjStm":
                continue
            s = _PDF_STROM.search(roh, t.end())
            if s is None or _objektstrom_inhalt(roh, s.end()) is None:
                return True
            # Mit Praediktor ist der Inhalt nach dem Auspacken nicht lesbar,
            # Kopf und Namen bleiben verborgen. Echte Objektstroeme brauchen
            # keinen; nur Xref-Stroeme tragen ihn.
            # Das ganze Woerterbuch, auch vor `/Type/ObjStm`.
            kopf = _PDF_HEX.sub(lambda m: bytes([int(m[1], 16)]),
                                roh[max(0, roh.rfind(b"obj", 0, t.start())):s.start()])
            if b"/DecodeParms" in kopf:
                return True
    # Jeder Strom mit Filter wird ausgepackt, wie MuPDF ihn liest, und nach
    # einem Brotli-Namen durchsucht, sobald er ein Objektstrom sein koennte,
    # auch ohne `/Type/ObjStm`: MuPDF liest einen Objektstrom ueber die Xref,
    # auch wenn er sich nicht so nennt (Gegenpruefung 28.11.2026, ASCIIHex
    # ohne `/Type`). Was sich hier nicht sicher gleich lesen laesst, wird
    # abgewiesen statt durchgelassen (Gegenpruefung 7.12.2026, O8-G6).
    for t in _PDF_STROM.finditer(roh):
        woerterbuch = _stromwoerterbuch(roh, t.start())
        if woerterbuch is None or (woerterbuch.get(b"/Filter") is None and woerterbuch.get(b"/F") is None):
            continue
        ende = roh.find(b"endstream", t.end())
        inhalt = _strom_auspacken(woerterbuch, roh[t.end():ende if ende >= 0 else len(roh)],
                                  _kein_objektstrom())
        if inhalt is None:
            return True
        if _als_objektstrom(inhalt) and _enthaelt_brotli(inhalt):
            return True
    return False


def inhalt_brotli_verdacht(inhalt: bytes) -> bool:
    """Ein dekodierter Strom: Inline-Bilder stehen erst hier.

    Geprueft wird alles ab dem ersten `BI` bis zum Ende, nicht bis `EI`: ein
    `(EI )` in einem String beendete die Suche sonst vor dem Filter. Der Preis
    ist klein, ein Strom mit Inline-Bild und einer Ressource namens `/Br`.
    """
    t = _PDF_INLINE.search(inhalt)
    return t is not None and _enthaelt_brotli(inhalt[t.end():])


# Hoechstens so viel ausgepackter Inhalt wird in `pdf_pruefen()` gelesen. Ein
# 2-KB-PDF, das einen 1-MB-Strom hundertmal nennt, brachte 106 MB
# (Gegenpruefung 27.11.2026). Wie bei DOCX liegt die Grenze weit ueber jedem
# echten Dokument.
PDF_AUSGEPACKT_HOECHSTENS = 256 * 1_000_000
# Bilder zaehlen fuer sich, in Bildpunkten: ein Scan mit 30 Seiten wiegt 12 MB
# und ausgepackt 347, und wurde bis 3.0.0 abgewiesen. Geprueft wird jeder Strom
# gleich, auch einer, der sich nur `/Image` nennt; er bekommt nur mehr Platz.
PDF_BILDER_HOECHSTENS = 6_000 * 1_000_000
# Ein einzelnes Bild liegt ausgepackt ganz im Speicher, beim Pruefen zweimal.
# 300 MB sind A3 mit 600 dpi in vier Farben. Vorher brachte ein PDF von 5,8 MB
# den Leser auf 1,2 GB (Gemini N5, 23.12.2026).
PDF_BILD_HOECHSTENS = 300 * 1_000_000


def _flate_laenge(roh: bytes, stufen: int, grenze: int) -> int:
    """Wie gross ein Flate-Strom wird, ohne ihn zu behalten; hoert ueber
    `grenze` auf. `stufen`: so oft hintereinander gepackt."""
    packer = [zlib.decompressobj() for _ in range(stufen)]
    laenge = 0

    def weiter(daten: bytes, n: int) -> None:
        nonlocal laenge
        if n == stufen:
            laenge += len(daten)
            return
        while daten and laenge <= grenze and not packer[n].eof:
            stueck = packer[n].decompress(daten, 1_000_000)
            daten = packer[n].unconsumed_tail
            if not stueck and not daten:
                break
            weiter(stueck, n + 1)
    try:
        for a in range(0, len(roh), 65536):
            weiter(roh[a:a + 65536], 0)
            if laenge > grenze:
                break
    except zlib.error:
        pass        # MuPDF liest bis zum Fehler, wir auch
    return laenge


def _jpeg_punkte(roh: bytes) -> int:
    """Bildpunkte aus dem Kopf eines JPEG: er zaehlt, nicht `/Width`."""
    i = 2
    while i + 9 < len(roh):
        if roh[i] != 0xFF:
            # Ein Muellbyte zwischen zwei Marken: libjpeg sucht die naechste.
            i = roh.find(b"\xff", i)
            if i < 0:
                break
            continue
        if 0xC0 <= roh[i + 1] <= 0xCF and roh[i + 1] not in (0xC4, 0xC8, 0xCC):
            return int.from_bytes(roh[i + 5:i + 7], "big") * int.from_bytes(roh[i + 7:i + 9], "big") * roh[i + 9]
        i += 1 if roh[i + 1] == 0xFF else 2 + int.from_bytes(roh[i + 2:i + 4], "big")
    return 0


def _bild_zu_gross(dok: Any, x: int) -> bool:
    """Waere dieses Bild ausgepackt groesser als `PDF_BILD_HOECHSTENS`? Gefragt
    wird VOR dem Auspacken."""
    def zahl(name: str, sonst: int) -> int:
        art, wert = dok.xref_get_key(x, name)
        if art == "xref":
            wert = dok.xref_object(int(wert.split()[0])).strip()
        return int(wert) if wert.isdigit() else sonst
    if zahl("Width", 0) * zahl("Height", 0) * zahl("BitsPerComponent", 1) // 8 > PDF_BILD_HOECHSTENS:
        return True
    filter_ = re.findall(r"/(\w+)", dok.xref_get_key(x, "Filter")[1])
    stufen = 0
    while stufen < len(filter_) and filter_[stufen] in ("FlateDecode", "Fl"):
        stufen += 1
    if not stufen and not (filter_ and filter_[0] in ("DCTDecode", "DCT")):
        return False
    roh = dok.xref_stream_raw(x) or b""
    if stufen and _flate_laenge(roh, stufen, PDF_BILD_HOECHSTENS) > PDF_BILD_HOECHSTENS:
        return True
    if filter_[stufen:] and filter_[stufen] in ("DCTDecode", "DCT"):
        for _ in range(stufen):
            try:
                roh = zlib.decompressobj().decompress(roh, PDF_BILD_HOECHSTENS // 10)
            except zlib.error:
                return False
        return _jpeg_punkte(roh) > PDF_BILD_HOECHSTENS
    return False


def _pdf_zu_gross(grenze: int) -> Abbruch:
    return Abbruch(
        f"PDF waere ausgepackt groesser als {grenze // 1_000_000} MB",
        schluessel="pdf_zu_gross", hoechstens=grenze // 1_000_000)


def _pdf_abweisen() -> Abbruch:
    return Abbruch("PDF mit Brotli-Kompression abgelehnt (CVE-2026-111497)",
                   schluessel="pdf_brotli")


def pdf_pruefen(dok: Any) -> None:
    """Nach dem Oeffnen, vor jedem Strom und vor dem Textauszug.

    Erst alle Objekte, denn ein Filter kann als blosser Name in einem
    Objektstrom liegen. Ein entschaerfter Name in einem Stream-Woerterbuch
    heisst: dieses PDF nutzt Brotli; es still leer zu lesen waere ein leerer
    Befund. Danach die Stroeme, ohne Ausnahme: `/Subtype/Image` auf einem
    Seiteninhalt darf die Pruefung nicht umgehen.
    """
    stroeme = []
    for x in range(1, dok.xref_length()):
        objekt = dok.xref_object(x, compressed=True).encode("utf-8", "replace")
        if dok.xref_is_stream(x):
            stroeme.append(x)
            if _enthaelt_brotli(objekt):
                raise _pdf_abweisen()
        # Jedes Array, nicht nur reine Namenslisten: `[null /Br]` ist fuer MuPDF
        # ein Filter (Gegenpruefung 27.11.2026).
        elif (_PDF_NUR_NAMEN.fullmatch(objekt)
              or objekt.lstrip().startswith(b"[")) and _enthaelt_brotli(objekt):
            raise _pdf_abweisen()
    ausgepackt = {True: 0, False: 0}        # Bilder und der Rest
    for x in stroeme:
        bild = dok.xref_get_key(x, "Subtype")[1] == "/Image"
        if _bild_zu_gross(dok, x):
            raise _pdf_zu_gross(PDF_BILD_HOECHSTENS)
        inhalt = dok.xref_stream(x) or b""
        grenze = PDF_BILDER_HOECHSTENS if bild else PDF_AUSGEPACKT_HOECHSTENS
        ausgepackt[bild] += len(inhalt)
        if ausgepackt[bild] > grenze:
            raise _pdf_zu_gross(grenze)
        if inhalt_brotli_verdacht(inhalt):
            raise _pdf_abweisen()
    # Eine Seite mit mehreren Inhaltsstroemen ist fuer MuPDF EIN Strom: ein
    # Inline-Bild, ja ein Name kann ueber die Grenze laufen. Einzeln gelesen
    # sieht das niemand (Samstagsbericht vom 31.10.2026). Beide Verbindungen,
    # denn ob zwischen den Stroemen ein Trenner steht, ist Sache des Lesers.
    gelesen: dict[int, bytes] = {}
    geprueft: set[tuple[int, ...]] = set()
    for seite in dok:
        strom_nr = tuple(seite.get_contents())
        if len(strom_nr) < 2 or strom_nr in geprueft:
            continue
        geprueft.add(strom_nr)
        for x in strom_nr:
            if x not in gelesen:
                gelesen[x] = dok.xref_stream(x) or b""
        teile = [gelesen[x] for x in strom_nr]
        # Derselbe Strom hundertmal in `/Contents` waere hundertfach im Speicher.
        if sum(len(t) for t in teile) > PDF_AUSGEPACKT_HOECHSTENS:
            raise _pdf_zu_gross(PDF_AUSGEPACKT_HOECHSTENS)
        if inhalt_brotli_verdacht(b"\n".join(teile)) \
                or inhalt_brotli_verdacht(b"".join(teile)):
            raise _pdf_abweisen()


# Zufaellige Funde sind selten: in 75 MB Bilddaten war es einer.
_PDF_ZUFALL_HOECHSTENS = 1000


def _bilddaten_zurueck(dok: Any, roh: bytes, sauber: bytes) -> bool:
    """Ueberschriebene Namen in Bilddaten zuruecksetzen, im offenen Dokument.

    In vielen Megabyte Bilddaten kommt `/Br` zufaellig vor (seit 3.1.0; ein Scan
    von 76 MB wurde deshalb nicht geschwaerzt). `dok` stammt aus der
    entschaerften Fassung; nur der INHALT solcher Bilder wird ersetzt. Die
    Originaldatei bekommt MuPDF nie: eine Fassung vom 23.12.2026 oeffnete sie,
    wenn jeder Fund in Stromdaten zu liegen schien, und liess sich mit einem
    Koeder und einer zweiten Tabelle (`/Prev`) taeuschen (Gemini N1). Eine
    Taeuschung hier kostet hoechstens falsche Bildbytes.

    True, wenn danach jeder Fund zurueckgesetzt ist.
    """
    stellen = [t.start() for t in _PDF_NAME.finditer(roh) if _ist_brotli(t.group(0))]
    if len(stellen) > _PDF_ZUFALL_HOECHSTENS:
        return False
    offen = set(stellen)
    for x in range(1, dok.xref_length()):
        if not dok.xref_is_stream(x) or dok.xref_get_key(x, "Subtype")[1] != "/Image":
            continue
        inhalt = dok.xref_stream_raw(x) or b""
        if _PDF_ERSATZ not in inhalt:
            continue
        # Dasselbe Bild kann mehrmals in der Datei stehen.
        orte = {a for m in stellen for a in _anfaenge(sauber, inhalt, m)}
        fassungen = {roh[a:a + len(inhalt)] for a in orte}
        if len(fassungen) != 1:
            continue
        filter_ = {k: dok.xref_get_key(x, k) for k in ("Filter", "DecodeParms")}
        dok.update_stream(x, fassungen.pop(), compress=False)
        for k, (art, wert) in filter_.items():
            if art != "null":
                dok.xref_set_key(x, k, wert)
        offen -= {m for m in stellen for a in orte if a <= m < a + len(inhalt)}
    return not offen


def _anfaenge(sauber: bytes, inhalt: bytes, stelle: int) -> list[int]:
    """Wo `inhalt` so in der Datei steht, dass er `stelle` enthaelt."""
    a = sauber.find(inhalt, max(0, stelle - len(inhalt) + 1), stelle + len(inhalt))
    return [a] if a >= 0 else []


def pdf_entsperren(roh: bytes, passwort: str) -> bytes:
    """Dasselbe PDF ohne Passwort (seit 3.5.0). Weiter gelesen und geschwaerzt
    wird nur diese Fassung; das Passwort braucht danach niemand mehr."""
    import pymupdf
    if pdf_verdeckter_filter(roh):
        raise _pdf_abweisen()
    with pymupdf.open(stream=pdf_entschaerfen(roh), filetype="pdf") as dok:
        if dok.needs_pass and not dok.authenticate(passwort):
            raise Abbruch("Das Passwort stimmt nicht", schluessel="pdf_passwort_falsch")
        offen: bytes = dok.tobytes(encryption=pymupdf.PDF_ENCRYPT_NONE)
    return offen


def pdf_oeffnen(roh: bytes) -> tuple[Any, bytes, bool]:
    """Der eine Weg zu MuPDF, fuer Lesen und Schwaerzen: das geprueft offene
    Dokument, seine Bytes fuer weitere Leser und ob es dem Original entspricht.

    MuPDF bekommt immer die entschaerfte Fassung, nie `roh` mit einem
    Brotli-Namen darin.
    """
    import pymupdf
    if pdf_verdeckter_filter(roh):
        raise _pdf_abweisen()
    sauber = pdf_entschaerfen(roh)
    dok = None
    try:
        dok = pymupdf.open(stream=sauber, filetype="pdf")
        if dok.needs_pass:
            # Hiess bis 3.1.0 «beschaedigt oder kein unterstuetztes Format».
            raise Abbruch("Das PDF ist mit einem Passwort geschuetzt",
                          schluessel="pdf_passwort")
        pdf_pruefen(dok)
        if sauber == roh:
            return dok, roh, True
        ganz = _bilddaten_zurueck(dok, roh, sauber)
        if not ganz:
            return dok, sauber, False
        # Was sich nur Bild nennt, koennte auch Seiteninhalt sein.
        pdf_pruefen(dok)
        # Von MuPDF selbst geschrieben: ein Verzeichnis, wahre Laengen.
        return dok, dok.tobytes(), True
    except Exception as fehler:
        if dok is not None:
            dok.close()
        if isinstance(fehler, Abbruch) or sauber == roh:
            raise
        # Hing das Dokument selbst an einem Brotli-Strom, ist nach dem
        # Entschaerfen nichts mehr zu lesen. Das ist kein kaputtes PDF.
        raise _pdf_abweisen() from None
