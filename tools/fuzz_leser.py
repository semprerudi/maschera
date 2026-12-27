#!/usr/bin/env python3
"""Die Dokumentleser mit Zufallseingaben beschiessen (S16, seit 2.9.0).

    pip install atheris
    python3 tools/fuzz_leser.py --ziel pdf --sekunden 600
    python3 tools/fuzz_leser.py --ziel alle --sekunden 120
    python3 tools/fuzz_leser.py --ziel mail --korpus /tmp/fuzz-mail

Ein **eigener Lauf**, nicht Teil der Pruefsuite: atheris braucht Minuten
bis Stunden, und ein Fund ist eine Eingabe, keine Behauptung. Die Suite
prueft nur, dass dieses Werkzeug laeuft (`tests/test_varianten.py` Punkt 6): jeder
Saatfall geht ohne atheris einmal durch jedes Ziel.

**Was ein Fund ist.** Jede Ausnahme ausser `Abbruch`. `Abbruch` ist die
begruendete Ablehnung, die der Anwender als Satz sieht; alles andere
waere ein 500 im Dienst oder ein Absturz im Leseprozess. Dazu ein Ziel,
das eine Eingabe von `GRENZE` Bytes nicht in `ZEIT` Sekunden schafft:
das ist die Klasse, die beim PDF-Wachter schon einmal quadratisch lief.

**Was es nicht prueft.** Den Text von PDF-Dateien: den liest MuPDF in
einem eigenen Prozess, und dessen Absturz faengt `leser.py` ab. Gefuzzt
wird, was MASCHERA selbst zerlegt: der PDF-Wachter, Mail und mbox, `.msg`,
Word, HTML und die Kodierungserkennung.

Ein Fund wird als `fund-<ziel>-<hash>` in den aktuellen Ordner gelegt
(atheris: `crash-…`). Erst nachspielen, dann beheben, dann die Eingabe als
Saatfall in `SAAT` aufnehmen, damit die Suite sie behaelt.
"""
from __future__ import annotations

import argparse
import io
import sys
import time
import zipfile
from collections.abc import Callable
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))

from core.dokumente import lies_daten  # noqa: E402
from core.dokumente.docx import docx_zu_text  # noqa: E402
from core.dokumente.odf import odf_zu_text  # noqa: E402
from core.dokumente.pptx import pptx_zu_text  # noqa: E402
from core.dokumente.xlsx import xlsx_zu_text  # noqa: E402
from core.dokumente.gemeinsam import entschluessle, html_zu_text  # noqa: E402
from core.dokumente.mail import msg_zu_text  # noqa: E402
from core.dokumente.text_maske import text_maskieren  # noqa: E402
from core.dokumente.textarten import lesbar  # noqa: E402
from core.dokumente.pdf import (  # noqa: E402
    pdf_entschaerfen, pdf_verdeckter_filter)
from core.hinweise import Abbruch  # noqa: E402

# Eine Eingabe dieser Groesse muss in dieser Zeit durch sein. Grosszuegig,
# weil ein ausgelasteter Rechner langsamer ist; quadratisches Verhalten
# liegt bei 64 KB um Groessenordnungen darueber.
GRENZE = 64 * 1024
ZEIT = 5.0


def _pdf(roh: bytes) -> None:
    pdf_verdeckter_filter(roh)
    aus = pdf_entschaerfen(roh)
    if len(aus) != len(roh):
        raise AssertionError("pdf_entschaerfen hat die Laenge veraendert")


def _mail(roh: bytes) -> None:
    lies_daten(roh, "fuzz.eml")


def _mbox(roh: bytes) -> None:
    lies_daten(roh, "fuzz.mbox")


def _msg(roh: bytes) -> None:
    # Ohne OLE2-Kopf schaut `lies_daten` gar nicht hinein; der Kopf wird
    # deshalb vorangestellt, damit olefile und `msg_zu_text` arbeiten.
    msg_zu_text(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + roh)


def _docx(roh: bytes) -> None:
    docx_zu_text(roh, "fuzz.docx")


def _docx_xml(roh: bytes) -> None:
    # Ein gueltiges ZIP um zufaelliges XML: sonst scheitert fast jede
    # Eingabe schon am ZIP-Kopf, und der Absatzleser sieht nie etwas.
    puffer = io.BytesIO()
    with zipfile.ZipFile(puffer, "w") as z:
        z.writestr("[Content_Types].xml", "<Types/>")
        z.writestr("word/document.xml", roh)
    docx_zu_text(puffer.getvalue(), "fuzz.docx")


def _im_paket(teile: dict[str, str], zufall: str, roh: bytes) -> bytes:
    """Ein gueltiges Bueropaket, in dem EIN Teil aus der Zufallseingabe
    besteht; sonst scheitert fast alles schon am ZIP-Kopf."""
    puffer = io.BytesIO()
    with zipfile.ZipFile(puffer, "w") as z:
        for n, inhalt in teile.items():
            z.writestr(n, inhalt)
        z.writestr(zufall, roh)
    return puffer.getvalue()


_REL = ('<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/'
        'relationships"><Relationship Id="r1" Type="x/{typ}" Target="{ziel}"/>'
        '</Relationships>')


def _xlsx_xml(roh: bytes) -> None:
    # Seit 2.10.0 (S14): das Blatt ist zufaellig, Mappe und Beziehung echt.
    xlsx_zu_text(_im_paket({
        "_rels/.rels": _REL.format(typ="officeDocument", ziel="xl/workbook.xml"),
        "xl/workbook.xml": '<workbook xmlns:r="r"><sheets><sheet name="a" '
                           'r:id="r1"/></sheets></workbook>',
        "xl/_rels/workbook.xml.rels": _REL.format(typ="worksheet",
                                                  ziel="worksheets/s.xml"),
    }, "xl/worksheets/s.xml", roh), "fuzz.xlsx")


def _pptx_xml(roh: bytes) -> None:
    pptx_zu_text(_im_paket({
        "_rels/.rels": _REL.format(typ="officeDocument", ziel="ppt/presentation.xml"),
        "ppt/presentation.xml": '<presentation xmlns:r="r"><sldIdLst><sldId '
                                'id="256" r:id="r1"/></sldIdLst></presentation>',
        "ppt/_rels/presentation.xml.rels": _REL.format(typ="slide",
                                                       ziel="slides/s.xml"),
    }, "ppt/slides/s.xml", roh), "fuzz.pptx")


def _odf_xml(roh: bytes) -> None:
    odf_zu_text(_im_paket({}, "content.xml", roh), "fuzz.odt")


def _buero(roh: bytes) -> None:
    for f in (xlsx_zu_text, pptx_zu_text, odf_zu_text):
        try:
            f(roh)
        except Abbruch:
            pass


def _html(roh: bytes) -> None:
    html_zu_text(roh.decode("utf-8", errors="replace"))


def _text(roh: bytes) -> None:
    entschluessle(roh)
    lies_daten(roh, "fuzz.txt")


def _textarten(roh: bytes) -> None:
    # Seit 3.5.0: RTF, JSON, XML, HTML, Kalender und Kontakte.
    text = entschluessle(roh)
    for endung in (".rtf", ".json", ".xml", ".html", ".ics", ".vcf"):
        lesbar(roh, text if isinstance(text, str) else text[0], endung)


def _text_maske(roh: bytes) -> None:
    # Seit 3.5.0: maskieren im eigenen Format; der Wert steht oft in den Saatfaellen.
    for endung in (".html", ".xml", ".json", ".csv"):
        try:
            text_maskieren(roh, endung, {"[CITY_1]": "Ida", "[AGE_1]": "2", "[ORG_1]": "Z\u00fcst"})
        except Abbruch:
            pass


ZIELE: dict[str, Callable[[bytes], None]] = {
    "pdf": _pdf, "mail": _mail, "mbox": _mbox, "msg": _msg,
    "docx": _docx, "docx-xml": _docx_xml, "html": _html, "text": _text,
    "buero": _buero, "xlsx-xml": _xlsx_xml, "pptx-xml": _pptx_xml,
    "odf-xml": _odf_xml, "textarten": _textarten, "text-maske": _text_maske,
}

# Saatfaelle: kurz, je Ziel die Form, die der Leser erwartet. Die Suite
# schickt jeden durch jedes Ziel; ein Fund, der behoben ist, kommt hierher.
SAAT: list[bytes] = [
    b"",
    b"%PDF-1.7\n1 0 obj <</Filter/FlateDecode/Length 3>> stream\nxyz"
    b"\nendstream endobj\n%%EOF",
    b"%PDF-1.4\n2 0 obj <</Type/ObjStm/N 1/First 4/Filter[/AHx/LZW]"
    b"/DecodeParms[null<</Predictor 12/Columns 3>>]>>stream\n4142>"
    b"\nendstream\nendobj",
    b"From: a@b.ch\nTo: c@d.ch\nSubject: =?utf-8?b?w6Q=?=\n"
    b"Content-Type: multipart/mixed; boundary=x\n\n--x\n"
    b"Content-Type: message/rfc822\n\nFrom: e@f.ch\n\nhallo\n--x--\n",
    b"From a@b Mon Jan  1 00:00:00 2026\nSubject: eins\n\nText\n"
    b"From c@d Mon Jan  1 00:00:00 2026\nSubject: zwei\n\n>From nicht\n",
    b"<w:document xmlns:w=\"http://schemas.openxmlformats.org/"
    b"wordprocessingml/2006/main\"><w:body><w:p><w:r><w:t>Hallo</w:t>"
    b"</w:r></w:p></w:body></w:document>",
    b"<html><body><p>Gr&uuml;ezi<br>Welt</p><script>x</script>"
    b"<table><tr><td>a</td></tr></table></body></html>",
    b"\xff\xfeH\x00a\x00l\x00l\x00o\x00",
    b"\xef\xbb\xbfZ\xc3\xbcrich",
    b"Z\xfcrich caf\xe9",
    b"PK\x03\x04" + b"\x00" * 26,
    b"{\\rtf1\\ansi\\uc1 Z\\u252?st {\\*\\foo x}\\par{\\field{\\*\\fldinst x}{\\fldrslt Ida}}\\bin5 abcde}",
    b'{"a":"Z\\u00fcst","b":[1,{"c":"\\ud83d\\ude00"}],"d":"\\ud800"}',
    b"BEGIN:VCARD\r\nFN;ENCODING=QUOTED-PRINTABLE:Z=C3=BCst=\r\n x\r\nPHOTO;ENCODING=b:QUJD\r\n QUJD"
    b"\r\nADR;TYPE=HOME:;;Gasse 5;Olten;SO;4600;CH\r\nEND:VCARD",
]

# Funde von atheris, behoben in 2.9.0. Jeder hat in `tests/test_varianten.py`
# Punkt 6 sein erwartetes Ergebnis; hier stehen sie, damit jedes Ziel sie sieht.
FUNDE: dict[str, bytes] = {
    # Ein Woerterbuch als Filtername: TypeError im PDF-Waechter.
    "pdf": b'%PDF-1.4\n2 00obD\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\xaf\x00\x00\x00pe/O`jStm<</N 1/First 4/Filte'
        b'r[/AHx/LZ\xff\xff\xff\xff.4\n2 00null<</Ty#\x00\x00\x00\x00\x00\x00\x00pe/ q2/Columns 3>>]>>st'
        b'ream\n4142>\nendstream\nendobj',
    # Ein kaputter Absender: IndexError im Kopfleser der Standardbibliothek.
    "mail": b"From:.c',\x00\x00\x00\x00, :o\xfaFmra',\x00\x00\x00\x00,,=",
    # Ein kaputter Content-Type-Parameter: IndexError schon im Parser.
    "mail-kopf": b'From: a@bf- 8?w?6bQ=?=\nContent-Type: multipart/mixed; bou;'
        b';;;;;;;;;;;;;;;;;;;;;;;;;t-rt/mixed; bou;;;cfws;;c822*\n\nFr'
        b'om: e@f4ch e@f.ch\n--x-\xf7@\n',
    "mbox": b'From a@bJan  1 From \nTo:,.cdhc@\nFrom: a@b.ch\nTo:, :.c',
    # Ein ZIP-Eintrag mit UTF-8-Kennung und ungueltigem Namen.
    "docx": b"PK\x01\x02\x00\x00" + b"\xcd" * 48 + b'\xcd\xcd\x00+\x00PK\x05\x06\x00\x00\x00\x00\x00\x06\x00\x00;\x00\x00\x00\x00\x00\x00\x00-\x00(',
}
SAAT += list(FUNDE.values())


def pruefe(ziel: str, roh: bytes) -> None:
    """Eine Eingabe durch ein Ziel. Wirft, wenn sie ein Fund ist."""
    anfang = time.monotonic()
    try:
        ZIELE[ziel](roh)
    except Abbruch:
        pass
    dauer = time.monotonic() - anfang
    if len(roh) <= GRENZE and dauer > ZEIT:
        raise TimeoutError(f"{ziel}: {len(roh)} Bytes brauchten "
                           f"{dauer:.1f} s (Grenze {ZEIT} s)")


def saat_durchlaufen() -> list[str]:
    """Jeden Saatfall durch jedes Ziel, ohne atheris. Gibt die Funde zurueck."""
    funde = []
    for ziel in ZIELE:
        for i, roh in enumerate(SAAT):
            try:
                pruefe(ziel, roh)
            except Exception as fehler:  # noqa: BLE001 -- jeder Fund zaehlt
                funde.append(f"{ziel} Saat {i}: "
                             f"{type(fehler).__name__}: {fehler}")
    return funde


def main() -> int:
    teiler = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    teiler.add_argument("--ziel", choices=[*ZIELE, "alle", "saat"],
                        default="saat")
    teiler.add_argument("--sekunden", type=int, default=60)
    teiler.add_argument("--korpus", type=Path,
                        help="Ordner fuer den wachsenden Korpus")
    a = teiler.parse_args()

    if a.ziel == "saat":
        funde = saat_durchlaufen()
        for f in funde:
            print("FUND", f)
        print(f"{len(ZIELE)} Ziele x {len(SAAT)} Saatfaelle, "
              f"{len(funde)} Funde")
        return 1 if funde else 0

    try:
        import atheris  # type: ignore[import-untyped,import-not-found,unused-ignore]
    except ImportError:
        print("atheris fehlt: pip install atheris", file=sys.stderr)
        return 2

    if a.ziel == "alle":
        # Jedes Ziel in einem eigenen Prozess: atheris laesst sich in einem
        # Prozess nur einmal starten.
        import subprocess
        schlecht = 0
        for ziel in ZIELE:
            print(f"--- {ziel} ({a.sekunden} s)", flush=True)
            befehl = [sys.executable, __file__, "--ziel", ziel,
                      "--sekunden", str(a.sekunden)]
            if a.korpus:
                befehl += ["--korpus", str(a.korpus / ziel)]
            schlecht += subprocess.run(befehl, check=False).returncode != 0
        print(f"{len(ZIELE)} Ziele, {schlecht} mit Fund")
        return 1 if schlecht else 0

    ziel = a.ziel
    argumente = [sys.argv[0], f"-max_total_time={a.sekunden}",
                 f"-max_len={GRENZE}", f"-timeout={int(ZEIT) * 4}",
                 f"-artifact_prefix=fund-{ziel}-"]
    if a.korpus:
        a.korpus.mkdir(parents=True, exist_ok=True)
        for i, roh in enumerate(SAAT):
            saat = a.korpus / f"saat-{i:02d}"
            if not saat.exists():
                saat.write_bytes(roh)
        argumente.append(str(a.korpus))

    def eins(roh: bytes) -> None:
        pruefe(ziel, roh)

    # Alles, was schon geladen ist, also auch core/dokumente/.
    atheris.instrument_all()
    atheris.Setup(argumente, eins)
    atheris.Fuzz()
    return 0


if __name__ == "__main__":
    sys.exit(main())
