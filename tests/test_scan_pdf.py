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
check(_werte12[4] == 500 and all(b == 1000 and c == "seiten" for _, b, c in _g12),
      f"erster Durchgang endet nicht bei der Haelfte: {_g12[:5]}")
check(_aus12 == [1], "nach dem Lauf wird die Anzeige nicht zurueckgesetzt")
check(getattr(_fs._lokal, "lauf", None) is None and _fs.bruecke() is None,
      "nach dem Lauf meldet noch jemand")
# Und ueber die Endpunkte: Lesen ein Durchgang, Schwaerzen drei (lesen,
# Karte, Nachlese). Gemessen am Melder des Dienstes, nicht an einer Attrappe.
_m12: list[tuple[int, int, str]] = []
_echt12 = z.melde
z.melde = lambda a, b, c: (_m12.append((a, b, c)), _echt12(a, b, c))  # type: ignore[method-assign]
_roh12 = _d12.tobytes()
r = c.post("/api/lesen", data={"datei": (io.BytesIO(_roh12), "vier.pdf")},
           content_type="multipart/form-data")
check(r.status_code == 200 and [a for a, _, c3 in _m12 if c3 == "seiten"][-1:] == [999],
      f"/api/lesen meldet die Seiten nicht: {r.status_code} {_m12[-3:]}")
check(not z.stand()["aktiv"], "nach /api/lesen steht die Anzeige noch auf «laeuft»")
_m12.clear()
r = c.post("/api/dokument", data={"datei": (io.BytesIO(_roh12), "vier.pdf"),
                                   "woerterbuch": "{}", "tags": "1"},
           content_type="multipart/form-data")
_s12 = [a for a, _, c3 in _m12 if c3 == "seiten"]
# Vier Seiten lesen, vier Seiten Karte, eine Nachlese ohne Scanseiten: jede
# Seite einzeln, kein Durchgang still.
check(r.status_code == 200 and _s12 == [0, 83, 166, 250, 333, 333, 416, 500, 583, 666,
                                        666, 999],
      f"/api/dokument meldet nicht drei Durchgaenge Seite um Seite: {r.status_code} {_s12}")
check(not z.stand()["aktiv"], "nach /api/dokument steht die Anzeige noch auf «laeuft»")
z.melde = _echt12  # type: ignore[method-assign]
print(f"   OK   {len(_g12)} Meldungen, 0 bis 999 in zwei Durchgaengen, danach still; "
      "Endpunkte melden 1 und 3 Durchgaenge")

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
if failures:
    print(f"{len(failures)} Pruefung(en) fehlgeschlagen.")
    raise SystemExit(1)
print("Gescanntes PDF: der Nullbefund ist nicht mehr stumm.")
