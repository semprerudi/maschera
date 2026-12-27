#!/usr/bin/env python3
"""Das Nachladen des Modells — ohne Netz, ohne Fenster, ohne 1,2 GB.

    python3 tests/test_modell.py

⚠️ **Die Quelle ist ein eigener Server auf 127.0.0.1.** Gegen Hugging Face
zu pruefen hiesse, bei jedem Lauf ein Gigabyte zu ziehen und beim
Ausbleiben der Verbindung rot zu werden — eine Wache, die vom Netz
abhaengt, meldet Netzausfaelle und keine Fehler.

⚠️ **Die wichtigsten Punkte sind die, in denen es SCHIEFGEHT.** Ein
Holweg, der bei gutem Wetter funktioniert, ist die Haelfte; die andere
ist, dass eine falsche Datei nicht liegen bleibt und wie ein fertiges
Modell aussieht.
"""
import hashlib
import http.server
import json
import os
import sys
import tempfile
import time
import threading
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))

from core import modell
from core.modell import PFLICHT, Abgelehnt

failures: list[str] = []


def check(ok: bool, msg: str) -> None:
    if not ok:
        failures.append(msg)
        print(f"   FEHL {msg}")


TMP = Path(tempfile.mkdtemp(prefix="maschera-modell-"))
INHALT = {n: (f"inhalt von {n} ".encode() * 40) for n in PFLICHT}

# --- Ein Server, der genau diese fuenf Dateien ausliefert -------------------
QUELLE = TMP / "quelle"
QUELLE.mkdir()
for _n, _b in INHALT.items():
    (QUELLE / _n).write_bytes(_b)


class Stille(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


_srv = http.server.ThreadingHTTPServer(
    ("127.0.0.1", 0),
    lambda *a, **k: Stille(*a, directory=str(QUELLE), **k))
threading.Thread(target=_srv.serve_forever, daemon=True).start()
PORT = _srv.server_address[1]


def manifest(kaputt: str | None = None) -> dict:
    """Ein Manifest ueber die fuenf Proben. `kaputt` verfaelscht eine Summe."""
    dateien = {}
    for n, b in INHALT.items():
        summe = hashlib.sha256(b).hexdigest()
        if n == kaputt:
            summe = "0" * 64
        dateien[n] = {"bytes": len(b), "sha256": summe}
    return {"name": "probe",
            "quelle": f"http://127.0.0.1:{PORT}/{{datei}}",
            "bytes": sum(len(b) for b in INHALT.values()),
            "dateien": dateien}


print("1. Ein vollstaendiges Modell wird gefunden, ein halbes nicht")
_ort = TMP / "halb"
_ort.mkdir()
check(not modell.vollstaendig(_ort), "ein LEERES Verzeichnis gilt als Modell")
for _n in PFLICHT[:-1]:
    (_ort / _n).write_bytes(b"x")
check(not modell.vollstaendig(_ort),
      "vier von fuenf Dateien gelten als vollstaendiges Modell — dann "
      "startet das Werkzeug in ein Modell hinein, das es nicht gibt")
(_ort / PFLICHT[-1]).write_bytes(b"x")
check(modell.vollstaendig(_ort), "fuenf von fuenf gelten NICHT als Modell")
print("   OK   leer nein, vier nein, fuenf ja")

print("\n2. Geholt wird nur auf Befehl — und dann vollstaendig")
_ziel = TMP / "geholt"
_gesehen = []
_ergebnis = modell.hole(manifest(), _ziel,
                        melde=lambda n, a, b: _gesehen.append(n))
check(modell.vollstaendig(_ergebnis), "nach dem Holen fehlt etwas")
for _n in PFLICHT:
    check((_ziel / _n).read_bytes() == INHALT[_n],
          f"{_n} kam anders an, als es abgeschickt wurde")
check(set(_gesehen) == set(PFLICHT),
      f"die Anzeige sah nicht alle Dateien: {sorted(set(_gesehen))}")
print(f"   OK   {len(PFLICHT)} Dateien, Inhalt gleich, Anzeige vollstaendig")

print("\n3. Eine falsche Pruefsumme bleibt NICHT liegen")
# ⚠️⚠️ DER WICHTIGSTE PUNKT DIESER DATEI. Bliebe die falsche Datei am
# richtigen Platz, saehe `vollstaendig()` sie beim naechsten Start und
# meldete ein fertiges Modell. Der Anwender bekaeme eine Erkennung, die
# auf etwas laeuft, das niemand geprueft hat — und die Anzeige waere
# gruen. Genau die Bauart, vor der «ein leerer Befund ist keine
# Entwarnung» warnt, nur schlimmer: hier ist der Befund nicht leer,
# sondern falsch.
_ziel3 = TMP / "kaputt"
try:
    modell.hole(manifest(kaputt="tokenizer.json"), _ziel3)
    check(False, "eine falsche Pruefsumme wurde angenommen")
except Abgelehnt as e:
    check("Pruefsumme" in str(e), f"abgewiesen, aber mit falschem Grund: {e}")
check(not (_ziel3 / "tokenizer.json").is_file(),
      "die verworfene Datei liegt trotzdem da")
check(not list(_ziel3.glob("*.teil")),
      "eine `.teil`-Datei ist liegengeblieben")
check(not modell.vollstaendig(_ziel3),
      "das halbe Verzeichnis gilt als fertiges Modell — beim naechsten "
      "Start liefe die Erkennung darauf los")
print("   OK   abgewiesen, verworfen, kein Rest, gilt nicht als Modell")

print("\n4. Eine fehlende Quelle bricht ab, statt Leeres abzulegen")
_m = manifest()
_m["quelle"] = f"http://127.0.0.1:{PORT}/gibtesnicht-{{datei}}"
_ziel4 = TMP / "leer"
try:
    modell.hole(_m, _ziel4)
    check(False, "eine unerreichbare Quelle wurde nicht gemeldet")
except Abgelehnt:
    pass
check(not list(_ziel4.glob("*.teil")), "`.teil` liegengeblieben")
check(not modell.vollstaendig(_ziel4), "leeres Verzeichnis gilt als Modell")
print("   OK   Abbruch ohne Rest")

print("\n5. Ein Abbruch mittendrin laesst nichts Halbes zurueck")
# ⚠️ Der Anwender darf jederzeit abbrechen — das steht so in der
# Forderung an den Dialog. Wichtig ist nicht, DASS es abbricht, sondern
# was danach auf der Platte liegt.
_ziel5 = TMP / "abbruch"
try:
    modell.hole(manifest(), _ziel5, abbruch=lambda: True)
    check(False, "der Abbruch wurde nicht beachtet")
except Abgelehnt as e:
    check("abgebrochen" in str(e), f"anderer Grund als Abbruch: {e}")
check(not list(_ziel5.glob("*.teil")), "`.teil` nach Abbruch liegengeblieben")
check(not modell.vollstaendig(_ziel5), "nach Abbruch gilt es als Modell")
print("   OK   abgebrochen, nichts Halbes zurueck")

print("\n6. Ein zweiter Anlauf holt nur, was fehlt")
# ⚠️ 1,2 GB zweimal ueber Mobilfunk sind genau der Schaden, den die Frage
# vor dem Laden verhindern soll. Wer nach einem Abbruch neu anfaengt, soll
# die fertigen Dateien behalten.
_ziel6 = TMP / "zweiter"
modell.hole(manifest(), _ziel6)
(_ziel6 / "tokenizer.json").unlink()
_nochmal = []
modell.hole(manifest(), _ziel6, melde=lambda n, a, b: _nochmal.append(n))
check(modell.vollstaendig(_ziel6), "der zweite Anlauf blieb unvollstaendig")
check(_nochmal.count("model.safetensors") <= 1,
      "die grosse Datei wurde ein zweites Mal geholt, obwohl sie stimmte")
print("   OK   die vorhandenen bleiben, die fehlende kommt")

print("\n7. `pruefe()` findet eine veraenderte Datei")
_schaeden = modell.pruefe(_ziel6, manifest())
check(not _schaeden, f"ein sauberes Modell wird bemaengelt: {_schaeden}")
(_ziel6 / "config.json").write_bytes(b"etwas anderes")
_schaeden = modell.pruefe(_ziel6, manifest())
check(any("config.json" in s for s in _schaeden),
      "eine veraenderte Datei faellt nicht auf")
print("   OK   sauber still, veraendert gemeldet")

print("\n8. Das Manifest im Pack ist lesbar und deckt alle Pflichtdateien")
_m8 = modell.manifest("ch")
check(_m8["dateien"].keys() >= set(PFLICHT),
      f"das Manifest kennt nicht alle Pflichtdateien: {sorted(_m8['dateien'])}")
check("{datei}" in _m8["quelle"],
      f"die Quelle hat keine Stelle fuer den Dateinamen: {_m8['quelle']}")
# E1 (16.10.2026): ein fester Commit, nicht `main`.
import re as _re8
check(_re8.search(r"/resolve/[0-9a-f]{40}/\{datei\}$", _m8["quelle"]) is not None,
      f"die Quelle zeigt nicht auf einen festen Commit: {_m8['quelle']}")
# Eine Teststufe darf ein Modell tragen, das noch nicht hochgeladen ist (der
# Server baut aus `runs/`); ihr Commit steht dann auf lauter Nullen. Ein
# Release nicht: Flatpak, Arch und der Bau auf GitHub holten sonst nichts.
_fassung8 = _re8.search(r'^VERSION = "([^"]+)"', (WURZEL / "app" / "serve.py").read_text(encoding="utf-8"), _re8.M)[1]
_offen8 = [q for q in (_m8["quelle"], _m8["onnx"]["quelle"]) if "/resolve/" + "0" * 40 + "/" in q]
check(not _offen8 or "-test." in _fassung8,
      f"{_fassung8}: das Modell {_m8['name']} liegt noch nicht auf Hugging Face (Commit aus Nullen)")
check(modell.groesse(_m8) > 1_000_000_000,
      f"das Manifest meldet {modell.groesse(_m8)} Bytes — das ist kein "
      f"Modell dieser Bauart")
print(f"   OK   {modell.groesse(_m8) / 1e9:.2f} GB aus packs/ch/modell.json")

print("\n9. Der Ort ist NICHT ~/.config/")
# ⚠️ «Nichts wird geschrieben ausser den Einstellungen» — ein Modell ist
# keine Einstellung. Es gehoert unter XDG_DATA_HOME, damit es beim
# Sichern des Heimatverzeichnisses nicht mitfaehrt und beim Loeschen
# nichts kostet.
from core import pfade
_ort9 = str(pfade.modell("probe"))
check(".config" not in _ort9,
      f"das Modell landet unter .config: {_ort9}")
check("share" in _ort9 or os.environ.get("XDG_DATA_HOME"),
      f"das Modell landet nicht im Datenverzeichnis: {_ort9}")
print(f"   OK   {_ort9}")

print("\n9b. Ein Netzfehler sagt, wo zu suchen ist")
# ⚠️⚠️ Hugging Face antwortet mit 401 AUCH auf ein Repositorium, das es
# nicht gibt oder das nicht oeffentlich ist — es will dessen Existenz nicht
# verraten. «config.json nicht erreichbar: HTTP Error 401» liest sich wie
# ein Anmeldeproblem; wer die Meldung woertlich nimmt, sucht nach einem
# Zugangsschluessel, den es nicht braucht.
#
# Eine Fehlermeldung ist ein Befund ueber die ANTWORT und nicht ueber die
# URSACHE.
import urllib.error as _ue
from core.modell import _grund

_faelle = [
    (401, "Repositorium", "401 muss die haeufigste Ursache nennen"),
    (403, "Repositorium", "403 ist derselbe Fall wie 401"),
    (404, "Manifest", "404 muss auf Zweig oder Dateinamen zeigen"),
    (503, "Gegenstelle", "5xx muss sagen, dass es nicht am Anwender liegt"),
]
for _code, _wort, _warum in _faelle:
    _satz = _grund(_ue.HTTPError("u", _code, "x", None, None))
    check(_wort in _satz, f"{_warum}: {_satz!r}")
    check(str(_code) in _satz, f"HTTP {_code} steht nicht im Satz: {_satz!r}")
check("Verbindung" in _grund(_ue.URLError("kein DNS")),
      "ein Ausfall ohne HTTP-Antwort wird nicht als solcher benannt")

# Gegenprobe: die Wache darf nicht bei JEDEM Satz zufrieden sein.
check("Repositorium" not in _grund(_ue.HTTPError("u", 404, "x", None, None)),
      "404 bekommt denselben Satz wie 401 — dann sagt er nichts")
print("   OK   401/403, 404, 5xx und Ausfall bekommen eigene Saetze")

print("\n9c. Jeder geworfene Schluessel steht in allen vier Sprachen")
# ⚠️⚠️ `core/modell.py` spricht eine Sprache, das Onboarding vier. Ein
# fertiger deutscher Satz von hier waere dort ein Fremdkoerper. Deshalb
# traegt `Abgelehnt` einen SCHLUESSEL, und die Saetze stehen in
# `app/fenster.py` in `START_SAETZE` — dieselbe Bauart wie
# `core/hinweise.py` fuer den Server.
#
# ⚠️ Damit gibt es zwei Orte fuer eine Sache. Deshalb hier die Klammer:
# JEDER Schluessel, den dieses Modul wirft, muss in ALLEN VIER Sprachen
# einen Satz haben. Ein Schluessel ohne Satz zeigt dem Anwender nichts —
# die Seite fiele auf den deutschen Rohtext zurueck.
#
# ⚠️ Gelesen wird der QUELLTEXT und nicht eine Liste. Wer eine neue
# Absage einbaut, faellt hier auf, ohne dass jemand daran denkt.
import re as _re9c
from app import fenster as _fen

_quelle = (WURZEL / "core" / "modell.py").read_text(encoding="utf-8")
_geworfen = set(_re9c.findall(r'"(m_f_[a-z_]+)"', _quelle))
check(_geworfen, "core/modell.py wirft keine Schluessel mehr — dann steht "
                 "die Uebersetzung wieder still")
for _spr, _saetze in _fen.START_SAETZE.items():
    _fehlt = sorted(_geworfen - set(_saetze))
    check(not _fehlt,
          f"{_spr}: fuer {_fehlt} gibt es keinen Satz — der Anwender saehe "
          f"den deutschen Rohtext")

# ⚠️ Und die Gegenrichtung: ein Satz ohne Werfer ist tote Last, die beim
# naechsten Umbau niemand mehr zuordnen kann.
_uebrig = sorted({k for k in _fen.START_SAETZE["de"] if k.startswith("m_f_")}
                 - _geworfen)
check(not _uebrig,
      f"fuer {_uebrig} gibt es einen Satz, aber niemand wirft sie")

# ⚠️ `_grund()` und `_grund_schluessel()` muessen DIESELBEN Faelle
# unterscheiden. Zwei Einteilungen, die auseinanderlaufen, waeren ein
# Terminal, das etwas anderes sagt als das Fenster.
import urllib.error as _ue9c
from core.modell import _grund, _grund_schluessel
for _code, _erwartet in ((401, "m_f_nicht_berechtigt"),
                         (403, "m_f_nicht_berechtigt"),
                         (404, "m_f_nicht_gefunden"),
                         (503, "m_f_gegenstelle")):
    _f = _ue9c.HTTPError("u", _code, "x", None, None)
    _s, _w = _grund_schluessel(_f)
    check(_s == _erwartet, f"HTTP {_code} -> {_s}, erwartet {_erwartet}")
    check(str(_code) in _grund(_f),
          f"der deutsche Satz zu HTTP {_code} nennt die Zahl nicht")
print(f"   OK   {len(_geworfen)} Schluessel, vier Sprachen, keine tote Last")

print("\n10. Die Windows-Wege laufen — auf dieser Maschine nachgeprueft")
# ⚠️⚠️ WINDOWS-ZWEIGE, AUF LINUX GEPRUEFT. Zwei Stellen liessen das
# Fenster unter Windows gar nicht erst starten, eine dritte waere
# schlimmer, weil sie NICHT abstuerzt:
#
#   core/einmalig.py   `os.getuid()` ist «Availability: Unix», und
#                      `socket.AF_UNIX` gibt es dort nicht -> AttributeError
#                      beim Start, bevor irgendetwas anderes passiert.
#   core/pfade.py      `~/.config` LAESST sich unter Windows anlegen. Das
#                      Werkzeug schriebe also klaglos an einen Ort, an dem
#                      kein Windows-Programm etwas sucht und den keine
#                      Sicherung erfasst. Ein Fehler, der laut ist, kostet
#                      eine Stunde; einer, der leise ist, kostet die Datei.
#
# Beide Module nehmen `windows` als Schalter bzw. lesen die
# Umgebungsvariablen, also laesst sich der fremde Zweig hier durchlaufen.
# Ein Zweig, der nur auf einer Maschine laeuft, die im Testlauf niemand
# hat, waere ein ungeprueft ausgeliefertes Stueck.
import threading
from core import einmalig

for _modus, _name in ((False, "POSIX"), (True, "Windows")):
    _tmp = Path(tempfile.mkdtemp(prefix="maschera-einmal-"))
    _pfad = _tmp / ("maschera.port" if _modus else "maschera.sock")
    check(einmalig.laeuft_schon(_pfad, windows=_modus) is False,
          f"{_name}: es laeuft schon, bevor etwas horcht")
    _gesehen = threading.Event()
    _faden = einmalig.horche(_gesehen.set, _pfad, windows=_modus)
    check(_faden is not None, f"{_name}: der Horcher kam nicht auf")
    check(einmalig.laeuft_schon(_pfad, windows=_modus) is True,
          f"{_name}: der laufende Horcher wird nicht erkannt — dann gehen "
          f"zwei Fenster auf")
    check(_gesehen.wait(3.0),
          f"{_name}: das Zeichen kam nicht an — das erste Fenster kaeme "
          f"nicht nach vorne")
    if _modus:
        check(_pfad.read_text(encoding="utf-8").strip().isdigit(),
              "der Windows-Weg schreibt keine Portnummer hin")

# ⚠️ Und die Leiche. Eine Portdatei mit einer Nummer, auf der niemand mehr
# horcht, ist genauso irrefuehrend wie ein ueberlebender Unix-Sockel: sie
# sagt «laeuft», wo nichts laeuft. Gefragt wird durch VERBINDEN.
_leiche = Path(tempfile.mkdtemp()) / "maschera.port"
_leiche.write_text("1", encoding="utf-8")
check(einmalig.laeuft_schon(_leiche, windows=True) is False,
      "eine Portdatei ohne Horcher gilt als laufende Anwendung")
check(not _leiche.exists(), "die Leiche wurde nicht weggeraeumt — "
      "`horche()` koennte danach nicht binden")
print("   OK   beide Wege horchen, erkennen und raeumen die Leiche weg")

print("\n11. Die Orte stimmen auf beiden Plattformen")
from core import pfade as _pf

_alt = {k: os.environ.get(k) for k in
        ("XDG_CONFIG_HOME", "XDG_DATA_HOME", "APPDATA", "LOCALAPPDATA")}
try:
    for _k in _alt:
        os.environ.pop(_k, None)
    os.environ["APPDATA"] = r"C:\Users\probe\AppData\Roaming"
    os.environ["LOCALAPPDATA"] = r"C:\Users\probe\AppData\Local"
    _pf.WINDOWS = True
    check("Roaming" in str(_pf.konfig("regeln.yaml")),
          f"Windows: die Einstellungen landen nicht in APPDATA: "
          f"{_pf.konfig('regeln.yaml')}")
    check(".config" not in str(_pf.konfig("regeln.yaml")),
          "Windows: die Einstellungen landen in ~/.config — dort sucht "
          "kein Windows-Programm, und keine Sicherung erfasst es")
    # ⚠️ Und das Modell NICHT ins wandernde Profil. 1,2 GB, die bei jeder
    # Anmeldung durchs Netz gehen, waeren ein stiller Dauerschaden.
    check("Local" in str(_pf.modell("ch-v63b"))
          and "Roaming" not in str(_pf.modell("ch-v63b")),
          f"Windows: das Modell landet im wandernden Profil: "
          f"{_pf.modell('ch-v63b')}")
    # Eine gesetzte XDG-Variable gewinnt trotzdem — die Wachen lenken
    # damit die Einstellungen des Anwenders beiseite.
    os.environ["XDG_CONFIG_HOME"] = "/tmp/gelenkt"
    check(str(_pf.konfig("x")).startswith("/tmp/gelenkt"),
          "XDG_CONFIG_HOME wird unter Windows ignoriert — dann greift "
          "keine Wache mehr an den Einstellungen vorbei")
finally:
    _pf.WINDOWS = os.name == "nt"
    for _k, _v in _alt.items():
        os.environ.pop(_k, None)
        if _v is not None:
            os.environ[_k] = _v
print("   OK   APPDATA fuer Einstellungen, LOCALAPPDATA fuer das Modell")

print("\n12. Ein Modell wird nur aus safetensors und ohne Hub-Rechenkerne geladen")
# ⚠️ OHNE `use_safetensors=True` faellt `from_pretrained` still auf
# `pytorch_model.bin` zurueck — eine Pickle-Datei, die beim Laden Code
# ausfuehren kann (CVE-2025-32434 betraf `torch.load`, der Weg dorthin ist
# derselbe). Mit dem Flag bricht das Laden ab, statt etwas anderes zu oeffnen.
#
# Geprueft wird die EIGENSCHAFT, nicht eine Liste: jeder Aufruf von
# `AutoModelForTokenClassification.from_pretrained(` im Laufzeitpfad und im
# Ausfuhrwerkzeug traegt das Flag. `train.py` bleibt aussen vor — dort kann
# ein Basismodell vom Hub kommen, das nicht in jedem Fall safetensors hat.
import re as _re12

_orte12 = [*(WURZEL / "app").rglob("*.py"), *(WURZEL / "core").rglob("*.py"),
           WURZEL / "tools" / "evaluate_model.py",
           WURZEL / "tools" / "build_release.py",
           WURZEL / "tools" / "onnx_vergleich.py",
           WURZEL / "tools" / "filter_document.py"]
_gefunden12 = 0
for _datei12 in _orte12:
    if not _datei12.is_file():
        continue
    _text12 = _datei12.read_text(encoding="utf-8")
    for _m12 in _re12.finditer(
            r"AutoModel\w*\.from_pretrained\((.*?)\)\s*\n", _text12, _re12.S):
        _gefunden12 += 1
        check("use_safetensors=True" in _m12.group(1),
              f"{_datei12.relative_to(WURZEL)}: from_pretrained ohne "
              f"use_safetensors=True")
        # 7.12.2026: transformers 5.26 schaltet ohne Angabe die Rechenkerne
        # vom Hub ein und bricht ab, wo `kernels` fehlt (in jedem Paket und
        # im Job onnx-export). Lokal faellt das nicht auf.
        check("use_kernels=False" in _m12.group(1),
              f"{_datei12.relative_to(WURZEL)}: from_pretrained ohne "
              f"use_kernels=False")
check(_gefunden12 >= 2,
      f"nur {_gefunden12} Aufrufe gefunden, 2+ erwartet — dann sucht die "
      f"Wache an der falschen Stelle")
print(f"   OK   {_gefunden12} Aufrufe, alle mit use_safetensors=True "
      f"und use_kernels=False")

print("\n13. Die Referenz der Mac-Pakete gehoert zum ausgelieferten Modell")
# Der Rauchtest beider Mac-Pakete vergleicht mit `tests/referenz_mac/`. Nach
# dem Wechsel auf ein neues Modell stimmt sie nicht mehr; ohne diese Wache
# merkt das erst der Release-Lauf auf GitHub (27.11.2026, Release 2.5.0).
import json as _js13
_ref13 = _js13.loads((WURZEL / "tests" / "referenz_mac" / "referenz.json")
                     .read_text(encoding="utf-8"))
_man13 = _js13.loads((WURZEL / "packs" / "ch" / "modell.json")
                     .read_text(encoding="utf-8"))["name"]
check(_ref13.get("_modell") == _man13,
      f"tests/referenz_mac/referenz.json gehoert zu {_ref13.get('_modell')!r}, "
      f"ausgeliefert wird {_man13!r}. Neu anlegen: "
      f"tools/paket/referenz_pruefen.py --anlegen (Server ohne eigene Regeln)")
print(f"   OK   Referenz und Manifest nennen beide {_man13}"
      if _ref13.get("_modell") == _man13 else "   FEHL siehe oben")

print("\n14. Gegenpruefung 28.11.2026: ein Download bricht ab, sobald er groesser ist als angekuendigt")
import io as _io14
import tempfile as _tf14
import urllib.request as _ur14
class _Antwort14(_io14.BytesIO):
    def __enter__(self):
        return self
    def __exit__(self, *_a):
        return False
_gelesen14 = []
class _Gross14(_Antwort14):
    def read(self, n=-1):
        b = super().read(n)
        _gelesen14.append(len(b))
        return b
_alt14 = _ur14.urlopen
_ur14.urlopen = lambda *_a, **_k: _Gross14(b"x" * 10_000_000)
try:
    with _tf14.TemporaryDirectory() as _o14:
        try:
            modell._hole_datei("https://example.invalid/x", Path(_o14) / "x.bin", "0" * 64, 2048)
            check(False, "ein zu grosser Download wird angenommen")
        except modell.Abgelehnt as e:
            check(getattr(e, "schluessel", "") == "m_f_groesse", f"falscher Grund: {e!r}")
finally:
    _ur14.urlopen = _alt14
check(sum(_gelesen14) < 2_000_000, f"vor dem Abbruch {sum(_gelesen14)} Bytes gelesen")
print("   OK   Abbruch nach dem ersten Stueck ueber der angekuendigten Groesse")

print("15. Gesamtanalyse 1.12.2026 (G11): Vertrag streng, kleine Dateien beim Start")
_n15 = len(failures)
sys.path.insert(0, str(WURZEL / "tools"))
from evaluate_model import TorchScorer
from packs import load_pack
_pack15 = load_pack("ch")
_s15 = object.__new__(TorchScorer)
for _hash, _soll in ((None, "Abbruch"), ("0" * 8, "Abbruch"), (_pack15.get_label_hash(), "durch")):
    _s15.label_hash = _hash
    try:
        _s15.check_contract(_pack15)
        _ist = "durch"
    except SystemExit:
        _ist = "Abbruch"
    check(_ist == _soll, f"label_hash={_hash!r}: {_ist} statt {_soll}")
_m15 = modell.manifest("ch")
with tempfile.TemporaryDirectory() as _t15:
    _ort = Path(_t15) / _m15["name"]
    _ort.mkdir()
    _klein = [n for n in PFLICHT if n != "model.safetensors"]
    _quelle = WURZEL / "runs" / _m15["name"]
    if all((_quelle / n).is_file() for n in _klein):
        for _n in _klein:
            (_ort / _n).write_bytes((_quelle / _n).read_bytes())
        check(modell.pruefe_beim_start(_ort, _m15, teil="klein") == [],
              "echtes Modell als beschaedigt gemeldet")
        # Seit 2.8.0 die Gewichte mit (G11): fehlen sie, oder ist es eine
        # andere Datei, meldet der Start es.
        check(any("model.safetensors fehlt" in x
                  for x in modell.pruefe_beim_start(_ort, _m15)),
              "fehlende Gewichte nicht gemeldet")
        (_ort / "model.safetensors").write_bytes(b"\0" * 64)
        check(any("model.safetensors weicht" in x
                  for x in modell.pruefe_beim_start(_ort, _m15)),
              "ausgetauschte Gewichte nicht erkannt")
        (_ort / "model.safetensors").unlink()
        if (_quelle / "model.safetensors").is_file():
            (_ort / "model.safetensors").symlink_to(_quelle / "model.safetensors")
            check(modell.pruefe_beim_start(_ort, _m15) == [],
                  "echte Gewichte als beschaedigt gemeldet")
        (_ort / "tokenizer_config.json").write_bytes(b"{}")
        _sch = modell.pruefe_beim_start(_ort, _m15)
        check(any("tokenizer_config.json" in x for x in _sch), f"Aenderung nicht erkannt: {_sch}")
        print("   (mit echtem Modell geprueft, samt Gewichten)")
    else:
        (_ort / "config.json").write_text("{}", encoding="utf-8")
        _sch = modell.pruefe_beim_start(_ort, _m15, teil="klein")
        check(any("config.json" in x for x in _sch), f"falsche config.json nicht erkannt: {_sch}")
    # Ein eigener Trainingslauf mit anderem Namen bleibt ungeprueft.
    _anders = Path(_t15) / "ch-eigener-lauf"
    _anders.mkdir()
    check(modell.pruefe_beim_start(_anders, _m15) == [], "fremder Modellname geprueft")
if len(failures) == _n15:
    print("   OK   ohne Vertrag Abbruch, geaenderte Datei erkannt, eigener Lauf frei")

print("16. Strategiebericht S4: das Modell kommt nur ueber https (Probeserver: 127.0.0.1)")
_n16 = len(failures)
_m16 = json.loads((WURZEL / "packs" / "ch" / "modell.json").read_text(encoding="utf-8"))
check(_m16["quelle"].startswith("https://"), f"Manifest-Quelle nicht https: {_m16['quelle'][:40]}")
with tempfile.TemporaryDirectory() as _o16:
    for _url in ("http://example.invalid/x", "file:///etc/hostname", "ftp://example.invalid/x",
                 "http://127.0.0.1.example.invalid/x", "http://localhost/x"):
        try:
            modell._hole_datei(_url, Path(_o16) / "x.bin", "0" * 64, 2048)
            check(False, f"{_url}: geholt statt abgewiesen")
        except modell.Abgelehnt as e:
            check(getattr(e, "schluessel", "") == "m_f_nur_https", f"{_url}: falscher Grund {e!r}")
    check(not any(Path(_o16).iterdir()), "trotz Abweisung etwas geschrieben")
if len(failures) == _n16:
    print("   OK   Manifest https; http, file und ftp abgewiesen, nichts geschrieben")

print("\n17. Ein ONNX-Modell startet nur mit stimmenden Pruefsummen (seit 2.10.0, S12)")
_n17 = len(failures)
with tempfile.TemporaryDirectory() as _o17:
    _o = Path(_o17)
    for _d in ("model.onnx", "model.onnx.data", "tokenizer.json", "pack.json"):
        (_o / _d).write_bytes(_d.encode() * 50)
    check(modell.pruefe_onnx_beim_start(_o) == ["pruefsummen.json fehlt"],
          f"ohne Pruefsummen nicht abgelehnt: {modell.pruefe_onnx_beim_start(_o)}")
    modell.schreibe_pruefsummen_onnx(_o, "ch-test")
    check(modell.pruefe_onnx_beim_start(_o) == [],
          f"frisch geschrieben, trotzdem Schaden: {modell.pruefe_onnx_beim_start(_o)}")
    # Gleich lang, anderer Inhalt: nur die Summe merkt es.
    _b = (_o / "model.onnx.data").read_bytes()
    (_o / "model.onnx.data").write_bytes(b"X" + _b[1:])
    check(any("model.onnx.data weicht" in x for x in modell.pruefe_onnx_beim_start(_o)),
          "ausgetauschte Gewichte nicht bemerkt")
    (_o / "model.onnx.data").write_bytes(_b)
    (_o / "tokenizer.json").unlink()
    check(any("tokenizer.json fehlt" in x for x in modell.pruefe_onnx_beim_start(_o)),
          "fehlende Datei nicht bemerkt")
# Der Dienst ruft die Pruefung im ONNX-Zweig, der Export schreibt sie.
_q17 = (WURZEL / "app" / "serve.py").read_text(encoding="utf-8")
check("pruefe_onnx_beim_start" in _q17, "app/serve.py startet ONNX ungeprueft")
_i17 = _q17.index('pruefe_onnx_beim_start(Path(onnx), _m, "klein")')
check(-1 < _i17 < _q17.index("OnnxScorer(onnx, max_length)"),
      "app/serve.py laedt ONNX, bevor die kleinen Dateien gegen das Manifest geprueft sind")
_q17 = (WURZEL / "tools" / "build_release.py").read_text(encoding="utf-8")
check("schreibe_pruefsummen_onnx(" in _q17, "build_release.py schreibt keine Pruefsummen")
if len(failures) == _n17:
    print("   OK   ohne Pruefsummen, mit fremden Gewichten, mit fehlender Datei abgelehnt")

print("\n18. Ohne torch wird das ONNX-Modell geholt, daneben und geprueft (seit 3.0.0, S12)")
# Flatpak und Arch tragen ab 3.0.0 kein torch mehr. Sie holen das ONNX-Modell
# aus dem `onnx`-Teil des Manifests, legen es unter `<name>-onnx` neben die
# Gewichte, schreiben die Pruefsummen aus dem Manifest und finden es danach.
_n18 = len(failures)
_inh18 = {d: (f"onnx {d} ".encode() * 30) for d in
          ("model.onnx", "model.onnx.data", "tokenizer.json", "pack.json")}
for _d, _b in _inh18.items():
    (QUELLE / ("o-" + _d)).write_bytes(_b)
_basis18 = {"name": "ch-probe", "quelle": "https://example.invalid/{datei}",
            "dateien": {}, "onnx": {
                "quelle": f"http://127.0.0.1:{PORT}/o-{{datei}}",
                "dateien": {d: {"bytes": len(b), "sha256": hashlib.sha256(b).hexdigest()}
                            for d, b in _inh18.items()}}}
_echt18 = modell.ohne_torch
_heim18 = TMP / "heim18"
_pfad18 = modell.pfade.modell
try:
    modell.pfade.modell = lambda n: _heim18 / n  # type: ignore[assignment]
    modell.ohne_torch = lambda: False  # type: ignore[assignment]
    check(modell.zum_holen(_basis18) is _basis18, "mit torch trotzdem ONNX gewaehlt")
    modell.ohne_torch = lambda: True  # type: ignore[assignment]
    _m18 = modell.zum_holen(_basis18)
    check(_m18.get("art") == "onnx" and _m18["name"] == "ch-probe-onnx",
          f"ohne torch nicht ONNX: {_m18.get('name')}")
    check(modell.gefunden(_m18) is None, "vor dem Holen schon gefunden")
    check(modell.groesse(_m18) == sum(len(b) for b in _inh18.values()), "Groesse falsch")
    _ort18 = modell.hole(_m18, modell.modell_ziel(_m18["name"]))
    check(_ort18 == _heim18 / "ch-probe-onnx", f"falscher Ort: {_ort18}")
    check(modell.gefunden(_m18) == ("onnx", _ort18), f"nach dem Holen nicht gefunden: {modell.gefunden(_m18)}")
    check(modell.pruefe_onnx_beim_start(_ort18) == [],
          f"Pruefsummen nach dem Holen falsch: {modell.pruefe_onnx_beim_start(_ort18)}")
    # G6 (12.12.2026): Gewichte UND Liste im Datenordner getauscht. Die
    # Liste allein sagt dann «stimmt»; das Manifest des Programms nicht.
    _lst18 = _ort18 / modell.PRUEFSUMMEN_ONNX
    _alt18 = _lst18.read_text(encoding="utf-8")
    _dat18 = (_ort18 / "model.onnx.data").read_bytes()
    (_ort18 / "model.onnx.data").write_bytes(b"fremd" * 40)
    modell.schreibe_pruefsummen_onnx(_ort18, "fremd")
    check(modell.pruefe_onnx_beim_start(_ort18) == [], "Probe falsch gebaut")
    _s18 = modell.pruefe_onnx_beim_start(_ort18, _basis18)
    check(any("Manifest des Programms" in x for x in _s18)
          and any("model.onnx.data weicht" in x for x in _s18),
          f"getauschte Gewichte samt Liste nicht bemerkt: {_s18}")
    check(modell.pruefe_onnx_beim_start(_ort18, _basis18, "klein") == [
              f"{modell.PRUEFSUMMEN_ONNX} weicht vom Manifest des Programms ab"],
          "klein prueft die grosse Datei oder uebersieht die Liste")
    (_ort18 / "model.onnx.data").write_bytes(_dat18)
    _lst18.write_text(_alt18, encoding="utf-8")
    (_ort18 / "tokenizer.json").write_bytes(b"x")
    check(any("tokenizer.json" in x for x in
              modell.pruefe_onnx_beim_start(_ort18, _basis18, "klein")),
          "klein uebersieht einen getauschten Tokenizer")
    check(modell.pruefe_onnx_beim_start(_ort18, _basis18, "gross") == [],
          "gross prueft mehr als die Gewichte")
    (_ort18 / "tokenizer.json").write_bytes(_inh18["tokenizer.json"])
    check(modell.pruefe_onnx_beim_start(_ort18, _basis18) == [], "nach dem Zuruecklegen Schaden")
    # Mit torch wird das nachgeholte ONNX nicht still genommen.
    modell.ohne_torch = lambda: False  # type: ignore[assignment]
    check(modell.suche_onnx("ch-probe") is None, "mit torch das nachgeholte ONNX genommen")
    # Ein halber ONNX-Teil wird abgewiesen, nicht halb geholt.
    _halb18 = json.loads(json.dumps(_basis18))
    del _halb18["onnx"]["dateien"]["tokenizer.json"]
    try:
        modell.onnx_manifest(_halb18)
        check(False, "halber ONNX-Teil angenommen")
    except Abgelehnt:
        pass
finally:
    modell.ohne_torch = _echt18  # type: ignore[assignment]
    modell.pfade.modell = _pfad18  # type: ignore[assignment]
# Das Fenster fragt `zum_holen` und `gefunden`, an beiden Stellen.
_q18 = (WURZEL / "app" / "fenster.py").read_text(encoding="utf-8")
check(_q18.count("zum_holen(") >= 2 and _q18.count("gefunden(") >= 2,
      "app/fenster.py sucht ohne den ONNX-Weg")
if len(failures) == _n18:
    print("   OK   ONNX gewaehlt nur ohne torch, geholt, neben die Gewichte, Summen geschrieben")

print("\n19. Die Wortschatz-Tabelle wird halb so gross und rechnet dasselbe (seit 3.5.0)")
# Zwei Drittel des Modells sind eine Nachschlagetabelle. Als fp16 abgelegt
# wird das Paket rund 390 MB kleiner. Nur verlustfrei: sonst rechnete das
# Ausgelieferte etwas anderes als das Gemessene.
_n19 = len(failures)
import numpy as _np19
import onnx as _onnx19
import onnxruntime as _ort19
from onnx import TensorProto as _T19
from onnx import helper as _h19
from onnx import numpy_helper as _nh19

from tools.build_release import tabelle_halbieren


def _graph19(ziel: Path, tabelle: _np19.ndarray) -> None:
    knoten = [_h19.make_node("Gather", ["tabelle", "ids"], ["h"]),
              _h19.make_node("MatMul", ["h", "kopf"], ["logits"])]
    g = _h19.make_graph(knoten, "probe", [_h19.make_tensor_value_info("ids", _T19.INT64, ["n"])],
                        [_h19.make_tensor_value_info("logits", _T19.FLOAT, ["n", 3])],
                        [_nh19.from_array(tabelle, "tabelle"),
                         _nh19.from_array(_np19.full((8, 3), 0.1, _np19.float32), "kopf")],
                        value_info=[_h19.make_tensor_value_info("h", _T19.FLOAT, ["n", 8])])
    _onnx19.save(_h19.make_model(g, opset_imports=[_h19.make_opsetid("", 18)], ir_version=10), str(ziel),
                 save_as_external_data=True, location=ziel.name + ".data", size_threshold=0)


def _rechne19(datei: Path) -> _np19.ndarray:
    return _ort19.InferenceSession(str(datei), providers=["CPUExecutionProvider"]).run(
        None, {"ids": _np19.arange(500)})[0]


with tempfile.TemporaryDirectory() as _t19:
    _d19 = Path(_t19) / "model.onnx"
    _roh19 = _np19.random.default_rng(19).normal(size=(500, 8)).astype(_np19.float32)
    _graph19(_d19, _roh19)
    _summe19 = _d19.with_name("model.onnx.data").read_bytes()
    try:
        tabelle_halbieren(_d19)
        check(False, "eine nicht gerundete Tabelle wurde mit Verlust halbiert")
    except SystemExit as _e19:
        check("tabelle_runden" in str(_e19), f"Abbruch ohne Weg: {_e19}")
    check(_d19.with_name("model.onnx.data").read_bytes() == _summe19, "Abbruch liess eine andere Datei zurueck")
    _graph19(_d19, _roh19.astype(_np19.float16).astype(_np19.float32))
    _vor19 = _rechne19(_d19)
    _gross19, _klein19 = tabelle_halbieren(_d19)
    check(_np19.array_equal(_vor19, _rechne19(_d19)), "nach dem Halbieren andere Ergebnisse")
    check(_gross19 - _klein19 > 500 * 8 * 2 * 0.9, f"nicht kleiner: {_gross19} -> {_klein19}")
    check(sorted(x.name for x in Path(_t19).iterdir()) == ["model.onnx", "model.onnx.data"],
          "Dateien heissen anders als im Manifest")
if len(failures) == _n19:
    print("   OK   gleich gerechnet, kleiner, und ohne Rundung davor abgelehnt")

print("\n20. Reisst die Verbindung ab, geht der Download an derselben Stelle weiter (seit 3.5.0)")
_n20 = len(failures)
_inhalt20 = bytes(range(256)) * 12_000                       # 3 MB, mehr als ein Stueck
_summe20 = hashlib.sha256(_inhalt20).hexdigest()
_lage20: dict = {}


class _Wackel20(http.server.BaseHTTPRequestHandler):
    """Antwortet nach `plan`: eine Zahl ist ein HTTP-Fehler, «ab» reisst nach der
    Haelfte ab, «ja» liefert ganz. `bereich`: ob `Range` beachtet wird."""
    def log_message(self, *a):
        pass

    def do_GET(self):
        ab = self.headers.get("Range")
        _lage20["bitten"].append(ab)
        tat = _lage20["plan"].pop(0) if len(_lage20["plan"]) > 1 else _lage20["plan"][0]
        if isinstance(tat, int):
            self.send_error(tat)
            return
        von = int(ab[6:-1]) if ab and _lage20["bereich"] else 0
        rest = _inhalt20[von:]
        self.send_response(206 if von else 200)
        self.send_header("Content-Length", str(len(rest)))
        self.end_headers()
        self.wfile.write(rest if tat == "ja" else rest[:len(rest) // 2])
        self.close_connection = True


_srv20 = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Wackel20)
threading.Thread(target=_srv20.serve_forever, daemon=True).start()
_url20 = f"http://127.0.0.1:{_srv20.server_address[1]}/x"
_pausen20 = modell.PAUSEN
modell.PAUSEN = (0.01, 0.01, 0.01)


def _hole20(plan, bereich=True, url=_url20, abbruch=None):
    """Gibt (Schluessel oder None, Bitten, Reste) zurueck."""
    _lage20.update(plan=list(plan), bereich=bereich, bitten=[])
    with tempfile.TemporaryDirectory() as o:
        try:
            modell._hole_datei(url, Path(o) / "x.bin", _summe20, len(_inhalt20), abbruch=abbruch)
            grund = None if (Path(o) / "x.bin").read_bytes() == _inhalt20 else "falscher Inhalt"
        except modell.Abgelehnt as e:
            grund = e.schluessel
        return grund, _lage20["bitten"], sorted(x.name for x in Path(o).iterdir())


try:
    _g, _b, _r = _hole20([503, 429, "ja"])
    check(_g is None and len(_b) == 3, f"503 und 429: {_g}, {_b}")
    _g, _b, _r = _hole20(["ab", "ja"])
    check(_g is None and len(_b) == 2 and _b[1] == f"bytes={len(_inhalt20) // 2}-",
          f"Abriss: {_g}, {_b}")
    _g, _b, _r = _hole20(["ab", "ja"], bereich=False)
    check(_g is None and len(_b) == 2, f"Abriss ohne Range: {_g}, {_b}")
    _g, _b, _r = _hole20(["ab"], bereich=False)
    check(_g == "m_f_keine_verbindung" and len(_b) == 4 and not _r, f"immer Abriss: {_g}, {_b}, {_r}")
    _g, _b, _r = _hole20([404, "ja"])
    check(_g == "m_f_nicht_gefunden" and len(_b) == 1 and not _r, f"404 nochmals versucht: {_g}, {_b}")
    # Ganz ohne Verbindung und beim Abbrechen in der Pause: sofort, nicht nach 30 Sekunden.
    modell.PAUSEN = (30.0,)
    _t20 = time.monotonic()
    _g, _b, _r = _hole20(["ja"], url="http://127.0.0.1:9/x")
    check(_g == "m_f_keine_verbindung", f"ohne Verbindung: {_g}")
    _g, _b, _r = _hole20([503], abbruch=lambda: True)
    check(_g == "m_f_abgebrochen" and not _r, f"Abbruch in der Pause: {_g}, {_r}")
    check(time.monotonic() - _t20 < 10, "wartet, obwohl es nichts zu warten gibt")
finally:
    modell.PAUSEN = _pausen20
    _srv20.shutdown()
if len(failures) == _n20:
    print("   OK   503, 429 und Abriss werden wiederholt, 404 und Abbruch nicht, kein Rest")

print()
if failures:
    print(f"{len(failures)} Pruefung(en) fehlgeschlagen.")
    raise SystemExit(1)
print("Das Nachladen ist in Ordnung.")
