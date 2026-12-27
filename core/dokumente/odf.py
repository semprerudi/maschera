"""OpenDocument (.odt, .ods, .odp) zu Text (seit 2.10.0, S14).

Teil von `core/dokumente/`. Gelesen mit dem gehaerteten Paketleser
(`paket.py`), im eigenen Prozess (`leser.py`). Die drei Arten teilen den
Aufbau: `content.xml` mit `office:text`, `office:spreadsheet` oder
`office:presentation`. Welche es ist, sagt der Inhalt, nicht die Endung.

- Text (.odt): je Absatz eine Zeile, Tabellen zeilenweise mit Tabulator,
  Textfelder als eigene Zeilen.
- Tabelle (.ods): wie Excel, je Blatt `## <Name>`, mit Kopfzeile als
  «Bezeichnung: Wert». Gelesen wird der Text der
  Zelle, also das, was LibreOffice anzeigt (ein Datum steht dort als Datum).
- Praesentation (.odp): wie PowerPoint, je Folie `## <Nummer>`, Notizen
  als Zitat (`> `).
- Kommentare, Fussnoten, geloeschter Text, Bildbeschreibungen, Diagramme und
  Links kommen ans Ende (`nebentexte.py`).
- Ausgeblendete Blaetter, Zeilen, Spalten und Folien werden mitgelesen.

⚠️ `table:number-rows-repeated` und `number-columns-repeated` koennen eine
Million betragen; LibreOffice schreibt so die leeren Zeilen bis zum
Blattende. Leere Wiederholungen werden nie ausgerollt, und der Text hat
dieselbe Grenze wie alles andere (`HOECHSTENS`).
"""

from __future__ import annotations

import re
from typing import Any

from core.dokumente import nebentexte, ocr
from core.dokumente.gemeinsam import GELEERT, TEIL_NAMEN
from core.dokumente.paket import (HOECHSTENS, TIEFE, Paket, Tabellenform, attr,
                                  lokal, unten, zu_gross, zu_tief)
from core.hinweise import Abbruch, Hinweis, hinweis

# Was in einem Absatz nicht zum sichtbaren Text gehoert: Fussnoten,
# Kommentare, Aenderungsverfolgung, Alternativtexte von Bildern. Es kommt
# unter eigenen Ueberschriften ans Ende.
_AUSSEN = {"note": "t_fussnoten", "annotation": "t_kommentare",
           "tracked-changes": "t_geloescht", "title": "t_alttexte",
           "desc": "t_alttexte"}
_FELD = re.compile(r"\{[^}]*:text:1\.0\}")
_BLOCK = {"p", "h", "table", "notes", "tracked-changes", "annotation",
          "sequence-decls", "forms", "variable-decls", "user-field-decls"}


def _daneben(k: Any, gesehen: nebentexte.Gesehen, tiefe: int = 0) -> None:
    """Der Text einer Fussnote, eines Kommentars oder eines geloeschten Stuecks,
    ohne Autor und Datum."""
    if tiefe > 20:                      # Kommentar in Fussnote in Kommentar …
        raise zu_tief()
    art = _AUSSEN[lokal(k.tag)]
    if lokal(k.tag) in ("title", "desc"):
        gesehen.dazu(art, k.text)
        return
    for a, _t in unten(k, {"p", "h"}):
        if lokal(a.tag) in ("p", "h"):
            gesehen.dazu(art, _absatz(a, gesehen, tiefe + 1))


def _absatz(p: Any, gesehen: nebentexte.Gesehen, daneben: int = 0) -> str:
    """Ein `text:p` oder `text:h` zu Text, ohne Rekursion.

    Gemischter Inhalt: erst der Text des Elements, dann je Kind dessen
    Inhalt und danach sein `tail`. Ein innerer Absatz (Textfeld) beginnt
    eine neue Zeile.
    """
    stueck: list[str] = [p.text or ""]
    stapel: list[tuple[Any, int]] = [(k, 1) for k in reversed(list(p))]
    while stapel:
        k, tiefe = stapel.pop()
        if isinstance(k, str):
            stueck.append(k)
            continue
        if tiefe > TIEFE:
            raise zu_tief()
        n = lokal(k.tag)
        # `text:title` ist das Feld «Dokumenttitel» und steht sichtbar im Satz;
        # aussen liegt nur `svg:title` (bis 24.12.2026 fehlte das Feld im Text).
        if n in _AUSSEN and not (n == "title" and _FELD.match(k.tag)):
            _daneben(k, gesehen, daneben)
            stueck.append(k.tail or "")
            continue
        if n == "s":
            try:
                anzahl = max(1, min(int(attr(k, "c") or "1"), 1000))
            except ValueError:
                anzahl = 1
            stueck.append(" " * anzahl)
        elif n == "tab":
            stueck.append("\t")
        elif n == "line-break":
            stueck.append("\n")
        elif n in ("p", "h"):
            stueck.append("\n")
        stueck.append(k.text or "")
        # Erst die Kinder, dann der Schluss des Elements, dann sein tail.
        stapel.append((k.tail or "", tiefe))  # type: ignore[arg-type]
        if n in ("p", "h"):
            stapel.append(("\n", tiefe))  # type: ignore[arg-type]
        stapel.extend((c, tiefe + 1) for c in reversed(list(k)))
    return "".join(stueck)


class _Leser:
    def __init__(self, p: Paket, versteckte_stile: set[str]) -> None:
        self.p = p
        self.versteckte_stile = versteckte_stile
        self.gesehen = nebentexte.Gesehen()
        self.zeichen = 0
        self.versteckt = 0
        self.tabellen = 0

    def _zaehle(self, zeilen: list[str]) -> None:
        self.zeichen += sum(len(z) + 1 for z in zeilen)
        if self.zeichen > HOECHSTENS:
            raise zu_gross(self.p.anzeige)

    def zelle(self, c: Any) -> str:
        # Ein Kommentar an der Zelle traegt eigene Absaetze; sie gehoeren
        # nicht in den Zellwert.
        teile = []
        for k, _t in unten(c, {"p", "h", "annotation"}):
            if lokal(k.tag) == "annotation":
                _daneben(k, self.gesehen)
            elif lokal(k.tag) in ("p", "h"):
                teile.append(_absatz(k, self.gesehen))
        return " ".join(" ".join(t.split("\n")).strip() for t in teile).strip()

    def tabelle(self, t: Any, blatt: bool = False) -> list[str]:
        """Eine Tabelle zeilenweise. Leere Wiederholungen werden nie ausgerollt.

        `blatt`: ein Tabellenblatt (.ods). Dort gilt die Form «Bezeichnung:
        Wert» wie in Excel; eine Tabelle in einem Text behaelt ihre Zeilen.
        """
        self.tabellen += 1
        zeilen: list[str] = []
        form = Tabellenform()
        for k, _t in unten(t, {"table-row", "table-column"}):
            n = lokal(k.tag)
            sichtbar = (attr(k, "visibility") or "visible") == "visible"
            try:
                mal = max(1, int(attr(k, "number-rows-repeated")
                                 or attr(k, "number-columns-repeated") or "1"))
            except ValueError:
                mal = 1
            if n == "table-column":
                # Je Element einmal gezaehlt, nicht je Wiederholung: tausend
                # ausgeblendete leere Spalten sind ein Bereich, nicht tausend.
                if not sichtbar:
                    self.versteckt += 1
                continue
            if n != "table-row":
                continue
            zellen: list[tuple[str, int]] = []
            for c in k:
                if lokal(c.tag) not in ("table-cell", "covered-table-cell"):
                    continue
                try:
                    wieder = max(1, int(attr(c, "number-columns-repeated") or "1"))
                except ValueError:
                    wieder = 1
                zellen.append((self.zelle(c), wieder))
            while zellen and not zellen[-1][0]:
                zellen.pop()
            if not zellen:
                continue
            if not sichtbar:
                self.versteckt += mal
            if blatt:
                # Ausgerollt wird nur bis zur letzten Zelle mit Inhalt; die
                # Grenze darunter faengt eine Million gleicher Zellen.
                breite = sum(w for _t, w in zellen)
                if breite > HOECHSTENS:
                    raise zu_gross(self.p.anzeige)
                gesetzt = form.zeile([text for text, wieder in zellen
                                      for _i in range(wieder)])
                if gesetzt is None:
                    continue
                zeile = gesetzt
            else:
                zeile = "\t".join("\t".join([text] * wieder) for text, wieder in zellen)
            self.zeichen += (len(zeile) + 1) * mal
            if self.zeichen > HOECHSTENS:
                raise zu_gross(self.p.anzeige)
            zeilen.extend([zeile] * mal)
        return zeilen + (form.rest() if blatt else [])

    def bloecke(self, e: Any, weg: set[str] = _BLOCK) -> list[str]:
        """Absaetze und Tabellen unter `e`, in Reihenfolge."""
        zeilen: list[str] = []
        for k, _t in unten(e, weg):
            n = lokal(k.tag)
            if n in ("p", "h"):
                zeilen.append(_absatz(k, self.gesehen))
            elif n == "table":
                zeilen += self.tabelle(k)
            elif n in _AUSSEN:
                _daneben(k, self.gesehen)
        self._zaehle(zeilen)
        return zeilen


def _versteckte_stile(wurzel: Any) -> set[str]:
    """Namen der automatischen Stile, die ein Blatt oder eine Folie ausblenden."""
    aus = set()
    for stil, _t in unten(wurzel, {"style"}):
        if lokal(stil.tag) != "style":
            continue
        for k, _t2 in unten(stil):
            if ((attr(k, "display") or "") == "false"
                    or (attr(k, "visibility") or "") == "hidden"):
                aus.add(attr(stil, "name") or "")
    return aus


def _kopf_fuss(p: Paket, gesehen: nebentexte.Gesehen) -> list[str]:
    """Kopf- und Fusszeilen der Seitenvorlagen und der eigene Text der
    Masterfolien (`styles.xml`), gelesen seit 3.0.0; vorher nur
    gemeldet. Platzhalter der Masterfolien (Titel, Gliederung, Datum,
    Seitenzahl) tragen nur Mustertext und bleiben weg. Jede Zeile einmal."""
    w = p.xml_oder_nichts("styles.xml")
    if w is None:
        return []
    zeilen: list[str] = []

    def absaetze(e: Any) -> None:
        for a, _t in unten(e):
            if lokal(a.tag) in ("p", "h"):
                for z in _absatz(a, gesehen).split("\n"):
                    z = " ".join(z.split())
                    if z and z not in zeilen:
                        zeilen.append(z)

    for k, _t in unten(w):
        n = lokal(k.tag)
        if n.startswith(("header", "footer")) and not n.endswith(
                ("properties", "style", "decls")):
            absaetze(k)
        elif n == "master-page":
            for f, _t2 in unten(k, {"frame"}):
                if lokal(f.tag) == "frame" and (attr(f, "class") or "footer") \
                        in ("header", "footer"):
                    absaetze(f)
    return zeilen


def odf_zu_text(roh: bytes, name: str = "eingabe.odt"
                ) -> tuple[str, list[Hinweis]]:
    """OpenDocument zu Text. Die Art (Text, Tabelle, Praesentation) sagt
    `content.xml`, nicht die Endung."""
    p = Paket(roh, name, "OpenDocument")
    if p.hat("META-INF/manifest.xml") and b"encryption-data" in p.bytes(
            "META-INF/manifest.xml"):
        raise Abbruch(f"Passwortgeschuetzt: {name}",
                      schluessel="buero_verschluesselt", format="OpenDocument")
    if not p.hat("content.xml"):
        raise Abbruch(f"ZIP ohne content.xml: {name}",
                      schluessel="buero_ohne_inhalt", format="OpenDocument")
    wurzel = p.xml("content.xml")
    koerper = next((k for k in wurzel if lokal(k.tag) == "body"), None)
    art = next((k for k in koerper if lokal(k.tag) in
                ("text", "spreadsheet", "presentation")), None) \
        if koerper is not None else None
    if art is None:
        raise Abbruch(f"Weder Text noch Tabelle noch Praesentation: {name}",
                      schluessel="buero_ohne_inhalt", format="OpenDocument")
    les = _Leser(p, _versteckte_stile(wurzel))
    zeilen: list[str] = []
    seiten = 0
    hinweise: list[Hinweis] = []

    if lokal(art.tag) == "text":
        zeilen = les.bloecke(art)
    else:
        teil = "table" if lokal(art.tag) == "spreadsheet" else "page"
        for s, _t in unten(art, {teil}):
            if lokal(s.tag) != teil:
                continue
            seiten += 1
            if (attr(s, "style-name") or "") in les.versteckte_stile:
                les.versteckt += 1
            if zeilen:
                zeilen.append("")
            if teil == "table":
                zeilen.append(f"## {attr(s, 'name') or seiten}")
                zeilen += les.tabelle(s, blatt=True)
                continue
            zeilen.append(f"## {seiten}")
            zeilen += les.bloecke(s)
            for n, _t2 in unten(s, {"notes"}):
                if lokal(n.tag) == "notes":
                    notiz = [z for z in "\n".join(les.bloecke(n)).strip().split("\n")]
                    if any(notiz):
                        zeilen += [""] + ["> " + z if z else ">" for z in notiz]
        if teil == "table":
            # Die Tabellenzaehlung oben gilt fuer Tabellen IN einem Text.
            les.tabellen = 0
            hinweise.append(hinweis(
                "blaetter", f"{seiten} Tabellenblaetter, zeilenweise gelesen",
                anzahl=seiten))
        else:
            hinweise.append(hinweis("folien", f"{seiten} Folien gelesen, mit Notizen",
                                    anzahl=seiten))

    kopf = _kopf_fuss(p, les.gesehen)
    if kopf:
        # Wie die Bilder am Ende, unter dem Namen des Teils.
        zeilen += ["", "## styles.xml"] + kopf
    if p.da("meta.xml"):
        les.gesehen.add("t_metadaten")
    bildzeilen, bilder_gelesen, uebrig = ocr.bildtexte(p, "pictures/")
    if uebrig:
        les.gesehen.add("t_fotos")
    zeilen += bildzeilen
    if p.fremde():
        les.gesehen.add("t_einbettungen")
    for teil in ["content.xml", "styles.xml", *p.namen_unter("object ")]:
        if not teil.endswith("content.xml") and teil != "styles.xml":
            continue
        # Der Baum von `content.xml` liegt schon da; er kann gross sein.
        w = wurzel if teil == "content.xml" else p.xml_oder_nichts(teil)
        if w is None:
            continue
        for k in w.iter():
            n = lokal(k.tag)
            if n == "a":
                les.gesehen.link(attr(k, "href"), name)
            elif teil.startswith("object ") and n == "p":
                les.gesehen.dazu("t_diagramme", _absatz(k, les.gesehen), name)
            else:
                nebentexte.odf_teil(k, n, les.gesehen, name)
    zeilen += les.gesehen.anhang(zeilen)

    if les.tabellen:
        hinweise.append(hinweis("tabellen", f"{les.tabellen} Tabellen, zeilenweise gelesen",
                                anzahl=les.tabellen))
    if les.versteckt:
        hinweise.append(hinweis(
            "versteckt_gelesen",
            f"{les.versteckt} ausgeblendete Teile (Blaetter, Zeilen, Spalten oder "
            f"Folien) mitgelesen", anzahl=les.versteckt))
    if kopf:
        hinweise.append(hinweis(
            "kopf_fuss_gelesen",
            "Kopf- und Fusszeilen gelesen; sie stehen am Ende."))
    if bilder_gelesen:
        hinweise.append(hinweis(
            "bilder_gelesen",
            f"Text in {bilder_gelesen} Bild(ern) mit Texterkennung gelesen; er "
            f"steht am Ende, je unter dem Namen des Bilds.", anzahl=bilder_gelesen))
    hinweise += les.gesehen.hinweis()
    teile = [k for k in TEIL_NAMEN if k in les.gesehen and k not in GELEERT]
    if teile:
        hinweise.append(hinweis(
            "nicht_gelesen_buero",
            "NICHT gelesen: " + ", ".join(TEIL_NAMEN[k] for k in teile),
            teile=teile))
    if not any(z.strip() and not z.startswith("## ") for z in zeilen):
        hinweise.append(hinweis(
            "docx_leer",
            "kein Text im Dokument. Ein leerer Befund heisst hier NICHT, dass "
            "keine Personendaten drin sind."))
        return "", hinweise
    return "\n".join(zeilen), hinweise
