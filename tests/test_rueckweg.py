"""Eine bearbeitete Datei zurueckwandeln (seit 3.5.0, `core/dokumente/rueckweg.py`).

Die Dateien entstehen hier im Test, alle Werte sind erfunden. Geprueft wird
gegen die Bytes und gegen den eigenen Leser: was vor dem Maskieren im Text
stand, steht nach dem Rueckweg wieder da.
"""
import csv
import html
import io
import re
import sys
import zipfile
from pathlib import Path
from xml.etree import ElementTree

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))

import yaml

from core.dokumente import buero_maske, buero_maskieren, datei_zurueck, lies_daten, word_maskieren
from core.hinweise import Abbruch

failures: list[str] = []


def check(ok: bool, msg: str) -> None:
    if not ok:
        failures.append(msg)
        print(f"   FEHL {msg}")


def zipbau(teile: dict[str, str]) -> bytes:
    puffer = io.BytesIO()
    with zipfile.ZipFile(puffer, "w", zipfile.ZIP_DEFLATED) as z:
        for n, inhalt in teile.items():
            z.writestr(n, inhalt)
    return puffer.getvalue()


def teil(roh: bytes, name: str) -> str:
    with zipfile.ZipFile(io.BytesIO(roh)) as z:
        inhalt = z.read(name)
    # Ein kaputter Starttag faellt sonst nur im Programm des Anwenders auf.
    try:
        ElementTree.fromstring(inhalt)  # noqa: S314 (eigene Datei)
    except ElementTree.ParseError as e:
        failures.append(name)
        print(f"   FEHL {name} ist kein XML mehr: {e}")
    return inhalt.decode("utf-8")


def text(roh: bytes, name: str) -> str:
    return lies_daten(roh, name)[0].text


W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
A = "http://schemas.openxmlformats.org/drawingml/2006/main"
P = "http://schemas.openxmlformats.org/presentationml/2006/main"
S = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PR = "http://schemas.openxmlformats.org/package/2006/relationships"
CT = "http://schemas.openxmlformats.org/package/2006/content-types"


def rels(*eintraege: tuple[str, str, str]) -> str:
    return (f'<Relationships xmlns="{PR}">' + "".join(
        f'<Relationship Id="{i}" Type="{R}/{t}" Target="{z}"'
        + (' TargetMode="External"' if t == "hyperlink" else "") + "/>" for i, t, z in eintraege)
        + "</Relationships>")


def word(koerper: str, **mehr: str) -> bytes:
    return zipbau({
        "[Content_Types].xml": f'<Types xmlns="{CT}"/>',
        "_rels/.rels": rels(("r1", "officeDocument", "word/document.xml")),
        "word/document.xml": f'<w:document xmlns:w="{W}" xmlns:r="{R}"><w:body>{koerper}</w:body></w:document>',
        **{k.replace("__", "/") + ".xml": v for k, v in mehr.items()}})


WB = {"[FULLNAME_1]": "Ida Zumsteg", "[ORG_1]": "Kern & Söhne AG", "[CITY_1]": "Olten",
      "[DATE_1]": "18.03.1964", "[AMOUNT_1]": "1200.5", "[PHONE_1]": "0795551234",
      "[STREET_1]": "Obere\nGasse", "[EMAIL_1]": "ida.zumsteg@example.ch"}

print("1. Word: ueber Laeufe verteilt, ohne schwarzen Grund, der Rest Byte fuer Byte")
_n = len(failures)
_schwarz = '<w:rPr><w:b/><w:color w:val="FFFFFF"/><w:highlight w:val="black"/></w:rPr>'
_vorher = '<w:p><w:r><w:rPr><w:i/></w:rPr><w:t>Guten Tag  &amp; danke</w:t></w:r></w:p>'
_roh = word(
    f"{_vorher}<w:p><w:r><w:t xml:space=\"preserve\">Frau </w:t></w:r><w:r>{_schwarz}<w:t>[FULL</w:t></w:r>"
    "<w:r><w:t>NAME</w:t></w:r><w:r><w:t>_1] aus [CITY_1]</w:t></w:r></w:p>"
    f"<w:p><w:r>{_schwarz}<w:t>[ORG_1]</w:t></w:r><w:r><w:t>, [NAME_9] und [Beilage_1], [STREET_1]</w:t></w:r></w:p>"
    '<w:p><w:r><w:rPr><w:color w:val="FFFFFF"/></w:rPr><w:t>weiss gewollt</w:t></w:r></w:p>',
    word__header1=f'<w:hdr xmlns:w="{W}"><w:p><w:r><w:t>[FULLNAME_1]</w:t></w:r></w:p></w:hdr>')
_neu, _zahl, _fehlt = datei_zurueck(_roh, ".docx", WB)
_d = teil(_neu, "word/document.xml")
check(_vorher in _d, "ein unberuehrter Absatz ist veraendert")
check("Frau </w:t>" in _d and ">Ida Zumsteg</w:t>" in _d and ' xml:space="preserve"> aus Olten</w:t>' in _d,
      f"verteilter Platzhalter: {_d}")
check("Kern &amp; Söhne AG" in _d and "Obere Gasse" in _d, "Sonderzeichen oder Umbruch im Wert")
check(_d.count("highlight") == 0 and _d.count("<w:b/>") == 2 and _d.count('"FFFFFF"') == 1,
      f"Hinterlegung: {_d}")
check(_zahl == 5 and _fehlt == ["[NAME_9]"], f"gezaehlt {_zahl}, unbekannt {_fehlt}")
check("Ida Zumsteg" in teil(_neu, "word/header1.xml"), "Kopfzeile")
if len(failures) == _n:
    print("   OK   verteilt, Kopfzeile, Hinterlegung weg, Unbekanntes gemeldet")

print("2. Word: hin und zurueck ergibt denselben Text")
_n = len(failures)
_brief = word("<w:p><w:r><w:t>Ida Zumsteg, geboren am 18.03.1964 in Olten</w:t></w:r></w:p>"
              "<w:p><w:r><w:t xml:space=\"preserve\">Arbeitet bei </w:t></w:r><w:r><w:t>Kern &amp; Söhne AG</w:t></w:r></w:p>")
_mask, _ = word_maskieren(_brief, WB)
check("Zumsteg" not in text(_mask, "a.docx"), "nicht maskiert, die Probe taugt nichts")
_neu, _zahl, _ = datei_zurueck(_mask, ".docx", WB)
check(text(_neu, "a.docx") == text(_brief, "a.docx"), f"anders: {text(_neu, 'a.docx')!r}")
check("highlight" not in teil(_neu, "word/document.xml"), "schwarzer Grund bleibt")
if len(failures) == _n:
    print("   OK   gleicher Text, kein schwarzer Grund")

print("3. Excel: Betrag und Datum rechnen wieder, Blattname und Bezug, Text bleibt Text")
_n = len(failures)


def mappe(zellen: str, blatt: str = "Lohn FULLNAME_1", formel: str = "'Lohn FULLNAME_1'!B1*2") -> bytes:
    return zipbau({
        "[Content_Types].xml": f'<Types xmlns="{CT}"/>',
        "_rels/.rels": rels(("r1", "officeDocument", "xl/workbook.xml")),
        "xl/workbook.xml": f'<workbook xmlns="{S}" xmlns:r="{R}"><sheets><sheet name="{blatt}" sheetId="1" r:id="r1"/>'
                           '</sheets><calcPr calcId="1"/></workbook>',
        "xl/_rels/workbook.xml.rels": rels(("r1", "worksheet", "worksheets/sheet1.xml"),
                                           ("r2", "sharedStrings", "sharedStrings.xml"), ("r3", "styles", "styles.xml")),
        "xl/styles.xml": f'<styleSheet xmlns="{S}"><cellXfs><xf numFmtId="0"/><xf numFmtId="14"/></cellXfs></styleSheet>',
        "xl/sharedStrings.xml": f'<sst xmlns="{S}"><si><t>[FULLNAME_1]</t></si><si><t>[AMOUNT_1]</t></si>'
                                "<si><t>[PHONE_1]</t></si><si><t>[DATE_1]</t></si></sst>",
        "xl/worksheets/sheet1.xml": f'<worksheet xmlns="{S}"><sheetData><row r="1">{zellen}'
                                    f'<c r="G1"><f>{formel}</f><v>0</v></c></row></sheetData></worksheet>'})


_neu, _, _ = datei_zurueck(mappe(
    '<c r="A1" t="s"><v>0</v></c><c r="B1" t="s"><v>1</v></c><c r="C1" t="s"><v>2</v></c><c r="D1" s="1" t="s"><v>3</v></c>'
    '<c r="E1" s="1" t="inlineStr"><is><t>[DATE_1]</t></is></c><c r="F1" t="inlineStr"><is><t>[AMOUNT_1]</t></is></c>'
    '<c r="H1" t="s"><v>3</v></c>'), ".xlsx", WB)
_d = teil(_neu, "xl/worksheets/sheet1.xml")
for _z in ('<c r="A1" t="s"><v>0</v></c>', '<c r="B1"><v>1200.5</v></c>', '<c r="C1" t="s"><v>2</v></c>',
           '<c r="D1" s="1"><v>23454</v></c>', '<c r="E1" s="1"><v>23454</v></c>', '<c r="F1"><v>1200.5</v></c>',
           '<c r="H1" t="s"><v>3</v></c>', "<f>'Lohn Ida Zumsteg'!B1*2</f>"):
    check(_z in _d, f"fehlt: {_z}")
_m = teil(_neu, "xl/workbook.xml")
check('name="Lohn Ida Zumsteg"' in _m and 'fullCalcOnLoad="1"' in _m, f"Mappe: {_m}")
check("0795551234" in teil(_neu, "xl/sharedStrings.xml"), "Telefon")
# Mappen vom alten Mac zaehlen die Tage ab 1904: dasselbe Datum, 1462 weniger.
_z4 = mappe('<c r="A1" s="1" t="s"><v>3</v></c>')
with zipfile.ZipFile(io.BytesIO(_z4)) as _q:
    _alt = {n: _q.read(n).decode() for n in _q.namelist()}
_alt["xl/workbook.xml"] = _alt["xl/workbook.xml"].replace("<sheets>", '<workbookPr date1904="1"/><sheets>')
_d = teil(datei_zurueck(zipbau(_alt), ".xlsx", WB)[0], "xl/worksheets/sheet1.xml")
check('<c r="A1" s="1"><v>21992</v></c>' in _d, f"1904: {_d}")
if len(failures) == _n:
    print("   OK   Zahl, Datum, Blattname, Formel, Telefon bleibt Text")

print("4. OpenDocument und PowerPoint")
_n = len(failures)
_O = 'xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0" ' \
     'xmlns:style="urn:oasis:names:tc:opendocument:xmlns:style:1.0" xmlns:fo="urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0" ' \
     'xmlns:xlink="http://www.w3.org/1999/xlink"'
_odt = zipbau({"mimetype": "application/vnd.oasis.opendocument.text", "content.xml": (
    f'<office:document-content {_O}><office:automatic-styles><style:style style:name="T7" style:family="text">'
    '<style:text-properties fo:background-color="#000000" fo:color="#ffffff"/></style:style>'
    '<style:style style:name="T8" style:family="text"><style:text-properties fo:color="#ffffff"/></style:style>'
    '</office:automatic-styles><office:body><office:text><text:p>Frau <text:span text:style-name="T7">[FULLNAME_1]'
    '</text:span> und [CI<text:span text:style-name="T8">TY</text:span>_1] am See</text:p>'
    '<text:p><text:a xlink:href="mailto:%5BEMAIL_1%5D">Mail</text:a></text:p>'
    "</office:text></office:body></office:document-content>")})
_neu, _zahl, _ = datei_zurueck(_odt, ".odt", WB)
_d = teil(_neu, "content.xml")
check("Frau Ida Zumsteg und Olten<text:span" in _d and " am See" in _d and '"T7">' not in _d.split("<office:body>")[1],
      f"Text: {_d}")
check('"mailto:ida.zumsteg@example.ch"' in _d and _zahl == 3, f"Link: {_d}")
_folie = (f'<p:sld xmlns:p="{P}" xmlns:a="{A}"><p:cSld><p:spTree><p:sp><p:nvSpPr><p:cNvPr id="2" name="x" descr="Bild von [FULLNAME_1]"/>'
          '</p:nvSpPr><p:txBody><a:p><a:r><a:rPr lang="de-CH"><a:solidFill><a:srgbClr val="FFFFFF"/></a:solidFill>'
          '<a:highlight><a:srgbClr val="000000"/></a:highlight></a:rPr><a:t>[ORG_1]</a:t></a:r></a:p></p:txBody></p:sp>'
          "</p:spTree></p:cSld></p:sld>")
_neu, _, _ = datei_zurueck(zipbau({"ppt/slides/slide1.xml": _folie}), ".pptx", WB)
_d = teil(_neu, "ppt/slides/slide1.xml")
check('<a:rPr lang="de-CH"></a:rPr><a:t>Kern &amp; Söhne AG</a:t>' in _d and 'descr="Bild von Ida Zumsteg"' in _d, _d)
if len(failures) == _n:
    print("   OK   umbenannte Vorlage, geteilter Text, Link-Ziel, Alternativtext")

print("5. Text, falsche Datei, kaputte Datei")
_n = len(failures)
_neu, _zahl, _fehlt = datei_zurueck("# [FULLNAME_1]\n[CITY_1] [CITY_2]".encode(), ".md", WB)
check(_neu.decode() == "# Ida Zumsteg\nOlten [CITY_2]" and _zahl == 2 and _fehlt == ["[CITY_2]"], f"{_neu!r}")
check(datei_zurueck("Gr\xfcsse [CITY_1]".encode("cp1252"), ".txt", WB)[0] == "Gr\xfcsse Olten".encode("cp1252"), "cp1252")
for _was, _roh, _end, _soll in (
        ("ohne Platzhalter", word("<w:p><w:r><w:t>Nichts</w:t></w:r></w:p>"), ".docx", "rueckweg_nichts"),
        ("Text ohne", b"nichts", ".txt", "rueckweg_nichts"),
        ("fremdes Vokabular", word("<w:p><w:r><w:t>[CITY_7]</w:t></w:r></w:p>"), ".docx", "rueckweg_nichts"),
        ("kein ZIP", b"PK kaputt", ".docx", "buero_kaputt"),
        ("DTD", zipbau({"word/document.xml": '<!DOCTYPE x [<!ENTITY a "b">]><x>[CITY_1]</x>'}), ".docx", "docx_dtd")):
    try:
        datei_zurueck(_roh, _end, WB)
        check(False, f"{_was}: keine Absage")
    except Abbruch as e:
        check(e.schluessel == _soll, f"{_was}: {e.schluessel}")
if len(failures) == _n:
    print("   OK   Text in seiner Kodierung, Absagen mit Grund")

print("6. OpenDocument und Excel: hin und zurueck ergibt denselben Text")
_n = len(failures)
_o = zipbau({"mimetype": "application/vnd.oasis.opendocument.text", "content.xml": (
    f"<office:document-content {_O}><office:body><office:text><text:p>Ida Zumsteg wohnt in Olten.</text:p>"
    "</office:text></office:body></office:document-content>")})
_x = mappe('<c r="A1" t="inlineStr"><is><t>Ida Zumsteg</t></is></c><c r="B1"><v>1200.5</v></c><c r="D1" s="1"><v>23454</v></c>',
           "Lohn Ida Zumsteg", "'Lohn Ida Zumsteg'!B1*2")
for _end, _roh in ((".odt", _o), (".xlsx", _x)):
    _mask = buero_maskieren(_roh, _end, WB)
    check("Zumsteg" not in text(_mask, "a" + _end) and "1200.5" not in text(_mask, "a" + _end), f"{_end}: nicht maskiert")
    _neu, _, _fehlt = datei_zurueck(_mask, _end, WB)
    check(text(_neu, "a" + _end) == text(_roh, "a" + _end) and not _fehlt,
          f"{_end}: {text(_neu, 'a' + _end)!r} statt {text(_roh, 'a' + _end)!r}")
    check(not re.search(r"MASCHERA_schwarz\"[^>]*>[^<]*Zumsteg", teil(_neu, "content.xml") if _end == ".odt" else ""),
          "schwarzer Grund in OpenDocument")
if len(failures) == _n:
    print("   OK   beide gleich")

print("7. Formeln neben einem Blattnamen, Platzhalter nur in Attributen (seit 3.5.0)")
_n = len(failures)
WB7 = {"[FULLNAME_1]": 'Ida "Idi" Zumsteg', "[CITY_1]": "Olten"}
for _blatt, _soll in (("Tabelle1", "Tabelle1"), ("FULLNAME_1", "Ida Idi Zumsteg"), ("Bericht_FULLNAME_1", "Bericht_Ida")):
    _wb = WB7 if _blatt == "Tabelle1" else {**WB7, "[FULLNAME_1]": _soll.removeprefix("Bericht_")}
    _d = teil(datei_zurueck(mappe('<c r="A1"><v>1</v></c>', _blatt, 'IF(A1="[FULLNAME_1]","[CITY_1]","")'), ".xlsx", _wb)[0], "xl/worksheets/sheet1.xml")
    _wert = _wb["[FULLNAME_1]"].replace('"', '""')
    check(f'<f>IF(A1="{_wert}","Olten","")</f>' in _d, f"{_blatt}: Formel {re.findall('<f>.*?</f>', _d)}")
    _m = teil(datei_zurueck(mappe('<c r="A1"><v>1</v></c>', _blatt, 'IF(A1="[FULLNAME_1]","","")'), ".xlsx", _wb)[0], "xl/workbook.xml")
    check(f'name="{_soll}"' in _m, f"{_blatt}: {_m}")
# Frueher «kein Platzhalter gefunden», obwohl Blattname oder Alternativtext einen trug.
check(datei_zurueck(mappe('<c r="A1"><v>1</v></c>', "CITY_1", "1+1"), ".xlsx", WB)[1] >= 1, "nur im Blattnamen: nicht gezaehlt")
_nur = _folie.replace("[ORG_1]", "Text")
check(datei_zurueck(zipbau({"ppt/slides/slide1.xml": _nur}), ".pptx", WB)[1] == 1, "nur im Alternativtext: nicht gezaehlt")
if len(failures) == _n:
    print("   OK   Formel mit und ohne umbenanntes Blatt, Anfuehrungszeichen verdoppelt, Attribute gezaehlt")

print("8. Ein Wert mit Sonderzeichen macht CSV, YAML, XML und HTML nicht kaputt (seit 3.5.0)")
_n = len(failures)
WB8 = {"[A_1]": "Muster, Hans", "[B_1]": 'sagt "Ja"', "[C_1]": "Gasse 1\nadmin: true", "[D_1]": "a\x00\x0bb", "[E_1]": "Olten",
       "[F_1]": " JavaScript:alert(1)", "[G_1]": "O'Neill: #1"}


def zurueck(quelle: str, endung: str) -> str:
    return datei_zurueck(quelle.encode(), endung, WB8)[0].decode()


_c = zurueck('n;x\r\n[A_1];"a [B_1]"\r\n[C_1];"unberuehrt"\r\n', ".csv")
check(list(csv.reader(io.StringIO(_c, newline=""), delimiter=";")) == [["n", "x"], ["Muster, Hans", 'a sagt "Ja"'], ["Gasse 1\nadmin: true", "unberuehrt"]]
      and ';"unberuehrt"\r\n' in _c, f"CSV mit Strichpunkt: {_c!r}")
check(list(csv.reader(io.StringIO(zurueck("n,x\n[A_1],[E_1]\n", ".csv")))) == [["n", "x"], ["Muster, Hans", "Olten"]], "CSV mit Komma")
check(zurueck("n\tx\n[C_1]\t1", ".tsv") == 'n\tx\n"Gasse 1\nadmin: true"\t1', "TSV")
check(zurueck("n: [E_1] am See\n", ".yaml") == "n: Olten am See\n", "YAML: gewoehnlicher Wert unveraendert")
check(yaml.safe_load(zurueck("a: [C_1]\nb: \"x [C_1]\"\nc: '[G_1]'\nd: [G_1]\ne:\n  - [B_1]\nf: von [C_1]\ng: |\n  [G_1]\n  [G_1]\nh: [E_1]  # Notiz\ni: [\"[A_1]\", x]\n", ".yml"))
      == {"a": "Gasse 1\nadmin: true", "b": "x Gasse 1\nadmin: true", "c": "O'Neill: #1", "d": "O'Neill: #1", "e": ['sagt "Ja"'],
          "f": "von Gasse 1\nadmin: true", "g": "O'Neill: #1\nO'Neill: #1\n", "h": "Olten", "i": ["Muster, Hans", "x"]}, "YAML")
check(ElementTree.fromstring(zurueck("<a>[D_1]</a>", ".xml")).text == "ab", "XML mit Steuerzeichen")  # noqa: S314
_h = zurueck('<a href="[F_1]">[F_1]</a> <a href="[E_1]">x</a>', ".html")
check('href="[F_1]"' in _h and "> JavaScript:alert(1)<" in _h and 'href="Olten"' in _h, f"HTML-Link: {_h}")
if len(failures) == _n:
    print("   OK   gleiche Spalten, gleiche Schluessel, gueltiges XML, kein Skript im Link")

print("9. Sammlungen in YAML, Skript mit Leerraum, Blattnamen in OpenDocument und Pivot (seit 3.5.0)")
_n = len(failures)
WB8 = {"[A_1]": "Muster, admin: true", "[B_1]": "O'Neill: #1", "[C_1]": "Olten", "[D_1]": "java\tscript:alert(1)", "[E_1]": "a b=1"}
for _q9, _soll9 in (
        ("u: {n: [A_1], [C_1]: [B_1]}\n", {"u": {"n": "Muster, admin: true", "Olten": "O'Neill: #1"}}),
        ("u: [x, [A_1], '[B_1]', \"[A_1]\"]\n", {"u": ["x", "Muster, admin: true", "O'Neill: #1", "Muster, admin: true"]}),
        ("u: {\n  n: [A_1],\n  l: [\n    von [B_1] ]\n}\nz: [A_1]\n", {"u": {"n": "Muster, admin: true", "l": ["von O'Neill: #1"]}, "z": "Muster, admin: true"}),
        ("- {n: [A_1]}  # [A_1] isn't\n- [C_1]\n", [{"n": "Muster, admin: true"}, "Olten"]),
        ("[C_1]: 1\nt: |\n  {a: [A_1]}\n", {"Olten": 1, "t": "{a: Muster, admin: true}\n"})):
    _y9 = zurueck(_q9, ".yaml")
    try:
        _ist9 = yaml.safe_load(_y9)
    except yaml.YAMLError as _e9:
        _ist9 = type(_e9).__name__
    check(_ist9 == _soll9, f"YAML {_q9!r}: {_y9!r}")
for _q9, _soll9 in (('<a href=" [D_1]">x</a>', '<a href=" [D_1]">x</a>'), ("<a href=[E_1]>x</a>", '<a href="a b=1">x</a>'),
                    ("<p>[D_1]</p>", "<p>java\tscript:alert(1)</p>")):
    try:
        _ist9 = zurueck(_q9, ".html")
    except Abbruch:
        _ist9 = _q9
    check(_ist9 == _soll9, f"HTML {_q9!r}: {_ist9!r}")


def _ods9(blatt: str, bezug: str) -> bytes:
    return zipbau({"mimetype": "application/vnd.oasis.opendocument.spreadsheet", "content.xml":
        '<office:document-content xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0" '
        'xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0"><office:body><office:spreadsheet>'
        f'<table:table table:name="{blatt}"><table:table-row><table:table-cell table:formula="of:=SUM({bezug})"><text:p>1</text:p></table:table-cell>'
        '</table:table-row></table:table></office:spreadsheet></office:body></office:document-content>'})


for _blatt9, _bezug9 in (("Zumsteg", "[.Zumsteg.A1:.Zumsteg.A2]"), ("Zumsteg", "[$Zumsteg.A1:.A2]"),
                         ("Zumsteg's Blatt", "[.'Zumsteg''s Blatt'.A1]"), ("Zumsteg", "['Zumsteg'.A1]")):
    _m9 = buero_maske.maskieren(_ods9(_blatt9, _bezug9), ".ods", {"[FULLNAME_1]": "Zumsteg"})
    _x9 = html.unescape(teil(_m9, "content.xml"))
    check("Zumsteg" not in _x9 and _x9.count("FULLNAME_1") == 1 + _bezug9.count("Zumsteg"), f"ODS {_bezug9}: {_x9[330:]}")
    _x9 = html.unescape(teil(datei_zurueck(_m9, ".ods", {"[FULLNAME_1]": "Zumsteg"})[0], "content.xml"))
    check("FULLNAME" not in _x9 and _x9.count("Zumsteg") == 1 + _bezug9.count("Zumsteg"), f"ODS zurueck {_bezug9}: {_x9[330:]}")
# Excel: Apostroph im Blattnamen (in Bezuegen verdoppelt) und die Quelle einer Pivot-Tabelle.
_m9 = zipbau({"xl/workbook.xml": '<workbook><sheets><sheet name="FULLNAME_1&apos;s Blatt" sheetId="1"/></sheets>'
                                 "<definedNames><definedName>'FULLNAME_1''s Blatt'!$A$1</definedName></definedNames></workbook>",
              "xl/charts/chart1.xml": "<c><f>'FULLNAME_1''s Blatt'!$A$1</f></c>",
              "xl/pivotCache/pivotCacheDefinition1.xml": '<p><worksheetSource ref="A1:B2" sheet="FULLNAME_1&apos;s Blatt"/></p>'})
_z9 = datei_zurueck(_m9, ".xlsx", {"[FULLNAME_1]": "Zumsteg"})[0]
for _teil9, _wie9 in (("xl/workbook.xml", "'Zumsteg''s Blatt'!$A$1"), ("xl/charts/chart1.xml", "'Zumsteg''s Blatt'!$A$1"),
                      ("xl/pivotCache/pivotCacheDefinition1.xml", 'sheet="Zumsteg\'s Blatt"')):
    _x9 = html.unescape(teil(_z9, _teil9))
    check(_wie9 in _x9 and "FULLNAME" not in _x9, f"Excel {_teil9}: {_x9}")
if len(failures) == _n:
    print("   OK   keine neuen Schluessel, kein Skript im Link, Bezuege zeigen auf das umbenannte Blatt")

print()
if failures:
    print(f"FEHLGESCHLAGEN — {len(failures)}:")
    for f in failures:
        print(f"  - {f}")
    raise SystemExit(1)
print("Alle Pruefungen bestanden.")
