"""Endpunkte zum Dienst selbst: Zustand, neueste Fassung, Tags.

Seit 2.7.0 eine eigene Datei, vorher in `serve.baue()` (Gesamtanalyse G3).
"""
from __future__ import annotations

import platform
import sys

from flask import Flask, jsonify, request

from core import neueste
from core.dokumente import ALLE
from app import dienst_meldung
from app.dienst_antworten import ereignisse, fehler, merke
from app.antwortformen import ZustandAntwort
from app.dienst_maskieren import ALTE_ENDUNGEN
from app.dienst_hilfen import (MAX_UPLOAD, WIRTE_LOKAL, _hinweise_ohne_modell, kurzpfad, paketart, wirt_von)
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from flask.typing import ResponseReturnValue
    from app.serve import Zustand


def registriere(app: Flask, z: Zustand, VERSION: str) -> None:
    # -- Zustand ------------------------------------------------------------

    @app.get("/api/zustand")
    def zustand() -> ResponseReturnValue:
        """Laeuft der Server, welches Modell, welcher Labelvertrag.

        Auch die Portpruefung der Oberflaeche haengt hier: Wer auf 4141
        antwortet, ist noch lange nicht MASCHERA.
        """
        antwort: ZustandAntwort = {
            "dienst": "maschera",   # maschinenlesbar, klein
            "version": VERSION,
            "pack": z.pack_name,
            "label_hash": z.pack.get_label_hash(),
            "tags": len(z.pack.get_tags()),
            "modell": kurzpfad(z.modellname) if z.modellname else None,
            "ohne_modell": z.ohne_modell,
            # Die Obergrenze gehoert in die Antwort, damit die Hilfe sie NENNEN kann,
            # ohne sie ein zweites Mal zu tragen.
            "max_mb": MAX_UPLOAD // (1024 * 1024),
            # Damit der Browser ein Video gleich abweist, statt es zuerst
            # hochzuladen (seit 3.5.0). `formate_alt`: der Leser nennt den Ausweg.
            "formate": sorted(e for e in ALLE if e),
            "formate_alt": sorted(ALTE_ENDUNGEN),
            "hinweise": _hinweise_ohne_modell() if z.ohne_modell else [],
            # Kommt der Browser ueber einen lokalen Namen? Dann laeuft die
            # Erkennung auf seinem Geraet, und die Oberflaeche sagt «100%
            # lokal». Unter jedem anderen Namen steht ein Server dazwischen,
            # dann sagt sie «Speichert nichts».
            "lokal": wirt_von(request.host) in WIRTE_LOKAL,
            # Fuer «Systeminfo» im Menue (seit 2.6.0, Gesamtanalyse G23):
            # grob genug, dass es nichts ueber den Rechner verraet ausser dem,
            # was ein Fehlerbericht braucht. Keine Pfade, kein Rechnername.
            "paket": paketart(),
            "system": f"{platform.system()} {platform.machine()}",
            "python": platform.python_version(),
            # Rechnet die Grafikkarte oder der Prozessor, und warum (seit
            # 4.0.0, `core/rechenwerk.py`): Schluessel und Messwerte.
            "rechnet": z.rechenwerk.auskunft() if z.rechenwerk else None,
            # Die letzten technischen Fehler (seit 2.8.0, Ge24), ohne Text.
            # Nur unter einem lokalen Namen: auf einem geteilten Server
            # gehoeren die Fehler anderer nicht in die eigene Systeminfo.
            "ereignisse": ereignisse() if wirt_von(request.host) in WIRTE_LOKAL else [],
            # Was die IT zentral festlegt (seit 2.9.0): die Oberflaeche sperrt
            # danach Klartext-Tags, die Update-Suche und die Dienste.
            "vorgaben": z.vorgaben.fuer_zustand(),
            # Gibt es den Schalter «Schnittstelle fuer andere Programme»?
            # Nur im Fenster (seit 2.10.0, S11); auf dem Server regelt der
            # Anmelde-Proxy den Zugang zu `/v1/`.
            "schnittstelle_schalter": bool(app.config.get("SITZUNG")),
            # «Fehler melden» im Menue: nur auf der Teststufe mit Meldefach
            # (seit 3.0.0, `app/dienst_meldung.py`).
            "meldungen": dienst_meldung.fach(VERSION) is not None,
            # Gelbe Kopfzeile und «TEST» (seit 3.5.0 sagt es der Betrieb).
            "teststufe": dienst_meldung.teststufe(VERSION),
        }
        return jsonify(antwort)

    # -- Neueste Fassung ----------------------------------------------------

    @app.post("/api/neueste")
    def neueste_fassung() -> ResponseReturnValue:
        """Gibt es eine neuere Fassung? Nur auf Klick im Burgermenue.

        ⚠️ Die zweite benannte Ausnahme von «kein Nachladen von aussen»
        (die erste ist das Modell im Flatpak). Was sie eng haelt, steht in
        `core/neueste.py`: eine feste Adresse, nichts mitgeschickt, nur die
        Nummer gelesen. POST und nicht GET, damit kein `<img>` einer fremden
        Seite die Frage ausloesen kann.

        Im Docker-Abbild darf der Container nicht hinaus — dann kommt 503 mit
        Begruendung, und die Oberflaeche zeigt trotzdem den Weg zur
        Download-Seite.
        """
        if not z.vorgaben.update_suche:
            return fehler("Die Suche nach Updates ist von der IT abgeschaltet.",
                          403, schluessel="vorgabe_update_aus")
        holen = app.config.get("NEUESTE_HOLEN") or neueste._holen
        try:
            fassung = neueste.nachsehen(holen)
        except neueste.NichtErreichbar as e:
            print(f"Nach Updates suchen: {e}", file=sys.stderr, flush=True)
            merke("neueste_nicht_erreichbar", e)
            return fehler("GitHub ist nicht erreichbar.", 503,
                          schluessel="neueste_nicht_erreichbar")
        except neueste.Begrenzt as e:
            print(f"Nach Updates suchen: {e}", file=sys.stderr, flush=True)
            merke("neueste_begrenzt", e)
            return fehler("GitHub begrenzt gerade die Abfragen.", 503,
                          schluessel="neueste_begrenzt")
        except neueste.Unlesbar as e:
            print(f"Nach Updates suchen: {e}", file=sys.stderr, flush=True)
            merke("neueste_unlesbar", e)
            return fehler("Die Antwort von GitHub war nicht lesbar.", 502,
                          schluessel="neueste_unlesbar")
        return jsonify({"aktuell": VERSION, "neueste": fassung,
                        "neuer": neueste.ist_neuer(fassung, VERSION)})

    # -- Tags ---------------------------------------------------------------

    @app.get("/api/tags")
    def tags() -> ResponseReturnValue:
        # `?sprache=fr`. Eine unbekannte Sprache wird abgewiesen und nicht
        # stillschweigend auf Deutsch zurueckgesetzt: eine franzoesische
        # Oberflaeche, die unbemerkt deutsche Bezeichnungen zeigt, saehe aus wie
        # ein Uebersetzungsfehler statt wie ein Programmierfehler.
        sprache = request.args.get("sprache", "de")
        try:
            bez = z.pack.get_bezeichnungen(sprache)
        except ValueError:
            return fehler(f"Unbekannte Sprache: {sprache}",
                          schluessel="sprache_unbekannt",
                          sprache=sprache,
                          moeglich=", ".join(z.pack.SPRACHEN))
        schwellen = z.pack.get_thresholds()
        gruppen = z.pack.get_gruppen()
        gruppe_von = {t: g for g, liste in gruppen.items() for t in liste}
        # Haeufige Tags und Platzhalterfarben vom Pack (seit 2.8.0, Ge4).
        oberflaeche = z.pack.get_oberflaeche()
        farben = oberflaeche["farben"]
        return jsonify({
            "gruppen": [{"gruppe": g, "tags": liste}
                        for g, liste in gruppen.items()],
            "haeufig": oberflaeche["haeufig"],
            "label_hash": z.pack.get_label_hash(),
            "sprache": sprache,
            "sprachen": list(z.pack.SPRACHEN),
            "tags": [
                {
                    "tag": t.tag,
                    "bezeichnung": bez.get(t.tag),
                    "platzhalter": t.placeholder,
                    "stufe": t.stage,
                    "aktion": t.action,
                    "budget": t.budget,
                    "bspd": t.bspd,
                    "pruefsumme": t.override == "checksum",
                    "schwelle": schwellen.get(t.tag),
                    "gruppe": gruppe_von.get(t.tag),
                    "farbe": farben.get(t.tag),
                }
                for t in z.pack.get_tags()
            ],
        })
