"""Scans in jeder Lage: schief, quer, auf dem Kopf, blass.

    python3 tests/test_scan_lagen.py

Bis 3.5.0 Teil von `test_scan_pdf.py`. Hier liest und schwaerzt die
Texterkennung ganze Seiten, das braucht die meiste Zeit; als eigene Datei
laeuft es neben den anderen Pruefungen. Braucht `pymupdf` und die Sprachdaten.
"""
import sys
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))
sys.path.insert(0, str(WURZEL / "tests"))

try:
    import pymupdf
except ImportError:
    print("UEBERSPRUNGEN: pymupdf nicht installiert.")
    raise SystemExit(0)

from scanblatt import blatt as _blatt15

failures: list[str] = []


def check(ok, msg):
    if not ok:
        failures.append(msg)
        print(f"   FEHL {msg}")


print("1. Schief, quer, auf dem Kopf, im Schatten, blass (seit 3.1.0)")
# Bis 3.0.0 ergaben eine quer liegende Seite, eine auf dem Kopf und ein Foto
# mit Schatten Zeichensalat; kein Wert war zu finden. Geprueft wird der ganze
# Weg: lesen, schwaerzen, nachlesen. Neben den Balken muss der Rest stehen
# bleiben, sonst deckten sie bei schiefen Zeilen die Nachbarn mit.
from core.dokumente import ocr as _ocr15
from core.dokumente import pdf_maske as _pm15
from core.textform import absaetze_straffen as _straff15

_vor15 = len(failures)
_WERTE15 = {"de": ["Zumsteg", "756.9217.0769.85", "Sonnenbergstrasse 14"],
            "it": ["Però", "756.9217.0769.85", "Via della Libertà 14"]}
_REST15 = {"de": ["Karte", "Akten", "Adresse", "kennen"],
           "it": ["banca", "contratto", "cliente", "recapito"]}


if not _ocr15.verfuegbar():
    check(False, "Texterkennung fehlt, Punkt 15 nicht pruefbar")
for _name15, _sp15, _w15, _st15, _v15 in (
        ("gerade", "it", 0, "", 0), ("schief", "de", 4, "", 0), ("quer", "it", 90, "", 0),
        ("quer mit Drehvermerk", "de", 270, "", 90), ("auf dem Kopf", "de", 180, "", 0),
        ("Schatten", "de", 0, "Schatten", 0), ("blass", "de", 0, "blass", 0)):
    _roh15 = _blatt15(_sp15, _w15, _st15, _v15)
    with pymupdf.open(stream=_roh15) as _d15:
        _t15 = _straff15(_ocr15.seitentext(_d15[0])[0])
    _fehlt15 = [w for w in _WERTE15[_sp15] if w not in _t15]
    check(not _fehlt15, f"{_name15}: nicht gelesen {_fehlt15}")
    if _fehlt15:
        continue
    _neu15 = _pm15.schwaerzen(_roh15, [
        (_t15.index(w), _t15.index(w) + len(w), f"[X_{k}]", w)
        for k, w in enumerate(_WERTE15[_sp15], 1)], _WERTE15[_sp15])
    with pymupdf.open(stream=_neu15) as _d15:
        _u15 = _ocr15.seitentext(_d15[0])[0]
        check(_d15[0].rotation == _v15, f"{_name15}: Drehvermerk der Seite geaendert")
    check(not [w for w in _WERTE15[_sp15] if w in _u15], f"{_name15}: Wert blieb lesbar")
    _weg15 = [w for w in _REST15[_sp15] if w not in _u15]
    check(not _weg15, f"{_name15}: neben den Balken verschwand {_weg15}")
if len(failures) == _vor15:
    print("   OK   sieben Lagen gelesen und geschwaerzt, der Rest blieb stehen")

print("\n2. Scan und Bild in einem Zug, Seiten zugleich gelesen, gleiches Ergebnis (seit 3.1.0)")
# Jede gescannte Seite ging viermal durch die Texterkennung, eine nach der
# anderen: acht Seiten brauchten beim Schwaerzen 102 Sekunden, jetzt 23.
from core.dokumente import bild as _bild16
from core.dokumente import leser as _ls16
from core.textform import wert_spannen as _ws16
_vor16 = len(failures)
_wb16 = {f"[X_{k}]": w for k, w in enumerate(_WERTE15["de"], 1)}
_d16 = pymupdf.open()
for _w16, _v16 in ((0, 0), (4, 0), (270, 90)):
    with pymupdf.open(stream=_blatt15("de", _w16, "", _v16)) as _q16:
        _d16.insert_pdf(_q16)
_s16 = _d16.new_page()          # eine Textseite mit Bild dazwischen
_s16.insert_text((70, 100), "Beilage fuer Frau Zumsteg", fontsize=11)
with pymupdf.open(stream=_blatt15("de", 0, "", 0)) as _q16:
    _png16 = _q16[0].get_pixmap(dpi=150).tobytes("png")
_s16.insert_image((70, 130, 370, 430), stream=_png16)
_d16.new_page().insert_text((70, 100), "Nur Text: Sonnenbergstrasse 14", fontsize=11)
_roh16 = _d16.tobytes()


def _sicht16(roh: bytes) -> list[bytes]:
    with pymupdf.open(stream=roh, filetype="pdf") as d:
        return [s.get_pixmap(dpi=60).samples for s in d]


def _spannen16(text: str) -> list[tuple[int, int, str, str]]:
    return [(a, b, ph, text[a:b]) for a, b, ph in _ws16(text, _wb16, leerraum=True)]


with pymupdf.open(stream=_roh16) as _q16:
    _einzeln16 = "\n\n".join(_ocr15.seitentext(s)[0] for s in _q16)
_gelesen16 = _ls16.pdf_zu_text(_roh16)[0]
check(_gelesen16 == _einzeln16, "zugleich gelesen steht ein anderer Text da")
check(all(_gelesen16.count(w) >= 3 for w in ("Zumsteg", "Sonnenbergstrasse 14")),
      "der Prueftext enthaelt die Werte nicht")
_zwei16 = _pm15.schwaerzen(_roh16, _spannen16(_straff15(_gelesen16)), list(_wb16.values()))
_eins16 = _ls16.pdf_maskieren(_roh16, _wb16)
check(_sicht16(_eins16) == _sicht16(_zwei16) != _sicht16(_roh16),
      "PDF: in einem Zug entsteht etwas anderes als in zwei Schritten")
_lt16 = _straff15(_ls16.bild_zu_text(_png16)[0])
check(_ls16.bild_maskieren(_png16, ".png", _wb16)
      == _bild16.schwaerzen(_png16, ".png", _spannen16(_lt16), list(_wb16.values())) != _png16,
      "Bild: in einem Zug entsteht etwas anderes als in zwei Schritten")
# Ein Teilprozess, der scheitert, laesst keine Seite aus: sie wird hier gelesen.
_alt16 = (_ocr15._helfer, _ocr15._gemerkt)
_ruf16: list[int] = []


def _kaputt16(roh: bytes, seiten: list[int], *_: object) -> dict[int, object]:
    _ruf16.extend(seiten)
    raise RuntimeError("Teilprozess weg")


try:
    _ocr15.merken(_ocr15.Helfer(bild=_ls16.bild_karte, seiten=_kaputt16))
    _fertig16: list[int] = []
    with pymupdf.open(stream=_roh16) as _q16:
        _karten16 = _ocr15.seitenkarten(_q16, _roh16, lambda: _fertig16.append(1))
finally:
    _ocr15._helfer, _ocr15._gemerkt = _alt16
check("\n\n".join(k.text for k in _karten16) == _einzeln16,
      "ein gescheiterter Teilprozess laesst Seiten aus")
check(len(_fertig16) == 5, f"Fortschritt zaehlt {len(_fertig16)} statt 5 Seiten")
if (_ocr15.os.cpu_count() or 1) >= 4:
    check(sorted(_ruf16) == [0, 1, 2, 3], f"verteilt wurden die Seiten {sorted(_ruf16)}")
if len(failures) == _vor16:
    print("   OK   fuenf Seiten und ein Bild: gleiches Ergebnis, ein toter Teilprozess laesst nichts aus")

print("\n3. Quer eingefuegte Bilder in einer Textseite, auch mit Drehvermerk (seit 3.1.0)")
# Ein Ausweis, quer in einen Brief eingefuegt, ergab Zeichensalat: sein Name
# blieb unerkannt. Mit Drehvermerk sassen ausserdem alle Balken einer Seite
# mit Bild an der falschen Stelle, auch die im gewoehnlichen Text.
_vor17 = len(failures)
_wb17 = {"[FULLNAME_1]": "Hans Muster", "[DATE_1]": "14.03.1987", "[FULLNAME_2]": "Petra Beispiel"}


def _bild17(zeilen: tuple[str, ...]) -> bytes:
    d = pymupdf.open()
    s = d.new_page(width=320, height=40 + 24 * len(zeilen))
    for i, z in enumerate(zeilen):
        s.insert_text((15, 35 + i * 24), z, fontsize=15)
    aus: bytes = s.get_pixmap(dpi=200).tobytes("png")
    return aus


_AUSWEIS17 = _bild17(("Kopie des Ausweises", "Name: Hans Muster", "Geboren am 14.03.1987", "Heimatort Bern"))
_FUSS17 = _bild17(("Beilage zum Schreiben", "Kontakt: Petra Beispiel"))


def _seite17(winkel: int, vermerk: int) -> bytes:
    d = pymupdf.open()
    s = d.new_page()
    s.insert_text((60, 60), "Brief an Petra Beispiel wegen der Rente", fontsize=11)
    s.insert_image((100, 150, 400, 280) if winkel % 180 == 0 else (100, 150, 230, 450),
                   stream=_AUSWEIS17, rotate=winkel)
    # Aufrecht, so wie die Seite angezeigt wird.
    s.insert_image((280, 500, 560, 600) if vermerk % 180 == 0 else (300, 500, 400, 780),
                   stream=_FUSS17, rotate=vermerk)
    s.set_rotation(vermerk)
    aus: bytes = d.tobytes()
    return aus


for _w17, _v17 in ((0, 0), (90, 0), (180, 0), (270, 0), (0, 90), (90, 90), (180, 270)):
    _roh17 = _seite17(_w17, _v17)
    with pymupdf.open(stream=_roh17) as _d17:
        _karte17 = _ocr15.seitenkarte(_d17[0])
    check(_karte17.text == _karte17.zeichen
          and all(w in _karte17.text for w in ("Hans Muster", "14.03.1987", "Kontakt: Petra Beispiel")),
          f"Bild {_w17}, Vermerk {_v17}: nicht gelesen")
    _neu17 = _pm15.maskieren(_roh17, _wb17)      # ein Wert, der bleibt, bricht ab
    with pymupdf.open(stream=_neu17) as _d17, pymupdf.open(stream=_roh17) as _a17:
        check(_d17[0].rotation == _v17, "Drehvermerk geaendert")
        check("Brief an" in _d17[0].get_text() and "Petra" not in _d17[0].get_text(),
              f"Bild {_w17}, Vermerk {_v17}: Balken im Text falsch")
        # Geaendert ist nur, wo ein Wert stand: hoechstens 3 % der Seite.
        _p17, _q17 = (x[0].get_pixmap(dpi=50, colorspace=pymupdf.csGRAY).samples for x in (_d17, _a17))
        _anders17 = sum(abs(x - y) > 60 for x, y in zip(_p17, _q17, strict=True)) / len(_q17)
        check(0.001 < _anders17 < 0.03, f"Bild {_w17}, Vermerk {_v17}: {_anders17:.1%} der Seite geaendert")
# Dasselbe Bild einmal quer und einmal aufrecht: beide Stellen werden gelesen.
_d17 = pymupdf.open()
_s17 = _d17.new_page()
_s17.insert_text((60, 60), "Zweimal dasselbe Bild", fontsize=11)
_x17 = _s17.insert_image((60, 100, 360, 230), stream=_AUSWEIS17)
_s17.insert_image((400, 100, 530, 400), xref=_x17, rotate=90)
check(_ocr15.seitentext(_s17)[0].count("Hans Muster") == 2, "eine der zwei Stellen fehlt")
if len(failures) == _vor17:
    print("   OK   sieben Lagen gelesen, Balken am Ort, dasselbe Bild zweimal")

print("\n4. Ein einzelner Name im Bild, in jeder Lage (seit 3.1.0)")
# «CHANTAL VUILLEUMIER» auf dem Kopf ergibt «YAINNATIINA IWLNVHO»: Buchstaben wie
# ein richtiger Name, deshalb galt die falsche Lage als gelesen (Gemini G2).
_vor19 = len(failures)
for _name19 in ("CHANTAL VUILLEUMIER", "Name: Beat Zbinden"):
    _bild19 = _bild17((_name19,))
    for _w19 in (0, 90, 180, 270):
        _d19 = pymupdf.open()
        _s19 = _d19.new_page()
        _s19.insert_text((60, 60), "Guten Tag, der Termin steht fest.", fontsize=11)
        _s19.insert_image((60, 100, 380, 164) if _w19 % 180 == 0 else (60, 100, 124, 420),
                          stream=_bild19, rotate=_w19)
        with pymupdf.open(stream=_d19.tobytes()) as _e19:
            check(_name19.split()[-1] in _ocr15.seitentext(_e19[0])[0],
                  f"{_name19}, {_w19} Grad: nicht gelesen")
from core.dokumente import aufrecht as _auf19
check(_auf19.guete("CHANTAL VUILLEUMIER") > _auf19.guete("YAINNATIINA IWLNVHO") + _auf19.VORSPRUNG,
      "eine Buchstabenfolge auf dem Kopf gilt als Name")
if len(failures) == _vor19:
    print("   OK   zwei Namen, vier Lagen")


if failures:
    print(f"{len(failures)} Pruefung(en) fehlgeschlagen.")
    raise SystemExit(1)
print("Scans werden in jeder Lage gelesen und geschwaerzt.")
