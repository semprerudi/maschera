"""Endpunkte zum Maskieren: lesen, maskieren, Fortschritt, zurueckwandeln.

Seit 2.7.0 eine eigene Datei, vorher in `serve.baue()` (Gesamtanalyse G3).
`_durchlauf` bleibt in `serve.py` beim Zustand und kommt als Argument.
"""
from __future__ import annotations

from pathlib import Path

from flask import Flask, jsonify, request

from core import vorlieben
from core.dokumente import ALLE, lies_daten
from core.hinweise import Abbruch, hinweis
from core.masking import PLACEHOLDER_RE, restore
from core.textform import absaetze_straffen
from app.dienst_antworten import abgelehnt, begruendet, fehler, json_objekt, leer
from app.antwortformen import Hinweis, MaskierAntwort, ZurueckAntwort
from app.dienst_hilfen import (_hinweise_ohne_modell, _sicherer_name, wahrheitswert)
from collections.abc import Callable
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from flask.typing import ResponseReturnValue
    from app.serve import Zustand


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
        # Eine Datei je Anfrage. Kamen mehrere, las MASCHERA still nur die
        # erste (Gesamtanalyse 1.12.2026, G14); jetzt eine Absage.
        if sum(len(request.files.getlist(k)) for k in request.files) > 1:
            return None, fehler("Bitte nur eine Datei auf einmal.",
                                schluessel="mehrere_dateien")
        datei = next(iter(request.files.values()))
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
        name = _sicherer_name(Path(datei.filename or "").name)
        endung = Path(name).suffix.lower()
        if endung not in ALLE:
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

    @app.post("/api/lesen")
    def lesen() -> ResponseReturnValue:
        """Eine Datei zu Text machen — und SONST NICHTS.

        Ablegen soll einlesen, nicht maskieren. Maskieren ist die Handlung, um
        die es in diesem Werkzeug geht; sie hat einen eigenen Knopf, weil sie
        eine Entscheidung ist. Etwas, das von selbst laeuft, weil eine Datei ins
        Fenster gezogen wurde, ist keine Entscheidung mehr.

        Gelesen wird trotzdem im SERVER, nicht im Browser: PDF und DOCX gehen
        dort ohnehin nicht, und der leere Befund — Scan ohne Textebene — muss aus
        derselben Quelle kommen wie sonst. Ein leerer Befund ist keine
        Entwarnung, und das darf beim Ablegen nicht still werden.

        Geschrieben wird nichts. Die Datei liegt fuer die Dauer des Lesens in
        einem temporaeren Verzeichnis und ist danach weg.
        """
        if not request.files:
            return fehler("Keine Datei erhalten.",
                          schluessel="keine_datei")
        hinweise: list[Hinweis] = []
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

    @app.post("/api/anonymisieren")
    def anonymisieren() -> ResponseReturnValue:
        hinweise: list[Hinweis] = []
        if z.ohne_modell:
            hinweise.extend(_hinweise_ohne_modell())

        # Text kommt entweder als JSON oder als Datei. Eine Datei laeuft durch
        # `_datei_lesen` — dieselbe Stelle, die auch `/api/lesen` benutzt,
        # damit Mail, PDF und Kodierung nicht zweimal verschieden behandelt
        # werden.
        daten: Any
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
                antwort = _durchlauf(z, text, ohne, woerterbuch, regeln,
                                     hinweise)
        except Abbruch as e:
            return begruendet(e, "Eigene Regel abgebrochen",
                              schluessel="regeldatei_fehlerhaft")
        return jsonify(antwort)

    # -- Fortschritt --------------------------------------------------------

    @app.get("/api/fortschritt")
    def fortschritt() -> ResponseReturnValue:
        """Wie weit ist der laufende Durchgang?

        Nimmt `z.sperre` NICHT: der Lauf haelt sie die ganze Zeit, und wer hier
        wartete, bekaeme die Antwort erst, wenn es nichts mehr zu melden gibt.
        Es steht nichts Vertrauliches darin: drei Zahlen und ein Wort.
        """
        return jsonify(z.stand())

    # -- Zurueckwandeln -----------------------------------------------------

    @app.post("/api/zurueckwandeln")
    def zurueckwandeln() -> ResponseReturnValue:
        daten = json_objekt()
        text = daten.get("text")
        wb = daten.get("woerterbuch")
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
        return jsonify(antwort)
