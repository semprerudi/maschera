"""Dateien, die Umlaute und Umbrueche als Zeichenfolgen schreiben (seit 3.5.0, `core/dokumente/textarten.py`).

Geprueft wird, was der Filter zu sehen bekommt: steht der Name nicht lesbar im
Text, kann ihn niemand maskieren. Alle Werte sind erfunden.
"""
import json
import sys
import time
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))

from core.dokumente import ALLE, datei_zurueck, lies_daten
from core.dokumente import mail as _mail
from core.dokumente import nachlese
from core.dokumente.text_maske import text_maskieren
from core.dokumente.textarten import rtf_auspacken, rtf_zu_text
from core.hinweise import Abbruch

failures: list[str] = []


def check(ok: bool, msg: str) -> None:
    if not ok:
        failures.append(msg)
        print(f"   FEHL {msg}")


def text(roh: bytes, name: str) -> str:
    return lies_daten(roh, name)[0].text


def soll(ist: str, erwartet: str, was: str) -> None:
    # Nicht ueber `check`: der Katalog zaehlt jeden Aufruf vor Punkt 1 als eigene Pruefung.
    if ist != erwartet:
        failures.append(was)
        print(f"   FEHL {was}: {ist!r} statt {erwartet!r}")


print("1. RTF: Umlaute, Tabellen, Kopfzeile, Fussnote, Textfeld, Kommentar")
_n = len(failures)
RTF = rb"""{\rtf1\ansi\ansicpg1252\deff0{\fonttbl{\f0\fnil Arial;}{\f1\fcharset238 Arial CE;}{\f2\fcharset128 MS;}}
{\colortbl;\red0\green0\blue0;}{\stylesheet{\s1 Titel;}}{\info{\author Verfasser}}{\*\generator Prog 1.0;}
{\header Kopf R\'fcegg\par}\uc1 Frau \b M\'fc\b0 ller \u-10179?\u-8704? \f1 \'a3ukasz\f0  A\~B x\-y {\uc2\u252\'c3\'bc}{\footnote Fuss}
{\shp{\*\shpinst{\sp{\sn dx}{\sv 12}}{\shptxt Feld\par}}}{\pict\pngblip 89504e47}\bin3 }}}
\trowd Name\cell Z\'fcst\cell\row{\field{\*\fldinst{HYPERLINK "mailto:ida.muster@example.ch"}}{\fldrslt Mail}}
\par{\f2 \'83\'41\'83\'89}{\*\annotation Kommentar}\{x\}}"""
soll(text(RTF, "brief.rtf"),
     "Kopf Rüegg\nFrau Müller 😀 Łukasz A B xy ü\nFuss\nFeld\nName\tZüst\nida.muster@example.ch Mail\nアラ\nKommentar{x}", "RTF")
soll(text(b"{\\rtf1{\\*\\irgendwas{\\shptxt Feld}}{\\*\\do\\dobxpage{\\dptxbxtext Alt}}}", "x.rtf"), "Feld\nAlt", "Textfeld in fremder Gruppe, Word 6")
soll(text(b"{\\rtf1\\ansi Ida Z\\'fcst}", "alt.doc"), "Ida Züst", "RTF mit der Endung .doc")
soll(text(b"{\\rtf1\\ansi Ida Z\\'fcst}", "x.txt"), "Ida Züst", "RTF mit der Endung .txt")
try:
    lies_daten(b"altes Word", "alt.doc")
    check(False, "ein .doc ohne RTF wird gelesen")
except Abbruch as e:
    check(e.schluessel == "word_alt", f"Grund: {e.schluessel}")
if len(failures) == _n:
    print("   OK   Kodierungen, Ersatzzeichen, Feld und Bilddaten")

print("2. Ein kaputtes oder boesartiges RTF haelt nichts auf")
_n = len(failures)
_t = time.time()
for _roh in (b"{\\rtf1 " + b"{" * 1_000_000, b"{\\rtf1 " + b"}" * 1_000_000, b"{\\rtf1 " + b"\\'fc" * 1_000_000,
             b"{\\rtf1 \\bin99999999999 x", b"{\\rtf1 \\bin-5 x}", b"{\\rtf1 \\u99999999? \\uc-3 x\\", b"{\\rtf1\\ansicpg99999 \\'fc}",
             b"{\\rtf1\\ansicpg037 \\'fc}"):
    check(isinstance(rtf_zu_text(_roh), str), f"{_roh[:30]!r}")
check(time.time() - _t < 20, f"dauert {time.time() - _t:.0f} s")
if len(failures) == _n:
    print("   OK   Klammern, Laengen, unbekannte Kodierung")

print("3. JSON, XML, HTML")
_n = len(failures)
_j = {"n": "Müller 😀", "pfad": "C:\\u00fc", "zeile": "a\nb\"c", "steuer": "\x01\u2028"}
_roh = json.dumps(_j).encode()
_t3 = text(_roh, "x.json")
check("Müller 😀" in _t3 and json.loads(_t3) == _j, f"JSON: {_t3!r}")
soll(text(rb'{"a":"\ud83d x"}', "x.json"), r'{"a":"\ud83d x"}', "halbe Ersatzfolge")
soll(text("<n>M&#252;ller &#xE9; &amp;uuml; &lt;b&gt; &foo;</n>".encode(), "x.xml"),
     "<n>Müller é &amp;uuml; &lt;b&gt; &foo;</n>", "XML")
soll(text(b"<p>M&uuml;ller</p><script>x</script><a href='mailto:ida@example.ch'>Mail</a>", "x.html").split(),
     ["Müller", "ida@example.ch", "Mail"], "HTML")
soll(text('<meta charset="iso-8859-2"><p>Łukasz</p>'.encode("iso-8859-2"), "x.htm").strip(), "Łukasz", "HTML mit eigener Kodierung")
soll(text(b"<svg><path d='M0'/></svg><button>Los</button><select><option>Ida</select><textarea>Olten</textarea>"
          b"<ida@example.ch>", "x.html").split(), ["Los", "Ida", "Olten", "<ida@example.ch>"], "Webseite")
if len(failures) == _n:
    print("   OK   Buchstaben lesbar, das Format bleibt gueltig")

print("4. Kalender und Kontakt: umbrochene Zeilen, =C3=BC")
_n = len(failures)
soll(text(b"BEGIN:VEVENT\r\nSUMMARY:Ida Zum\r\n steg\r\nLOCATION:Ol\r\n\tten\r\nEND:VEVENT", "x.ics"),
     "BEGIN:VEVENT\nSUMMARY:Ida Zumsteg\nLOCATION:Olten\nEND:VEVENT", "ICS")
soll(text(b"FN;CHARSET=UTF-8;ENCODING=QUOTED-PRINTABLE:M=C3=BCl=\r\nler\r\nN;QUOTED-PRINTABLE:Z=FCst\r\nTEL:079=3D", "x.vcf"),
     "FN:Müller\nN:Züst\nTEL:079=3D", "VCF")
soll(text(b"ADR;TYPE=HOME:;;Obere Gasse 5;Olten;SO;4600;Schweiz\nitem1.ADR:;;Dorf 1\\, Hof;Wil;;;\nADR:kurz;x", "x.vcf"),
     "ADR;TYPE=HOME:Obere Gasse 5, 4600 Olten, SO, Schweiz\nitem1.ADR:Dorf 1, Hof, Wil\nADR:kurz;x", "Adresse")
soll(text(b"FN:Ida\r\nPHOTO;ENCODING=b;TYPE=JPEG:QUJD\r\n QUJD\r\nTEL:1\r\nLOGO;ENCODING=BASE64:QUJD\r\nQUJD\r\n\r\nORG:Kern", "x.vcf"),
     "FN:Ida\nPHOTO: …\nTEL:1\nLOGO: …\nORG:Kern", "Bild im Kontakt")
if len(failures) == _n:
    print("   OK   Namen und Adressen wieder ganz")

print("5. Outlook ohne Textrumpf: HTML, dann gepacktes RTF")
_n = len(failures)


class _Ole:
    def __init__(self, stroeme: dict[str, bytes]) -> None:
        self.stroeme = stroeme

    def exists(self, name: str) -> bool:
        return name in self.stroeme

    def openstream(self, name: str):
        import io
        return io.BytesIO(self.stroeme[name])


# Das Beispiel aus der Beschreibung des Formats (MS-OXRTFCP 4.1).
_LZFU = bytes.fromhex("2d0000002b0000004c5a4675f1c5c7a703000a007263706731323542320af32068656c090020627705b06c647d0a800fa0")
soll(rtf_auspacken(_LZFU), b"{\\rtf1\\ansi\\ansicpg1252\\pard hello world}\r\n", "ausgepackt")
_blank = b"{\\rtf1 Ida Z\\'fcst}"
_roh5 = b"\0" * 4 + len(_blank).to_bytes(4, "little") + b"MELA" + b"\0" * 4 + _blank
soll(_mail._msg_rumpf_sonst(_Ole({"__substg1.0_10090102": _roh5})), "Ida Züst", "RTF ungepackt")
soll(_mail._msg_rumpf_sonst(_Ole({"__substg1.0_10090102": _LZFU, "__substg1.0_10130102": b"<p>Z&uuml;st</p>"})), "Züst", "HTML zuerst")
soll(_mail._msg_rumpf_sonst(_Ole({"__substg1.0_1013001F": "<p>Züst</p>".encode("utf-16-le")})), "Züst", "HTML als Text")
for _roh in (b"", b"kurz", _LZFU[:20], b"\0" * 4 + b"\xff" * 4 + b"LZFu" + b"\0" * 40, b"\0" * 16 + b"\xff" * 99):
    check(isinstance(rtf_auspacken(_roh), bytes), f"{_roh[:12]!r}")
soll(_mail._msg_rumpf_sonst(_Ole({})), "", "gar kein Rumpf")
if len(failures) == _n:
    print("   OK   Beispiel des Formats, HTML vor RTF, kaputt gibt leer")

print("6. Zurueck in JSON, HTML und CSV: das Format bleibt gueltig")
_n = len(failures)
WB = {"[ORG_1]": 'Kern "&" Söhne', "[CITY_1]": "Olten"}
check(json.loads(datei_zurueck(b'{"o":"[ORG_1]"}', ".json", WB)[0]) == {"o": 'Kern "&" Söhne'}, "JSON")
soll(datei_zurueck(b'<p title="[ORG_1]">[CITY_1]</p>', ".html", WB)[0].decode(),
     '<p title="Kern &quot;&amp;&quot; Söhne">Olten</p>', "HTML")
soll(datei_zurueck(b"a;[CITY_1]\r\n", ".csv", WB)[0], b"a;Olten\r\n", "CSV")
soll(datei_zurueck("Grüsse [CITY_1]".encode("utf-16"), ".txt", WB)[0].decode("utf-16"), "Grüsse Olten", "UTF-16")
soll(datei_zurueck("Grüsse [CITY_1]".encode("cp1252"), ".txt", {"[CITY_1]": "Łódź"})[0].decode(), "Grüsse Łódź", "aus cp1252")
if len(failures) == _n:
    print("   OK   Anfuehrungszeichen und & geschuetzt, Zeilenenden bleiben")

print("7. Die Dateiwahl bietet an, was gelesen wird")
_n = len(failures)
import re

_wahl = re.search(r'id="datei"[^>]*accept="([^"]+)"', (WURZEL / "app/static/index.html").read_text(encoding="utf-8"), re.S)
_nur_browser = {".webp", ".avif", ".heic", ".heif"}      # macht der Browser zu PNG
soll(sorted(set(_wahl[1].split(",")) ^ (ALLE | _nur_browser)), ["", ".text"], "Unterschied zwischen Dateiwahl und Leser")
if len(failures) == _n:
    print("   OK   gleiche Liste")

print("8. Maskiert im eigenen Format: HTML, JSON, XML, CSV und Text (`text_maske.py`)")
_n = len(failures)
WB8 = {"[FULLNAME_1]": "Zoë Müller", "[CITY_1]": "Olten", "[EMAIL_1]": "zoë@x-müller.ch", "[AGE_1]": "47",
       "[JOBTITLE_1]": "kundin", "[ORG_1]": "Meier & Co", "[STREET_1]": "Gasse 5\\n4600 Olten"}


def maske(quelle: str | bytes, endung: str, tags: bool = True, **mehr: str) -> str:
    roh = quelle if isinstance(quelle, bytes) else quelle.encode()
    with nachlese.melden() as rest:
        neu, _aus = text_maskieren(roh, endung, {**WB8, **mehr}, tags)
    if rest:
        failures.append(f"{endung}: Rest {rest}")
        print(f"   FEHL {endung}: Rest {rest}")
    return neu.decode()


soll(maske('<title>Zo&euml; M&uuml;ller</title><style>.a{width:47px}</style><p class="Olten" width=47 title="47">Zoë <b>Mü</b>ller, 47</p>'
           '<td>Zoë</td><td>Müller</td><a href="mailto:zo%C3%AB@x-m%C3%BCller.ch?subject=Olten">M</a> 3 < 4 Meier &amp; Co'
           '<!-- Olten --><script>var a="Olten",b=47</script>', ".html"),
     '<title>[FULLNAME_1]</title><style>.a{width:47px}</style><p class="[CITY_1]" width=47 title="[AGE_1]">[FULLNAME_1]<b></b>, [AGE_1]</p>'
     '<td>[FULLNAME_1]</td><td></td><a href="mailto:[EMAIL_1]?subject=[CITY_1]">M</a> 3 < 4 [ORG_1]'
     '<!-- [CITY_1] --><script>var a="[CITY_1]",b=47</script>', "HTML maskiert")
_json8 = '{"kundin":"Zo\\u00eb M\\u00fcller","alter":47,"x":[true,"\\nOlten"],"adr":"Gasse 5\\n4600 Olten"}'
soll(json.loads(maske(_json8, ".json")), {"kundin": "[FULLNAME_1]", "alter": "[AGE_1]", "x": [True, "\n[CITY_1]"], "adr": "[STREET_1]"}, "JSON maskiert")
soll(json.loads(maske(_json8, ".json", False))["alter"], "█" * 6, "JSON geschwaerzt")
soll(maske('<?xml version="1.0"?><a><kundin n="Olten">Zo&#235; Müller</kundin><f>Meier &amp; Co</f><![CDATA[Olten]]></a>', ".xml", **{"[ORG_1]": "Meier &amp; Co"}),
     '<?xml version="1.0"?><a><kundin n="[CITY_1]">[FULLNAME_1]</kundin><f>[ORG_1]</f><![CDATA[[CITY_1]]]></a>', "XML maskiert")
soll(maske('<?xml version="1.0"?><?notiz fuer="Olten"?><a>Olten</a>', ".xml"),
     '<?xml version="1.0"?><?notiz fuer="[CITY_1]"?><a>[CITY_1]</a>', "XML: Anweisung an ein Programm")
soll(text_maskieren("a;ü\r\nZoë Müller;Olten\r\nZoë\r\nMüller;x".encode("cp1252"), ".csv", WB8)[0],
     "a;ü\r\n[FULLNAME_1];[CITY_1]\r\nZoë\r\nMüller;x".encode("cp1252"), "CSV in cp1252, zwei Zeilen sind kein Name")
soll(maske("\ufeffZoë\r\nMüller Olten", ".txt"), "\ufeff[FULLNAME_1] [CITY_1]", "Text mit Umbruch im Namen")
soll(maske("kundin: Zoë Müller\nort: Olten\n", ".yaml"), "kundin: [FULLNAME_1]\nort: [CITY_1]\n", "YAML")
soll(text_maskieren("ü Zoë Müller".encode("utf-16"), ".txt", WB8)[0].decode("utf-16"), "ü [FULLNAME_1]", "UTF-16")
soll(text_maskieren(b"{\\rtf1 Zo\\'eb M\\'fcller}", ".rtf", WB8), (b"[FULLNAME_1]", ".txt"), "RTF kommt als Text")
soll(text_maskieren(b"Subject: Olten\n\nHallo", ".eml", WB8)[1], ".txt", "Mail kommt als Text")
soll(text_maskieren("<p>ü Olten</p>".encode("cp1252"), ".html", WB8, False)[0].decode("cp1252"), "<p>ü " + "&#9608;" * 6 + "</p>", "Block in cp1252")
with nachlese.melden() as _rest:
    text_maskieren(b"<a><Olten>x</Olten></a>", ".xml", WB8)
soll([r["werte"]["platzhalter"] for r in _rest], ["CITY_1"], "ein Name als Tag wird gemeldet")
try:
    text_maskieren(b"\x89PNG\r\n\x1a\n\0", ".txt", WB8)
    check(False, "ein Bild als .txt geht ungeprueft hinaus")
except Abbruch as e:
    check(e.schluessel == "datei_binaer", f"Grund: {e.schluessel}")
_t = time.monotonic()
_lang = b"NOTE;ENCODING=QUOTED-PRINTABLE:" + (b"abcdefghij" * 7 + b"=\n") * 120000 + b"Olten\n"
check(text(_lang, "x.vcf").rstrip().endswith("ghijOlten") and time.monotonic() - _t < 5,
      f"eine lange Kontaktdatei haelt auf: {time.monotonic() - _t:.0f} s")
_t = time.monotonic()
for _q, _e in (("<" * 50000, ".html"), ('<a "' * 50000, ".html"), ("<a " * 50000 + ">", ".xml"), ("<script>" * 50000, ".html"),
               ('"\\' * 50000, ".json"), ("<a " + "x" * 100000 + ">", ".html"), ("%C3" * 50000 + "&", ".html")):
    with nachlese.melden():
        text_maskieren(_q.encode(), _e, {"[CITY_1]": "Olten"})
check(time.monotonic() - _t < 20, f"kaputte Dateien halten auf: {time.monotonic() - _t:.0f} s")
if len(failures) == _n:
    print("   OK   Tags, Attribute, Feldnamen, Kodierung und Zeilenenden bleiben, Reste gemeldet, kaputt bleibt schnell")

print()
if failures:
    print(f"FEHLGESCHLAGEN — {len(failures)}:")
    for f in failures:
        print(f"  - {f}")
    raise SystemExit(1)
print("Alle Pruefungen bestanden.")
