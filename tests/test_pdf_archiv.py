"""PDF/A bleibt PDF/A, und keine Angabe des Originals kommt dabei mit.

    python tests/test_pdf_archiv.py

Mit veraPDF auf dem Rechner (`VERAPDF=/pfad/verapdf`) prueft Punkt 3 die
fertigen Dateien gegen die Norm, ohne es nur den Aufbau.
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

import pymupdf

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.dokumente import pdf_archiv, pdf_maske
from core.hinweise import Abbruch

failures: list[str] = []
GEHEIM = "Affligoni"


def check(cond: bool, msg: str) -> None:
    if not cond:
        failures.append(msg)
        print("   FEHL", msg)


def profil(versteckt: bool = True) -> bytes:
    """Ein sRGB-Profil von Hand; mit dem Namen in der Beschreibung, im
    Urheberrecht und zwischen den Eintraegen."""
    def zahl(x: float) -> bytes:
        return round(x * 65536).to_bytes(4, "big", signed=True)

    def xyz(*w: float) -> bytes:
        return b"XYZ \0\0\0\0" + b"".join(zahl(x) for x in w)
    name = (GEHEIM if versteckt else "sRGB").encode()
    kurve = b"curv\0\0\0\0" + (1).to_bytes(4, "big") + (0x0233).to_bytes(2, "big") + b"\0\0"
    desc = b"desc\0\0\0\0" + (len(name) + 1).to_bytes(4, "big") + name + b"\0" * 80
    teile = [(b"desc", desc), (b"cprt", b"text\0\0\0\0" + name + b"\0"), (b"wtpt", xyz(.9505, 1, 1.0891)),
             (b"rXYZ", xyz(.4361, .2225, .0139)), (b"gXYZ", xyz(.3851, .7169, .0971)),
             (b"bXYZ", xyz(.1431, .0606, .7141)), (b"rTRC", kurve), (b"gTRC", kurve), (b"bTRC", kurve)]
    liste, daten, lage = b"", b"", 132 + 12 * len(teile)
    for art, inhalt in teile:
        inhalt += b"\0" * (-len(inhalt) % 4)
        liste += art + (lage + len(daten)).to_bytes(4, "big") + len(inhalt).to_bytes(4, "big")
        daten += inhalt + (name + b"\0" * (-len(name) % 4) if versteckt else b"")
    kopf = bytearray(128)
    kopf[0:4] = (lage + len(daten)).to_bytes(4, "big")
    kopf[8:12], kopf[12:16], kopf[16:20], kopf[20:24] = b"\x02\x10\0\0", b"mntr", b"RGB ", b"XYZ "
    kopf[24:36] = b"".join(n.to_bytes(2, "big") for n in (2026, 1, 1, 0, 0, 0))
    kopf[36:40], kopf[68:80] = b"acsp", zahl(.9642) + zahl(1) + zahl(.8249)
    return bytes(kopf) + len(teile).to_bytes(4, "big") + liste + daten


def archivdatei(teil: str, icc: bytes, als_attribut: bool = False) -> bytes:
    d = pymupdf.open()
    s = d.new_page()
    s.insert_font(fontname="F1", fontbuffer=pymupdf.Font("helv").buffer)
    s.insert_text((60, 90), "Vertrag mit Beat Affligoni in Olten", fontname="F1", fontsize=12)
    angabe = (f'pdfaid:part="{teil}" pdfaid:conformance="A">' if als_attribut
              else f"><pdfaid:part>{teil}</pdfaid:part><pdfaid:conformance>A</pdfaid:conformance>")
    d.set_xml_metadata('<x:xmpmeta xmlns:x="adobe:ns:meta/"><rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/'
                       '22-rdf-syntax-ns#"><rdf:Description xmlns:pdfaid="http://www.aiim.org/pdfa/ns/id/" '
                       f'{angabe}<dc:creator>{GEHEIM}</dc:creator></rdf:Description></rdf:RDF></x:xmpmeta>')
    x, y = d.get_new_xref(), d.get_new_xref()
    d.update_object(x, "<</N 3>>")
    d.update_stream(x, icc)
    d.update_object(y, f"<</Type/OutputIntent/S/GTS_PDFA1/OutputConditionIdentifier({GEHEIM})"
                       f"/Info({GEHEIM})/DestOutputProfile {x} 0 R>>")
    d.xref_set_key(d.pdf_catalog(), "OutputIntents", f"[{y} 0 R]")
    return bytes(d.tobytes())


def ueberall(roh: bytes) -> str:
    with pymupdf.open(stream=roh) as d:
        return " ".join(d.xref_object(x) + ((d.xref_stream(x) or b"").decode("latin1")
                        if d.xref_is_stream(x) else "") for x in range(1, d.xref_length()))


WB = {"[FULLNAME_1]": "Beat Affligoni", "[CITY_1]": "Olten"}
fertig: dict[str, bytes] = {}

print("1. Vermerk, Farbprofil und eingebettete Schrift bleiben")
for t in "123":
    for attribut in (False, True):
        neu = pdf_maske.maskieren(archivdatei(t, profil(), attribut), WB)
        fertig[t] = neu
        with pymupdf.open(stream=neu) as dok:
            xmp = dok.get_xml_metadata()
            check(f"<pdfaid:part>{t}<" in xmp and "conformance>B<" in xmp, f"Teil {t}: Vermerk fehlt")
            check("OutputIntents" in dok.xref_object(dok.pdf_catalog()), f"Teil {t}: Farbprofil fehlt")
            check(all(f[1] != "n/a" for f in dok[0].get_fonts()), f"Teil {t}: Schrift nicht eingebettet")
            check("[FULLNAME_1]" in dok[0].get_text(), f"Teil {t}: Platzhalter fehlt")

print("2. Kein Text aus Metadaten, Farbabsicht oder Profil kommt mit")
for t, neu in fertig.items():
    check(GEHEIM not in ueberall(neu), f"Teil {t}: der Name steht noch in der Datei")
sauber = pdf_archiv._ohne_texte(profil())
check(sauber is not None and GEHEIM.encode() not in sauber and sauber[132:136] == b"desc",
      "Profil nicht geleert")
check(pdf_archiv._ohne_texte(profil()[:300]) is None, "abgeschnittenes Profil angenommen")
check(pdf_archiv._ohne_texte(GEHEIM.encode() * 100) is None, "beliebige Daten als Profil angenommen")
# Die Nachlese erlaubt nur den eigenen Vermerk, Zeichen fuer Zeichen.
check(pdf_archiv.nur_vermerk("") and not pdf_archiv.nur_vermerk(pdf_archiv._vermerk("2") + GEHEIM),
      "fremde Metadaten gelten als eigener Vermerk")
echt = pdf_archiv._vermerk
try:
    pdf_archiv._vermerk = lambda teil: echt(teil).replace("</rdf:RDF>", f"{GEHEIM}</rdf:RDF>")
    schlecht = pdf_archiv.wiederherstellen
    with pymupdf.open(stream=fertig["2"]) as dok:
        schlecht(dok, pdf_archiv.Archiv("2", None, 0))
        roh = bytes(dok.tobytes())
finally:
    pdf_archiv._vermerk = echt
try:
    pdf_maske._nachlese(roh, {"Beat Affligoni"}, set(), set())
    check(False, "Nachlese laesst fremde Metadaten durch")
except Abbruch:
    pass

gewoehnlich = pymupdf.open()
gewoehnlich.new_page().insert_text((60, 90), "Vertrag mit Beat Affligoni in Olten")
with pymupdf.open(stream=pdf_maske.maskieren(bytes(gewoehnlich.tobytes()), WB)) as dok:
    check(not dok.get_xml_metadata() and "OutputIntents" not in dok.xref_object(dok.pdf_catalog()),
          "ein gewoehnliches PDF gibt sich als PDF/A aus")

print("3. veraPDF")
programm = os.environ.get("VERAPDF", "")
if programm:
    with tempfile.TemporaryDirectory() as ordner:
        for t, neu in fertig.items():
            ziel = Path(ordner, f"{t}.pdf")
            ziel.write_bytes(neu)
            aus = subprocess.run([programm, "-f", f"{t}b", "--format", "text", "-v", str(ziel)],
                                 capture_output=True, text=True, timeout=120).stdout
            check(aus.startswith("PASS"), f"PDF/A-{t}b: {aus[:300]}")
            print("  ", aus.split()[0] if aus else "ohne Ausgabe", f"PDF/A-{t}b")
else:
    print("   ausgelassen, VERAPDF ist nicht gesetzt")

if failures:
    print(f"\n{len(failures)} Pruefung(en) fehlgeschlagen.")
    raise SystemExit(1)
print("\nPDF/A bleibt PDF/A, ohne Angaben aus dem Original.")
