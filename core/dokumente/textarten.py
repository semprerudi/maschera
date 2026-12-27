"""Dateien, die Text sind und ihn doch nicht so zeigen (seit 3.5.0).

RTF, HTML, XML, JSON, Kalender und Kontakte schreiben Umlaute und Umbrueche
als Zeichenfolgen: `M\\'fcller`, `M&uuml;ller`, `M\\u00fcller`. Als blosser Text
gelesen bliebe ein solcher Name stehen, weil ihn weder Muster noch Modell
erkennt. Diese Datei macht daraus lesbaren Text; fuer HTML gibt es
`gemeinsam.html_zu_text`.
"""

from __future__ import annotations

import quopri
import re
from html.entities import html5

from core.dokumente.gemeinsam import entschluessle, html_zu_text, zeichensatz_erlaubt

RTF_KOPF = b"{\\rtf"

# Gruppen ohne lesbaren Text. Alles mit `\\*` davor faellt ohnehin weg, ausser
# es steht in `_RTF_TROTZDEM`: Textfelder und Kommentare liest der Mensch.
_RTF_STUMM = frozenset("""fonttbl colortbl stylesheet info pict object objdata themedata
    colorschememapping datastore latentstyles listtable listoverridetable rsidtbl generator
    xmlnstbl sp fldtype filetbl revtbl pnseclvl nonshppict atnid atrfstart atrfend atnref
    atndate atnparent atnicn bkmkstart bkmkend""".split())
_RTF_TROTZDEM = frozenset("shpinst shptxt do dptxbxtext annotation atnauthor nesttableprops".split())
_RTF_ZEICHEN = {
    "par": "\n", "line": "\n", "row": "\n", "nestrow": "\n", "sect": "\n", "page": "\n", "column": "\n",
    "cell": "\t", "nestcell": "\t", "tab": "\t", "emdash": "\u2014", "endash": "\u2013", "bullet": "\u2022",
    "lquote": "\u2018", "rquote": "\u2019", "ldblquote": "\u201c", "rdblquote": "\u201d",
    "emspace": " ", "enspace": " ", "qmspace": " "}
# Diese Gruppen beginnen auf einer eigenen Zeile, sonst klebte die Kopfzeile am Text.
_RTF_ZEILE = frozenset("header headerl headerr headerf footer footerl footerr footerf footnote annotation shptxt dptxbxtext".split())
_RTF_ZEICHENSATZ = {0: "cp1252", 77: "mac_roman", 128: "cp932", 129: "cp949", 134: "gbk", 136: "big5",
                    161: "cp1253", 162: "cp1254", 163: "cp1258", 177: "cp1255", 178: "cp1256",
                    186: "cp1257", 204: "cp1251", 222: "cp874", 238: "cp1250"}
_RTF_STUECK = re.compile(
    r"\\([A-Za-z]{1,32})(-?\d{1,10})?[ ]?|\\'([0-9A-Fa-f]{2})|\\([\s\S])|([{}])|[\r\n]+|([^\\{}\r\n]+)")


def _kodierung(seite: int) -> str:
    name = f"cp{seite}" if seite != 65001 else "utf-8"
    try:
        b"a".decode(name)
    except LookupError:
        return "cp1252"
    return name


def rtf_zu_text(roh: bytes) -> str:
    """Der sichtbare Text eines RTF, mit Kopfzeilen, Fussnoten, Textfeldern und Kommentaren."""
    quelle = roh.decode("latin-1")
    aus: list[str] = []
    bytesfolge = bytearray()
    grund, satz = "cp1252", ""
    schriften: dict[int, str] = {}
    schrift = -1                      # welche Schrift der Tabelle gerade beschrieben wird
    # Je Gruppe: stumm, Zahl der Ersatzzeichen nach \u, Kodierung, in der Schrifttabelle, Feldbefehl
    stand: tuple[bool, int, str, bool, bool] = (False, 1, "", False, False)
    stapel: list[tuple[bool, int, str, bool, bool]] = []
    feld: list[str] = []
    stern = False
    ueber = 0
    i = 0

    def leeren() -> None:
        if bytesfolge:
            aus.append(bytes(bytesfolge).decode(satz or grund, errors="replace"))
            bytesfolge.clear()

    while i < len(quelle):
        m = _RTF_STUECK.match(quelle, i)
        if m is None:                 # ein einzelner Rueckstrich am Ende
            break
        i = m.end()
        wort, zahl, hexa, zeichen, klammer, text = m.groups()
        stumm, uc, satz, tabelle, befehl = stand
        if klammer:
            leeren()
            ueber = 0
            stern = False
            if klammer == "{":
                stapel.append(stand)
            elif stapel:
                if befehl and not stapel[-1][4]:
                    ziel = re.search(r'HYPERLINK\s+"((?:mailto|tel):[^"]+)"', "".join(feld), re.I)
                    if ziel:
                        from urllib.parse import unquote
                        aus.append(re.sub(r"[?&]", " ", unquote(ziel[1].split(":", 1)[1])) + " ")
                    feld.clear()
                stand = stapel.pop()
            continue
        if wort:
            if wort == "bin":
                i += max(0, int(zahl or 0))
                continue
            if ueber:
                ueber -= 1
                continue
            if wort == "u" and zahl:
                leeren()
                if not stumm:
                    aus.append(chr(int(zahl) % 65536))
                ueber = uc
                continue
            leeren()
            if wort == "uc":
                uc = max(0, int(zahl or 1))
            elif wort == "ansicpg":
                grund = _kodierung(int(zahl or 1252))
            elif wort == "mac":
                grund = "mac_roman"
            elif wort in ("pc", "pca"):
                grund = "cp437" if wort == "pc" else "cp850"
            elif wort == "f" and zahl:
                if tabelle:
                    schrift = int(zahl)
                else:
                    satz = schriften.get(int(zahl), "")
            elif wort == "fcharset" and tabelle:
                if int(zahl or 0) in _RTF_ZEICHENSATZ and int(zahl or 0):
                    schriften[schrift] = _RTF_ZEICHENSATZ[int(zahl or 0)]
            elif wort == "plain":
                satz = ""
            elif wort == "fldinst":
                stumm = befehl = True
            elif wort in _RTF_STUMM or (stern and wort not in _RTF_TROTZDEM):
                stumm, tabelle = True, tabelle or wort == "fonttbl"
            elif wort in _RTF_ZEILE:
                # Ein Textfeld liegt in einer stummen Umgebung und ist doch Text.
                stumm = stumm and wort not in ("shptxt", "dptxbxtext")
                if not stumm:
                    aus.append("\n")
            elif not stumm and wort in _RTF_ZEICHEN:
                aus.append(_RTF_ZEICHEN[wort])
            stern = False
            stand = (stumm, uc, satz, tabelle, befehl)
            continue
        if zeichen == "*":
            stern = True
            continue
        if hexa:
            if ueber:
                ueber -= 1
            elif not stumm:
                bytesfolge.append(int(hexa, 16))
            continue
        if zeichen:
            if ueber:
                ueber -= 1
                continue
            leeren()
            if not stumm:
                aus.append({"~": " ", "_": "-", "-": "", "\n": "\n", "\r": "\n", ":": "", "|": ""}.get(zeichen, zeichen))
            continue
        if text:
            if ueber:
                weg = min(ueber, len(text))
                ueber -= weg
                text = text[weg:]
            if befehl:
                feld.append(text)
            elif text and not stumm:
                # Das zweite Byte eines ostasiatischen Zeichens kann ein Buchstabe sein.
                bytesfolge += text.encode("latin-1")
    leeren()
    ganz = "".join(aus).encode("utf-16-le", "surrogatepass").decode("utf-16-le", errors="replace")
    ganz = re.sub(r"[ \t]+\n", "\n", ganz.replace("\x00", ""))
    return re.sub(r"\n{3,}", "\n\n", ganz).strip()


_JSON_FLUCHT = re.compile(r"(\\\\)|((?:\\u[0-9A-Fa-f]{4})+)")


def json_lesbar(text: str) -> str:
    """`M\\u00fcller` wird `Müller`; es bleibt gueltiges JSON.

    Steuerzeichen, Anfuehrungszeichen und Rueckstrich bleiben geschrieben,
    wie sie sind, und eine halbe Ersatzfolge auch.
    """
    def ein(m: re.Match[str]) -> str:
        if m[1]:
            return m[0]
        einheiten = [int(x, 16) for x in m[0].split("\\u")[1:]]
        roh = b"".join(e.to_bytes(2, "little") for e in einheiten)
        try:
            zeichen = roh.decode("utf-16-le")
        except UnicodeDecodeError:
            return m[0]
        return "".join(z if z >= "\u00a0" and z not in "\u2028\u2029" or z.isalnum() or z in "@.-_+&'<> "
                       else f"\\u{ord(z):04x}" for z in zeichen)
    return _JSON_FLUCHT.sub(ein, text)


_XML_FLUCHT = re.compile(r"&(?:#(\d{1,7})|#[xX]([0-9A-Fa-f]{1,6})|([A-Za-z]{2,31}));")


def xml_lesbar(text: str) -> str:
    """Buchstaben, die als `&#252;` oder `&uuml;` dastehen. `&lt;`, `&amp;` und Anfuehrungszeichen bleiben."""
    def ein(m: re.Match[str]) -> str:
        if m[3]:
            z = html5.get(m[3] + ";", "")
        else:
            n = int(m[1]) if m[1] else int(m[2], 16)
            z = chr(n) if 32 <= n < 0x110000 and not 0xD800 <= n < 0xE000 else ""
        return z if z and z not in ("<", ">", "&", '"', "'") else m[0]
    return _XML_FLUCHT.sub(ein, text)


def karte_lesbar(text: str) -> str:
    """Kalender (`.ics`) und Kontakt (`.vcf`): umbrochene Zeilen zusammen, `=C3=BC` als Buchstabe.

    Nach 75 Zeichen bricht das Format um und rueckt die Folgezeile ein, auch
    mitten in einem Namen. Die Adresse eines Kontakts wird eine gewoehnliche Zeile.
    """
    text = text.replace("\r\n", "\n")
    aus = []
    zeilen = iter(re.sub(r"\n[ \t]", "", text).split("\n"))
    for z in zeilen:
        kopf, trenner, wert = z.partition(":")
        if (re.match(r"(?:item\d+\.)?(?:PHOTO|LOGO|SOUND|KEY|ATTACH)\b", kopf, re.I)
                and (re.search(r";(?:ENCODING=)?B(?:ASE64)?\b", kopf, re.I) or wert.lower().startswith("data:"))):
            aus.append(f"{kopf.split(';')[0]}: …")
            # vCard 2.1 rueckt nicht ein und endet mit einer Leerzeile.
            z = next((n for n in zeilen if n and ":" in n), "")
            if not z:
                break
            kopf, trenner, wert = z.partition(":")
        if trenner and re.search(r";(?:ENCODING=)?QUOTED-PRINTABLE\b", kopf, re.I):
            stuecke = []                # nicht aneinanderhaengen: das kostete je Zeile den ganzen Text
            while wert.endswith("="):
                stuecke.append(wert[:-1])
                wert = next(zeilen, "")
            wert = "".join([*stuecke, wert])
            satz = re.search(r"CHARSET=([\w-]+)", kopf, re.I)
            roh = quopri.decodestring(wert.encode("utf-8", "replace"))
            try:
                wert = roh.decode(satz[1] if satz and zeichensatz_erlaubt(satz[1]) else "utf-8")
            except (LookupError, UnicodeDecodeError):
                wert = roh.decode("cp1252", errors="replace")
            kopf = re.sub(r";(?:ENCODING=)?QUOTED-PRINTABLE|;CHARSET=[\w-]+", "", kopf, flags=re.I)
            wert = wert.replace("\r\n", "\\n").replace("\n", "\\n")
            z = f"{kopf}:{wert}"
        if re.fullmatch(r"(?:item\d+\.)?ADR(?:;[^:]*)?", kopf, re.I) and wert.count(";") >= 6:
            # Sieben Felder, meist drei davon leer: zwischen «;;;» erkennt das
            # Modell den Ort nur in zwei von drei Faellen (gemessen 25.12.2026).
            f = [x.strip().replace("\\,", ",").replace("\\n", ", ") for x in re.split(r"(?<!\\);", wert)]
            z = f"{kopf}:" + ", ".join(x for x in (*f[:3], f"{f[5]} {f[3]}".strip(), f[4], *f[6:]) if x)
        aus.append(z)
    return "\n".join(aus)


def html_aus_bytes(roh: bytes) -> str:
    """HTML zu Text, in der Kodierung, die es selbst nennt, wenn es kein UTF-8 ist."""
    text, kodierung = entschluessle(roh)
    if not kodierung.startswith("utf"):
        satz = re.search(rb"<meta[^>]{0,200}charset\s*=\s*[\"']?([\w-]{2,20})", roh[:4096], re.I)
        if satz and zeichensatz_erlaubt(satz[1].decode("ascii", "replace")):
            try:
                text = roh.decode(satz[1].decode("ascii"))
            except (LookupError, UnicodeDecodeError):
                pass
    return html_zu_text(text)


# Womit das Woerterbuch der RTF-Kompression in Outlook beginnt (MS-OXRTFCP 2.1.2.1).
_LZFU_ANFANG = (b"{\\rtf1\\ansi\\mac\\deff0\\deftab720{\\fonttbl;}{\\f0\\fnil \\froman \\fswiss "
                b"\\fmodern \\fscript \\fdecor MS Sans SerifSymbolArialTimes New RomanCourier"
                b"{\\colortbl\\red0\\green0\\blue0\r\n\\par \\pard\\plain\\f0\\fs20\\b\\i\\u\\tab\\tx")
_LZFU_HOECHSTENS = 64 * 1024 * 1024


def rtf_auspacken(roh: bytes) -> bytes:
    """Der RTF-Rumpf einer `.msg` (Eigenschaft 1009), wie Outlook ihn packt. Leer, wenn er kaputt ist."""
    if len(roh) < 16:
        return b""
    laenge = int.from_bytes(roh[4:8], "little")
    if roh[8:12] == b"MELA":
        return roh[16:16 + laenge]
    if roh[8:12] != b"LZFu" or laenge > _LZFU_HOECHSTENS:
        return b""
    ring = bytearray(_LZFU_ANFANG.ljust(4096, b"\0"))
    platz, aus, i = len(_LZFU_ANFANG), bytearray(), 16
    while i < len(roh) and len(aus) < laenge:
        zeichen = roh[i]
        i += 1
        for bit in range(8):
            if not zeichen >> bit & 1:
                stueck = roh[i:i + 1]
                i += 1
            else:
                if i + 2 > len(roh):
                    return bytes(aus[:laenge])
                wo, wieviel = roh[i] << 4 | roh[i + 1] >> 4, (roh[i + 1] & 15) + 2
                i += 2
                if wo == platz:         # so endet der Strom
                    return bytes(aus[:laenge])
                for k in range(wieviel):
                    # Byte fuer Byte: ein Verweis darf in das zeigen, was er selbst schreibt.
                    b = ring[(wo + k) % 4096]
                    ring[(platz + k) % 4096] = b
                    aus.append(b)
                platz = (platz + wieviel) % 4096
                continue
            if not stueck:
                return bytes(aus[:laenge])
            ring[platz] = stueck[0]
            platz = (platz + 1) % 4096
            aus += stueck
    return bytes(aus[:laenge])


def lesbar(roh: bytes, text: str, endung: str) -> str:
    """Der Text einer Datei nach ihrer Endung; ohne eigene Regel unveraendert."""
    if roh.startswith(RTF_KOPF):
        return rtf_zu_text(roh)
    if endung in (".html", ".htm"):
        return html_aus_bytes(roh)
    if endung == ".json":
        return json_lesbar(text)
    if endung == ".xml":
        return xml_lesbar(text)
    if endung in (".ics", ".vcf"):
        return karte_lesbar(text)
    return text
