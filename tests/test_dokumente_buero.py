"""Excel, PowerPoint und OpenDocument einlesen (seit 2.10.0, S14).

Die Probedateien entstehen hier im Test, wie bei Word: eine mitgelieferte
Datei waere erfunden oder aus einem echten Dokument. Sie sind klein, aber
echt aufgebaut (Beziehungen, Namensraeume, Stile), so wie Office und
LibreOffice sie schreiben.

⚠️ Die wichtigsten Faelle: Punkt 2 (ein Datum ist in Excel eine Zahl; ohne
Umwandlung erkennt niemand ein Geburtsdatum), Punkt 3 (die Folien standen
in der falschen Kennung, und alle fehlten) und Punkt 7 (die Grenzen, die
der Word-Leser ueber ein Jahr gesammelt hat, gelten auch hier).
"""
import io
import re
import sys
import threading
import time
import zipfile
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))

from core.dokumente import (ALLE, lies_daten, odf_zu_text, pptx_zu_text,
                            xlsx_zu_text)
from core.dokumente import paket
from core.dokumente.xlsx import kopf_zeilen as xlsx_kopf

failures: list[str] = []


def check(ok: bool, msg: str) -> None:
    if not ok:
        failures.append(msg)
        print(f"   FEHL {msg}")


def zipbau(teile: dict[str, str | bytes]) -> bytes:
    puffer = io.BytesIO()
    with zipfile.ZipFile(puffer, "w", zipfile.ZIP_DEFLATED) as z:
        for n, inhalt in teile.items():
            z.writestr(n, inhalt)
    return puffer.getvalue()


def absage(f, *args) -> str:  # type: ignore[no-untyped-def]
    """Der Schluessel der Absage, oder '' wenn keine kam."""
    try:
        f(*args)
    except SystemExit as e:
        return getattr(e, "schluessel", "?")
    return ""


def schluessel(hinweise: list) -> dict:  # type: ignore[type-arg]
    return {h["schluessel"]: h["werte"] for h in hinweise}


# ---------------------------------------------------------------------------
# Bausteine: Excel
# ---------------------------------------------------------------------------
S = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PR = "http://schemas.openxmlformats.org/package/2006/relationships"
RT = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"


def rels(*eintraege: tuple[str, str, str], extern: str = "") -> str:
    zeilen = "".join(f'<Relationship Id="{i}" Type="{RT}/{t}" Target="{z}"/>'
                     for i, t, z in eintraege)
    if extern:
        zeilen += (f'<Relationship Id="rX" Type="{RT}/hyperlink" '
                   f'Target="{extern}" TargetMode="External"/>')
    return f'<Relationships xmlns="{PR}">{zeilen}</Relationships>'


def mappe(blaetter: list[tuple[str, str, str]], geteilt: list[str],
          ns: str = S, extra: dict[str, str] | None = None,
          date1904: bool = False) -> bytes:
    """blaetter: (Name, Zustand, sheetData-Inhalt samt Drumherum)."""
    wb = "".join(f'<sheet name="{n}" sheetId="{i + 1}" state="{z}" r:id="rId{i + 1}"/>'
                 for i, (n, z, _x) in enumerate(blaetter))
    teile: dict[str, str | bytes] = {
        "_rels/.rels": rels(("rId1", "officeDocument", "xl/workbook.xml")),
        "xl/workbook.xml": (f'<workbook xmlns="{ns}" xmlns:r="{R}">'
                            f'<workbookPr date1904="{int(date1904)}"/>'
                            f'<sheets>{wb}</sheets></workbook>'),
        "xl/_rels/workbook.xml.rels": rels(
            *[(f"rId{i + 1}", "worksheet", f"worksheets/sheet{i + 1}.xml")
              for i in range(len(blaetter))],
            ("rS", "sharedStrings", "sharedStrings.xml"),
            ("rT", "styles", "styles.xml")),
        "xl/sharedStrings.xml": (f'<sst xmlns="{ns}">' + "".join(
            f"<si>{s if s.startswith('<') else f'<t>{s}</t>'}</si>"
            for s in geteilt) + "</sst>"),
        "xl/styles.xml": (
            f'<styleSheet xmlns="{ns}"><numFmts count="2">'
            '<numFmt numFmtId="164" formatCode="dd/mm/yyyy"/>'
            '<numFmt numFmtId="165" formatCode="&quot;Tag &quot;0"/>'
            '</numFmts><cellXfs count="5">'
            '<xf numFmtId="0"/><xf numFmtId="14"/><xf numFmtId="164"/>'
            '<xf numFmtId="20"/><xf numFmtId="165"/></cellXfs></styleSheet>'),
    }
    for i, (_n, _z, inhalt) in enumerate(blaetter):
        teile[f"xl/worksheets/sheet{i + 1}.xml"] = (
            f'<worksheet xmlns="{ns}" xmlns:r="{R}">{inhalt}</worksheet>')
    teile.update(extra or {})
    return zipbau(teile)


print("1. Endungen angemeldet, alte Formate und Passwortschutz abgewiesen")
for e in (".xlsx", ".xlsm", ".pptx", ".odt", ".ods", ".odp"):
    check(e in ALLE, f"{e} fehlt in ALLE")
check(".xls" not in ALLE and ".ppt" not in ALLE, ".xls/.ppt in ALLE")
for e, neu in ((".xls", ".xlsx"), (".ppt", ".pptx")):
    try:
        lies_daten(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\0" * 600, "a" + e)
        check(False, f"{e} nicht abgewiesen")
    except SystemExit as x:
        check(getattr(x, "schluessel", "") == "buero_alt"
              and x.werte.get("neu") == neu, f"{e}: falsche Absage {x!r}")  # type: ignore[attr-defined]
ole = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\0" * 600
for f in (xlsx_zu_text, pptx_zu_text, odf_zu_text):
    check(absage(f, ole) == "buero_verschluesselt",
          f"{f.__name__}: OLE2 (Passwortschutz) nicht erkannt")
if not failures:
    print("   OK   sechs Endungen, .xls/.ppt mit Hinweis aufs neue Format")

print("2. Excel: Zellen an ihrer Stelle, Datum als Datum, Lautschrift weg")
_v = len(failures)
blatt1 = (
    '<sheetData>'
    '<row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1" t="s"><v>1</v></c></row>'
    '<row r="3"><c r="A3" t="s"><v>2</v></c><c r="C3" s="1"><v>23454</v></c></row>'
    '<row r="4"><c r="A4" t="inlineStr"><is><t>Eintritt</t></is></c>'
    '<c r="B4" s="2"><v>45000.5</v></c><c r="D4" s="3"><v>0.75</v></c></row>'
    '<row r="5"><c r="A5"><v>791234567</v></c><c r="B5"><v>0.1</v></c>'
    '<c r="C5" t="b"><v>1</v></c><c r="D5" s="4"><v>12</v></c></row>'
    '<row r="6"><c r="A6" t="d"><v>1980-12-01T00:00:00</v></c>'
    '<c r="B6" t="str"><f>A1&amp;"x"</f><v>Namex</v></c></row>'
    '</sheetData>')
roh = mappe([("Personen", "visible", blatt1)],
            ["Name", "<r><t>Hans </t></r><r><t>Muster</t></r><rPh><t>ハンス</t></rPh>",
             "Geburtsdatum"])
text, h = xlsx_zu_text(roh)
zeilen = text.split("\n")
check(zeilen[0] == "## Personen", f"Blattueberschrift fehlt: {zeilen[:1]}")
check("Name\tHans Muster" in zeilen, f"geteilter Text oder Lauf falsch: {zeilen}")
check("ハンス" not in text, "Lautschrift (rPh) mitgelesen")
check("Geburtsdatum\t\t18.03.1964" in zeilen,
      f"Datum nicht umgewandelt oder Spalte verschoben: {zeilen}")
check("Eintritt\t15.03.2023\t\t18:00" in zeilen, f"eigenes Datumsformat/Zeit: {zeilen}")
check("791234567\t0.1\tWAHR\t12" in zeilen,
      f"Zahl, Wahrheitswert oder Text im Zahlformat falsch: {zeilen}")
check("01.12.1980\tNamex" in zeilen, f"ISO-Datum oder Formelwert: {zeilen}")
check(schluessel(h).get("blaetter", {}).get("anzahl") == 1, f"Zaehlung fehlt: {h}")
# 1904: derselbe Tag ist 1462 Tage frueher gezaehlt.
t1904, _ = xlsx_zu_text(mappe(
    [("B", "visible", '<sheetData><row r="1"><c r="A1" s="1"><v>21992</v></c></row></sheetData>')],
    [], date1904=True))
check(t1904.endswith("18.03.1964"), f"Datumsbasis 1904 nicht beachtet: {t1904!r}")
# Strict Open XML: anderer Namensraum, dieselben Elemente.
tstrict, _ = xlsx_zu_text(mappe(
    [("S", "visible", '<sheetData><row r="1"><c r="A1" t="s"><v>0</v></c></row></sheetData>')],
    ["Anna Beispiel"], ns="http://purl.oclc.org/ooxml/spreadsheetml/main"))
check("Anna Beispiel" in tstrict, f"Strict Open XML nicht gelesen: {tstrict!r}")
if len(failures) == _v:
    print("   OK   Spalten, Datum (auch 1904), Zeit, Zahl, Strict")

print("3. Excel: Ausgeblendetes mitgelesen, Nebenteile gemeldet")
_v = len(failures)
sichtbar = ('<cols><col min="2" max="16384" hidden="1"/></cols><sheetData>'
            '<row r="1" hidden="1"><c r="A1" t="s"><v>0</v></c></row></sheetData>'
            '<headerFooter><oddHeader>&amp;C&amp;"Arial,Fett"&amp;12&amp;A</oddHeader>'
            '<oddFooter>Vertraulich &amp;P</oddFooter></headerFooter>'
            '<drawing r:id="rD"/>')
versteckt = '<sheetData><row r="1"><c r="A1" t="s"><v>1</v></c></row></sheetData>'
zeichnung = ('<xdr:wsDr xmlns:xdr="http://schemas.openxmlformats.org/drawingml/2006/'
             'spreadsheetDrawing" xmlns:a="http://schemas.openxmlformats.org/drawingml/'
             '2006/main"><xdr:sp><xdr:txBody><a:p><a:r><a:t>Notiz: Peter Probe</a:t>'
             '</a:r></a:p></xdr:txBody></xdr:sp></xdr:wsDr>')
roh = mappe([("Offen", "visible", sichtbar), ("Geheim", "veryHidden", versteckt)],
            ["Zeile versteckt", "Blatt versteckt"], extra={
                "xl/worksheets/_rels/sheet1.xml.rels": rels(
                    ("rD", "drawing", "../drawings/drawing1.xml"),
                    extern="mailto:hans@example.ch"),
                "xl/drawings/drawing1.xml": zeichnung,
                "xl/comments1.xml": '<comments><authors><author>Weg</author></authors><commentList><comment ref="A1"><text>'
                                    "<r><t>Frag Eva</t></r><r><t> Zumsteg</t></r></text></comment></commentList></comments>",
                "xl/pivotCache/pivotCacheRecords1.xml": '<x><r><s v="Ida Kern"/><n v="5"/></r></x>',
                "xl/embeddings/oleObject1.bin": "x",
                "docProps/core.xml": "<x/>"})
text, h = xlsx_zu_text(roh)
k = schluessel(h)
check("Zeile versteckt" in text and "Blatt versteckt" in text,
      f"Ausgeblendetes nicht gelesen: {text!r}")
check("## Geheim" in text, "ausgeblendetes Blatt ohne Ueberschrift")
check("Notiz: Peter Probe" in text, f"Textfeld auf dem Blatt fehlt: {text!r}")
check(k.get("versteckt_gelesen", {}).get("anzahl") == 3,
      f"Blatt, Zeile und Spaltenbereich nicht je einmal gezaehlt: {h}")
teile = k.get("nicht_gelesen_buero", {}).get("teile", [])
# Seit 3.5.0 gelesen statt gemeldet (Gegenpruefung 26.12.2026, G1).
check("t_einbettungen" in teile and not {"t_kommentare", "t_links", "t_pivot"} & set(teile), f"gemeldet: {teile}")
check(k.get("nebentext_gelesen", {}).get("teile") == ["t_kommentare", "t_pivot", "t_links"], f"nicht als gelesen genannt: {h}")
check("t_metadaten" not in teile, f"Eigenschaften gemeldet, werden aber geleert: {teile}")
# Seit 3.0.0-test.33 gelesen statt gemeldet, ohne Steuercodes; eine
# Kopfzeile nur aus Codes bringt keine Zeile.
check(text.endswith("\n\n## headerFooter\nVertraulich\n\n## comments\nFrag Eva Zumsteg\n\n## pivot\nIda Kern"
                    "\n\n## links\nhans@example.ch")
      and "kopf_fuss_gelesen" in k
      and "t_kopfzeilen" not in teile and "t_fusszeilen" not in teile,
      f"Kopf- und Fusszeile nicht gelesen: {text!r} {teile}")
check(xlsx_kopf('&L&"Arial,Fett"&12Amt Muster&CSeite &P von &N&RA && B')
      == ["Amt Muster", "Seite von", "A & B"],
      f"Steuercodes nicht entfernt: {xlsx_kopf('&LAmt&CSeite &P')}")
leer, hl = xlsx_zu_text(mappe([("Leer", "visible", "<sheetData/>")], []))
check(leer == "" and "docx_leer" in schluessel(hl),
      f"leere Mappe nicht als leer gemeldet: {leer!r} {hl}")
if len(failures) == _v:
    print("   OK   Blatt, Zeile, Spalten mitgelesen; Kopfcodes still")

# ---------------------------------------------------------------------------
# Bausteine: PowerPoint
# ---------------------------------------------------------------------------
P = "http://schemas.openxmlformats.org/presentationml/2006/main"
A = "http://schemas.openxmlformats.org/drawingml/2006/main"
MC = "http://schemas.openxmlformats.org/markup-compatibility/2006"


def form(text: str, ph: str = "") -> str:
    platz = f'<p:nvPr><p:ph type="{ph}"/></p:nvPr>' if ph else "<p:nvPr/>"
    return (f'<p:sp><p:nvSpPr><p:cNvPr id="2" name="x"/><p:cNvSpPr/>{platz}'
            f'</p:nvSpPr><p:txBody><a:bodyPr/>' + "".join(
                f"<a:p><a:r><a:t>{z}</a:t></a:r></a:p>" for z in text.split("|"))
            + "</p:txBody></p:sp>")


def folie(inhalt: str, show: str = "1") -> str:
    return (f'<p:sld xmlns:p="{P}" xmlns:a="{A}" xmlns:r="{R}" xmlns:mc="{MC}" '
            f'show="{show}"><p:cSld><p:spTree>{inhalt}</p:spTree></p:cSld></p:sld>')


def praesentation(folien: dict[str, str], ordnung: list[str],
                  extra: dict[str, str | bytes] | None = None) -> bytes:
    ids = "".join(f'<p:sldId id="{256 + i}" r:id="{r}"/>' for i, r in enumerate(ordnung))
    teile: dict[str, str | bytes] = {
        "_rels/.rels": rels(("rId1", "officeDocument", "ppt/presentation.xml")),
        "ppt/presentation.xml": (f'<p:presentation xmlns:p="{P}" xmlns:r="{R}">'
                                 f'<p:sldIdLst>{ids}</p:sldIdLst></p:presentation>'),
        "ppt/_rels/presentation.xml.rels": rels(
            *[(r, "slide", f"slides/{n}") for r, n in
              zip(sorted(folien), [folien[k] for k in sorted(folien)], strict=True)]),
    }
    teile.update(extra or {})
    return zipbau(teile)


print("4. PowerPoint: Reihenfolge der Praesentation, Tabellen, Notizen")
_v = len(failures)
tabelle = ('<p:graphicFrame><a:graphic><a:graphicData><a:tbl>'
           '<a:tr><a:tc><a:txBody><a:p><a:r><a:t>Name</a:t></a:r></a:p></a:txBody></a:tc>'
           '<a:tc><a:txBody><a:p><a:r><a:t>Anna</a:t></a:r></a:p><a:p><a:r><a:t>Beispiel'
           '</a:t></a:r></a:p></a:txBody></a:tc></a:tr></a:tbl></a:graphicData>'
           '</a:graphic></p:graphicFrame>')
wechsel = (f'<mc:AlternateContent><mc:Choice Requires="p14">{form("Neu")}</mc:Choice>'
           f'<mc:Fallback>{form("Alt doppelt")}</mc:Fallback></mc:AlternateContent>')
notiz = (f'<p:notes xmlns:p="{P}" xmlns:a="{A}"><p:cSld><p:spTree>'
         f'{form("7", ph="sldNum")}{form("Hans Muster anrufen|079 123 45 67", ph="body")}'
         '</p:spTree></p:cSld></p:notes>')
roh = praesentation(
    {"r1": "slide1.xml", "r2": "slide2.xml"}, ["r2", "r1"],
    extra={
        "ppt/slides/slide1.xml": folie(form("Zweite Folie") + tabelle, show="0"),
        "ppt/slides/slide2.xml": folie(form("Projekt Muster|Leitung: Hans Muster")
                                       + wechsel),
        "ppt/slides/_rels/slide2.xml.rels": rels(
            ("rN", "notesSlide", "../notesSlides/notesSlide1.xml"),
            extern="https://example.ch"),
        "ppt/notesSlides/notesSlide1.xml": notiz,
        "ppt/slideMasters/slideMaster1.xml": folie(
            form("Titel hinzufuegen", ph="title") + form("Amt Muster|Abteilung Beispiel")
            + form("Fachbereich Muster, intern", ph="ftr") + form("7", ph="sldNum")),
        "ppt/slideLayouts/slideLayout1.xml": folie(
            form("Muster AG, vertraulich") + form("Amt Muster")),
        "ppt/comments/comment1.xml": "<x/>",
    })
text, h = pptx_zu_text(roh)
k = schluessel(h)
erwartet = ("## 1\nProjekt Muster\nLeitung: Hans Muster\nNeu\n\n"
            "> Hans Muster anrufen\n> 079 123 45 67\n\n"
            "## 2\nZweite Folie\nName\tAnna Beispiel\n\n"
            "## slideMaster1.xml\nAmt Muster\nAbteilung Beispiel\n"
            "Fachbereich Muster, intern\n\n"
            "## slideLayout1.xml\nMuster AG, vertraulich\n\n## links\nhttps://example.ch")
check(text == erwartet, f"Folientext weicht ab:\n{text!r}\nstatt\n{erwartet!r}")
check(k.get("folien", {}).get("anzahl") == 2, f"Folien nicht gezaehlt: {h}")
check(k.get("versteckt_gelesen", {}).get("anzahl") == 1,
      f"ausgeblendete Folie nicht gezaehlt: {h}")
teile = k.get("nicht_gelesen_buero", {}).get("teile", [])
check(not {"t_kommentare", "t_links"} & set(teile), f"gelesen und trotzdem gemeldet: {teile}")
# Seit 3.0.0-test.33 gelesen statt gemeldet: ein Amtsname nur im Master kam
# sonst nie ins Woerterbuch und blieb in der maskierten Datei stehen.
check("t_vorlagen" not in teile, f"Master gelesen und trotzdem gemeldet: {teile}")
check("vorlagen_gelesen" in k, f"Hinweis vorlagen_gelesen fehlt: {h}")
ohne_vorlagentext, h2 = pptx_zu_text(praesentation(
    {"r1": "slide1.xml"}, ["r1"], extra={
        "ppt/slides/slide1.xml": folie(form("Text")),
        "ppt/slideMasters/slideMaster1.xml": folie(form("Titel hinzufuegen", ph="title"))}))
check("t_vorlagen" not in str(h2) and "vorlagen_gelesen" not in str(h2)
      and ohne_vorlagentext == "## 1\nText",
      f"Folienmaster nur mit Platzhaltern gelesen: {ohne_vorlagentext!r} {h2}")
if len(failures) == _v:
    print("   OK   Reihenfolge, Tabelle, Notizen, Fallback einmal, Master nur mit Text")

# ---------------------------------------------------------------------------
# Bausteine: OpenDocument
# ---------------------------------------------------------------------------
ODF_NS = ('xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" '
          'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" '
          'xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0" '
          'xmlns:draw="urn:oasis:names:tc:opendocument:xmlns:drawing:1.0" '
          'xmlns:style="urn:oasis:names:tc:opendocument:xmlns:style:1.0" '
          'xmlns:presentation="urn:oasis:names:tc:opendocument:xmlns:presentation:1.0" '
          'xmlns:svg="urn:oasis:names:tc:opendocument:xmlns:svg-compatible:1.0" '
          'xmlns:xlink="http://www.w3.org/1999/xlink" '
          'xmlns:dc="http://purl.org/dc/elements/1.1/"')


def odf(art: str, koerper: str, stile: str = "",
        extra: dict[str, str | bytes] | None = None) -> bytes:
    teile: dict[str, str | bytes] = {
        "mimetype": f"application/vnd.oasis.opendocument.{art}",
        "content.xml": (f'<office:document-content {ODF_NS}><office:automatic-styles>'
                        f'{stile}</office:automatic-styles><office:body>{koerper}'
                        '</office:body></office:document-content>'),
        "META-INF/manifest.xml": "<manifest/>",
        "meta.xml": "<x/>",
    }
    teile.update(extra or {})
    return zipbau(teile)


print("5. OpenDocument Text: Absatz, Leerzeichen, Fussnote, Aenderung, Tabelle")
_v = len(failures)
koerper = (
    '<office:text><text:tracked-changes><text:changed-region><text:deletion>'
    '<text:p>Geloescht: Peter Probe</text:p></text:deletion></text:changed-region>'
    '</text:tracked-changes>'
    '<text:h>Verfuegung</text:h>'
    '<text:p>Herr<text:s text:c="3"/>Hans<text:tab/>Muster<text:line-break/>Bern'
    '<text:note><text:note-body><text:p>Fussnote Anna</text:p></text:note-body></text:note>'
    '<office:annotation><text:p>Kommentar Eva</text:p></office:annotation>'
    ', <text:a xlink:href="mailto:h@example.ch">Mail</text:a>.</text:p>'
    '<text:p>Vor<draw:frame><draw:text-box><text:p>Im Feld</text:p></draw:text-box>'
    '</draw:frame>nach</text:p>'
    '<table:table><table:table-row><table:table-cell><text:p>Name</text:p>'
    '</table:table-cell><table:table-cell><text:p>Anna Beispiel</text:p>'
    '</table:table-cell></table:table-row></table:table></office:text>')
stile_kopf = (f'<office:document-styles {ODF_NS}><office:master-styles>'
              '<style:master-page><style:header><text:p>Muster AG</text:p></style:header>'
              '</style:master-page></office:master-styles></office:document-styles>')
text, h = odf_zu_text(odf("text", koerper, extra={"styles.xml": stile_kopf}))
check(text == ("Verfuegung\nHerr   Hans\tMuster\nBern, Mail.\nVor\nIm Feld\nnach\n"
               "Name\tAnna Beispiel\n\n## styles.xml\nMuster AG\n\n## comments\nKommentar Eva\n\n"
               "## footnotes\nFussnote Anna\n\n## deleted\nGeloescht: Peter Probe\n\n## links\nh@example.ch"),
      f"Text weicht ab: {text!r}")
check("kopf_fuss_gelesen" in schluessel(h), f"Kopfzeile nicht als gelesen gemeldet: {h}")
teile = schluessel(h).get("nicht_gelesen_buero", {}).get("teile", [])
check("t_kopfzeilen" not in str(h), f"gelesene Kopfzeile noch gemeldet: {h}")
check(schluessel(h).get("nebentext_gelesen", {}).get("teile") == ["t_kommentare", "t_fussnoten", "t_geloescht", "t_links"]
      and not teile, f"Nebenstellen: {h}")
check("t_metadaten" not in teile, f"Eigenschaften gemeldet, werden aber geleert: {teile}")
check(schluessel(h).get("tabellen", {}).get("anzahl") == 1, f"Tabelle nicht gezaehlt: {h}")
if len(failures) == _v:
    print("   OK   Text wie sichtbar, Nebenteile gemeldet")

print("6. OpenDocument Tabelle und Praesentation, Wiederholungen ohne Ausrollen")
_v = len(failures)
ods = (
    '<office:spreadsheet>'
    '<table:table table:name="Liste"><table:table-column table:number-columns-repeated="1024"/>'
    '<table:table-row><table:table-cell><text:p>Name</text:p></table:table-cell>'
    '<table:table-cell table:number-columns-repeated="2"><text:p>x</text:p></table:table-cell>'
    '<table:table-cell><text:p>Hans Muster</text:p><office:annotation><text:p>Notiz Eva'
    '</text:p></office:annotation></table:table-cell>'
    '<table:table-cell table:number-columns-repeated="16380"/></table:table-row>'
    '<table:table-row table:visibility="collapse"><table:table-cell><text:p>Zeile weg'
    '</text:p></table:table-cell></table:table-row>'
    '<table:table-row table:number-rows-repeated="1048570"><table:table-cell '
    'table:number-columns-repeated="16384"/></table:table-row></table:table>'
    '<table:table table:name="Geheim" table:style-name="ta2"><table:table-row>'
    '<table:table-cell><text:p>Peter Probe</text:p></table:table-cell></table:table-row>'
    '</table:table></office:spreadsheet>')
stile = ('<style:style style:name="ta2" style:family="table">'
         '<style:table-properties table:display="false"/></style:style>')
start = time.monotonic()
try:
    text, h = odf_zu_text(odf("spreadsheet", ods, stile))
except SystemExit as e:
    # Wer die leeren Wiederholungen ausrollt, laeuft in die Groessengrenze.
    text, h = "", []
    check(False, f"leere Wiederholungen ausgerollt, Absage {e!r}")
dauer = time.monotonic() - start
check(text == "## Liste\nName\tx\tx\tHans Muster\nZeile weg\n\n## Geheim\nPeter Probe\n\n## comments\nNotiz Eva",
      f"Tabelle weicht ab: {text!r}")
check(dauer < 2, f"eine Million leerer Zeilen ausgerollt: {dauer:.1f} s")
k = schluessel(h)
check(k.get("versteckt_gelesen", {}).get("anzahl") == 2,
      f"ausgeblendetes Blatt und Zeile nicht gezaehlt: {h}")
check(k.get("nebentext_gelesen", {}).get("teile") == ["t_kommentare"], "Kommentar an der Zelle nicht genannt")
odp = ('<office:presentation><draw:page draw:name="a"><draw:frame><draw:text-box>'
       '<text:p>Projekt Muster</text:p></draw:text-box></draw:frame>'
       '<presentation:notes><draw:frame><draw:text-box><text:p>Anna anrufen</text:p>'
       '</draw:text-box></draw:frame></presentation:notes></draw:page>'
       '<draw:page draw:name="b" draw:style-name="dp2"><draw:frame><draw:text-box>'
       '<text:p>Geheim</text:p></draw:text-box></draw:frame></draw:page>'
       '</office:presentation>')
stile = ('<style:style style:name="dp2" style:family="drawing-page">'
         '<style:drawing-page-properties presentation:visibility="hidden"/></style:style>')
text, h = odf_zu_text(odf("presentation", odp, stile))
check(text == "## 1\nProjekt Muster\n\n> Anna anrufen\n\n## 2\nGeheim",
      f"Praesentation weicht ab: {text!r}")
check(schluessel(h).get("versteckt_gelesen", {}).get("anzahl") == 1,
      f"ausgeblendete Folie nicht gezaehlt: {h}")
if len(failures) == _v:
    print(f"   OK   Wiederholungen in {dauer:.2f} s, Ausgeblendetes gezaehlt, Notizen")

print("7. Grenzen: doppelt, Bombe, DTD, Tiefe, kaputt, leer, verschluesselt")
_v = len(failures)
gut = mappe([("A", "visible", '<sheetData/>')], [])
# Zwei Teile, deren Namen sich nur in der Schreibweise unterscheiden.
_z = zipfile.ZipFile(io.BytesIO(gut))
doppelt: dict[str, str | bytes] = {n: _z.read(n) for n in _z.namelist()}
doppelt["XL/Workbook.xml"] = "<workbook/>"
check(absage(xlsx_zu_text, zipbau(doppelt)) == "buero_kaputt",
      "doppelter Teilname nicht abgewiesen")
# Groessengrenze je Teil und fuer das ganze Paket, mit kleiner Grenze geprueft.
alt = paket.HOECHSTENS
try:
    paket.HOECHSTENS = 5000
    gross = mappe([("A", "visible", "<sheetData/>" + " " * 6000)], [])
    check(absage(xlsx_zu_text, gross) == "buero_zu_gross", "Teil ueber der Grenze gelesen")
    zwei = mappe([("A", "visible", "<sheetData/>" + " " * 2000),
                  ("B", "visible", "<sheetData/>" + " " * 2000),
                  ("C", "visible", "<sheetData/>" + " " * 2000)], [])
    check(absage(xlsx_zu_text, zwei) == "buero_zu_gross",
          "Summe der Teile ueber der Grenze gelesen")
    # Ein ZIP, das weniger ankuendigt, als es enthaelt.
    luege = bytearray(mappe([("A", "visible", "<sheetData/>" + " " * 9000)], []))
    zentral = luege.rfind(b"PK\x01\x02", 0, len(luege))
    while zentral != -1:
        name_len = int.from_bytes(luege[zentral + 28:zentral + 30], "little")
        if luege[zentral + 46:zentral + 46 + name_len] == b"xl/worksheets/sheet1.xml":
            luege[zentral + 24:zentral + 28] = (100).to_bytes(4, "little")
            break
        zentral = luege.rfind(b"PK\x01\x02", 0, zentral)
    check(absage(xlsx_zu_text, bytes(luege)) in ("buero_zu_gross", "buero_kaputt"),
          "gefaelschte Groessenangabe nicht abgefangen")
finally:
    paket.HOECHSTENS = alt
dtd = '<!DOCTYPE x [<!ENTITY a "aaaa">]><worksheet/>'
check(absage(xlsx_zu_text, mappe([("A", "visible", "")], [], extra={
    "xl/worksheets/sheet1.xml": dtd})) == "buero_dtd", "DTD gelesen")
check(absage(xlsx_zu_text, mappe([("A", "visible", "")], [], extra={
    "xl/worksheets/sheet1.xml": dtd.encode("utf-16")})) == "buero_dtd",
      "DTD in UTF-16 gelesen")
tief = "<text:span>" * 1000 + "x" + "</text:span>" * 1000
check(absage(odf_zu_text, odf("text", f"<office:text><text:p>{tief}</text:p>"
                                      "</office:text>")) == "buero_tief",
      "1000 Ebenen in einem Absatz gelesen")
tief = "<p:grpSp>" * 1000 + "</p:grpSp>" * 1000
check(absage(pptx_zu_text, praesentation({"r1": "slide1.xml"}, ["r1"], extra={
    "ppt/slides/slide1.xml": folie(tief)})) == "buero_tief",
      "1000 Ebenen Gruppen in einer Folie gelesen")
check(absage(xlsx_zu_text, mappe([("A", "visible", "")], [], extra={
    "xl/worksheets/sheet1.xml": "<worksheet><kaputt></worksheet>"})) == "buero_xml",
      "kaputtes XML ohne eigene Absage")
check(absage(xlsx_zu_text, b"PK\x03\x04kaputt") == "buero_kaputt", "kein ZIP")
check(absage(xlsx_zu_text, zipbau({"x.txt": "x"})) == "buero_ohne_inhalt",
      "ZIP ohne Mappe nicht abgewiesen")
check(absage(pptx_zu_text, zipbau({"x.txt": "x"})) == "buero_ohne_inhalt",
      "ZIP ohne Praesentation nicht abgewiesen")
check(absage(odf_zu_text, zipbau({"x.txt": "x"})) == "buero_ohne_inhalt",
      "ZIP ohne content.xml nicht abgewiesen")
check(absage(odf_zu_text, odf("text", "", extra={
    "META-INF/manifest.xml": "<manifest><encryption-data/></manifest>"}))
      == "buero_verschluesselt", "verschluesseltes ODF nicht erkannt")
if len(failures) == _v:
    print("   OK   jede Grenze mit eigener Absage")

print("8. Ueber den eigenen Leseprozess, wie im Dienst")
_v = len(failures)
docs = lies_daten(mappe([("A", "visible", '<sheetData><row r="1"><c r="A1" t="s">'
                                          '<v>0</v></c></row></sheetData>')],
                        ["Hans Muster"]), "liste.xlsx")
check(len(docs) == 1 and docs[0].format == "xlsx" and "Hans Muster" in docs[0].text,
      f"Excel kam nicht durch den Leseprozess: {docs}")
docs = lies_daten(odf("text", "<office:text><text:p>Anna</text:p></office:text>"), "b.odt")
check(docs[0].format == "odt" and docs[0].text == "Anna", f"odt: {docs}")
try:
    lies_daten(b"PK\x03\x04kaputt", "x.pptx")
    check(False, "kaputte .pptx ohne Absage")
except SystemExit as e:
    check(getattr(e, "schluessel", "") == "buero_kaputt",
          f"Absage kam nicht aus dem Leseprozess: {e!r}")
if len(failures) == _v:
    print("   OK   xlsx, odt und eine Absage ueber den Leseprozess")

print("9. Tabellenblaetter mit Kopfzeile: «Bezeichnung: Wert»")
# Gemessen 9.12.2026: «Muster» und «Beispiel» blieben in der Tabellenform
# stehen oder wurden Funktionstitel; als «Name: Muster» wurde alles maskiert.
_v = len(failures)
kopf = ('<sheetData><row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1" t="s"><v>1</v></c>'
        '<c r="C1" t="s"><v>2</v></c></row>'
        '<row r="2"><c r="A2" t="s"><v>3</v></c><c r="B2" t="s"><v>4</v></c>'
        '<c r="C2" s="1"><v>23454</v></c><c r="D2"><v>7</v></c></row>'
        '<row r="3"><c r="A3" t="s"><v>5</v></c><c r="C3" s="1"><v>29556</v></c></row>'
        '</sheetData>')
text, _h = xlsx_zu_text(mappe([("Personal", "visible", kopf)],
                              ["Name", "Vorname", "Geburtsdatum", "Muster", "Hans",
                               "Beispiel"]))
check(text == ("## Personal\nName: Muster\tVorname: Hans\tGeburtsdatum: 18.03.1964\t7\n"
               "Name: Beispiel\tGeburtsdatum: 01.12.1980"),
      f"Excel nicht als «Bezeichnung: Wert»: {text!r}")
# Zwei Spalten sind ein Formular, keine Kopfzeile.
formular, _h = xlsx_zu_text(mappe([("F", "visible",
    '<sheetData><row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1" t="s"><v>1</v></c></row>'
    '<row r="2"><c r="A2" t="s"><v>2</v></c><c r="B2" s="1"><v>23454</v></c></row>'
    '</sheetData>')], ["Name", "Hans Muster", "Geburtsdatum"]))
check(formular == "## F\nName\tHans Muster\nGeburtsdatum\t18.03.1964",
      f"zweispaltiges Formular als Kopfzeile genommen: {formular!r}")
# Eine Zahl in der ersten Zeile: keine Kopfzeile.
zahlen, _h = xlsx_zu_text(mappe([("Z", "visible",
    '<sheetData><row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1" t="s"><v>1</v></c>'
    '<c r="C1"><v>2024</v></c></row><row r="2"><c r="A2"><v>5</v></c><c r="B2"><v>6</v>'
    '</c><c r="C2"><v>7</v></c></row></sheetData>')], ["Umsatz", "Kosten"]))
check(zahlen == "## Z\nUmsatz\tKosten\t2024\n5\t6\t7", f"Zahlenzeile als Kopf: {zahlen!r}")
nur_kopf, _h = xlsx_zu_text(mappe([("K", "visible",
    '<sheetData><row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1" t="s"><v>1</v></c>'
    '<c r="C1" t="s"><v>2</v></c></row></sheetData>')], ["Hans", "Anna", "Peter"]))
check("Hans\tAnna\tPeter" in nur_kopf, f"Kopfzeile ohne Daten verschwunden: {nur_kopf!r}")
ods_kopf = ('<office:spreadsheet><table:table table:name="P"><table:table-row>'
            + "".join(f"<table:table-cell><text:p>{k}</text:p></table:table-cell>"
                      for k in ("Name", "Vorname", "Ort"))
            + '</table:table-row><table:table-row><table:table-cell><text:p>Muster</text:p>'
            '</table:table-cell><table:table-cell table:number-columns-repeated="2">'
            '<text:p>Bern</text:p></table:table-cell></table:table-row>'
            '</table:table></office:spreadsheet>')
text, _h = odf_zu_text(odf("spreadsheet", ods_kopf))
check(text == "## P\nName: Muster\tVorname: Bern\tOrt: Bern",
      f".ods nicht als «Bezeichnung: Wert»: {text!r}")
odt_tab = ('<office:text><table:table><table:table-row>' + "".join(
    f"<table:table-cell><text:p>{k}</text:p></table:table-cell>" for k in ("A", "B", "C"))
    + '</table:table-row><table:table-row><table:table-cell><text:p>x</text:p>'
    '</table:table-cell></table:table-row></table:table></office:text>')
text, _h = odf_zu_text(odf("text", odt_tab))
check(text == "A\tB\tC\nx", f"Tabelle in einem Text umgeformt: {text!r}")
if len(failures) == _v:
    print("   OK   Kopfzeile ab drei Spalten, Formular und Zahlen unberuehrt")

print("10. Bilder in Excel, PowerPoint, OpenDocument: Text erkannt, Fotos gemeldet")
# Seit 3.0.0. Die AHV-Nummer steht nur im Bild; sie muss im Text stehen, unter
# dem Namen des Bilds, und gemeldet werden. Ein leeres Bild (ein Foto) bleibt
# als nicht gelesen gemeldet. Ohne Sprachdaten wie vorher.
_v = len(failures)
from core.dokumente import ocr as _ocr10
try:
    import pymupdf as _pm10
except ImportError:
    _pm10 = None
    print("   (ohne pymupdf: Bilder nicht geprueft)")
if _pm10 is not None and _ocr10.verfuegbar():
    _q10 = _pm10.open()
    _s10 = _q10.new_page(width=300, height=80)
    _s10.insert_text((10, 30), "Ausweis Hans Muster", fontsize=14)
    _s10.insert_text((10, 60), "AHV 756.9217.0769.85", fontsize=14)
    _bild10 = _s10.get_pixmap(dpi=200).tobytes("png")
    _leer10 = _pm10.Pixmap(_pm10.csRGB, _pm10.IRect(0, 0, 60, 40), False)
    _leer10.clear_with(255)
    _leer10 = _leer10.tobytes("png")
    _faelle10 = {
        "Excel": lambda extra: xlsx_zu_text(mappe(
            [("Blatt", "visible", '<sheetData><row r="1"><c r="A1" t="s"><v>0</v></c>'
              '</row></sheetData>')], ["Kunde"], extra=extra)),
        "PowerPoint": lambda extra: pptx_zu_text(praesentation(
            {"rId2": "slide1.xml"}, ["rId2"],
            extra=dict(extra, **{"ppt/slides/slide1.xml": folie(form("Folie"))}))),
        "OpenDocument": lambda extra: odf_zu_text(odf(
            "text", "<office:text><text:p>Brief</text:p></office:text>", extra=extra)),
    }
    _ordner10 = {"Excel": "xl/media/", "PowerPoint": "ppt/media/",
                 "OpenDocument": "Pictures/"}
    for _art10, _lies10 in _faelle10.items():
        _o10 = _ordner10[_art10]
        _t10, _h10 = _lies10({_o10 + "image1.png": _bild10, _o10 + "image2.png": _leer10})
        _k10 = schluessel(_h10)
        check("756.9217.0769.85" in _t10 and "## image1.png" in _t10,
              f"{_art10}: Bildtext fehlt: {_t10!r}")
        check(_k10.get("bilder_gelesen", {}).get("anzahl") == 1,
              f"{_art10}: Hinweis bilder_gelesen fehlt: {_k10}")
        _teile10 = _k10.get("nicht_gelesen_buero", {}).get("teile", [])
        check("t_fotos" in _teile10 and "t_bilder" not in _teile10,
              f"{_art10}: das leere Bild nicht als Foto gemeldet: {_teile10}")
if len(failures) == _v:
    print("   OK   Bildtext unter dem Namen des Bilds, gemeldet, Fotos als nicht gelesen")

print("11. PowerPoint maskiert als Datei, ueber das Woerterbuch (FA-081)")
# Seit 3.0.0. Ein Name, den PowerPoint auf zwei Laeufe verteilt hat, ein
# Telefon in den Notizen, eine Firma nur im Folienmaster, ein Alternativtext,
# ein Kommentar mit Autor, die Eigenschaften und ein Bild mit AHV-Nummer.
_v = len(failures)
from core.dokumente import buero_maske as _bm11
_wb11 = {"[PERSON_1]": "Hans Muster", "[ORG_1]": "Muster AG",
         "[TEL_1]": "079 123 45 67", "[AHV_1]": "756.9217.0769.85"}
_lauf11 = ('<p:sp><p:nvSpPr><p:cNvPr id="3" name="Bild" descr="Foto von Hans Muster"/>'
           '<p:cNvSpPr/><p:nvPr/></p:nvSpPr><p:txBody><a:bodyPr/><a:p>'
           '<a:r><a:rPr b="1"/><a:t>Leitung: Hans </a:t></a:r>'
           '<a:r><a:t>Muster</a:t></a:r></a:p>'
           '<a:p><a:r><a:t>Mustermann bleibt</a:t></a:r></a:p></p:txBody></p:sp>')
_extra11 = {
    "ppt/slides/slide1.xml": folie(_lauf11),
    "ppt/slides/_rels/slide1.xml.rels": rels(
        ("rN", "notesSlide", "../notesSlides/notesSlide1.xml")),
    "ppt/notesSlides/notesSlide1.xml": (
        f'<p:notes xmlns:p="{P}" xmlns:a="{A}"><p:cSld><p:spTree>'
        f'{form("Anrufen: 079 123 45 67", ph="body")}</p:spTree></p:cSld></p:notes>'),
    "ppt/slideMasters/slideMaster1.xml": folie(form("Muster AG, vertraulich")),
    "ppt/commentAuthors.xml": (f'<p:cmAuthorLst xmlns:p="{P}"><p:cmAuthor id="1" '
                               'name="Hans Muster" initials="HM" lastIdx="1" clrIdx="0"/>'
                               '</p:cmAuthorLst>'),
    "ppt/comments/comment1.xml": (f'<p:cmLst xmlns:p="{P}"><p:cm authorId="1" idx="1">'
                                  '<p:text>Bitte Hans Muster fragen</p:text></p:cm></p:cmLst>'),
    "docProps/core.xml": ('<cp:coreProperties xmlns:cp="urn:cp" xmlns:dc="urn:dc">'
                          '<dc:creator>Hans Muster</dc:creator></cp:coreProperties>'),
}
_ocr_da11 = _pm10 is not None and _ocr10.verfuegbar()
if _ocr_da11:
    _extra11["ppt/media/image1.png"] = _bild10
_roh11 = praesentation({"rId2": "slide1.xml"}, ["rId2"], extra=_extra11)
_neu11 = _bm11.maskieren(_roh11, ".pptx", _wb11)
_z11 = zipfile.ZipFile(io.BytesIO(_neu11))
_alles11 = "\n".join(_z11.read(n).decode("utf-8", "replace") for n in _z11.namelist()
                     if n.endswith((".xml", ".rels")))
for _w11 in ("Hans Muster", "Muster AG", "079 123 45 67", '"HM"'):
    check(_w11 not in _alles11, f"{_w11} steht noch in der Datei")
_folie11 = _z11.read("ppt/slides/slide1.xml").decode()
# Der Platzhalter steht in einem eigenen Lauf mit der Formatierung des
# ersten Laufs, schwarz hinterlegt und weiss (seit 3.0.0, `schwarz.py`).
check('<a:rPr b="1"/><a:t>Leitung: </a:t></a:r><a:r><a:rPr b="1"><a:solidFill>'
      '<a:srgbClr val="FFFFFF"/></a:solidFill><a:highlight><a:srgbClr val="000000"/>'
      '</a:highlight></a:rPr><a:t>[PERSON_1]</a:t></a:r>' in _folie11
      and "<a:t></a:t>" in _folie11,
      f"Platzhalter nicht schwarz im ersten, fetten Lauf: {_folie11}")
check("Mustermann bleibt" in _folie11 and 'descr="Foto von [PERSON_1]"' in _folie11,
      f"Wortgrenze oder Alternativtext falsch: {_folie11}")
check(">[ORG_1]</a:t>" in _z11.read("ppt/slideMasters/slideMaster1.xml").decode()
      and ", vertraulich" in _z11.read("ppt/slideMasters/slideMaster1.xml").decode(),
      "Firma im Folienmaster nicht ersetzt")
check('name="MASCHERA" initials="M"' in _z11.read("ppt/commentAuthors.xml").decode(),
      "Kommentarautor nicht ersetzt")
_t11, _ = pptx_zu_text(_neu11)
check("[TEL_1]" in _t11 and "[PERSON_1]" in _t11, f"Lesetext der neuen Datei: {_t11!r}")
if _ocr_da11:
    _y11, _, _b11, _ = _ocr10.bild_lesen(_z11.read("ppt/media/image1.png"), "png")
    _y11.close()
    check("756.9217" not in _b11 and "Muster" not in _b11 and "Ausweis" in _b11,
          f"Bild nicht geschwaerzt: {_b11!r}")
# Ein Wert, den keine Regel ersetzt (hier ein Attribut ohne Maskierung), haelt
# die Nachlese an: keine Datei.
try:
    _bm11._nachlese(_roh11, ".pptx", _wb11)
    check(False, "die Nachlese laesst eine unmaskierte Datei durch")
except SystemExit as _e11:
    check(getattr(_e11, "schluessel", "") == "buero_nachlese", f"falscher Abbruch: {_e11}")
if len(failures) == _v:
    print("   OK   ueber Laeufe, Notizen, Master, Alternativtext, Kommentar, Eigenschaften, "
          "Bild; Wortgrenze; Nachlese")

def _alles(roh: bytes) -> str:
    z = zipfile.ZipFile(io.BytesIO(roh))
    return "\n".join(z.read(n).decode("utf-8", "replace") for n in z.namelist())


def _reste(text: str, werte: tuple[str, ...]) -> list[str]:
    return [w for w in werte if re.search(r"(?<![^\W_])" + re.escape(w) + r"(?![^\W_])",
                                          text)]


print("12. Excel maskiert als Datei (FA-081)")
# Seit 3.0.0. Ein Name auf zwei Laeufe verteilt, eine Zahl und ein Datum als
# Werte, ein Blattname, der ein Wert ist (samt Verweisen in Formeln und Namen),
# eine geteilte Formel mit einem Wert, Kopfzeile, Kommentar mit Autor, Person,
# Berechnungskette.
_v = len(failures)
_wb12 = {"[PERSON_1]": "Hans Muster", "[ORG_1]": "Muster AG", "[TEL_1]": "791234567",
         "[DATE_1]": "18.03.1964"}
_zellen12 = (
    '<sheetData><row r="1">'
    '<c r="A1" t="s"><v>0</v></c><c r="B1"><v>791234567</v></c>'
    '<c r="C1" s="1"><v>23454</v></c>'
    "<c r=\"D1\"><f>'Hans Muster'!B1+0</f><v>791234567</v></c>"
    '<c r="E1" t="s"><v>1</v></c>'
    "<c r=\"G1\" t=\"str\"><f>'Hans Muster'!E1</f><v>Mustermann bleibt</v></c>"
    '<c r="H1"><f t="shared" ref="H1:H2" si="0">LEN("Hans Muster")</f><v>11</v></c>'
    '</row><row r="2"><c r="H2"><f t="shared" si="0"/><v>11</v></c></row></sheetData>'
    '<headerFooter><oddHeader>&amp;LMuster AG</oddHeader></headerFooter>')
_wbteil12 = (f'<workbook xmlns="{S}" xmlns:r="{R}"><workbookPr/><sheets>'
             '<sheet name="Hans Muster" sheetId="1" r:id="rId1"/></sheets>'
             "<definedNames><definedName name=\"Kunde\">'Hans Muster'!$A$1</definedName>"
             '</definedNames></workbook>')
_roh12 = mappe([("Hans Muster", "visible", _zellen12)],
               ["<r><rPr><b/></rPr><t>Hans </t></r><r><t>Muster</t></r>",
                "Mustermann bleibt"], extra={
    "xl/workbook.xml": _wbteil12,
    "xl/_rels/workbook.xml.rels": rels(
        ("rId1", "worksheet", "worksheets/sheet1.xml"),
        ("rS", "sharedStrings", "sharedStrings.xml"), ("rT", "styles", "styles.xml"),
        ("rC", "calcChain", "calcChain.xml")),
    "xl/calcChain.xml": f'<calcChain xmlns="{S}"><c r="D1" i="1"/></calcChain>',
    "[Content_Types].xml": ('<Types xmlns="http://schemas.openxmlformats.org/package/2006/'
                            'content-types"><Override PartName="/xl/calcChain.xml" '
                            'ContentType="x"/></Types>'),
    "xl/comments1.xml": (f'<comments xmlns="{S}"><authors><author>Hans Muster</author>'
                         '</authors><commentList><comment ref="A1" authorId="0"><text>'
                         '<r><t>Bitte Hans </t></r><r><t>Muster fragen</t></r></text>'
                         '</comment></commentList></comments>'),
    "xl/persons/person.xml": ('<personList xmlns="x"><person displayName="Hans Muster" '
                              'id="1" userId="hm" providerId="AD"/></personList>'),
})
from core.dokumente import buero_maske as _bm12
_neu12 = _bm12.maskieren(_roh12, ".xlsx", _wb12)
_a12 = _alles(_neu12)
check(not _reste(_a12, ("Hans Muster", "Muster AG", "791234567", "23454", "Hans", "hm")),
      f"Werte in der Datei: {_reste(_a12, ('Hans Muster', 'Muster AG', '791234567', '23454', 'Hans', 'hm'))}")
_z12 = zipfile.ZipFile(io.BytesIO(_neu12))
_b12 = _z12.read("xl/worksheets/sheet1.xml").decode()
check('<c r="B1" t="inlineStr"><is><t xml:space="preserve">[TEL_1]</t></is></c>' in _b12
      and '<t xml:space="preserve">[DATE_1]</t>' in _b12,
      f"Zahl oder Datum nicht zu Text: {_b12}")
check("<f>'PERSON_1'!E1</f>" in _b12 and "<f" not in _b12.split('r="H1"')[1],
      f"Formeln falsch (umbenannt, geteilte weg): {_b12}")
check("'PERSON_1'!$A$1" in _z12.read("xl/workbook.xml").decode()
      and 'name="PERSON_1"' in _z12.read("xl/workbook.xml").decode(),
      "Blatt oder Name nicht umbenannt")
check("xl/calcChain.xml" not in _z12.namelist() and "calcChain" not in _a12,
      "Berechnungskette oder Verweis darauf noch da")
check("<b/></rPr><t>[PERSON_1]</t>" in _z12.read("xl/sharedStrings.xml").decode(),
      "Platzhalter nicht im ersten, fetten Lauf")
check("<author>MASCHERA</author>" in _a12 and 'displayName="MASCHERA"' in _a12,
      "Autor oder Person nicht ersetzt")
_t12, _ = xlsx_zu_text(_neu12)
check("## PERSON_1" in _t12 and "Mustermann bleibt" in _t12, f"Lesetext: {_t12!r}")
if len(failures) == _v:
    print("   OK   Laeufe, Zahl, Datum, Blattname mit Verweisen, Formeln, Kopfzeile, "
          "Kommentar, Person, Berechnungskette")

print("13. OpenDocument maskiert als Datei (FA-081)")
# Seit 3.0.0. Gemischter Inhalt (ein Name halb in einem span), ein Leerzeichen
# als `text:s`, eine Zahl mit Wert im Attribut, ein Blattname mit Verweis in
# einer Formel und den Einstellungen, ein Kommentar, Fusszeile, Eigenschaften,
# Vorschau- und Ersatzbilder.
_v = len(failures)
_wb13 = {"[PERSON_1]": "Hans Muster", "[ORG_1]": "Muster AG", "[TEL_1]": "791234567",
         "[TEL_2]": "079 123 45 67"}
_ods13 = odf("spreadsheet", (
    '<office:spreadsheet><table:table table:name="Hans Muster"><table:table-row>'
    '<table:table-cell office:value-type="string"><text:p><text:span>Hans</text:span> '
    'Muster</text:p><text:p>Tel 079<text:s/>123 45 67</text:p></table:table-cell>'
    '<table:table-cell office:value-type="float" office:value="791234567">'
    '<text:p>791234567</text:p></table:table-cell>'
    '<table:table-cell office:value-type="string"><text:p>Mustermann bleibt</text:p>'
    '<office:annotation><dc:creator>Hans Muster</dc:creator><text:p>frag Hans Muster'
    '</text:p></office:annotation></table:table-cell>'
    "<table:table-cell table:formula=\"of:=['Hans Muster'.C1]\" office:value-type="
    '"string"><text:p>Mustermann bleibt</text:p></table:table-cell>'
    '</table:table-row></table:table></office:spreadsheet>'), extra={
    "styles.xml": (f'<office:document-styles {ODF_NS}><office:master-styles>'
                   '<style:master-page><style:footer><text:p>Muster AG</text:p>'
                   '</style:footer></style:master-page></office:master-styles>'
                   '</office:document-styles>'),
    "settings.xml": ('<s xmlns:config="urn:c"><config:config-item-map-entry '
                     'config:name="Hans Muster"/><config:config-item config:name='
                     '"ActiveTable">Hans Muster</config:config-item></s>'),
    "meta.xml": ('<m xmlns:meta="urn:m" xmlns:dc="urn:d"><meta:initial-creator>Hans Muster'
                 '</meta:initial-creator><dc:date>2026-01-01</dc:date></m>'),
    "META-INF/manifest.xml": ('<manifest:manifest xmlns:manifest="urn:m"><manifest:file-entry '
                              'manifest:full-path="Thumbnails/thumbnail.png"/>'
                              '</manifest:manifest>'),
    "Thumbnails/thumbnail.png": b"PNG",
    "ObjectReplacements/Object 1": b"Hans Muster",
})
_neu13 = _bm12.maskieren(_ods13, ".ods", _wb13)
_a13 = _alles(_neu13)
check(not _reste(_a13, ("Hans Muster", "Muster AG", "791234567", "079", "Hans")),
      f"Werte in der Datei: {_reste(_a13, ('Hans Muster', 'Muster AG', '791234567', '079', 'Hans'))}")
_z13 = zipfile.ZipFile(io.BytesIO(_neu13))
_c13 = _z13.read("content.xml").decode()
_sw13 = '<text:span text:style-name="MASCHERA_schwarz">'
check(f"<text:span>{_sw13}[PERSON_1]</text:span></text:span></text:p>" in _c13
      and f"<text:p>Tel {_sw13}[TEL_2]</text:span></text:p>" in _c13
      and 's:name="MASCHERA_schwarz" s:family="text"><s:text-properties '
          'f:background-color="#000000"' in _c13,
      f"gemischter Inhalt falsch ersetzt: {_c13}")
check(f'office:value-type="string"><text:p>{_sw13}[TEL_1]' in _c13 and "office:value=" not in _c13,
      f"Zahl nicht zu Text: {_c13}")
check('table:name="PERSON_1"' in _c13 and "of:=[&apos;PERSON_1&apos;.C1]" in _c13,
      f"Blatt oder Formel nicht umbenannt: {_c13}")
check("<dc:creator>MASCHERA</dc:creator>" in _c13 and "2026-01-01" in _a13,
      "Kommentarautor ersetzt, Datum der Eigenschaften behalten")
check("ActiveTable\">PERSON_1<" in _a13 and 'config:name="PERSON_1"' in _a13,
      "Einstellungen nicht umbenannt")
check(not any(n.startswith(("Thumbnails/", "ObjectReplacements/")) for n in _z13.namelist())
      and "Thumbnails" not in _z13.read("META-INF/manifest.xml").decode(),
      "Vorschau- oder Ersatzbild noch da")
check(_z13.namelist()[0] == "mimetype", "mimetype nicht mehr zuerst")
# Die Nachlese haelt an, wenn etwas nicht ersetzt wurde.
try:
    _bm12._nachlese(_ods13, ".ods", _wb13)
    check(False, "die Nachlese laesst eine unmaskierte Datei durch")
except SystemExit as _e13:
    check(getattr(_e13, "schluessel", "") == "buero_nachlese", f"falscher Abbruch: {_e13}")
if len(failures) == _v:
    print("   OK   gemischter Inhalt, text:s, Zahl samt Attribut, Blattname in Formel und "
          "Einstellungen, Kommentar, Fusszeile, Eigenschaften, Vorschaubilder, Nachlese")

print("14. Umbruch mitten im Wert, alte Formularfelder (VML)")
# Seit 3.0.0. Der Lesetext zeigt einen Umbruch in einer Zelle als Leerzeichen;
# in der Datei steht er als Zeilenumbruch, in OpenDocument als zweiter Absatz.
# Ein Formularfeld in Excel (VML, mit `<br>` ohne Schluss wie in HTML) traegt
# eigenen Text: gelesen, maskiert und in der Nachlese geprueft.
_v = len(failures)
_wb14 = {"[PERSON_1]": "Anna Beispiel", "[PERSON_2]": "Carla Probe"}
_vml14 = ('<xml xmlns:v="urn:schemas-microsoft-com:vml" xmlns:o="urn:schemas-'
          'microsoft-com:office:office" xmlns:x="urn:schemas-microsoft-com:office:excel">'
          '<v:shape id="_x0000_s1025" alt="Carla Probe"><v:textbox><div style="text-align:left">'
          '<font face="Tahoma">Carla<br>Probe</font><font> bitte</font></div></v:textbox>'
          '<x:ClientData ObjectType="Checkbox"><x:Anchor>1, 15, 0, 2, 3, 15, 3, 16</x:Anchor>'
          '</x:ClientData></v:shape></xml>')
_roh14 = mappe([("Blatt", "visible",
                 '<sheetData><row r="1"><c r="A1" t="inlineStr"><is><t>Anna\nBeispiel</t>'
                 '</is></c></row></sheetData><legacyDrawing r:id="rV"/>')], [], extra={
    "xl/worksheets/_rels/sheet1.xml.rels": rels(
        ("rV", "vmlDrawing", "../drawings/vmlDrawing1.vml")),
    "xl/drawings/vmlDrawing1.vml": _vml14,
})
_t14, _ = xlsx_zu_text(_roh14)
check("Anna Beispiel" in _t14 and "Carla Probe bitte" in _t14,
      f"Lesetext ohne Zelle mit Umbruch oder Formularfeld: {_t14!r}")
_neu14 = _bm12.maskieren(_roh14, ".xlsx", _wb14)
_a14 = _alles(_neu14)
check(not _reste(_a14, ("Anna", "Beispiel", "Carla", "Probe")),
      f"Werte in der Datei: {_reste(_a14, ('Anna', 'Beispiel', 'Carla', 'Probe'))}")
_z14 = zipfile.ZipFile(io.BytesIO(_neu14))
_v14 = _z14.read("xl/drawings/vmlDrawing1.vml").decode()
check("<font face=\"Tahoma\">[PERSON_2]</font><font> bitte</font>" in _v14
      and 'alt="[PERSON_2]"' in _v14 and "1, 15, 0, 2, 3, 15, 3, 16" in _v14,
      f"Formularfeld falsch maskiert: {_v14}")
_ods14 = odf("spreadsheet", (
    '<office:spreadsheet><table:table table:name="T"><table:table-row>'
    '<table:table-cell office:value-type="string"><text:p>Anna</text:p>'
    '<text:p>Beispiel</text:p></table:table-cell></table:table-row></table:table>'
    '</office:spreadsheet>'))
_a14o = _alles(_bm12.maskieren(_ods14, ".ods", _wb14))
check(not _reste(_a14o, ("Anna", "Beispiel")) and "MASCHERA_schwarz\">[PERSON_1]</text:span></text:p>" in _a14o,
      f"Zelle mit zwei Absaetzen: {_reste(_a14o, ('Anna', 'Beispiel'))}")
if len(failures) == _v:
    print("   OK   Umbruch in Excel-Zelle und ODS-Zelle, Formularfeld gelesen und maskiert")

print("\n15. Ohne Tags: echt geschwaerzt, fester Block, schwarz auf Schwarz")
# Seit 3.0.0 (Haekchen «Tags» in 02, `tags=0` an `/api/dokument`). Statt des
# Platzhalters steht ein fester Block, gleich lang fuer jeden Wert; Schrift
# schwarz statt weiss, damit er ein Balken ist. Kein Platzhalter bleibt
# lesbar, sonst liesse sich die Datei doch zuordnen.
_v = len(failures)
from core.dokumente import schwarz as _sw15
_PH15 = re.compile(r"\[[A-Z0-9_]+_\d+[a-z]*\]")
with _sw15.ohne_tags():
    _p15 = _alles(_bm11.maskieren(_roh11, ".pptx", _wb11))
    _x15 = _alles(_bm12.maskieren(_roh12, ".xlsx", _wb12))
    _o15 = _alles(_bm12.maskieren(_ods13, ".ods", _wb13))
check(_sw15.tags(), "der Schalter steht nach `ohne_tags` nicht wieder auf Tags")
# Je Auftrag, nicht je Prozess: ein zweiter Faden merkt nichts davon (seit 3.1.0).
_neben15: list[bool] = []
with _sw15.ohne_tags():
    _faden15 = threading.Thread(target=lambda: _neben15.append(_sw15.tags()))
    _faden15.start()
    _faden15.join()
check(_neben15 == [True], "der Schalter gilt auch fuer einen fremden Auftrag")
for _n15, _a15, _w15 in (("PowerPoint", _p15, ("Hans Muster", "Muster AG")),
                         ("Excel", _x15, ("Hans Muster",)),
                         ("OpenDocument", _o15, ("Hans Muster", "Muster AG"))):
    check(not _PH15.search(_a15), f"{_n15}: Platzhalter lesbar: {_PH15.findall(_a15)[:3]}")
    check(_sw15.BLOCK in _a15, f"{_n15}: kein Block in der Datei")
    check(not _reste(_a15, _w15), f"{_n15}: Werte in der Datei: {_reste(_a15, _w15)}")
check('<a:solidFill><a:srgbClr val="000000"/></a:solidFill><a:highlight>'
      '<a:srgbClr val="000000"/></a:highlight></a:rPr><a:t>' + _sw15.BLOCK in _p15
      and 'val="FFFFFF"' not in _p15,
      "PowerPoint: der Block ist nicht schwarz auf Schwarz")
check('f:background-color="#000000" f:color="#000000"' in _o15
      and '#ffffff' not in _o15, "OpenDocument: die Vorlage ist nicht schwarz auf Schwarz")
check(f'name="{_sw15.BLOCK}"' in _x15, "Excel: das Blatt traegt nicht den Block als Namen")
if len(failures) == _v:
    print("   OK   PowerPoint, Excel, OpenDocument: Block statt Platzhalter, kein Wert")

print("\n16. Werte in Nebenstellen: Attribute, Vorlage, Benutzerfeld; Nachlese unabhaengig")
# Gegenpruefung 12.12.2026 (G4): Folienname, Vorlage in den Eigenschaften und
# Benutzerfeld in OpenDocument behielten den Wert, und die Nachlese sah es
# nicht, weil sie denselben Maskierer noch einmal laufen liess.
_v = len(failures)
from core.dokumente import bildangaben as _ba16
from core.dokumente import docx_maske as _dm16
from core.dokumente import karte as _kt16
from core.dokumente import paketmaske as _pk16
_wb16 = {"[FULLNAME_1]": "Lukas Brülhart", "[PHONE_1]": "079 412 88 31"}
_p16 = praesentation({"rId2": "slide1.xml"}, ["rId2"], extra={
    "ppt/slides/slide1.xml": folie(form("Bericht")).replace(
        "<p:cSld>", '<p:cSld name="Folie Lukas Brülhart">'),
    "docProps/app.xml": ('<Properties xmlns="urn:x"><Template>Vorlage Lukas Brülhart.potx'
                         '</Template><AppVersion>16.0000</AppVersion></Properties>'),
    "docProps/custom.xml": ('<Properties xmlns="urn:c"><property pid="2" '
                            'name="Kunde Lukas Brülhart"><v>x</v></property></Properties>')})
_a16 = _alles(_bm12.maskieren(_p16, ".pptx", _wb16))
check(not _reste(_a16, ("Brülhart",)), f"PowerPoint: Wert in Nebenstelle: {_reste(_a16, ('Brülhart',))}")
check('name="Folie [FULLNAME_1]"' in _a16 and "16.0000" in _a16,
      "PowerPoint: Folienname nicht ersetzt oder Programmversion verloren")
_o16 = odf("text", '<office:text><text:user-field-decls><text:user-field-decl '
           'office:value-type="string" office:string-value="x" text:name="Kunde Lukas Brülhart"/>'
           '</text:user-field-decls><text:p>Telefon 079 412 88 31, <text:date '
           'text:date-value="2026-12-12T10:00:00">Freitag</text:date></text:p></office:text>',
           extra={"meta.xml": ('<office:document-meta xmlns:office="urn:o" xmlns:meta="urn:m">'
                               '<meta:user-defined meta:name="Lukas Brülhart">x</meta:user-defined>'
                               '<meta:creation-date>2026-12-12T10:00:00</meta:creation-date>'
                               '</office:document-meta>')})
_ao16 = _alles(_bm12.maskieren(_o16, ".odt", {**_wb16, "[BUILDINGNUM_1]": "12"}))
check(not _reste(_ao16, ("Brülhart", "412 88")), f"OpenDocument: {_reste(_ao16, ('Brülhart', '412 88'))}")
check('text:date-value="2026-12-12T10:00:00"' in _ao16,
      "OpenDocument: Datum zerstoert (Wert «12» in einem Attribut ersetzt)")
# Die Nachlese allein: ein Wert in einem Attribut, das kein Maskierer kennt.
_z16 = zipbau({"word/document.xml": '<w:x xmlns:w="urn:w" w:frei="an Lukas Brülhart"/>',
               "docProps/core.xml": '<c xmlns:dc="urn:d"><dc:created>2026-12-12</dc:created></c>'})
check(absage(_pk16.gesamtnachlese, _z16, _wb16, "x") == "x",
      "Nachlese sieht einen Wert in einem unbekannten Attribut nicht")
# Die Absage nennt Platzhalter und Teil, nie den Wert (seit 3.0.0-test.24,
# Rueckmeldung 14.12.2026: ohne die Datei war nicht zu finden, was blieb).
try:
    _pk16.gesamtnachlese(_z16, _wb16, "x")
    _w16: dict = {}  # type: ignore[type-arg]
except SystemExit as _e16:
    _w16 = getattr(_e16, "werte", {}) or {}
check(_w16.get("teil") == "word/document.xml" and _w16.get("platzhalter") in
      {k.strip("[]") for k in _wb16}, f"Nachlese ohne Platzhalter und Teil: {_w16}")
check(not any(v in str(_w16) for v in _wb16.values()), f"Nachlese traegt den Wert: {_w16}")
check(absage(_pk16.gesamtnachlese, zipbau({"a.xml": "<a><b>Lukas</b><b>Brülhart</b></a>"}),
             _wb16, "x") == "",
      "Nachlese meldet zwei getrennte Elemente als einen Wert")
check(absage(_pk16.gesamtnachlese, zipbau({"w.xml": '<w:p xmlns:w="urn:w"><w:r><w:t>Lukas'
                                                    '</w:t></w:r><w:r><w:t> Brülhart</w:t>'
                                                    '</w:r></w:p>'}), _wb16, "x") == "x",
      "Nachlese sieht einen Wert ueber zwei Laeufe nicht")
check(absage(_pk16.gesamtnachlese, _z16, {"[N_1]": "12"}, "x",
             _pk16._EIGENSCHAFT_BLEIBT) == "",
      "Nachlese weist ein Datum in den Eigenschaften wegen einer Hausnummer ab")
if len(failures) == _v:
    print("   OK   Folienname, Vorlage, eigene Eigenschaft, Benutzerfeld; Nachlese ohne Maskierer")

print("\n17. Bilder ohne Treffer: ohne EXIF, Text und Kommentar, Bildpunkte gleich")
# Gegenpruefung 12.12.2026 (G5): ein Foto ohne erkannten Text kam mit Kamera,
# Ort, Zeit und Urheber unveraendert in die maskierte Datei.
_v = len(failures)
import zlib as _zl17

import pymupdf as _pm17
_px17 = _pm17.Pixmap(_pm17.csRGB, _pm17.IRect(0, 0, 40, 30), False)
_px17.set_rect(_px17.irect, (200, 100, 50))
_j0, _g0 = _px17.tobytes("jpeg"), _px17.tobytes("png")
_app1 = b"Exif\0\0Artist Lukas Bruelhart GPS 46.9"
_kom = b"Lukas Bruelhart"
_j17 = (_j0[:2] + b"\xff\xe1" + (len(_app1) + 2).to_bytes(2, "big") + _app1
        + b"\xff\xfe" + (len(_kom) + 2).to_bytes(2, "big") + _kom + _j0[2:])
_t17 = b"tEXtAuthor\0Lukas Bruelhart"
_g17 = (_g0[:33] + (len(_t17) - 4).to_bytes(4, "big") + _t17
        + _zl17.crc32(_t17).to_bytes(4, "big") + _g0[33:])
for _n, _roh, _sauber in (("JPEG", _j17, _j0), ("PNG", _g17, _g0)):
    _neu = _ba16.angaben_entfernen(_roh)
    check(_neu == _sauber, f"{_n}: Angaben nicht entfernt oder Bild veraendert")
check(_ba16.angaben_entfernen(b"\xff\xd8\xff\xe1\x00") == b"\xff\xd8\xff\xe1\x00",
      "kaputtes JPEG nicht unveraendert zurueck")


def _medien17(datei: bytes) -> bytes:
    with zipfile.ZipFile(io.BytesIO(datei)) as z:
        return b"".join(z.read(n) for n in z.namelist()
                        if n.lower().endswith((".png", ".jpg", ".jpeg")))


_pp17 = praesentation({"rId2": "slide1.xml"}, ["rId2"], extra={
    "ppt/slides/slide1.xml": folie(form("Bericht")),
    "ppt/media/image1.jpeg": _j17, "ppt/media/image2.png": _g17})
_mp17 = _medien17(_bm12.maskieren(_pp17, ".pptx", _wb16))
check(b"Bruelhart" not in _mp17 and _j0 in _mp17 and _g0 in _mp17,
      "PowerPoint: Bildangaben in der maskierten Datei")
_od17 = odf("text", "<office:text><text:p>Bericht</text:p></office:text>",
            extra={"Pictures/foto.jpg": _j17})
_mo17 = _medien17(_bm12.maskieren(_od17, ".odt", _wb16))
check(b"Bruelhart" not in _mo17 and _j0 in _mo17, "OpenDocument: Bildangaben in der maskierten Datei")
_wd17 = zipbau({"word/document.xml": ('<w:document xmlns:w="http://schemas.openxmlformats.org/'
                                      'wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>Bericht'
                                      '</w:t></w:r></w:p></w:body></w:document>'),
                "word/media/image1.jpeg": _j17, "word/media/image2.png": _g17})
_mw17 = _medien17(_dm16.schreiben(_wd17, [], "x.docx", _wb16)[0])
check(b"Bruelhart" not in _mw17 and _j0 in _mw17 and _g0 in _mw17,
      "Word: Bildangaben in der maskierten Datei")
if len(failures) == _v:
    print("   OK   JPEG und PNG in Word, PowerPoint, OpenDocument ohne Angaben, Bildpunkte gleich")

print("\n18. Eigenschaften bleiben gueltig: Zahlen, Ja/Nein und Daten nie leer")
# Rueckmeldung 15.12.2026: eine maskierte PowerPoint-Vorlage liess sich nicht
# mehr oeffnen. `Slides`, `Notes`, die `vt:i4` in `HeadingPairs` und
# `lastPrinted` standen leer da, und ein leerer Zahlen- oder Datumswert ist
# ungueltig. Word fiel nicht auf, weil seine Zaehler auf der Liste standen.
_v = len(failures)
_VT18 = "http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes"
_p18 = praesentation({"rId2": "slide1.xml"}, ["rId2"], extra={
    "ppt/slides/slide1.xml": folie(form("Bericht Lukas Brülhart")),
    "docProps/app.xml": (f'<Properties xmlns="urn:x" xmlns:vt="{_VT18}"><Slides>1</Slides>'
                         '<Notes>0</Notes><HiddenSlides>0</HiddenSlides><MMClips>0</MMClips>'
                         '<HeadingPairs><vt:vector size="2" baseType="variant"><vt:variant>'
                         '<vt:lpstr>Folientitel</vt:lpstr></vt:variant><vt:variant><vt:i4>1'
                         '</vt:i4></vt:variant></vt:vector></HeadingPairs><TitlesOfParts>'
                         '<vt:vector size="1" baseType="lpstr"><vt:lpstr>Lukas Brülhart'
                         '</vt:lpstr></vt:vector></TitlesOfParts></Properties>'),
    "docProps/core.xml": ('<cp:coreProperties xmlns:cp="urn:cp" xmlns:dc="urn:dc">'
                          '<dc:creator>Lukas Brülhart</dc:creator><cp:lastPrinted>'
                          '2026-03-19T09:06:22Z</cp:lastPrinted></cp:coreProperties>'),
    "docProps/custom.xml": (f'<Properties xmlns="urn:c" xmlns:vt="{_VT18}">'
                            '<property pid="2" name="Nummer"><vt:i4>412</vt:i4></property>'
                            '<property pid="3" name="Frei"><vt:bool>true</vt:bool></property>'
                            '<property pid="4" name="Am"><vt:filetime>2026-03-19T09:06:22Z'
                            '</vt:filetime></property><property pid="5" name="Wer"><vt:lpwstr>'
                            'Lukas Brülhart</vt:lpwstr></property></Properties>')})
for _tags18 in (True, False):
    _sw15.tags_setzen(_tags18)
    _z18 = zipfile.ZipFile(io.BytesIO(_bm12.maskieren(_p18, ".pptx", _wb16)))
    _app18 = _z18.read("docProps/app.xml").decode()
    _core18 = _z18.read("docProps/core.xml").decode()
    _cust18 = _z18.read("docProps/custom.xml").decode()
    for _n18 in ("Slides", "Notes", "HiddenSlides", "MMClips"):
        check(re.search(rf"<{_n18}>\d+</{_n18}>", _app18), f"app.xml: {_n18} leer oder fehlt")
    check("<vt:i4>1</vt:i4>" in _app18, "app.xml: Zahl in HeadingPairs leer")
    check(re.search(r"<cp:lastPrinted>\d{4}-\d\d-\d\dT[^<]+</cp:lastPrinted>", _core18),
          "core.xml: lastPrinted leer")
    check("<vt:i4>0</vt:i4>" in _cust18 and "<vt:bool>false</vt:bool>" in _cust18
          and "<vt:filetime>1970-01-01T00:00:00Z</vt:filetime>" in _cust18,
          f"custom.xml: Zahl, Ja/Nein oder Datum nicht neutral: {_cust18[-400:]}")
    check("412" not in _cust18 and "Brülhart" not in _app18 + _core18 + _cust18,
          "Eigenschaften tragen noch einen Wert")
_sw15.tags_setzen(True)
# OpenDocument: eigene Eigenschaften mit Typ.
_o18 = odf("text", "<office:text><text:p>Bericht</text:p></office:text>", extra={
    "meta.xml": ('<office:document-meta xmlns:office="urn:o" xmlns:meta="urn:m">'
                 '<office:meta><meta:user-defined meta:name="Nr" meta:value-type="float">'
                 '412</meta:user-defined><meta:user-defined meta:name="Am" '
                 'meta:value-type="date">2026-03-19</meta:user-defined></office:meta>'
                 '</office:document-meta>')})
_m18 = zipfile.ZipFile(io.BytesIO(_bm12.maskieren(_o18, ".odt", _wb16))).read("meta.xml").decode()
check('meta:value-type="float">0<' in _m18 and 'meta:value-type="date">1970-01-01<' in _m18,
      f"meta.xml: typisierte Eigenschaft leer: {_m18}")
if len(failures) == _v:
    print("   OK   Zaehler bleiben, eigene Zahlen, Ja/Nein und Daten neutral, kein Wert")

print("19. Master, Kopf- und Fusszeilen: gelesen, also auch in der Datei ersetzt")
_v = len(failures)
# Bis 3.0.0-test.32 wurden sie nur gemeldet: ein Amtsname, der allein im
# Folienmaster oder in der Kopfzeile stand, kam nie ins Woerterbuch und blieb
# in der maskierten Datei stehen (Meldung vom 17.12.2026).
_p19 = praesentation({"r1": "slide1.xml"}, ["r1"], extra={
    "ppt/slides/slide1.xml": folie(form("Rueckblick")),
    "ppt/slideMasters/slideMaster1.xml": folie(
        form("Bundesamt Muster") + form("Fachbereich Beispiel, intern", ph="ftr"))})
_t19, _ = pptx_zu_text(_p19)
_x19 = mappe([("Blatt", "visible", '<sheetData/><headerFooter><oddHeader>'
               '&amp;LBundesamt Muster&amp;R&amp;"Arial,Fett"Seite &amp;P'
               '</oddHeader></headerFooter>')], [])
_tx19, _ = xlsx_zu_text(_x19)
_wb19 = {"[ORG_1]": "Bundesamt Muster", "[ORG_2]": "Fachbereich Beispiel"}
check("Bundesamt Muster" in _t19 and "Fachbereich Beispiel, intern" in _t19
      and "Bundesamt Muster" in _tx19, f"nicht gelesen: {_t19!r} {_tx19!r}")
_np19 = _alles(_bm12.maskieren(_p19, ".pptx", _wb19))
_nx19 = _alles(_bm12.maskieren(_x19, ".xlsx", _wb19))
check(not _reste(_np19, ("Bundesamt Muster", "Fachbereich Beispiel"))
      and ">[ORG_2]</a:t>" in _np19 and ", intern</a:t>" in _np19,
      f"PowerPoint-Master nicht ersetzt: {_reste(_np19, ('Bundesamt Muster',))}")
check("Bundesamt Muster" not in _nx19
      and '&amp;L[ORG_1]&amp;R&amp;"Arial,Fett"Seite &amp;P' in _nx19,
      f"Excel-Kopfzeile nicht ersetzt oder Codes verloren: {_nx19[-300:]}")
if len(failures) == _v:
    print("   OK   Folienmaster und Excel-Kopfzeile gelesen und in der Datei ersetzt")

print("20. Vorlagen: gelesen wie ihr Format, maskiert als Vorlage")
_v = len(failures)
from core.dokumente import ALLE as _alle20
for _e20 in (".dotx", ".xltx", ".xltm", ".potx", ".ott", ".ots", ".otp"):
    check(_e20 in _alle20, f"{_e20} wird nicht gelesen")
_vorlage20 = _p19
_d20 = lies_daten(_vorlage20, "eingabe.potx")
check(len(_d20) == 1 and "Bundesamt Muster" in _d20[0].text,
      f"Vorlage nicht gelesen: {_d20}")
_n20 = _bm12.maskieren(_vorlage20, ".potx", _wb19)
check("Bundesamt Muster" not in _alles(_n20)
      and sorted(zipfile.ZipFile(io.BytesIO(_n20)).namelist())
      == sorted(zipfile.ZipFile(io.BytesIO(_vorlage20)).namelist()),
      "Vorlage nicht maskiert oder Teile veraendert")
if len(failures) == _v:
    print("   OK   sieben Vorlagenendungen; POTX gelesen und als Vorlage maskiert")

print("21. Logo als SVG mit PNG daneben: das geschwaerzte PNG wird gezeigt")
# Meldung 18.12.2026: das Logo einer .potx blieb stehen. Office zeigt das SVG
# und haelt das PNG nur als Ersatz; geschwaerzt wurde das PNG. Jetzt verliert
# das SVG seinen Verweis und wird geleert. Ein Bild ohne Treffer behaelt sein
# SVG.
_v = len(failures)
if _ocr_da11:
    _SVG21 = "http://schemas.microsoft.com/office/drawing/2016/SVG/main"
    _R21 = R

    def _bild21(nr: int, png: str, svg: str) -> str:
        return (f'<p:pic><p:nvPicPr><p:cNvPr id="{nr}" name="Logo{nr}"/><p:cNvPicPr/>'
                f'<p:nvPr/></p:nvPicPr><p:blipFill><a:blip r:embed="{png}"><a:extLst>'
                '<a:ext uri="{96DAC541-7B7A-43D3-8B79-37D633B846F1}">'
                f'<asvg:svgBlip xmlns:asvg="{_SVG21}" r:embed="{svg}"/></a:ext>'
                '</a:extLst></a:blip></p:blipFill></p:pic>')
    _svg21 = (b'<svg xmlns="http://www.w3.org/2000/svg"><text x="1" y="9">'
              b'Muster AG</text></svg>')
    # Das zweite Bild ist ohne Treffer, also auch sein SVG: ein Wert darin
    # gaebe seit 3.0.0 eine Warnung der Nachlese (Punkt 22).
    _svg21b = b'<svg xmlns="http://www.w3.org/2000/svg"><text x="1" y="9">Logo</text></svg>'
    _roh21 = praesentation({"rId2": "slide1.xml"}, ["rId2"], extra={
        "ppt/slideMasters/slideMaster1.xml": folie(
            _bild21(5, "rA", "rB") + _bild21(6, "rC", "rD")),
        "ppt/slideMasters/_rels/slideMaster1.xml.rels": rels(
            ("rA", "image", "../media/image1.png"), ("rB", "image", "../media/image2.svg"),
            ("rC", "image", "../media/image3.png"), ("rD", "image", "../media/image4.svg")),
        "ppt/slides/slide1.xml": folie(form("Folie")),
        "ppt/media/image1.png": _bild10, "ppt/media/image2.svg": _svg21,
        "ppt/media/image3.png": _leer10, "ppt/media/image4.svg": _svg21b})
    _z21 = zipfile.ZipFile(io.BytesIO(_bm11.maskieren(_roh21, ".potx", _wb11)))
    _m21 = _z21.read("ppt/slideMasters/slideMaster1.xml").decode()
    check('r:embed="rB"' not in _m21 and 'r:embed="rD"' in _m21
          and 'r:embed="rA"' in _m21,
          f"SVG neben dem geschwaerzten Bild noch verknuepft: {_m21}")
    check(b"Muster" not in _z21.read("ppt/media/image2.svg")
          and _z21.read("ppt/media/image4.svg") == _svg21b,
          "das SVG neben dem geschwaerzten Bild nicht geleert, oder das andere veraendert")
    if len(failures) == _v:
        print("   OK   SVG ausgeklinkt und geleert, Bild ohne Treffer unberuehrt")
else:
    print("   (ohne Texterkennung nicht geprueft)")

print("22. Excel-Kopfzeile mit Farbcode; Text in einem SVG wird ersetzt und nachgelesen")
# Gegenlese vor 3.0.0 (R1): `&KFF0000` und `&K01+000` wurden als `&K`
# gelesen, die Ziffern klebten am Wert, und «FF0000Hans» blieb stehen, ohne
# Warnung. (R3): ein SVG ohne geschwaerztes Ersatzbild wurde nie nachgelesen.
_v = len(failures)
from core.dokumente import nachlese as _nl22
_wb22 = {"[FULLNAME_1]": "Hans Muster"}
for _code22 in ("&amp;KFF0000", "&amp;K01+000", "&amp;K1F4e8C"):
    _x22 = mappe([("Blatt", "visible", '<sheetData/><headerFooter><oddHeader>'
                   f'&amp;L{_code22}Hans Muster</oddHeader></headerFooter>')], [])
    _tx22, _ = xlsx_zu_text(_x22)
    check("FF0000" not in _tx22 and "+000" not in _tx22 and "Hans Muster" in _tx22,
          f"Farbcode im Lesetext: {_tx22[-60:]!r}")
    _n22 = _alles(_bm12.maskieren(_x22, ".xlsx", _wb22))
    check("Hans Muster" not in _n22 and f"&amp;L{_code22}[FULLNAME_1]" in _n22,
          f"Kopfzeile mit {_code22} nicht ersetzt: {_n22[-200:]}")
# Seit 3.1.0 (Gm-G5): ein Wert in einem Textknoten des SVG wird ersetzt,
# einer ueber zwei Knoten verteilt bleibt und wird weiter gemeldet.
_svg22 = (b'<svg xmlns="http://www.w3.org/2000/svg"><text>Brief an Hans Muster'
          b' &amp; Co</text><path d="M 12 12"/></svg>')
_svg22b = (b'<svg xmlns="http://www.w3.org/2000/svg"><text><tspan>Hans</tspan>'
           b'<tspan> Muster</tspan></text></svg>')
_p22 = praesentation({"r1": "slide1.xml"}, ["r1"], extra={
    "ppt/slides/slide1.xml": folie(form("Rueckblick")),
    "ppt/media/image9.svg": _svg22, "ppt/media/image8.svg": _svg22b})
with _nl22.melden() as _rest22:
    _z22 = zipfile.ZipFile(io.BytesIO(_bm12.maskieren(_p22, ".pptx", _wb22)))
_s22 = _z22.read("ppt/media/image9.svg")
check(b"Hans" not in _s22 and b"[FULLNAME_1] &amp; Co" in _s22 and b'd="M 12 12"' in _s22,
      f"Wert im SVG nicht ersetzt oder Pfad veraendert: {_s22!r}")
check(not any(r["werte"].get("teil") == "ppt/media/image9.svg" for r in _rest22),
      f"ersetzter Wert trotzdem gemeldet: {_rest22}")
check(any(r["werte"].get("teil") == "ppt/media/image8.svg" for r in _rest22),
      f"verteilter Wert im SVG nicht gemeldet: {_rest22}")
if len(failures) == _v:
    print("   OK   drei Farbcodes ersetzt; Wert im SVG ersetzt, verteilter gemeldet")

print("23. Kommentare, Links mit %20, lange Nummern in Attributen, Formeln in Gueltigkeit")
# Gegenpruefung Gemini 20.12.2026 (G4, G5): ein Name in einem XML-Kommentar
# und in einem Link mit `%20` blieb still stehen, eine AHV-Nummer am Stueck
# in einem Attribut auch; in Excel standen Namen in `formula1` und in einer
# bedingten Formatierung (dort mit Warnung).
_v = len(failures)
_wb23 = {"[FULLNAME_1]": "Hans Muster", "[AHVN13_1]": "7569217076985"}
_p23 = praesentation({"rId2": "slide1.xml"}, ["rId2"], extra={
    "ppt/slides/slide1.xml": folie(form("Bericht")).replace(
        "<p:cSld>", '<!-- Interner Kommentar: Hans Muster --><p:cSld name="7569217076985">'),
    "ppt/slides/_rels/slide1.xml.rels": (
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId9" Type="http://schemas.openxmlformats.org/officeDocument/2006/'
        'relationships/hyperlink" Target="https://example.ch/akte/Hans%20Muster/%C3%A4rzte" '
        'TargetMode="External"/></Relationships>')})
_a23 = _alles(_bm12.maskieren(_p23, ".pptx", _wb23))
check(not _reste(_a23, ("Muster", "7569217076985")) and "<!--" not in _a23,
      f"PowerPoint: Kommentar, Link oder Nummer: {_reste(_a23, ('Muster', '7569217076985'))}")
check("akte/%5BFULLNAME_1%5D/%C3%A4rzte" in _a23 and "Hans%20" not in _a23,
      f"Link nicht sauber wieder verschluesselt: {_a23[_a23.find('akte/'):][:40]!r}")
check(_kt16._ist_zahl("12") and _kt16._ist_zahl("12192000")
      and not _kt16._ist_zahl("0793456789"), "Grenze fuer kurze Zahlen verschoben")
_x23 = mappe([("Blatt", "visible", '<sheetData/><conditionalFormatting sqref="A1"><cfRule '
               'type="expression" priority="1"><formula>A1="Hans Muster"</formula></cfRule>'
               '</conditionalFormatting><dataValidations count="1"><dataValidation type="list" '
               'sqref="B1"><formula1>"Hans Muster,Andere"</formula1></dataValidation>'
               '</dataValidations>')], [])
_ax23 = _alles(_bm12.maskieren(_x23, ".xlsx", _wb23))
check(not _reste(_ax23, ("Muster",)) and "[FULLNAME_1],Andere" in _ax23,
      f"Excel: Name in Gueltigkeit oder bedingter Formatierung: {_reste(_ax23, ('Muster',))}")
# Word: die Vorlage behaelt nur die Endung, nicht den Namen der Akte.
_wd23 = zipbau({"word/document.xml": ('<w:document xmlns:w="http://schemas.openxmlformats.org/'
                                      'wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>Bericht'
                                      '</w:t></w:r></w:p></w:body></w:document>'),
                "word/_rels/settings.xml.rels": (
                    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/'
                    'relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.'
                    'org/officeDocument/2006/relationships/attachedTemplate" Target="file:///C:/'
                    'Akten/Brief_Hans_Muster.dotm" TargetMode="External"/></Relationships>'),
                "word/settings.xml": '<w:settings xmlns:w="urn:w"/>'})
_aw23 = _alles(_dm16.schreiben(_wd23, [], "x.docx", _wb23)[0])
check('Target="Vorlage.dotm"' in _aw23 and "Muster" not in _aw23,
      f"Word: Vorlage: {_aw23[_aw23.find('Target='):][:40]!r}")
# Die Nachlese allein sieht beide Stellen, auch ohne Maskierer.
check(absage(_pk16.gesamtnachlese, zipbau({"a.xml": "<a><!-- an Hans Muster --></a>"}),
             _wb23, "x") == "x", "Nachlese sieht einen Wert im Kommentar nicht")
check(absage(_pk16.gesamtnachlese, zipbau({"a.rels": '<R><L T="https://x.ch/Hans%20Muster"/></R>'}),
             _wb23, "x") == "x", "Nachlese sieht einen Wert mit %20 nicht")
check(absage(_pk16.gesamtnachlese, zipbau({"a.xml": '<a b="7569217076985"/>'}),
             _wb23, "x") == "x", "Nachlese sieht eine AHV-Nummer am Stueck nicht")
if len(failures) == _v:
    print("   OK   Kommentar weg, Link ersetzt und verschluesselt, Nummer ersetzt, Formeln ersetzt; "
          "Nachlese sieht alle drei")

print("24. Excel: Lautschrift (rPh) haengt sich nicht an den Zellentext (Meldung 21.12.2026)")
# Der Leser liest `rPh` nicht, der Maskierer hing es an: «Hans MusterHans
# Muster» hatte keine Wortgrenze, der Name blieb in sharedStrings.xml.
_n24 = len(failures)
_x24 = mappe([("Blatt", "visible", '<sheetData><row r="1"><c r="A1" t="s"><v>0</v></c>'
               '</row></sheetData>')],
             ['<t>Hans Muster</t><rPh sb="0" eb="4"><t>Hans Muster</t></rPh>'
              '<phoneticPr fontId="1"/>'])
_a24 = _alles(_bm12.maskieren(_x24, ".xlsx", {"[FULLNAME_1]": "Hans Muster"}))
check("Muster" not in _a24, "Excel: Name blieb ueber die Lautschrift stehen")
check("[FULLNAME_1]" in _a24 and "rPh" not in _a24,
      "Excel: Zelle nicht ersetzt oder Lautschrift noch da")
if len(failures) == _n24:
    print("   OK   Zelle ersetzt, Lautschrift weg")

print("25. Dokumenteigenschaften: kein Hinweis, weil die Datei sie leert (Meldung 21.12.2026)")
# Der Hinweis «nicht gelesen: Dokumenteigenschaften … bleibt in der maskierten
# Datei» ist weg (`gemeinsam.GELEERT`). Dafuer gilt hier die Zusage: ein Name,
# der NUR in den Eigenschaften steht und in keinem Woerterbuch, ist in der
# Datei aus jedem Format weg.
_n25 = len(failures)
_N25 = "Kaspar Gunten"
_EIG25 = {
    "docProps/core.xml": ('<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/'
                          'package/2006/metadata/core-properties" xmlns:dc="http://purl.org/'
                          f'dc/elements/1.1/"><dc:creator>{_N25}</dc:creator><dc:title>Akte '
                          f'{_N25}</dc:title></cp:coreProperties>'),
    "docProps/app.xml": (f'<Properties xmlns="urn:a"><Company>{_N25} AG</Company>'
                         f'<Manager>{_N25}</Manager></Properties>'),
    "docProps/custom.xml": ('<Properties xmlns="urn:c" xmlns:vt="urn:vt"><property pid="2" '
                            f'name="Kunde"><vt:lpwstr>{_N25}</vt:lpwstr></property></Properties>'),
    "customXml/item1.xml": f"<daten><kunde>{_N25}</kunde></daten>",
}
_wb25 = {"[X_1]": "nirgends"}
from core.dokumente import docx_maske as _dm25
_W25 = ('<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        '<w:body><w:p><w:r><w:t>Text</w:t></w:r></w:p><w:sectPr/></w:body></w:document>')
_wort25 = zipbau({"word/document.xml": _W25, **_EIG25, "word/settings.xml": (
    '<w:settings xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
    f'<w:docVars><w:docVar w:name="Kunde" w:val="{_N25}"/></w:docVars></w:settings>'
)})
_dateien25 = {
    "docx": _dm25.schreiben(_wort25, [], woerterbuch=_wb25)[0],
    "xlsx": _bm12.maskieren(mappe([("Blatt", "visible", "<sheetData/>")], ["a"], extra=_EIG25),
                            ".xlsx", _wb25),
    "pptx": _bm12.maskieren(praesentation({"rId1": "s1.xml"}, ["rId1"], {
        "ppt/slides/s1.xml": folie(form("Text")), **_EIG25}), ".pptx", _wb25),
    "odt": _bm12.maskieren(odf("text", "<office:text><text:p>Text</text:p></office:text>",
                               extra={"meta.xml": (
                                   '<office:document-meta xmlns:office="urn:oasis:names:tc:'
                                   'opendocument:xmlns:office:1.0" xmlns:meta="urn:oasis:names:'
                                   'tc:opendocument:xmlns:meta:1.0" xmlns:dc="http://purl.org/dc/'
                                   f'elements/1.1/"><office:meta><dc:creator>{_N25}</dc:creator>'
                                   f'<meta:initial-creator>{_N25}</meta:initial-creator>'
                                   f'<meta:user-defined meta:name="Kunde">{_N25}</meta:user-defined>'
                                   '</office:meta></office:document-meta>')}), ".odt", _wb25),
}
for _art25, _roh25 in _dateien25.items():
    _z25 = zipfile.ZipFile(io.BytesIO(_roh25))
    _rest25 = [n for n in _z25.namelist()
               if any("Gunten" in _z25.read(n).decode(k, "replace") for k in ("utf-8", "utf-16"))]
    check(not _rest25, f"{_art25}: Name aus den Eigenschaften blieb in {_rest25}")
if len(failures) == _n25:
    print("   OK   Word, Excel, PowerPoint, OpenDocument leeren die Eigenschaften")

print("26. Namen als Kennung, weiche Trennzeichen, Seriendruck, unbekannte Teile (seit 3.1.0)")
# Ein Name steht in Office auch als Kennung (`Rudolf_Zumsteg` als Textmarke
# oder Namensbereich) und mit einem weichen Trennzeichen im Wort. Beides sah
# bis 3.0.0 weder das Ersetzen noch die Nachlese.
_n26 = len(failures)
_N26, _wb26 = "Rudolf Zumsteg", {"[FULLNAME_1]": "Rudolf Zumsteg"}
_NW26 = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
_wort26 = zipbau({
    "word/document.xml": (
        f'<w:document {_NW26}><w:body><w:p><w:bookmarkStart w:id="0" w:name="Rudolf_Zumsteg"/>'
        f'<w:r><w:t>{_N26} und Rudolf Zum\u00adsteg</w:t></w:r><w:bookmarkEnd w:id="0"/></w:p>'
        '<w:sectPr/></w:body></w:document>'),
    "word/settings.xml": (
        f'<w:settings {_NW26}><w:mailMerge><w:query w:val="Kundin Zumsteg"/>'
        '</w:mailMerge></w:settings>'),
    "word/notiz.txt": "Text"})
from core.textform import absaetze_straffen as _straff26
from core.textform import wert_spannen as _spannen26
_t26, _, _ = _dm25.lesetext(_wort26)
_roh26, _h26 = _dm25.schreiben(_wort26, _spannen26(_straff26(_t26), _wb26), woerterbuch=_wb26)
_z26 = zipfile.ZipFile(io.BytesIO(_roh26))
for _teil26 in ("word/document.xml", "word/settings.xml"):
    _x26 = _z26.read(_teil26).decode()
    check("Zum" not in _x26 and "Rudolf" not in _x26, f"Word: Name blieb in {_teil26}")
check("\u00ad" not in _z26.read("word/document.xml").decode(),
      "Word: das weiche Trennzeichen blieb neben dem Platzhalter")
check("eingebettete Dateien" in str(_h26), "Word: ein unbekannter Teil wird nicht gemeldet")
_xl26 = _bm12.maskieren(mappe(
    [("Blatt", "visible", '<sheetData><row r="1"><c r="A1"><f>SUM(Rudolf_Zumsteg)</f><v>3</v></c>'
      "</row></sheetData>")], ["a"], extra={"xl/tables/table1.xml": (
          '<table xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" id="1" '
          'name="Rudolf_Zumsteg" displayName="Rudolf_Zumsteg" ref="A1:B2"/>')}), ".xlsx", _wb26)
_z26 = zipfile.ZipFile(io.BytesIO(_xl26))
check(not [n for n in _z26.namelist() if b"Zumsteg" in _z26.read(n)], "Excel: Name als Kennung blieb")
check(b'name="FULLNAME_1"' in _z26.read("xl/tables/table1.xml"),
      "Excel: der neue Tabellenname ist fuer Excel ungueltig")
_blind26 = zipbau({"word/document.xml": (
    f'<w:document {_NW26}><w:body><w:p><w:bookmarkStart w:id="0" w:name="Rudolf_Zumsteg"/></w:p>'
    "</w:body></w:document>")})
try:
    _pk16.gesamtnachlese(_blind26, _wb26, "docx_nachlese")
    check(False, "Nachlese blind fuer einen Namen als Kennung")
except SystemExit:
    pass
if len(failures) == _n26:
    print("   OK   Word und Excel ohne Namen, gueltige Bereichsnamen, unbekannter Teil gemeldet")

print("27. Excel, PowerPoint und OpenDocument bleiben gueltig: Bezuege, Zahlenformate, Tabellen, Diagramme")
# 22.12.2026, nach dem Word-Fehler gezielt gesucht. Jeder Fall war vorher eine
# defekte Datei; LibreOffice nimmt die meisten an, deshalb einzeln geprueft.
from core.dokumente import nachlese as _nl27
from core.dokumente import schwarz as _sw27

_n27 = len(failures)
_wb27 = {"[FULLNAME_1]": "Hans Muster", "[FULLNAME_2]": "Petra Beispiel", "[COUNTRY_1]": "CH",
         "[BUILDINGNUM_1]": "12", "[IDDOC_1]": "1234567890", "[LOCATION_1]": "A1",
         "[DATE_1]": "22.06.2026", "[ORG_1]": "Muster AG", "[URL_1]": "www.muster.ch"}
_C27 = "http://schemas.openxmlformats.org/drawingml/2006/chart"
_chart27 = (f'<c:chartSpace xmlns:c="{_C27}"><c:ser><c:tx><c:strRef><c:f>\'Hans Muster\'!$A$1</c:f><c:strCache>'
            '<c:pt idx="0"><c:v>Hans Muster</c:v></c:pt></c:strCache></c:strRef></c:tx><c:val><c:numRef>'
            '<c:f>Daten!$B$2:$B$12</c:f><c:numCache><c:formatCode>[$-de-CH]0</c:formatCode><c:ptCount val="3"/>'
            '<c:pt idx="0"><c:v>12</c:v></c:pt><c:pt idx="1"><c:v>1234567890</c:v></c:pt>'
            '<c:pt idx="2"><c:v>7.5</c:v></c:pt></c:numCache></c:numRef></c:val></c:ser></c:chartSpace>')
_x27 = mappe(
    [("Hans Muster", "visible",
      '<sheetData><row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1" t="s"><v>1</v></c></row>'
      '<row r="12"><c r="A12"><f>SUM(\'Hans Muster\'!$B$2:$B$12)</f><v>7</v></c></row></sheetData>'
      '<conditionalFormatting sqref="A1"><cfRule type="containsText" priority="1" text="Hans Muster">'
      '<formula>NOT(ISERROR(SEARCH("Hans Muster",A1)))</formula></cfRule></conditionalFormatting>'
      '<dataValidations count="1"><dataValidation type="list" sqref="A1:A12" promptTitle="Hans Muster und Petra Beispiel">'
      "<formula1>'Hans Muster'!$A$1:$A$12</formula1></dataValidation></dataValidations>"
      '<hyperlinks><hyperlink ref="A1" r:id="rId2"/><hyperlink ref="B1" location="\'Daten\'!A1"/></hyperlinks>'
      f'<headerFooter><oddHeader>&amp;L{"Hans Muster " * 20}</oddHeader></headerFooter>'),
     ("Daten", "visible", "<sheetData/>")], ["Hans Muster", "Petra Beispiel"],
    extra={
        "xl/worksheets/_rels/sheet1.xml.rels": rels(("rId1", "table", "../tables/table1.xml")).replace(
            "</Relationships>", '<Relationship Id="rId2" Type="x/hyperlink" TargetMode="External" '
            'Target="https://www.muster.ch/akte/Hans%20Muster?x=1"/></Relationships>'),
        "xl/tables/table1.xml": (f'<table xmlns="{S}" id="1" name="T" displayName="T" ref="A1:B12"><tableColumns count="2">'
                                 '<tableColumn id="1" name="Hans Muster"/><tableColumn id="2" name="Petra Beispiel">'
                                 '<calculatedColumnFormula>T[Hans Muster]*2</calculatedColumnFormula></tableColumn>'
                                 "</tableColumns></table>"),
        "xl/styles.xml": (f'<styleSheet xmlns="{S}"><numFmts count="1"><numFmt numFmtId="164" '
                          'formatCode="[$CHF-de-CH] 0;&quot;Muster AG&quot; 0"/></numFmts><cellXfs count="1">'
                          '<xf numFmtId="0"/></cellXfs></styleSheet>'),
        "xl/charts/chart1.xml": _chart27,
        "xl/pivotCache/pivotCacheDefinition1.xml": (
            f'<pivotCacheDefinition xmlns="{S}"><sharedItems><d v="2026-06-22T00:00:00"/><n v="1234567890"/>'
            '<s v="Hans Muster"/><s v="Petra Beispiel"/></sharedItems></pivotCacheDefinition>')})
for _tags in (True, False):
    _wie = "mit" if _tags else "ohne"
    with _sw27.ohne_tags(not _tags), _nl27.melden() as _rest27:
        _z = zipfile.ZipFile(io.BytesIO(_bm12.maskieren(_x27, ".xlsx", _wb27)))
        _p27 = _bm12.maskieren(praesentation({"r1": "s1.xml"}, ["r1"], extra={
            "ppt/slides/s1.xml": f'<p:sld xmlns:p="{P}"/>', "ppt/charts/chart1.xml": _chart27}), ".pptx", _wb27)
    _b, _t, _s, _c, _pv = (_z.read(f"xl/{n}.xml").decode() for n in (
        "worksheets/sheet1", "tables/table1", "styles", "charts/chart1", "pivotCache/pivotCacheDefinition1"))
    _l = re.search(r'Target="(https:[^"]*)"', _z.read("xl/worksheets/_rels/sheet1.xml.rels").decode())
    check(_l is not None and _l[1].startswith("https://maskiert.invalid/akte/") and "Muster" not in _l[1],
          f"{_wie} Tags: Link-Ziel ungueltig {_l and _l[1]}")
    check("!A1\"" in _b, f"{_wie} Tags: Sprungziel im Blatt ersetzt")
    check('r="A1"' in _b and 'sqref="A1"' in _b and 'sqref="A1:A12"' in _b, f"{_wie} Tags: Zellbezug ersetzt")
    check(",A1)))" in _b and "!$A$1:$A$12<" in _b and "!$B$2:$B$12)</f>" in _b, f"{_wie} Tags: Formel zerstoert")
    check(len(re.search(r"<oddHeader>(.*?)</oddHeader>", _b)[1].replace("&amp;", "&")) <= 255,  # type: ignore[index]
          f"{_wie} Tags: Kopfzeile zu lang")
    check(all(len(x) <= 32 for x in re.findall(r'promptTitle="([^"]*)"', _b)), f"{_wie} Tags: Titel zu lang")
    _sp = re.findall(r'<tableColumn [^>]*name="([^"]*)"', _t)
    _kopf = re.findall(r'<c r="[AB]1"[^>]*><is><t[^>]*>([^<]*)', _b)
    check(len(set(_sp)) == 2 and _sp == _kopf and "Muster" not in _t, f"{_wie} Tags: Tabellenkopf {_sp} {_kopf}")
    check("[$CHF-de-CH] 0;" in _s and "Muster AG" not in _s, f"{_wie} Tags: Zahlenformat")
    for _wo, _x in (("Excel", _c), ("PowerPoint", zipfile.ZipFile(io.BytesIO(_p27)).read("ppt/charts/chart1.xml").decode())):
        _num = _x[_x.index("<c:numCache>"):]
        check(re.findall(r"<c:v>(.*?)</c:v>", _num) == ["7.5"], f"{_wie} Tags, {_wo}: Text als Diagrammzahl")
        check("Daten!$B$2:$B$12<" in _x and "[$-de-CH]0" in _x and "Muster" not in _x, f"{_wie} Tags, {_wo}: Diagrammbezug")
    check('<n v="1234567890"/>' in _pv and '<d v="2026-06-22T00:00:00"/>' in _pv
          and len(set(re.findall(r'<s v="([^"]*)"', _pv))) == 2, f"{_wie} Tags: Pivot ungueltig")
    _wer = {r["werte"].get("platzhalter") for r in _rest27}
    check(_wer == {"IDDOC_1", "DATE_1"}, f"{_wie} Tags: Pivot-Werte nicht gemeldet oder falsche Warnung {_wer}")
_o27 = odf("spreadsheet", '<office:spreadsheet><table:table table:name="Hans Muster" table:style-name="P1"><table:table-row><table:table-cell>'
           '<text:p>am <text:date text:date-value="2026-06-22">22.06.2026</text:date></text:p></table:table-cell></table:table-row></table:table>'
           '<table:named-expressions><table:named-range table:name="Petra_Beispiel" '
           'table:cell-range-address="$\'Hans Muster\'.$A$1:.$A$12"/></table:named-expressions></office:spreadsheet>')
_wb27["[ROOM_1]"] = "P1"
_o27n = zipfile.ZipFile(io.BytesIO(_bm12.maskieren(_o27, ".ods", _wb27))).read("content.xml").decode()
check(".$A$1:.$A$12" in _o27n and 'table:name="FULLNAME_2"' in _o27n, "ODS: Bereich ungueltig")
check('table:style-name="P1"' in _o27n, "ODS: Name einer Formatvorlage ersetzt")
check("date-value" not in _o27n and "Muster" not in _o27n, "ODS: Datum blieb versteckt im Feld")
if len(failures) == _n27:
    print("   OK   Bezuege, Formeln, Laengen, Tabellen, Zahlenformate, Diagramme, Pivot, OpenDocument")

print("28. Word, Excel, PowerPoint und OpenDocument melden, wie weit sie sind (seit 3.1.0)")
# Meldung 22.12.2026: 20 bis 30 Sekunden ohne Lebenszeichen. Gemessen am echten
# Weg durch den eigenen Leseprozess.
_n28 = len(failures)
from core import fortschritt as _fs28
from core import textform as _tf28
from core.dokumente import leser as _ls28

_wb28 = {"[FULLNAME_1]": "Hans Muster"}
_viele28 = "".join(f'<row r="{i}"><c r="A{i}" t="inlineStr"><is><t>Hans Muster</t></is></c></row>'
                   for i in range(1, 4001))
_w28 = io.BytesIO()
with zipfile.ZipFile(_w28, "w") as _zz:
    _zz.writestr("word/document.xml", '<w:document xmlns:w="http://schemas.openxmlformats.org/'
                 'wordprocessingml/2006/main"><w:body>' + "<w:p><w:r><w:t>Hans Muster</w:t></w:r></w:p>" * 3000
                 + "</w:body></w:document>")


def _word28() -> None:
    text = _tf28.absaetze_straffen(_ls28.word_lesetext(_w28.getvalue())[0])
    _ls28.word_schreiben(_w28.getvalue(), _tf28.wert_spannen(text, _wb28), True, _wb28)


for _name28, _anz28, _tu28, _soll28 in (
        ("Word", 4, _word28, ["lesen", "ersetzen", "kontrolle"]),
        ("Excel", 3, lambda: _ls28.buero_maskieren(mappe(
            [("Daten", "", f"<sheetData>{_viele28}</sheetData>")], []), ".xlsx", _wb28, True),
         ["ersetzen", "kontrolle"]),
        ("PowerPoint", 3, lambda: _ls28.buero_maskieren(praesentation(
            {"r1": "s1.xml"}, ["r1"], extra={"ppt/slides/s1.xml": f'<p:sld xmlns:p="{P}"/>'}),
            ".pptx", _wb28, True), ["ersetzen", "kontrolle"]),
        ("OpenDocument", 3, lambda: _ls28.buero_maskieren(odf(
            "text", "<office:text><text:p>Hans Muster</text:p></office:text>"), ".odt", _wb28, True),
         ["ersetzen", "kontrolle"])):
    _m28: list[tuple[int, str]] = []
    with _fs28.lauf(lambda a, _b, c: _m28.append((a, c)), lambda: None, _anz28):  # noqa: B023
        _tu28()
    _werte28 = [a for a, _ in _m28]
    check(len(set(_werte28)) >= 4 and _werte28 == sorted(_werte28) and _werte28[-1] >= 950,
          f"{_name28}: kein laufender Stand: {_werte28[:12]} bis {_werte28[-1:]}")
    check(list(dict.fromkeys(c for _, c in _m28)) == [f"seiten:{w}" for w in _soll28],
          f"{_name28}: Schritte {list(dict.fromkeys(c for _, c in _m28))}")
    if _name28 in ("Word", "Excel"):
        check(len(_m28) > 14, f"{_name28}: ein grosser Teil bewegt den Balken nicht ({len(_m28)})")
# Die Muster je Wert werden EINMAL gebaut, nicht fuer jedes Attribut neu: das
# waren auf dem Server ueber 40 Sekunden. Gezaehlt, nicht gestoppt.
_gross28 = {f"[MISC_{i}]": f"Wert{i} Zusatz" for i in range(100)}
_echt28, _zahl28 = _tf28.re.escape, [0]


def _zaehle28(x: str) -> str:
    _zahl28[0] += 1
    return _echt28(x)


_tf28.re.escape = _zaehle28  # type: ignore[assignment]
try:
    for _i28 in range(300):
        _tf28.wert_spannen(f"Text {_i28}", _gross28, leerraum=True)
finally:
    _tf28.re.escape = _echt28
check(0 < _zahl28[0] <= 200, f"Muster werden je Aufruf neu gebaut ({_zahl28[0]})")
check(_tf28.wert_spannen("Wert1  Zusatz und Wert11 Zusatz", _gross28, leerraum=True)
      == [(0, 13, "[MISC_1]"), (18, 31, "[MISC_11]")], "gemerkte Muster finden anderes")
if len(failures) == _n28:
    print("   OK   vier Formate melden Schritt und Stand; Muster einmal gebaut")

print("29. Daten anderer Programme (customXml) fallen ganz weg, samt Abmeldung (seit 3.1.0)")
# Meldung 22.12.2026: die geleerte Huelle blieb, und das Zusatzprogramm, dem
# sie gehoert, meldete beim Oeffnen ungueltige Metadaten.
_n29 = len(failures)
from core.dokumente import docx_maske as _dm29

_REL29 = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_PK29 = "http://schemas.openxmlformats.org/package/2006"
_CX29 = {
    "customXml/item1.xml": '<m:meta xmlns:m="urn:erfunden:akte"><m:id>AB-Muster-1</m:id></m:meta>',
    "customXml/itemProps1.xml": "<ds/>",
    "customXml/_rels/item1.xml.rels": (
        f'<Relationships xmlns="{_PK29}/relationships"><Relationship Id="rId1" '
        f'Type="{_REL29}/customXmlProps" Target="itemProps1.xml"/></Relationships>')}


def _typen29(teil: str) -> str:
    return (f'<Types xmlns="{_PK29}/content-types"><Default Extension="xml" ContentType="application/xml"/>'
            f'<Override PartName="/{teil}" ContentType="x/haupt"/>'
            '<Override PartName="/customXml/itemProps1.xml" ContentType="x/props"/></Types>')


def _rels29(ziel: str) -> str:
    return (f'<Relationships xmlns="{_PK29}/relationships"><Relationship Id="rId8" '
            f'Type="{_REL29}/customXml" Target="{ziel}"/><Relationship Id="rId9" '
            f'Type="{_REL29}/styles" Target="styles.xml"/></Relationships>')


for _art29, _haupt29, _inhalt29, _ziel29 in (
        ("Word", "word/document.xml", '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/'
         '2006/main"><w:body><w:p><w:r><w:t>Text</w:t></w:r></w:p></w:body></w:document>',
         "../customXml/item1.xml"),
        ("Word, Ziel ab der Wurzel", "word/document.xml", '<w:document xmlns:w="http://schemas.openxmlformats.org/'
         'wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>Text</w:t></w:r></w:p></w:body></w:document>',
         "/customXml/item1.xml"),
        ("PowerPoint", "ppt/presentation.xml", f'<p:presentation xmlns:p="{P}"/>', "../customXml/item1.xml"),
        ("PowerPoint, beim Namen genannt", "ppt/presentation.xml",
         f'<p:presentation xmlns:p="{P}" xmlns:r="{_REL29}"><p:custDataLst><p:custData r:id="rId8"/>'
         "</p:custDataLst></p:presentation>", "../customXml/item1.xml")):
    _puffer29 = io.BytesIO()
    _ordner29, _name29 = _haupt29.split("/")
    with zipfile.ZipFile(_puffer29, "w") as _zz:
        for _t, _i in {"[Content_Types].xml": _typen29(_haupt29), _haupt29: _inhalt29,
                       f"{_ordner29}/_rels/{_name29}.rels": _rels29(_ziel29), **_CX29}.items():
            _zz.writestr(_t, _i)
    _roh29 = _puffer29.getvalue()
    if _art29.startswith("Word"):
        _neu29, _ = _dm29.schreiben(_roh29, [], woerterbuch={"[FULLNAME_1]": "Hans Muster"})
    else:
        _neu29 = _bm12.maskieren(_roh29, ".pptx", {"[FULLNAME_1]": "Hans Muster"})
    _z = zipfile.ZipFile(io.BytesIO(_neu29))
    _alle29 = b"".join(_z.read(n) for n in _z.namelist())
    _da29 = {n for n in _z.namelist() if n.startswith("customXml")}
    check(b"AB-Muster" not in _alle29, f"{_art29}: Wert in den fremden Daten")
    if "genannt" in _art29:
        check(_da29 == set(_CX29) and b'Id="rId8"' in _alle29, f"{_art29}: Verweis ins Leere {_da29}")
    else:
        check(not _da29 and b"customXml" not in _alle29, f"{_art29}: Huelle blieb {_da29}")
    check(b'Id="rId9"' in _alle29 and b'ContentType="x/haupt"' in _alle29, f"{_art29}: zu viel abgemeldet")
if len(failures) == _n29:
    print("   OK   Word und PowerPoint ohne Huelle und Verweis; ein genannter Teil bleibt, geleert")

print("30. Jedes Bild wird einmal gelesen, mehrere zugleich, mit demselben Ergebnis (seit 3.1.0)")
# Meldung 22.12.2026: 37 Sekunden fuer ein Protokoll, das meiste davon
# Texterkennung: dieselben Bilder drei- bis viermal, eines nach dem anderen.
_n30 = len(failures)
if _ocr10.verfuegbar():
    from core.dokumente import leser as _ls30
    import pymupdf as _pm30

    def _bild30(zeilen: list[str]) -> bytes:
        d = _pm30.open()
        s = d.new_page(width=500, height=40 + 20 * len(zeilen))
        for i, z in enumerate(zeilen):
            s.insert_text((20, 30 + i * 20), z, fontsize=13)
        aus: bytes = s.get_pixmap(dpi=150).tobytes("png")
        return aus

    _a30 = _bild30(["Protokoll der Sitzung", "Anwesend: Hans Muster"])
    _b30 = _bild30(["Skizze ohne Angaben zur Person", "Seite eins von drei"])
    _w30 = zipbau({"word/document.xml": _W25, "word/media/image1.png": _a30,
                   "word/media/image2.png": _b30, "word/media/image3.png": _a30})
    _p30 = praesentation({"rId1": "s1.xml"}, ["rId1"], {
        "ppt/slides/s1.xml": folie(form("Text")), "ppt/media/image1.png": _a30,
        "ppt/media/image2.png": _b30, "ppt/media/image3.png": _a30})
    _wb30 = {"[FULLNAME_1]": "Hans Muster"}
    check(_ocr10._gemerkt is None, "der Dienst merkt sich Bildtexte ueber die Anfrage hinaus")
    _lesen30, _zahl30, _viele30 = _ocr10.bild_lesen, [0], _ocr10.ZUGLEICH

    def _zaehle30(daten: bytes, art: str):
        _zahl30[0] += 1
        return _lesen30(daten, art)

    _ocr10.bild_lesen = _zaehle30
    try:
        _einzeln30 = {}
        _ocr10.ZUGLEICH = 1
        for _art30, _tu30 in (("Word", lambda: _dm25.maskieren(_w30, _wb30)[0]),
                              ("PowerPoint", lambda: _bm12.maskieren(_p30, ".pptx", _wb30))):
            _zahl30[0] = 0
            _ocr10.merken()
            _einzeln30[_art30] = _tu30()
            check(_zahl30[0] == 3, f"{_art30}: {_zahl30[0]} statt 3 Lesungen (zwei Bilder, ein geschwaerztes)")
        _ocr10.ZUGLEICH = _viele30
        _zahl30[0] = 0
        _ocr10.merken(_ocr10.Helfer(bild=_ls30.bild_karte, seiten=_ls30.seiten_schritt))
        _ocr10.vorlesen([(_a30, "png"), (_b30, "png"), (_a30, "png")])
        _zugleich30 = [_ocr10.bildkarte(b, "png") for b in (_a30, _b30)]
        if (_ocr10.os.cpu_count() or 1) >= 4:
            check(_zahl30[0] == 0, f"vorgelesene Bilder werden noch einmal gelesen ({_zahl30[0]})")
        _ocr10._gemerkt = None
        check(_zugleich30 == [_ocr10.bildkarte(b, "png") for b in (_a30, _b30)],
              "zugleich gelesen ergibt etwas anderes")
    finally:
        _ocr10.bild_lesen, _ocr10.ZUGLEICH, _ocr10._gemerkt, _ocr10._helfer = _lesen30, _viele30, None, None

    def _teile30(roh: bytes) -> dict[str, bytes]:
        z = zipfile.ZipFile(io.BytesIO(roh))
        return {n: z.read(n) for n in z.namelist()}

    _dienst30 = _ls28.word_maskieren(_w30, _wb30)[0]
    _zwei30 = _ls28.word_schreiben(_w30, _tf28.wert_spannen(_tf28.absaetze_straffen(
        _ls28.word_lesetext(_w30)[0]), _wb30, leerraum=True), True, _wb30)[0]
    check(_teile30(_dienst30) == _teile30(_zwei30) == _teile30(_einzeln30["Word"]),
          "Word: in einem Zug entsteht eine andere Datei als in zwei Schritten")
    check(_teile30(_ls28.buero_maskieren(_p30, ".pptx", _wb30, True)) == _teile30(_einzeln30["PowerPoint"]),
          "PowerPoint: zugleich gelesen entsteht eine andere Datei")
    _t30 = _teile30(_dienst30)
    check(_t30["word/media/image1.png"] == _t30["word/media/image3.png"] != _a30
          and "Muster" not in _ocr10.bildkarte(_t30["word/media/image1.png"], "png").text,
          "Word: Name im Bild nicht geschwaerzt")
    if len(failures) == _n30:
        print("   OK   Word und PowerPoint: drei Lesungen fuer drei Bilder, gleiche Dateien")

print("31. Nach einem Platzhalter bleibt der Rest des Laufs lesbar (seit 3.1.0)")
# «Name<Tabulator>Rest» in EINEM Lauf: der Rest stand im schwarzen Lauf des
# Platzhalters, ohne Tags schwarz auf schwarz (Gegenlese 20.12.2026, R2).
_n31 = len(failures)
_W31 = zipbau({"word/document.xml": (
    '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p>'
    "<w:r><w:rPr><w:b/></w:rPr><w:t>Hans Muster</w:t><w:tab/><w:t>Rest der Zeile</w:t></w:r>"
    "<w:r><w:t>Danach Hans Muster</w:t></w:r></w:p></w:body></w:document>")})
for _tags31 in (True, False):
    with _sw15.ohne_tags(not _tags31):
        _x31 = zipfile.ZipFile(io.BytesIO(_dm16.maskieren(_W31, {"[FULLNAME_1]": "Hans Muster"})[0])).read(
            "word/document.xml").decode()
    _laeufe31 = re.findall(r"<w:r>.*?</w:r>", _x31)
    _rest31 = [x for x in _laeufe31 if "Rest der Zeile" in x]
    check(len(_rest31) == 1 and "highlight" not in _rest31[0] and "<w:b/>" in _rest31[0]
          and "<w:tab/>" in _rest31[0], f"Tags {_tags31}: der Rest steht im schwarzen Lauf: {_rest31}")
    check("Hans" not in _x31 and sum("highlight" in x for x in _laeufe31) == 2,
          f"Tags {_tags31}: Platzhalter falsch hinterlegt")
    # Ohne etwas dahinter kommt kein leerer Lauf dazu.
    check(not _x31.rstrip().endswith('<w:t xml:space="preserve"></w:t></w:r></w:p></w:body></w:document>'),
          "leerer Lauf ohne Grund")
if len(failures) == _n31:
    print("   OK   mit und ohne Tags: Tabulator und Rest wie vorher formatiert")

print("32. Unbekannte Teile werden gemeldet, nicht still kopiert (seit 3.1.0)")
# `word/notiz.txt` oder `extra/daten.json` mit einem Namen ging unveraendert und
# ohne ein Wort in die maskierte Datei (Gemini G3).
_n32 = len(failures)


def _mit32(roh: bytes, teil: str, inhalt: bytes) -> bytes:
    with zipfile.ZipFile(io.BytesIO(roh)) as z:
        return zipbau({**{n: z.read(n) for n in z.namelist()}, teil: inhalt})


_dateien32 = {
    ".docx": _W31,
    ".xlsx": mappe([("Blatt", "visible", '<sheetData><row r="1"><c r="A1" t="s"><v>0</v></c></row></sheetData>')], ["Hans Muster"]),
    ".pptx": praesentation({"r1": "slide1.xml"}, ["r1"],
                           extra={"ppt/slides/slide1.xml": folie(form("Hans Muster"))}),
    ".odt": odf("text", "<office:text><text:p>Hans Muster</text:p></office:text>"),
}
_wb32 = {"[FULLNAME_1]": "Hans Muster"}
for _e32, _roh32 in _dateien32.items():
    def _maskiert32(roh: bytes, endung: str = _e32) -> list:  # type: ignore[type-arg]
        with _nl27.melden() as rest:
            if endung == ".docx":
                _dm16.maskieren(roh, _wb32)
            else:
                _bm12.maskieren(roh, endung, _wb32)
            return [(x["werte"]["platzhalter"], x["werte"]["teil"]) for x in rest]

    def _gelesen32(roh: bytes, endung: str = _e32) -> bool:
        return "t_einbettungen" in repr(lies_daten(roh, "probe" + endung))

    check(_maskiert32(_roh32) == [] and not _gelesen32(_roh32), f"{_e32}: Meldung ohne Grund")
    for _teil32, _inhalt32 in (("extra/notiz.txt", "Gespräch mit Hans  Muster".encode()),
                               ("extra/daten.dat", b"\0\1" + "Hans Muster".encode("utf-16-le"))):
        _neu32 = _mit32(_roh32, _teil32, _inhalt32)
        check(_gelesen32(_neu32), f"{_e32}: {_teil32} beim Einlesen nicht gemeldet")
        check(_maskiert32(_neu32) == [("FULLNAME_1", _teil32)],
              f"{_e32}: {_teil32} nach dem Maskieren nicht gemeldet: {_maskiert32(_neu32)}")
    # Ein unbekannter Teil ohne Wert und ein kurzer Wert in Bytes: kein Fehlalarm.
    check(_maskiert32(_mit32(_roh32, "extra/leer.bin", b"\0Hans\0")) == [], f"{_e32}: Fehlalarm")
if len(failures) == _n32:
    print("   OK   vier Formate: gemeldet beim Lesen und nach dem Maskieren")

print("33. Grosse Excel-Tabellen: gleichzeitig ersetzt, und Zellnummern sind keine Werte (seit 3.5.0)")
# Gemessen 23.12.2026 mit 10 000 Zeilen: 33 s, davon das meiste Kopieren und
# Suchen je Zelle, und die Kontrolle hielt `<v>117</v>` (Nummer eines
# geteilten Texts) fuer den Wert «117».
import time as _zeit33

from core.dokumente import buero_maske as _bm33, nachlese as _nl33
_n33 = len(failures)
_z33 = 4000
_ns33 = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
_puffer33 = io.BytesIO()
with zipfile.ZipFile(_puffer33, "w", zipfile.ZIP_DEFLATED) as _zip33:
    _zip33.writestr("[Content_Types].xml", '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/></Types>')
    _rel33 = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    _pre33 = '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
    _zip33.writestr("_rels/.rels", f'{_pre33}<Relationship Id="r1" Type="{_rel33}/officeDocument" Target="xl/workbook.xml"/></Relationships>')
    _zip33.writestr("xl/workbook.xml", f'<workbook {_ns33} xmlns:r="{_rel33}"><sheets><sheet name="Liste" sheetId="1" r:id="r1"/></sheets></workbook>')
    _zip33.writestr("xl/_rels/workbook.xml.rels", f'{_pre33}<Relationship Id="r1" Type="{_rel33}/worksheet" Target="worksheets/sheet1.xml"/>'
        f'<Relationship Id="r2" Type="{_rel33}/sharedStrings" Target="sharedStrings.xml"/></Relationships>')
    _zip33.writestr("xl/sharedStrings.xml", f'<sst {_ns33}>' + "".join(
        f"<si><t>Name{i} Muster</t></si><si><t>079 555 {i // 100:02} {i % 100:02}</t></si>" for i in range(_z33)) + "</sst>")
    _zip33.writestr("xl/worksheets/sheet1.xml", f'<worksheet {_ns33}><sheetData>' + "".join(
        f'<row r="{i + 1}"><c r="A{i + 1}" t="s"><v>{2 * i}</v></c><c r="B{i + 1}" t="s"><v>{2 * i + 1}</v></c>'
        f'<c r="C{i + 1}"><v>{100000 + i}</v></c></row>' for i in range(_z33)) + "</sheetData></worksheet>")
_wb33 = {f"[FULLNAME_{i}]": f"Name{i} Muster" for i in range(_z33)}
_wb33 |= {f"[PHONE_{i}]": f"079 555 {i // 100:02} {i % 100:02}" for i in range(_z33)}
_wb33 |= {f"[CASE_ID_{i}]": str(100000 + i) for i in range(_z33)} | {"[BUILDINGNUM_1]": "117"}
_uhr33 = _zeit33.process_time()
with _nl33.melden() as _rest33:
    _neu33 = _bm33.maskieren(_puffer33.getvalue(), ".xlsx", _wb33)
_uhr33 = _zeit33.process_time() - _uhr33
check(not _rest33, f"Fehlalarm der Kontrolle: {_rest33[:2]}")
check(_uhr33 < 25, f"12 000 Zellen brauchten {_uhr33:.0f} s")
with zipfile.ZipFile(io.BytesIO(_neu33)) as _zip33:
    _alles33 = b"".join(_zip33.read(n) for n in _zip33.namelist()).decode()
check("Muster" not in _alles33 and "079 555" not in _alles33 and ">103999<" not in _alles33,
      "ein Wert blieb in der Tabelle")
check("[CASE_ID_3999]" in _alles33 and "[PHONE_3999]" in _alles33, "die letzte Zeile fehlt")
# Dasselbe als `.ods`: je Zelle ging die Liste aller Aenderungen durch.
_p33 = io.BytesIO()
_o33 = "urn:oasis:names:tc:opendocument:xmlns:"
with zipfile.ZipFile(_p33, "w", zipfile.ZIP_DEFLATED) as _zip33:
    _zip33.writestr("mimetype", "application/vnd.oasis.opendocument.spreadsheet", zipfile.ZIP_STORED)
    _zip33.writestr("META-INF/manifest.xml", f'<m:manifest xmlns:m="{_o33}manifest:1.0"><m:file-entry m:full-path="/" '
        'm:media-type="application/vnd.oasis.opendocument.spreadsheet"/><m:file-entry m:full-path="content.xml" m:media-type="text/xml"/></m:manifest>')
    _zip33.writestr("content.xml", f'<office:document-content xmlns:office="{_o33}office:1.0" xmlns:table="{_o33}table:1.0" '
        f'xmlns:text="{_o33}text:1.0"><office:body><office:spreadsheet><table:table table:name="Liste">' + "".join(
        f'<table:table-row><table:table-cell office:value-type="string"><text:p>Name{i} Muster</text:p></table:table-cell>'
        f'<table:table-cell office:value-type="float" office:value="{100000 + i}"><text:p>{100000 + i}</text:p></table:table-cell>'
        '</table:table-row>' for i in range(2 * _z33)) + "</table:table></office:spreadsheet></office:body></office:document-content>")
_wbo33 = {f"[FULLNAME_{i}]": f"Name{i} Muster" for i in range(2 * _z33)}
_wbo33 |= {f"[CASE_ID_{i}]": str(100000 + i) for i in range(2 * _z33)}
_uhr33 = _zeit33.process_time()
with _nl33.melden() as _rest33:
    _neu33 = _bm33.maskieren(_p33.getvalue(), ".ods", _wbo33)
_uhr33 = _zeit33.process_time() - _uhr33
check(not _rest33 and _uhr33 < 20, f".ods: {_uhr33:.0f} s, {_rest33[:1]}")


class _Gezaehlt33(list):
    """Wie oft jemand die ganze Liste durchgeht: gezaehlt, nicht gestoppt."""

    mal = 0

    def __iter__(self):
        _Gezaehlt33.mal += 1
        return super().__iter__()


from types import SimpleNamespace as _Knoten33

_stellen33 = _Gezaehlt33(range(0, 1000, 10))
for _a33, _soll33 in ((5, True), (11, False), (990, True), (991, False)):
    _k33 = _Knoten33(a1=_a33, e0=_a33 + 6, attrib={}, tag="{t}table-cell", kinder=[], text="")
    check(_bm33._beruehrt(_k33, _stellen33) is _soll33, f"Stelle {_a33}: falsch beurteilt")
    _k33.attrib = {"value-type": "float"}
    check((_bm33._odf_zelle(_k33, _stellen33, {}) is not None) is _soll33, f"Zelle {_a33}: falsch beurteilt")
check(_Gezaehlt33.mal == 0, f"je Zelle die ganze Liste durchgegangen ({_Gezaehlt33.mal}-mal)")
with zipfile.ZipFile(io.BytesIO(_neu33)) as _zip33:
    _alles33 = _zip33.read("content.xml").decode()
check("Muster" not in _alles33 and 'office:value="1' not in _alles33 and "[CASE_ID_7999]" in _alles33,
      ".ods: ein Wert blieb im Text oder im Attribut")
_ph33 = {"[BUILDINGNUM_1]": "5", "[FULLNAME_5]": "Zumsteg"}
check([s[:2] for s in _tf28.wert_spannen("[FULLNAME_5] FULLNAME_5 5 [REF_5] Haus_5", _ph33, leerraum=True)]
      == [(24, 25), (31, 32), (39, 40)], "die Nummer eines eigenen Platzhalters gilt als Wert")
if len(failures) == _n33:
    print("   OK   12 000 Zellen, 12 001 Werte, kein Rest und kein Fehlalarm")

print("34. OpenDocument: Tabellenvorschau, doppelter Alternativtext, Jahr im Zeitstempel (seit 3.5.0)")
# Drei Funde aus Massentests mit Zufallsdateien vom 24.12.2026.
_n34 = len(failures)
_wb34 = {"[FULLNAME_1]": "Zumsteg", "[STREET_1]": "Lindenweg", "[ZIPCODE_1]": "2026"}
_vorschau34 = "Pictures/TablePreview1.svm"
_folie34 = odf("presentation", '<office:presentation><draw:page draw:name="F"><draw:frame>'
               '<table:table table:name="T"><table:table-row><table:table-cell><text:p>Zumsteg</text:p></table:table-cell>'
               f'</table:table-row></table:table><draw:image xlink:href="{_vorschau34}"/></draw:frame></draw:page></office:presentation>',
               extra={_vorschau34: "VCLMTF Zumsteg", "META-INF/manifest.xml":
                      '<m:manifest xmlns:m="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0">'
                      f'<m:file-entry m:full-path="{_vorschau34}" m:media-type=""/></m:manifest>'})
_text34 = odf("text", '<office:text><text:p>Vor <office:annotation><dc:creator>Zumsteg</dc:creator>'
              '<dc:date>2026-01-02T03:04:05</dc:date><text:p>Notiz</text:p></office:annotation>'
              '<draw:frame draw:name="R"><draw:text-box><text:p>Im Feld</text:p></draw:text-box>'
              '<svg:title>Lindenweg.</svg:title><svg:desc>Lindenweg im Bild</svg:desc></draw:frame> 2026 nach</text:p>'
              '<text:p>Bild <draw:frame draw:name="S"><svg:desc>Haus</svg:desc></draw:frame>Zumsteg danach</text:p></office:text>')
for _art34, _roh34 in ((".odp", _folie34), (".odt", _text34)):
    try:
        with _nl33.melden() as _rest34:
            _neu34 = _bm33.maskieren(_roh34, _art34, _wb34)
    except BaseException as _f34:  # noqa: BLE001
        check(False, f"{_art34}: brach ab: {_f34}")
        continue
    check(not _rest34, f"{_art34}: Rest gemeldet: {_rest34}")
    with zipfile.ZipFile(io.BytesIO(_neu34)) as _zip34:
        _alles34 = "".join(_zip34.read(n).decode() for n in _zip34.namelist())
        check("Zumsteg" not in _alles34 and "Lindenweg" not in _alles34, f"{_art34}: ein Wert blieb")
        if _art34 == ".odp":
            check("TablePreview" not in _alles34 + " ".join(_zip34.namelist()), "Vorschau oder Verweis blieb")
        else:
            check("[STREET_1] im Bild" in _alles34 and "<dc:date>2026-01-02T" in _alles34
                  and " 2026 nach" not in _alles34, "Alternativtext, Zeitstempel oder Postleitzahl falsch")
# Felder im Satz: gelesen und genau einmal ersetzt.
for _feld34 in ("title", "creator", "author-name", "subject", "user-defined"):
    _roh34 = odf("text", f"<office:text><text:p>Betreff <text:{_feld34}>Zumsteg</text:{_feld34}>, danach</text:p></office:text>")
    check(odf_zu_text(_roh34)[0].strip() == "Betreff Zumsteg, danach", f"Feld {_feld34} nicht gelesen")
    try:
        _x34 = zipfile.ZipFile(io.BytesIO(_bm33.maskieren(_roh34, ".odt", _wb34))).read("content.xml").decode()
        check("Zumsteg" not in _x34 and "[FULLNAME_1]" in _x34, f"Feld {_feld34} falsch ersetzt")
    except BaseException as _f34:  # noqa: BLE001
        check(False, f"Feld {_feld34}: brach ab: {_f34}")
if len(failures) == _n34:
    print("   OK   nichts bleibt, nichts bricht ab, kein Fehlalarm")

print("35. Word und PowerPoint: geklebte Woerter und die QuickInfo eines Links (seit 3.5.0)")
# Namen in 62 Bausteinen durchprobiert, 24.12.2026.
_n35 = len(failures)
_l35 = "<w:r><w:t>Zumsteg</w:t></w:r>"
for _was35, _x35, _soll35 in (
        ("Ausrichtungstabulator", '<w:r><w:t>Zumsteg</w:t><w:ptab w:alignment="right"/><w:t>Zumsteg</w:t></w:r>', "Zumsteg\tZumsteg"),
        ("verschobener Text", f'<w:moveFrom w:id="1" w:author="A">{_l35}</w:moveFrom><w:moveTo w:id="2" w:author="A">{_l35}</w:moveTo>', "Zumsteg Zumsteg"),
        ("Lautschrift", f"<w:r><w:ruby><w:rt>{_l35}</w:rt><w:rubyBase>{_l35}</w:rubyBase></w:ruby></w:r>", "Zumsteg Zumsteg"),
        ("Satzzeichen", f'<w:moveFrom w:id="1" w:author="A">{_l35}</w:moveFrom><w:r><w:t>, danach</w:t></w:r>', "Zumsteg, danach")):
    _roh35 = zipbau({"word/document.xml": '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                     f"<w:body><w:p>{_x35}</w:p></w:body></w:document>"})
    check(_dm16.lesetext(_roh35)[0].strip() == _soll35, f"{_was35}: gelesen {_dm16.lesetext(_roh35)[0]!r}")
    with _nl33.melden() as _rest35:
        _y35 = zipfile.ZipFile(io.BytesIO(_dm16.maskieren(_roh35, _wb34)[0])).read("word/document.xml").decode()
    check(not _rest35 and "Zumsteg" not in _y35, f"{_was35}: der Name blieb")
_folie35 = folie('<p:sp><p:txBody><a:p><a:r><a:rPr><a:hlinkClick tooltip="Zu Zumsteg" action="x"/></a:rPr>'
                 "<a:t>Bei Zumsteg</a:t></a:r></a:p></p:txBody></p:sp>")
_roh35 = praesentation({"rId7": "s1.xml"}, ["rId7"], {"ppt/slides/s1.xml": _folie35})
for _tags35 in (True, False):
    with _nl33.melden() as _rest35, _sw15.ohne_tags(not _tags35):
        _neu35 = zipfile.ZipFile(io.BytesIO(_bm33.maskieren(_roh35, ".pptx", _wb34)))
    _y35 = "".join(_neu35.read(n).decode() for n in _neu35.namelist())
    check(not _rest35 and "Zumsteg" not in _y35 and _y35.count("hlinkClick") >= 2, f"QuickInfo blieb: {_rest35}")
if len(failures) == _n35:
    print("   OK   gelesen mit Wortgrenze, ersetzt, QuickInfo ohne Wert")

print("36. Ein Name, der nur in einer Nebenstelle steht, kommt in den Text und ist danach weg (seit 3.5.0)")
# Bis 26.12.2026 kam er nie ins Woerterbuch und blieb in der Datei (Gegenpruefung, G1).
_n36 = len(failures)
_c36 = '<c:chartSpace xmlns:c="c" xmlns:a="a"><c:tx><c:rich><a:p><a:r><a:t>{}</a:t></a:r></a:p></c:rich></c:tx><c:v>{}</c:v><c:numCache><c:v>777</c:v></c:numCache></c:chartSpace>'
_mappe36 = mappe([("T", "visible",
    '<sheetData><row r="1"><c r="A1" t="s"><v>0</v></c></row></sheetData><dataValidations><dataValidation prompt="Von Name01">'
    '<formula1>"Name02,Offen"</formula1></dataValidation></dataValidations><hyperlinks><hyperlink ref="A1" r:id="rX" tooltip="Zu Name03"/></hyperlinks>'
    '<drawing r:id="rD"/>')], ["Betreff"], extra={
        "xl/worksheets/_rels/sheet1.xml.rels": rels(("rD", "drawing", "../drawings/drawing1.xml"), extern="mailto:name04@example.ch?subject=Name05%20x"),
        "xl/drawings/drawing1.xml": '<x><cNvPr id="1" name="Bild 1" descr="Bild von Name06" title="Name07"/></x>',
        "xl/threadedComments/threadedComment1.xml": "<x><threadedComment><text>Name08</text></threadedComment></x>",
        "xl/charts/chart1.xml": _c36.format("Name09", "Name10")})
_folien36 = praesentation({"rId7": "s1.xml"}, ["rId7"], {
    "ppt/slides/s1.xml": folie('<p:sp><p:nvSpPr><p:cNvPr id="1" name="x" descr="Name01"/></p:nvSpPr><p:txBody><a:p><a:r><a:t>Betreff</a:t></a:r></a:p></p:txBody></p:sp>'),
    "ppt/slides/_rels/s1.xml.rels": rels(("rc", "comments", "../comments/comment1.xml"), extern="https://example.ch/Name02"),
    "ppt/comments/comment1.xml": '<p:cmLst xmlns:p="p"><p:cm><p:text>Name03</p:text></p:cm></p:cmLst>',
    "ppt/diagrams/data1.xml": '<d xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"><a:p><a:r><a:t>Name04</a:t></a:r></a:p></d>',
    "ppt/charts/chart1.xml": _c36.format("Name05", "Name06")})
_text36 = odf("text", '<office:text><text:p>Betreff<text:note><text:note-body><text:p>Name01</text:p></text:note-body></text:note>'
              '<office:annotation><dc:creator>Weg</dc:creator><text:p>Name02</text:p></office:annotation>'
              '<draw:frame><svg:title>Name03</svg:title><svg:desc>Name04</svg:desc></draw:frame>'
              '<text:a xlink:href="mailto:name05@example.ch">Mail</text:a></text:p></office:text>',
              extra={"Object 1/content.xml": f"<x {ODF_NS}><text:p>Name06</text:p></x>"})
for _end36, _roh36, _lies36, _zahl36 in ((".xlsx", _mappe36, xlsx_zu_text, 10), (".pptx", _folien36, pptx_zu_text, 6), (".odt", _text36, odf_zu_text, 6)):
    _t36, _h36 = _lies36(_roh36)
    _soll36 = {f"name{i:02}" for i in range(1, _zahl36 + 1)}
    _ist36 = set(re.findall(r"name\d\d", _t36.lower()))
    check(_ist36 == _soll36, f"{_end36}: nicht gelesen {sorted(_soll36 - _ist36)}")
    check("777" not in _t36 and "Weg" not in _t36, f"{_end36}: Zahlenreihe oder Autor im Text")
    # Das Woerterbuch kennt nur, was im Text steht, wie in der App.
    _wb36 = {f"[X_{i}]": w for i, w in enumerate(dict.fromkeys(re.findall(r"(?:name\d\d@example\.ch|Name\d\d)", _t36)), 1)}
    _z36 = zipfile.ZipFile(io.BytesIO(_bm33.maskieren(_roh36, _end36, _wb36)))
    for _teil36 in _z36.namelist():
        _r36 = re.findall(r"(?i)name\d\d", _z36.read(_teil36).decode("utf-8", "replace"))
        check(not _r36, f"{_end36}: {_r36} blieb in {_teil36}")
if len(failures) == _n36:
    print("   OK   Kommentare, Fussnoten, Bildtexte, Auswahllisten, Diagramme und Links gelesen und maskiert")

print("37. Namen in Formeln, Bedingungen, Auswahllisten und Pivot-Tabellen (seit 3.5.0)")
_n37 = len(failures)
_mappe37 = mappe([("T", "visible", '<sheetData><row r="1"><c r="A1" t="str"><f>IF(B1="Name01","x","TT.MM.JJJJ")</f><v>x</v></c></row></sheetData>'
    '<conditionalFormatting><cfRule type="containsText" text="Name02"><formula>SEARCH("Name03",A1)</formula></cfRule></conditionalFormatting>')], [], extra={
        "xl/pivotCache/pivotCacheDefinition1.xml": '<pivotCacheDefinition><cacheFields><cacheField name="Name04"><sharedItems><s v="Name05"/><s v="12"/>'
                                                   '</sharedItems></cacheField></cacheFields></pivotCacheDefinition>',
        "xl/pivotTables/pivotTable1.xml": '<pivotTableDefinition><pivotFields><pivotField name="Name06"><items><item n="Name07"/></items></pivotField>'
                                          '</pivotFields></pivotTableDefinition>'})
_ods37 = odf("spreadsheet", '<office:spreadsheet><table:content-validations><table:content-validation table:name="v1" '
    'table:condition="of:cell-content-is-in-list(&quot;Name01&quot;;&quot;Name02&quot;)"><table:help-message table:title="Name03"><text:p>Zu Name04</text:p>'
    '</table:help-message></table:content-validation></table:content-validations><table:table table:name="T"><table:table-row>'
    '<table:table-cell table:formula="of:=IF([.B1]=&quot;Name05&quot;;1;0)"><text:p>1</text:p></table:table-cell></table:table-row></table:table>'
    '<table:data-pilot-tables><table:data-pilot-table table:name="p"><table:data-pilot-field table:source-field-name="Name06"><table:data-pilot-level>'
    '<table:data-pilot-members><table:data-pilot-member table:name="Name07"/></table:data-pilot-members></table:data-pilot-level></table:data-pilot-field>'
    '</table:data-pilot-table></table:data-pilot-tables></office:spreadsheet>')
for _end37, _roh37, _lies37 in ((".xlsx", _mappe37, xlsx_zu_text), (".ods", _ods37, odf_zu_text)):
    _t37, _h37 = _lies37(_roh37)
    _soll37 = {f"Name{i:02}" for i in range(1, 8)}
    check(set(re.findall(r"Name\d\d", _t37)) == _soll37, f"{_end37}: nicht gelesen {sorted(_soll37 - set(re.findall(r'Name..', _t37)))}")
    check("TT.MM" not in _t37, f"{_end37}: ein Zahlenformat steht im Text")
    _z37 = zipfile.ZipFile(io.BytesIO(_bm33.maskieren(_roh37, _end37, {f"[X_{i}]": w for i, w in enumerate(sorted(_soll37), 1)})))
    for _teil37 in _z37.namelist():
        _r37 = re.findall(r"Name\d\d", _z37.read(_teil37).decode("utf-8", "replace"))
        check(not _r37, f"{_end37}: {_r37} blieb in {_teil37}")
if len(failures) == _n37:
    print("   OK   gelesen, im Vokabular und in der maskierten Datei ersetzt")

print()
if failures:
    print(f"FEHL  {len(failures)} Befund(e)")
    sys.exit(1)
print("OK    Bueroformate")
