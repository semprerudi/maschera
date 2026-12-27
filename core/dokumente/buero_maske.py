"""PowerPoint, Excel und OpenDocument maskiert als Datei (seit 3.0.0).

Teil von `core/dokumente/`, im Leseprozess (`leser.py`), weil unbekanntes
XML gelesen wird. Anders als bei Word gibt es keine Karte vom Lesetext zur
Datei: wie beim PDF wird jeder Wert des Woerterbuchs ueberall in der Datei
ersetzt, an Wortgrenzen, der laengere zuerst (`textform.wert_spannen`, dieselbe
Regel wie in der Oberflaeche). Masken, die in 02 von Hand gesetzt, entfernt
oder umbenannt wurden, gelten so auch in der Datei.

Ersetzt wird in jedem XML-Teil, auch in denen, die 01 nicht zeigt
(Folienmaster, Layouts, Kommentare, Diagramme, Kopf- und Fusszeilen von
Tabellen): ein Name, der auf einer Folie erkannt wurde, verschwindet auch aus
der Fusszeile des Masters. Ein Absatz wird als Ganzes gelesen (die Laeufe in
OOXML, der gemischte Inhalt in OpenDocument), damit ein Wert, der auf zwei
Stuecke verteilt ist, gefunden wird; der Platzhalter steht im ersten Stueck,
das der Wert beruehrt, und traegt dessen Formatierung.

Tabellen (Excel, OpenDocument):

- Eine Zahl oder ein Datum, das ein Wert ist, wird zu Text mit dem
  Platzhalter. Die Zahl selbst bleibt nirgends stehen, auch nicht in einem
  Attribut von OpenDocument.
- Eine Formel, die nach dem Ersetzen noch einen Wert traegt, faellt weg; der
  angezeigte Wert bleibt. Die Berechnungskette von Excel (`calcChain.xml`)
  wird entfernt, Excel baut sie neu.
- Ein Blattname, der ein Wert ist, wird umbenannt, ohne die Klammern des
  Platzhalters (Excel erlaubt sie nicht), und jeder Verweis darauf in Formeln,
  Namen, Diagrammen, Links und Einstellungen mit.

Immer, ohne Erkennung: Dokumenteigenschaften geleert, Autoren der Kommentare
ersetzt, das Vorschaubild entfernt, in OpenDocument auch die Ersatzbilder
eingebetteter Objekte (sie zeigen ein Diagramm mit seinen Werten). Bilder
(PNG, JPEG) liest die Texterkennung; ein Wert darin wird im Bild geschwaerzt
wie bei Word.

Zum Schluss wird die fertige Datei noch einmal maskiert: gaebe es noch etwas
zu ersetzen, meldet es `nachlese.befund` (`buero_nachlese`).
"""

from __future__ import annotations

import posixpath
import re
from bisect import bisect_left
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from core.dokumente import karte as kt
from core.dokumente import paketmaske as pk
from core.dokumente import ocr, xlsx, xmlbaum
from core.dokumente import formel, nachlese, schwarz
from core.dokumente.paket import KOPF_ELEMENTE, Paket, kopf_getarnt, vml_lesbar
from core.dokumente.paket import lokal as _lokal
from core.hinweise import Abbruch
from core.textform import wert_spannen
from core.wortsuche import fest

# Je Endung: Art fuer den Paketleser, Familie, Ordner der Bilder (klein),
# Ordner eingebetteter Dateien.
_ARTEN: dict[str, tuple[str, str, str, tuple[str, ...]]] = {
    ".pptx": ("PowerPoint", "ooxml", "ppt/media/", ("ppt/embeddings/", "ppt/activex/")),
    ".xlsx": ("Excel", "ooxml", "xl/media/", ("xl/embeddings/", "xl/activex/")),
    ".xlsm": ("Excel", "ooxml", "xl/media/", ("xl/embeddings/", "xl/activex/")),
    ".odt": ("OpenDocument", "odf", "pictures/", ()),
    ".ods": ("OpenDocument", "odf", "pictures/", ()),
    ".odp": ("OpenDocument", "odf", "pictures/", ()),
}
# Vorlagen: wie ihr Format, die Typangabe bleibt.
for _vorlage, _format in ((".potx", ".pptx"), (".xltx", ".xlsx"), (".xltm", ".xlsm"),
                          (".ott", ".odt"), (".ots", ".ods"), (".otp", ".odp")):
    _ARTEN[_vorlage] = _ARTEN[_format]
ENDUNGEN = tuple(_ARTEN)

# Textelemente nach lokalem Namen. OOXML: DrawingML und Tabellen `t`, alte
# Kommentare `text`, Diagrammwerte `v`, Kopf- und Fusszeilen der Blaetter.
# OpenDocument: Titel und Beschreibung von Bildern.
_TEXT = {"t", "text", "v", "oddHeader", "evenHeader", "firstHeader",
         "oddFooter", "evenFooter", "firstFooter", "title", "desc"}
# Kopf- und Fusszeilen der Excel-Blaetter tragen Steuercodes mitten im Text
# (`&LAmt Muster&RSeite &P`). Fuer die Suche werden sie zu Leerzeichen
# gleicher Laenge, sonst laege vor «Amt» keine Wortgrenze; geschrieben wird
# der Originaltext, die Codes bleiben.
_KOPF = KOPF_ELEMENTE
# Formeln ausserhalb der Zellen: Namen, Gueltigkeit (`formula1/2`) und
# bedingte Formate (`formula`). Die zwei letzten trugen Namen im Klartext
# (Gegenpruefung Gemini 20.12.2026, G5).
# Namen, die Excel nur aus Buchstaben, Ziffern, Punkt und Unterstrich
# annimmt: mit den Klammern eines Platzhalters meldete es eine defekte Datei.
_BEREICHSNAMEN = {("definedName", "name"), ("table", "name"), ("table", "displayName"),
                  ("slicerCacheDefinition", "name"), ("slicer", "cache"), ("slicerCache", "name")}
_BEREICHSNAMEN_ODF = {("named-range", "name"), ("named-expression", "name"),
                      ("database-range", "name")}
_FORMELN = {"definedName", "formula", "formula1", "formula2"}
_SPALTENFORMELN = {"calculatedColumnFormula", "totalsRowFormula"}
# Laengen, die Excel annimmt; ein Platzhalter ist oft laenger als der Wert.
_HOECHSTENS = {"promptTitle": 32, "errorTitle": 32, "prompt": 255, "error": 255,
               "tooltip": 255, "display": 255}
_KOPF_HOECHSTENS = 255
# Felder in OpenDocument, die ihren Wert noch einmal als Attribut tragen.
_ODF_FELDWERT = {"date-value", "time-value", "value", "boolean-value"}


# Absaetze: ihre Textelemente werden zusammen gelesen.
_ABSATZ_OOXML = {"p", "si", "is"}
_ABSATZ_ODF = {"p", "h"}
# Trenner im Absatz, die zum Text gehoeren, aber in keinem Element stehen.
_TRENNER = {"br": "\n", "tab": "\t", "line-break": "\n"}
# Attribute mit freiem Text. `tableColumn/name` steht nicht hier: es muss zur
# Kopfzelle passen und eindeutig sein (`_tabellenkoepfe`).
_ATTR_TEXT = {"cNvPr": ("descr", "title", "name"), "hyperlink": ("display", "tooltip"),
              "tableColumn": ("totalsRowLabel",),
              "frame": ("name",), "page": ("name",), "a": ("href",),
              "user-field-decl": ("string-value",), "table-cell": ("string-value",),
              "shape": ("alt", "title")}
# Personen in Kommentaren: ersetzt, nicht erkannt.
_AUTOREN = {"cmAuthor", "author", "person"}
_AUTOR_ATTR = {"name": "MASCHERA", "initials": "M", "userId": "",
               "providerId": "", "displayName": "MASCHERA"}
_AUTOR_TEXT = {"author", "creator"}
# Eigenschaften in OpenDocument, die bleiben (Daten, Zaehler, Programm).
_META_BLEIBT = {"creation-date", "date", "editing-duration", "editing-cycles",
                "generator", "document-statistic"}
_BILDARTEN = ocr.BILDARTEN
# OpenDocument: Vorschaubild, Ersatzbilder eingebetteter Objekte und die
# Vorschau einer Tabelle auf einer Folie. Sie traegt den ganzen Text der
# Tabelle in einem Format, das niemand hier liest (24.12.2026).
_ODF_WEG = re.compile(r"^(?:(?:thumbnails|objectreplacements)/|pictures/tablepreview[^/]*$)")
# OpenDocument: Werte einer Zelle, die neben dem angezeigten Text stehen.
_ODF_WERTE = {"value", "date-value", "time-value", "boolean-value", "formula",
              "value-type", "currency"}
# OpenDocument: Namensraeume und die Vorlage fuer schwarz hinterlegte Platzhalter.
_ODF_TEXT = "urn:oasis:names:tc:opendocument:xmlns:text:1.0"
_ODF_OFFICE = "urn:oasis:names:tc:opendocument:xmlns:office:1.0"
_ODF_STYLE = "urn:oasis:names:tc:opendocument:xmlns:style:1.0"
_ODF_FO = "urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0"
_ODF_STIL = "MASCHERA_schwarz"
_ODF_SPANBAR = {"p", "h", "span", "a"}
_ODF_ABSATZIG = {"p", "h", "span", "a", "list", "list-item", "section"}
# In Blattnamen verboten (Excel, LibreOffice).
_BLATT_VERBOTEN = re.compile(r"[\[\]:*?/\\]")


@dataclass
class _Lauf:
    wb: dict[str, str]
    familie: str
    mappe: Any = None
    blaetter: dict[str, str] = field(default_factory=dict)
    weg: set[str] = field(default_factory=set)
    # Excel-Tabellen: (Teil, Spaltennummer) und (Blatt, Zelle) -> neuer Name
    spalten: dict[tuple[str, int], str] = field(default_factory=dict)
    koepfe: dict[tuple[str, str], str] = field(default_factory=dict)
    # Der Fortschritt: Teil und Anteil daran
    fertig: Callable[..., None] = lambda *_: None


def _a(k: Any, name: str) -> str:
    return kt._attr_wert(k, name) or ""


# ---------------------------------------------------------------------------
# Starttags umbauen
# ---------------------------------------------------------------------------

def _starttag(roh: bytes, k: Any, neu: dict[str, str | None],
              dazu: str = "") -> bytes:
    """Der Starttag von `k` mit geaenderten Attributen: `neu` nach lokalem
    Namen, None entfernt. `dazu` wird angehaengt (roh, schon maskiert)."""
    tag = roh[k.a0:k.a1]
    m = xmlbaum._NAME.match(tag)
    i = m.end() if m else 1
    aus = [tag[:i]]
    while True:
        a = xmlbaum._ATTR.match(tag, i)
        if a is None:
            break
        name = a.group(1).rsplit(b":", 1)[-1].decode()
        if name in neu:
            wert = neu[name]
            if wert is not None:
                aus.append(b" " + a.group(1) + b'="'
                           + xmlbaum.attr_maskieren(wert).encode() + b'"')
        else:
            aus.append(a.group(0))
        i = a.end()
    if dazu:
        aus.append(b" " + dazu.encode())
    aus.append(tag[i:])
    return b"".join(aus)


# ---------------------------------------------------------------------------
# Ersetzen in einer Folge von Stuecken
# ---------------------------------------------------------------------------

def _ersetzen(text: str, spannen: list[tuple[int, int, str]],
              zeichen: list[int | None], marke: bool = False) -> dict[int, str]:
    """Neuer Text je Stueck (Nummer in der Folge). `zeichen` sagt fuer jedes
    Zeichen, in welchem Stueck es steht (None: Trenner)."""
    weg: set[int] = set()
    anker: dict[int, str] = {}
    for a, b, ph in spannen:
        erstes = next((i for i in range(a, b) if zeichen[i] is not None), None)
        if erstes is None:
            continue
        weg.update(range(a, b))
        anker[erstes] = ph
    neu: dict[int, list[str]] = {}
    for i, c in enumerate(text):
        nr = zeichen[i]
        if nr is None:
            continue
        stueck = neu.setdefault(nr, [])
        if i in anker:
            ph = schwarz.anzeige(anker[i])
            stueck.append(schwarz.MARKE_AUF + ph + schwarz.MARKE_ZU if marke else ph)
        elif i not in weg:
            stueck.append(c)
    return {nr: "".join(t) for nr, t in neu.items()}


def _ersetzt(text: str, wb: dict[str, str]) -> str | None:
    """Der Text mit Platzhaltern, oder None, wenn kein Wert darin steht."""
    spannen = wert_spannen(text, wb, leerraum=True)
    if not spannen:
        return None
    return _ersetzen(text, spannen, [0] * len(text)).get(0, "")


# Ein Stueck: (Art, Anfang, Ende in den Bytes, Text). Art "t": Text, der
# ersetzt wird; "|": ein Trenner als Element, der wegfaellt, wenn er ganz in
# einem Wert liegt; "": ein Trenner ohne Element (ein innerer Absatz).
Stueck = tuple[str, int, int, str]


def _odf_folge(p: Any, folge: list[Stueck], tiefe: int = 0,
               spanbar: set[int] | None = None) -> None:
    """Gemischter Inhalt eines Absatzes: Text des Elements, je Kind dessen
    Inhalt, dann sein `tail`. Innere Absaetze und Notizen sind eigene
    Absaetze; von ihnen zaehlt nur der `tail`. `spanbar` sammelt die Stuecke,
    die direkt in einem Absatz, Span oder Link stehen: nur dort darf ein
    Platzhalter in ein eigenes `text:span`."""
    if tiefe > 200:
        raise Abbruch("Zu tief verschachtelt", schluessel="buero_kaputt")
    kinder = list(p.kinder)
    hier = spanbar is not None and _lokal(p.tag) in _ODF_SPANBAR \
        and p.tag.startswith("{" + _ODF_TEXT + "}")
    if hier and spanbar is not None:
        spanbar.add(p.a1)
        spanbar.update(k.e1 for k in kinder)
    folge.append(("t", p.a1, kinder[0].a0 if kinder else p.e0, p.text or ""))
    for j, k in enumerate(kinder):
        n = _lokal(k.tag)
        if n in _TRENNER:
            folge.append(("|", k.a0, k.e1, _TRENNER[n]))
        elif n == "s":
            try:
                anzahl = max(1, min(int(_a(k, "c") or "1"), 1000))
            except ValueError:
                anzahl = 1
            folge.append(("|", k.a0, k.e1, " " * anzahl))
        elif n in ("p", "h"):
            folge.append(("", 0, 0, "\n"))
        elif n not in ("note", "annotation", "tracked-changes") and not (
                n in ("title", "desc") and "svg" in k.tag):
            # Titel und Beschreibung eines Rahmens (`svg:title`) sind eigene
            # Gruppen (`_gruppen`). Hier klebten sie am Text dahinter:
            # «LindenwegZumsteg» hat keine Wortgrenze (24.12.2026).
            _odf_folge(k, folge, tiefe + 1, spanbar)
        ende = kinder[j + 1].a0 if j + 1 < len(kinder) else p.e0
        folge.append(("t", k.e1, ende, k.tail or ""))


def _vml_folge(k: Any, folge: list[Stueck], tiefe: int = 0) -> None:
    """Gemischter Inhalt eines VML-Textfelds (`<div><font>...</font></div>`):
    Text, Kinder, `tail`, ohne Absatzgrenzen."""
    if tiefe > 200:
        raise Abbruch("Zu tief verschachtelt", schluessel="buero_kaputt")
    kinder = list(k.kinder)
    folge.append(("t", k.a1, kinder[0].a0 if kinder else k.e0, k.text or ""))
    for j, c in enumerate(kinder):
        n = _lokal(c.tag)
        if n in _TRENNER:
            folge.append(("|", c.a0, c.e1, _TRENNER[n]))
        else:
            _vml_folge(c, folge, tiefe + 1)
        ende = kinder[j + 1].a0 if j + 1 < len(kinder) else k.e0
        folge.append(("t", c.e1, ende, c.tail or ""))


def _ist_feld(k: Any) -> bool:
    """Ein Feld im Absatz (`text:title`, `text:creator`) ist Text wie jeder
    andere und schon mit ihm ersetzt; gleich heissen `svg:title` und
    `dc:creator`. Doppelt ersetzt brach die Datei ab (24.12.2026)."""
    return str(k.tag).startswith("{" + _ODF_TEXT + "}")


def _gruppen(wurzel: Any, familie: str,
             spanbar: set[int] | None = None) -> list[list[Stueck]]:
    gruppen: list[list[Stueck]] = []
    im_absatz: set[int] = set()
    if familie == "vml":
        # Alte Zeichnungen (Formularfelder, Kommentarrahmen): Text steht nur
        # in Textfeldern; der Rest sind Lagen und Zahlen der Steuerung.
        for k in wurzel.iter():
            if _lokal(k.tag) == "textbox":
                folge: list[Stueck] = []
                _vml_folge(k, folge)
                gruppen.append(folge)
        return gruppen
    for p in wurzel.iter():
        n = _lokal(p.tag)
        if familie == "odf":
            if id(p) in im_absatz:
                continue
            absaetze = [k for k in p.kinder if _lokal(k.tag) in _ABSATZ_ODF]
            if n in ("table-cell", "covered-table-cell") and len(absaetze) > 1:
                # Eine Zelle mit Umbruch sind mehrere Absaetze; ein Name
                # ueber den Umbruch hinweg ist trotzdem ein Wert.
                folge = []
                for i, a in enumerate(absaetze):
                    if i:
                        folge.append(("", 0, 0, "\n"))
                    _odf_folge(a, folge, spanbar=spanbar)
                    im_absatz.add(id(a))
                gruppen.append(folge)
            elif n in _ABSATZ_ODF:
                folge = []
                _odf_folge(p, folge, spanbar=spanbar)
                gruppen.append(folge)
            continue
        if id(p) in im_absatz or not (n in _ABSATZ_OOXML or (n == "text" and p.kinder)):
            continue
        folge = []
        lautschrift: set[int] = set()
        for k in p.iter():
            im_absatz.add(id(k))
            m = _lokal(k.tag)
            # Die Lautschrift (`rPh`) liest der Leser nicht (`xlsx.py`); hier
            # haengte sie sich an den Zellentext, «Hans MusterHans Muster»
            # hatte keine Wortgrenze mehr, und der Name blieb. Sie faellt in `_teil_maskieren` ganz weg.
            if m == "rPh" or (k.eltern is not None and id(k.eltern) in lautschrift):
                lautschrift.add(id(k))
                continue
            if m in _TEXT and k is not p and not k.kinder:
                folge.append(("t", k.a1, k.e0, k.text or ""))
            elif m in _TRENNER:
                folge.append(("|", k.a0, k.e1, _TRENNER[m]))
        gruppen.append(folge)
    for k in wurzel.iter():
        if id(k) in im_absatz or _lokal(k.tag) not in _TEXT or k.kinder or not k.text:
            continue
        if _ist_feld(k):
            continue
        # Der Wert einer Zelle in Excel ist eine Zahl oder ein Verweis auf
        # einen geteilten Text; er wird ueber die Zelle maskiert.
        if _lokal(k.tag) == "v" and k.eltern is not None and _lokal(k.eltern.tag) == "c":
            continue
        gruppen.append([("k" if _lokal(k.tag) in _KOPF else "t", k.a1, k.e0, k.text)])
    return gruppen


def _gruppe_ersetzen(karte: kt.Karte, teil: str, folge: list[Stueck],
                     wb: dict[str, str], geaendert: list[int],
                     laeufe: dict[int, schwarz.Lauf] | None = None,
                     spanbar: set[int] | None = None,
                     odf_text: str | None = None) -> bool:
    """Gibt zurueck, ob ein Platzhalter in ein `text:span` kam (dann braucht
    der Teil die Vorlage dafuer)."""
    text = ""
    such = ""
    zeichen: list[int | None] = []
    lagen: list[tuple[int, int, int]] = []
    for nr, (art, _, _, t) in enumerate(folge):
        if art == "|":
            lagen.append((nr, len(text), len(text) + len(t)))
        zeichen += [nr if art in ("t", "k") else None] * len(t)
        text += t
        such += kopf_getarnt(t) if art == "k" else t
    spannen = wert_spannen(such, wb, leerraum=True)
    if not spannen:
        return False
    gespannt = False
    for nr, t in _ersetzen(text, spannen, zeichen, marke=True).items():
        _, a, b, alt = folge[nr]
        klar = schwarz.ohne_marke(t)
        if klar == alt:
            continue
        if folge[nr][0] == "k" and len(klar) > _KOPF_HOECHSTENS >= len(alt):
            klar = t = klar[:_KOPF_HOECHSTENS].rsplit(" ", 1)[0]
        if not schwarz.hat_marke(t):
            neu = xmlbaum.maskieren(klar).encode()
        elif laeufe and a in laeufe:
            neu, _ = schwarz.geteilt(t, laeufe[a])
        elif odf_text and spanbar and a in spanbar:
            neu = "".join(
                f'<{odf_text}span {odf_text}style-name="{_ODF_STIL}">'
                f"{xmlbaum.maskieren(x)}</{odf_text}span>" if ph else xmlbaum.maskieren(x)
                for x, ph in schwarz.stuecke(t)).encode()
            gespannt = True
        else:
            neu = xmlbaum.maskieren(klar).encode()
        karte.aendern(teil, a, b, neu)
        geaendert.append(a)
    # Ein Trenner mitten in einem Wert (`079<text:s/>123`) faellt mit, sonst
    # stuende er neben dem Platzhalter.
    for nr, von, bis in lagen:
        if any(a < von and bis <= b for a, b, _ in spannen):
            karte.aendern(teil, folge[nr][1], folge[nr][2], b"")
    return gespannt


def _praefix(roh: bytes, ns: str) -> str | None:
    """Das Praefix, unter dem ein Teil einen Namensraum erklaert."""
    m = re.search(rb'xmlns:([\w.-]+)="' + re.escape(ns.encode()) + rb'"', roh)
    return m.group(1).decode() + ":" if m else None


def _odf_stil(karte: kt.Karte, teil: str, wurzel: Any) -> None:
    """Die Zeichenvorlage fuer schwarz hinterlegte Platzhalter in den
    automatischen Vorlagen des Teils. Namensraeume am Element selbst
    erklaert, damit es nicht auf die Praefixe des Teils angewiesen ist."""
    stil = (f'<s:style xmlns:s="{_ODF_STYLE}" xmlns:f="{_ODF_FO}" s:name="{_ODF_STIL}" '
            's:family="text"><s:text-properties f:background-color="#000000" '
            f'f:color="#{schwarz._schrift().lower()}"/></s:style>').encode()
    kinder = list(wurzel.kinder)
    auto = next((k for k in kinder if k.tag == "{" + _ODF_OFFICE + "}automatic-styles"), None)
    if auto is not None and auto.e0 > auto.a1:
        karte.aendern(teil, auto.e0, auto.e0, stil)
        return
    if auto is not None:
        neu = (f'<o:automatic-styles xmlns:o="{_ODF_OFFICE}">'.encode() + stil
               + b"</o:automatic-styles>")
        karte.aendern(teil, auto.a0, auto.e1, neu)
        return
    vor = next((k for k in kinder if k.tag in ("{" + _ODF_OFFICE + "}body",
                                                "{" + _ODF_OFFICE + "}master-styles")), None)
    if vor is not None:
        karte.aendern(teil, vor.a0, vor.a0,
                      f'<o:automatic-styles xmlns:o="{_ODF_OFFICE}">'.encode() + stil
                      + b"</o:automatic-styles>")


# ---------------------------------------------------------------------------
# Blattnamen
# ---------------------------------------------------------------------------

def _blattnamen(paket: Paket, lauf: _Lauf, endung: str) -> None:
    """Neue Namen fuer Blaetter, deren Name ein Wert ist."""
    if endung in (".xlsx", ".xlsm", ".xltx", ".xltm"):
        teil, tag = lauf.mappe.haupt, "sheet"
    elif endung in (".ods", ".ots"):
        teil, tag = "content.xml", "table"
    else:
        return
    if not paket.hat(teil):
        return
    namen = [_a(k, "name") for k in xmlbaum.lesen(paket.bytes(teil)).iter()
             if _lokal(k.tag) == tag]
    belegt = set(namen)
    for alt in namen:
        neu = _ersetzt(alt, lauf.wb)
        if neu is None:
            continue
        neu = _BLATT_VERBOTEN.sub("", neu).strip("' ")[:31] or "Blatt"
        basis, n = neu, 2
        while neu in belegt:
            neu = f"{basis[:28]} {n}"
            n += 1
        belegt.add(neu)
        lauf.blaetter[alt] = neu


def _tabellenkoepfe(paket: Paket, lauf: _Lauf) -> None:
    """Spaltennamen von Excel-Tabellen. Jeder muss in seiner Tabelle eindeutig
    sein und genau so in der Kopfzelle stehen, sonst meldet Excel eine defekte
    Datei. Ohne Tags hiessen alle maskierten Spalten gleich."""
    for rels in paket.namen:
        if not re.fullmatch(r"xl/worksheets/_rels/[^/]+\.rels", rels, re.I):
            continue
        blatt = rels.replace("_rels/", "")[:-len(".rels")]
        for r in xmlbaum.lesen(paket.bytes(rels)).iter():
            if not _a(r, "Type").endswith("/table"):
                continue
            teil = _ziel(rels, _a(r, "Target"))
            if not paket.hat(teil):
                continue
            wurzel = xmlbaum.lesen(paket.bytes(teil))
            m = re.match(r"([A-Z]+)(\d+)", _a(wurzel, "ref"))
            namen = [_a(c, "name") for c in wurzel.iter() if _lokal(c.tag) == "tableColumn"]
            belegt = {x.lower() for x in namen}
            for i, alt in enumerate(namen):
                basis = _ersetzt(alt, lauf.wb)
                if basis is None:
                    continue
                neu, nr = basis, 2
                while neu.lower() in belegt:
                    neu, nr = f"{basis} {nr}", nr + 1
                belegt.add(neu.lower())
                lauf.spalten[teil, i] = neu
                if m and _a(wurzel, "headerRowCount") != "0":
                    lauf.koepfe[blatt, _spalte(m[1], i) + m[2]] = neu


def _spalte(ab: str, weiter: int) -> str:
    """Der Buchstabe der Spalte `weiter` Spalten rechts von `ab`."""
    n = weiter
    for i, c in enumerate(reversed(ab)):
        n += (ord(c) - 64) * 26 ** i
    aus = ""
    while n:
        n, rest = divmod(n - 1, 26)
        aus = chr(65 + rest) + aus
    return aus


def _verweise(text: str, lauf: _Lauf) -> str:
    """Blattnamen in einer Formel oder einem Bereich umbenennen."""
    trenner, davor = ("!", formel.VOR_BLATT) if lauf.familie == "ooxml" else (".", formel.VOR_BLATT_ODF)
    for alt, neu in lauf.blaetter.items():
        zitiert = "'" + neu.replace("'", "''") + "'" + trenner
        text = text.replace("'" + alt.replace("'", "''") + "'" + trenner, zitiert)
        # Ein neuer Blattname traegt keinen Rueckstrich (`_BLATT_VERBOTEN`).
        text = re.sub(davor + re.escape(alt + trenner), zitiert, text)
    return text


# ---------------------------------------------------------------------------
# Ein Teil
# ---------------------------------------------------------------------------

def _excel_zellen(karte: kt.Karte, teil: str, roh: bytes, wurzel: Any,
                  lauf: _Lauf) -> set[int]:
    """Zahlen, Daten und Formeln in einem Blatt. Gibt die Zellen zurueck, die
    ganz neu geschrieben sind."""
    neu_geschrieben: set[int] = set()
    weg_si: set[str] = set()
    formeln: list[Any] = []
    for c in wurzel.iter():
        if _lokal(c.tag) != "c":
            continue
        typ = _a(c, "t") or "n"
        v = next((k for k in c.kinder if _lokal(k.tag) == "v"), None)
        f = next((k for k in c.kinder if _lokal(k.tag) == "f"), None)
        kopfname = lauf.koepfe.get((teil, _a(c, "r")))
        if kopfname is not None or (typ not in ("s", "inlineStr") and v is not None and v.text):
            anzeige = lauf.mappe.wert(c).replace("\r\n", "\n").replace("\n", " ").strip()
            neu = kopfname if kopfname is not None else _ersetzt(anzeige, lauf.wb)
            if neu is not None:
                name = xmlbaum._NAME.match(roh, c.a0)
                praefix = roh[c.a0 + 1:name.end() - 1].decode() if name else ""
                kopf = _starttag(roh, c, {"t": None, "cm": None, "vm": None,
                                          "ph": None}, 't="inlineStr"')
                karte.aendern(teil, c.a0, c.e1, kopf + (
                    f'<{praefix}is><{praefix}t xml:space="preserve">'
                    f"{xmlbaum.maskieren(neu)}</{praefix}t></{praefix}is>"
                    f"</{praefix}c>").encode())
                neu_geschrieben.add(id(c))
                if f is not None and _a(f, "t") == "shared" and _a(f, "ref"):
                    weg_si.add(_a(f, "si"))
                continue
        if f is not None:
            formeln.append(f)
    for f in formeln:
        text = f.text or ""
        um = _verweise(text, lauf)
        # Auch ueber einen Namensbereich (`=SUMME(Rudolf_Zumsteg)`).
        if text and formel.ersetzt(um, lauf.wb) != um:
            karte.aendern(teil, f.a0, f.e1, b"")
            if _a(f, "t") == "shared" and _a(f, "ref"):
                weg_si.add(_a(f, "si"))
        elif um != text:
            karte.aendern(teil, f.a1, f.e0, xmlbaum.maskieren(um).encode())
    # Eine geteilte Formel, deren Vorlage wegfiel, faellt mit.
    for f in formeln:
        if _a(f, "t") == "shared" and not (f.text or "") and _a(f, "si") in weg_si:
            karte.aendern(teil, f.a0, f.e1, b"")
    return neu_geschrieben


def _beruehrt(k: Any, geaendert: list[int]) -> bool:
    """Liegt eine ersetzte Stelle in diesem Element? `geaendert` ist geordnet:
    gesucht statt je Zelle alles durchgegangen (10 000 Zeilen `.ods` wurden in
    zwei Minuten nicht fertig, 23.12.2026)."""
    i = bisect_left(geaendert, k.a1)
    return i < len(geaendert) and geaendert[i] < k.e0


def _odf_zelle(k: Any, geaendert: list[int],
               wb: dict[str, str]) -> dict[str, str | None] | None:
    """Eine Zelle, deren Text ersetzt wurde, wird zu Text: Zahl, Datum und
    Formel fallen weg, sonst stuende der Wert im Attribut."""
    art = _a(k, "value-type")
    if not art or art == "string" or not _beruehrt(k, geaendert):
        return None
    neu: dict[str, str | None] = {n: None for n in _ODF_WERTE}
    neu["value-type"] = "string"
    sw = _a(k, "string-value")
    if sw:
        neu["string-value"] = _ersetzt(sw, wb) or sw
    return neu


def _ziel(teil: str, ziel: str) -> str:
    """Der Teil, auf den eine Beziehung zeigt."""
    if ziel.startswith("/"):
        return ziel.lstrip("/")
    basis = posixpath.dirname(posixpath.dirname(teil))
    return posixpath.normpath(posixpath.join(basis, ziel))


def _element(karte: kt.Karte, teil: str, roh: bytes, k: Any, lauf: _Lauf,
             geaendert: list[int]) -> None:
    n = _lokal(k.tag)
    neu: dict[str, str | None] = {}
    geprueft: set[str] = set()
    # Verweise auf entfernte Teile fallen mit.
    if n == "Relationship":
        ziel = _a(k, "Target")
        if (_a(k, "TargetMode")).lower() == "external":
            if (t := _ersetzt(ziel, lauf.wb)) is not None:
                neu["Target"] = t
        elif _ziel(teil, ziel) in lauf.weg:
            karte.aendern(teil, k.a0, k.e1, b"")
            return
    elif (n == "Override" and _a(k, "PartName").lstrip("/") in lauf.weg) or (
            n == "file-entry" and _a(k, "full-path") in lauf.weg) or (
            n == "image" and _a(k, "href").startswith("Pictures/") and _a(k, "href") in lauf.weg):
        karte.aendern(teil, k.a0, k.e1, b"")
        return
    if n == "table-cell" and lauf.familie == "odf":
        zelle = _odf_zelle(k, geaendert, lauf.wb)
        if zelle is not None:
            karte.aendern(teil, k.a0, k.a1, _starttag(roh, k, zelle))
            return
    for name in _ATTR_TEXT.get(n, ()):
        wert = _a(k, name)
        if wert and (t := _ersetzt(wert, lauf.wb)) is not None:
            neu[name] = t
    if (n == "sheet" and lauf.familie == "ooxml") or (n == "table" and lauf.familie == "odf"):
        if _a(k, "name") in lauf.blaetter:
            neu["name"] = lauf.blaetter[_a(k, "name")]
    if n == "config-item-map-entry" and _a(k, "name") in lauf.blaetter:
        neu["name"] = lauf.blaetter[_a(k, "name")]
    if n == "worksheetSource" and _a(k, "sheet") in lauf.blaetter:
        neu["sheet"] = lauf.blaetter[_a(k, "sheet")]
    if n == "hyperlink" and _a(k, "location"):
        um = formel.bezug_ersetzt(_verweise(_a(k, "location"), lauf), lauf.wb)
        geprueft.add("location")
        if um != _a(k, "location"):
            neu["location"] = um
    if n in _AUTOREN:
        for name, ersatz in _AUTOR_ATTR.items():
            wert = _a(k, name)
            if wert and wert != ersatz:
                neu[name] = ersatz
    if lauf.familie == "odf":
        # Bereiche und Formeln: Blattnamen mit; ein Wert in einer Formel
        # laesst sie wegfallen, der angezeigte Wert bleibt.
        for a in list(k.attrib):
            name = _lokal(a)
            bedingung = name == "condition" or (n == "condition" and name == "value")
            if not bedingung and not any(w in name for w in ("formula", "address", "range")):
                continue
            wert = k.attrib[a]
            um = _verweise(wert, lauf)
            if name == "formula":
                neu[name] = um if formel.ersetzt(um, lauf.wb) == um else None
            elif bedingung:
                # Grenzwerte (`>12`) bleiben, wie jede kurze Zahl in Attributen.
                ohne = formel.ersetzt(um, kt._attr_werte(lauf.wb)[0])
                neu[name] = ohne if ohne is not None else (
                    None if n == "content-validation" else "formula-is(0)")
            else:
                neu[name] = formel.bezug_ersetzt(um, lauf.wb)
            if neu[name] == wert:
                del neu[name]
                geprueft.add(name)
        if _beruehrt(k, geaendert) and _lokal(k.tag) not in _ODF_ABSATZIG:
            # Ein Feld (Datum, Variable), dessen Text ersetzt wurde: der Wert
            # stuende sonst im Attribut (`text:date-value="2026-06-22"`).
            for a in k.attrib:
                if _lokal(a) in _ODF_FELDWERT and k.tag.startswith("{" + _ODF_TEXT + "}"):
                    neu[_lokal(a)] = None
    # Jeder Wert in jedem uebrigen Attribut (Folien-, Feld-, Tabellennamen),
    # ausser in reinen Zahlen (Gegenpruefung G4).
    for voll, wert in k.attrib.items():
        name = _lokal(voll)
        if name == kt.FORMKOPIE:
            neu[name] = None
            continue
        if name in neu or name in geprueft or not wert or kt._ist_zahl(wert) \
                or n == "Relationship" \
                or kt.feste_form(n, name, wert):
            continue
        if n == "tableColumn" and name == "name" and lauf.familie == "ooxml":
            nr = [c for c in k.eltern.kinder if _lokal(c.tag) == n].index(k)
            if (teil, nr) in lauf.spalten:
                neu[name] = lauf.spalten[teil, nr]
            continue
        if lauf.familie == "ooxml" and name == "v" and n in ("n", "d"):
            continue        # Zahl und Datum in einer Pivot-Tabelle: `_nachlese`
        if name == "textlink":
            if (f := formel.ersetzt(_verweise(wert, lauf), lauf.wb)) != wert:
                neu[name] = f or ""
            continue
        stil = lauf.familie == "odf" and formel.stilname(k.tag, name)
        if stil and formel.autostil(k.tag, name, wert):
            continue
        if (t := pk.attr_neu(name, wert, lauf.wb)) is not None:
            if (n, name) in (_BEREICHSNAMEN if lauf.familie == "ooxml"
                             else _BEREICHSNAMEN_ODF) or stil:
                t = re.sub(r"[^\w.]+", "_", t).strip("_.")
                t = t if t[:1].isalpha() else "Name_" + t
            elif lauf.familie == "odf" and name == "href" and "://" in wert:
                t = kt.ziel_gueltig(t)
            if len(wert) <= _HOECHSTENS.get(name, 0):
                t = t[:_HOECHSTENS[name]]
            neu[name] = t
    if neu:
        karte.aendern(teil, k.a0, k.a1, _starttag(roh, k, neu))


def _teil_maskieren(karte: kt.Karte, teil: str, roh: bytes, wurzel: Any,
                    lauf: _Lauf) -> None:
    geaendert: list[int] = []
    familie = "vml" if teil.lower().endswith(".vml") else lauf.familie
    # Platzhalter schwarz hinterlegt: DrawingML-Laeufe (PowerPoint, Formen)
    # und Absaetze in OpenDocument. Excel-Zellen kennen keine Hervorhebung.
    laeufe: dict[int, schwarz.Lauf] = {}
    if familie == "ooxml":
        for k in wurzel.iter():
            if _lokal(k.tag) == "t" and (lf := schwarz.lauf(roh, k)) is not None \
                    and lf.art == "a":
                laeufe[k.a1] = lf
    spanbar: set[int] = set()
    odf_text = _praefix(roh, _ODF_TEXT) if familie == "odf" else None
    gespannt = False
    for folge in _gruppen(wurzel, familie, spanbar):
        gespannt |= _gruppe_ersetzen(karte, teil, folge, lauf.wb, geaendert,
                                     laeufe, spanbar, odf_text)
    geaendert.sort()
    if gespannt:
        _odf_stil(karte, teil, wurzel)
    ganz: set[int] = set()
    blatt = lauf.familie == "ooxml" and _lokal(wurzel.tag) == "worksheet"
    if blatt:
        ganz = _excel_zellen(karte, teil, roh, wurzel, lauf)
    lautschrift: set[int] = set()
    for nr, k in enumerate(wurzel.iter()):
        if nr % 2000 == 0:
            lauf.fertig(teil, k.a0 / len(roh))
        n = _lokal(k.tag)
        if id(k) in ganz or (k.eltern is not None and id(k.eltern) in ganz):
            continue
        if k.eltern is not None and id(k.eltern) in lautschrift:
            lautschrift.add(id(k))
            continue
        if n == "rPh" and lauf.familie == "ooxml":
            # Lautschrift einer Excel-Zelle (`<rPh>`): eine Lesehilfe, die den
            # Text der Zelle wiederholt und nicht mit ihm ersetzt wurde. Sie faellt weg;
            # Excel baut sie bei Bedarf neu.
            lautschrift.add(id(k))
            karte.aendern(teil, k.a0, k.e1, b"")
            continue
        if n in _AUTOR_TEXT and not k.kinder and k.text and k.text != "MASCHERA" and not _ist_feld(k):
            karte.aendern(teil, k.a1, k.e0, b"MASCHERA")
        elif n in _SPALTENFORMELN and k.text:
            um = _verweise(k.text, lauf)
            if formel.ersetzt(um, lauf.wb) != um:
                karte.aendern(teil, k.a0, k.e1, b"")
                continue
            if um != k.text:
                karte.aendern(teil, k.a1, k.e0, xmlbaum.maskieren(um).encode())
        elif (n in _FORMELN or (n == "f" and (k.eltern is None or _lokal(k.eltern.tag) != "c"))) \
                and not k.kinder and k.text:
            neue = formel.ersetzt(_verweise(k.text, lauf), lauf.wb) or formel.FEHLER
            if n == "formula1" and len(neue) > 255 >= len(k.text) and neue.startswith('"'):
                neue = neue[:254].rsplit(",", 1)[0] + '"'
            if neue != k.text:
                karte.aendern(teil, k.a1, k.e0, xmlbaum.maskieren(neue).encode())
        elif n == "config-item" and _a(k, "type") not in ("", "string"):
            # Zahlen, Schalter und die kodierten Druckereinstellungen, in denen
            # der Name des Druckers steht. Die braucht das Programm nicht.
            if _a(k, "type") == "base64Binary" and k.text:
                karte.aendern(teil, k.a1, k.e0, b"")
        elif n == "config-item" and not k.kinder and k.text:
            # Einstellungen: ein Blattname allein (ActiveTable) wird umbenannt.
            um = lauf.blaetter.get(k.text) or _verweise(k.text, lauf)
            if k.text not in lauf.blaetter:
                um = _ersetzt(um, lauf.wb) or um
            if um != k.text:
                karte.aendern(teil, k.a1, k.e0, xmlbaum.maskieren(um).encode())
        _element(karte, teil, roh, k, lauf, geaendert)


# ---------------------------------------------------------------------------
# Die Datei
# ---------------------------------------------------------------------------

def _bild(karte: kt.Karte, paket: Paket, teil: str, wb: dict[str, str]) -> None:
    art = next((a for e, a in _BILDARTEN.items() if teil.lower().endswith(e)), None)
    if art is None or not ocr.verfuegbar():
        kt._melde(karte, "t_fotos")
        return
    daten = paket.bytes(teil)
    try:
        text = ocr.bildkarte(daten, art).text
    except Abbruch:
        raise
    except Exception:  # noqa: BLE001 (ein Bild, das MuPDF nicht liest)
        kt._melde(karte, "t_fotos")
        return
    if not text.strip():
        kt._melde(karte, "t_fotos")
        return
    spannen = wert_spannen(text, wb, leerraum=True)
    if spannen:
        karte.ersetzt[teil] = pk._bild_schwaerzen(karte, daten, kt.Bild(teil, art, text),
                                                  spannen)


def _lauf(paket: Paket, endung: str, wb: dict[str, str]) -> _Lauf:
    art, familie, _, _ = _ARTEN[endung]
    lauf = _Lauf(wb, familie)
    if art == "Excel":
        lauf.mappe = xlsx._Mappe(paket)
    for teil in paket.namen:
        klein = teil.lower()
        if pk._THUMB.match(klein) or klein.endswith("/calcchain.xml") \
                or (familie == "odf" and _ODF_WEG.match(klein)):
            lauf.weg.add(teil)
    _blattnamen(paket, lauf, endung)
    if art == "Excel":
        _tabellenkoepfe(paket, lauf)
    return lauf


def _xml_teil(karte: kt.Karte, teil: str, daten: bytes, lauf: _Lauf) -> None:
    klein = teil.lower()
    try:
        wurzel = xmlbaum.lesen(daten)
    except Abbruch as e:
        raise Abbruch(f"{teil}: {e}", schluessel=e.schluessel) from None
    if klein.startswith("docprops/"):
        pk._leeren(karte, teil, wurzel, pk._EIGENSCHAFT_BLEIBT)
        pk.attribute_ersetzen(karte, teil, daten, wurzel, lauf.wb)
    elif klein == "meta.xml":
        pk._leeren(karte, teil, wurzel, _META_BLEIBT)
        pk.attribute_ersetzen(karte, teil, daten, wurzel, lauf.wb)
    elif pk._CUSTOMXML.match(klein):
        pk._leeren(karte, teil, wurzel)
        pk.attribute_ersetzen(karte, teil, daten, wurzel, lauf.wb)
    else:
        _teil_maskieren(karte, teil, daten, wurzel, lauf)


def _karte(roh: bytes, endung: str, wb: dict[str, str]) -> tuple[kt.Karte, Paket]:
    art, _, medien, einbettungen = _ARTEN[endung]
    paket = Paket(roh, "eingabe" + endung, art)
    lauf = _lauf(paket, endung, wb)
    lauf.fertig = pk.arbeit(roh, "ersetzen")
    pk.vorlesen(paket, [t for t in paket.namen if t not in lauf.weg and "/media/" in t.lower()
                        or t.lower().startswith("pictures/")], lauf.fertig)
    karte = kt.Karte()
    karte.weg |= lauf.weg
    for teil in sorted(paket.namen):
        klein = teil.lower()
        if teil in lauf.weg or klein.endswith("/"):
            continue
        if klein.endswith(".vml"):
            daten = vml_lesbar(paket.bytes(teil))
            if daten != paket.bytes(teil):
                karte.ersetzt[teil] = daten
            _xml_teil(karte, teil, daten, lauf)
            continue
        if not klein.endswith((".xml", ".rels")):
            if klein.startswith(medien):
                _bild(karte, paket, teil, wb)
                lauf.fertig(teil)
            elif einbettungen and klein.startswith(einbettungen) or klein.endswith(".bin"):
                kt._melde(karte, "t_einbettungen")
            continue
        _xml_teil(karte, teil, paket.bytes(teil), lauf)
    pk.bilder_nachlesen(karte)
    return karte, paket


def _nachlese(neu: bytes, endung: str, wb: dict[str, str]) -> None:
    """Die fertige Datei noch einmal maskieren: es darf nichts mehr zu
    ersetzen geben."""
    art, _, _, _ = _ARTEN[endung]
    paket = Paket(neu, "eingabe" + endung, art)
    lauf = _lauf(paket, endung, wb)
    lauf.fertig = pk.arbeit(neu, "kontrolle")
    for teil in paket.namen:
        klein = teil.lower()
        if not klein.endswith((".xml", ".rels", ".vml")) or klein.startswith("docprops/") \
                or klein == "meta.xml":
            continue
        probe = kt.Karte()
        daten = paket.bytes(teil)
        if "/pivotcache/" in klein:
            # Der Zwischenspeicher haelt Daten als `2026-06-22T00:00:00`. Text
            # ist dort ungueltig; der Anwender erfaehrt, was stehen blieb.
            for k in xmlbaum.lesen(daten).iter():
                m = re.match(r"(\d{4})-(\d\d)-(\d\d)", _a(k, "v")) if _lokal(k.tag) == "d" else None
                if m is None:
                    continue
                formen = {m[0], f"{m[3]}.{m[2]}.{m[1]}", f"{int(m[3])}.{int(m[2])}.{m[1]}"}
                for ph, wert in wb.items():
                    if wert.strip() in formen:
                        nachlese.befund(
                            f"In der maskierten Datei stand noch ein Wert ({teil})",
                            schluessel="buero_nachlese", platzhalter=ph.strip("[]"), teil=teil)
        _xml_teil(probe, teil, vml_lesbar(daten) if klein.endswith(".vml") else daten,
                  lauf)
        if probe.fest:
            nachlese.befund(f"In der maskierten Datei stand noch ein Wert ({teil})",
                            schluessel="buero_nachlese", teil=teil)


def maskieren(roh: bytes, endung: str, wb: dict[str, str]) -> bytes:
    """Die maskierte Datei. `wb` ist das Woerterbuch der Oberflaeche
    (Platzhalter -> Wert)."""
    if endung not in _ARTEN:
        raise Abbruch("Dieses Format laesst sich nicht als Datei maskieren",
                      schluessel="dokument_format")
    wb = fest(wb)
    karte, paket = _karte(roh, endung, wb)
    pk.svg_zum_ersatzbild(karte, paket)
    pk.bilder_ohne_angaben(karte, paket)
    neu = pk._zip_neu(roh, paket, karte, wb)
    _nachlese(neu, endung, wb)
    pk.gesamtnachlese(neu, wb, "buero_nachlese", pk._EIGENSCHAFT_BLEIBT | _META_BLEIBT)
    return neu
