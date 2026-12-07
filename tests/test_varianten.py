#!/usr/bin/env python3
"""Variantengeneratoren: alle Kombinationen statt einzelner Faelle.

    python3 tests/test_varianten.py

Die Gegenpruefungen vom 27. und 28.11.2026 fanden immer wieder dieselben drei
Klassen, je in einer neuen Spielart: eine Nummer mit einem anderen Strich,
eine Mail mit einer anderen Verschachtelung, eine PDF-Schreibweise, die die
Vorpruefung nicht kannte. Jeder Befund wurde einzeln behoben und einzeln
geprueft, die Nachbarform blieb offen. Diese Pruefung erzeugt die Formen
selbst und verlangt, dass KEINE stehen bleibt.

1. Nummern: Nummernart x Trennzeichen x Etikett in vier Sprachen, jede mit
   gueltiger Pruefziffer. Danach darf im Text keine Ziffer mehr stehen.
   Geprueft wird die Musterschicht allein (`filter_text` ohne Modell): fuer
   Nummern ist sie zustaendig, das Modell ist dort Zugabe.
2. Mails: Verschachtelung x Kodierung x Zeichensatz x Textart. Der Name im
   innersten Teil muss im gelesenen Text stehen.
3. PDF: Schreibweise des Filternamens x Schluessel x Trenner x Wertform x
   Ort (Stromwoerterbuch, Inline-Bild, komprimierter Inhalt). Jede Form mit
   Brotli wird abgewiesen, dieselbe Form mit einem gewoehnlichen Filter
   nicht. In EINEM eigenen Prozess mit Zeitgrenze: haengt MuPDF, wird die
   Pruefung rot und bleibt nicht stehen.

Waechst eine Klasse um eine Spielart, gehoert sie in den Generator, nicht als
Einzelfall in eine andere Datei. Alle Namen und Nummern sind erfunden.
"""
from __future__ import annotations

import base64
import itertools
import json
import quopri
import random
import re
import subprocess
import sys
import tempfile
import zlib
from email import message_from_bytes, policy
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(WURZEL), str(WURZEL / "tools")]

from core.inference import filter_text
from dokumente import mail_zu_text
from packs import load_pack
from packs.ch.validators import checksums as C

failures: list[str] = []


def check(ok: bool, msg: str) -> None:
    if not ok:
        failures.append(msg)
        if len(failures) <= 25:
            print(f"   FEHL {msg}")


# ---------------------------------------------------------------------------
print("1. Nummern: jede Art, jedes Trennzeichen, vier Sprachen")
# ---------------------------------------------------------------------------
PACK = load_pack("ch")
STRICHE = ["‐", "‑", "‒", "–", "—", "―"]
LEER = [" ", " ", " "]
ALLE = ["", ".", "-", "/"] + LEER + STRICHE


def _iban(bban: str) -> str:
    n = int("".join(str(int(c, 36)) for c in bban + "CH00"))
    return f"CH{98 - n % 97:02d}{bban}"


def _gruppen(wert: str, laengen: list[int]) -> list[str]:
    teile, i = [], 0
    for n in laengen:
        teile.append(wert[i:i + n])
        i += n
    return [t for t in teile if t]


_ahv = "756921707698"
_ahv += str(C.ean13(_ahv))
_uid = "11628171"
_uid += str(C.uid_check_digit(_uid))
_gln = "760100000000"
_gln += str(C.ean13(_gln))
_qr = "21000000000313947143000901"
_qr += str(C.mod10_recursive(_qr))
_visa = "411111111111111"
_visa += str(C.luhn_check_digit(_visa))
_amex = "37828224631000"
_amex += str(C.luhn_check_digit(_amex))
_ib = _iban("00762011623852957")
# Eine AHV-Nummer mit Tippfehler in der Pruefziffer ist weiter eine
# AHV-Nummer: mit Etikett wird sie maskiert (Gesamtanalyse 1.12.2026, lokaler
# Pruefer G9). Die Achse «Pruefziffer falsch» laeuft durch alle Trenner.
_ahv_falsch = _ahv[:-1] + str((int(_ahv[-1]) + 1) % 10)
check(not C.is_valid_ahvn13(_ahv_falsch), "Generator: falsche AHV-Pruefziffer ist gueltig")
for _gueltig, _was in ((C.is_valid_ahvn13(_ahv), "AHV"), (C.is_valid_uid("CHE" + _uid), "UID"),
                       (C.is_valid_gln(_gln), "GLN"), (C.is_valid_qr_reference(_qr), "QR"),
                       (C.is_valid_creditcard(_visa), "Visa"), (C.is_valid_creditcard(_amex), "Amex"),
                       (C.is_valid_iban(_ib), "IBAN")):
    check(_gueltig, f"Generator: {_was} ohne gueltige Pruefziffer")

# (Etiketten de/fr/it/en, Wert, Gruppen, Vorsatz, Trennzeichen)
# Je Art nur Trenner, die in echten Dokumenten vorkommen: ein Schraegstrich
# steht in AHV- und Telefonnummern, in einer UID oder QR-Referenz nicht.
NUMMERN = [
    (("AHV-Nr.", "No AVS", "N. AVS", "AHV no."), _ahv, [3, 4, 4, 2], "", ALLE),
    (("AHV-Nr.", "No AVS", "N. AVS", "AHV no."), _ahv_falsch, [3, 4, 4, 2], "", ALLE),
    (("UID", "IDE", "IDI", "UID"), _uid, [3, 3, 3], "CHE", ["", ".", "-"] + LEER + STRICHE),
    (("IBAN", "IBAN", "IBAN", "IBAN"), _ib, [4, 4, 4, 4, 4, 1], "", ALLE),
    (("GLN", "numéro GLN", "numero GLN", "GLN"), _gln, [4, 4, 4, 1], "",
     ["", ".", "-"] + LEER + STRICHE),
    (("GLN", "numéro GLN", "numero GLN", "GLN"), _gln, [3, 4, 4, 2], "",
     [".", "-"] + LEER + STRICHE),
    (("Referenz", "Référence", "Riferimento", "Reference"), _qr, [2, 5, 5, 5, 5, 5], "",
     ["", ".", "-"] + LEER + STRICHE),
    (("Karte", "Carte", "Carta", "Card"), _visa, [4, 4, 4, 4], "", ["", ".", "-"] + LEER + STRICHE),
    (("Karte", "Carte", "Carta", "Card"), _amex, [4, 6, 5], "", ["", "-"] + LEER + STRICHE),
    (("Tel.", "Tél.", "Tel.", "Phone"), "0445001234", [3, 3, 2, 2], "", ALLE),
    (("Tel.", "Tél.", "Tel.", "Phone"), "41445001234", [2, 2, 3, 2, 2], "+", ALLE),
    (("Tel.", "Tél.", "Tel.", "Phone"), "0041445001234", [4, 2, 3, 2, 2], "", ALLE),
    (("Tel.", "Tél.", "Tel.", "Phone"), "41445001234", [2, 2, 3, 2, 2], "+(0)", ALLE),
]
SAETZE = ("{e} {v} bitte prüfen.", "{e} : {v}, merci.", "{e}: {v} grazie.", "{e} {v} please.")
_PH = re.compile(r"\[[A-Za-z][A-Za-z0-9_]*_\d+[a-z]*\]")
_n1 = 0
for etiketten, wert, laengen, vorn, trenner in NUMMERN:
    for s in trenner:
        teile = _gruppen(wert, laengen)
        if vorn == "CHE":
            v = "CHE" + ("-" if s in ("", ".") else s) + s.join(teile)
        elif vorn == "+(0)":
            v = "+" + teile[0] + s + "(0)" + s.join(teile[1:])
        else:
            v = vorn + s.join(teile)
        for etikett, satz in zip(etiketten, SAETZE, strict=True):
            text = satz.format(e=etikett, v=v)
            maskiert = filter_text(text, PACK, None).masked
            _n1 += 1
            # Ohne den Wert in der Meldung: auch erfundene Karten- und
            # Kontonummern gehoeren nicht ins Protokoll (CodeQL
            # py/clear-text-logging-sensitive-data). Art, Etikett und Trenner
            # genuegen, um die Form nachzubauen.
            rest = len(re.findall(r"\d", _PH.sub("", maskiert)))
            check(rest == 0, f"Nummer {etikett} (Gruppen {laengen}, Vorsatz {vorn!r}) "
                             f"mit Trenner {s!r}: {rest} Ziffern im Klartext")
if not failures:
    print(f"   OK   {_n1} Formen, keine Ziffer im Klartext")

# ---------------------------------------------------------------------------
print("2. Mails: Verschachtelung, Kodierung, Zeichensatz, Textart")
# ---------------------------------------------------------------------------
_vor2 = len(failures)
NAME = "Erfunden Brülhart-Müller"


def _blatt(art: str, kodierung: str, zeichensatz: str) -> bytes:
    if art == "text/html":
        rumpf = f"<html><body><p>Grüezi {NAME}</p></body></html>"
    else:
        rumpf = f"Grüezi {NAME}"
    roh = rumpf.encode(zeichensatz)
    if kodierung == "base64":
        nutz = base64.encodebytes(roh)
    elif kodierung == "quoted-printable":
        nutz = quopri.encodestring(roh)
    else:
        nutz = roh
        kodierung = "8bit"
    return (f"Content-Type: {art}; charset={zeichensatz}\r\n"
            f"Content-Transfer-Encoding: {kodierung}\r\n\r\n").encode() + nutz + b"\r\n"


def _huelle(innen: bytes, art: str, nr: int) -> bytes:
    grenze = f"G{nr}".encode()
    if art == "message/rfc822":
        return (b"Content-Type: message/rfc822\r\n\r\n"
                b"From: innen@beispiel.example\r\nSubject: weiter\r\n" + innen)
    vorher = b""
    if art == "multipart/alternative":
        vorher = (b"--" + grenze + b"\r\nContent-Type: text/plain; charset=us-ascii\r\n\r\n"
                  b"Siehe HTML\r\n")
    if art == "multipart/related":
        nach = (b"--" + grenze + b"\r\nContent-Type: image/png\r\nContent-Transfer-Encoding: base64\r\n\r\n"
                b"iVBORw0K\r\n")
    else:
        nach = b""
    return (f"Content-Type: {art}; boundary={grenze.decode()}\r\n\r\n".encode() + vorher
            + b"--" + grenze + b"\r\n" + innen + nach + b"--" + grenze + b"--\r\n")


HUELLEN = ["multipart/mixed", "multipart/alternative", "multipart/related", "message/rfc822"]
_n2 = 0
for tiefe in range(0, 3):
    for kette in itertools.product(HUELLEN, repeat=tiefe):
        for art, kodierung, zeichensatz in itertools.product(
                ("text/plain", "text/html"), ("8bit", "base64", "quoted-printable"),
                ("utf-8", "iso-8859-1")):
            teil = _blatt(art, kodierung, zeichensatz)
            for i, h in enumerate(reversed(kette)):
                teil = _huelle(teil, h, i)
            roh = b"From: aussen@beispiel.example\r\nSubject: Probe\r\nMIME-Version: 1.0\r\n" + teil
            _n2 += 1
            try:
                text, _ = mail_zu_text(message_from_bytes(roh, policy=policy.default))
            except Exception as e:  # noqa: BLE001
                check(False, f"Mail {kette} {art} {kodierung} {zeichensatz}: {type(e).__name__}")
                continue
            check(NAME in text, f"Mail {' > '.join(kette) or 'flach'} {art} {kodierung} "
                                f"{zeichensatz}: Name fehlt in {text[:80]!r}")
if len(failures) == _vor2:
    print(f"   OK   {_n2} Mails, der Name steht jedes Mal im Text")

# ---------------------------------------------------------------------------
print("3. PDF: jede Schreibweise des Brotli-Filters wird abgewiesen")
# ---------------------------------------------------------------------------
_vor3 = len(failures)
KAPUTT = b"\x1b\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff\xff"
KOPF = [b"<</Type/Catalog/Pages 2 0 R>>",
        b"<</Type/Pages/Kids[3 0 R]/Count 1>>",
        b"<</Type/Page/Parent 2 0 R/MediaBox[0 0 300 100]/Contents 4 0 R"
        b"/Resources<</Font<</F1 <</Type/Font/Subtype/Type1/BaseFont/Helvetica>>>>>>>>"]
TEXT = b"BT /F1 14 Tf 10 50 Td (Gesund) Tj ET"


def _pdf(objekte: list[bytes]) -> bytes:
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


def _strom(d: bytes, c: bytes) -> bytes:
    return b"<<" + d + b"/Length %d>>\nstream\n" % len(c) + c + b"\nendstream"


def _hex_varianten(name: str) -> list[bytes]:
    """Der Name selbst, jede Stelle einzeln als #xx (gross und klein), ganz."""
    aus = {name.encode()}
    for i, z in enumerate(name):
        for fmt in ("#%02X", "#%02x"):
            aus.add((name[:i] + fmt % ord(z) + name[i + 1:]).encode())
    aus.add("".join("#%02X" % ord(z) for z in name).encode())
    return sorted(aus)


NAMEN = _hex_varianten("BrotliDecode") + _hex_varianten("Br")
GEWOEHNLICH = [b"FlateDecode", b"Fl", b"Fl#61teDecode"]
SCHLUESSEL_STROM = [b"/Filter", b"/Filt#65r", b"/#46ilter", b"/F"]
SCHLUESSEL_BILD = [b"/F", b"/Filter", b"/#46"]
TRENNER = [b"", b" ", b"\n", b"\r", b"\r\n", b"\t", b"\x0c", b"\x00", b" %c\n", b"%(\r"]
WERTE = [b"/{n}", b"[/{n}]", b"[ /{n} ]", b"[/FlateDecode /{n}]", b"[null /{n}]", b"[/AHx/{n}]"]
ORTE = ("strom", "bild", "bild_flate")


def _probe(ort: str, schluessel: bytes, trenner: bytes, wert: bytes, name: bytes) -> bytes:
    filter_ = schluessel + trenner + wert.replace(b"{n}", name)
    if ort == "strom":
        return _pdf(KOPF + [_strom(filter_, KAPUTT)])
    bild = (TEXT + b" q 9 0 0 9 0 0 cm BI /W 4 /H 4 /BPC 8 /CS /G " + filter_
            + b" ID " + KAPUTT + b" EI Q")
    if ort == "bild":
        return _pdf(KOPF + [_strom(b"", bild)])
    return _pdf(KOPF + [_strom(b"/Filter/FlateDecode", zlib.compress(bild))])


# Erst jede Achse einzeln von einem Grundfall aus, dann eine feste Stichprobe
# des Kreuzprodukts: das ganze waeren ueber 20 000 Dateien.
_faelle: list[tuple[str, bytes, bytes, bytes, bytes]] = []
for ort in ORTE:
    schl = SCHLUESSEL_STROM if ort == "strom" else SCHLUESSEL_BILD
    for n in NAMEN:
        _faelle.append((ort, schl[0], b"", WERTE[0], n))
    for s in schl:
        for t in TRENNER:
            for w in WERTE:
                _faelle.append((ort, s, t, w, b"Br"))
_zufall = random.Random(20261128)
for _ in range(300):
    ort = _zufall.choice(ORTE)
    schl = SCHLUESSEL_STROM if ort == "strom" else SCHLUESSEL_BILD
    _faelle.append((ort, _zufall.choice(schl), _zufall.choice(TRENNER),
                    _zufall.choice(WERTE), _zufall.choice(NAMEN)))
_faelle = list(dict.fromkeys(_faelle))
# Gegenprobe: dieselben Formen mit einem gewoehnlichen Filter bleiben lesbar.
_gegen = [(o, s, t, w, n) for (o, s, t, w, _) in _faelle[::7] for n in GEWOEHNLICH[:1]]

_LAUF = r'''
import json, sys
sys.path[:0] = [".", "tools"]
import pymupdf
from core.hinweise import Abbruch
from dokumente import pdf_entschaerfen, pdf_verdeckter_filter, pdf_pruefen
aus = []
for pfad in sys.argv[1:]:
    roh = open(pfad, "rb").read()
    try:
        if pdf_verdeckter_filter(roh):
            aus.append("pdf_brotli"); continue
        dok = pymupdf.open(stream=pdf_entschaerfen(roh), filetype="pdf")
        try:
            pdf_pruefen(dok)
            "".join(s.get_text() for s in dok)
        finally:
            dok.close()
        aus.append("gelesen")
    except Abbruch as e:
        aus.append(e.schluessel or "abbruch")
    except Exception as e:
        aus.append("fehler:" + type(e).__name__)
print(json.dumps(aus))
'''

with tempfile.TemporaryDirectory() as _ordner:
    pfade, soll = [], []
    for i, (ort, s, t, w, n) in enumerate(_faelle + _gegen):
        p = Path(_ordner) / f"v{i}.pdf"
        p.write_bytes(_probe(ort, s, t, w, n))
        pfade.append(str(p))
        soll.append(i < len(_faelle))
    try:
        lauf = subprocess.run([sys.executable, "-c", _LAUF, *pfade], cwd=WURZEL,
                              capture_output=True, text=True, timeout=300)
        ergebnis = json.loads(lauf.stdout.strip().splitlines()[-1])
    except subprocess.TimeoutExpired:
        check(False, "PDF-Varianten: Zeitgrenze, eine Form erreicht den Decoder")
        ergebnis = []
    except (ValueError, IndexError):
        check(False, f"PDF-Varianten: kein Ergebnis: {lauf.stderr[-300:]!r}")
        ergebnis = []
    for (ort, s, t, w, n), brotli, aus in zip(_faelle + _gegen, soll, ergebnis, strict=True):
        form = f"{ort} {s.decode()}{t!r}{w.replace(b'{n}', n).decode()}"
        if brotli:
            check(aus == "pdf_brotli", f"PDF nicht abgewiesen: {form} -> {aus}")
        else:
            check(aus != "pdf_brotli", f"PDF faelschlich abgewiesen: {form}")
if len(failures) == _vor3:
    print(f"   OK   {len(_faelle)} Brotli-Formen abgewiesen, {len(_gegen)} gewoehnliche gelesen")

print("4. Aktenzeichen: jede Form, jedes Etikett, jeder Trenner, vier Sprachen")
# ---------------------------------------------------------------------------
# Rueckmeldung 2.12.2026: von «526.4-1441/3/2/1» blieben die Ziffern stehen,
# maskiert waren nur Strich und Schraegstrich. Gemessen OHNE Modell: das
# Muster mit Etikett muss allein tragen.
AKTEN = ["526.4-1441/3/2/1", "VB.2026.00412", "1C_123/2026", "2026/1441-B",
         "A-12/2025", "SB.2024.123-4", "52.2026.7", "4A_77/2026", "7"]
ETIKETTEN_AZ = ("Aktenzeichen", "Az.", "Geschäftsnummer", "Dossier-Nr.", "Fall-Nr.",
                "Unser Zeichen", "N° de dossier", "numéro de procédure",
                "numero d'incarto", "numero di pratica", "case number", "file number")
TRENNER_AZ = (": ", ":\n", " ", " : ", ":  ")
_n4 = 0
for _wert in AKTEN:
    for _et in ETIKETTEN_AZ:
        for _tr in TRENNER_AZ:
            _text = f"{_et}{_tr}{_wert}\nTraktanden"
            _m = filter_text(_text, PACK, None).masked
            _n4 += 1
            _rest = len(re.findall(r"\d", _PH.sub("", _m)))
            check(_rest == 0, f"Aktenzeichen hinter {_et!r} mit Trenner {_tr!r}: "
                              f"{_rest} Ziffern im Klartext")
# Gegenprobe: ein Datum weiter hinten im Satz bleibt ein Datum.
_m = filter_text("Aktenzeichen bitte bis 15.12.2026 nennen", PACK, None).masked
check("[CASE_ID" not in _m, f"Datum als Aktenzeichen: {_m!r}")
if not failures:
    print(f"   OK   {_n4} Formen, keine Ziffer im Klartext; Datum bleibt Datum")

print()
if failures:
    print(f"{len(failures)} Pruefung(en) fehlgeschlagen.")
    raise SystemExit(1)
print("Varianten in Ordnung.")
