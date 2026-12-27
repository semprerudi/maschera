"""Bilddateien lesen und geschwaerzt zurueckgeben (seit 3.0.0).

Ein Bild geht denselben Weg wie eine gescannte PDF-Seite: es wird zu einem
einseitigen PDF, die Texterkennung liest es (`_pdf_lesen`), und geschwaerzt
wird mit `pdf_maske.schwaerzen`, samt Nachlese. Danach wird die Seite in der
Groesse des Originals wieder zu Bildpunkten. So gibt es keinen zweiten Weg
zum Schwaerzen, der seine eigenen Fehler haette.

PNG und JPEG behalten ihr Format, BMP, TIFF und GIF kommen als PNG zurueck.
Die Bildpunkte werden neu geschrieben: EXIF (Kamera, Ort, Zeit) und jede
andere Angabe der Datei fallen weg. Ein gedrehtes Handyfoto stellt PyMuPDF
beim Oeffnen richtig, die Rueckgabe steht deshalb aufrecht.

Gesichter, Unterschriften und Fotos werden nicht erkannt und nicht
geschwaerzt; das sagt der Hinweis beim Lesen. Ein mehrseitiges TIFF (Scanner,
Fax) wird ein PDF mit denselben Seiten und kommt als PDF zurueck (seit 3.5.0);
jedes andere Bild mit mehreren Seiten, etwa ein bewegtes GIF, wird abgewiesen.
"""
from __future__ import annotations

from typing import Any, Literal

from core.dokumente import ocr, pdf_maske
from core.hinweise import Abbruch

# Groesster Bildinhalt in Bildpunkten. Ein Foto einer guten Handykamera hat
# 50 MP; mehr braucht die Texterkennung nicht, und eine Datei von wenigen KB
# kann sonst Gigabyte entpacken (im Leseprozess faengt die Speichergrenze
# den Rest).
GROESSTE_PIXEL = 60_000_000
# Alle Seiten eines TIFF zusammen: gut 200 Seiten A4 mit 300 dpi.
GROESSTE_SUMME = 2_000_000_000
_TIFF = (b"II*\x00", b"MM\x00*")
# Endungen, die ihr Format behalten; alle anderen werden PNG.
_BEHALTEN = {".png": "png", ".jpg": "jpeg", ".jpeg": "jpeg"}
JPEG_QUALITAET = 92


def _pymupdf() -> Any:
    import pymupdf
    return pymupdf


def ausgabe(endung: str, daten: bytes = b"") -> tuple[str, str]:
    """Endung und MIME-Typ der geschwaerzten Datei `daten`."""
    if daten.startswith(b"%PDF-"):
        return ".pdf", "application/pdf"
    if _BEHALTEN.get(endung.lower()) == "jpeg":
        return ".jpg", "image/jpeg"
    return ".png", "image/png"


def _tiff_verschmiert(roh: bytes) -> bool:
    """Ein TIFF, das MuPDF 1.28 falsch entpackt: mehr als 8 Bit je Farbe und
    mit Differenzen gepresst (Predictor 2 oder 3). Das Bild kommt verschmiert
    heraus, ohne Fehler, und die Texterkennung liest darin Unsinn."""
    if not roh.startswith(_TIFF):
        return False
    folge: Literal["little", "big"] = "little" if roh[:1] == b"I" else "big"

    def zahl(ort: int, laenge: int) -> int:
        return int.from_bytes(roh[ort:ort + laenge], folge)

    ort, besucht = zahl(4, 4), set[int]()
    while ort and ort not in besucht and ort + 2 <= len(roh) and len(besucht) < 5000:
        besucht.add(ort)
        felder = zahl(ort, 2)
        bits = predictor = 0
        for k in range(ort + 2, min(ort + 2 + 12 * felder, len(roh) - 11), 12):
            marke = zahl(k, 2)
            if marke == 258:       # BitsPerSample, ab drei Werten ausgelagert
                bits = zahl(k + 8 if zahl(k + 4, 4) <= 2 else zahl(k + 8, 4), 2)
            elif marke == 317:
                predictor = zahl(k + 8, 2)
        if bits > 8 and predictor > 1:
            return True
        ort = zahl(ort + 2 + 12 * felder, 4)
    return False


def _tiff_seiten(dok: Any) -> bytes:
    """Alle Seiten eines TIFF als PDF, jede in ihren Bildpunkten."""
    pymupdf = _pymupdf()
    masse = []
    for seite in dok:
        i = max(seite.get_image_info(), key=lambda i: i["width"] * i["height"], default=None)
        if i is None:
            raise Abbruch("Das Bild liess sich nicht oeffnen.", schluessel="bild_kaputt")
        masse.append((int(i["width"]), int(i["height"]), "gray" in str(i["cs-name"]).lower()))
    gross = max(masse, key=lambda m: m[0] * m[1])
    if gross[0] * gross[1] > GROESSTE_PIXEL or sum(b * h for b, h, _ in masse) > GROESSTE_SUMME:
        raise Abbruch(f"Das Bild ist zu gross ({gross[0]} x {gross[1]} Bildpunkte, {len(masse)} Seiten).",
                      schluessel="bild_zu_gross", breite=gross[0], hoehe=gross[1])
    pdf = pymupdf.open()
    for nr, (breite, hoehe, grau) in enumerate(masse):
        r = dok[nr].rect
        # Ein querliegendes Blatt kommt aufrecht: die laengere Seite zaehlt.
        f = max(breite, hoehe) / max(r.width, r.height, 1)
        pm = dok[nr].get_pixmap(matrix=pymupdf.Matrix(f, f), alpha=False,
                                colorspace=pymupdf.csGRAY if grau else pymupdf.csRGB)
        zu_punkt = ocr.vergroesserung(pm.width, pm.height) * 72 / ocr.DPI
        neu = pdf.new_page(width=pm.width * zu_punkt, height=pm.height * zu_punkt)
        neu.insert_image(neu.rect, pixmap=pm)
    return bytes(pdf.tobytes(garbage=3, deflate=True))


def als_pdf(roh: bytes) -> tuple[bytes, float]:
    """Das Bild als einseitiges PDF und der Faktor von Punkt zu Bildpunkt.

    Die Seite misst das Bild so, dass die Texterkennung (`ocr.DPI`) es um
    `ocr.vergroesserung` vergroessert. Die Bildpunkte kommen aus der geoeffneten
    Seite, also schon aufrecht gedreht.
    """
    if _tiff_verschmiert(roh):
        raise Abbruch("Dieses TIFF (16 Bit je Farbe, gepresst) wird nicht richtig gelesen. "
                      "Bitte als PNG oder JPEG speichern.", schluessel="bild_format", endung=".tif, 16 Bit")
    pymupdf = _pymupdf()
    try:
        dok = pymupdf.open(stream=roh)
    except Exception:  # noqa: BLE001 (MuPDF meldet jedes kaputte Bild anders)
        raise Abbruch("Das Bild liess sich nicht oeffnen (beschaedigt oder "
                      "kein unterstuetztes Format).", schluessel="bild_kaputt")
    with dok:
        if dok.is_pdf:
            raise Abbruch("Die Datei ist kein Bild.", schluessel="bild_kaputt")
        if dok.page_count > 1 and roh.startswith(_TIFF):
            return _tiff_seiten(dok), 1.0
        if dok.page_count != 1:
            raise Abbruch(f"Das Bild hat {dok.page_count} Seiten. Bitte als PDF "
                          f"speichern oder jede Seite einzeln.",
                          schluessel="bild_mehrseitig", anzahl=dok.page_count)
        roh_pm = pymupdf.Pixmap(roh)
        if roh_pm.width * roh_pm.height > GROESSTE_PIXEL:
            raise Abbruch(f"Das Bild ist zu gross ({roh_pm.width} x "
                          f"{roh_pm.height} Bildpunkte).", schluessel="bild_zu_gross",
                          breite=roh_pm.width, hoehe=roh_pm.height)
        rect = dok[0].rect
        f = max(roh_pm.width, roh_pm.height) / max(rect.width, rect.height, 1)
        del roh_pm
        bild = dok[0].get_pixmap(matrix=pymupdf.Matrix(f, f), alpha=False)
    zu_punkt = ocr.vergroesserung(bild.width, bild.height) * 72 / ocr.DPI
    pdf = pymupdf.open()
    seite = pdf.new_page(width=bild.width * zu_punkt, height=bild.height * zu_punkt)
    seite.insert_image(seite.rect, pixmap=bild)
    return pdf.tobytes(garbage=3, deflate=True), 1 / zu_punkt


def zurueck(pdf: bytes, faktor: float, endung: str) -> bytes:
    """Die geschwaerzte Seite wieder als Bild in der Groesse des Originals;
    mehrere Seiten bleiben ein PDF."""
    pymupdf = _pymupdf()
    with pymupdf.open(stream=pdf, filetype="pdf") as dok:
        if dok.page_count > 1:
            return pdf
        pm = dok[0].get_pixmap(matrix=pymupdf.Matrix(faktor, faktor), alpha=False)
    if ausgabe(endung)[0] == ".jpg":
        return pm.tobytes("jpeg", jpg_quality=JPEG_QUALITAET)
    return pm.tobytes("png")


def schwaerzen(roh: bytes, endung: str,
               stellen: list[tuple[int, int, str, str]],
               alle: list[str] | None = None) -> bytes:
    """Das geschwaerzte Bild; `stellen` und `alle` wie bei
    `pdf_maske.schwaerzen`: die Nachlese sucht jeden Wert des Woerterbuchs
    (Gegenpruefung Gemini 20.12.2026, G6)."""
    pdf, faktor = als_pdf(roh)
    return zurueck(pdf_maske.schwaerzen(pdf, stellen, alle), faktor, endung)


def maskieren(roh: bytes, endung: str, wb: dict[str, str]) -> bytes:
    """Lesen und schwaerzen in einem Zug, wie `pdf_maske.maskieren`."""
    pdf, faktor = als_pdf(roh)
    return zurueck(pdf_maske.maskieren(pdf, wb), faktor, endung)
