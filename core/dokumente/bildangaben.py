"""Angaben aus einem Bild nehmen (EXIF, Kommentare, Zeitstempel), ohne die
Bildpunkte anzufassen. Fuer Bilder in Word, PowerPoint, Excel und PDF."""

from __future__ import annotations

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
