"""Ein gescanntes PDF ohne Textebene — der stille Nullbefund.

    python3 tests/test_scan_pdf.py

⚠️ **Der gefaehrlichste Befund ist ein leerer.** Ein Scan ohne Textebene
liefert null Zeichen. Ohne Auskunft sieht das aus wie «nichts gefunden, alles
in Ordnung» — dabei heisst es «nichts gelesen». Der Anwender laedt eine
Verfuegung hoch, sieht keine Fundstellen und schliesst daraus, das Dokument
enthalte keine Personendaten.

`dokumente.pdf_zu_text` formuliert die richtige Warnung, und sie muss bis
zur Oberflaeche durchkommen — nicht als «Der Text ist leer.», das die
Datei fuer kaputt statt unlesbar haelt. Diese Pruefung haelt den Weg vom
Leser bis zur Oberflaeche fest.

Braucht `pymupdf`. Fehlt es, meldet sie sich als uebersprungen — sie prueft
dann NICHTS.
"""
import io
import subprocess
import re
import sys
import tempfile
import zlib
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))
sys.path.insert(0, str(WURZEL / "tools"))

try:
    import pymupdf
except ImportError:
    print("UEBERSPRUNGEN: pymupdf nicht installiert.")
    raise SystemExit(0)

try:
    import flask  # noqa: F401
except ImportError:
    print("UEBERSPRUNGEN: Flask nicht installiert.")
    raise SystemExit(0)

from app.oberflaeche import baue_mit_oberflaeche
from dokumente import lies
from app.serve import Zustand

failures: list[str] = []
TMP = Path(tempfile.mkdtemp(prefix="maschera-scan-"))


def check(ok, msg):
    if not ok:
        failures.append(msg)
        print(f"   FEHL {msg}")


def scan_pdf(name: str, seiten: int = 1) -> Path:
    """Ein PDF mit Strichen statt Text — wie ein Scan ohne Texterkennung."""
    pfad = TMP / name
    d = pymupdf.open()
    for _ in range(seiten):
        s = d.new_page()
        s.draw_rect(pymupdf.Rect(60, 60, 400, 300), color=(0, 0, 0), width=1)
        s.draw_line(pymupdf.Point(80, 120), pymupdf.Point(380, 120))
    d.save(pfad)
    d.close()
    return pfad


def text_pdf(name: str, inhalt: str) -> Path:
    pfad = TMP / name
    d = pymupdf.open()
    s = d.new_page()
    s.insert_text(pymupdf.Point(72, 100), inhalt, fontsize=11)
    d.save(pfad)
    d.close()
    return pfad


print("1. Der Leser meldet den leeren Scan")
dok = lies(scan_pdf("scan.pdf"))[0]
check(dok.text.strip() == "", f"unerwarteter Text: {dok.text[:60]!r}")
check(any(h["schluessel"] == "pdf_ohne_text" for h in dok.hinweise),
      f"keine Warnung, nur: {dok.hinweise}")
check(any("Scan" in h["text"] or "OCR" in h["text"]
          for h in dok.hinweise),
      "die Warnung nennt den Grund nicht")
print("   OK   " + dok.hinweise[0]["text"][:58] + " …")

print("2. Ein PDF MIT Textebene wird normal gelesen")
# Gegenprobe: die Warnung darf nicht immer kommen.
dok2 = lies(text_pdf("mittext.pdf", "Frau Brulhart, 3011 Bern"))[0]
check("Brulhart" in dok2.text, f"Text nicht gelesen: {dok2.text!r}")
check(not any(h["schluessel"] == "pdf_ohne_text"
              for h in dok2.hinweise),
      f"warnt ohne Grund: {dok2.hinweise}")
print("   OK   gelesen, keine Warnung")

print("3. Der Endpunkt reicht die Warnung durch, statt sie zu ersetzen")
# ⚠️ Der eigentliche Befund: der Grund kommt an, nicht «Der Text ist
# leer.» — sonst ginge mit ihm die Aussage verloren, dass ein leerer Befund
# keine Entwarnung ist.
ORDNER = tempfile.TemporaryDirectory()
z = Zustand("ch", regeln_pfad=str(Path(ORDNER.name) / "regeln.yaml"))
c = baue_mit_oberflaeche(z).test_client()
with scan_pdf("scan2.pdf").open("rb") as f:
    r = c.post("/api/anonymisieren",
               data={"datei": (f, "scan2.pdf")},
               content_type="multipart/form-data")
check(r.status_code == 400, f"Status {r.status_code} statt 400")
d = r.get_json()
check("NICHT" in (d.get("fehler") or ""),
      f"die Meldung nennt den Grund nicht: {d.get('fehler')!r}")
check(d.get("fehler") != "Der Text ist leer.",
      "die Warnung des Lesers wurde durch die kurze Fassung ersetzt")
check(isinstance(d.get("hinweise"), list) and d["hinweise"],
      "keine Hinweise im Fehlerkoerper")
if not failures:
    print("   OK   " + (d.get("fehler") or "")[:58] + " …")

print("4. Ein lesbares PDF laeuft normal durch")
with text_pdf("mittext2.pdf", "AHV 756.1234.5678.97 am 14.03.2026").open("rb") as f:
    r = c.post("/api/anonymisieren",
               data={"datei": (f, "mittext2.pdf")},
               content_type="multipart/form-data")
check(r.status_code == 200, f"Status {r.status_code}: {r.get_json()}")
d = r.get_json()
check("756.1234.5678.97" not in d["maskiert"], "AHV-Nummer nicht maskiert")
tags = {s["tag"] for s in d["spans"]}
check("AHVN13" in tags, f"gefunden: {sorted(tags)}")
print(f"   OK   {len(d['spans'])} Fundstellen: {', '.join(sorted(tags))}")

print("5. Die Oberflaeche zeigt den Grund, nicht nur den Status")
from oberflaeche_quelle import js_dateien
js = "\n".join(c.get(f"/js/{p.name}").get_data(as_text=True)
               for p in js_dateien())
check("e.hinweise" in js,
      "die Oberflaeche liest die Hinweise aus dem Fehlerkoerper nicht")
check("hinweise = d.hinweise" in js.replace(" ", "").replace("\n", "")
      or "d.hinweise" in js,
      "die Oberflaeche kennt das Feld `hinweise` im Fehlerfall nicht")
print("   OK   Hinweise werden ausgewertet")

print("6. Brotli erreicht MuPDF nicht: die rohe Datei")
# ⚠️ Die Proben tragen kaputte Daten und keinen Angriff. Ein kaputter
# Brotli-Strom laesst MuPDF aber haengen, deshalb laeuft der ganze Weg in
# eigenen Prozessen: gibt die Wache nach, wird die Pruefung rot und bleibt
# nicht stehen.
from dokumente import (inhalt_brotli_verdacht, pdf_entschaerfen,
                       pdf_verdeckter_filter)

for _probe in (b"<</Filter/BrotliDecode>>", b"<</Filter/Br>>", b"<</F/Br>>",
               b"<</Filter/Brotli#44ecode>>", b"<</Filter/B#72>>",
               b"<</Filter[/Fl/Br]>>", b"<</X/F/Filter/Br>>",
               b"<</T(100%)/Filter %c\n/Br>>", b"5 0 obj /Br endobj"):
    _neu = pdf_entschaerfen(_probe)
    check(len(_neu) == len(_probe), f"Laenge geaendert: {_probe!r}")
    check(b"/~b" in _neu, f"nicht ueberschrieben: {_probe!r}")
for _probe in (b"<</Filter 5 0 R>>", b"<</Filter[5 0 R]>>",
               b"<</Filter[/Fl 5 0 R]>>", b"<</Filter %c\n 5 0 R>>",
               b"<</F 5 0 R>>"):
    check(pdf_verdeckter_filter(_probe), f"nicht erkannt: {_probe!r}")
# Gegenpruefung 27.11.2026: `/F` mit Verweis im Kopf eines Stroms ist immer
# verdaechtig, auch wenn der Koeder `5 0 obj` im Klartext steht. Und ein
# Objektstrom hinter `stream` mit blossem CR wurde nicht gelesen.
for _probe in (b"5 0 obj<<>>endobj\n6 0 obj<</F 5 0 R/Length 3>>\nstream\nabc\nendstream",
               b"5 0 obj<<>>endobj\n6 0 obj<</Length 3/F 5 0 R>>stream\rabc",
               b"5 0 obj<<>>endobj\n6 0 obj<</F 5 0 R/T(>> x)>>\nstream\nabc",
               b"7 0 obj<</Type/ObjStm/N 1/First 4/Length 3>>stream\rkaputt\nendstream\n"
               b"8 0 obj<</Filter/FlateDecode>>stream\n" + zlib.compress(b"x") + b"\nendstream"):
    check(pdf_verdeckter_filter(_probe), f"nicht erkannt: {_probe[:60]!r}")
# Zweite Gegenpruefung 27.11.2026 (Kandidat 84a993a, Schwerpunkt pdf): `%` in
# einem String vor einem Kommentar, `]` in einem String oder ein leeres Array
# im Filter-Array, ein Kommentar zwischen `>>` und `stream`, `%/Encrypt` als
# Kommentar, Praediktor in einem Objektstrom.
for _probe in (b"<</T(100%)/Filter %c\n 10 0 R>>",
               b"<</Filter[(]) 10 0 R]>>", b"<</Filter[[] 10 0 R]>>",
               b"10 0 obj <<>> endobj\n6 0 obj<</N 1/First 4/T(%)/F 10 0 R/Length 12>> %c\nstream\nabc",
               b"%/Encrypt\n7 0 obj<</Type/ObjStm/N 1/First 4/Filter/ASCIIHexDecode/Length 3>>\nstream\nabc\nendstream",
               b"7 0 obj<</Type/ObjStm/N 1/First 4/Filter/FlateDecode/DecodeParms<</Predictor 12/Columns 8>>/Length 8>>\nstream\n"
               + zlib.compress(b"\x02" * 8) + b"\nendstream"):
    check(pdf_verdeckter_filter(_probe), f"nicht erkannt: {_probe[:70]!r}")
print("   OK   jede gemessene Schreibweise")

print("7. Gewoehnliche PDF fallen nicht durch")
for _probe in (b"<</Font<</F1 5 0 R/F2 6 0 R>>>>", b"<</Type/Annot/F 4>>",
               b"<</Filter/FlateDecode>>", b"<</Filter[/A85/Fl]>>",
               b"<</Filter /FlateDecode /Length 7 0 R>>",
               b"<</F /Xy /Length 7 0 R>>",
               b"<</F 5 0 R>>\n5 0 obj\n<</F(a.pdf)>>\nendobj"):
    check(not pdf_verdeckter_filter(_probe), f"zu Unrecht: {_probe!r}")
# `/F` mit Verweis ausserhalb eines Stromkopfs bleibt erlaubt: ein Verweis auf
# eine Dateiangabe in einer Aktion ist gewoehnlich.
for _probe in (b"<</A<</S/Launch/F 5 0 R>>>>\n5 0 obj<</F(a.pdf)>>endobj",
               b"5 0 obj<</F(a.pdf)>>endobj\n6 0 obj<</DecodeParms<</F 5 0 R>>/Length 3>>\nstream\nabc"):
    check(not pdf_verdeckter_filter(_probe), f"zu Unrecht: {_probe!r}")
check(pdf_entschaerfen(b"/Brot /Bruch /Xy /Filter") == b"/Brot /Bruch /Xy /Filter",
      "aehnliche Namen werden ueberschrieben")
_rand = bytes(i * 37 % 251 for i in range(4096)) * 500
check(pdf_entschaerfen(_rand) == _rand, "Binaerdaten werden veraendert")
check(not pdf_verdeckter_filter(_rand), "Binaerdaten loesen die Wache aus")
check(not inhalt_brotli_verdacht(b"BI /W 1 /Xb0 1 ID x EI"),
      "ein Name, der mit /Xb beginnt, loest aus")
check(not inhalt_brotli_verdacht(b"<a>BI</a><b>x</Br><c>ID</c>"),
      "XML in einem Anhang loest aus")
check(not inhalt_brotli_verdacht(b"BT (a /Br) Tj ET BI /W 1 /F /Fl ID x EI"),
      "Text oder Flate loest aus")
for _probe in (b"q BI /W 1 /F /Br ID x EI Q", b"BI/F/BrotliDecode ID x EI",
               b"BI /(ID) /F /B#72 ID x EI", b"(a)BI /ID 1 /F /Br ID x EI",
               b"BI /F /Br ID x", b"BI /X (EI ) /F /Br ID x EI",
               b"BI /X 1 % EI\n /F /Br ID x EI", b"BI\n/F /~b ID x EI"):
    check(inhalt_brotli_verdacht(_probe), f"nicht erkannt: {_probe!r}")
print("   OK   Schriften, Anmerkungen, Flate, Anhaenge, Binaerdaten")

print("8. Der ganze Weg: echtes MuPDF, je Fall ein Prozess")
_KURZ = (
    "import sys; sys.path[:0] = ['.', 'tools']\n"
    "from pathlib import Path\n"
    "from core.hinweise import Abbruch\n"
    "from dokumente import pdf_zu_text\n"
    "try:\n    print('GELESEN', pdf_zu_text(Path(sys.argv[1]))[0][:40])\n"
    "except Abbruch as e:\n    print(e.schluessel)\n")


def _pdf(objekte):
    b = b"%PDF-1.7\n"
    orte = []
    for i, o in enumerate(objekte, 1):
        orte.append(len(b))
        b += b"%d 0 obj\n" % i + o + b"\nendobj\n"
    a = len(b)
    b += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objekte) + 1)
    for o in orte:
        b += b"%010d 00000 n \n" % o
    return b + (b"trailer\n<</Size %d/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF\n"
                % (len(objekte) + 1, a))


def _strom(d, c):
    return b"<<" + d + b"/Length %d>>\nstream\n" % len(c) + c + b"\nendstream"


_KAPUTT = b"\x1b\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff"
_KOPF = [b"<</Type/Catalog/Pages 2 0 R>>",
         b"<</Type/Pages/Kids[3 0 R]/Count 1>>",
         b"<</Type/Page/Parent 2 0 R/MediaBox[0 0 300 100]/Contents 4 0 R"
         b"/Resources<</Font<</F1 <</Type/Font/Subtype/Type1"
         b"/BaseFont/Helvetica>>>>>>>>"]
_TEXT = b"BT /F1 14 Tf 10 50 Td (Gesund) Tj ET"


def _inline(name):
    return _TEXT + b" q 9 0 0 9 0 0 cm BI /W 4 /H 4 /BPC 8 /CS /G /F /" + name \
        + b" ID " + _KAPUTT + b" EI Q"


def _mit_objektstrom():
    """Stream 4 -> /F 5 0 R -> [6 0 R] -> /Br, versteckt in Objektstrom 7."""
    kopf, wert = b"6 0 ", b"/Br"
    teile = _KOPF + [_strom(b"/F 5 0 R", _KAPUTT), b"[6 0 R]",
                     None,
                     _strom(b"/Type/ObjStm/N 1/First %d/Filter/FlateDecode"
                            % len(kopf), zlib.compress(kopf + wert))]
    b = b"%PDF-1.7\n"
    orte = {}
    for i, o in enumerate(teile, 1):
        if o is not None:
            orte[i] = len(b)
            b += b"%d 0 obj\n" % i + o + b"\nendobj\n"
    ab = len(b)
    orte[8] = ab
    zeilen = b"\0\0\0\0\0\0"
    for i in range(1, 9):
        if i == 6:
            zeilen += b"\2" + (7).to_bytes(4, "big") + b"\0"
        else:
            zeilen += b"\1" + orte[i].to_bytes(4, "big") + b"\0"
    b += b"8 0 obj\n" + _strom(b"/Type/XRef/Size 9/W[1 4 1]/Root 1 0 R",
                               zeilen) + b"\nendobj\n"
    return b + b"startxref\n%d\n%%%%EOF\n" % ab


def _katalog_hinter_verweis(schluessel, zusatz=b"", art=b"/Type/ObjStm"):
    """Katalog in Objektstrom 5, dessen Filter auf /Br in Objektstrom 8 zeigt."""
    kopf, wert = b"7 0 ", b"/Br"
    teile = {2: _KOPF[1], 3: _KOPF[2], 4: _strom(b"", _TEXT),
             5: _strom(art + b"/N 1/First 4" + schluessel, _KAPUTT),
             8: _strom(b"/Type/ObjStm/N 1/First %d/Filter/FlateDecode"
                       % len(kopf), zlib.compress(kopf + wert))}
    b = b"%PDF-1.7\n" + zusatz
    orte = {}
    for i, o in teile.items():
        orte[i] = len(b)
        b += b"%d 0 obj\n" % i + o + b"\nendobj\n"
    ab = len(b)
    orte[9] = ab
    zeilen = b"\0\0\0\0\0\0" + b"\2" + (5).to_bytes(4, "big") + b"\0"
    for i in (2, 3, 4, 5):
        zeilen += b"\1" + orte[i].to_bytes(4, "big") + b"\0"
    zeilen += b"\0\0\0\0\0\0" + b"\2" + (8).to_bytes(4, "big") + b"\0"
    zeilen += b"\1" + orte[8].to_bytes(4, "big") + b"\0"
    zeilen += b"\1" + orte[9].to_bytes(4, "big") + b"\0"
    b += b"9 0 obj\n" + _strom(b"/Type/XRef/Size 10/W[1 4 1]/Root 1 0 R",
                               zeilen) + b"\nendobj\n"
    return b + b"startxref\n%d\n%%%%EOF\n" % ab


def _katalog_im_brotli():
    """Der Dokumentkatalog in einem Objektstrom: `open()` braucht ihn sofort."""
    teile = {2: _KOPF[1], 3: _KOPF[2], 4: _strom(b"", _TEXT),
             5: _strom(b"/Type/ObjStm/N 1/First 4/Filter/Br", _KAPUTT)}
    b = b"%PDF-1.7\n"
    orte = {}
    for i, o in teile.items():
        orte[i] = len(b)
        b += b"%d 0 obj\n" % i + o + b"\nendobj\n"
    ab = len(b)
    orte[6] = ab
    zeilen = b"\0\0\0\0\0\0" + b"\2" + (5).to_bytes(4, "big") + b"\0"
    for i in range(2, 7):
        zeilen += b"\1" + orte[i].to_bytes(4, "big") + b"\0"
    b += b"6 0 obj\n" + _strom(b"/Type/XRef/Size 7/W[1 4 1]/Root 1 0 R",
                               zeilen) + b"\nendobj\n"
    return b + b"startxref\n%d\n%%%%EOF\n" % ab


def _zwei_stroeme(c1, c2):
    seite = _KOPF[2].replace(b"/Contents 4 0 R", b"/Contents[4 0 R 5 0 R]")
    return _pdf(_KOPF[:2] + [seite,
                             _strom(b"/Filter/FlateDecode", zlib.compress(c1)),
                             _strom(b"/Filter/FlateDecode", zlib.compress(c2))])


def _katalog_versteckt(kopf6, zusatz=b"", hex5=False, nach_kopf=b"\n"):
    """Die Angriffe der zweiten Gegenpruefung: Katalog in Objektstrom 6, sein
    Filter zeigt auf Objekt 10 (`/Br`) in Objektstrom 5, den die Wache nicht
    lesen kann (ASCIIHex statt Flate, oder Flate mit Praediktor)."""
    inhalt5 = b"10 0 /Br"
    if hex5:
        kopf5 = b"/Type/ObjStm/N 1/First 5/Filter/ASCIIHexDecode"
        daten5 = inhalt5.hex().encode() + b">"
    else:
        kopf5 = (b"/Type/ObjStm/N 1/First 5/Filter/FlateDecode"
                 b"/DecodeParms<</Predictor 12/Columns 8>>")
        roh = inhalt5 + b" " * (-len(inhalt5) % 8)
        zeilen, vorher = b"", bytes(8)
        for i in range(0, len(roh), 8):
            z = roh[i:i + 8]
            zeilen += b"\x02" + bytes((z[j] - vorher[j]) & 255 for j in range(8))
            vorher = z
        daten5 = zlib.compress(zeilen)
    teile = {2: _KOPF[1], 3: _KOPF[2], 4: _strom(b"", _TEXT),
             5: _strom(kopf5, daten5),
             6: b"<<" + kopf6 + b"/Length %d>>" % len(_KAPUTT) + nach_kopf
                + b"stream\n" + _KAPUTT + b"\nendstream"}
    b = b"%PDF-1.7\n" + zusatz
    orte = {}
    for i, o in teile.items():
        orte[i] = len(b)
        b += b"%d 0 obj\n" % i + o + b"\nendobj\n"
    b += b"10 0 obj <<>> endobj\n"
    ab = len(b)
    def eintrag(art, wert):
        return bytes([art]) + wert.to_bytes(4, "big") + b"\0"
    z = {0: eintrag(0, 0), 1: eintrag(2, 6), 7: eintrag(1, ab),
         8: eintrag(0, 0), 9: eintrag(0, 0), 10: eintrag(2, 5)}
    for i in (2, 3, 4, 5, 6):
        z[i] = eintrag(1, orte[i])
    b += b"7 0 obj\n" + _strom(b"/Type/XRef/Size 11/W[1 4 1]/Root 1 0 R",
                               b"".join(z[i] for i in range(11))) + b"\nendobj\n"
    return b + b"startxref\n%d\n%%%%EOF\n" % ab


def _praediktor_koeder():
    """Der Angriff aus der Gegenpruefung vom 27.11.2026.

    Objektstrom 6 traegt den Katalog und zeigt mit `/F 10 0 R` auf seinen
    Filter. Ein Koeder `10 0 obj` steht im Klartext, das echte Objekt 10
    (`/Br`) liegt in Objektstrom 5, gepackt mit PNG-Praediktor: ausgepackt,
    aber nicht entschluesselt, sieht die Wache darin weder Kopf noch Namen.
    Gab sie nach, dekodierte MuPDF Brotli schon in `open()`.
    """
    def oben(roh, spalten=8):
        roh += b" " * (-len(roh) % spalten)
        aus, vorher = b"", bytes(spalten)
        for i in range(0, len(roh), spalten):
            zeile = roh[i:i + spalten]
            aus += b"\x02" + bytes((zeile[j] - vorher[j]) & 255
                                   for j in range(spalten))
            vorher = zeile
        return aus
    kopf = b"10 0 "
    teile = {2: _KOPF[1], 3: _KOPF[2], 4: _strom(b"", _TEXT),
             5: _strom(b"/Type/ObjStm/N 1/First %d/Filter/FlateDecode"
                       b"/DecodeParms<</Predictor 12/Columns 8>>" % len(kopf),
                       zlib.compress(oben(kopf + b"/Br"))),
             6: _strom(b"/N 1/First 4/F 10 0 R", _KAPUTT)}
    b = b"%PDF-1.7\n"
    orte = {}
    for i, o in teile.items():
        orte[i] = len(b)
        b += b"%d 0 obj\n" % i + o + b"\nendobj\n"
    b += b"10 0 obj <<>> endobj\n"
    ab = len(b)
    def eintrag(art, wert):
        return bytes([art]) + wert.to_bytes(4, "big") + b"\0"
    z = {0: eintrag(0, 0), 1: eintrag(2, 6), 7: eintrag(1, ab),
         8: eintrag(0, 0), 9: eintrag(0, 0), 10: eintrag(2, 5)}
    for i in (2, 3, 4, 5, 6):
        z[i] = eintrag(1, orte[i])
    zeilen = b"".join(z[i] for i in range(11))
    b += b"7 0 obj\n" + _strom(b"/Type/XRef/Size 11/W[1 4 1]/Root 1 0 R",
                               zeilen) + b"\nendobj\n"
    return b + b"startxref\n%d\n%%%%EOF\n" % ab


_BILD = b"q 9 0 0 9 0 0 cm BI /W 1 /H 1 /BPC 8 /CS /G"
_FAELLE = {
    "katalog": _katalog_im_brotli(),
    "verweis_hex": _katalog_hinter_verweis(b"/Filt#65r 7 0 R"),
    "verweis_kurzhex": _katalog_hinter_verweis(b"/#46 7 0 R"),
    "verweis_null": _katalog_hinter_verweis(b"/Filter[null 7 0 R]"),
    "verweis_plus": _katalog_hinter_verweis(b"/Filter +7 0 R"),
    "verweis_koeder": _katalog_hinter_verweis(b"/F 7 0 R", b"%7 0 obj\n"),
    # Der Koeder steht im Klartext, nur das Lesen des Objektstroms faengt das.
    "verweis_string": _katalog_hinter_verweis(b"/F 7 0 R", b"(7 0 obj)\n", b""),
    "geteilt": _zwei_stroeme(_BILD, b"/F /Br ID " + _KAPUTT + b" EI Q"),
    "geteilt_nach_bi": _zwei_stroeme(b"q BI", b"/W 1 /H 1 /BPC 8 /CS /G "
                                     b"/F /BrotliDecode ID " + _KAPUTT + b" EI Q"),
    "geteilt_name": _zwei_stroeme(_BILD + b" /F /B",
                                  b"r ID " + _KAPUTT + b" EI Q"),
    "ei_im_string": _pdf(_KOPF + [_strom(
        b"/Filter/FlateDecode", zlib.compress(
            b"q BI /W 1 /H 1 /BPC 8 /CS /G /X (EI ) /F /Br ID " + _KAPUTT
            + b" EI Q"))]),
    "lang": _pdf(_KOPF + [_strom(b"/Filter/BrotliDecode", _KAPUTT)]),
    "kurz": _pdf(_KOPF + [_strom(b"/Filter/Br", _KAPUTT)]),
    "f": _pdf(_KOPF + [_strom(b"/F/Br", _KAPUTT)]),
    "hex": _pdf(_KOPF + [_strom(b"/Filter/B#72", _KAPUTT)]),
    "array": _pdf(_KOPF + [_strom(b"/Filter[/Br]", _KAPUTT)]),
    "schluessel": _pdf(_KOPF + [_strom(b"/X/F/Filter/Br", _KAPUTT)]),
    "kombiniert": _pdf(_KOPF + [_strom(b"/T(100%)/Filter %c\n/Br", _KAPUTT)]),
    "indirekt": _pdf(_KOPF + [_strom(b"/Filter 5 0 R", _KAPUTT), b"/Br"]),
    "f_weit": _pdf(_KOPF + [_strom(b"/F 5 0 R", _KAPUTT),
                            b" " * 600 + b"/Br"]),
    "objstrom": _mit_objektstrom(),
    "f_verdeckt": _pdf(_KOPF + [_strom(b"/F 9 0 R", _KAPUTT)]),
    "inline": _pdf(_KOPF + [_strom(b"/Filter/FlateDecode",
                                   zlib.compress(_inline(b"Br")))]),
    "inline_hex": _pdf(_KOPF + [_strom(b"/Filter/FlateDecode",
                                       zlib.compress(_inline(b"B#72")))]),
    "inline_bild": _pdf(_KOPF + [_strom(b"/Subtype/Image/Filter/FlateDecode",
                                        zlib.compress(_inline(b"Br")))]),
    "praediktor_koeder": _praediktor_koeder(),
    "string_prozent": _katalog_versteckt(b"/N 1/First 4/T(100%)/Filter %c\n 10 0 R"),
    "array_klammer": _katalog_versteckt(b"/N 1/First 4/Filter[(]) 10 0 R]"),
    "array_leer": _katalog_versteckt(b"/N 1/First 4/Filter[[] 10 0 R]"),
    "encrypt_kommentar": _katalog_versteckt(b"/N 1/First 4/Filter[(]) 10 0 R]",
                                            b"%/Encrypt\n", hex5=True),
    "kommentar_vor_stream": _katalog_versteckt(b"/N 1/First 4/T(%)/F 10 0 R",
                                               nach_kopf=b" %c\n"),
}
with tempfile.TemporaryDirectory() as _o:
    for _name, _b in _FAELLE.items():
        _p = Path(_o) / f"{_name}.pdf"
        _p.write_bytes(_b)
        try:
            _l = subprocess.run([sys.executable, "-c", _KURZ, str(_p)],
                                cwd=WURZEL, capture_output=True, text=True,
                                timeout=20)
            check("pdf_brotli" in _l.stdout,
                  f"{_name}: {(_l.stdout or _l.stderr)[-80:]!r}")
        except subprocess.TimeoutExpired:
            check(False, f"{_name} erreicht den Decoder: MuPDF haengt")
    _gesund = [_pdf(_KOPF + [_strom(b"", _TEXT)]),
               _pdf(_KOPF[:2] + [_KOPF[2], _strom(b"/Filter/FlateDecode",
                                                  zlib.compress(_TEXT))])]
    _echt = pymupdf.open()
    _echt.new_page().insert_text((72, 72), "Gesund")
    _echt.embfile_add("a.xml", b"<a>BI</a><b>x</Br><c>ID</c>")
    _gesund.append(_echt.tobytes(garbage=3, deflate=True))
    # Mehrere Inhaltsstroeme und eine Ressource, die mit /Xb beginnt.
    _gesund.append(_zwei_stroeme(_TEXT, b" q 9 0 0 9 0 0 cm BI /W 1 /H 1 /BPC 8 "
                                 b"/CS /G /Xb0 1 /Xb 1 ID x EI Q"))
    # Ein #-Paar in komprimierten Bytes darf gesunde Objektstroeme nicht stoeren.
    _hexdaten = _echt.tobytes(garbage=3, deflate=True, use_objstms=1)
    _gesund.append(_hexdaten)
    _gesund.append(_pdf(_KOPF + [_strom(b"/Xb 1/Xb0 2/Resources<</XObject"
                                        b"<</Xb 5 0 R>>>>", _TEXT)]))
    for _i, _b in enumerate(_gesund):
        _p = Path(_o) / f"gesund{_i}.pdf"
        _p.write_bytes(_b)
        _l = subprocess.run([sys.executable, "-c", _KURZ, str(_p)], cwd=WURZEL,
                            capture_output=True, text=True, timeout=20)
        check("GELESEN Gesund" in _l.stdout,
              f"gesundes PDF {_i}: {(_l.stdout or _l.stderr)[-80:]!r}")
_body = _FAELLE["kurz"]
r = c.post("/api/lesen", data={"datei": (io.BytesIO(_body), "b.pdf")},
           content_type="multipart/form-data")
check(r.status_code == 400, f"Status {r.status_code}")
check((r.get_json() or {}).get("fehler_schluessel") == "pdf_brotli",
      f"Antwort {r.get_json()}")
print(f"   OK   {len(_FAELLE)} Faelle abgewiesen, {len(_gesund)} gesunde gelesen")

print("9. Der PDF-Leser laeuft in einem eigenen Prozess (seit 2.5.1)")
import core.dokumente.leser as _d9  # dort steht, was die Pruefung austauscht
from core.hinweise import Abbruch as _A9
_alt9 = (_d9._leser_befehl, _d9.PDF_ZEITLIMIT)
try:
    # Ein Leser, der haengt: nach dem Zeitlimit eine Absage, kein Haenger.
    _d9._leser_befehl = lambda a, p: [sys.executable, "-c", "import time; time.sleep(30)"]
    _d9.PDF_ZEITLIMIT = 1
    try:
        _d9.pdf_zu_text(Path("egal.pdf"))
        check(False, "ein haengender Leser haelt den Dienst fest")
    except _A9 as e:
        check(e.schluessel == "leser_zeit", f"falscher Grund: {e.schluessel}")
    # Ein Leser, der abstuerzt: eine Absage mit Schluessel, kein Absturz hier.
    _d9._leser_befehl = lambda a, p: [sys.executable, "-c", "import os; os._exit(9)"]
    _d9.PDF_ZEITLIMIT = 20
    try:
        _d9.pdf_zu_text(Path("egal.pdf"))
        check(False, "ein abgestuerzter Leser liefert Text")
    except _A9 as e:
        check(e.schluessel == "leser_abgebrochen", f"falscher Grund: {e.schluessel}")
finally:
    _d9._leser_befehl, _d9.PDF_ZEITLIMIT = _alt9
# Ohne `-I`: das ignoriert PYTHONPATH, ueber den die AppImage ihre Bibliotheken
# einbindet; der Leser fand dort PyMuPDF nicht (gemessen 28.11.2026).
_bef9 = _d9._leser_befehl("pdf", Path("x.pdf"))
check("-I" not in _bef9 and "-E" not in _bef9,
      f"der Leser ignoriert PYTHONPATH: {_bef9}")
# Der echte Weg: ein anderer Prozess, und was er nicht liest, sagt er.
# Seit 3.0.0 liest die Texterkennung gescannte Seiten; gemeldet werden sie
# weiter, nur mit einem anderen Hinweis. Ohne Sprachdaten wie bisher.
from core.dokumente import ocr as _ocr9
_SCAN = "pdf_erkannt" if _ocr9.verfuegbar() else "pdf_bildseiten"
_d9b = pymupdf.open()
_d9b.new_page().insert_text((50, 50), "Text auf Seite eins")
_pix = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 20, 20))
_pix.clear_with(200)
_s2 = _d9b.new_page()
_s2.insert_image(_s2.rect, pixmap=_pix)
_d9b[0].add_text_annot((100, 100), "Notiz")
_d9b.embfile_add("beilage.txt", b"Anhang")
_d9b.set_metadata({"author": "Erfundene Autorin"})
with tempfile.TemporaryDirectory() as _o9:
    _p9 = Path(_o9) / "voll.pdf"
    _p9.write_bytes(_d9b.tobytes())
    _t9, _h9 = _d9.pdf_zu_text(_p9)
_k9 = {h["schluessel"] for h in _h9}
check("Text auf Seite eins" in _t9, f"Text fehlt: {_t9!r}")
for _s in (_SCAN, "pdf_notizen", "pdf_anhaenge", "pdf_metadaten"):
    check(_s in _k9, f"Hinweis {_s} fehlt: {sorted(_k9)}")
check("Erfundene Autorin" not in _t9, "Metadaten landen im Text")
print("   OK   Zeitlimit, Absturz, gescannte Seite, Notiz, Anhang, Metadaten")

print("10. Gegenpruefung 28.11.2026: verschachtelte Strings, lange Arrays, Koeder")
for _probe in (b"<</T((x)%)/Filter %c\n 10 0 R>>",
               b"<</Filter[" + b" " * 4100 + b"10 0 R]>>",
               b"99 0 obj <</Encrypt 1>> endobj\n7 0 obj<</Type/ObjStm/N 1/First 4/Filter/ASCIIHexDecode/Length 3>>\nstream\nabc\nendstream",
               b"7 0 obj<</DecodeParms<</Predictor 12/Columns 8>>/Type/ObjStm/N 1/First 4/Filter/FlateDecode/Length 8>>\nstream\n"
               + zlib.compress(b"\x02" * 8) + b"\nendstream"):
    check(pdf_verdeckter_filter(_probe), f"nicht erkannt: {_probe[:60]!r}")
# Gescannte Seite mit Seitenzahl, Mail-Link, Autor einer Markierung, XMP.
_d10 = pymupdf.open()
_s10 = _d10.new_page()
_pix10 = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 40, 40))
_pix10.clear_with(180)
_s10.insert_image(_s10.rect, pixmap=_pix10)
_s10.insert_text((20, 20), "Seite 1")
_s10.insert_link({"kind": pymupdf.LINK_URI, "from": pymupdf.Rect(0, 0, 50, 20), "uri": "mailto:x@beispiel.example"})
_d10.set_xml_metadata("<x:xmpmeta xmlns:x='adobe:ns:meta/'><dc:creator>Erfunden</dc:creator></x:xmpmeta>")
with tempfile.TemporaryDirectory() as _o10:
    _p10 = Path(_o10) / "teil.pdf"
    _p10.write_bytes(_d10.tobytes())
    _t10, _h10 = _d9.pdf_zu_text(_p10)
_k10 = {h["schluessel"] for h in _h10}
for _s in (_SCAN, "pdf_links", "pdf_metadaten"):
    check(_s in _k10, f"{_s} fehlt: {sorted(_k10)}")
print("   OK   vier Umgehungen erkannt; Scan mit Seitenzahl, Mail-Link, XMP gemeldet")

print("11. Letzte Gegenpruefung 28.11.2026: Kommentare um Strings, Hex-Namen, Koeder im Strom")
for _probe in (b"% (\n<</T(100%)/Filter %c\n 10 0 R>> % )",
               b"5 0 obj<</N 1/First 5/Filter/ASCIIHexDecode/Length 16>>\nstream\n" + b"10 0 /Br".hex().encode() + b">\nendstream",
               b"7 0 obj<</Type/ObjStm/N 1/First 4/Filter/FlateDecode/Decode#50arms<</Predictor 12/Columns 8>>/Length 8>>\nstream\n"
               + zlib.compress(b"\x02" * 8) + b"\nendstream",
               b"9 0 obj<</Length 30>>\nstream\ntrailer << /Encrypt 1 >>\nendstream\n7 0 obj<</Type/ObjStm/N 1/First 4/Filter/ASCIIHexDecode/Length 3>>\nstream\nabc\nendstream",
               b"% (\n<</T(100%)/Filter[% ]\n 10 0 R]>> % )"):
    check(pdf_verdeckter_filter(_probe), f"nicht erkannt: {_probe[:60]!r}")
# Scan mit Briefkopf ueber 50 Zeichen, Lesezeichen, tel:-Link
_d11 = pymupdf.open()
_s11 = _d11.new_page()
_pix11 = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 40, 40))
_pix11.clear_with(170)
_s11.insert_image(_s11.rect, pixmap=_pix11)
_s11.insert_text((20, 20), "Erfundene Firma AG, Musterweg 1, 3000 Bern, Tel. 031 000 00 00, info")
_s11.insert_link({"kind": pymupdf.LINK_URI, "from": pymupdf.Rect(0, 0, 50, 20), "uri": "tel:+41310000000"})
_d11.set_toc([[1, "Dossier Erfunden", 1]])
with tempfile.TemporaryDirectory() as _o11:
    _p11 = Path(_o11) / "kopf.pdf"
    _p11.write_bytes(_d11.tobytes())
    _t11, _h11 = _d9.pdf_zu_text(_p11)
_k11 = {h["schluessel"] for h in _h11}
for _s in (_SCAN, "pdf_links", "pdf_metadaten"):
    check(_s in _k11, f"{_s} fehlt: {sorted(_k11)}")
print("   OK   fuenf Umgehungen erkannt; Scan mit Briefkopf, tel:-Link, Lesezeichen gemeldet")

print("12. Der Balken kennt die Seiten (seit 3.0.0-test.19)")
# Rueckmeldung 13.12.2026: bei grossen PDF lief der Balken lange ohne
# Aussage. Lesen meldet jede Seite; ohne `lauf()` meldet niemand etwas.
from core import fortschritt as _fs
_d12 = pymupdf.open()
for _i in range(4):
    _d12.new_page().insert_text((72, 72), f"Seite {_i + 1} erfunden, Musterweg {_i}")
_g12: list[tuple[int, int, str]] = []
with tempfile.TemporaryDirectory() as _o12:
    _p12 = Path(_o12) / "vier.pdf"
    _p12.write_bytes(_d12.tobytes())
    _d9.pdf_zu_text(_p12)  # ohne lauf(): still
    _aus12: list[int] = []
    with _fs.lauf(lambda a, b, c: _g12.append((a, b, c)), lambda: _aus12.append(1), 2):
        _d9.pdf_zu_text(_p12)
        _d9.pdf_zu_text(_p12)
_werte12 = [a for a, _, _ in _g12]
check(len(_g12) == 10, f"nicht 2 x (1 + 4) Meldungen: {len(_g12)}")
check(_werte12 == sorted(_werte12) and _werte12[0] == 0 and _werte12[-1] == 999,
      f"nicht steigend von 0 bis 999: {_werte12}")
check(_werte12[4] == 500 and [(b, c) for _, b, c in _g12[:5]] == [
    (1000, f"seiten:lesen:{i}:4") for i in (1, 2, 3, 4, 4)],
      f"erster Durchgang endet nicht bei der Haelfte: {_g12[:5]}")
check(_aus12 == [1], "nach dem Lauf wird die Anzeige nicht zurueckgesetzt")
check(getattr(_fs._lokal, "lauf", None) is None and _fs.bruecke() is None,
      "nach dem Lauf meldet noch jemand")
# Und ueber die Endpunkte: Lesen ein Durchgang, Schwaerzen drei (lesen,
# Karte, Nachlese). Gemessen am Melder des Dienstes, nicht an einer Attrappe.
_m12: list[tuple[int, int, str]] = []
_echt12 = z.melde
z.melde = lambda k, a, b, c: (_m12.append((a, b, c)), _echt12(k, a, b, c))  # type: ignore[method-assign]
_roh12 = _d12.tobytes()
r = c.post("/api/lesen", data={"datei": (io.BytesIO(_roh12), "vier.pdf")},
           content_type="multipart/form-data")
check(r.status_code == 200 and [a for a, _, c3 in _m12 if c3.startswith("seiten:")][-1:] == [999],
      f"/api/lesen meldet die Seiten nicht: {r.status_code} {_m12[-3:]}")
check(not z.stand("")["aktiv"], "nach /api/lesen steht die Anzeige noch auf «laeuft»")
_m12.clear()
r = c.post("/api/dokument", data={"datei": (io.BytesIO(_roh12), "vier.pdf"),
                                   "woerterbuch": "{}", "tags": "1"},
           content_type="multipart/form-data")
_s12 = [a for a, _, c3 in _m12 if c3.startswith("seiten:")]
# Vier Seiten je Durchgang (lesen, Karte, Zeilen, schwaerzen), eine Nachlese
# ohne Scanseiten: kein Durchgang still, und jeder sagt, was er tut.
check(r.status_code == 200 and _s12 == sorted(_s12) and _s12[0] == 0 and _s12[-1] == 999,
      f"/api/dokument meldet nicht steigend bis zum Schluss: {r.status_code} {_s12}")
_was12 = list(dict.fromkeys(c3.split(":")[1] for _, _, c3 in _m12))
check(_was12 == ["lesen", "vorbereiten", "schwaerzen", "kontrolle"],
      f"/api/dokument nennt die Schritte nicht: {_was12}")
check({c3 for _, _, c3 in _m12 if "vorbereiten" in c3} == {
    f"seiten:vorbereiten:{i}:4" for i in (1, 2, 3, 4)}, "die Seiten fehlen in der Meldung")
_echt12("", 500, 1000, "seiten:schwaerzen:2:4")
check({k: z.stand("")[k] for k in ("phase", "was", "seite", "seiten")} == {
    "phase": "seiten", "was": "schwaerzen", "seite": 2, "seiten": 4}, f"Stand: {z.stand('')}")
z.stand_aus("")
check(not z.stand("")["aktiv"], "nach /api/dokument steht die Anzeige noch auf «laeuft»")
z.melde = _echt12  # type: ignore[method-assign]
print(f"   OK   {len(_g12)} Meldungen, 0 bis 999 in zwei Durchgaengen, danach still; "
      "Endpunkte melden Schritt und Seite")

print("13. Nach dem Schwaerzen bleibt der Rest der Zeile stehen (seit 3.0.0-test.48)")
# PyMuPDF ab 2.0 rueckte den Rest der Zeile um das erste entfernte Zeichen
# nach links, unter den Balken («█at Frau»). `pdf_zeichen.py` zerlegt die
# Zeichenketten vorher. Gemessen an drei Arten: Tj mit einfacher Schrift,
# Identity-H mit eingebetteter Schrift, TJ mit Abstaenden wie LibreOffice.
import glob as _glob13

from core.dokumente import pdf_maske as _pm13
from core.dokumente import pdf_zeichen as _pz13


def _probe13(art: str, roh: bytes) -> None:
    d = pymupdf.open(stream=roh, filetype="pdf")
    lt, _ = _pm13.straffen_mit_karte(_pm13._karte(d)[0])
    a = lt.index("14.03.2026")
    def lage(dok):
        return [round(c["bbox"][0], 1) for b in dok[0].get_text("rawdict")["blocks"]
                for z_ in b.get("lines", []) for sp in z_["spans"] for c in sp["chars"]
                if c["c"] == "F"]
    vor = lage(d)
    aus = pymupdf.open(stream=_pm13.schwaerzen(roh, [(a, a + 10, "[DATE_1]", "14.03.2026")]),
                       filetype="pdf")
    check("14.03.2026" not in aus[0].get_text(), f"{art}: Wert steht noch im Text")
    check(lage(aus) == vor, f"{art}: «Frau» rueckt von {vor} nach {lage(aus)}")


_d13 = pymupdf.open()
_d13.new_page().insert_text((72, 100), "am 14.03.2026 hat Frau Andrea", fontname="helv",
                            fontsize=11)
_probe13("Tj", _d13.tobytes())
_ttf13 = (_glob13.glob("/usr/share/fonts/**/DejaVuSans.ttf", recursive=True)
          + _glob13.glob("/usr/share/fonts/**/LiberationSans-Regular.ttf", recursive=True))
if _ttf13:
    _d13 = pymupdf.open()
    _s13 = _d13.new_page()
    _s13.insert_font(fontname="F0", fontfile=_ttf13[0])
    _s13.insert_text((72, 100), "am 14.03.2026 hat Frau Andrea", fontname="F0", fontsize=11)
    _probe13("Identity-H", _d13.tobytes())
else:
    print("   (keine TrueType-Schrift im System: Identity-H uebersprungen)")
_d13 = pymupdf.open()
_s13 = _d13.new_page()
_s13.insert_text((72, 100), "x", fontname="helv", fontsize=11)
_f13 = [f[4] for f in _s13.get_fonts(full=True)][0]
_d13.update_stream(_s13.get_contents()[0],
                   f"BT /{_f13} 11 Tf 72 692 Td [(am 14.)-20<30332e32>3(026 hat Frau)] TJ ET"
                   .encode())
_probe13("TJ", _d13.tobytes())
# Der Zerleger selbst: Bild im Strom, Rueckstriche, q/Q, Kommentar.
_aus13, _ = _pz13.zerlegen(
    b"q /A 9 Tf (a\\(b) Tj Q (cd) Tj % (ef) Tj\n/A 9 Tf BI /W 1 ID \x00(xy)Tj EI (gh) Tj",
    {"A": 1})
check(b"q /A 9 Tf [<61><28><62>]TJ Q (cd) Tj % (ef) Tj" in _aus13,
      f"Rueckstrich, q/Q oder Kommentar falsch: {_aus13!r}")
check(b"ID \x00(xy)Tj EI [<67><68>]TJ" in _aus13,
      f"Zerleger greift ins Bild oder laesst danach liegen: {_aus13!r}")
_aus13, _ = _pz13.zerlegen(b"/B 9 Tf <00410042> Tj", {"B": 2})
check(_aus13 == b"/B 9 Tf [<0041><0042>]TJ", f"zwei Byte je Zeichen: {_aus13!r}")
_aus13, _ = _pz13.zerlegen(b"/C 9 Tf <00410042> Tj", {"C": None})
check(_aus13 == b"/C 9 Tf <00410042> Tj", f"unbekannte Codierung zerlegt: {_aus13!r}")
print("   OK   Tj, Identity-H und TJ: «Frau» bleibt stehen; der Zerleger laesst Bild, "
      "Kommentar und Unbekanntes")

print("\n14. Der Leserbefehl nimmt nur feste Arten und keinen Pfad wie eine Option (seit 3.1.0)")
# CodeQL py/command-line-injection (C35): die Liste galt bisher nur im Kind.
from core.dokumente import leser as _l14
for _art14, _pfad14 in (("pdf; rm", "-"), ("python", "-"), ("pdf", "--help")):
    try:
        _l14._leser_befehl(_art14, _pfad14)
        check(False, f"Leserbefehl nimmt {_art14!r} {_pfad14!r}")
    except ValueError:
        pass
check(_l14._leser_befehl("pdf", "-")[-2:] == ["pdf", "-"], "stdin-Lauf geht nicht mehr")
print("   OK   fremde Art und Optionspfad abgewiesen, «-» geht")

print()
# Punkte 15, 16, 17 und 19 stehen seit 3.5.0 in `test_scan_lagen.py`, 27 und 28 in
# `test_scan_tabellen.py`; die Nummern der anderen bleiben, weil `specs/` sie nennt.
sys.path.insert(0, str(WURZEL / "tests"))
from core.dokumente import leser as _ls16
from core.dokumente import ocr as _ocr15
from core.dokumente import pdf_maske as _pm15
from scanblatt import blatt as _blatt15

print("18. Die Gliederung fuer Vorleseprogramme bleibt, ihre Texte nicht (seit 3.1.0)")
# Bis 3.0.0 fiel der Strukturbaum ganz weg: ein zugaengliches PDF war nach dem
# Schwaerzen fuer Blinde ein Haufen Zeilen ohne Ueberschriften und Tabellen.
_vor18 = len(failures)
_d18 = pymupdf.open()
_s18 = _d18.new_page()
_s18.insert_text((60, 60), "Bericht zu Hans Muster", fontsize=16)
_s18.insert_text((60, 90), "Er wohnt seit Mai hier.", fontsize=11)
_wurzel18, _doc18, _h18, _p18, _eltern18 = (_d18.get_new_xref() for _ in range(5))
_d18.update_object(_wurzel18, f"<</Type/StructTreeRoot/K {_doc18} 0 R/ParentTree {_eltern18} 0 R"
                   "/RoleMap<</Titel#20Muster/H1/Dossier#20Muster/Unbekannt>>/IDTree<</Names[(Hans Muster) null]>>>>")
_d18.update_object(_doc18, f"<</Type/StructElem/S/Document/P {_wurzel18} 0 R/K[{_h18} 0 R {_p18} 0 R]>>")
_d18.update_object(_h18, f"<</Type/StructElem/S/Titel#20Muster/P {_doc18} 0 R/Pg {_s18.xref} 0 R/K[0]"
                   "/T(Hans Muster)/Alt(Foto von Hans Muster)/ID(Hans Muster)/Lang(de-CH)"
                   "/A<</O/Layout/Placement/Block>>>>")
_d18.update_object(_p18, f"<</Type/StructElem/S/Dossier#20Muster/P {_doc18} 0 R/Pg {_s18.xref} 0 R/K[1]"
                   "/A<</O/Table/Summary(Tabelle von Hans Muster)>>>>")
_d18.update_object(_eltern18, f"<</Nums[0[{_h18} 0 R {_p18} 0 R]]>>")
_d18.xref_set_key(_d18.pdf_catalog(), "StructTreeRoot", f"{_wurzel18} 0 R")
_d18.xref_set_key(_d18.pdf_catalog(), "MarkInfo", "<</Marked true/UserProperties true>>")
_d18.xref_set_key(_s18.xref, "StructParents", "0")
_neu18 = _pm15.maskieren(_d18.tobytes(), {"[FULLNAME_1]": "Hans Muster"})
with pymupdf.open(stream=_neu18) as _e18:
    _alle18 = [_e18.xref_object(x, compressed=True) for x in range(1, _e18.xref_length())]
    _elemente18 = [o for o in _alle18 if "/StructElem" in o]
    _rollen18 = sorted(re.findall(r"/S/(\w+)", " ".join(_elemente18)))
    check(_rollen18 == ["Document", "H1", "NonStruct"], f"Gliederung falsch: {_rollen18}")
    check(not any("Muster" in o for o in _alle18), "ein Name steht noch im Strukturbaum")
    check(all(w not in " ".join(_elemente18) for w in ("/T(", "/Alt(", "/ID(", "Summary")),
          "Texte stehen noch im Strukturbaum")
    check("/Placement/Block" in " ".join(_elemente18) and "(de-CH)" in " ".join(_elemente18),
          "Lage oder Sprache fehlen")
    _katalog18 = _e18.xref_object(_e18.pdf_catalog(), compressed=True)
    check("/MarkInfo<</Marked true>>" in _katalog18 and "/StructParents 0" in
          _e18.xref_object(_e18[0].xref, compressed=True), f"Verbindung zur Seite fehlt: {_katalog18}")
if len(failures) == _vor18:
    print("   OK   Ueberschrift und Absatz bleiben, eigene Namen und Texte fallen weg")

print("20. Kein Name in versteckten Angaben eines PDF (seit 3.1.0)")
# Vier Orte ausserhalb des Texts (Gemini G1): Attribut als Name, Verweis auf
# Seiteninhalt mit Alternativtext, Sprache des Dokuments, Titel der Ebenen.
_vor20 = len(failures)


def _pdf20(ort: str) -> bytes:
    d = pymupdf.open()
    s = d.new_page()
    s.insert_text((60, 60), "Bericht zu Hans Muster", fontsize=11)
    k = d.pdf_catalog()
    if ort in ("A", "K", "K-Verweis"):
        wurzel, el, liste = (d.get_new_xref() for _ in range(3))
        mcr = f"[<</Type/MCR/Pg {s.xref} 0 R/MCID 0/Alt(Hans Muster)/Hans_Muster 1>> 1]"
        d.update_object(liste, mcr)
        d.update_object(wurzel, f"<</Type/StructTreeRoot/K {el} 0 R>>")
        d.update_object(el, f"<</Type/StructElem/S/P/P {wurzel} 0 R/Pg {s.xref} 0 R" + {
            "A": "/K 0/A<</O/Table/Summary/Hans_Muster>>",
            "K": f"/K {mcr}", "K-Verweis": f"/K {liste} 0 R"}[ort] + ">>")
        d.xref_set_key(k, "StructTreeRoot", f"{wurzel} 0 R")
    elif ort == "Lang":
        d.xref_set_key(k, "Lang", "(Hans Muster)")
    elif ort in ("K-Objekt", "ohne-P"):
        wurzel, el, mcr_ = (d.get_new_xref() for _ in range(3))
        d.update_object(mcr_, f"<</Type/MCR/Pg {s.xref} 0 R/MCID 0/Alt(Hans Muster)/Hans_Muster 1/Bern 1>>")
        d.update_object(wurzel, f"<</Type/StructTreeRoot/K {el} 0 R>>")
        d.update_object(el, "<</S/P" + (f"/P {wurzel} 0 R/K {mcr_} 0 R>>" if ort == "K-Objekt"
                                        else f"/T(Hans Muster)/Bern/Hans_Muster/K[{mcr_} 0 R]>>"))
        d.xref_set_key(k, "StructTreeRoot", f"{wurzel} 0 R")
    elif ort == "Eigen":
        o = d.add_ocg("Hans Muster")
        d.xref_set_key(o, "Intent", "/Bern")
        d.xref_set_key(o, "Eigen", "/Bern")
        d.xref_set_key(k, "OCProperties/Bern", "/Hans_Muster")
        d.xref_set_key(k, "OCProperties/D/Bern", "/Hans_Muster")
        d.xref_set_key(k, "OCProperties/D/OFF", f"[{o} 0 R]")
        d.xref_set_key(k, "OCProperties/D/ON", "null")
        d.xref_set_key(k, "PageMode", "/Bern")
        d.xref_set_key(k, "Hans_Muster", "1")
        d.xref_set_key(s.xref, "Hans_Muster", "1")
        d.xref_set_key(k, "ViewerPreferences", "<</Eigen/Bern/Hans_Muster true/HideToolbar true/Direction/L2R>>")
    elif ort == "Vorlieben":
        d.xref_set_key(k, "ViewerPreferences", "<</Notiz(Hans Muster)>>")
    else:
        o = d.add_ocg("Hans Muster")
        d.xref_set_key(o, "Usage", "<</CreatorInfo<</Creator(Hans Muster)>>>>")
        d.xref_set_key(k, "OCProperties/D/Name", "(Hans Muster)")
        d.xref_set_key(k, "OCProperties/D/Order", f"[(Hans Muster) {o} 0 R]")
        d.xref_set_key(k, "OCProperties/Configs", "[<</Name(Hans Muster)>>]")
    aus: bytes = d.tobytes()
    return aus


for _ort20 in ("A", "K", "K-Verweis", "K-Objekt", "ohne-P", "Lang", "Vorlieben", "Ebenen", "Eigen"):
    # Ausserhalb von `nachlese.melden()` bricht ein Rest ab.
    with pymupdf.open(stream=_pm15.maskieren(_pdf20(_ort20), {"[FULLNAME_1]": "Hans Muster"})) as _e20:
        _alle20 = " ".join(_e20.xref_object(x, compressed=True) for x in range(1, _e20.xref_length()))
        check("Muster" not in _alle20 and "Bern" not in _alle20, f"{_ort20}: Name noch in der Datei")
        if _ort20 == "Eigen":
            check("/HideToolbar true" in _alle20 and "/Direction/L2R" in _alle20.replace(" ", "")
                  and re.search(r"/OFF\s*\[\d+ 0 R\]", _alle20) is not None, "eine erlaubte Einstellung ging verloren")
        if _ort20.startswith("K"):
            check("/MCID 0" in _alle20 and "/MCR" in _alle20, f"{_ort20}: Verweis verloren")
        if _ort20 == "Ebenen":
            check(len(_e20.get_ocgs()) == 1 and re.search(r"/Order\s*\[\d+ 0 R\]", _alle20) is not None,
                  "die Ebene ist nicht mehr umschaltbar")
# Die Nachlese sieht auch Namen (`/Hans_Muster`), Schriftnamen nicht.
with pymupdf.open(stream=_pdf20("A")) as _e20:
    check(_pm15._werte_in_objekten(_e20, {"Hans Muster"}), "die Nachlese uebersieht einen PDF-Namen")
    check(not _pm15._werte_in_objekten(_e20, {"Helvetica"}), "ein Schriftname gilt als Rest")
    check(not _pm15._werte_in_objekten(_e20, {"Page", "Font", "Kids", "Span"}), "ein Name der Norm gilt als Rest")
# Auch ein kurzer Wert bleibt nicht still stehen (Gemini N3).
with pymupdf.open(stream=_pdf20("Eigen"), filetype="pdf") as _e20:
    check(_pm15._werte_in_objekten(_e20, {"Bern"}), "die Nachlese uebersieht einen kurzen PDF-Namen")
if len(failures) == _vor20:
    print("   OK   neun Orte leer, Verweise und Ebenen erhalten, Nachlese sieht Namen")

print("21. Ein Brotli-Name zufaellig in Bilddaten haelt nichts auf, als Filter schon (seit 3.1.0)")
# Anlass: ein Scan von 76 MB, dessen Bilddaten einmal «/Br» enthielten, wurde
# gelesen, aber nicht geschwaerzt.
from core.dokumente.pdf import pdf_oeffnen as _oeff21

_vor21 = len(failures)
_bild21 = bytes(range(32, 48)) + b"/Br\x0f" + bytes(range(48, 96)) + b"/B#72 " + bytes(26)
_roh21 = _pdf([_KOPF[0], _KOPF[1], _KOPF[2].replace(b"/Resources<<", b"/Resources<</XObject<</I 5 0 R>>"),
               _strom(b"", _TEXT + b" q 20 0 0 20 200 50 cm /I Do Q"),
               _strom(b"/Type/XObject/Subtype/Image/Width 10/Height 10/BitsPerComponent 8/ColorSpace/DeviceGray",
                      _bild21)])
# Jede Datei, die MuPDF bekommt. Das Original mit einem Brotli-Namen darin
# gehoert nie dazu, gleich wo der Name steht (Gemini N1, 23.12.2026).
_an_mupdf21: list[bytes] = []
_open21 = pymupdf.open


def _mit21(*a, **k):
    _an_mupdf21.append(bytes(k.get("stream") or b""))
    return _open21(*a, **k)


pymupdf.open = _mit21
_ziel21 = _KOPF[2].replace(b"/Resources<<", b"/Resources<</XObject<</I 5 0 R/J 6 0 R>>")
_bildkopf21 = b"/Type/XObject/Subtype/Image/Width 10/Height 10/BitsPerComponent 8/ColorSpace/DeviceGray"
_seite21 = _strom(b"", _TEXT + b" q 20 0 0 20 200 50 cm /I Do Q q 20 0 0 20 200 20 cm /J Do Q")
_einmal21 = _strom(_bildkopf21, _bild21)
_gepackt21 = b"\x78\x01\x01\x64\x00\x9b\xff" + _bild21 + zlib.adler32(_bild21).to_bytes(4, "big")
for _was21, _roh21 in {
        "einmal": _pdf([_KOPF[0], _KOPF[1], _ziel21, _seite21, _einmal21, _strom(_bildkopf21, bytes(100))]),
        "zweimal dasselbe Bild": _pdf([_KOPF[0], _KOPF[1], _ziel21, _seite21, _einmal21, _einmal21]),
        "gepackt": _pdf([_KOPF[0], _KOPF[1], _ziel21, _seite21,
                         _strom(_bildkopf21 + b"/Filter/FlateDecode/DecodeParms<</Predictor 1>>", _gepackt21),
                         _strom(_bildkopf21, bytes(100))])}.items():
    _d21, _b21, _ganz21 = _oeff21(_roh21)
    check(_ganz21 and _d21.xref_stream(5) == _bild21, f"{_was21}: die Bilddaten wurden veraendert")
    with _open21(stream=_b21, filetype="pdf") as _e21:
        check(_e21.xref_stream(5) == _bild21, f"{_was21}: die Bytes fuer weitere Leser weichen ab")
    _d21.close()
    check(_pm15.maskieren(_roh21, {"[X_1]": "Gesund"})[:5] == b"%PDF-", f"{_was21}: nicht geschwaerzt")
    check(_roh21 not in _an_mupdf21, f"{_was21}: das Original erreicht MuPDF")

# Ausserhalb von Stromdaten bleibt alles beim Alten: abgewiesen, oder nur die
# ueberschriebene Fassung geoeffnet, die nicht geschwaerzt wird.
_huelle21 = b"BT (x) Tj ET 9 0 obj <</Filter/Br/Length 3>>"


def _koeder21() -> bytes:
    """Geminis Umgehung: ein Xref-Strom unter der Nummer des Seiteninhalts,
    nur ueber `/Prev` erreichbar, `endstream` in einem Kommentar, und ein
    Koeder mit demselben Inhalt."""
    b, orte = bytearray(b"%PDF-1.5\n"), {}

    def objekt(n: int, inhalt: bytes) -> None:
        orte[n] = len(b)
        b.extend(b"%d 0 obj\n" % n + inhalt + b"\nendobj\n")
    for n, o in enumerate(_KOPF, 1):
        objekt(n, o)
    prev = len(b)
    b.extend(b"4 0 obj\n<</Type/XRef/Size 6/W[1 2 1]/Index[5 1]/Filter/Br%endstream\n/Length 12>>\nstream\n"
             + _KAPUTT + b"\nendstream\nendobj\n")
    objekt(4, _strom(b"", _TEXT))
    objekt(5, _strom(_bildkopf21, b"/~b%"))
    xref = len(b)
    b.extend(b"xref\n0 6\n0000000000 65535 f \n" + b"".join(b"%010d 00000 n \n" % orte[n] for n in range(1, 6))
             + b"trailer\n<</Size 6/Root 1 0 R/Prev %d>>\nstartxref\n%d\n%%%%EOF\n" % (prev, xref))
    return bytes(b)


_faelle21 = {
    "Filter im Bild": _pdf([*_KOPF, _strom(b"/Filter/Br", _KAPUTT)]),
    "Kurzform /F": _pdf([*_KOPF, _strom(b"/F/Br", _KAPUTT)]),
    "Name im Text eines Objekts": _pdf([*_KOPF, _strom(b"", _TEXT), b"<</Notiz/Br>>"]),
    # Ein Koeder in Stromdaten entschuldigt den Namen daneben nicht.
    "Koeder und Filter": _pdf([*_KOPF, _strom(b"/F/Br", _KAPUTT), _strom(b"", b"x /Br x")]),
    # Ein Strom, der ein ganzes Objekt mit Filter umschliesst.
    "Objekt im Strom": _pdf([*_KOPF, _strom(b"", _huelle21 + b"stream\nabc\nendstream")]),
    # Die Laenge endet genau zwischen Woerterbuch und `stream`.
    "Strom bis vor stream": _pdf([*_KOPF, b"<</Length %d>>\nstream\n" % len(_huelle21) + _huelle21
                                  + b"\nstream\nabc\nendstream"]),
}
for _name21, _probe21 in _faelle21.items():
    try:
        _d21, _b21, _ganz21 = _oeff21(_probe21)
        _d21.close()
        check(not _ganz21, f"{_name21}: gilt als unveraendert")
    except _A9 as _e21:
        check(_e21.schluessel == "pdf_brotli", f"{_name21}: {_e21.schluessel}")
    check(_probe21 not in _an_mupdf21, f"{_name21}: das Original erreicht MuPDF")
    try:
        _pm15.maskieren(_probe21, {"[X_1]": "Gesund"})
        check(False, f"{_name21}: geschwaerzt statt abgewiesen")
    except _A9 as _e21:
        check(_e21.schluessel == "pdf_brotli", f"{_name21}: {_e21.schluessel}")
# Der Koeder taeuscht die Suche nach Bilddaten; an MuPDF kommt trotzdem nur
# die entschaerfte Fassung.
_d21, _b21, _ = _oeff21(_koeder21())
check("Gesund" in _d21[0].get_text(), "der Koeder: Seite nicht gelesen")
_d21.close()
_pm15.maskieren(_koeder21(), {"[X_1]": "Gesund"})
check(_koeder21() not in _an_mupdf21 and not any(b"/Filter/Br" in x for x in _an_mupdf21),
      "der Koeder bringt einen Brotli-Filter zu MuPDF")
pymupdf.open = _open21
if len(failures) == _vor21:
    print("   OK   Bilder unveraendert, sechs Formen eines Filters abgewiesen, Koeder wirkungslos")

print("22. Woerter ueber zwei Zeilen werden im PDF wieder ganz, auch fuer Balken und Nachlese (seit 3.5.0)")
# Meldung 23.12.2026: in einem Zeitungsartikel in Spalten galten halbe Woerter
# als Namen, und ein getrennter Name haette halb stehen bleiben koennen.
_vor22 = len(failures)
for _s22, _soll22 in (("Zusam-\nmenhang", "Zusammenhang"), ("Werk-\nstatt", "Werkstatt"),
                      ("Bohnen\u00ad\nblust", "Bohnenblust"), ("Haus- \nbau", "Hausbau"),
                      ("Kinder-\nund Jugendheim", None), ("Meier-\nBohne", None),
                      ("info@my-\nfirma.example", None), ("www.ab-\ncd.example", None), ("E-\nmail", None)):
    _neu22, _k22 = _ocr15.trennungen(_s22)
    check(_neu22 == (_soll22 or _s22), f"{_s22!r} wird {_neu22!r}")
    check([_s22[i] for i in _k22] == list(_neu22), f"{_s22!r}: Stellen passen nicht")
_d22 = pymupdf.open()
_s22 = _d22.new_page()
for _i22, _z22 in enumerate(("Das Buch schrieb Frau Bohnen-", "blust aus Olten, Kinder-", "und Jugendbuch.")):
    _s22.insert_text((70, 100 + 16 * _i22), _z22, fontsize=11)
_roh22 = _d22.tobytes()
_t22 = _ls16.pdf_zu_text(_roh22)[0]
check("Bohnenblust" in _t22 and "Kinder-\nund" in _t22, f"gelesen: {_t22!r}")
_neu22 = _ls16.pdf_maskieren(_roh22, {"[FULLNAME_1]": "Bohnenblust"})
with pymupdf.open(stream=_neu22) as _q22:
    _rest22 = _q22[0].get_text()
check("Bohnen" not in _rest22 and "blust" not in _rest22 and "Olten" in _rest22,
      f"nach dem Schwaerzen: {_rest22!r}")
# Die Nachlese findet einen getrennten Wert, den das Schwaerzen stehen liess.
from core.dokumente import nachlese as _nl22
with _nl22.melden() as _rest22b:
    _pm15._nachlese(_roh22, {"Bohnenblust"}, set(), set())
check(any(r["werte"].get("ort") == "text" for r in _rest22b), f"Nachlese meldet {_rest22b}")
# Kein Fehlalarm: «Bohnen» steht im Text nur als Haelfte von «Bohnenblust».
with _nl22.melden() as _rest22c:
    _pm15._nachlese(_roh22, {"Bohnen"}, set(), set())
check(not _rest22c, f"Fehlalarm an der Trennstelle: {_rest22c}")
if len(failures) == _vor22:
    print("   OK   zusammengefuegt, ganz geschwaerzt, Doppelnamen und Adressen unveraendert")

print("23. Die Schlusskontrolle liest jedes Bild einmal, auch schmale Streifen (seit 3.5.0)")
# Meldung 23.12.2026: 57 Sekunden fuer zwei Seiten; eine Zierlinie von 9
# Bildpunkten Hoehe wurde achtmal gelesen, jede in vier Lagen. Weglassen waere
# falsch: schon ab 6 Bildpunkten liest die Texterkennung in Streifen Namen.
from core.dokumente import aufrecht as _auf23
_vor23 = len(failures)


def _streifen23(text: str, dreh: int = 0) -> bytes:
    with pymupdf.open() as d:
        s = d.new_page(width=420, height=12)
        s.insert_text((6, 10), text, fontsize=11, fontname="hebo")
        with pymupdf.open() as e:
            z = e.new_page(width=12 if dreh else 420, height=420 if dreh else 12)
            z.show_pdf_page(z.rect, d, 0, rotate=dreh)
            return z.get_pixmap().tobytes("png")


_st23 = _streifen23("Frau Zumsteg wohnt in Olten")
for _w23 in (0, 90):
    check("Zumsteg" in _ocr15.bildkarte(_streifen23("Frau Zumsteg wohnt in Olten", _w23), "png").text,
          f"Streifen in Lage {_w23}: der Name wird nicht gelesen")
check(_auf23.moegliche([0.0, 180.0, 90.0, 270.0], pymupdf.Rect(0, 0, 500, 5)) == [0.0, 180.0]
      and _auf23.moegliche([0.0, 180.0, 90.0, 270.0], pymupdf.Rect(0, 0, 5, 500)) == [90.0, 270.0]
      and len(_auf23.moegliche([0.0, 180.0, 90.0, 270.0], pymupdf.Rect(0, 0, 50, 9))) == 4,
      "falsche Lagen fuer einen Streifen")
_d23 = pymupdf.open()
for _n23 in range(3):
    _s23 = _d23.new_page()
    _s23.insert_text((70, 100), f"Seite {_n23 + 1}", fontsize=11)
    for _y23 in (200, 400):
        _s23.insert_image((70, _y23, 490, _y23 + 12), stream=_st23)
_roh23 = _d23.tobytes(garbage=4)
_gelesen23: list[bytes] = []
_echt23 = _ocr15.bildkarte
_ocr15.bildkarte = lambda daten, art: (_gelesen23.append(daten), _echt23(daten, art))[1]
try:
    with _nl22.melden() as _rest23:
        _pm15._nachlese(_roh23, {"Zumsteg"}, set(), {0, 1, 2})
finally:
    _ocr15.bildkarte = _echt23
check(len(_gelesen23) == 1, f"dasselbe Bild {len(_gelesen23)} mal gelesen")
check(any(r["werte"].get("ort") == "text" for r in _rest23), f"der Name im Streifen bleibt unbemerkt: {_rest23}")
# Keine Lage zweimal, wenn der Ausschnitt schon das ganze Bild ist.
_lagen23: list[float] = []
_echtlesen23 = _ocr15._erkennen


def _zaehlt23(seite: object, winkel: float, sprachen: str = "", clip: object = None) -> object:
    if not sprachen:
        _lagen23.append(round(winkel))
    return _echtlesen23(seite, winkel, sprachen, clip)


_ocr15._erkennen = _zaehlt23
try:
    _ocr15.bildkarte(_streifen23("|||  ///  |||  ///  ||| ///"), "png")
finally:
    _ocr15._erkennen = _echtlesen23
check(len(_lagen23) == len(set(_lagen23)) and set(_lagen23) <= {0, 180}, f"gelesene Lagen: {_lagen23}")
# Ein Scan liest sein Seitenbild selbst, das Bild daneben die Kontrolle.
with pymupdf.open(stream=_blatt15("de", 0, "", 0)) as _q23:
    _q23[0].insert_image((70, 20, 490, 32), stream=_st23)
    _roh23 = _q23.tobytes()
with _nl22.melden() as _rest23:
    _pm15._nachlese(_roh23, {"Zumsteg wohnt"}, {0}, set())
check(any(r["werte"].get("ort") == "text" for r in _rest23), "Streifen auf einer Scanseite: nicht gelesen")
if len(failures) == _vor23:
    print("   OK   einmal je Bild, kein Streifen ausgelassen, keine Lage doppelt")

print("24. Platzhalter bleiben in ihrem Balken und liegen nicht aufeinander (seit 3.5.0)")
# Meldung 23.12.2026 (Plakat): «[JOBTITLE_1]» lief aus dem Balken von «DO».
_vor24 = len(failures)
with pymupdf.open() as _d24:
    _s24 = _d24.new_page()
    for _i24, _t24 in enumerate(("DO", "9", "Zumsteg", "Marktgasse 14")):
        _s24.insert_text((70, 100 + 40 * _i24), _t24, fontsize=11)
    _roh24 = _d24.tobytes()
_neu24 = _pm15.maskieren(_roh24, {"[FULLNAME_12]": "DO", "[BUILDINGNUM_1]": "9",
                                  "[FULLNAME_1]": "Zumsteg", "[STREET_1]": "Marktgasse 14"})
with pymupdf.open(stream=_roh24) as _a24, pymupdf.open(stream=_neu24) as _b24:
    _alt24 = [w[:4] for w in _a24[0].get_text("words")]
    _tag24 = [w for w in _b24[0].get_text("words") if w[4].startswith("[")]
    check(len(_tag24) == 4, f"Platzhalter: {[w[4] for w in _tag24]}")
    for _w24 in _tag24:
        _r24 = pymupdf.Rect(min(_alt24, key=lambda r: abs(r[1] - _w24[1])))
        if _w24[4] != "[STREET_1]":
            check(_w24[0] >= _r24.x0 - 1 and _w24[2] <= _r24.x1 + 1, f"{_w24[4]} laeuft aus dem Balken")
_l24: list = []
check(not _pm15._verdeckt([pymupdf.Rect(0, 0, 50, 10)], _l24)
      and _pm15._verdeckt([pymupdf.Rect(5, 2, 45, 12)], _l24)
      and not _pm15._verdeckt([pymupdf.Rect(48, 0, 90, 10)], _l24),
      "aufeinander liegende Balken falsch beurteilt")
if len(failures) == _vor24:
    print("   OK   auch «DO» und «9» fassen ihren Platzhalter")

print("25. PDF mit Passwort sagt es, und Platzhalter stehen in der Folge des Textes (seit 3.5.0)")
_vor25 = len(failures)
from core.dokumente import pdf_zu_text
with pymupdf.open() as _d25:
    _d25.new_page().insert_text((70, 100), "Ida Zumsteg", fontsize=11)
    _roh25 = _d25.tobytes()
    _zu25 = _d25.tobytes(encryption=pymupdf.PDF_ENCRYPT_AES_256, owner_pw="a", user_pw="b")
    _frei25 = _d25.tobytes(encryption=pymupdf.PDF_ENCRYPT_AES_256, owner_pw="a", user_pw="")
try:
    pdf_zu_text(_zu25)
    check(False, "PDF mit Passwort wurde gelesen")
except BaseException as _e25:  # noqa: BLE001
    check(getattr(_e25, "schluessel", "") == "pdf_passwort", f"Passwort: {_e25!r}")
check("Zumsteg" in pdf_zu_text(_frei25)[0], "nur gegen Aendern gesperrtes PDF: nicht gelesen")
with pymupdf.open(stream=_pm15.maskieren(
        _roh25, {"[GIVENNAME_1]": "Ida", "[FULLNAME_1]": "Zumsteg"})) as _n25:
    _t25 = _n25[0].get_text()
check(0 <= _t25.find("[GIVENNAME_1]") < _t25.find("[FULLNAME_1]"), f"Folge: {_t25!r}")
if len(failures) == _vor25:
    print("   OK   Passwort benannt, Vorname vor Nachname")

print("26. Hinter einem Link bleibt nichts, auch wenn die Gliederung ihn nennt (seit 3.5.0)")
# Word nennt jeden Link in der Gliederung (`OBJR`). Der Verweis hielt den
# entfernten Link in der Datei, samt Adresse (gefunden 24.12.2026).
_vor26 = len(failures)
from core.dokumente import nachlese as _nl26
with pymupdf.open() as _d26:
    _s26 = _d26.new_page()
    _s26.insert_text((70, 100), "Mail an Ida Zumsteg", fontsize=11)
    for _y26, _ziel26 in ((90, "mailto:ida.zumsteg@muster.ch"), (120, "https://example.ch/Unbekannt-Meier")):
        _s26.insert_link({"kind": pymupdf.LINK_URI, "from": pymupdf.Rect(70, _y26, 200, _y26 + 14), "uri": _ziel26})
    _links26 = [x[0] for x in _s26.annot_xrefs()]
    _w26, _e26a, _e26b, _k26 = (_d26.get_new_xref() for _ in range(4))
    _pg26 = f"/Pg {_s26.xref} 0 R"
    _d26.update_object(_k26, f"<</Type/OBJR/Obj {_links26[1]} 0 R{_pg26}>>")
    _d26.update_object(_e26a, f"<</Type/StructElem/S/Link/P {_w26} 0 R/K [0 <</Type/OBJR/Obj {_links26[0]} 0 R{_pg26}>>]>>")
    _d26.update_object(_e26b, f"<</Type/StructElem/S/Link/P {_w26} 0 R/K {_k26} 0 R>>")
    _d26.update_object(_w26, f"<</Type/StructTreeRoot/K [{_e26a} 0 R {_e26b} 0 R]>>")
    _d26.xref_set_key(_d26.pdf_catalog(), "StructTreeRoot", f"{_w26} 0 R")
    _roh26 = _d26.tobytes()
with _nl26.melden() as _rest26:
    _aus26 = _pm15.maskieren(_roh26, {"[EMAIL_1]": "ida.zumsteg@muster.ch", "[FULLNAME_1]": "Zumsteg"})
with pymupdf.open(stream=_aus26) as _n26:
    _alles26 = "\n".join(_n26.xref_object(x) for x in range(1, _n26.xref_length()))
check(not _rest26, f"Rest gemeldet: {_rest26}")
check("muster.ch" not in _alles26 and "Unbekannt" not in _alles26 and "/Annot" not in _alles26, "ein Link steht noch in der Datei")
check(_alles26.replace(" ", "").count("/S/Link") == 2, "die Gliederung ging verloren")
if len(failures) == _vor26:
    print("   OK   zwei Links, direkt und ueber ein eigenes Objekt genannt")

print("29. Formulare mit einem Kaestchen je Buchstabe (seit 3.5.0)")
# Weit auseinander stehende Buchstaben las die Texterkennung als einzelne
# Woerter und verlas sie: «T 56: 9 2 1 7» statt der AHV-Nummer, ohne Meldung.
_vor29 = len(failures)
if _ocr9.verfuegbar():
    import numpy as np

    from core.dokumente import kaestchen as _kast29
    _FELDER29 = (("Name", "Brodbeck"), ("Ort", "Bellinzona"), ("Geburtsdatum", "23.07.1990"),
                 ("Telefon", "031 555 09 08"), ("AHV-Nummer", "756.3047.5009.62"))

    def _lesen29(d: pymupdf.Document, grad: float = 0.0) -> tuple[str, list]:
        s = pymupdf.open().new_page()
        s.insert_image(s.rect, stream=d[0].get_pixmap(
            matrix=pymupdf.Matrix(200 / 72, 200 / 72).prerotate(grad)).tobytes("png"))
        return _ocr9.zeichenkarte(s, _ocr9.textseite(s))

    for _art29, _luft29, _hoch29 in (("aneinander", 0, 22), ("einzeln", 3, 20), ("klein", 0, 14)):
        _d29 = pymupdf.open()
        _s29 = _d29.new_page()
        _s29.insert_text((60, 60), "Anmeldung zur Mitgliedschaft", fontsize=15)
        _ort29 = {}
        for _i29, (_k29, _w29) in enumerate(_FELDER29):
            _y29 = 110 + _i29 * 40
            _s29.insert_text((60, _y29), _k29, fontsize=10)
            for _j29, _c29 in enumerate(_w29):
                _x29 = 160 + _j29 * (17 + _luft29)
                _s29.draw_rect((_x29, _y29 - 0.7 * _hoch29, _x29 + 17, _y29 + 0.3 * _hoch29), width=0.6)
                _s29.insert_text((_x29 + 5, _y29), _c29, fontsize=min(12, 0.6 * _hoch29))
            _ort29[_w29] = (160, _x29 + 17, _y29)
        _text29, _lage29 = _lesen29(_d29)
        for _w29, (_a29, _b29, _y29) in _ort29.items():
            _p29 = _text29.find(_w29)
            if _p29 < 0:
                check(False, f"Kaestchen {_art29}: {_w29!r} nicht gelesen: {_text29!r}")
                continue
            _r29 = [_lage29[_n][1] for _n in range(_p29, _p29 + len(_w29)) if _lage29[_n]]
            # Der Balken muss jedes Kaestchen decken, nicht die zusammengerueckte Schrift.
            check(abs(_r29[0][0] - _a29) < 5 and abs(_r29[-1][2] - _b29) < 5
                  and all(r[1] < _y29 - 2 < r[3] for r in _r29),
                  f"Kaestchen {_art29}: {_w29!r} liegt falsch: {_r29[0]} {_r29[-1]}")
        check("IL" not in _text29, f"Kaestchen {_art29}: Raender als Schrift gelesen: {_text29!r}")
    # Ein Kalender hat mehrere Ziffern je Feld: der bleibt, wie er ist.
    _striche29 = [(100 + 90 * _i, 200, 290) for _i in range(8)]
    _r29b = _kast29.reihen(_striche29)
    check(len(_r29b) == 1 and len(_r29b[0].kaesten) == 7, f"Reihe nicht erkannt: {_r29b}")
    _bild29 = np.full((400, 900), 250, np.uint8)
    for _i in range(7):
        for _z in (25, 50):
            _bild29[225:265, 100 + 90 * _i + _z:100 + 90 * _i + _z + 14] = 0
    _neu29, _um29 = _kast29.zusammengerueckt(_bild29, np.full((400, 900), 250.0), _r29b)
    check(not _um29 and (_neu29 == _bild29).all(), "zweistellige Zahlen im Kalender zusammengerueckt")
    check(not _kast29.reihen([(100 + 90 * _i, 200, 290) for _i in range(4)]), "drei Kaestchen sind noch keine Reihe")
if len(failures) == _vor29:
    print("   OK   aneinander, einzeln und klein: gelesen und an der richtigen Stelle, Kalender bleibt")

print("30. Auf einer Textseite liest die Texterkennung nur, wo etwas steht (seit 3.5.0)")
# Meldung 25.12.2026: ein Zeitungsartikel von zwei Seiten mit Portraet und Skizze brauchte 9 Sekunden zum
# Einlesen und 22 fuer die Datei. PyMuPDF las die ganze Seite, die Kontrolle noch zweimal.
_vor30 = len(failures)
if _ocr9.verfuegbar():
    import numpy as np
    _gelesen30: list[tuple[int, int]] = []
    _echt30 = _ocr15._als_pdf

    def _merkt30(pix: pymupdf.Pixmap) -> bytes:
        _gelesen30.append((pix.width, pix.height))
        return _echt30(pix)

    def _bild30(zeilen: tuple[str, ...], pfade: bool = False) -> pymupdf.Document:
        with pymupdf.open() as d:
            s = d.new_page(width=220, height=20 + 20 * len(zeilen))
            for i, z in enumerate(zeilen):
                s.insert_text((10, 24 + 20 * i), z, fontsize=12)
            if pfade:
                return pymupdf.open("pdf", pymupdf.open(
                    stream=s.get_svg_image(text_as_path=True).encode(), filetype="svg").convert_to_pdf())
            return pymupdf.open("pdf", d.tobytes())

    with pymupdf.open() as _d30:
        _s30 = _d30.new_page()
        for _i30 in range(10):
            _s30.insert_text((50, 60 + 14 * _i30), "Sehr geehrte Damen und Herren, das ist Text.", fontsize=10)
        for _x30, _z30 in ((50, ("Renate Zumsteg", "Thun")), (300, ("Marco Aebischer", "Chur"))):
            _s30.insert_image((_x30, 250, _x30 + 220, 310), pixmap=_bild30(_z30)[0].get_pixmap(dpi=200))
        # Gezeichnete Schrift, eine Zierlinie und viele schwarze Balken.
        _s30.show_pdf_page(pymupdf.Rect(50, 350, 270, 410), _bild30(("Beat Oberholzer", "Aarau"), True))
        _s30.draw_line((50, 40), (550, 40), width=3)
        for _i30 in range(24):
            _s30.draw_rect((50 + 120 * (_i30 % 4), 450 + 40 * (_i30 // 4), 110 + 120 * (_i30 % 4),
                            462 + 40 * (_i30 // 4)), fill=(0, 0, 0))
        _roh30 = _d30.tobytes()
    _ocr15._als_pdf = _merkt30
    try:
        with pymupdf.open(stream=_roh30) as _d30:
            _k30 = _ocr15.seitenkarte(_d30[0])
    finally:
        _ocr15._als_pdf = _echt30
    for _w30 in ("Zumsteg", "Aebischer", "Oberholzer", "Aarau"):
        check(_k30.zeichen.count(_w30) == 1, f"{_w30} steht {_k30.zeichen.count(_w30)} mal im gelesenen Text")
    _p30 = _k30.zeichen.find("Oberholzer")
    if _p30 >= 0:
        _r30 = _k30.lage[_p30][1]
        check(50 < _r30[0] < 270 and 350 < _r30[1] < 410, f"der Name liegt falsch: {_r30}")
    check(len(_gelesen30) >= 3 and sum(b * h for b, h in _gelesen30) < 0.35 * 2480 * 3508, f"nicht nur die Flaechen gelesen: {_gelesen30}")
    from core.dokumente import bildflaechen as _bf30
    _weiss30 = np.full((800, 800, 3), 255, np.uint8)
    check(_bf30.flaechen(_weiss30, []) == [], "eine leere Seite hat Flaechen")
    _i30b = _weiss30.copy()
    _i30b[300:360, 300:330] = 0
    check(len(_bf30.flaechen(_i30b, [])) == 1, "ein stehendes Rechteck («I») gilt als Balken")
    _i30b[:] = 255
    _i30b[300:360, 100:500] = (20, 40, 120)
    check(_bf30.flaechen(_i30b, []) == [], "ein Balken gilt als Schrift")
    _i30b[320:340, 200:206] = 255
    check(len(_bf30.flaechen(_i30b, [])) == 1, "helle Schrift in einem Balken faellt weg")
    # Ein Bild in schmalen Streifen bleibt eines, zwei Bilder nebeneinander bleiben zwei.
    check(len(_bf30.flaechen(_weiss30, [(80, y, 400, y + 9) for y in range(80, 300, 10)])) == 1
          and len(_bf30.flaechen(_weiss30, [(80, 80, 300, 300), (340, 80, 600, 300)])) == 2,
          "Bilder falsch zusammengefasst")
if len(failures) == _vor30:
    print("   OK   Bilder und gezeichnete Schrift ganz, Balken und leere Flaechen nicht")

print("31. Zeichensalat aus einem Foto kommt nicht in den Text, Listen und Kuerzel schon (seit 3.5.0)")
# Meldung 25.12.2026: aus einem Portraet kamen «King», «BEL» und «EN Gir», und sie wurden maskiert.
_vor31 = len(failures)


def _woerter31(zeilen: list[str], versatz: int = 0) -> list[tuple]:
    """Wie `extractWORDS`; mit `versatz` liegt jedes Wort kreuz und quer."""
    return [(20 + s * 40 + versatz * (z * 53 % 90), 20 + z * 15 + versatz * (s * 47 % 80), 45 + s * 40 + versatz * (z * 53 % 90),
             30 + z * 15 + versatz * (s * 47 % 80) + versatz * (z * 7 % 20), w)
            for z, zeile in enumerate(zeilen) for s, w in enumerate(zeile.split())]


_liste31 = ["A. Rey 12 BE", "U. Ott 7 ZH", "B. Kull 33 TI", "I. Roth 4 UR"]
check(not _auf23.verstreut(_woerter31(_liste31)), "eine Namensliste gilt als verstreut")
check(not _auf23.verstreut(_woerter31(["JA B 4", "XL 5 m2", "TI 12 A"])), "Kuerzel gelten als verstreut")
_rausch31 = _woerter31(["i a = 4", "x ET n :", "EE r à o", "l | ni e"], 1)
check(_auf23.verstreut(_rausch31) and _auf23.nur_rauschen(_rausch31), "Schnipsel kreuz und quer gelten als Text")
for _w31 in ("Zumsteg", "Imhoof", "WYSS", "Kull", "769123", "5.8.26"):
    check(not _auf23.nur_rauschen([*_rausch31, (300, 300, 340, 312, _w31)]), f"{_w31} im Foto faellt mit dem Rauschen weg")
check(_auf23.nur_rauschen([(10, 10, 14, 16, "5"), (80, 60, 92, 70, "OF,"), (30, 90, 40, 104, "O")]), "drei Schnipsel gelten als Text")
for _k31 in (["SG 12"], ["A. M."], ["Nr. 7 b"], ["Rey"], ["B 4", "C 7"]):
    check(not _auf23.nur_rauschen(_woerter31(_k31)), f"{_k31} faellt weg")
check(not _auf23.nur_rauschen([]), "ein leeres Bild ist kein Rauschen")
check(_auf23.nur_rauschen([(-12, -23, 442, 254, "per"), (-13, 31, 443, 311, "ia")]), "zwei Stuecke, beide so gross wie das Bild, gelten als Text")
_foto31 = [(-4, -4, 87, 87, "St"), (181, -14, 284, 77, "ME"), (314, -19, 371, 70, "CS"), (-12, 33, 444, 311, "ms")]
check(_auf23.nur_rauschen(_foto31), "ein Stueck so gross wie das Bild liegt ueber anderen und gilt als Text")
check(not _auf23.nur_rauschen([(200, 100, 224, 112, "Rey"), _foto31[3]]), "ein kleiner Name unter einem Riesenstueck faellt weg")
check(not _auf23.nur_rauschen([(10, 10, 60, 60, "Rey"), (31, 31, 81, 81, "Uri")]), "zwei schraege kurze Woerter fallen weg")
# Viele Schnipsel, darunter einer wie ein Name: der zweite Blick entscheidet.
_viele31 = [(20 + 70 * (_i % 9), 20 + 53 * (_i // 9) + 7 * (_i % 5), 30 + 70 * (_i % 9), 30 + 53 * (_i // 9) + 7 * (_i % 5), "x")
            for _i in range(27)]
with pymupdf.open() as _d31:
    for _dreh31 in (0, 90, 180, 270):
        _s31 = _d31.new_page()
        _s31.insert_text((250, 400), "Imhoof", fontsize=20, rotate=_dreh31)
        _w31 = _s31.get_text("words")[0]
        check(not _ocr9._rauschen(_s31, [*_viele31, _w31[:5]]), f"ein Name zwischen Schnipseln faellt weg ({_dreh31})")
    check(_ocr9._rauschen(_s31, [*_viele31, (300, 600, 360, 620, "PALIO")]), "ein erfundenes Wort haelt den Zeichensalat fest")
    check(not _ocr9._rauschen(_s31, [*_viele31[:10], (300, 600, 360, 620, "PALIO")]), "bei wenigen Stuecken entscheidet der zweite Blick")
_king31 = [(51, 12, 60, 16, "BEL"), (36, 18, 46, 28, "EN"), (52, 18, 66, 28, "Gir"), (71, 31, 75, 36, "A"), (83, 50, 90, 55, "vd"),
           (30, 50, 34, 55, ">"), (78, 52, 84, 55, "PA"), (54, 71, 57, 73, "+"), (48, 77, 55, 80, "King")]
check(_auf23.nur_rauschen(_king31), "der Salat aus dem Portraet gilt als Text")
if _ocr9.verfuegbar():
    with pymupdf.open(stream=_roh30) as _d31:
        _echt31 = _auf23.nur_rauschen
        _auf23.nur_rauschen = lambda woerter: any("Zumsteg" in w[4] for w in woerter)
        try:
            _k31 = _ocr15.seitenkarte(_d31[0]).zeichen
        finally:
            _auf23.nur_rauschen = _echt31
    check("Zumsteg" not in _k31 and "Aebischer" in _k31, "Salat faellt nicht je Flaeche weg")
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
    from mischdateien import foto as _foto31
    check(_ocr15.bildkarte(_foto31(5, korn=4), "jpeg").text.strip() == "", "ein Foto ohne Schrift hat Text")
if len(failures) == _vor31:
    print("   OK   Rauschen schweigt, ein Name oder eine Nummer darin haelt den Text")

print("\n32. Die Suche nach Linien rechnet am Stueck dasselbe wie Punkt fuer Punkt (seit 3.5.0)")
# Sie brauchte 9 von 14 Sekunden einer geschwaerzten Scanseite, das Lesen selbst 2
# (26.12.2026). Am Ergebnis darf die schnelle Rechnung nichts aendern.
_vor32 = len(failures)
import numpy as np

_zufall32 = np.random.default_rng(32)
for _h32, _b32, _dicht32 in ((1, 1, .5), (3, 40, .5), (60, 47, .9), (47, 60, .1), (30, 30, 0), (30, 30, 1)):
    _m32 = _zufall32.random((_h32, _b32)) < _dicht32
    _soll32 = [(z, a, next((e for e in range(a, _b32) if not _m32[z, e]), _b32)) for z in range(_h32)
               for a in range(_b32) if _m32[z, a] and (a == 0 or not _m32[z, a - 1])]
    _z32, _a32, _e32 = _auf23._kanten(_m32)
    check(list(zip(_z32.tolist(), _a32.tolist(), _e32.tolist(), strict=True)) == _soll32, f"Laeufe in {_h32}x{_b32} falsch")
    check((_auf23._gemalt(_m32.shape, _z32, _a32, _e32) == _m32).all(), f"Maske aus Laeufen in {_h32}x{_b32} falsch")
    for _n32 in (2, 3, 4) if min(_h32, _b32) > 8 else ():
        _soll32b = np.array([[_m32[max(y - _n32, 0):y + _n32 + 1, max(x - _n32, 0):x + _n32 + 1].any()
                              for x in range(_b32)] for y in range(_h32)])
        check((_auf23._geweitet(_m32, _n32) == _soll32b).all(), f"um {_n32} Punkte verbreitert: falsch")
# Eine Linie, ein dicker Balken, der Rand eines grauen Streifens: nur die Linie geht weg.
_g32 = np.full((500, 700), 250, np.uint8)
_g32[100:104, 50:650] = 0
_g32[200:260, 50:650] = 0
_g32[350:, 50:650] = 214
_g32[350:358, 50:650] = 195     # dunkler Rand: heller ist es nur oben
_p32 = pymupdf.Pixmap(pymupdf.csGRAY, 700, 500, _g32.tobytes(), 0)
_n32b = _auf23.feld(_auf23.ohne_linien(_p32))
check(_n32b[98:106, 60:640].min() > 200 and (_n32b[205:255, 60:640] == 0).all() and (_n32b[340:, 60:640] == _g32[340:, 60:640]).all(),
      "Linie bleibt, oder Balken und Streifen fallen weg")
if len(failures) == _vor32:
    print("   OK   Laeufe, Masken und Verbreitern wie von Hand gerechnet, Linie weg, Balken bleibt")

if failures:
    print(f"{len(failures)} Pruefung(en) fehlgeschlagen.")
    raise SystemExit(1)
print("Gescanntes PDF: der Nullbefund ist nicht mehr stumm.")
