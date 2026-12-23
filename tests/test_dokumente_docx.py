"""DOCX einlesen — ohne neue Abhaengigkeit, ohne Word, ohne Beispieldatei.

Die Probedateien entstehen hier im Test. Das ist Absicht: eine mitgelieferte
`.docx` waere entweder erfunden und damit wertlos, oder aus einem echten
Dokument und gehoerte dann nicht ins Repository.

⚠️ Der wichtigste Fall ist Nummer 3. Word-Tabellen sind in Schweizer
Formularen der Normalfall — Etikett links, Wert rechts. Wer sie absatzweise
liest, setzt das Etikett eine Zeile ueber den Wert, und `anchor_same_line`
verliert ihn. Beim Lesen laesst sich das vermeiden statt spaeter im Muster.
"""
import sys
import tempfile
import zipfile
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))
sys.path.insert(0, str(WURZEL / "tools"))

from dokumente import ALLE, ALTE_WORDENDUNGEN, docx_zu_text, lies

failures: list[str] = []
TMP = Path(tempfile.mkdtemp(prefix="maschera-docx-"))


def check(ok: bool, msg: str) -> None:
    if not ok:
        failures.append(msg)
        print(f"   FEHL {msg}")


NS = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'


def baue(name: str, koerper: str, extra: dict | None = None) -> Path:
    """Eine minimale, aber echte .docx — ZIP mit word/document.xml."""
    pfad = TMP / name
    xml = (f'<?xml version="1.0"?><w:document {NS}>'
           f'<w:body>{koerper}</w:body></w:document>')
    with zipfile.ZipFile(pfad, "w") as z:
        z.writestr("word/document.xml", xml)
        for n, inhalt in (extra or {}).items():
            z.writestr(n, inhalt)
    return pfad


def p(*laeufe: str) -> str:
    return "<w:p>" + "".join(f"<w:r><w:t>{t}</w:t></w:r>"
                             for t in laeufe) + "</w:p>"


print("1. Endung ist angemeldet, .doc ausdruecklich nicht")
check(".docx" in ALLE, ".docx fehlt in ALLE")
check(".doc" not in ALLE, ".doc steht in ALLE — landete im Textzweig")
check(".doc" in ALTE_WORDENDUNGEN, ".doc fehlt bei den alten Endungen")
print("   OK   .docx in ALLE, .doc getrennt")

print("2. Laeufe werden zusammengezogen, nicht zerschnitten")
# Word teilt einen Namen bei jeder Formatwechsel-Stelle. Wer je Lauf eine
# Zeile schreibt, macht aus «Bruelhart» zwei Woerter — dann erkennt weder
# Regex noch Modell den Namen wieder.
d = baue("laeufe.docx", p("Sehr geehrte Frau ", "Br", "ülhart"))
text, _ = docx_zu_text(d)
check(text == "Sehr geehrte Frau Brülhart", f"Laeufe zerschnitten: {text!r}")
print("   OK   Brülhart bleibt ein Wort")

print("3. Tabellenzeilen behalten Etikett und Wert auf EINER Zeile")
tbl = ("<w:tbl>"
       "<w:tr><w:tc>" + p("AHV-Nr.") + "</w:tc>"
       "<w:tc>" + p("756.1234.5678.97") + "</w:tc></w:tr>"
       "<w:tr><w:tc>" + p("Wohnort") + "</w:tc>"
       "<w:tc>" + p("3011 Bern") + "</w:tc></w:tr>"
       "</w:tbl>")
d = baue("tabelle.docx", tbl)
text, hinweise = docx_zu_text(d)
zeilen = text.split("\n")
check(len(zeilen) == 2, f"2 Zeilen erwartet, {len(zeilen)}: {zeilen!r}")
check(zeilen[0] == "AHV-Nr.\t756.1234.5678.97",
      f"Etikett und Wert getrennt: {zeilen[0]!r}")
check("756.1234.5678.97" in zeilen[0].split("\t")[-1],
      "Wert nicht in derselben Zeile wie der Anker")
check(any(h["schluessel"] == "tabellen" for h in hinweise),
      "Tabellen nicht gemeldet")
print("   OK   AHV-Nr.\\t756.1234.5678.97")

print("4. Umbruch und Tabulator im Absatz bleiben erhalten")
d = baue("umbruch.docx",
         "<w:p><w:r><w:t>Zeile eins</w:t></w:r><w:br/>"
         "<w:r><w:t>Zeile zwei</w:t></w:r></w:p>")
text, _ = docx_zu_text(d)
check(text == "Zeile eins\nZeile zwei", f"Umbruch verloren: {text!r}")
print("   OK   Umbruch bleibt")

print("5. Kopf- und Fusszeilen werden GEMELDET, nicht verschwiegen")
# ⚠️ Der Absender eines Briefs steht bei Word regelmaessig in header1.xml.
# Eine stille Auslassung waere genau die Leckquelle mit leerem Befund, vor der
# der Grundsatz dieser Datei warnt.
d = baue("kopf.docx", p("Text"),
         {"word/header1.xml": "<x/>", "word/footer1.xml": "<x/>"})
_, hinweise = docx_zu_text(d)
gemeldet = " ".join(h["text"] for h in hinweise)
check("Kopfzeilen" in gemeldet, f"Kopfzeilen nicht gemeldet: {hinweise!r}")
check("Fusszeilen" in gemeldet, f"Fusszeilen nicht gemeldet: {hinweise!r}")
check("NICHT gelesen" in gemeldet, "Auslassung nicht als solche benannt")
print("   OK   NICHT gelesen: Kopfzeilen, Fusszeilen")

print("6. Ohne Kopfzeilen keine Warnung")
d = baue("schlicht.docx", p("Text"))
_, hinweise = docx_zu_text(d)
check(not any(h["schluessel"] == "nicht_gelesen" for h in hinweise),
      f"warnt ohne Grund: {hinweise!r}")
print("   OK   still")

print("7. Leeres Dokument sagt, dass es leer ist")
# Ein leerer Befund darf nicht wie «nichts gefunden» aussehen.
d = baue("leer.docx", "")
text, hinweise = docx_zu_text(d)
check(text.strip() == "", f"unerwarteter Text: {text!r}")
check(any(h["schluessel"] == "docx_leer" for h in hinweise),
      f"leeres Dokument schweigt: {hinweise!r}")
print("   OK   gemeldet")

print("8. Kaputte Datei bricht ab statt zu raten")
kaputt = TMP / "kaputt.docx"
kaputt.write_bytes(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1 kein ZIP")
try:
    docx_zu_text(kaputt)
    check(False, "kaputte .docx wurde stillschweigend gelesen")
except SystemExit as e:
    check(".doc" in str(e), f"Meldung nennt das alte Format nicht: {e}")
print("   OK   Abbruch mit Hinweis auf .doc")

print("9. ZIP ohne document.xml wird erkannt")
falsch = TMP / "falsch.docx"
with zipfile.ZipFile(falsch, "w") as z:
    z.writestr("content.xml", "<x/>")      # so sieht eine .odt aus
try:
    docx_zu_text(falsch)
    check(False, "ZIP ohne word/document.xml wurde gelesen")
except SystemExit:
    pass
print("   OK   Abbruch")

print("10. .doc wird vor dem Textzweig abgefangen")
# ⚠️ Ohne diese Wache faende `entschluessle` eine Kodierung — cp1252 nimmt
# jedes Byte an — und der Filter liefe auf Binaermuell.
alt = TMP / "alt.doc"
alt.write_bytes(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\x00\x01" * 200)
try:
    lies(alt)
    check(False, ".doc wurde als Text gelesen")
except SystemExit as e:
    check("docx" in str(e).lower(), f"Meldung nennt den Ausweg nicht: {e}")
print("   OK   Abbruch mit Umwandlungshinweis")

print("11. lies() liefert format 'docx' und die Hinweise")
d = baue("ganz.docx", p("Frau Brülhart, 3011 Bern"))
doks = lies(d)
check(len(doks) == 1, f"{len(doks)} Dokumente statt 1")
check(doks[0].format == "docx", f"format {doks[0].format!r}")
check("Brülhart" in doks[0].text, "Text kam nicht durch")
check(doks[0].kennung == "ganz.docx", f"kennung {doks[0].kennung!r}")
print("   OK   docx")

print("11b. Zwei Bomben werden abgewiesen, nicht ausgepackt")
# ⚠️⚠️ Zwei Wege, den Dienst lahmzulegen — beide GEMESSEN und nicht der
# Dokumentation entnommen:
#
#   ENTITY   `ET.fromstring` loest interne Entities auf. 209 Byte
#            Quelltext ergeben 10 000 Zeichen bei vier Ebenen; jede
#            weitere nimmt das Zehnfache, zwei mehr sind ein Gigabyte.
#            Die Groessengrenze faengt es NICHT — die Quelle bleibt winzig.
#
#   ZIP      `z.read()` packt aus, so weit der Inhalt reicht. DEFLATE
#            schafft 1 : 1026 (50 MB in 48 KB), aus dem 10-MB-Limit des
#            Servers wuerden also rund 10 GB im Arbeitsspeicher.
#
# Beide legen den Dienst still lahm; auslaufen wuerde nichts. Genau deshalb
# steht die Wache hier: ein Fehler ohne Datenverlust bekommt sonst nie einen
# Verwalter.
#
# ⚠️ Die Bombe wird KLEIN gebaut. Ein echter Ausbau waere der Fehler, den
# die Wache verhindern soll — sie wuerde den Laeufer selbst umbringen.
_bombe = TMP / "entity.docx"
with zipfile.ZipFile(_bombe, "w") as z:
    z.writestr("word/document.xml",
               '<?xml version="1.0"?>\n'
               '<!DOCTYPE w:document [\n'
               '<!ENTITY a "AAAAAAAAAA">\n'
               '<!ENTITY b "&a;&a;&a;&a;&a;&a;&a;&a;&a;&a;">\n'
               ']>\n'
               f'<w:document {NS}><w:body><w:p><w:r><w:t>&b;</w:t>'
               '</w:r></w:p></w:body></w:document>')
try:
    docx_zu_text(_bombe)
    check(False, "eine DTD im Dokumentteil wird gelesen statt abgewiesen")
except SystemExit as e:
    check("DTD" in str(e), f"abgewiesen, aber mit falschem Grund: {e}")

# Dieselbe Bombe hinter einem langen Kommentar. Bis 2.3.1 suchte die Wache
# nur in den ersten 4096 Byte und las diese Datei (gemessen 11.11.2026).
_versteckt = TMP / "entity_spaet.docx"
with zipfile.ZipFile(_bombe) as z:
    _roh = z.read("word/document.xml").decode()
with zipfile.ZipFile(_versteckt, "w") as z:
    z.writestr("word/document.xml", _roh.replace(
        "?>\n", "?>\n<!--" + " " * 5000 + "-->\n", 1))
try:
    docx_zu_text(_versteckt)
    check(False, "eine DTD hinter einem langen Kommentar wird gelesen")
except SystemExit as e:
    check("DTD" in str(e), f"abgewiesen, aber mit falschem Grund: {e}")

# Dieselbe Bombe in UTF-16, mit und ohne BOM. Die Bytesuche sah `<!DOCTYPE`
# dort nicht, Expat las die Datei trotzdem (Gegenlese vor 2.3.2).
for _kod in ("utf-16", "utf-16-be", "utf-16-le"):
    _u16 = TMP / f"entity_{_kod}.docx"
    with zipfile.ZipFile(_u16, "w") as z:
        z.writestr("word/document.xml", _roh.replace(
            'version="1.0"', f'version="1.0" encoding="{_kod}"', 1).encode(_kod))
    try:
        docx_zu_text(_u16)
        check(False, f"eine DTD in {_kod} wird gelesen")
    except SystemExit as e:
        check("DTD" in str(e), f"{_kod}: abgewiesen, aber mit falschem Grund: {e}")

# Kaputtes XML bricht mit Meldung ab, nicht mit einem ParseError.
_kaputt = TMP / "kaputt_xml.docx"
with zipfile.ZipFile(_kaputt, "w") as z:
    z.writestr("word/document.xml", f"<w:document {NS}><w:body>")
try:
    docx_zu_text(_kaputt)
    check(False, "kaputtes XML wird gelesen")
except SystemExit as e:
    check("lesbares XML" in str(e), f"falscher Grund: {e}")
except Exception as e:  # noqa: BLE001, jeder andere Fehler ist der Befund
    check(False, f"kaputtes XML stuerzt ab: {type(e).__name__}")

# Eine angekuendigte Kodierung, die der Parser nicht kann oder die es nicht
# gibt: ValueError und LookupError statt ParseError (Gegenlese vor 2.3.2).
for _kod in ("utf-16-be", "gibt-es-nicht"):
    _k = TMP / f"kodierung_{_kod}.docx"
    with zipfile.ZipFile(_k, "w") as z:
        z.writestr("word/document.xml",
                   f'<?xml version="1.0" encoding="{_kod}"?>'
                   f'<w:document {NS}><w:body/></w:document>')
    try:
        docx_zu_text(_k)
        check(False, f"{_kod}: wird gelesen")
    except SystemExit as e:
        check("lesbares XML" in str(e), f"{_kod}: falscher Grund: {e}")
    except Exception as e:  # noqa: BLE001, jeder andere Fehler ist der Befund
        check(False, f"{_kod}: stuerzt ab: {type(e).__name__}")

# ⚠️ NICHT wirklich 64 MB schreiben. Geprueft wird die Entscheidung, und
# die faellt an `file_size` aus dem ZIP-Verzeichnis — also wird die
# Grenze fuer diesen einen Aufruf heruntergesetzt. Eine 65-MB-Probedatei
# haette den Laeufer eine Minute lang beschaeftigt, um dasselbe zu sagen.
import core.dokumente.docx as _dok  # die Grenze gilt im Teilmodul
_gross = baue("gross.docx", p("Nur ein Satz, aber ueber der Grenze."))
_alt = _dok.DOCX_HOECHSTENS
_dok.DOCX_HOECHSTENS = 10
try:
    docx_zu_text(_gross)
    check(False, "die Groessengrenze wirkt nicht")
except SystemExit as e:
    check("MB" in str(e), f"abgewiesen, aber mit falschem Grund: {e}")
finally:
    _dok.DOCX_HOECHSTENS = _alt

# Gegenprobe: eine gewoehnliche Datei geht weiter durch. Eine Wache, die
# alles abweist, ist keine.
_text, _ = docx_zu_text(_gross)
check("Nur ein Satz" in _text, "die Wache weist auch gewoehnliche ab")
print("   OK   Entity-Bombe und Groessengrenze, gewoehnliche Datei laeuft")

print("12. Echte Word-Dateien in beispiele/, falls vorhanden")
# ⚠️ Die elf Pruefungen oben bauen ihre .docx selbst. Sie pruefen damit
# Annahmen ueber Word, nicht Word. Die kritischen Fehler kommen aus echten
# Dokumenten, nicht aus synthetischen: eine Datei, die wirklich aus Word
# oder LibreOffice kam, sagt mehr als alle elf zusammen.
echte = sorted((WURZEL / "beispiele").glob("*.docx"))
if not echte:
    print("   --   keine in beispiele/ — die Pruefungen oben sind synthetisch")
for d in echte:
    text, hinweise = docx_zu_text(d)
    check(text.strip() != "", f"{d.name}: nichts gelesen")
    check("\x00" not in text, f"{d.name}: Nullbytes im Text — falsch gelesen")
    doks = lies(d)
    check(doks[0].format == "docx", f"{d.name}: format {doks[0].format!r}")
    print(f"   OK   {d.name}: {len(text)} Zeichen"
          + (f" · {'; '.join(h['text'] for h in hinweise)}" if hinweise else ""))

print("13. Gegenpruefung 27.11.2026: Bombe mit falscher Groesse, Huellen, Endnoten")
# Die Groesse im ZIP-Verzeichnis ist gefaelscht (5 Byte statt 20 MB). Vorher
# packte `z.read()` den ganzen Strom aus, bevor es den Widerspruch merkte.
import io as _io13
import tracemalloc as _tm13
_buf = _io13.BytesIO()
with zipfile.ZipFile(_buf, "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("word/document.xml", f"<w:document {NS}><w:body>"
               + "<w:p/>" * 3_500_000 + "</w:body></w:document>")
_roh13 = bytearray(_buf.getvalue())
del _buf
_i = _roh13.find(b"PK\x01\x02")
_roh13[_i + 24:_i + 28] = (5).to_bytes(4, "little")
_bombe13 = TMP / "groesse_gefaelscht.docx"
_bombe13.write_bytes(bytes(_roh13))
del _roh13
_tm13.start()
try:
    docx_zu_text(_bombe13)
    check(False, "die Datei mit gefaelschter Groesse wird gelesen")
except SystemExit:
    pass
_spitze = _tm13.get_traced_memory()[1]
_tm13.stop()
check(_spitze < 8_000_000,
      f"gefaelschte Groesse: {_spitze // 1_000_000} MB ausgepackt statt stueckweise")

_t13, _h13 = docx_zu_text(baue("sdt.docx", p("Normal.")
    + "<w:sdt><w:sdtContent>" + p("Im Formularfeld Hans Muster")
    + "</w:sdtContent></w:sdt>"))
check("Im Formularfeld Hans Muster" in _t13,
      f"Text in <w:sdt> faellt still weg: {_t13!r}")
_t13, _h13 = docx_zu_text(baue("endnoten.docx", p("A"),
                               {"word/endnotes.xml": "<w:endnotes><w:endnote><w:p><w:r>"
                                "<w:t>Endnote Hans Muster</w:t></w:r></w:p></w:endnote></w:endnotes>"}))
check(any("t_endnoten" in str(h.get("werte")) for h in _h13),
      f"Endnoten werden nicht gemeldet: {_h13}")
# Seit 3.0.0-test.54 (Meldung 19.12.2026): Word legt Fuss- und Endnoten in
# jedem Dokument an, nur mit Trennlinien, und `core.xml` mit leeren Feldern.
# Das ist kein ungelesener Text und wird nicht gemeldet.
_t13, _h13 = docx_zu_text(baue("trennlinien.docx", p("A"),
    {"word/endnotes.xml": "<w:endnotes><w:endnote><w:p><w:r><w:separator/></w:r></w:p></w:endnote></w:endnotes>",
     "word/footnotes.xml": "<w:footnotes><w:footnote><w:p><w:r><w:separator/></w:r></w:p></w:footnote></w:footnotes>",
     "docProps/core.xml": "<cp:coreProperties><dc:creator></dc:creator></cp:coreProperties>",
     "docProps/app.xml": "<Properties><Application>Microsoft Office Word</Application></Properties>",
     "word/_rels/document.xml.rels": '<Relationships><Relationship Type="http://x/relationships/footnotes"'
                                     ' Target="footnotes.xml"/></Relationships>'}))
check(not any(h["schluessel"] == "nicht_gelesen" for h in _h13),
      f"leere Fussnoten, Endnoten oder Angaben werden gemeldet: {_h13}")
# Seit 3.1.0 (R7): ein anderes Praefix fuer denselben Namensraum.
_t13, _h13 = docx_zu_text(baue("praefix.docx", p("A"),
    {"word/footnotes.xml": "<x:footnotes><x:footnote><x:p><x:r><x:t>Fussnote Hans Muster"
                           "</x:t></x:r></x:p></x:footnote></x:footnotes>"}))
check(any("t_fussnoten" in str(h.get("werte")) for h in _h13),
      f"Fussnote mit anderem Praefix verschwiegen: {_h13}")
_ohne = TMP / "ohne_body.docx"
with zipfile.ZipFile(_ohne, "w") as z:
    z.writestr("word/document.xml", f"<w:document {NS}/>")
_t13, _h13 = docx_zu_text(_ohne)
check(all(isinstance(h, dict) for h in _h13),
      f"ohne <w:body>: Hinweis ist kein Objekt: {_h13}")
print("   OK   stueckweise ausgepackt, Formularfelder gelesen, Endnoten gemeldet")

print("14. Gegenpruefung 28.11.2026 (Schwerpunkt word)")
def _tab14(innen):
    return f"<w:tbl><w:tr><w:tc>{innen}</w:tc></w:tr></w:tbl>"
_t14, _ = docx_zu_text(baue("tab_innen.docx", _tab14(p("Aussen") + _tab14(p("Innen")))))
check(_t14.count("Innen") == 1, f"innere Tabelle doppelt: {_t14!r}")
_tief = p("x" * 1000)
for _ in range(50):
    _tief = _tab14(_tief)
_t14, _ = docx_zu_text(baue("tab_50.docx", _tief))
check(len(_t14) < 2000, f"50 verschachtelte Tabellen vervielfachen den Text: {len(_t14)}")
_sdt = p("tief")
for _ in range(1500):
    _sdt = f"<w:sdt><w:sdtContent>{_sdt}</w:sdtContent></w:sdt>"
try:
    docx_zu_text(baue("sdt_tief.docx", _sdt))
    check(False, "1500 verschachtelte sdt werden gelesen")
except SystemExit as e:
    check(getattr(e, "schluessel", "") == "docx_tief", f"falscher Grund: {e!r}")
except RecursionError:
    check(False, "1500 verschachtelte sdt: RecursionError")
_t14, _ = docx_zu_text(baue("sdt_zelle.docx", "<w:tbl><w:tr><w:tc>" + p("Feld A")
    + "</w:tc><w:sdt><w:sdtContent><w:tc>" + p("Vertraulich Erfunden")
    + "</w:tc></w:sdtContent></w:sdt></w:tr></w:tbl>"))
check("Vertraulich Erfunden" in _t14, f"Zelle im Formularfeld fehlt: {_t14!r}")
_box = "<w:txbxContent>" + p("Frau Erfunden") + p("Spitalgasse 44a") + p("3011 Bern") + "</w:txbxContent>"
_mc = ('<w:p><w:r><mc:AlternateContent xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006">'
       f'<mc:Choice Requires="wps">{_box}</mc:Choice><mc:Fallback>{_box}</mc:Fallback>'
       '</mc:AlternateContent></w:r></w:p>')
_t14, _ = docx_zu_text(baue("textfeld.docx", _mc))
check(_t14 == "Frau Erfunden\nSpitalgasse 44a\n3011 Bern", f"Textfeld verklebt oder doppelt: {_t14!r}")
_t14, _ = docx_zu_text(baue("bindestrich.docx",
    "<w:p><w:r><w:t>Müller</w:t><w:noBreakHyphen/><w:t>Schmid</w:t></w:r></w:p>"))
check(_t14 == "Müller-Schmid", f"geschuetzter Bindestrich verschluckt: {_t14!r}")
_strict = TMP / "strict.docx"
with zipfile.ZipFile(_strict, "w") as z:
    z.writestr("word/document.xml", '<w:document xmlns:w="http://purl.oclc.org/ooxml/wordprocessingml/main">'
               "<w:body>" + p("Strict Erfunden") + "</w:body></w:document>")
check(docx_zu_text(_strict)[0] == "Strict Erfunden", "Strict Open XML gilt als leer")
import warnings as _w14
_w14.simplefilter("ignore")
_doppelt = TMP / "doppelt.docx"
with zipfile.ZipFile(_doppelt, "w") as z:
    for _txt in ("ERSTER", "ZWEITER"):
        z.writestr("word/document.xml", f"<w:document {NS}><w:body>{p(_txt)}</w:body></w:document>")
try:
    docx_zu_text(_doppelt)
    check(False, "zwei word/document.xml werden gelesen")
except SystemExit as e:
    check(getattr(e, "schluessel", "") == "docx_kaputt", f"falscher Grund: {e!r}")
_kaputt14 = bytearray(baue("deflate.docx", p("x" * 5000)).read_bytes())
with zipfile.ZipFile(TMP / "deflate_ok.docx", "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("word/document.xml", f"<w:document {NS}><w:body>{p('y' * 5000)}</w:body></w:document>")
_roh14 = bytearray((TMP / "deflate_ok.docx").read_bytes())
_roh14[60:90] = b"\xff" * 30
(TMP / "deflate_kaputt.docx").write_bytes(bytes(_roh14))
try:
    docx_zu_text(TMP / "deflate_kaputt.docx")
    check(False, "ein kaputter Deflate-Strom wird gelesen")
except SystemExit as e:
    check(getattr(e, "schluessel", "") == "docx_kaputt", f"falscher Grund: {e!r}")
except Exception as e:  # noqa: BLE001
    check(False, f"kaputter Deflate-Strom stuerzt ab: {type(e).__name__}")
_t14, _h14 = docx_zu_text(baue("teile.docx",
    "<w:p><w:del><w:r><w:delText>Geloescht</w:delText></w:r></w:del><w:r><w:t>Sichtbar</w:t></w:r></w:p>",
    {"docProps/core.xml": "<cp:coreProperties><dc:creator>Hans</dc:creator></cp:coreProperties>", "word/embeddings/a.xlsx": "x", "word/Header1.xml": "<x/>",
     "word/media/scan.png": "x", "word/charts/c.xml": "<x/>", "word/Comments.xml": "<x/>"}))
_teile14 = next((h["werte"]["teile"] for h in _h14 if h["schluessel"] == "nicht_gelesen"), [])
for _s in ("t_kopfzeilen", "t_kommentare", "t_einbettungen", "t_bilder",
           "t_diagramme", "t_geloescht"):
    check(_s in _teile14, f"{_s} nicht gemeldet: {_teile14}")
# Eigenschaften werden in der Datei geleert, kein Hinweis (Meldung 21.12.2026).
check("t_metadaten" not in _teile14, f"Eigenschaften noch gemeldet: {_teile14}")
check("Geloescht" not in _t14 and "Sichtbar" in _t14, f"geloeschter Text im Auszug: {_t14!r}")
# Ueber `lies()` laeuft Word in einem eigenen Prozess, mit demselben Ergebnis.
_d14 = lies(baue("prozess.docx", p("Im Prozess gelesen")))[0]
check(_d14.text == "Im Prozess gelesen" and _d14.format == "docx", f"lies(): {_d14!r}")
print("   OK   Tabellen einfach, Tiefe begrenzt, Formularzellen, Textfeld, Strict, doppelt, Hinweise, Prozess")

print("15. Gegenpruefung 28.11.2026: Feldbefehle, Formeln, Strict-Formen, Teile, Schreibweise")
_t15, _h15 = docx_zu_text(baue("feld.docx",
    '<w:p><w:fldSimple w:instr="HYPERLINK mailto:x@b.example"><w:r><w:t>Kontakt</w:t></w:r></w:fldSimple></w:p>'
    '<w:p><m:oMath xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math"><m:r><m:t>Formel Erfunden</m:t></m:r></m:oMath></w:p>',
    {"customXml/item1.xml": "<x/>", "word/settings.xml": '<w:settings><w:docVars><w:docVar w:name="a" w:val="b"/></w:docVars></w:settings>',
     "word/glossary/document.xml": "<x/>", "word/_rels/document.xml.rels": '<Relationships><Relationship Target="mailto:y@b.example" TargetMode="External"/></Relationships>'}))
check("Formel Erfunden" in _t15, f"Formeltext fehlt: {_t15!r}")
_teile15 = next((h["werte"]["teile"] for h in _h15 if h["schluessel"] == "nicht_gelesen"), [])
for _s in ("t_feldbefehle", "t_einbettungen"):
    check(_s in _teile15, f"{_s} nicht gemeldet: {_teile15}")
_strict15 = TMP / "strict_form.docx"
with zipfile.ZipFile(_strict15, "w") as z:
    z.writestr("word/document.xml", '<w:document xmlns:w="http://purl.oclc.org/ooxml/wordprocessingml/main" '
               'xmlns:a="http://purl.oclc.org/ooxml/drawingml/main"><w:body><w:p><w:r><w:drawing>'
               '<a:t>Form Erfunden</a:t></w:drawing></w:r></w:p></w:body></w:document>')
check("Form Erfunden" in docx_zu_text(_strict15)[0], "Text in einer Strict-Form fehlt")
_gk15 = TMP / "gross_klein.docx"
with zipfile.ZipFile(_gk15, "w") as z:
    z.writestr("word/document.xml", f"<w:document {NS}><w:body>{p('Koeder')}</w:body></w:document>")
    z.writestr("word/Document.xml", f"<w:document {NS}><w:body>{p('Echt')}</w:body></w:document>")
try:
    docx_zu_text(_gk15)
    check(False, "word/Document.xml neben word/document.xml wird gelesen")
except SystemExit as e:
    check(getattr(e, "schluessel", "") == "docx_kaputt", f"falscher Grund: {e!r}")
_t15, _ = docx_zu_text(baue("textfeld_danach.docx",
    "<w:p><w:r><w:t>Absender:</w:t><w:txbxContent>" + p("Erfunden") + "</w:txbxContent><w:t>Wohnort Bern</w:t></w:r></w:p>"))
check(_t15 == "Absender:\nErfunden\nWohnort Bern", f"Textfeld klebt am Folgetext: {_t15!r}")
print("   OK   Feldbefehle, Formeln, Strict-Formen, Teile, Schreibweise, Textfeld")

print("16. Letzte Gegenpruefung 28.11.2026: Absaetze in Formen und Formeln, Tabelle im Textfeld")
_A16 = 'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"'
_f16 = TMP / "formen.docx"
with zipfile.ZipFile(_f16, "w") as z:
    z.writestr("word/document.xml", f"<w:document {NS} {_A16}><w:body><w:p><w:r><w:drawing>"
               "<a:p><a:r><a:t>Erfunden Muster</a:t></a:r></a:p><a:p><a:r><a:t>3011 Bern</a:t></a:r><a:br/>"
               "<a:r><a:t>Zeile zwei</a:t></a:r></a:p></w:drawing></w:r></w:p></w:body></w:document>")
_t16 = docx_zu_text(_f16)[0]
check(_t16 == "Erfunden Muster\n3011 Bern\nZeile zwei", f"Form klebt: {_t16!r}")
_t16, _ = docx_zu_text(baue("tab_textfeld.docx", "<w:p><w:r><w:txbxContent><w:tbl><w:tr><w:tc>"
    + p("AHV-Nr.") + "</w:tc><w:tc>" + p("756.1234.5678.97") + "</w:tc></w:tr></w:tbl></w:txbxContent></w:r></w:p>"))
check(_t16 == "AHV-Nr.\t756.1234.5678.97", f"Tabelle im Textfeld: {_t16!r}")
print("   OK   Formen, Umbrueche, Tabelle im Textfeld")

print("17. Gegenpruefung 28.11.2026 (mittel): Document.xml, Beziehungen, Autoren, Alternativtexte")
_d17 = TMP / "nur_gross.docx"
with zipfile.ZipFile(_d17, "w") as z:
    z.writestr("word/Document.xml", f"<w:document {NS}><w:body>{p('Erfunden Muster')}</w:body></w:document>")
check(docx_zu_text(_d17)[0] == "Erfunden Muster", "einziges word/Document.xml abgewiesen")
_R17 = ('<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="r1" Type="http://schemas.openxmlformats.org/officeDocument/2006/'
        'relationships/{typ}" Target="{ziel}"{modus}/></Relationships>')
def _teile17(name, extra, koerper=p("Text")):  # noqa: B008 (ein fester Absatz, nie veraendert)
    _, h = docx_zu_text(baue(name, koerper, extra))
    return [t for x in h if x["schluessel"] == "nicht_gelesen" for t in x["werte"].get("teile", [])]
_ext = ' TargetMode="External"'
for _name, _rels, _soll in (
        ("mailto_gross", _R17.format(typ="hyperlink", ziel="MAILTO:erfunden@beispiel.ch", modus=_ext), "t_feldbefehle"),
        ("tel", _R17.format(typ="hyperlink", ziel="tel:+41790000000", modus=_ext), "t_feldbefehle"),
        ("https", _R17.format(typ="hyperlink", ziel="https://beispiel.ch/erfunden", modus=_ext), "t_feldbefehle"),
        ("kopf_frei", _R17.format(typ="header", ziel="kopf.xml", modus=""), "t_kopfzeilen"),
        ("fuss_frei", _R17.format(typ="footer", ziel="unten.xml", modus=""), "t_fusszeilen")):
    for _kod in ("utf-8", "utf-16"):
        _t = _teile17(f"{_name}_{_kod}.docx", {"word/_rels/document.xml.rels": _rels.encode(_kod)})
        check(_soll in _t, f"{_name} ({_kod}) nicht gemeldet: {_t}")
_t = _teile17("docvar16.docx", {"word/settings.xml": '<w:settings><w:docVars><w:docVar w:name="x" '
              'w:val="Erfunden"/></w:docVars></w:settings>'.encode("utf-16")})
check("t_metadaten" not in _t, f"docVar in UTF-16 gemeldet, wird aber geleert: {_t}")
_t = _teile17("ins_autor.docx", {}, '<w:p><w:ins w:author="Erfunden Muster" w:id="1"><w:r><w:t>neu'
              '</w:t></w:r></w:ins></w:p>')
check("t_autoren" in _t, f"Autor bei w:ins nicht gemeldet: {_t}")
_WP17 = 'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"'
_alt = TMP / "alttext.docx"
with zipfile.ZipFile(_alt, "w") as z:
    z.writestr("word/document.xml", f'<w:document {NS} {_WP17}><w:body><w:p><w:r><w:drawing><wp:inline>'
               '<wp:docPr id="1" name="Bild 1" descr="Erfunden Muster vor dem Haus"/></wp:inline>'
               '</w:drawing></w:r></w:p></w:body></w:document>')
_t = [t for x in docx_zu_text(_alt)[1] if x["schluessel"] == "nicht_gelesen" for t in x["werte"].get("teile", [])]
check("t_alttexte" in _t, f"Alternativtext nicht gemeldet: {_t}")
# Gegenprobe: interne Beziehungen (Stile, Einstellungen) bleiben still.
_t = _teile17("intern.docx", {"word/_rels/document.xml.rels": _R17.format(typ="styles", ziel="styles.xml", modus="")})
check(_t == [], f"Stile als nicht gelesen gemeldet: {_t}")
print("   OK   Document.xml, MAILTO/tel/https, frei benannte Kopfzeilen, UTF-16, Autoren, Alternativtexte")

print("18. Ein Teil, der sich nicht entpacken laesst, wird gemeldet")
# Gesamtanalyse 1.12.2026 (G14): eine kaputte `document.xml.rels` (falsche
# Pruefsumme) gab still «nichts» zurueck, und damit fiel auch die Meldung
# der Kopfzeile weg, auf die sie verweist. Der Rumpf blieb lesbar.
_kaputt = TMP / "rels_kaputt.docx"
_rels18 = _R17.format(typ="header", ziel="kopf.xml", modus="").encode()
with zipfile.ZipFile(_kaputt, "w", zipfile.ZIP_STORED) as z:
    z.writestr("word/document.xml", f"<w:document {NS}><w:body>{p('Hallo Welt')}</w:body></w:document>")
    z.writestr("word/_rels/document.xml.rels", _rels18)
_roh = bytearray(_kaputt.read_bytes())
_stelle = _roh.index(b"kopf.xml")
_roh[_stelle] = ord("K")
_kaputt.write_bytes(bytes(_roh))
_text, _h = docx_zu_text(_kaputt)
_t = [t for x in _h if x["schluessel"] == "nicht_gelesen" for t in x["werte"].get("teile", [])]
check(_text.strip() == "Hallo Welt", f"Rumpf nicht gelesen: {_text!r}")
check("t_unlesbar" in _t, f"unlesbarer Teil nicht gemeldet: {_h}")
# Gegenprobe: dieselbe Datei heil meldet die Kopfzeile, aber nichts Unlesbares.
_heil = TMP / "rels_heil.docx"
with zipfile.ZipFile(_heil, "w", zipfile.ZIP_STORED) as z:
    z.writestr("word/document.xml", f"<w:document {NS}><w:body>{p('Hallo Welt')}</w:body></w:document>")
    z.writestr("word/_rels/document.xml.rels", _rels18)
_t = [t for x in docx_zu_text(_heil)[1] if x["schluessel"] == "nicht_gelesen" for t in x["werte"].get("teile", [])]
check(_t == ["t_kopfzeilen"], f"heile Datei falsch gemeldet: {_t}")
print("   OK   kaputte Beziehungen gemeldet, heile still")

print("19. Word liest ueber den gemeinsamen Paketleser (S14, seit 3.0.0)")
# Eine Stelle fuer die ZIP-Grenzen: `docx.py` oeffnet kein ZIP mehr selbst.
# Strenger als vorher: ein doppelter Teilname bricht auch ausserhalb von
# `word/document.xml` ab, mit dem Word-Schluessel.
import warnings as _w19
_q19 = (Path(__file__).resolve().parent.parent / "core" / "dokumente" / "docx.py").read_text()
check("zipfile.ZipFile" not in _q19 and "import zipfile" not in _q19,
      "docx.py oeffnet wieder selbst ein ZIP")
_d19 = _io13.BytesIO()
with _w19.catch_warnings():
    _w19.simplefilter("ignore")
    with zipfile.ZipFile(_d19, "w") as z:
        z.writestr("word/document.xml", f"<w:document {NS}><w:body>{p('Hallo')}</w:body></w:document>")
        z.writestr("word/header1.xml", "<x/>")
        z.writestr("word/Header1.xml", "<y/>")
try:
    docx_zu_text(_d19.getvalue())
    check(False, "doppelte Kopfzeile nicht abgewiesen")
except SystemExit as _e19:
    check(getattr(_e19, "schluessel", None) == "docx_kaputt",
          f"falscher Schluessel: {getattr(_e19, 'schluessel', None)}")
print("   OK   kein eigenes ZIP mehr, doppelter Teil abgewiesen mit docx_kaputt")

print("20. Word muss die maskierte Datei oeffnen: feste Formen, eindeutige Namen, gueltige Ziele")
# Meldung vom 22.12.2026: ein maskierter Projektauftrag ging in Word nicht mehr
# auf, mit und ohne Platzhalter. LibreOffice und die XSD-Schemas nehmen alle
# diese Faelle an, deshalb stehen sie hier einzeln.
import re

from core.dokumente import docx_maske as _dm20
from core.dokumente import nachlese as _nl20
from core.dokumente import schwarz as _sw20
from core.textform import absaetze_straffen as _st20
from core.textform import wert_spannen as _ws20

_v = len(failures)
_lang20 = "Projektleitung, Stellvertretung und Kontakt im Projekt: Hans Muster"[-64:]
_k20 = (
    '<w:p><w:r><w:rPr><w:b/><w14:ligatures w14:val="none"/></w:rPr>'
    '<w:t>Hans Muster</w:t></w:r></w:p>'
    '<w:p><w:r><w:rPr><w:lang w:val="it-IT"/></w:rPr><w:t>Petra Beispiel, CH, IT</w:t></w:r></w:p>'
    f'<w:p><w:sdt><w:sdtPr><w:alias w:val="{_lang20}"/><w:tag w:val="Hans Muster"/><w:dropDownList>'
    '<w:listItem w:displayText="Hans Muster" w:value="Hans Muster"/>'
    '<w:listItem w:displayText="Petra Beispiel" w:value="Petra Beispiel"/></w:dropDownList></w:sdtPr>'
    '<w:sdtContent><w:r><w:t>Hans Muster</w:t></w:r></w:sdtContent></w:sdt></w:p>'
    '<w:p><w:sdt><w:sdtPr><w:date w:fullDate="2026-06-22T00:00:00Z"><w:lid w:val="de-CH"/></w:date></w:sdtPr>'
    '<w:sdtContent><w:r><w:t>22.06.2026</w:t></w:r></w:sdtContent></w:sdt></w:p>'
    '<w:p><w:hyperlink w:anchor="_Toc233380547"><w:r><w:t>Kapitel</w:t></w:r><w:r><w:instrText xml:space="preserve">'
    ' PAGEREF _Toc233380547 \\h </w:instrText></w:r></w:hyperlink><w:fldSimple w:instr=" REF _Ref233380548 \\h "/>'
    '<w:r><w:instrText> AUTHOR "Hans Muster" </w:instrText></w:r></w:p>'
    '<w:p><w:sdt><w:sdtPr><w:id w:val="1234567890"/><w:tag w:val="1234567890"/></w:sdtPr><w:sdtContent/></w:sdt>'
    '<w:r><w:drawing><wp:docPr id="1234567890" name="Bild 1234567890"/></w:drawing></w:r>'
    '<w:r><w:pict><v:shape id="Form" o:gfxdata="UEsDBBQA/IT/BgAI" alt="x"/></w:pict></w:r></w:p>'
    '<w:p><w:r><w:rPr><w:b/><w:rPrChange w:id="9" w:author="Kim Bearbeiter" w:date="2026-06-22T10:00:00Z"><w:rPr/>'
    '</w:rPrChange></w:rPr><w:t>an Hans Muster heute</w:t></w:r></w:p>'
    '<w:p><w:bookmarkStart w:id="5" w:name="_Toc233380547"/><w:bookmarkEnd w:id="5"/>'
    '<w:bookmarkStart w:id="6" w:name="Hans_Muster"/><w:bookmarkEnd w:id="6"/>'
    '<w:hyperlink w:anchor="Hans_Muster"><w:r><w:t>dort</w:t></w:r></w:hyperlink></w:p>'
    '<w:p><w:ins w:id="1" w:author="Hans Muster" w:date="2026-06-22T10:00:00Z"><w:r><w:t>neu</w:t></w:r></w:ins></w:p>')
_ns20 = NS + (
    ' xmlns:w14="http://schemas.microsoft.com/office/word/2010/wordml"'
    ' xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"'
    ' xmlns:v="urn:schemas-microsoft-com:vml" xmlns:o="urn:schemas-microsoft-com:office:office"')
_b20 = _io13.BytesIO()
with zipfile.ZipFile(_b20, "w") as z:
    z.writestr("word/document.xml", f"<w:document {_ns20}><w:body>{_k20}</w:body></w:document>")
    z.writestr("word/_rels/document.xml.rels", (
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="r1" Type="x/hyperlink" Target="https://www.muster.ch/a/Hans%20Muster?x=1#y" TargetMode="External"/>'
        '<Relationship Id="r2" Type="x/hyperlink" Target="mailto:hans@muster.ch" TargetMode="External"/></Relationships>'))
    z.writestr("word/people.xml", '<w15:people xmlns:w15="http://schemas.microsoft.com/office/word/2012/wordml">'
               '<w15:person w15:author="Hans Muster"><w15:presenceInfo w15:providerId="AD" w15:userId="u1"/></w15:person>'
               '<w15:person w15:author="Petra Beispiel"><w15:presenceInfo w15:providerId="AD" w15:userId="u2"/></w15:person></w15:people>')
_wb20 = {"[FULLNAME_1]": "Hans Muster", "[FULLNAME_2]": "Petra Beispiel", "[COUNTRY_1]": "CH", "[ORG_1]": "IT",
         "[DATE_1]": "22.06.2026", "[DATE_2]": "2026-06-22", "[DATE_3]": "_Toc233380547", "[IDDOC_1]": "1234567890", "[URL_1]": "www.muster.ch", "[EMAIL_1]": "hans@muster.ch"}
for _tags in (True, False):
    with _sw20.ohne_tags(not _tags), _nl20.melden() as _rest20:
        _lt20 = _st20(_dm20.lesetext(_b20.getvalue())[0])
        _neu20, _ = _dm20.schreiben(_b20.getvalue(), _ws20(_lt20, _wb20, leerraum=True), woerterbuch=_wb20)
    with zipfile.ZipFile(_io13.BytesIO(_neu20)) as z:
        _d, _r, _p20 = (z.read(n).decode() for n in ("word/document.xml", "word/_rels/document.xml.rels", "word/people.xml"))
    _wie = "mit" if _tags else "ohne"
    check(not _rest20, f"{_wie} Tags: Nachlese meldet {_rest20}")
    check(set(re.findall(r'<w:(?:lang|lid) w:val="([^"]*)"', _d)) == {"de-CH", "it-IT"},
          f"{_wie} Tags: Sprachangabe veraendert")
    check('w:date="2026-06-22T10:00:00Z"' in _d and "fullDate" not in _d, f"{_wie} Tags: Datum")
    for _a in ("displayText", "value"):
        _w = re.findall(rf'<w:listItem[^>]* w:{_a}="([^"]*)"', _d)
        check(len(set(_w)) == 2 and "Muster" not in str(_w), f"{_wie} Tags: Auswahlliste {_a} {_w}")
    check(all(len(a) <= 64 for a in re.findall(r'<w:alias w:val="([^"]*)"', _d)), f"{_wie} Tags: Titel zu lang")
    _z = re.findall(r'Target="([^"]*)"', _r)
    check(all(re.fullmatch(r"[\w:/.?=#%&@+-]+", x, re.A) for x in _z) and "Muster" not in _r and "muster" not in _r,
          f"{_wie} Tags: Link-Ziel ungueltig {_z}")
    # Zweite Meldung vom 22.12.2026: die Sprungmarken des Inhaltsverzeichnisses
    # standen als Daten im Vokabular und wurden in der Datei ersetzt.
    check("_Toc" not in _lt20 and "_Ref" not in _lt20 and "AUTHOR" in _lt20, f"Sprungmarke im Lesetext: {_lt20}")
    check(_d.count("_Toc233380547") == 3 and "_Ref233380548" in _d, f"{_wie} Tags: Sprungmarke ersetzt")
    _m = re.findall(r'w:(?:name|anchor)="([^"]*)"', _d)
    check(all(re.fullmatch(r"\w+", x) for x in _m) and len(set(_m)) == 2 and "Muster" not in str(_m),
          f"{_wie} Tags: Name einer Sprungmarke ungueltig {_m}")
    # An der Datei des Anwenders gefunden: eine Bildnummer mit zehn Ziffern
    # galt als Kennung, und «IT» stand zufaellig in der kodierten Formkopie.
    check('<w:id w:val="1234567890"/>' in _d and '<wp:docPr id="1234567890"' in _d,
          f"{_wie} Tags: Laufnummer ersetzt")
    check("Bild 1234567890" not in _d and '<w:tag w:val="1234567890"' not in _d,
          f"{_wie} Tags: Kennung in einem Textattribut bleibt stehen")
    check('<v:shape id="Form" alt="x"/>' in _d, f"{_wie} Tags: Formkopie nicht sauber entfernt")
    # Der Bearbeiter steht nicht im Vokabular: die Nachlese saehe ihn nicht.
    check("Bearbeiter" not in _d and _d.count("<w:rPrChange ") == 1,
          f"{_wie} Tags: Bearbeiter einer Formataenderung bleibt stehen")
    check(_p20.count("<w15:person ") == 1 and "u2" not in _p20, f"{_wie} Tags: Personen doppelt")
    check(re.search(r'<w:color [^>]*/>.*?<w14:ligatures', _d) is not None, f"{_wie} Tags: Formatierung in falscher Reihenfolge")
if len(failures) == _v:
    print("   OK   Sprache, Datum, Auswahlliste, Laengen, Links, Personen, Reihenfolge")

print()
if failures:
    print(f"{len(failures)} Pruefung(en) fehlgeschlagen.")
    raise SystemExit(1)
print("DOCX-Leser in Ordnung.")
