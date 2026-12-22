"""PDF direkt schwaerzen: schwarze Balken, der Platzhalter weiss darauf.

Der Text unter einem Balken wird aus dem Seiteninhalt **entfernt**, nicht nur
verdeckt (MuPDF-Redaktion), und Bildpunkte darunter werden geleert. Danach
wird die Datei ohne alte Fassungen neu geschrieben: ein inkrementell
gespeichertes PDF traegt sonst jede fruehere Fassung weiter in sich.

Der Lesetext ist derselbe wie beim Einlesen (`_pdf_lesen`): die Seiten mit
`get_text()`, verbunden durch eine Leerzeile. Daneben entsteht aus
`rawdict` dieselbe Zeichenfolge mit der Lage jedes Zeichens. Weichen die
beiden ab, bricht das Schwaerzen ab (`pdf_karte`): eine Spanne, die auf das
falsche Zeichen faellt, schwaerzt das Falsche und laesst den Wert stehen.

Was nicht im Lesetext steht, faellt immer weg, ohne Erkennung: Angaben
(Autor, Titel …) und XMP, Lesezeichen, Notizen und andere Anmerkungen,
Links, Formularfelder, eingebettete Dateien, JavaScript und Vorschaubilder.
Uebermaskierung ist kein Leck.

Gescannte Seiten (seit 3.0.0) liest die Texterkennung (`ocr.py`), mit
derselben Funktion wie beim Einlesen. Der Balken deckt dort das ganze
erkannte Wort und etwas Rand: Tesseract kennt die Lage des Worts, die
Zeichen darin sind nur gleichmaessig verteilt, und ein Balken bis zur
geschaetzten Zeichengrenze liesse den Rest eines Buchstabens stehen. Unter
dem Balken werden die Bildpunkte geleert und auch Vektorpfade entfernt, die
er beruehrt (in Pfade gewandelte Schrift). Eine unsichtbare Textebene (die
Texterkennung eines Scanners) faellt auf Scanseiten ganz weg: sie liegt
selten genau auf dem Bild, und ein Wert darin stuende neben dem Balken
weiter in der Datei. Fehlen die Sprachdaten, bricht das Schwaerzen auf
einer Scanseite ab (`pdf_scan_nicht`).

Bilder auf Textseiten (seit 3.0.0): die Texterkennung liest nur die Bilder,
ihr Text steht hinter dem Text der Seite (`ocr.seitentext`). Ein Wert darin
bekommt denselben Balken wie auf einer Scanseite, die Bildpunkte darunter
werden ersetzt, und die Nachlese liest die Bilder auch hier einzeln.

Zum Schluss liest das Werkzeug das fertige PDF nach: kein Wert aus den
Spannen darf noch im Text stehen, auch nicht ausserhalb der sichtbaren
Seite, auf Scanseiten auch nicht in einer neuen Texterkennung des fertigen
Bildes, und keine der weggeraeumten Angaben darf zurueck sein. Sonst Abbruch
(`pdf_nachlese`), keine Datei.
"""
from __future__ import annotations

import re
from typing import Any

from core import fortschritt
from core.dokumente import nachlese, ocr, pdf_zeichen, schwarz
from core.hinweise import Abbruch
from core.textform import straffen_mit_karte

# Gleich fuer Lesetext und Karte. Ohne MEDIABOX_CLIP fuer die Nachlese:
# Text ausserhalb der Seite sieht niemand, aber er steht in der Datei.
_PLATZHALTER = re.compile(r"\[[A-Z][A-Z0-9_]*_\d+[a-z]*\]")
_RAND = 0.12          # Anteil der Zeichenhoehe, oben und unten weg
_RAND_SCAN = 0.12     # auf Scanseiten: dazu, rundum
_SCHRIFT_MIN = 3.0


def _pymupdf() -> Any:
    import pymupdf
    return pymupdf


def _oeffnen(roh: bytes) -> Any:
    """Wie `_pdf_lesen`: dieselben Pruefungen vor dem ersten Strom."""
    from core.dokumente.pdf import (_pdf_abweisen, pdf_entschaerfen,
                                    pdf_pruefen, pdf_verdeckter_filter)
    if pdf_verdeckter_filter(roh):
        raise _pdf_abweisen()
    sauber = pdf_entschaerfen(roh)
    if sauber != roh:
        raise _pdf_abweisen()
    dok = _pymupdf().open(stream=roh, filetype="pdf")
    try:
        pdf_pruefen(dok)
    except Exception:
        dok.close()
        raise
    return dok


def _seite_karte(seite: Any, textseite: Any = None,
                 erkannt: list[int] | None = None,
                 richtung: dict[int, str] | None = None
                 ) -> tuple[str, list[tuple[int, Any] | None]]:
    """Text der Seite wie `get_text()` und je Zeichen (Zeile, Rechteck).
    In `erkannt` kommen die Lagen der Zeichen aus der Texterkennung, in
    `richtung` je Zeile ihre Schreibrichtung (`_richtung`)."""
    text: list[str] = []
    lage: list[tuple[int, Any] | None] = []
    zeile = 0
    for block in seite.get_text("rawdict", textpage=textseite)["blocks"]:
        if block.get("type") != 0:
            continue
        for z in block["lines"]:
            if richtung is not None:
                richtung[zeile] = _richtung(z.get("dir", (1, 0)))
            for s in z["spans"]:
                aus_bild = s.get("font") == ocr.ERKANNTE_SCHRIFT
                for c in s["chars"]:
                    if aus_bild and erkannt is not None:
                        erkannt.append(len(text))
                    text.append(c["c"])
                    lage.append((zeile, c["bbox"]))
            text.append("\n")
            lage.append(None)
            zeile += 1
    return "".join(text), lage


def _richtung(d: Any) -> str:
    """`w` waagrecht, `s` senkrecht (um 90 oder 270 Grad gedreht), `x` schraeg."""
    if abs(d[0]) > 0.99:
        return "w"
    return "s" if abs(d[1]) > 0.99 else "x"


def _karte(dok: Any) -> tuple[str, list[tuple[int, int, Any] | None],
                             set[int], set[int], set[int],
                             dict[tuple[int, int], str]]:
    """Gesamttext wie beim Einlesen, je Zeichen (Seite, Zeile, Rechteck);
    dazu die Scanseiten, die Seiten mit gelesenen Bildern und die Lagen der
    erkannten Zeichen im Gesamttext."""
    teile: list[str] = []
    lage: list[tuple[int, int, Any] | None] = []
    scans: set[int] = set()
    bilder: set[int] = set()
    zeichen: set[int] = set()
    richtungen: dict[tuple[int, int], str] = {}
    basis = 0
    gelesen = fortschritt.seiten(len(dok))
    for n, seite in enumerate(dok):
        if not ocr.verfuegbar() and ocr.ist_scanseite(seite):
            raise Abbruch("Gescannte Seiten werden ohne Texterkennung nicht "
                          "geschwaerzt", schluessel="pdf_scan_nicht",
                          seiten=str(n + 1))
        soll, textseite, art = ocr.seitentext(seite)
        if art == ocr.SCAN:
            scans.add(n)
        elif art == ocr.BILDER:
            bilder.add(n)
        erkannt: list[int] = []
        richtung: dict[int, str] = {}
        t, l = _seite_karte(seite, textseite, erkannt, richtung)
        richtungen.update(((n, z), w) for z, w in richtung.items())
        if t != soll:
            raise Abbruch("Die Zeichen im PDF liessen sich nicht zuordnen",
                          schluessel="pdf_karte")
        gelesen(n + 1)
        if n:
            teile.append("\n\n")
            lage.extend([None, None])
            basis += 2
        zeichen.update(basis + i for i in erkannt)
        teile.append(t)
        basis += len(t)
        lage.extend(None if x is None else (n, x[0], x[1]) for x in l)
    return "".join(teile), lage, scans, bilder, zeichen, richtungen


def _ganze_woerter(text: str, a: int, b: int) -> tuple[int, int]:
    """Fuer erkannten Text: die Spanne bis an die Grenzen der Woerter."""
    while a > 0 and not text[a - 1].isspace():
        a -= 1
    while b < len(text) and not text[b].isspace():
        b += 1
    return a, b


def _rechtecke(lage: list[tuple[int, int, Any] | None], a: int, b: int
               ) -> list[tuple[int, Any, int]]:
    """Je Seite und Zeile ein Rechteck ueber die Zeichen a..b, mit der Zeile."""
    pymupdf = _pymupdf()
    aus: list[tuple[int, Any, int]] = []
    schluessel = None
    for x in lage[a:b]:
        if x is None:
            continue
        seite, zeile, bbox = x
        r = pymupdf.Rect(bbox)
        if (seite, zeile) == schluessel:
            aus[-1][1].include_rect(r)
        else:
            aus.append((seite, r, zeile))
            schluessel = (seite, zeile)
    return aus


def _schmaler(r: Any, richtung: str = "w") -> Any:
    """Etwas kleiner als die Zeichen: Nachbarzeichen beruehren den Balken
    sonst an der Kante, und MuPDF nimmt sie mit. Quer zur Schrift um einen
    Anteil der Zeichenhoehe, entlang der Schrift fast nichts. Senkrechter
    Text tauscht die Achsen; bis 12.12.2026 blieb dort ein Viertel des Werts
    stehen (Gegenpruefung G1). Schraeger Text: das ganze Rechteck."""
    pymupdf = _pymupdf()
    if richtung == "x":
        return pymupdf.Rect(r)
    if richtung == "s":
        h = r.width * _RAND
        w = min(0.3, r.height * 0.02)
        return pymupdf.Rect(r.x0 + h, r.y0 + w, r.x1 - h, r.y1 - w)
    h = r.height * _RAND
    w = min(0.3, r.width * 0.02)
    return pymupdf.Rect(r.x0 + w, r.y0 + h, r.x1 - w, r.y1 - h)


def _breiter(r: Any) -> Any:
    """Auf Scanseiten etwas groesser als das erkannte Wort: die Lage stammt
    aus dem Bild, und ein Rand des Buchstabens darf nicht stehen bleiben."""
    d = r.height * _RAND_SCAN
    return _pymupdf().Rect(r.x0 - d, r.y0 - d, r.x1 + d, r.y1 + d)


# Masse von Helvetica (`helv`) je Schriftgroesse 1: die eckige Klammer ist
# das hoechste und tiefste Zeichen eines Platzhalters, ihr linker Rand
# beginnt etwas nach dem Ursprung.
_KLAMMER_OBEN = 0.729
_KLAMMER_UNTEN = 0.212
_KLAMMER_LINKS = 0.064
_FUELLE = 0.6                # Schriftgroesse im Verhaeltnis zur Balkenhoehe


def _beschriften(seite: Any, r: Any, text: str) -> None:
    """Den Platzhalter weiss in den Balken: senkrecht genau in der Mitte,
    links so weit vom Rand wie oben und unten. Reicht die Breite nicht, wird
    die Schrift kleiner, der Abstand waechst mit, bleibt aber gleich. Ohne
    Tags bleibt der Balken leer."""
    if not schwarz.tags():
        return
    pymupdf = _pymupdf()
    laenge = pymupdf.get_text_length(text, fontname="helv", fontsize=1) or 1
    hoehe = _KLAMMER_OBEN + _KLAMMER_UNTEN
    groesse = r.height * _FUELLE
    # Rand + Text + Rand <= Breite, mit Rand = (Hoehe - Tinte) / 2
    breit = (r.width - r.height) / max(laenge - _KLAMMER_LINKS - hoehe, 0.1)
    groesse = max(_SCHRIFT_MIN, min(groesse, breit))
    rand = max(0.0, (r.height - hoehe * groesse) / 2)
    seite.insert_text(
        pymupdf.Point(r.x0 + rand - _KLAMMER_LINKS * groesse,
                      r.y0 + rand + _KLAMMER_OBEN * groesse),
        text, fontname="helv", fontsize=groesse, color=(1, 1, 1))


def _aufraeumen(dok: Any) -> None:
    """Alles, was nicht im Lesetext steht, ohne Erkennung."""
    dok.set_metadata({})
    dok.del_xml_metadata()
    dok.set_toc([])
    for name in list(dok.embfile_names()):
        dok.embfile_del(name)
    for seite in dok:
        for w in list(seite.widgets() or ()):
            seite.delete_widget(w)
        for a in list(seite.annots() or ()):
            seite.delete_annot(a)
        for link in seite.get_links():
            seite.delete_link(link)
        # Die Liste selbst weg: eine Haftnotiz, deren Verweis auf ihr Popup
        # beim Entfernen am Rand verloren ging, blieb ueber das Popup in der
        # Datei (Gegenpruefung Gemini 20.12.2026, G1).
        dok.xref_set_key(seite.xref, "Annots", "null")
    # Ebenen behalten ihre Wirkung, aber nicht ihren Namen (G3).
    for n, xref in enumerate(sorted(dok.get_ocgs() or {}), 1):
        dok.xref_set_key(xref, "Name", _pdf_text(f"Ebene {n}"))
    _fotos_ohne_angaben(dok)
    dok.scrub(attached_files=True, clean_pages=False, embedded_files=True,
              hidden_text=False, javascript=True, metadata=True,
              redactions=False, redact_images=0, remove_links=True,
              reset_fields=False, reset_responses=True, thumbnails=True,
              xml_metadata=True)


def _pdf_text(text: str) -> str:
    """Ein PDF-Textobjekt fuer `xref_set_key`, nur aus sicheren Zeichen."""
    return "(" + re.sub(r"[^A-Za-z0-9 ]", "", text) + ")"


def _jpeg_bilder(dok: Any) -> list[int]:
    """Jedes JPEG der Datei (DCTDecode), auch in Formularen und Mustern."""
    aus = []
    for xref in range(1, dok.xref_length()):
        if (dok.xref_get_key(xref, "Subtype")[1] == "/Image"
                and dok.xref_get_key(xref, "Filter")[1] == "/DCTDecode"):
            aus.append(xref)
    return aus


def _fotos_ohne_angaben(dok: Any) -> None:
    """Jedes JPEG ohne EXIF, XMP und Kommentar, die Bildpunkte Byte fuer
    Byte gleich, wie in Office-Dateien (G2: ein Foto ohne Text trug Name,
    Ort und Kamera unveraendert ins geschwaerzte PDF)."""
    from core.dokumente.docx_maske import angaben_entfernen
    for xref in _jpeg_bilder(dok):
        roh = dok.xref_stream_raw(xref)
        neu = angaben_entfernen(roh)
        if neu != roh:
            dok.update_stream(xref, neu, compress=False)
            dok.xref_set_key(xref, "Filter", "/DCTDecode")
            dok.xref_set_key(xref, "DecodeParms", "null")


def _angaben_uebrig(dok: Any) -> bool:
    """Was nach dem Aufraeumen nicht mehr in der Datei stehen darf, gleich
    wo: jede Anmerkung (auch ohne Seite), Ebenennamen, Fotoangaben."""
    from core.dokumente.docx_maske import angaben_entfernen
    for xref in range(1, dok.xref_length()):
        if dok.xref_get_key(xref, "Type")[1] == "/Annot":
            return True
    for nr, ocg in enumerate(sorted((dok.get_ocgs() or {}).items()), 1):
        if ocg[1].get("name") != f"Ebene {nr}":
            return True
    return any(angaben_entfernen(r) != r
               for r in (dok.xref_stream_raw(x) for x in _jpeg_bilder(dok)))


def _nachlese(neu: bytes, werte: set[str], erkannt: set[int]) -> None:
    """Das fertige PDF noch einmal lesen, wie es ein Empfaenger liest; auf
    Scanseiten auch, wie es eine Texterkennung liest."""
    pymupdf = _pymupdf()
    flags = pymupdf.TEXTFLAGS_TEXT & ~pymupdf.TEXT_MEDIABOX_CLIP
    with pymupdf.open(stream=neu, filetype="pdf") as dok:
        teile = [s.get_text(flags=flags) for s in dok]
        # Der dritte Durchgang: nur Scanseiten kosten hier Zeit.
        gelesen = fortschritt.seiten(max(1, len(erkannt)))
        for i, n in enumerate(sorted(erkannt), 1):
            seite = dok[n]      # festhalten: die Textseite verweist schwach
            teile.append(seite.get_text(textpage=ocr.textseite(seite)))
            teile.extend(_bilder_text(dok, seite))
            gelesen(i)
        gelesen(max(1, len(erkannt)))
        text = "\n\n".join(teile)
        uebrig = bool((dok.metadata or {}).get("author")
                      or (dok.metadata or {}).get("title")
                      or (dok.get_xml_metadata() or "").strip()
                      or dok.get_toc() or dok.embfile_count()
                      or any(list(s.annots() or ()) or s.get_links()
                             or list(s.widgets() or ()) for s in dok)
                      or _angaben_uebrig(dok))
    rest = _PLATZHALTER.sub(" ", text)
    # Wo, so genau es geht (seit 3.0.0-test.26): im lesbaren Text oder in den
    # Angaben der Datei (Metadaten, Lesezeichen, Links, Anmerkungen, Felder).
    if _werte_im_text(rest, werte):
        nachlese.befund("Im geschwaerzten PDF stand noch ein Wert", schluessel="pdf_nachlese",
                        ort="text")
    if uebrig:
        nachlese.befund("Im geschwaerzten PDF stand noch ein Wert", schluessel="pdf_nachlese",
                        ort="angaben")


def _bilder_text(dok: Any, seite: Any) -> list[str]:
    """Jedes Bild der Seite fuer sich gelesen, OHNE die Balken darueber.
    Die gerenderte Seite allein beweist nichts: dort deckt der Balken auch
    Bildpunkte, die noch in der Datei stehen (Gegenprobe 12.12.2026)."""
    pymupdf = _pymupdf()
    aus = []
    for eintrag in seite.get_images(full=True):
        pix = pymupdf.Pixmap(dok, eintrag[0])
        if pix.alpha or pix.colorspace is None or pix.colorspace.n not in (1, 3):
            pix = pymupdf.Pixmap(pymupdf.csRGB, pix)
        pdf, _, text, _ = ocr.bild_lesen(pix.tobytes("png"), "png")
        pdf.close()
        aus.append(text)
    return aus


def _werte_im_text(text: str, werte: set[str]) -> bool:
    """Leerraum im Wert passt auf jeden Leerraum: ein Name, der im PDF auf
    zwei Zeilen steht, ist derselbe Wert (Gegenpruefung G2)."""
    for w in werte:
        if not w.strip():
            continue
        kern = r"\s+".join(re.escape(t) for t in w.split())
        muster = (r"(?<![^\W_])" + kern + r"(?![^\W_])")
        if re.search(muster, text):
            return True
    return False


def _unsichtbares_weg(seite: Any) -> None:
    """Auf einer Scanseite: die unsichtbare Textebene ganz entfernen, das
    Bild bleibt."""
    pymupdf = _pymupdf()
    rechtecke = ocr.unsichtbare_spannen(seite)
    if not rechtecke:
        return
    for r in rechtecke:
        seite.add_redact_annot(r, fill=False, cross_out=False)
    seite.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE,
                           graphics=pymupdf.PDF_REDACT_LINE_ART_NONE,
                           text=pymupdf.PDF_REDACT_TEXT_REMOVE)


def _ausserhalb_weg(seite: Any) -> None:
    """Text ausserhalb der sichtbaren Seite entfernen, auch Zeichen, die ueber
    den Rand ragen. Niemand sieht ihn, und das Lesen schneidet ihn ab
    (`TEXT_MEDIABOX_CLIP`): die Kette bekommt ihn nie zu sehen und kann ihn
    nicht maskieren. Stehen blieb er trotzdem in der Datei (Gegenpruefung
    12.12.2026, ein Geburtsdatum am Ende einer zu langen Zeile)."""
    pymupdf = _pymupdf()
    r = seite.rect
    flags = pymupdf.TEXTFLAGS_TEXT & ~pymupdf.TEXT_MEDIABOX_CLIP
    if all(r.contains(pymupdf.Rect(c["bbox"]))
           for b in seite.get_text("rawdict", flags=flags)["blocks"]
           if b.get("type") == 0
           for z in b["lines"] for s in z["spans"] for c in s["chars"]):
        return
    g = 1e6
    for aussen in (pymupdf.Rect(-g, -g, g, r.y0), pymupdf.Rect(-g, r.y1, g, g),
                   pymupdf.Rect(-g, r.y0, r.x0, r.y1), pymupdf.Rect(r.x1, r.y0, g, r.y1)):
        seite.add_redact_annot(aussen, fill=False, cross_out=False)
    seite.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_NONE,
                           graphics=pymupdf.PDF_REDACT_LINE_ART_NONE,
                           text=pymupdf.PDF_REDACT_TEXT_REMOVE)


def schwaerzen(roh: bytes, spannen: list[tuple[int, int, str, str]],
               alle: list[str] | None = None) -> bytes:
    """Das geschwaerzte PDF. `spannen` sind (Anfang, Ende, Platzhalter,
    Wert) und beziehen sich auf den GESTRAFFTEN Lesetext, wie ihn
    `/api/lesen` liefert (`core/textform.py`). Steht an einer Stelle nicht
    der erwartete Wert, bricht es ab: dann sahe das Schwaerzen einen anderen
    Text als das Lesen, etwa eine andere Texterkennung.

    `alle`: jeder Wert des Woerterbuchs, auch einer, der im Lesetext nicht
    vorkommt. Die Nachlese sucht sie alle, nicht nur die gefundenen."""
    pymupdf = _pymupdf()
    dok = _oeffnen(roh)
    try:
        text, lage, erkannt, bilder, zeichen, richtungen = _karte(dok)
        try:
            gestrafft, quelle = straffen_mit_karte(text)
        except ValueError:
            raise Abbruch("Die Zeichen im PDF liessen sich nicht zuordnen",
                          schluessel="pdf_karte") from None
        werte: set[str] = {w for w in (alle or ()) if w.strip()}
        je_seite: dict[int, list[tuple[Any, str, bool, str]]] = {}
        for a, b, platzhalter, wert in sorted(spannen):
            if not (0 <= a < b <= len(gestrafft)) or gestrafft[a:b] != wert:
                raise Abbruch("Eine Stelle passt nicht zum Text",
                              schluessel="pdf_karte")
            werte.add(wert)
            von, bis = quelle[a], quelle[b - 1] + 1
            # Erkannter Text (Scan oder Bild): ganze Woerter, breiter Balken.
            breit = von in zeichen
            if breit:
                von, bis = _ganze_woerter(text, von, bis)
            for i, (seite, r, zeile) in enumerate(_rechtecke(lage, von, bis)):
                je_seite.setdefault(seite, []).append(
                    (r, platzhalter if i == 0 else "", breit,
                     richtungen.get((seite, zeile), "w")))
        # Vor jedem Entfernen: sonst rueckt der Rest der Zeile unter den
        # Balken (PyMuPDF ab 2.0, `pdf_zeichen.py`).
        for seite in dok:
            pdf_zeichen.seite_zerlegen(dok, seite)
        for n in sorted(erkannt):
            _unsichtbares_weg(dok[n])
        # Vor den Balken: sonst nimmt das Entfernen einen Platzhalter am Rand mit.
        for seite in dok:
            _ausserhalb_weg(seite)
        for n, balken in je_seite.items():
            seite = dok[n]
            scan = n in erkannt
            beschriftung = []
            for r, platzhalter, breit, richtung in balken:
                r = _breiter(r) if breit else _schmaler(r, richtung)
                seite.add_redact_annot(r, fill=(0, 0, 0), cross_out=False)
                if platzhalter:
                    beschriftung.append((r, platzhalter))
            seite.apply_redactions(
                images=pymupdf.PDF_REDACT_IMAGE_PIXELS,
                graphics=(pymupdf.PDF_REDACT_LINE_ART_REMOVE_IF_TOUCHED if scan
                          else pymupdf.PDF_REDACT_LINE_ART_NONE),
                text=pymupdf.PDF_REDACT_TEXT_REMOVE)
            # Erst nach dem Entfernen: sonst nimmt die Redaktion den
            # Platzhalter mit, oder er sitzt oben an der Kante (MuPDF setzt
            # den Text einer Redaktion an den oberen Rand).
            for r, platzhalter in beschriftung:
                _beschriften(seite, r, platzhalter)
        _aufraeumen(dok)
        neu: bytes = dok.tobytes(garbage=4, deflate=True, clean=True,
                                 no_new_id=True, incremental=False)
    finally:
        dok.close()
    _nachlese(neu, werte, erkannt | bilder)
    return neu
