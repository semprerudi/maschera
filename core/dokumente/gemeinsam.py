"""Gemeinsames: Endungen, Dokument, Kodierung, HTML und Binaerreste.

Teil von `core/dokumente/` (seit 2.8.0 aufgeteilt, Gemini Ge1).
"""

from __future__ import annotations


import re
from dataclasses import dataclass

from core.hinweise import Hinweis


# Teile, die nicht gelesen, aber in der maskierten Datei ganz geleert werden:
# kein Hinweis, denn dort bleibt nichts stehen. Geprueft in test_dokumente_buero 25.
GELEERT = frozenset({"t_metadaten"})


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
    # Seit 3.0.0 beim direkten Maskieren von Word: was die Texterkennung
    # nicht las (Fotos, Unterschriften, andere Formate als PNG und JPEG).
    "t_fotos": "Bilder ohne erkannten Text (Fotos, Unterschriften?)",
    "t_geloescht": "geloeschter Text der Aenderungsverfolgung",
    "t_feldbefehle": "Feldbefehle (etwa Links)",
    "t_autoren": "Autoren der Aenderungsverfolgung",
    "t_alttexte": "Alternativtexte von Bildern",
    "t_unlesbar": "Teile, die sich nicht entpacken liessen",
    # Seit 2.10.0 fuer Excel, PowerPoint und OpenDocument (S14).
    "t_links": "Link-Adressen und Verknuepfungen",
    "t_pivot": "Zwischenspeicher von Pivot-Tabellen",
    "t_vorlagen": "Folienmaster und Layouts",
    "t_auswahl": "Auswahllisten",
    "t_formeln": "Text in Formeln",
}

# Koepfe, an denen eine Binaerdatei zu erkennen ist: OLE2 (.doc, .msg, .xls),
# ZIP (.docx, .odt, .xlsx), PDF, PNG, JPEG, GIF.
BINAERKOEPFE = (b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1", b"PK\x03\x04", b"%PDF-",
                b"\x89PNG", b"\xff\xd8\xff", b"GIF8")

TEXTENDUNGEN = {".txt", ".md", ".log", ".text", ".csv", ".json", "",
                # Seit 3.5.0; was davon eigene Zeichenfolgen hat, liest `textarten.py`.
                ".rtf", ".html", ".htm", ".xml", ".tsv", ".yaml", ".yml", ".ini", ".ics", ".vcf",
                ".srt", ".vtt", ".tex", ".rst", ".adoc", ".sql"}
MAILENDUNGEN = {".eml", ".msg"}

# ⚠️ Die Signatur eines OLE2-Verbunddokuments. Outlook `.msg`, altes
# `.doc`, `.xls` und `.ppt` tragen sie alle. Geprueft wird sie und nicht
# die Endung — eine Datei mit falschem Namen bleibt, was sie ist.
OLE2 = bytes.fromhex("d0cf11e0a1b11ae1")
PDFENDUNGEN = {".pdf"}
# Vorlagen sind innen dasselbe Format mit einer anderen
# Typangabe; sie werden gelesen und als Vorlage desselben Typs maskiert.
DOCXENDUNGEN = {".docx", ".dotx"}
# Seit 2.10.0 (S14). `.xlsm` ist eine Excel-Mappe mit Makros, innen gleich;
# die Makros selbst werden nicht gelesen.
XLSXENDUNGEN = {".xlsx", ".xlsm", ".xltx", ".xltm"}
PPTXENDUNGEN = {".pptx", ".potx"}
ODFENDUNGEN = {".odt", ".ods", ".odp", ".ott", ".ots", ".otp"}
SAMMELENDUNGEN = {".mbox"}
# Bilder (seit 3.0.0): gelesen mit Texterkennung, maskiert als Bild zurueck.
# Was PyMuPDF ohne weitere Bibliothek oeffnet; PNG und JPEG behalten ihr
# Format, die anderen kommen als PNG zurueck (`bild.py`).
BILDENDUNGEN = {".png", ".jpg", ".jpeg", ".bmp", ".tif", ".tiff", ".gif"}
# Bekannte Bildformate, die PyMuPDF nicht oeffnet: mit Begruendung abweisen,
# statt sie als Binaerdatei ohne Text zu melden. Gemessen 12.12.2026.
FREMDE_BILDENDUNGEN = {".webp", ".heic", ".heif", ".avif"}

# ⚠️ `.doc` ist das alte binaere Word-Format und steht NICHT in `ALLE`. Ohne
# diesen Eintrag fiele es in die Textendungen — `entschluessle` faende
# irgendeine Kodierung, die nie scheitert (cp1252 nimmt jedes Byte an), und
# der Filter arbeitete auf Binaermuell. Ein leerer Befund saehe dann aus wie
# «nichts gefunden» und hiesse «nichts gelesen».
ALTE_WORDENDUNGEN = {".doc", ".dot"}
# Dasselbe fuer Excel und PowerPoint: Endung -> das neue Format.
ALTE_BUEROENDUNGEN = {".xls": ".xlsx", ".ppt": ".pptx"}

ALLE = (TEXTENDUNGEN | MAILENDUNGEN | PDFENDUNGEN | DOCXENDUNGEN
        | SAMMELENDUNGEN | XLSXENDUNGEN | PPTXENDUNGEN | ODFENDUNGEN
        | BILDENDUNGEN)

# Reihenfolge zaehlt: utf-8-sig vor utf-8, sonst bleibt die Byte-Order-Mark als
# unsichtbares Zeichen am Textanfang stehen und verschiebt alle Offsets um eins.
KODIERUNGEN = ("utf-8-sig", "utf-8", "cp1252", "iso-8859-1")


@dataclass
class Dokument:
    text: str
    kennung: str          # eindeutiger Name, auch bei Mails aus einer mbox
    format: str           # text | eml | msg | pdf | mbox | docx | xlsx | xlsm | pptx | odt | ods | odp | bild
    hinweise: list[Hinweis]  # was beim Lesen aufgefallen ist, s. `core.hinweise`


# ---------------------------------------------------------------------------
# Text
# ---------------------------------------------------------------------------

# Zeichensaetze, die eine Datei fuer sich angeben darf. `punycode` rechnet in
# Python quadratisch: 8 MB davon hielten den Dienst ueber eine Stunde auf.
# `undefined` und `idna` werfen Fehler, die niemand erwartet (Durchsicht 25.12.2026).
_ZEICHENSATZ = re.compile(r"(?:utf|ucs|iso|(?:us-)?ascii|windows|cp|latin|mac|x-mac|koi8|shift|sjis|ms|euc|gb|hz|big5|tis|"
                          r"johab|ks_?c)[\w.:-]*|l\d+", re.I)


def zeichensatz_erlaubt(name: str) -> bool:
    """Darf mit diesem angegebenen Zeichensatz gelesen werden?"""
    return _ZEICHENSATZ.fullmatch(name) is not None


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
    pre section table tbody td tfoot th thead tr ul button details dialog legend
    menu optgroup option select summary textarea""".split())
_HTML_BEKANNT = _HTML_BLOCK | frozenset("""a abbr b bdi bdo big body caption center
    cite code col colgroup data del dfn em font head html i img input ins kbd
    label link mark meta o:p q s samp small span strike strong sub sup time
    title tt u var wbr applet area audio base canvas circle clippath datalist defs
    ellipse embed frame frameset g hgroup iframe line lineargradient map math meter
    noscript object output param path picture polygon polyline progress radialgradient
    rect rp rt ruby search slot source stop strike svg symbol text track tspan use
    video""".split())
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


