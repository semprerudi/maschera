"""Gemischte Dateien ganz durch den Dienst: Text, Bilder und Tabellen (seit 3.5.0).

    python3 tests/test_mischdateien.py

PDF, Word, PowerPoint, Excel und fuenf Dateien zusammen, erfunden von
`tools/mischdateien.py`: lesen, maskieren, Datei bauen, zurueckwandeln. Die
grosse Fassung mit Modell, Zeit und Speicher misst `tools/mess_dateien.py` auf
dem Testserver; geprueft wird hier wie dort mit derselben Funktion.

Statt des Modells steht eine Attrappe, die genau die erfundenen Namen findet:
hier geht es um die Dateien, nicht um die Erkennung.
"""
import io
import json
import re
import sys
import tempfile
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL / "tools"))
sys.path.insert(0, str(WURZEL))

try:
    import flask  # noqa: F401
    import pymupdf
except ImportError:
    print("UEBERSPRUNGEN: Flask oder PyMuPDF nicht installiert.")
    raise SystemExit(0)

import mess_dateien
from dateilauf import ablauf
from mischdateien import FRAUEN, MAENNER, NACHNAMEN, docx, gruppen, pdf, xlsx

from app.serve import Zustand, baue
from core.dokumente import ocr
from core.mitschreiber import Mitschreiber

failures: list[str] = []


def check(ok, msg):
    if not ok:
        failures.append(msg)
        print(f"   FEHL {msg}")


if not ocr.verfuegbar():
    print("UEBERSPRUNGEN: die Daten der Texterkennung fehlen.")
    raise SystemExit(0)


class Attrappe:
    """Findet die erfundenen Namen und sonst nichts."""

    muster = {"GIVENNAME": re.compile(rf"\b(?:{'|'.join(FRAUEN + MAENNER)})\b"),
              "FULLNAME": re.compile(rf"\b(?:{'|'.join(NACHNAMEN)})\b")}
    melde = None

    def score(self, text):
        from core.inference import Scored
        return [Scored(tag, t.start(), t.end(), score=0.99) for tag, m in self.muster.items() for t in m.finditer(text)]


ORDNER = tempfile.TemporaryDirectory()
z = Zustand("ch", regeln_pfad=str(Path(ORDNER.name) / "regeln.yaml"))
z.scorer = Mitschreiber(Attrappe())
c = baue(z).test_client()


def ruf(weg, felder=None, datei=None, js=None):
    a = c.post(weg, json=js) if js is not None else c.post(
        weg, data={**(felder or {}), "datei": (io.BytesIO(datei[1]), datei[0])}, content_type="multipart/form-data")
    return a.status_code, a.data, dict(a.headers)


print("1. Lesen, maskieren, bauen und zurueck: kein Name offen, Bilder und Tabellen heil")
klein = gruppen(False)
for name, dateien in klein.items():
    vor = len(failures)
    zeiten, wb, _, erg = ablauf(ruf, [(d.name, d.daten) for d in dateien])
    for d in dateien:
        for f in mess_dateien.pruefe(d, *erg[d.name]):
            check(False, f"{name} {d.name}: {f}")
    check(any(NACHNAMEN[i] in wb.values() for i in range(len(NACHNAMEN))), f"{name}: kein Name im Woerterbuch")
    if len(failures) == vor:
        print(f"   OK   {name}: {len(dateien)} Datei(en), {len(wb)} Werte, {sum(zeiten.values()):.1f} s")

print("\n2. Die Probedateien sind jedes Mal dieselben")
check(pdf(3).daten == pdf(3).daten and docx(3).daten == docx(3).daten, "zwei Laeufe, zwei Dateien: Messungen nicht vergleichbar")

print("\n3. Die Pruefung selbst schlaegt an")
_p = klein["PDF"][0]
check(any("offen" in f for f in mess_dateien.pruefe_pdf(_p, _p.daten)) and any("gedeckt" in f for f in mess_dateien.pruefe_pdf(_p, _p.daten)),
      "ein unmaskiertes PDF faellt nicht auf")
with pymupdf.open("pdf", _p.daten) as _d:
    _d[1].draw_rect(_p.fotos[0][1], fill=(0, 0, 0))
    check(any("Foto" in f for f in mess_dateien.pruefe_pdf(_p, _d.tobytes())), "ein schwarzes Foto faellt nicht auf")
_w = klein["Word"][0]
check(any("offen" in f for f in mess_dateien.pruefe(_w, _w.daten, _w.daten)), "ein unmaskiertes Word faellt nicht auf")
check(any("kaputt" in f for f in mess_dateien.pruefe(_w, _w.daten[:5000], _w.daten)), "ein halbes Word faellt nicht auf")
check(any("Zurueckwandeln" in f for f in mess_dateien.pruefe(_w, _w.daten, docx(3).daten)), "ein anderer Text faellt nicht auf")

_x = xlsx(40)
_m = c.post("/api/dokument", data={"datei": (io.BytesIO(_x.daten), _x.name), "woerterbuch": json.dumps({"[TIME_1]": "14"})},
            content_type="multipart/form-data")
check(_m.status_code == 200 and "X-Maschera-Rest" not in _m.headers, "die Zeile eines Bilds gilt als stehen gebliebener Wert")

print("\n4. Langsamer oder nicht")
_alt = {"zeiten": {"lesen": 10.0, "zurueck": 0.1}, "speicher": 2e9}
for _neu, _soll in (({"zeiten": {"lesen": 12.0, "zurueck": 0.9}, "speicher": 2.1e9}, 0),   # 20 % und Zehntelsekunden
                    ({"zeiten": {"lesen": 14.0, "zurueck": 0.1}, "speicher": 2e9}, 1),
                    ({"zeiten": {"lesen": 9.0}, "speicher": 3e9}, 1)):
    check(len(mess_dateien.langsamer(_neu, _alt, 30)) == _soll, f"{_neu}: nicht {_soll} Befund(e)")
_ab = Path(ORDNER.name) / "ablage"
_ab.mkdir()
for _f, _wann, _gruen in (("1", "2026-01-01", True), ("2", "2026-01-02", False), ("3", "2026-01-03", True)):
    (_ab / f"{_f}.json").write_text(json.dumps({"fassung": _f, "wann": _wann, "gruen": _gruen, "commit": "c" + _f}))
check(mess_dateien.letzte(_ab, "3")["fassung"] == "1", "verglichen wird nicht mit der letzten gruenen Fassung")
check(mess_dateien.letzte(_ab, "4")["fassung"] == "3", "verglichen wird nicht mit der letzten Fassung")

check(not mess_dateien.zu_viele(4, 100) and mess_dateien.zu_viele(6, 100) and not mess_dateien.zu_viele(1, 3)
      and mess_dateien.zu_viele(2, 3), "die Grenze fuer geschwaerzte Fotos stimmt nicht")
check(mess_dateien.fotozahl(_w) > 0 and any("offen" in f and mess_dateien.FLECK not in f for f in mess_dateien.pruefe_pdf(_p, _p.daten)),
      "ein offener Name gilt als Fleck")
check(mess_dateien.nachweis(_ab, "c1") and not mess_dateien.nachweis(_ab, "c2") and not mess_dateien.nachweis(_ab, ""),
      "der Nachweis gilt fuer einen roten oder fremden Stand")

if failures:
    print(f"\nFEHLGESCHLAGEN: {len(failures)}")
    raise SystemExit(1)
print("\nAlle Pruefungen bestanden.")
