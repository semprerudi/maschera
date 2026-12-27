"""Excel (.xlsx, .xlsm): Blaetter zeilenweise zu Text (seit 2.10.0, S14).

Teil von `core/dokumente/`. Gelesen mit dem gehaerteten Paketleser
(`paket.py`), im eigenen Prozess (`leser.py`).

Was hier entschieden ist:

- Je Blatt eine Ueberschrift `## <Blattname>`, darunter je Zeile die Zellen
  mit Tabulator getrennt. Ist die erste Zeile eine Kopfzeile, steht jeder
  Wert als «Bezeichnung: Wert» da (`paket.Tabellenform`).
- **Ausgeblendete Blaetter, Zeilen und Spalten werden mitgelesen** und
  gezaehlt. Dort steht oft genau, was beim Weitergeben uebersehen wird.
- **Ein Datum steht in Excel als Zahl** (18.03.1964 ist 23454). Ist die
  Zelle als Datum formatiert, wird daraus `18.03.1964`; sonst erkennt weder
  Muster noch Modell ein Geburtsdatum darin.
- Gelesen wird der gespeicherte Wert, nicht die Formel. Er ist, was Excel
  anzeigt.
- Textfelder und Formen auf einem Blatt kommen nach dessen Zellen.
- Kommentare, Links, Diagramme und Pivot-Tabellen kommen ans Ende
  (`nebentexte.py`).
"""

from __future__ import annotations

import re
from datetime import date, datetime, timedelta
from typing import Any

from core.dokumente import nebentexte, ocr
from core.dokumente.gemeinsam import GELEERT, TEIL_NAMEN
from core.dokumente.paket import (HOECHSTENS, KOPFCODE, Paket, Tabellenform, attr, lokal,
                                  ooxml_text, rid, unten, vml_texte, zu_gross)
from core.hinweise import Abbruch, Hinweis, hinweis

# Die eingebauten Zahlformate, die ein Datum oder eine Zeit zeigen
# (ECMA-376 Teil 1, 18.8.30). 18 bis 21 und 45 bis 47 sind nur Zeit.
_DATUM_EINGEBAUT = set(range(14, 18)) | {22} | set(range(27, 37)) | set(range(50, 59))
_ZEIT_EINGEBAUT = set(range(18, 22)) | set(range(45, 48))
# Excel kennt Tage bis zum 31.12.9999.
_LETZTER_TAG = 2958465
_SPALTE = re.compile(r"^([A-Za-z]{1,3})")


def _format_art(code: str) -> tuple[bool, bool]:
    """(Datum, Zeit) eines eigenen Zahlformats. Text in Anfuehrungszeichen,
    maskierte Zeichen und Farben in Klammern zaehlen nicht."""
    rein = re.sub(r'"[^"]*"|\\.|_.|\*.', "", code)
    zeit_klammer = bool(re.search(r"\[(h+|m+|s+)\]", rein, re.I))
    rein = re.sub(r"\[[^\]]*\]", "", rein).lower()
    zeit = zeit_klammer or "h" in rein or "s" in rein
    datum = "d" in rein or "y" in rein or ("m" in rein and not zeit)
    return datum, zeit


def _datum_text(zahl: float, datum: bool, zeit: bool, mit_sekunden: bool,
                basis1904: bool) -> str | None:
    if zahl < 0 or zahl > _LETZTER_TAG:
        return None
    if basis1904:
        start = date(1904, 1, 1)
    else:
        # Excel haelt 1900 faelschlich fuer ein Schaltjahr (Tag 60 ist der
        # 29.2.1900). Bis Tag 59 liegt der Anfang deshalb einen Tag spaeter.
        start = date(1899, 12, 31) if zahl < 60 else date(1899, 12, 30)
    tage = int(zahl)
    sekunden = round((zahl - tage) * 86400)
    if sekunden >= 86400:
        tage, sekunden = tage + 1, 0
    zeitpunkt = datetime.combine(start + timedelta(days=tage),
                                 datetime.min.time()) + timedelta(seconds=sekunden)
    stunde = zeitpunkt.strftime("%H:%M:%S" if mit_sekunden else "%H:%M")
    if datum and zeit:
        return zeitpunkt.strftime("%d.%m.%Y ") + stunde
    if datum:
        return zeitpunkt.strftime("%d.%m.%Y")
    return stunde


def _zahl_text(roh: str) -> str:
    try:
        x = float(roh)
    except ValueError:
        return roh
    if x.is_integer() and abs(x) < 1e15:
        return str(int(x))
    return f"{x:.15g}"


def _spalte(ref: str | None) -> int | None:
    m = _SPALTE.match(ref or "")
    if not m:
        return None
    n = 0
    for b in m.group(1).upper():
        n = n * 26 + ord(b) - 64
    return n - 1


def _kopf_text(roh: str | None) -> bool:
    """Traegt eine Kopf- oder Fusszeile eigenen Text? Steuercodes wie
    `&C`, `&A` (Blattname), `&P` (Seite) und `&"Arial,Fett"` zaehlen nicht:
    LibreOffice schreibt sie in jede Mappe, und gemeldet wuerde sonst immer.
    `Seite &P` meldet weiterhin, denn dort steht ein Wort."""
    rein = KOPFCODE.sub("", roh or "")
    return any(z.isalnum() for z in rein)


def kopf_zeilen(roh: str | None) -> list[str]:
    """Der Text einer Kopf- oder Fusszeile ohne Steuercodes, je Abschnitt
    (links `&L`, Mitte `&C`, rechts `&R`) eine Zeile.
    Feldcodes wie `&P` (Seite) fallen weg, `&&` ist ein `&`."""
    zeilen = []
    for teil in re.split(r"&[LCR]", roh or ""):
        rein = re.sub(r"&&|" + KOPFCODE.pattern,
                      lambda m: "&" if m.group() == "&&" else "", teil)
        rein = " ".join(rein.split())
        if any(z.isalnum() for z in rein):
            zeilen.append(rein)
    return zeilen


def _inline(e: Any) -> str:
    """Text eines `si` oder `is`: alle `t`, ohne Lautschrift (`rPh`)."""
    return "".join(k.text or "" for k, _t in unten(e, {"rPh"})
                   if lokal(k.tag) == "t")


class _Mappe:
    def __init__(self, p: Paket) -> None:
        self.p = p
        # Kopf- und Fusszeilen aller Blaetter, jede Zeile einmal.
        self.kopf: list[str] = []
        haupt = next((z for _i, (typ, z, ext) in p.beziehungen("").items()
                      if typ == "officeDocument" and not ext), "xl/workbook.xml")
        if not p.hat(haupt):
            raise Abbruch(f"ZIP ohne Arbeitsmappe: {p.anzeige}",
                          schluessel="buero_ohne_inhalt", format="Excel")
        self.haupt = haupt
        self.wurzel = p.xml(haupt)
        self.rels = p.beziehungen(haupt)
        pr = next((k for k, _t in unten(self.wurzel)
                   if lokal(k.tag) == "workbookPr"), None)
        self.basis1904 = pr is not None and (attr(pr, "date1904") or "") \
            .lower() in ("1", "true")
        self.texte = self._geteilte_texte()
        self.formate = self._formate()

    def _teil(self, typ: str) -> str | None:
        return next((z for (t, z, ext) in self.rels.values()
                     if t == typ and not ext), None)

    def _geteilte_texte(self) -> list[str]:
        teil = self._teil("sharedStrings")
        w = self.p.xml_oder_nichts(teil) if teil else None
        if w is None:
            return []
        return [_inline(si) for si in w if lokal(si.tag) == "si"]

    def _formate(self) -> list[tuple[bool, bool, bool]]:
        """Je Zellformat: (Datum, Zeit, mit Sekunden)."""
        teil = self._teil("styles")
        w = self.p.xml_oder_nichts(teil) if teil else None
        if w is None:
            return []
        eigene: dict[int, str] = {}
        xfs: list[int] = []
        for k, _t in unten(w, {"fonts", "fills", "borders", "cellStyleXfs",
                               "dxfs", "extLst"}):
            n = lokal(k.tag)
            if n == "numFmt":
                try:
                    eigene[int(attr(k, "numFmtId") or "")] = attr(k, "formatCode") or ""
                except ValueError:
                    pass
            elif n == "cellXfs":
                for xf in k:
                    try:
                        xfs.append(int(attr(xf, "numFmtId") or "0"))
                    except ValueError:
                        xfs.append(0)
        aus = []
        for nummer in xfs:
            if nummer in eigene:
                d, z = _format_art(eigene[nummer])
                s = "s" in re.sub(r'"[^"]*"|\[[^\]]*\]', "", eigene[nummer]).lower()
            else:
                d = nummer in _DATUM_EINGEBAUT
                z = nummer in _ZEIT_EINGEBAUT or nummer == 22
                s = nummer in (19, 21, 46, 47)
            aus.append((d, z, s))
        return aus

    def wert(self, c: Any) -> str:
        typ = attr(c, "t") or "n"
        v = next((k for k in c if lokal(k.tag) == "v"), None)
        roh = (v.text or "") if v is not None else ""
        if typ == "s":
            try:
                return self.texte[int(roh)]
            except (ValueError, IndexError):
                return ""
        if typ == "inlineStr":
            ist = next((k for k in c if lokal(k.tag) == "is"), None)
            return _inline(ist) if ist is not None else roh
        if typ == "b":
            return "WAHR" if roh.strip() == "1" else "FALSCH"
        if typ == "d":
            try:
                t = datetime.fromisoformat(roh.strip().rstrip("Z"))
            except ValueError:
                return roh
            return t.strftime("%d.%m.%Y" if t.time() == datetime.min.time()
                              else "%d.%m.%Y %H:%M")
        if typ != "n" or not roh:
            return roh
        try:
            stil = self.formate[int(attr(c, "s") or "0")]
        except (ValueError, IndexError):
            stil = (False, False, False)
        if stil[0] or stil[1]:
            try:
                als_datum = _datum_text(float(roh), stil[0], stil[1], stil[2],
                                        self.basis1904)
            except ValueError:
                als_datum = None
            if als_datum is not None:
                return als_datum
        return _zahl_text(roh)


def _blatt(m: _Mappe, teil: str, zeilen: list[str],
           aussen: nebentexte.Gesehen) -> tuple[int, int]:
    """Ein Blatt zeilenweise. Gibt (ausgeblendete Zeilen, Spalten) zurueck."""
    w = m.p.xml(teil)
    versteckt_z = versteckt_s = 0
    zeichen = 0
    form = Tabellenform()
    for k, _t in unten(w, {"row", "col", "sheetPr", "extLst",
                           "conditionalFormatting", "dataValidations", "hyperlinks"}):
        n = lokal(k.tag)
        if n in ("dataValidations", "hyperlinks", "extLst", "conditionalFormatting"):
            nebentexte.blattrand(k, aussen, m.p.anzeige)
        elif n == "col" and (attr(k, "hidden") or "") in ("1", "true"):
            # Je Bereich einmal: ein ausgeblendeter Bereich bis Spalte XFD
            # sind keine 16 000 Teile.
            versteckt_s += 1
        elif n in ("oddHeader", "evenHeader", "firstHeader",
                   "oddFooter", "evenFooter", "firstFooter") and _kopf_text(k.text):
            for z in kopf_zeilen(k.text):
                if z not in m.kopf:
                    m.kopf.append(z)
        elif n == "row":
            if (attr(k, "hidden") or "") in ("1", "true"):
                versteckt_z += 1
            zellen: dict[int, str] = {}
            naechste = 0
            for c in k:
                if lokal(c.tag) != "c":
                    continue
                if len(c) > 1:
                    for f in c:
                        if lokal(f.tag) == "f":
                            aussen.formel(f.text, m.p.anzeige)
                spalte = _spalte(attr(c, "r"))
                spalte = naechste if spalte is None else spalte
                naechste = spalte + 1
                text = m.wert(c).replace("\r\n", "\n").replace("\n", " ").strip()
                if text:
                    zellen[spalte] = text
            if zellen:
                letzte = max(zellen)
                zeile = form.zeile([zellen.get(i, "") for i in range(letzte + 1)])
                if zeile is None:
                    continue
                zeichen += len(zeile)
                if zeichen > HOECHSTENS:
                    raise zu_gross(m.p.anzeige)
                zeilen.append(zeile)
    zeilen += form.rest()
    # Textfelder und Formen auf dem Blatt (Zeichnungsteil).
    for typ, ziel, extern in m.p.beziehungen(teil).values():
        if extern:
            continue
        if typ == "drawing" and m.p.hat(ziel):
            for sp, _t in unten(m.p.xml(ziel)):
                if lokal(sp.tag) == "cNvPr":
                    nebentexte.alttext(sp, aussen, m.p.anzeige)
                elif lokal(sp.tag) == "txBody":
                    text = ooxml_text(sp).strip()
                    if text:
                        zeilen.append(text)
        elif typ == "vmlDrawing" and m.p.hat(ziel):
            # Alte Formularfelder und Beschriftungen tragen eigenen Text.
            zeilen += vml_texte(m.p.xml(ziel, vml=True))
    return versteckt_z, versteckt_s


def _nicht_gelesen(p: Paket, aussen: set[str]) -> list[str]:
    if p.da("docprops/", "customxml/"):
        aussen.add("t_metadaten")
    if p.da("xl/embeddings/", "xl/activex/") or p.fremde():
        aussen.add("t_einbettungen")
    return [k for k in TEIL_NAMEN if k in aussen]


def xlsx_zu_text(roh: bytes, name: str = "eingabe.xlsx"
                 ) -> tuple[str, list[Hinweis]]:
    """Excel zu Text: je Blatt eine Ueberschrift, je Zeile die Zellen mit
    Tabulator. Ausgeblendetes wird mitgelesen und gemeldet."""
    p = Paket(roh, name, "Excel")
    m = _Mappe(p)
    zeilen: list[str] = []
    aussen = nebentexte.Gesehen()
    blaetter = versteckt = 0
    for blatt, _t in unten(m.wurzel, {"sheet"}):
        if lokal(blatt.tag) != "sheet":
            continue
        typ, ziel, extern = m.rels.get(rid(blatt), ("", "", True))
        if extern or typ != "worksheet" or not p.hat(ziel):
            continue
        blaetter += 1
        if (attr(blatt, "state") or "visible") != "visible":
            versteckt += 1
        if zeilen:
            zeilen.append("")
        zeilen.append(f"## {attr(blatt, 'name') or blaetter}")
        z, s = _blatt(m, ziel, zeilen, aussen)
        versteckt += z + s
    if m.kopf:
        # Wie die Bilder am Ende, unter einem festen Namen: die Kopf- und
        # Fusszeilen stehen in den Blaettern selbst.
        zeilen += ["", "## headerFooter"] + m.kopf
    bildzeilen, bilder_gelesen, uebrig = ocr.bildtexte(p, "xl/media/")
    if uebrig:
        aussen.add("t_fotos")
    zeilen += bildzeilen
    nebentexte.ooxml(p, "xl/", aussen)
    zeilen += aussen.anhang(zeilen)

    hinweise: list[Hinweis] = []
    if blaetter:
        hinweise.append(hinweis("blaetter",
                                f"{blaetter} Tabellenblaetter, zeilenweise gelesen",
                                anzahl=blaetter))
    if versteckt:
        hinweise.append(hinweis(
            "versteckt_gelesen",
            f"{versteckt} ausgeblendete Teile (Blaetter, Zeilen, Spalten oder "
            f"Folien) mitgelesen", anzahl=versteckt))
    if m.kopf:
        hinweise.append(hinweis(
            "kopf_fuss_gelesen",
            "Kopf- und Fusszeilen gelesen; sie stehen am Ende."))
    if bilder_gelesen:
        hinweise.append(hinweis(
            "bilder_gelesen",
            f"Text in {bilder_gelesen} Bild(ern) mit Texterkennung gelesen; er "
            f"steht am Ende, je unter dem Namen des Bilds.", anzahl=bilder_gelesen))
    hinweise += aussen.hinweis()
    teile = [k for k in _nicht_gelesen(p, aussen) if k not in GELEERT]
    if teile:
        hinweise.append(hinweis(
            "nicht_gelesen_buero",
            "NICHT gelesen: " + ", ".join(TEIL_NAMEN[k] for k in teile),
            teile=teile))
    text = "\n".join(zeilen)
    if not any(z.strip() and not z.startswith("## ") for z in zeilen):
        # Nur Blattnamen: das ist kein Inhalt, und ein Text aus Ueberschriften
        # saehe nach einem gelesenen Dokument aus.
        text = ""
        hinweise.append(hinweis(
            "docx_leer",
            "kein Text im Dokument. Ein leerer Befund heisst hier NICHT, dass "
            "keine Personendaten drin sind."))
    return text, hinweise
