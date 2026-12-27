"""PDF-Wache: verdeckte Filter, Brotli, Verschluesselung, Groesse.

Teil von `core/dokumente/` (seit 2.8.0 aufgeteilt, Gemini Ge1).
"""

from __future__ import annotations

from typing import Any

import re
import zlib

from core.dokumente.pdf_strom import (
    _als_objektstrom,
    _filterwert,
    _in_stromkopf,
    _kein_objektstrom,
    _objektstrom_inhalt,
    _PDF_HEX,
    _pdf_klartext,
    _PDF_LEER,
    _PDF_STROM,
    _PDF_VERWEIS,
    _PDF_ZEICHEN,
    _strom_auspacken,
    _stromwoerterbuch,
)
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
_PDF_NAME = re.compile(rb"/" + _PDF_ZEICHEN + rb"*")
_PDF_BROTLI = (b"/Br", b"/BrotliDecode")
_PDF_ERSATZ = b"/~b"
_PDF_KOMMENTAR = re.compile(rb"%[^\r\n]*")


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
_PDF_OBJSTM_KOPF = re.compile(rb"[\s\x00]*\d+[\s\x00]+\d+[\s\x00]")
_PDF_ENTSCHLUESSELT = re.compile(rb"/Encrypt(?!" + _PDF_ZEICHEN + rb")")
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
