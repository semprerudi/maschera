"""Das Symbol im Infobereich (Linux ueber Qt, Windows ueber pystray), Zeigen,
Beenden und Neustart. `_WIN_TRAY` haelt unter Windows das Symbol; `main` setzt es.

Seit 2.7.0 eine eigene Datei, vorher in `fenster.py` (Gesamtanalyse G3).
"""
from __future__ import annotations

import os
import sys
import threading
import time
from pathlib import Path
from collections.abc import Callable
from typing import Any


TITEL = "MASCHERA"


# DAS ABLAGEFACH.
#
# Der gefaehrliche Teil ist nicht das Ablagefach, sondern sein Fehlen.
# Unter GNOME gibt es ohne AppIndicator-Erweiterung keines. Minimiert die
# App dorthin, wo kein Symbol erscheint, ist sie WEG. Deshalb wird Qt
# GEFRAGT (`isSystemTrayAvailable`), und ohne Ablagefach schliesst das X
# wie gewohnt.
#
# Gebaut wird es auf dem HAUPTFADEN. `webview.start(fn)` ruft `fn` in einem
# eigenen Faden; ein dort erzeugtes Qt-Widget laeuft manchmal und stuerzt
# manchmal ab. Deshalb haengt der Bau an `BrowserView.__init__`, und die
# laeuft in `create_window` auf dem Hauptfaden — pywebviews Klasse
# ergaenzen, statt daneben eine zweite Verdrahtung zu bauen.
#
# Ein Wort je Sprache fuer den Menueeintrag; der Tooltip kommt aus `TITEL`.
TRAY_WORTE = {
    "de": ("Beenden", "Fenster zeigen"),
    "fr": ("Quitter", "Afficher la fenêtre"),
    "it": ("Esci", "Mostra la finestra"),
    "en": ("Quit", "Show window"),
}


def tray_moeglich() -> bool:
    """Gibt es ein Ablagefach? Fragt Qt, statt es anzunehmen — und unter
    Windows, ob das Symbol aus `tray_windows_bauen()` wirklich steht."""
    if sys.platform.startswith("win"):
        return _WIN_TRAY is not None
    try:
        from qtpy.QtWidgets import QApplication, QSystemTrayIcon
        if QApplication.instance() is None:
            return False
        return bool(QSystemTrayIcon.isSystemTrayAvailable())
    except Exception:  # noqa: BLE001
        return False


def tray_bauen(sichtbar: Any, umschalten: Callable[[], object],
               beenden: Callable[[], None], sprache: str = "de") -> Any:
    """Ein Ablagefachsymbol: Linksklick schaltet um, Rechtsklick beendet.

    ⚠️ Das Symbol wird AM AUFRUFER FESTGEMACHT (`sichtbar`), sonst raeumt
    Python es gleich wieder ab und es verschwindet nach einem Wimpernschlag
    aus dem Ablagefach. Ein Qt-Objekt ohne Eigentuemer lebt nur so lange
    wie sein Name in Python.

    Nimmt `umschalten` und `beenden` als Rueckrufe, damit diese Funktion
    ohne pywebview pruefbar ist: `tests/test_fenster.py` Punkt 17 ruft sie
    in einem eigenen Prozess mit Qt ohne Bildschirm auf, in jeder Sprache.
    """
    from qtpy.QtGui import QIcon
    from qtpy.QtWidgets import QMenu, QSystemTrayIcon

    beenden_wort, zeigen_wort = TRAY_WORTE.get(sprache, TRAY_WORTE["de"])
    # Quadratisch, sonst zieht die Leiste es breit. `maske.svg` ist hoeher als
    # breit; ein Symbolthema rechnet mit einem Quadrat. Die Rechnung steht in
    # `core/symbol.py`, dieselbe fuer alle Stellen, an denen aus der Maske ein
    # Symbol wird.
    from qtpy.QtGui import QPixmap
    from core.symbol import symbol as _symbol

    _bild = QPixmap()
    _bild.loadFromData(_symbol(
        (Path(__file__).resolve().parent / "static" / "maske.svg"
         ).read_text(encoding="utf-8")).encode("utf-8"), "SVG")
    symbol = QIcon(_bild)
    tray = QSystemTrayIcon(symbol, sichtbar)
    tray.setToolTip(TITEL)

    # Zwei Eintraege, ueberall: «Fenster zeigen» und «Beenden».
    #
    # Unter KDE schickt Plasma beim Linksklick «Activate», und der Klick
    # kommt an. Unter GNOME mit AppIndicator kennt das Protokoll keine
    # Aktivierung: der Klick oeffnet dort nur das Menue, und stuende darin
    # allein «Beenden», waere die App sichtbar und unerreichbar.
    #
    # Die Desktopumgebung zu erkennen und den Eintrag nur dort zu setzen, waere
    # eine Heuristik ueber eine Umgebungsvariable — sie kann falsch liegen, und
    # dann ist die App unerreichbar. Ein Eintrag, den man unter KDE nicht
    # anklickt, kostet eine Zeile.
    menu = QMenu()
    menu.addAction(zeigen_wort, umschalten)
    menu.addAction(beenden_wort, beenden)
    tray.setContextMenu(menu)
    # Das Menue festmachen: `setContextMenu` uebernimmt den Besitz nicht —
    # ohne diese Zeile ist es beim ersten Rechtsklick fort.
    tray._menu = menu  # type: ignore[attr-defined]  # Bezug halten, s. oben

    # Linksklick schaltet um. `Trigger` ist der einfache Klick, `DoubleClick`
    # der doppelte — beide meinen dasselbe, und wer zweimal klickt, will nicht
    # zweimal umschalten. Der Rechtsklick gehoert dem Menue.
    def geklickt(grund: Any) -> None:
        if grund in (QSystemTrayIcon.ActivationReason.Trigger,
                     QSystemTrayIcon.ActivationReason.DoubleClick):
            umschalten()

    tray.activated.connect(geklickt)
    # Auch den Rueckruf festmachen, aus demselben Grund wie das Menue: ein
    # Python-Objekt ohne Namen wird abgeraeumt, und die Verbindung stirbt
    # lautlos mit ihm.
    tray._geklickt = geklickt  # type: ignore[attr-defined]  # Bezug halten
    tray.show()
    return tray


# DER BEENDENWUNSCH — und warum er gebraucht wird.
#
# `BrowserView.closeEvent` in `webview/platforms/qt.py`:
#
#     should_cancel = self.pywebview_window.events.closing.set()
#     if should_cancel:
#         event.ignore()
#         return
#
# Der Behandler in `main()` gibt mit Ablagefach IMMER `False` zurueck —
# das Schliessen wird also immer abgebrochen. Ein «Beenden», das `close()`
# ruft, landete in genau diesem Zweig und versteckte das Fenster nur.
#
# Kein zweiter Schliessweg als Antwort darauf, sondern ein Zustand am
# bestehenden: wer wirklich beenden will, sagt es hier, und der Behandler
# fragt zuerst danach.
#
# Ein `Event` und kein blosses `bool`: gesetzt wird aus dem Qt-Faden,
# gelesen im Behandler, und `tests/test_fenster.py` kann es setzen und
# zuruecksetzen.
BEENDEN = threading.Event()


# Ein zweiter Start hat sich gemeldet. Gesetzt vom Horchfaden in
# `core/einmalig.py`, gelesen vom Fenster in seinem eigenen Takt — ein
# Fenster aus einem fremden Faden anzufassen geht manchmal gut und
# stuerzt manchmal ab.
ZEIGEN = threading.Event()


# «Speichern & neu starten» aus den Einstellungen. Gesetzt von
# `Onboarding.neustart()`, gelesen am Ende von `main()`: erst wenn das Fenster
# zu ist, startet der Nachfolger — und der wartet, bis dieser Prozess weg
# ist (`--nach-pid`), sonst faende er ihn noch laufend, holte ihn nach vorne
# und beendete sich selbst.
NEUSTART = threading.Event()


def neustart_befehl(argv: list[str], python: str, gefroren: bool,
                    appimage: str | None, pid: int) -> list[str]:
    """Womit der Nachfolger startet — derselbe Weg wie dieser Start.

    Drei Faelle:
      gefroren (Windows)  die .exe selbst; `argv[0]` hat `windows_start.py`
                          auf `fenster.py` umgebogen und zaehlt nicht
      AppImage            die AppImage-Datei, NICHT das Python darin: der
                          Einhaengepunkt verschwindet mit diesem Prozess
      sonst               dieselbe Python mit demselben Skript
    `--model` faellt bei der AppImage weg: `AppRun` setzt ihn neu, und der
    alte Pfad zeigte in den verschwundenen Einhaengepunkt.
    """
    # `--nach-pid 123` als zwei Woerter: beide weg.
    sauber: list[str] = []
    ueberspringen = False
    for a in argv[1:]:
        if ueberspringen:
            ueberspringen = False
            continue
        if a == "--nach-pid":
            ueberspringen = True
            continue
        if a.startswith("--nach-pid="):
            continue
        sauber.append(a)
    rest = sauber
    if gefroren:
        kopf = [python]
    elif appimage:
        kopf = [appimage]
        ohne: list[str] = []
        ueberspringen = False
        for a in rest:
            if ueberspringen:
                ueberspringen = False
                continue
            if a == "--model":
                ueberspringen = True
                continue
            if a.startswith("--model="):
                continue
            ohne.append(a)
        rest = ohne
    else:
        kopf = [python, argv[0]]
    return kopf + rest + ["--nach-pid", str(pid)]


def warte_auf_ende(pid: int, frist: float = 15.0) -> bool:
    """Warten, bis der Vorgaenger weg ist. True, wenn er es ist."""
    ende = time.monotonic() + frist
    if sys.platform.startswith("win"):
        import ctypes
        kernel = ctypes.windll.kernel32
        griff = kernel.OpenProcess(0x00100000, False, pid)  # SYNCHRONIZE
        if not griff:
            return True
        try:
            return kernel.WaitForSingleObject(griff, int(frist * 1000)) == 0
        finally:
            kernel.CloseHandle(griff)
    while time.monotonic() < ende:
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            return True
        except PermissionError:
            pass
        time.sleep(0.2)
    return False


def neustart_ausloesen(fenster: Any) -> None:
    """«Speichern & neu starten»: die Einstellungen sind schon gesichert.

    Nur ausloesen, nichts entgegennehmen — die neue Adresse liest der
    Nachfolger aus der gespeicherten Datei, nicht aus der Seite.
    """
    NEUSTART.set()
    BEENDEN.set()
    if _WIN_TRAY is not None:
        try:
            _WIN_TRAY.stop()
        except Exception:  # noqa: BLE001, S110 (beim Beenden, Symbol ist schon weg)
            pass
    if fenster is None:
        neu_starten()
        return
    try:
        fenster.destroy()
    except Exception as fehler:  # noqa: BLE001
        print(f"  ⚠ Fenster nicht geschlossen ({fehler}). Neustart hart.")
        neu_starten()


class Bruecke:
    """Die Bruecke der laufenden Oberflaeche, wenn es kein Onboarding gibt.

    EINE Methode. Was hier steht, darf die Seite ausloesen — und sonst
    nichts. Keine oeffentlichen Felder: pywebview steigt in jedes hinein
    (siehe `Onboarding`), unter Windows endlos. `tests/test_fenster.py`
    Punkt 23 haelt beides fest.
    """

    def __init__(self) -> None:
        self._fenster: Any = None
        self._browser: Callable[[], str | None] | None = None

    def neustart(self) -> None:
        neustart_ausloesen(self._fenster)

    def im_browser(self) -> None:
        """«Im Browser oeffnen» — siehe `im_browser_oeffnen()`."""
        im_browser_oeffnen(self._browser)


def im_browser_oeffnen(adresse: Callable[[], str | None] | None) -> None:
    """Die Oberflaeche im Standardbrowser, MIT dem Sitzungsschluessel.

    Seit 2.8.0 braucht die Schnittstelle des Fensters seinen Schluessel
    (`nur_mit_sitzung()`); ein Verweis auf die blosse Adresse oeffnete im
    Browser eine Oberflaeche, deren jede Aktion mit 403 endet. Die Adresse
    mit Schluessel setzt `Start.fenster_bauen()`; der Dienst macht daraus
    ein Cookie im Browser und nimmt ihn aus der Adresszeile.

    Seit 2.9.0 (O8-G3) eine Funktion statt einer festen Adresse: sie stellt
    bei jedem Klick ein neues Einmal-Token aus. Der Schluessel selbst stuende
    sonst als Argument des Browserprozesses in der Prozessliste.
    """
    ziel = adresse() if adresse else None
    if not ziel:
        return
    import webbrowser
    webbrowser.open(ziel)


def neu_starten() -> None:
    """Den Nachfolger starten und diesen Prozess sofort beenden.

    `os._exit` und nicht `return`: ein Faden, der nicht als Hintergrundfaden
    laeuft (das Symbol im Infobereich), hielte den Prozess am Leben — und
    damit den Einmal-Sockel und den alten Port.
    """
    import subprocess
    befehl = neustart_befehl(sys.argv, sys.executable,
                             bool(getattr(sys, "frozen", False)),
                             os.environ.get("APPIMAGE"), os.getpid())
    print(f"MASCHERA: Neustart: {' '.join(befehl)}")
    optionen: dict[str, Any] = {"stdin": subprocess.DEVNULL,
                      "stdout": subprocess.DEVNULL,
                      "stderr": subprocess.DEVNULL, "close_fds": True}
    if sys.platform.startswith("win"):
        optionen["creationflags"] = (subprocess.DETACHED_PROCESS
                                     | subprocess.CREATE_NEW_PROCESS_GROUP)
    else:
        optionen["start_new_session"] = True
    try:
        subprocess.Popen(befehl, **optionen)  # noqa: S603 (eigenes Programm, neustart_befehl)
    except OSError as fehler:
        print(f"  ⚠ Neustart gescheitert ({fehler}). Bitte von Hand starten.")
    sys.stdout.flush()
    os._exit(0)


# ── Windows: Infobereich und Hervorholen ohne Qt ──────────────────────────
#
# Unter Windows nimmt pywebview Edge (WebView2), und Qt gibt es nicht. Das
# Symbol im Infobereich baut deshalb `pystray`, und den Wunsch eines zweiten
# Starts (`ZEIGEN`) liest ein kleiner Faden statt eines Qt-Zeitgebers.
# Dieselben Woerter (`TRAY_WORTE`), dasselbe Beenden-Signal (`BEENDEN`),
# dasselbe Verhalten beim Schliessen wie unter Linux.
_WIN_TRAY = None


def tray_windows_bauen(fenster: Any, sprache: str = "de") -> Any:
    """Das Symbol im Infobereich unter Windows. Gibt das Symbol zurueck.

    Linksklick holt das Fenster hervor, das Menue traegt «Fenster zeigen» und
    «Beenden». Das Symbol laeuft in einem eigenen Faden (`run_detached`);
    pywebview gibt `show()`, `hide()` und `destroy()` von dort an den Faden
    der Anzeigeschicht weiter.
    """
    import pystray
    from PIL import Image

    beenden_wort, zeigen_wort = TRAY_WORTE.get(sprache, TRAY_WORTE["de"])
    # Dieselbe Maske, quadratisch — `favicon.ico` baut `favicon_bauen.fish`
    # schon auf das Quadrat.
    bild = Image.open(Path(__file__).resolve().parent / "static"
                      / "favicon.ico")

    def zeigen(icon: Any = None, item: Any = None) -> None:
        fenster.show()
        fenster.restore()

    def beenden(icon: Any = None, item: Any = None) -> None:
        BEENDEN.set()
        if icon is not None:
            icon.stop()
        fenster.destroy()

    menu = pystray.Menu(
        pystray.MenuItem(zeigen_wort, zeigen, default=True),
        pystray.MenuItem(beenden_wort, beenden))
    icon = pystray.Icon("maschera", bild, TITEL, menu)
    icon.run_detached()
    return icon


def zeigen_windows(fenster: Any) -> threading.Thread:
    """Meldet sich ein zweiter Start, das Fenster hervorholen — unter Linux
    tut das ein Qt-Zeitgeber in `zeigen_richten()`."""
    def horchen() -> None:
        while not BEENDEN.is_set():
            if ZEIGEN.wait(0.5):
                ZEIGEN.clear()
                try:
                    fenster.show()
                    fenster.restore()
                except Exception:  # noqa: BLE001, S110 (Fenster nicht mehr da, der naechste Klick versucht es neu)
                    pass
    faden = threading.Thread(target=horchen, daemon=True,
                             name="zeigen-windows")
    faden.start()
    return faden


def fenster_umschalten(w: Any) -> str:
    """Sichtbar -> weg, weg -> sichtbar. Gibt zurueck, was geschah.

    `hide()`, nicht `showMinimized()`. Unter Wayland laesst der
    Fenstermanager ein Programm sich ohne frisches Interaktionsmerkmal
    (xdg-activation) nicht selbst hervorholen: ein minimiertes Fenster kaeme
    auf einen Klick ins Ablagefach nicht zurueck. Andere Qt-Anwendungen mit
    Ablagefach verhalten sich dort genauso — es ist die Grenze des
    Protokolls, nicht dieser Code.

    Das Ablagefach ist also ein Schalter fuer sichtbar/unsichtbar, das
    Minimieren gehoert der Fensterleiste. Ein verstecktes Fenster kommt unter
    Wayland mittig zurueck; wem die Stelle wichtig ist, dem hilft eine
    KDE-Fensterregel («Fenstereigenschaften -> Groesse & Position ->
    Position: Erinnern») zuverlaessiger, als es das Programm von innen
    koennte. Unter X11 stellt `restoreGeometry` Groesse und Lage her.

    Nicht `close()`: das liefe durch den `closing`-Behandler, der seinerseits
    versteckt — ein Umweg, der zur Falle wird, sobald jemand eine der beiden
    Stellen anfasst.

    Nimmt das Fenster als Argument, damit die Pruefung es ohne Qt mit einer
    Attrappe aufrufen kann.
    """
    if w.isVisible() and not w.isMinimized():
        # Die Lage trotzdem merken. Unter X11 stellt `restoreGeometry` sie wieder
        # her; unter Wayland ist es ein Sicherheitsnetz, das nichts kostet.
        try:
            w._maschera_lage = w.saveGeometry()
        except Exception:  # noqa: BLE001
            w._maschera_lage = None
        w.hide()
        return "versteckt"

    w.showNormal()
    # Nach `showNormal()`: auf ein unsichtbares Fenster wirkt
    # `restoreGeometry` nicht.
    lage = getattr(w, "_maschera_lage", None)
    if lage:
        try:
            w.restoreGeometry(lage)
        except Exception:  # noqa: BLE001, S110 (alte Lage unlesbar, dann gilt die Standardlage)
            pass
    # `raise_()` und `activateWindow()` gehoeren dazu. Ohne sie kommt das
    # Fenster unter Umstaenden hinter dem zurueck, was gerade vorne steht.
    w.raise_()
    w.activateWindow()
    return "gezeigt"


def symbol_richten() -> str:
    """Dem Fenster die Maske als Symbol geben. Gibt zurueck, was geschah.

    Ohne das traegt das Fenster pywebviews eigenes Symbol. Gesetzt wird es AM
    FENSTER und AN DER ANWENDUNG: das eine traegt die Titelleiste, das andere
    die Fensterliste und den Anwendungswechsler.

    Dieselbe Datei wie Kopfzeile, Startbild, Ablagefach und Paketsymbol.
    """
    from webview.platforms import qt as schicht

    sicht = getattr(schicht, "BrowserView", None)
    if sicht is None:
        return "keine WebEngine-Schicht, kein Symbol"
    if getattr(sicht, "_maschera_symbol", False):
        return "schon gerichtet"

    alt = sicht.__init__

    def __init__(self: Any, fenster: Any) -> None:
        alt(self, fenster)
        try:
            from qtpy.QtGui import QIcon
            from qtpy.QtWidgets import QApplication
            from qtpy.QtGui import QPixmap
            from core.symbol import symbol as _symbol
            # Dasselbe Symbol wie Ablagefach und Pakete: quadratisch, mit
            # hellem Rand (`core/symbol.py`). Vorher die rohe `maske.svg`.
            pfad = Path(__file__).resolve().parent / "static" / "maske.svg"
            _bild = QPixmap()
            _bild.loadFromData(_symbol(pfad.read_text(encoding="utf-8")
                                       ).encode("utf-8"), "SVG")
            symbol = QIcon(_bild)
            self.setWindowIcon(symbol)
            anwendung = QApplication.instance()
            if anwendung is not None:
                # `instance()` ist hier eine QApplication; der Typ nennt die Basisklasse.
                anwendung.setWindowIcon(symbol)  # type: ignore[attr-defined]
        except Exception as e:  # noqa: BLE001
            # Nicht toedlich — ein Fenster mit fremdem Symbol laeuft. Aber
            # nicht still: sonst sucht beim naechsten Bericht jemand an
            # der falschen Stelle.
            print(f"  ⚠ Fenstersymbol nicht gesetzt ({type(e).__name__}: {e})")

    sicht.__init__ = __init__
    sicht._maschera_symbol = True
    return "Maske als Fenstersymbol"


def zeigen_richten() -> str:
    """Das Fenster sieht in seinem Takt nach, ob sich jemand gemeldet hat.

    Ein Takt und kein Rueckruf aus dem Faden: der Horcher laeuft in einem
    eigenen Faden, und von dort ein Fenster zu zeigen hiesse, aus einem
    fremden Faden in Qt zu greifen. Ein Viertelsekundentakt kostet nichts
    und ist offensichtlich richtig.

    Der Takt haengt AM FENSTER (`QTimer(self)`), nicht am Modul. Ohne
    Eigentuemer raeumt Python ihn ab, und er hoert lautlos auf.
    """
    from webview.platforms import qt as schicht

    sicht = getattr(schicht, "BrowserView", None)
    if sicht is None:
        return "keine WebEngine-Schicht, kein Einmal-Start"
    if getattr(sicht, "_maschera_zeigen", False):
        return "schon gerichtet"

    alt = sicht.__init__

    def __init__(self: Any, fenster: Any) -> None:
        alt(self, fenster)
        try:
            from qtpy.QtCore import QTimer

            def nachsehen() -> None:
                if ZEIGEN.is_set():
                    ZEIGEN.clear()
                    # Immer ZEIGEN, nie umschalten: wer das Symbol im Startmenue anklickt,
                    # will die App sehen — auch wenn sie schon offen ist.
                    self.showNormal()
                    self.raise_()
                    self.activateWindow()

            takt = QTimer(self)
            takt.timeout.connect(nachsehen)
            takt.start(250)
            self._maschera_takt = takt
        except Exception as e:  # noqa: BLE001
            print(f"  ⚠ Einmal-Start nicht am Fenster "
                  f"({type(e).__name__}: {e})")

    sicht.__init__ = __init__
    sicht._maschera_zeigen = True
    return "zweiter Start zeigt dieses Fenster"


def tray_richten(sprache: str = "de") -> str:
    """`BrowserView` um ein Ablagefach ergaenzen. Gibt zurueck, was geschah."""
    from webview.platforms import qt as schicht

    sicht = getattr(schicht, "BrowserView", None)
    if sicht is None:
        return "keine WebEngine-Schicht, kein Ablagefach"
    if getattr(sicht, "_maschera_tray", False):
        return "schon gerichtet"

    alt = sicht.__init__

    def __init__(self: Any, fenster: Any) -> None:
        alt(self, fenster)
        if not tray_moeglich():
            # Kein Ablagefach: dann bleibt das X das X. Nicht still — sonst sucht
            # der Anwender eine Einstellung, die nichts tut.
            print("  ⚠ Kein Ablagefach vorhanden (GNOME ohne "
                  "AppIndicator?). Das Fenster schliesst wie bisher.")
            return

        def beenden() -> None:
            # Zuerst merken, dann schliessen. Andersherum liefe `close()` durch den
            # Behandler, der noch nichts weiss, und das Fenster versteckte sich
            # wieder.
            BEENDEN.set()
            self.close()

        try:
            self._maschera_tray = tray_bauen(
                self, lambda: fenster_umschalten(self), beenden, sprache)
        except Exception as e:  # noqa: BLE001
            print(f"  ⚠ Ablagefach nicht gebaut ({type(e).__name__}: {e})")

    sicht.__init__ = __init__
    sicht._maschera_tray = True
    return "Ablagefach am Fenster, auf dem Hauptfaden"
