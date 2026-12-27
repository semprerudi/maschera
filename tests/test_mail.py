"""Der Mail-Einleser: nur der Textinhalt, und nichts, was nur so aussieht.

    python3 tests/test_mail.py

Eine Mail endet im Mailprogramm nach der Grussformel; im eingelesenen Text
duerfen danach keine Anhaenge als Steuerzeichen folgen. Diese Datei
prueft, was der Einleser koennen soll: `.eml`, `.msg` und `.mbox` stehen
auf der Liste der lesbaren Formate, und jedes davon braucht eine
Pruefung.

⚠️ **Alle Mails hier sind ERFUNDEN.** Keine Zeile stammt aus einem echten
Postfach; die Namen sind Kunstfiguren. Eine Pruefung mit einer echten
Mail waere ein Personendatum im Repository.
"""
import os
import sys
from email import message_from_bytes, policy
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))
sys.path.insert(0, str(WURZEL / "tools"))

from dokumente import (entschluessle, html_zu_text, lies, mail_zu_text,
                       text_bis_binaer)

failures: list[str] = []
# ⚠️ Was NICHT lief, wird gemeldet. Ein wortloser Sprung meldet
# Bereitschaft.
uebersprungen: list[str] = []


def check(ok: bool, msg: str) -> None:
    if not ok:
        failures.append(msg)
        print(f"   FEHL {msg}")


def schluessel(hinweise) -> set:
    return {h.get("schluessel") if isinstance(h, dict) else str(h)
            for h in hinweise}


RUMPF = ("Sehr geehrte Damen und Herren\n\n"
         "Danke fuer Ihre Nachricht und die uebermittelten Unterlagen.\n\n"
         "Liebe Gruesse\nDomi\n")


print("1. Eine gewoehnliche Mail: Kopf und Rumpf, sonst nichts")
_einfach = (
    b"From: Domi Aebischer <domi@example.ch>\r\n"
    b"To: Support <support@example.ch>\r\n"
    b"Subject: Rueckfrage zum Dossier\r\n"
    b"Date: Tue, 2 Sep 2026 09:00:00 +0200\r\n"
    b"Content-Type: text/plain; charset=utf-8\r\n\r\n"
    + RUMPF.encode("utf-8"))
_text, _hin = mail_zu_text(message_from_bytes(_einfach,
                                              policy=policy.default))
check("Domi Aebischer" in _text, "der Absender fehlt im Text")
check("Rueckfrage zum Dossier" in _text, "der Betreff fehlt im Text")
check("Liebe Gruesse" in _text, "der Rumpf fehlt im Text")
# ⚠️ Received, Message-ID und DKIM bleiben draussen: Rechnernamen und
# Zufallsfolgen, die das Modell mit Fallnummern verwechselt.
check("Message-ID" not in _text, "technische Kopfzeilen stehen im Text")
check(not schluessel(_hin), f"unerwartete Hinweise: {schluessel(_hin)}")
if not failures:
    print("   OK   fuenf Kopffelder, Rumpf, keine Technik")


print("\n2. ⚠️ Binaeres nach dem Textende wird abgeschnitten UND gemeldet")
# ⚠️ DER GEMELDETE FALL. Eine einteilige Mail, deren Rumpf nach dem
# Gruss in Binaeres uebergeht — so kam sie beim Anwender an.
#
# ⚠️ Und warum kein Fehler anfiel: `cp1252` und `iso-8859-1` decodieren
# JEDES Byte. Sie werfen nie. Bei echtem Text ist das genau richtig; bei
# einem Bild heisst dieselbe Eigenschaft, dass daraus klaglos «Text»
# wird.
_mist = RUMPF + entschluessle(b"\x89PNG\r\n\x1a\n" + os.urandom(4000))[0]
_roh = (b"From: Domi <domi@example.ch>\r\n"
        b"Subject: Mit Anhang im Rumpf\r\n"
        b"Content-Type: text/plain; charset=iso-8859-1\r\n\r\n"
        + _mist.encode("iso-8859-1", errors="replace"))
_text2, _hin2 = mail_zu_text(message_from_bytes(_roh, policy=policy.default))
check("Liebe Gruesse" in _text2 and "Domi" in _text2,
      "der lesbare Teil ist mit weggefallen")
check("PNG" not in _text2,
      f"der Binaerteil steht noch im Text: {_text2[-120:]!r}")
check("binaer_abgeschnitten" in schluessel(_hin2),
      "es wurde abgeschnitten, aber nicht gemeldet — ein leerer Befund "
      "ist keine Entwarnung")
check(len(_text2) < 400,
      f"es blieben {len(_text2)} Zeichen stehen, erwartet unter 400")
if not failures:
    print(f"   OK   {len(_text2)} Zeichen behalten, Rest gemeldet")


print("\n3. Ein Anhang wird uebersprungen, der Text bleibt")
_mehrteilig = (
    b"From: Domi <domi@example.ch>\r\n"
    b"Subject: Mit Beilage\r\n"
    b'Content-Type: multipart/mixed; boundary="GRENZE"\r\n\r\n'
    b"--GRENZE\r\n"
    b"Content-Type: text/plain; charset=utf-8\r\n\r\n"
    + RUMPF.encode("utf-8") + b"\r\n"
    b"--GRENZE\r\n"
    b"Content-Type: application/pdf\r\n"
    b'Content-Disposition: attachment; filename="beilage.pdf"\r\n'
    b"Content-Transfer-Encoding: base64\r\n\r\n"
    b"JVBERi0xLjQKJcOkw7zDtsOfCg==\r\n"
    b"--GRENZE--\r\n")
_text3, _hin3 = mail_zu_text(message_from_bytes(_mehrteilig,
                                                policy=policy.default))
check("Liebe Gruesse" in _text3, "der Textteil fehlt")
check("JVBERi" not in _text3 and "PDF-1.4" not in _text3,
      "der Anhang steht im Text")
check("anhang_uebersprungen" in schluessel(_hin3),
      "der uebersprungene Anhang wird nicht gemeldet")
if not failures:
    print("   OK   Text da, Anhang draussen und benannt")


print("\n4. HTML wird entkleidet und als solches gemeldet")
_html = (b"From: Domi <domi@example.ch>\r\n"
         b"Subject: Nur HTML\r\n"
         b"Content-Type: text/html; charset=utf-8\r\n\r\n"
         b"<html><body><p>Sehr geehrte Damen</p>"
         b"<p>Liebe Gr&uuml;sse</p></body></html>")
_text4, _hin4 = mail_zu_text(message_from_bytes(_html, policy=policy.default))
check("Sehr geehrte Damen" in _text4, "der HTML-Text fehlt")
check("Liebe Grüsse" in _text4, "die HTML-Entitaet wurde nicht aufgeloest")
check("<p>" not in _text4, "die Auszeichnung steht noch im Text")
check("nur_html" in schluessel(_hin4), "der HTML-Rueckfall wird nicht gemeldet")
if not failures:
    print("   OK   entkleidet, Entitaeten aufgeloest, gemeldet")


print("\n5. ⚠️ Eine Mail OHNE Textteil erfindet keinen")
# ⚠️ Nicht «alles andere gilt als text/plain»: sonst wird bei einer
# einteiligen Mail auch ein Bild klaglos zu «Text» — und weil `cp1252` nie
# wirft, saehe es niemand.
_bild = (b"From: Domi <domi@example.ch>\r\n"
         b"Subject: Nur ein Bild\r\n"
         b"Content-Type: image/png\r\n"
         b"Content-Transfer-Encoding: base64\r\n\r\n"
         b"iVBORw0KGgoAAAANSUhEUg==\r\n")
_text5, _hin5 = mail_zu_text(message_from_bytes(_bild, policy=policy.default))
check("kein_textteil" in schluessel(_hin5),
      f"eine Mail ohne Textteil wird nicht gemeldet: {schluessel(_hin5)}")
check("PNG" not in _text5 and "IHDR" not in _text5,
      f"aus einem Bild wurde Text: {_text5[:120]!r}")
check("kein_rumpf" in schluessel(_hin5),
      "der fehlende Rumpf wird nicht gemeldet")
if not failures:
    print("   OK   kein erfundener Text, zweimal gemeldet")


print("\n6. ⚠️ Ein Outlook-.msg wird als OLE2 erkannt und gelesen")
# ⚠️ Outlook speichert `.msg` als OLE2-Verbunddokument — Signatur
# D0CF11E0A1B11AE1, dasselbe Behaeltnis wie das alte `.doc`, nicht entfernt
# verwandt mit dem Textformat einer `.eml`. `email.message_from_bytes`
# findet darin keine Kopfzeilen und reicht den ganzen Klumpen als Rumpf
# durch: seitenweise Steuerzeichen oder, nach einem Binaerschnitt, zwei
# Zeichen «ÐÏ» — beides falsch, und beides ohne ein Wort darueber, was los
# ist.
#
# ⚠️ Geprueft wird die SIGNATUR, nicht die Endung: eine `.msg`, die `.eml`
# heisst, ist immer noch OLE2.
import tempfile

import dokumente as _D
import core.dokumente.mail as _DM  # die inneren Namen der Mail-Teile
from core.hinweise import Abbruch

# ⚠️ AN DER SIGNATUR, NICHT AN DER ENDUNG. Genau so kam sie beim Anwender
# an: ein `.msg`, das `.eml` hiess. Ein kaputter Klumpen mit richtiger
# Signatur muss sauber abgewiesen werden — mit dem Ausweg im Satz.
for _name in ("nachricht.msg", "nachricht.eml"):
    with tempfile.TemporaryDirectory() as _ordner:
        _p = Path(_ordner) / _name
        _p.write_bytes(_D.OLE2 + b"\x00" * 4000)
        try:
            _D.lies(_p)
            check(False, f"{_name}: ein kaputtes OLE2 wurde gelesen")
        # Seit 2.9.0 ein `Abbruch` mit Schluessel: ein `ValueError` kam als
        # «Datei nicht lesbar» an, ohne den Ausweg (S16, tools/fuzz_leser.py).
        except Abbruch as e:
            check(".eml" in str(e) and e.schluessel == "msg_unlesbar",
                  f"{_name}: die Absage sagt nicht, was zu tun ist: "
                  f"{e.schluessel}: {e}")
        except Exception as e:  # noqa: BLE001
            check(False, f"{_name}: unerwartete Ausnahme {type(e).__name__}: {e}")

# ⚠️ UND DIE EXTRAKTION SELBST, gegen einen Doppelgaenger von
# `OleFileIO`. Ein echtes `.msg` hier zu erzeugen hiesse, einen
# CFB-SCHREIBER zu bauen — `olefile` liest nur. Was diese Pruefung
# deshalb NICHT abdeckt: dass `olefile` eine echte Outlook-Datei richtig
# aufschliesst. Das ist ehrlicher hinzuschreiben, als eine Zusage
# vorzutaeuschen.
#
# Was sie ABDECKT, ist unser Teil: welche Stroeme gelesen werden, welche
# Kodierung sie tragen, und dass der Rumpf gemeldet wird, wenn er fehlt.
class _OleDoppel:
    def __init__(self, stroeme):
        self.stroeme = stroeme
    def exists(self, name):
        return name in self.stroeme
    def openstream(self, name):
        import io
        return io.BytesIO(self.stroeme[name])
    def close(self):
        pass

_voll = _OleDoppel({
    "__substg1.0_0037001F": "Rueckfrage zum Dossier".encode("utf-16-le"),
    "__substg1.0_0C1A001F": "Domi Aebischer".encode("utf-16-le"),
    "__substg1.0_0E04001F": "Support".encode("utf-16-le"),
    "__substg1.0_1000001F": RUMPF.encode("utf-16-le"),
})
check(_DM._msg_strom(_voll, "1000") == RUMPF,
      "der UTF-16-Rumpf kommt nicht zurueck")
check(_DM._msg_strom(_voll, "0037") == "Rueckfrage zum Dossier",
      "der Betreff kommt nicht zurueck")
check(_DM._msg_strom(_voll, "9999") == "",
      "eine fehlende Eigenschaft liefert nicht leer")

# ⚠️ Die 8-Bit-Fassung `001E` ist der andere Fall, den Outlook schreibt.
_acht = _OleDoppel({"__substg1.0_1000001E": "Grüezi Müller".encode("cp1252")})
check(_DM._msg_strom(_acht, "1000") == "Grüezi Müller",
      f"die 8-Bit-Fassung kommt falsch zurueck: "
      f"{_DM._msg_strom(_acht, '1000')!r}")

# ⚠️ UND DIE GANZE FUNKTION, indem `olefile.OleFileIO` fuer die Dauer der
# Pruefung durch den Doppelgaenger ersetzt wird. Damit laeuft `msg_zu_text`
# wirklich durch — Kopffelder, Rumpf, Hinweise — und nicht nur seine
# Bausteine.
# ⚠️ OHNE `olefile` WIRD DIESER PUNKT UEBERSPRUNGEN UND NICHT ROT. Es fehlt
# dann eine Abhaengigkeit, nichts ist kaputt, und `dokumente.py` sagt das
# dem Anwender auch («Fuer Outlook-Nachrichten (.msg) fehlt `olefile`»).
# Eine Pruefung, die eine fehlende Abhaengigkeit als Fehler meldet,
# schickt den Naechsten in den Code statt in `pip`.
#
# ⚠️ Aber NICHT still: der Sprung wird unten aufgezaehlt. Ein
# uebersprungener Punkt, den niemand sieht, ist schlimmer als ein roter.
try:
    import olefile as _olefile
except ImportError:
    _olefile = None
    uebersprungen.append(
        "Punkt 6 (.msg / OLE2): `olefile` fehlt — pip install olefile")
    print("   UEBERSPRUNGEN — `olefile` fehlt, .msg ungeprueft")

if _olefile is not None:

    _echt = _olefile.OleFileIO
    try:
        _olefile.OleFileIO = lambda _pfad: _voll
        with tempfile.TemporaryDirectory() as _o:
            _p = Path(_o) / "echt.msg"
            _p.write_bytes(_D.OLE2 + b"\x00" * 16)
            _t6, _h6 = _D.msg_zu_text(_p)
        check("Subject: Rueckfrage zum Dossier" in _t6,
              f"der Betreff steht nicht im Text: {_t6[:80]!r}")
        check("From: Domi Aebischer" in _t6, "der Absender fehlt")
        check("Liebe Gruesse" in _t6, "der Rumpf fehlt")
        check(not schluessel(_h6), f"unerwartete Hinweise: {schluessel(_h6)}")

        # ⚠️ Kein Textrumpf -> GESAGT, nicht geraten. Ein `.msg` fuehrt ihn oft
        # nur als komprimiertes RTF. Das zu verschweigen hiesse, eine leere
        # Maskierung als Entwarnung auszugeben.
        _olefile.OleFileIO = lambda _pfad: _OleDoppel(
            {"__substg1.0_0037001F": "Nur Betreff".encode("utf-16-le")})
        with tempfile.TemporaryDirectory() as _o:
            _p = Path(_o) / "ohne.msg"
            _p.write_bytes(_D.OLE2 + b"\x00" * 16)
            _t7, _h7 = _D.msg_zu_text(_p)
        check("msg_ohne_textrumpf" in schluessel(_h7),
              f"der fehlende Textrumpf wird nicht gemeldet: {schluessel(_h7)}")
        check("Nur Betreff" in _t7, "der Betreff ging mit verloren")
    finally:
        _olefile.OleFileIO = _echt

    # ⚠️ UND DIE ABSAGE MUSS IM DIENST ANKOMMEN. `SystemExit` ist KEINE
    # `Exception` — die Absagen aus `dokumente.py` (altes `.doc`, fehlendes
    # `pymupdf`, kaputtes ZIP) flogen am Behandler in `app/serve.py` vorbei
    # und wurden zur 500. Eine saubere Absage sah im Browser aus wie ein
    # Absturz des Dienstes. Deshalb dort beide.
    _serve = "\n".join(_p.read_text(encoding="utf-8") for _p in [WURZEL / "app" / "serve.py", *sorted((WURZEL / "app").glob("dienst_*.py"))])
    check("except (Exception, SystemExit)" in _serve,
          "`serve.py` faengt `SystemExit` aus den Einlesern nicht — eine "
          "Absage wird dort zur 500")
    if not failures:
        print("   OK   Signatur erkannt, Stroeme gelesen, fehlender Rumpf gemeldet")

print("\n7. Echter Text wird NICHT angetastet")
# ⚠️ Die Gegenrichtung, und sie ist die wichtigere: eine Wache, die
# Binaeres wegschneidet, darf keinen Umlaut und keinen Tabulator fuer
# Binaeres halten. `Müller` als `M?ller` waere ein Name, den weder Regex
# noch Modell wiedererkennt.
for _probe, _was in [
        ("Grüezi Müller, Öl & Käse — 20 % à Fr. 5.–", "Umlaute und Zeichen"),
        ("Spalte\tWert\r\nZeile\tZwei\n", "Tabulatoren und CRLF"),
        ("Ein ganz normaler Satz. " * 400, "ein langer Text"),
        ("Café Zürich–Bern „Zitat“", "Sonderzeichen"),
        ("", "der leere Text")]:
    _t, _weg = text_bis_binaer(_probe)
    check(_weg == 0 and _t == _probe,
          f"{_was} wurde angetastet: {_weg} Zeichen weg")
if not failures:
    print("   OK   fuenf Proben unveraendert")


print("\n8. ⚠️ .mbox — das dritte Format auf der Liste, nie geprueft")
# ⚠️ `.mbox` laeuft durch dieselbe Funktion wie `.eml` — aber ueber
# `mailbox`, und deshalb braucht es einen eigenen Punkt. Jedes Format auf
# der Liste der lesbaren braucht einen.
import tempfile
_d = Path(tempfile.mkdtemp())

_mbox = _d / "post.mbox"
_mbox.write_text(
    "From alice@example.ch Mon Sep  1 10:00:00 2026\n"
    "From: Alice <alice@example.ch>\nTo: bob@example.ch\n"
    "Subject: Erste Nachricht\n\nHallo Bob, das ist die erste.\n\n"
    "From bob@example.ch Mon Sep  1 11:00:00 2026\n"
    "From: Bob <bob@example.ch>\nTo: alice@example.ch\n"
    "Subject: Zweite Nachricht\n\nUnd das die zweite.\n", encoding="utf-8")
_docs = lies(_mbox)
check(len(_docs) == 2, f"eine mbox mit zwei Nachrichten ergab {len(_docs)}")
if len(_docs) == 2:
    check(all(d.format == "mbox" for d in _docs), "das Format heisst nicht mbox")
    # ⚠️ Die Kennung muss die Nachrichten UNTERSCHEIDBAR machen. Zwei
    # Dokumente mit demselben Namen sind beim Auswerten nicht zuzuordnen —
    # dieselbe Begruendung wie beim Platzhaltervertrag.
    check(_docs[0].kennung != _docs[1].kennung,
          "beide Nachrichten tragen dieselbe Kennung")
    check("#001" in _docs[0].kennung and "#002" in _docs[1].kennung,
          f"die Nachrichten sind nicht durchnummeriert: {_docs[0].kennung!r}")
    check("Erste Nachricht" in _docs[0].kennung,
          "der Betreff steht nicht in der Kennung")
    check("erste" in _docs[0].text and "zweite" in _docs[1].text,
          "die Rumpftexte sind vertauscht oder fehlen")
    # Und der Kopf kommt mit, wie bei einer .eml — eine Absenderadresse
    # ist ein Personendatum und muss in den Text, nicht daran vorbei.
    check("alice@example.ch" in _docs[0].text,
          "die Absenderadresse fehlt im Text — sie waere unmaskierbar")

# ⚠️⚠️ NULL NACHRICHTEN IST EIN BEFUND. `mailbox.mbox` braucht die
# `From `-Trennzeile am Zeilenanfang. Eine leere Datei ergibt null — und
# eine `.eml`, die jemand `.mbox` genannt hat, EBENFALLS. Beide Faelle
# sahen aus wie «gelesen, nichts drin».
#
# Der Grundsatz des Projekts: ein leerer Befund ist keine Entwarnung.
_leer = _d / "leer.mbox"
_leer.write_text("", encoding="utf-8")
check(lies(_leer) == [], "eine leere mbox erfindet Nachrichten")

_falsch = _d / "falsch.mbox"
_falsch.write_text("From: a@b.ch\nSubject: Kein Trenner\n\nText hier.\n",
                   encoding="utf-8")
check(lies(_falsch) == [],
      "eine .eml unter .mbox-Namen wird stillschweigend gelesen — dann "
      "haengt das Ergebnis am Dateinamen statt am Inhalt")

# ⚠️ Und BEIDE Wege muessen es sagen: der Server (`datei_ohne_text`) und
# die Kommandozeile.
_ft = (WURZEL / "tools/filter_document.py").read_text(encoding="utf-8")
check("if not dokumente:" in _ft and "LEER:" in _ft,
      "filter_document laeuft ueber eine leere Sammeldatei wortlos hinweg")
_sv = "\n".join(_p.read_text(encoding="utf-8") for _p in [WURZEL / "app" / "serve.py", *sorted((WURZEL / "app").glob("dienst_*.py"))])
check('schluessel="datei_ohne_text"' in _sv,
      "der Server meldet eine textlose Datei nicht mehr")
if not failures:
    print("   OK   zwei Nachrichten getrennt, null Nachrichten gemeldet")


print()
print("\n9. Gegenpruefung 27.11.2026: alle Textteile, weitergeleitete Mail, .msg-Datum")
from email.mime.multipart import MIMEMultipart as _MM
from email.mime.text import MIMEText as _MT
from email.mime.message import MIMEMessage as _MMsg
_m = _MM(); _m.attach(_MT("Erster Teil")); _m.attach(_MT("Zweiter Teil Hans Muster"))
_t, _ = mail_zu_text(message_from_bytes(_m.as_bytes()))
check("Zweiter Teil Hans Muster" in _t, f"zweiter Klartextteil fehlt: {_t!r}")
_innen = _MT("Weitergeleitet"); _innen["From"] = "Hans Muster <hans@muster.example>"
_m = _MM(); _m.attach(_MT("Siehe unten")); _m.attach(_MMsg(_innen))
_t, _ = mail_zu_text(message_from_bytes(_m.as_bytes()))
check("hans@muster.example" in _t and "Weitergeleitet" in _t,
      f"weitergeleitete Mail fehlt: {_t!r}")
_m = _MM("mixed"); _m.attach(_MT("<p>html</p>", "html")); _m.attach(_MT("Klartext"))
_t, _h = mail_zu_text(message_from_bytes(_m.as_bytes()))
check("Klartext" in _t and not any(h["schluessel"] == "nur_html" for h in _h),
      f"Klartext hinter HTML verworfen: {_t!r} {_h}")
import struct as _st9
_ft = 134087883000000000  # 28.11.2025 07:25 UTC
_mitzeit = _OleDoppel({
    "__properties_version1.0": b"\0" * 32 + _st9.pack("<IIQ", (0x0039 << 16) | 0x0040, 6, _ft),
    "__substg1.0_0C1A001F": "Hans Muster".encode("utf-16-le"),
    "__substg1.0_0C1F001F": "hans@muster.example".encode("utf-16-le"),
})
check(_DM._msg_zeit(_mitzeit).startswith("28.11.2025 07:25"),
      f".msg-Datum nicht gelesen: {_DM._msg_zeit(_mitzeit)!r}")
print("   OK   alle Textteile, weitergeleitete Kopfzeilen, Datum aus der Eigenschaftstabelle")

print("\n10. Reply-To, Sender und Bcc; Binaeres ohne Endung")
_m10 = message_from_bytes(b"From: noreply@b.example\r\nReply-To: Erfundene Person <echt@b.example>\r\n"
                          b"Bcc: verdeckt@b.example\r\nSubject: t\r\n\r\nText", policy=policy.default)
_t10, _ = mail_zu_text(_m10)
check("echt@b.example" in _t10 and "verdeckt@b.example" in _t10, f"Kopfzeilen fehlen: {_t10!r}")
import tempfile as _tf10
from core.hinweise import Abbruch as _A10
for _name10, _roh10 in (("geheim", b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\0" * 64),
                        ("brief.txt", b"\x89PNG\r\n\x1a\n" + b"\0" * 64),
                        ("null.txt", b"Text\0mit Null")):
    _p10 = Path(_tf10.mkdtemp()) / _name10
    _p10.write_bytes(_roh10)
    try:
        lies(_p10)
        check(False, f"{_name10}: Binaeres als Text gelesen")
    except _A10 as e:
        check(e.schluessel == "datei_binaer", f"{_name10}: falscher Grund {e.schluessel}")
_p10 = Path(_tf10.mkdtemp()) / "utf16.txt"
_p10.write_bytes("Grüezi".encode("utf-16"))
check(lies(_p10)[0].text.strip() == "Grüezi", "UTF-16 mit BOM gilt als binaer")
print("   OK   drei weitere Kopfzeilen; Binaeres abgewiesen, UTF-16 bleibt Text")

print("\n11. Gegenpruefung 28.11.2026 (Schwerpunkt mail)")
def _m11(b):
    return message_from_bytes(b, policy=policy.default)
_t, _h = mail_zu_text(_m11(b'From: a@b.example\r\nContent-Type: multipart/mixed; boundary=X\r\n\r\n--X\r\n'
    b'Content-Type: text/plain\r\n\r\nBitte pruefen.\r\n--X\r\nContent-Type: message/rfc822\r\n\r\n'
    b'From: k@b.example\r\nContent-Type: text/html\r\n\r\n<p>Kundin: Erfundene Person</p>\r\n--X--\r\n'))
check("Erfundene Person" in _t, f"weitergeleitete HTML-Mail fehlt: {_t!r}")
_t, _h = mail_zu_text(_m11(b'From: a@b.example\r\nContent-Type: multipart/mixed; boundary=X\r\n\r\n--X\r\n'
    b'Content-Type: text/plain\r\n\r\nEinladung.\r\n--X\r\nContent-Type: text/calendar\r\n\r\n'
    b'ORGANIZER:mailto:o@b.example\r\n--X\r\nContent-Type: application/pdf\r\n\r\n%PDF\r\n--X--\r\n'))
check("o@b.example" in _t, f"Kalender fehlt: {_t!r}")
check(any(h["schluessel"] == "anhang_uebersprungen" for h in _h), f"namenloser Anhang still: {_h}")
_t, _ = mail_zu_text(_m11(b"From: a@b.example\r\nTo: Bob <b@b.example>\r\nTo: Carla <c@b.example>\r\n"
                          b"Resent-To: Gina <g@b.example>\r\n\r\nx"))
check("c@b.example" in _t and "g@b.example" in _t, f"zweite To- oder Resent-Zeile fehlt: {_t!r}")
_t, _ = mail_zu_text(_m11(b"From: Hans M\xfcller <h@b.example>\r\n\r\nx"))
check("Müller" in _t, f"8-Bit-Kopfzeile: {_t!r}")
for _html, _soll in (("<p>Betrag < 500 CHF fuer Hans Muster, aber > 100 CHF</p>", "Hans Muster"),
                     ("<p>Absender: Hans Muster <hans.muster@example.ch></p>", "hans.muster@example.ch"),
                     ("hans<span>.</span>muster@x.example", "hans.muster@x.example"),
                     ("<style>b{}</style ><p>Hallo</p>", "Hallo")):
    _e = html_zu_text(_html)
    check(_soll in _e and "b{}" not in _e, f"HTML {_html!r} -> {_e!r}")
_t, _ = mail_zu_text(_m11(b"From: a@b.example\r\nContent-Type: text/plain; charset=iso-8859-1\r\n\r\n"
                          + "„Herr Müller“ – CHF 100€".encode("cp1252")))
check("„Herr Müller“ – CHF 100€" in _t, f"cp1252 als iso-8859-1: {_t!r}")
_t, _h = mail_zu_text(_m11(b"From: a@b.example\r\nContent-Type: text/plain; charset=utf-8\r\n\r\n"
                           + "Frau Brülhart ".encode() + b"M\xfcller"))
check("Brülhart" in _t and "Müller" in _t, f"gemischte Kodierung: {_t!r}")
check(any(h["schluessel"] == "kodierung_gemischt" for h in _h), f"gemischt ohne Hinweis: {_h}")
_t, _ = mail_zu_text(_m11(b"From: a@b.example\r\nContent-Type: multipart/mixed; boundary=X\r\n\r\n--X\r\n"
    b"Content-Type: text/plain\r\n\r\nHallo" + bytes(range(0, 32)) * 20 + b"\r\n--X\r\n"
    b"Content-Type: text/plain\r\n\r\nZweiter Teil Erfunden\r\n--X--\r\n"))
check("Zweiter Teil Erfunden" in _t, f"Binaeres im ersten Teil schneidet den zweiten ab: {_t!r}")
_t, _ = mail_zu_text(_m11(b"From: a@b.example\r\nContent-Type: multipart/mixed; boundary=X\r\n\r\n--X\r\n"
    b"Content-Type: message/rfc822\r\nContent-Transfer-Encoding: base64\r\n\r\n"
    b"RnJvbTogYm9iQGV4YW1wbGUuY2gNCg0KSGFsbG8=\r\n--X--\r\n"))
check("bob@example.ch" in _t, f"base64-Weiterleitung: {_t!r}")
import tempfile as _tf11
_p11 = Path(_tf11.mkdtemp()) / "bom.mbox"
_p11.write_bytes(b"\xef\xbb\xbfFrom a@b Mon Jan 1 00:00:00 2026\nFrom: Alice <a@b.example>\nSubject: Eins\n\nx\n\n"
                 b"From b@b Mon Jan 1 00:00:00 2026\nFrom: Bob <b@b.example>\nSubject: Zwei\n\ny\n")
_d11 = lies(_p11)
check(len(_d11) == 2 and "Alice" in _d11[0].text, f".mbox mit BOM: {[d.text[:20] for d in _d11]}")
class _OleOrdner(_OleDoppel):
    def listdir(self, streams=True, storages=False):
        return [n.split("/") for n in self.stroeme]
_u = lambda t: t.encode("utf-16-le")
_ole11 = _OleOrdner({
    "__substg1.0_0042001F": _u("Erfundene Chefin"), "__substg1.0_0065001F": _u("/O=EXCHANGELABS/OU=X"),
    "__substg1.0_5D02001F": _u("chefin@b.example"), "__substg1.0_0C1A001F": _u("Erfundene Assistenz"),
    "__substg1.0_5D01001F": _u("assistenz@b.example"), "__substg1.0_0E02001F": _u("Verdeckt Erfunden"),
    "__substg1.0_0050001F": _u("Antwort Erfunden"),
    "__recip_version1.0_#00000000/__substg1.0_3001001F": _u("Empf Erfunden"),
    "__recip_version1.0_#00000000/__substg1.0_39FE001F": _u("empf@b.example"),
    "__attach_version1.0_#00000000/__substg1.0_3707001F": _u("ausweis.pdf"),
    "__substg1.0_1000001F": _u("Rumpf"),
})
_alt11 = _DM.olefile_oeffnen if hasattr(_DM, "olefile_oeffnen") else None
import olefile as _of11
_orig11 = _of11.OleFileIO
_of11.OleFileIO = lambda *_a, **_k: _ole11
try:
    _t, _h = _D.msg_zu_text(Path("x.msg"))
finally:
    _of11.OleFileIO = _orig11
for _soll in ("chefin@b.example", "Sender: Erfundene Assistenz <assistenz@b.example>", "Bcc: Verdeckt Erfunden",
              "Reply-To: Antwort Erfunden", "empf@b.example"):
    check(_soll in _t, f".msg: {_soll!r} fehlt in {_t!r}")
check("/O=EXCHANGELABS" not in _t, f".msg: Exchange-Pfad statt SMTP: {_t!r}")
check(any(h["schluessel"] == "anhang_uebersprungen" and h["werte"].get("name") == "ausweis.pdf" for h in _h),
      f".msg: Anhang nicht gemeldet: {_h}")
print("   OK   Weiterleitung, Kalender, Kopfzeilen, HTML, Kodierungen, Binaeres je Teil, base64, mbox, .msg")

print("\n12. Gegenpruefung 28.11.2026: HTML5-Kopf, Attribute, Alternativen, Berichte, Kopfzeilen")
check("Frau Erfunden" in html_zu_text("<!DOCTYPE html><html><head><meta charset='utf-8'><body><p>Frau Erfunden</p></body></html>"),
      "HTML5 ohne </head> verliert den Rumpf")
_e12 = html_zu_text('<a href="mailto:a@b.example">hier</a><img alt="Unterschrift Erfunden">')
check("a@b.example" in _e12 and "Unterschrift Erfunden" in _e12, f"Attribute fehlen: {_e12!r}")
_t, _ = mail_zu_text(_m11(b'From: a@b.example\r\nContent-Type: multipart/alternative; boundary=X\r\n\r\n--X\r\n'
    b'Content-Type: text/plain\r\n\r\n   \r\n--X\r\nContent-Type: text/html\r\n\r\n<p>Erfundene Person</p>\r\n--X--\r\n'))
check("Erfundene Person" in _t, f"leerer Klartext verdraengt HTML: {_t!r}")
_t, _ = mail_zu_text(_m11(b'From: a@b.example\r\nContent-Type: multipart/alternative; boundary=X\r\n\r\n--X\r\n'
    b'Content-Type: text/plain\r\n\r\nBesprechung.\r\n--X\r\nContent-Type: text/calendar\r\n\r\nORGANIZER:mailto:o@b.example\r\n--X--\r\n'))
check("o@b.example" in _t, f"Kalender in alternative fehlt: {_t!r}")
_t, _ = mail_zu_text(_m11(b'From: a@b.example\r\nContent-Type: multipart/report; report-type=delivery-status; boundary=X\r\n\r\n'
    b'--X\r\nContent-Type: text/plain\r\n\r\nFehler.\r\n--X\r\nContent-Type: message/delivery-status\r\n\r\n'
    b'Reporting-MTA: dns; x\r\n\r\nFinal-Recipient: rfc822; e@b.example\r\n--X--\r\n'))
check("e@b.example" in _t and "EmailMessage" not in _t, f"Unzustellbarkeitsmeldung: {_t!r}")
_t, _ = mail_zu_text(_m11(b"From: =?utf-8?Q?Br=C3=BClhart?= M\xfcller <a@b.example>\r\nReturn-Path: <rp@b.example>\r\n\r\nx"))
check("Brülhart Müller" in _t and "rp@b.example" in _t, f"gemischte Kopfzeile oder Umschlag: {_t!r}")
_t, _ = mail_zu_text(_m11(b"From: a@b.example\r\nContent-Type: multipart/mixed; boundary=X\r\n\r\n--X\r\n"
    b"Content-Type: message/rfc822\r\nContent-Transfer-Encoding: quoted-printable\r\n\r\n"
    b"From: innen@b.example\r\nSubject: Weiter\r\n\r\nRumpf f=C3=BCr Hans\r\n--X--\r\n"))
check("innen@b.example" in _t and "für Hans" in _t, f"QP-Weiterleitung verliert Kopf oder Rumpf: {_t!r}")
print("   OK   HTML5, Attribute, leerer Klartext, Kalender, Bericht, Kopfzeilen, QP-Weiterleitung")

print("\n13. Letzte Gegenpruefung 28.11.2026: benannter Klartext, rfc822-headers, ungeschlossener Titel")
_t, _ = mail_zu_text(_m11(b'From: a@b.example\r\nContent-Type: multipart/alternative; boundary=X\r\n\r\n--X\r\n'
    b'Content-Type: text/plain; charset=utf-8; name="body.txt"\r\n\r\nHallo Erfunden\r\n--X\r\nContent-Type: text/html\r\n\r\n<p>Hallo Erfunden</p>\r\n--X--\r\n'))
check("Hallo Erfunden" in _t, f"benannter Klartext verliert den Rumpf: {_t!r}")
_t, _ = mail_zu_text(_m11(b'From: m@b.example\r\nContent-Type: multipart/report; boundary=X\r\n\r\n--X\r\n'
    b'Content-Type: text/plain\r\n\r\nUnzustellbar.\r\n--X\r\nContent-Type: message/rfc822-headers\r\n\r\n'
    b'From: orig@b.example\r\nTo: ziel@b.example\r\n\r\n--X--\r\n'))
check("orig@b.example" in _t and "EmailMessage" not in _t, f"rfc822-headers: {_t!r}")
check("Kundin Erfunden" in html_zu_text("<html><head><title>Betreff</head><body><p>Kundin Erfunden</p></body></html>"),
      "ungeschlossener Titel verschluckt den Rumpf")
_e13 = html_zu_text('<a href="tel:+41310000000">Anruf</a><input value="Erfunden Wert"><!--[if mso]><p>Nur Outlook Erfunden</p><![endif]-->')
for _s in ("+41310000000", "Erfunden Wert", "Nur Outlook Erfunden"):
    check(_s in _e13, f"{_s!r} fehlt: {_e13!r}")
_t, _ = mail_zu_text(_m11(b'From: a@b.example\r\nContent-Type: multipart/alternative; boundary=X\r\n\r\n--X\r\n'
    b'Content-Type: text/plain\r\n\r\nHallo\r\n--X\r\nContent-Type: text/vcard\r\n\r\nFN:Erfunden Karte\r\n--X--\r\n'))
check("Erfunden Karte" in _t, f"Visitenkarte in alternative fehlt: {_t!r}")
_t, _ = mail_zu_text(_m11(b"From: a@b.example\r\nContent-Type: multipart/mixed; boundary=X\r\n\r\n--X\r\n"
    b"Content-Type: message/rfc822\r\nContent-Transfer-Encoding: quoted-printable\r\n\r\n"
    b"From: Hans M=C3=BCller <innen@b.example>\r\n\r\nRumpf\r\n--X--\r\n"))
check("Müller" in _t, f"QP-Kopf nicht entschluesselt: {_t!r}")
print("   OK   benannter Klartext, rfc822-headers, Titel, tel/input/Outlook, Visitenkarte, QP-Kopf")

print("\n14. Gegenpruefung 28.11.2026 (mittel): .eml mit UTF-8-BOM")
_p14 = Path(_tf11.mkdtemp()) / "bom.eml"
_p14.write_bytes(b"\xef\xbb\xbfFrom: Erfunden <e@beispiel.example>\r\nContent-Type: multipart/mixed; "
                 b"boundary=BND\r\n\r\n--BND\r\nContent-Type: text/plain\r\n\r\nGrueezi\r\n--BND\r\n"
                 b"Content-Type: application/pdf\r\nContent-Transfer-Encoding: base64\r\n\r\nJVBERi0=\r\n--BND--\r\n")
_d14 = lies(_p14)[0]
check("--BND" not in _d14.text and "Grueezi" in _d14.text, f".eml mit BOM roh gelesen: {_d14.text[:80]!r}")
check(any(h["schluessel"] == "anhang_uebersprungen" for h in _d14.hinweise),
      f"Anhang nicht gemeldet: {[h['schluessel'] for h in _d14.hinweise]}")
print("   OK   BOM entfernt, MIME gelesen, Anhang gemeldet")

print("\n15. Gegenpruefung 5.12.2026 (G3): unlesbare Weiterleitung wird gemeldet")
# base64 mit falscher Auffuellung: `b64decode` wirft, und bis 2.7.0 lief der
# Rohtext still weiter. Jetzt bleibt er, und ein Hinweis sagt es.
_t15, _h15 = mail_zu_text(message_from_bytes(
    b"From: a@b.example\r\nContent-Type: multipart/mixed; boundary=X\r\n\r\n--X\r\n"
    b"Content-Type: message/rfc822\r\nContent-Transfer-Encoding: base64\r\n\r\n"
    b"QUJDQQ\r\n--X--\r\n", policy=policy.default))
check("mail_innen_unlesbar" in schluessel(_h15),
      f"unlesbare Weiterleitung ohne Hinweis: {schluessel(_h15)}")
print("   OK   Hinweis mail_innen_unlesbar")

print("\nmbox aus dem Speicher trennt wie `mailbox.mbox` (seit 2.9.0, O8-G5)")
# Der Dienst liest Uploads nicht mehr ueber die Platte; `mbox_nachrichten`
# ersetzt dafuer `mailbox.mbox`. Verglichen an Randfaellen: Leerzeile vor
# `From `, keine Leerzeile, CRLF mit Kennung, Text vor der ersten Trennzeile,
# `>From` im Rumpf, leere Datei.
import mailbox as _mb
from core.dokumente import mbox_nachrichten as _mn
_n_mb = len(failures)
for _roh_mb in (
        b"From a@b Mon\nSubject: eins\n\nText eins\n\nFrom c@d Tue\nSubject: zwei\n\nText zwei\n",
        b"From a@b Mon\nSubject: eins\n\nText eins\nFrom c@d Tue\nSubject: zwei\n\nZwei ohne Ende",
        b"\xef\xbb\xbfFrom a@b Mon\r\nSubject: crlf\r\n\r\nZeile\r\n\r\nFrom x Tue\r\nSubject: z\r\n\r\nB\r\n\r\n",
        b"Muell davor\nFrom a@b Mon\nSubject: x\n\n>From quoted\nText\n\n\n",
        b""):
    with tempfile.TemporaryDirectory() as _d_mb:
        _p_mb = Path(_d_mb) / "x.mbox"
        _p_mb.write_bytes(_roh_mb[3:] if _roh_mb.startswith(b"\xef\xbb\xbf") else _roh_mb)
        _k_mb = _mb.mbox(str(_p_mb), factory=lambda d: __import__("email").message_from_binary_file(
            d, policy=policy.default), create=False)
        _soll_mb = [m.as_bytes() for m in _k_mb]
        _k_mb.close()
    _ist_mb = [m.as_bytes() for m in _mn(_roh_mb)]
    check(_ist_mb == _soll_mb,
          f"mbox weicht von mailbox ab ({len(_ist_mb)} statt {len(_soll_mb)}): {_roh_mb[:40]!r}")
if len(failures) == _n_mb:
    print("   OK   fuenf Randfaelle byteweise wie mailbox.mbox")

print("\nZZ. HTML-Seite, die sich als Klartext ausgibt (Meldung 19.12.2026)")
_n_zz = len(failures)
_zz_seite = ('<!DOCTYPE html PUBLIC "-//W3C//DTD HTML 4.01//EN">\n<html><head>'
             '<meta http-equiv="Content-Type" content="text/plain; charset=utf-8">'
             '<style>td { font-family: Arial; }</style><title>Bestellung</title></head>'
             '<body leftmargin="0"><table><tr><td>Guten Tag Hans Muster</td></tr>'
             '<tr><td><a href="mailto:hans@example.ch">Kontakt</a></td></tr></table></body></html>')
_zz = (b"From: a@example.ch\r\nSubject: x\r\nContent-Type: text/plain; charset=utf-8\r\n\r\n"
       + _zz_seite.encode())
_tz, _hz = mail_zu_text(message_from_bytes(_zz, policy=policy.default))
check("Hans Muster" in _tz and "hans@example.ch" in _tz,
      f"Inhalt der falsch erklaerten HTML-Seite fehlt: {_tz!r}")
check("<td" not in _tz and "leftmargin" not in _tz and "font-family" not in _tz,
      f"HTML-Seite als text/plain bleibt roh: {_tz!r}")
# Ein echter Klartext mit spitzen Klammern bleibt, wie er ist.
_zk = (b"From: a@example.ch\r\nSubject: x\r\nContent-Type: text/plain\r\n\r\n"
       b"Hallo <hans@example.ch>, siehe <html> im Text.")
_tk, _ = mail_zu_text(message_from_bytes(_zk, policy=policy.default))
check("<hans@example.ch>" in _tk and "<html>" in _tk, f"Klartext wurde entkleidet: {_tk!r}")
if len(failures) == _n_zz:
    print("   OK   als Klartext erklaertes HTML wird entkleidet, echter Klartext bleibt")

if uebersprungen:
    # ⚠️ `UEBERSPRUNGEN` am Zeilenanfang — `run_tests.py` erkennt den
    # Sprung an dieser Marke und nicht am Wort irgendwo im Text. Die
    # Wortsuche hat zweimal die falsche Pruefung getroffen.
    print("UEBERSPRUNGEN — ⚠ NICHT VOLLSTAENDIG GELAUFEN:")
    for u in dict.fromkeys(uebersprungen):
        print(f"    {u}")
    print("  Die uebrigen Punkte liefen. `.msg` ist damit UNGEPRUEFT —")
    print("  das ist keine Entwarnung, sondern eine fehlende Messung.")
    print()

print("\nZY. Erkennung der HTML-Seite laeuft linear (CodeQL py/redos, 20.12.2026)")
# Vorher `(?:<!--.*?-->\\s*)*` in einem regulaeren Ausdruck: 2000 offene
# `<!--` hielten den Server ueber fuenf Minuten fest.
import time as _t_zy
from core.dokumente.mail import sieht_aus_wie_html as _zy
_n_zy = len(failures)
for _s_zy, _soll_zy in (("<!DOCTYPE html><p>", True), ("  <!-- a -->\n<html>", True),
                        ("<!--x--><!--y--> <body>", True), ("<head>", True),
                        ("Hallo <html>", False), ("<!-- offen", False), ("<header>", False)):
    check(_zy(_s_zy) is _soll_zy, f"sieht_aus_wie_html({_s_zy!r}) nicht {_soll_zy}")
_a_zy = _t_zy.perf_counter()
_zy("<!--" * 200_000)
_zy("<!-- -->" * 200_000 + "x")
check(_t_zy.perf_counter() - _a_zy < 2, "200 000 Kommentaranfaenge brauchen ueber 2 s")
if len(failures) == _n_zy:
    print("   OK   sieben Faelle richtig, 200 000 Kommentare unter 2 s")

print("\n16. UTF-8 mit falscher Angabe des Zeichensatzes (seit 3.5.0)")
_n16 = len(failures)
from email import message_from_bytes as _mb16

from core.dokumente.mail import mail_zu_text as _mt16
for _angabe16, _echt16 in (("us-ascii", "utf-8"), ("iso-8859-1", "utf-8"), ("windows-1252", "utf-8"),
                           ("iso-8859-1", "latin-1"), ("windows-1252", "cp1252"), ("us-ascii", "cp1252")):
    _roh16 = (f"Subject: x\nMIME-Version: 1.0\nContent-Type: text/plain; charset={_angabe16}\n"
              "Content-Transfer-Encoding: 8bit\n\n").encode() + "Von Zoë Zumsteg aus Zürich".encode(_echt16)
    check("Von Zoë Zumsteg aus Zürich" in _mt16(_mb16(_roh16))[0], f"{_echt16} als {_angabe16} falsch gelesen")
if len(failures) == _n16:
    print("   OK   sechs Paare richtig gelesen")

if failures:
    print(f"{len(failures)} Pruefung(en) fehlgeschlagen.")
    raise SystemExit(1)
print("Mail-Einleser in Ordnung — nur Textinhalt.")
