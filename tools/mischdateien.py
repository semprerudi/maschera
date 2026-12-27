"""Grosse und kleine Probedateien mit Text, Bildern und Tabellen (seit 3.5.0).

Erfunden und jedes Mal Byte fuer Byte gleich: nur so sind zwei Messungen
vergleichbar. Dieselben Baumeister liefern die kleine Fassung fuer
`tests/test_mischdateien.py` und die grosse fuer `tools/mess_dateien.py`.
Gebaut ohne Office-Bibliotheken, Bilder und PDF macht PyMuPDF.

Jede Datei sagt selbst, was an ihr zu pruefen ist: `geheim` darf nirgends mehr
stehen, `schwarz` muss gedeckt sein, `fotos` muessen aussehen wie vorher.
"""
from __future__ import annotations

import io
import random
import zipfile
from dataclasses import dataclass, field
from xml.sax.saxutils import escape

import numpy as np
import pymupdf

FRAUEN = ("Andrea", "Ursina", "Chantal", "Ladina", "Regula", "Silvia", "Nicole", "Martina", "Corinne", "Flavia")
MAENNER = ("Reto", "Beat", "Urs", "Daniel", "Gian", "Matteo", "Lukas", "Pascal", "Renato", "Thomas")
NACHNAMEN = ("Brülhart", "Zumsteg", "Aebischer", "Nussbaumer", "Wyttenbach", "Kälin", "Inderbitzin", "Perrenoud",
             "Lanfranchi", "Jaquier", "Schwarzenbach", "Oberholzer", "Zgraggen", "Bürgisser", "Hürlimann", "Tschudin",
             "Camenzind", "Wüthrich", "Gasparini", "Rochat", "Schnyder", "Bösiger", "Imhoof", "Niederberger",
             "Feuz", "Odermatt", "Pellegrini", "Stucki", "Volken", "Zurbriggen")
ORTE = ("Aarau", "Thun", "Chur", "Olten", "Biel", "Zug", "Lugano", "Sion", "Uster", "Wil")
# Steht auf jeder Seite und muss dort bleiben: Uebermaskierung faellt so auf.
NEUTRAL = "Die Sitzung dauerte länger als geplant."
FUELLTEXT = ("Der Antrag wurde geprüft und mit Auflagen genehmigt.",
             "Die Kosten sind im Vergleich zum Vorjahr leicht gestiegen.",
             "Für die nächste Etappe braucht es eine neue Offerte.",
             "Der Bericht liegt allen Beteiligten vor.",
             "Offene Fragen werden in der nächsten Besprechung geklärt.",
             "Das Gebäude ist in gutem Zustand, nur das Dach muss erneuert werden.",
             "Eine Einigung kam nach kurzer Diskussion zustande.",
             "Die Frist wurde um zwei Wochen verlängert.")


@dataclass
class Datei:
    name: str
    daten: bytes
    geheim: set[str]
    seiten: int
    schwarz: list[tuple[int, tuple[float, ...]]] = field(default_factory=list)
    fotos: list[tuple[int, tuple[float, ...]]] = field(default_factory=list)


@dataclass(frozen=True)
class Person:
    anrede: str
    vor: str
    nach: str
    ort: str
    mail: str
    tel: str
    ahv: str

    @property
    def geheim(self) -> set[str]:
        return {self.vor, self.nach, self.mail, self.tel, self.ahv}


def _ahv(nr: int) -> str:
    z = f"756{nr:09d}"
    p = (10 - sum(int(c) * (3 if i % 2 else 1) for i, c in enumerate(z)) % 10) % 10
    return f"{z[:3]}.{z[3:7]}.{z[7:11]}.{z[11:]}{p}"


def person(i: int) -> Person:
    frau = i % 2 == 0
    vor = (FRAUEN if frau else MAENNER)[(i // 2) % 10]
    nach = NACHNAMEN[(i * 7 + i // 30) % len(NACHNAMEN)]
    schlicht = nach.lower().translate(str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue"}))
    return Person("Frau" if frau else "Herr", vor, nach, ORTE[(i * 3) % 10],
                  f"{vor.lower()}.{schlicht}{i}@example.ch",
                  f"031 {300 + i % 600} {(i * 13) % 90 + 10} {(i * 29) % 90 + 10}",
                  _ahv(100_000_000 + i * 7919))


def absaetze(i: int, zahl: int) -> tuple[list[str], set[str]]:
    """`zahl` Absaetze des Abschnitts `i` und die Werte, die darin verschwinden muessen."""
    aus, geheim = [], set()
    for k in range(zahl):
        a, b = person(i * 11 + k * 2), person(i * 11 + k * 2 + 1)
        f = [FUELLTEXT[(i + k + n) % len(FUELLTEXT)] for n in range(3)]
        satz = (f"{a.anrede} {a.vor} {a.nach} aus {a.ort} hat angerufen. {f[0]} "
                f"Die Antwort ging an {a.mail}. {f[1]}",
                f"{f[0]} {b.anrede} {b.nach} ist unter {b.tel} erreichbar. {f[1]} {f[2]}",
                f"Die AHV-Nummer von {a.anrede} {a.vor} {a.nach} lautet {a.ahv}. {f[2]}")[k % 3]
        geheim |= ({a.vor, a.nach, a.mail}, {b.nach, b.tel}, {a.vor, a.nach, a.ahv})[k % 3]
        aus.append(satz)
    return [NEUTRAL, *aus], geheim


def zeilen(i: int, zahl: int) -> tuple[list[tuple[str, ...]], set[str]]:
    leute = [person(i * 17 + k) for k in range(zahl)]
    return ([("Vorname", "Nachname", "AHV-Nummer", "Telefon"), *((p.vor, p.nach, p.ahv, p.tel) for p in leute)],
            set().union(*({p.vor, p.nach, p.ahv, p.tel} for p in leute)))


def foto(i: int, breite: int = 900, hoehe: int = 600, korn: float = 1.5) -> bytes:
    """Ein JPEG mit Farbverlaeufen und Koernung wie ein Foto, ohne Schrift."""
    z = np.random.default_rng(i)
    y, x = np.mgrid[0:hoehe, 0:breite].astype(np.float32)
    bild = np.zeros((hoehe, breite, 3), np.float32)
    for _ in range(6):
        cx, cy, r = z.uniform(0, breite), z.uniform(0, hoehe), z.uniform(0.2, 0.6) * breite
        bild += np.exp(-((x - cx) ** 2 + (y - cy) ** 2) / (2 * r * r))[..., None] * z.uniform(20, 90, 3)
    for _ in range(12):     # Kanten, an denen die Texterkennung sich versucht
        cx, cy, r = z.uniform(0, breite), z.uniform(0, hoehe), z.uniform(8, 60)
        bild[(x - cx) ** 2 + ((y - cy) * z.uniform(0.6, 2)) ** 2 < r * r] += z.uniform(-60, 60, 3)
    bild += z.normal(0, korn, bild.shape)
    roh = np.clip(bild, 0, 255).astype(np.uint8).tobytes()
    return pymupdf.Pixmap(pymupdf.csRGB, breite, hoehe, roh, False).tobytes("jpg", jpg_quality=80)


# ---------------------------------------------------------------------------
# PDF
# ---------------------------------------------------------------------------

def _pdf_seite(doc: pymupdf.Document, i: int, art: str) -> tuple[set[str], list[str], pymupdf.Rect | None]:
    s = doc.new_page(width=595, height=842)
    text, geheim = absaetze(i, 7 if art == "text" else 4)
    s.insert_text((60, 60), f"Abschnitt {i + 1}", fontsize=15)
    # Passt der Text nicht, zeichnet PyMuPDF wortlos nichts.
    if s.insert_textbox((60, 80, 535, 800 if art == "text" else 430), "\n\n".join(text), fontsize=10.5) < 0:
        raise ValueError(f"Seite {i + 1}: der Text passt nicht")
    namen = [n for n in NACHNAMEN if n in geheim]
    rahmen = None
    if art == "foto":
        rahmen = pymupdf.Rect(60, 460, 420, 700)
        s.insert_image(rahmen, stream=foto(i))
    elif art == "tabelle":
        t, g = zeilen(i, 12)
        geheim |= g
        for r in range(len(t) + 1):
            s.draw_line((60, 440 + r * 22), (535, 440 + r * 22), width=0.6)
        for x in (60, 170, 290, 420, 535):
            s.draw_line((x, 440), (x, 440 + len(t) * 22), width=0.6)
        for r, zeile in enumerate(t):
            for x, wert in zip((60, 170, 290, 420), zeile, strict=True):
                s.insert_text((x + 5, 455 + r * 22), wert, fontsize=10)
    return geheim, namen, rahmen


def _abgelichtet(i: int) -> tuple[bytes, set[str], list[pymupdf.Rect]]:
    """Eine Textseite als Scan: ein Bild ohne Text, und wo darin die Namen stehen."""
    with pymupdf.open() as d:
        geheim, namen, _ = _pdf_seite(d, i, "text")
        orte = [r for n in namen for r in d[0].search_for(n)]
        return d[0].get_pixmap(dpi=200).tobytes("jpg", jpg_quality=85), geheim, orte


def _schild(p: Person) -> tuple[bytes, pymupdf.Rect]:
    """Ein Bild mit einem Namen darin, 300 auf 90 Punkt."""
    with pymupdf.open() as d:
        s = d.new_page(width=300, height=90)
        s.draw_rect(s.rect, color=(0.2, 0.3, 0.5), fill=(0.93, 0.95, 0.98), width=2)
        s.insert_text((20, 38), f"{p.anrede} {p.vor} {p.nach}", fontsize=17)
        s.insert_text((20, 66), "Leitung Projekt Neubau", fontsize=12)
        return s.get_pixmap(dpi=200).tobytes("png"), s.search_for(p.nach)[0]


def _bildnamen(doc: pymupdf.Document) -> None:
    """Bilder fortlaufend benennen: PyMuPDF gibt ihnen ab 2.3 zufaellige Namen, und jede Datei waere eine andere."""
    for s in doc:
        art, wo = doc.xref_get_key(s.xref, "Resources")
        halter = int(wo.split()[0]) if art == "xref" else s.xref
        for nr, bild in enumerate(s.get_images()):
            alt, neu = bild[7], f"Bild{nr}"
            doc.update_object(halter, doc.xref_object(halter).replace(alt, neu))
            for x in s.get_contents():
                doc.update_stream(x, doc.xref_stream(x).replace(alt.encode(), neu.encode()))


def pdf(seiten: int, name: str = "mischung.pdf") -> Datei:
    """Reihum Text, Foto, Tabelle, Schild; jede achte Seite ist gescannt."""
    aus = Datei(name, b"", set(), seiten)
    with pymupdf.open() as doc:
        for i in range(seiten):
            if i % 8 == 4:
                bild, geheim, orte = _abgelichtet(i)
                s = doc.new_page(width=595, height=842)
                s.insert_image(s.rect, stream=bild)
                aus.schwarz += [(i, tuple(r)) for r in orte]
            else:
                art = ("text", "foto", "tabelle", "schild")[i % 4]
                geheim, _, rahmen = _pdf_seite(doc, i, art)
                if rahmen is not None:
                    aus.fotos.append((i, tuple(rahmen)))
                if art == "schild":
                    p = person(i * 5 + 3)
                    bild, ort = _schild(p)
                    doc[i].insert_image((60, 460, 360, 550), stream=bild)
                    aus.schwarz.append((i, tuple(ort + (60, 460, 60, 460))))
                    geheim |= {p.vor, p.nach}
            aus.geheim |= geheim
        _bildnamen(doc)
        aus.daten = doc.tobytes(garbage=3, deflate=True, no_new_id=True)
    return aus


# ---------------------------------------------------------------------------
# Office
# ---------------------------------------------------------------------------

_O = "http://schemas.openxmlformats.org/"
W, A, P, S = (_O + x + "/2006/main" for x in ("wordprocessingml", "drawingml", "presentationml", "spreadsheetml"))
R, PR, CT = _O + "officeDocument/2006/relationships", _O + "package/2006/relationships", _O + "package/2006/content-types"
_KOPF = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
_VND = "application/vnd.openxmlformats-officedocument."


def _rels(*e: tuple[str, str, str]) -> str:
    return (f'<Relationships xmlns="{PR}">' + "".join(
        f'<Relationship Id="{i}" Type="{R}/{t}" Target="{z}"/>' for i, t, z in e) + "</Relationships>")


def _paket(teile: dict[str, str | bytes], arten: dict[str, str]) -> bytes:
    typen = (f'<Types xmlns="{CT}"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.'
             'relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
             '<Default Extension="jpg" ContentType="image/jpeg"/>'
             + "".join(f'<Override PartName="/{n}" ContentType="{_VND}{a}+xml"/>' for n, a in arten.items())
             + "</Types>")
    puffer = io.BytesIO()
    with zipfile.ZipFile(puffer, "w") as z:
        for n, inhalt in {"[Content_Types].xml": typen, **teile}.items():
            info = zipfile.ZipInfo(n, (2026, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, inhalt if isinstance(inhalt, bytes) else _KOPF + inhalt)
    return puffer.getvalue()


def _bild_xml(rid: str, nr: int, art: str) -> str:
    return (f'<{art}:pic xmlns:{art}="{_O}drawingml/2006/picture">' if art == "pic" else f"<{art}:pic>") + (
        f'<{art}:nvPicPr><{art}:cNvPr id="{nr}" name="Bild {nr}"/><{art}:cNvPicPr/>'
        + ("<p:nvPr/>" if art == "p" else "") + f'</{art}:nvPicPr><{art}:blipFill><a:blip r:embed="{rid}"/>'
        f'<a:stretch><a:fillRect/></a:stretch></{art}:blipFill><{art}:spPr><a:xfrm><a:off x="600000" y="3600000"/>'
        f'<a:ext cx="3600000" cy="2400000"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></{art}:spPr>'
        f"</{art}:pic>")


def docx(seiten: int, name: str = "mischung.docx") -> Datei:
    """Ein Bericht mit Kopfzeile; jede dritte Seite mit Tabelle, jede vierte mit Foto."""
    def p(t: str, stil: str = "", davor: str = "") -> str:
        return (f"<w:p>{davor}<w:r>{stil and '<w:rPr>' + stil + '</w:rPr>'}"
                f'<w:t xml:space="preserve">{escape(t)}</w:t></w:r></w:p>')

    koerper, geheim, teile, bez = [], set(), {}, [("rK", "header", "header1.xml")]
    for i in range(seiten):
        text, g = absaetze(i, 9)
        geheim |= g
        koerper.append(p(f"Abschnitt {i + 1}", '<w:b/><w:sz w:val="30"/>',
                         "<w:pPr><w:pageBreakBefore/></w:pPr>" if i else ""))
        koerper += [p(t) for t in text]
        if i % 3 == 1:
            t, g = zeilen(i, 8)
            geheim |= g
            koerper.append('<w:tbl><w:tblPr><w:tblW w:w="9000" w:type="dxa"/></w:tblPr><w:tblGrid>'
                           + '<w:gridCol w:w="2250"/>' * 4 + "</w:tblGrid>" + "".join(
                               "<w:tr>" + "".join(f'<w:tc><w:tcPr><w:tcW w:w="2250" w:type="dxa"/></w:tcPr>{p(x)}</w:tc>'
                                                  for x in zeile) + "</w:tr>" for zeile in t) + "</w:tbl>" + p(""))
        if i % 4 == 2:
            teile[f"word/media/foto{i}.jpg"] = foto(i)
            bez.append((f"rB{i}", "image", f"media/foto{i}.jpg"))
            koerper.append(f'<w:p><w:r><w:drawing><wp:inline xmlns:wp="{_O}drawingml/2006/wordprocessingDrawing">'
                           f'<wp:extent cx="3600000" cy="2400000"/><wp:docPr id="{i + 1}" name="Foto {i + 1}"/>'
                           f'<a:graphic><a:graphicData uri="{_O}drawingml/2006/picture">{_bild_xml(f"rB{i}", i + 1, "pic")}'
                           "</a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>")
    kopf = person(5)
    geheim |= {kopf.vor, kopf.nach}
    raum = f'xmlns:w="{W}" xmlns:r="{R}" xmlns:a="{A}"'
    teile |= {"_rels/.rels": _rels(("r1", "officeDocument", "word/document.xml")),
              "word/_rels/document.xml.rels": _rels(*bez),
              "word/header1.xml": f"<w:hdr {raum}>{p(f'Verantwortlich: {kopf.anrede} {kopf.vor} {kopf.nach}')}</w:hdr>",
              "word/document.xml": f'<w:document {raum}><w:body>{"".join(koerper)}<w:sectPr><w:headerReference '
                                   'w:type="default" r:id="rK"/><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1200" '
                                   'w:right="1200" w:bottom="1000" w:left="1200" w:header="600" w:footer="600" '
                                   'w:gutter="0"/></w:sectPr></w:body></w:document>'}
    return Datei(name, _paket(teile, {"word/document.xml": "wordprocessingml.document.main",
                                      "word/header1.xml": "wordprocessingml.header"}), geheim, seiten)


def _thema() -> str:
    farben = "".join(f'<a:{n}><a:srgbClr val="{w}"/></a:{n}>' for n, w in (
        ("dk1", "000000"), ("lt1", "FFFFFF"), ("dk2", "1F2937"), ("lt2", "E5E7EB"), ("accent1", "2563EB"),
        ("accent2", "DC2626"), ("accent3", "16A34A"), ("accent4", "CA8A04"), ("accent5", "9333EA"),
        ("accent6", "0891B2"), ("hlink", "2563EB"), ("folHlink", "9333EA")))
    schrift = '<a:latin typeface="Arial"/><a:ea typeface=""/><a:cs typeface=""/>'
    fuell = '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
    return (f'<a:theme xmlns:a="{A}" name="Schlicht"><a:themeElements><a:clrScheme name="Schlicht">{farben}</a:clrScheme>'
            f'<a:fontScheme name="Schlicht"><a:majorFont>{schrift}</a:majorFont><a:minorFont>{schrift}</a:minorFont>'
            f'</a:fontScheme><a:fmtScheme name="Schlicht"><a:fillStyleLst>{fuell * 3}</a:fillStyleLst><a:lnStyleLst>'
            + f'<a:ln w="9525">{fuell}</a:ln>' * 3 + "</a:lnStyleLst><a:effectStyleLst>"
            + "<a:effectStyle><a:effectLst/></a:effectStyle>" * 3
            + f"</a:effectStyleLst><a:bgFillStyleLst>{fuell * 3}</a:bgFillStyleLst></a:fmtScheme></a:themeElements></a:theme>")


def pptx(folien: int, name: str = "mischung.pptx") -> Datei:
    """Folien mit Text, dazu reihum Foto oder Tabelle, und Notizen mit einem Namen."""
    raum = f'xmlns:a="{A}" xmlns:r="{R}" xmlns:p="{P}"'
    leer = ('<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm>'
            '<a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>')

    def kasten(nr: int, y: int, h: int, zeilen_: list[str], gross: int) -> str:
        return (f'<p:sp><p:nvSpPr><p:cNvPr id="{nr}" name="Text {nr}"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr><p:spPr>'
                f'<a:xfrm><a:off x="600000" y="{y}"/><a:ext cx="10900000" cy="{h}"/></a:xfrm><a:prstGeom prst="rect">'
                '<a:avLst/></a:prstGeom></p:spPr><p:txBody><a:bodyPr wrap="square"/><a:lstStyle/>' + "".join(
                    f'<a:p><a:r><a:rPr lang="de-CH" sz="{gross}"/><a:t>{escape(t)}</a:t></a:r></a:p>' for t in zeilen_)
                + "</p:txBody></p:sp>")

    def seite(art: str, inhalt: str, danach: str = "") -> str:
        return f"<p:{art} {raum}><p:cSld><p:spTree>{leer}{inhalt}</p:spTree></p:cSld>{danach}</p:{art}>"

    karte = ('<p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" ' + " ".join(
        f'accent{n}="accent{n}"' for n in range(1, 7)) + ' hlink="hlink" folHlink="folHlink"/>')
    erbt = "<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>"
    geheim: set[str] = set()
    m = "ppt/slideMasters/slideMaster1.xml"
    la = "ppt/slideLayouts/slideLayout1.xml"
    nm = "ppt/notesMasters/notesMaster1.xml"
    teile: dict[str, str | bytes] = {
        "_rels/.rels": _rels(("r1", "officeDocument", "ppt/presentation.xml")),
        "ppt/theme/theme1.xml": _thema(), "ppt/theme/theme2.xml": _thema(),
        m: seite("sldMaster", "", karte + '<p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="r1"/></p:sldLayoutIdLst>'),
        "ppt/slideMasters/_rels/slideMaster1.xml.rels": _rels(("r1", "slideLayout", "../slideLayouts/slideLayout1.xml"),
                                                              ("r2", "theme", "../theme/theme1.xml")),
        la: seite("sldLayout", "", erbt),
        "ppt/slideLayouts/_rels/slideLayout1.xml.rels": _rels(("r1", "slideMaster", "../slideMasters/slideMaster1.xml")),
        nm: seite("notesMaster", "", karte),
        "ppt/notesMasters/_rels/notesMaster1.xml.rels": _rels(("r1", "theme", "../theme/theme2.xml")),
        "ppt/presentation.xml": f'<p:presentation {raum}><p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rM"/>'
        '</p:sldMasterIdLst><p:notesMasterIdLst><p:notesMasterId r:id="rN"/></p:notesMasterIdLst><p:sldIdLst>'
        + "".join(f'<p:sldId id="{256 + i}" r:id="rF{i}"/>' for i in range(folien))
        + '</p:sldIdLst><p:sldSz cx="12192000" cy="6858000"/><p:notesSz cx="6858000" cy="9144000"/></p:presentation>',
        "ppt/_rels/presentation.xml.rels": _rels(
            ("rM", "slideMaster", "slideMasters/slideMaster1.xml"), ("rN", "notesMaster", "notesMasters/notesMaster1.xml"),
            ("rT", "theme", "theme/theme1.xml"),
            *((f"rF{i}", "slide", f"slides/slide{i + 1}.xml") for i in range(folien)))}
    arten = {"ppt/presentation.xml": "presentationml.presentation.main", "ppt/theme/theme1.xml": "theme",
             "ppt/theme/theme2.xml": "theme", m: "presentationml.slideMaster", la: "presentationml.slideLayout",
             nm: "presentationml.notesMaster"}
    for i in range(folien):
        n = i + 1
        text, g = absaetze(i, 3)
        notiz = person(i * 3 + 8)
        geheim |= g | {notiz.vor, notiz.nach}
        inhalt = kasten(2, 300000, 700000, [f"Abschnitt {n}"], 2800) + kasten(3, 1100000, 2300000, text, 1400)
        bez = [("r1", "slideLayout", "../slideLayouts/slideLayout1.xml"), ("r2", "notesSlide", f"../notesSlides/notesSlide{n}.xml")]
        if i % 2 == 0:
            teile[f"ppt/media/foto{n}.jpg"] = foto(i)
            bez.append(("r3", "image", f"../media/foto{n}.jpg"))
            inhalt += _bild_xml("r3", 4, "p")
        else:
            t, g = zeilen(i, 5)
            geheim |= g
            inhalt += ('<p:graphicFrame><p:nvGraphicFramePr><p:cNvPr id="4" name="Tabelle"/><p:cNvGraphicFramePr/><p:nvPr/>'
                       '</p:nvGraphicFramePr><p:xfrm><a:off x="600000" y="3700000"/><a:ext cx="10800000" cy="2400000"/></p:xfrm>'
                       f'<a:graphic><a:graphicData uri="{_O}drawingml/2006/table"><a:tbl><a:tblPr/><a:tblGrid>'
                       + '<a:gridCol w="2700000"/>' * 4 + "</a:tblGrid>" + "".join(
                           '<a:tr h="400000">' + "".join(
                               '<a:tc><a:txBody><a:bodyPr/><a:lstStyle/><a:p><a:r><a:rPr lang="de-CH" sz="1200"/>'
                               f"<a:t>{escape(x)}</a:t></a:r></a:p></a:txBody><a:tcPr/></a:tc>" for x in zeile)
                           + "</a:tr>" for zeile in t)
                       + "</a:tbl></a:graphicData></a:graphic></p:graphicFrame>")
        teile[f"ppt/slides/slide{n}.xml"] = seite("sld", inhalt, erbt)
        teile[f"ppt/slides/_rels/slide{n}.xml.rels"] = _rels(*bez)
        teile[f"ppt/notesSlides/notesSlide{n}.xml"] = seite(
            "notes", kasten(2, 4500000, 3000000, [f"Rückfragen an {notiz.anrede} {notiz.vor} {notiz.nach}."], 1200), erbt)
        teile[f"ppt/notesSlides/_rels/notesSlide{n}.xml.rels"] = _rels(
            ("r1", "notesMaster", "../notesMasters/notesMaster1.xml"), ("r2", "slide", f"../slides/slide{n}.xml"))
        arten[f"ppt/slides/slide{n}.xml"] = "presentationml.slide"
        arten[f"ppt/notesSlides/notesSlide{n}.xml"] = "presentationml.notesSlide"
    return Datei(name, _paket(teile, arten), geheim, folien)


def xlsx(reihen: int, name: str = "mischung.xlsx") -> Datei:
    """Drei Blaetter: Kunden (`reihen` Zeilen), Zahlen, Bilder mit Kontakten."""
    texte: dict[str, int] = {}
    geheim: set[str] = set()

    def zelle(spalte: int, r: int, wert: str | int | float) -> str:
        ort = f"{chr(65 + spalte)}{r}"
        if isinstance(wert, str):
            return f'<c r="{ort}" t="s"><v>{texte.setdefault(wert, len(texte))}</v></c>'
        return f'<c r="{ort}"><v>{wert}</v></c>'

    def blatt(werte: list[tuple[str | int | float, ...]], danach: str = "") -> str:
        return (f'<worksheet xmlns="{S}" xmlns:r="{R}"><sheetData>' + "".join(
            f'<row r="{r}">' + "".join(zelle(s, r, w) for s, w in enumerate(z)) + "</row>"
            for r, z in enumerate(werte, 1)) + f"</sheetData>{danach}</worksheet>")

    # Kurze Zellen wie in einer echten Liste: E-Mail und Bemerkung nur ab und zu,
    # sonst misst die Datei vor allem das Modell.
    kunden: list[tuple[str | int | float, ...]] = [("Vorname", "Nachname", "Punkte", "E-Mail", "Bemerkung")]
    for i in range(reihen):
        p = person(i)
        kunden.append((p.vor, p.nach, i % 97) if i % 10 else (p.vor, p.nach, i % 97, p.mail, NEUTRAL))
        geheim |= {p.vor, p.nach} if i % 10 else {p.vor, p.nach, p.mail}
    zufall = random.Random(1)
    zahlen = [("Monat", "Menge", "Anteil"), *((n % 12 + 1, zufall.randrange(100, 900), round(zufall.random(), 3))
                                              for n in range(reihen // 5))]
    kontakte, g = zeilen(3, 12)
    geheim |= g
    fotos = max(1, min(6, reihen // 20))
    anker = "".join(
        f'<xdr:oneCellAnchor><xdr:from><xdr:col>6</xdr:col><xdr:colOff>0</xdr:colOff><xdr:row>{n * 14}</xdr:row>'
        f'<xdr:rowOff>0</xdr:rowOff></xdr:from><xdr:ext cx="3600000" cy="2400000"/>{_bild_xml(f"r{n + 1}", n + 2, "xdr")}'
        "<xdr:clientData/></xdr:oneCellAnchor>" for n in range(fotos))
    b = "xl/worksheets/sheet"
    teile: dict[str, str | bytes] = {
        "_rels/.rels": _rels(("r1", "officeDocument", "xl/workbook.xml")),
        "xl/workbook.xml": f'<workbook xmlns="{S}" xmlns:r="{R}"><sheets>' + "".join(
            f'<sheet name="{n}" sheetId="{i}" r:id="r{i}"/>' for i, n in enumerate(("Kunden", "Zahlen", "Bilder"), 1))
        + "</sheets></workbook>",
        "xl/_rels/workbook.xml.rels": _rels(*((f"r{i}", "worksheet", f"worksheets/sheet{i}.xml") for i in (1, 2, 3)),
                                            ("r4", "sharedStrings", "sharedStrings.xml")),
        f"{b}1.xml": blatt(kunden), f"{b}2.xml": blatt(zahlen), f"{b}3.xml": blatt(kontakte, '<drawing r:id="r1"/>'),
        "xl/worksheets/_rels/sheet3.xml.rels": _rels(("r1", "drawing", "../drawings/drawing1.xml")),
        "xl/drawings/drawing1.xml": f'<xdr:wsDr xmlns:xdr="{_O}drawingml/2006/spreadsheetDrawing" xmlns:a="{A}" '
                                    f'xmlns:r="{R}">{anker}</xdr:wsDr>',
        "xl/drawings/_rels/drawing1.xml.rels": _rels(*((f"r{n + 1}", "image", f"../media/foto{n}.jpg") for n in range(fotos))),
        **{f"xl/media/foto{n}.jpg": foto(n) for n in range(fotos)}}
    teile["xl/sharedStrings.xml"] = (f'<sst xmlns="{S}" uniqueCount="{len(texte)}">' + "".join(
        f"<si><t>{escape(t)}</t></si>" for t in texte) + "</sst>")
    return Datei(name, _paket(teile, {
        "xl/workbook.xml": "spreadsheetml.sheet.main", "xl/sharedStrings.xml": "spreadsheetml.sharedStrings",
        **{f"{b}{i}.xml": "spreadsheetml.worksheet" for i in (1, 2, 3)}, "xl/drawings/drawing1.xml": "drawing"}),
        geheim, reihen)


def txt(teile: int, name: str = "mischung.txt") -> Datei:
    bloecke, geheim = [], set()
    for i in range(teile):
        text, g = absaetze(i, 6)
        bloecke.append("\n\n".join(text))
        geheim |= g
    return Datei(name, "\n\n".join(bloecke).encode(), geheim, teile)


def gruppen(gross: bool) -> dict[str, list[Datei]]:
    """Was zusammen eingelesen wird. Die letzte Gruppe sind mehrere Dateien auf einmal."""
    if not gross:
        return {"PDF": [pdf(5)], "Word": [docx(4)], "PowerPoint": [pptx(3)], "Excel": [xlsx(40)],
                "Mehrere": [pdf(2, "a.pdf"), docx(2, "b.docx"), pptx(2, "c.pptx"), xlsx(10, "d.xlsx"), txt(2, "e.txt")]}
    return {"PDF": [pdf(40)], "Word": [docx(100)], "PowerPoint": [pptx(60)], "Excel": [xlsx(10_000)],
            "Mehrere": [pdf(8, "a.pdf"), docx(10, "b.docx"), pptx(10, "c.pptx"), xlsx(500, "d.xlsx"), txt(10, "e.txt")]}
