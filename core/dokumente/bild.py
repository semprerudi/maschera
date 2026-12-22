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
geschwaerzt; das sagt der Hinweis beim Lesen. Ein Bild mit mehreren Seiten
(mehrseitiges TIFF) wird abgewiesen: zurueck kaeme nur eine Seite, und was
gelesen wird, soll auch zurueckkommen.
"""
from __future__ import annotations

from typing import Any

from core.hinweise import Abbruch

# Groesster Bildinhalt in Bildpunkten. Ein Foto einer guten Handykamera hat
# 50 MP; mehr braucht die Texterkennung nicht, und eine Datei von wenigen KB
# kann sonst Gigabyte entpacken (im Leseprozess faengt die Speichergrenze
# den Rest).
GROESSTE_PIXEL = 60_000_000
# Endungen, die ihr Format behalten; alle anderen werden PNG.
_BEHALTEN = {".png": "png", ".jpg": "jpeg", ".jpeg": "jpeg"}
JPEG_QUALITAET = 92
# Bis zu dieser Kante (Bildpunkte) vergroessert die Texterkennung zweifach.
GROSS_AB = 2500


def _pymupdf() -> Any:
    import pymupdf
    return pymupdf


def ausgabe(endung: str) -> tuple[str, str]:
    """Endung und MIME-Typ der geschwaerzten Datei."""
    if _BEHALTEN.get(endung.lower()) == "jpeg":
        return ".jpg", "image/jpeg"
    return ".png", "image/png"


def _vergroesserung(breite: int, hoehe: int) -> float:
    """Wie stark die Texterkennung das Bild vergroessert. Fest, nicht aus der
    Aufloesung in der Datei: ein BMP ohne Angabe gilt als 72 dpi, und das
    vierfach vergroesserte Bild las Tesseract falsch («0/769» statt «0769»,
    gemessen 12.12.2026). Grosse Bilder, etwa Fotos, bleiben 1:1."""
    return 2.0 if max(breite, hoehe) <= GROSS_AB else 1.0


def als_pdf(roh: bytes) -> tuple[bytes, float]:
    """Das Bild als einseitiges PDF und der Faktor von Punkt zu Bildpunkt.

    Die Seite misst das Bild so, dass die Texterkennung (`ocr.DPI`) es um
    `_vergroesserung` vergroessert. Die Bildpunkte kommen aus der geoeffneten
    Seite, also schon aufrecht gedreht.
    """
    pymupdf = _pymupdf()
    from core.dokumente import ocr
    try:
        dok = pymupdf.open(stream=roh)
    except Exception:  # noqa: BLE001 (MuPDF meldet jedes kaputte Bild anders)
        raise Abbruch("Das Bild liess sich nicht oeffnen (beschaedigt oder "
                      "kein unterstuetztes Format).", schluessel="bild_kaputt")
    with dok:
        if dok.is_pdf:
            raise Abbruch("Die Datei ist kein Bild.", schluessel="bild_kaputt")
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
    zu_punkt = _vergroesserung(bild.width, bild.height) * 72 / ocr.DPI
    pdf = pymupdf.open()
    seite = pdf.new_page(width=bild.width * zu_punkt, height=bild.height * zu_punkt)
    seite.insert_image(seite.rect, pixmap=bild)
    return pdf.tobytes(garbage=3, deflate=True), 1 / zu_punkt


def zurueck(pdf: bytes, faktor: float, endung: str) -> bytes:
    """Die geschwaerzte Seite wieder als Bild in der Groesse des Originals."""
    pymupdf = _pymupdf()
    with pymupdf.open(stream=pdf, filetype="pdf") as dok:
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
    from core.dokumente import pdf_maske
    pdf, faktor = als_pdf(roh)
    return zurueck(pdf_maske.schwaerzen(pdf, stellen, alle), faktor, endung)
