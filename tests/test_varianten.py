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
1b. Unsichtbare Zeichen x Nummernart x Stelle, in der Textform.
2. Mails: Verschachtelung x Kodierung x Zeichensatz x Textart. Der Name im
   innersten Teil muss im gelesenen Text stehen.
3. PDF: Schreibweise des Filternamens x Schluessel x Trenner x Wertform x
   Ort (Stromwoerterbuch, Inline-Bild, komprimierter Inhalt). Jede Form mit
   Brotli wird abgewiesen, dieselbe Form mit einem gewoehnlichen Filter
   nicht. In EINEM eigenen Prozess mit Zeitgrenze: haengt MuPDF, wird die
   Pruefung rot und bleibt nicht stehen.
4. Aktenzeichen: Form x Etikett x Trenner in vier Sprachen.
5. PDF-Stroeme: Kodierung x Praediktor x Vorspann x Benennung. Ein
   Objektstrom mit Brotli-Namen wird abgewiesen, wie immer er gepackt ist;
   ein Strom, den die Wache nicht sicher gleich liest wie MuPDF, ebenso.
   Gewoehnliche Bilder bleiben lesbar. Dazu ein Abgleich mit MuPDF selbst:
   zufaellige Filterketten, die Wache muss Byte fuer Byte dasselbe lesen.
6. Fuzzer: jeder Saatfall aus `tools/fuzz_leser.py` geht ohne fremde
   Ausnahme durch jeden Leser; jeder Fund von atheris hat sein Ergebnis.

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
from core.textform import absaetze_straffen, straffen_mit_karte, wert_spannen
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

print("1b. Unsichtbare Zeichen in Nummern, an jeder Stelle")
# Bis 3.0.0 genuegte ein weiches Trennzeichen aus Word oder ein
# Richtungszeichen aus Windows, und die ganze Nummer blieb stehen. Entfernt
# wird es in der Textform, vor jedem Muster (`core/textform.py`).
_vor1b = len(failures)
UNSICHTBAR = ["\u00ad", "\u200b", "\u200c", "\u200d", "\u200e", "\u200f", "\u202a", "\u202c",
              "\u2060", "\u2066", "\u2069", "\ufeff", "\U000e0041"]
_n1b = 0
for etiketten, wert, laengen, vorn, _ in NUMMERN:
    v = {"CHE": "CHE-", "+(0)": "+"}.get(vorn, vorn) + " ".join(_gruppen(wert, laengen))
    text = SAETZE[0].format(e=etiketten[0], v=v)
    ab = text.index(v)
    for u in UNSICHTBAR:
        for i in (ab, ab + 1, ab + len(v) // 2, ab + len(v) - 1, ab + len(v)):
            _n1b += 1
            roh = text[:i] + u + text[i:]
            glatt = absaetze_straffen(roh)
            check(glatt == text, f"U+{ord(u):04X} bleibt im Text ({etiketten[0]}, Stelle {i - ab})")
            _g, _q = straffen_mit_karte(roh)
            check(_g == glatt and all(roh[q] == c for c, q in zip(_g, _q, strict=True)),
                  f"U+{ord(u):04X}: die Karte zeigt auf andere Zeichen")
            # Ohne die Nummer in der Meldung, wie oben.
            _sp = wert_spannen(roh, {"[X_1]": v}, leerraum=True)
            check(len(_sp) == 1 and v == absaetze_straffen(roh[_sp[0][0]:_sp[0][1]]),
                  f"U+{ord(u):04X}: Wert in der Datei nicht gefunden ({etiketten[0]})")
for _emoji in ("👨\u200d👩\u200d👧", "می\u200cخواهم"):
    check(absaetze_straffen(_emoji) == _emoji, "ein Verbinder mit Bedeutung wurde entfernt")
if len(failures) == _vor1b:
    print(f"   OK   {_n1b} Formen, Emojis und Persisch unveraendert")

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
from dokumente import pdf_oeffnen
aus = []
for pfad in sys.argv[1:]:
    roh = open(pfad, "rb").read()
    try:
        # Der Weg des Programms, seit 3.1.0 einer fuer Lesen und Schwaerzen.
        dok, _, _ = pdf_oeffnen(roh)
        try:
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

print("5. PDF-Stroeme: jede Packart wird gelesen wie von MuPDF")
# ---------------------------------------------------------------------------
# Gegenpruefung 7.12.2026 (O8-G6): der PNG-Praediktor kannte Paeth nicht, und
# ein Strom, der sich nicht auspacken liess, galt als harmlos. Beim Beheben
# gemessen (8.12.2026): ein Objektstrom, der mit einem Kommentar beginnt, lief
# ebenso durch; MuPDF ueberliest den Kommentar.
_vor5 = len(failures)
from core.dokumente.pdf import (
    _strom_auspacken, _stromwoerterbuch, pdf_verdeckter_filter)


def _png(roh: bytes, breite: int, bpp: int, arten: list[int]) -> bytes:
    """PNG-Praediktor rueckwaerts: Zeile fuer Zeile Rest statt Wert."""
    aus, vorher = bytearray(), bytes(breite)
    for k, a in enumerate(range(0, len(roh), breite)):
        z = roh[a:a + breite].ljust(breite, b" ")
        art = arten[k % len(arten)]
        rest = bytearray([art])
        for x in range(breite):
            li = z[x - bpp] if x >= bpp else 0
            ob, lo = vorher[x], (vorher[x - bpp] if x >= bpp else 0)
            if art == 4:
                p = li + ob - lo
                pa, pb, pc = abs(p - li), abs(p - ob), abs(p - lo)
                vor = li if pa <= pb and pa <= pc else ob if pb <= pc else lo
            else:
                vor = (0, li, ob, (li + ob) // 2)[art]
            rest.append((z[x] - vor) & 255)
        aus += rest
        vorher = z
    return bytes(aus)


def _lzw_packen(roh: bytes) -> bytes:
    tab, naechst, w, codes, s_ = {bytes([i]): i for i in range(256)}, 258, 9, [(256, 9)], b""
    for c in roh:
        sc = s_ + bytes([c])
        if sc in tab:
            s_ = sc
            continue
        codes.append((tab[s_], w))
        tab[sc], naechst = naechst, naechst + 1
        if naechst + 1 > (1 << w) and w < 12:
            w += 1
        s_ = bytes([c])
    codes += [(tab[s_], w)] if s_ else []
    codes.append((257, w))
    bits = n = 0
    aus = bytearray()
    for code, b in codes:
        bits, n = (bits << b) | code, n + b
        while n >= 8:
            n -= 8
            aus.append((bits >> n) & 255)
    return bytes(aus + (bytes([(bits << (8 - n)) & 255]) if n else b""))


def _lauf_packen(roh: bytes) -> bytes:
    aus = bytearray()
    for i in range(0, len(roh), 100):
        aus += bytes([len(roh[i:i + 100]) - 1]) + roh[i:i + 100]
    return bytes(aus + b"\x80")


def _packarten(inhalt: bytes) -> list[tuple[str, bytes, bytes]]:
    """(Name, Woerterbuchteil, Daten): jede Art, wie MuPDF sie liest."""
    p15 = b"/DecodeParms<</Predictor 15/Columns 8>>"
    p15c = b"/DecodeParms<</Predictor 15/Colors 3/Columns 4>>"
    arten = [("Flate", b"/Filter/FlateDecode", zlib.compress(inhalt)),
             ("LZW", b"/Filter/LZWDecode", _lzw_packen(inhalt)),
             ("RunLength", b"/Filter/RL", _lauf_packen(inhalt)),
             ("ASCIIHex", b"/Filter/AHx", inhalt.hex().encode() + b">"),
             ("ASCII85+Flate", b"/Filter[/A85/Fl]",
              base64.a85encode(zlib.compress(inhalt), adobe=True)[2:]),
             ("Flate TIFF", b"/Filter/Fl/DecodeParms<</Predictor 2/Colors 3/Columns 5>>",
              zlib.compress(bytes((inhalt[i] - (inhalt[i - 3] if i % 15 >= 3 else 0)) & 255
                                  for i in range(len(inhalt))) if len(inhalt) % 15 == 0
                            else b""))]
    for art in range(5):
        arten.append((f"Flate PNG {art}", b"/Filter/FlateDecode" + p15,
                      zlib.compress(_png(inhalt, 8, 1, [art]))))
    arten.append(("Flate PNG gemischt 3 Farben", b"/Filter/Fl" + p15c,
                  zlib.compress(_png(inhalt, 12, 3, [4, 3, 1, 2, 0]))))
    arten.append(("LZW PNG Paeth", b"/Filter/LZW" + p15,
                  _lzw_packen(_png(inhalt, 8, 1, [4]))))
    return [a for a in arten if a[2]]


def _einzelstrom(woerterbuch: bytes, daten: bytes) -> bytes:
    return (b"%PDF-1.7\n5 0 obj\n<<" + woerterbuch + b"/Length %d>>\nstream\n" % len(daten)
            + daten + b"\nendstream\nendobj\n")


_n5 = 0
for vorspann in (b"", b"%c\n", b"  \r\n%kommentar\r\n\x00"):
    for typ in (b"/Type/ObjStm/N 1/First %d", b"/N 1/First %d"):
        for marke, brotli in ((b"/Br", True), (b"/BrotliDecode", True), (b"/Xy", False)):
            obj = b"<</Filter" + marke + b">>"
            inhalt = vorspann + b"10 0 " + obj
            inhalt += b" " * (-len(inhalt) % 120)
            for name, wb, daten in _packarten(inhalt):
                _n5 += 1
                roh = _einzelstrom(typ % (len(vorspann) + 5) + wb, daten)
                aus = pdf_verdeckter_filter(roh)
                form = f"{name}, Vorspann {vorspann!r}, {typ[:12].decode()}, {marke.decode()}"
                # Ein Strom, der sich `/Type/ObjStm` nennt, muss blosses Flate
                # sein, sonst wird er immer abgewiesen (strengere Regel seit
                # 31.10.2026: echte Objektstroeme brauchen nichts anderes).
                if brotli or (typ.startswith(b"/Type") and name != "Flate"):
                    check(aus, f"PDF-Strom nicht abgewiesen: {form}")
                else:
                    check(not aus, f"PDF-Strom faelschlich abgewiesen: {form}")

# Unlesbar heisst abweisen: wo die Wache nicht sicher gleich liest wie MuPDF.
_z = zlib.compress(b"\x07" + b"10 0 /Br")
for wb, daten, warum in (
        (b"/Filter/Fl/DecodeParms<</Predictor 12/Columns 8>>", _z, "PNG-Zeilenart 7"),
        (b"/Filter/Fl/DecodeParms<</Predictor 2/BitsPerComponent 4/Columns 16>>",
         zlib.compress(b"10 0 /Br"), "TIFF mit 4 Bit"),
        (b"/Filter/Fl/DecodeParms 9 0 R", zlib.compress(b"10 0 /Br"), "Parameter als Verweis"),
        (b"/Filter/Fl/DecodeParms<</Predictor 9 0 R/Columns 8>>", _z, "Praediktor als Verweis"),
        (b"/Filter[/Fl 9 0 R]", zlib.compress(b"10 0 /Br"), "Filter als Verweis im Array")):
    _n5 += 1
    check(pdf_verdeckter_filter(_einzelstrom(wb, daten)), f"Unlesbarer Strom durchgelassen: {warum}")

# Gegenprobe: gewoehnliche Bilder. DCT und CCITT tragen Parameter, die die
# Wache nicht auswertet; ein farbiges PNG-Bild mit Paeth, auch eines, das mit
# einer Ziffer oder lauter Nullbytes beginnt, wird gelesen und durchgelassen.
_bild = bytes(random.Random(5).randrange(256) for _ in range(60 * 3 * 20))
for wb, daten, warum in (
        (b"/Subtype/Image/Filter/DCTDecode/DecodeParms<</ColorTransform 0>>",
         b"\xff\xd8\xff\xe0" + _bild[:200], "DCT mit Parametern"),
        (b"/Subtype/Image/Filter/CCITTFaxDecode/DecodeParms<</K -1/Columns 60>>",
         _bild[:300], "CCITT mit Parametern"),
        (b"/Subtype/Image/Filter/Fl/DecodeParms<</Predictor 15/Colors 3/Columns 60>>",
         zlib.compress(_png(_bild, 180, 3, [4, 1, 2, 3, 0])), "PNG-Bild, Paeth gemischt"),
        (b"/Subtype/Image/Filter/Fl/DecodeParms<</Predictor 15/Colors 3/Columns 60>>",
         zlib.compress(_png(b"5" * 1800 + _bild, 180, 3, [4])), "PNG-Bild, beginnt mit 5555"),
        (b"/Subtype/Image/Filter/Fl/DecodeParms<</Predictor 15/Colors 3/Columns 60>>",
         zlib.compress(_png(bytes(1800) + _bild, 180, 3, [4])), "PNG-Bild, schwarzer Kopf")):
    check(not pdf_verdeckter_filter(_einzelstrom(wb, daten)), f"Gewoehnliches Bild abgewiesen: {warum}")

# Abgleich mit MuPDF: zufaellige Ketten, die Wache liest Byte fuer Byte gleich.
_ABGLEICH = r"""
import json, sys
import pymupdf
pymupdf.TOOLS.mupdf_display_errors(False)
aus = []
for pfad in sys.argv[1:]:
    aus.append(pymupdf.open(pfad).xref_stream(1).hex())
print(json.dumps(aus))
"""
_zufall5 = random.Random(20261208)
_ketten = []
for _ in range(120):
    farben = _zufall5.choice([1, 2, 3, 4])
    tiefe = _zufall5.choice([8, 8, 1, 2, 4, 16])
    spalten = _zufall5.randint(1, 30)
    pred = _zufall5.choice([None, 2, 10, 11, 12, 13, 14, 15])
    if pred == 2:
        tiefe = 8
    breite = (farben * tiefe * spalten + 7) // 8
    zeilen = _zufall5.randint(1, 12)
    if pred and pred >= 10:
        roh = b"".join(bytes([_zufall5.randint(0, 4)])
                       + bytes(_zufall5.randrange(256) for _ in range(breite))
                       for _ in range(zeilen))
    else:
        roh = bytes(_zufall5.randrange(256) for _ in range(breite * zeilen))
    haupt = _zufall5.choice([b"Fl", b"LZW"])
    daten = zlib.compress(roh) if haupt == b"Fl" else _lzw_packen(roh)
    par = (b"<</Predictor %d/Colors %d/BitsPerComponent %d/Columns %d>>"
           % (pred, farben, tiefe, spalten)) if pred else b"null"
    filter_, params = [haupt], [par]
    for vor in _zufall5.choice([[], [b"AHx"], [b"A85"], [b"RL"], [b"A85", b"RL"]]):
        daten = {b"AHx": lambda x: x.hex().encode() + b">",
                 b"A85": lambda x: base64.a85encode(x, adobe=True)[2:],
                 b"RL": _lauf_packen}[vor](daten)
        filter_.insert(0, vor)
        params.insert(0, b"null")
    form = _zufall5.random()
    if len(filter_) == 1 and form < 0.4:
        wb = b"/Filter/" + haupt + b"/DecodeParms " + par
    elif len(filter_) == 1 and form < 0.6:
        # Gemessen: ein Woerterbuch zu einem Filter-Array gilt bei MuPDF nicht.
        wb = b"/Filter[/" + haupt + b"]/DecodeParms " + par
    else:
        wb = (b"/Filter[" + b" ".join(b"/" + f for f in filter_) + b"]/DecodeParms["
              + b" ".join(params) + b"]")
    roh_pdf = (b"%PDF-1.7\n1 0 obj\n<<" + wb + b"/Length %d>>stream\n" % len(daten)
               + daten + b"\nendstream\nendobj\n")
    _ketten.append((wb, roh_pdf))
with tempfile.TemporaryDirectory() as _ordner5:
    pfade = []
    for i, (_, r) in enumerate(_ketten):
        (Path(_ordner5) / f"k{i}.pdf").write_bytes(r)
        pfade.append(str(Path(_ordner5) / f"k{i}.pdf"))
    try:
        lauf = subprocess.run([sys.executable, "-c", _ABGLEICH, *pfade], cwd=WURZEL,
                              capture_output=True, text=True, timeout=120)
        mupdf = [bytes.fromhex(h) for h in json.loads(lauf.stdout.strip().splitlines()[-1])]
    except (subprocess.TimeoutExpired, ValueError, IndexError):
        check(False, "Abgleich mit MuPDF: kein Ergebnis")
        mupdf = []
    for (wb, r), mu in zip(_ketten, mupdf, strict=False):
        s_ = r.index(b"stream\n")
        kopf = _stromwoerterbuch(r, s_)
        wir = None if kopf is None else _strom_auspacken(
            kopf, r[s_ + 7:r.index(b"\nendstream")])
        # MuPDF liest ein LZW-Ende ohne vollen Code als ein Byte 0xff mehr;
        # ein Byte kann keinen Namen verstecken.
        gleich = wir is not None and (wir == mu or (mu[:-1] == wir and mu[-1:] == b"\xff"))
        check(gleich, f"Liest anders als MuPDF: {wb.decode()} "
                      f"({None if wir is None else len(wir)} statt {len(mu)} Bytes)")
    check(len(mupdf) == len(_ketten), f"Abgleich: {len(mupdf)} von {len(_ketten)} gelesen")
if len(failures) == _vor5:
    print(f"   OK   {_n5} Packarten geprueft, 5 gewoehnliche Bilder gelesen, "
          f"{len(_ketten)} Ketten lesen gleich wie MuPDF")

# ---------------------------------------------------------------------------
print("6. Fuzzer: Saatfaelle und Funde aus tools/fuzz_leser.py")
# ---------------------------------------------------------------------------
# S16 (8.12.2026): atheris fand in einer Minute je Leser vier Eingaben, die
# eine fremde Ausnahme warfen. Der Dienst lehnte sie ab, aber aus Zufall:
# `begruendet` macht aus jeder fremden Ausnahme «Datei nicht lesbar». Hier
# steht je Fund, was stattdessen geschehen muss, und dass das Werkzeug
# selbst ohne atheris laeuft.
_vor6 = len(failures)
import fuzz_leser
from core.dokumente import lies_daten
from core.dokumente.docx import docx_zu_text
from core.dokumente.mail import msg_zu_text
from core.hinweise import Abbruch

for _f in fuzz_leser.saat_durchlaufen():
    check(False, f"Fuzzer-Saat: {_f}")
check(pdf_verdeckter_filter(fuzz_leser.FUNDE["pdf"]),
      "PDF mit Woerterbuch als Filtername wird nicht abgewiesen")
# Der kaputte Absender bleibt im Text, damit die Maskierung ihn sieht.
_t6 = lies_daten(fuzz_leser.FUNDE["mail"], "a.eml")[0].text
check("Fmra" in _t6, f"kaputter Absender fehlt im Text: {_t6[:60]!r}")


def _schluessel(aufruf, roh: bytes) -> str | None:
    try:
        aufruf(roh)
    except Abbruch as e:
        return e.schluessel
    except Exception as e:  # noqa: BLE001
        return type(e).__name__
    return None


# Ein Kopf, an dem schon der Parser scheitert: Absage, nicht der Rohtext als
# Text (Base64-Teile blieben kodiert und ungeprueft).
for _endung, _vorne in ((".eml", b""),
                        (".mbox", b"From a@b Mon Jan  1 00:00:00 2026\n")):
    check(_schluessel(lambda r, e=_endung: lies_daten(r, "a" + e),
                      _vorne + fuzz_leser.FUNDE["mail-kopf"]) == "mail_kaputt",
          f"kaputter Content-Type ({_endung}): keine Absage mail_kaputt")
check(_schluessel(docx_zu_text, fuzz_leser.FUNDE["docx"]) == "docx_kaputt",
      "ZIP mit ungueltigem Eintragsnamen: keine Absage docx_kaputt")
# Der Ausweg «als .eml speichern» braucht einen eigenen Schluessel, sonst
# zeigt die Oberflaeche nur «Datei nicht lesbar».
check(_schluessel(msg_zu_text, b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1kaputt")
      == "msg_unlesbar", "kaputte .msg: keine Absage msg_unlesbar")
if len(failures) == _vor6:
    print(f"   OK   {len(fuzz_leser.ZIELE)} Ziele x {len(fuzz_leser.SAAT)} "
          f"Saatfaelle ohne Fund, {len(fuzz_leser.FUNDE)} Funde mit Ergebnis")

print()
if failures:
    print(f"{len(failures)} Pruefung(en) fehlgeschlagen.")
    raise SystemExit(1)
print("Varianten in Ordnung.")
