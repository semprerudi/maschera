"""Einstellungen des Anwenders — Adresse, Port, Dienste, Fensterschalter.

    from core import einstellungen
    e = einstellungen.lade()
    einstellungen.speichere(e)      # prueft, bevor es schreibt

Aufbewahrt in `~/.config/maschera/einstellungen.json`.

Der Grundsatz dazu: **Nichts wird geschrieben ausser den Einstellungen des
Anwenders**, alle nach `~/.config/maschera/`, alle nur auf ausdruecklichen
Befehl. Kein Dokumentinhalt, kein Woerterbuch, kein Protokoll.

**Keine Geheimnisse.** Es gibt kein Feld fuer Endpunkt, Modell oder
API-Schluessel: MASCHERA sendet nichts selbst (`/api/senden` gibt es
nicht), und ein Schluessel laege sonst im Klartext auf der Platte, ohne
etwas zu bewirken.

Die eine Ausnahme ist der EIGENE Zugangsschluessel der Schnittstelle fuer
andere Programme (`/v1`, seit 2.10.0, S11), und auch er liegt nicht im
Klartext da: gespeichert wird nur sein sha256 (`schnittstelle_hash`). Der
Schluessel selbst wird beim Einschalten einmal angezeigt und nie wieder.
"""
from __future__ import annotations

from typing import Any

import hashlib
import hmac
import json
import secrets
from pathlib import Path
import re

from core import hinweise, pfade

# Aufgeloest beim Aufruf, nicht beim Import (seit 2.7.0, Gesamtanalyse G4):
# ein spaeter gesetztes XDG_CONFIG_HOME galt sonst nicht fuer das Schreiben.
# `PFAD` bleibt als Uebersteuerung, die Pruefungen setzen ihn auf einen
# Wegwerfordner; `None` heisst «der Ort nach XDG».
PFAD: Path | None = None


def pfad() -> Path:
    """Wohin gelesen und geschrieben wird."""
    return PFAD if PFAD is not None else pfade.konfig("einstellungen.json")

MAX_DIENSTE = 20
ERLAUBTE_SCHEMATA = ("https://", "http://")

# Die erlaubten Schriftgroessen. Dieselbe Liste steht in `app/static/js/`,
# im Auswahlfeld von `index.html` und im Vertrag `specs/07_api.md`;
# `tests/test_api.py` Punkt 17 haelt die vier Stellen zusammen.
GROESSEN = (70, 80, 90, 100, 110, 125, 140)
# «sans» (Systemschrift) gab es bis 2.0. Sie unterschied sich von IBM Plex
# kaum und ist auf Entscheid des Anwenders weg (18.10.2026). Eine alte
# Einstellungsdatei, die sie noch traegt, wird unten auf «werk» umgesetzt:
# abgewiesen fiele `lade()` sonst auf die GANZE Vorgabe zurueck, und mit der
# Schrift gingen Dienste, Port und Sprache verloren.
SCHRIFTEN = ("werk", "serif", "mono")
ABGELOESTE_SCHRIFTEN = {"sans": "werk"}

# Die vier Bediensprachen, in derselben Reihenfolge wie im Kopf der
# Oberflaeche. Es ist die Sprache der BEDIENUNG, nicht die des Dokuments.
#
# Hier gilt nicht «unbekannte Sprache -> 400»: das gilt fuer die Maskierung,
# wo eine falsche Amtsform ein fachlicher Fehler ist. Eine unbekannte
# Bediensprache ist eine kaputte Einstellungsdatei, und `lade()` faellt dann
# fuer die ganze Datei auf die Vorgabe zurueck.
SPRACHEN = ("de", "fr", "it", "en")

# Zwei Fenstermodi: `voll` ist das normale Fenster, `widget` dasselbe
# Fenster schmal, einspaltig und immer im Vordergrund.
#
# Kein echtes Plattform-Widget: das wuerde vier Technologien verlangen
# (MSIX mit Adaptive Cards, WidgetKit, ein QML-Plasmoid, eine
# GNOME-Erweiterung), und die zwei grossen erlauben weder Texteingabe noch
# eigenen Webinhalt. Ein zweiter Fenstermodus ist eine Technologie und
# ueberall gleich.
#
# Die Mindestbreite ist gemessen: bei 100 % Schrift braucht der Inhalt
# 378 px, darunter entsteht ein waagrechter Rollbalken. Sie gilt bei 100 %
# Schrift — bei 140 % waechst jedes `rem`, und dieselbe Breite reicht nicht
# mehr. Eine feste Untergrenze kann das nicht auffangen, weil die Schrift
# erst nach dem Oeffnen geaendert wird.
FENSTERMODI = ("voll", "widget")

# Zwei Zahlen, die Verschiedenes messen:
#
# GEMESSENE_MINDESTBREITE  was der INHALT braucht (Viewport)
# WIDGET_RAHMEN            was das Fenster zusaetzlich verbraucht
#                          (Rahmen, senkrechter Rollbalken)
# WIDGET_BREITE            die Summe — was `create_window` bekommt
#
# Die Summe wird gerechnet und nicht hingeschrieben; eine dritte Zahl waere
# die, die man beim naechsten Mal vergisst.
GEMESSENE_MINDESTBREITE = 378
WIDGET_RAHMEN = 32
WIDGET_BREITE = GEMESSENE_MINDESTBREITE + WIDGET_RAHMEN

# Die einzige Quelle fuer den Vorgabeport. Keine andere Datei nennt die
# Zahl; `tests/test_verpackung.py` Punkt 6 haelt das fest.
#
# Warum 4141: 5005 ist in `/etc/services` `avt-profile-2` und in der Praxis
# der uebliche Port fuer Java-Fernfehlersuche (JDWP). 5555 waere
# `personal-agent` und in der Praxis ADB ueber TCP. 4141 traegt `oirtgsvc`,
# einen toten Eintrag, und liegt unter der fluechtigen Portspanne
# (32768-60999). Merkhilfe: +41, doppelt.
VORGABE_PORT = 4141

# Drei Stufen, «automatisch» ist die Vorgabe: die Oberflaeche setzt dann
# nichts und laesst `prefers-color-scheme` entscheiden. Das ist nicht
# dasselbe wie «hell» — wer ausdruecklich hell waehlt, bekommt hell, auch
# wenn das System nachts umschaltet.
THEMEN = ("automatisch", "hell", "dunkel")

# Marken «schon gesehen» der Oberflaeche (seit 2.2). Im eigenen Fenster
# vergisst pywebview den Browserspeicher bei jedem Neustart
# (`webview.start(private_mode=True)` ist dort die Vorgabe), deshalb liegen
# sie dort hier. Im Browser und auf dem Server bleiben sie im
# `localStorage`: hier teilten sich sonst alle Nutzer eines Servers eine
# Marke.
#
# Unbekannte Marken fallen still weg statt abgelehnt zu werden: eine Datei
# von einer NEUEREN Fassung soll eine aeltere nicht auf die ganze Vorgabe
# zurueckwerfen (dieselbe Falle wie bei `schriftart`).
MARKEN = ("beispiel", "willkommen", "anleitung")

VORGABE = {
    "adresse": "127.0.0.1",
    "port": VORGABE_PORT,
    "eigenes_fenster": True,
    "dienst": "claude",
    "schriftgroesse": 100,
    "schriftart": "werk",
    # Die Vorgabe greift nur beim allerersten Start. Danach steht hier, was
    # der Anwender zuletzt gewaehlt hat.
    "sprache": "de",
    # `tray` und das schmale Fenster sind vorgabemaessig AN — unter Linux
    # und Windows so gewuenscht, damit sie ab dem ersten Start wirken.
    # Tragbar ist das nur, weil das X nie ins Leere versteckt: gibt es kein
    # Symbol (GNOME ohne AppIndicator-Erweiterung, `pystray` gescheitert),
    # gibt `beim_schliessen` in `app/fenster.py` das Schliessen frei.
    # `tests/test_fenster.py` Punkt 17 prueft genau diesen Fall.
    "tray": True,
    "fenstermodus": "widget",
    "thema": "automatisch",
    "marken": [],
    # Die heruntergeladene Datei mit Tags (Platzhalter im schwarzen Block)
    # oder echt geschwaerzt (seit 3.0.0). Gemerkt, Entscheid 12.12.2026.
    "dokument_tags": True,
    # Schnittstelle fuer andere Programme (seit 2.10.0, S11): aus, bis der
    # Anwender sie einschaltet. Nur der Fingerabdruck des Schluessels.
    "schnittstelle_an": False,
    "schnittstelle_hash": None,
    # Alphabetisch nach Name. Gewaehlt ist trotzdem `dienst` (oben): Claude.
    # Mistral fehlte bis 1.0.2 hier, obwohl die Oberflaeche es kennt — die Liste
    # kommt vom Server, und der kannte vier.
    "dienste": [
        {"id": "chatgpt", "name": "ChatGPT", "url": "https://chatgpt.com/"},
        {"id": "claude", "name": "Claude", "url": "https://claude.ai/new"},
        {"id": "copilot", "name": "Copilot",
         "url": "https://copilot.microsoft.com/"},
        {"id": "gemini", "name": "Gemini",
         "url": "https://gemini.google.com/app"},
        {"id": "mistral", "name": "Mistral",
         "url": "https://chat.mistral.ai/chat"},
    ],
}


# Felder mit eigenem Weg (seit 2.10.0, S11): nur `schnittstelle_einschalten`
# und `schnittstelle_ausschalten` aendern sie. `speichere` laesst sie stehen,
# was immer der Aufrufer schickt, und die Oberflaeche schickt sie nicht mit
# (`tests/test_api.py` Punkt 20 nimmt genau diese aus).
EIGENER_WEG = ("schnittstelle_an", "schnittstelle_hash")


class Abgelehnt(hinweise.Abgelehnt):
    """Eine Einstellung, die so nicht gespeichert werden darf."""


def _dienste(roh: Any) -> list[dict[str, Any]]:
    """WACHE — das Schema der Adresse wird geprueft, nicht nur die Form.

    Diese URL landet in `window.open`. Ein Eintrag `javascript:…` liefe dort
    im Zusammenhang der eigenen Seite, also mit Zugriff auf Woerterbuch und
    Originaltext. Erlaubt sind `https://` und `http://`, sonst nichts.
    """
    if not isinstance(roh, list):
        raise Abgelehnt("Feld `dienste` ist keine Liste.",
                        schluessel="dienste_keine_liste")
    if len(roh) > MAX_DIENSTE:
        raise Abgelehnt(f"Hoechstens {MAX_DIENSTE} Dienste.",
                        schluessel="dienste_zu_viele", hoechstens=MAX_DIENSTE)
    sauber: list[dict[str, Any]] = []
    kennungen: set[str] = set()
    for i, d in enumerate(roh, 1):
        if not isinstance(d, dict):
            raise Abgelehnt(f"Dienst {i} ist kein Objekt.",
                            schluessel="dienst_kein_objekt", nummer=i)
        name = d.get("name")
        url = d.get("url")
        kennung = d.get("id") or ""
        if not isinstance(name, str) or not name.strip():
            raise Abgelehnt(f"Dienst {i} hat keinen Namen.",
                            schluessel="dienst_ohne_namen", nummer=i)
        if not isinstance(url, str) or not url.strip():
            raise Abgelehnt(f"Dienst {name} hat keine Adresse.",
                            schluessel="dienst_ohne_adresse", name=name)
        url = url.strip()
        # Keine Steuerzeichen in der Adresse: «https://x\r\nX-Kopf: 1» wurde
        # gespeichert (Gegenpruefung 28.11.2026).
        if any(ord(c) < 32 or ord(c) == 127 for c in url + name):
            raise Abgelehnt(f"Dienst {i}: Steuerzeichen in Name oder Adresse.",
                            schluessel="dienst_adresse_ungueltig", name=name[:60])
        # Laengen und ein echter Rechnername (Gegenpruefung 28.11.2026):
        # «https://» allein und ein Name von 5000 Zeichen wurden gespeichert.
        if len(name) > 60 or len(url) > 2000 or len(str(kennung)) > 40:
            raise Abgelehnt(f"Dienst {i}: Angabe zu lang.",
                            schluessel="dienst_zu_lang", nummer=i)
        from urllib.parse import urlsplit
        try:
            rechner = urlsplit(url).hostname
        except ValueError:
            rechner = None
        if url.lower().startswith(ERLAUBTE_SCHEMATA) and not rechner:
            raise Abgelehnt(f"Dienst {name}: Adresse ohne Rechnernamen.",
                            schluessel="dienst_adresse_ungueltig", name=name[:60])
        if not url.lower().startswith(ERLAUBTE_SCHEMATA):
            raise Abgelehnt(
                f"Dienst {name}: nur https:// oder http://, "
                f"nicht {url[:24]!r}",
                schluessel="dienst_schema", name=name, adresse=url[:24])
        if not isinstance(kennung, str) or not kennung.strip():
            kennung = name.strip().lower().replace(" ", "-")
        kennung = kennung.strip()
        if kennung in kennungen:
            raise Abgelehnt(f"Kennung zweimal vergeben: {kennung}",
                            schluessel="dienst_kennung_doppelt", kennung=kennung)
        kennungen.add(kennung)
        sauber.append({"id": kennung, "name": name.strip(), "url": url})
    return sauber


def pruefe(roh: Any) -> dict[str, Any]:
    if not isinstance(roh, dict):
        raise Abgelehnt("Kein Objekt.", schluessel="einst_kein_objekt")

    adresse = roh.get("adresse", VORGABE["adresse"])
    if not isinstance(adresse, str) or not adresse.strip():
        raise Abgelehnt("Feld `adresse` fehlt oder ist leer.",
                        schluessel="adresse_fehlt")
    # Nur Zeichen eines Rechnernamens oder einer IP-Adresse; vorher wurde
    # «not an ip\n--flag» gespeichert (Gegenpruefung 28.11.2026).
    if len(adresse) <= 255 and not re.fullmatch(r"[A-Za-z0-9.:\-\[\]]+", adresse.strip()):
        raise Abgelehnt("Adresse enthaelt Zeichen, die in keinem Rechnernamen "
                        "vorkommen.", schluessel="adresse_ungueltig")
    if len(adresse) > 255:
        raise Abgelehnt("Adresse laenger als 255 Zeichen.",
                        schluessel="adresse_zu_lang", hoechstens=255)

    port = roh.get("port", VORGABE["port"])
    # `isascii`: «²» ist fuer `isdigit` eine Ziffer und fuer `int` keine,
    # das gab einen Absturz statt einer Absage (Gegenpruefung 28.11.2026).
    if isinstance(port, str) and port.strip().isascii() and port.strip().isdigit():
        port = int(port)
    if not isinstance(port, int) or isinstance(port, bool) \
            or not 1 <= port <= 65535:
        raise Abgelehnt(f"Port ausserhalb 1–65535: {port!r}",
                        schluessel="port_ausserhalb", port=repr(port))

    fenster = roh.get("eigenes_fenster", VORGABE["eigenes_fenster"])
    if not isinstance(fenster, bool):
        raise Abgelehnt("Feld `eigenes_fenster` ist kein Wahrheitswert.",
                        schluessel="fenster_kein_wahrheitswert")

    groesse = roh.get("schriftgroesse", VORGABE["schriftgroesse"])
    if isinstance(groesse, str) and groesse.strip().isascii() \
            and groesse.strip().isdigit():
        groesse = int(groesse)
    # Nur ganze Zahlen: `100.0 in GROESSEN` ist wahr, und so wurde eine
    # Fliesskommazahl gespeichert.
    if not isinstance(groesse, int) or isinstance(groesse, bool) \
            or groesse not in GROESSEN:
        raise Abgelehnt(f"Schriftgroesse nicht in {GROESSEN}: {groesse!r}",
                        schluessel="schriftgroesse_unbekannt", wert=repr(groesse),
                        moeglich=", ".join(str(g) for g in GROESSEN))

    schrift = roh.get("schriftart", VORGABE["schriftart"])
    if isinstance(schrift, str):
        schrift = ABGELOESTE_SCHRIFTEN.get(schrift, schrift)
    if schrift not in SCHRIFTEN:
        raise Abgelehnt(f"Schriftart nicht in {SCHRIFTEN}: {schrift!r}",
                        schluessel="schriftart_unbekannt", wert=repr(schrift),
                        moeglich=", ".join(SCHRIFTEN))

    # `schrift_ueberall` gab es bis 2.0 (Bedienschrift wie Textschrift). Eine
    # alte Datei, die es noch traegt, wird gelesen; das Feld wird uebergangen.

    sprache = roh.get("sprache", VORGABE["sprache"])
    if sprache not in SPRACHEN:
        # Eigener Schluessel, nicht `sprache_unbekannt`: jener gilt fuer die
        # Sprache des DOKUMENTS und endet mit 400. Zwei Faelle auf einem Schluessel
        # haetten in einem davon das Falsche gesagt.
        raise Abgelehnt(f"Bediensprache nicht in {SPRACHEN}: {sprache!r}",
                        schluessel="oberflaechensprache_unbekannt",
                        wert=repr(sprache),
                        moeglich=", ".join(SPRACHEN))

    tray = roh.get("tray", VORGABE["tray"])
    if not isinstance(tray, bool):
        raise Abgelehnt("Feld `tray` ist kein Wahrheitswert.",
                        schluessel="tray_kein_wahrheitswert")

    modus = roh.get("fenstermodus", VORGABE["fenstermodus"])
    if modus not in FENSTERMODI:
        raise Abgelehnt(f"Fenstermodus nicht in {FENSTERMODI}: {modus!r}",
                        schluessel="fenstermodus_unbekannt", wert=repr(modus),
                        moeglich=", ".join(FENSTERMODI))

    thema = roh.get("thema", VORGABE["thema"])
    if thema not in THEMEN:
        raise Abgelehnt(f"Thema nicht in {THEMEN}: {thema!r}",
                        schluessel="thema_unbekannt", wert=repr(thema),
                        moeglich=", ".join(THEMEN))

    marken = roh.get("marken", VORGABE["marken"])
    if not isinstance(marken, list):
        raise Abgelehnt("Feld `marken` ist keine Liste.",
                        schluessel="marken_keine_liste")
    marken = [m for m in MARKEN if m in marken]

    dienste = _dienste(roh.get("dienste", VORGABE["dienste"]))

    tags = roh.get("dokument_tags", VORGABE["dokument_tags"])
    if not isinstance(tags, bool):
        raise Abgelehnt("Feld `dokument_tags` ist kein Wahrheitswert.",
                        schluessel="dokument_tags_kein_wahrheitswert")

    an = roh.get("schnittstelle_an", VORGABE["schnittstelle_an"])
    if not isinstance(an, bool):
        raise Abgelehnt("Feld `schnittstelle_an` ist kein Wahrheitswert.",
                        schluessel="schnittstelle_kein_wahrheitswert")
    fingerabdruck = roh.get("schnittstelle_hash", VORGABE["schnittstelle_hash"])
    if fingerabdruck is not None and not (
            isinstance(fingerabdruck, str)
            and re.fullmatch(r"[0-9a-f]{64}", fingerabdruck)):
        raise Abgelehnt("Feld `schnittstelle_hash` ist kein sha256.",
                        schluessel="schnittstelle_hash_ungueltig")
    # Ohne Schluessel ist die Schnittstelle nicht an, was immer die Datei sagt.
    an = an and fingerabdruck is not None

    # ⚠️ Der zuletzt gewaehlte Dienst muss es noch geben. Wer ihn geloescht
    # hat, bekommt den ersten — sonst zeigte der Sendeknopf einen Namen, zu
    # dem keine Adresse mehr gehoert, und der Klick ginge ins Leere.
    dienst = roh.get("dienst") or ""
    kennungen = [d["id"] for d in dienste]
    if dienst not in kennungen:
        dienst = kennungen[0] if kennungen else ""

    return {
        "adresse": adresse.strip(),
        "port": port,
        "eigenes_fenster": fenster,
        "dienst": dienst,
        "schriftgroesse": groesse,
        "schriftart": schrift,
        "sprache": sprache,
        "tray": tray,
        "fenstermodus": modus,
        "thema": thema,
        "marken": marken,
        "dokument_tags": tags,
        "dienste": dienste,
        "schnittstelle_an": an,
        "schnittstelle_hash": fingerabdruck,
    }


def lade() -> dict[str, Any]:
    """Gespeicherte Einstellungen. Fehlt oder kaputt -> die Vorgabe.

    Eine verdorbene Datei macht das Werkzeug nicht unbenutzbar: sie liefert
    die Vorgabe, und die Oberflaeche laeuft mit den vorgegebenen Diensten
    weiter.
    """
    try:
        roh = json.loads(pfad().read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return pruefe(VORGABE)
    try:
        return pruefe(roh)
    except Abgelehnt:
        return pruefe(VORGABE)


def kaputt() -> bool:
    """Liegt eine Datei da, die `lade` nicht lesen kann?

    `lade` faellt dann still auf die Vorgabe zurueck, damit die Bedienung
    laeuft. Die Schnittstelle sagt es aber, wie bei Vorlieben und Vorlagen;
    bis 2.7.0 sah eine verdorbene Datei hier aus wie keine (Gegenpruefung
    Gemini 4.12.2026, G7).
    """
    if not pfad().exists():
        return False
    try:
        pruefe(json.loads(pfad().read_text(encoding="utf-8")))
    except (OSError, ValueError, Abgelehnt):
        return True
    return False


def speichere(roh: Any) -> dict[str, Any]:
    # Die Schnittstelle wird nur ueber `schnittstelle_einschalten` und
    # `schnittstelle_ausschalten` geaendert. Ein PUT der Oberflaeche, das die
    # Felder nicht kennt oder mitschickt, laesst den gespeicherten Stand stehen.
    if isinstance(roh, dict):
        bisher = lade()
        roh = {**roh, **{k: bisher[k] for k in EIGENER_WEG}}
    return _schreibe(roh)


def _schreibe(roh: Any) -> dict[str, Any]:
    sauber = pruefe(roh)
    # ⚠️ NUR BEIM SPEICHERN, nicht in `pruefe()`. Ohne Dienst weiss
    # «Kopieren und oeffnen» nicht, wohin (Issue #11: alle entfernt,
    # gespeichert, «es passiert nichts»). In `pruefe()` stuende die Regel
    # auch in `lade()` — und eine Datei, die eine aeltere Fassung mit
    # leerer Liste geschrieben hat, fiele dort GANZ auf die Vorgabe zurueck,
    # samt Schrift, Thema und Adresse.
    if not sauber["dienste"]:
        raise Abgelehnt("Mindestens ein Dienst ist noetig.",
                        schluessel="dienste_leer")
    pfade.schreibe_privat(
        pfad(), json.dumps(sauber, ensure_ascii=False, indent=2) + "\n")
    return sauber


# -- Schnittstelle fuer andere Programme (seit 2.10.0, S11) -----------------

def _fingerabdruck(schluessel: str) -> str:
    return hashlib.sha256(schluessel.encode()).hexdigest()


def schnittstelle_einschalten() -> str:
    """Einen neuen Schluessel erzeugen, seinen Fingerabdruck speichern und
    ihn EINMAL zurueckgeben. Ein frueherer Schluessel gilt danach nicht mehr."""
    schluessel = "msk_" + secrets.token_urlsafe(32)
    _schreibe({**lade(), "schnittstelle_an": True,
               "schnittstelle_hash": _fingerabdruck(schluessel)})
    return schluessel


def schnittstelle_ausschalten() -> None:
    """Aus, und der Schluessel ist vergessen: ein spaeteres Einschalten
    erzeugt einen neuen."""
    _schreibe({**lade(), "schnittstelle_an": False, "schnittstelle_hash": None})


def schnittstelle_erlaubt(schluessel: str) -> bool:
    """Ist die Schnittstelle an und passt der Schluessel?"""
    e = lade()
    if not e["schnittstelle_an"] or not e["schnittstelle_hash"] or not schluessel:
        return False
    return hmac.compare_digest(_fingerabdruck(schluessel), e["schnittstelle_hash"])
