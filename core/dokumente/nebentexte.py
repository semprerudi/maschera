"""Text, der in einer Buerodatei neben dem Inhalt steht (seit 3.5.0).

Teil von `core/dokumente/`. Kommentare, Fussnoten, Bildbeschreibungen,
Beschriftungen von Diagrammen, Pivot-Tabellen und Link-Adressen in Excel,
PowerPoint und OpenDocument. Die maskierte Datei ersetzt nur, was im
Woerterbuch steht. Ein Name, der nur in einem Kommentar stand, kam nie hinein
und blieb in der Datei (Gegenpruefung 26.12.2026, G1). Deshalb kommen diese
Stellen ans Ende des gelesenen Texts, je Art unter einer Ueberschrift; Word
macht es in `docx_maske.py` ebenso.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from typing import Any
from urllib.parse import unquote

from core.dokumente.gemeinsam import TEIL_NAMEN
from core.dokumente.paket import HOECHSTENS, Paket, attr, aufloesen, lokal, ooxml_text, unten, zu_gross
from core.hinweise import Hinweis, hinweis

# Art -> Ueberschrift, in dieser Reihenfolge. Feste Namen wie `## headerFooter`.
_KOEPFE = {"t_kommentare": "comments", "t_fussnoten": "footnotes", "t_geloescht": "deleted",
           "t_alttexte": "altText", "t_auswahl": "lists", "t_formeln": "formulas", "t_diagramme": "charts", "t_pivot": "pivot", "t_links": "links"}
_ZAHL = re.compile(r"[-+]?[\d.,]+(?:[eE][-+]?\d+)?%?")
_KOMMENTAR = {"comment", "threadedComment", "cm", "reply"}
# Eine Zeichenkette in einer Formel, und was darin eine Angabe sein kann: ein
# gross geschriebenes Wort oder eine Mailadresse, kein Format wie "TT.MM.JJJJ".
_KETTE = re.compile(r'"((?:[^"]|"")*)"')
_ANGABE = re.compile(r"@|[A-ZÀ-Ý][^\W\d_]{2}")
_FORMAT = re.compile(r"[TMJADYHSGN#0?.,:;/\\ -]+", re.I)
# Beschriftungen einer Pivot-Tabelle: Feld, Wertfeld und umbenannter Eintrag.
_PIVOT = {"cacheField": ("name", "caption"), "pivotField": ("name",), "dataField": ("name",), "item": ("n",),
          "s": ("v",), "slicer": ("caption",), "data-pilot-field": ("source-field-name", "display-name"),
          "data-pilot-member": ("name", "display-name"), "data-pilot-group": ("name",),
          "data-pilot-group-member": ("name",)}
_FELDTRENNER = re.compile(r"\t|\n|: ")


class Gesehen(set[str]):
    """Die Arten, die ein Leser nicht las (die Menge selbst), und der Text der
    Nebenstellen, den er unterwegs fand (`dazu`)."""

    def __init__(self) -> None:
        super().__init__()
        self.neben: dict[str, dict[str, None]] = {}
        self._zeichen = 0

    def dazu(self, art: str, text: str | None, anzeige: str = "") -> None:
        for zeile in (text or "").split("\n"):
            zeile = " ".join(zeile.split())
            stellen = self.neben.setdefault(art, {})
            if zeile and zeile not in stellen:
                stellen[zeile] = None
                self._zeichen += len(zeile) + 1
                if self._zeichen > HOECHSTENS:
                    raise zu_gross(anzeige)

    def formel(self, text: str | None, anzeige: str = "") -> None:
        """Namen in `=WENN(A1="Zumsteg";1;0)`: gezeigt wird nur das Ergebnis."""
        if text and '"' in text:
            for kette in _KETTE.findall(text):
                if _ANGABE.search(kette) and not _FORMAT.fullmatch(kette):
                    self.dazu("t_formeln", kette.replace('""', '"'), anzeige)

    def pivot(self, k: Any, art: str, anzeige: str = "") -> None:
        for name in _PIVOT.get(art, ()):
            wert = attr(k, name)
            if wert and not _ZAHL.fullmatch(wert.strip()):
                self.dazu("t_pivot", wert, anzeige)

    def link(self, ziel: str | None, anzeige: str = "") -> None:
        """Eine Adresse, wie sie ein Mensch liest: `mailto:` und `%20` weg."""
        ziel = unquote(ziel or "").strip()
        if ziel and not ziel.startswith("#"):
            self.dazu("t_links", re.sub(r"^(?:mailto|tel):", "", ziel, flags=re.I), anzeige)

    def anhang(self, zeilen: list[str]) -> list[str]:
        """Die Nebenstellen, die nicht schon als Zeile oder Zelle im Text stehen."""
        if not any(self.neben.values()):
            return []
        schon = {s.strip() for z in zeilen for s in (z, *_FELDTRENNER.split(z))}
        aus: list[str] = []
        self.gelesen: list[str] = []
        for art, kopf in _KOEPFE.items():
            neu = [z for z in self.neben.get(art, ()) if z not in schon]
            if neu:
                aus += ["", f"## {kopf}", *neu]
                self.gelesen.append(art)
        return aus

    gelesen: list[str] = []

    def hinweis(self) -> list[Hinweis]:
        if not self.gelesen:
            return []
        return [hinweis("nebentext_gelesen",
                        "Auch gelesen, am Ende des Texts: " + ", ".join(TEIL_NAMEN[a] for a in self.gelesen),
                        teile=self.gelesen)]


def _flach(e: Any) -> str:
    """Der Text eines Kommentars: Laeufe zusammen, Absaetze getrennt, ohne
    Lautschrift und ohne die Antworten darin (sie kommen fuer sich)."""
    stueck: list[str] = []
    for k, _t in unten(e, {"rPh", *_KOMMENTAR}):
        n = lokal(k.tag)
        if n in ("p", "br"):
            stueck.append("\n")
        elif n in ("t", "text") and k.text:
            stueck.append(k.text)
    return "".join(stueck)


def _diagramm(w: Any) -> Iterator[str]:
    """Titel und Beschriftungen, ohne die Zahlenreihen."""
    for k, _t in unten(w, {"numCache", "numLit", "txBody", "rich", "f"}):
        n = lokal(k.tag)
        if n in ("txBody", "rich", "t") and len(k):
            yield ooxml_text(k)
        elif n in ("v", "pt", "t") and k.text and not _ZAHL.fullmatch(k.text.strip()):
            yield k.text


def ooxml(p: Paket, vorne: str, gesehen: Gesehen) -> None:
    """Alle Nebenstellen unter `xl/` oder `ppt/`. Was ein Teil ist, sagt die
    Beziehung; dazu die ueblichen Ordner, falls keine darauf zeigt."""
    if vorne == "xl/" and p.hat("xl/workbook.xml"):
        for k, _t in unten(p.xml("xl/workbook.xml")):
            if lokal(k.tag) == "definedName":
                gesehen.formel(k.text, p.anzeige)
    teile: dict[str, str] = {}
    for name in p.namen_unter(vorne):
        ort = name[len(vorne):]
        if ort.startswith(("comments", "threadedcomments/")) and name.endswith(".xml"):
            teile[name] = "comments"
        elif re.match(r"(?:charts/chart|charts/chartex)[^/]*\.xml$", ort):
            teile[name] = "chart"
        elif re.match(r"diagrams/data[^/]*\.xml$", ort):
            teile[name] = "diagramData"
        elif ort.startswith("externallinks/") and name.endswith(".xml"):
            teile[name] = "externalLink"
        elif ort.startswith(("pivotcache/", "pivottables/", "slicers/")) and name.endswith(".xml"):
            teile[name] = "pivot"
    for rels in [n for n in p.namen_unter(vorne) if n.endswith(".rels")]:
        ordner = rels.rpartition("_rels/")[0].rstrip("/")
        for r, _t in unten(p.xml(rels)):
            if lokal(r.tag) != "Relationship":
                continue
            typ, ziel = (attr(r, "Type") or "").rsplit("/", 1)[-1], attr(r, "Target") or ""
            if (attr(r, "TargetMode") or "").lower() == "external":
                gesehen.link(ziel, p.anzeige)
            elif typ in ("comments", "threadedComment", "chart", "chartEx", "diagramData"):
                teile.setdefault(aufloesen(ordner, ziel).lower(), typ)
    for teil, typ in teile.items():
        if not p.hat(teil):
            continue
        w = p.xml(teil)
        if typ in ("comments", "threadedComment"):
            for k, _t in unten(w):
                if lokal(k.tag) in _KOMMENTAR:
                    gesehen.dazu("t_kommentare", _flach(k), p.anzeige)
        elif typ == "externalLink":
            # Blattnamen und die zuletzt geholten Werte der fremden Mappe.
            for k, _t in unten(w):
                wert = attr(k, "val") if lokal(k.tag) == "sheetName" else k.text if lokal(k.tag) == "v" else ""
                if wert and not _ZAHL.fullmatch(wert.strip()):
                    gesehen.dazu("t_links", wert, p.anzeige)
        elif typ == "pivot":
            for k, _t in unten(w):
                gesehen.pivot(k, lokal(k.tag), p.anzeige)
        else:
            for text in ([ooxml_text(w)] if typ == "diagramData" else _diagramm(w)):
                gesehen.dazu("t_diagramme", text, p.anzeige)


def odf_teil(k: Any, art: str, gesehen: Gesehen, anzeige: str = "") -> None:
    """Dasselbe in OpenDocument: Auswahllisten samt Hilfe, Pivot-Tabellen,
    Text in Formeln und Bedingungen."""
    gesehen.pivot(k, art, anzeige)
    if art == "content-validation":
        for kette in _KETTE.findall(attr(k, "condition") or ""):
            gesehen.dazu("t_auswahl", kette.replace('""', '"'), anzeige)
    elif art in ("help-message", "error-message"):
        gesehen.dazu("t_auswahl", attr(k, "title"), anzeige)
        for p, _t in unten(k):
            if lokal(p.tag) == "p":
                gesehen.dazu("t_auswahl", "".join(p.itertext()), anzeige)
    else:
        gesehen.formel(attr(k, "formula"), anzeige)
        if art in ("map", "condition"):
            gesehen.formel(attr(k, "condition") or attr(k, "value"), anzeige)


def blattrand(k: Any, gesehen: Gesehen, anzeige: str = "") -> None:
    """Auswahllisten (`"Ja,Nein"` in einer Gueltigkeitsregel), bedingte
    Formate und die Texte an den Links eines Excel-Blatts."""
    for e, _t in unten(k):
        n = lokal(e.tag)
        if n in ("formula1", "f") and (e.text or "").startswith('"'):
            gesehen.dazu("t_auswahl", (e.text or "").strip('"').replace(",", "\n"), anzeige)
        elif n in ("formula", "formula1", "formula2", "f"):
            gesehen.formel(e.text, anzeige)
        elif n == "cfRule":
            gesehen.dazu("t_formeln", attr(e, "text"), anzeige)
        elif n == "dataValidation":
            for name in ("promptTitle", "prompt", "errorTitle", "error"):
                gesehen.dazu("t_auswahl", attr(e, name), anzeige)
        elif n == "hyperlink":
            for name in ("display", "tooltip"):
                gesehen.dazu("t_links", attr(e, name), anzeige)


def alttext(k: Any, gesehen: Gesehen, anzeige: str = "") -> None:
    """Titel und Beschreibung einer Form oder eines Bilds (`cNvPr`)."""
    for name in ("title", "descr"):
        gesehen.dazu("t_alttexte", attr(k, name), anzeige)
