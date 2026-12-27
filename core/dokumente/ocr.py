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
import os
from collections.abc import Callable, Collection
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from functools import cache
from pathlib import Path
from threading import Lock
from typing import Any

from core.textform import trennungen_fuegen
from packs import load_pack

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


def _sprachen() -> str:
    """Die Tesseract-Sprachen des Packs."""
    return str(load_pack().get_texterkennung()["sprachen"])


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


def _erkennen(seite: Any, winkel: float, sprachen: str = "",
              clip: Any = None) -> Any:
    """Die Seite (oder nur `clip`) um `winkel` Grad gedreht rendern, lesen und
    die Lage der Zeichen auf die ungedrehte Seite zurueckrechnen."""
    import weakref

    import pymupdf

    from core.dokumente import aufrecht, kaestchen
    zoom = DPI / 72
    hin = pymupdf.Matrix(zoom, zoom).prerotate(winkel)
    pix = seite.get_pixmap(matrix=hin, colorspace=pymupdf.csGRAY, alpha=False,
                           clip=clip)
    x, y, breite, hoehe = pix.x, pix.y, pix.width, pix.height
    # In Farbe uebergeben: aus einem grauen Pixmap liest MuPDF ohne
    # Fehlermeldung keinen Text (PyMuPDF, gemessen 22.12.2026).
    grau = pix
    striche: list[tuple[int, int, int]] = []
    pix = aufrecht.ohne_linien(aufrecht.ausgeglichen(pix), striche)
    pix, umzuege = _kaestchen_eng(pix, striche)
    pix = pymupdf.Pixmap(pymupdf.csRGB, pix)
    pix.set_dpi(DPI, DPI)
    gelesen = pymupdf.open("pdf", pix.pdfocr_tobytes(
        compress=False, language=sprachen or _sprachen(), tessdata=str(ORDNER)))
    blatt = gelesen[0]
    kaestchen.zurueck(gelesen, blatt, umzuege, breite / blatt.rect.width, hoehe / blatt.rect.height)
    her = pymupdf.Matrix(breite / blatt.rect.width, 0, 0, hoehe / blatt.rect.height,
                         x, y) * ~hin
    # Mit dem Rahmen der Zielseite: ohne ihn gilt der des gedrehten Blatts,
    # und Zeichen ausserhalb fallen weg (bei 90 Grad alle).
    tp: Any = blatt.get_textpage(clip=seite.rect + (-10, -10, 10, 10), flags=0, matrix=her)
    # PyMuPDF nimmt eine Textseite nur von der Seite an, zu der sie gehoert.
    tp.parent = weakref.proxy(seite)
    # Fuer `_mit_luecken`: das gelesene Blatt, sein Bild und der Weg zurueck. Das
    # Bild vor dem Ausgleich, der rechnet weisse Schrift auf Farbe weg.
    tp.quelle = (gelesen, grau, her, umzuege)
    return tp


def _kaestchen_eng(pix: Any, striche: list[tuple[int, int, int]]) -> tuple[Any, list[Any]]:
    """Formulare mit einem Kaestchen je Buchstabe: die Buchstaben zusammenruecken."""
    import pymupdf

    from core.dokumente import aufrecht, kaestchen
    reihen = kaestchen.reihen(striche)
    if not reihen:
        return pix, []
    feld = aufrecht.feld(pix)
    neu, umzuege = kaestchen.zusammengerueckt(feld, aufrecht._grund(feld), reihen)
    if not umzuege:
        return pix, []
    return pymupdf.Pixmap(pymupdf.csGRAY, pix.width, pix.height, neu.tobytes(), 0), umzuege


def _mit_luecken(seite: Any, tp: Any, sprachen: str) -> Any:
    """Dieselbe Textseite, dazu die Schrift, die der erste Durchgang
    uebergangen hat (`luecken.py`)."""
    import weakref

    import pymupdf

    from core.dokumente import aufrecht, luecken
    gelesen, grau, her, umzuege = tp.quelle
    ziel = gelesen[0]
    fx, fy = grau.width / ziel.rect.width, grau.height / ziel.rect.height
    feld = aufrecht.feld(grau)
    zeilen: dict[tuple[int, int], list[Any]] = {}
    for w in ziel.get_text("words"):
        zeilen.setdefault((w[5], w[6]), []).append(w)
    # Wo nur Zeichensalat steht («(TT»), ist nichts gelesen. Auch nicht, wo ein
    # ganzes Logofeld als ein riesiges kurzes Wort gelesen wurde («CES»).
    hoehen = sorted(w[3] - w[1] for z in zeilen.values() for w in z)
    riesig = 2.5 * hoehen[len(hoehen) // 2] if hoehen else 0.0
    orte = luecken.stellen(feld, [
        (w[0] * fx, w[1] * fy, w[2] * fx, w[3] * fy) for z in zeilen.values()
        if luecken.gelesen([w[4] for w in z])
        and not (sum(len(w[4]) for w in z) <= 4 and z[0][3] - z[0][1] > riesig) for w in z]
        # Der Rand von Kaestchen je Buchstabe ist keine Schrift («IL IL»).
        + [(u.links - 8, u.oben - 8, u.rechts + 8, u.unten + 8) for u in umzuege])
    bild, lagen = luecken.blatt(feld, orte)
    if not lagen:
        return tp
    pix = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.Pixmap(
        pymupdf.csGRAY, bild.shape[1], bild.shape[0], bild.tobytes(), 0))
    pix.set_dpi(DPI, DPI)
    dazu = pymupdf.open("pdf", pix.pdfocr_tobytes(
        compress=False, language=sprachen or _sprachen(), tessdata=str(ORDNER)))
    blatt = dazu[0]
    mal = blatt.rect.width / pix.width
    woerter = blatt.get_text("words")
    neu: list[tuple[Any, str]] = []
    for ort in lagen:
        a, b, c, d = (w * mal for w in ort.blatt)
        hier = [w for w in woerter if a <= (w[0] + w[2]) / 2 <= c and b <= (w[1] + w[3]) / 2 <= d]
        if aufrecht.guete(" ".join(w[4] for w in hier)) < _LUECKE_AB:
            continue
        # Vom Blatt ueber das Bild auf die gelesene Seite.
        x0, y0, x1, y1 = ort.bild
        qx, qy = (x1 - x0) / (c - a) / fx, (y1 - y0) / (d - b) / fy
        neu += [(pymupdf.Rect(x0 / fx + (w[0] - a) * qx, y0 / fy + (w[1] - b) * qy,
                              x0 / fx + (w[2] - a) * qx, y0 / fy + (w[3] - b) * qy), w[4])
                for w in hier if any(z.isalnum() for z in w[4])]
    if not neu:
        return tp
    _unsichtbar_schreiben(gelesen, ziel, neu)
    aus = ziel.get_textpage(clip=seite.rect + (-10, -10, 10, 10), flags=0, matrix=her)
    aus.parent = weakref.proxy(seite)
    return aus


def _unsichtbar_schreiben(dok: Any, blatt: Any, woerter: list[tuple[Any, str]]) -> None:
    """Woerter so auf die Seite legen, wie Tesseract es tut: unsichtbar, mit
    seiner Schrift ohne Zeichenbilder. Dort ist der Code eines Zeichens seine
    Unicode-Nummer, und jedes ist eine halbe Schriftgroesse breit."""
    schrift = next(f[4] for f in blatt.get_fonts() if f[3] == ERKANNTE_SCHRIFT)
    hoehe = blatt.rect.height
    zeilen = []
    for r, wort in woerter:
        code = wort.encode("utf-16-be")
        breit = 100 * r.width / (len(code) / 2 * 0.5 * r.height)
        zeilen.append(f"BT 3 Tr /{schrift} {r.height:.3f} Tf {breit:.3f} Tz "
                      f"1 0 0 1 {r.x0:.3f} {hoehe - r.y1:.3f} Tm <{code.hex()}> Tj ET")
    inhalt = blatt.get_contents()[0]
    dok.update_stream(inhalt, b"q\n" + dok.xref_stream(inhalt) + b"\nQ\n" + "\n".join(zeilen).encode())


# So sehr muss eine uebergangene Stelle nach Text aussehen: Zeichnungen und
# Fotos ergeben sonst einzelne erfundene Buchstaben.
_LUECKE_AB = 0.3


def _in_der_sprache(seite: Any, winkel: float, tp: Any) -> Any:
    """Franzoesisch und Italienisch noch einmal, mit ihrer Sprache zuerst."""
    from core.dokumente import aufrecht
    text = tp.extractText()
    # Zeichensalat aus einem Muster hat keine Sprache; ihn noch einmal ganz zu
    # lesen, kostete auf einer Seite 22 Sekunden. Auch in der Koernung eines
    # Fotos nicht: dort liest die zweite Sprache nur andere Schnipsel.
    zuerst = (load_pack().get_texterkennung()["zuerst"].get(aufrecht.sprache(text))
              if aufrecht.guete(text) >= _SPRACHE_AB and not aufrecht.verstreut(tp.extractWORDS()) else None)
    if zuerst:
        tp = _erkennen(seite, winkel, zuerst)
    return _mit_luecken(seite, tp, zuerst or "")


def textseite(seite: Any, aufrecht_zuerst: bool = False) -> Any:
    """Die erkannte Textseite. Die ganze Seite wird gerendert und gelesen,
    auch sichtbarer Text, der als Text dasteht: so liegt alles in einer
    Reihenfolge und einer Karte.

    Quer, schief oder auf dem Kopf (`aufrecht.py`): aufrecht wird zuerst
    gelesen, eine andere Lage nur, wenn sie deutlich besser ist. Ein Drehvermerk der
    Seite (`/Rotate`) zaehlt nicht, die Lage zeigt das Bild; mit ihm kamen die
    Zeichen bis 3.0.0 neben der Seite zu liegen und fielen weg.

    `aufrecht_zuerst`: fuer Bilder in Dokumenten. Ein Bildschirmfoto mit
    Spalten sieht aus wie eine quer liegende Seite; quer gelesen kostete es
    zweimal drei Sekunden, bevor die richtige Lage drankam."""
    import pymupdf

    from core.dokumente import aufrecht
    vermerk = seite.rotation
    if vermerk:
        seite.set_rotation(0)
    try:
        mass = seite.get_pixmap(dpi=aufrecht.MESS_DPI, colorspace=pymupdf.csGRAY,
                                alpha=False)
        winkel = aufrecht.drehungen(mass)
        tp = None
        if abs(winkel[0]) < 45:
            tp = _erkennen(seite, winkel[0])
            text = tp.extractText()
            if aufrecht.steht_fest(text):
                return _in_der_sprache(seite, winkel[0], tp)
            # Schraffuren oder ein Diagramm statt schiefer Zeilen: die Seite
            # gerade und ganz lesen, der dichte Ausschnitt zeigte nur Striche.
            andere = [winkel[1]] if aufrecht.unsicher(winkel[0]) else []
            for w in dict.fromkeys([*andere, 0.0]):
                if w == winkel[0]:
                    continue
                gerade_tp = _erkennen(seite, w)
                if aufrecht.steht_fest(gerade_tp.extractText()) or aufrecht.guete(gerade_tp.extractText()) > max(
                        aufrecht.guete(text), aufrecht.KLAR - aufrecht.VORSPRUNG):
                    return _in_der_sprache(seite, w, gerade_tp)
            if andere:
                winkel, tp = winkel[1:], None
        # Die Lage an einem Ausschnitt pruefen und nur die beste ganz lesen:
        # eine dichte Seite in falscher Lage kostet Tesseract das Zehnfache
        # (gemessen 22.12.2026: 23 statt 2 Sekunden).
        probe = aufrecht.dichteste_stelle(mass, seite.rect)
        # Ist der Ausschnitt die ganze Seite, wird keine Lage zweimal gelesen.
        ganz = {winkel[0]: tp} if tp is not None and probe == seite.rect else {}
        erste, winkel = winkel[0], aufrecht.moegliche(winkel, seite.rect)
        beste, punkte = winkel[0], -1.0
        if aufrecht_zuerst:
            gerade = [w for w in winkel if abs(w) < 45]
            reihe = gerade + [w for w in winkel if w not in gerade]
        else:
            reihe = winkel
        for w in reihe:
            stueck = ganz.get(w) or _erkennen(seite, w, clip=probe)
            if probe == seite.rect:
                ganz[w] = stueck
            text = stueck.extractText()
            wert = ((0.0 if aufrecht.verstreut(stueck.extractWORDS()) else aufrecht.guete(text))
                    + (aufrecht.VORSPRUNG if abs(w) < 45 else 0.0))
            if aufrecht.unsicher(w) and wert < aufrecht.KLAR - aufrecht.VORSPRUNG:
                continue
            if wert > punkte:
                beste, punkte = w, wert
            if wert > aufrecht.KLAR:
                break
        if beste in ganz:
            tp = ganz[beste]
        elif tp is None or beste != erste:
            tp = _erkennen(seite, beste)
        return _in_der_sprache(seite, beste, tp)
    finally:
        if vermerk:
            seite.set_rotation(vermerk)


# Wie die Texterkennung eine Seite gelesen hat.
SCAN = "scan"        # die ganze Seite als Bild
BILDER = "bilder"    # eine Textseite, dazu der Text in ihren Bildern


def seitentext(seite: Any) -> tuple[str, Any | None, str | None]:
    """Der Text einer Seite, wie Lesen und Schwaerzen ihn sehen, die
    Textseite der Erkennung und wie gelesen wurde (`SCAN`, `BILDER` oder
    None, wenn die Seite nur ihren eigenen Text traegt oder die Erkennung
    fehlt).

    Auf einer Textseite mit Bildern liest die Erkennung nur die Bilder
    (`bilder_textseite`): ein eingefuegter Ausweis oder ein Bildschirmfoto
    in einem Brief. Ihr Text haengt hinter dem Text der Seite, mit
    der Lage im Bild; erkannte Zeichen tragen die Schrift `GlyphLessFont`."""
    if not verfuegbar():
        return seite.get_text(), None, None
    if ist_scanseite(seite):
        tp = textseite(seite)
        return seite.get_text(textpage=tp), tp, SCAN
    eigen = seite.get_text()
    if not seite.get_image_info():
        return eigen, None, None
    tp = bilder_textseite(seite)
    gedreht = _gedrehte_bilder(seite, tp)
    if gedreht:
        tp = _mit_gedrehten(seite, gedreht)
    text = seite.get_text(textpage=tp)
    if text == eigen:
        return eigen, None, None
    return text, tp, BILDER


def bilder_textseite(seite: Any) -> Any:
    """Die Textseite, dahinter der Text aus Bildern und Zeichnungen. Wie
    `Page.get_textpage_ocr(full=False)`, nur liest die Erkennung die Flaechen,
    auf denen etwas steht, statt der ganzen Seite (`bildflaechen.py`)."""
    import weakref

    import numpy as np
    import pymupdf

    from core.dokumente import bildflaechen
    ohne = pymupdf.open()
    ohne.insert_pdf(seite.parent, from_page=seite.number, to_page=seite.number)
    blatt = ohne[0]
    blatt.remove_rotation()
    tp = blatt.get_textpage(flags=0)
    spannen = [s for b in tp.extractDICT()["blocks"] if b["type"] == 0
               for z in b["lines"] for s in z["spans"]]
    if any("\ufffd" in s["text"] for s in spannen):
        # Zeichen ohne Bedeutung liest PyMuPDF aus dem Bild der Seite.
        return seite.get_textpage_ocr(language=_sprachen(), dpi=DPI, full=False,
                                      tessdata=str(ORDNER))
    for s in spannen:
        blatt.add_redact_annot(s["bbox"])
    blatt.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE,
                           graphics=pymupdf.PDF_REDACT_LINE_ART_NONE,
                           text=pymupdf.PDF_REDACT_TEXT_REMOVE)
    pix = blatt.get_pixmap(dpi=DPI)
    bild = np.frombuffer(pix.samples, dtype=np.uint8).reshape(
        pix.height, pix.stride)[:, :pix.width * pix.n].reshape(pix.height, pix.width, pix.n)
    zoom = DPI / 72
    rahmen = [tuple(w * zoom for w in i["bbox"]) for i in blatt.get_image_info()]
    for x0, y0, x1, y1 in bildflaechen.flaechen(bild, rahmen):
        teil = pymupdf.Pixmap(pymupdf.csRGB, x1 - x0, y1 - y0,
                              bild[y0:y1, x0:x1].tobytes(), 0)
        teil.set_dpi(DPI, DPI)
        gelesen = pymupdf.open("pdf", _als_pdf(teil))
        if _rauschen(gelesen[0], gelesen[0].get_text("words")):
            continue
        her = pymupdf.Matrix((x1 - x0) / zoom / gelesen[0].rect.width, 0, 0,
                             (y1 - y0) / zoom / gelesen[0].rect.height, x0 / zoom, y0 / zoom)
        gelesen[0].extend_textpage(tp, flags=pymupdf.TEXT_ACCURATE_BBOXES, matrix=her)
    tp.parent = weakref.proxy(seite)
    return tp


# Dieselben Bildpunkte ergeben denselben Text: beim Erzeugen liest die Kontrolle ein
# Bild, in dem nichts geschwaerzt wurde, nicht noch einmal. Nur im Leseprozess (`merken`).
_flaechen_gemerkt: dict[bytes, bytes] = {}
_GEMERKT_BYTES = 64 * 2**20


def _als_pdf(pix: Any) -> bytes:
    """Ein Bild durch die Texterkennung: ein PDF mit unsichtbarem Text."""
    kennung = hashlib.sha256(b"%d %d " % (pix.width, pix.height) + pix.samples).digest()
    if kennung in _flaechen_gemerkt:
        return _flaechen_gemerkt[kennung]
    pdf: bytes = pix.pdfocr_tobytes(compress=False, language=_sprachen(), tessdata=str(ORDNER))
    if (_gemerkt is not None
            and sum(map(len, _flaechen_gemerkt.values())) + len(pdf) < _GEMERKT_BYTES):
        _flaechen_gemerkt[kennung] = pdf
    return pdf


# Kuerzere Seite eines Bilds in Punkt, unter der keine Schrift zu erwarten ist.
_BILD_MINDESTENS = 20.0
# So gut muss ein gedreht gelesenes Bild mindestens lesbar sein: Fotos und
# Muster ergeben in jeder Lage etwas Zeichensalat.
_GEDREHT_AB = 0.3
# Ab hier hat ein Text eine Sprache: ein Muster ohne Schrift kam auf 0,35, der
# schwaechste echte Text auf 0,78.
_SPRACHE_AB = 0.4


def _gedrehte_bilder(seite: Any, tp: Any) -> list[tuple[Any, int]]:
    """Bilder einer Textseite, deren Schrift quer oder auf dem Kopf steht:
    (Rahmen, Drehung). MuPDF liest Bilder nur so, wie die Seite
    steht; ein quer eingefuegter Ausweis ergab Zeichensalat, und sein Name
    blieb unerkannt. Geprueft wird nur, was aufrecht nicht lesbar war."""
    import pymupdf

    from core.dokumente import aufrecht
    spannen = [(pymupdf.Rect(s["bbox"]) * seite.derotation_matrix, s["text"])
               for b in seite.get_text("dict", textpage=tp)["blocks"] if b.get("type") == 0
               for z in b["lines"] for s in z["spans"] if s["font"] == ERKANNTE_SCHRIFT]
    aus: list[tuple[Any, int]] = []
    bekannt: dict[tuple[Any, ...], int] = {}
    vermerk = seite.rotation
    if vermerk:
        seite.set_rotation(0)
    try:
        for eintrag in seite.get_image_info(hashes=True, xrefs=True):
            rahmen = pymupdf.Rect(eintrag["bbox"]) & seite.rect
            if min(rahmen.width, rahmen.height) < _BILD_MINDESTENS:
                continue
            gelesen = " ".join(t for r, t in spannen
                               if rahmen.contains((r.tl + r.br) / 2))
            wert = aufrecht.guete(gelesen) + aufrecht.VORSPRUNG
            art = (eintrag["digest"], *(round(x, 2) for x in eintrag["transform"][:4]))
            if art not in bekannt:
                if _ausschnitt(seite, rahmen, vermerk)[1]:
                    bekannt[art] = _lage_der_tabelle(seite, rahmen, gelesen, vermerk)
                elif wert > aufrecht.KLAR:
                    bekannt[art] = -1
                else:
                    bekannt[art] = _beste_lage(seite, rahmen, wert, vermerk)
            if bekannt[art] >= 0:
                aus.append((rahmen, bekannt[art]))
    finally:
        if vermerk:
            seite.set_rotation(vermerk)
    return aus


def _beste_lage(seite: Any, rahmen: Any, wert: float, vermerk: int) -> int:
    """Die Drehung (0, 90, 180, 270), in der das Bild deutlich besser lesbar
    ist als mit `wert`, sonst -1."""
    import pymupdf

    from core.dokumente import aufrecht
    mass = seite.get_pixmap(dpi=aufrecht.MESS_DPI, colorspace=pymupdf.csGRAY,
                            alpha=False, clip=rahmen)
    probe = aufrecht.dichteste_stelle(mass, rahmen)
    beste, punkte = -1, max(wert, _GEDREHT_AB)
    for w in (0, 90, 180, 270):
        if w == vermerk:
            continue            # so hat MuPDF das Bild schon gelesen
        gelesen = _erkennen(seite, w, clip=probe)
        neu = 0.0 if aufrecht.verstreut(gelesen.extractWORDS()) else aufrecht.guete(gelesen.extractText())
        if neu > punkte:
            beste, punkte = w, neu
        if neu > aufrecht.KLAR:
            break
    return beste


def _lage_der_tabelle(seite: Any, rahmen: Any, gelesen: str, vermerk: int) -> int:
    """Wie `_beste_lage` fuer ein Bild mit Tabellenlinien, sie sind vor dem
    Lesen entfernt. Gelesen wird das ganze Bild: eine Probe trifft leicht eine
    Spalte mit Zahlen, und die sieht auf dem Kopf nicht schlechter aus."""
    from core.dokumente import aufrecht
    beste, punkte, menge = -1, _GEDREHT_AB, 0.0
    for w in (vermerk, *(x for x in (0, 90, 180, 270) if x != vermerk)):
        blatt = _nur_text(seite, rahmen, w)
        text = blatt[0].get_text()
        wert = 0.0 if aufrecht.verstreut(blatt[0].get_text("words")) else aufrecht.guete(text)
        if wert > punkte:
            beste, punkte, menge = w, wert, aufrecht.menge(text)
        if aufrecht.steht_fest(text):
            break
    # Was MuPDF schon gelesen hat, bleibt, wenn kaum mehr herauskommt.
    return beste if menge > 1.2 * aufrecht.menge(gelesen) + 5 else -1


def _mit_gedrehten(seite: Any, gedreht: list[tuple[Any, int]]) -> Any:
    """Die Textseite, in der die gedrehten Bilder richtig gelesen sind. Auf einer
    Kopie der Seite steht statt des Bilds sein erkannter Text, unsichtbar und in
    der Lage der Schrift; die uebrigen Bilder liest MuPDF wie immer."""
    import weakref

    import pymupdf
    kopie = pymupdf.open()
    kopie.insert_pdf(seite.parent, from_page=seite.number, to_page=seite.number,
                     links=False, annots=False, widgets=False)
    blatt = kopie[0]
    vermerk = blatt.rotation
    blatt.set_rotation(0)
    # Von der Seite selbst, nicht von der Kopie: dieselben Bildpunkte hat
    # `_gedrehte_bilder` eben gelesen (`_als_pdf`).
    seite.set_rotation(0)
    try:
        texte = [(rahmen, w, _nur_text(seite, rahmen, w)) for rahmen, w in gedreht]
    finally:
        seite.set_rotation(vermerk)
    # Ein Bild faellt nur weg, wenn es ueberall auf der Seite gedreht steht:
    # sonst fehlte der Text der aufrechten Stelle.
    stellen: dict[int, list[bool]] = {}
    for i in blatt.get_image_info(xrefs=True):
        rahmen = pymupdf.Rect(i["bbox"]) & blatt.rect
        stellen.setdefault(i["xref"], []).append(
            any(max(abs(x - y) for x, y in zip(rahmen, r, strict=True)) < 1 for r, _ in gedreht))
    for xref, alle in stellen.items():
        if xref and all(alle):
            blatt.delete_image(xref)
    for rahmen, w, pdf in texte:
        blatt.show_pdf_page(rahmen, pdf, 0, rotate=w, keep_proportion=False)
    blatt.set_rotation(vermerk)
    tp = bilder_textseite(blatt)
    tp.parent = weakref.proxy(seite)
    return tp


def _ausschnitt(seite: Any, rahmen: Any, winkel: int) -> tuple[Any, bool]:
    """Der Ausschnitt fuer die Texterkennung, und ob er Tabellenlinien hatte."""
    import pymupdf

    from core.dokumente import aufrecht
    zoom = DPI / 72
    grau = aufrecht.ausgeglichen(seite.get_pixmap(
        matrix=pymupdf.Matrix(zoom, zoom).prerotate(winkel),
        colorspace=pymupdf.csGRAY, alpha=False, clip=rahmen))
    ohne = aufrecht.ohne_linien(grau)
    pix = pymupdf.Pixmap(pymupdf.csRGB, ohne)
    pix.set_dpi(DPI, DPI)
    return pix, ohne is not grau


def _als_text_pdf(pix: Any) -> Any:
    """Der erkannte Text als PDF, ohne das Bild."""
    import pymupdf
    pdf = pymupdf.open("pdf", _als_pdf(pix))
    for eintrag in pdf[0].get_images():
        pdf[0].delete_image(eintrag[0])
    return pdf


def _nur_text(seite: Any, rahmen: Any, winkel: int) -> Any:
    """Der erkannte Text eines Ausschnitts als PDF, ohne das Bild."""
    return _als_text_pdf(_ausschnitt(seite, rahmen, winkel)[0])


ERKANNTE_SCHRIFT = "GlyphLessFont"


def zeichenkarte(seite: Any, textseite: Any = None,
                 erkannt: list[int] | None = None,
                 richtung: dict[int, tuple[float, float]] | None = None,
                 zurueck: Any = None) -> tuple[str, list[tuple[int, Any] | None]]:
    """Text der Seite wie `get_text()` und je Zeichen (Zeile, Rechteck).
    In `erkannt` kommen die Lagen der Zeichen aus der Texterkennung, in
    `richtung` je Zeile ihre Schreibrichtung als Einheitsvektor. `zurueck`:
    die Matrix von der angezeigten auf die ungedrehte Seite; die Textseite
    einer Seite mit Bildern (`BILDER`) rechnet mit dem Drehvermerk."""
    import pymupdf
    text: list[str] = []
    lage: list[tuple[int, Any] | None] = []
    zeile = 0
    for block in seite.get_text("rawdict", textpage=textseite)["blocks"]:
        if block.get("type") != 0:
            continue
        for z in block["lines"]:
            if richtung is not None:
                dx, dy = z.get("dir", (1, 0))
                richtung[zeile] = (dx, dy) if zurueck is None else (
                    dx * zurueck.a + dy * zurueck.c, dx * zurueck.b + dy * zurueck.d)
            for s in z["spans"]:
                aus_bild = s.get("font") == ERKANNTE_SCHRIFT
                for c in s["chars"]:
                    if aus_bild and erkannt is not None:
                        erkannt.append(len(text))
                    text.append(c["c"])
                    lage.append((zeile, c["bbox"] if zurueck is None
                                 else tuple(pymupdf.Rect(c["bbox"]) * zurueck)))
            text.append("\n")
            lage.append(None)
            zeile += 1
    return "".join(text), lage


@dataclass(frozen=True)
class Seitenkarte:
    """Eine Seite, wie Lesen und Schwaerzen sie sehen (`seitentext`): Text und
    Art; dazu der Text aus den Zeichen, ihre Lage, welche davon erkannt sind,
    und die Schreibrichtung der Zeilen."""
    text: str
    art: str | None
    zeichen: str
    lage: list[tuple[int, Any] | None]
    erkannt: list[int]
    richtung: dict[int, tuple[float, float]]


def seitenkarte(seite: Any) -> Seitenkarte:
    text, tp, art = seitentext(seite)
    erkannt: list[int] = []
    richtung: dict[int, tuple[float, float]] = {}
    zurueck = seite.derotation_matrix if art == BILDER and seite.rotation else None
    zeichen, lage = zeichenkarte(seite, tp, erkannt, richtung, zurueck)
    return Seitenkarte(text, art, zeichen, lage, erkannt, richtung)


def verteilt(roh: bytes, seiten: list[int], was: str, hier: Callable[[int], Any],
             fertig: Callable[[], None], scans: Collection[int] = ()) -> dict[int, Any]:
    """Seiten mit Texterkennung auf mehrere Prozesse verteilen: `was` ist
    `karte` oder `nachlese` (`leser._seiten_schritt`). `hier(n)` macht dasselbe
    fuer eine Seite in diesem Prozess: bei wenigen Seiten, ausserhalb des
    Leseprozesses und fuer alles, was in einem anderen Prozess scheiterte.
    `fertig` wird je Seite gerufen."""
    aus: dict[int, Any] = {}
    zugleich = min(ZUGLEICH, (os.cpu_count() or 1) // 2, len(seiten))
    if _helfer is not None and zugleich > 1:
        seiten_schritt = _helfer.seiten
        sperre = Lock()

        def weiter() -> None:
            with sperre:
                fertig()
        with ThreadPoolExecutor(zugleich) as pool:
            laeufe = [pool.submit(seiten_schritt, roh, seiten[i::zugleich], was, weiter,
                                  scans)
                      for i in range(zugleich)]
            for lauf in as_completed(laeufe):
                try:
                    aus.update(lauf.result())
                except Exception:  # noqa: BLE001, S110 (`hier` liest es noch einmal)
                    pass
    for n in seiten:
        if n not in aus:
            aus[n] = hier(n)
            fertig()
    return aus


def seitenkarten(dok: Any, roh: bytes, fertig: Callable[[], None]) -> list[Seitenkarte]:
    """Alle Seiten; die mit Scan oder Bild lesen mehrere Prozesse zugleich."""
    schwer = [n for n, s in enumerate(dok)
              if verfuegbar() and (s.get_image_info() or ist_scanseite(s))]
    karten = verteilt(roh, schwer, "karte", lambda n: seitenkarte(dok[n]), fertig)
    for n, seite in enumerate(dok):
        if n not in karten:
            karten[n] = seitenkarte(seite)
            fertig()
    return [karten[n] for n in range(len(dok))]


def trennungen(text: str) -> tuple[str, list[int]]:
    """`trennungen_fuegen` mit den Bindewoertern des Packs: Lesen, Schwaerzen
    und Nachlese eines PDF sehen denselben Text."""
    return trennungen_fuegen(text, load_pack().get_texterkennung()["nach_ergaenzungsstrich"])


def _rauschen(seite: Any, woerter: list[Any]) -> bool:
    """Hat die Erkennung nur Koernung gelesen? Ab 20 verstreuten Stuecken ist
    zufaellig eines wie «PALIO» oder «SARTI» dabei. Dann wird jedes solche Stueck
    allein noch einmal gelesen: Schrift kommt wieder, Rauschen nicht (25.12.2026,
    hoechstens 0,67 Aehnlichkeit, Namen ab 0,92). Kommt eines wieder, bleibt alles."""
    import difflib

    import pymupdf

    from core.dokumente import aufrecht
    if aufrecht.nur_rauschen(woerter):
        return True
    if len(woerter) < 20 or not aufrecht.verstreut(woerter):
        return False
    for w in aufrecht.wortaehnlich(woerter):
        wort = w[4].casefold()
        dick = min(w[2] - w[0], w[3] - w[1])
        for winkel in ((90, 270) if w[3] - w[1] > w[2] - w[0] else (0, 180)):
            for rand in (1, 3):
                flaeche = (pymupdf.Rect(w[:4]) + (-rand * dick, -rand * dick, rand * dick, rand * dick)) & seite.rect
                if flaeche.is_empty:
                    return False
                neu = _erkennen(seite, winkel, clip=flaeche).extractWORDS()
                if any(difflib.SequenceMatcher(None, wort, n[4].casefold()).ratio() >= 0.7 for n in neu):
                    return False
    return True


def bild_lesen(daten: bytes, art: str) -> tuple[Any, Any, str, Any]:
    """Ein Rasterbild als Seite (Dokument, Seite, Text, Textseite).

    Dieselbe Vergroesserung wie bei einer abgelegten Bilddatei
    (`vergroesserung`): kleine Bilder zweifach, grosse 1:1, fest und
    nicht aus der Aufloesung in der Datei. Bis 12.12.2026 bestimmte hier die
    Angabe in der Datei den Massstab, und dasselbe Bild las sich in Word
    anders als abgelegt (Gegenpruefung Gemini, G13)."""
    import weakref

    import pymupdf

    pdf, seite = bild_seite(daten, art)
    tp = textseite(seite, aufrecht_zuerst=True)
    if _rauschen(seite, tp.extractWORDS()):
        # Nichts gelesen, nicht «n BEL Gir»: ein leeres Blatt gleicher Groesse.
        # In einem eigenen Dokument: eine neue Seite in `pdf` macht `seite` ungueltig.
        with pymupdf.open() as leer:
            tp = leer.new_page(width=seite.rect.width, height=seite.rect.height).get_textpage()
        tp.parent = weakref.proxy(seite)
    return pdf, seite, seite.get_text(textpage=tp), tp


# Bis zu dieser Kante (Bildpunkte) vergroessert die Texterkennung zweifach.
GROSS_AB = 2500


def vergroesserung(breite: int, hoehe: int) -> float:
    """Wie stark die Texterkennung das Bild vergroessert. Fest, nicht aus der
    Aufloesung in der Datei: ein BMP ohne Angabe gilt als 72 dpi, und das
    vierfach vergroesserte Bild las Tesseract falsch («0/769» statt «0769»,
    gemessen 12.12.2026). Grosse Bilder, etwa Fotos, bleiben 1:1."""
    return 2.0 if max(breite, hoehe) <= GROSS_AB else 1.0


def bild_seite(daten: bytes, art: str) -> tuple[Any, Any]:
    """Das Bild als Seite, noch ohne Texterkennung."""
    import pymupdf

    if art not in BILDARTEN.values():
        raise ValueError(f"Bildart {art!r}")
    pm = pymupdf.Pixmap(daten)   # mit Alpha: die Seite rendert auf Weiss
    zu_punkt = vergroesserung(pm.width, pm.height) * 72 / DPI
    pdf = pymupdf.open()
    seite = pdf.new_page(width=pm.width * zu_punkt, height=pm.height * zu_punkt)
    seite.insert_image(seite.rect, pixmap=pm)
    return pdf, seite


@dataclass(frozen=True)
class Bildkarte:
    """Was die Texterkennung in einem Bild las: der Text, derselbe Text aus
    den Zeichen, ihre Lage und die Schreibrichtung der Zeilen."""
    text: str
    zeichen: str
    lage: list[tuple[int, Any] | None]
    richtung: dict[int, tuple[float, float]]


# Je Bild einmal lesen (Meldung 22.12.2026: 37 Sekunden fuer ein Protokoll;
# jedes Bild wurde beim Erstellen drei- bis viermal erkannt). Gemerkt wird NUR
# im Leseprozess (`merken`), der mit der Anfrage endet: im Dienst bliebe sonst
# der Text fremder Bilder im Arbeitsspeicher.
_gemerkt: dict[tuple[bytes, str], Bildkarte] | None = None


@dataclass(frozen=True)
class Helfer:
    """Wie ein Teil der Arbeit in einem eigenen Prozess laeuft. Das weiss nur
    der Leser; er gibt es beim Start mit (`merken`), sonst muesste dieses Modul
    den Leser kennen und der Leser dieses Modul."""
    bild: Callable[[bytes, str], Bildkarte]
    seiten: Callable[..., dict[int, Any]]


_helfer: Helfer | None = None


def merken(helfer: Helfer | None = None) -> None:
    """Im Leseprozess, einmal beim Start."""
    global _gemerkt, _helfer
    _gemerkt, _helfer = {}, helfer


def bildkarte(daten: bytes, art: str) -> Bildkarte:
    """Ein Bild lesen, im Leseprozess je Bild nur einmal."""
    kennung = (hashlib.sha256(daten).digest(), art)
    if _gemerkt is not None and kennung in _gemerkt:
        return _gemerkt[kennung]
    pdf, seite, text, tp = bild_lesen(daten, art)
    try:
        richtung: dict[int, tuple[float, float]] = {}
        zeichen, lage = zeichenkarte(seite, tp, None, richtung)
    finally:
        pdf.close()
    karte = Bildkarte(text, zeichen, lage, richtung)
    if _gemerkt is not None:
        _gemerkt[kennung] = karte
    return karte


def vorlesen(bilder: list[tuple[bytes, str]],
             fertig: Callable[[int], None] = lambda _: None) -> None:
    """Mehrere Bilder zugleich lesen, jedes in einem eigenen Prozess (PyMuPDF
    vertraegt keine Faeden). `bildkarte` findet sie danach fertig vor. Was
    hier scheitert, liest `bildkarte` selbst und meldet es wie immer.
    `fertig(n)`: so viele sind gelesen."""
    if _gemerkt is None or _helfer is None or not verfuegbar():
        return
    offen = {(hashlib.sha256(d).digest(), art): d for d, art in bilder}
    zugleich = min(ZUGLEICH, (os.cpu_count() or 1) // 2, len(offen))
    if zugleich < 2:
        return
    with ThreadPoolExecutor(zugleich) as pool:
        laeufe = {pool.submit(_helfer.bild, d, k[1]): k for k, d in offen.items()
                  if k not in _gemerkt}
        for n, lauf in enumerate(as_completed(laeufe), 1):
            try:
                _gemerkt[laeufe[lauf]] = lauf.result()
            except Exception:  # noqa: BLE001, S110 (`bildkarte` liest es noch einmal)
                pass
            fertig(n)


# Jeder Leser braucht einige hundert Megabyte.
ZUGLEICH = 4


BILDARTEN = {".png": "png", ".jpg": "jpeg", ".jpeg": "jpeg"}


def bildtexte(paket: Any, ordner: str) -> tuple[list[str], int, bool]:
    """Excel, PowerPoint, OpenDocument (seit 3.0.0): der Text der Bilder
    unter `ordner`, je Bild eine Ueberschrift mit dem Dateinamen und darunter
    der erkannte Text. Dazu die Zahl der gelesenen Bilder und ob eines
    blieb, das nichts hergab (Foto, Unterschrift, anderes Format).

    Der Text geht in den Lesetext; die maskierte Datei schwaerzt die Bilder
    danach selbst (`buero_maske.py`)."""
    zeilen: list[str] = []
    gelesen = 0
    uebrig = False
    vorlesen([(paket.bytes(n), a) for n in paket.namen if n.lower().startswith(ordner)
              for e, a in BILDARTEN.items() if n.lower().endswith(e)])
    for name in sorted(n for n in paket.namen if n.lower().startswith(ordner)
                       and not n.endswith("/")):
        art = next((a for e, a in BILDARTEN.items()
                    if name.lower().endswith(e)), None)
        text = ""
        if art is not None and verfuegbar():
            try:
                text = bildkarte(paket.bytes(name), art).text
            except (KeyError, ValueError, RuntimeError):
                text = ""
        if not text.strip():
            uebrig = True
            continue
        gelesen += 1
        zeilen += ["", f"## {name.rsplit('/', 1)[-1]}"]
        zeilen += [z for z in text.strip().split("\n")]
    return zeilen, gelesen, uebrig
