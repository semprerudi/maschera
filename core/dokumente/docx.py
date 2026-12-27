"""Word (.docx): ein ZIP mit XML, gelesen mit der Standardbibliothek.

Teil von `core/dokumente/` (seit 2.8.0 aufgeteilt, Gemini Ge1).
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import Any

import re


from pathlib import Path

from core.hinweise import Abbruch, Hinweis, hinweis
from core.dokumente.gemeinsam import GELEERT, TEIL_NAMEN
from core.dokumente.paket import Paket


# ---------------------------------------------------------------------------
# DOCX
# ---------------------------------------------------------------------------
#
# ⚠️ Keine Bibliothek fuer Word. Ein `.docx` ist ein ZIP mit XML darin;
# `zipfile` und `xml.etree` liegen in der Standardbibliothek. `python-docx`
# braechte nichts, was hier fehlt, und bei einem Datenschutzwerkzeug ist jede
# Bibliothek eine weitere Stelle, die den Text sieht.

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


def _docx_suche(e: Any, ziele: set[str], w: str = W) -> Iterator[Any]:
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
# Hinter verschobenem Text und einer Lautschrift: was folgt, ist ein neues Wort.
_WORT_ENDE = object()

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


def _docx_absatz(p: Any, w: str = W, gesehen: set[str] | None = None,
                 spur: list[Any] | None = None) -> str:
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
    grenze = -1
    stapel = [(p, 0)]
    while stapel:
        k, tiefe = stapel.pop()
        if k is _ABSATZ_ENDE:
            # Nach einem inneren Absatz (Textfeld) eine neue Zeile, sonst
            # klebte der Text danach am letzten Wort des Textfelds.
            stueck.append("\n")
            continue
        if k is _WORT_ENDE:
            grenze = len(stueck)
            continue
        if tiefe > DOCX_TIEFE:
            raise _docx_zu_tief()
        tag = k.tag
        if tag in (w + "moveFrom", w + "rt"):
            stapel.append((_WORT_ENDE, tiefe))
        if tag == MC + "Fallback":
            continue
        if (tag == w + "p" or tag in _ABSATZ_ANDERS) and k is not p:
            stueck.append("\n")
            stapel.append((_ABSATZ_ENDE, tiefe))
        if tag == w + "tbl" and k is not p:
            # Eine Tabelle in einem Textfeld: zeilenweise mit Tabulator wie im
            # Koerper, damit Etikett und Wert auf einer Zeile bleiben.
            zeilen: list[str] = []
            _docx_tabelle(k, w, zeilen, gesehen if gesehen is not None else set(), tiefe,
                          spur)
            stueck.append("\n" + "\n".join(zeilen) + "\n")
            continue
        if tag == w + "t" or tag in TEXT_ANDERS:
            if k.text:
                # Word zeigt verschobenen Text an beiden Orten, die Lautschrift
                # ueber dem Wort. «ZumstegZumsteg» hat keine Wortgrenze.
                if 0 < grenze == len(stueck) and (stueck[-1][-1:] + k.text[:1]).isalnum():
                    stueck.append(" ")
                stueck.append(k.text)
                if spur is not None:
                    spur.append(k)
        elif tag in (w + "br", w + "cr") or tag in _UMBRUCH_ANDERS:
            stueck.append("\n")
        elif tag in (w + "tab", w + "ptab"):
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


def _docx_tabelle(tbl: Any, w: str, zeilen: list[str], gesehen: set[str],
                  tiefe: int = 0, spur: list[Any] | None = None) -> None:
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
                    teile.append(_docx_absatz(b, w, gesehen, spur))
                else:
                    innen.append(b)
            zellen.append(" ".join(teile).strip())
        zeilen.append("\t".join(zellen))
        for t in innen:
            _docx_tabelle(t, w, zeilen, gesehen, tiefe + 1, spur)


def _docx_paket(pfad: Path | bytes, anzeige: str) -> Paket:
    """Das Paket mit den gemeinsamen Grenzen (`paket.py`, seit 3.0.0, S14).

    Bis 2.10 las Word mit eigenem ZIP-Code; die Grenzen waren dieselben, aber
    zweimal gepflegt. Die Fehlerschluessel bleiben die von Word: die
    Oberflaeche und die Dokumentation nennen sie, und ein Word-Anwender soll
    keinen Satz ueber «Bueroformate» lesen. Strenger als vorher: doppelte
    Teilnamen brechen jetzt bei JEDEM Teil ab, nicht nur bei
    `word/document.xml`, und eine Grenze gilt ueber alle Teile zusammen."""
    roh = pfad if isinstance(pfad, bytes) else Path(pfad).read_bytes()
    try:
        return Paket(roh, anzeige, "Word")
    except Abbruch as e:
        if e.schluessel == "buero_kaputt":
            raise _docx_kaputt(anzeige) from None
        raise


def _docx_kaputt(anzeige: str) -> Abbruch:
    return Abbruch(
        f"Keine lesbare .docx-Datei: {anzeige}\n"
        "  Aeltere .doc sind ein anderes, binaeres Format.",
        schluessel="docx_kaputt")


def _docx_haupt(pfad: Path | bytes, anzeige: str) -> tuple[bytes, Paket]:
    """`word/document.xml` mit harten Grenzen lesen, dazu das Paket.
    Herausgeloest aus `docx_zu_text` (seit 2.10.0, O8-G1)."""
    p = _docx_paket(pfad, anzeige)
    # Ohne Ruecksicht auf die Schreibweise: ein einziges `word/Document.xml`
    # ist gueltig (Gegenpruefung 28.11.2026); doppelt faengt das Paket ab.
    if not p.hat("word/document.xml"):
        raise Abbruch(
            f"ZIP ohne word/document.xml: {anzeige}\n"
            "  Vermutlich .odt, .pptx oder .xlsx mit falscher Endung.",
            schluessel="docx_ohne_dokument")
    # Erst die angekuendigte Groesse, dann stueckweise mit harter Grenze
    # (`Paket.bytes`): DEFLATE schafft rund 1 : 1000, und `file_size` steht
    # im ZIP selbst (Gegenpruefung 27.11.2026, 100 Byte angekuendigt, 80 MB
    # geliefert).
    try:
        roh = p.bytes("word/document.xml")
    except Abbruch as e:
        if e.schluessel == "buero_zu_gross":
            raise Abbruch(
                f"word/document.xml ist groesser als "
                f"{DOCX_HOECHSTENS // 1_000_000} MB: {anzeige}\n"
                f"  Das ZIP kuendigt mehr an, als gelesen wird.",
                schluessel="docx_zu_gross", mb=f">{DOCX_HOECHSTENS // 1_000_000}",
                hoechstens=DOCX_HOECHSTENS // 1_000_000) from None
        if e.schluessel == "buero_kaputt":
            raise _docx_kaputt(anzeige) from None
        raise
    return roh, p


# Text in einem Teil: ein `w:t` mit Inhalt. Die Trennlinien der Fussnoten
# (`w:separator`) tragen keinen.
# Jedes Praefix, nicht nur `w:` (seit 3.1.0, Gegenlese R7): ein Programm,
# das den Namensraum anders nennt, verschwieg sonst Fuss- und Endnoten.
_W_TEXT = re.compile(rb"<(?:\w+:)?t(?:\s[^>]*)?>[^<]*[^<\s]", re.I)
_KERN_ANGABE = re.compile(
    rb"<(?:\w+:)?(?:creator|lastmodifiedby|title|subject|description|keywords"
    rb"|category|contentstatus|identifier)(?:\s[^>]*)?>[^<]*[^<\s]", re.I)
_APP_ANGABE = re.compile(rb"<(?:\w+:)?(?:company|manager)(?:\s[^>]*)?>[^<]*[^<\s]", re.I)
_EIGENE_ANGABE = re.compile(rb"<vt:\w+>[^<]*[^<\s]", re.I)


def _teile_mit(p: Paket, vorne: str, muster: re.Pattern[bytes]) -> bool:
    """Steht in einem Teil unter `vorne` etwas, das `muster` trifft? Ein Teil,
    der sich nicht lesen laesst, zaehlt als «ja»: lieber einmal zu viel
    gemeldet als still uebergangen."""
    for name in p.namen_unter(vorne):
        try:
            roh = p.bytes(name)[:1 << 20]
        except (Exception, SystemExit):  # noqa: BLE001
            return True
        if roh[:2] in (b"\xff\xfe", b"\xfe\xff"):
            roh = roh.decode("utf-16", "replace").encode("utf-8")
        if muster.search(roh):
            return True
    return False


def _docx_nicht_gelesen(p: Paket, gesehen: set[str]) -> list[str]:
    """Die Schluessel der Teile, die `docx_zu_text` NICHT liest (Kopf- und
    Fusszeilen, Kommentare, Metadaten, Einbettungen, Links). Herausgeloest aus
    `docx_zu_text` (seit 2.10.0, O8-G1)."""
    da = p.da
    aussen = []
    if da("word/header", "word/hdr"):
        aussen.append("t_kopfzeilen")
    if da("word/footer", "word/ftr"):
        aussen.append("t_fusszeilen")
    if da("word/comments", "word/people.xml"):
        aussen.append("t_kommentare")
    # Fussnoten, Endnoten und Dokumenteigenschaften nur, wenn darin etwas
    # steht. Word legt `footnotes.xml` und `endnotes.xml`
    # in jedem Dokument an, nur mit den Trennlinien, und `core.xml` immer.
    # Gepruefte Teile werden unten von der Suche ueber die Beziehungen
    # ausgenommen, sonst meldete die sie wieder.
    nach_inhalt: set[str] = set()
    if da("word/footnotes"):
        nach_inhalt.add("t_fussnoten")
        if _teile_mit(p, "word/footnotes", _W_TEXT):
            aussen.append("t_fussnoten")
    if da("word/endnotes"):
        nach_inhalt.add("t_endnoten")
        if _teile_mit(p, "word/endnotes", _W_TEXT):
            aussen.append("t_endnoten")
    if da("docprops/core.xml", "docprops/custom.xml", "docprops/app.xml"):
        if (_teile_mit(p, "docprops/core.xml", _KERN_ANGABE)
                or _teile_mit(p, "docprops/app.xml", _APP_ANGABE)
                or _teile_mit(p, "docprops/custom.xml", _EIGENE_ANGABE)):
            aussen.append("t_metadaten")
    if da("word/embeddings/", "word/afchunk") or p.fremde():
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
        if not p.hat(teil):
            return ""
        try:
            roh = p.bytes(teil)[:1 << 20]
        except (Exception, SystemExit):  # noqa: BLE001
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
        if f'relationships{art}"' in rels and schluessel not in aussen \
                and schluessel not in nach_inhalt:
            aussen.append(schluessel)
    if re.search(r'targetmode\s*=\s*["\']external|mailto:|tel:', rels) \
            and "t_feldbefehle" not in aussen:
        aussen.append("t_feldbefehle")
    aussen += [k for k in sorted(gesehen) if k not in aussen]
    return aussen


def docx_teiltext(koerper: Any, w: str, gesehen: set[str],
                  spur: list[Any] | None = None) -> tuple[str, int]:
    """Absaetze und Tabellen unter `koerper` zu Text, dazu die Zahl der
    Tabellen. Eine Stelle fuer das Einlesen und das direkte Maskieren (seit
    3.0.0): beide muessen Zeichen fuer Zeichen denselben Text sehen. In `spur`
    kommen die Textelemente in der Reihenfolge, in der sie in den Text eingehen:
    daran erkennt `docx_maske.py`, welches Zeichen woher stammt."""
    zeilen: list[str] = []
    tabellen = 0
    for kind in _docx_suche(koerper, {w + "p", w + "tbl"}, w):
        if kind.tag == w + "p":
            zeilen.append(_docx_absatz(kind, w, gesehen, spur))
        else:
            # Zeilenweise, Zellen mit Tabulator getrennt, NICHT je Zelle eine
            # Zeile: sonst stuende in einem Formular das Etikett eine Zeile ueber
            # dem Wert, und `anchor_same_line` verloere ihn.
            tabellen += 1
            _docx_tabelle(kind, w, zeilen, gesehen, spur=spur)
    return "\n".join(zeilen), tabellen


def docx_zu_text(pfad: Path | bytes, name: str = "eingabe.docx"
                 ) -> tuple[str, list[Hinweis]]:
    """Word zu Text. `pfad` darf der Inhalt selbst sein (seit 2.9.0, O8-G5);
    `name` steht dann in den Meldungen."""
    import xml.etree.ElementTree as ET

    hinweise: list[Hinweis] = []
    anzeige = name if isinstance(pfad, bytes) else pfad.name
    roh, paket = _docx_haupt(pfad, anzeige)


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
    # ⚠️ `defusedxml` waere der uebliche Weg; zwei Zeilen genuegen, und keine
    # weitere Bibliothek sieht den Text (Kopf dieses Abschnitts).
    if _DTD.search(roh.replace(b"\0", b"")):
        raise Abbruch(
            f"word/document.xml erklaert eine DTD: {anzeige}\n"
            "  OOXML kennt keine; ein solcher Teil wird nicht gelesen.",
            schluessel="docx_dtd")

    # Kaputtes XML ist ein Abbruch mit Meldung, kein Absturz. Dazu gehoert
    # auch die eigene Grenze von Expat gegen aufgeblaehte Entities, falls
    # doch einmal eine DTD an der Suche oben vorbeikommt. `ValueError` und
    # `LookupError` kommen, wenn der Teil eine Kodierung ankuendigt, die der
    # Parser nicht kann (etwa `utf-16-be` ohne BOM) oder die es nicht gibt.
    try:
        wurzel = ET.fromstring(roh)  # noqa: S314 (DTD und Entities oben abgewiesen)
    except (ET.ParseError, ValueError, LookupError):
        raise Abbruch(
            f"word/document.xml ist kein lesbares XML: {anzeige}",
            schluessel="docx_xml")
    w = W_STRICT if wurzel.tag.startswith(W_STRICT) else W
    koerper = wurzel.find(w + "body")
    if koerper is None:
        return "", [hinweis(
            "docx_leer",
            "kein Text im Dokument. Ein leerer Befund heisst hier NICHT, dass "
            "keine Personendaten drin sind.")]

    gesehen: set[str] = set()
    text, tabellen = docx_teiltext(koerper, w, gesehen)
    if len(text) > DOCX_HOECHSTENS:
        raise Abbruch(f"Text des Dokuments groesser als "
                      f"{DOCX_HOECHSTENS // 1_000_000} MB: {anzeige}",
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
    aussen = [k for k in _docx_nicht_gelesen(paket, gesehen) if k not in GELEERT]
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

