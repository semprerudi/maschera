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

import email
import email.policy
from pathlib import Path

from core.hinweise import Abbruch, hinweis

# Die oeffentlichen Namen, wie vor der Aufteilung als `core.dokumente.X`.
# Wer einen Namen in einer Pruefung austauscht, tauscht ihn im Teilmodul
# (`core.dokumente.leser._leser_befehl`), nicht hier: hier steht nur eine
# Kopie des Verweises.
from core.dokumente.gemeinsam import (  # noqa: F401
    ALLE, ALTE_WORDENDUNGEN, BINAERKOEPFE, DOCXENDUNGEN, KODIERUNGEN, MAILENDUNGEN,
    OLE2, PDFENDUNGEN, SAMMELENDUNGEN, TEIL_NAMEN, TEXTENDUNGEN, Dokument,
    entschluessle, html_zu_text, text_bis_binaer)
from core.dokumente.mail import (  # noqa: F401
    KOPFFELDER, MAIL_TIEFE, _kopfzeile, mail_zu_text, msg_zu_text)
from core.dokumente.pdf import (  # noqa: F401
    PDF_AUSGEPACKT_HOECHSTENS, inhalt_brotli_verdacht, pdf_entschaerfen, pdf_pruefen,
    pdf_verdeckter_filter)
from core.dokumente.leser import (  # noqa: F401
    LESER_ARTEN, LESER_MARKE, LESER_SCHALTER, PDF_SPEICHER, PDF_ZEITLIMIT,
    _im_prozess, lese_kind, pdf_zu_text)
from core.dokumente.docx import DOCX_HOECHSTENS, docx_zu_text  # noqa: F401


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


