"""Bueropakete: ZIP mit XML darin, gehaertet gelesen (seit 2.10.0, S14).

Teil von `core/dokumente/`. Gemeinsam fuer Excel (`xlsx.py`), PowerPoint
(`pptx.py`), OpenDocument (`odf.py`) und seit 3.0.0 auch Word (`docx.py`,
`docx_maske.py`). Die Grenzen sind dieselben, die der
Word-Leser in `docx.py` ueber ein Jahr Gegenpruefungen gesammelt hat; hier
stehen sie einmal statt je Format:

- doppelte Teilnamen (auch in anderer Schreibweise) sind ein Abbruch, weil
  `zipfile` den letzten liest und Office den ersten;
- vor dem Auspacken die angekuendigte Groesse, beim Auspacken eine harte
  Grenze in Stuecken von 1 MB, weil die Ankuendigung im ZIP selbst steht;
- eine Grenze ueber ALLE Teile eines Pakets, sonst laesst sich die
  Teilgrenze mit hundert Blaettern umgehen;
- keine DTD, keine Entities (Milliarden-Lacher, gemessen in `docx.py`);
- Wandern durch den Baum ohne Rekursion, mit Tiefengrenze.

⚠️ Keine neue Abhaengigkeit, wie bei Word: `zipfile` und `xml.etree` aus der
Standardbibliothek. Gelesen wird im eigenen Prozess (`leser.py`).
"""

from __future__ import annotations

import io
import re
import zipfile
import zlib
from collections.abc import Iterator
from typing import Any

from core.hinweise import Abbruch

# Was ein Teil und was das ganze Paket ausgepackt hoechstens wiegen darf.
# Dieselbe Zahl wie bei Word (`DOCX_HOECHSTENS`): sie trifft keine echte
# Datei und liegt weit unter dem, was ein praepariertes ZIP verspricht.
# Steuercodes in Kopf- und Fusszeilen der Excel-Blaetter: Schrift
# (`&"Arial,Fett"`), Groesse (`&12`), Farbe (`&KFF0000` oder Thema
# `&K01+000`, seit 3.0.0: vorher blieben die Ziffern am Wert kleben, und
# «FF0000Hans» hatte vor «Hans» keine Wortgrenze, Gegenlese R1) und
# jedes andere `&x`. Eine Quelle fuer Lesen, Ersetzen und Nachlese.
KOPFCODE = re.compile(r'&"[^"]*"|&K(?:[0-9A-Fa-f]{6}|\d\d[+-]\d{3})|&\d+|&.', re.S)
KOPF_ELEMENTE = frozenset({"oddHeader", "evenHeader", "firstHeader",
                           "oddFooter", "evenFooter", "firstFooter"})


def kopf_getarnt(text: str) -> str:
    """Steuercodes zu Leerzeichen gleicher Laenge: Stellen bleiben gleich,
    und vor dem ersten Wort liegt eine Wortgrenze."""
    return KOPFCODE.sub(lambda m: " " * len(m.group()), text)


HOECHSTENS = 64 * 1_000_000
# Bilder und andere Teile ohne XML zaehlen fuer sich: sie werden nicht zu einem
# Baum, und eine Praesentation mit Fotos wiegt so viel wie ihr Upload.
BILDER_HOECHSTENS = 200 * 1_000_000
TIEFE = 200
STUECK = 1 << 20

_DTD = re.compile(rb"<!DOCTYPE|<!ENTITY", re.IGNORECASE)
# Excel schreibt in VML `<br>` wie in HTML, ohne Schluss.
_VML_BR = re.compile(rb"<br\s*>", re.IGNORECASE)


def vml_lesbar(roh: bytes) -> bytes:
    """Ein VML-Teil als XML: `<br>` wird `<br/>`. Was danach nicht lesbar
    ist, bricht beim Lesen ab, wie jeder andere Teil."""
    return _VML_BR.sub(b"<br/>", roh)
_ZIPFEHLER = (zipfile.BadZipFile, RuntimeError, zlib.error,
              NotImplementedError, EOFError, ValueError)


def lokal(tag: Any) -> str:
    """Der Name ohne Namensraum. Transitional und Strict Open XML (und die
    ODF-Fassungen) tragen verschiedene Namensraeume fuer dieselben Elemente;
    gelesen wird nach dem lokalen Namen, sonst faellt eine Fassung still weg
    (bei Word fand der Leser in Strict kein `w:body`, Gegenpruefung 28.11.2026)."""
    return tag.rsplit("}", 1)[-1] if isinstance(tag, str) else ""


def attr(e: Any, name: str) -> str | None:
    """Ein Attribut nach lokalem Namen, gleich unter welchem Namensraum."""
    for k, v in e.attrib.items():
        if lokal(k) == name:
            return str(v)
    return None


def rid(e: Any) -> str:
    """Die Beziehungskennung `r:id`. Nur mit Namensraum: `p:sldId` traegt
    daneben ein eigenes `id="256"`, und nach lokalem Namen allein gewann
    das falsche (die Folien fehlten alle)."""
    for k, v in e.attrib.items():
        if isinstance(k, str) and k.startswith("{") and lokal(k) == "id":
            return str(v)
    return ""


def zu_tief() -> Abbruch:
    return Abbruch(f"Die Datei ist tiefer als {TIEFE} Ebenen verschachtelt",
                   schluessel="buero_tief", tiefe=TIEFE)


def zu_gross(anzeige: str, grenze: int | None = None) -> Abbruch:
    grenze = HOECHSTENS if grenze is None else grenze
    return Abbruch(
        f"Ausgepackt groesser als {grenze // 1_000_000} MB: {anzeige}\n"
        f"  Eine Datei dieser Groesse gibt es nicht; ein ZIP, das es "
        f"behauptet, schon.",
        schluessel="buero_zu_gross", hoechstens=grenze // 1_000_000)


def unten(e: Any, weg: set[str] = frozenset()) -> Iterator[tuple[Any, int]]:  # type: ignore[assignment]
    """Alle Nachfahren in Dokumentreihenfolge, ohne Rekursion, mit Tiefe.

    In Elemente, deren lokaler Name in `weg` steht, wird nicht hinabgestiegen
    (sie selbst kommen noch). `Fallback` von `mc:AlternateContent` wird
    immer uebersprungen, sonst stuende der Text doppelt da.
    """
    stapel = [(k, 1) for k in reversed(list(e))]
    while stapel:
        k, tiefe = stapel.pop()
        if tiefe > TIEFE:
            raise zu_tief()
        name = lokal(k.tag)
        if name == "Fallback":
            continue
        yield k, tiefe
        if name not in weg:
            stapel.extend((c, tiefe + 1) for c in reversed(list(k)))


# Teile ohne XML, die jede Office-Datei haben darf, ohne dass ein Leser etwas
# verpasst: Bilder (gelesen von der Texterkennung), Schriften, Druckereinstellungen,
# Zwischenspeicher der Anzeige.
_OHNE_INHALT = (".png", ".jpg", ".jpeg", ".gif", ".bmp", ".tif", ".tiff", ".emf", ".wmf",
                ".svg", ".svm", ".wdp", ".webp", ".ico", ".odttf", ".fntdata", ".ttf",
                ".otf", ".sigs")
_OHNE_INHALT_IN = ("xl/printersettings/", "ppt/printersettings/", "word/printersettings/",
                   "configurations2/", "thumbnails/")


class Paket:
    """Ein Bueropaket im Speicher. Jeder Teil wird hoechstens einmal gelesen,
    und alle zusammen bleiben unter `HOECHSTENS`, Teile ohne XML unter
    `BILDER_HOECHSTENS`."""

    def __init__(self, roh: bytes, anzeige: str, art: str) -> None:
        self.anzeige = anzeige
        self.art = art
        self.gelesen = {True: 0, False: 0}      # XML und der Rest
        if roh[:8] == bytes.fromhex("d0cf11e0a1b11ae1"):
            # Ein OLE2-Verbund mit Office-Endung ist eine mit Passwort
            # geschuetzte Datei (Office legt die verschluesselte Fassung so
            # ab) oder das alte Binaerformat unter neuem Namen.
            raise Abbruch(
                f"Passwortgeschuetzt oder altes Format: {anzeige}\n"
                f"  Ohne Passwort oder im neuen Format speichern.",
                schluessel="buero_verschluesselt", format=art)
        try:
            self._z = zipfile.ZipFile(io.BytesIO(roh))
            self.namen = self._z.namelist()
        except _ZIPFEHLER:
            raise self.kaputt() from None
        klein = [n.lower() for n in self.namen]
        doppelt = sorted({n for n in klein if klein.count(n) > 1})
        if doppelt:
            raise Abbruch(f"{doppelt[0]} steht zweimal im ZIP: {anzeige}",
                          schluessel="buero_kaputt", format=art)
        self._echt = dict(zip(klein, self.namen, strict=True))

    def kaputt(self) -> Abbruch:
        return Abbruch(f"Keine lesbare {self.art}-Datei: {self.anzeige}",
                       schluessel="buero_kaputt", format=self.art)

    def da(self, *vorne: str) -> bool:
        """Liegt ein Teil unter einem dieser Anfaenge? Ohne Schreibweise."""
        return any(n.startswith(vorne) for n in self._echt)

    def namen_unter(self, vorne: str) -> list[str]:
        """Die Teile unter einem Anfang, ohne Schreibweise."""
        return [n for n in self._echt if n.startswith(vorne.lower())]

    def fremde(self) -> list[str]:
        """Teile, die kein Leser kennt (`word/notiz.txt`, `extra/daten.json`,
        eingebettete Dateien). Alles ausser XML und den oben genannten, statt
        einer Liste bekannter Orte (Gemini G3, 23.12.2026)."""
        return [echt for klein, echt in self._echt.items()
                if not klein.endswith((".xml", ".rels", ".vml", "/", *_OHNE_INHALT))
                and klein not in ("mimetype", "layout-cache")
                and not klein.startswith(_OHNE_INHALT_IN)]

    def hat(self, teil: str) -> bool:
        return teil.lower() in self._echt

    def bytes(self, teil: str) -> bytes:
        """Ein Teil ausgepackt, mit Grenze je Teil und fuer das Paket."""
        echt = self._echt.get(teil.lower())
        if echt is None:
            raise KeyError(teil)
        xml = echt.lower().endswith((".xml", ".rels", ".vml", ".svg"))
        grenze = HOECHSTENS if xml else BILDER_HOECHSTENS
        try:
            if self._z.getinfo(echt).file_size > grenze - self.gelesen[xml]:
                raise zu_gross(self.anzeige, grenze)
            stuecke: list[bytes] = []
            with self._z.open(echt) as strom:
                while True:
                    s = strom.read(STUECK)
                    if not s:
                        break
                    self.gelesen[xml] += len(s)
                    if self.gelesen[xml] > grenze:
                        raise zu_gross(self.anzeige, grenze)
                    stuecke.append(s)
        except _ZIPFEHLER:
            raise self.kaputt() from None
        return b"".join(stuecke)

    def xml(self, teil: str, vml: bool = False) -> Any:
        """Ein Teil als XML-Baum. Keine DTD, keine Entities."""
        import xml.etree.ElementTree as ET
        roh = self.bytes(teil)
        if vml:
            roh = vml_lesbar(roh)
        # Ohne Nullbytes gesucht: in UTF-16 steht `<!DOCTYPE` nicht als diese
        # Bytefolge da, Expat liest es trotzdem (siehe `docx.py`).
        if _DTD.search(roh.replace(b"\0", b"")):
            raise Abbruch(f"{teil} erklaert eine DTD: {self.anzeige}",
                          schluessel="buero_dtd", format=self.art)
        try:
            return ET.fromstring(roh)  # noqa: S314 (DTD und Entities oben abgewiesen)
        except (ET.ParseError, ValueError, LookupError):
            raise Abbruch(f"{teil} ist kein lesbares XML: {self.anzeige}",
                          schluessel="buero_xml", format=self.art) from None

    def xml_oder_nichts(self, teil: str) -> Any:
        return self.xml(teil) if self.hat(teil) else None

    def beziehungen(self, teil: str) -> dict[str, tuple[str, str, bool]]:
        """Die Beziehungen eines OOXML-Teils: Kennung -> (Typ, Ziel, extern).

        Das Ziel ist zum Paket aufgeloest (`../slides/slide1.xml` neben
        `ppt/presentation.xml` wird `ppt/slides/slide1.xml`).
        """
        ordner, _, name = teil.rpartition("/")
        rels = f"{ordner}/_rels/{name}.rels" if ordner else f"_rels/{name}.rels"
        wurzel = self.xml_oder_nichts(rels)
        aus: dict[str, tuple[str, str, bool]] = {}
        if wurzel is None:
            return aus
        for r, _t in unten(wurzel):
            if lokal(r.tag) != "Relationship":
                continue
            ziel = attr(r, "Target") or ""
            extern = (attr(r, "TargetMode") or "").lower() == "external"
            if not extern:
                ziel = aufloesen(ordner, ziel)
            aus[attr(r, "Id") or ""] = ((attr(r, "Type") or "").rsplit("/", 1)[-1],
                                        ziel, extern)
        return aus


def aufloesen(ordner: str, ziel: str) -> str:
    """Ein relatives Ziel zum Paketpfad; ein absolutes (`/xl/...`) bleibt."""
    if ziel.startswith("/"):
        teile: list[str] = []
        ziel = ziel[1:]
    else:
        teile = [t for t in ordner.split("/") if t]
    for t in ziel.split("/"):
        if t == "..":
            if teile:
                teile.pop()
        elif t and t != ".":
            teile.append(t)
    return "/".join(teile)


def _vml_sammle(e: Any, stueck: list[str], tiefe: int = 0) -> None:
    """Text, Kinder und `tail` in Lesereihenfolge; `br` als Leerzeichen."""
    if tiefe > 200:
        raise zu_tief()
    if lokal(e.tag) == "br":
        stueck.append(" ")
    stueck.append(e.text or "")
    for k in e:
        _vml_sammle(k, stueck, tiefe + 1)
        stueck.append(k.tail or "")


def vml_texte(wurzel: Any) -> list[str]:
    """Der Text der Textfelder einer alten Zeichnung (VML: Formularfelder,
    Beschriftungen), je Feld eine Zeile, Umbrueche als Leerzeichen."""
    aus: list[str] = []
    for tb, _t in unten(wurzel):
        if lokal(tb.tag) != "textbox":
            continue
        stueck: list[str] = []
        _vml_sammle(tb, stueck)
        text = " ".join("".join(stueck).split())
        if text:
            aus.append(text)
    return aus


def ooxml_text(e: Any) -> str:
    """Der Text eines DrawingML-Textkoerpers (`a:txBody`): je `a:p` eine
    Zeile, Laeufe zusammengezogen, `a:br` als Zeilenumbruch."""
    zeilen: list[str] = []
    for p, _t in unten(e):
        if lokal(p.tag) != "p":
            continue
        stueck: list[str] = []
        for k, _t2 in unten(p):
            n = lokal(k.tag)
            if n == "t" and k.text:
                stueck.append(k.text)
            elif n == "br":
                stueck.append("\n")
            elif n == "tab":
                stueck.append("\t")
        zeilen.append("".join(stueck))
    return "\n".join(zeilen)


class Tabellenform:
    """Zeilen eines Tabellenblatts als «Bezeichnung: Wert», wenn die erste
    Zeile eine Kopfzeile ist (seit 2.10.0, S14, Entscheid 9.12.2026).

    Gemessen in der App: in einer kleinen Tabelle mit Namen, die auch Woerter
    sind («Muster», «Beispiel»), blieb ein Nachname stehen und einer wurde zum
    Funktionstitel. Als «Name: Muster» wurde alles maskiert, auch eine
    AHV-Nummer mit falscher Pruefziffer. Das Etikett steht so neben jedem Wert,
    wie in einem Formular, und die Anker der Muster greifen.

    Eine Kopfzeile ist die erste Zeile mit Inhalt, wenn sie mindestens DREI
    Zellen hat, jede ohne Ziffer, hoechstens 40 Zeichen lang und keine doppelt.
    Sonst bleibt die Tabelle, wie sie ist: Zellen mit Tabulator.

    ⚠️ Drei und nicht zwei: ein Formular in zwei Spalten beginnt oft mit
    «Name | Hans Muster». Als Kopfzeile genommen, stuende der Name danach als
    Bezeichnung vor jedem Wert («Hans Muster: 15.03.2023»). Ein Formular
    traegt das Etikett ohnehin schon neben dem Wert.
    """

    def __init__(self) -> None:
        self.kopf: list[str] | None = None
        self.erste = True
        self.daten = False

    @staticmethod
    def ist_kopf(zellen: list[str]) -> bool:
        werte = [z for z in zellen if z]
        return (len(werte) >= 3 and len(set(werte)) == len(werte)
                and all(len(z) <= 40 and not any(c.isdigit() for c in z)
                        for z in werte))

    def zeile(self, zellen: list[str]) -> str | None:
        """Die Zeile als Text, oder None fuer die Kopfzeile selbst."""
        if self.erste:
            self.erste = False
            if self.ist_kopf(zellen):
                self.kopf = zellen
                return None
        self.daten = True
        if self.kopf is None:
            return "\t".join(zellen)
        kopf = self.kopf
        return "\t".join(f"{kopf[i]}: {wert}" if i < len(kopf) and kopf[i] else wert
                         for i, wert in enumerate(zellen) if wert)

    def rest(self) -> list[str]:
        """Eine Kopfzeile ohne Daten darunter kommt doch noch als Zeile."""
        if self.kopf is not None and not self.daten:
            return ["\t".join(self.kopf)]
        return []
