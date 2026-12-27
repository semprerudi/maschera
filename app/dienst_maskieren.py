"""Endpunkte zum Maskieren: lesen, maskieren, Fortschritt, zurueckwandeln.

Seit 2.7.0 eine eigene Datei, vorher in `serve.baue()` (Gesamtanalyse G3).
`_durchlauf` bleibt in `serve.py` beim Zustand und kommt als Argument.
"""
from __future__ import annotations

import io
import json
import re
from pathlib import Path

from flask import Flask, jsonify, request, send_file
from werkzeug.datastructures import FileStorage

from core import vorlieben
from core.dokumente import (ALLE, ALTE_BUEROENDUNGEN, ALTE_WORDENDUNGEN,
                            BILDENDUNGEN, FREMDE_BILDENDUNGEN, bild,
                            bild_maskieren, buero_maskieren, datei_zurueck, lies_daten,
                            pdf_entsperren, pdf_maskieren, word_lesetext,
                            word_maskieren)
from core import fortschritt as seitenstand
from core.dokumente import nachlese
from core.dokumente.rueckweg import TEXTARTEN
from core.dokumente.text_maske import ENDUNGEN as TEXT_MASKE, text_maskieren
from core.hinweise import Abbruch, hinweis
from core.masking import PLACEHOLDER_RE, restore
from core.textform import absaetze_straffen
from app.dienst_antworten import (abgelehnt, begruendet, fehler, json_objekt, konsole,
                                  leer)
from app.antwortformen import Hinweis, MaskierAntwort, ZurueckAntwort
from app.dienst_hilfen import (_hinweise_ohne_modell, _sicherer_name, gueltige_kennung,
                               lauf_kennung, wahrheitswert)
from collections.abc import Callable
from typing import TYPE_CHECKING, Any, NamedTuple, cast

# Endungen, die nicht gelesen werden, deren Absage aber einen Ausweg nennt.
ALTE_ENDUNGEN = ALTE_WORDENDUNGEN | set(ALTE_BUEROENDUNGEN) | FREMDE_BILDENDUNGEN
# Bueroformate, die `/api/dokument` ueber das Woerterbuch maskiert (seit 3.0.0).
_OOXML = "application/vnd.openxmlformats-officedocument."
_ODF = "application/vnd.oasis.opendocument."
BUERO_MASKE = {".pptx": _OOXML + "presentationml.presentation",
               ".xlsx": _OOXML + "spreadsheetml.sheet",
               ".xlsm": "application/vnd.ms-excel.sheet.macroEnabled.12",
               ".odt": _ODF + "text", ".ods": _ODF + "spreadsheet",
               ".odp": _ODF + "presentation",
               # Vorlagen kommen als Vorlage zurueck.
               ".potx": _OOXML + "presentationml.template",
               ".xltx": _OOXML + "spreadsheetml.template",
               ".xltm": "application/vnd.ms-excel.template.macroEnabled.12",
               ".ott": _ODF + "text-template", ".ots": _ODF + "spreadsheet-template",
               ".otp": _ODF + "presentation-template"}
WORD_MASKE = {".docx": _OOXML + "wordprocessingml.document",
              ".dotx": _OOXML + "wordprocessingml.template"}

if TYPE_CHECKING:
    from flask.typing import ResponseReturnValue
    from app.serve import Zustand


def _mit_rest(rest: list[dict[str, Any]], antwort: Any) -> Any:
    """`X-Maschera-Rest`: was die Nachlese fand, als JSON in ASCII (seit
    3.0.0). Fehlt der Kopf, ist nichts stehen geblieben."""
    if rest:
        antwort.headers["X-Maschera-Rest"] = json.dumps(rest[:50], ensure_ascii=True)
    return antwort


class _Bauweise(NamedTuple):
    """Wie `/api/dokument` eine Art von Datei baut. `bauen` gibt die Datei, ihre
    Endung und ihren Medientyp zurueck."""
    abschnitte: int         # so viele Durchgaenge zeigt der Balken
    vorsatz: str
    schluessel: str
    bauen: Callable[[bytes, str, dict[str, str], bool], tuple[bytes, str, str]]


# Die vier Wege schlagen ihre Funktion erst beim Aufruf nach: die Pruefungen
# tauschen sie im Modul aus.
def _buero(roh: bytes, endung: str, wb: dict[str, str], tags: bool) -> tuple[bytes, str, str]:
    return buero_maskieren(roh, endung, wb, tags), endung, BUERO_MASKE[endung]


def _textdatei(roh: bytes, endung: str, wb: dict[str, str], tags: bool) -> tuple[bytes, str, str]:
    neu, aus_endung = text_maskieren(roh, endung, wb, tags)
    return neu, aus_endung, TEXTARTEN.get(aus_endung, "text/plain")


def _bild(roh: bytes, endung: str, wb: dict[str, str], tags: bool) -> tuple[bytes, str, str]:
    neu = bild_maskieren(roh, endung, wb, tags)
    aus_endung, art = bild.ausgabe(endung, neu)
    return neu, aus_endung, art


def _pdf(roh: bytes, endung: str, wb: dict[str, str], tags: bool) -> tuple[bytes, str, str]:
    return pdf_maskieren(roh, wb, tags), endung, "application/pdf"


def _word(roh: bytes, endung: str, wb: dict[str, str], tags: bool) -> tuple[bytes, str, str]:
    return word_maskieren(roh, wb, tags)[0], endung, WORD_MASKE[endung]


def _bauweise(endung: str) -> _Bauweise | None:
    """None, wenn es diese Art nicht als maskierte Datei gibt."""
    if endung in BUERO_MASKE:       # ersetzen und zweimal nachlesen
        return _Bauweise(3, "Datei nicht maskiert", schluessel="buero_nicht_geschrieben", bauen=_buero)
    if endung in TEXT_MASKE:        # HTML, JSON, CSV im eigenen Format, RTF und Mails als Text
        return _Bauweise(1, "Datei nicht maskiert", schluessel="buero_nicht_geschrieben", bauen=_textdatei)
    if endung in BILDENDUNGEN:      # wie ein PDF, aber als Bild zurueck
        return _Bauweise(4, "Bild nicht geschwaerzt", schluessel="bild_nicht_geschrieben", bauen=_bild)
    if endung == ".pdf":            # lesen, Zeilen zerlegen, schwaerzen, nachlesen
        return _Bauweise(4, "PDF nicht geschwaerzt", schluessel="pdf_nicht_geschrieben", bauen=_pdf)
    if endung in WORD_MASKE:        # lesen, ersetzen, nachlesen
        return _Bauweise(3, "Word-Datei nicht geschrieben", schluessel="docx_nicht_geschrieben", bauen=_word)
    return None


def _eine_datei() -> FileStorage | None:
    """Die eine hochgeladene Datei. None, wenn keine oder mehrere kamen: bis
    2.8 las MASCHERA dann still nur die erste (G14)."""
    dateien = [d for k in request.files for d in request.files.getlist(k)]
    return dateien[0] if len(dateien) == 1 else None


def _name_von(datei: FileStorage) -> Path:
    """Der zurechtgelegte Name der Datei, ohne Verzeichnis. Er dient nur der
    Endung und dem Namen der Antwort, nie als Pfad auf der Platte."""
    return Path(_sicherer_name(Path(datei.filename or "").name))


def registriere(app: Flask, z: Zustand,
                _durchlauf: Callable[..., MaskierAntwort]) -> None:
    # -- Maskieren ----------------------------------------------------------

    def _datei_lesen(hinweise: list[Hinweis]) -> tuple[str | None, ResponseReturnValue | None]:
        """Die hochgeladene Datei zu Text machen. Gibt `(text, None)` oder
        `(None, fehlerantwort)` zurueck.

        Eine Quelle fuer `/api/lesen` und den Dateizweig von
        `/api/anonymisieren`: Formatliste, Mehrfachnachricht und die Meldung des
        Lesers haben so einen Verwalter.
        """
        datei = _eine_datei()
        if datei is None:
            return None, fehler("Bitte nur eine Datei auf einmal.",
                                schluessel="mehrere_dateien")
        # `Path(...).name` streift das Verzeichnis ab — `x/../../y.txt` wird zu
        # `y.txt`, und der Ausbruch aus dem temporaeren Ordner ist erledigt.
        #
        # Bei `.` und `/` gibt `name` aber den LEEREN String, und dann zeigte
        # `pfad` auf das temporaere Verzeichnis selbst (bis 2.8): das Speichern wuerfe
        # `IsADirectoryError` am Behandler vorbei, und der Aufrufer bekaeme eine
        # HTML-Seite statt der JSON-Absage. Das `or` steht deshalb HINTER `.name`.
        # `..` braucht eine eigene Zeile, weil `Path("..").name` nicht `""` ist,
        # sondern `".."`.
        #
        # Zwei weitere Faelle (`tests/test_api.py` Punkt 8a):
        #
        #   ein NUL-Byte im Namen   -> `ValueError: embedded null byte`
        #   300 Zeichen im Namen    -> `OSError: File name too long`
        #
        # Deshalb wird der Name zurechtgelegt und nicht bloss geprueft. Seit
        # 2.9.0 dient er nur noch der Endung; einen Pfad gibt es nicht mehr.
        endung = _name_von(datei).suffix.lower()
        # Die alten Office-Formate gehen weiter zum Leser: er weist sie mit
        # dem Ausweg ab («als .xlsx speichern»). Vorher kam hier nur «Format
        # wird nicht gelesen», und die Meldung `word_alt` erreichte die
        # Oberflaeche nie (gefunden mit S14, 2.10.0).
        if endung not in ALLE and endung not in ALTE_ENDUNGEN:
            return None, fehler(
                f"Format {endung or '(ohne Endung)'} wird nicht gelesen. "
                f"Möglich: {', '.join(sorted(e for e in ALLE if e))}",
                schluessel="format_unbekannt",
                endung=endung or "(ohne Endung)",
                moeglich=", ".join(sorted(e for e in ALLE if e)))
        # Aus dem Speicher, nicht ueber die Platte (seit 2.9.0, O8-G5). Bis
        # 2.8 lag jede Datei als `eingabe.<endung>` im temporaeren Ordner,
        # weil `pymupdf` und `mailbox` einen Pfad brauchten; ein Absturz liess
        # sie dort liegen, und geloescht wurde ohne Ueberschreiben. Der Name
        # in Meldungen ist weiter `eingabe.<endung>`, nie der des Anwenders
        # (Sicherheitspruefung 16.10.2026, E7): unter Windows waeren `con`
        # und `aux` Geraete, und der Name traegt oft Personendaten.
        try:
            dokumente = lies_daten(datei.read(), "eingabe" + endung)
        # `SystemExit` gehoert dazu, und es ist KEINE `Exception`.
        # `core/dokumente/` meldet damit die Faelle, die es ausdruecklich nicht
        # liest: altes `.doc`, fehlendes `pymupdf`, kaputtes ZIP. Ohne diese Zeile
        # wuerde eine saubere Absage zur 500 und saehe aus wie ein Absturz.
        except (Exception, SystemExit) as e:  # noqa: BLE001
            return None, begruendet(e, "Datei nicht lesbar",
                                    schluessel="datei_unlesbar")
        if not dokumente:
            return None, fehler("Datei ergab keinen Text.",
                                schluessel="datei_ohne_text")
        if len(dokumente) > 1:
            hinweise.append(hinweis(
                "mehrere_nachrichten",
                f"{len(dokumente)} Nachrichten in der Datei. Nur die erste "
                f"wird verarbeitet.",
                anzahl=len(dokumente)))
        dok = dokumente[0]
        hinweise.extend(dok.hinweise)
        return dok.text, None

    def _word_ganz(hinweise: list[Hinweis]) -> tuple[str | None, None]:
        """Mit `ganz=1` ein Word-Dokument samt Kopfzeilen, Kommentaren und
        allem, was `/api/dokument` darin maskiert (seit 3.5.0). Bei mehreren
        Dateien ist 01 die einzige Quelle des Woerterbuchs: ein Name, der dort
        fehlt, bliebe in der Datei stehen. Geht es nicht, `(None, None)`: dann
        liest `_datei_lesen` und sagt den Grund."""
        datei = _eine_datei()
        if (request.form.get("ganz") != "1" or datei is None
                or _name_von(datei).suffix.lower() not in WORD_MASKE):
            return None, None
        try:
            text, _koerper, nicht = word_lesetext(datei.read())
        except (Exception, SystemExit) as e:  # noqa: BLE001
            konsole(f"Word nicht ganz gelesen: {getattr(e, 'schluessel', None) or type(e).__name__}")
            datei.stream.seek(0)
            return None, None
        hinweise.extend(nicht)
        return text, None

    @app.post("/api/lesen")
    def lesen() -> ResponseReturnValue:
        """Eine Datei zu Text machen — und SONST NICHTS.

        Ablegen soll einlesen, nicht maskieren. Maskieren ist die Handlung, um
        die es in diesem Werkzeug geht; sie hat einen eigenen Knopf, weil sie
        eine Entscheidung ist. Etwas, das von selbst laeuft, weil eine Datei ins
        Fenster gezogen wurde, ist keine Entscheidung mehr.

        Gelesen wird trotzdem im SERVER, nicht im Browser: PDF, Word und die
        Texterkennung gehen dort ohnehin nicht, und ein leerer Befund muss aus
        derselben Quelle kommen wie sonst. Ein leerer Befund ist keine
        Entwarnung, und das darf beim Ablegen nicht still werden.

        Geschrieben wird nichts. Die Datei bleibt im Arbeitsspeicher
        (`_SpeicherRequest` in `serve.py`), auch eine grosse, und ist nach der
        Antwort weg.
        """
        if not request.files:
            return fehler("Keine Datei erhalten.",
                          schluessel="keine_datei")
        hinweise: list[Hinweis] = []
        # Die Seiten eines PDF gehen an den Balken.
        with z.lauf(lauf_kennung(), 1):
            text, fehlschlag = _word_ganz(hinweise)
            if text is None:
                text, fehlschlag = _datei_lesen(hinweise)
        if fehlschlag is not None:
            return fehlschlag
        if text is None:  # `_datei_lesen`: Text oder Fehlerantwort, nie keins
            raise RuntimeError("_datei_lesen ohne Text und ohne Fehler")
        # Hoechstens eine Leerzeile am Stueck (seit 2.7.0, `core/textform.py`).
        text = absaetze_straffen(text)
        if not text.strip():
            return leer(hinweise)
        antwort: dict[str, object] = {"original": text}
        if hinweise:
            antwort["hinweise"] = hinweise
        return jsonify(antwort)

    @app.post("/api/entsperren")
    def entsperren() -> ResponseReturnValue:
        """Ein PDF mit Passwort oeffnen (seit 3.5.0): zurueck kommt dasselbe
        PDF ohne Passwort. Die Oberflaeche arbeitet mit dieser Fassung weiter;
        gespeichert wird weder sie noch das Passwort."""
        datei = _eine_datei()
        if datei is None:
            return fehler("Bitte genau eine Datei.", schluessel="mehrere_dateien")
        if _name_von(datei).suffix.lower() != ".pdf":
            return fehler("Ein Passwort nimmt MASCHERA nur bei PDF an.",
                          schluessel="passwort_nur_pdf")
        try:
            with z.lauf(lauf_kennung(), 1):
                offen = pdf_entsperren(datei.read(), request.form.get("passwort") or "")
        except (Exception, SystemExit) as e:  # noqa: BLE001
            return begruendet(e, "Datei nicht lesbar", schluessel="datei_unlesbar")
        return send_file(io.BytesIO(offen), mimetype="application/pdf")

    @app.post("/api/anonymisieren")
    def anonymisieren() -> ResponseReturnValue:
        # Null Durchgaenge: hier zaehlen die Fenster des Modells, nicht die
        # Seiten der Datei davor.
        with z.lauf(lauf_kennung(), 0):
            return _anonymisieren()

    def _anonymisieren() -> ResponseReturnValue:
        hinweise: list[Hinweis] = []
        if z.ohne_modell:
            hinweise.extend(_hinweise_ohne_modell())

        # Text kommt entweder als JSON oder als Datei. Eine Datei laeuft durch
        # `_datei_lesen` — dieselbe Stelle, die auch `/api/lesen` benutzt,
        # damit Mail, PDF und Kodierung nicht zweimal verschieden behandelt
        # werden.
        daten: Any
        if request.files and request.form.get("als") == "docx":
            return _word_maskieren(hinweise)
        if request.files:
            daten = request.form
            text, fehlschlag = _datei_lesen(hinweise)
            if fehlschlag is not None:
                return fehlschlag
            if text is None:  # `_datei_lesen`: Text oder Fehlerantwort, nie keins
                raise RuntimeError("_datei_lesen ohne Text und ohne Fehler")
        else:
            daten = json_objekt()
            text = daten.get("text")
            if not isinstance(text, str):
                return fehler("Feld `text` fehlt oder ist kein Text.",
                              schluessel="feld_text")

        ergebnis = maskiere(daten, text, hinweise)
        return jsonify(ergebnis) if isinstance(ergebnis, dict) else ergebnis

    def _word_maskieren(hinweise: list[Hinweis]) -> ResponseReturnValue:
        """Word direkt maskieren (seit 3.0.0, P30-2): dieselbe Antwort wie
        sonst, dazu die maskierte Datei unter `datei` (Base64).

        Die Kette sieht den Koerper UND alles andere, was in der Datei Text
        traegt (Kopfzeilen, Kommentare …), in einem Lauf: so hat derselbe Name
        ueberall denselben Platzhalter, und das Woerterbuch ist eines. Die
        Antwort zeigt nur den Koerper, Zeichen fuer Zeichen derselbe Text wie
        nach `/api/lesen` (`docx_maske.py`).
        """
        datei = _eine_datei()
        if datei is None:
            return fehler("Bitte nur eine Datei auf einmal.",
                          schluessel="mehrere_dateien")
        if _name_von(datei).suffix.lower() not in WORD_MASKE:
            return fehler("Direkt maskieren geht nur mit Word (.docx).",
                          schluessel="als_nur_docx")
        roh = datei.read()

        def nur_text(e: BaseException) -> ResponseReturnValue:
            """Geht die Datei nicht, dann wenigstens der Text, wie ohne `als`.
            Der Grund geht ins Protokoll (nur die Art), der Anwender bekommt
            einen Hinweis statt einer Absage."""
            konsole(f"Word direkt nicht moeglich: "
                    f"{getattr(e, 'schluessel', None) or type(e).__name__}")
            datei.stream.seek(0)
            hinweise.append(hinweis(
                "word_direkt_nicht", "Diese Word-Datei lässt sich nicht direkt "
                "maskieren. Maskiert ist der Text; die Datei gibt es diesmal nicht."))
            text, fehlschlag = _datei_lesen(hinweise)
            if fehlschlag is not None:
                return fehlschlag
            if text is None:  # `_datei_lesen`: Text oder Fehlerantwort, nie keins
                raise RuntimeError("_datei_lesen ohne Text und ohne Fehler")
            ergebnis = maskiere(request.form, text, hinweise)
            return jsonify(ergebnis) if isinstance(ergebnis, dict) else ergebnis

        try:
            text, koerper, nicht = word_lesetext(roh)
        except (Exception, SystemExit) as e:  # noqa: BLE001
            return nur_text(e)
        ergebnis = maskiere(request.form, text, hinweise + nicht)
        if not isinstance(ergebnis, dict):
            return ergebnis
        try:
            antwort = nur_koerper(cast(MaskierAntwort, ergebnis), koerper)
        except ValueError as e:
            return nur_text(e)
        antwort["word"] = True
        return jsonify(antwort)

    def maskiere(daten: Any, text: str,
                 hinweise: list[Hinweis]) -> MaskierAntwort | ResponseReturnValue:
        """Der Maskierweg nach dem Einlesen: Vorlieben, Vorgaben der IT,
        eigene Regeln, Kette. Gibt die Antwort als Objekt oder eine
        Fehlerantwort zurueck.

        Seit 2.10.0 (S11) eine eigene Funktion: `/api/anonymisieren` und
        `/v1/mask` gehen denselben Weg, mit denselben Pruefungen. Eine Kopie
        fuer `/v1` haette beim naechsten neuen Schalter (etwa einer Vorgabe der
        IT) eine Luecke gehabt.
        """
        if not text.strip():
            return leer(hinweise)

        def flagge(schluessel: str, vorgabe: bool) -> bool:
            return wahrheitswert(daten.get(schluessel, vorgabe), vorgabe)

        woerterbuch = flagge("woerterbuch", True)
        regeln_an = flagge("regeln", True)
        auch_bspd = flagge("auch_bspd", False)

        # `ohne` fehlt ganz -> die gespeicherten Vorlieben gelten. Steht es da,
        # auch als leere Liste, gilt genau das und sonst nichts. Sonst waere
        # nicht ausdrueckbar: «diesmal alles maskieren».
        gespeichert = False
        if "ohne" in daten:
            roh: Any = daten.get("ohne")
            if isinstance(roh, str):
                roh = [x for x in roh.replace(",", " ").split() if x]
            # `or []` liess `false`, `0`, `null` und `{}` als leere Liste durch.
            if not isinstance(roh, list) or any(not isinstance(t, str)
                                                for t in roh):
                return fehler("Feld `ohne` ist keine Tagliste.",
                              schluessel="feld_ohne")
            ohne = set(roh)
        else:
            # Ohne die Pflicht-Tags der IT: der Hinweis nannte sie sonst als
            # Klartext, obwohl sie maskiert werden (Durchsicht 8.12.2026, D6).
            ohne = vorlieben.lade() - z.vorgaben.pflicht_tags
            gespeichert = True
            if ohne:
                hinweise.append(hinweis(
                    "vorlieben",
                    "Aus den gespeicherten Vorlieben im Klartext: "
                    + ", ".join(sorted(ohne)),
                    tags=", ".join(sorted(ohne))))

        # Pflicht-Tags der IT (seit 2.9.0): ausdruecklich verlangt ist es eine
        # Absage, aus den gespeicherten Vorlieben faellt der Tag still weg
        # (er stammt aus der Zeit vor der Vorgabe, `/api/vorlieben` zeigt ihn
        # schon nicht mehr).
        gesperrt = ohne & z.vorgaben.pflicht_tags
        if gesperrt and not gespeichert:
            return fehler(f"Von der IT vorgegeben, nie Klartext: {sorted(gesperrt)}",
                          schluessel="vorgabe_pflicht_tag",
                          tags=", ".join(sorted(gesperrt)))
        ohne -= gesperrt

        bekannt = {t.tag for t in z.pack.get_tags()}
        unbekannt = sorted(ohne - bekannt)
        if unbekannt:
            return fehler(f"Unbekannte Tags bei `ohne`: {unbekannt}",
                          schluessel="ohne_tags_unbekannt",
                          tags=", ".join(unbekannt))
        # Gespeicherte Vorlieben sind beim Speichern bestaetigt worden
        # (`PUT /api/vorlieben` verlangt `auch_bspd`). Hier noch einmal zu fragen,
        # hiess: wer ein besonders schuetzenswertes Tag dauerhaft auf Klartext
        # stellte, konnte danach gar nicht mehr maskieren, denn die Oberflaeche
        # schickt beim Maskieren weder `ohne` noch `auch_bspd` (Gegenpruefung
        # 28.11.2026). Die Bestaetigung je Lauf gilt fuer ein mitgeschicktes `ohne`.
        try:
            vorlieben.pruefe(ohne, z.pack, auch_bspd or gespeichert)
        except vorlieben.Abgelehnt as e:
            return abgelehnt(e)

        if not woerterbuch:
            hinweise.append(hinweis(
                "ohne_woerterbuch",
                "Ohne Wörterbuch: keine Rückwandlung möglich. Übersehene "
                "Angaben bleiben trotzdem im Text, also vor dem Weitergeben "
                "prüfen."))

        try:
            regeln = z.regeln(regeln_an)
        except SystemExit as e:  # `user_rules` meldet Fehler so
            return begruendet(e, "Regeldatei fehlerhaft",
                              schluessel="regeldatei_fehlerhaft")
        if regeln:
            hinweise.append(hinweis(
                "eigene_regeln",
                f"Eigene Regeln angewendet ({len(regeln)}): "
                + ", ".join(r.bezeichnung for r in regeln),
                anzahl=len(regeln),
                namen=", ".join(r.bezeichnung for r in regeln)))

        # Eine eigene Regel, die zu lange rechnet, bricht nach
        # `user_rules.LAUFZEIT_JE_REGEL` ab (G13). Das ist ein `Abbruch`, also
        # ein `SystemExit`: ungefangen naehme er den Arbeitsprozess mit.
        try:
            with z.sperre:
                stand = seitenstand.aktuell()
                if stand is not None:
                    stand.pruefen()     # abgebrochen, waehrend sie wartete
                return _durchlauf(z, text, ohne, woerterbuch, regeln, hinweise)
        except Abbruch as e:
            return begruendet(e, "Nicht maskiert",
                              schluessel="regeldatei_fehlerhaft")

    def _ausgabe_name(stamm: str, tags: bool) -> str:
        """Der Name der Datei, die zurueckgeht: genau wie die abgelegte, dazu
        `_masc_and_tags` oder `_black_no_tags` (Entscheid 13.12.2026). Den
        Namen selbst aendert MASCHERA nicht: maskiert («ORG_DATE_tags») half er
        niemandem, und wer ihn anders will, benennt die Datei um. Die Endung
        sagt, was die Datei ist, und das versteht jeder.
        """
        return _sicherer_name((stamm or "maschera")
                              + ("_masc_and_tags" if tags else "_black_no_tags"))

    def _woerterbuch_feld() -> dict[str, str] | None:
        """Das Feld `woerterbuch` eines Formulars, oder None."""
        try:
            wb = json.loads(request.form.get("woerterbuch") or "")
        except ValueError:
            return None
        if not isinstance(wb, dict) or not all(
                isinstance(k, str) and isinstance(v, str) and PLACEHOLDER_RE.fullmatch(k)
                for k, v in wb.items()):
            return None
        return wb

    @app.post("/api/dokument")
    def dokument() -> ResponseReturnValue:
        """Das maskierte Dokument im Format der abgelegten Datei (seit 3.0.0):
        Word maskiert (P30-2), PDF geschwaerzt (P30-3).

        Gebaut aus dem WOERTERBUCH, wie es die Oberflaeche gerade hat, nicht
        aus den Spannen des Laufs: in 02 lassen sich Masken von Hand setzen,
        entfernen und umbenennen, und ein von Hand nachmaskierter Name muss
        auch in der Datei verschwinden. Jeder Wert wird ueberall ersetzt, an
        Wortgrenzen (Buchstaben und Ziffern), der laengere zuerst; dieselbe
        Regel wie `wertMaskieren()` in der Oberflaeche und wie die Propagation
        der Kette. Die Spannen beziehen sich auf den gestrafften Text, wie ihn
        `/api/lesen` liefert.

        Geschrieben wird nichts: die Datei geht als Antwort zurueck.
        """
        datei = _eine_datei()
        if datei is None:
            return fehler("Bitte genau eine Datei.", schluessel="mehrere_dateien")
        name = _name_von(datei)
        endung = name.suffix.lower()
        weise = _bauweise(endung)
        if weise is None:
            return fehler("Dieses Format gibt es nicht als maskierte Datei.",
                          schluessel="dokument_format")
        wb = _woerterbuch_feld()
        if wb is None:
            return fehler("Feld `woerterbuch` fehlt oder ist keines.",
                          schluessel="feld_woerterbuch")
        # Mit Tags (Vorgabe) steht der Platzhalter im schwarzen Block und die
        # Antwort einer KI laesst sich zurueckwandeln; ohne (`tags=0`) ist die
        # Datei echt geschwaerzt: fester Block, leerer Balken.
        tags_feld = request.form.get("tags", "1")
        if tags_feld not in ("0", "1"):
            return fehler("Feld `tags` ist 0 oder 1.", schluessel="feld_tags")
        tags = tags_feld == "1"
        # Was die Nachlese noch findet, haelt die Datei nicht mehr zurueck
        # (seit 3.0.0, Entscheid 15.12.2026): sie geht hinaus, und
        # `X-Maschera-Rest` sagt, welcher Platzhalter wo stehen blieb. Nie
        # der Wert.
        with nachlese.melden() as rest:
            try:
                with z.lauf(lauf_kennung(), weise.abschnitte):
                    neu, aus_endung, art = weise.bauen(datei.read(), endung, wb, tags)
            except (Exception, SystemExit) as e:  # noqa: BLE001
                return begruendet(e, weise.vorsatz, schluessel=weise.schluessel)
            return _mit_rest(rest, send_file(
                io.BytesIO(neu), as_attachment=True, mimetype=art,
                download_name=_ausgabe_name(name.stem, tags) + aus_endung))


    @app.post("/api/dokument-zurueck")
    def dokument_zurueck() -> ResponseReturnValue:
        """Eine bearbeitete Datei mit den echten Werten (seit 3.5.0): der
        Gegenweg zu `/api/dokument` fuer Word, PowerPoint, Excel, OpenDocument
        und reinen Text. Aus einem PDF oder Bild fuehrt kein Weg zurueck.

        Geschrieben wird nichts: die Datei geht als Antwort zurueck.
        `X-Maschera-Rueckweg` nennt, wie viele Platzhalter ersetzt sind und
        welche das Woerterbuch nicht kennt.
        """
        datei = _eine_datei()
        if datei is None:
            return fehler("Bitte genau eine Datei.", schluessel="mehrere_dateien")
        name = _name_von(datei)
        endung = name.suffix.lower()
        art = {**WORD_MASKE, **BUERO_MASKE, **TEXTARTEN}.get(endung)
        if art is None:
            return fehler("Zurückwandeln geht mit Word, PowerPoint, Excel, OpenDocument "
                          "und Text.", schluessel="rueckweg_format")
        wb = _woerterbuch_feld()
        if not wb:
            return fehler("Feld `woerterbuch` fehlt oder ist keines.",
                          schluessel="feld_woerterbuch")
        try:
            with z.lauf(lauf_kennung(), 1):
                neu, ersetzt, fehlend = datei_zurueck(datei.read(), endung, wb)
        except (Exception, SystemExit) as e:  # noqa: BLE001
            return begruendet(e, "Datei nicht zurueckgewandelt",
                              schluessel="rueckweg_nicht_geschrieben")
        stamm = re.sub(r"(_masc_and_tags)+", "", name.stem) or "maschera"
        antwort = send_file(io.BytesIO(neu), as_attachment=True, mimetype=art,
                            download_name=_sicherer_name(stamm + "_unmasked") + endung)
        antwort.headers["X-Maschera-Rueckweg"] = json.dumps(
            {"ersetzt": ersetzt, "fehlend": fehlend[:50]}, ensure_ascii=True)
        return antwort

    # -- Fortschritt --------------------------------------------------------

    @app.get("/api/fortschritt")
    def fortschritt() -> ResponseReturnValue:
        """Wie weit ist der Durchgang mit der Kennung `lauf`?

        Nimmt `z.sperre` NICHT: der Lauf haelt sie die ganze Zeit, und wer hier
        wartete, bekaeme die Antwort erst, wenn es nichts mehr zu melden gibt.
        Es steht nichts Vertrauliches darin: drei Zahlen und ein Wort.
        """
        return jsonify(z.stand(gueltige_kennung(request.args.get("lauf"))))

    @app.post("/api/abbruch")
    def abbruch() -> ResponseReturnValue:
        """Einen laufenden Durchgang beenden. Die Kennung kennt nur, wer ihn
        gestartet hat; sie ist gewuerfelt."""
        kennung = gueltige_kennung(json_objekt().get("lauf"))
        if not kennung:
            return fehler("Feld `lauf` fehlt oder ist keine Kennung.",
                          schluessel="feld_lauf")
        return jsonify({"abgebrochen": z.abbrechen(kennung)})

    # -- Zurueckwandeln -----------------------------------------------------

    @app.post("/api/zurueckwandeln")
    def zurueckwandeln() -> ResponseReturnValue:
        daten = json_objekt()
        ergebnis = zurueck(daten.get("text"), daten.get("woerterbuch"))
        return jsonify(ergebnis) if isinstance(ergebnis, dict) else ergebnis

    def zurueck(text: Any, wb: Any) -> ZurueckAntwort | ResponseReturnValue:
        """Platzhalter zurueck in den Klartext; eine Stelle fuer
        `/api/zurueckwandeln` und `/v1/unmask` (seit 2.10.0, S11)."""
        if not isinstance(text, str):
            return fehler("Feld `text` fehlt oder ist kein Text.",
                          schluessel="feld_text")
        if not isinstance(wb, dict) or any(not isinstance(w, str)
                                           for w in wb.values()):
            return fehler("Feld `woerterbuch` fehlt oder ist kein Objekt.",
                          schluessel="feld_woerterbuch")

        # Was NICHT zugeordnet werden konnte, ist der wichtige Teil: das
        # Sprachmodell schreibt Platzhalter um. Deshalb erst zaehlen, dann
        # ersetzen — `restore` schweigt darueber.
        gefunden = [m.group(0) for m in PLACEHOLDER_RE.finditer(text)]
        fehlend = sorted({p for p in gefunden if p not in wb})
        ersetzt = sum(1 for p in gefunden if p in wb)

        hinweise: list[Hinweis] = []
        # Ein umgeschriebener Platzhalter unterscheidet sich meist nur in der
        # Gross-/Kleinschreibung — `[NAME_1]` statt `[Name_1]`. Das hier still
        # zu beheben waere falsch: dann ersetzt der Server etwas, das so nie
        # vergeben wurde. Gemeldet wird es trotzdem, sonst sucht der Anwender
        # an der falschen Stelle.
        klein = {k.lower(): k for k in wb}
        for p in fehlend:
            treffer = klein.get(p.lower())
            if treffer:
                hinweise.append(hinweis(
                    "schreibweise",
                    f"{p} unterscheidet sich von {treffer} nur in der "
                    f"Schreibweise. Nicht ersetzt.",
                    platzhalter=p, treffer=treffer))

        antwort: ZurueckAntwort = {
            "text": restore(text, wb),
            "ersetzt": ersetzt,
            "nicht_gefunden": fehlend,
            "hinweise": hinweise,
        }
        return antwort

    # Die Schnittstelle fuer andere Programme (seit 2.10.0, S11) geht durch
    # dieselben zwei Funktionen.
    from app import dienst_v1
    dienst_v1.registriere(app, z, maskiere, _datei_lesen, zurueck)


def nur_koerper(e: MaskierAntwort, n: int) -> dict[str, Any]:
    """Die Antwort auf den ganzen Lesetext einer Word-Datei, gekuerzt auf den
    Koerper (die ersten `n` Zeichen). Der maskierte Text wird aus den Spannen
    neu gebaut und muss der Anfang des maskierten Lesetexts sein; sonst
    stimmte etwas an den Lagen nicht, und es gibt keine Datei."""
    original = e["original"][:n]
    spans: list[dict[str, Any]] = [dict(s, end=min(s["end"], n))
                                   for s in e["spans"] if s["start"] < n]
    teile: list[str] = []
    pos = 0
    for s in sorted(spans, key=lambda x: x["start"]):
        if s["platzhalter"] and s["start"] >= pos:
            teile += [original[pos:s["start"]], s["platzhalter"]]
            pos = s["end"]
    teile.append(original[pos:])
    maskiert = "".join(teile)
    if not e["maskiert"].startswith(maskiert):
        raise ValueError("maskierter Koerper weicht ab")
    maskierte = sum(s["end"] - s["start"] for s in spans if s["platzhalter"])
    kennzahlen = dict(e["kennzahlen"], zeichen=len(original), maskiert=maskierte,
                      anteil=round(maskierte / max(1, len(original)), 3),
                      fundstellen=len(spans))
    return dict(e, original=original, maskiert=maskiert, spans=spans,
                kennzahlen=kennzahlen)


