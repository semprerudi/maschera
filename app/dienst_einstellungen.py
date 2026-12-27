"""Endpunkte fuer die Einstellungen des Anwenders: Regeln, Klartext-Tags,
Vorlagen, Einstellungen. Alle schreiben nur auf ausdruecklichen Befehl.

Seit 2.7.0 eine eigene Datei, vorher in `serve.baue()` (Gesamtanalyse G3).
"""
from __future__ import annotations

from pathlib import Path

from flask import Flask, jsonify, request

from core import einstellungen, pfade, user_rules, vorlagen, vorlieben
from app.dienst_antworten import abgelehnt, begruendet, fehler, json_objekt, warnung
from app.dienst_hilfen import (_lies_roh,
                           kurzpfad, wahrheitswert)
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from flask.typing import ResponseReturnValue
    from app.serve import Zustand


def registriere(app: Flask, z: Zustand) -> None:
    def _feste_dienste() -> dict[str, Any]:
        """Die Dienste der IT, wenn sie welche vorgibt; sonst nichts."""
        if z.vorgaben.dienste is None:
            return {"dienste_fest": False}
        return {"dienste": z.vorgaben.dienste, "dienste_fest": True}

    # -- Eigene Regeln ------------------------------------------------------

    @app.get("/api/regeln")
    def regeln_lesen() -> ResponseReturnValue:
        pfad = Path(z.regeln_pfad) if z.regeln_pfad else user_rules.vorgabe()
        # Der Schalter (seit 2.10.0): ohne eigene Datei stehen die zwei
        # Beispiele im Feld, ausgeschaltet. Die Zeile `active:` zeigt das Feld
        # nicht; sie ist der Schalter darunter.
        vorhanden = pfad.is_file()
        schalter = {"an": vorhanden and user_rules.ist_aktiv(pfad),
                    "beispiel": not vorhanden}
        feld = (user_rules.ohne_schalter(_lies_roh(pfad)) if vorhanden
                else user_rules.BEISPIEL)
        # Nicht ueber `z.regeln(True)`, weil dort die Altlasten nicht
        # durchkommen. Dieselbe Funktion mit einem Argument mehr — kein zweiter
        # Ladeweg.
        altlasten: set[str] = set()
        # Die Regeln der IT, damit eine Kollision vermeidbar ist (B2), und in
        # BEIDEN Antworten: gerade wenn die eigene Datei an einer Regel der IT
        # scheitert, muss die Oberflaeche zeigen, an welcher (D9-D8).
        zentral = [{"id": r.id, "bezeichnung": r.bezeichnung,
                    "platzhalter": r.platzhalter} for r in z.vorgaben.regeln]
        try:
            regeln = user_rules.lade(z.regeln_pfad, z.pack, altlasten)
            user_rules.gegen_zentral(regeln, list(z.vorgaben.regeln))
        except SystemExit as e:
            # Ein Fehler in einer Antwort mit Kennung 200: die gespeicherte
            # Regeldatei ist kaputt, der ROHTEXT wird trotzdem geliefert, damit die
            # Oberflaeche ihn zum Bearbeiten anzeigen kann. Deshalb kein
            # `fehler(...)`, aber dieselben drei Felder.
            #
            # Die Begruendung wie ueberall: der eigene Schluessel, wenn es einen
            # gibt, sonst der allgemeine — nie der Rohtext als `{grund}`.
            if getattr(e, "schluessel", None):
                # getattr: die Ausnahme ist allgemein typisiert (B009).
                schluessel, werte = getattr(e, "schluessel"), getattr(e, "werte", {})  # noqa: B009
            else:
                schluessel, werte = "regeldatei_fehlerhaft", {}
            return jsonify({"pfad": kurzpfad(pfad), "yaml": feld, **schalter,
                            "regeln": [], "zentral": zentral,
                            # Ein fester Satz, nie der Text einer Ausnahme: die
                            # Oberflaeche uebersetzt ueber den Schluessel. Vorher
                            # `str(e)`, und darin stand bis v566 der englische
                            # Text des YAML-Lesers (CodeQL py/stack-trace-exposure).
                            "fehler": "Regeldatei fehlerhaft",
                            "fehler_schluessel": schluessel,
                            "fehler_werte": werte})
        return jsonify({
            "pfad": kurzpfad(pfad),
            "yaml": feld,
            **schalter,
            "regeln": [
                {"id": r.id, "bezeichnung": r.bezeichnung,
                 "platzhalter": r.platzhalter, "tag": r.tag,
                 "stufe": r.recognizer.stage}
                for r in regeln
            ],
            "zentral": zentral,
            # «Veraltet» und nicht «deutsch»: in `altlasten` steht auch `stage`, und
            # `stage` ist kein deutscher Schluessel.
            **(warnung(
                schluessel="regeln_veraltete_schluessel",
                text="Diese Regeldatei benutzt veraltete Schlüssel. "
                     "Sie werden weiter gelesen oder übergangen: "
                     + "; ".join(sorted(altlasten)),
                umbenennungen="; ".join(sorted(altlasten)))
               if altlasten else
               warnung(schluessel="regeln_gelesen",
                       text="Wer die Regeln ändert, ändert das "
                            "Messergebnis.")),
        })

    @app.put("/api/regeln")
    def regeln_schreiben() -> ResponseReturnValue:
        daten = json_objekt()
        roh = daten.get("yaml")
        if not isinstance(roh, str):
            return fehler("Feld `yaml` fehlt oder ist kein Text.",
                          schluessel="feld_yaml")
        # `an` (seit 2.10.0) setzt den Schalter als Zeile `active:`. Fehlt es,
        # gilt, was im Text steht; ein Aufrufer ohne Schalter bleibt, wie er war.
        an = daten.get("an")
        if an is not None and not isinstance(an, bool):
            return fehler("Feld `an` ist true oder false.", schluessel="feld_an")
        if an is not None:
            roh = user_rules.mit_schalter(roh, an)

        # ⚠️ Erst pruefen, dann schreiben. Eine kaputte Regeldatei legt jeden
        # weiteren Lauf lahm — und zwar erst beim naechsten Dokument, nicht
        # beim Speichern. Geprueft wird gegen dieselbe Funktion, die spaeter
        # laedt, nicht gegen eine zweite Fassung davon.
        # Aus dem Text, nicht ueber eine temporaere Datei (seit 2.9.0, wie
        # die Dokumente in O8-G5): Regeln koennen Namen tragen.
        try:
            geprueft = user_rules.lade_text(roh, z.pack)
            user_rules.gegen_zentral(geprueft, list(z.vorgaben.regeln))
        except SystemExit as e:
            return begruendet(e, "Regeln abgelehnt",
                              schluessel="regeln_abgelehnt")
        except Exception as e:  # noqa: BLE001
            return begruendet(e, "Regeln nicht lesbar",
                              schluessel="regeln_unlesbar")

        pfad = Path(z.regeln_pfad) if z.regeln_pfad else user_rules.vorgabe()
        try:
            pfade.schreibe_privat(pfad, roh)
        except OSError as e:
            return begruendet(e, "Nicht gespeichert",
                              schluessel="nicht_gespeichert")
        aus = an is False or (an is None and not user_rules.ist_aktiv(pfad))
        if aus:
            return jsonify({
                "pfad": kurzpfad(pfad), "regeln": len(geprueft), "an": False,
                **warnung(schluessel="regeln_aus",
                          text=f"Eigene Regeln ausgeschaltet ({len(geprueft)} "
                               "bleiben gespeichert).",
                          anzahl=len(geprueft)),
            })
        return jsonify({
            "pfad": kurzpfad(pfad),
            "an": True,
            "regeln": len(geprueft),
            # Die Zahl steht in der Meldung (Issue #24): «Gespeichert» allein
            # sagte nicht, ob ueberhaupt eine Regel erkannt wurde.
            **warnung(schluessel="regeln_gespeichert",
                      text=f"Gespeichert, {len(geprueft)} Regeln geladen. "
                           "Das Messergebnis ändert sich damit.",
                      anzahl=len(geprueft)),
        })

    # -- Klartext-Vorlieben -------------------------------------------------
    #
    # Lesen und schreiben, was ohne `ohne` gilt. Geschrieben wird nach
    # `~/.config/maschera/`, nur auf ausdruecklichen Befehl, nie beilaeufig
    # beim Maskieren.

    @app.get("/api/vorlieben")
    def vorlieben_lesen() -> ResponseReturnValue:
        gesetzt = vorlieben.lade()
        bspd = {t.tag for t in z.pack.get_tags() if t.bspd}
        # Was gespeichert ist, muss nicht mehr gueltig sein: ein Tag kann
        # zwischenzeitlich aus der Taxonomie verschwunden sein. Das gehoert
        # gemeldet, nicht stillschweigend gefiltert.
        bekannt = {t.tag for t in z.pack.get_tags()}
        unbekannt = sorted(gesetzt - bekannt)
        # Pflicht-Tags der IT (seit 2.9.0) gelten nie als Klartext, auch wenn
        # sie aus der Zeit davor noch in der Datei stehen.
        pflicht = z.vorgaben.pflicht_tags
        gesetzt -= pflicht
        return jsonify({
            "klartext": sorted(gesetzt),
            "bspd": sorted(gesetzt & bspd),
            "unbekannt": unbekannt,
            "pflicht": sorted(pflicht),
            "kaputt": vorlieben.kaputt(),
            "pfad": kurzpfad(vorlieben.pfad()),
            **warnung(schluessel="klartext_gelesen",
                      text="Diese Tags bleiben dauerhaft im Klartext."),
        })

    @app.put("/api/vorlieben")
    def vorlieben_schreiben() -> ResponseReturnValue:
        daten = json_objekt()
        roh = daten.get("klartext")
        if not isinstance(roh, list) or any(not isinstance(t, str)
                                            for t in roh):
            return fehler("Feld `klartext` fehlt oder ist keine Tagliste.",
                          schluessel="feld_klartext")

        gesperrt = sorted(set(roh) & z.vorgaben.pflicht_tags)
        if gesperrt:
            return fehler(f"Von der IT vorgegeben, nie Klartext: {gesperrt}",
                          schluessel="vorgabe_pflicht_tag",
                          tags=", ".join(gesperrt))

        # Geprueft wird gegen dieselbe Funktion, die spaeter laedt —
        # `vorlieben.speichere` ruft `vorlieben.pruefe`. Unbekannte Tags werden
        # abgelehnt statt ignoriert, und besonders schuetzenswerte Tags verlangen
        # `auch_bspd`. Dasselbe verlangt `/api/anonymisieren` fuer `ohne`; waere es
        # hier anders, liesse sich die Wache umgehen, indem man den Tag dauerhaft
        # setzt statt ihn einmal mitzuschicken.
        try:
            # `wahrheitswert`, nicht `bool`: `bool("false")` ist wahr, und so
            # liess sich die Bestaetigung mit «false» geben (Gegenpruefung
            # 27.11.2026). Dieselbe Lesart wie bei `/api/anonymisieren`.
            vorlieben.speichere(set(roh), z.pack,
                                wahrheitswert(daten.get("auch_bspd", False)))
        except vorlieben.Abgelehnt as e:
            return abgelehnt(e)
        except OSError as e:
            return begruendet(e, "Nicht gespeichert",
                              schluessel="nicht_gespeichert")

        gesetzt = vorlieben.lade() - z.vorgaben.pflicht_tags
        bspd = {t.tag for t in z.pack.get_tags() if t.bspd}
        return jsonify({
            "klartext": sorted(gesetzt),
            "bspd": sorted(gesetzt & bspd),
            "pflicht": sorted(z.vorgaben.pflicht_tags),
            "pfad": kurzpfad(vorlieben.pfad()),
            **warnung(schluessel="klartext_gespeichert",
                      text="Gespeichert. Diese Tags bleiben dauerhaft im "
                           "Klartext, auch in künftigen Dokumenten."),
        })

    # -- Prompt-Vorlagen ----------------------------------------------------
    #
    # Dieselbe Bauart wie `/api/vorlieben`: geprueft wird gegen dieselbe
    # Funktion, die spaeter laedt, und eine abgelehnte Liste laesst die
    # bestehende Datei unberuehrt.
    #
    # Ein Prompt kann Personendaten enthalten. Verhindern laesst sich das
    # nicht — die Warnung in jeder Antwort ist das, was das Werkzeug tun kann.

    WARNUNG = ("Vorlagen liegen dauerhaft im Klartext auf der Platte. "
               "Keine Personendaten in eine Vorlage schreiben.")

    @app.get("/api/vorlagen")
    def vorlagen_lesen() -> ResponseReturnValue:
        return jsonify({
            "vorlagen": vorlagen.lade(),
            "kaputt": vorlagen.kaputt(),
            "pfad": kurzpfad(vorlagen.pfad()),
            **warnung(schluessel="vorlagen_klartext", text=WARNUNG),
        })

    @app.put("/api/vorlagen")
    def vorlagen_schreiben() -> ResponseReturnValue:
        daten = json_objekt()
        try:
            vorlagen.speichere(daten.get("vorlagen"))
        except vorlagen.Abgelehnt as e:
            return abgelehnt(e)
        except OSError as e:
            return begruendet(e, "Nicht gespeichert",
                              schluessel="nicht_gespeichert")
        return jsonify({
            "vorlagen": vorlagen.lade(),
            "pfad": kurzpfad(vorlagen.pfad()),
            **warnung(schluessel="vorlagen_klartext", text=WARNUNG),
        })

    # -- Einstellungen ------------------------------------------------------
    #
    # Adresse, Port, Dienste und die Fensterschalter — nichts, was ein
    # Geheimnis ist. Ein Feld fuer API-Schluessel gibt es nicht: MASCHERA
    # sendet nichts selbst.

    @app.get("/api/einstellungen")
    def einstellungen_lesen() -> ResponseReturnValue:
        return jsonify({**_ohne_fingerabdruck(einstellungen.lade()),
                        **_feste_dienste(),
                        "kaputt": einstellungen.kaputt(),
                        # false = noch nie gespeichert: die Oberflaeche beginnt
                        # dann in der Sprache des Geraets statt auf Deutsch.
                        "eigene": einstellungen.pfad().exists(),
                        "pfad": kurzpfad(einstellungen.pfad())})

    @app.put("/api/einstellungen")
    def einstellungen_schreiben() -> ResponseReturnValue:
        # Dienste der IT (seit 2.9.0) setzt `_feste_dienste()` beim Lesen und
        # in der Antwort durch. Die Oberflaeche kennt dann nur die Liste der
        # IT und schickt sie zurueck; gespeichert bleiben deshalb die eigenen,
        # die schon in der Datei stehen. Hebt die IT die Vorgabe auf, hat der
        # Benutzer sie wieder, statt der Liste der IT.
        roh = request.get_json(silent=True)
        if z.vorgaben.dienste is not None and isinstance(roh, dict):
            roh = {**roh, "dienste": einstellungen.lade()["dienste"]}
        try:
            sauber = einstellungen.speichere(roh)
        except einstellungen.Abgelehnt as e:
            return abgelehnt(e)
        except OSError as e:
            return begruendet(e, "Nicht gespeichert",
                              schluessel="nicht_gespeichert")
        return jsonify({**_ohne_fingerabdruck(sauber), **_feste_dienste(),
                        "pfad": kurzpfad(einstellungen.pfad()),
                        **warnung(schluessel="einstellungen_gespeichert",
                                  text="Gespeichert.")})

    # -- Schnittstelle fuer andere Programme (seit 2.10.0, S11) -------------

    @app.post("/api/schnittstelle")
    def schnittstelle_ein() -> ResponseReturnValue:
        """Einschalten, oder einen neuen Schluessel: der alte gilt danach
        nicht mehr. Der Schluessel steht NUR in dieser Antwort; gespeichert
        ist sein Fingerabdruck.

        Nur im Fenster: ohne Fenster gibt es keinen Schluessel, der `/v1/`
        schuetzt (`v1_nur_mit_schluessel`), und ein Schalter, der nichts
        bewirkt, waere eine falsche Zusage.
        """
        if not app.config.get("SITZUNG"):
            return fehler("Nur im MASCHERA-Fenster. Auf dem Server regelt der "
                          "Anmelde-Proxy den Zugang zu /v1.", 409,
                          schluessel="schnittstelle_nur_fenster")
        try:
            schluessel = einstellungen.schnittstelle_einschalten()
        except OSError as e:
            return begruendet(e, "Nicht gespeichert",
                              schluessel="nicht_gespeichert")
        return jsonify({"schnittstelle_an": True, "schluessel": schluessel})

    @app.delete("/api/schnittstelle")
    def schnittstelle_aus() -> ResponseReturnValue:
        try:
            einstellungen.schnittstelle_ausschalten()
        except OSError as e:
            return begruendet(e, "Nicht gespeichert",
                              schluessel="nicht_gespeichert")
        return jsonify({"schnittstelle_an": False})


def _ohne_fingerabdruck(e: dict[str, Any]) -> dict[str, Any]:
    """Der Fingerabdruck des Schluessels bleibt in der Datei; die Oberflaeche
    braucht nur, ob die Schnittstelle an ist."""
    return {k: v for k, v in e.items() if k != "schnittstelle_hash"}
