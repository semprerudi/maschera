"""Seltene Wege, die bis 3.5.0 keine Pruefung ging.

Gefunden mit der Abdeckungsmessung vom 25.12.2026: Zeilen, die kein Test
beruehrte und die trotzdem entscheiden, ob ein Wert stehen bleibt, ein Betrag
wieder rechnet oder ein Fehler verstaendlich endet. Alle Werte sind erfunden.
"""
import base64
import http.server
import io
import json
import sys
import threading
import time
import zipfile
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))

from core.dokumente import datei_zurueck, lies_daten, pdf_zeichen, schwarz
from core.dokumente.text_maske import text_maskieren

failures: list[str] = []


def check(ok: bool, msg: str) -> None:
    if not ok:
        failures.append(msg)
        print(f"   FEHL {msg}")


def fertig(vorher: int, satz: str) -> None:
    if len(failures) == vorher:
        print(f"   OK   {satz}")


def zipbau(teile: dict[str, str]) -> bytes:
    puffer = io.BytesIO()
    with zipfile.ZipFile(puffer, "w", zipfile.ZIP_DEFLATED) as z:
        for n, inhalt in teile.items():
            z.writestr(n, inhalt)
    return puffer.getvalue()


OX = "http://schemas.openxmlformats.org/"
OD = OX + "officeDocument/2006/relationships"
W = OX + "wordprocessingml/2006/main"
WERT = "ida.zumsteg@example.ch"

print("1. PDF: Zeichenketten mit Escapes, Klammern und ungeraden Hexziffern")
_n = len(failures)
for _roh, _soll in (
        (rb"(a\(b\)c)", b"a(b)c"), (rb"(a(b)c)", b"a(b)c"), (rb"(\101\60x)", b"A0x"),
        (rb"(\7)", b"\x07"), (rb"(\n\r\t\\)", b"\n\r\t\\"), (b"(ab\\\ncd)", b"abcd"),
        (b"(ab\\\r\ncd)", b"abcd"), (b"(ab\\\rcd)", b"abcd"), (b"(ab\r\ncd)", b"ab\ncd"), (b"(ab\rcd)", b"ab\ncd"),
        (rb"(\q)", b"q")):
    _ende, _wert = pdf_zeichen._literal(_roh, 0)
    check(_wert == _soll and _ende == len(_roh), f"{_roh!r}: {_wert!r} bis {_ende}")
for _roh, _soll in (
        (b"BT /F1 9 Tf (abc) Tj ET", b"BT /F1 9 Tf [<61><62><63>]TJ ET"),
        (b"BT /F1 9 Tf [(ab) -20 (c)] TJ ET", b"BT /F1 9 Tf [<61><62> -20 (c)] TJ ET"),
        (b"BT /F1 9 Tf <616> Tj ET", b"BT /F1 9 Tf [<61><60>]TJ ET"),
        (b"/P <</MCID 0>> BDC BT /F1 9 Tf (ab) Tj ET EMC", b"/P <</MCID 0>> BDC BT /F1 9 Tf [<61><62>]TJ ET EMC"),
        (b"q /F1 9 Tf Q BT (ab) Tj ET", b"q /F1 9 Tf Q BT (ab) Tj ET"),
        (b"BT % (ab) Tj\n/F1 9 Tf (ab) Tj ET", b"BT % (ab) Tj\n/F1 9 Tf [<61><62>]TJ ET")):
    _neu, _ = pdf_zeichen.zerlegen(_roh, {"F1": 1})
    check(_neu == _soll, f"{_roh!r} wird {_neu!r}")
for _roh in (b"BT (ab", b"BT ) Tj", b"BI /W 1 ID xx"):
    try:
        pdf_zeichen.zerlegen(_roh, {"F1": 1})
        check(False, f"unlesbarer Strom geht durch: {_roh!r}")
    except (ValueError, IndexError):
        pass
fertig(_n, "Text der Seite bleibt derselbe, Unlesbares wirft")

print("2. OpenDocument: Betraege rechnen nach dem Rueckweg wieder")
_n = len(failures)
_NS = " ".join(f'xmlns:{k}="urn:oasis:names:tc:opendocument:xmlns:{k}:1.0"' for k in ("office", "text", "table")) \
    + ' xmlns:calcext="urn:org:documentfoundation:names:experimental:calc:xmlns:calcext:1.0"'


def tabelle(zellen: str) -> bytes:
    return zipbau({"mimetype": "application/vnd.oasis.opendocument.spreadsheet", "content.xml":
                   f"<office:document-content {_NS}><office:body><office:spreadsheet><table:table>"
                   f"<table:table-row>{zellen}</table:table-row></table:table></office:spreadsheet></office:body>"
                   "</office:document-content>"})


_WB = {"[AMOUNT_1]": "1200.5", "[AMOUNT_2]": "rund 80", "[PHONE_1]": "0795551234"}
_zelle = '<table:table-cell office:value-type="string" calcext:value-type="string"><text:p>{}</text:p></table:table-cell>'
_formel = '<table:table-cell table:formula="of:=[.A1]*2" office:value-type="float" office:value="0"><text:p>0</text:p></table:table-cell>'
_neu, _zahl, _ = datei_zurueck(tabelle("".join(_zelle.format(p) for p in _WB) + _formel), ".ods", _WB)
_d = zipfile.ZipFile(io.BytesIO(_neu)).read("content.xml").decode()
check('office:value-type="float" office:value="1200.5" calcext:value-type="float"><text:p>1200.5<' in _d, f"Betrag: {_d}")
check('value-type="string"><text:p>rund 80<' in _d and 'value-type="string"><text:p>0795551234<' in _d,
      "Text oder Telefonnummer wurde zur Zahl")
check(_zahl == 3 and 'office:value="0"' not in _d and 'table:formula="of:=[.A1]*2"' in _d,
      f"die Formel behaelt ihr altes Ergebnis: {_d}")
_WB4 = {f"[AMOUNT_{i}]": f"{i}.5" for i in range(1, 12001)}
_gross = tabelle("".join(_zelle.format(p) for p in _WB4))
_t = time.perf_counter()
datei_zurueck(_gross, ".ods", _WB4)
_dauer = time.perf_counter() - _t
# Quadratisch waren es ueber 10 s; jetzt unter einer.
check(_dauer < 4, f"12000 Betraege dauern {_dauer:.1f} s")
fertig(_n, "Betrag wird Zahl, Text bleibt Text, Formel rechnet neu, 12000 Zellen schnell")

print("3. Der angegebene Zeichensatz: HTML, Mail und Kontakte")
_n = len(failures)
_wb = {"[EMAIL_1]": WERT, "[FULLNAME_1]": "Zoë Müller"}
_seite = ('<?xml version="1.0"?><!DOCTYPE html><html><head><meta charset="iso-8859-15"></head><body>'
          f"<!-- {WERT} --><p>Zoë Müller zahlt 5 €, {WERT}</p></body></html>")
_neu, _end = text_maskieren(_seite.encode("iso-8859-15"), ".html", _wb)
_d = _neu.decode("iso-8859-15")
check(_end == ".html" and "5 €" in _d and "Müller" not in _d and WERT not in _d, f"iso-8859-15: {_d}")
check(_d.startswith('<?xml version="1.0"?><!DOCTYPE html><html>') and "charset=\"iso-8859-15\"" in _d, f"Kopf: {_d[:90]}")
# Ž steht in iso-8859-15 woanders als in cp1252: ohne die Angabe der Seite bliebe der Name stehen.
_neu, _ = text_maskieren('<meta charset="iso-8859-15"><p>Žofie Šimek</p>'.encode("iso-8859-15"), ".html", {"[FULLNAME_1]": "Žofie Šimek"})
check(b"[FULLNAME_1]" in _neu, f"Name nur mit dem richtigen Zeichensatz lesbar: {_neu!r}")
# Der schwarze Block fehlt in cp1252; JSON muss trotzdem JSON bleiben.
_neu, _ = text_maskieren('{"n": "Zoë Müller", "p": "ü"}'.encode("cp1252"), ".json", _wb, tags=False)
check(json.loads(_neu.decode("cp1252"))["p"] == "ü" and b"M\xfcller" not in _neu and "█" in json.loads(_neu.decode("cp1252"))["n"],
      f"JSON in cp1252: {_neu!r}")
# `punycode` rechnet in Python quadratisch: 200 000 Zeichen brauchten je Stelle
# mehrere Sekunden, 8 MB ueber eine Stunde. Jede Stelle, an der eine Datei
# ihren Zeichensatz nennt, dazu einer, der einen unerwarteten Fehler wirft.
_pu = b"a" * 200000 + b"-" + b"b9" * 200000
for _wo, _end, _roh in (
        ("HTML", ".html", b"<meta charset=%s><p>\xfc Ida Zumsteg</p>" + _pu),
        ("Mailtext", ".eml", b"From: a@b.ch\nContent-Type: text/plain; charset=%s\n\nIda Zumsteg " + _pu),
        ("Betreff", ".eml", b"From: a@b.ch\nSubject: =?%s?q?" + _pu + b"?=\n\nIda Zumsteg"),
        ("Anhang", ".eml", b"From: a@b.ch\nContent-Disposition: attachment; filename*=%s''" + _pu + b"\nTo: Ida Zumsteg <i@b.ch>\n\nx"),
        ("vCard", ".vcf", b"BEGIN:VCARD\nFN:Ida Zumsteg\nNOTE;ENCODING=QUOTED-PRINTABLE;CHARSET=%s:" + _pu + b"\nEND:VCARD")):
    for _zs in (b"punycode", b"undefined", b"gibtsnicht"):
        _t = time.perf_counter()
        try:
            _text = lies_daten(_roh.replace(b"%s", _zs), "a" + _end)[0].text
        except SystemExit as _e:
            _text = str(_e)
        check("Ida Zumsteg" in _text, f"{_wo} mit {_zs!r}: {_text[:80]!r}")
        check(time.perf_counter() - _t < 1.5, f"{_wo} mit {_zs!r}: {time.perf_counter() - _t:.1f} s")
fertig(_n, "Zeichensatz bleibt, unbekannter schadet nicht, Kommentar maskiert")

print("4. Mail: eine weitergeleitete Nachricht in base64")
_n = len(failures)
_innen = "From: Rahel Zuber <rahel@example.ch>\nSubject: Lohn\n\nBitte an Rahel Zuber.\n"
for _kopf, _rumpf in ((_innen.split("\n\n")[0] + "\n\n", base64.b64encode(b"Bitte an Rahel Zuber.\n").decode()),
                      ("", base64.b64encode(_innen.encode()).decode())):
    _mail = ("From: a@example.ch\nSubject: WG\nMIME-Version: 1.0\nContent-Type: multipart/mixed; boundary=x\n\n"
             "--x\nContent-Type: text/plain\n\nSiehe unten\n--x\nContent-Type: message/rfc822\n"
             f"Content-Transfer-Encoding: base64\n\n{_kopf}{_rumpf}\n--x--\n")
    _text = lies_daten(_mail.encode(), "a.eml")[0].text
    check("Bitte an Rahel Zuber" in _text and "rahel@example.ch" in _text, f"innere Mail fehlt: {_text!r}")
fertig(_n, "Kopf und Text der inneren Mail werden gelesen")

print("5. Schwarze Hinterlegung: an der richtigen Stelle zwischen den Eigenschaften")
_n = len(failures)
_ganz = schwarz._a_schwarz(b'<a:rPr><a:ln><a:noFill/></a:ln><a:gradFill><a:gsLst/></a:gradFill><a:effectLst/>'
                           b'<a:highlight><a:srgbClr val="FFFF00"/></a:highlight><a:latin typeface="X"/></a:rPr>', "a:").decode()
_ort = [_ganz.index(x) for x in ("<a:ln>", "<a:solidFill>", "<a:effectLst/>", "<a:highlight>", "<a:latin")]
check(_ort == sorted(_ort) and "gradFill" not in _ganz and "FFFF00" not in _ganz and _ganz.count("<a:highlight>") == 1, _ganz)
check(schwarz._element_am_anfang("<a:ln><a:x/>", "a:", ("ln",)) == ("", "<a:ln><a:x/>"), "offenes Element angenommen")
fertig(_n, "Linie, Fuellung, Effekt, Hinterlegung, Schrift")

print("6. Der Dienst: Rueckfall bei Word, Absagen je Art, `ohne` als Text, Mailbox")
_n = len(failures)
from app import dienst_maskieren as dm
from app import serve

_client = serve.baue(serve.Zustand("ch")).test_client()
_HOST = {"Host": "localhost"}


def schicke(pfad: str, name: str, roh: bytes, **felder: str):
    return _client.post(pfad, data={"datei": (io.BytesIO(roh), name), **felder}, headers=_HOST,
                        content_type="multipart/form-data")


_docx = zipbau({"[Content_Types].xml": f'<Types xmlns="{OX}package/2006/content-types"/>',
                "_rels/.rels": f'<Relationships xmlns="{OX}package/2006/relationships"><Relationship Id="r1" '
                               f'Type="{OD}/officeDocument" Target="word/document.xml"/></Relationships>',
                "word/document.xml": f'<w:document xmlns:w="{W}"><w:body><w:p><w:r><w:t>Mail {WERT}</w:t></w:r></w:p>'
                                     "</w:body></w:document>"})


def wirft(*_a, **_k):
    raise ValueError(f"kaputt bei {WERT}")


def ausgetauscht(name: str, tun):
    alt = getattr(dm, name)
    setattr(dm, name, wirft)
    try:
        return tun()
    finally:
        setattr(dm, name, alt)


# Laesst sich Word nicht direkt maskieren, kommt wenigstens der Text, maskiert.
for _name in ("word_lesetext", "nur_koerper"):
    _r = ausgetauscht(_name, lambda: schicke("/api/anonymisieren", "a.docx", _docx, als="docx"))
    _j = _r.get_json()
    check(_r.status_code == 200 and WERT not in _j["maskiert"] and "[EMAIL_1]" in _j["maskiert"], f"{_name}: {_j}")
    check("word" not in _j and any(h.get("schluessel") == "word_direkt_nicht" for h in _j["hinweise"]), f"{_name}: kein Hinweis")
_wb_feld = json.dumps({"[EMAIL_1]": WERT})
for _name, _end, _soll in (("word_maskieren", ".docx", "docx_nicht_geschrieben"),
                           ("pdf_maskieren", ".pdf", "pdf_nicht_geschrieben"),
                           ("bild_maskieren", ".png", "bild_nicht_geschrieben"),
                           ("buero_maskieren", ".xlsx", "buero_nicht_geschrieben"),
                           ("text_maskieren", ".csv", "buero_nicht_geschrieben"),
                           ("datei_zurueck", ".docx", "rueckweg_nicht_geschrieben")):
    _pfad = "/api/dokument-zurueck" if _name == "datei_zurueck" else "/api/dokument"
    _r = ausgetauscht(_name, lambda p=_pfad, e=_end: schicke(p, "a" + e, b"x", woerterbuch=_wb_feld))
    check(_r.status_code == 400 and _r.get_json()["fehler_schluessel"] == _soll, f"{_name}: {_r.status_code} {_r.get_json()}")
    check(WERT not in _r.get_data(as_text=True), f"{_name}: die Absage nennt den Wert")
_r = schicke("/api/anonymisieren", "a.txt", f"Mail {WERT}".encode(), ohne="EMAIL, CITY")
check(WERT in _r.get_json()["maskiert"], f"`ohne` als Text: {_r.get_json()}")
_box = "".join(f"From x@example.ch Mon Jan  5 10:00:00 2026\nFrom: x@example.ch\nSubject: Nr {i}\n\nText {i}\n\n" for i in (1, 2, 3))
_j = schicke("/api/lesen", "a.mbox", _box.encode()).get_json()
check("Text 1" in _j["original"] and any(h.get("schluessel") == "mehrere_nachrichten" for h in _j["hinweise"]), f"Mailbox: {_j}")
fertig(_n, "Text statt Datei mit Hinweis, sechs Absagen ohne Wert, drei Nachrichten gemeldet")

print("7. MCP: eine falsche Gegenseite beendet die Bruecke nicht")
_n = len(failures)
from app.mcp_bruecke import Bruecke


class Falsch(http.server.BaseHTTPRequestHandler):
    antwort: tuple[int, bytes] = (200, b"")

    def do_POST(self) -> None:
        self.rfile.read(int(self.headers["Content-Length"]))
        self.send_response(self.antwort[0])
        self.end_headers()
        self.wfile.write(self.antwort[1])

    def log_message(self, *_a) -> None:
        pass


_dienst = http.server.HTTPServer(("127.0.0.1", 0), Falsch)
threading.Thread(target=_dienst.serve_forever, daemon=True).start()
_b = Bruecke(f"http://127.0.0.1:{_dienst.server_port}", "geheim")


def ruf(bruecke: Bruecke, params: object) -> dict:
    return bruecke.behandle({"id": 1, "method": "tools/call", "params": params})["result"]


_maske = {"name": "mask_text", "arguments": {"text": "x"}}
for _code, _inhalt, _soll in ((200, b"<html>Anmelden</html>", "antwortet nicht MASCHERA"), (200, b"[1]", "antwortet nicht MASCHERA"),
                              (200, b"{}", "Unerwartete Antwort"), (502, b"<html>", "antwortet mit 502"),
                              (400, b'{"error":{"message":"zu lang","code":"x"}}', "zu lang (x)")):
    Falsch.antwort = (_code, _inhalt)
    _e = ruf(_b, _maske)
    check(_e["isError"] and _soll in _e["content"][0]["text"], f"{_code} {_inhalt!r}: {_e}")
_dienst.shutdown()
_dienst.server_close()
check("nicht erreichbar" in ruf(_b, _maske)["content"][0]["text"], "Dienst weg")
for _args in ([1], None, "x", {"text": 5}, {"text": "x", "keep": "CITY"}):
    check(ruf(_b, {"name": "mask_text", "arguments": _args})["isError"], f"Argumente {_args!r} gehen durch")
check(_b.behandle({"id": 1, "method": "tools/call", "params": [1]})["error"]["code"] == -32602, "params als Liste")
check(_b.behandle({"id": 1, "method": "initialize", "params": [1]})["result"]["protocolVersion"], "initialize mit Liste")
check(_b.behandle({"id": 1, "method": "gibtsnicht"})["error"]["code"] == -32601, "unbekannte Methode")
fertig(_n, "fremde Antwort, fehlende Felder, falsche Argumente: immer eine Absage")

print("8. Eigene Regeln lassen sich nicht speichern (Platte voll, Ordner gesperrt)")
_n = len(failures)
from core import pfade, user_rules


def _voll(*_a, **_k):
    raise OSError(28, "No space left on device")


_alt = pfade.schreibe_privat
pfade.schreibe_privat = _voll
try:
    _r = _client.put("/api/regeln", json={"yaml": user_rules.BEISPIEL, "an": True}, headers=_HOST)
finally:
    pfade.schreibe_privat = _alt
check(_r.status_code == 400 and _r.get_json()["fehler_schluessel"] == "nicht_gespeichert", f"{_r.status_code} {_r.get_json()}")
fertig(_n, "eine Meldung mit Grund, kein Absturz")

print("9. Maskieren: Ueberlappung, Namensteile, dieselbe Angabe in zwei Schreibweisen")
_n = len(failures)
from core.masking import Span, propagate, resolve_overlaps

_sp = resolve_overlaps([Span("CITY", 5, 9), Span("FULLNAME", 0, 9), Span("AHVN13", 7, 12), Span("CITY", 12, 15)],
                       {"AHVN13": 1, "FULLNAME": 3, "CITY": 3})
check([(x.tag, x.start, x.end) for x in _sp] == [("AHVN13", 7, 12), ("CITY", 12, 15)], f"Pruefziffer vor Laenge: {_sp}")
_sp = resolve_overlaps([Span("CITY", 5, 9), Span("FULLNAME", 0, 9)], {"FULLNAME": 3, "CITY": 3})
check([x.tag for x in _sp] == ["FULLNAME"], f"die laengere Stelle gilt: {_sp}")
_t9 = "Mei Li Zumsteg bei Kern Bau. Zumsteg, Mei, Li und Kern."
_sp = propagate(_t9, [Span("FULLNAME", 0, 14), Span("ORG", 19, 27)], {"FULLNAME": "teile", "ORG": "wert"})
check([x.value(_t9) for x in _sp] == ["Mei Li Zumsteg", "Kern Bau", "Zumsteg", "Mei"],
      f"Teile: {[x.value(_t9) for x in _sp]}")
fertig(_n, "Pruefziffer schlaegt Laenge, Teile ab drei Zeichen, Firmen nur ganz")

print("10. Lange Kopfzeilen einer Mail: schnell, vollstaendig, entschluesselt (seit 3.5.0)")
_n = len(failures)
for _kopf in ("To: " + "," * 200_000, "From: " + "." * 200_000, "Subject: " + "=?utf-8?q?" * 40_000, "Content-Type: text/plain" + "a;" * 100_000,
              "Content-Transfer-Encoding: " + "<" * 200_000):
    _start = time.monotonic()
    _text = lies_daten((_kopf + "\n\nGruss aus Olten\n").encode(), "x.eml")[0].text
    check("Gruss aus Olten" in _text and time.monotonic() - _start < 3, f"{_kopf[:20]}…: {time.monotonic() - _start:.1f} s, {_text[-20:]!r}")
_viele = [f"=?utf-8?q?Zo=C3=AB_M=C3=BCller{_i}?= <z{_i}@example.ch>" for _i in range(60)]
_text = lies_daten(("To: " + ",\n ".join(_viele) + "\nSubject: " + "=?utf-8?q?Gr=C3=BCsse_?=\n " * 80 + "=?utf-8?b?w6QgT2x0ZW4=?=\n\nHallo\n").encode(), "x.eml")[0].text
check(all(f"Zoë Müller{_i} <z{_i}@example.ch>" in _text for _i in range(60)) and "Grüsse Grüsse ä Olten" in _text and "=?" not in _text,
      f"lange Empfaengerliste: {_text[:120]!r}")
fertig(_n, "fuenf praeparierte Kopfzeilen sofort, 60 Empfaenger und ein langer Betreff ganz gelesen")

print("11. Erkennungsmuster: lange Woerter und Zahlenreihen kosten keine Minuten (seit 3.5.0)")
from core.recognizers import load_recognizers, recognize

_n = len(failures)
for _baustein in ("A", "Ä", "0", "756.", "079 ", "CH", "CHE-", "Müller-", "a.", "Aa (", "A & ", "Kantonsspital"):
    _lang = (_baustein * 16_000)[:16_000]
    _start = time.monotonic()
    recognize(_lang, "ch")
    check(time.monotonic() - _start < 3, f"{_baustein!r} mal viele: {time.monotonic() - _start:.1f} s")
for _satz, _tag, _wert in (("Heimatort: Rüti bei Lyssach BE", "PLACE_OF_ORIGIN", "Rüti bei Lyssach BE"),
                           ("Heimatort: La Chaux-de-Fonds NE", "PLACE_OF_ORIGIN", "La Chaux-de-Fonds NE"),
                           ("Betrag 1'234'567.80 Franken", "AMOUNT", "1'234'567.80 Franken")):
    _treffer = [_satz[_s.start:_s.end] for _s in recognize(_satz, "ch") if _s.tag == _tag]
    check(_wert in _treffer, f"{_satz!r}: {_treffer}")
fertig(_n, f"{len(load_recognizers('ch'))} Muster an zwoelf langen Reihen, Orte und Betraege wie zuvor")

print()
if failures:
    print(f"{len(failures)} Pruefung(en) fehlgeschlagen.")
    raise SystemExit(1)
print("Randfaelle in Ordnung.")
