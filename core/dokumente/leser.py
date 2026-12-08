"""Der Leser im eigenen Prozess (PDF und Word), mit Zeit- und Speichergrenze.

Teil von `core/dokumente/` (seit 2.8.0 aufgeteilt, Gemini Ge1).
"""

from __future__ import annotations


import json
import subprocess
import sys
from pathlib import Path

if __name__ == "__main__":
    # Als Leseprozess gestartet. Der Projektstamm wird hier selbst gesetzt,
    # unabhaengig vom Arbeitsverzeichnis. Python setzt den Ordner des
    # Skripts (`core/dokumente/`) an die erste Stelle; dort liegen Module wie
    # `mail.py` und `pdf.py`, die keinen Namen der Standardbibliothek
    # verdecken sollen. Er wird durch den Projektstamm ersetzt.
    _hier = Path(__file__).resolve().parent
    if sys.path and Path(sys.path[0] or ".").resolve() == _hier:
        del sys.path[0]
    sys.path[:0] = [str(_hier.parent.parent)]

from core.hinweise import Abbruch, Hinweis, hinweis
from core.dokumente.docx import docx_zu_text
from core.dokumente.pdf import (_pdf_abweisen, pdf_entschaerfen, pdf_pruefen,
                                pdf_verdeckter_filter)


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
# `<app> --maschera-lesen <art> <pfad>`, sonst `python -s core/dokumente/leser.py --maschera-lesen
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
    """Der Leser im eigenen Prozess. Druckt Marke und JSON, gibt 0 zurueck.

    `pfad` gleich `-`: der Inhalt kommt ueber stdin (seit 2.9.0, O8-G5), und
    in den Meldungen heisst die Datei `eingabe.<art>`, wie vorher im Dienst.
    """
    try:
        import resource
        resource.setrlimit(resource.RLIMIT_AS, (PDF_SPEICHER, PDF_SPEICHER))
    except (ImportError, ValueError, OSError):
        pass        # Windows kennt es nicht, macOS setzt es nicht durch
    try:
        lesen = {"pdf": _pdf_lesen, "docx": docx_zu_text}[art]
        quelle: Path | bytes = (sys.stdin.buffer.read() if pfad == "-"
                                else Path(pfad))
        text, hinweise = lesen(quelle)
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


def _leser_befehl(art: str, pfad: Path | str) -> list[str]:
    if getattr(sys, "frozen", False):
        return [sys.executable, LESER_SCHALTER, art, str(pfad)]
    # NICHT `-I`: das ignoriert PYTHONPATH, und ueber den bindet die AppImage
    # ihre Bibliotheken ein; der Leser fand dort PyMuPDF nicht (gemessen
    # 28.11.2026). Der Leser bekommt dieselbe Umgebung wie der Dienst, nur
    # ohne das Benutzerverzeichnis (`-s`).
    return [sys.executable, "-s", str(Path(__file__).resolve()),
            LESER_SCHALTER, art, str(pfad)]


def pdf_zu_text(pfad: Path | bytes) -> tuple[str, list[Hinweis]]:
    """Ein PDF zu Text, gelesen in einem eigenen Prozess."""
    return _im_prozess("pdf", pfad)


def _im_prozess(art: str, pfad: Path | bytes) -> tuple[str, list[Hinweis]]:
    """Eine Datei in einem eigenen Prozess lesen, mit Zeit- und Speichergrenze.

    Bytes gehen ueber stdin (seit 2.9.0, O8-G5): ein hochgeladenes Dokument
    muss dafuer nicht mehr auf die Platte.
    """
    roh = pfad if isinstance(pfad, bytes) else None
    try:
        fertig = subprocess.run(  # noqa: S603 (eigener Interpreter, feste Argumente)
            _leser_befehl(art, "-" if isinstance(pfad, bytes) else pfad),
            capture_output=True, timeout=PDF_ZEITLIMIT,
            input=roh if roh is not None else b"")
    except subprocess.TimeoutExpired:
        raise Abbruch(
            f"Datei nach {PDF_ZEITLIMIT} s nicht gelesen. Ein beschaedigter oder "
            f"praeparierter Inhalt haelt den Leser fest.",
            schluessel="leser_zeit", sekunden=PDF_ZEITLIMIT)
    lauf = subprocess.CompletedProcess(
        fertig.args, fertig.returncode,
        fertig.stdout.decode("utf-8", errors="replace"),
        fertig.stderr.decode("utf-8", errors="replace"))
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


def _pdf_lesen(pfad: Path | bytes) -> tuple[str, list[Hinweis]]:
    # Kein Rueckgriff auf den alten Namen `fitz` (23.11.2026): nur `fitz` hatten
    # Fassungen vor 1.24, und unter 1.28 steht CVE-2026-3308 offen.
    try:
        import pymupdf
    except ImportError:
        raise Abbruch(
            "PDF braucht pymupdf:\n"
            "  pip install --no-deps -r requirements-pdf.txt",
            schluessel="pdf_ohne_pymupdf")

    roh = pfad if isinstance(pfad, bytes) else Path(pfad).read_bytes()
    if pdf_verdeckter_filter(roh):
        raise _pdf_abweisen()

    sauber = pdf_entschaerfen(roh)
    hinweise: list[Hinweis] = []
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


if (__name__ == "__main__" and len(sys.argv) == 4
        and sys.argv[1] == LESER_SCHALTER and sys.argv[2] in LESER_ARTEN):
    raise SystemExit(lese_kind(sys.argv[2], sys.argv[3]))
