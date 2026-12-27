"""PDF/A bleibt PDF/A (seit 3.5.0).

Ein Archiv-PDF verlangt drei Dinge, die das Aufraeumen und die Balken sonst
wegnehmen: den Vermerk in den Metadaten, das Farbprofil und eingebettete
Schriften. Der Vermerk wird neu geschrieben, vom Profil bleiben nur die
Farbwerte: beide tragen Texte, und die kommen nie aus dem Original mit.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

SCHRIFT = "mhelv"
_TEIL = re.compile(r"""pdfaid:part(?:\s*=\s*["']|>)\s*([123])\s*["'<]""")
_PROFIL_HOECHSTENS = 5_000_000
# Eintraege eines Farbprofils, die aus Text bestehen (ICC.1, Kapitel 9 und 10).
_TEXTARTEN = {b"text", b"desc", b"mluc", b"dict", b"pseq", b"psid"}


@dataclass(frozen=True)
class Archiv:
    """Teil der Norm (1 bis 3) und das Farbprofil ohne Texte."""
    teil: str
    profil: bytes | None
    farben: int


def erkennen(dok: Any) -> Archiv | None:
    """Gibt sich das Dokument als PDF/A aus? Vor dem Aufraeumen fragen."""
    treffer = _TEIL.search(dok.get_xml_metadata() or "")
    if not treffer:
        return None
    katalog = dok.pdf_catalog()
    art, wert = dok.xref_get_key(katalog, "OutputIntents")
    if art == "xref":
        wert = dok.xref_object(int(wert.split()[0]))
    for verweis in re.findall(r"DestOutputProfile\s+(\d+) \d+ R", wert) or [
            r for x in re.findall(r"(\d+) \d+ R", wert)
            for r in re.findall(r"DestOutputProfile\s+(\d+) \d+ R", dok.xref_object(int(x)))]:
        profil = _ohne_texte(dok.xref_stream(int(verweis)) or b"")
        if profil:
            farben = {b"GRAY": 1, b"RGB ": 3, b"CMYK": 4}[profil[16:20]]
            return Archiv(treffer[1], profil, farben)
    return Archiv(treffer[1], None, 0)


def _ohne_texte(profil: bytes) -> bytes | None:
    """Das Profil mit geleerten Texten, oder None, wenn es keines ist."""
    if not 132 < len(profil) <= _PROFIL_HOECHSTENS or profil[36:40] != b"acsp" \
            or profil[16:20] not in (b"GRAY", b"RGB ", b"CMYK"):
        return None
    neu, benutzt = bytearray(len(profil)), [(0, 128)]
    zahl = int.from_bytes(profil[128:132], "big")
    if not 0 < zahl <= 100 or len(profil) < 132 + 12 * zahl:
        return None
    benutzt.append((128, 132 + 12 * zahl))
    texte = []
    for i in range(zahl):
        von = int.from_bytes(profil[136 + 12 * i:140 + 12 * i], "big")
        bis = von + int.from_bytes(profil[140 + 12 * i:144 + 12 * i], "big")
        if not 132 <= von < bis <= len(profil):
            return None
        benutzt.append((von, bis))
        if profil[von:von + 4] in _TEXTARTEN:
            texte.append((von, bis))
    # Was in keinem Eintrag steht, bleibt leer.
    for von, bis in benutzt:
        neu[von:bis] = profil[von:bis]
    for von, bis in texte:
        neu[von:bis] = _leerer_text(profil[von:von + 4], bis - von)
    neu[84:100] = bytes(16)                 # Pruefsumme des Originals
    return bytes(neu)


def _leerer_text(art: bytes, laenge: int) -> bytes:
    """Ein gueltiger Eintrag derselben Laenge ohne Inhalt."""
    if art == b"mluc":
        return (art + bytes(4) + bytes(4) + (12).to_bytes(4, "big")).ljust(laenge, b"\0")[:laenge]
    if art == b"desc":
        return (art + bytes(4) + (1).to_bytes(4, "big")).ljust(laenge, b"\0")[:laenge]
    return art.ljust(laenge, b"\0")[:laenge]


def _vermerk(teil: str) -> str:
    """Die ganzen Metadaten: nur «das ist PDF/A», sonst nichts."""
    return ('<?xpacket begin="\ufeff" id="W5M0MpCehiHzreSzNTczkc9d"?>'
            '<x:xmpmeta xmlns:x="adobe:ns:meta/"><rdf:RDF '
            'xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#"><rdf:Description '
            'rdf:about="" xmlns:pdfaid="http://www.aiim.org/pdfa/ns/id/">'
            f'<pdfaid:part>{teil}</pdfaid:part><pdfaid:conformance>B</pdfaid:conformance>'
            '</rdf:Description></rdf:RDF></x:xmpmeta><?xpacket end="w"?>')


def nur_vermerk(metadaten: str) -> bool:
    """Leer, oder Zeichen fuer Zeichen der eigene Vermerk? Fuer die Nachlese."""
    return not metadaten.strip() or metadaten in {_vermerk(t) for t in "123"}


def schrift(seite: Any) -> str:
    """Dieselbe Schrift wie sonst, aber eingebettet."""
    import pymupdf
    seite.insert_font(fontname=SCHRIFT, fontbuffer=pymupdf.Font("helv").buffer)
    return SCHRIFT


def wiederherstellen(dok: Any, archiv: Archiv) -> None:
    """Vermerk und Farbprofil neu schreiben, nach dem Aufraeumen. Immer Stufe B:
    die Stufen A und U sagen mehr zu, als nach dem Schwaerzen sicher gilt."""
    dok.set_xml_metadata(_vermerk(archiv.teil))
    if archiv.profil is None:
        return
    profil, absicht = dok.get_new_xref(), dok.get_new_xref()
    dok.update_object(profil, f"<</N {archiv.farben}>>")
    dok.update_stream(profil, archiv.profil)
    dok.update_object(absicht, "<</Type/OutputIntent/S/GTS_PDFA1/OutputConditionIdentifier(Custom)"
                               f"/Info(Custom)/DestOutputProfile {profil} 0 R>>")
    dok.xref_set_key(dok.pdf_catalog(), "OutputIntents", f"[{absicht} 0 R]")
