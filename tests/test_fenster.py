"""Das eigene Fenster: Adresse, Port und dass die Wahl bleibt.

    python3 tests/test_fenster.py

`app/fenster.py` nimmt Adresse und Port aus
`~/.config/maschera/einstellungen.json` — derselben Datei, die die
Oberflaeche aendert. Zwei Wege zu derselben Einstellung, von denen einer
den anderen nicht kennt, waeren die Fehlerklasse «eine Datei, zwei
Verwalter». Dazu kommen das Ablagefach und der Start. Pakete, Release und die
Bruecke pruefen `test_verpackung.py`, `test_release.py`, `test_bruecke.py`.

⚠️ **Diese Pruefung schreibt NIE nach `~/.config/maschera/`.** Sie lenkt
`XDG_CONFIG_HOME` in ein temporaeres Verzeichnis um, BEVOR `core.pfade`
geladen wird. Dort liegen Regeln und Vorlagen des Anwenders, und die
gehen eine Pruefung nichts an.
"""
import os
import re
import re as _re
import socket
import sys
import threading
import tempfile
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent

# ⚠️ VOR jedem Import aus `core`. `core/pfade.py` liest `XDG_CONFIG_HOME`
# beim Aufruf, aber `core.einstellungen` bestimmt `PFAD` beim IMPORT.
# Wird die Umlenkung danach gesetzt, schreibt die Pruefung in die Datei
# des Anwenders — genau das, was sie nicht darf.
_temp = tempfile.TemporaryDirectory()
os.environ["XDG_CONFIG_HOME"] = _temp.name

sys.path.insert(0, str(WURZEL))
sys.path.insert(0, str(WURZEL / "tools"))

failures: list[str] = []


def ohne_kommentare(text: str) -> str:
    """Quelltext ohne Kommentare und ohne Doku-Zeichenketten.

    Eine Wache, die eine Zeichenkette im Quelltext sucht, trifft sonst die
    Kommentarzeile, die erklaert, warum sie dort nicht stehen darf — und
    verbietet ihre eigene Begruendung.
    """
    import re as _r
    t = _r.sub(r'"""[\s\S]*?"""', "", text)
    t = _r.sub(r"\'\'\'[\s\S]*?\'\'\'", "", t)
    return _r.sub(r"(?m)\s#.*$|^\s*#.*$", "", t)


def check(ok: bool, msg: str) -> None:
    if not ok:
        failures.append(msg)
        print(f"   FEHL {msg}")


import importlib.util

_spec = importlib.util.spec_from_file_location(
    "fenster", WURZEL / "app" / "fenster.py")
fenster = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(fenster)

from core import einstellungen as est

check(str(est.pfad()).startswith(_temp.name),
      f"die Pruefung zeigt auf {est.pfad()} — das ist NICHT das temporaere "
      f"Verzeichnis. Abbruch, bevor etwas geschrieben wird.")
if failures:
    raise SystemExit(1)


print("1. `belegt` prueft BINDEN, nicht Antworten")
# ⚠️ «Antwortet dort jemand» waere die falsche Frage: ein Port kann von
# einem Dienst gehalten werden, der nicht antwortet — und dann scheitert
# der Start trotzdem. Deshalb wird hier ein Port belegt, aber NICHT
# gelauscht: `bind` ohne `listen`. Ein Verbindungsversuch liefe ins Leere,
# `bind` schlaegt fehl.
halter = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
halter.bind(("127.0.0.1", 0))
BELEGT = halter.getsockname()[1]

grund = fenster.belegt("127.0.0.1", BELEGT)
check(grund is not None,
      f"Port {BELEGT} ist gebunden und gilt trotzdem als frei")
check(grund is None or "use" in grund.lower() or "addr" in grund.lower(),
      f"der Grund ist unbrauchbar: {grund!r}")
print(f"   OK   {BELEGT} belegt: {grund}")


print("\n2. `naechster_freier` ueberspringt den belegten")
vorschlag = fenster.naechster_freier("127.0.0.1", BELEGT - 1)
check(vorschlag is not None, "kein freier Port in 50 Schritten gefunden")
check(vorschlag != BELEGT,
      f"der Vorschlag {vorschlag} ist genau der belegte Port")
check(vorschlag is None or vorschlag > BELEGT - 1,
      f"der Vorschlag {vorschlag} liegt nicht oberhalb")
check(fenster.belegt("127.0.0.1", vorschlag) is None,
      f"der Vorschlag {vorschlag} ist selbst nicht frei")
print(f"   OK   ab {BELEGT - 1} vorgeschlagen: {vorschlag}")
halter.close()

# ⚠️ Und der Start NIMMT ihn, ohne Dialog. Der Qt-Dialog, der vorher
# fragte, war nur deutsch, und unter Windows gibt es kein Qt: dort brach
# der Start bei belegtem Port wortlos ab. Geprueft wird das VERHALTEN (seit
# 2.8.0, G14): `Start.adresse_waehlen` laeuft gegen einen belegten Port und
# muss ausweichen und die Wahl sichern. Siehe Punkt 5 fuer den Ablauf.
check(not hasattr(fenster, "frage_nach_adresse"),
      "der deutsche Qt-Dialog fuer den Port ist wieder da")


print("\n3. Die Wahl ueberlebt die Sitzung")
# ⚠️ Das ist der Punkt, um den es geht. Ein Dialog, der jedes Mal
# dieselbe Frage stellt, ist keine Einstellung, sondern eine Belaestigung.
vorher = est.lade()
check(vorher["port"] == 4141 and vorher["adresse"] == "127.0.0.1",
      f"die Vorgabe ist nicht 127.0.0.1:4141, sondern "
      f"{vorher['adresse']}:{vorher['port']}")
est.speichere({**vorher, "adresse": "127.0.0.1", "port": 5099})
nachher = est.lade()
check(nachher["port"] == 5099,
      f"nach dem Sichern steht {nachher['port']}, erwartet 5099")
check(nachher["adresse"] == "127.0.0.1",
      f"die Adresse ging verloren: {nachher['adresse']}")
# Die uebrigen Felder duerfen nicht verlorengehen — `speichere` schreibt
# die GANZE Datei, nicht nur zwei Felder.
check(nachher.get("dienste") == vorher.get("dienste"),
      "beim Sichern von Adresse und Port sind die Dienste verschwunden")
print("   OK   4141 -> 5099, gesichert und wieder gelesen")


print("\n4. Ein unmoeglicher Port wird abgewiesen")
# Der Dreher im Dialog ist auf 1-65535 begrenzt, aber die Datei laesst
# sich von Hand aendern. `pruefe` muss halten.
for schlecht in (0, 65536, -1, "abc", None):
    try:
        est.speichere({**vorher, "port": schlecht})
        check(False, f"Port {schlecht!r} wurde angenommen")
    except (est.Abgelehnt, TypeError, ValueError):
        pass
print("   OK   5 unmoegliche Werte abgewiesen")


print("\n5. Der Start nimmt den gespeicherten Port, weicht aus und sichert")
# Bis 2.7 suchte dieser Punkt die Woerter «einstellungen» und «speichere»
# im Quelltext; ein Kommentar haette gereicht (Gegenpruefung G14). Jetzt
# laeuft `Start.adresse_waehlen` wirklich, im Browserzweig, damit die
# Pruefung auf ein laufendes Fenster aussen vor bleibt.
import argparse as _ap5
_alt5 = est.lade()
_frei5 = fenster.naechster_freier("127.0.0.1", 47310)
check(_frei5 is not None, "kein freier Port fuer die Probe")
est.speichere({**_alt5, "adresse": "127.0.0.1", "port": _frei5})
_s5 = fenster.Start(_ap5.Namespace(im_browser=True))
os.environ.pop("MASCHERA_PORT", None)
check(_s5.adresse_waehlen() is None and _s5.port == _frei5
      and _s5.adresse == f"http://127.0.0.1:{_frei5}/",
      f"der gespeicherte Port {_frei5} wird nicht genommen: {_s5.port}")
# Belegt: ausweichen, ohne Dialog, und die neue Wahl steht danach in der Datei.
_halter5 = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
_halter5.bind(("127.0.0.1", _frei5))
_halter5.listen(1)
try:
    _s5b = fenster.Start(_ap5.Namespace(im_browser=True))
    check(_s5b.adresse_waehlen() is None and _s5b.port != _frei5
          and _s5b.port > 0,
          f"bei belegtem Port {_frei5} wird nicht ausgewichen: {_s5b.port}")
    check(est.lade()["port"] == _s5b.port,
          f"der ausgewichene Port {_s5b.port} wurde nicht gesichert, "
          f"in der Datei steht {est.lade()['port']}")
    # Eine Uebersteuerung gilt nur fuer diesen Start und wird nie gesichert.
    _vor5 = est.lade()["port"]
    os.environ["MASCHERA_PORT"] = str(_frei5)
    _s5c = fenster.Start(_ap5.Namespace(im_browser=True))
    check(_s5c.adresse_waehlen() is None and _s5c.port != _frei5,
          "mit MASCHERA_PORT auf einen belegten Port wird nicht ausgewichen")
    check(est.lade()["port"] == _vor5,
          "eine Uebersteuerung durch MASCHERA_PORT wurde gespeichert")
finally:
    os.environ.pop("MASCHERA_PORT", None)
    _halter5.close()
    est.speichere(_alt5)
# Das Verbot bleibt eine Quelltextpruefung: dort ist sie stark (G14).
QUELLE = "\n".join(_p.read_text(encoding="utf-8") for _p in [WURZEL / "app" / "fenster.py", *sorted((WURZEL / "app").glob("fenster_*.py"))])
check("bind((\"127.0.0.1\", 0))" not in QUELLE
      and "bind(('127.0.0.1', 0))" not in QUELLE,
      "fenster.py laesst sich noch einen zufaelligen Port geben, dann "
      "horcht der Dienst jedes Mal woanders, und die Einstellung des "
      "Anwenders bewirkt nichts")
print(f"   OK   nimmt {_frei5}, weicht bei belegtem Port aus und sichert, "
      f"Uebersteuerung bleibt ungesichert")


print("\n11. Der Prozess heisst maschera und nicht python")
# Heisst der Prozess `python`, laesst er sich nur mit `killall python`
# beenden — und das trifft jedes andere Python auf der Maschine mit. Bei
# einem Werkzeug im Ablagefach, dessen X nur versteckt, ist das der
# naheliegende Weg.
#
# ⚠️ GEPRUEFT WIRD DAS ERGEBNIS, nicht die Absicht: der Kernname aus
# `/proc/PID/comm` NACH dem Aufruf. Ein Test, der nur nachsieht, ob
# `benenne()` aufgerufen wird, meldete gruen, auch wenn `prctl` scheitert.
#
# ⚠️ Und er prueft ihn im UNTERPROZESS. Im Laeufer selbst waere der Name
# danach dauerhaft geaendert.
import subprocess as _sp7f
_r7f = _sp7f.run(
    [sys.executable, "-c",
     "import sys; sys.path.insert(0, %r);"
     "from core import prozess;"
     "print(prozess.benenne(), prozess.kernname())" % str(WURZEL)],
    capture_output=True, text=True, cwd=str(WURZEL))
check(_r7f.returncode == 0, f"benenne() bricht ab: {_r7f.stderr.strip()[:120]}")
_teile = _r7f.stdout.split()
if sys.platform.startswith("linux"):
    check(len(_teile) == 2 and _teile[1] == "maschera",
          f"der Kernname ist {_teile[1:] or ['?']}, erwartet 'maschera' — "
          f"`killall maschera` findet den Prozess sonst nicht")
    check(_teile[0] != "nichts",
          "benenne() konnte gar nichts setzen")
else:
    print("   --   kein Linux, `/proc` gibt es nicht")

# ⚠️ Und JEDER Einstieg muss ihn rufen. Drei Einstiege, drei Prozesse:
# das Fenster, die Oberflaeche und der nackte Kern. Wer einen vergisst,
# hat auf genau dem Weg wieder ein `python`.
#
# Seit 2.7.0 fuer app.py und serve.py am Verhalten: gestartet, und der
# Kernname aus `/proc` muss `maschera` sein (`tests/start_probe.py`). Das
# Fenster braucht einen Bildschirm; dort bleibt es beim Quelltext.
sys.path.insert(0, str(WURZEL / "tests"))
from start_probe import starte as _starte11
for _e in ("oberflaeche.py", "serve.py"):
    _aus11, _name11 = _starte11(f"app/{_e}")
    if sys.platform.startswith("linux"):
        check(_name11 == "maschera",
              f"app/{_e} heisst als Prozess {_name11!r}, nicht 'maschera' — "
              f"`killall python` trifft dann alles andere mit: {_aus11[-200:]!r}")
check("prozess.benenne()" in ohne_kommentare(
          (WURZEL / "app" / "fenster.py").read_text(encoding="utf-8")),
      "app/fenster.py benennt den Prozess nicht")
if not failures:
    print("   OK   Kernname 'maschera', drei Einstiege rufen es")

print("\n15. Die Zwischenablage toetet das Fenster nicht mehr")
# pywebview uebergibt `setFeaturePermission` eine Zahl, PyQt6 verlangt
# eine Aufzaehlung — der Prozess stirbt dann beim Kopieren mit
# `TypeError`, ohne Dialog. `fenster.berechtigungen_richten()` ersetzt
# die Methode. Diese Pruefung braucht KEIN Fenster: sie ersetzt die
# Methode wie beim Start und ruft sie an einer Attrappe auf.
#
# ⚠️ Die Attrappe ist streng — sie merkt sich, was ankommt, und die
# Pruefung sieht nach. Eine grosszuegige Attrappe verschluckte genau
# diesen Fehler.
try:
    import webview  # noqa: F401
    from webview.platforms import qt as _schicht
    from qtpy.QtWebEngineCore import QWebEnginePage as _Seite
except ImportError as e:
    print(f"   uebersprungen — keine Qt-Schicht ({e})")
else:
    _vorher = len(failures)
    _meldung = fenster.berechtigungen_richten()
    check("erlaubt" in _meldung, f"nichts gerichtet: {_meldung}")

    class _Attrappe:
        def __init__(self):
            self.gesehen = []

        def setFeaturePermission(self, url, merkmal, regel):
            self.gesehen.append((merkmal, regel))

    _a = _Attrappe()
    _fn = _schicht.BrowserView.WebPage.onFeaturePermissionRequested
    for _merkmal in (_Seite.Feature.ClipboardReadWrite,
                     _Seite.Feature.MediaVideoCapture,
                     _Seite.Feature.MediaAudioCapture,
                     _Seite.Feature.Geolocation):
        _fn(_a, None, _merkmal)

    check(len(_a.gesehen) == 4, f"nur {len(_a.gesehen)} Antworten")
    for _merkmal, _regel in _a.gesehen:
        # DER Punkt: keine Zahl.
        check(isinstance(_regel, _Seite.PermissionPolicy),
              f"{_merkmal} bekommt {type(_regel).__name__}, keine "
              f"Aufzaehlung — daran stirbt der Prozess beim Kopieren")
        check(not isinstance(_regel, int) or hasattr(_regel, "name"),
              f"{_merkmal} bekommt eine nackte Zahl")

    _regeln = dict(_a.gesehen)
    check(_regeln[_Seite.Feature.ClipboardReadWrite]
          is _Seite.PermissionPolicy.PermissionGrantedByUser,
          "die Zwischenablage ist verweigert — dann scheitert `writeText` "
          "still, und der Anwender fuegt nichts ein")
    # ⚠️ Bewusste Abweichung von pywebview, das Kamera und Mikrofon von
    # sich aus ERLAUBT. Ein Werkzeug, das nichts sendet, hat dort nichts
    # zu suchen.
    for _merkmal in (_Seite.Feature.MediaVideoCapture,
                     _Seite.Feature.MediaAudioCapture,
                     _Seite.Feature.Geolocation):
        check(_regeln[_merkmal]
              is _Seite.PermissionPolicy.PermissionDeniedByUser,
              f"{_merkmal} ist erlaubt — Kamera, Mikrofon und Ort "
              f"gehoeren verweigert")
    # Das OK nur, wenn wirklich nichts anschlug.
    if len(failures) == _vorher:
        print("   OK   Zwischenablage erlaubt, Kamera/Mikrofon/Ort "
              "verweigert, keine nackte Zahl")





print("\n16. Das Herunterladen tut im eigenen Fenster etwas")
# Dieselbe Klasse wie beim vorigen Punkt: pywebview ruft eine
# Qt5-Schnittstelle auf.
#
#     download.setPath(path)      ->  gibt es in Qt6 nicht
#     setDownloadDirectory/Name   ->  gibt es
#
# Ohne den Eingriff tut «Herunterladen» im eigenen Fenster nichts, im
# Browser schon.
#
# ⚠️ Auch diese Pruefung braucht KEIN Fenster. Die Attrappe ist streng:
# was sie nicht kennt, wirft — und `setPath` kennt sie ausdruecklich
# NICHT, denn genau der Aufruf ist der Fehler.
try:
    from webview.platforms import qt as _schicht2
except ImportError as e:
    print(f"   uebersprungen — keine Qt-Schicht ({e})")
else:
    from qtpy.QtWebEngineCore import QWebEngineDownloadRequest as _Anfrage

    # 1. Die Schnittstelle selbst — bevor irgendetwas gerichtet wird.
    check(not hasattr(_Anfrage, "setPath"),
          "Qt kennt `setPath` wieder — dann ist der Eingriff zu pruefen")
    for _name in ("setDownloadDirectory", "setDownloadFileName",
                  "downloadFileName", "accept", "cancel"):
        check(hasattr(_Anfrage, _name),
              f"Qt kennt `{_name}` nicht mehr — der Eingriff ist ueberholt")

    _meldung2 = fenster.downloads_richten()
    check("setPath" in _meldung2, f"nichts gerichtet: {_meldung2}")

    class _AnfrageAttrappe:
        def __init__(self, name):
            self._name = name
            self.ordner = None
            self.datei = None
            self.zustand = None

        def downloadFileName(self):
            return self._name

        # ⚠️ ABSICHTLICH NICHT DA: `setPath`. Ruft es jemand wieder auf,
        # wirft diese Attrappe — statt es zu verschlucken.
        def setDownloadDirectory(self, o):
            self.ordner = o

        def setDownloadFileName(self, d):
            self.datei = d

        def accept(self):
            self.zustand = "angenommen"

        def cancel(self):
            self.zustand = "abgebrochen"

    _fn2 = _schicht2.BrowserView.on_download_requested

    class _DialogAttrappe:
        """Der Dateidialog, ohne Anzeige. `antwort` steuert ihn."""
        antwort = ""

        @staticmethod
        def getSaveFileName(eltern, titel, vorschlag):
            _DialogAttrappe.gesehen = (titel, vorschlag)
            return (_DialogAttrappe.antwort, "")

    import qtpy.QtWidgets as _widgets
    _echt = _widgets.QFileDialog
    _widgets.QFileDialog = _DialogAttrappe
    try:
        # a) Der Anwender waehlt einen Ort.
        _DialogAttrappe.antwort = "/tmp/irgendwo/mein-vokabular.json"
        _a2 = _AnfrageAttrappe("maschera-vokabular-klartext-2026-09-01.json")
        _fn2(None, _a2)
        check(_a2.zustand == "angenommen",
              f"der Download wurde nicht angenommen: {_a2.zustand}")
        check(_a2.ordner == "/tmp/irgendwo",
              f"falsches Verzeichnis: {_a2.ordner}")
        check(_a2.datei == "mein-vokabular.json",
              f"falscher Dateiname: {_a2.datei}")

        # ⚠️ DER NAMENSVORSCHLAG kommt aus `downloadFileName()` und NICHT
        # aus dem Verweis. Die Oberflaeche laedt ueber `blob:`, und dessen
        # Pfad ist eine nackte UUID — der Anwender haette die angeboten
        # bekommen.
        _titel, _vorschlag = _DialogAttrappe.gesehen
        check(_vorschlag.endswith("maschera-vokabular-klartext-"
                                  "2026-09-01.json"),
              f"der Vorschlag traegt nicht den echten Namen: {_vorschlag}")
        check(_titel in fenster.SPEICHERN_UNTER.values(),
              f"der Dialogtitel steht in keiner der vier Sprachen: {_titel}")

        # b) Der Anwender bricht ab — dann ABBRECHEN, nicht haengen lassen.
        _DialogAttrappe.antwort = ""
        _a3 = _AnfrageAttrappe("egal.txt")
        _fn2(None, _a3)
        check(_a3.zustand == "abgebrochen",
              f"abgebrochen wurde nicht abgebrochen: {_a3.zustand}")
        check(_a3.ordner is None and _a3.datei is None,
              "trotz Abbruch wurde ein Ziel gesetzt")
    finally:
        _widgets.QFileDialog = _echt

    # ⚠️ Die vier Sprachen, wie ueberall.
    check(set(fenster.SPEICHERN_UNTER) == {"de", "fr", "it", "en"},
          "der Speicherdialog kennt nicht die vier Bediensprachen")

print("   OK   Ziel ueber Verzeichnis und Name, Abbruch bricht ab")


print("\n17. Das Ablagefach — und was ohne Ablagefach passiert")
# Ablagefach, X versteckt statt schliesst, Widget-Modus.
#
# ⚠️ DER GEFAEHRLICHE TEIL IST NICHT DAS ABLAGEFACH, SONDERN SEIN FEHLEN.
# Unter GNOME gibt es ohne AppIndicator-Erweiterung keines. Versteckt sich
# die App dorthin, wo kein Symbol erscheint, ist sie WEG. Deshalb prueft
# dieser Punkt vor allem den Fall «kein Ablagefach».
from core import einstellungen as _E

# Seit 0.9.58 sind Ablagefach und Widget vorgabemaessig AN (Wunsch des
# Anwenders: sie sollen ab dem ersten Start wirken). Das ist nur deshalb
# vertretbar, weil `beim_schliessen` ohne Symbol das Schliessen freigibt —
# das prueft der Rest dieses Punkts.
check(_E.VORGABE["tray"] is True,
      "das Ablagefach ist vorgabemaessig aus")
check(_E.VORGABE["fenstermodus"] == "widget",
      "das schmale Fenster ist nicht die Vorgabe")
check(_E.FENSTERMODI == ("voll", "widget"),
      f"unerwartete Fenstermodi: {_E.FENSTERMODI}")
# ⚠️ 380 px. Unter etwa 340 passt in Maschera kein lesbarer Satz — das
# Werkzeug lebt von Textfeldern, und 150 px waeren eine Attrappe.
check(_E.WIDGET_BREITE >= 340,
      f"der Widget-Modus ist zu schmal fuer einen Satz: {_E.WIDGET_BREITE}")
# ⚠️ UND ER MUSS DIE GEMESSENE GRENZE HALTEN. 378 ist die kleinste Breite
# ohne waagrechten Rollbalken, am laufenden Dienst gemessen.
check(_E.WIDGET_BREITE >= _E.GEMESSENE_MINDESTBREITE,
      f"der Widget-Modus oeffnet mit {_E.WIDGET_BREITE}, gemessen braucht "
      f"die Oberflaeche {_E.GEMESSENE_MINDESTBREITE}")
# ⚠️ UND DER RAHMEN GEHOERT DAZU. Die gemessene Zahl ist die des
# INHALTS, `create_window` bekommt die des FENSTERS. Ohne Rahmen und
# Rollbalken bliebe der Inhalt unter der gemessenen Breite.
check(_E.WIDGET_RAHMEN > 0,
      "der Widget-Modus rechnet Rahmen und Rollbalken nicht mit — dann ist "
      "der Inhalt schmaler als gemessen")
check(_E.WIDGET_BREITE == _E.GEMESSENE_MINDESTBREITE + _E.WIDGET_RAHMEN,
      f"{_E.WIDGET_BREITE} ist nicht die Summe aus "
      f"{_E.GEMESSENE_MINDESTBREITE} und {_E.WIDGET_RAHMEN} — eine dritte "
      "Zahl ist die, die man beim naechsten Mal vergisst")
# ⚠️ Die Untergrenze des Fensters darf nicht unter die Oeffnungsbreite
# fallen — sonst laesst es sich unter die gemessene Grenze ziehen.
_m_widget = _re.search(r"breite = einstellungen\.WIDGET_BREITE(.*?)on_top=True",
                       "\n".join(_p.read_text(encoding="utf-8") for _p in [WURZEL / "app" / "fenster.py", *sorted((WURZEL / "app").glob("fenster_*.py"))]), _re.S)
check(_m_widget is not None, "der Widget-Zweig ist nicht mehr zu finden")
if _m_widget:
    _mg = _re.search(r"min_size=\((\w+|\d+),", _m_widget.group(1))
    check(_mg is not None, "der Widget-Modus setzt keine Untergrenze")
    if _mg:
        _wert = _mg.group(1)
        _zahl = int(_wert) if _wert.isdigit() else _E.WIDGET_BREITE
        check(not _wert.isdigit() or _zahl >= _E.WIDGET_BREITE,
              f"das Widget-Fenster laesst sich auf {_zahl} ziehen, obwohl "
              f"es mit {_E.WIDGET_BREITE} oeffnet — darunter kommt der "
              "waagrechte Rollbalken")

check(set(fenster.TRAY_WORTE) == {"de", "fr", "it", "en"},
      "das Ablagefach kennt nicht die vier Bediensprachen")

# ⚠️ Ohne QApplication gibt es kein Ablagefach — und `tray_moeglich()`
# muss das SAGEN und nicht werfen. Diese Pruefung laeuft ohne Anzeige,
# also ist genau das hier der Normalfall.
check(fenster.tray_moeglich() is False,
      "tray_moeglich() meldet ein Ablagefach ohne QApplication")

# ⚠️ ZWEI WOERTER JE SPRACHE, und BEIDE beschriften etwas: «Beenden» und
# «Fenster zeigen».
#
# Geprueft wird nicht die ZAHL allein, sondern dass jedes Wort auch
# gesetzt wird. Woerter zu fuehren, die nichts beschriften, ist dieselbe
# Klasse wie eine Zusage im Kommentar.
_quelle_f = "\n".join(_p.read_text(encoding="utf-8") for _p in [WURZEL / "app" / "fenster.py", *sorted((WURZEL / "app").glob("fenster_*.py"))])
for _spr, _worte in fenster.TRAY_WORTE.items():
    check(len(_worte) == 2,
          f"TRAY_WORTE[{_spr}] fuehrt {len(_worte)} Woerter — erwartet "
          "sind Beenden und Fenster zeigen")
    for _w in _worte:
        check(_w.strip(), f"TRAY_WORTE[{_spr}] traegt ein leeres Wort")

# ⚠️ UND BEIDE WERDEN GESETZT. Ein gefuehrtes Wort, das nichts
# beschriftet, sieht nach Pflege aus und ist keine. Seit 2.8.0 (G14) baut
# ein eigener Prozess das Symbol wirklich, mit Qt ohne Bildschirm
# (`offscreen`), in jeder Sprache, und loest beide Eintraege aus. Eigener
# Prozess, weil `tray_moeglich()` oben ohne QApplication geprueft wird.
import json as _js17
import subprocess as _sp17
_probe17 = r"""
import json, sys
sys.path.insert(0, sys.argv[1])
from qtpy.QtWidgets import QApplication
from qtpy.QtCore import QObject
from app import fenster_tray as ft
app = QApplication([])
aus = {}
for spr in ft.TRAY_WORTE:
    gerufen = []
    halter = QObject()
    tray = ft.tray_bauen(halter, lambda: gerufen.append("zeigen"),
                         lambda: gerufen.append("beenden"), spr)
    akt = tray.contextMenu().actions()
    for a in akt:
        a.trigger()
    tray.activated.emit(tray.ActivationReason.Trigger)
    aus[spr] = {"texte": [a.text() for a in akt], "gerufen": gerufen}
print(json.dumps(aus))
"""
_qt17 = _sp17.run([sys.executable, "-c", _probe17, str(WURZEL)],
                  capture_output=True, text=True, timeout=120,
                  env={**os.environ, "QT_QPA_PLATFORM": "offscreen"})
if _qt17.returncode != 0 and "No module named" in _qt17.stderr:
    print("   UEBER Qt fehlt in dieser Umgebung, Ablagefach nicht gebaut")
else:
    check(_qt17.returncode == 0,
          f"tray_bauen bricht ab: {_qt17.stderr.strip()[-300:]}")
    _aus17 = _js17.loads(_qt17.stdout.strip().splitlines()[-1]) if _qt17.returncode == 0 else {}
    for _spr, (_beenden17, _zeigen17) in fenster.TRAY_WORTE.items():
        _e17 = _aus17.get(_spr, {})
        check(_e17.get("texte") == [_zeigen17, _beenden17],
              f"Ablagefach {_spr}: Eintraege {_e17.get('texte')}, erwartet "
              f"«{_zeigen17}» und «{_beenden17}»")
        check(_e17.get("gerufen") == ["zeigen", "beenden", "zeigen"],
              f"Ablagefach {_spr}: Eintraege und Linksklick rufen "
              f"{_e17.get('gerufen')}, erwartet zeigen, beenden, zeigen")

# ⚠️ UND DER EINTRAG STEHT UEBERALL. Ihn nur dort zu setzen, wo der
# Klick das Fenster nicht hervorholt, hiesse, den Schreibtisch ueber
# `XDG_CURRENT_DESKTOP` zu erraten. Liegt die Vermutung falsch, ist die
# App unerreichbar. Ein Eintrag, den man nicht anklickt, kostet eine
# Zeile.
check("XDG_CURRENT_DESKTOP" not in ohne_kommentare(_quelle_f),
      "das Ablagefach raet wieder am Schreibtisch herum — der Eintrag "
      "steht ueberall, dann braucht es keine Erkennung")

# Das X: mit Ablagefach versteckt es, ohne schliesst es. Nachgebaut, weil
# der echte Weg ein Fenster braeuchte.
#
# ⚠️ DREI FAELLE, NICHT ZWEI. Am selben Behandler haengt auch «Beenden».
# Ein Nachbau, der nur den Ausloeser «X» kennt, bliebe gruen ueber einem
# Behandler, der JEDES Schliessen abbricht — die App liesse sich dann nur
# noch ueber den Prozessmanager beenden.
_versteckt = []

def _beim_schliessen(hat_fach, beenden_gewuenscht=False):
    """Derselbe Entscheid wie in `main()` — hier ohne Fenster."""
    if beenden_gewuenscht:
        return True
    if not hat_fach:
        return True
    _versteckt.append(True)
    return False

check(_beim_schliessen(False) is True,
      "ohne Ablagefach wird das Schliessen abgefangen — dann ist die App "
      "weg, ohne Fenster und ohne Symbol")
check(_beim_schliessen(True) is False and _versteckt,
      "mit Ablagefach schliesst das X trotzdem")
check(_beim_schliessen(True, True) is True,
      "«Beenden» aus dem Ablagefach wird abgefangen — die App laesst sich "
      "dann nur ueber den Prozessmanager loswerden")

# ⚠️ Und dass `main()` diesen Entscheid WIRKLICH so faellt, statt ihn nur
# hier nachzubauen: eine Pruefung, die ihre eigene Nachbildung prueft,
# ist keine. Deshalb der Blick in den Quelltext.
_quelle = "\n".join(_p.read_text(encoding="utf-8") for _p in [WURZEL / "app" / "fenster.py", *sorted((WURZEL / "app").glob("fenster_*.py"))])
_m_schliessen = _re.search(r"def beim_schliessen\(\)(?:\s*->\s*\w+)?:(.*?)fenster\.events",
                           _quelle, _re.S)
check(_m_schliessen is not None, "`main()` haengt nichts an `closing`")
if _m_schliessen:
    _rumpf = _m_schliessen.group(1)
    check("tray_moeglich()" in _rumpf,
          "`main()` fragt beim Schliessen nicht, ob es ein Ablagefach gibt")
    check("return True" in _rumpf,
          "ohne Ablagefach gibt `main()` das Schliessen nicht frei")
    # ⚠️ VERSTECKEN, nicht minimieren. Ein minimiertes Fenster kommt unter
    # Wayland ueber das Ablagefach nicht zuverlaessig zurueck; ein
    # verstecktes schon. Ein Fenster, das zurueckkommt, ist mehr wert als
    # eines, das seine Stelle behaelt.
    check("hide()" in _rumpf, "`main()` versteckt das Fenster nicht")
    # ⚠️ Und ZUERST. Steht die Abfrage hinter dem Verstecken, ist sie
    # wirkungslos — der Behandler hat dann schon `False` gegeben.
    check("BEENDEN.is_set()" in _rumpf,
          "`main()` fragt den Beendenwunsch nicht ab — «Beenden» versteckt "
          "das Fenster dann nur")
    check(_rumpf.index("BEENDEN.is_set()") < _rumpf.index("hide()"),
          "der Beendenwunsch wird erst nach dem Verstecken gefragt")

# ⚠️ DER MENUEEINTRAG DARF NICHT MEHR AUF `self.close` ZEIGEN. Genau das
# war die Falle: `close()` laeuft in den Behandler, der abbricht.
_m_tray = _re.search(
    r"def tray_richten\(.*?def __init__\(self(?::\s*\w+)?, fenster(?::\s*\w+)?\)(?:\s*->\s*\w+)?:(.*?)sicht\.__init__ =",
    _quelle, _re.S)
check(_m_tray is not None, "`tray_richten()` richtet kein __init__ mehr ein")
if _m_tray:
    _rt = _m_tray.group(1)
    check("BEENDEN.set()" in _rt,
          "der Beenden-Eintrag merkt den Wunsch nicht vor")
    # ⚠️ Der DRITTE Parameter von `tray_bauen` ist der Beenden-Rueckruf.
    # Er muss der eigene Weg sein, nicht `self.close` — das liefe in den
    # Behandler und versteckte nur.
    #
    # Geprueft ueber die ARGUMENTE und nicht ueber einen Textausschnitt: der
    # Aufruf traegt selbst eine Klammer (`fenster_umschalten(self)`), an der
    # ein einfaches `[^)]*`-Muster abbricht und gruen meldet.
    _m_aufruf = _re.search(r"tray_bauen\((.*?)\)\s*$", _rt, _re.S | _re.M)
    check(_m_aufruf is not None, "`tray_bauen` wird nicht mehr aufgerufen")
    if _m_aufruf:
        _args = [a.strip() for a in _re.split(r",(?![^(]*\))",
                                              _m_aufruf.group(1))]
        check(len(_args) == 4,
              f"`tray_bauen` bekommt {len(_args)} Argumente statt vier: "
              f"{_args}")
        check(len(_args) == 4 and _args[2] == "beenden",
              "der Beenden-Rueckruf ist "
              f"{_args[2] if len(_args) > 2 else '?'} statt `beenden` — "
              "zeigt er auf `self.close`, laeuft er in den Behandler und "
              "versteckt nur")

# ⚠️ DER LINKSKLICK. Ohne diese Verbindung hoert das Symbol auf keinen
# Klick, und die Attrappe bliebe daruber gruen.
_m_bauen = _re.search(r"def tray_bauen\(.*?\n    return tray", _quelle, _re.S)
check(_m_bauen is not None, "`tray_bauen()` nicht gefunden")
if _m_bauen:
    _rb = _m_bauen.group(0)
    check("tray.activated.connect" in _rb,
          "das Ablagefachsymbol hoert auf keinen Klick")
    check("ActivationReason.Trigger" in _rb,
          "der einfache Linksklick wird nicht ausgewertet")
    check("tray._geklickt" in _rb,
          "der Rueckruf ist nicht festgemacht — Python raeumt ihn ab, und "
          "die Verbindung stirbt lautlos mit ihm")
    # ⚠️ ZWEI EINTRAEGE IM MENUE: «Beenden» und «Fenster zeigen». Ein
    # dritter waere einer, den niemand braucht.
    check(_rb.count("menu.addAction") == 2,
          f"das Rechtsklickmenue kennt {_rb.count('menu.addAction')} "
          "Eintraege, erwartet sind Beenden und Fenster zeigen")

# Der Umschalter, ohne Qt geprueft — mit einer Attrappe statt eines Fensters.
class _FensterAttrappe:
    def __init__(self, sichtbar=True, klein=False):
        self.sichtbar, self.klein, self.getan = sichtbar, klein, []
        self.lage = None
    def saveGeometry(self):
        self.getan.append("saveGeometry")
        return b"LAGE"
    def restoreGeometry(self, roh):
        self.lage = roh
        self.getan.append("restoreGeometry")
    def isVisible(self):
        return self.sichtbar
    def isMinimized(self):
        return self.klein
    def hide(self):
        self.sichtbar = False
        self.getan.append("hide")
    def showMinimized(self):
        self.klein = True
        self.getan.append("showMinimized")
    def showNormal(self):
        self.sichtbar, self.klein = True, False
        self.getan.append("showNormal")
    # Die Attrappe kennt nur, was `fenster_umschalten` benutzen darf, und
    # wirft bei allem anderen. Eine, die jedem Zugriff ein Objekt liefert,
    # verschluckte einen Wechsel des Rueckwegs.
    def show(self):
        self.sichtbar, self.klein = True, False
        self.getan.append("show")
    def windowState(self):
        self.getan.append("windowState")
        return 0
    def setWindowState(self, wert):
        self.zustand = wert
        self.klein = False
        self.getan.append("setWindowState")
    def raise_(self):
        self.getan.append("raise_")
    def activateWindow(self):
        self.getan.append("activateWindow")

# ⚠️⚠️ VERSTECKEN — UND DIE FRAGE IST ABGESCHLOSSEN.
#
# `showMinimized()` kam unter Wayland nicht zurueck, auch nicht mit
# `windowState`. Andere Qt-Anwendungen mit Ablagefach verhalten sich
# dort genauso: es ist die Wayland-Sperre (xdg-activation), nicht dieser
# Code. Das Ablagefach ist deshalb ein Schalter fuer sichtbar/unsichtbar;
# das Verkleinern gehoert der Fensterleiste.
#
# ⚠️ DIESE WACHE HAELT DEN ENTSCHEID, NICHT NUR DAS VERHALTEN. Wer wieder
# auf `showMinimized()` geht, wird rot und liest hier, warum es nicht
# geht.
_w = _FensterAttrappe(sichtbar=True)
check(fenster.fenster_umschalten(_w) == "versteckt" and not _w.sichtbar,
      "ein sichtbares Fenster wird beim Klick nicht versteckt")
check("hide" in _w.getan and "showMinimized" not in _w.getan,
      "es wird minimiert statt versteckt — unter Wayland kommt ein "
      "minimiertes Fenster ueber das Ablagefach nicht zurueck")
check(fenster.fenster_umschalten(_w) == "gezeigt" and _w.sichtbar,
      "das versteckte Fenster kommt beim Klick nicht zurueck")
# ⚠️ Und es kommt NACH VORNE. Ohne das steht es hinter dem, was gerade
# vorne ist: der Anwender klickt, etwas passiert, und er sieht es nicht.
check("raise_" in _w.getan and "activateWindow" in _w.getan,
      "das Fenster kommt zurueck, aber nicht nach vorne")
# Minimiert zaehlt als «weg», nicht als «sichtbar».
_wk = _FensterAttrappe(sichtbar=True, klein=True)
check(fenster.fenster_umschalten(_wk) == "gezeigt",
      "ein minimiertes Fenster wird beim Klick noch weiter versteckt")

# ⚠️ DIE LAGE WIRD GEMERKT UND WIEDERHERGESTELLT. `hide()` nimmt die
# Flaeche weg, und beim naechsten `showNormal()` entscheidet der
# Fenstermanager neu — ohne gemerkte Lage steht das Fenster danach in
# der Bildschirmmitte.
#
# ⚠️ Geprueft wird, dass GEFRAGT und WIEDERHERGESTELLT wird — nicht, dass
# das Fenster danach an einer bestimmten Stelle steht. Unter Wayland
# entscheidet darueber der Fenstermanager, und eine Pruefung, die etwas
# zusichert, das das Protokoll nicht hergibt, waere eine falsche Zusage.
_wl = _FensterAttrappe(sichtbar=True)
fenster.fenster_umschalten(_wl)          # verstecken
check("saveGeometry" in _wl.getan,
      "die Lage wird vor dem Verstecken nicht gemerkt")
fenster.fenster_umschalten(_wl)          # zeigen
check("restoreGeometry" in _wl.getan,
      "die gemerkte Lage wird beim Zeigen nicht wiederhergestellt")
check(_wl.lage == b"LAGE", f"eine andere Lage kam zurueck: {_wl.lage!r}")
# ⚠️ Und in dieser Reihenfolge: auf ein unsichtbares Fenster wirkt
# `restoreGeometry` nicht.
check(_wl.getan.index("showNormal") < _wl.getan.index("restoreGeometry"),
      "die Lage wird gesetzt, bevor das Fenster wieder da ist")

# Das Symbol muss es geben — sonst steht ein leerer Fleck im Ablagefach.
check((WURZEL / "app" / "static" / "maske.svg").is_file(),
      "das Symbol des Ablagefachs fehlt")

print("   OK   aus als Vorgabe, vier Sprachen, X versteckt, Beenden beendet")


print("\n18. Die Ausgabe ueberlebt einen weggebrochenen Leser")
# Haengt ein Starter eine Pipe an die Ausgabe und geht, waehrend das
# Modell laedt, wirft der naechste `print` einen `BrokenPipeError`.
# `laden_und_starten()` faengt jede Ausnahme und zeigt sie als
# Fehlerseite — das Werkzeug stirbt dann, weil es nicht drucken kann.
#
# ⚠️ ECHT GEPRUEFT, nicht nachgebaut: ein eigener Prozess, dessen Leser
# wirklich weggeht. Eine Attrappe, die `BrokenPipeError` wirft, pruefte
# nur, dass wir `BrokenPipeError` abfangen — nicht, dass der Fall damit
# erledigt ist.
import subprocess
import textwrap

_prog = textwrap.dedent(f"""
    import sys, time
    sys.path.insert(0, {str(WURZEL)!r})
    from core import ausgabe
    ausgabe.sichern()
    print("erste Zeile"); sys.stdout.flush()
    time.sleep(0.4)                      # der Leser geht
    print("zweite Zeile"); sys.stdout.flush()
    print("dritte Zeile"); sys.stdout.flush()
    sys.exit(0)
""")
_p = subprocess.Popen([sys.executable, "-c", _prog],
                      stdout=subprocess.PIPE, stderr=subprocess.PIPE)
_p.stdout.close()
_p.wait(timeout=15)
_stderr = _p.stderr.read().decode(errors="replace")
_p.stderr.close()
check(_p.returncode == 0,
      f"der Prozess starb mit {_p.returncode}, obwohl nur die Ausgabe "
      f"weggebrochen ist:\n      {_stderr.strip()[:300]}")
check("BrokenPipeError" not in _stderr,
      f"BrokenPipeError kam trotzdem durch:\n      {_stderr.strip()[:300]}")

# Und die Gegenprobe im selben Lauf: OHNE die Sicherung muss es sterben.
_ohne = _prog.replace("ausgabe.sichern()", "pass")
_q = subprocess.Popen([sys.executable, "-c", _ohne],
                      stdout=subprocess.PIPE, stderr=subprocess.PIPE)
_q.stdout.close()
_q.wait(timeout=15)
_qerr = _q.stderr.read().decode(errors="replace")
_q.stderr.close()
check(_q.returncode != 0 or "BrokenPipeError" in _qerr,
      "ohne `ausgabe.sichern()` laeuft es auch durch — dann prueft dieser "
      "Punkt nichts")

# ⚠️ Und `main()` muss sie ALS ERSTES rufen. Danach waere zu spaet: die
# ersten Zeilen sind genau die, die beim Laden gedruckt werden.
_m_main = _re.search(r"def main\(\) -> int:(.*?)args, ap = argumente\(\)",
                     _quelle, _re.S)
check(_m_main is not None, "`main()` nicht gefunden")
if _m_main:
    check("ausgabe.sichern()" in _m_main.group(1),
          "`main()` sichert die Ausgabe nicht, bevor es druckt")
if not failures:
    print("   OK   Leser weg, Prozess laeuft weiter (und ohne Sicherung nicht)")


print("\n19. Nur EIN MASCHERA")
# Ein Doppelklick mehr darf kein zweites Fenster oeffnen. Die
# Portpruefung allein genuegt nicht: sie merkt den vergebenen Port und
# folgert «nimm einen anderen» — jedes Fenster suchte sich dann seinen
# eigenen Port.
from core import einmalig

_sockel = Path(_temp.name) / "probe.sock"

check(einmalig.laeuft_schon(_sockel) is False,
      "ohne laufende App meldet `laeuft_schon()` trotzdem eine")

_gesehen = threading.Event()
_faden = einmalig.horche(_gesehen.set, _sockel)
check(_faden is not None, "der Horcher ist nicht gestartet")
check(einmalig.laeuft_schon(_sockel) is True,
      "mit laufendem Horcher wird die laufende App nicht erkannt")
check(_gesehen.wait(3.0),
      "der zweite Start hat sich gemeldet, das Fenster erfaehrt es nicht")

# ⚠️ EINE LEICHE DARF NICHT SPERREN. Der Sockel ueberlebt einen Absturz;
# waere schon die DATEI das Merkmal, liesse sich MASCHERA danach nie mehr
# starten. Deshalb wird verbunden und nicht nachgesehen — dieselbe
# Ueberlegung wie bei `belegt()`, das bindet statt anzuklopfen.
_tot = Path(_temp.name) / "leiche.sock"
_tot.touch()
check(einmalig.laeuft_schon(_tot) is False,
      "eine tote Sockeldatei gilt als laufende App — dann startet "
      "MASCHERA nach einem Absturz nie wieder")
check(not _tot.exists(), "die tote Sockeldatei wird nicht weggeraeumt")

# Und `main()` fragt VOR dem Modell.
if _m_main is not None:
    _vor_modell = _quelle[_quelle.index("def adresse_waehlen("):]
    check("laeuft_schon()" in _vor_modell,
          "`main()` fragt nicht, ob schon eine laeuft")
    check(_vor_modell.index("laeuft_schon()") < _vor_modell.index("belegt(wirt, port)"),
          "die Frage nach der laufenden App kommt erst nach der Portpruefung "
          "— dann fragt der Dialog wieder nach einem anderen Port")
# G12 (Gesamtanalyse 1.12.2026): der Sockel liegt in einem privaten Ordner
# und hat 0600. Ein Ordner, der anderen offensteht, zaehlt nicht.
import stat as _stat19
if os.name != "nt":
    check(_stat19.S_IMODE(_sockel.stat().st_mode) == 0o600,
          f"Sockel hat {oct(_stat19.S_IMODE(_sockel.stat().st_mode))} statt 0600")
    _offen = Path(_temp.name) / "offen"
    _offen.mkdir()
    _offen.chmod(0o777)
    try:
        einmalig._horche_auf(_offen / "x.sock", False)
        check(False, "Horcher in einem offenen Ordner gestartet")
    except OSError:
        pass
    check(einmalig._verbinde(_offen / "x.sock", False) is None,
          "Verbindung in einen offenen Ordner gilt als laufende App")
    _xdg = os.environ.pop("XDG_RUNTIME_DIR", None)
    try:
        _r19 = einmalig.sockelpfad()
    finally:
        if _xdg is not None:
            os.environ["XDG_RUNTIME_DIR"] = _xdg
    check(_r19.parent.name == f"maschera-{os.getuid()}" and _r19.name == "maschera.sock",
          f"Rueckfall nicht im eigenen Ordner: {_r19}")
if not failures:
    print("   OK   erkannt, gemeldet, Leiche raeumt sich weg, Sockel privat")


print("\n20. Das Fenster traegt die Maske, nicht das W")
# «W» ist pywebviews eigenes Symbol; das Fenster soll die Maske tragen.
_m_symbol = _re.search(r"def symbol_richten\(\).*?return \"Maske als",
                       _quelle, _re.S)
check(_m_symbol is not None, "`symbol_richten()` fehlt")
if _m_symbol:
    _rs = _m_symbol.group(0)
    check("maske.svg" in _rs, "das Fenstersymbol kommt nicht aus der Maske")
    # ⚠️ BEIDES. Das eine traegt die Titelleiste, das andere die
    # Fensterliste; wer nur eines setzt, hat das «W» noch woanders.
    check("self.setWindowIcon" in _rs,
          "das Fenster selbst bekommt kein Symbol")
    check("anwendung.setWindowIcon" in _rs,
          "die Anwendung bekommt kein Symbol — in der Fensterliste steht "
          "weiter das W")
check("symbol_richten()" in _quelle.split("def symbol_richten")[0]
      or "symbol_richten())" in _quelle,
      "`symbol_richten()` wird nie gerufen")
if not failures:
    print("   OK   Maske am Fenster und an der Anwendung")

print("\n21. Der Startbildschirm kennt den Dunkelmodus")
# Dieser Bildschirm ist eigenes HTML in Python. Er wird weder von
# `maschera.css` gespeist noch von den Wachen in `test_oberflaeche.js`
# erfasst — die lesen das Blatt und das Skript. Ohne eigenen dunklen
# Zweig blitzt er weiss auf, bevor die dunkle Oberflaeche kommt.
_seite = fenster.startseite()
_stil = _seite[_seite.index("<style>"):_seite.index("</style>")]

check("prefers-color-scheme: dark" in _stil,
      "der Startbildschirm hat keinen dunklen Zweig — er blitzt weiss auf")
check(':root:not([data-thema="hell"])' in _stil,
      "die Systemwahl schlaegt hier die ausdrueckliche Wahl «hell»")
check(':root[data-thema="dunkel"]' in _stil,
      "«dunkel» laesst sich hier nicht erzwingen")

# ⚠️ ZWEI EINHAENGEPUNKTE, EINE LISTE — wie im Blatt. Zwei Listen waeren
# zwei Verwalter, und die eine bliebe beim naechsten Farbwechsel zurueck.
_marken = lambda t: set(_re.findall(r"(--[a-z]+):", t))
_i = _stil.index("prefers-color-scheme: dark")
_j = _stil.index(':root[data-thema="dunkel"]')
check(_marken(_stil[_i:_j]) == _marken(_stil[_j:]),
      "die zwei Einhaengepunkte des Startbildschirms tragen verschiedene "
      "Marken")

# ⚠️ Und KEINE Farbe ausserhalb der Markenschicht. Sonst bleibt beim
# naechsten Knopf wieder eine hell zurueck.
_ohne_marken = _re.sub(r"--[a-z]+:\s*#[0-9a-f]{3,6}", "", _stil)
_rest = _re.findall(r"#[0-9a-fA-F]{3,6}\b", _ohne_marken)
check(not _rest,
      f"{len(_rest)} Farbliteral(e) im Startbildschirm ausserhalb der "
      f"Marken: {sorted(set(_rest))[:4]}")

# Die helle Fassung ist unveraendert — das Aufraeumen sieht man nicht.
check("--grund:#fff" in _stil and "--schrift:#1d1f20" in _stil,
      "die hellen Werte des Startbildschirms haben sich verschoben")
if not failures:
    print("   OK   zwei Einhaengepunkte, eine Liste, keine Farbe daneben")










print("\n23. Die Bruecken zur Seite zeigen nur ihre Methoden")
# pywebview macht jedes oeffentliche Feld eines `js_api`-Objekts fuer die
# Seite erreichbar und steigt dafuer hinein. Ein oeffentliches Feld mit dem
# Fensterobjekt gaebe der Seite `load_url` und `evaluate_js` — und unter
# Windows (WinForms) laeuft das Hineinsteigen endlos
# (`native.AccessibilityObject.Bounds.Empty.Empty…`): das Fenster reagiert
# nicht mehr, und der Prozess waechst, bis der Speicher voll ist.
#
# Geprueft wird am echten Objekt, nicht am Quelltext: jedes Feld, das nicht
# mit `_` beginnt, ist ein Fehler — auch eines, das heute harmlos ist.
import threading as _th23
_b = fenster.Onboarding({}, Path(_temp.name), _th23.Event())
_b._fenster = object()
_offen = sorted(n for n in vars(_b) if not n.startswith("_"))
check(not _offen,
      f"die Bruecke traegt oeffentliche Felder: {_offen} — pywebview reicht "
      f"sie an die Seite weiter und steigt in sie hinein")
_methoden = sorted(n for n in dir(_b)
                   if not n.startswith("_") and callable(getattr(_b, n)))
check(_methoden == ["holen", "im_browser", "neustart", "spaeter", "sprache", "weiter"],
      f"die Bruecke bietet der Seite {_methoden} an, erwartet sind "
      f"holen, im_browser, neustart, spaeter, sprache, weiter")
# Die kleine Bruecke der laufenden Oberflaeche: `neustart` und seit 2.8.0
# `im_browser` (der Browser braucht den Sitzungsschluessel des Fensters).
_k = fenster.Bruecke()
_k._fenster = object()
check(not [n for n in vars(_k) if not n.startswith("_")],
      "die kleine Bruecke traegt oeffentliche Felder")
_km = sorted(n for n in dir(_k)
             if not n.startswith("_") and callable(getattr(_k, n)))
check(_km == ["im_browser", "neustart"], f"die kleine Bruecke bietet {_km} an")

# Der Nachfolger startet auf demselben Weg — und wartet auf den Vorgaenger.
_nb = fenster.neustart_befehl
check(_nb(["C:/m/fenster.py", "--x"], "C:/M/MASCHERA.exe", True, None, 7)
      == ["C:/M/MASCHERA.exe", "--x", "--nach-pid", "7"],
      "Windows startet nicht die .exe neu")
check(_nb(["/tmp/.mount_x/fenster.py", "--model", "/tmp/.mount_x/m", "--y"],
          "/tmp/.mount_x/python3", False, "/opt/M.AppImage", 8)
      == ["/opt/M.AppImage", "--y", "--nach-pid", "8"],
      "die AppImage startet das Python im verschwindenden Einhaengepunkt "
      "oder behaelt den alten Modellpfad")
check(_nb(["app/fenster.py", "--nach-pid", "3", "--z"], "/usr/bin/python3",
          False, None, 9)
      == ["/usr/bin/python3", "app/fenster.py", "--z", "--nach-pid", "9"],
      "ein alter --nach-pid wird weitergereicht")
_tot = subprocess.Popen([sys.executable, "-c", "pass"])
_tot.wait()
check(fenster.warte_auf_ende(_tot.pid, frist=2) is True,
      "warte_auf_ende erkennt einen beendeten Prozess nicht")
check(fenster.warte_auf_ende(os.getpid(), frist=0.5) is False,
      "warte_auf_ende haelt einen laufenden Prozess fuer beendet")
if not failures:
    print(f"   OK   {', '.join(_methoden)} und neustart — kein Feld; "
          "Nachfolger auf drei Wegen")


print("\n24. Unter Windows: Infobereich und Hervorholen ohne Qt")
# Unter Windows baut `pystray` das Symbol, und `zeigen_windows()` liest den
# Wunsch eines zweiten Starts. Geprueft an strengen Attrappen: `pystray`
# und `PIL` werden fuer diesen Punkt ersetzt, das Fenster merkt sich, was
# mit ihm geschah.
import time
import types as _ty24


class _Fenster24:
    def __init__(self):
        self.getan = []

    def show(self):
        self.getan.append("show")

    def restore(self):
        self.getan.append("restore")

    def destroy(self):
        self.getan.append("destroy")


class _Icon24:
    def __init__(self, name, bild, titel, menu):
        self.menu, self.titel, self.gestoppt, self.laeuft = menu, titel, False, False

    def run_detached(self):
        self.laeuft = True

    def stop(self):
        self.gestoppt = True


_pystray = _ty24.SimpleNamespace(
    Icon=_Icon24,
    Menu=lambda *eintraege: list(eintraege),
    MenuItem=lambda wort, rueckruf, default=False: (wort, rueckruf, default))
_pil = _ty24.ModuleType("PIL")
_pil.Image = _ty24.SimpleNamespace(open=lambda pfad: ("bild", str(pfad)))
_vorher24 = {n: sys.modules.get(n) for n in ("pystray", "PIL")}
sys.modules["pystray"], sys.modules["PIL"] = _pystray, _pil
try:
    _f = _Fenster24()
    fenster.BEENDEN.clear()
    _icon = fenster.tray_windows_bauen(_f, "it")
    check(_icon.laeuft, "das Symbol laeuft nicht an (`run_detached` fehlt)")
    check(_icon.titel == fenster.TITEL, "das Symbol traegt nicht den Titel")
    _worte = [e[0] for e in _icon.menu]
    check(_worte == list(reversed(fenster.TRAY_WORTE["it"])),
          f"das Menue sagt {_worte}, erwartet «Fenster zeigen», «Beenden» "
          f"in der Bediensprache")
    check([e[2] for e in _icon.menu] == [True, False],
          "der Linksklick holt das Fenster nicht hervor")
    _icon.menu[0][1](_icon, None)
    check(_f.getan == ["show", "restore"],
          f"«Fenster zeigen» tut {_f.getan}")
    _icon.menu[1][1](_icon, None)
    check(fenster.BEENDEN.is_set(),
          "«Beenden» merkt den Wunsch nicht vor — der Schliessbehandler "
          "versteckte dann nur")
    check(_icon.gestoppt, "«Beenden» laesst das Symbol im Infobereich stehen")
    check(_f.getan[-1] == "destroy", "«Beenden» schliesst das Fenster nicht")

    # Ein zweiter Start holt das Fenster hervor.
    fenster.BEENDEN.clear()
    _g = _Fenster24()
    _faden = fenster.zeigen_windows(_g)
    fenster.ZEIGEN.set()
    for _ in range(40):
        if "show" in _g.getan:
            break
        time.sleep(0.05)
    check("show" in _g.getan,
          "ein zweiter Start holt das Fenster unter Windows nicht hervor")
    fenster.BEENDEN.set()
    _faden.join(timeout=2)
    check(not _faden.is_alive(), "der Horchfaden endet nicht mit dem Programm")
finally:
    for _n, _m in _vorher24.items():
        if _m is None:
            sys.modules.pop(_n, None)
        else:
            sys.modules[_n] = _m
    fenster.BEENDEN.clear()
    fenster.ZEIGEN.clear()
if not failures:
    print("   OK   Symbol, zwei Eintraege, Beenden beendet, zweiter Start holt hervor")

print("\n28. Der Hilfsprozess der Standardbibliothek wird erkannt, fremder Code nicht")
# ⚠️ Unter macOS stand beim Start `fenster.py: error: unrecognized arguments: -B
# -S -I -c from multiprocessing.resource_tracker import main;main(5)`:
# `multiprocessing` startet seinen Tracker ueber die eigene Programmdatei, und
# im eingefrorenen Programm kommen die Argumente bei `fenster.py` an. Erkannt
# wird GENAU dieser eine Aufruf; er wird aufgerufen, nicht als Text ausgefuehrt.
# Wer die Programmdatei mit eigenem Code in `-c` startet, bekommt ihn nicht
# ausgefuehrt — das waere ein Weg, Namen und Rechte dieser App zu borgen.
import importlib.util as _ilu28
_sp28 = _ilu28.spec_from_file_location(
    "_windows_start", WURZEL / "tools/paket/windows_start.py")
_ws = _ilu28.module_from_spec(_sp28)
_sp28.loader.exec_module(_ws)      # startet NICHT: nur als Hauptprogramm
_aufrufe = []
_ok = _ws.hilfsprozess(["x", "-B", "-S", "-I", "-c",
                        "from multiprocessing.resource_tracker import main;main(5)"],
                       tracker=_aufrufe.append)
check(_ok is True and _aufrufe == [5],
      f"der Tracker-Aufruf wird nicht erkannt: {_ok}, {_aufrufe}")
for _fremd in (
        ["x", "-B", "-S", "-I", "-c", "import os;os.system('echo boese')"],
        ["x", "-B", "-S", "-I", "-c",
         "from multiprocessing.resource_tracker import main;main(5);import os"],
        ["x", "-B", "-S", "-I", "-c",
         "from multiprocessing.resource_tracker import main;main(__import__('os'))"],
        ["x", "-c", "from multiprocessing.resource_tracker import main;main(5)"],
        ["x"], ["x", "--model", "m"], []):
    _aufrufe.clear()
    check(_ws.hilfsprozess(_fremd, tracker=_aufrufe.append) is False
          and not _aufrufe, f"ein fremder Aufruf wurde angenommen: {_fremd}")
# Jede Art des Leseprozesses kommt im eingefrorenen Programm an. Bis 3.0.0
# liess `leser()` nur pdf und docx durch: Excel, PowerPoint und OpenDocument
# brachen in den Paketen fuer Windows und macOS ab.
import sys as _sys28
_sys28.path.insert(0, str(WURZEL))
from core import dokumente as _dok28
_gelesen28 = []
_alt28 = _dok28.lese_kind
_dok28.lese_kind = lambda art, pfad: _gelesen28.append(art) or 0
try:
    for _art28 in _dok28.LESER_ARTEN + _dok28.MASKE_ARTEN:
        try:
            _ws.leser(["x", "--maschera-lesen", _art28, "-"], WURZEL)
        except SystemExit:
            pass
    try:
        _ws.leser(["x", "--maschera-lesen", "boese", "-"], WURZEL)
    except SystemExit as _e28:
        check(_e28.code == 2, "eine fremde Art wurde nicht abgewiesen")
finally:
    _dok28.lese_kind = _alt28
check(_gelesen28 == list(_dok28.LESER_ARTEN + _dok28.MASKE_ARTEN),
      f"nicht jede Art erreicht den Leser: {_gelesen28}")
_q = (WURZEL / "tools/paket/windows_start.py").read_text(encoding="utf-8")
check("exec(" not in ohne_kommentare(_q) and "eval(" not in ohne_kommentare(_q),
      "windows_start.py fuehrt Text aus (exec/eval)")
if not failures:
    print("   OK   genau der Tracker-Aufruf, nichts anderes, kein exec")

print("\n27. Was das AppRun an fenster.py weitergibt, kennt fenster.py")
# ⚠️ Bis 1.0.1 gab das `AppRun` `MASCHERA_PORT` als `--port` weiter — eine
# Option, die `fenster.py` nicht hat. Wer die Variable setzte, bekam einen
# Abbruch von argparse; der Kommentar im Skript versprach das Gegenteil.
# Geprueft wird die EIGENSCHAFT: jede `--option` im Aufruf von `fenster.py`
# gibt es dort. Und die Uebersteuerung selbst, am echten Aufruf.
_optionen = set(re.findall(r'add_argument\(\s*"(--[\w-]+)"',
                           "\n".join(_p.read_text(encoding="utf-8") for _p in [WURZEL / "app" / "fenster.py", *sorted((WURZEL / "app").glob("fenster_*.py"))])))
check({"--model", "--im-browser"} <= _optionen,
      f"die Optionen von fenster.py nicht gefunden: {sorted(_optionen)}")
_apprun = ohne_kommentare((WURZEL / "tools/paket/AppRun").read_text(encoding="utf-8"))
_aufruf = _apprun[_apprun.index("fenster.py"):]
_gegeben = set(re.findall(r"(?<![\w-])(--[\w-]+)", _aufruf))
check(_gegeben <= _optionen,
      f"AppRun gibt {sorted(_gegeben - _optionen)} an fenster.py weiter — "
      f"das kennt es nicht")
check(fenster.port_uebersteuerung({"MASCHERA_PORT": "4242"}) == 4242
      and fenster.port_uebersteuerung({"MASCHERA_PORT": " 4242 "}) == 4242,
      "MASCHERA_PORT=4242 wird nicht gelesen")
for _schlecht in ("", "abc", "0", "70000", "-5", "42.5"):
    check(fenster.port_uebersteuerung({"MASCHERA_PORT": _schlecht}) is None,
          f"MASCHERA_PORT={_schlecht!r} gilt als Portnummer")
check(fenster.port_uebersteuerung({}) is None, "ohne Variable gilt ein Port")
if not failures:
    print("   OK   AppRun gibt nur bekannte Optionen weiter; MASCHERA_PORT gelesen")

print("\n30. Herunterladen ist im eigenen Fenster eingeschaltet")
# Feedback 26.10.2026: in der AppImage taten alle Download-Knoepfe nichts.
# pywebview 6 verbindet `downloadRequested` nur mit `ALLOW_DOWNLOADS`, und
# die Vorgabe ist `False`.
_vor30 = len(failures)
_quelle30 = "\n".join(_p.read_text(encoding="utf-8") for _p in [WURZEL / "app" / "fenster.py", *sorted((WURZEL / "app").glob("fenster_*.py"))])
_setzen30 = _quelle30.find('for _schalter in ("ALLOW_DOWNLOADS", "OPEN_EXTERNAL_LINKS_IN_BROWSER"):')
_fenster30 = _quelle30.find("webview.create_window(")
check(_setzen30 > 0 and re.search(r'webview\.settings\[_schalter\] = True', _quelle30) is not None,
      "fenster.py schaltet ALLOW_DOWNLOADS nicht ein; jeder Download-Knopf tut still nichts")
check(0 < _setzen30 < _fenster30,
      "ALLOW_DOWNLOADS wird erst nach create_window gesetzt; der Slot ist dann schon (nicht) verbunden")
try:
    import webview as _wv30
    for _k30 in ("ALLOW_DOWNLOADS", "OPEN_EXTERNAL_LINKS_IN_BROWSER"):
        check(_k30 in _wv30.settings,
              f"pywebview kennt {_k30} nicht mehr; der Schalter wirkt nicht")
except ImportError:
    pass
if len(failures) == _vor30:
    print("   OK   ALLOW_DOWNLOADS vor create_window, pywebview kennt beide Schalter")

print("\n31. Keine Telemetrie von Bibliotheken")
# Befund 26.10.2026: PyMuPDF 2.0 zog onnxruntime 1.31 nach, und dessen
# Laden oeffnete HTTPS zu Microsoft (1DS). Zwei Hebel: der Schalter vor jedem
# fremden Import an JEDEM Einstieg, und PyMuPDF unter 2.
_vor31 = len(failures)
# Seit 2.7.0 am Verhalten (G17): jeder Einstieg wird in einem sauberen
# Unterprozess geladen, und ein Importhaken haelt beim ERSTEN Paket, das
# weder aus der Standardbibliothek noch von MASCHERA kommt, fest, ob die
# Schalter aus `core/umgebung.py` schon gesetzt sind. Die Textsuche davor
# sah nur, ob die Zeile vor der ersten `import`-Zeile stand.
from core.umgebung import SCHALTER as _sch31
_haken31 = """
import os, sys, runpy
EIGEN = {"app", "core", "packs", "serve", "__future__", "_distutils_hack"}
SCH = %r
class Haken:
    def find_spec(self, name, pfad=None, ziel=None):
        kopf = name.split(".")[0]
        if (kopf not in sys.stdlib_module_names and kopf not in EIGEN
                and not kopf.startswith(("dienst_", "fenster_"))
                and not hasattr(Haken, "erst")):
            Haken.erst = (name, sorted(k for k in SCH if os.environ.get(k) != SCH[k]))
        return None
sys.meta_path.insert(0, Haken())
# wsgi laeuft unter gunicorn als Paketmodul `app.wsgi`, die anderen als Datei.
if sys.argv[1].endswith("wsgi.py"):
    runpy.run_module("app.wsgi", run_name="pruefung")
else:
    runpy.run_path(sys.argv[1], run_name="pruefung")
print("ERST", getattr(Haken, "erst", ("keiner", [])))
""" % (_sch31,)
for _f31 in ("app/oberflaeche.py", "app/fenster.py", "app/serve.py", "app/wsgi.py"):
    _env31 = {k: v for k, v in os.environ.items() if k not in _sch31 and not k.startswith("MASCHERA_")}
    _env31["MASCHERA_OHNE_MODELL"] = "1"
    _r31 = _sp7f.run([sys.executable, "-c", _haken31, _f31], cwd=WURZEL, env=_env31,
                     capture_output=True, text=True, timeout=180)
    _zeile31 = next((z for z in _r31.stdout.splitlines() if z.startswith("ERST ")), "")
    check(_r31.returncode == 0 and _zeile31.endswith(", [])"),
          f"{_f31}: beim ersten fremden Import fehlten Schalter: {_zeile31 or _r31.stderr[-300:]!r}")
check(re.search(r"^export ORT_DISABLE_TELEMETRY=1$",
                (WURZEL / "tools/paket/AppRun").read_text(encoding="utf-8"), re.M) is not None,
      "AppRun setzt ORT_DISABLE_TELEMETRY nicht")
check(re.search(r"^ENV ORT_DISABLE_TELEMETRY=1$",
                (WURZEL / "tools/paket/Dockerfile").read_text(encoding="utf-8"), re.M) is not None,
      "Dockerfile setzt ORT_DISABLE_TELEMETRY nicht")
check("ort.disable_telemetry_events()" in (WURZEL / "core/laeufer.py").read_text(encoding="utf-8"),
      "core/laeufer.py schaltet die Telemetrie von onnxruntime nicht ab")
# Release-Lauf 4.12.2026: transformers 5.26 schaltet die Hub-Kerne ohne
# Angabe ein. Das Laden des Modells sagt deshalb ausdruecklich nein.
check(re.search(r"AutoModelForTokenClassification\.from_pretrained\([^)]*use_kernels=False",
                (WURZEL / "core/laeufer.py").read_text(encoding="utf-8")) is not None,
      "core/laeufer.py laedt das Modell ohne use_kernels=False")
# Seit 2.5.1 (EN-033): PyMuPDF ab 2.2 bringt Brotli 1.2.1 ohne den Schreibfehler
# (CVE-2026-111497), verlangt aber Zusatzpakete mit onnxruntime. Deshalb steht es
# in KEINER aufgeloesten Liste, sondern allein in `requirements-pdf.txt`, und
# jeder Installationsweg nimmt diese Liste mit --no-deps.
for _f31 in ("requirements.txt", "tools/paket/requirements-paket.txt",
             "tools/paket/requirements-flatpak.txt",
             "tools/paket/requirements-macos-intel.txt",
             "tools/paket/requirements-appimage.txt"):
    check(re.search(r"^pymupdf", (WURZEL / _f31).read_text(encoding="utf-8"), re.M) is None,
          f"{_f31}: pymupdf in einer aufgeloesten Liste zieht onnxruntime nach")
_z31 = re.search(r"^pymupdf([^\s#]*)", (WURZEL / "requirements-pdf.txt").read_text(encoding="utf-8"), re.M)
_unten31 = re.search(r">=\s*(\d+)\.(\d+)", _z31.group(1)) if _z31 else None
check(_unten31 is not None and (int(_unten31[1]), int(_unten31[2])) >= (2, 2),
      "requirements-pdf.txt: pymupdf ohne Untergrenze >=2.2 (Brotli 1.2.1, CVE-2026-111497)")
# Das Intel-Mac-Paket nimmt seit 2.5.1 eine eigene Liste: PyMuPDF 2.x hat kein
# Rad fuer macOS x86_64. Sie traegt genau 1.28.2 und wird nur ohne
# Abhaengigkeiten und nur als Rad installiert; jede andere Stelle bleibt bei >=2.2.
_intel31 = (WURZEL / "tools/paket/requirements-pdf-macos-intel.txt").read_text(encoding="utf-8")
check(re.search(r"^pymupdf==1\.28\.2$", _intel31, re.M) is not None,
      "requirements-pdf-macos-intel.txt traegt nicht genau pymupdf==1.28.2")
# Dependabot schlug am 5.12.2026 2.2 fuer die Intel-Liste vor, ohne Intel-Rad.
# Unter tools/paket bleibt PyMuPDF deshalb unter 2, in der Wurzel nur unter 3.
_dep31 = (WURZEL / ".github/dependabot.yml").read_text(encoding="utf-8")
_paket31 = _dep31.split('directory: "/tools/paket"', 1)[1].split("package-ecosystem", 1)[0]
check(re.search(r'dependency-name: "pymupdf"\s*\n\s*versions: \[">=2"\]', _paket31) is not None,
      "dependabot.yml: unter /tools/paket fehlt pymupdf >=2 in ignore (kein Intel-Rad)")
_pk31 = (WURZEL / ".github/workflows/pakete.yml").read_text(encoding="utf-8")
check(len(re.findall(r"pip install --require-hashes --no-deps --only-binary=:all: -r tools/paket/sperre/pdf-macos-intel\.txt", _pk31)) == 1
      and "pdf-macos-intel" not in _pk31.split("  macos-intel:", 1)[0]
      and "pdf-macos-intel" not in _pk31.split("  macos-intel-rosetta:", 1)[1],
      "die Intel-Liste fuer PyMuPDF steht nicht genau einmal, nur im Intel-Job, mit --no-deps --only-binary")
for _f31, _soll31 in ((".github/workflows/pakete.yml", 3), (".github/workflows/tests.yml", 2),
                      ("tools/paket/Dockerfile", 2), ("tools/paket/appimage_bauen.fish", 1)):
    # Fortgesetzte Zeilen zusammengezogen; seit 2.8.0 lesen Docker und
    # AppImage die Sperrliste `sperre/pdf.txt` (Punkt 44).
    _q31 = re.sub(r"\\\n\s*", " ", (WURZEL / _f31).read_text(encoding="utf-8"))
    _n31 = len(re.findall(r"--no-deps[^\n]*(?:requirements-pdf|sperre/pdf|/bau/pdf)\.txt", _q31))
    check(_n31 == _soll31, f"{_f31}: {_n31} statt {_soll31} Installationen von requirements-pdf.txt mit --no-deps")
_fp31 = (WURZEL / "tools/paket/flatpak-python-deps.json").read_text(encoding="utf-8")
check("pip3 install --no-index --no-deps" in _fp31,
      "Flatpak installiert mit Aufloesung: PyMuPDF holte die Zusatzpakete")
check(re.search(r"pymupdf-2\.\d+[^\"]*\.whl", _fp31) is not None, "Flatpak traegt nicht PyMuPDF 2.x")
# onnxruntime traegt das Flatpak seit 3.0.0 selbst (S12), in der Fassung der
# AppImage; ueber PyMuPDF darf trotzdem nichts nachkommen.
check(not re.search(r"pymupdf_layout|pymupdf-layout|pymupdf4llm", _fp31),
      "Flatpak traegt die Zusatzpakete von PyMuPDF")
check(len(re.findall(r"onnxruntime-[\d.]+-", _fp31)) == 1,
      "Flatpak: onnxruntime nicht genau einmal")
for _f31 in (*sorted(str(_d.relative_to(WURZEL)) for _d in (WURZEL / "core/dokumente").glob("*.py")),
              "tests/test_scan_pdf.py"):
    check(not re.search(r"^\s*import fitz", (WURZEL / _f31).read_text(encoding="utf-8"), re.M),
          f"{_f31}: Rueckgriff auf `import fitz` (nur `fitz` hatten Fassungen vor 1.24)")
# pywebview festgelegt (6.x schaltete Downloads still ab). Seit 2.8.0
# stehen die Bauten auf GitHub in eigenen Listen statt in pakete.yml.
for _f31 in ("tools/paket/requirements-appimage.txt", "tools/paket/requirements-flatpak.txt",
             "tools/paket/requirements-windows.txt", "tools/paket/requirements-macos.txt",
             "tools/paket/requirements-macos-intel-bau.txt"):
    # Ohne Kommentare: dort steht «pywebview» auch als Wort.
    _q31 = re.sub(r"(^|\s)#.*$", "", (WURZEL / _f31).read_text(encoding="utf-8"), flags=re.M)
    _angaben31 = re.findall(r"(?:^|[\s\"])(pywebview(?:\[qt\])?[<>=][^\s\"]*|pywebview(?=\s))", _q31, re.M)
    check(_angaben31 and all(">=6.2.1,<7" in a for a in _angaben31),
          f"{_f31}: pywebview nicht auf >=6.2.1,<7 festgelegt ({_angaben31})")
if len(failures) == _vor31:
    print("   OK   Schalter an vier Einstiegen (am Verhalten), AppRun, Dockerfile; pymupdf >=2.2 nur mit --no-deps; pywebview festgelegt")

print("\n36. Gesamtanalyse 1.12.2026 (G10): Startfehler im Fenster maskiert, mit CSP")
_vor36 = len(failures)
_seite36 = fenster.startfehler_html(RuntimeError("<script>alert(1)</script> & <img src=x onerror=y>"))
check("<script>" not in _seite36 and "<img" not in _seite36,
      f"Fehlertext als HTML eingesetzt: {_seite36[-160:]}")
check("&lt;script&gt;" in _seite36, "Fehlertext fehlt oder anders maskiert")
check("Content-Security-Policy" in _seite36 and "default-src 'none'" in _seite36,
      "Fehlerseite ohne eigene CSP")
import inspect as _insp
_haupt36 = _insp.getsource(fenster.Start.laden_und_starten)
# Ein `Abbruch` (fehlerhafte Vorgabe der IT) ist ein SystemExit und lief an
# `except Exception` vorbei: der Faden endete wortlos (D2). Echt aufgerufen.
from core.hinweise import Abbruch as _Abbruch36


class _Fenster36:
    def __init__(self) -> None:
        self.html: str | None = None

    def load_html(self, h: str) -> None:
        self.html = h

    def load_url(self, _u: str) -> None:
        pass


_s36 = fenster.Start(_ap5.Namespace(model="x", onnx=None, ohne_modell=False, pack="ch"))


def _wirft36(_sitzung: str) -> None:
    raise _Abbruch36("Zentrale Vorgaben ungueltig: Probe", schluessel="vorgaben_ungueltig")


_s36.dienst_starten = _wirft36  # type: ignore[method-assign]
_f36 = _Fenster36()
try:
    _s36.laden_und_starten(_f36)
except SystemExit:
    pass
check(_f36.html is not None and "Zentrale Vorgaben ungueltig" in _f36.html,
      "ein Abbruch beim Start erscheint nicht im Fenster")
check("load_html(startfehler_html(e))" in _haupt36 and "f\"pre-wrap'>{e}" not in _haupt36,
      "main setzt den Fehlertext wieder selbst ins HTML")
if len(failures) == _vor36:
    print("   OK   <script> maskiert, CSP default-src 'none'")

print()
if failures:
    print(f"{len(failures)} Pruefung(en) fehlgeschlagen.")
    raise SystemExit(1)
print("Fenster, Adresse, Port und Berechtigungen in Ordnung.")
