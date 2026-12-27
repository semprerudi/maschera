"""Der Leser im eigenen Prozess (PDF und Word), mit Zeit- und Speichergrenze.

Teil von `core/dokumente/` (seit 2.8.0 aufgeteilt, Gemini Ge1).
"""

from __future__ import annotations


import atexit
import contextlib
import json
import re
import subprocess
import threading
from collections.abc import Callable, Collection
import sys
from pathlib import Path
from typing import Any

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

from core.dokumente import nachlese
from core.hinweise import Abbruch, Hinweis, hinweis
from core.dokumente.docx import docx_zu_text
from core.dokumente.odf import odf_zu_text
from core.dokumente.pptx import pptx_zu_text
from core.dokumente.xlsx import xlsx_zu_text
from core.dokumente import ocr
from core import fortschritt
from core.dokumente.pdf import _pdf_abweisen, pdf_oeffnen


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
# Sekunden. Ein 25-MB-PDF mit Text braucht unter 20; seit der Texterkennung
# (3.0.0) braucht eine gescannte Seite einige Sekunden, beim Schwaerzen das
# Doppelte (Erkennung und Nachlese); bis zu vier Seiten laufen zugleich.
PDF_ZEITLIMIT = 300
# Ein grosser Scan rechnet laenger, ein haengender Leser ist meist klein: je MB
# acht Sekunden mehr, unter den 15 Minuten, nach denen die Oberflaeche aufgibt.
PDF_ZEITLIMIT_GROSS = 840


def _zeitlimit(eingabe: bytes) -> int:
    return max(PDF_ZEITLIMIT, min(PDF_ZEITLIMIT_GROSS,
                                  PDF_ZEITLIMIT + 8 * (len(eingabe) // 1_000_000)))


PDF_SPEICHER = 3 * 1024 ** 3        # Adressraum des Lesers, wo es das gibt
LESER_MARKE = "MASCHERA-LESER:"
LESER_SCHALTER = "--maschera-lesen"
# Seit 2.5.1 auch Word: eine Datei von wenigen KB konnte mit einer Million
# leerer Elemente oder tief geschachtelten Tabellen Gigabyte belegen
# (Gegenpruefung 28.11.2026). Im eigenen Prozess trifft das den Leser.
# Seit 2.10.0 auch Excel, PowerPoint und OpenDocument (S14), aus demselben
# Grund: ein ZIP von wenigen KB kann im Leser Gigabyte belegen.
# Seit 3.0.0 auch Bilder: ein PNG von wenigen KB kann Gigabyte entpacken.
LESER_ARTEN = ("pdf", "docx", "xlsx", "pptx", "odf", "bild")
# Word direkt maskieren (seit 3.0.0, P30-2): zwei Schritte, beide hier, weil
# beide unbekanntes XML lesen. `docx-schreiben` bekommt auf stdin eine Zeile
# JSON mit den Spannen, danach die Datei.
MASKE_ARTEN = ("docx-lesetext", "docx-schreiben", "docx-maskieren", "pdf-maskieren",
               "bild-maskieren", "pdf-entsperren", "bild-karte", "pdf-seiten", "buero-maskieren",
               "rueckweg")


_FEHLERART = re.compile(
    r"([A-Za-z_][\w.]*(?:Error|Exception|Exit|Interrupt|Fault))(?::|$)")


def fehlerart(fehlerausgabe: str) -> str:
    """Die Art des Fehlers aus der letzten Zeile eines Fehlerberichts.

    Nur ein Name wie `MemoryError`, nie der Rest der Zeile. Ohne
    erkennbaren Namen: «unbekannt».
    """
    letzte = next((z.strip() for z in reversed(fehlerausgabe.splitlines())
                   if z.strip()), "")
    m = _FEHLERART.match(letzte)
    return m.group(1) if m else "unbekannt"


def _bueroleser(lesen: Callable[[bytes], tuple[str, list[Hinweis]]]
                ) -> Callable[[Path | bytes], tuple[str, list[Hinweis]]]:
    """Die Bueroleser nehmen Bytes; vom Pfad wird erst gelesen."""
    def aus_quelle(quelle: Path | bytes) -> tuple[str, list[Hinweis]]:
        roh = quelle if isinstance(quelle, bytes) else Path(quelle).read_bytes()
        return lesen(roh)
    return aus_quelle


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
    # Die Seiten gehen als Zeilen an den Dienst.
    fortschritt.kind_kanal(sys.stderr)
    ocr.merken(ocr.Helfer(bild=bild_karte, seiten=seiten_schritt))
    if art in MASKE_ARTEN:
        return _maske_kind(art)
    try:
        lesen = {"pdf": _pdf_lesen, "docx": docx_zu_text,
                 "xlsx": _bueroleser(xlsx_zu_text),
                 "pptx": _bueroleser(pptx_zu_text),
                 "odf": _bueroleser(odf_zu_text),
                 "bild": _bild_lesen}[art]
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


def _maske_schritt(art: str, eingabe: bytes, angaben: dict[str, Any]) -> dict[str, Any]:
    """Der eigentliche Schritt im Kindprozess (aus `_maske_kind`)."""
    import base64

    from core.dokumente import docx_maske
    aus: dict[str, Any]
    if art == "docx-lesetext":
        text, koerper, hinweise = docx_maske.lesetext(eingabe)
        aus = {"text": text, "koerper": koerper, "hinweise": hinweise}
    elif art == "docx-maskieren":
        datei, hinweise = docx_maske.maskieren(
            eingabe, {str(k): str(v) for k, v in angaben["woerterbuch"].items()})
        aus = {"datei": base64.b64encode(datei).decode(), "hinweise": hinweise}
    elif art == "bild-karte":
        karte = ocr.bildkarte(eingabe, str(angaben["art"]))
        aus = {"text": karte.text, "zeichen": karte.zeichen, "lage": karte.lage,
               "richtung": list(karte.richtung.items())}
    elif art == "pdf-maskieren":
        from core.dokumente import pdf_maske
        wb = {str(k): str(v) for k, v in angaben["woerterbuch"].items()}
        aus = {"datei": base64.b64encode(pdf_maske.maskieren(eingabe, wb)).decode()}
    elif art == "pdf-entsperren":
        from core.dokumente.pdf import pdf_entsperren as entsperren
        aus = {"datei": base64.b64encode(
            entsperren(eingabe, str(angaben["passwort"]))).decode()}
    elif art == "bild-maskieren":
        from core.dokumente import bild
        _bild_ohne_ocr()
        wb = {str(k): str(v) for k, v in angaben["woerterbuch"].items()}
        aus = {"datei": base64.b64encode(
            bild.maskieren(eingabe, str(angaben["endung"]), wb)).decode()}
    elif art == "pdf-seiten":
        aus = {"seiten": _seiten_kind(eingabe, angaben)}
    elif art == "rueckweg":
        from core.dokumente import rueckweg
        r = rueckweg.einsetzen(eingabe, str(angaben["endung"]),
                               {str(k): str(v) for k, v in angaben["woerterbuch"].items()})
        aus = {"datei": base64.b64encode(r.datei).decode(), "ersetzt": r.ersetzt,
               "fehlend": sorted(r.fehlend)}
    elif art == "buero-maskieren":
        from core.dokumente import buero_maske
        roh = eingabe
        wb = {str(k): str(v) for k, v in angaben["woerterbuch"].items()}
        aus = {"datei": base64.b64encode(buero_maske.maskieren(
            roh, str(angaben["endung"]), wb)).decode()}
    else:
        spannen = [(int(a), int(b), str(c)) for a, b, c in angaben["spannen"]]
        datei, hinweise = docx_maske.schreiben(
            eingabe, spannen, woerterbuch={str(k): str(v) for k, v
                                           in angaben.get("woerterbuch", {}).items()})
        aus = {"datei": base64.b64encode(datei).decode(),
               "hinweise": hinweise}
    return aus


def _maske_kind(art: str) -> int:
    """Ein Schritt des direkten Maskierens im eigenen Prozess."""
    from core.dokumente import nachlese, schwarz
    aus: dict[str, Any]
    try:
        eingabe = sys.stdin.buffer.read()
        angaben: dict[str, Any] = {}
        if art != "docx-lesetext":
            # Kopfzeile: JSON mit den Stellen und dem Schalter `tags` (seit
            # 3.0.0: ohne Tags echt geschwaerzt, siehe `schwarz.py`).
            kopf, _, eingabe = eingabe.partition(b"\n")
            angaben = json.loads(kopf)
            schwarz.tags_setzen(angaben.get("tags", True) is not False)
        # Sammelt der Server, sammelt das Kind auch und
        # gibt die Befunde mit der Datei zurueck. Der Zustand eines Prozesses
        # reist nicht von selbst.
        with contextlib.ExitStack() as stapel:
            rest = (stapel.enter_context(nachlese.melden())
                    if angaben.get("melden") else None)
            aus = _maske_schritt(art, eingabe, angaben)
            if rest:
                aus["rest"] = rest
    except Abbruch as e:
        aus = {"abbruch": [str(e), e.schluessel, e.werte]}
    except MemoryError:
        aus = {"abbruch": ["Die Datei braucht zu viel Speicher",
                           "leser_abgebrochen", {}]}
    except Exception as e:  # noqa: BLE001
        aus = {"fehler": f"{type(e).__name__}"}
    sys.stdout.write("\n" + LESER_MARKE + json.dumps(aus) + "\n")
    sys.stdout.flush()
    return 0


def word_lesetext(roh: bytes) -> tuple[str, int, list[Hinweis]]:
    """Schritt 1 des direkten Maskierens: Lesetext und Laenge des Koerpers."""
    aus = _prozess("docx-lesetext", roh)
    return aus["text"], aus["koerper"], aus["hinweise"]


def word_schreiben(roh: bytes, spannen: list[tuple[int, int, str]],
                   tags: bool = True, woerterbuch: dict[str, str] | None = None
                   ) -> tuple[bytes, list[Hinweis]]:
    """Schritt 2: die maskierte Word-Datei. Ohne `tags` echt geschwaerzt.
    `woerterbuch`: jeder Wert, auch ausserhalb des Lesetexts (Attribute,
    Nachlese)."""
    import base64
    kopf = json.dumps({"spannen": spannen, "tags": tags, "woerterbuch": woerterbuch or {},
                       "melden": nachlese.sammelt()},
                      ensure_ascii=True).encode()
    aus = _prozess("docx-schreiben", kopf + b"\n" + roh)
    nachlese.uebernehmen(aus.get("rest", []))
    return base64.b64decode(aus["datei"]), aus["hinweise"]


def word_maskieren(roh: bytes, woerterbuch: dict[str, str],
                   tags: bool = True) -> tuple[bytes, list[Hinweis]]:
    """Beide Schritte in einem Prozess (seit 3.1.0): die Datei und ihre Bilder
    werden nur einmal gelesen."""
    import base64
    kopf = json.dumps({"tags": tags, "woerterbuch": woerterbuch,
                       "melden": nachlese.sammelt()},
                      ensure_ascii=True).encode()
    aus = _prozess("docx-maskieren", kopf + b"\n" + roh)
    nachlese.uebernehmen(aus.get("rest", []))
    return base64.b64decode(aus["datei"]), aus["hinweise"]


def bild_karte(roh: bytes, art: str) -> ocr.Bildkarte:
    """Ein Bild im eigenen Prozess lesen, fuer `ocr.vorlesen`."""
    aus = _prozess("bild-karte", json.dumps({"art": art}).encode() + b"\n" + roh)
    return ocr.Bildkarte(
        aus["text"], aus["zeichen"],
        _lage(aus["lage"]),
        {int(n): (d[0], d[1]) for n, d in aus["richtung"]})


def _seiten_kind(roh: bytes, angaben: dict[str, Any]) -> list[list[Any]]:
    """Ein Teil der Seiten eines schon geprueften PDF (`ocr.verteilt`)."""
    import pymupdf

    from core.dokumente import pdf_maske
    nummern = [int(n) for n in angaben["seiten"]]
    fertig = fortschritt.zaehler(len(nummern))
    aus: list[list[Any]] = []
    with pymupdf.open(stream=roh, filetype="pdf") as dok:
        for n in nummern:
            if angaben["was"] == "nachlese":
                aus.append([n, pdf_maske.nachgelesen(dok, n, n in angaben["scans"])])
            else:
                k = ocr.seitenkarte(dok[n])
                aus.append([n, [k.text, k.art, k.zeichen, k.lage, k.erkannt,
                                list(k.richtung.items())]])
            fertig()
    return aus


def seiten_schritt(roh: bytes, seiten: list[int], was: str,
                   fertig: Callable[[], None], scans: Collection[int] = ()
                   ) -> dict[int, Any]:
    """`_seiten_kind` im eigenen Prozess; `fertig` je gemeldeter Seite."""
    gemeldet = 0

    def zeile(text: str) -> None:
        nonlocal gemeldet
        if text.startswith("N ") and gemeldet < len(seiten):
            gemeldet += 1
            fertig()
    kopf = json.dumps({"seiten": seiten, "was": was,
                       "scans": [n for n in seiten if n in scans]}).encode()
    aus = {int(n): inhalt for n, inhalt
           in _prozess("pdf-seiten", kopf + b"\n" + roh, zeile)["seiten"]}
    if was == "nachlese":
        return aus
    return {n: ocr.Seitenkarte(
        text, art, zeichen, _lage(lage), erkannt, {int(z): (d[0], d[1]) for z, d in richtung})
        for n, (text, art, zeichen, lage, erkannt, richtung) in aus.items()}


def _lage(lage: list[Any]) -> list[tuple[int, Any] | None]:
    """Die Lage der Zeichen, wie sie vor JSON war."""
    return [None if x is None else (x[0], tuple(x[1])) for x in lage]


def pdf_maskieren(roh: bytes, woerterbuch: dict[str, str], tags: bool = True) -> bytes:
    """Lesen und schwaerzen in einem Prozess (seit 3.1.0)."""
    return _datei_schritt("pdf-maskieren", roh, {"woerterbuch": woerterbuch}, tags)


def pdf_entsperren(roh: bytes, passwort: str) -> bytes:
    """Ein PDF mit Passwort oeffnen, im eigenen Prozess. Das Passwort geht
    ueber stdin, nie in die Befehlszeile: die sieht jeder auf dem Rechner."""
    return _datei_schritt("pdf-entsperren", roh, {"passwort": passwort}, True)


def bild_maskieren(roh: bytes, endung: str, woerterbuch: dict[str, str],
                   tags: bool = True) -> bytes:
    """Ein Bild lesen und schwaerzen in einem Prozess (seit 3.1.0)."""
    return _datei_schritt("bild-maskieren", roh,
                          {"endung": endung, "woerterbuch": woerterbuch}, tags)


def _datei_schritt(art: str, roh: bytes, angaben: dict[str, Any], tags: bool) -> bytes:
    import base64
    kopf = json.dumps({**angaben, "tags": tags, "melden": nachlese.sammelt()},
                      ensure_ascii=True).encode()
    aus = _prozess(art, kopf + b"\n" + roh)
    nachlese.uebernehmen(aus.get("rest", []))
    return base64.b64decode(aus["datei"])


def buero_maskieren(roh: bytes, endung: str, woerterbuch: dict[str, str],
                    tags: bool = True) -> bytes:
    """PowerPoint, Excel, OpenDocument maskiert als Datei (seit 3.0.0,
    `buero_maske.py`)."""
    return _datei_schritt("buero-maskieren", roh,
                          {"endung": endung, "woerterbuch": woerterbuch}, tags)


def datei_zurueck(roh: bytes, endung: str, woerterbuch: dict[str, str]
                  ) -> tuple[bytes, int, list[str]]:
    """Die Platzhalter einer bearbeiteten Datei zurueck in die Werte (seit
    3.5.0, `rueckweg.py`): Datei, Zahl der ersetzten, unbekannte."""
    import base64
    kopf = json.dumps({"endung": endung, "woerterbuch": woerterbuch}, ensure_ascii=True).encode()
    aus = _prozess("rueckweg", kopf + b"\n" + roh)
    return base64.b64decode(aus["datei"]), int(aus["ersetzt"]), [str(x) for x in aus["fehlend"]]


def bild_zu_text(roh: bytes) -> tuple[str, list[Hinweis]]:
    """Ein Bild zu Text, mit Texterkennung im eigenen Prozess."""
    return _im_prozess("bild", roh)


def _bild_ohne_ocr() -> None:
    if not ocr.verfuegbar():
        # Ohne Sprachdaten hiesse ein leerer Text «nichts erkannt», und das
        # waere eine Entwarnung ueber nichts.
        raise Abbruch("Bilder brauchen die Texterkennung, und ihre "
                      "Sprachdaten fehlen.", schluessel="bild_ohne_ocr")


def _bild_lesen(quelle: Path | bytes) -> tuple[str, list[Hinweis]]:
    """Ein Bild ueber den PDF-Weg lesen (`bild.py`). Die Hinweise des PDF
    passen nicht (Seiten, Layout); es bleiben zwei eigene."""
    from core.dokumente import bild
    roh = quelle if isinstance(quelle, bytes) else Path(quelle).read_bytes()
    _bild_ohne_ocr()
    pdf, _ = bild.als_pdf(roh)
    text, _ = _pdf_lesen(pdf)
    if not text.strip():
        return text, [hinweis(
            "bild_ohne_text",
            "Im Bild wurde kein Text erkannt. Ein leerer Befund heisst NICHT, "
            "dass keine Personendaten drin sind: Gesichter, Unterschriften und "
            "Fotos erkennt MASCHERA nicht.")]
    return text, [hinweis(
        "bild_erkannt",
        "Bild mit Texterkennung gelesen. Falsch erkannte Zeichen findet der "
        "Filter nicht; bitte den Text in 01 ansehen. Gesichter, Unterschriften "
        "und Fotos werden nicht geschwärzt.")]


def _leser_befehl(art: str, pfad: Path | str) -> list[str]:
    # Nur feste Arten und kein Pfad, der wie eine Option aussieht (CodeQL
    # py/command-line-injection, C35). Hochgeladenes kommt als «-» ueber
    # stdin; ein Pfad nur von der Kommandozeile oder aus einer Pruefung. Der
    # Kindprozess prueft die Art ein zweites Mal (Ende dieser Datei).
    if art not in LESER_ARTEN + MASKE_ARTEN:
        raise ValueError(f"unbekannte Leseart: {art!r}")
    if str(pfad) != "-" and str(pfad).startswith("-"):
        raise ValueError("Pfad beginnt mit «-»")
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
    aus = _prozess(art, pfad)
    return aus["text"], aus["hinweise"]


# Leser in eigener Gruppe bekommen das Strg+C des Terminals nicht mehr mit; endet
# der Dienst, enden sie mit ihm.
_laufend: set[subprocess.Popen[bytes]] = set()


@atexit.register
def _alle_beenden() -> None:
    for p in list(_laufend):
        fortschritt.gruppe_beenden(p)


def _ausfuehren(befehl: list[str], eingabe: bytes,
                weiter: Callable[[str], None] | None = None) -> subprocess.CompletedProcess[str]:
    """Wie `subprocess.run(..., capture_output=True, timeout=PDF_ZEITLIMIT)`,
    aber stderr wird WAEHREND des Laufs gelesen: dort
    meldet der Leser seine Seiten (`fortschritt.MARKE`), und der Dienst reicht
    sie an den Balken weiter. Alles andere auf stderr bleibt, wie vorher, fuer
    das Protokoll. Drei Faeden, damit keine Leitung voll laeuft und haengt."""
    weiter = weiter or fortschritt.bruecke()
    # Im Dienst ist der Leser Kopf einer eigenen Gruppe: ein Abbruch oder die
    # Zeitgrenze trifft auch die Prozesse, die er selbst startet. Diese bleiben
    # in seiner Gruppe.
    p = subprocess.Popen(befehl, stdin=subprocess.PIPE,  # noqa: S603 (wie oben)
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         start_new_session=not fortschritt.im_leseprozess())
    _laufend.add(p)
    lauf = fortschritt.aktuell()
    rest: list[str] = []

    def fehlerkanal() -> None:
        if p.stderr is None:
            return
        for roh in p.stderr:
            zeile = roh.decode("utf-8", errors="replace")
            if zeile.startswith(fortschritt.MARKE):
                if weiter is not None:
                    weiter(zeile[len(fortschritt.MARKE):])
            else:
                rest.append(zeile)

    def schreiben() -> None:
        if p.stdin is None:
            return
        try:
            p.stdin.write(eingabe)
            p.stdin.close()
        except OSError:
            pass        # der Leser ist schon weg; sein Ende sagt warum

    faeden = [threading.Thread(target=fehlerkanal, daemon=True),
              threading.Thread(target=schreiben, daemon=True)]
    for f in faeden:
        f.start()
    abgelaufen = threading.Event()

    def abbrechen() -> None:
        abgelaufen.set()
        fortschritt.gruppe_beenden(p)
    uhr = threading.Timer(_zeitlimit(eingabe), abbrechen)
    uhr.start()
    try:
        with lauf.prozess(p) if lauf is not None else contextlib.nullcontext():
            aus = p.stdout.read() if p.stdout is not None else b""
            # Noch nicht `wait()`: erst danach ist die Prozessnummer frei.
        p.wait()
    finally:
        uhr.cancel()
        _laufend.discard(p)
    for f in faeden:
        f.join(timeout=5)
    if lauf is not None:
        lauf.pruefen()
    if abgelaufen.is_set():
        raise subprocess.TimeoutExpired(befehl, _zeitlimit(eingabe))
    return subprocess.CompletedProcess(befehl, p.returncode,
                                       aus.decode("utf-8", errors="replace"),
                                       "".join(rest))


def _prozess(art: str, pfad: Path | bytes,
             weiter: Callable[[str], None] | None = None) -> dict[str, Any]:
    """Der Lauf im eigenen Prozess; das Ergebnis als Objekt."""
    roh = pfad if isinstance(pfad, bytes) else None
    try:
        lauf = _ausfuehren(_leser_befehl(art, "-" if isinstance(pfad, bytes) else pfad),
                           roh if roh is not None else b"", weiter)
    except subprocess.TimeoutExpired as e:
        raise Abbruch(
            f"Datei nach {e.timeout:.0f} s nicht gelesen. Ein beschaedigter oder "
            f"praeparierter Inhalt haelt den Leser fest.",
            schluessel="leser_zeit", sekunden=round(e.timeout))
    zeile = next((z for z in reversed(lauf.stdout.splitlines())
                  if z.startswith(LESER_MARKE)), None)
    if zeile is None:
        # Abgestuerzt, etwa an der Speichergrenze. Der Grund steht in
        # stderr, und der geht ins Protokoll, nicht in die Antwort.
        # Nur die ART des Fehlers, nie seine Meldung: die letzte Zeile eines
        # Fehlerberichts ist «ValueError: …», und hinter dem Doppelpunkt kann
        # ein Stueck des gelesenen Textes stehen (T-API-47).
        print(f"Leser ({art}) ohne Ergebnis (Rueckgabe {lauf.returncode}, "
              f"{fehlerart(lauf.stderr)})", file=sys.stderr, flush=True)
        raise Abbruch("Die Datei liess sich nicht lesen: der Leser brach ab "
                      "(zu gross oder beschaedigt)", schluessel="leser_abgebrochen")
    aus = json.loads(zeile[len(LESER_MARKE):])
    if "abbruch" in aus:
        text, schluessel, werte = aus["abbruch"]
        raise Abbruch(text, schluessel=schluessel, **werte)
    if "fehler" in aus:
        raise ValueError(aus["fehler"])
    return aus


def _pdf_lesen(pfad: Path | bytes) -> tuple[str, list[Hinweis]]:
    # Kein Rueckgriff auf den alten Namen `fitz` (23.11.2026): nur `fitz` hatten
    # Fassungen vor 1.24, und unter 1.28 steht CVE-2026-3308 offen.
    try:
        import pymupdf  # noqa: F401
    except ImportError:
        raise Abbruch(
            "PDF braucht pymupdf:\n"
            "  pip install --no-deps -r requirements-pdf.txt",
            schluessel="pdf_ohne_pymupdf")

    roh = pfad if isinstance(pfad, bytes) else Path(pfad).read_bytes()
    dok, sauber, ganz = pdf_oeffnen(roh)
    hinweise: list[Hinweis] = []
    seiten = []
    bildseiten: list[int] = []
    erkannt: list[int] = []
    bildtext: list[int] = []
    notizen = 0
    links = 0
    anhaenge = 0
    metadaten: list[str] = []
    try:
        with dok:
            karten = ocr.seitenkarten(dok, sauber, fortschritt.zaehler(dok.page_count))
            for n, seite in enumerate(dok, 1):
                # Gescannte Seiten liest die Texterkennung (seit 3.0.0), mit
                # derselben Funktion wie das Schwaerzen (`ocr.seitenkarten`).
                inhalt, art = karten[n - 1].text, karten[n - 1].art
                seiten.append(inhalt)
                if art == ocr.SCAN:
                    erkannt.append(n)
                elif art == ocr.BILDER:
                    bildtext.append(n)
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
                if art is None and (
                        (bilder and (wenig == 0 or (wenig < 300 and bedeckt > flaeche / 2)))
                        or (wenig == 0 and len(seite.get_drawings()) > 20)):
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
        if not ganz:
            raise _pdf_abweisen()
        raise
    text = ocr.trennungen("\n\n".join(seiten))[0]

    if erkannt:
        hinweise.append(hinweis(
            "pdf_erkannt",
            f"{len(erkannt)} gescannte Seite(n) mit Texterkennung gelesen: "
            f"{', '.join(map(str, erkannt))}. Falsch erkannte Zeichen findet "
            f"der Filter nicht; bitte den Text in 01 ansehen.",
            anzahl=len(erkannt), seiten=", ".join(map(str, erkannt))))
    if bildtext:
        hinweise.append(hinweis(
            "pdf_bildtext",
            f"Text in Bildern auf Seite(n) {', '.join(map(str, bildtext))} mit "
            f"Texterkennung gelesen; er steht am Ende der Seite.",
            seiten=", ".join(map(str, bildtext))))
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
        and sys.argv[1] == LESER_SCHALTER
        and sys.argv[2] in LESER_ARTEN + MASKE_ARTEN):
    raise SystemExit(lese_kind(sys.argv[2], sys.argv[3]))
