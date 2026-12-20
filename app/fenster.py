#!/usr/bin/env python3
"""MASCHERA als eigenes Fenster — nicht als Webseite im Browser.

    python3 app/fenster.py --model runs/ch-v71f

Das ist keine Geschmacksfrage. MASCHERA verspricht, dass nichts das
Geraet verlaesst — und ein Fenster mit Adresszeile, Lesezeichen und
Verlauf sagt genau das Gegenteil. Wer nicht sieht, ob er lokal arbeitet,
traut dem Versprechen zu Recht nicht.

## Wie es laeuft

Ein Faden traegt den Flask-Dienst, das Hauptprogramm traegt das Fenster.
Beim Schliessen des Fensters endet der Prozess und damit der Dienst.

## Adresse und Port

Sie kommen aus `~/.config/maschera/einstellungen.json` — derselben Datei,
die die Oberflaeche unter «Einstellungen» schreibt. Vorgabe 127.0.0.1:4141.

Laesst sich dort nicht binden, weicht das Fenster auf den naechsten freien
Port aus. Was gewaehlt wird, wird SOFORT gesichert und gilt beim naechsten
Start. Kein Zufallsport: ein Dienst, der jedes Mal woanders
horcht, ist genau die Undurchschaubarkeit, gegen die dieses Fenster
gebaut wurde.

## Was hier NICHT passiert

Kein Nachladen von aussen. Die Oberflaeche kommt aus `app/static`, das
Modell liegt daneben. Die eine benannte Ausnahme des Projekts — die
Portpruefung — betrifft diesen Weg nicht.
"""
from __future__ import annotations

import argparse
import re
import sys
import threading
import time
from pathlib import Path


WURZEL = Path(__file__).resolve().parent.parent
# Als Datei gestartet (`python app/fenster.py`, die Starter der Pakete) fehlt
# der Projektstamm im Suchpfad; mit `python -m app.fenster` oder unter
# gunicorn ist er schon da. `app/` ist seit 2.9.0 ein Paket (O8-G8),
# seine Module importieren sich als `from app import …`.
if not __package__:
    sys.path.insert(0, str(WURZEL))
# ⚠️ ZUERST, vor jedem fremden Import: Telemetrie und Netz der Bibliotheken
# aus. Begruendung und Liste in `core/umgebung.py`.
from core import umgebung  # noqa: E402
umgebung.abschotten()

# Seit 2.7.0 in eigenen Dateien neben dieser (Gesamtanalyse G3). Die Namen
# werden hier weitergereicht: Pruefungen und Starter finden sie in `fenster`
# wie bisher.
from app import fenster_bruecke  # noqa: E402
from app import fenster_tray  # noqa: E402
from app.fenster_modell import Onboarding  # noqa: E402
from app.fenster_port import belegt, naechster_freier, port_uebersteuerung  # noqa: E402
from app.fenster_start import (ERLAUBT, SPEICHERN_UNTER, START_SAETZE,  # noqa: E402,F401
                           STARTSEITE, berechtigungen_richten,
                           downloads_richten, fassung_lesen, start_sprache,
                           startfehler_html, startseite)
from app.fenster_tray import (BEENDEN, NEUSTART, TITEL, TRAY_WORTE,  # noqa: E402,F401
                          ZEIGEN, Bruecke, fenster_umschalten, neu_starten,
                          neustart_ausloesen, neustart_befehl, symbol_richten,
                          tray_bauen, tray_moeglich, tray_richten,
                          tray_windows_bauen, warte_auf_ende, zeigen_richten,
                          zeigen_windows)
from typing import Any  # noqa: E402

def argumente() -> tuple[argparse.Namespace, argparse.ArgumentParser]:
    """Die Optionen des Fensters. `AppRun` gibt nur weiter, was hier steht."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default=None)
    ap.add_argument("--onnx", default=None)
    ap.add_argument("--ohne-modell", action="store_true")
    ap.add_argument("--pack", default=None,
                    help="Pack, sonst MASCHERA_PACK, sonst packs.VORGABE")
    ap.add_argument("--max-length", type=int, default=512)
    ap.add_argument("--regeln", default=None)
    ap.add_argument("--im-browser", action="store_true",
                    help="statt eines Fensters den Browser oeffnen")
    ap.add_argument("--nach-pid", type=int, default=None,
                    help=argparse.SUPPRESS)
    args = ap.parse_args()
    from packs import aktiv
    args.pack = args.pack or aktiv()
    return args, ap


def warte_auf(adresse: str, sitzung: str | None = None) -> bool:
    """Warten, bis der Dienst wirklich antwortet. Sofort umzuschalten zeigte
    eine Fehlerseite: der Faden braucht einen Augenblick, bis er horcht.
    """
    import urllib.request
    anfrage = urllib.request.Request(adresse + "api/zustand")  # noqa: S310 (eigener Dienst, http://127.0.0.1)
    if sitzung:
        from app.dienst_waechter import SITZUNG_KOPF
        anfrage.add_header(SITZUNG_KOPF, sitzung)
    for _ in range(200):                          # hoechstens 20 s
        try:
            urllib.request.urlopen(anfrage, timeout=1)  # noqa: S310 (eigener Dienst)
            return True
        except Exception:  # noqa: BLE001
            time.sleep(0.1)
    return False


def webview_schalter(webview: Any) -> None:
    """Schalter von pywebview, auf die MASCHERA baut, AUSDRUECKLICH gesetzt.

    (Feedback 26.10.2026.) `ALLOW_DOWNLOADS` steht seit pywebview 6 auf
    `False`: dann verbindet `qt.py` `downloadRequested` gar nicht, Edge
    bricht ab, WebKit ignoriert — jeder Download-Knopf tat still nichts,
    und `downloads_richten()` wurde nie aufgerufen. Alle drei Schichten
    zeigen mit dem Schalter einen Speichern-Dialog; ohne Dialog wird nichts
    geschrieben. Die Dienste oeffnen sich im Standardbrowser
    (`OPEN_EXTERNAL_LINKS_IN_BROWSER`), heute Vorgabe, aber vorausgesetzt.
    """
    for _schalter in ("ALLOW_DOWNLOADS", "OPEN_EXTERNAL_LINKS_IN_BROWSER"):
        try:
            webview.settings[_schalter] = True
        except (KeyError, AttributeError, TypeError) as e:
            # Laut, aber kein Abbruch: ein umbenannter Schalter soll das
            # Fenster nicht verhindern.
            print(f"  ⚠ pywebview kennt {_schalter} nicht ({e}); "
                  f"Herunterladen oder Dienste gehen dann nicht.")


def qt_richten(einst: dict[str, Any], sprache: str) -> None:
    """Die Eingriffe in die Qt-Anzeigeschicht, nur unter Linux.

    Der Import allein genuegt nicht: `pywebview` laedt seine Anzeigeschicht
    erst beim Start und sucht dann `qtpy` oder `gi`. `pywebview` ohne das
    Extra `[qt]` bringt `qtpy` nicht mit — ein Fehler, der nur in einer
    Verpackung auftritt und erst beim Start stirbt.

    Vor `create_window`: `BrowserView.WebPage.__init__` verbindet den Slot
    beim Anlegen des Fensters; danach zu ersetzen kaeme zu spaet.
    Nur unter Linux nimmt pywebview Qt. Unter Windows (Edge/WebView2) und
    macOS (WebKit) gibt es die Qt-Fehler nicht, die diese Eingriffe
    beheben — dort waere die Warnung unten eine falsche Faehrte.
    """
    if not sys.platform.startswith("linux"):
        print(f"  Anzeigeschicht: nicht Qt ({sys.platform}), Qt-Eingriffe "
              f"entfallen")
        return
    try:
        print("  Berechtigungen: " + berechtigungen_richten())
        print("  Herunterladen:  " + downloads_richten())
        print("  Fenstersymbol:  " + symbol_richten())
        print("  Einmal-Start:   " + zeigen_richten())
        if einst.get("tray"):
            print("  Ablagefach:     " + tray_richten(sprache))
    except Exception as e:  # noqa: BLE001
        # Kein Abbruch — aber laut. Ohne diese Ersetzung stirbt das
        # Fenster beim ersten Kopierknopf, und zwar wortlos.
        print(f"  ⚠ Qt-Eingriffe NICHT gerichtet ({type(e).__name__}: {e})")
        print("     Das Fenster stuerzt beim Kopieren ab, und das")
        print("     Herunterladen tut nichts. Siehe fenster.py.")


class Start:
    """Ein Start des Fensters, in benannten Schritten (seit 2.8.0, G1/Ge3).

    Bis 2.7 stand alles in einer `main()` mit 428 Zeilen und vier inneren
    Funktionen, die ihre Werte aus dem umgebenden Rumpf griffen. Jetzt
    traegt dieses Objekt, was die Schritte teilen: die Optionen, das
    Ereignis des Onboardings, Einstellungen, Adresse.
    """

    def __init__(self, args: argparse.Namespace) -> None:
        self.args = args
        self.onboarding: Onboarding | None = None
        self.schritt = "s_laden"
        self.orte: dict[str, Any] | None = None
        self.weiter = threading.Event()
        self.weiter.set()
        self.einst: dict[str, Any] = {}
        self.sprache = "de"
        self.wirt = "127.0.0.1"
        self.port = 0
        self.adresse = ""
        # Der Schluessel dieses Fensters (seit 2.8.0, Qwen G8): nur die eigene
        # Oberflaeche spricht mit dem Dienst. Siehe `nur_mit_sitzung()` in
        # `dienst_waechter.py`. Im Browserbetrieb gibt es keinen.
        import secrets
        self.sitzung = secrets.token_urlsafe(32)
        self._dienst: Any = None    # setzt `dienst_starten()`

    def browser_adresse(self) -> str | None:
        """Die Adresse fuer «Im Browser oeffnen», mit einem Einmal-Token.

        Nie der Schluessel (O8-G3): die Adresse wird Argument eines Prozesses.
        Laeuft der Dienst noch nicht, gibt es nichts zu oeffnen.
        """
        if self._dienst is None or not self.adresse:
            return None
        from app.oberflaeche import einmal_ausstellen
        return f"{self.adresse}?einmal={einmal_ausstellen(self._dienst)}"

    # -- 1. Modell ----------------------------------------------------------

    def modell_klaeren(self, ap: argparse.ArgumentParser) -> int | None:
        """Das Modell finden, sonst das Onboarding vorbereiten.

        Ohne Angabe wird gesucht — und wenn nichts da ist, gefragt. Wer eine
        App doppelklickt, gibt keine Argumente mit.

        Zwei Zuschnitte, ein Weg hier durch:

          fett     `runs/<name>` liegt neben dem Code -> `suche()` findet es,
                   das Onboarding kommt nie. So faehrt die AppImage.
          schlank  nichts da -> die Frage, einmal. Danach ist es da.

        `--ohne-modell` bleibt als Messhilfe moeglich, wird hier aber NICHT als
        Ausweg angeboten: ohne Modell geht jeder Name durch.

        Das Fenster steht vor dem Modell: es ist EIN Bildschirm — derselbe
        Startbildschirm, der ohnehin steht, mit einem Schritt davor.
        `laden_und_starten` laedt in einem eigenen Faden nach; das Onboarding
        haelt diesen Moment nur an.

        Gibt einen Rueckgabewert fuer `main()` zurueck, wenn der Start hier
        endet, sonst None.
        """
        args = self.args
        from core import einstellungen
        from core import modell as _modell

        # Das Intel-Mac-Paket traegt das Modell als ONNX (`onnx/<name>`), ohne
        # torch. Liegt es da, gilt es vor jeder Suche nach `runs/` und vor dem
        # Onboarding.
        if not (args.model or args.onnx or args.ohne_modell):
            try:
                _onnx = _modell.suche_onnx(_modell.manifest(args.pack)["name"])
            except _modell.Abgelehnt:
                _onnx = None
            if _onnx is not None:
                args.onnx = str(_onnx)

        if not (args.model or args.onnx or args.ohne_modell):
            try:
                _m = _modell.manifest(args.pack)
            except _modell.Abgelehnt as e:
                ap.error(f"{e}")
            # Ohne torch das ONNX-Modell (Flatpak, Arch; seit 3.0.0, S12).
            _m = _modell.zum_holen(_m)
            _treffer = _modell.gefunden(_m)
            _gefunden = None if _treffer is None else _treffer[1]
            _ziel = _modell.modell_ziel(_m["name"])

            if _gefunden is None and args.im_browser:
                # Kein schlankes Paket ohne Fenster: `--im-browser` hat keine
                # Anzeigeschicht fuer das Onboarding, und ungefragt zu holen ist
                # ausgeschlossen. Also wird gesagt, was zu tun ist.
                print(f"MASCHERA: das Modell {_m['name']} fehlt "
                      f"({_modell.groesse(_m) / 1e9:.1f} GB).")
                print("  Ohne Fenster wird nicht gefragt und deshalb auch "
                      "nicht geholt.")
                print("  Einmal ohne --im-browser starten, dann kommt die "
                      "Frage.")
                return 1

            # Willkommen beim ersten Start UND wenn das Modell fehlt. Wer
            # «Spaeter» gewaehlt oder das Modell geloescht hat, kaeme sonst in
            # eine Sackgasse — und er soll die Sprache setzen koennen, BEVOR er
            # 1,3 GB holt.
            _erststart = not einstellungen.pfad().is_file()
            if _gefunden is None or _erststart:
                self.schritt = "s_willkommen"
                self.weiter.clear()
                self.onboarding = Onboarding(_m, _ziel, self.weiter)
                self.orte = self._orte(_m, _ziel, _gefunden is None,
                                       _modell.groesse(_m))
            if _treffer is not None:
                setattr(args, _treffer[0], str(_treffer[1]))

        # Einmal lesen, mehrfach benutzt: Fenstermass, Ablagefach und die
        # Sprache seiner Eintraege. `lade()` faellt bei einer kaputten Datei
        # auf die Vorgabe zurueck und wirft nicht.
        self.einst = einstellungen.lade()
        self.sprache = self.einst.get("sprache", "de")
        return None

    @staticmethod
    def _orte(m: dict[str, Any], ziel: Path, fehlt: bool, groesse: float) -> dict[str, Any]:
        """Was der Willkommensschritt zeigt: Quelle und Ziel, lang und kurz."""
        _gb = f"{groesse / 1e9:.1f}".replace(".", ",")
        # ⚠️ Lang UND kurz. Die kurze Form steht auf dem Bildschirm, die lange
        # bleibt dabei — wer sie braucht (Fehlersuche, Fehlerbericht), soll sie
        # nicht rekonstruieren muessen.
        _lang = m["quelle"].split("{")[0].rstrip("/")
        # `/resolve/<Stand>` faellt weg, gleich welcher Stand — seit
        # 16.10.2026 ein fester Commit statt `main` (E1).
        _kurz = re.sub(r"/resolve/[^/]+$", "", _lang.removeprefix("https://")
                       .removeprefix("http://"))
        _heim = str(Path.home())
        _zielkurz = str(ziel)
        if _zielkurz.startswith(_heim + "/"):
            _zielkurz = "~" + _zielkurz[len(_heim):]
        return {"fehlt": fehlt, "name": m["name"], "gb": _gb,
                "quelle": _lang, "quelle_kurz": _kurz,
                "ziel": str(ziel), "ziel_kurz": _zielkurz}

    # -- 2. Adresse ---------------------------------------------------------

    def adresse_waehlen(self) -> int | None:
        """Adresse und Port aus den GESPEICHERTEN Einstellungen.

        Nicht aus einer Zahl im Code und nicht aus einem Zufallsport. Gibt
        einen Rueckgabewert fuer `main()` zurueck, wenn der Start hier endet.
        """
        from core import einstellungen as est

        gespeichert = est.lade()
        wirt = gespeichert.get("adresse") or "127.0.0.1"
        port = int(gespeichert.get("port") or est.VORGABE_PORT)
        # Eine Uebersteuerung gilt nur fuer diesen Start und wird NIE
        # gespeichert (weder hier noch beim Ausweichen unten).
        ueberstimmt = port_uebersteuerung()
        if ueberstimmt is not None:
            port = ueberstimmt
            print(f"  MASCHERA_PORT: Port {port} nur fuer diesen Start.")

        # Laeuft schon eine? Gefragt wird VOR dem Modell — das laedt Sekunden,
        # und ein zweiter Start soll in einem Wimpernschlag wieder weg sein.
        # Die Frage ist nicht, OB der Port belegt ist, sondern WER ihn haelt
        # (siehe `core/einmalig.py`).
        #
        # Nicht im Browserzweig: `--im-browser` ist der ausdrueckliche Ausweg
        # fuer einen zweiten Blick auf dieselbe Sitzung.
        if not self.args.im_browser:
            from core import einmalig
            if einmalig.laeuft_schon():
                print("MASCHERA laeuft bereits. Das laufende Fenster kommt "
                      "nach vorne.")
                return 0
            einmalig.horche(ZEIGEN.set)

        grund = belegt(wirt, port)
        if grund is not None:
            frei = naechster_freier(wirt, port)
            if frei is None:
                print(f"  ABBRUCH: {wirt}:{port} ist belegt ({grund}), und "
                      f"auch die naechsten 50 Ports")
                return 1
            print(f"  {wirt}:{port} ist belegt ({grund}), weiche aus auf {frei}")
            port = frei
            # ⚠️ Sofort sichern, nicht erst beim Beenden. Wer das Fenster
            # hart schliesst, soll die Wahl trotzdem behalten — sonst fragt
            # das Werkzeug jedes Mal dasselbe.
            try:
                if ueberstimmt is not None:
                    print("  (Die Uebersteuerung wird nicht gespeichert.)")
                else:
                    est.speichere({**gespeichert, "adresse": wirt, "port": port})
                    print(f"  Neue Adresse gesichert: {wirt}:{port}")
            except (est.Abgelehnt, OSError) as e:
                # Kein Abbruch — der Start soll gelingen. Aber nicht still:
                # sonst glaubt der Anwender, es sei gemerkt.
                print(f"  ⚠ Nicht gesichert ({e}). Gilt nur diese Sitzung.")

        self.wirt, self.port = wirt, port
        self.adresse = f"http://{wirt}:{port}/"
        return None

    # -- 3. Dienst ----------------------------------------------------------

    def dienst_starten(self, sitzung: str | None = None) -> None:
        """Modell laden, Dienst in einem Faden starten.

        Eine Fassung fuer alle drei Wege — Fenster, `--im-browser` und der
        Rueckfall ohne Anzeigeschicht. Hier wird zum ersten Mal geladen:
        `from serve import Zustand` zieht torch und transformers nach, und
        das Modell kostet nochmals Sekunden. Beides passiert in einem eigenen
        Faden, DAMIT DAS FENSTER VORHER DASTEHT.
        """
        from app.oberflaeche import baue_mit_oberflaeche
        from app.serve import VERSION, Zustand
        args = self.args
        z = Zustand(args.pack, args.model, args.onnx, args.max_length,
                    args.regeln)
        dienst = baue_mit_oberflaeche(z, sitzung=sitzung)
        self._dienst = dienst

        print(f"MASCHERA {VERSION} · Pack {args.pack} · "
              f"Labelvertrag {z.pack.get_label_hash()[:8]}")
        if z.ohne_modell:
            # Auch im Fenster: `--ohne-modell` ist kein Betriebszustand, und
            # die Warnung darf nicht verschwinden, weil kein Terminal
            # sichtbar ist.
            print("  ⚠ OHNE MODELL: Namen, Daten und Adressen bleiben "
                  "im Klartext.")
        else:
            print(f"  Modell {z.modellname}")

        # ⚠️ `daemon=True`: schliesst der Anwender das Fenster, endet der
        # Dienst mit. Ohne das bliebe ein Flask-Server im Speicher stehen,
        # der Personendaten verarbeitet hat, und niemand saehe ihn.
        wirt, port = self.wirt, self.port
        threading.Thread(
            target=lambda: dienst.run(host=wirt, port=port,
                                      threaded=True, debug=False,
                                      use_reloader=False),
            daemon=True,
        ).start()

    def laden_und_starten(self, fenster: Any) -> None:
        """Laden, warten, dann auf die Oberflaeche umschalten.

        Laeuft in einem eigenen Faden, nachdem das Fenster steht.
        """
        args = self.args
        try:
            # Erst auf das Onboarding warten. Bei einem gewoehnlichen Start
            # ist das Ereignis schon gesetzt, und es wird nicht gewartet.
            self.weiter.wait()
            if BEENDEN.is_set():
                return
            # Das Modell kann erst jetzt dastehen: der Anwender hat es gerade
            # geholt. Deshalb nochmals suchen und nicht die Antwort von vorhin
            # glauben.
            if not (args.model or args.onnx or args.ohne_modell):
                from core import modell as _mo
                _jetzt = _mo.gefunden(_mo.zum_holen(_mo.manifest(args.pack)))
                if _jetzt is None:
                    raise SystemExit("Das Modell fehlt weiterhin.")
                setattr(args, _jetzt[0], str(_jetzt[1]))
            self.dienst_starten(self.sitzung)
            warte_auf(self.adresse, self.sitzung)
            # Einmal mit dem Schluessel; der Dienst macht ein Cookie daraus
            # und leitet auf die Adresse ohne ihn um.
            fenster.load_url(f"{self.adresse}?sitzung={self.sitzung}")
        except (Exception, SystemExit) as e:  # noqa: BLE001
            # Der Fehler gehoert INS FENSTER: wer die AppImage anklickt, hat
            # kein Terminal davor. Mit `SystemExit`: `Abbruch` erbt davon
            # (fehlerhafte Vorgabe der IT, fehlendes Modell), und in diesem
            # Faden beendete er ihn wortlos; das Fenster blieb auf der
            # Startseite stehen (Durchsicht 8.12.2026, D2).
            print(f"  ✖ Start fehlgeschlagen: {type(e).__name__}: {e}")
            # Maskiert und mit eigener CSP: `load_html` laeuft am
            # Flask-Server vorbei, dessen Kopfzeilen hier nicht gelten. Ein
            # Fehlertext mit `<script>` (etwa aus einem Dateinamen) waere
            # sonst ausgefuehrt worden (Gesamtanalyse 1.12.2026, G10).
            fenster.load_html(startfehler_html(e))

    def im_browser(self, warum: str | None = None) -> int:
        """Im Browser weiter: auf Wunsch (`--im-browser`) oder als Rueckfall.

        ⚠️ KEIN STILLER RUECKFALL. Wer hier im Browser landet, ohne es zu
        erfahren, glaubt, das sei die Anwendung — und sieht eine Adresszeile,
        wo keine sein sollte.
        """
        if warum is not None:
            print(f"  ⚠ Kein Fenster moeglich: {warum}")
            print("     Es geht im Browser weiter, und das ist NICHT dasselbe:")
            print("     ein Fenster mit Adresszeile sieht aus wie eine Webseite.")
        import webbrowser
        self.dienst_starten()
        warte_auf(self.adresse)
        print(f"     {self.adresse}" if warum is not None else f"  {self.adresse}")
        webbrowser.open(self.adresse)
        threading.Event().wait()
        return 0

    # -- 4. Fenster ---------------------------------------------------------

    def fenster_bauen(self, webview: Any) -> Any:
        """Das Fenster mit der STARTSEITE, nicht mit der Adresse.

        Den Dienst gibt es noch gar nicht; das Fenster steht damit nach rund
        einer Sekunde da. Zwei Masse, ein Fenster: der Widget-Modus ist
        dasselbe Fenster schmal und im Vordergrund. Die einspaltige Ansicht
        greift ab 59.99em und damit hier von selbst.
        """
        from core import einstellungen
        # Ohne Onboarding die kleine Bruecke — sonst haette die laufende
        # Oberflaeche keinen Weg zu «Speichern & neu starten».
        _bruecke = self.onboarding if self.onboarding is not None else Bruecke()
        # `text_select=True` ausdruecklich: die Vorgabe `False` spritzt
        # `user-select: none` als Inline-Stil ein. Den hielt bisher nur
        # unsere CSP auf (Meldung «Refused to apply inline style»); ohne sie
        # liesse sich im maskierten Text nichts mehr markieren.
        if self.einst.get("fenstermodus") == "widget":
            breite = einstellungen.WIDGET_BREITE
            # Die Untergrenze ist die Breite selbst. Gemessen liegt die Grenze
            # bei 378 (siehe `core/einstellungen.py`); eine Untergrenze
            # darunter liesse das Fenster in einen Zustand ziehen, in dem es
            # nicht mehr passt.
            fenster = webview.create_window(
                TITEL, html=startseite(self.schritt, self.orte),
                js_api=_bruecke, text_select=True,
                width=breite, height=900,
                min_size=(breite, 480), on_top=True)
        else:
            fenster = webview.create_window(
                TITEL, html=startseite(self.schritt, self.orte),
                js_api=_bruecke, text_select=True,
                width=1400, height=900, min_size=(900, 600))
        if fenster is None:  # create_window liefert hier immer ein Fenster
            raise RuntimeError("pywebview hat kein Fenster angelegt")
        # Die Bruecke braucht das Fenster, um in die Seite zu melden — und es
        # gibt es erst jetzt. Ohne diese Zeile stuende der Balken still.
        _bruecke._fenster = fenster
        # «Im Browser oeffnen» braucht ein Einmal-Token, das Skript nicht.
        _bruecke._browser = self.browser_adresse
        self.ablagefach(fenster)
        return fenster

    def ablagefach(self, fenster: Any) -> None:
        """Das X versteckt, wenn das Ablagefach steht; unter Windows pystray.

        `closing` bricht das Schliessen ab, sobald ein Behandler `False`
        zurueckgibt. Nur mit Ablagefach: ohne Symbol waere die App nach dem X
        unerreichbar. `tray_moeglich()` fragt Qt, und zwar HIER — beim Start
        gab es die QApplication noch nicht.
        """
        if self.einst.get("tray"):
            def beim_schliessen() -> bool:
                # Der Beendenwunsch zuerst. Ohne diese Abfrage braeche der
                # Behandler JEDES Schliessen ab — auch das aus dem
                # Ablagefachmenue. Siehe `BEENDEN` in `fenster_tray.py`.
                if BEENDEN.is_set():
                    return True
                if not tray_moeglich():
                    return True
                # Verstecken, nicht minimieren — siehe `fenster_umschalten()`.
                fenster.hide()
                return False
            fenster.events.closing += beim_schliessen
        # Unter Windows gibt es weder die Qt-Eingriffe noch den Qt-Zeitgeber:
        # das Symbol im Infobereich baut `pystray`, den Wunsch eines zweiten
        # Starts liest ein eigener Faden.
        if sys.platform.startswith("win"):
            zeigen_windows(fenster)
            if self.einst.get("tray"):
                try:
                    fenster_tray._WIN_TRAY = tray_windows_bauen(fenster, self.sprache)
                    print("  Infobereich:    Symbol steht")
                except Exception as e:  # noqa: BLE001
                    # Ohne Symbol gibt `beim_schliessen` das Schliessen frei —
                    # die App ist nie unsichtbar und unerreichbar.
                    print(f"  ⚠ Infobereich nicht gebaut "
                          f"({type(e).__name__}: {e}). Das X beendet")

            def symbol_weg() -> None:
                if fenster_tray._WIN_TRAY is not None:
                    fenster_tray._WIN_TRAY.stop()
            fenster.events.closed += symbol_weg


def main() -> int:
    # MCP-Bruecke (seit 2.10.0, S11): ein eigener, leichter Prozess ohne
    # Fenster und ohne Modell, der an das laufende MASCHERA weiterreicht.
    # Vor allem anderen, weil die Standardausgabe dann dem Protokoll gehoert.
    if "--mcp" in sys.argv[1:]:
        from app import mcp_bruecke
        return mcp_bruecke.main()

    # Als Erstes, vor jedem `print`: manche Starter haengen eine Pipe an die
    # Ausgabe und beenden sich, waehrend das Modell noch laedt. Siehe
    # `core/ausgabe.py`.
    from core import ausgabe
    ausgabe.sichern()

    # So frueh wie moeglich: wer den Prozess sucht, sucht ihn meist, weil
    # etwas haengt — dann ist er womoeglich noch gar nicht fertig gestartet.
    from core import prozess
    prozess.benenne()

    args, ap = argumente()
    # Nach «Speichern & neu starten»: erst wenn der Vorgaenger weg ist, sind
    # Einmal-Sockel und Port frei.
    if args.nach_pid:
        warte_auf_ende(args.nach_pid)

    start = Start(args)
    for schritt in (lambda: start.modell_klaeren(ap), start.adresse_waehlen):
        ende = schritt()
        if ende is not None:
            return ende

    if args.im_browser:
        return start.im_browser()

    try:
        import webview
    except ImportError as e:
        return start.im_browser(f"`pywebview` fehlt ({e})")

    webview_schalter(webview)
    # Die Bruecke ohne `new Function`: sonst bricht sie an der eigenen
    # Content-Security-Policy ab, und der Neustart aus dem Fenster fehlt.
    # Begruendung in `fenster_bruecke.py`.
    fenster_bruecke.einrichten(webview)
    qt_richten(start.einst, start.sprache)

    try:
        fenster = start.fenster_bauen(webview)
        # `webview.start(fn)` ruft `fn` in einem eigenen Faden, NACHDEM die
        # Anzeigeschicht laeuft. Vorher zu laden hiesse, `load_url` auf einem
        # Fenster zu rufen, das es noch nicht gibt.
        webview.start(start.laden_und_starten, (fenster,))
    except Exception as e:  # noqa: BLE001
        return start.im_browser(f"keine Anzeigeschicht ({type(e).__name__}: {e})")
    if NEUSTART.is_set():
        neu_starten()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
