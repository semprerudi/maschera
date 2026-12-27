"""Schiefe Scans in jedem Winkel und gescannte Tabellen.

    python3 tests/test_scan_tabellen.py

Bis 3.5.0 Teil von `test_scan_pdf.py`. Hier liest und schwaerzt die
Texterkennung ganze Seiten, das braucht die meiste Zeit; als eigene Datei
laeuft es neben den anderen Pruefungen. Braucht `pymupdf` und die Sprachdaten.
"""
import sys
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))

try:
    import pymupdf
except ImportError:
    print("UEBERSPRUNGEN: pymupdf nicht installiert.")
    raise SystemExit(0)

from core.dokumente import aufrecht as _auf19
from core.dokumente import leser as _ls16
from core.dokumente import ocr as _ocr15
from core.dokumente import pdf_maske as _pm15

failures: list[str] = []


def check(ok, msg):
    if not ok:
        failures.append(msg)
        print(f"   FEHL {msg}")


print("1. Schiefe Scans in jedem Winkel, Schraffuren stoeren nicht (seit 3.5.0)")
# Bis 3.1.0 wurde die Schieflage nur bis 10 Grad gesucht: ab 15 Grad Salat.
_vor27 = len(failures)
if _ocr15.verfuegbar():
    import math as _math27

    def _scan27(grad: float, schraffur: float = 0.0, weit: int = 14) -> bytes:
        with pymupdf.open() as q, pymupdf.open() as d:
            s = q.new_page()
            for i, z in enumerate(("Rechnung von Renate Zumsteg", "Lindenweg 12, 4600 Olten",
                                   "Bitte bezahlen Sie den Betrag bis Ende Mai.", "Freundliche Grüsse, Beat Affligoni")):
                s.insert_text((90, 300 * (not schraffur) + 90 + i * 20), z, fontsize=12)
            hoehe = 480 * _math27.tan(_math27.radians(schraffur))
            for y in range(250, 760, weit) if schraffur else ():
                if 200 <= y + hoehe <= 780:
                    s.draw_line((60, y), (540, y + hoehe), width=1.2)
            pm = s.get_pixmap(matrix=pymupdf.Matrix(200 / 72, 200 / 72).prerotate(grad), colorspace=pymupdf.csGRAY)
            t = d.new_page(width=pm.width * 0.36, height=pm.height * 0.36)
            t.insert_image(t.rect, stream=pm.tobytes("png"))
            return d.tobytes()

    for _grad27, _schr27 in ((15, 0), (-28, 0), (45, 0), (115, 0), (0, 20), (0, 30), (0, 44), (0, -40)):
        _roh27 = _scan27(_grad27, _schr27)
        _text27 = _ls16.pdf_zu_text(_roh27)[0]
        check("Zumsteg" in _text27 and "Affligoni" in _text27, f"{_grad27} Grad, Schraffur {_schr27}: {_text27[:50]!r}")
        if _grad27 in (15, 45):
            _neu27 = _ls16.pdf_maskieren(_roh27, {"[FULLNAME_1]": "Zumsteg", "[FULLNAME_2]": "Affligoni"})
            _nach27 = _ls16.pdf_zu_text(_neu27)[0]
            check("Zumsteg" not in _nach27 and "Affligoni" not in _nach27 and "Olten" in _nach27,
                  f"{_grad27} Grad: Balken an der falschen Stelle")
    with pymupdf.open(stream=_scan27(18)) as _d27:
        _foto27 = _d27[0].get_pixmap(dpi=180).tobytes("png")
    _text27 = _ls16.bild_zu_text(_foto27)[0]
    check("Zumsteg" in _text27 and "Affligoni" in _text27, f"Foto mit 18 Grad: {_text27[:50]!r}")
    # Verstreute Punkte haben keine Zeilen, in keiner Lage. Auf ganzen Zahlen
    # sah 45 Grad trotzdem nach Zeilen aus, und ein Foto mit 18 Grad galt als 45.
    import numpy as _np27

    from core.dokumente import aufrecht as _auf27
    _feld27 = _np27.where(_np27.random.default_rng(27).random((900, 900)) < 0.03, 0, 255).astype(_np27.uint8)
    _ys27, _xs27 = _auf27._dunkle_punkte(_feld27)
    _wert27 = [_auf27._schaerfe(_ys27, _xs27, w) for w in (45.0, 38.0, 20.0)]
    check(_wert27[0] < 1.5 * max(_wert27[1:]), f"45 Grad sieht ohne Zeilen scharf aus: {_wert27}")
    # Genau 45 Grad: die Schrifthoehe teilte durch null, das ganze Bild fiel weg.
    _zeichen27 = [(0, 0, (100 + 7 * k, 100 + 7 * k, 114 + 7 * k, 114 + 7 * k)) for k in range(8)]
    _balken27 = _pm15.erkannte_balken(_zeichen27, 0, 8, {(0, 0): (_math27.sqrt(0.5), _math27.sqrt(0.5))})
    check(5 < _balken27[0].hoehe < 25, f"45 Grad: Balken {_balken27[0].hoehe:.0f} Punkt hoch statt rund 12")
    # So dicht, dass niemand liest: dann kein Text statt Zeichensalat.
    _salat27 = _ls16.pdf_zu_text(_scan27(0, 20, 6))[0].split()
    check("Zumsteg" in _salat27 or len("".join(_salat27)) < 5, f"Zeichensalat: {_salat27[:6]}")
if len(failures) == _vor27:
    print("   OK   vier Winkel und ein Foto gelesen, zwei geschwaerzt, vier Schraffuren, kein Salat")

print("\n2. Gescannte Tabellen mit Linien und kleine Logos werden gelesen (seit 3.5.0)")
# Bis 3.1.0 las die Texterkennung in einer Tabelle mit Linien fast nichts: 0 bis
# 1 von 200 Eintraegen. Und die Sponsorenreihe unter einem Plakat fehlte ganz.
_vor28 = len(failures)
if _ocr15.verfuegbar():
    _NAMEN28 = ("Zumsteg", "Affligoni", "Brodbeck", "Santschi", "Fankhauser", "Pedrazzini",
                "Rochat", "Odermatt", "Wyssmann", "Tschanz")
    _ORTE28 = ("Olten", "Thun", "Lugano", "Aarau", "Baar")

    def _als_scan28(d: pymupdf.Document, grad: float = 0.0, ausschnitt: tuple[float, ...] | None = None) -> bytes:
        return d[0].get_pixmap(matrix=pymupdf.Matrix(200 / 72, 200 / 72).prerotate(grad),
                               clip=ausschnitt).tobytes("png")

    def _blatt28(png: bytes) -> bytes:
        with pymupdf.open() as d:
            s = d.new_page()
            s.insert_image(s.rect, stream=png)
            return d.tobytes()

    def _tabelle28(s: pymupdf.Page) -> None:
        for z in range(20):
            for c, w in enumerate((_NAMEN28[z % 10], _ORTE28[z % 5], f"{1000 + 37 * z}", f"{z + 1}.5.2026")):
                s.insert_text((58 + c * 120, 95 + z * 16), w, fontsize=10)
        for z in range(21):
            s.draw_line((50, 83 + z * 16), (530, 83 + z * 16))
        for c in range(5):
            s.draw_line((50 + c * 120, 83), (50 + c * 120, 403))

    with pymupdf.open() as _d28:
        _tabelle28(_d28.new_page())
        _gerade28, _schief28 = _als_scan28(_d28), _als_scan28(_d28, 2.0)
        _bild28 = _als_scan28(_d28, 0.0, (45, 75, 535, 410))
    for _art28, _roh28 in (("gerade", _blatt28(_gerade28)), ("schief", _blatt28(_schief28))):
        _w28 = _ls16.pdf_zu_text(_roh28)[0].split()
        _da28 = sum(min(_w28.count(n), 2) for n in _NAMEN28)
        check(_da28 >= 19 and all(_w28.count(n) <= 2 for n in _NAMEN28),
              f"Tabelle {_art28}: {_da28} von 20 Namen, {[n for n in _NAMEN28 if _w28.count(n) != 2]}")
    # Dieselbe Tabelle als Bild auf einer Textseite, gelesen und geschwaerzt.
    with pymupdf.open() as _d28:
        _s28 = _d28.new_page()
        for i in range(8):
            _s28.insert_text((60, 60 + i * 16), "Ein gewoehnlicher Absatz ueber einem Bild mit einer Tabelle.", fontsize=11)
        _s28.insert_image((60, 220, 500, 520), stream=_bild28)
        _roh28 = _d28.tobytes()
    _w28 = _ls16.pdf_zu_text(_roh28)[0].split()
    check(all(_w28.count(n) == 2 for n in _NAMEN28), f"Tabellenbild im Text: {[n for n in _NAMEN28 if _w28.count(n) != 2]}")
    _t28 = _ls16.pdf_zu_text(_ls16.pdf_maskieren(_roh28, {f"[N_{i}]": n for i, n in enumerate(_NAMEN28)}))[0]
    check(not [n for n in _NAMEN28 if n in _t28] and sum(o in _t28 for o in _ORTE28) >= 4,
          f"Tabellenbild geschwaerzt: {[n for n in _NAMEN28 if n in _t28]}, {[o for o in _ORTE28 if o in _t28]}")
    # Graue Streifen in einem blassen Scan haben Raender, keine Linien.
    with pymupdf.open() as _d28:
        _s28 = _d28.new_page()
        for z in range(24):
            _s28.draw_rect((50, 90 + z * 20, 540, 110 + z * 20), fill=(.82, .86, .93) if z % 2 else (1, 1, 1), color=None)
            for c, w in enumerate((_NAMEN28[z % 10], _ORTE28[z % 5], f"{1200 + z * 7}.50", f"{z + 1}.4.2026")):
                _s28.insert_text((56 + c * 120, 104 + z * 20), w, fontsize=10)
        _p28 = _s28.get_pixmap(dpi=150)
    _roh28 = bytearray(_p28.samples)
    for y in range(_p28.height):            # blass, unten heller als oben
        _von28, _hell28 = y * _p28.stride, 80 + 65 * y // _p28.height
        _roh28[_von28:_von28 + _p28.stride] = bytes(min(255, v * 35 // 100 + _hell28) for v in _roh28[_von28:_von28 + _p28.stride])
    _w28 = _ls16.pdf_zu_text(_blatt28(pymupdf.Pixmap(pymupdf.csRGB, _p28.width, _p28.height, bytes(_roh28), 0)
                                     .tobytes("jpeg", jpg_quality=60)))[0].split()
    _da28 = sum(_w28.count(n) for n in _NAMEN28)
    check(_da28 == 24 and sum(_w28.count(o) for o in _ORTE28) == 24, f"Gestreifte Tabelle: {_da28} von 24 Namen")
    # Duenne grosse Buchstaben und ein Unterstrich sind keine Tabellenlinien.
    with pymupdf.open() as _d28:
        _s28 = _d28.new_page()
        _s28.insert_text((40, 140), "TITLI Hilfe", fontsize=90)
        _s28.insert_text((40, 240), "Name: Renate Zumsteg", fontsize=12)
        _s28.draw_line((40, 243), (300, 243), width=.8)
        _t28 = _ls16.pdf_zu_text(_blatt28(_als_scan28(_d28)))[0]
    check(all(w in _t28 for w in ("TITLI", "Hilfe", "Renate", "Zumsteg")), f"Titel oder Unterstrichenes: {_t28!r}")
    # Ein Formular: die Werte stehen auf gepunkteten oder gestrichelten Linien.
    _WERTE28 = ("Zumsteg", "Renate", "Lindenweg", "Olten", "Schreinerin", "14.03.1978")
    for _art28, _dick28 in (("[1 2] 0", .8), ("[4 3] 0", .8), ("[1.5 3] 0", 1.5)):
        with pymupdf.open() as _d28:
            _s28 = _d28.new_page()
            for i, w in enumerate(_WERTE28):
                _s28.insert_text((60, 100 + i * 34), "Angabe:", fontsize=11)
                _s28.insert_text((146, 100 + i * 34), w, fontsize=11)
                _s28.draw_line((140, 103 + i * 34), (420, 103 + i * 34), width=_dick28, dashes=_art28)
            # Kleine Schrift besteht auch aus kleinen Flecken und bleibt.
            _s28.insert_text((60, 400), "immer nennen in minimum unum communi, wenn immer im Verein nun Nummern nennen", fontsize=5)
            _t28 = _ls16.pdf_zu_text(_blatt28(_als_scan28(_d28)))[0]
        check(all(w in _t28 for w in _WERTE28) and "communi, wenn immer im verein" in _t28.lower(),
              f"Formular {_art28}: {[w for w in _WERTE28 if w not in _t28]}")
    # Ohne Linien bleibt eine Seite, wie sie ist, auch in kleinster Schrift.
    with pymupdf.open() as _d28:
        _s28 = _d28.new_page()
        for i in range(12):
            _s28.insert_text((60, 80 + i * 20), "immer nennen in minimum unum communi, wenn 14.03.1978 ...... illi mmmm nnnn", fontsize=4 + i // 2)
        _p28 = _s28.get_pixmap(dpi=300, colorspace=pymupdf.csGRAY)
    check(_auf19.ohne_linien(_p28) is _p28, "Schrift fuer eine Linie gehalten")
    # Ein Plakat: Titel, Text, darunter kleine Logos auf farbigen Feldern.
    with pymupdf.open() as _d28:
        _s28 = _d28.new_page()
        for i in range(14):
            _s28.insert_text((40, 215 + i * 16), "Wir laden alle herzlich ein, mit uns zu feiern und den Abend zu geniessen.")
        for i, (_vorn28, _feld28) in enumerate((((0, 0, 0), (1, 1, 1)), ((1, 1, 1), (.1, .2, .6)),
                                                ((1, 1, 1), (.8, .1, .1)), ((1, .9, .1), (0, 0, 0)),
                                                ((1, 1, 1), (.6, .6, .6)), ((.1, .2, .6), (1, .9, .2)))):
            _x28, _y28 = 40 + i % 3 * 180, 480 + i // 3 * 100
            _s28.draw_rect((_x28, _y28, _x28 + 130, _y28 + 40), fill=_feld28, color=None)
            _s28.draw_circle((_x28 + 16, _y28 + 20), 9, fill=_vorn28, color=None)
            _s28.insert_text((_x28 + 32, _y28 + 23), _NAMEN28[i] + " AG", fontsize=9, color=_vorn28, fontname="hebo")
        _roh28 = _blatt28(_als_scan28(_d28))
    _t28 = _ls16.pdf_zu_text(_roh28)[0]
    check(all(_t28.count(n) == 1 for n in _NAMEN28[:6]), f"Logos: {[n for n in _NAMEN28[:6] if _t28.count(n) != 1]}")
    _t28 = _ls16.pdf_zu_text(_ls16.pdf_maskieren(_roh28, {f"[N_{i}]": n for i, n in enumerate(_NAMEN28[:6])}))[0]
    check(not [n for n in _NAMEN28 if n in _t28] and "feiern" in _t28, "Logos: Name noch lesbar oder Text weg")
    # Zeichensalat hat keine Sprache: nicht noch einmal ganz auf Franzoesisch lesen.
    _echt28, _mal28 = _ocr15._erkennen, []

    class _Seite28:
        def __init__(self, text: str) -> None:
            self.text = text

        def extractWORDS(self):
            return []

        def extractText(self) -> str:
            return self.text

    _luecken28 = _ocr15._mit_luecken
    try:
        _ocr15._erkennen = lambda *a, **k: _mal28.append(a) or a[-1]
        _ocr15._mit_luecken = lambda s, t, z: t
        _ocr15._in_der_sprache(None, 0.0, _Seite28("n\nm\nla\nn\n=\nle\nzu\nEN\nm\nla\n=\nn\nde\n|\nn\nm " + "n = m xq " * 30))
        check(not _mal28, "Zeichensalat noch einmal gelesen")
        _ocr15._in_der_sprache(None, 0.0, _Seite28("Nous vous remercions de votre lettre, le comité a décidé de répondre."))
        check(len(_mal28) == 1, "Franzoesisch nicht mit seiner Sprache zuerst gelesen")
    finally:
        _ocr15._erkennen, _ocr15._mit_luecken = _echt28, _luecken28
if len(failures) == _vor28:
    print("   OK   Tabelle gerade, schief, gestreift und als Bild im Text, Formular, Titel und Unterstrich heil, sechs Logos")


if failures:
    print(f"{len(failures)} Pruefung(en) fehlgeschlagen.")
    raise SystemExit(1)
print("Schiefe Scans und Tabellen werden gelesen.")
