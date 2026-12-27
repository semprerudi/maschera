"""PowerPoint (.pptx): Folien in ihrer Reihenfolge zu Text (seit 2.10.0, S14).

Teil von `core/dokumente/`. Gelesen mit dem gehaerteten Paketleser
(`paket.py`), im eigenen Prozess (`leser.py`).

- Je Folie eine Ueberschrift `## <Nummer>`, darunter Textfelder und Tabellen
  in der Reihenfolge der Folie; Tabellen zeilenweise mit Tabulator.
- Die Sprechernotizen kommen mit, als Zitat (`> `) unter der Folie. In den
  Notizen steht oft, was auf der Folie bewusst fehlt.
- Ausgeblendete Folien werden mitgelesen und gezaehlt.
- Folienmaster und Layouts: ihr eigener Text kommt ans
  Ende, je unter dem Dateinamen (Briefkopf, Kopf- und Fusszeile). Nicht die
  Musterzeilen «Mastertitelformat bearbeiten», die in jeder Datei stehen.
  Vorher wurden sie nur gemeldet, und ein Amtsname, der nur im Master stand,
  kam nie ins Woerterbuch und blieb in der maskierten Datei stehen.
- Kommentare, Links, Bildbeschreibungen und Diagramme kommen ans Ende
  (`nebentexte.py`).
"""

from __future__ import annotations

from typing import Any

from core.dokumente import nebentexte, ocr
from core.dokumente.gemeinsam import GELEERT, TEIL_NAMEN
from core.dokumente.paket import (HOECHSTENS, Paket, attr, lokal, ooxml_text,
                                  rid, unten, zu_gross)
from core.hinweise import Abbruch, Hinweis, hinweis

_NOTIZ_WEG = {"sldImg", "sldNum", "hdr", "ftr", "dt"}


def _tabelle(tbl: Any) -> list[str]:
    zeilen = []
    for tr, _t in unten(tbl, {"tr"}):
        if lokal(tr.tag) != "tr":
            continue
        zellen = []
        for tc, _t2 in unten(tr, {"tc"}):
            if lokal(tc.tag) == "tc":
                zellen.append(" ".join(ooxml_text(tc).split("\n")).strip())
        while zellen and not zellen[-1]:
            zellen.pop()
        if zellen:
            zeilen.append("\t".join(zellen))
    return zeilen


def _platzhalter(sp: Any) -> str | None:
    """Die Art des Platzhalters einer Form, oder None, wenn sie keiner ist."""
    for k, _t in unten(sp, {"txBody", "spPr"}):
        if lokal(k.tag) == "ph":
            return attr(k, "type") or "body"
    return None


def _baum(w: Any, gesehen: nebentexte.Gesehen) -> list[str]:
    """Textfelder und Tabellen eines Folienbaums, in Reihenfolge."""
    zeilen: list[str] = []
    for k, _t in unten(w, {"txBody", "tbl"}):
        n = lokal(k.tag)
        if n == "txBody":
            text = ooxml_text(k).strip()
            if text:
                zeilen.append(text)
        elif n == "tbl":
            zeilen.extend(_tabelle(k))
        elif n == "cNvPr":
            nebentexte.alttext(k, gesehen)
    return zeilen


def _notizen(p: Paket, teil: str) -> list[str]:
    zeilen: list[str] = []
    for sp, _t in unten(p.xml(teil), {"sp"}):
        if lokal(sp.tag) != "sp" or _platzhalter(sp) in _NOTIZ_WEG:
            continue
        for k, _t2 in unten(sp, {"txBody"}):
            if lokal(k.tag) == "txBody":
                zeilen += ["> " + z if z else ">"
                           for z in ooxml_text(k).strip().split("\n")]
    return zeilen if any(z != ">" for z in zeilen) else []


# Platzhalter im Master, deren Text echter Inhalt ist. Titel und Textkoerper
# tragen dort nur die Musterzeilen («Mastertitelformat bearbeiten»), Datum
# und Foliennummer sind Felder.
_MASTER_INHALT = {"ftr", "hdr"}


def _master_teile(p: Paket) -> list[str]:
    """Erst die Master, dann die Layouts: die Layouts erben vom Master."""
    return sorted((n for n in p.namen
                  if n.lower().startswith(("ppt/slidemasters/", "ppt/slidelayouts/"))
                  and n.lower().endswith(".xml")),
                  key=lambda n: ("slidelayouts" in n.lower(), n))


def _vorlagen_text(p: Paket, gesehen: nebentexte.Gesehen) -> list[str]:
    """Der eigene Text der Folienmaster und Layouts:
    Textfelder ausserhalb der Platzhalter (Briefkopf, Amtsname) und die
    Platzhalter fuer Kopf- und Fusszeile. Je Teil eine Ueberschrift mit dem
    Dateinamen wie bei den Bildern; eine Zeile, die schon ein frueherer Teil
    trug, kommt nicht noch einmal (die Layouts erben vom Master)."""
    zeilen: list[str] = []
    schon: set[str] = set()
    for name in _master_teile(p):
        teil: list[str] = []
        w = p.xml(name)
        for k, _t in unten(w):
            if lokal(k.tag) == "cNvPr":
                nebentexte.alttext(k, gesehen, p.anzeige)
        for sp, _t in unten(w, {"sp"}):
            if lokal(sp.tag) != "sp":
                continue
            art = _platzhalter(sp)
            if art is not None and art not in _MASTER_INHALT:
                continue
            for k, _t2 in unten(sp, {"txBody"}):
                if lokal(k.tag) != "txBody":
                    continue
                for z in ooxml_text(k).strip().split("\n"):
                    if z.strip() and z.strip() not in schon:
                        schon.add(z.strip())
                        teil.append(z)
        if teil:
            zeilen += ["", f"## {name.rsplit('/', 1)[-1]}"] + teil
    return zeilen


def pptx_zu_text(roh: bytes, name: str = "eingabe.pptx"
                 ) -> tuple[str, list[Hinweis]]:
    """PowerPoint zu Text: je Folie Ueberschrift, Text, Tabellen, Notizen."""
    p = Paket(roh, name, "PowerPoint")
    haupt = next((z for (typ, z, ext) in p.beziehungen("").values()
                  if typ == "officeDocument" and not ext), "ppt/presentation.xml")
    if not p.hat(haupt):
        raise Abbruch(f"ZIP ohne Praesentation: {name}",
                      schluessel="buero_ohne_inhalt", format="PowerPoint")
    rels = p.beziehungen(haupt)
    zeilen: list[str] = []
    gesehen = nebentexte.Gesehen()
    folien = versteckt = inhalt = 0
    for sld, _t in unten(p.xml(haupt), {"sldId"}):
        if lokal(sld.tag) != "sldId":
            continue
        typ, ziel, extern = rels.get(rid(sld), ("", "", True))
        if extern or typ != "slide" or not p.hat(ziel):
            continue
        folien += 1
        w = p.xml(ziel)
        if (attr(w, "show") or "1") in ("0", "false"):
            versteckt += 1
        if zeilen:
            zeilen.append("")
        zeilen.append(f"## {folien}")
        text = _baum(w, gesehen)
        for typ2, ziel2, extern2 in p.beziehungen(ziel).values():
            if typ2 == "notesSlide" and not extern2 and p.hat(ziel2):
                notizen = _notizen(p, ziel2)
                if notizen:
                    text += [""] + notizen
        inhalt += len(text)
        zeilen += text
        if sum(len(z) for z in zeilen) > HOECHSTENS:
            raise zu_gross(name)

    if p.da("docprops/", "customxml/"):
        gesehen.add("t_metadaten")
    if p.da("ppt/embeddings/", "ppt/activex/") or p.fremde():
        gesehen.add("t_einbettungen")
    bildzeilen, bilder_gelesen, uebrig = ocr.bildtexte(p, "ppt/media/")
    if uebrig:
        gesehen.add("t_fotos")
    if bildzeilen:
        zeilen += bildzeilen
        inhalt += len(bildzeilen)
    vorlagen = _vorlagen_text(p, gesehen)
    if vorlagen:
        zeilen += vorlagen
        inhalt += len(vorlagen)
    nebentexte.ooxml(p, "ppt/", gesehen)
    anhang = gesehen.anhang(zeilen)
    zeilen += anhang
    inhalt += len(anhang)

    hinweise: list[Hinweis] = []
    if folien:
        hinweise.append(hinweis("folien", f"{folien} Folien gelesen, mit Notizen",
                                anzahl=folien))
    if versteckt:
        hinweise.append(hinweis(
            "versteckt_gelesen",
            f"{versteckt} ausgeblendete Teile (Blaetter, Zeilen, Spalten oder "
            f"Folien) mitgelesen", anzahl=versteckt))
    if vorlagen:
        hinweise.append(hinweis(
            "vorlagen_gelesen",
            "Folienmaster und Layouts gelesen; ihr eigener Text (Kopf, Fuss, "
            "Absender) steht am Ende."))
    if bilder_gelesen:
        hinweise.append(hinweis(
            "bilder_gelesen",
            f"Text in {bilder_gelesen} Bild(ern) mit Texterkennung gelesen; er "
            f"steht am Ende, je unter dem Namen des Bilds.", anzahl=bilder_gelesen))
    hinweise += gesehen.hinweis()
    teile = [k for k in TEIL_NAMEN if k in gesehen and k not in GELEERT]
    if teile:
        hinweise.append(hinweis(
            "nicht_gelesen_buero",
            "NICHT gelesen: " + ", ".join(TEIL_NAMEN[k] for k in teile),
            teile=teile))
    if not inhalt:
        hinweise.append(hinweis(
            "docx_leer",
            "kein Text im Dokument. Ein leerer Befund heisst hier NICHT, dass "
            "keine Personendaten drin sind."))
        return "", hinweise
    return "\n".join(zeilen), hinweise
