"""Dokumente einlesen — Text, Mail, PDF, DOCX.

Eine Stelle für alles, was aus einer Datei reinen Text macht. Benutzt von
`filter_document.py` und `eval_documents.py`.

**Grundsatz: lieber zuviel Text als zuwenig.** Was hier verlorengeht, kann der
Filter nicht maskieren, weil er es nie sieht. Deshalb kommen bei einer Mail
auch die Kopfzeilen mit — gerade dort stehen die Personendaten. Wo doch etwas
ausgelassen wird, sagt es ein Hinweis: eine stille Auslassung wäre eine
Leckquelle mit leerem Befund.

Keine neuen Abhängigkeiten ausser für PDF: `.txt`, `.md`, `.eml`, `.mbox` und
`.docx` laufen über die Standardbibliothek — ein `.docx` ist ein ZIP mit XML
darin. PDF braucht `pymupdf`.
"""

from __future__ import annotations

from collections.abc import Iterator
from email.message import Message
from typing import Any

import email
import email.policy
import json
import re
import subprocess
import sys
import zlib
from dataclasses import dataclass
from email.header import decode_header, make_header
from pathlib import Path

if __name__ == "__main__":
    # Als Leseprozess gestartet. Der Projektstamm, aus dem dieses Modul
    # liest, wird hier selbst gesetzt, unabhaengig vom Arbeitsverzeichnis.
    # Seit 2.7.0 liegt die Datei in `core/` (vorher `tools/`).
    # Python setzt den Ordner des Skripts (`core/`) an die erste Stelle; dort
    # liegen Module wie `prozess.py`, die keinen Namen der Standardbibliothek
    # verdecken sollen. Er wird durch den Projektstamm ersetzt.
    _kern = Path(__file__).resolve().parent
    if sys.path and Path(sys.path[0] or ".").resolve() == _kern:
        del sys.path[0]
    sys.path[:0] = [str(_kern.parent)]

from core.hinweise import Abbruch, hinweis

# Die deutschen Namen der Word-Teile, die nicht gelesen werden. Sie stehen
# hier fuer `hinweis(..., text=...)`; die vier uebrigen Sprachen stehen
# unter denselben Schluesseln in `app/static/js/`.
TEIL_NAMEN = {
    "t_kopfzeilen": "Kopfzeilen",
    "t_fusszeilen": "Fusszeilen",
    "t_kommentare": "Kommentare",
    "t_fussnoten": "Fussnoten",
    "t_endnoten": "Endnoten",
    "t_metadaten": "Dokumenteigenschaften (Autor, Firma …)",
    "t_einbettungen": "eingebettete Dateien",
    "t_diagramme": "Diagramme und SmartArt",
    "t_bilder": "Bilder (Scans?)",
    "t_geloescht": "geloeschter Text der Aenderungsverfolgung",
    "t_feldbefehle": "Feldbefehle (etwa Links)",
    "t_autoren": "Autoren der Aenderungsverfolgung",
    "t_alttexte": "Alternativtexte von Bildern",
    "t_unlesbar": "Teile, die sich nicht entpacken liessen",
}

# Koepfe, an denen eine Binaerdatei zu erkennen ist: OLE2 (.doc, .msg, .xls),
# ZIP (.docx, .odt, .xlsx), PDF, PNG, JPEG, GIF.
BINAERKOEPFE = (b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1", b"PK\x03\x04", b"%PDF-",
                b"\x89PNG", b"\xff\xd8\xff", b"GIF8")

TEXTENDUNGEN = {".txt", ".md", ".log", ".text", ".csv", ".json", ""}
MAILENDUNGEN = {".eml", ".msg"}

# ⚠️ Die Signatur eines OLE2-Verbunddokuments. Outlook `.msg`, altes
# `.doc`, `.xls` und `.ppt` tragen sie alle. Geprueft wird sie und nicht
# die Endung — eine Datei mit falschem Namen bleibt, was sie ist.
OLE2 = bytes.fromhex("d0cf11e0a1b11ae1")
PDFENDUNGEN = {".pdf"}
DOCXENDUNGEN = {".docx"}
SAMMELENDUNGEN = {".mbox"}

# ⚠️ `.doc` ist das alte binaere Word-Format und steht NICHT in `ALLE`. Ohne
# diesen Eintrag fiele es in die Textendungen — `entschluessle` faende
# irgendeine Kodierung, die nie scheitert (cp1252 nimmt jedes Byte an), und
# der Filter arbeitete auf Binaermuell. Ein leerer Befund saehe dann aus wie
# «nichts gefunden» und hiesse «nichts gelesen».
ALTE_WORDENDUNGEN = {".doc", ".dot"}

ALLE = (TEXTENDUNGEN | MAILENDUNGEN | PDFENDUNGEN | DOCXENDUNGEN
        | SAMMELENDUNGEN)

# Reihenfolge zaehlt: utf-8-sig vor utf-8, sonst bleibt die Byte-Order-Mark als
# unsichtbares Zeichen am Textanfang stehen und verschiebt alle Offsets um eins.
KODIERUNGEN = ("utf-8-sig", "utf-8", "cp1252", "iso-8859-1")


@dataclass
class Dokument:
    text: str
    kennung: str          # eindeutiger Name, auch bei Mails aus einer mbox
    format: str           # text | eml | pdf | mbox
    hinweise: list[dict]  # was beim Lesen aufgefallen ist, s. `core.hinweise`


# ---------------------------------------------------------------------------
# Text
# ---------------------------------------------------------------------------

def entschluessle(roh: bytes) -> tuple[str, str]:
    """Bytes zu Text, mit erkannter Kodierung.

    UTF-8 anzunehmen ist im Schweizer Schriftverkehr falsch: Altsysteme und
    Windows-Ausgaben liefern cp1252. Ein Absturz beim Einlesen ist harmlos,
    ein still ersetztes Zeichen nicht — `Müller` als `M?ller` waere ein Name,
    den weder Regex noch Modell wiedererkennt.
    """
    # UTF-16 mit Kennung zuerst: cp1252 nimmt auch diese Bytes an, und es
    # entstand Text mit Nullbytes (Gegenpruefung 28.11.2026).
    if roh.startswith((b"\xff\xfe", b"\xfe\xff")):
        return roh.decode("utf-16", errors="replace"), "utf-16"
    for k in KODIERUNGEN:
        try:
            return roh.decode(k), k
        except UnicodeDecodeError:
            continue
    # Letzter Ausweg: nichts wegwerfen, aber deutlich melden.
    return roh.decode("utf-8", errors="replace"), "utf-8 (mit Ersatzzeichen)"


# ---------------------------------------------------------------------------
# Mail
# ---------------------------------------------------------------------------

# HTML mit dem Parser der Standardbibliothek, nicht mit Mustern (seit 2.5.1).
# Das Muster `<[^>]+>` loeschte alles zwischen einem `<` und dem naechsten `>`:
# «Betrag < 500 CHF fuer Hans Muster > 100» wurde zu «Betrag 100», und
# «Hans Muster <hans@example.ch>» verlor die Adresse. Inline-Tags wurden zu
# Leerzeichen und zerrissen Woerter: «hans<span>.</span>muster@…»
# (Gegenpruefung 28.11.2026).
_HTML_BLOCK = frozenset("""address article aside blockquote br dd div dl dt fieldset
    figcaption figure footer form h1 h2 h3 h4 h5 h6 header hr li main nav ol p
    pre section table tbody td tfoot th thead tr ul""".split())
_HTML_BEKANNT = _HTML_BLOCK | frozenset("""a abbr b bdi bdo big body caption center
    cite code col colgroup data del dfn em font head html i img input ins kbd
    label link mark meta o:p q s samp small span strike strong sub sup time
    title tt u var wbr""".split())
# `head` gehoert NICHT hierher: in HTML5 ist `</head>` freiwillig, und ein
# `<body>` ohne es liess den ganzen Rumpf stumm (Gegenpruefung 28.11.2026).
_HTML_STUMM = frozenset({"script", "style", "title", "template"})


def html_zu_text(roh: str) -> str:
    """HTML zu Text. Bloecke werden Zeilen, Inline-Tags verschwinden ohne Spur.

    Ein `<…>`, das kein HTML-Tag ist (`<hans@example.ch>`), bleibt als Text
    stehen: genau dort stehen in Mails Name und Adresse.
    """
    from html.parser import HTMLParser

    class Leser(HTMLParser):
        def __init__(self) -> None:
            super().__init__(convert_charrefs=True)
            self.teile: list[str] = []
            self.stumm = 0

        def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
            werte = dict(attrs)
            # Was nur in einem Attribut steht und Personendaten traegt: das
            # Ziel eines Mail-Links und der Ersatztext eines Bildes.
            if tag == "body":
                # `<body>` beendet den Kopf: ein ungeschlossenes `<title>`
                # verschluckte sonst den ganzen Rumpf (Gegenpruefung 28.11.2026).
                self.stumm = 0
            ziel = (werte.get("href") or "").strip()
            if tag == "a" and not self.stumm and ziel.lower().startswith(("mailto:", "tel:")):
                from urllib.parse import unquote
                rest = unquote(ziel.split(":", 1)[1])
                self.teile.append(" " + re.sub(r"[?&]", " ", rest) + " ")
            wert = (werte.get("value") or "").strip()
            if tag == "input" and wert and not self.stumm:
                self.teile.append(f" {wert} ")
            alt = (werte.get("alt") or "").strip()
            if tag == "img" and alt and not self.stumm:
                self.teile.append(f" {alt} ")
            if tag in _HTML_STUMM:
                self.stumm += 1
            elif tag in _HTML_BLOCK:
                self.teile.append("\n")
            elif tag not in _HTML_BEKANNT and not self.stumm:
                self.teile.append(self.get_starttag_text() or "")

        def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
            werte = dict(attrs)
            alt = (werte.get("alt") or "").strip()
            if tag == "img" and alt and not self.stumm:
                self.teile.append(f" {alt} ")
            if tag in _HTML_BLOCK:
                self.teile.append("\n")
            elif tag not in _HTML_BEKANNT and not self.stumm:
                self.teile.append(self.get_starttag_text() or "")

        def handle_endtag(self, tag: str) -> None:
            if tag in _HTML_STUMM:
                self.stumm = max(0, self.stumm - 1)
            elif tag in _HTML_BLOCK:
                self.teile.append("\n")

        def handle_data(self, data: str) -> None:
            if not self.stumm:
                self.teile.append(data)

        def handle_comment(self, data: str) -> None:
            # Outlook-Bedingungskommentare (`<!--[if mso]>…<![endif]-->`)
            # tragen sichtbaren Inhalt.
            if data.startswith("[if") and ">" in data and not self.stumm:
                innen = data.split(">", 1)[1].rsplit("<![endif]", 1)[0]
                self.teile.append(" " + html_zu_text(innen) + " ")

    # `<title>` und `<textarea>` liest der Parser bis zum schliessenden Tag als
    # reinen Text. Fehlt das Ende, waere der ganze Rumpf Titel geworden
    # (Gegenpruefung 28.11.2026); dann zaehlt das oeffnende Tag nicht.
    for name in ("title", "textarea"):
        if re.search(rf"<{name}\b", roh, re.I) and not re.search(rf"</{name}\s*>", roh, re.I):
            roh = re.sub(rf"<{name}\b[^>]*>", " ", roh, flags=re.I)
    leser = Leser()
    leser.feed(roh)
    leser.close()
    s = "".join(leser.teile)
    s = re.sub(r"[ \t\u00a0]{2,}", " ", s)
    s = re.sub(r" *\n *", "\n", s)
    return re.sub(r"\n{3,}", "\n\n", s).strip()


# WO TEXT AUFHOERT UND BINAERES ANFAENGT.
#
# Eine `.eml` aus Outlook kann nach dem Text einen Binaerteil tragen; im
# Mailprogramm endet sie nach «Liebe Gruesse», eingelesen folgten sonst
# seitenweise Steuerzeichen.
#
# `cp1252` UND `iso-8859-1` DECODIEREN JEDES BYTE. Sie werfen nie, und das
# ist bei echtem Text genau richtig — `entschluessle()` gibt es, damit
# `Müller` nicht zu `M?ller` wird. Bei Binaerem heisst dieselbe Eigenschaft:
# aus einem Bild wird klaglos «Text», und kein Fehler faellt an.
#
# Was hier zaehlt, ist nicht die Kodierung, sondern die LESBARKEIT.
_UNLESBAR = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f\ufffd]")

# Ein Block, ueber den geurteilt wird, und ab welchem Anteil er als
# unlesbar gilt. 200 Zeichen sind lang genug, dass ein einzelnes
# Sonderzeichen nichts ausmacht, und kurz genug, dass der Schnitt nahe an
# der Stelle sitzt, an der der Text wirklich aufhoert.
_BLOCKLAENGE = 200
_UNLESBAR_ANTEIL = 0.2
# Wie weit vor dem Schnitt noch nach dem Anfang der Zone gesucht wird.
_RUECKBLICK = 120


def text_bis_binaer(roh: str) -> tuple[str, int]:
    """Text bis zur ersten binaeren Stelle. Gibt Text und Rest zurueck.

    ⚠️ ABGESCHNITTEN, NICHT VERWORFEN. Wer eine Mail einliest, deren
    zweite Haelfte Binaeres ist, will die erste Haelfte — und er will
    WISSEN, dass etwas fehlt. Beides zu verschweigen waere der Fall, gegen
    den in diesem Projekt der Satz steht: ein leerer Befund ist keine
    Entwarnung.

    ⚠️ Und es wird NICHT gefiltert, sondern GESCHNITTEN. Einzelne
    Steuerzeichen aus einem Text zu entfernen aendert Textstellen, und
    Textstellen sind das, worueber die ganze Kette rechnet.
    """
    if not roh:
        return roh, 0
    for anfang in range(0, len(roh), _BLOCKLAENGE):
        block = roh[anfang:anfang + _BLOCKLAENGE]
        if len(_UNLESBAR.findall(block)) / len(block) <= _UNLESBAR_ANTEIL:
            continue
        # ⚠️ Geschnitten wird am ERSTEN unlesbaren Zeichen des Blocks, nicht
        # am Blockanfang. Sonst faellt der lesbare Text, der im selben Block
        # noch davor steht, mit weg — und genau der ist der Grund, warum
        # jemand die Mail einliest.
        erstes = _UNLESBAR.search(block)
        schnitt = anfang + (erstes.start() if erstes else 0)
        # Nicht zurueck bis zum letzten Zeilenumbruch — der liegt oft im
        # Binaeren: ein Bild enthaelt das Byte 0x0a so gut wie jedes andere.
        #
        # Aber zurueck bis zum Anfang der schmutzigen Zone. Der Block, der
        # anschlaegt, ist selten der erste mit Binaerem: davor steht meist schon
        # ein Stueck, das fuer sich allein unter der Schwelle blieb (ein PNG-Kopf
        # hat viel druckbares ASCII).
        #
        # Zwei unlesbare Zeichen im Fenster, nicht eines: ein einzelnes
        # Steuerzeichen kommt in echtem Text vor und soll den Schnitt nicht
        # hundert Zeichen weiter nach vorne ziehen.
        while schnitt > 0:
            fenster = max(0, schnitt - _RUECKBLICK)
            treffer = _UNLESBAR.findall(roh, fenster, schnitt)
            if len(treffer) < 2:
                break
            # Nicht None: `findall` fand eben mindestens zwei Treffer.
            schnitt = _UNLESBAR.search(roh, fenster, schnitt).start()  # type: ignore[union-attr]
        return roh[:schnitt].rstrip(), len(roh) - schnitt
    return roh, 0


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
    for i, wert in enumerate(nachricht.get_all(feld) or []):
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
            def wort(m: re.Match[str]) -> str:
                try:
                    return str(make_header(decode_header(m.group(0))))
                except Exception:  # noqa: BLE001
                    return m.group(0)
            text = re.sub(r"=\?[^?\s]+\?[QqBb]\?[^?\s]*\?=", wort, text)
            werte.append(text)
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


def _innere_nachrichten(teil: Any) -> list:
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
            return [email.message_from_bytes(quopri.decodestring(innen[0].as_bytes()),
                                             policy=email.policy.default)]
        if isinstance(innen, list) and innen and len(innen[0].keys()):
            roh = innen[0].as_bytes()
            for trenner in (b"\r\n\r\n", b"\n\n"):
                kopf, gefunden, rumpf = roh.partition(trenner)
                if gefunden:
                    rumpf = (quopri.decodestring(rumpf) if kodierung == "quoted-printable"
                             else base64.b64decode(rumpf, validate=False))
                    return [email.message_from_bytes(kopf + trenner + rumpf,
                                                     policy=email.policy.default)]
        roh = innen[0].get_payload() if isinstance(innen, list) and innen else str(innen)
        try:
            daten = (base64.b64decode(roh) if kodierung == "base64"
                     else quopri.decodestring(roh.encode("ascii", "replace")))
            return [email.message_from_bytes(daten, policy=email.policy.default)]
        except Exception:  # noqa: BLE001
            pass
    innen = teil.get_payload()
    return list(innen) if isinstance(innen, list) else []


def _mail_teil(teil: Any, bloecke: list[str], hinweise: list[dict], arten: set,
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
        for innen in _innere_nachrichten(teil):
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


def mail_zu_text(nachricht: Message) -> tuple[str, list[dict]]:
    """Mail zu Text: die tragenden Kopfzeilen, dann der Rumpf.

    `From`, `To` und `Cc` sind bei einem Support-Ticket die dichteste Stelle
    fuer Personendaten ueberhaupt — Name und Adresse zusammen. Sie wegzulassen
    hiesse, den Filter genau dort blind zu machen.

    Die uebrigen Kopfzeilen (Received, Message-ID, DKIM …) bleiben draussen:
    Sie enthalten Rechnernamen und Zufallszeichenfolgen, die das Modell mit
    Fallnummern verwechseln wuerde, und in einem ausgedruckten Mailverlauf
    stehen sie ohnehin nicht.
    """
    hinweise: list[dict] = []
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


def msg_zu_text(pfad: Path) -> tuple[str, list[dict]]:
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

    hinweise: list[dict] = []
    try:
        ole = olefile.OleFileIO(str(pfad))
    except Exception as e:  # noqa: BLE001
        # ⚠️ Nicht nur `OSError`. `olefile` meldet einen kaputten Kopf mit
        # `ValueError` aus `struct` («bytes length not a multiple of item
        # size») — eine Meldung, die dem Anwender nichts sagt. Was er
        # braucht, ist der Ausweg.
        raise ValueError(
            f"Kein lesbares Outlook-.msg ({type(e).__name__}). "
            "In Outlook «Speichern unter» -> .eml waehlen, oder den Text "
            "von Hand einfuegen.")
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
    finally:
        ole.close()

    if not rumpf.strip():
        # ⚠️ NICHT raten. Liegt der Rumpf nur als RTF oder HTML vor, ist
        # er nicht da, wo wir nachsehen — das zu verschweigen hiesse, eine
        # leere Maskierung als Entwarnung auszugeben.
        hinweise.append(hinweis(
            "msg_ohne_textrumpf",
            "Die .msg hat keinen reinen Textrumpf (nur RTF oder HTML). "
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


def _teil_text(teil: Any, hinweise: list | None = None) -> str:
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
    if zeichensatz in ("iso-8859-1", "latin-1", "latin1", "us-ascii", "ascii"):
        zeichensatz = "cp1252"
    if zeichensatz:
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


# ---------------------------------------------------------------------------
# PDF
# ---------------------------------------------------------------------------

# ⚠️ KEIN BROTLI AN MUPDF (CVE-2026-111497, Schreibzugriff ausserhalb des
# Puffers im Brotli-Decoder). PyMuPDF bringt Brotli 1.2.0 statisch mit, und
# keine Fassung hat den Fix. Gemessen am 31.10.2026 mit harmlosen Proben:
# MuPDF dekodiert `/Filter` und ebenso `/F`, `BrotliDecode` und ebenso `Br`,
# als Name, im Array, indirekt, mit #xx im Namen, und in Inline-Bildern schon
# beim Textauszug. Ein kaputter Brotli-Strom laesst es zudem haengen.
#
# NICHT SUCHEN, UEBERSCHREIBEN. Die erste Fassung suchte Schluessel und Wert
# und liess sich mit Kommentaren, Strings und verschachtelten Schluesseln
# umgehen (Gegenlese 31.10.2026). Jetzt wird jeder Brotli-Name in der Datei
# durch einen gleich langen, unbekannten Namen ersetzt, wo immer er steht. Dann
# gibt es keinen Filter mehr, den MuPDF aufrufen koennte, und es braucht keinen
# Kontext. Was erst nach dem Dekodieren sichtbar wird (Objektstroeme, Inline-
# Bilder), prueft `pdf_pruefen()` nach dem Oeffnen und vor dem Textauszug.
_PDF_ZEICHEN = rb"[^\s\x00/\[\]<>()%{}]"
_PDF_NAME = re.compile(rb"/" + _PDF_ZEICHEN + rb"*")
_PDF_HEX = re.compile(rb"#([0-9A-Fa-f]{2})")
_PDF_BROTLI = (b"/Br", b"/BrotliDecode")
_PDF_ERSATZ = b"/~b"
_PDF_LEER = rb"[\s\x00]"
_PDF_KOMMENTAR = re.compile(rb"%[^\r\n]*")
# Ein String ohne Verschachtelung. Ein `%` darin ist kein Kommentar: `(100%)`
# loeschte sonst den Rest der Zeile samt `/Filter` (Gegenpruefung 27.11.2026).
_PDF_STRING = re.compile(rb"\((?:[^()\\]|\\.)*\)", re.S)


_PDF_LEXEM = re.compile(rb"[(%]|\bstream(?:\r\n|\r|\n)")


def _pdf_klartext(daten: bytes) -> bytes:
    """Die Datei ohne Strings, Kommentare und Strominhalte, in EINEM Durchgang.

    Drei Suchmuster nacheinander liessen sich gegeneinander ausspielen: ein
    Kommentar `% (` vor einem String mit `%` loeschte das Woerterbuch samt
    Filter, ein `]` in einem Kommentar beendete das Filter-Array, und ein
    `trailer << /Encrypt >>` im INHALT eines Stroms galt als Verschluesselung
    (Gegenpruefung 28.11.2026). Von links nach rechts gelesen wie von MuPDF:
    was in einem String steht, ist kein Kommentar, was in einem Kommentar
    steht, kein String, und ein Strominhalt ist keines von beiden.
    """
    aus = bytearray()
    i, n = 0, len(daten)
    while i < n:
        m = _PDF_LEXEM.search(daten, i)
        if not m:
            aus += daten[i:]
            break
        aus += daten[i:m.start()]
        j = m.start()
        if daten[j:j + 1] == b"%":
            ende = j
            while ende < n and daten[ende] not in b"\r\n":
                ende += 1
            aus += b" "
            i = ende
        elif daten[j:j + 1] == b"(":
            tiefe, k = 0, j
            while k < n:
                c = daten[k]
                if c == 0x5C:          # Backslash
                    k += 2
                    continue
                if c == 0x28:
                    tiefe += 1
                elif c == 0x29:
                    tiefe -= 1
                    if tiefe == 0:
                        break
                k += 1
            aus += b" "
            i = k + 1
        else:                          # stream … endstream ueberspringen
            ende = daten.find(b"endstream", m.end())
            aus += b" stream "
            i = n if ende < 0 else ende
    return bytes(aus)


def _strom_auspacken(kopf: bytes, daten: bytes) -> bytes | None:
    """Ein Strom nach seinen Filtern im Klartext: Flate, ASCIIHex, ASCII85,
    dazu ein PNG-Praediktor. None, wenn es nicht geht."""
    import base64
    filter_ = re.findall(rb"/(FlateDecode|Fl|ASCIIHexDecode|AHx|ASCII85Decode|A85)\b", kopf)
    try:
        for f in filter_:
            if f in (b"ASCIIHexDecode", b"AHx"):
                daten = bytes.fromhex(re.sub(rb"[^0-9A-Fa-f]", b"", daten.split(b">")[0]).decode())
            elif f in (b"ASCII85Decode", b"A85"):
                daten = base64.a85decode(daten.split(b"~>")[0] + b"~>", adobe=True)
            else:
                daten = zlib.decompressobj().decompress(daten, _PDF_AUSGEPACKT)
    except Exception:  # noqa: BLE001
        return None
    spalten = re.search(rb"/Columns\s+(\d+)", kopf)
    if re.search(rb"/Predictor\s+1[0-5]\b", kopf) and spalten:
        breite, zeilen, vorher = int(spalten[1]), bytearray(), bytearray(int(spalten[1]))
        for a in range(0, len(daten), breite + 1):
            art, zeile = daten[a], bytearray(daten[a + 1:a + 1 + breite])
            for x in range(len(zeile)):
                links = zeile[x - 1] if x else 0
                oben = vorher[x] if x < len(vorher) else 0
                if art == 1:
                    zeile[x] = (zeile[x] + links) & 255
                elif art == 2:
                    zeile[x] = (zeile[x] + oben) & 255
                elif art == 3:
                    zeile[x] = (zeile[x] + (links + oben) // 2) & 255
            zeilen += zeile
            vorher = zeile
        daten = bytes(zeilen)
    return daten


def _verschluesselt(daten: bytes) -> bool:
    """`/Encrypt` im Trailer oder im Woerterbuch eines Xref-Stroms.

    Irgendwo in der Datei genuegte nicht: ein Koederobjekt `<</Encrypt 1>>`
    schaltete sonst die Pruefung der Objektstroeme ab (Gegenpruefung
    28.11.2026).
    """
    for t in re.finditer(rb"trailer\s*<<", daten):
        if _PDF_ENTSCHLUESSELT.search(daten, t.end(), t.end() + 4096):
            return True
    for t in re.finditer(rb"/Type\s*/XRef(?!" + _PDF_ZEICHEN + rb")", daten):
        anfang = daten.rfind(b"obj", 0, t.start())
        ende = daten.find(b"stream", t.end())
        if anfang >= 0 and ende >= 0 and _PDF_ENTSCHLUESSELT.search(daten, anfang, ende):
            return True
    return False
_PDF_FILTERSCHLUESSEL = re.compile(rb"/(Filter|F)(?!" + _PDF_ZEICHEN + rb")")
_PDF_VERWEIS = re.compile(rb"[+]?(\d+)" + _PDF_LEER + rb"+[+]?(\d+)"
                          + _PDF_LEER + rb"+R(?!" + _PDF_ZEICHEN + rb")")
# `stream` endet mit CRLF, LF oder einem blossen CR: MuPDF nimmt alle drei.
# Nur `\r?\n` uebersah den dritten (Gegenpruefung 27.11.2026).
_PDF_STROM = re.compile(rb"\bstream(?:\r\n|\r|\n)")
_PDF_OBJSTM_KOPF = re.compile(rb"[\s\x00]*\d+[\s\x00]+\d+[\s\x00]")
_PDF_ENTSCHLUESSELT = re.compile(rb"/Encrypt(?!" + _PDF_ZEICHEN + rb")")
_PDF_AUSGEPACKT = 64 * 1_000_000
_PDF_INLINE = re.compile(rb"(?<!" + _PDF_ZEICHEN + rb")BI(?=[\s\x00/%])")
_PDF_ERSETZT = re.compile(rb"/~b~*")
_PDF_NUR_NAMEN = re.compile(rb"\s*\[?\s*(?:/" + _PDF_ZEICHEN + rb"*\s*)+\]?\s*")


def _ist_brotli(name: bytes) -> bool:
    return (_PDF_HEX.sub(lambda m: bytes([int(m[1], 16)]), name)
            in _PDF_BROTLI)


def _enthaelt_brotli(daten: bytes) -> bool:
    return any(_ist_brotli(t) or _PDF_ERSETZT.fullmatch(t)
               for t in _PDF_NAME.findall(daten))


def pdf_entschaerfen(roh: bytes) -> bytes:
    """Jeden Brotli-Namen ueberschreiben, gleich lang, damit Offsets stimmen."""
    def ersatz(m: re.Match) -> bytes:
        t = m.group(0)
        return _PDF_ERSATZ.ljust(len(t), b"~") if _ist_brotli(t) else t
    return _PDF_NAME.sub(ersatz, roh)


def _filterwert(daten: bytes, ab: int) -> bytes:
    """Der Wert nach einem Filterschluessel: ein Array ganz, sonst kurz."""
    i = ab
    while i < len(daten) and daten[i] in b" \t\r\n\f\x00":
        i += 1
    if daten[i:i + 1] == b"[":
        # Bis zur passenden Klammer, ueber Strings und innere Arrays hinweg:
        # `[(]) 7 0 R]` und `[[] 7 0 R]` endeten sonst vor dem Verweis. Ohne
        # Laengengrenze: 4100 Leerzeichen vor dem Verweis liessen ihn sonst
        # hinter dem Ende stehen (Gegenpruefung 28.11.2026).
        tiefe, j, ende = 0, i, len(daten)
        while j < ende:
            c = daten[j:j + 1]
            if c == b"(":
                m = _PDF_STRING.match(daten, j)
                j = m.end() if m else j + 1
                continue
            if c == b"[":
                tiefe += 1
            elif c == b"]":
                tiefe -= 1
                if tiefe == 0:
                    return daten[i:j + 1]
            j += 1
        return daten[i:ende]
    # Nur ein Verweis an dieser Stelle zaehlt. Nach einem Namen geht das
    # Woerterbuch weiter: `/Filter /FlateDecode /Length 7 0 R` ist gesund.
    t = _PDF_VERWEIS.match(daten, i)
    return t.group(0) if t else b""


def _objektstrom_inhalt(daten: bytes, ab: int,
                        bis: int | None = None) -> bytes | None:
    """Einen Flate-Strom ausgepackt, oder None, wenn es keiner ist."""
    try:
        return zlib.decompressobj().decompress(
            memoryview(daten)[ab:bis], _PDF_AUSGEPACKT)
    except zlib.error:
        return None


def _in_stromkopf(daten: bytes, ab: int) -> bool:
    """Steht die Stelle `ab` direkt im Woerterbuch eines Stroms?

    Von `ab` vorwaerts bis zum Ende des Woerterbuchs, in dem sie steht, dann
    muss `stream` folgen. Strings und Kommentare werden uebersprungen, ein
    `obj` darin verkuerzt nichts. Ein verschachteltes Woerterbuch
    (`/DecodeParms<</F …>>`) zaehlt nicht: dort liest MuPDF keinen Filter.
    """
    tiefe, i, n = 0, ab, len(daten)
    while i < n:
        c = daten[i:i + 1]
        if c == b"(":
            ebene, i = 1, i + 1
            while i < n and ebene:
                if daten[i:i + 1] == b"\\":
                    i += 2
                    continue
                if daten[i:i + 1] == b"(":
                    ebene += 1
                elif daten[i:i + 1] == b")":
                    ebene -= 1
                i += 1
            continue
        if c == b"%":
            while i < n and daten[i:i + 1] not in (b"\r", b"\n"):
                i += 1
            continue
        if daten.startswith(b"<<", i):
            tiefe, i = tiefe + 1, i + 2
            continue
        if daten.startswith(b">>", i):
            if tiefe == 0:
                return _PDF_STROM.match(daten, _leer_ab(daten, i + 2)) is not None
            tiefe, i = tiefe - 1, i + 2
            continue
        if c == b"<":
            ende = daten.find(b">", i)
            i = ende + 1 if ende >= 0 else n
            continue
        i += 1
    return False


def _leer_ab(daten: bytes, i: int) -> int:
    """Leerraum UND Kommentare ueberspringen: `>> %c\nstream` ist ein Strom."""
    while i < len(daten):
        if daten[i] in b" \t\r\n\f\x00":
            i += 1
        elif daten[i:i + 1] == b"%":
            while i < len(daten) and daten[i] not in b"\r\n":
                i += 1
        else:
            break
    return i


def pdf_verdeckter_filter(roh: bytes) -> bool:
    """Ein Filter, den `pdf_entschaerfen()` nicht sehen kann.

    Ein Objektstrom ist komprimiert: ein Filtername darin steht nicht im
    Klartext der Datei, und liegt der Dokumentkatalog in einem Strom, der
    darauf zeigt, dekodiert schon `open()` mit Brotli. Verweise zu verfolgen
    liess sich nicht halten (`/Filter[null 7 0 R]`, `/Filter +7 0 R`, ein Koeder
    `%7 0 obj`, Vorpruefung 31.10.2026). Deshalb wird jeder Objektstrom hier
    selbst ausgepackt und gelesen, bevor MuPDF ihn sieht. Was nicht Flate ist,
    laesst sich nicht lesen und wird abgewiesen.

    Ausnahme: verschluesselte PDF. Ihre Stroeme sind hier nicht lesbar, und
    Formulare mit Rechteschutz sind haeufig. Dort bleibt nur die Regel fuer
    indirekte Filter (EN-033, bekannte Grenze).
    """
    n = _PDF_HEX.sub(lambda m: bytes([int(m[1], 16)]), roh)
    ohne = _PDF_KOMMENTAR.sub(b"", n)
    ohne_strings = _pdf_klartext(n)
    for daten in (n, ohne, ohne_strings):
        for t in _PDF_FILTERSCHLUESSEL.finditer(daten):
            for v in _PDF_VERWEIS.finditer(_filterwert(daten, t.end())):
                if t.group(1) == b"Filter":
                    return True
                # `/F` mit Verweis im Kopf eines Stroms ist ein Filter, und ein
                # Koeder `7 0 obj` im Klartext beweist nichts: die Xref kann das
                # Objekt in einen Objektstrom legen, dessen Inhalt hier nicht
                # lesbar ist (mit Praediktor gepackt). Echte PDF tragen dort
                # keinen Verweis; eine externe Datei ist kein Fall fuer uns.
                if _in_stromkopf(daten, t.end()):
                    return True
                ziel = (rb"(?<!\d)" + v.group(1) + _PDF_LEER + rb"+" + v.group(2)
                        + _PDF_LEER + rb"+obj\b")
                if not re.search(ziel, ohne):
                    return True
    # Aus `roh`, nicht aus `n`: #xx-Aufloesen veraendert auch komprimierte Bytes,
    # und ein gesunder Strom galte sonst als unlesbar.
    for t in _PDF_STROM.finditer(roh):
        anfang = _objektstrom_inhalt(roh, t.end(), t.end() + 4096)
        if anfang is not None and _PDF_OBJSTM_KOPF.match(anfang):
            inhalt = _objektstrom_inhalt(roh, t.end())
            if inhalt is not None and _enthaelt_brotli(inhalt):
                return True
    # `/Encrypt` nur ausserhalb von Kommentaren und Strings: ein `%/Encrypt` am
    # Anfang schaltete die Pruefung sonst ab (Gegenpruefung 27.11.2026).
    if not _verschluesselt(ohne_strings):
        for t in _PDF_NAME.finditer(roh):
            if _PDF_HEX.sub(lambda m: bytes([int(m[1], 16)]), t.group(0)) != b"/ObjStm":
                continue
            s = _PDF_STROM.search(roh, t.end())
            if s is None or _objektstrom_inhalt(roh, s.end()) is None:
                return True
            # Mit Praediktor ist der Inhalt nach dem Auspacken nicht lesbar,
            # Kopf und Namen bleiben verborgen. Echte Objektstroeme brauchen
            # keinen; nur Xref-Stroeme tragen ihn.
            # Das ganze Woerterbuch, auch vor `/Type/ObjStm`.
            kopf = _PDF_HEX.sub(lambda m: bytes([int(m[1], 16)]),
                                roh[max(0, roh.rfind(b"obj", 0, t.start())):s.start()])
            if b"/DecodeParms" in kopf:
                return True
    # Jeder Strom mit einem lesbaren Filter wird ausgepackt und nach einem
    # Brotli-Namen durchsucht, auch ohne `/Type/ObjStm`: MuPDF liest einen
    # Objektstrom ueber die Xref, auch wenn er sich nicht so nennt
    # (Gegenpruefung 28.11.2026, ASCIIHex ohne `/Type`).
    for t in _PDF_STROM.finditer(roh):
        obj_pos = roh.rfind(b"obj", 0, t.start())
        kopf = _PDF_HEX.sub(lambda m: bytes([int(m[1], 16)]),
                            roh[max(0, obj_pos):t.start()])
        if not re.search(rb"/(ASCIIHexDecode|AHx|ASCII85Decode|A85|DecodeParms)\b", kopf):
            continue
        ende = roh.find(b"endstream", t.end())
        inhalt = _strom_auspacken(kopf, roh[t.end():ende if ende >= 0 else len(roh)])
        if inhalt is not None and _enthaelt_brotli(inhalt):
            return True
    return False


def inhalt_brotli_verdacht(inhalt: bytes) -> bool:
    """Ein dekodierter Strom: Inline-Bilder stehen erst hier.

    Geprueft wird alles ab dem ersten `BI` bis zum Ende, nicht bis `EI`: ein
    `(EI )` in einem String beendete die Suche sonst vor dem Filter. Der Preis
    ist klein, ein Strom mit Inline-Bild und einer Ressource namens `/Br`.
    """
    t = _PDF_INLINE.search(inhalt)
    return t is not None and _enthaelt_brotli(inhalt[t.end():])


# Hoechstens so viel ausgepackter Inhalt wird in `pdf_pruefen()` gelesen. Ein
# 2-KB-PDF, das einen 1-MB-Strom hundertmal nennt, brachte 106 MB
# (Gegenpruefung 27.11.2026). Wie bei DOCX liegt die Grenze weit ueber jedem
# echten Dokument.
PDF_AUSGEPACKT_HOECHSTENS = 256 * 1_000_000


def _pdf_zu_gross() -> Abbruch:
    return Abbruch(
        f"PDF waere ausgepackt groesser als "
        f"{PDF_AUSGEPACKT_HOECHSTENS // 1_000_000} MB",
        schluessel="pdf_zu_gross",
        hoechstens=PDF_AUSGEPACKT_HOECHSTENS // 1_000_000)


def _pdf_abweisen() -> Abbruch:
    return Abbruch("PDF mit Brotli-Kompression abgelehnt (CVE-2026-111497)",
                   schluessel="pdf_brotli")


def pdf_pruefen(dok: Any) -> None:
    """Nach dem Oeffnen, vor jedem Strom und vor dem Textauszug.

    Erst alle Objekte, denn ein Filter kann als blosser Name in einem
    Objektstrom liegen. Ein entschaerfter Name in einem Stream-Woerterbuch
    heisst: dieses PDF nutzt Brotli; es still leer zu lesen waere ein leerer
    Befund. Danach die Stroeme, ohne Ausnahme: `/Subtype/Image` auf einem
    Seiteninhalt darf die Pruefung nicht umgehen.
    """
    stroeme = []
    for x in range(1, dok.xref_length()):
        objekt = dok.xref_object(x, compressed=True).encode("utf-8", "replace")
        if dok.xref_is_stream(x):
            stroeme.append(x)
            if _enthaelt_brotli(objekt):
                raise _pdf_abweisen()
        # Jedes Array, nicht nur reine Namenslisten: `[null /Br]` ist fuer MuPDF
        # ein Filter (Gegenpruefung 27.11.2026).
        elif (_PDF_NUR_NAMEN.fullmatch(objekt)
              or objekt.lstrip().startswith(b"[")) and _enthaelt_brotli(objekt):
            raise _pdf_abweisen()
    ausgepackt = 0
    for x in stroeme:
        inhalt = dok.xref_stream(x) or b""
        ausgepackt += len(inhalt)
        if ausgepackt > PDF_AUSGEPACKT_HOECHSTENS:
            raise _pdf_zu_gross()
        if inhalt_brotli_verdacht(inhalt):
            raise _pdf_abweisen()
    # Eine Seite mit mehreren Inhaltsstroemen ist fuer MuPDF EIN Strom: ein
    # Inline-Bild, ja ein Name kann ueber die Grenze laufen. Einzeln gelesen
    # sieht das niemand (Samstagsbericht vom 31.10.2026). Beide Verbindungen,
    # denn ob zwischen den Stroemen ein Trenner steht, ist Sache des Lesers.
    gelesen: dict[int, bytes] = {}
    geprueft: set[tuple[int, ...]] = set()
    for seite in dok:
        strom_nr = tuple(seite.get_contents())
        if len(strom_nr) < 2 or strom_nr in geprueft:
            continue
        geprueft.add(strom_nr)
        for x in strom_nr:
            if x not in gelesen:
                gelesen[x] = dok.xref_stream(x) or b""
        teile = [gelesen[x] for x in strom_nr]
        # Derselbe Strom hundertmal in `/Contents` waere hundertfach im Speicher.
        if sum(len(t) for t in teile) > PDF_AUSGEPACKT_HOECHSTENS:
            raise _pdf_zu_gross()
        if inhalt_brotli_verdacht(b"\n".join(teile)) \
                or inhalt_brotli_verdacht(b"".join(teile)):
            raise _pdf_abweisen()


# ---------------------------------------------------------------------------
# PDF in einem eigenen Prozess (seit 2.5.1)
# ---------------------------------------------------------------------------
#
# Die Wache oben liest PDF-Syntax mit Mustern, MuPDF mit einem Parser. Wo die
# beiden auseinandergehen, kommt ein Angriff durch: die Gegenpruefung vom
# 27.11.2026 fand an einem Abend fuenf solche Wege. Deshalb zwei Schichten
# dahinter. PyMuPDF ab 2.2 bringt Brotli 1.2.1 ohne den Schreibfehler mit
# (EN-033), und gelesen wird in einem eigenen Prozess mit Zeit- und
# Speichergrenze: ein Strom, der MuPDF haengen laesst oder aufblaeht, bricht
# dort ab und nicht im Dienst.
#
# ⚠️ Kein `multiprocessing`. Die eingefrorenen Pakete (Windows, macOS)
# starten sich dafuer selbst mit eigenen Argumenten, und den Hilfsprozess der
# Standardbibliothek mussten wir dort schon einmal von Hand abfangen
# (`windows_start.py`). Hier ist es EIN Aufruf mit EINEM Pfad: eingefroren
# `<app> --maschera-lesen <art> <pfad>`, sonst `python -s dokumente.py --maschera-lesen
# <art> <pfad>`. Das Ergebnis kommt als eine Zeile JSON hinter einer Marke.
PDF_ZEITLIMIT = 120                 # Sekunden; ein 25-MB-PDF braucht unter 20
PDF_SPEICHER = 3 * 1024 ** 3        # Adressraum des Lesers, wo es das gibt
LESER_MARKE = "MASCHERA-LESER:"
LESER_SCHALTER = "--maschera-lesen"
# Seit 2.5.1 auch Word: eine Datei von wenigen KB konnte mit einer Million
# leerer Elemente oder tief geschachtelten Tabellen Gigabyte belegen
# (Gegenpruefung 28.11.2026). Im eigenen Prozess trifft das den Leser.
LESER_ARTEN = ("pdf", "docx")


def lese_kind(art: str, pfad: str) -> int:
    """Der Leser im eigenen Prozess. Druckt Marke und JSON, gibt 0 zurueck."""
    try:
        import resource
        resource.setrlimit(resource.RLIMIT_AS, (PDF_SPEICHER, PDF_SPEICHER))
    except (ImportError, ValueError, OSError):
        pass        # Windows kennt es nicht, macOS setzt es nicht durch
    try:
        lesen = {"pdf": _pdf_lesen, "docx": docx_zu_text}[art]
        text, hinweise = lesen(Path(pfad))
        aus = {"text": text, "hinweise": hinweise}
    except Abbruch as e:
        aus = {"abbruch": [str(e), e.schluessel, e.werte]}
    except MemoryError:
        aus = {"abbruch": ["Die Datei braucht zu viel Speicher",
                           "leser_abgebrochen", {}]}
    except Exception as e:  # noqa: BLE001
        aus = {"fehler": f"{type(e).__name__}: {e}"}
    sys.stdout.write("\n" + LESER_MARKE + json.dumps(aus) + "\n")
    sys.stdout.flush()
    return 0


def _leser_befehl(art: str, pfad: Path) -> list[str]:
    if getattr(sys, "frozen", False):
        return [sys.executable, LESER_SCHALTER, art, str(pfad)]
    # NICHT `-I`: das ignoriert PYTHONPATH, und ueber den bindet die AppImage
    # ihre Bibliotheken ein; der Leser fand dort PyMuPDF nicht (gemessen
    # 28.11.2026). Der Leser bekommt dieselbe Umgebung wie der Dienst, nur
    # ohne das Benutzerverzeichnis (`-s`).
    return [sys.executable, "-s", str(Path(__file__).resolve()),
            LESER_SCHALTER, art, str(pfad)]


def pdf_zu_text(pfad: Path) -> tuple[str, list[dict]]:
    """Ein PDF zu Text, gelesen in einem eigenen Prozess."""
    return _im_prozess("pdf", pfad)


def _im_prozess(art: str, pfad: Path) -> tuple[str, list[dict]]:
    """Eine Datei in einem eigenen Prozess lesen, mit Zeit- und Speichergrenze."""
    try:
        lauf = subprocess.run(
            _leser_befehl(art, Path(pfad)), capture_output=True, text=True,
            encoding="utf-8", errors="replace", timeout=PDF_ZEITLIMIT,
            stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:
        raise Abbruch(
            f"Datei nach {PDF_ZEITLIMIT} s nicht gelesen. Ein beschaedigter oder "
            f"praeparierter Inhalt haelt den Leser fest.",
            schluessel="leser_zeit", sekunden=PDF_ZEITLIMIT)
    zeile = next((z for z in reversed(lauf.stdout.splitlines())
                  if z.startswith(LESER_MARKE)), None)
    if zeile is None:
        # Abgestuerzt, etwa an der Speichergrenze. Der Grund steht in
        # stderr, und der geht ins Protokoll, nicht in die Antwort.
        print(f"Leser ({art}) ohne Ergebnis (Rueckgabe {lauf.returncode}): "
              f"{lauf.stderr[-500:]}", file=sys.stderr, flush=True)
        raise Abbruch("Die Datei liess sich nicht lesen: der Leser brach ab "
                      "(zu gross oder beschaedigt)", schluessel="leser_abgebrochen")
    aus = json.loads(zeile[len(LESER_MARKE):])
    if "abbruch" in aus:
        text, schluessel, werte = aus["abbruch"]
        raise Abbruch(text, schluessel=schluessel, **werte)
    if "fehler" in aus:
        raise ValueError(aus["fehler"])
    return aus["text"], aus["hinweise"]


def _pdf_lesen(pfad: Path) -> tuple[str, list[dict]]:
    # Kein Rueckgriff auf den alten Namen `fitz` (23.11.2026): nur `fitz` hatten
    # Fassungen vor 1.24, und unter 1.28 steht CVE-2026-3308 offen.
    try:
        import pymupdf
    except ImportError:
        raise Abbruch(
            "PDF braucht pymupdf:\n"
            "  pip install --no-deps -r requirements-pdf.txt",
            schluessel="pdf_ohne_pymupdf")

    roh = Path(pfad).read_bytes()
    if pdf_verdeckter_filter(roh):
        raise _pdf_abweisen()

    sauber = pdf_entschaerfen(roh)
    hinweise: list[dict] = []
    seiten = []
    bildseiten: list[int] = []
    notizen = 0
    links = 0
    anhaenge = 0
    metadaten: list[str] = []
    try:
        with pymupdf.open(stream=sauber, filetype="pdf") as dok:
            pdf_pruefen(dok)
            for n, seite in enumerate(dok, 1):
                inhalt = seite.get_text()
                seiten.append(inhalt)
                # Eine Seite ohne Text, aber mit Bild, ist meist ein Scan.
                # Der Hinweis «kein Text» kam nur, wenn das GANZE PDF leer
                # war; ein Deckblatt mit Text verdeckte drei gescannte Seiten.
                # Auch mit einer Kopfzeile oder Seitenzahl: unter 50 Zeichen
                # Text neben einem Bild, das mehr als die halbe Seite deckt,
                # ist ein Scan (Gegenpruefung 28.11.2026).
                # Seit der zweiten Pruefung auch mit einem Briefkopf (bis 300
                # Zeichen), Inline-Bildern (`get_image_info` kennt sie, anders als
                # `get_images`) und Seiten nur aus Vektorpfaden, etwa in Pfade
                # gewandelte Schrift (Gegenpruefung 28.11.2026).
                flaeche = seite.rect.width * seite.rect.height or 1
                bilder = seite.get_image_info()
                bedeckt = sum((b["bbox"][2] - b["bbox"][0]) * (b["bbox"][3] - b["bbox"][1])
                              for b in bilder)
                wenig = len(inhalt.strip())
                if (bilder and (wenig == 0 or (wenig < 300 and bedeckt > flaeche / 2))) \
                        or (wenig == 0 and len(seite.get_drawings()) > 20):
                    bildseiten.append(n)
                # Haftnotizen und Dateianhaenge stehen nicht im Text.
                for a in seite.annots() or ():
                    if a.type[1] in ("Text", "FileAttachment", "Sound") \
                            or (a.info.get("content") and a.type[1] != "FreeText") \
                            or a.info.get("title"):
                        notizen += 1
                links += sum(1 for l in seite.get_links() if l.get("uri"))
            anhaenge = dok.embfile_count()
            metadaten = sorted(k for k in ("author", "title", "subject",
                                           "keywords", "creator")
                               if (dok.metadata or {}).get(k))
            if (dok.get_xml_metadata() or "").strip():
                metadaten.append("xmp")
            if dok.get_toc():
                metadaten.append("lesezeichen")
    except Abbruch:
        raise
    except Exception:
        # Hing das Dokument selbst an einem Brotli-Strom, ist nach dem
        # Entschaerfen nichts mehr zu lesen. Das ist kein kaputtes PDF.
        if sauber != roh:
            raise _pdf_abweisen()
        raise
    text = "\n\n".join(seiten)

    if text.strip() and bildseiten:
        hinweise.append(hinweis(
            "pdf_bildseiten",
            f"{len(bildseiten)} Seite(n) ohne Text, nur Bild (Scan?): "
            f"{', '.join(map(str, bildseiten))}. Dort sieht der Filter nichts.",
            anzahl=len(bildseiten), seiten=", ".join(map(str, bildseiten))))
    if notizen:
        hinweise.append(hinweis(
            "pdf_notizen", f"{notizen} Notiz(en) im PDF NICHT gelesen",
            anzahl=notizen))
    if links:
        hinweise.append(hinweis(
            "pdf_links", f"{links} Link-Ziel(e) im PDF NICHT gelesen",
            anzahl=links))
    if anhaenge:
        hinweise.append(hinweis(
            "pdf_anhaenge", f"{anhaenge} eingebettete Datei(en) NICHT gelesen",
            anzahl=anhaenge))
    if metadaten:
        hinweise.append(hinweis(
            "pdf_metadaten",
            f"Angaben im PDF (Autor, Titel …) NICHT gelesen: {', '.join(metadaten)}",
            felder=", ".join(metadaten)))

    if not text.strip():
        hinweise.append(hinweis(
            "pdf_ohne_text",
            "kein Text im PDF — vermutlich ein Scan. Ohne OCR sieht der "
            "Filter nichts, und ein leerer Befund heisst hier NICHT, dass "
            "keine Personendaten drin sind."))
    else:
        hinweise.append(hinweis(
            "pdf_seiten",
            f"{len(seiten)} Seiten, Layout geht beim Auslesen verloren",
            anzahl=len(seiten)))
    return text, hinweise


# ---------------------------------------------------------------------------
# DOCX
# ---------------------------------------------------------------------------
#
# ⚠️ Keine neue Abhaengigkeit. Ein `.docx` ist ein ZIP mit XML darin;
# `zipfile` und `xml.etree` liegen in der Standardbibliothek. `python-docx`
# waere MIT-lizenziert und lizenzrechtlich unbedenklich — es ist trotzdem die
# schlechtere Wahl, weil das README zusagt: «keine Abhaengigkeiten ausser
# PyYAML und Flask». Bei einem Datenschutzwerkzeug ist jede Bibliothek eine
# weitere Stelle, die den Text sieht.

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"

# ⚠️ Was `word/document.xml` AUSGEPACKT hoechstens wiegen darf.
#
# 64 MB und nicht das Zehnfache: ein Dokument ist laut Messung 1500 bis
# 4500 Zeichen, und selbst ein Buch mit tausend Seiten bleibt weit
# darunter. Die Zahl ist so gewaehlt, dass sie keine echte Datei trifft
# und trotzdem weit unter dem liegt, was ein praeparierter ZIP verspricht.
DOCX_HOECHSTENS = 64 * 1_000_000

# Eine Dokumenttyp-Erklaerung, gesucht im GANZEN Teil. Laut XML-Spezifikation
# steht sie im Prolog, aber der Prolog darf beliebig lange Kommentare tragen:
# bis 2.3.1 wurden nur die ersten 4096 Byte durchsucht, und 5000 Leerzeichen
# in einem Kommentar davor reichten, damit die DTD gelesen wurde (gemessen
# 11.11.2026). In Text kann `<!` nicht stehen, XML verlangt dort `&lt;`.
# Gesucht wird OHNE Nullbytes: in UTF-16 oder UTF-32 steht `<!DOCTYPE` nicht
# als diese Bytefolge da, Expat liest die Datei aber trotzdem (Gegenlese
# vor 2.3.2). ASCII-Zeichen bleiben nach dem Entfernen der Nullen lesbar.
_DTD = re.compile(rb"<!DOCTYPE|<!ENTITY", re.IGNORECASE)


MC = "{http://schemas.openxmlformats.org/markup-compatibility/2006}"
A_T = "{http://schemas.openxmlformats.org/drawingml/2006/main}t"
# Text, der im Dokument sichtbar ist, aber nicht in `w:t` steht: Formen in
# Strict Open XML und Formeln (Office Math). Beide fielen still weg
# (Gegenpruefung 28.11.2026).
TEXT_ANDERS = (A_T, "{http://purl.oclc.org/ooxml/drawingml/main}t",
               "{http://schemas.openxmlformats.org/officeDocument/2006/math}t",
               "{http://purl.oclc.org/ooxml/officeDocument/math}t")
# «Strict Open XML» speichert Word unter einem anderen Namensraum. Vorher
# fand der Leser dort kein `<w:body>` und meldete das Dokument als leer.
W_STRICT = "{http://purl.oclc.org/ooxml/wordprocessingml/main}"
# Tiefer schachtelt kein echtes Dokument. 1500 `<w:sdt>` ineinander warfen
# vorher RecursionError (Gegenpruefung 28.11.2026).
DOCX_TIEFE = 200


def _docx_zu_tief() -> Abbruch:
    return Abbruch(f"word/document.xml ist tiefer als {DOCX_TIEFE} Ebenen "
                   f"verschachtelt", schluessel="docx_tief", tiefe=DOCX_TIEFE)


def _docx_suche(e: Any, ziele: set, w: str = W) -> Iterator[Any]:
    """Elemente mit einem Tag aus `ziele` unter `e`, in Dokumentreihenfolge.

    Steigt durch Huellen hinab (`w:sdt`, `w:customXml`, Aenderungsmarken …),
    aber nicht in einen Treffer hinein. Ohne Rekursion, mit Tiefengrenze.
    """
    stapel = [(k, 1) for k in reversed(list(e))]
    while stapel:
        k, tiefe = stapel.pop()
        if tiefe > DOCX_TIEFE:
            raise _docx_zu_tief()
        if k.tag in ziele:
            yield k
        elif k.tag not in (w + "sectPr", MC + "Fallback"):
            stapel.extend((c, tiefe + 1) for c in reversed(list(k)))


_ABSATZ_ENDE = object()
# Absaetze und Umbrueche, die keine von WordprocessingML sind: DrawingML in
# Formen (beide Namensraeume) und Formeln. Sie klebten sonst ohne Trennzeichen
# aneinander: «Hans Muster3011 Bern» (Gegenpruefung 28.11.2026).
_ABSATZ_ANDERS = tuple(ns + t for ns in (
    "{http://schemas.openxmlformats.org/drawingml/2006/main}",
    "{http://purl.oclc.org/ooxml/drawingml/main}") for t in ("p",)) + tuple(
    ns + t for ns in ("{http://schemas.openxmlformats.org/officeDocument/2006/math}",
                      "{http://purl.oclc.org/ooxml/officeDocument/math}")
    for t in ("oMath", "oMathPara"))
_UMBRUCH_ANDERS = ("{http://schemas.openxmlformats.org/drawingml/2006/main}br",
                   "{http://purl.oclc.org/ooxml/drawingml/main}br")


def _docx_absatz(p: Any, w: str = W, gesehen: set | None = None) -> str:
    """Ein `<w:p>` zu Text. Laeufe zusammenziehen, Umbrueche behalten.

    Word zerlegt einen Satz in beliebig viele `<w:r>`, sobald sich die
    Formatierung aendert — «Frau Br» und «uelhart» koennen getrennte Laeufe
    sein. Wer je Lauf eine Zeile schreibt, zerschneidet Namen mitten im Wort,
    und weder Regex noch Modell erkennen sie wieder.

    Seit 2.5.1 (Gegenpruefung 28.11.2026): `mc:Fallback` wird uebersprungen,
    sonst stand ein Textfeld doppelt da; ein innerer Absatz (Textfeld,
    Adressblock) beginnt eine neue Zeile, statt an der vorigen zu kleben;
    `w:noBreakHyphen` ist ein Bindestrich; Text in Formen (`a:t`) kommt mit.
    Geloeschter Text und Feldbefehle werden in `gesehen` vermerkt.
    """
    stueck: list[str] = []
    stapel = [(p, 0)]
    while stapel:
        k, tiefe = stapel.pop()
        if k is _ABSATZ_ENDE:
            # Nach einem inneren Absatz (Textfeld) eine neue Zeile, sonst
            # klebte der Text danach am letzten Wort des Textfelds.
            stueck.append("\n")
            continue
        if tiefe > DOCX_TIEFE:
            raise _docx_zu_tief()
        tag = k.tag
        if tag == MC + "Fallback":
            continue
        if (tag == w + "p" or tag in _ABSATZ_ANDERS) and k is not p:
            stueck.append("\n")
            stapel.append((_ABSATZ_ENDE, tiefe))
        if tag == w + "tbl" and k is not p:
            # Eine Tabelle in einem Textfeld: zeilenweise mit Tabulator wie im
            # Koerper, damit Etikett und Wert auf einer Zeile bleiben.
            zeilen: list[str] = []
            _docx_tabelle(k, w, zeilen, gesehen if gesehen is not None else set(), tiefe)
            stueck.append("\n" + "\n".join(zeilen) + "\n")
            continue
        if tag == w + "t" or tag in TEXT_ANDERS:
            if k.text:
                stueck.append(k.text)
        elif tag in (w + "br", w + "cr") or tag in _UMBRUCH_ANDERS:
            stueck.append("\n")
        elif tag == w + "tab":
            stueck.append("\t")
        elif tag == w + "noBreakHyphen":
            stueck.append("-")
        elif gesehen is not None and tag == w + "delText":
            gesehen.add("t_geloescht")
        elif gesehen is not None and tag in (w + "ins", w + "del", w + "moveFrom",
                                             w + "moveTo") \
                and k.get(w + "author"):
            # Eingefuegter Text wird gelesen, der Name dessen, der ihn
            # eingefuegt hat, nicht (Gegenpruefung 28.11.2026).
            gesehen.add("t_autoren")
        elif gesehen is not None and tag.endswith("}docPr") \
                and (k.get("descr") or k.get("title")):
            gesehen.add("t_alttexte")
        elif gesehen is not None and (tag == w + "instrText"
                                      or (tag == w + "fldSimple"
                                          and k.get(w + "instr"))):
            gesehen.add("t_feldbefehle")
        stapel.extend((c, tiefe + 1) for c in reversed(list(k)))
    return re.sub(r"\n{2,}", "\n", "".join(stueck)).strip("\n")


def _docx_tabelle(tbl: Any, w: str, zeilen: list[str], gesehen: set,
                  tiefe: int = 0) -> None:
    """Eine Tabelle zeilenweise, Zellen mit Tabulator.

    NUR die eigenen Zeilen. Vorher sammelte `iter()` die Zeilen aller inneren
    Tabellen gleich mit: 200 ineinander geschachtelte Tabellen machten aus
    50 KB Text 10 MB, und eine innere Tabelle stand doppelt da. Innere
    Tabellen folgen jetzt einmal, nach der Zeile, in der sie stehen. Zellen
    in Inhaltssteuerelementen (`w:tr/w:sdt/w:tc`) kommen mit.
    """
    if tiefe > DOCX_TIEFE:
        raise _docx_zu_tief()
    for tr in _docx_suche(tbl, {w + "tr"}, w):
        zellen, innen = [], []
        for tc in _docx_suche(tr, {w + "tc"}, w):
            teile = []
            for b in _docx_suche(tc, {w + "p", w + "tbl"}, w):
                if b.tag == w + "p":
                    teile.append(_docx_absatz(b, w, gesehen))
                else:
                    innen.append(b)
            zellen.append(" ".join(teile).strip())
        zeilen.append("\t".join(zellen))
        for t in innen:
            _docx_tabelle(t, w, zeilen, gesehen, tiefe + 1)


def docx_zu_text(pfad: Path) -> tuple[str, list[dict]]:
    import xml.etree.ElementTree as ET
    import zipfile

    hinweise: list[dict] = []
    try:
        with zipfile.ZipFile(pfad) as z:
            alle_namen = z.namelist()
            namen = set(alle_namen)
            # Zwei Eintraege mit demselben Namen: `zipfile` liest den letzten,
            # andere Programme den ersten. Was wir maskierten, waere nicht, was
            # Word zeigt (Gegenpruefung 28.11.2026).
            # Ohne Ruecksicht auf die Schreibweise: OPC-Teilnamen sind es auch,
            # und `word/Document.xml` neben dem Koeder kam sonst durch.
            if [n.lower() for n in alle_namen].count("word/document.xml") > 1:
                raise Abbruch(
                    f"word/document.xml steht zweimal im ZIP: {pfad.name}",
                    schluessel="docx_kaputt")
            # Der echte Name, ohne Ruecksicht auf die Schreibweise: ein
            # einziges `word/Document.xml` ist gueltig und wurde vorher als
            # «kein Dokument» abgewiesen (Gegenpruefung 28.11.2026).
            haupt = next((n for n in alle_namen
                          if n.lower() == "word/document.xml"), "word/document.xml")
            # Erst die angekuendigte Groesse, dann lesen. `z.read()` packt aus, so
            # weit der Inhalt reicht — die Datei selbst sagt darueber nichts. DEFLATE
            # schafft rund 1 : 1000 (50 MB Inhalt in 48 KB); aus dem 25-MB-Limit des
            # Servers wuerden sonst rund 25 GB im Arbeitsspeicher. Die Grenze steht VOR
            # dem Auspacken.
            gross = z.getinfo(haupt).file_size
            if gross > DOCX_HOECHSTENS:
                raise Abbruch(
                    f"word/document.xml waere {gross / 1e6:.0f} MB gross: "
                    f"{pfad.name}\n"
                    f"  Hoechstens {DOCX_HOECHSTENS // 1_000_000} MB werden "
                    f"ausgepackt. Ein Dokument dieser Groesse gibt es nicht; "
                    f"ein ZIP, das es behauptet, schon.",
                    schluessel="docx_zu_gross",
                    mb=f"{gross / 1e6:.0f}",
                    hoechstens=DOCX_HOECHSTENS // 1_000_000)
            # Und dann stueckweise mit harter Grenze: `file_size` steht im
            # ZIP selbst und laesst sich faelschen (Gegenpruefung 27.11.2026,
            # 100 Byte angekuendigt, 80 MB geliefert). Die Pruefung oben
            # spart nur den Weg; die Grenze haelt diese hier.
            # In Stuecken von 1 MB: ein einzelnes `read(n)` laesst zlib
            # erst n Byte auspacken und schneidet danach.
            stuecke, gelesen = [], 0
            with z.open(haupt) as strom:
                while gelesen <= DOCX_HOECHSTENS:
                    teil = strom.read(1 << 20)
                    if not teil:
                        break
                    stuecke.append(teil)
                    gelesen += len(teil)
            roh = b"".join(stuecke)
            if len(roh) > DOCX_HOECHSTENS:
                raise Abbruch(
                    f"word/document.xml ist groesser als "
                    f"{DOCX_HOECHSTENS // 1_000_000} MB: {pfad.name}\n"
                    f"  Das ZIP kuendigt weniger an, als es enthaelt.",
                    schluessel="docx_zu_gross", mb=f">{DOCX_HOECHSTENS // 1_000_000}",
                    hoechstens=DOCX_HOECHSTENS // 1_000_000)
    # Auch verschluesselt (RuntimeError), mit kaputtem Strom (zlib.error,
    # EOFError) oder unbekannter Kompression (NotImplementedError): sonst ein
    # Absturz statt einer Absage (Gegenpruefung 28.11.2026).
    except (zipfile.BadZipFile, RuntimeError, zlib.error, NotImplementedError,
            EOFError):
        raise Abbruch(
            f"Keine lesbare .docx-Datei: {pfad.name}\n"
            "  Aeltere .doc sind ein anderes, binaeres Format.",
            schluessel="docx_kaputt")
    except KeyError:
        raise Abbruch(
            f"ZIP ohne word/document.xml: {pfad.name}\n"
            "  Vermutlich .odt, .pptx oder .xlsx mit falscher Endung.",
            schluessel="docx_ohne_dokument")

    # ⚠️ KEINE DTD, KEINE ENTITIES. `xml.etree.ElementTree` loest interne
    # Entities auf — GEMESSEN, nicht aus der Dokumentation uebernommen:
    # 209 Byte Quelltext ergaben 10 000 Zeichen bei vier Ebenen, und jede
    # weitere Ebene nimmt das Zehnfache. Zwei mehr sind ein Gigabyte. Die
    # Groessengrenze oben faengt das NICHT: die Quelle bleibt winzig.
    #
    # ⚠️ Und es kostet keine echte Datei. ECMA-376 verbietet DTDs in den
    # Teilen eines OOXML-Pakets ausdruecklich — was hier anschlaegt, ist
    # keine Word-Datei, die Word geschrieben hat.
    #
    # ⚠️ Ohne neue Abhaengigkeit, wie der Kopf dieses Abschnitts zusagt.
    # `defusedxml` waere der uebliche Weg; bei einem Werkzeug, dessen
    # README «keine Abhaengigkeiten ausser PyYAML und Flask» sagt,
    # sind zwei Zeilen die bessere Wahl.
    if _DTD.search(roh.replace(b"\0", b"")):
        raise Abbruch(
            f"word/document.xml erklaert eine DTD: {pfad.name}\n"
            "  OOXML kennt keine; ein solcher Teil wird nicht gelesen.",
            schluessel="docx_dtd")

    # Kaputtes XML ist ein Abbruch mit Meldung, kein Absturz. Dazu gehoert
    # auch die eigene Grenze von Expat gegen aufgeblaehte Entities, falls
    # doch einmal eine DTD an der Suche oben vorbeikommt. `ValueError` und
    # `LookupError` kommen, wenn der Teil eine Kodierung ankuendigt, die der
    # Parser nicht kann (etwa `utf-16-be` ohne BOM) oder die es nicht gibt.
    try:
        wurzel = ET.fromstring(roh)
    except (ET.ParseError, ValueError, LookupError):
        raise Abbruch(
            f"word/document.xml ist kein lesbares XML: {pfad.name}",
            schluessel="docx_xml")
    w = W_STRICT if wurzel.tag.startswith(W_STRICT) else W
    koerper = wurzel.find(w + "body")
    if koerper is None:
        return "", [hinweis(
            "docx_leer",
            "kein Text im Dokument. Ein leerer Befund heisst hier NICHT, dass "
            "keine Personendaten drin sind.")]

    zeilen: list[str] = []
    tabellen = 0
    gesehen: set[str] = set()
    for kind in _docx_suche(koerper, {w + "p", w + "tbl"}, w):
        if kind.tag == w + "p":
            zeilen.append(_docx_absatz(kind, w, gesehen))
        else:
            # Zeilenweise, Zellen mit Tabulator getrennt, NICHT je Zelle eine
            # Zeile: sonst stuende in einem Formular das Etikett eine Zeile ueber
            # dem Wert, und `anchor_same_line` verloere ihn.
            tabellen += 1
            _docx_tabelle(kind, w, zeilen, gesehen)

    text = "\n".join(zeilen)
    if len(text) > DOCX_HOECHSTENS:
        raise Abbruch(f"Text des Dokuments groesser als "
                      f"{DOCX_HOECHSTENS // 1_000_000} MB: {pfad.name}",
                      schluessel="docx_zu_gross",
                      mb=f">{DOCX_HOECHSTENS // 1_000_000}",
                      hoechstens=DOCX_HOECHSTENS // 1_000_000)

    if tabellen:
        hinweise.append(hinweis(
            "tabellen", f"{tabellen} Tabellen, zeilenweise gelesen",
            anzahl=tabellen))

    # ⚠️ Was hier NICHT mitkommt, muss gesagt werden. Der Grundsatz dieser
    # Datei ist «lieber zuviel Text als zuwenig»; was verlorengeht, kann der
    # Filter nicht maskieren, weil er es nie sieht. Ein Briefkopf mit Absender
    # steht bei Word regelmaessig in `header1.xml` — also genau dort, wo die
    # Personendaten sind.
    # ⚠️ Die Teilnamen sind SCHLUESSEL, keine Woerter. Ein Feld in `werte`
    # gilt als Liste von Schluesseln und wird in der Oberflaeche selbst
    # uebersetzt — sonst stuenden vier deutsche Woerter mitten in einem
    # italienischen Satz. `TEIL_NAMEN` traegt die deutsche Fassung fuer
    # `text` und fuer die Kommandozeile.
    # Ohne Ruecksicht auf Gross- und Kleinschreibung: `word/Header1.xml` und
    # `word/Comments.xml` sind ebenso gueltig (Gegenpruefung 28.11.2026).
    klein = {n.lower() for n in namen}
    def da(*vorne: str) -> bool:
        return any(n.startswith(vorne) for n in klein)
    aussen = []
    if da("word/header", "word/hdr"):
        aussen.append("t_kopfzeilen")
    if da("word/footer", "word/ftr"):
        aussen.append("t_fusszeilen")
    if da("word/comments", "word/people.xml"):
        aussen.append("t_kommentare")
    if da("word/footnotes"):
        aussen.append("t_fussnoten")
    if da("word/endnotes"):
        aussen.append("t_endnoten")
    if da("docprops/core.xml", "docprops/custom.xml", "docprops/app.xml"):
        aussen.append("t_metadaten")
    if da("word/embeddings/", "word/afchunk"):
        aussen.append("t_einbettungen")
    if da("word/charts/", "word/diagrams/"):
        aussen.append("t_diagramme")
    if da("word/media/"):
        aussen.append("t_bilder")
    # Datenbindungen, Bausteine, ActiveX und eingebettetes HTML unter jedem
    # Namen; Dokumentvariablen in den Einstellungen; Link-Ziele in den
    # Beziehungen (Gegenpruefung 28.11.2026).
    if da("customxml/") and "t_metadaten" not in aussen:
        aussen.append("t_metadaten")
    if da("word/glossary/", "word/activex/", "word/altchunk") \
            and "t_einbettungen" not in aussen:
        aussen.append("t_einbettungen")
    # Gelesen als Text, nicht als Bytes: ohne Ruecksicht auf die Schreibweise
    # (`MAILTO:`) und auch in UTF-16. Die Beziehungen nennen ausserdem Kopf-
    # und Fusszeilen, Kommentare und Fussnoten unter JEDEM Dateinamen
    # (`word/kopf.xml`), und jedes externe Ziel (`https://`, `tel:`) ist
    # ein Link, dessen Adresse nicht gelesen wird (Gegenpruefung 28.11.2026).
    def teiltext(teil: str) -> str:
        echt = next((n for n in namen if n.lower() == teil), None)
        if echt is None:
            return ""
        try:
            with zipfile.ZipFile(pfad) as z, z.open(echt) as f:
                roh = f.read(1 << 20)
        except Exception:  # noqa: BLE001
            # Der Teil ist da, laesst sich aber nicht lesen (kaputter Eintrag,
            # falsche Pruefsumme). Dann ist auch unbekannt, worauf er verweist:
            # das wird gemeldet, nicht still als «nichts» gezaehlt
            # (Gesamtanalyse 1.12.2026, G14).
            if "t_unlesbar" not in aussen:
                aussen.append("t_unlesbar")
            return ""
        if roh[:2] in (b"\xff\xfe", b"\xfe\xff"):
            return roh.decode("utf-16", "replace").lower()
        if roh[:1] == b"\x00" or roh[1:2] == b"\x00":
            return roh.decode("utf-16-be" if roh[:1] == b"\x00" else "utf-16-le",
                              "replace").lower()
        return roh.decode("utf-8", "replace").lower()
    if "docvar" in teiltext("word/settings.xml") and "t_metadaten" not in aussen:
        aussen.append("t_metadaten")
    rels = teiltext("word/_rels/document.xml.rels")
    for art, schluessel in (("/header", "t_kopfzeilen"), ("/footer", "t_fusszeilen"),
                            ("/comments", "t_kommentare"),
                            ("/footnotes", "t_fussnoten"),
                            ("/endnotes", "t_endnoten")):
        if f'relationships{art}"' in rels and schluessel not in aussen:
            aussen.append(schluessel)
    if re.search(r'targetmode\s*=\s*["\']external|mailto:|tel:', rels) \
            and "t_feldbefehle" not in aussen:
        aussen.append("t_feldbefehle")
    aussen += [k for k in sorted(gesehen) if k not in aussen]
    if aussen:
        deutsch = ", ".join(TEIL_NAMEN[k] for k in aussen)
        hinweise.append(hinweis(
            "nicht_gelesen",
            f"NICHT gelesen: {deutsch} — dort steht bei Briefen oft "
            f"der Absender",
            teile=aussen))

    if not text.strip():
        hinweise.append(hinweis(
            "docx_leer",
            "kein Text im Dokument. Ein leerer Befund heisst hier NICHT, dass "
            "keine Personendaten drin sind."))
    return text, hinweise


# ---------------------------------------------------------------------------
# Einstieg
# ---------------------------------------------------------------------------

def lies(pfad: Path) -> list[Dokument]:
    """Eine Datei zu einem oder mehreren Dokumenten. `.mbox` liefert viele."""
    endung = pfad.suffix.lower()

    if endung in SAMMELENDUNGEN:
        import mailbox
        import shutil
        import tempfile
        out = []
        # Eine UTF-8-Kennung am Anfang verdeckte die erste Trennzeile, und die
        # erste Nachricht fiel still weg. Gelesen wird dann eine Kopie ohne sie.
        # Mit derselben Lesart wie `.eml` (policy.default) und geschlossen:
        # ein offener Griff hielt unter Windows das Aufraeumen des
        # Temporaerordners auf (Gegenpruefung 28.11.2026).
        ordner = None
        quelle = pfad
        with open(pfad, "rb") as f:
            if f.read(3) == b"\xef\xbb\xbf":
                ordner = tempfile.mkdtemp(prefix="maschera-mbox-")
                quelle = Path(ordner) / "ohne_bom.mbox"
                with open(quelle, "wb") as aus:
                    shutil.copyfileobj(f, aus)
        # Die Typangaben von `mailbox` und `email` passen nicht zusammen
        # (Dateiart, Nachrichtenklasse); zur Laufzeit ist es dieselbe Datei.
        kasten = mailbox.mbox(str(quelle), factory=lambda d: email.message_from_binary_file(  # type: ignore[call-overload]
            d, policy=email.policy.default), create=False)
        try:
            for i, nachricht in enumerate(kasten, 1):
                text, hinweise = mail_zu_text(nachricht)
                betreff = _kopfzeile(nachricht, "Subject")[:40] or "ohne Betreff"
                out.append(Dokument(text, f"{pfad.stem}#{i:03d} {betreff}",
                                    "mbox", hinweise))
        finally:
            kasten.close()
            if ordner:
                shutil.rmtree(ordner, ignore_errors=True)
        return out

    if endung in MAILENDUNGEN:
        roh = pfad.read_bytes()
        # Ein `.msg` ist keine MIME-Mail (siehe `_msg_zu_text`). Geprueft wird die
        # SIGNATUR und nicht die Endung — D0CF11E0A1B11AE1, der Kopf jedes
        # OLE2-Dokuments. Eine `.msg`, die `.eml` heisst, ist immer noch OLE2.
        if roh[:8] == OLE2:
            text, hinweise = msg_zu_text(pfad)
            return [Dokument(text, pfad.name, "msg", hinweise)]
        # Eine UTF-8-BOM vor `From:` verbirgt jede Kopfzeile und jede
        # MIME-Grenze: der ganze Rohtext samt Anhaengen kam als ein Text
        # (Gegenpruefung 28.11.2026). Bei `.mbox` stand das schon.
        if roh.startswith(b"\xef\xbb\xbf"):
            roh = roh[3:]
        mail = email.message_from_bytes(roh, policy=email.policy.default)
        text, hinweise = mail_zu_text(mail)
        return [Dokument(text, pfad.name, "eml", hinweise)]

    if endung in PDFENDUNGEN:
        text, hinweise = pdf_zu_text(pfad)
        return [Dokument(text, pfad.name, "pdf", hinweise)]

    if endung in DOCXENDUNGEN:
        text, hinweise = _im_prozess("docx", pfad)
        return [Dokument(text, pfad.name, "docx", hinweise)]

    # ⚠️ Vor dem Textzweig abfangen, nicht danach. `entschluessle` scheitert
    # bei einer `.doc` nicht — cp1252 nimmt jedes Byte an —, und der Filter
    # liefe auf Binaermuell mit einem beruhigend leeren Befund.
    if endung in ALTE_WORDENDUNGEN:
        raise Abbruch(
            f"Altes Word-Format wird nicht gelesen: {pfad.name}\n"
            "  `.doc` ist binaer, nicht ZIP+XML wie `.docx`.\n"
            "  In Word oder LibreOffice als .docx speichern.",
            schluessel="word_alt")

    roh = pfad.read_bytes()
    # Eine Binaerdatei ohne oder mit falscher Endung (`.doc` ohne Endung, ein
    # Bild als `.txt`): cp1252 nimmt jedes Byte an, und der Filter liefe auf
    # Muell mit leerem Befund (Gegenpruefung 28.11.2026). UTF-16 mit BOM traegt
    # Nullbytes und ist trotzdem Text.
    kopf = roh[:4096]
    utf16 = kopf.startswith((b"\xff\xfe", b"\xfe\xff"))
    if kopf.startswith(BINAERKOEPFE) or (b"\x00" in kopf and not utf16):
        raise Abbruch(f"Keine Textdatei: {pfad.name}. Erkannt werden Text, "
                      f"Mail, PDF und Word (.docx).", schluessel="datei_binaer")
    if utf16:
        # Windows-Editoren speichern so («Unicode»). Bis 2.5.0 stand dann
        # jedes zweite Zeichen als Nullbyte im Text.
        text, kodierung = roh.decode("utf-16", errors="replace"), "utf-16"
    else:
        text, kodierung = entschluessle(roh)
    hinweise = []
    # `utf-8-sig` steht in KODIERUNGEN vor `utf-8` und trifft auch auf eine
    # gewoehnliche UTF-8-Datei ohne BOM zu. Gemeldet wird deshalb nur, was
    # nicht UTF-8 ist — und die BOM getrennt, weil sie ihren eigenen Grund hat:
    # sie verschiebt die Offsets. Ein Hinweis, der immer erscheint, sagt
    # nichts.
    if kodierung not in ("utf-8", "utf-8-sig"):
        hinweise.append(hinweis("kodierung", f"Kodierung {kodierung}",
                                kodierung=kodierung))
    elif roh.startswith(b"\xef\xbb\xbf"):
        hinweise.append(hinweis("bom",
                                "Byte-Order-Mark am Textanfang, entfernt"))
    return [Dokument(text, pfad.name, "text", hinweise)]


def sammle(pfad: Path) -> list[Path]:
    """Eine Datei oder alle lesbaren Dateien eines Verzeichnisses."""
    if pfad.is_file():
        return [pfad]
    return sorted(
        p for p in pfad.rglob("*")
        if p.is_file() and p.suffix.lower() in ALLE and not p.name.startswith(".")
    )


if (__name__ == "__main__" and len(sys.argv) == 4
        and sys.argv[1] == LESER_SCHALTER and sys.argv[2] in LESER_ARTEN):
    raise SystemExit(lese_kind(sys.argv[2], sys.argv[3]))
