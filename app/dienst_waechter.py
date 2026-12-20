"""Was vor und nach jedem Endpunkt gilt: Wirtsname, fremde Seiten,
Sicherheitskopfzeilen, zu grosse Anfragen.

Seit 2.7.0 eine eigene Datei, vorher in `serve.baue()` (Gesamtanalyse G3).
"""
from __future__ import annotations

from flask import Flask, g, request

from core import pfade

from werkzeug.exceptions import HTTPException

from app.dienst_antworten import fehler, konsole, merke
from app.dienst_hilfen import (MAX_UPLOAD, benutzer_kopf, erlaubte_wirte,
                               wirt_von)
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from flask import Response
    from flask.typing import ResponseReturnValue


# Name des Cookies und der Kopfzeile, die den Schluessel tragen.
SITZUNG_COOKIE = "maschera_sitzung"
SITZUNG_KOPF = "X-Maschera-Sitzung"


def einrichten(app: Flask) -> None:
    # -- Wirtsname ----------------------------------------------------------

    @app.before_request
    def nur_bekannte_wirte() -> ResponseReturnValue | None:
        """Ein fremder Name kommt nicht durch. Siehe `erlaubte_wirte()`.

        VOR allen Endpunkten und ohne Ausnahme — auch `/api/zustand`, auch die
        Oberflaeche. Eine Liste von Endpunkten, die den Wirt pruefen, waere beim
        naechsten Endpunkt wieder unvollstaendig.

        Eine ABSAGE mit Grund, keine stille Umleitung: bei einer falsch gesetzten
        `MASCHERA_WIRT` soll der Betreiber lesen koennen, was los ist.
        """
        erlaubt = erlaubte_wirte()
        if erlaubt is None:
            return None
        wirt = wirt_von(request.host)
        if wirt in erlaubt:
            return None
        return fehler(
            f"Dieser Dienst antwortet nicht unter dem Namen «{wirt}». "
            f"Lokal ist er unter 127.0.0.1 erreichbar; hinter einem "
            f"Proxy gehoert der Name in MASCHERA_WIRT.",
            403, schluessel="wirt_unbekannt", wirt=wirt)

    # -- Benutzer aus der Kopfzeile des Anmelde-Proxys (seit 2.9.0) ---------

    @app.before_request
    def benutzer_aus_kopf() -> ResponseReturnValue | None:
        """Wer arbeitet: der Name, den der Anmelde-Proxy weiterreicht.

        Nur mit `MASCHERA_BENUTZER_KOPF` (etwa `X-Forwarded-User`); ohne die
        Variable gilt alles wie bis 2.8, ein Ordner fuer alle. Mit ihr hat
        jeder Benutzer eigene Vorlagen, Regeln, Vorlieben und Einstellungen
        (`core.pfade.konfig`).

        ⚠️ Fehlt die Kopfzeile, wird ABGELEHNT, nicht auf den gemeinsamen
        Ordner zurueckgefallen. Ein falsch eingerichteter Proxy liefe sonst
        still im alten Zustand weiter, und die Vorlagen aller laegen wieder
        beieinander. Dasselbe fuer einen Namen mit Steuerzeichen oder ueber
        200 Zeichen: das ist kein Name, den ein Anmeldedienst vergibt.

        Die Kopfzeile ist nur so vertrauenswuerdig wie der Weg zum Dienst:
        der Proxy muss sie selbst setzen und eine mitgeschickte ueberschreiben,
        und der Dienst darf nur ueber ihn erreichbar sein (Port an 127.0.0.1).
        Das steht in `tools/paket/LIESMICH.md`.
        """
        kopf = benutzer_kopf()
        if kopf is None:
            return None
        name = pfade.kopf_name(request.headers.get(kopf) or "").strip()
        if not name or len(name) > 200 or not name.isprintable():
            return fehler(
                f"Anfrage ohne Benutzer abgelehnt: die Kopfzeile {kopf} "
                f"fehlt oder ist ungueltig. Der Anmelde-Proxy muss sie "
                f"setzen (MASCHERA_BENUTZER_KOPF).", 403,
                schluessel="benutzer_fehlt", kopf=kopf)
        g.maschera_benutzer = pfade.benutzer_setzen(name)
        return None

    @app.teardown_request
    def benutzer_vergessen(_e: BaseException | None) -> None:
        marke = g.pop("maschera_benutzer", None)
        if marke is not None:
            try:
                pfade.benutzer_zurueck(marke)
            except ValueError:
                # Anderer Kontext als beim Setzen: dann gilt die Variable dort
                # ohnehin nicht mehr. Leer setzen, damit nichts haengen bleibt.
                pfade.benutzer_setzen(None)

    # -- Sitzungsschluessel (nur im Fenster) ---------------------------------

    @app.before_request
    def nur_mit_sitzung() -> ResponseReturnValue | None:
        """Im Fenster gehoert die Schnittstelle nur der eigenen Oberflaeche.

        Seit 2.8.0 (Qwen G8, Entscheid 7.12.2026). Die Pruefung auf fremde
        Seiten unten haelt Webseiten ab, aber nicht ein anderes Programm auf
        demselben Rechner: ohne Browserkopfzeilen kam jede Anfrage durch. Das
        Fenster erzeugt beim Start einen Zufallsschluessel
        (`app.config["SITZUNG"]`), die Oberflaeche traegt ihn als Cookie, und
        jede Anfrage an `/api/` braucht ihn.

        Ohne Schluessel (Server, `--im-browser`, `serve.py`) gilt alles wie
        bisher. Die Grenze: ein Programm, das als derselbe Benutzer laeuft,
        kann den Speicher des Fensters lesen; gegen das schuetzt kein
        Schluessel. Er haelt die einfachen Wege ab: ein Skript, ein anderes
        Konto auf derselben Maschine, ein Werkzeug, das `localhost` abfragt.
        """
        soll = app.config.get("SITZUNG")
        if not soll or not request.path.startswith("/api/"):
            return None
        import hmac
        ist = (request.cookies.get(SITZUNG_COOKIE)
               or request.headers.get(SITZUNG_KOPF) or "")
        if hmac.compare_digest(ist.encode(), soll.encode()):
            return None
        return fehler("Anfrage ohne Sitzungsschluessel abgelehnt. Diese "
                      "Schnittstelle gehoert dem MASCHERA-Fenster.", 403,
                      schluessel="sitzung_fehlt")

    # -- Schnittstelle fuer andere Programme (seit 2.10.0, S11) ------------

    @app.before_request
    def v1_nur_mit_schluessel() -> ResponseReturnValue | None:
        """`/v1/` im Fenster nur mit dem Schluessel aus den Einstellungen.

        Dieselbe Grenze wie `nur_mit_sitzung` oben, mit einer Tuer, die der
        Anwender selbst oeffnet: «Schnittstelle fuer andere Programme» in den
        Einstellungen erzeugt einen Schluessel, und nur wer ihn als
        `Authorization: Bearer …` mitschickt, kommt herein. Vorgabe ist aus.
        Gespeichert ist nur sein sha256 (`core.einstellungen`).

        Ohne Fenster (Server, `--im-browser`) gilt, was fuer `/api/` gilt:
        dort entscheidet der Anmelde-Proxy, wer hereinkommt.

        Der Sitzungsschluessel des Fensters oeffnet `/v1/` NICHT: er ist fuer
        die eigene Oberflaeche, und die braucht `/v1/` nicht. So bleibt die
        Tuer zu, solange der Schalter aus ist, wer immer fragt.
        """
        if not request.path.startswith("/v1/") or not app.config.get("SITZUNG"):
            return None
        from core import einstellungen
        kopf = request.headers.get("Authorization", "")
        art, _, schluessel = kopf.partition(" ")
        if art.lower() == "bearer" and einstellungen.schnittstelle_erlaubt(
                schluessel.strip()):
            return None
        if not einstellungen.lade()["schnittstelle_an"]:
            return fehler("Die Schnittstelle fuer andere Programme ist aus. "
                          "Einschalten in MASCHERA unter Einstellungen.", 403,
                          schluessel="schnittstelle_aus")
        return fehler("Schluessel fehlt oder stimmt nicht. Er steht in "
                      "MASCHERA unter Einstellungen, «Schnittstelle fuer "
                      "andere Programme».", 401,
                      schluessel="schnittstelle_schluessel")

    # -- Fremde Seiten ------------------------------------------------------

    @app.before_request
    def keine_fremde_seite() -> ResponseReturnValue | None:
        """Ein POST oder PUT aus einer fremden Webseite kommt nicht durch.

        Die Wirtspruefung oben haelt DNS-Rebinding ab, aber nicht eine Seite,
        die im selben Browser offen ist und ein Formular an 127.0.0.1 schickt:
        ein einfaches Formular braucht keine CORS-Vorabfrage. Lesen kann sie die
        Antwort nicht, ausloesen schon, etwa «Nach Updates suchen» oder einen
        langen Lauf, der die Sperre haelt (Gegenpruefung 27.11.2026).

        `Sec-Fetch-Site` setzt der Browser selbst, keine Seite kann es
        faelschen. Fehlt es (aeltere Webviews), entscheidet `Origin`. Fehlen
        beide, ist es kein Browser (curl, Skripte), und dafuer gilt die
        Wirtspruefung.
        """
        if request.method in ("GET", "HEAD", "OPTIONS"):
            return None
        from urllib.parse import urlsplit
        herkunft = request.headers.get("Sec-Fetch-Site")
        if herkunft is not None:
            if herkunft in ("same-origin", "none"):
                return None
        else:
            ursprung = request.headers.get("Origin")
            if ursprung is None:
                return None
            # Ein kaputter Kopf (`http://[::1:4141`) warf ValueError und gab 500
            # (Gegenpruefung 28.11.2026). Das Schema wird NICHT verglichen: hinter
            # einem Proxy kommt die Anfrage als http, die Seite war https.
            try:
                # Hostnamen ohne Ruecksicht auf die Schreibweise (RFC 3986):
                # `Origin: http://LOCALHOST:4141` ist dieselbe Seite
                # (Gesamtanalyse 1.12.2026, G12).
                if urlsplit(ursprung).netloc.lower() == request.host.lower():
                    return None
            except ValueError:
                pass
        return fehler("Anfrage von einer fremden Webseite abgelehnt.", 403,
                      schluessel="fremde_seite")

    # -- Sicherheitskopfzeilen --------------------------------------------

    # Die zweite Verteidigungslinie: eine Content-Security-Policy.
    #
    # Die erste ist der Code: in der Oberflaeche steht kein `innerHTML`, kein
    # `eval`, kein Inline-Skript, und Pruefungen passen darauf auf. Bringt eine
    # kuenftige Aenderung doch einen Weg herein, auf dem Text zu Code wird,
    # koennte dieser Code den Klartext per `fetch` an einen fremden Server
    # schicken. Die Policy verbietet das auf Ebene des Browsers, unabhaengig
    # davon, ob der Code sauber ist.
    #
    # `connect-src` kennt Loopback, und nur Loopback. Die Portpruefung in den
    # Einstellungen (`app/static/js/`, markiert «nach-aussen-erlaubt») bleibt fuer
    # den LOKALEN Dienst erreichbar; eine Adresse im Heimnetz nicht — alles,
    # was die Maschine verlaesst, bleibt gesperrt.
    #
    # Auf JEDER Antwort, nicht nur auf der Seite. Das Startfenster kommt nicht
    # von hier (`html=` in `fenster.py`) und ist davon nicht betroffen.
    RICHTLINIE = "; ".join((
        "default-src 'self'",
        "script-src 'self'",
        "style-src 'self'",
        "img-src 'self'",
        "font-src 'self'",
        # Ohne `http://[::1]:*`: eine IPv6-Adresse ist als Quelle in CSP nicht
        # vorgesehen, Chromium meldete sie bei jedem Laden als ungueltig und
        # liess sie fallen (seit 2.7.0). Wer ueber [::1] kommt, ist `'self'`.
        "connect-src 'self' http://127.0.0.1:* http://localhost:*",
        "object-src 'none'",
        "base-uri 'none'",
        "frame-ancestors 'none'",
        "form-action 'self'",
    ))

    @app.after_request
    def sicherheitskopfzeilen(antwort: Response) -> Response:
        antwort.headers["Content-Security-Policy"] = RICHTLINIE
        # Kein Raten des Inhaltstyps: eine `.txt`-Antwort bleibt Text,
        # auch wenn sie wie HTML aussieht.
        antwort.headers["X-Content-Type-Options"] = "nosniff"
        # Wer aus dem Werkzeug einen KI-Dienst oeffnet, verraet ihm nicht
        # die lokale Adresse, von der er kommt.
        antwort.headers["Referrer-Policy"] = "no-referrer"
        # Antworten der Schnittstelle tragen Personendaten (Vorlagen,
        # Regeln, maskierte Texte samt Woerterbuch) und gehoeren in keinen
        # Zwischenspeicher, weder des Browsers noch eines Proxys
        # (Gegenpruefung 28.11.2026).
        if request.path.startswith(("/api/", "/v1/")):
            antwort.headers["Cache-Control"] = "no-store"
        return antwort

    @app.errorhandler(Exception)
    def unerwartet(e: Exception) -> ResponseReturnValue:
        """Jeder Fehler, den kein Endpunkt selbst faengt.

        Ohne diese Stelle schreibt Flask den ganzen Fehlerbericht in die
        Konsole, samt Meldung der Ausnahme, und die kann ein Stueck des
        Textes tragen. Im Serverbetrieb sammelt Docker die Konsole auf der
        Platte (seit 2.10.0, T-API-47). Ein HTTP-Fehler (404, 405, 413)
        bleibt, was er ist.
        """
        if isinstance(e, HTTPException):
            return e
        konsole(f"Unerwarteter Fehler in {request.endpoint or '?'}: "
                f"{type(e).__name__}")
        merke("intern", e)
        satz = "Unerwarteter Fehler im Dienst."
        if request.path.startswith("/v1/"):
            return {"error": {"code": "intern", "message": satz,
                              "details": {}}}, 500
        return fehler(satz, 500, schluessel="intern")

    @app.errorhandler(413)
    def zu_gross(_e: Exception) -> ResponseReturnValue:
        return fehler(f"Datei grösser als {MAX_UPLOAD // (1024 * 1024)} MB.",
                      413, schluessel="datei_zu_gross",
                      mb=MAX_UPLOAD // (1024 * 1024))
