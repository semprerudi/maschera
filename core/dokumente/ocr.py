"""Texterkennung fuer gescannte PDF-Seiten und Bilder in Word (seit 3.0.0).

Tesseract steckt in PyMuPDF (in den Raedern von PyPI und in der
Systembibliothek von Arch); mitgeliefert werden nur die Sprachdaten in
`tessdata/`, Herkunft und Pruefsummen in `tessdata/LIESMICH.md`. Nichts wird
nachgeladen.

Lesen und Schwaerzen rufen dieselben Funktionen mit denselben Einstellungen.
Davon haengt ab, dass die Balken auf den Woertern liegen, die beim Lesen
erkannt wurden: Tesseract gibt fuer dieselbe Seite zweimal denselben Text
(gemessen 12.12.2026), und das Schwaerzen prueft es trotzdem an jedem Wert.

Was eine Scanseite ist, steht nur hier (`ist_scanseite`): ein Bild deckt mehr
als die halbe Seite und sichtbar stehen weniger als 300 Zeichen Text, oder
es gibt gar keinen Text, aber ein Bild oder viele Vektorpfade (in Pfade
gewandelte Schrift). Unsichtbarer Text zaehlt nicht: die Texterkennung eines
Scanners liegt unsichtbar ueber dem Bild, selten genau auf den Woertern, und
ein Balken an ihrer Stelle liesse den Wert im Bild lesbar (Probe 9.12.2026).
"""
from __future__ import annotations

import hashlib
from functools import cache
from pathlib import Path
from typing import Any

SPRACHEN = "deu+fra+ita+eng"
DPI = 300
ORDNER = Path(__file__).resolve().with_name("tessdata")
SUMMEN = {
    "deu": "19d219bbb6672c869d20a9636c6816a81eb9a71796cb93ebe0cb1530e2cdb22d",
    "eng": "7d4322bd2a7749724879683fc3912cb542f19906c83bcc1a52132556427170b2",
    "fra": "ced037562e8c80c13122dece28dd477d399af80911a28791a66a63ac1e3445ca",
    "ita": "b8f89e1e785118dac4d51ae042c029a64edb5c3ee42ef73027a6d412748d8827",
}
_SICHTBAR_HOECHSTENS = 300
_PFADE_MINDESTENS = 20


@cache
def verfuegbar() -> bool:
    """Sprachdaten da und unveraendert, und PyMuPDF kann erkennen."""
    for sprache, summe in SUMMEN.items():
        datei = ORDNER / f"{sprache}.traineddata"
        try:
            if hashlib.sha256(datei.read_bytes()).hexdigest() != summe:
                return False
        except OSError:
            return False
    try:
        import pymupdf
    except ImportError:
        return False
    return hasattr(pymupdf.Page, "get_textpage_ocr")


def sichtbarer_text(seite: Any) -> int:
    """Zeichen, die man auf der Seite sieht: ohne Darstellungsart 3
    (unsichtbar) und ohne durchsichtige."""
    return sum(len(s.get("chars") or ()) for s in seite.get_texttrace()
               if s.get("type") != 3 and (s.get("opacity") or 0) > 0)


def unsichtbare_spannen(seite: Any) -> list[Any]:
    """Die Rechtecke unsichtbaren Texts, etwa einer Scanner-Texterkennung."""
    import pymupdf
    return [pymupdf.Rect(s["bbox"]) for s in seite.get_texttrace()
            if s.get("type") == 3 or not (s.get("opacity") or 0) > 0]


def ist_scanseite(seite: Any) -> bool:
    flaeche = seite.rect.width * seite.rect.height or 1
    bilder = seite.get_image_info()
    bedeckt = sum((b["bbox"][2] - b["bbox"][0]) * (b["bbox"][3] - b["bbox"][1])
                  for b in bilder)
    sichtbar = sichtbarer_text(seite)
    if bilder and bedeckt > flaeche / 2 and sichtbar < _SICHTBAR_HOECHSTENS:
        return True
    if sichtbar == 0 and not seite.get_text().strip():
        return bool(bilder) or len(seite.get_drawings()) > _PFADE_MINDESTENS
    return False


def textseite(seite: Any) -> Any:
    """Die erkannte Textseite. Die ganze Seite wird gerendert und gelesen,
    auch sichtbarer Text, der als Text dasteht: so liegt alles in einer
    Reihenfolge und einer Karte."""
    return seite.get_textpage_ocr(language=SPRACHEN, dpi=DPI, full=True,
                                  tessdata=str(ORDNER))


# Wie die Texterkennung eine Seite gelesen hat.
SCAN = "scan"        # die ganze Seite als Bild
BILDER = "bilder"    # eine Textseite, dazu der Text in ihren Bildern


def seitentext(seite: Any) -> tuple[str, Any | None, str | None]:
    """Der Text einer Seite, wie Lesen und Schwaerzen ihn sehen, die
    Textseite der Erkennung und wie gelesen wurde (`SCAN`, `BILDER` oder
    None, wenn die Seite nur ihren eigenen Text traegt oder die Erkennung
    fehlt).

    Auf einer Textseite mit Bildern liest die Erkennung nur die Bilder
    (`full=False`, seit 3.0.0): ein eingefuegter Ausweis oder ein Bildschirmfoto
    in einem Brief. MuPDF haengt ihren Text hinter den Text der Seite, mit
    der Lage im Bild; erkannte Zeichen tragen die Schrift `GlyphLessFont`."""
    if not verfuegbar():
        return seite.get_text(), None, None
    if ist_scanseite(seite):
        tp = textseite(seite)
        return seite.get_text(textpage=tp), tp, SCAN
    eigen = seite.get_text()
    if not seite.get_image_info():
        return eigen, None, None
    tp = seite.get_textpage_ocr(language=SPRACHEN, dpi=DPI, full=False,
                                tessdata=str(ORDNER))
    text = seite.get_text(textpage=tp)
    if text == eigen:
        return eigen, None, None
    return text, tp, BILDER


ERKANNTE_SCHRIFT = "GlyphLessFont"


def bild_lesen(daten: bytes, art: str) -> tuple[Any, Any, str, Any]:
    """Ein Rasterbild als Seite (Dokument, Seite, Text, Textseite).

    Dieselbe Vergroesserung wie bei einer abgelegten Bilddatei
    (`bild._vergroesserung`): kleine Bilder zweifach, grosse 1:1, fest und
    nicht aus der Aufloesung in der Datei. Bis 12.12.2026 bestimmte hier die
    Angabe in der Datei den Massstab, und dasselbe Bild las sich in Word
    anders als abgelegt (Gegenpruefung Gemini, G13)."""
    import pymupdf

    from core.dokumente.bild import _vergroesserung
    if art not in BILDARTEN.values():
        raise ValueError(f"Bildart {art!r}")
    pm = pymupdf.Pixmap(daten)   # mit Alpha: die Seite rendert auf Weiss
    zu_punkt = _vergroesserung(pm.width, pm.height) * 72 / DPI
    pdf = pymupdf.open()
    seite = pdf.new_page(width=pm.width * zu_punkt, height=pm.height * zu_punkt)
    seite.insert_image(seite.rect, pixmap=pm)
    tp = textseite(seite)
    return pdf, seite, seite.get_text(textpage=tp), tp


BILDARTEN = {".png": "png", ".jpg": "jpeg", ".jpeg": "jpeg"}


def bildtexte(paket: Any, ordner: str) -> tuple[list[str], int, bool]:
    """Excel, PowerPoint, OpenDocument (seit 3.0.0): der Text der Bilder
    unter `ordner`, je Bild eine Ueberschrift mit dem Dateinamen und darunter
    der erkannte Text. Dazu die Zahl der gelesenen Bilder und ob eines
    blieb, das nichts hergab (Foto, Unterschrift, anderes Format).

    Nur gelesen: fuer diese Formate gibt es keine maskierte Datei, der Text
    geht maskiert hinaus wie der Rest."""
    zeilen: list[str] = []
    gelesen = 0
    uebrig = False
    for name in sorted(n for n in paket.namen if n.lower().startswith(ordner)
                       and not n.endswith("/")):
        art = next((a for e, a in BILDARTEN.items()
                    if name.lower().endswith(e)), None)
        text = ""
        if art is not None and verfuegbar():
            try:
                pdf, _, text, _ = bild_lesen(paket.bytes(name), art)
                pdf.close()
            except (KeyError, ValueError, RuntimeError):
                text = ""
        if not text.strip():
            uebrig = True
            continue
        gelesen += 1
        zeilen += ["", f"## {name.rsplit('/', 1)[-1]}"]
        zeilen += [z for z in text.strip().split("\n")]
    return zeilen, gelesen, uebrig
