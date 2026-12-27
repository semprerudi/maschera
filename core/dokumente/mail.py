"""Mail: `.eml` (MIME) und Outlook `.msg` (OLE2).

Teil von `core/dokumente/` (seit 2.8.0 aufgeteilt, Gemini Ge1).
"""

from __future__ import annotations

from email.message import EmailMessage, Message
from typing import Any

import email
import email.policy
import re
from email.header import decode_header, make_header
from functools import lru_cache
from pathlib import Path

from core.hinweise import Abbruch, Hinweis, hinweis
from core.dokumente.gemeinsam import entschluessle, html_zu_text, text_bis_binaer, zeichensatz_erlaubt
from core.dokumente.textarten import html_aus_bytes, rtf_auspacken, rtf_zu_text


# Der Kopfleser der Standardbibliothek rechnet an einer langen Zeile quadratisch
# und mehr: 40 KB Kommas in `To:` dauern ueber eine Minute, und Mails liest der
# Dienst selbst. Laengere Zeilen gehen darum einen einfachen Weg.
KOPF_LANG = 1000
_KODIERT = re.compile(r"=\?[^?\s]+\?[QqBb]\?[^?\s]*\?=")
_KODIERT_DAZWISCHEN = re.compile(r"(\?=)\s+(?==\?)")


class _LangerKopf(str):
    """Eine lange Zeile, schon entschluesselt."""


def _wort_entschluesselt(m: re.Match[str]) -> str:
    try:
        return str(make_header(decode_header(m.group(0))))
    except Exception:  # noqa: BLE001, ein kaputtes Wort bleibt roh
        return m.group(0)


@lru_cache(maxsize=256)
def _inhaltszeile(name: str, wert: str) -> Any:
    """`Content-Type` und Verwandte: in einer Mail mit tausend Teilen steht
    tausendmal dieselbe Zeile."""
    return email.policy.default.header_fetch_parse(name, wert)


class _Regeln(email.policy.EmailPolicy):
    def header_fetch_parse(self, name: str, value: str) -> Any:
        if hasattr(value, "name"):
            return value
        if name.lower().startswith(("content-", "mime-")):
            # Art, Trennzeile und Kodierung stehen vorne; gezeigt wird davon nichts.
            return _inhaltszeile(name, value[:KOPF_LANG])
        if len(value) <= KOPF_LANG:
            return super().header_fetch_parse(name, value)
        text = _KODIERT_DAZWISCHEN.sub(r"\1", " ".join(re.split(r"[\r\n]+[ \t]*", value)))
        return _LangerKopf(_KODIERT.sub(_wort_entschluesselt, text).strip())


_REGELN = _Regeln()


def nachricht_lesen(roh: bytes) -> EmailMessage:
    """Eine Mail zerlegen, jede ueber diese Stelle. In den Kopfzeilen
    (`=?punycode?q?…?=`, `filename*=punycode''…`) entschluesselt die
    Standardbibliothek selbst; der quadratische Zeichensatz faellt vorher weg
    (siehe `zeichensatz_erlaubt`)."""
    roh = re.sub(rb"(?i)\b(?:punycode|idna|undefined)(?=[?*'])", b"unknown-8bit", roh)
    return email.message_from_bytes(roh, policy=_REGELN)  # type: ignore[arg-type]


def _kopfzeile(nachricht: Message, feld: str) -> str:
    """Alle Kopfzeilen dieses Namens, entschluesselt, mit Komma verbunden.

    `get()` gab nur die erste: zwei `To:`-Zeilen verloren still die zweite.
    Rohe 8-Bit-Bytes (`From: Hans M\xfcller`) ersetzte die Bibliothek durch
    `\ufffd`; sie werden hier aus der Rohfassung als UTF-8, sonst cp1252
    gelesen (Gegenpruefung 28.11.2026).
    """
    werte = []
    roh_alle = [w for n, w in getattr(nachricht, "raw_items", lambda: [])()
                if n.lower() == feld.lower()]
    try:
        alle = nachricht.get_all(feld) or []
    except Exception:  # noqa: BLE001
        # Ein kaputter Kopf (`From: .c',,=`) laesst den Kopfleser der
        # Standardbibliothek mit `IndexError` abstuerzen, und die ganze Mail
        # galt als unlesbar (gefunden mit tools/fuzz_leser.py). Die rohe
        # Zeile geht weiter, nicht verloren: sie traegt die Person.
        alle = list(roh_alle)
    for i, wert in enumerate(alle):
        roh = roh_alle[i] if i < len(roh_alle) else str(wert)
        if isinstance(roh, str) and re.search("[\udc80-\udcff]", roh):
            b = roh.encode("utf-8", "surrogateescape")
            try:
                text = b.decode("utf-8")
            except UnicodeDecodeError:
                text = b.decode("cp1252", "replace")
            text = " ".join(text.split())
            # Kodierte Woerter daneben (`=?utf-8?Q?…?=`) einzeln entschluesseln;
            # die ganze Zeile scheitert an den schon gelesenen 8-Bit-Zeichen.
            werte.append(_KODIERT.sub(_wort_entschluesselt, text))
            continue
        if isinstance(wert, _LangerKopf):
            werte.append(wert)
            continue
        try:
            werte.append(str(make_header(decode_header(str(wert)))))
        except Exception:  # noqa: BLE001, ein kaputter Kopf bleibt roh, statt die Mail zu verwerfen
            werte.append(str(wert))
    return ", ".join(w for w in werte if w)


# `Reply-To`, `Sender` und `Bcc` seit 2.5.1: bei Formular- und Ticketmails steht
# die eigentliche Person oft nur in `Reply-To` (Gegenpruefung 28.11.2026).
# `Resent-*` seit derselben Pruefung: eine umgeleitete Mail traegt dort, an wen
# und von wem.
# Dazu der Umschlag (`Return-Path`, `Delivered-To`, `X-Original-To`): dort
# steht oft die eigentliche Adresse eines Postfachs.
KOPFFELDER = ("Date", "From", "Sender", "Reply-To", "To", "Cc", "Bcc",
              "Resent-From", "Resent-Sender", "Resent-To", "Resent-Cc",
              "Resent-Bcc", "Return-Path", "Delivered-To", "X-Original-To",
              "Disposition-Notification-To", "Subject")


MAIL_TIEFE = 20
# Woerter fuer den Vergleich zweier Fassungen in `multipart/alternative`.
_WORT = re.compile(r"\w+")


def _mail_kopf(nachricht: Message) -> str:
    return "\n".join(f"{f}: {w}" for f in KOPFFELDER
                     if (w := _kopfzeile(nachricht, f)))


def _innere_nachrichten(teil: Any, hinweise: list[Hinweis]) -> list[Message]:
    """Die Nachrichten in einem `message/rfc822`- oder `message/global`-Teil.

    Ein solcher Teil darf laut RFC nicht base64 tragen, manche Programme tun es
    trotzdem; dann lag die weitergeleitete Mail als Base64-Text da.
    """
    kodierung = (teil.get("Content-Transfer-Encoding") or "").strip().lower()
    innen = teil.get_payload()
    if kodierung in ("base64", "quoted-printable"):
        import base64
        import quopri
        # Hat die Bibliothek den inneren Kopf schon gelesen (bei QP lesbar),
        # bleibt er, und nur der Rumpf wird entschluesselt. Vorher fielen
        # From, To und Subject der weitergeleiteten Mail weg.
        if isinstance(innen, list) and innen and len(innen[0].keys()) \
                and kodierung == "quoted-printable":
            # Kopf UND Rumpf: auch der Kopf kann QP-kodiert sein (`M=C3=BCller`).
            return [nachricht_lesen(quopri.decodestring(innen[0].as_bytes()))]
        if isinstance(innen, list) and innen and len(innen[0].keys()):
            roh = innen[0].as_bytes()
            for trenner in (b"\r\n\r\n", b"\n\n"):
                kopf, gefunden, rumpf = roh.partition(trenner)
                if gefunden:
                    rumpf = (quopri.decodestring(rumpf) if kodierung == "quoted-printable"
                             else base64.b64decode(rumpf, validate=False))
                    return [nachricht_lesen(kopf + trenner + rumpf)]
        roh = innen[0].get_payload() if isinstance(innen, list) and innen else str(innen)
        try:
            daten = (base64.b64decode(roh) if kodierung == "base64"
                     else quopri.decodestring(roh.encode("ascii", "replace")))
            return [nachricht_lesen(daten)]
        except Exception:  # noqa: BLE001
            # Ein leerer Befund ist keine Entwarnung: der Rohtext laeuft
            # weiter, aber die Namen darin sieht das Modell nicht als Namen.
            # Bis 2.7.0 geschah das wortlos (Gegenpruefung 5.12.2026, G3).
            hinweise.append(hinweis(
                "mail_innen_unlesbar", "Eine weitergeleitete Mail liess sich "
                "nicht entschluesseln; ihr Inhalt ist nicht geprueft"))
    innen = teil.get_payload()
    return list(innen) if isinstance(innen, list) else []


def _mail_teil(teil: Any, bloecke: list[str], hinweise: list[Hinweis], arten: set[str],
               tiefe: int = 0) -> None:
    """Einen MIME-Teil lesen, rekursiv, in Dokumentreihenfolge.

    Vorher wurden Klartext und HTML ueber die GANZE Mail flach gesammelt und am
    Ende entweder das eine oder das andere genommen: eine weitergeleitete
    HTML-Mail neben einem Klartextteil fiel still weg, ebenso Kalender,
    Visitenkarten und Anhaenge ohne Namen (Gegenpruefung 28.11.2026). Jetzt
    entscheidet `multipart/alternative` je Container, und alles andere kommt
    mit oder wird gemeldet.
    """
    if tiefe > MAIL_TIEFE:
        hinweise.append(hinweis("mail_tief", "Mail tiefer verschachtelt als "
                                f"{MAIL_TIEFE} Ebenen, Rest nicht gelesen",
                                tiefe=MAIL_TIEFE))
        return
    typ = teil.get_content_type()
    haupt = teil.get_content_maintype()
    if typ in ("message/rfc822", "message/global"):
        for innen in _innere_nachrichten(teil, hinweise):
            kopf = _mail_kopf(innen)
            if kopf:
                bloecke.append(kopf)
            _mail_teil(innen, bloecke, hinweise, arten, tiefe + 1)
        return
    if haupt == "message" and typ not in ("message/rfc822", "message/global"):
        # Seit der zweiten Pruefung jede andere Art (`message/rfc822-headers`
        # in Unzustellbarkeitsmeldungen …): Kopfbloecke als Zeilen, Text als
        # Text. Vorher stand dort die Darstellung eines Python-Objekts.
        nutzlast = teil.get_payload()
        if isinstance(nutzlast, list):
            for block in nutzlast:
                zeilen = [f"{n}: {w}" for n, w in block.items()]
                if zeilen:
                    bloecke.append("\n".join(zeilen))
        elif isinstance(nutzlast, str) and nutzlast.strip():
            bloecke.append(nutzlast.strip())
        return
    if typ in ("message/delivery-status", "message/disposition-notification"):
        # Eine Unzustellbarkeits- oder Lesebestaetigung: Bloecke aus Kopfzeilen
        # (`Final-Recipient: rfc822; …`). Vorher stand dort die Darstellung
        # eines Python-Objekts (Gegenpruefung 28.11.2026).
        for block in teil.get_payload() or []:
            zeilen = [f"{n}: {w}" for n, w in block.items()]
            if zeilen:
                bloecke.append("\n".join(zeilen))
        return
    if haupt == "multipart":
        kinder = teil.get_payload() or []
        if typ == "multipart/alternative":
            # Dieselbe Botschaft mehrfach: Klartext vor HTML, sonst das Letzte.
            # Ein LEERER oder als Anhang markierter Klartext zaehlt nicht; sonst
            # verschwand der HTML-Rumpf. Ein Kalender daneben ist keine zweite
            # Fassung, sondern eigener Inhalt, und aus den nicht gewaehlten
            # Fassungen werden Anhaenge gemeldet (Gegenpruefung 28.11.2026).
            def tauglich(k: Any) -> bool:
                if k.get_content_type() != "text/plain":
                    return False
                # Siehe unten: ein benannter, aber nicht als Anhang erklaerter
                # Klartext ist Rumpf.
                if (k.get_content_disposition() or "") == "attachment":
                    return False
                return bool(_teil_text(k).strip())
            wahl = next((k for k in kinder if tauglich(k)), None) or next(
                (k for k in reversed(kinder)
                 if k.get_content_type() not in ("text/plain", "text/calendar")),
                kinder[-1] if kinder else None)
            gewaehlt: list[str] = []
            if wahl is not None:
                _mail_teil(wahl, gewaehlt, hinweise, arten, tiefe + 1)
            bloecke.extend(gewaehlt)
            woerter = set(_WORT.findall(" ".join(gewaehlt).lower()))
            for k in kinder:
                if k is wahl:
                    continue
                # Jeder weitere Textteil ausser den zwei Fassungen (Kalender,
                # Visitenkarte …) ist eigener Inhalt.
                if k.get_content_maintype() == "text" and k.get_content_type() not in (
                        "text/plain", "text/html"):
                    _mail_teil(k, bloecke, hinweise, arten, tiefe + 1)
                    continue
                # Eine andere Fassung kommt dazu, sobald sie Woerter traegt,
                # die in der gewaehlten fehlen. «Dieselbe Botschaft» ist eine
                # Annahme, die der Absender nicht einhalten muss: ein
                # Klartext «Siehe HTML» liess den Namen im HTML-Teil still
                # wegfallen (Variantengenerator, 28.11.2026). Gleiche
                # Fassungen, der Normalfall, stehen weiter nur einmal da.
                andere: list[str] = []
                andere_arten: set[str] = set()
                _mail_teil(k, andere, hinweise, andere_arten, tiefe + 1)
                if set(_WORT.findall(" ".join(andere).lower())) - woerter:
                    bloecke.extend(andere)
                    arten |= andere_arten
            return
        for k in kinder:
            _mail_teil(k, bloecke, hinweise, arten, tiefe + 1)
        return
    # Ein Anhang ist, was als Anhang erklaert ist oder kein Text ist. Ein
    # Textteil mit Namen, aber `inline` (oder ohne Angabe), ist Rumpf: sonst
    # verwarf `multipart/alternative` HTML zugunsten eines benannten Klartexts
    # und warf danach diesen als Anhang weg (Gegenpruefung 28.11.2026).
    if (teil.get_content_disposition() or "") == "attachment" or (
            haupt not in ("text", "message")):
        name = teil.get_filename() or typ
        hinweise.append(hinweis("anhang_uebersprungen",
                                f"Anhang übersprungen: {name}", name=name))
        return
    text = _teil_text(teil, hinweise)
    # Ein Klartext, der in Wahrheit eine HTML-Seite ist. Roh kamen 34 000 Zeichen Tags und Stilangaben in den Text,
    # die Erkennung brauchte 30 s und hielt Attribute fuer Personendaten.
    if typ == "text/plain" and sieht_aus_wie_html(text):
        typ = "text/html"
    if typ == "text/html":
        text = html_zu_text(text)
        arten.add("html")
    else:
        arten.add("text")
    # Der Schnitt am Binaeren JE TEIL: vorher nach dem Zusammenfuegen, und
    # Binaeres am Ende des ersten Teils schnitt alle folgenden mit weg.
    text, weggelassen = text_bis_binaer(text)
    if weggelassen:
        hinweise.append(hinweis(
            "binaer_abgeschnitten",
            f"{weggelassen} Zeichen nach dem Textende sahen aus wie "
            f"Binärdaten und wurden weggelassen.", zeichen=weggelassen))
    if text.strip():
        bloecke.append(text)


# Ohne Wiederholung um `.*?`: `(?:<!--.*?-->\s*)*` lief bei einer Mail aus
# lauter `<!--` ohne Ende ueber Minuten (CodeQL py/redos, 20.12.2026), und
# Mails liest der Server selbst, nicht im Leseprozess mit Zeitgrenze.
# Kommentare am Anfang werden deshalb von Hand uebersprungen, linear.
_HTML_ANFANG = re.compile(r"<!doctype\s+html|<html[\s>]|<head[\s>]|<body[\s>]", re.I)


def sieht_aus_wie_html(text: str) -> bool:
    """Beginnt der Text, nach Leerraum und HTML-Kommentaren, wie eine Seite?"""
    i, n = 0, len(text)
    while True:
        while i < n and text[i].isspace():
            i += 1
        if not text.startswith("<!--", i):
            break
        ende = text.find("-->", i + 4)
        if ende < 0:
            return False
        i = ende + 3
    return _HTML_ANFANG.match(text, i, min(n, i + 64)) is not None


def mail_zu_text(nachricht: Message) -> tuple[str, list[Hinweis]]:
    """Mail zu Text: die tragenden Kopfzeilen, dann der Rumpf.

    `From`, `To` und `Cc` sind bei einem Support-Ticket die dichteste Stelle
    fuer Personendaten ueberhaupt — Name und Adresse zusammen. Sie wegzulassen
    hiesse, den Filter genau dort blind zu machen.

    Die uebrigen Kopfzeilen (Received, Message-ID, DKIM …) bleiben draussen:
    Sie enthalten Rechnernamen und Zufallszeichenfolgen, die das Modell mit
    Fallnummern verwechseln wuerde, und in einem ausgedruckten Mailverlauf
    stehen sie ohnehin nicht.
    """
    hinweise: list[Hinweis] = []
    kopf = _mail_kopf(nachricht)
    bloecke: list[str] = []
    arten: set[str] = set()
    if not nachricht.is_multipart() and nachricht.get_content_maintype() not in (
            "text", "message"):
        typ = nachricht.get_content_type()
        hinweise.append(hinweis(
            "kein_textteil", f"Die Mail hat keinen Textteil, nur {typ}.", art=typ))
    else:
        _mail_teil(nachricht, bloecke, hinweise, arten)
    if arten == {"html"}:
        hinweise.append(hinweis("nur_html",
                                "nur HTML-Teil vorhanden, grob entkleidet"))
    rumpf = "\n\n".join(bloecke)
    if not rumpf.strip():
        hinweise.append(hinweis("kein_rumpf", "kein Textrumpf gefunden"))
    return (kopf + "\n\n" + rumpf).strip(), hinweise


# ---------------------------------------------------------------------------
# Outlook `.msg` — OLE2, nicht MIME
# ---------------------------------------------------------------------------

# ⚠️ Die Stroeme, in denen ein `.msg` seinen Inhalt fuehrt. Der Name kodiert
# die Eigenschaft und ihren Typ: `001F` ist UTF-16LE, `001E` eine
# 8-Bit-Kodierung. Beide koennen vorkommen; welche, entscheidet Outlook.
#
#   3007  Erstellungszeit        0037  Betreff
#   0C1A  Absendername           0E04  An
#   0E03  Kopie                  1000  Rumpf
# Seit 2.5.1 auch `Bcc` (0E02) und `Reply-To` (0050); `From` und `Sender`
# getrennt, mit SMTP-Adresse statt Exchange-Pfad, dazu die Adressen aller
# Empfaenger und eine Meldung je Anhang (Gegenpruefung 28.11.2026).
MSG_FELDER = (
    ("To", "0E04"), ("Cc", "0E03"), ("Bcc", "0E02"),
    ("Reply-To", "0050"), ("Subject", "0037"),
)
# Das Datum ist keine Zeichenkette, sondern ein Zeitstempel (PT_SYSTIME) in
# `__properties_version1.0`. Bis 2.5 stand hier `3007` als Textstrom, den es
# nie gibt: das Datum fehlte immer (Gegenpruefung 27.11.2026). Gesendet,
# sonst zugestellt, sonst erstellt.
MSG_ZEITEN = (0x0039, 0x0E06, 0x3007)
MSG_RUMPF = "1000"
# ⚠️ Nur der reine Textrumpf. Ein `.msg` fuehrt daneben oft eine
# RTF-Fassung (`10090102`, komprimiert) und eine HTML-Fassung — die
# RTF-Entpackung braeuchte ein weiteres Paket, und HTML liegt meist auch
# als Text vor. Fehlt der Textrumpf, wird das GESAGT und nichts geraten.


def _msg_strom(ole: Any, kennung: str, vor: str = "") -> str:
    """Eine Eigenschaft aus dem `.msg` holen. Leer, wenn es sie nicht gibt.

    `vor` ist der Unterordner eines Empfaengers oder Anhangs.
    """
    for endung, kodierung in (("001F", "utf-16-le"), ("001E", None)):
        name = f"{vor}__substg1.0_{kennung}{endung}"
        if not ole.exists(name):
            continue
        roh = ole.openstream(name).read()
        if kodierung:
            return roh.decode(kodierung, errors="replace").rstrip("\x00")
        return entschluessle(roh)[0].rstrip("\x00")
    return ""


def _msg_rumpf_sonst(ole: Any) -> str:
    """Der Rumpf, wenn Outlook ihn nur als HTML (1013) oder gepacktes RTF (1009) fuehrt (seit 3.5.0)."""
    for kennung, lesen in (("1013", html_aus_bytes), ("1009", lambda r: rtf_zu_text(rtf_auspacken(r)))):
        name = f"__substg1.0_{kennung}0102"
        if ole.exists(name):
            text = lesen(ole.openstream(name).read()).strip()
            if text:
                return text
    html = _msg_strom(ole, "1013")
    return html_zu_text(html).strip() if html else ""


def _msg_person(ole: Any, namen: tuple[str, ...], adressen: tuple[str, ...]) -> str:
    """Name und Adresse. Ein Exchange-Pfad (`/O=…`) gilt nur, wenn es keine
    SMTP-Adresse gibt; er steht trotzdem im Text, damit er maskiert wird."""
    name = next((w for k in namen if (w := _msg_strom(ole, k).strip())), "")
    kandidaten = [w for k in adressen if (w := _msg_strom(ole, k).strip())]
    adresse = next((a for a in kandidaten if not a.upper().startswith("/O=")),
                   kandidaten[0] if kandidaten else "")
    if adresse and adresse not in name:
        return f"{name} <{adresse}>" if name else adresse
    return name


def _msg_ordner(ole: Any, vorne: str) -> list[str]:
    """Die Unterordner eines `.msg` mit diesem Anfang (Empfaenger, Anhaenge)."""
    liste = getattr(ole, "listdir", None)
    if liste is None:
        return []
    return sorted({teile[0] for teile in liste(streams=True, storages=True)
                   if len(teile) > 1 and teile[0].startswith(vorne)})


def _msg_zeit(ole: Any) -> str:
    """Das Datum aus der Eigenschaftstabelle, oder leer.

    Kopf 32 Byte, dann je Eigenschaft 16 Byte: Kennung (Typ in den unteren,
    Nummer in den oberen 16 Bit), Flaggen, Wert. Typ 0x0040 ist ein
    FILETIME: Hundertnanosekunden seit 1601, UTC.
    """
    import datetime
    import struct
    name = "__properties_version1.0"
    if not ole.exists(name):
        return ""
    roh = ole.openstream(name).read()
    gefunden = {}
    for i in range(32, len(roh) - 15, 16):
        kennung, _flaggen, wert = struct.unpack_from("<IIQ", roh, i)
        if kennung & 0xFFFF == 0x0040:
            gefunden[kennung >> 16] = wert
    for nummer in MSG_ZEITEN:
        wert = gefunden.get(nummer)
        if not wert:
            continue
        try:
            zeit = (datetime.datetime(1601, 1, 1)
                    + datetime.timedelta(microseconds=wert // 10))
        except OverflowError:
            continue
        return zeit.strftime("%d.%m.%Y %H:%M UTC")
    return ""


def msg_zu_text(pfad: Path | bytes) -> tuple[str, list[Hinweis]]:
    """Ein Outlook-`.msg` zu Text: dieselben Kopffelder, dann der Rumpf.

    Outlook speichert `.msg` als OLE2-Verbunddokument — dasselbe Behaeltnis
    wie das alte `.doc`, nicht verwandt mit dem Textformat einer `.eml`.
    `email.message_from_bytes` findet darin keine Kopfzeilen und reichte den
    ganzen Binaerklumpen als Rumpf durch.

    `olefile` ist die zweite Ausnahme von «keine neuen Abhaengigkeiten ausser
    fuer PDF», und sie ist klein gewaehlt: eine einzelne Python-Datei, BSD,
    ohne eigene Abhaengigkeiten. `extract_msg` haette `compressed_rtf`,
    `beautifulsoup4` und `tzlocal` mitgebracht.

    Dieselben fuenf Kopffelder wie bei der `.eml`, aus demselben Grund:
    `From`, `To` und `Cc` sind die dichteste Stelle fuer Personendaten
    ueberhaupt.
    """
    try:
        import olefile
    except ImportError:
        raise Abbruch(
            "Fuer Outlook-Nachrichten (.msg) fehlt `olefile`.\n"
            "  pip install olefile\n"
            "  Oder in Outlook «Speichern unter» -> .eml waehlen.",
            schluessel="msg_ohne_olefile")

    hinweise: list[Hinweis] = []
    try:
        # Inhalt als Datei-Objekt, nie als blosse Bytes: `olefile` nimmt
        # Bytes unter 1536 als DATEINAMEN (seit 2.9.0 aus dem Speicher, O8-G5).
        import io
        ole = olefile.OleFileIO(io.BytesIO(pfad) if isinstance(pfad, bytes)
                                else str(pfad))
    except Exception as e:
        # ⚠️ Nicht nur `OSError`. `olefile` meldet einen kaputten Kopf mit
        # `ValueError` aus `struct` («bytes length not a multiple of item
        # size») — eine Meldung, die dem Anwender nichts sagt. Was er
        # braucht, ist der Ausweg.
        #
        # ⚠️ Ein `Abbruch` mit Schluessel, kein `ValueError`. Bis 2.8 stand
        # hier `ValueError`, und `begruendet` laesst den Text einer fremden
        # Ausnahme aus der Antwort: der Ausweg kam nie an, die Oberflaeche
        # sagte nur «Datei nicht lesbar» (gefunden mit tools/fuzz_leser.py).
        raise Abbruch(
            f"Kein lesbares Outlook-.msg ({type(e).__name__}). "
            "In Outlook «Speichern unter» -> .eml waehlen, oder den Text "
            "von Hand einfuegen.", schluessel="msg_unlesbar") from e
    try:
        zeilen = []
        datum = _msg_zeit(ole)
        if datum:
            zeilen.append(f"Date: {datum}")
        # `From` ist, in wessen Namen gesendet wurde (0042/0065, SMTP 5D02),
        # `Sender`, wer es tat (0C1A/0C1F, SMTP 5D01).
        absender = _msg_person(ole, ("0042", "0C1A"), ("5D02", "0065", "5D01", "0C1F"))
        sender = _msg_person(ole, ("0C1A",), ("5D01", "0C1F"))
        if absender:
            zeilen.append(f"From: {absender}")
        if sender and sender != absender:
            zeilen.append(f"Sender: {sender}")
        for feld, kennung in MSG_FELDER:
            wert = _msg_strom(ole, kennung).strip()
            if wert:
                zeilen.append(f"{feld}: {wert}")
        empfaenger = []
        for vor in _msg_ordner(ole, "__recip_version1.0_"):
            name = _msg_strom(ole, "3001", vor + "/").strip()
            adresse = (_msg_strom(ole, "39FE", vor + "/")
                       or _msg_strom(ole, "3003", vor + "/")).strip()
            if adresse and adresse not in name:
                empfaenger.append(f"{name} <{adresse}>" if name else adresse)
            elif name:
                empfaenger.append(name)
        if empfaenger:
            zeilen.append("Empfaenger: " + ", ".join(empfaenger))
        for vor in _msg_ordner(ole, "__attach_version1.0_"):
            if ole.exists(f"{vor}/__substg1.0_3701000D"):
                name = "(eingebettete Nachricht)"
            else:
                name = (_msg_strom(ole, "3707", vor + "/")
                        or _msg_strom(ole, "3704", vor + "/")).strip() or "(Anhang)"
            hinweise.append(hinweis("anhang_uebersprungen",
                                    f"Anhang übersprungen: {name}", name=name))
        rumpf = _msg_strom(ole, MSG_RUMPF)
        if not rumpf.strip():
            rumpf = _msg_rumpf_sonst(ole)
    finally:
        ole.close()

    if not rumpf.strip():
        # ⚠️ NICHT raten. Liegt der Rumpf nur als RTF oder HTML vor, ist
        # er nicht da, wo wir nachsehen — das zu verschweigen hiesse, eine
        # leere Maskierung als Entwarnung auszugeben.
        hinweise.append(hinweis(
            "msg_ohne_textrumpf",
            "Die .msg hat keinen lesbaren Textrumpf. "
            "In Outlook «Speichern unter» -> .eml waehlen."))

    # ⚠️ Auch hier der Schnitt: ein `.msg` fuehrt Anhaenge im selben
    # Behaeltnis, und ein falsch benannter Strom brauchte nur einmal
    # durchzurutschen.
    rumpf, weggelassen = text_bis_binaer(rumpf)
    if weggelassen:
        hinweise.append(hinweis(
            "binaer_abgeschnitten",
            f"{weggelassen} Zeichen nach dem Textende sahen aus wie "
            f"Binärdaten und wurden weggelassen.", zeichen=weggelassen))

    kopf = "\n".join(zeilen)
    return (kopf + "\n\n" + rumpf).strip(), hinweise


def _cp1252_fuer_fehler(fehler: UnicodeDecodeError) -> tuple[str, int]:
    stueck = fehler.object[fehler.start:fehler.end]
    return stueck.decode("cp1252", "replace"), fehler.end


import codecs as _codecs  # noqa: E402
# Die Typangabe der Standardbibliothek verlangt UnicodeError; ausgeloest wird
# hier nur beim Dekodieren, also immer mit UnicodeDecodeError.
_codecs.register_error("maschera_cp1252", _cp1252_fuer_fehler)  # type: ignore[arg-type]


def _teil_text(teil: Any, hinweise: list[Hinweis] | None = None) -> str:
    """Ein Textteil als Text.

    Zwei Faelle seit 2.5.1 (Gegenpruefung 28.11.2026):
    - `iso-8859-1` wird wie cp1252 gelesen, wie es Browser tun (WHATWG).
      Sonst wurden «„Müller“ – €» zu Steuerzeichen, und der Schnitt am
      Binaeren warf den ganzen Text weg.
    - Ein als UTF-8 erklaerter Teil mit einzelnen falschen Bytes (eine alte
      Signatur in Latin-1) kippte ganz nach cp1252 («BrÃ¼lhart»). Jetzt
      bleibt UTF-8, und nur die falschen Bytes werden als cp1252 gelesen;
      ein Hinweis sagt es.
    """
    roh = teil.get_payload(decode=True)
    if roh is None:
        return str(teil.get_payload())
    zeichensatz = (teil.get_content_charset() or "").lower()
    if zeichensatz in ("iso-8859-1", "latin-1", "latin1", "us-ascii", "ascii", "windows-1252", "cp1252"):
        # Umlaute, die zufaellig gueltiges UTF-8 bilden, gibt es in echtem
        # Latin-1 nicht: die Angabe ist falsch («ZoÃ«», 24.12.2026).
        zeichensatz = "cp1252"
        if not roh.isascii():
            try:
                return roh.decode("utf-8")
            except UnicodeDecodeError:
                pass
    if zeichensatz_erlaubt(zeichensatz):
        try:
            return roh.decode(zeichensatz)
        except UnicodeDecodeError:
            if zeichensatz in ("utf-8", "utf8"):
                if hinweise is not None:
                    hinweise.append(hinweis(
                        "kodierung_gemischt",
                        "Text als UTF-8 erklärt, mit einzelnen Bytes in einer "
                        "anderen Kodierung; diese als Windows-1252 gelesen"))
                return roh.decode("utf-8", "maschera_cp1252")
        except LookupError:
            pass
    return entschluessle(roh)[0]


