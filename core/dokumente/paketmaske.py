"""Ein Bueropaket (ZIP mit XML) maskiert neu schreiben: Attribute, Angaben,
Bilder, Beziehungen, eingebettete Dateien. Zuletzt die Nachlese ueber alles.

Gemeinsam fuer Word (`docx_maske.py`) und fuer Excel, PowerPoint und
OpenDocument (`buero_maske.py`).
"""

from __future__ import annotations

import io
import posixpath
import re
import zipfile
from collections.abc import Callable
from typing import Any
from urllib.parse import quote, unquote

from core import fortschritt
from core.dokumente import nachlese, ocr, pdf_maske, schwarz, xmlbaum
from core.dokumente.formel import autostil, diagramm, pruefbar, zahlenformat
from core.dokumente.paket import KOPF_ELEMENTE, Paket, kopf_getarnt, vml_lesbar
from core.dokumente.paket import lokal as _lokal
from core.hinweise import Abbruch
from core.textform import wert_spannen
from core.wortsuche import Suchplan, fest
from core.dokumente.bildangaben import angaben_entfernen
from core.dokumente.karte import (Bild, FORMKOPIE, Karte, _anwenden, _attr_wert, _ist_zahl, _melde,
    attr_ersetzt, attr_spannen, feste_form, ziel_gueltig)

# Attribute mit freiem Text, die mitmaskiert werden (Alternativtexte, einfache
# Felder).
_ATTR_TEXT = {"docPr": ("descr", "title", "name"), "fldSimple": ("instr",)}

# Attribute mit Namen von Personen: ersetzt, nicht erkannt.
_PERSONENATTR = {"author": "MASCHERA", "initials": "M", "userId": ""}

# Eigenschaften, die bleiben: Daten und Zaehler sagen nichts ueber Personen.
# Wo ein Bild, eine Form oder eine Notiz sitzt: Zeile, Spalte, Abstand. Mit
# «28» im Woerterbuch meldete die Nachlese die Zeile 28 eines Bilds (25.12.2026).
_LAGE = {"row", "col", "rowOff", "colOff", "posOffset", "pctWidth", "pctHeight", "Row", "Column", "Anchor"}
_NUR_ZAHLEN = re.compile(r"[\d\s,.-]+")
_EIGENSCHAFT_BLEIBT = {"created", "modified", "revision", "TotalTime", "Pages",
                       "Words", "Characters", "Lines", "Paragraphs",
                       "CharactersWithSpaces", "DocSecurity", "ScaleCrop",
                       "LinksUpToDate", "SharedDoc", "HyperlinksChanged",
                       "AppVersion", "Application",
                       # PowerPoint und Excel: Zaehler
                       # wie die von Word. Leer waren sie ungueltig, und
                       # PowerPoint oeffnete die Datei nicht mehr.
                       "Slides", "Notes", "HiddenSlides", "MMClips"}

# Typen, die nicht leer sein duerfen (xsd:int, xsd:boolean, xsd:dateTime).
# Leer macht die Datei ungueltig; geleert wird deshalb zu einem neutralen
# Wert. In `app.xml` bleiben Zahlen ganz: es sind Zaehler (Folien je
# Abschnitt), und `HeadingPairs` muss zu `TitlesOfParts` passen.
_VT_ZAHL = {"i1", "i2", "i4", "i8", "int", "ui1", "ui2", "ui4", "ui8", "uint",
            "r4", "r8", "decimal", "cy", "error"}
_DATUM_NEUTRAL = b"1970-01-01T00:00:00Z"
_ODF_NEUTRAL = {"float": b"0", "percentage": b"0", "currency": b"0",
                "date": b"1970-01-01", "time": b"PT0S", "boolean": b"false"}


def _neutral(teil: str, name: str) -> bytes | None:
    """Was statt des Inhalts hineinkommt; None heisst: bleibt stehen."""
    if name in ("filetime", "date", "lastPrinted"):
        return _DATUM_NEUTRAL
    if name in _VT_ZAHL:
        return None if teil.lower().endswith("app.xml") else b"0"
    if name == "bool":
        return None if teil.lower().endswith("app.xml") else b"false"
    return b""
_THUMB = re.compile(r"^docprops/thumbnail\.[a-z]+$")

# Der Zeitstempel eines Kommentars in OpenDocument (`<dc:date>`).
_ZEITSTEMPEL = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d[\d.]*Z?")

# Alles unter `customXml/` ausser den Beziehungen: Daten der Bindungen und
# eigene Teile eines Programms. Bis 12.12.2026 nur `item*.xml`
# (Gegenpruefung G3).
_CUSTOMXML = re.compile(r"^customxml/(?!_rels/).*\.xml$")

# Teile, die als XML nachgelesen werden.
# Was die Gesamtnachlese liest. `.svg` seit 3.0.0 (Gegenlese R3): Text in
# einem SVG-Bild blieb sonst stehen, ohne dass es jemand sah.
_XMLTEILE = (".xml", ".rels", ".vml", ".svg")


def _leeren(karte: Karte, teil: str, wurzel: Any,
            bleibt: set[str] = frozenset()) -> None:  # type: ignore[assignment]
    """Den Text aller Blaetter leeren (Eigenschaften, Daten der Bindungen).

    Zahlen, Ja/Nein und Daten werden nicht leer, sondern neutral
    (`_neutral`): ein leeres `<vt:i4/>` oder `<Slides></Slides>` ist
    ungueltig, und PowerPoint verweigerte die ganze Datei.
    """
    for k in wurzel.iter():
        name = _lokal(k.tag)
        if k.kinder or not k.a1 < k.e0 or name in bleibt:
            continue
        if teil.lower().startswith("docprops/"):
            neu = _neutral(teil, name)
        elif name == "user-defined":
            # OpenDocument: der Typ steht im Attribut `meta:value-type`.
            art = next((v for a, v in k.attrib.items() if a.endswith("}value-type")), "")
            neu = _ODF_NEUTRAL.get(art, b"")
        else:
            neu = b""
        if neu is not None:
            karte.aendern(teil, k.a1, k.e0, neu)

# Ein Bild liest die Texterkennung; das dauert so lange wie ein paar hundert
# Kilobyte XML. Nur fuer den Balken.
_BILDARBEIT = 400_000


def arbeit(roh: bytes, was: str) -> Callable[..., None]:
    """Der Fortschritt eines Durchgangs ueber alle Teile einer Datei."""
    bilder = was != "kontrolle"
    try:
        with zipfile.ZipFile(io.BytesIO(roh)) as z:
            teile = sorted(z.infolist(), key=lambda i: (
                "/media/" in i.filename.lower(), i.filename.lower() != "word/document.xml",
                i.filename.lower() if was == "lesen" else ""))
    except zipfile.BadZipFile:
        teile = []
    return fortschritt.teile(
        {i.filename: i.file_size + 1 if i.filename.lower().endswith(_XMLTEILE)
         else _BILDARBEIT if bilder and i.filename.lower().endswith(tuple(ocr.BILDARTEN)) else 1
         for i in teile}, was)
_BILDARTEN = ocr.BILDARTEN

# Teile ausserhalb von `word/media/`, die keinen Text tragen koennen: Ordner
# und eingebettete Schriften. Jeder andere unbekannte Teil wird gemeldet.
_OHNE_TEXT = ("/", ".odttf", ".fntdata", ".ttf")

# Office legt ein Vektorbild (SVG) zweimal ab: als SVG, das angezeigt wird,
# und als PNG, das nur aeltere Programme zeigen. Gelesen und geschwaerzt wird
# das PNG; blieb das SVG verknuepft, zeigte PowerPoint oder Word weiter das
# Original.
_SVG_EXT = re.compile(rb'<(?P<p>[\w.-]+:)?ext\s+uri="\{96DAC541-7B7A-43D3-8B79-37D633B846F1\}"'
                      rb"\s*>.*?</(?P=p)ext\s*>", re.S)
_BLIP = re.compile(rb"<(?P<p>[\w.-]+:)?blip\b(?P<attr>[^>]*?)(?<!/)>(?P<innen>.*?)"
                   rb"</(?P=p)blip\s*>", re.S)
_EINBETTUNG = re.compile(rb'\b[\w.-]+:embed="([^"]+)"')
_BEZIEHUNG = re.compile(rb"<(?:[\w.-]+:)?Relationship\b[^>]*>")
_LEERES_SVG = b'<svg xmlns="http://www.w3.org/2000/svg"/>'


def _ziele(paket: Paket, teil: str) -> dict[str, str]:
    """Kennung -> Teil im Paket, aus den Beziehungen eines Teils."""
    ordner, name = posixpath.split(teil)
    rels = posixpath.join(ordner, "_rels", name + ".rels")
    if rels not in paket.namen:
        return {}
    aus: dict[str, str] = {}
    for m in _BEZIEHUNG.finditer(paket.bytes(rels)):
        el = m.group(0)
        kennung = re.search(rb'\bId="([^"]+)"', el)
        ziel = re.search(rb'\bTarget="([^"]+)"', el)
        if not kennung or not ziel or b'TargetMode="External"' in el:
            continue
        z = ziel.group(1).decode()
        pfad = z.lstrip("/") if z.startswith("/") else \
            posixpath.normpath(posixpath.join(ordner, z))
        aus[kennung.group(1).decode()] = pfad
    return aus


def svg_zum_ersatzbild(karte: Karte, paket: Paket) -> None:
    """Zu jedem geschwaerzten PNG oder JPEG: das SVG daneben ausklinken und
    leeren, damit Office das geschwaerzte Ersatzbild zeigt. Vor
    `bilder_ohne_angaben` aufrufen: danach stehen auch ungeschwaerzte Bilder
    in `karte.ersetzt`."""
    geschwaerzt = {t for t in karte.ersetzt if t.lower().endswith(tuple(_BILDARTEN))}
    if not geschwaerzt:
        return
    for teil in paket.namen:
        if not teil.lower().endswith(".xml") or teil in karte.weg:
            continue
        daten = karte.ersetzt.get(teil) or paket.bytes(teil)
        if b"96DAC541" not in daten:
            continue
        ziele = _ziele(paket, teil)
        for m in _BLIP.finditer(daten):
            e = _EINBETTUNG.search(m.group("attr"))
            if not e or ziele.get(e.group(1).decode()) not in geschwaerzt:
                continue
            for x in _SVG_EXT.finditer(m.group("innen")):
                karte.aendern(teil, m.start("innen") + x.start(),
                              m.start("innen") + x.end(), b"")
                svg = _EINBETTUNG.search(x.group(0))
                ziel = ziele.get(svg.group(1).decode()) if svg else None
                if ziel and ziel in paket.namen:
                    karte.ersetzt[ziel] = _LEERES_SVG


def bilder_ohne_angaben(karte: Karte, paket: Paket) -> None:
    """Jedes PNG und JPEG, das nicht geschwaerzt wurde, ohne Angaben."""
    for teil in paket.namen:
        if teil in karte.ersetzt or teil in karte.weg:
            continue
        if not teil.lower().endswith(tuple(_BILDARTEN)):
            continue
        daten = paket.bytes(teil)
        neu = angaben_entfernen(daten)
        if neu != daten:
            karte.ersetzt[teil] = neu


def vorlesen(paket: Paket, teile: list[str], fertig: Callable[..., None]) -> None:
    """Die Bilder einer Datei zugleich lesen (`ocr.vorlesen`)."""
    bilder = [(t, a) for t in teile for e, a in _BILDARTEN.items() if t.lower().endswith(e)]
    if len(bilder) > 1:
        ocr.vorlesen([(paket.bytes(t), a) for t, a in bilder],
                     lambda n: fertig(bilder[n - 1][0]))


def _bild_lesen(karte: Karte, paket: Paket, teil: str) -> None:
    """Text in einem Bild: erkannt und angehaengt. Was keinen Text traegt
    oder kein PNG/JPEG ist, wird gemeldet."""
    art = next((a for e, a in _BILDARTEN.items() if teil.lower().endswith(e)),
               None)
    if art is None or not ocr.verfuegbar():
        _melde(karte, "t_fotos")
        return
    try:
        text = ocr.bildkarte(paket.bytes(teil), art).text
    except Abbruch:
        raise
    except Exception:  # noqa: BLE001 (ein Bild, das MuPDF nicht liest)
        _melde(karte, "t_fotos")
        return
    if not text.strip():
        _melde(karte, "t_fotos")
        return
    karte.bild(Bild(teil, art, text))

# Laengen, die Word fuer Namen annimmt; laenger oeffnet es die Datei nicht.
# Ein Platzhalter ist oft laenger als der Wert.
_HOECHSTENS = {("alias", "val"): 64, ("tag", "val"): 64, ("bookmarkStart", "name"): 40,
               ("name", "val"): 65, ("helpText", "val"): 255, ("statusText", "val"): 138}

# Sprungmarken und was auf sie zeigt: nur Buchstaben, Ziffern, Unterstrich.
_MARKENNAMEN = {("bookmarkStart", "name"), ("hyperlink", "anchor")}


def attr_neu(name: str, wert: str, wb: dict[str, str]) -> str | None:
    """Wie `attr_ersetzt`, mit den Zahlenformaten (`[$-de-CH]"Text"`)."""
    if name == "formatCode":
        neu = zahlenformat(wert, wb)
        return neu if neu != wert else None
    return attr_ersetzt(wert, wb)


def attribute_ersetzen(karte: Karte, teil: str, roh: bytes, wurzel: Any,
                       wb: dict[str, str], erledigt: Any = None) -> None:
    """Jeder Wert des Woerterbuchs in jedem Attribut des Teils, ausser in
    reinen Zahlen und ausser in `erledigt(element, lokaler Name)`. Was eine
    andere Aenderung schon beruehrt, bleibt: die Nachlese sieht es dann.

    Bis 12.12.2026 nur benannte Attribute (Alternativtexte, Felder). Werte
    standen danach in Formularfeldern, Inhaltssteuerelementen, eigenen
    Eigenschaften, Folien- und Feldnamen (Gegenpruefung G3, G4, Qwen 1a-2)."""
    belegt = karte.fest.get(teil, [])
    for k in wurzel.iter():
        for voll, wert in k.attrib.items():
            name = _lokal(voll)
            if name == FORMKOPIE:
                # Office legt neben alte Formen eine kodierte Kopie samt Namen
                # und Alternativtext. Ein Wert wie «IT» kommt darin zufaellig
                # vor und zerstoert sie; was wirklich darin steht, sieht die
                # Nachlese nicht. Office braucht die Kopie nicht.
                lage = xmlbaum.attr_lage(roh, k, name)
                if lage is None:
                    continue
                kopf = re.search(rb"\s+[\w.:-]+\s*=\s*[\"']$", roh[k.a0:lage[0]])
                if kopf and not any(a < lage[1] and lage[0] < b for a, b, _ in belegt):
                    karte.aendern(teil, k.a0 + kopf.start(), lage[1] + 1, b"")
                continue
            if not wert or _ist_zahl(wert) or (erledigt and erledigt(k, name)) \
                    or feste_form(_lokal(k.tag), name, wert):
                continue
            neu = attr_neu(name, wert, wb)
            if neu is None:
                continue
            if (_lokal(k.tag), name) in _MARKENNAMEN:
                neu = re.sub(r"\W+", "_", neu).strip("_")
                neu = neu if neu[:1].isalpha() else "Marke_" + neu
            neu = neu[:_HOECHSTENS.get((_lokal(k.tag), name))]
            lage = xmlbaum.attr_lage(roh, k, name)
            if lage is None or any(a < lage[1] and lage[0] < b or a == b and
                                   lage[0] <= a <= lage[1] for a, b, _ in belegt):
                continue
            karte.aendern(teil, lage[0], lage[1], xmlbaum.attr_maskieren(neu).encode())


def _erledigt(k: Any, name: str) -> bool:
    n = _lokal(k.tag)
    return (name in _ATTR_TEXT.get(n, ()) or name in _PERSONENATTR
            or n == "Relationship")


def _attribute_ueberall(karte: Karte, paket: Paket, wb: dict[str, str],
                        fertig: Callable[..., None]) -> None:
    paket.gelesen = {True: 0, False: 0}       # die Grenze gilt je Durchgang, wie in `_zip_neu`
    for teil in paket.namen:
        if teil in karte.weg or not teil.lower().endswith((".xml", ".rels")):
            continue
        daten = paket.bytes(teil)
        attribute_ersetzen(karte, teil, daten, xmlbaum.lesen(daten), wb, _erledigt)
        fertig(teil)


def _alles_text(k: Any) -> str:
    """Der Text unter `k` in Dokumentreihenfolge, ohne den eigenen `tail`."""
    aus = [k.text or ""]
    for kind in k.kinder:
        aus += [_alles_text(kind), kind.tail or ""]
    return "".join(aus)
_ABSAETZE = {"p", "si", "is", "h"}


def _werte_in_bytes(daten: bytes, werte: dict[str, str]) -> list[str]:
    """Platzhalter der Werte in einem Teil ohne XML (Gemini G3). Ein lesbarer Text
    wird wie jeder andere durchsucht. In Bytefolgen gelten nur Werte ab fuenf
    Zeichen: kuerzere stehen dort zufaellig."""
    if b"\0" not in daten:
        try:
            return [sp[2] for sp in wert_spannen(daten.decode("utf-8-sig"), werte,
                                                 leerraum=True)]
        except UnicodeDecodeError:
            pass
    aus = []
    for ph, wert in werte.items():
        if len(wert) >= 5 and any(wert.encode(art, "ignore") in daten
                                  for art in ("utf-8", "cp1252", "utf-16-le", "utf-16-be")):
            aus.append(ph)
    return aus


def gesamtnachlese(neu: bytes, wb: dict[str, str], schluessel: str,
                   bleibt: frozenset[str] | set[str] = frozenset()) -> None:
    """Die fertige Datei Teil fuer Teil lesen, unabhaengig vom Maskierer: jeder
    Text, jeder Absatz am Stueck und jedes Attribut (ausser reinen Zahlen),
    auch in den Eigenschaften. Steht ein Wert des Woerterbuchs darin, gibt es
    keine Datei. Bis 12.12.2026 las die Nachlese mit demselben Maskierer nach
    und war blind fuer alles, was er nicht kennt (Gegenpruefung G3, G4).

    Ausgenommen: in den Eigenschaften die Elemente in `bleibt` (Daten,
    Zaehler, Programm, absichtlich stehen gelassen) und in Attributen Werte
    aus reinen Ziffern, wie beim Ersetzen."""

    werte = fest({ph: w for ph, w in wb.items() if w.strip()})
    if not werte:
        return
    fertig = arbeit(neu, "kontrolle")
    with zipfile.ZipFile(io.BytesIO(neu)) as z:
        for teil in z.namelist():
            klein = teil.lower()
            fertig(teil, 0.0)
            if not klein.endswith(_XMLTEILE):
                if not klein.endswith(tuple(_BILDARTEN)):
                    for ph in _werte_in_bytes(z.read(teil), werte):
                        nachlese.befund(
                            f"In der maskierten Datei stand noch ein Wert ({teil})",
                            schluessel=schluessel, platzhalter=ph.strip("[]"), teil=teil)
                continue
            daten = z.read(teil)
            if klein.endswith(".vml"):
                daten = vml_lesbar(daten)
            wurzel = xmlbaum.lesen(daten)
            for notiz in xmlbaum.kommentare(daten):
                for sp in wert_spannen(notiz, werte, leerraum=True):
                    nachlese.befund(
                        f"In der maskierten Datei stand noch ein Wert ({teil})",
                        schluessel=schluessel, platzhalter=sp[2].strip("[]"), teil=teil)
            zaehler = klein.startswith("docprops/") or klein == "meta.xml"
            for nr, k in enumerate(wurzel.iter()):
                if nr % 2000 == 0:
                    fertig(teil, k.a0 / len(daten))
                stuecke = []
                if not (zaehler and (_lokal(k.tag) in bleibt
                                     or _neutral(klein, _lokal(k.tag)) != b"")):
                    # Excel: `<c t="s"><v>117</v>` ist die Nummer eines geteilten
                    # Texts, kein Wert. Den Text prueft `sharedStrings.xml`.
                    nummer = (_lokal(k.tag) == "v" and k.eltern is not None
                              and _lokal(k.eltern.tag) == "c" and _attr_wert(k.eltern, "t") == "s")
                    nummer = nummer or (_lokal(k.tag) in _LAGE and _NUR_ZAHLEN.fullmatch(k.text or "") is not None)
                    stuecke = [t for t in ("" if nummer else pruefbar(_lokal(k.tag), k.text or ""),
                                           k.tail) if t]
                if _lokal(k.tag) in KOPF_ELEMENTE and k.text:
                    # Excel-Kopfzeile: roh hat «&LHans» keine Wortgrenze.
                    stuecke.append(kopf_getarnt(k.text))
                if _lokal(k.tag) in _ABSAETZE or (
                        klein.endswith(".svg") and _lokal(k.tag) == "text"):
                    # SVG seit 3.1.0: ein Name ueber zwei `<tspan>` verteilt.
                    stuecke.append(_alles_text(k))
                # Ein Zeitstempel hat eine feste Form wie ein Attribut: die
                # Postleitzahl «2026» ist dort das Jahr (Fehlalarm, 24.12.2026).
                treffer = [sp for s in stuecke for sp in (
                    attr_spannen(s, werte) if _lokal(k.tag) == "date" and _ZEITSTEMPEL.fullmatch(s.strip())
                    else wert_spannen(s, werte, leerraum=True))]
                treffer += [sp for a, v in k.attrib.items() if not _ist_zahl(v)
                            and not feste_form(_lokal(k.tag), _lokal(a), v)
                            and not autostil(k.tag, _lokal(a), v)
                            for w in {pruefbar(_lokal(a), v), pruefbar(_lokal(a), unquote(v))}
                            for sp in attr_spannen(w, werte)]
                if treffer:
                    # Platzhalter und Teil, nie der Wert:
                    # ohne die Datei war sonst nicht zu finden, was stehen
                    # blieb.
                    # Seit 3.0.0 bricht das nur noch ausserhalb von
                    # `nachlese.melden()` ab; in der App kommt die Datei mit
                    # einer Warnung je Platzhalter.
                    for sp in treffer:
                        nachlese.befund(
                            f"In der maskierten Datei stand noch ein Wert ({teil})",
                            schluessel=schluessel, platzhalter=sp[2].strip("[]"), teil=teil)


def _svg_ersetzen(daten: bytes, wb: dict[str, str]) -> bytes:
    """Werte im Text eines SVG-Bilds (`<text>`, `<tspan>`, `<title>`) durch
    ihre Platzhalter (seit 3.1.0, Gm-G5). Ein SVG mit geschwaerztem PNG daneben
    ist schon leer (`svg_zum_ersatzbild`); eines ohne blieb stehen und wurde nur
    gemeldet. Nur Text zwischen den Tags, keine Attribute: Pfade und Masse
    bestehen aus Zahlen. Werte aus reinen Ziffern bleiben aussen vor, wie in
    Attributen. Ein Wert, der ueber zwei Textknoten verteilt ist, bleibt
    stehen; die Nachlese meldet ihn dann weiter."""
    import html
    if not wb:
        return daten

    def ein(m: re.Match[bytes]) -> bytes:
        try:
            klar = html.unescape(m.group(1).decode("utf-8"))
        except UnicodeDecodeError:
            return m.group(0)
        neu = attr_ersetzt(klar, wb)
        if neu is None:
            return m.group(0)
        return b">" + xmlbaum.maskieren(neu).encode("utf-8") + b"<"
    return re.sub(rb">([^<>]+)<", ein, daten)


def _prozent_ersetzen(daten: bytes, wb: dict[str, str]) -> bytes:
    """Werte in Prozent-Schreibweise (`von%20Gunten` in einem Link-Ziel):
    entschluesselt gesucht, wieder verschluesselt geschrieben. Die Kette
    liest das Ziel, wie es steht, und fand den Namen mit `%20` nicht
    (Gegenpruefung Gemini 20.12.2026, G5)."""
    if b"%" not in daten or not wb:
        return daten
    try:
        wurzel = xmlbaum.lesen(daten)
    except Abbruch:
        return daten
    aenderungen = []
    for k in wurzel.iter():
        for voll, wert in k.attrib.items():
            klar = unquote(wert) if "%" in wert else wert
            if klar == wert:
                continue
            neu = attr_ersetzt(klar, wb)
            lage = xmlbaum.attr_lage(daten, k, _lokal(voll))
            if neu is None or lage is None:
                continue
            neu = quote(neu, safe=":/?#[]@!$&'()*+,;=~")
            aenderungen.append((lage[0], lage[1], xmlbaum.attr_maskieren(neu).encode()))
    return _anwenden(daten, aenderungen) if aenderungen else daten


def _ziele_gueltig(daten: bytes) -> bytes:
    """Die Link-Ziele, in denen jetzt ein Platzhalter steht, als Adressen."""
    aenderungen = []
    for k in xmlbaum.lesen(daten).iter():
        # Entschluesselt: `_prozent_ersetzen` hat den Block ohne Tags schon als
        # `%E2%96%88` geschrieben, und so blieb er im Rechnernamen stehen.
        # Excel meldete die Datei deshalb als defekt (22.12.2026).
        ziel = k.get("Target") or ""
        if (k.get("TargetMode") or "").lower() != "external" \
                or not re.search(r"\[\w+\]|" + schwarz.BLOCK, unquote(ziel)):
            continue
        lage = xmlbaum.attr_lage(daten, k, "Target")
        if lage is not None:
            aenderungen.append((*lage, xmlbaum.attr_maskieren(ziel_gueltig(ziel)).encode()))
    return _anwenden(daten, aenderungen) if aenderungen else daten


def _fremde_daten(paket: Paket) -> set[str]:
    """Die Teile unter `customXml/`, die ganz wegfallen: Daten anderer
    Programme und Quellen der Bindungen (die Bindung selbst faellt in
    `_karte`). Nur geleert blieb die Huelle stehen, und ein Zusatzprogramm
    meldete beim Oeffnen, die Metadaten seien ungueltig (Meldung 22.12.2026).

    Nennt ein Teil die Beziehung beim Namen (`p:custData r:id`), bleibt das
    Ziel, geleert wie bisher: ein Verweis ins Leere machte die Datei kaputt."""
    fremd = {n for n in paket.namen if n.lower().startswith("customxml/")}
    if not fremd or not paket.hat("[Content_Types].xml"):
        return set()
    bleibt: set[str] = set()
    for rels in paket.namen:
        if not rels.lower().endswith(".rels") or rels in fremd:
            continue
        ordner, _, name = rels.rpartition("_rels/")
        quelle = ordner + name[:-len(".rels")]
        genannt = paket.bytes(quelle) if name != ".rels" and paket.hat(quelle) else b""
        for k in xmlbaum.lesen(paket.bytes(rels)).iter():
            ziel = _rel_ziel(ordner, k.get("Target") or "")
            if ziel in fremd and re.search(
                    rb":\w+\s*=\s*[\"']" + re.escape((k.get("Id") or "").encode()) + rb"[\"']", genannt):
                bleibt.add(ziel)
    for teil in list(bleibt):
        ordner, _, name = teil.rpartition("/")
        rels = f"{ordner}/_rels/{name}.rels"
        if rels in fremd:
            bleibt.add(rels)
            bleibt |= {_rel_ziel(ordner + "/", k.get("Target") or "")
                       for k in xmlbaum.lesen(paket.bytes(rels)).iter()}
    return fremd - bleibt


def _rel_ziel(ordner: str, ziel: str) -> str:
    """Der Name des Teils, auf den eine Beziehung zeigt."""
    ziel = unquote(ziel)
    return (ziel.lstrip("/") if ziel.startswith("/")
            else posixpath.normpath(posixpath.join(ordner, ziel)))


def _abmelden(name: str, daten: bytes, weg: set[str]) -> bytes:
    """Beziehungen und Inhaltstypen weggefallener Teile streichen."""
    ordner = name.rpartition("_rels/")[0]
    raus = []
    for k in xmlbaum.lesen(daten).iter():
        art = _lokal(k.tag)
        if ((art == "Relationship" and (k.get("TargetMode") or "").lower() != "external"
             and _rel_ziel(ordner, k.get("Target") or "") in weg)
                or (art == "Override" and unquote(k.get("PartName") or "").lstrip("/") in weg)):
            raus.append((k.a0, k.e1, b""))
    return _anwenden(daten, raus) if raus else daten


def _zip_neu(roh: bytes, paket: Paket, karte: Karte,
             wb: dict[str, str] | None = None) -> bytes:
    # Die Grenze fuer das ganze Paket gilt je Durchgang; gelesen wurde schon
    # einmal fuer die Karte.
    paket.gelesen = {True: 0, False: 0}
    fremd = _fremde_daten(paket)
    paket.gelesen = {True: 0, False: 0}
    aus = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(roh)) as alt, \
            zipfile.ZipFile(aus, "w") as neu:
        for info in alt.infolist():
            if info.filename in karte.weg or info.filename in fremd:
                continue
            daten = karte.ersetzt.get(info.filename) or paket.bytes(info.filename)
            aenderungen = karte.fest.get(info.filename)
            if aenderungen:
                daten = _anwenden(daten, aenderungen)
            if info.filename.lower().endswith(_XMLTEILE):
                daten = _prozent_ersetzen(xmlbaum.ohne_kommentare(daten), wb or {})
            if info.filename.lower().endswith(".rels"):
                daten = _ziele_gueltig(daten)
            if fremd and (info.filename == "[Content_Types].xml"
                          or info.filename.lower().endswith(".rels")):
                daten = _abmelden(info.filename, daten, fremd)
            elif info.filename.lower().endswith(".xml") and b"/chart" in daten:
                daten = diagramm(daten, wb or {})
            if info.filename.lower().endswith(".svg"):
                daten = _svg_ersetzen(daten, wb or {})
            ziel = zipfile.ZipInfo(info.filename, info.date_time)
            ziel.compress_type = info.compress_type
            ziel.external_attr = info.external_attr
            neu.writestr(ziel, daten)
    return aus.getvalue()


def _bild_schwaerzen(karte: Karte, daten: bytes, bild: Bild,
                     stellen: list[tuple[int, int, str]]) -> bytes:
    """Die Werte im Bild schwaerzen; das Bild in seinem Format, in seiner
    Groesse, ohne Angaben. `stellen` liegen im erkannten Text des Bilds."""
    import pymupdf

    gelesen = ocr.bildkarte(daten, bild.art)
    text = gelesen.text
    pdf, seite = ocr.bild_seite(daten, bild.art)
    try:
        if text != bild.text:
            raise Abbruch("Die Texterkennung las das Bild anders",
                          schluessel="docx_karte")
        lage, richtung = gelesen.lage, gelesen.richtung
        if gelesen.zeichen != text:
            raise Abbruch("Die Zeichen im Bild liessen sich nicht zuordnen",
                          schluessel="docx_karte")
        flach = [None if x is None else (0, x[0], x[1]) for x in lage]
        werte = {text[a:b] for a, b, _ in stellen}
        richtungen = {(0, z): d for z, d in richtung.items()}
        beschriftung = []
        for a, b, ph in stellen:
            von, bis = pdf_maske._ganze_woerter(text, a, b)
            for i, balken in enumerate(pdf_maske.erkannte_balken(
                    flach, von, bis, richtungen)):
                for r in balken.rechtecke:
                    seite.add_redact_annot(r, fill=(0, 0, 0), cross_out=False)
                if i == 0:
                    beschriftung.append((balken, ph))
        seite.apply_redactions(images=pymupdf.PDF_REDACT_IMAGE_PIXELS,
                               graphics=pymupdf.PDF_REDACT_LINE_ART_NONE,
                               text=pymupdf.PDF_REDACT_TEXT_REMOVE)
        for balken, ph in beschriftung:
            pdf_maske._beschriften(seite, balken.ecke, balken.laenge, balken.hoehe,
                                   ph, balken.winkel)
        groesse = pymupdf.Pixmap(daten)
        matrix = pymupdf.Matrix(groesse.width / seite.rect.width,
                                groesse.height / seite.rect.height)
        pix = seite.get_pixmap(matrix=matrix, alpha=False)
        neu: bytes = (pix.tobytes("png") if bild.art == "png"
                      else pix.tobytes("jpeg", jpg_quality=92))
    finally:
        pdf.close()
    karte.nachzulesen.append((bild, neu, werte))
    return neu


def bilder_nachlesen(karte: Karte) -> None:
    """Jedes geschwaerzte Bild noch einmal lesen, mehrere zugleich."""
    if len(karte.nachzulesen) > 1:
        ocr.vorlesen([(neu, b.art) for b, neu, _ in karte.nachzulesen])
    for bild, neu, werte in karte.nachzulesen:
        nachher = ocr.bildkarte(neu, bild.art).text
        if pdf_maske._werte_im_text(pdf_maske._PLATZHALTER.sub(" ", nachher), Suchplan(werte)):
            nachlese.befund("Im geschwaerzten Bild stand noch ein Wert",
                            schluessel="docx_nachlese", teil=bild.teil)
    karte.nachzulesen.clear()
