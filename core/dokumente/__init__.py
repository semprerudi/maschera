"""Dokumente einlesen — Text, Mail, PDF, DOCX.

Seit 2.8.0 ein Paket (Gemini Ge1): `gemeinsam`, `mail`, `pdf` (Wache),
`leser` (eigener Prozess), `docx`. Hier steht der Einstieg `lies()`; alle
oeffentlichen Namen sind weiter als `core.dokumente.X` erreichbar.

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

import contextlib
from collections.abc import Iterator
from email.message import EmailMessage
from pathlib import Path

from core.hinweise import Abbruch, hinweis

# Die oeffentlichen Namen, wie vor der Aufteilung als `core.dokumente.X`.
# Wer einen Namen in einer Pruefung austauscht, tauscht ihn im Teilmodul
# (`core.dokumente.leser._leser_befehl`), nicht hier: hier steht nur eine
# Kopie des Verweises.
from core.dokumente.gemeinsam import (  # noqa: F401
    ALLE, ALTE_BUEROENDUNGEN, ALTE_WORDENDUNGEN, BILDENDUNGEN, BINAERKOEPFE,
    DOCXENDUNGEN, FREMDE_BILDENDUNGEN, KODIERUNGEN, MAILENDUNGEN, ODFENDUNGEN, OLE2, PDFENDUNGEN, PPTXENDUNGEN,
    SAMMELENDUNGEN, TEIL_NAMEN, TEXTENDUNGEN, XLSXENDUNGEN, Dokument,
    entschluessle, html_zu_text, text_bis_binaer)
from core.dokumente.mail import (  # noqa: F401
    KOPFFELDER, MAIL_TIEFE, _kopfzeile, mail_zu_text, msg_zu_text, nachricht_lesen)
from core.dokumente.pdf import (  # noqa: F401
    PDF_AUSGEPACKT_HOECHSTENS, inhalt_brotli_verdacht, pdf_entschaerfen, pdf_oeffnen, pdf_pruefen,
    pdf_verdeckter_filter)
from core.dokumente.leser import (  # noqa: F401
    LESER_ARTEN, LESER_MARKE, LESER_SCHALTER, MASKE_ARTEN, PDF_SPEICHER,
    PDF_ZEITLIMIT, _im_prozess, bild_maskieren, bild_zu_text, buero_maskieren, datei_zurueck,
    lese_kind,
    pdf_entsperren, pdf_maskieren, pdf_zu_text,
    word_lesetext,
    word_maskieren, word_schreiben)
from core.dokumente.textarten import RTF_KOPF, lesbar
from core.dokumente.docx import DOCX_HOECHSTENS, docx_zu_text  # noqa: F401
from core.dokumente.odf import odf_zu_text  # noqa: F401
from core.dokumente.pptx import pptx_zu_text  # noqa: F401
from core.dokumente.xlsx import xlsx_zu_text  # noqa: F401


# ---------------------------------------------------------------------------
# Einstieg
# ---------------------------------------------------------------------------

def lies(pfad: Path) -> list[Dokument]:
    """Eine Datei zu einem oder mehreren Dokumenten. `.mbox` liefert viele.

    Seit 2.9.0 liest alles aus dem Speicher (`lies_daten`); vorher legte eine
    `.mbox` mit UTF-8-Kennung eine Kopie in den temporaeren Ordner.
    """
    return lies_daten(pfad.read_bytes(), pfad.name)


@contextlib.contextmanager
def _mail_absage(name: str) -> Iterator[None]:
    """Eine fremde Ausnahme beim Zerlegen einer Mail wird zur Absage.

    Der Kopfleser der Standardbibliothek stuerzt an kaputten Parametern ab
    (`Content-Type: multipart/mixed; bou;;;…` gibt `IndexError`, gefunden mit
    tools/fuzz_leser.py). Der Dienst machte daraus «Datei nicht lesbar» ohne
    Ausweg. Den Rohtext stattdessen als Text zu lesen waere falsch: Base64-
    Teile blieben kodiert, und die Namen darin saehe die Maskierung nicht.
    `Abbruch` ist `SystemExit` und geht unberuehrt durch.
    """
    try:
        yield
    except Exception as e:
        raise Abbruch(
            f"Mail nicht lesbar, ein Kopf ist kaputt "
            f"({type(e).__name__}): {name}\n"
            "  Im Mailprogramm neu speichern oder den Text von Hand "
            "einfuegen.", schluessel="mail_kaputt") from e


def lies_daten(roh: bytes, name: str) -> list[Dokument]:
    """Wie `lies`, aber aus dem Speicher (seit 2.9.0, O8-G5).

    Der Dienst liest hochgeladene Dateien so, ohne sie auf die Platte zu
    legen; die Datei traegt Personendaten. `name` gibt nur die Endung und
    den Namen in Meldungen. PDF und Word gehen ueber stdin in den eigenen
    Leseprozess, `.mbox` wird hier in Nachrichten zerlegt.
    """
    endung = Path(name).suffix.lower()

    if endung in SAMMELENDUNGEN:
        out = []
        with _mail_absage(name):
            for i, nachricht in enumerate(mbox_nachrichten(roh), 1):
                text, hinweise = mail_zu_text(nachricht)
                betreff = (_kopfzeile(nachricht, "Subject")[:40]
                           or "ohne Betreff")
                out.append(Dokument(text,
                                    f"{Path(name).stem}#{i:03d} {betreff}",
                                    "mbox", hinweise))
        return out

    if endung in MAILENDUNGEN:
        # Ein `.msg` ist keine MIME-Mail (siehe `_msg_zu_text`). Geprueft wird die
        # SIGNATUR und nicht die Endung — D0CF11E0A1B11AE1, der Kopf jedes
        # OLE2-Dokuments. Eine `.msg`, die `.eml` heisst, ist immer noch OLE2.
        if roh[:8] == OLE2:
            text, hinweise = msg_zu_text(roh)
            return [Dokument(text, name, "msg", hinweise)]
        # Eine UTF-8-BOM vor `From:` verbirgt jede Kopfzeile und jede
        # MIME-Grenze: der ganze Rohtext samt Anhaengen kam als ein Text
        # (Gegenpruefung 28.11.2026). Bei `.mbox` stand das schon.
        if roh.startswith(b"\xef\xbb\xbf"):
            roh = roh[3:]
        with _mail_absage(name):
            mail = nachricht_lesen(roh)
            text, hinweise = mail_zu_text(mail)
        return [Dokument(text, name, "eml", hinweise)]

    if endung in PDFENDUNGEN:
        text, hinweise = pdf_zu_text(roh)
        return [Dokument(text, name, "pdf", hinweise)]

    if endung in BILDENDUNGEN:
        text, hinweise = bild_zu_text(roh)
        return [Dokument(text, name, "bild", hinweise)]

    if endung in FREMDE_BILDENDUNGEN:
        raise Abbruch(
            f"Dieses Bildformat wird nicht gelesen: {name}\n"
            "  Als PNG oder JPEG speichern.",
            schluessel="bild_format", endung=endung)

    if endung in DOCXENDUNGEN:
        text, hinweise = _im_prozess("docx", roh)
        return [Dokument(text, name, "docx", hinweise)]

    # Seit 2.10.0 (S14): Excel, PowerPoint, OpenDocument, je im eigenen
    # Leseprozess wie Word.
    for endungen, art in ((XLSXENDUNGEN, "xlsx"), (PPTXENDUNGEN, "pptx"),
                          (ODFENDUNGEN, "odf")):
        if endung in endungen:
            text, hinweise = _im_prozess(art, roh)
            return [Dokument(text, name, endung.lstrip("."), hinweise)]

    if endung in ALTE_BUEROENDUNGEN:
        neu = ALTE_BUEROENDUNGEN[endung]
        raise Abbruch(
            f"Altes Office-Format wird nicht gelesen: {name}\n"
            f"  In Office oder LibreOffice als {neu} speichern.",
            schluessel="buero_alt", endung=endung, neu=neu)

    # ⚠️ Vor dem Textzweig abfangen, nicht danach. `entschluessle` scheitert
    # bei einer `.doc` nicht — cp1252 nimmt jedes Byte an —, und der Filter
    # liefe auf Binaermuell mit einem beruhigend leeren Befund.
    if endung in ALTE_WORDENDUNGEN and not roh.startswith(RTF_KOPF):
        raise Abbruch(
            f"Altes Word-Format wird nicht gelesen: {name}\n"
            "  `.doc` ist binaer, nicht ZIP+XML wie `.docx`.\n"
            "  In Word oder LibreOffice als .docx speichern.",
            schluessel="word_alt")

    # Eine Binaerdatei ohne oder mit falscher Endung (`.doc` ohne Endung, ein
    # Bild als `.txt`): cp1252 nimmt jedes Byte an, und der Filter liefe auf
    # Muell mit leerem Befund (Gegenpruefung 28.11.2026). UTF-16 mit BOM traegt
    # Nullbytes und ist trotzdem Text.
    kopf = roh[:4096]
    utf16 = kopf.startswith((b"\xff\xfe", b"\xfe\xff"))
    if kopf.startswith(BINAERKOEPFE) or (b"\x00" in kopf and not utf16):
        raise Abbruch(f"Keine Textdatei: {name}. Erkannt werden Text, "
                      f"Mail, PDF, Word, Excel, PowerPoint, OpenDocument und "
                      f"Bilder.",
                      schluessel="datei_binaer")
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
    return [Dokument(lesbar(roh, text, endung), name, "text", hinweise)]




def mbox_nachrichten(roh: bytes) -> list[EmailMessage]:
    """Eine `.mbox` aus dem Speicher in Nachrichten, wie `mailbox.mbox`.

    Dieselbe Trennung wie die Standardbibliothek: jede Zeile, die mit
    `From ` beginnt, eroeffnet eine Nachricht; die Trennzeile selbst gehoert
    nicht dazu, eine Leerzeile vor der naechsten auch nicht. Eine
    UTF-8-Kennung am Anfang faellt weg. `tests/test_mail.py` vergleicht
    beides an denselben Dateien.
    """
    import os
    import re
    if roh.startswith(b"\xef\xbb\xbf"):
        roh = roh[3:]
    # `mailbox` liest Zeilen mit `readline()`, also nur an `\n` getrennt, und
    # nimmt vor der naechsten `From `-Zeile genau eine Leerzeile weg, wenn sie
    # dem Zeilenende des Systems entspricht.
    trenner = os.linesep.encode()
    stuecke: list[list[bytes]] = []
    leer_davor = False
    for zeile in re.findall(rb"[^\n]*\n|[^\n]+$", roh):
        if zeile.startswith(b"From "):
            if stuecke and leer_davor:
                stuecke[-1].pop()
            stuecke.append([])
            leer_davor = False
            continue
        if stuecke:
            stuecke[-1].append(zeile)
        leer_davor = zeile == trenner
    if stuecke and leer_davor:
        stuecke[-1].pop()
    out = []
    for teile in stuecke:
        out.append(nachricht_lesen(b"".join(teile)))
    return out


def sammle(pfad: Path) -> list[Path]:
    """Eine Datei oder alle lesbaren Dateien eines Verzeichnisses."""
    if pfad.is_file():
        return [pfad]
    return sorted(
        p for p in pfad.rglob("*")
        if p.is_file() and p.suffix.lower() in ALLE and not p.name.startswith(".")
    )


