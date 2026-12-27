"""Word direkt maskieren: die Platzhalter in die Datei, Formatierung bleibt
(seit 3.0.0, P30-2).

Teil von `core/dokumente/`. Zwei Schritte, beide im Leseprozess (`leser.py`),
weil beide unbekanntes XML lesen; dazwischen laeuft die Kette im Dienst:

1. `lesetext(roh)`: der Text, den die Kette sieht. Vorne steht der Text des
   Dokumentkoerpers, Zeichen fuer Zeichen wie beim Einlesen (`docx_teiltext`,
   dieselbe Funktion); dahinter, je durch eine Leerzeile getrennt, alles, was
   sonst noch Text traegt: Kopf- und Fusszeilen, Fuss- und Endnoten,
   Kommentare, die Ersatzfassung von Textfeldern (`mc:Fallback`), geloeschter
   Text der Aenderungsverfolgung, Feldbefehle, Alternativtexte, SmartArt,
   Diagrammbeschriftungen und Link-Adressen. So bekommt derselbe Name im
   Briefkopf und im Text denselben Platzhalter, und das Woerterbuch ist eines.

2. `schreiben(roh, spannen)`: dieselbe Karte noch einmal gebaut (sie haengt
   nur an den Bytes), dann wird in den Originalbytes nur der Inhalt der
   betroffenen Textelemente ersetzt. Der Platzhalter steht im ersten Lauf, den
   der Wert beruehrt, und traegt dessen Formatierung; die uebrigen Zeichen des
   Werts fallen weg. Alles andere bleibt Byte fuer Byte.

Ohne Erkennung, aber immer entfernt oder geleert: Autor, Firma und die
anderen Dokumenteigenschaften, Autoren und Kuerzel der Kommentare und der
Aenderungsverfolgung, Dokumentvariablen, Datenbindungen samt ihren Daten
(`customXml`, sonst schriebe Word beim Oeffnen den Klartext zurueck in das
gebundene Feld), das Vorschaubild der ersten Seite und der Ordner der
Dokumentvorlage.

Bilder (seit 3.0.0): PNG und JPEG liest die Texterkennung (`ocr.py`). Ihr
Text kommt als eigener Abschnitt ans Ende des Lesetexts, sodass ein Name auf
einem eingefuegten Ausweis oder Briefkopf denselben Platzhalter bekommt wie
im Text. Beim Schreiben wird jeder Wert im Bild selbst geschwaerzt, mit
demselben Werkzeug wie beim PDF (schwarzer Balken, der Platzhalter weiss
darauf, Bildpunkte darunter ersetzt), und das Bild wird in seinem Format neu
geschrieben, ohne seine Angaben (EXIF). Danach liest die Texterkennung das
neue Bild nach; steht ein Wert noch darin, meldet es `nachlese.befund`. Ein Bild
ohne Wert bleibt Byte fuer Byte.

Was nicht maskiert werden kann, wird gemeldet, nicht verschwiegen: Bilder
ohne erkannten Text (Fotos, Unterschriften) und in anderen Formaten,
eingebettete Dateien (auch die Tabellen hinter Diagrammen), Makros.
"""

from __future__ import annotations

import re
from typing import Any

from core.dokumente import docx as dx
from core.dokumente import schwarz, xmlbaum
from core.dokumente.karte import Karte, Stelle, XML_SPACE, _WORDMARKE, _attr_wert, _melde
from core.dokumente.paketmaske import (_ATTR_TEXT, _CUSTOMXML, _EIGENSCHAFT_BLEIBT, _OHNE_TEXT,
    _PERSONENATTR, _THUMB, _attribute_ueberall, _bild_lesen, _bild_schwaerzen, _leeren,
    _zip_neu, arbeit, bilder_nachlesen, bilder_ohne_angaben, gesamtnachlese, svg_zum_ersatzbild,
    vorlesen)
from core.dokumente.paket import Paket
from core.dokumente.paket import lokal as _lokal
from core.hinweise import Abbruch, Hinweis, hinweis
from core.wortsuche import fest
from core.textform import (absaetze_straffen, ohne_unsichtbare, straffen_mit_karte,
                           wert_spannen)

W = dx.W
W_STRICT = dx.W_STRICT
MC_FALLBACK = dx.MC + "Fallback"

# Die Wurzeln der Teile, die WordprocessingML-Absaetze tragen.
_WORDTEILE = {"document", "hdr", "ftr", "footnotes", "endnotes", "comments",
              "glossaryDocument"}

# Text in anderen Teilen (SmartArt, Formen, Formeln, Diagramme): nach lokalem
# Namen und Namensraum. `c:v` sind die zwischengespeicherten Werte eines
# Diagramms, dort stehen Beschriftungen wie Namen.
_TEXT_ANDERS = set(dx.TEXT_ANDERS) | {
    "{http://schemas.openxmlformats.org/drawingml/2006/chart}v",
    "{http://purl.oclc.org/ooxml/drawingml/chart}v"}

# Im Word-Teil: verborgener Text, der nicht in den gelesenen Text eingeht.
_VERBORGEN = ("delText", "instrText")
_TRENNER = set("\n\t -")


def _w(wurzel: Any) -> str:
    return W_STRICT if wurzel.tag.startswith(W_STRICT) else W


def _preserve_bei(roh: bytes, k: Any, w: str) -> int:
    """Nur Textelemente von WordprocessingML verwerfen Leerzeichen am Rand
    ohne `xml:space`; DrawingML behaelt sie."""
    if not k.tag.startswith(w) or k.get(XML_SPACE) == "preserve":
        return -1
    m = re.match(rb"<[^\s/>]+", roh[k.a0:k.a1])
    return k.a0 + (m.end() if m else 0)


def _ausrichten(text: str, knoten: list[Any], teil: str, roh: bytes,
                w: str) -> list[Stelle]:
    """Die Textelemente in der Reihenfolge, in der der Leser sie verwendet
    hat, im Text wiederfinden. Zwischen zwei Elementen stehen nur Trenner, die
    der Leser selbst setzt (Umbruch, Tabulator, Leerzeichen, Bindestrich).
    Findet sich ein Element nicht so, stimmt die Karte nicht: Abbruch statt
    einer Datei, in der ein Wert an der falschen Stelle ersetzt wuerde."""
    stellen, pos = [], 0
    for k in knoten:
        t = k.text or ""
        vorn = hinten = ""
        i = _finden(text, t, pos)
        if i < 0:
            # Der Leser streift den Rand einer Tabellenzelle ab. Der Rest des Elements muss dann genau dort
            # stehen; der abgestreifte Leerraum bleibt in der Datei.
            kern = t.strip()
            vorn = t[:len(t) - len(t.lstrip())]
            hinten = t[len(t.rstrip()):]
            i = _finden(text, kern, pos) if kern else pos
            t = kern
        if i < 0:
            raise Abbruch("Word-Datei: Text und Datei passen nicht zusammen",
                          schluessel="docx_karte")
        stellen.append(Stelle(teil, k.a1, k.e0, t, i,
                              preserve_bei=_preserve_bei(roh, k, w),
                              lauf=schwarz.lauf(roh, k), vorn=vorn, hinten=hinten))
        pos = i + len(t)
    return stellen


def _finden(text: str, t: str, pos: int) -> int:
    """Wo `t` nach `pos` steht, wenn dazwischen nur Trenner des Lesers liegen;
    sonst -1."""
    i = text.find(t, pos)
    if i < 0 or any(c not in _TRENNER for c in text[pos:i]):
        return -1
    return i


def _gefuehrt(wurzel: Any, w: str, roh: bytes, teil: str
              ) -> tuple[str, list[Stelle]]:
    """Text eines Teils mit dem Leser von `docx.py`, dazu die Stellen."""
    spur: list[Any] = []
    text, _ = dx.docx_teiltext(wurzel, w, set(), spur)
    return text, _ausrichten(text, spur, teil, roh, w)


def _zeilen(teile: list[list[Any]], teil: str, roh: bytes, w: str,
            attr: str | None = None) -> tuple[str, list[Stelle]]:
    """Je Gruppe eine Zeile aus den Texten der Knoten (oder eines Attributs)."""
    zeilen: list[str] = []
    stellen: list[Stelle] = []
    pos = 0
    for gruppe in teile:
        zeile = ""
        for k in gruppe:
            if attr is None:
                t = k.text or ""
                st = Stelle(teil, k.a1, k.e0, t, pos + len(zeile),
                            preserve_bei=_preserve_bei(roh, k, w))
            else:
                lage = xmlbaum.attr_lage(roh, k, attr)
                if lage is None:
                    continue
                t = _attr_wert(k, attr)
                st = Stelle(teil, lage[0], lage[1], t, pos + len(zeile),
                            attr=True)
            if t:
                stellen.append(st)
                zeile += t
        if zeile.strip():
            zeilen.append(zeile)
            pos += len(zeile) + 1
        else:
            stellen = [s for s in stellen if s.pos < pos]
    return "\n".join(zeilen), stellen
_FELD_TECHNISCH = re.compile(
    _WORDMARKE + r'|\\[@#*]\s*(?:"[^"]*"|\w+)|\\\S'
    r"|\b(?:TOC|PAGEREF|REF|NOTEREF|HYPERLINK|PAGE|NUMPAGES|SECTIONPAGES|SECTION|SEQ"
    r"|DATE|TIME|CREATEDATE|SAVEDATE|PRINTDATE|FORMTEXT|FORMCHECKBOX|FORMDROPDOWN"
    r"|MERGEFORMAT)\b"
    r'|["\d\s;,.-]')


def _feld_technisch(text: str) -> bool:
    """Ein Feldbefehl ohne freien Text (`PAGEREF _Toc233380547 \\h`). Er geht
    nicht in den Lesetext: das Modell hielt die Zahl der Sprungmarke fuer ein
    Datum, und das Inhaltsverzeichnis stand als 16 Daten im Vokabular (Meldung
    vom 22.12.2026)."""
    return not _FELD_TECHNISCH.sub("", text).strip()


def _wordteil(karte: Karte, teil: str, roh: bytes, wurzel: Any,
              koerper: bool) -> None:
    w = _w(wurzel)
    gedeckt: set[int] = set()

    def nimm(text: str, stellen: list[Stelle]) -> None:
        for s in stellen:
            gedeckt.add(s.a if not s.attr else -s.a)
        karte.abschnitt(text, stellen)

    if koerper:
        body = wurzel.find(w + "body")
        if body is not None:
            text, stellen = _gefuehrt(body, w, roh, teil)
            nimm(text, stellen)
            karte.koerper = len(karte.text)
    else:
        nimm(*_gefuehrt(wurzel, w, roh, teil))
    # Die Ersatzfassung von Textfeldern liest der Leser nicht (sonst stuende
    # der Text doppelt da). Sie traegt denselben Text und wird ebenso ersetzt.
    for fb in (k for k in wurzel.iter() if k.tag == MC_FALLBACK):
        nimm(*_gefuehrt(fb, w, roh, teil))
    # Geloeschter Text und Feldbefehle: je Absatz eine Zeile.
    absaetze = [k for k in wurzel.iter() if k.tag == w + "p"]
    for name in _VERBORGEN:
        gruppen = []
        for p in absaetze:
            gruppe = []
            stapel = list(reversed(p.kinder))
            while stapel:
                k = stapel.pop()
                if k.tag == w + "p":
                    continue
                if k.tag == w + name:
                    if name == "instrText" and _feld_technisch(k.text or ""):
                        gedeckt.add(k.a1)
                    else:
                        gruppe.append(k)
                stapel.extend(reversed(k.kinder))
            gruppen.append(gruppe)
        nimm(*_zeilen(gruppen, teil, roh, w))
    for k in wurzel.iter():
        namen = _ATTR_TEXT.get(_lokal(k.tag))
        for n in namen or ():
            if _attr_wert(k, n).strip() and not (
                    n == "instr" and _feld_technisch(_attr_wert(k, n))):
                nimm(*_zeilen([[k]], teil, roh, w, attr=n))
    _rest(karte, teil, roh, wurzel, w, gedeckt)


def _rest(karte: Karte, teil: str, roh: bytes, wurzel: Any, w: str,
          gedeckt: set[int]) -> None:
    """Jedes Textelement, das noch keine Stelle hat, als eigene Zeile. Die
    Sicherung dafuer, dass ein Ort, an den oben niemand gedacht hat, nicht
    unmaskiert in der Datei bleibt."""
    ziele = {w + "t", w + "delText", w + "instrText"} | _TEXT_ANDERS
    uebrig = [[k] for k in wurzel.iter()
              if k.tag in ziele and k.a1 not in gedeckt and (k.text or "").strip()]
    if uebrig:
        karte.abschnitt(*_zeilen(uebrig, teil, roh, w))


def _anderer_teil(karte: Karte, teil: str, roh: bytes, wurzel: Any) -> None:
    """SmartArt, Formen, Diagramme: je Absatz (`a:p`) eine Zeile, dann der
    Rest."""
    gruppen = []
    gedeckt: set[int] = set()
    for p in (k for k in wurzel.iter() if _lokal(k.tag) == "p"):
        gruppe = []
        stapel = list(reversed(p.kinder))
        while stapel:
            k = stapel.pop()
            if _lokal(k.tag) == "p":
                continue
            if k.tag in _TEXT_ANDERS:
                gruppe.append(k)
            stapel.extend(reversed(k.kinder))
        gruppen.append(gruppe)
    text, stellen = _zeilen(gruppen, teil, roh, W)
    gedeckt.update(s.a for s in stellen)
    karte.abschnitt(text, stellen)
    _rest(karte, teil, roh, wurzel, W, gedeckt)


def _personen(karte: Karte, teil: str, roh: bytes, wurzel: Any) -> None:
    """Autoren, Kuerzel, Benutzerkennungen ersetzen; Datenbindungen und
    Dokumentvariablen leeren."""
    # `people.xml`: alle hiessen danach MASCHERA; einer genuegt.
    doppelt: set[int] = set()
    if _lokal(wurzel.tag) == "people":
        for k in [k for k in wurzel.kinder if _lokal(k.tag) == "person"][1:]:
            karte.aendern(teil, k.a0, k.e1, b"")
            doppelt.update(id(x) for x in k.iter())
    for k in wurzel.iter():
        if id(k) in doppelt:
            continue
        for a in list(k.attrib):
            ersatz = _PERSONENATTR.get(_lokal(a))
            if ersatz is None or k.attrib[a] == ersatz:
                continue
            lage = xmlbaum.attr_lage(roh, k, _lokal(a))
            if lage is not None:
                karte.aendern(teil, lage[0], lage[1], ersatz.encode())
        name = _lokal(k.tag)
        if name in ("dataBinding", "mailMerge"):
            # Seriendruck: Pfad, Anmeldename und Abfrage der Adressdatei.
            karte.aendern(teil, k.a0, k.e1, b"")
        elif name == "date" and k.get(_w(wurzel) + "fullDate"):
            # Das Datum eines Datumsfelds, unabhaengig vom sichtbaren Text.
            m = re.search(rb"""\s[\w.-]+:fullDate\s*=\s*("[^"]*"|'[^']*')""", roh[k.a0:k.a1])
            if m:
                karte.aendern(teil, k.a0 + m.start(), k.a0 + m.end(), b"")
        elif name == "docVar":
            lage = xmlbaum.attr_lage(roh, k, "val")
            if lage is not None:
                karte.aendern(teil, lage[0], lage[1], b"")


def _beziehungen(karte: Karte, teil: str, roh: bytes, wurzel: Any) -> None:
    """Link-Ziele maskieren, Vorlagenordner kuerzen, Vorschaubild abmelden."""
    ziele = []
    for k in wurzel.iter():
        if _lokal(k.tag) != "Relationship":
            continue
        ziel = k.get("Target") or ""
        typ = (k.get("Type") or "").rsplit("/", 1)[-1]
        lage = xmlbaum.attr_lage(roh, k, "Target")
        if lage is None:
            continue
        if typ == "thumbnail" or _THUMB.match(ziel.lstrip("/").lower()):
            karte.aendern(teil, k.a0, k.e1, b"")
        elif typ == "attachedTemplate":
            # Nur die Endung bleibt: der Ordner fehlt ohnehin, und der Name
            # trug den Namen der Akte (Gegenpruefung Gemini 20.12.2026, G5).
            endung = re.split(r"[\\/]", ziel)[-1].rpartition(".")[2][:5]
            kurz = "Vorlage." + re.sub(r"[^A-Za-z0-9]", "", endung or "dotx")
            karte.aendern(teil, lage[0], lage[1],
                          xmlbaum.attr_maskieren(kurz).encode())
        elif (k.get("TargetMode") or "").lower() == "external" and ziel.strip():
            ziele.append([k])
    if ziele:
        karte.abschnitt(*_zeilen(ziele, teil, roh, W, attr="Target"))


def _karte(roh: bytes, anzeige: str) -> tuple[Karte, Paket]:
    paket = Paket(roh, anzeige, "docx")
    karte = Karte()
    if not paket.hat("word/document.xml"):
        raise Abbruch(f"ZIP ohne word/document.xml: {anzeige}",
                      schluessel="docx_ohne_dokument")
    namen = sorted(paket.namen, key=lambda n: (n.lower() != "word/document.xml",
                                               n.lower()))
    medien: list[str] = []
    fertig = arbeit(roh, "lesen")
    for teil in namen:
        fertig(teil, 0.0)
        klein = teil.lower()
        if _THUMB.match(klein):
            karte.weg.add(teil)
            continue
        if not klein.endswith((".xml", ".rels")):
            if klein.startswith("word/media/"):
                medien.append(teil)
            elif klein.startswith(("word/embeddings/", "word/activex/")) \
                    or "afchunk" in klein or klein.endswith(".bin") \
                    or not klein.endswith(_OHNE_TEXT):
                _melde(karte, "t_einbettungen")
            continue
        daten = paket.bytes(teil)
        try:
            wurzel = xmlbaum.lesen(daten)
        except Abbruch as e:
            raise Abbruch(f"{teil}: {e}", schluessel=e.schluessel) from None
        if klein.endswith(".rels"):
            _beziehungen(karte, teil, daten, wurzel)
        elif klein.startswith("docprops/"):
            _leeren(karte, teil, wurzel, _EIGENSCHAFT_BLEIBT)
        elif _CUSTOMXML.match(klein):
            _leeren(karte, teil, wurzel)
        elif klein.startswith("word/"):
            _personen(karte, teil, daten, wurzel)
            if _lokal(wurzel.tag) in _WORDTEILE and wurzel.tag.startswith(
                    (W, W_STRICT)):
                _wordteil(karte, teil, daten, wurzel,
                          koerper=klein == "word/document.xml")
            else:
                _anderer_teil(karte, teil, daten, wurzel)
    vorlesen(paket, medien, fertig)
    for teil in medien:
        _bild_lesen(karte, paket, teil)
        fertig(teil)
    return karte, paket


def _straffen_mit_karte(text: str) -> tuple[str, list[int]]:
    """`straffen_mit_karte` mit dem Abbruch fuer Word. Ein Wagenruecklauf
    kommt in Word nur als `&#13;` vor."""
    try:
        return straffen_mit_karte(text)
    except ValueError:
        raise Abbruch("Word-Datei: Straffung weicht ab",
                      schluessel="docx_karte") from None


def lesetext(roh: bytes, anzeige: str = "eingabe.docx") -> tuple[str, int, list[Hinweis]]:
    """Schritt 1: der Text fuer die Kette (ungestrafft) und die Laenge des
    Koerpers im GESTRAFFTEN Text. Bis dorthin ist er derselbe wie beim
    Einlesen."""
    karte, _ = _karte(roh, anzeige)
    koerper = len(absaetze_straffen(karte.text[:karte.koerper]))
    return karte.text, koerper, _hinweise(karte)


def _hinweise(karte: Karte) -> list[Hinweis]:
    if not karte.nicht:
        return []
    deutsch = ", ".join(dx.TEIL_NAMEN[k] for k in karte.nicht)
    return [hinweis("docx_nicht_maskiert",
                    f"In der Word-Datei NICHT maskiert: {deutsch}",
                    teile=karte.nicht)]


def schreiben(roh: bytes, spannen: list[tuple[int, int, str]],
              anzeige: str = "eingabe.docx",
              woerterbuch: dict[str, str] | None = None) -> tuple[bytes, list[Hinweis]]:
    """Schritt 2: die maskierte Datei. `spannen` sind (Anfang, Ende,
    Platzhalter) im gestrafften Lesetext, wie die Kette sie liefert.
    `woerterbuch`: dazu jeder Wert, auch einer, der im Lesetext nicht steht;
    er wird in Attributen ersetzt und in der Nachlese gesucht."""
    return _schreiben(roh, *_karte(roh, anzeige), spannen, woerterbuch)


def maskieren(roh: bytes, wb: dict[str, str],
              anzeige: str = "eingabe.docx") -> tuple[bytes, list[Hinweis]]:
    """Lesen, jeden Wert suchen und schreiben in einem Zug: `lesetext` und
    `schreiben` zusammen, aber die Datei und ihre Bilder nur einmal gelesen."""
    karte, paket = _karte(roh, anzeige)
    spannen = wert_spannen(absaetze_straffen(karte.text), wb, leerraum=True)
    return _schreiben(roh, karte, paket, spannen, wb)


def _schreiben(roh: bytes, karte: Karte, paket: Paket,
               spannen: list[tuple[int, int, str]],
               woerterbuch: dict[str, str] | None) -> tuple[bytes, list[Hinweis]]:
    gestrafft, alt = _straffen_mit_karte(karte.text)
    weg: set[int] = set()
    anker: dict[int, str] = {}
    im_bild: dict[int, list[tuple[int, int, str]]] = {}
    for s, e, ph in spannen:
        if not (0 <= s < e <= len(alt)):
            raise Abbruch("Spanne ausserhalb des Textes", schluessel="docx_karte")
        quellen = [alt[i] for i in range(s, e)]
        nr = next((i for i, b in enumerate(karte.bilder)
                   if b.pos <= quellen[0] < b.pos + len(b.text)), None)
        if nr is not None:
            b = karte.bilder[nr]
            im_bild.setdefault(nr, []).append(
                (quellen[0] - b.pos, quellen[-1] + 1 - b.pos, ph))
            continue
        weg.update(quellen)
        # Unsichtbare Zeichen im Wert fehlen im gestrafften Text; sie fallen
        # mit ihm weg.
        weg.update(i for i in range(quellen[0], quellen[-1])
                   if not ohne_unsichtbare(karte.text[i]))
        anker[quellen[0]] = ph
    for nr, stellen in im_bild.items():
        b = karte.bilder[nr]
        karte.ersetzt[b.teil] = _bild_schwaerzen(karte, paket.bytes(b.teil), b, stellen)
    bilder_nachlesen(karte)
    for st in karte.stellen:
        bereich = range(st.pos, st.pos + len(st.text))
        if not any(i in weg for i in bereich):
            continue
        neu = []
        for j, c in enumerate(st.text):
            i = st.pos + j
            if i in anker:
                ph = schwarz.anzeige(anker[i])
                neu.append(schwarz.MARKE_AUF + ph + schwarz.MARKE_ZU
                           if st.lauf is not None else ph)
            elif i not in weg:
                neu.append(c)
        text = st.vorn + "".join(neu) + st.hinten
        if st.lauf is not None and schwarz.hat_marke(text):
            roh_neu, rand = schwarz.geteilt(text, st.lauf)
        else:
            roh_neu = (xmlbaum.attr_maskieren(text) if st.attr
                       else xmlbaum.maskieren(text)).encode()
            rand = text != text.strip()
        karte.aendern(st.teil, st.a, st.b, roh_neu)
        if st.preserve_bei >= 0 and rand:
            karte.aendern(st.teil, st.preserve_bei, st.preserve_bei,
                          b' xml:space="preserve"')
    # Ein Platzhalter, dessen erstes Zeichen kein Element traf (ein Trenner):
    # an das naechste Zeichen des Werts haengen waere geraten. Stattdessen
    # gilt: jeder Wert hat mindestens ein Zeichen in einem Element, und dort
    # beginnt er; `anker` liegt deshalb immer auf einem Elementzeichen, wenn
    # die Spanne mit einem Wortzeichen beginnt. Sonst Abbruch.
    belegt = {st.pos + j for st in karte.stellen for j in range(len(st.text))}
    if any(i not in belegt for i in anker):
        raise Abbruch("Ein Platzhalter faellt auf keinen Lauf",
                      schluessel="docx_karte")
    wb = {ph: gestrafft[s:e] for s, e, ph in spannen}
    wb.update(woerterbuch or {})
    # Ein Vokabular von vor 3.1.0 kann Sprungmarken als Werte tragen.
    wb = fest({ph: w for ph, w in wb.items() if not re.fullmatch(_WORDMARKE, w.strip())})
    _attribute_ueberall(karte, paket, wb, arbeit(roh, "ersetzen"))
    svg_zum_ersatzbild(karte, paket)
    bilder_ohne_angaben(karte, paket)
    datei = _zip_neu(roh, paket, karte, wb)
    gesamtnachlese(datei, wb, "docx_nachlese", _EIGENSCHAFT_BLEIBT)
    return datei, _hinweise(karte)
