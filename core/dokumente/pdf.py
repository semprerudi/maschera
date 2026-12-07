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


def _strom_auspacken(kopf: bytes, daten: bytes) -> bytes | None:
    """Ein Strom nach seinen Filtern im Klartext: Flate, ASCIIHex, ASCII85,
    dazu ein PNG-Praediktor. None, wenn es nicht geht."""
    import base64
    filter_ = re.findall(rb"/(FlateDecode|Fl|ASCIIHexDecode|AHx|ASCII85Decode|A85)\b", kopf)
    try:
        for f in filter_:
            if f in (b"ASCIIHexDecode", b"AHx"):
                daten = bytes.fromhex(re.sub(rb"[^0-9A-Fa-f]", b"", daten.split(b">")[0]).decode())
            elif f in (b"ASCII85Decode", b"A85"):
                daten = base64.a85decode(daten.split(b"~>")[0] + b"~>", adobe=True)
            else:
                daten = zlib.decompressobj().decompress(daten, _PDF_AUSGEPACKT)
    except Exception:  # noqa: BLE001
        return None
    spalten = re.search(rb"/Columns\s+(\d+)", kopf)
    if re.search(rb"/Predictor\s+1[0-5]\b", kopf) and spalten:
        breite, zeilen, vorher = int(spalten[1]), bytearray(), bytearray(int(spalten[1]))
        for a in range(0, len(daten), breite + 1):
            art, zeile = daten[a], bytearray(daten[a + 1:a + 1 + breite])
            for x in range(len(zeile)):
                links = zeile[x - 1] if x else 0
                oben = vorher[x] if x < len(vorher) else 0
                if art == 1:
                    zeile[x] = (zeile[x] + links) & 255
                elif art == 2:
                    zeile[x] = (zeile[x] + oben) & 255
                elif art == 3:
                    zeile[x] = (zeile[x] + (links + oben) // 2) & 255
            zeilen += zeile
            vorher = zeile
        daten = bytes(zeilen)
    return daten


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
    def ersatz(m: re.Match) -> bytes:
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
    # Jeder Strom mit einem lesbaren Filter wird ausgepackt und nach einem
    # Brotli-Namen durchsucht, auch ohne `/Type/ObjStm`: MuPDF liest einen
    # Objektstrom ueber die Xref, auch wenn er sich nicht so nennt
    # (Gegenpruefung 28.11.2026, ASCIIHex ohne `/Type`).
    for t in _PDF_STROM.finditer(roh):
        obj_pos = roh.rfind(b"obj", 0, t.start())
        kopf = _PDF_HEX.sub(lambda m: bytes([int(m[1], 16)]),
                            roh[max(0, obj_pos):t.start()])
        if not re.search(rb"/(ASCIIHexDecode|AHx|ASCII85Decode|A85|DecodeParms)\b", kopf):
            continue
        ende = roh.find(b"endstream", t.end())
        inhalt = _strom_auspacken(kopf, roh[t.end():ende if ende >= 0 else len(roh)])
        if inhalt is not None and _enthaelt_brotli(inhalt):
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


def _pdf_zu_gross() -> Abbruch:
    return Abbruch(
        f"PDF waere ausgepackt groesser als "
        f"{PDF_AUSGEPACKT_HOECHSTENS // 1_000_000} MB",
        schluessel="pdf_zu_gross",
        hoechstens=PDF_AUSGEPACKT_HOECHSTENS // 1_000_000)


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
    ausgepackt = 0
    for x in stroeme:
        inhalt = dok.xref_stream(x) or b""
        ausgepackt += len(inhalt)
        if ausgepackt > PDF_AUSGEPACKT_HOECHSTENS:
            raise _pdf_zu_gross()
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
            raise _pdf_zu_gross()
        if inhalt_brotli_verdacht(b"\n".join(teile)) \
                or inhalt_brotli_verdacht(b"".join(teile)):
            raise _pdf_abweisen()


