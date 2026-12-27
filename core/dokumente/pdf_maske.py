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
Links, Formularfelder, eingebettete Dateien, JavaScript und Vorschaubilder,
dazu alles in Katalog und Seiten, was die Anzeige nicht braucht
(`_nur_anzeige`): Alternativtexte, benannte Ziele, Seitenbeschriftungen,
Daten des schreibenden Programms. Uebermaskierung ist kein Leck.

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

import math
import re
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from typing import Any, NamedTuple

from core import fortschritt
from core.dokumente import nachlese, ocr, pdf_archiv, pdf_zeichen, schwarz
from core.dokumente.bildangaben import angaben_entfernen
from core.dokumente.pdf import _pdf_abweisen, pdf_oeffnen
from core.hinweise import Abbruch
from core.textform import ohne_unsichtbare, straffen_mit_karte, wert_spannen
from core.wortsuche import Suchplan

# Gleich fuer Lesetext und Karte. Ohne MEDIABOX_CLIP fuer die Nachlese:
# Text ausserhalb der Seite sieht niemand, aber er steht in der Datei.
_PLATZHALTER = re.compile(r"\[[A-Z][A-Z0-9_]*_\d+[a-z]*\]")
_RAND = 0.12          # Anteil der Zeichenhoehe, oben und unten weg
_RAND_SCAN = 0.12     # auf Scanseiten: dazu, rundum
_SCHRIFT_MIN = 3.0    # darunter fuellt der Platzhalter den Balken ganz aus


def _pymupdf() -> Any:
    import pymupdf
    return pymupdf


def _oeffnen(roh: bytes) -> tuple[Any, bytes]:
    """Wie `_pdf_lesen`, aber nur ein unveraendertes Dokument: die Datei geht
    zurueck an den Anwender."""
    dok, daten, ganz = pdf_oeffnen(roh)
    if not ganz:
        dok.close()
        raise _pdf_abweisen()
    return dok, daten


def _richtung(d: Any) -> str:
    """`w` waagrecht, `s` senkrecht (um 90 oder 270 Grad gedreht), `x` schraeg."""
    if abs(d[0]) > 0.99:
        return "w"
    return "s" if abs(d[1]) > 0.99 else "x"


def _karte(dok: Any, roh: bytes = b""
           ) -> tuple[str, list[tuple[int, int, Any] | None],
                      set[int], set[int], set[int],
                      dict[tuple[int, int], tuple[float, float]]]:
    """Gesamttext wie beim Einlesen, je Zeichen (Seite, Zeile, Rechteck);
    dazu die Scanseiten, die Seiten mit gelesenen Bildern und die Lagen der
    erkannten Zeichen im Gesamttext."""
    teile: list[str] = []
    lage: list[tuple[int, int, Any] | None] = []
    scans: set[int] = set()
    bilder: set[int] = set()
    zeichen: set[int] = set()
    richtungen: dict[tuple[int, int], tuple[float, float]] = {}
    basis = 0
    for n, seite in enumerate(dok):
        if not ocr.verfuegbar() and ocr.ist_scanseite(seite):
            raise Abbruch("Gescannte Seiten werden ohne Texterkennung nicht "
                          "geschwaerzt", schluessel="pdf_scan_nicht",
                          seiten=str(n + 1))
    karten = ocr.seitenkarten(dok, roh or dok.tobytes(),
                              fortschritt.zaehler(len(dok), "lesen"))
    for n, seite_ in enumerate(karten):
        if seite_.art == ocr.SCAN:
            scans.add(n)
        elif seite_.art == ocr.BILDER:
            bilder.add(n)
        t, l = seite_.zeichen, seite_.lage
        richtungen.update(((n, z), w) for z, w in seite_.richtung.items())
        if t != seite_.text:
            raise Abbruch("Die Zeichen im PDF liessen sich nicht zuordnen",
                          schluessel="pdf_karte")
        if n:
            teile.append("\n\n")
            lage.extend([None, None])
            basis += 2
        zeichen.update(basis + i for i in seite_.erkannt)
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


class Balken(NamedTuple):
    """Ein Balken ueber erkanntem Text: die Rechtecke, die ihn bilden, und die
    Lage der Zeile (Ecke, Winkel in Grad, Laenge, Hoehe) fuer den Platzhalter."""
    seite: int
    rechtecke: list[Any]
    ecke: Any
    winkel: float
    laenge: float
    hoehe: float


# Ab dieser Abweichung von einer Achse (Grad) folgt der Balken den einzelnen
# Zeichen. Ein Rechteck ueber die ganze Zeile deckte sonst bei 3 Grad schon
# die Zeilen darueber und darunter mit.
_SCHRAEG_AB = 0.4
# Ab etwa 35 Grad gilt die zweite Rechnung der Schrifthoehe.
_NENNER_MINDESTENS = 0.35


def erkannte_balken(lage: list[tuple[int, int, Any] | None], von: int, bis: int,
                    richtungen: dict[tuple[int, int], tuple[float, float]]) -> list[Balken]:
    """Je Zeile ein Balken ueber die erkannten Zeichen von..bis, etwas
    groesser als die Schrift: die Lage stammt aus dem Bild, und ein Rand des
    Buchstabens darf nicht stehen bleiben. Er folgt der Schrift, auch wenn die
    Seite schief, quer oder auf dem Kopf liegt."""
    pymupdf = _pymupdf()
    zeilen: dict[tuple[int, int], list[Any]] = {}
    for x in lage[von:bis]:
        if x is not None:
            zeilen.setdefault((x[0], x[1]), []).append(pymupdf.Rect(x[2]))
    aus = []
    for (seite, zeile), zeichen in zeilen.items():
        dx, dy = richtungen.get((seite, zeile), (1.0, 0.0))
        winkel = math.degrees(math.atan2(dy, dx))
        rest = math.radians((winkel + 45) % 90 - 45)      # Abweichung von der Achse
        steil = abs(dy) > abs(dx)
        # Die Zeile im eigenen Achsenkreuz: `u` laeuft mit der Schrift, `v`
        # zeigt von ihr nach unten.
        mitten = [((r.x0 + r.x1) / 2, (r.y0 + r.y1) / 2) for r in zeichen]
        us = [x * dx + y * dy for x, y in mitten]
        vs = [y * dx - x * dy for x, y in mitten]
        breite = (max(us) - min(us)) / max(len(zeichen) - 1, 1)
        # Hoehe der Schrift aus dem umschreibenden Rechteck eines Zeichens.
        # Gegen 45 Grad sagt es ueber Breite und Hoehe einzeln nichts mehr: der
        # Nenner wird null, und der Balken deckte das ganze Bild (24.12.2026).
        # Dann aus der Summe beider, weniger die mittlere Breite.
        nenner = math.cos(2 * rest)
        if nenner > _NENNER_MINDESTENS:
            hoehe = max(((r.width if steil else r.height) * math.cos(rest)
                         - (r.height if steil else r.width) * abs(math.sin(rest))) / nenner
                        for r in zeichen)
        else:
            summe = sum(r.width + r.height for r in zeichen) / len(zeichen)
            hoehe = max(summe / (math.cos(rest) + abs(math.sin(rest))) - breite, breite)
        d = hoehe * _RAND_SCAN
        if abs(math.degrees(rest)) < _SCHRAEG_AB:
            ganz = pymupdf.Rect(zeichen[0])
            for r in zeichen[1:]:
                ganz.include_rect(r)
            rechtecke = [ganz]
        else:
            rechtecke = zeichen
        u0, v0 = min(us) - breite / 2 - d, sum(vs) / len(vs) - hoehe / 2 - d
        aus.append(Balken(
            seite, [r + (-d, -d, d, d) for r in rechtecke],
            pymupdf.Point(u0 * dx - v0 * dy, u0 * dy + v0 * dx), winkel,
            max(us) - min(us) + breite + 2 * d, hoehe + 2 * d))
    return aus


# Masse von Helvetica (`helv`) je Schriftgroesse 1: die eckige Klammer ist
# das hoechste und tiefste Zeichen eines Platzhalters, ihr linker Rand
# beginnt etwas nach dem Ursprung.
_KLAMMER_OBEN = 0.729
_KLAMMER_UNTEN = 0.212
_KLAMMER_LINKS = 0.064
_FUELLE = 0.6                # Schriftgroesse im Verhaeltnis zur Balkenhoehe


def _verdeckt(rechtecke: list[Any], beschriftet: list[Any]) -> bool:
    """Liegt der Balken zur Haelfte auf einem beschrifteten? Die Texterkennung
    liest ein Logo manchmal als zwei Zeilen uebereinander; zwei Platzhalter
    aufeinander kann niemand lesen. Schwarz sind beide."""
    ganz = _pymupdf().Rect(rechtecke[0])
    for r in rechtecke[1:]:
        ganz.include_rect(r)
    if any((ganz & r).get_area() > 0.5 * ganz.get_area() for r in beschriftet
           if ganz.intersects(r)):
        return True
    beschriftet.append(ganz)
    return False


def _beschriften(flaeche: Any, ecke: Any, breite: float, hoch: float, text: str,
                 winkel: float = 0.0, schrift: str = "helv") -> None:
    """Den Platzhalter weiss in den Balken: senkrecht genau in der Mitte,
    links so weit vom Rand wie oben und unten. Reicht die Breite nicht, wird
    die Schrift kleiner, der Abstand waechst mit, bleibt aber gleich. Ohne
    Tags bleibt der Balken leer. `winkel`: die Richtung der Schrift; der
    Platzhalter steht so gedreht wie der Text, den er ersetzt. `flaeche` ist
    ein `Shape` der Seite: einmal geschrieben statt je Platzhalter."""
    if not schwarz.tags():
        return
    pymupdf = _pymupdf()
    laenge = pymupdf.get_text_length(text, fontname="helv", fontsize=1) or 1
    hoehe = _KLAMMER_OBEN + _KLAMMER_UNTEN
    groesse = hoch * _FUELLE
    # Rand + Text + Rand <= Breite, mit Rand = (Hoehe - Tinte) / 2
    breit = (breite - hoch) / max(laenge - _KLAMMER_LINKS - hoehe, 0.1)
    groesse = min(groesse, breit)
    rand = links = max(0.0, (hoch - hoehe * groesse) / 2)
    if groesse < _SCHRIFT_MIN:
        # Kurzer Balken («DO», «19»): so gross, wie er hineingeht, und in der
        # Mitte. Frueher lief der Platzhalter ueber den Rand und lag auf dem
        # Nachbarn (Meldung 23.12.2026). Lesbar wird er beim Vergroessern.
        groesse = min(hoch * _FUELLE, 0.92 * breite / laenge)
        rand = (hoch - hoehe * groesse) / 2
        links = (breite - laenge * groesse) / 2
    flaeche.insert_text(
        ecke + (links - _KLAMMER_LINKS * groesse, rand + _KLAMMER_OBEN * groesse),
        text, fontname=schrift, fontsize=groesse, color=(1, 1, 1),
        morph=(ecke, pymupdf.Matrix(-winkel)) if winkel else None)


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
    _ebenen(dok)
    _fotos_ohne_angaben(dok)
    dok.scrub(attached_files=True, clean_pages=False, embedded_files=True,
              hidden_text=False, javascript=True, metadata=True,
              redactions=False, redact_images=0, remove_links=True,
              reset_fields=False, reset_responses=True, thumbnails=True,
              xml_metadata=True)
    _nur_anzeige(dok)


# Was ein Anzeigeprogramm vom Katalog und von einer Seite braucht. Eine
# Erlaubnisliste: ein Schluessel, an den hier niemand gedacht hat, faellt weg
# statt durch. Der Strukturbaum (`StructTreeRoot`) traegt die Alternativtexte
# der Bilder, und Word schreibt dort gern einen Namen hinein: `_struktur`
# behaelt von ihm nur die Gliederung.
_KATALOG_BLEIBT = {"Type", "Pages", "Version", "Lang", "PageLayout", "PageMode",
                   "ViewerPreferences", "OCProperties", "StructTreeRoot", "MarkInfo"}
_SEITE_BLEIBT = {"Type", "Parent", "Resources", "Contents", "MediaBox", "CropBox",
                 "BleedBox", "TrimBox", "ArtBox", "Rotate", "UserUnit", "Group",
                 "StructParents", "Tabs"}
# In jedem anderen Objekt (Formulare, Bilder, Eigenschaftslisten).
_UEBERALL_WEG = ("PieceInfo", "Metadata", "ActualText", "Alt", "E", "OPI")


# Die Gliederung eines zugaenglichen PDF (seit 3.1.0): Ueberschriften, Absaetze,
# Listen und Tabellen, damit ein Vorleseprogramm die geschwaerzte Datei so
# liest wie die alte. Erlaubt sind nur Verweise und Namen aus der Norm; Texte
# (Alternativtext, Titel, Kennungen) und eigene Formatnamen fallen weg.
_WURZEL_BLEIBT = {"Type", "K", "ParentTree", "ParentTreeNextKey"}
_ELEMENT_BLEIBT = {"Type", "S", "P", "K", "Pg", "A", "Lang"}
_STRUKTURNAMEN = frozenset(
    "Document Part Art Sect Div BlockQuote Caption TOC TOCI Index NonStruct "
    "Private P H H1 H2 H3 H4 H5 H6 L LI Lbl LBody Table TR TH TD THead TBody "
    "TFoot Span Quote Note Reference BibEntry Code Link Annot Ruby RB RT RP "
    "Warichu WT WP Figure Formula Form".split())


# Was in den Attributen (`A`) eines Elements stehen darf: Namen und Werte der
# Norm fuer Tabellen, Listen und Satz. Steht dort ein anderer Name, faellt das
# Attribut weg («/Summary /Hans_Muster», Gemini G1 23.12.2026).
_ATTRIBUTNAMEN = frozenset(
    "O Table List Layout PrintField RowSpan ColSpan Scope Row Column Both "
    "ListNumbering None Disc Circle Square Decimal UpperRoman LowerRoman "
    "UpperAlpha LowerAlpha Ordered Unordered Description Placement Block Inline "
    "Before Start End WritingMode LrTb RlTb TbRl TextAlign Center Justify "
    "SpaceBefore SpaceAfter StartIndent EndIndent TextIndent BBox Width Height "
    "Auto BlockAlign InlineAlign Middle After LineHeight Normal BaselineShift "
    "TextDecorationType Underline Overline LineThrough Role Checked".split())
_NAME = re.compile(r"/([^\s/<>\[\]()]+)")
# Ein Verweis auf Seiteninhalt im Strukturbaum darf nur das tragen. Nie ein
# Verweis auf ein ganzes Objekt (`OBJR`, `Obj`): er hielt entfernte Links in der
# Datei, samt der E-Mail-Adresse dahinter (24.12.2026, seit 3.1.0 so).
_VERWEIS = re.compile(r"/(?:Type\s*/MCR|MCID\s+\d+|(?:Pg|Stm)\s+\d+ \d+ R)")
_SPRACHKUERZEL = re.compile(r"[A-Za-z]{2,3}(-[A-Za-z0-9]{2,8})*")


def _weg(dok: Any, xref: int, name: str) -> None:
    """Einen Eintrag samt Schluessel entfernen. `xref_set_key(…, "null")` laesst
    `/Hans_Muster null` in der Datei stehen, und der Schluessel ist der Wert."""
    mupdf = _pymupdf().mupdf
    objekt = mupdf.pdf_new_indirect(mupdf.pdf_specifics(dok.this), xref, 0)
    mupdf.pdf_dict_dels(objekt, name)


def _element(dok: Any, xref: int) -> bool:
    return "S" in dok.xref_get_keys(xref)


def _verweis_kuerzen(dok: Any, xref: int) -> None:
    """Ein Verweis auf Seiteninhalt als eigenes Objekt («/K 7 0 R», Gemini N3)."""
    dok.update_object(xref, f"<<{''.join(_VERWEIS.findall(_TEXTOBJEKT.sub(' ', dok.xref_object(xref, compressed=True))))}>>")


def _kinder(dok: Any, xref: int) -> list[int]:
    """Die Kinder eines Elements (`K`) auf Verweise und Nummern kuerzen; die
    Nummern der Kinder, die selbst Elemente sind."""
    art, wert = dok.xref_get_key(xref, "K")
    if art == "xref" and dok.xref_object(int(wert.split()[0]), compressed=True).strip().startswith("["):
        wert = dok.xref_object(int(wert.split()[0]), compressed=True).strip()
    elemente, teile = [], []
    for m in re.finditer(r"<<(.*?)>>|(\d+) \d+ R|\d+", _TEXTOBJEKT.sub(" ", wert), re.S):
        if m[1] is not None:
            teil = f"<<{''.join(_VERWEIS.findall(m[1]))}>>"
        elif m[2] is None:
            teil = m[0]
        else:
            ziel, teil = int(m[2]), m[0]
            if not 0 < ziel < dok.xref_length():
                continue
            if _element(dok, ziel):
                elemente.append(ziel)
            elif dok.xref_get_keys(ziel):
                _verweis_kuerzen(dok, ziel)
            elif not dok.xref_object(ziel, compressed=True).strip().isdigit():
                continue
        if teil != "<<>>":
            teile.append(teil)
    if art != "null":
        dok.xref_set_key(xref, "K", f"[{' '.join(teile)}]")
    return elemente


# Was in den Einstellungen eines Dokuments stehen darf, Schluessel und Wert.
# Eine Liste des Erlaubten: jede Aufzaehlung von Verbotenem liess etwas durch
# (`/Intent /Hans`, `/Custom /Bern`, Gemini N3 23.12.2026).
_JA_NEIN = r"true|false"
_VORLIEBEN = {
    **dict.fromkeys(("HideToolbar", "HideMenubar", "HideWindowUI", "FitWindow", "CenterWindow",
                     "DisplayDocTitle", "PickTrayByPDFSize"), _JA_NEIN),
    "NonFullScreenPageMode": "/UseNone|/UseOutlines|/UseThumbs|/UseOC", "Direction": "/L2R|/R2L",
    "PrintScaling": "/None|/AppDefault", "Duplex": "/Simplex|/DuplexFlipShortEdge|/DuplexFlipLongEdge",
    "NumCopies": r"\d+"}
_KATALOGWERTE = {
    "PageLayout": "/SinglePage|/OneColumn|/TwoColumnLeft|/TwoColumnRight|/TwoPageLeft|/TwoPageRight",
    "PageMode": "/UseNone|/UseOutlines|/UseThumbs|/FullScreen|/UseOC|/UseAttachments",
    "Version": r"/\d\.\d"}
_ZWECK = r"/View|/Design|/All|\[(?:\s*/(?:View|Design|All))*\s*\]"
_EBENENWERTE = {"BaseState": "/ON|/OFF|/Unchanged", "ListMode": "/AllPages|/VisiblePages",
                "Intent": _ZWECK, "RBGroups": r"[\[\]\s\dR]+"}


def _erlaubt(dok: Any, xref: int, pfad: str, werte: dict[str, str]) -> str:
    """Von einem Woerterbuch, was `werte` kennt, als neuer PDF-Text."""
    aus = []
    for name, muster in werte.items():
        art, wert = dok.xref_get_key(xref, pfad + name)
        if art != "null" and re.fullmatch(muster, wert.strip()):
            aus.append(f"/{name} {wert}")
    return "".join(aus)


def _ebenen(dok: Any) -> None:
    """Ebenen behalten ihre Wirkung (an, aus, umschaltbar), aber keinen Namen,
    keine Gruppentitel und keine Angaben zum Programm."""
    ebenen = sorted(dok.get_ocgs() or {})
    for n, xref in enumerate(ebenen, 1):
        dok.update_object(xref, f"<</Type/OCG/Name{_pdf_text(f'Ebene {n}')}"
                                f"{_erlaubt(dok, xref, '', {'Intent': _ZWECK})}>>")
    katalog = dok.pdf_catalog()
    art, wert = dok.xref_get_key(katalog, "OCProperties")
    if art == "null":
        return
    ort, pfad = (int(wert.split()[0]), "") if art == "xref" else (katalog, "OCProperties/")
    art, wert = dok.xref_get_key(ort, f"{pfad}D")
    ort, pfad = (int(wert.split()[0]), "") if art == "xref" else (ort, f"{pfad}D/")
    alle = " ".join(f"{x} 0 R" for x in ebenen)
    vorgabe = _erlaubt(dok, ort, pfad, _EBENENWERTE)
    for name in ("ON", "OFF", "Locked"):
        art, wert = dok.xref_get_key(ort, pfad + name)
        if art == "xref":
            wert = dok.xref_object(int(wert.split()[0]), compressed=True)
        nummern = [int(x) for x in re.findall(r"(\d+) \d+ R", wert)] if art != "null" else []
        if nummern:
            vorgabe += f"/{name}[{' '.join(f'{x} 0 R' for x in nummern if x in ebenen)}]"
    dok.xref_set_key(katalog, "OCProperties", f"<</OCGs[{alle}]/D<<{vorgabe}/Order[{alle}]>>>>")


def _struktur(dok: Any) -> None:
    """Den Strukturbaum auf die Gliederung kuerzen, oder ganz entfernen, wenn
    er nicht der Form entspricht."""
    katalog = dok.pdf_catalog()
    art, wert = dok.xref_get_key(katalog, "StructTreeRoot")
    if art != "xref":
        for name in ("StructTreeRoot", "MarkInfo"):
            _weg(dok, katalog, name)
        return
    wurzel = int(wert.split()[0])
    rollen: dict[str, str] = {}
    art, wert = dok.xref_get_key(wurzel, "RoleMap")
    if art != "null":
        text = dok.xref_object(int(wert.split()[0]), compressed=True) if art == "xref" else wert
        rollen = dict(re.findall(r"/([^\s/<>\[\]()]+)\s*/([^\s/<>\[\]()]+)", text))
    # Namen im Text sind maskiert («Heading#201»), `xref_get_key` nennt sie offen.
    rollen = {re.sub(r"#([0-9A-Fa-f]{2})", lambda m: chr(int(m[1], 16)), a): b
              for a, b in rollen.items()}
    for name in dok.xref_get_keys(wurzel):
        if name not in _WURZEL_BLEIBT:
            _weg(dok, wurzel, name)
    dok.xref_set_key(katalog, "MarkInfo", "<</Marked true>>")
    # Alles, was der Baum nennt, dazu was wie ein Element aussieht: eines ohne
    # `P` fiel sonst durch (Gemini N3).
    offen = [x for x in range(1, dok.xref_length()) if x != wurzel and _element(dok, x)
             and (dok.xref_get_key(x, "P")[0] == "xref"
                  or dok.xref_get_key(x, "Type")[1] == "/StructElem")]
    offen += _kinder(dok, wurzel)
    fertig = {wurzel}
    while offen:
        xref = offen.pop()
        if xref in fertig:
            continue
        fertig.add(xref)
        namen = set(dok.xref_get_keys(xref))
        for name in namen - _ELEMENT_BLEIBT:
            _weg(dok, xref, name)
        rolle = dok.xref_get_key(xref, "S")[1].lstrip("/")
        for _ in range(8):      # eigene Namen verweisen auch aufeinander
            if rolle in _STRUKTURNAMEN:
                break
            rolle = rollen.get(rolle, "NonStruct")
        dok.xref_set_key(xref, "S", f"/{rolle if rolle in _STRUKTURNAMEN else 'NonStruct'}")
        for name in namen & {"A", "Lang"}:
            art, wert = dok.xref_get_key(xref, name)
            if name == "A" and (art == "xref" or _TEXTOBJEKT.search(wert) or " R" in wert
                                or not set(_NAME.findall(wert)) <= _ATTRIBUTNAMEN):
                _weg(dok, xref, name)
            if name == "Lang" and not _SPRACHKUERZEL.fullmatch(wert):
                _weg(dok, xref, name)
        dok.xref_set_key(xref, "Type", "/StructElem")
        offen += _kinder(dok, xref)


def _nur_anzeige(dok: Any) -> None:
    """Katalog und Seiten auf das kuerzen, was die Anzeige braucht. Was danach
    niemand mehr nennt, entfernt `garbage=4` beim Speichern."""
    _struktur(dok)
    katalog = dok.pdf_catalog()
    if not _SPRACHKUERZEL.fullmatch(dok.xref_get_key(katalog, "Lang")[1]):
        _weg(dok, katalog, "Lang")
    art, wert = dok.xref_get_key(katalog, "ViewerPreferences")
    if art != "null":
        ort, pfad = (int(wert.split()[0]), "") if art == "xref" else (katalog, "ViewerPreferences/")
        dok.xref_set_key(katalog, "ViewerPreferences", f"<<{_erlaubt(dok, ort, pfad, _VORLIEBEN)}>>")
    for name, muster in _KATALOGWERTE.items():
        if not re.fullmatch(muster, dok.xref_get_key(katalog, name)[1]):
            _weg(dok, katalog, name)
    ziele = [(katalog, _KATALOG_BLEIBT)]
    ziele += [(seite.xref, _SEITE_BLEIBT) for seite in dok]
    for xref, bleibt in ziele:
        for name in dok.xref_get_keys(xref):
            if name not in bleibt:
                _weg(dok, xref, name)
    for xref in range(1, dok.xref_length()):
        namen = set(dok.xref_get_keys(xref))
        # Eine Anmerkung (Link, Feld, Notiz) hat als einzige ein `Rect`. Leeren,
        # nicht nur aushaengen: wer sie noch nennt, findet nichts mehr.
        if "Rect" in namen and not dok.xref_is_stream(xref):
            dok.update_object(xref, "<<>>")
            continue
        for name in namen & set(_UEBERALL_WEG):
            _weg(dok, xref, name)


# Ein Textobjekt in der Schreibweise von `xref_object`: `(...)` oder `<...>`.
_TEXTOBJEKT = re.compile(r"\((?:[^()\\]|\\.)*\)|(?<!<)<[0-9A-Fa-f\s]+>(?!>)", re.S)
_FLUCHT = re.compile(rb"\\([0-7]{1,3}|.)", re.S)
_FLUCHTZEICHEN = {b"n": b"\n", b"r": b"\r", b"t": b"\t", b"b": b"\b", b"f": b"\f"}


def _textobjekte(objekt: str) -> list[str]:
    """Jeder Text in einem PDF-Objekt, entschluesselt."""
    aus = []
    for m in _TEXTOBJEKT.finditer(objekt):
        s = m.group(0)
        if s[0] == "<":
            ziffern = "".join(s[1:-1].split())
            roh = bytes.fromhex(ziffern + "0" * (len(ziffern) % 2))
        else:
            roh = _FLUCHT.sub(
                lambda f: (bytes([int(f[1], 8) & 255]) if f[1][:1].isdigit()
                           else _FLUCHTZEICHEN.get(f[1], f[1])),
                s[1:-1].encode("latin-1", "replace"))
        if roh.startswith((b"\xfe\xff", b"\xff\xfe")):
            aus.append(roh.decode("utf-16", "replace"))
        elif roh.startswith(b"\xef\xbb\xbf"):
            aus.append(roh[3:].decode("utf-8", "replace"))
        elif min(roh, default=32) >= 9:
            # Farbtabellen und Kennungen sind Bytes, kein Text.
            aus.append(roh.decode("latin-1"))
    return aus


# Namen von Schriften nennt eine PDF-Datei immer; «Helvetica» ist dort kein Wert.
_SCHRIFTNAME = re.compile(r"/(?:BaseFont|FontName|FontFamily)\s*/[^\s/<>\[\]()]+")


# Kurze Namen der Norm, die wie ein Vorname oder Ort geschrieben sind.
_KURZNAMEN = frozenset(
    "Type Page Font Form Kids Size Root Info Prev Next Last Rect Name Names Nums Lang "
    "Link Mask Crop Desc Diff Dest Dests Head Tail Text Line View Sign Sound Movie "
    "Sort Flag Tabs Tab Bold Metrics Rows Row Col Cap Dash Red Sub Sup Asc Leading "
    "Fit Obj Stm Ref Off Alt Act Any All Cmd Doc Pat Sep Sig Src Tag Title Url Var "
    "Dur Ext Ind Pop Key Opt Order Out Dot Rev Luminosity Alpha Saturation Hue Color "
    "Tx Ch Btn Fdf Pages Count Index Width Gray Sect Rate Mix Des Esc Ver Tref".split())


def _namen(objekt: str) -> str:
    """Die Namen (`/Hans_Muster`) eines PDF-Objekts als lesbarer Text. Kurze
    zaehlen nur in der Form eines Namens («Hans», nicht «S» oder «ON»), und nur,
    wenn die PDF-Norm sie nicht selbst kennt."""
    aus = []
    for name in _NAME.findall(_SCHRIFTNAME.sub(" ", _TEXTOBJEKT.sub(" ", objekt))):
        offen = re.sub(rb"#([0-9A-Fa-f]{2})", lambda m: bytes([int(m[1], 16)]),
                       name.encode("latin-1", "replace")).decode("utf-8", "replace")
        if (offen not in _STRUKTURNAMEN and offen not in _ATTRIBUTNAMEN and offen not in _KURZNAMEN
                and (len(offen) > 4 or re.fullmatch(r"[^\W\d_][^\W\d_A-Z]{2,3}", offen))):
            aus.append(re.sub(r"[_.+-]+", " ", offen))
    return "\n".join(aus)


def _werte_in_objekten(dok: Any, werte: set[str]) -> bool:
    """Steht ein Wert in einem Textobjekt oder Namen ausserhalb der
    Seiteninhalte, gleich in welchem? Unabhaengig davon, was `_nur_anzeige`
    kennt."""
    alle, lang = Suchplan(werte), Suchplan(w for w in werte if len(w) > 2)
    for x in range(1, dok.xref_length()):
        objekt = dok.xref_object(x)
        if (_werte_im_text("\n".join(_textobjekte(objekt)), alle)
                or _werte_im_text(_namen(objekt), lang)):
            return True
    return False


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
    for xref in range(1, dok.xref_length()):
        if dok.xref_get_key(xref, "Type")[1] == "/Annot":
            return True
    for nr, ocg in enumerate(sorted((dok.get_ocgs() or {}).items()), 1):
        if ocg[1].get("name") != f"Ebene {nr}":
            return True
    return any(angaben_entfernen(r) != r
               for r in (dok.xref_stream_raw(x) for x in _jpeg_bilder(dok)))


def _nachlese(neu: bytes, werte: set[str], scans: set[int], bilder: set[int]) -> None:
    """Das fertige PDF noch einmal lesen, wie es ein Empfaenger liest; auf
    Scanseiten auch, wie es eine Texterkennung liest."""
    pymupdf = _pymupdf()
    flags = pymupdf.TEXTFLAGS_TEXT & ~pymupdf.TEXT_MEDIABOX_CLIP
    with pymupdf.open(stream=neu, filetype="pdf") as dok:
        teile = [s.get_text(flags=flags) for s in dok]
        erkannt: list[str] = []
        # Der dritte Durchgang: nur Seiten mit Scan oder Bild kosten hier Zeit.
        schwer = sorted(scans | bilder)
        # Jedes Bild einmal, auch wenn es auf jeder Seite steht (Meldung
        # 23.12.2026: 57 Sekunden fuer zwei Seiten, eine Zierlinie wurde
        # achtmal gelesen). Eine Scanseite liest ihr Seitenbild selbst.
        selbst = {x for n in scans for x in _seitenbild(dok[n])}
        laenge = {e[0]: max(e[2], e[3]) for n in schwer
                  for e in dok[n].get_images(full=True) if e[0] not in selbst}
        # Das laengste zuerst: es soll nicht am Ende allein laufen.
        einzeln = sorted(laenge, key=lambda x: (-laenge[x], x))
        gelesen = fortschritt.seiten(max(1, len(schwer) + len(einzeln)), "kontrolle",
                                     zaehlbar=len(schwer) == len(dok) and not einzeln)
        fertig = 0

        def weiter() -> None:
            nonlocal fertig
            fertig += 1
            gelesen(fertig)
        # Wenige Bilder lesen eigene Prozesse schon, waehrend hier die Seiten
        # drankommen. Viele kaemen sich mit den Seiten in die Quere.
        with ThreadPoolExecutor(1) as nebenher:
            if len(schwer) + len(einzeln) <= ocr.ZUGLEICH:
                nebenher.submit(ocr.vorlesen, [(_als_png(dok, x), "png") for x in einzeln])
            for texte in ocr.verteilt(neu, schwer, "nachlese",
                                      lambda n: nachgelesen(dok, n, n in scans), weiter,
                                      scans).values():
                erkannt.extend(texte)
        erkannt.extend(_bilder_text(dok, einzeln, weiter))
        gelesen(max(1, len(schwer) + len(einzeln)))
        uebrig = bool((dok.metadata or {}).get("author")
                      or (dok.metadata or {}).get("title")
                      or not pdf_archiv.nur_vermerk(dok.get_xml_metadata() or "")
                      or dok.get_toc() or dok.embfile_count()
                      or any(list(s.annots() or ()) or s.get_links()
                             or list(s.widgets() or ()) for s in dok)
                      or _angaben_uebrig(dok)
                      or _werte_in_objekten(dok, werte))
    # Getrennte Woerter zuerst ganz, wie beim Lesen: in «Ein-/kaufen» steht der
    # Wert «Ein» nicht. Ein einzelnes Zeichen («9 Uhr») zaehlt nur im Text der
    # Datei; in Bildern liest die Texterkennung ueberall einzelne Zeichen.
    rest, bildrest = (ocr.trennungen(_PLATZHALTER.sub(" ", "\n\n".join(x)))[0]
                      for x in (teile, erkannt))
    lang = Suchplan(w for w in werte if sum(z.isalnum() for z in w) > 1)
    # Wo, so genau es geht: im lesbaren Text oder in den
    # Angaben der Datei (Metadaten, Lesezeichen, Links, Anmerkungen, Felder).
    if _werte_im_text(rest, Suchplan(werte)) or _werte_im_text(bildrest, lang):
        nachlese.befund("Im geschwaerzten PDF stand noch ein Wert", schluessel="pdf_nachlese",
                        ort="text")
    if uebrig:
        nachlese.befund("Im geschwaerzten PDF stand noch ein Wert", schluessel="pdf_nachlese",
                        ort="angaben")


def nachgelesen(dok: Any, n: int, scan: bool) -> list[str]:
    """Was eine Texterkennung auf der fertigen Seite liest: auf einer
    Scanseite die ganze Seite und das Seitenbild fuer sich, auf einer
    Textseite die Bilder, wie sie dort liegen (ihr Text steht als Text in der
    Datei). Alle anderen Bilder liest `_nachlese` fuer sich, jedes einmal."""
    seite = dok[n]      # festhalten: die Textseite verweist schwach
    text = (seite.get_text(textpage=ocr.textseite(seite)) if scan
            else ocr.seitentext(seite)[0])
    return [text, *(_bilder_text(dok, _seitenbild(seite)) if scan else ())]


def _seitenbild(seite: Any) -> list[int]:
    """Das groesste Bild einer Scanseite, oder keines."""
    gross = max(seite.get_images(full=True), key=lambda e: e[2] * e[3], default=None)
    return [gross[0]] if gross else []


# So viele Bilder liegen hoechstens zugleich ausgepackt im Speicher.
_BILDER_ZUGLEICH = 8


def _als_png(dok: Any, x: int) -> bytes:
    pymupdf = _pymupdf()
    pix = pymupdf.Pixmap(dok, x)
    if pix.alpha or pix.colorspace is None or pix.colorspace.n not in (1, 3):
        pix = pymupdf.Pixmap(pymupdf.csRGB, pix)
    png: bytes = pix.tobytes("png")
    return png


def _bilder_text(dok: Any, nummern: list[int],
                 fertig: Callable[[], None] = lambda: None) -> list[str]:
    """Jedes Bild fuer sich gelesen, OHNE die Balken darueber.
    Die gerenderte Seite allein beweist nichts: dort deckt der Balken auch
    Bildpunkte, die noch in der Datei stehen (Gegenprobe 12.12.2026)."""
    aus = []
    for i in range(0, len(nummern), _BILDER_ZUGLEICH):
        stapel = [(_als_png(dok, x), "png") for x in nummern[i:i + _BILDER_ZUGLEICH]]
        ocr.vorlesen(stapel)
        for daten, art in stapel:
            aus.append(ocr.bildkarte(daten, art).text)
            fertig()
    return aus


def _werte_im_text(text: str, werte: Suchplan) -> bool:
    """Leerraum im Wert passt auf jeden Leerraum: ein Name, der im PDF auf
    zwei Zeilen steht, ist derselbe Wert (Gegenpruefung G2)."""
    return werte.kommt_vor(ohne_unsichtbare(text))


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
    if all(r.x0 <= x0 <= r.x1 and r.x0 <= x1 <= r.x1
           and r.y0 <= y0 <= r.y1 and r.y0 <= y1 <= r.y1
           for b in seite.get_text("rawdict", flags=flags)["blocks"]
           if b.get("type") == 0
           for z in b["lines"] for s in z["spans"] for c in s["chars"]
           for x0, y0, x1, y1 in (c["bbox"],)):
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
    return _schwaerzen(roh, spannen, alle)


def maskieren(roh: bytes, wb: dict[str, str]) -> bytes:
    """Lesen, jeden Wert suchen und schwaerzen in einem Zug (seit 3.1.0): eine
    gescannte Seite geht dafuer einmal durch die Texterkennung statt zweimal."""
    return _schwaerzen(roh, None, list(wb.values()), wb)


def _schwaerzen(roh: bytes, spannen: list[tuple[int, int, str, str]] | None,
                alle: list[str] | None, wb: dict[str, str] | None = None) -> bytes:
    pymupdf = _pymupdf()
    dok, daten = _oeffnen(roh)
    try:
        archiv = pdf_archiv.erkennen(dok)
        text, lage, erkannt, bilder, zeichen, richtungen = _karte(dok, daten)
        try:
            gefuegt, stellen = ocr.trennungen(text)
            gestrafft, quelle = straffen_mit_karte(gefuegt)
            quelle = [stellen[i] for i in quelle]
        except ValueError:
            raise Abbruch("Die Zeichen im PDF liessen sich nicht zuordnen",
                          schluessel="pdf_karte") from None
        if spannen is None:
            # Leerraum passt auf Leerraum: ein Name auf zwei Zeilen ist
            # derselbe Wert (Gegenpruefung G2).
            spannen = [(a, b, ph, gestrafft[a:b]) for a, b, ph
                       in wert_spannen(gestrafft, wb or {}, leerraum=True)]
        # Die Nachlese sucht jeden Wert, nicht nur die gefundenen.
        werte: set[str] = {w for w in (alle or ()) if w.strip()}
        # Je Seite: Rechtecke, dazu Platzhalter und Lage fuer die Schrift.
        je_seite: dict[int, list[tuple[list[Any], str, Any, float, float, float]]] = {}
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
                for i, b_ in enumerate(erkannte_balken(lage, von, bis, richtungen)):
                    je_seite.setdefault(b_.seite, []).append(
                        (b_.rechtecke, platzhalter if i == 0 else "", b_.ecke,
                         b_.laenge, b_.hoehe, b_.winkel))
                continue
            for i, (seite, r, zeile) in enumerate(_rechtecke(lage, von, bis)):
                r = _schmaler(r, _richtung(richtungen.get((seite, zeile), (1, 0))))
                je_seite.setdefault(seite, []).append(
                    ([r], platzhalter if i == 0 else "", r.tl, r.width, r.height, 0.0))
        # Vor jedem Entfernen: sonst rueckt der Rest der Zeile unter den
        # Balken (PyMuPDF ab 2.0, `pdf_zeichen.py`).
        fertig = fortschritt.seiten(len(dok), "vorbereiten")
        for n, seite in enumerate(dok, 1):
            pdf_zeichen.seite_zerlegen(dok, seite)
            fertig(n)
        for n in sorted(erkannt):
            _unsichtbares_weg(dok[n])
        # Vor den Balken: sonst nimmt das Entfernen einen Platzhalter am Rand mit.
        for seite in dok:
            _ausserhalb_weg(seite)
        fertig = fortschritt.seiten(len(dok), "schwaerzen")
        for n, balken in sorted(je_seite.items()):
            fertig(n)
            seite = dok[n]
            scan = n in erkannt
            # Die Lage erkannter Zeichen gilt fuer die Seite ohne Drehvermerk.
            vermerk = seite.rotation if scan or n in bilder else 0
            if vermerk:
                seite.set_rotation(0)
            for rechtecke, *_ in balken:
                for r in rechtecke:
                    seite.add_redact_annot(r, fill=(0, 0, 0), cross_out=False)
            seite.apply_redactions(
                images=pymupdf.PDF_REDACT_IMAGE_PIXELS,
                graphics=(pymupdf.PDF_REDACT_LINE_ART_REMOVE_IF_TOUCHED if scan
                          else pymupdf.PDF_REDACT_LINE_ART_NONE),
                text=pymupdf.PDF_REDACT_TEXT_REMOVE)
            # Erst nach dem Entfernen: sonst nimmt die Redaktion den
            # Platzhalter mit, oder er sitzt oben an der Kante (MuPDF setzt
            # den Text einer Redaktion an den oberen Rand).
            schrift = pdf_archiv.schrift(seite) if archiv and schwarz.tags() else "helv"
            flaeche = seite.new_shape()
            # Der groesste Balken bekommt seinen Platzhalter zuerst zugesagt,
            # geschrieben wird in der Folge des Textes: sonst steht beim
            # Herauskopieren der Nachname vor dem Vornamen.
            beschriftet: list[Any] = []
            zugesagt = {id(b) for b in sorted(balken, key=lambda b: -b[3] * b[4])
                        if b[1] and not _verdeckt(b[0], beschriftet)}
            for eintrag in balken:
                _, platzhalter, ecke, breite, hoch, winkel = eintrag
                if id(eintrag) in zugesagt:
                    _beschriften(flaeche, ecke, breite, hoch, platzhalter, winkel, schrift)
            flaeche.commit()
            if vermerk:
                seite.set_rotation(vermerk)
        fertig(len(dok))
        _aufraeumen(dok)
        if archiv:
            pdf_archiv.wiederherstellen(dok, archiv)
        neu: bytes = dok.tobytes(garbage=4, deflate=True, clean=True,
                                 no_new_id=True, incremental=False)
    finally:
        dok.close()
    _nachlese(neu, werte, erkannt, bilder)
    return neu
