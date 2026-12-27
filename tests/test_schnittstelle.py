"""Die Schnittstelle fuer andere Programme: `/v1` und die MCP-Bruecke
(seit 2.10.0, S11).

    mpy tests/test_schnittstelle.py

Ohne Modell und mit eigenem Konfigurationsordner: die Einstellungen und
Regeln des Anwenders bleiben unberuehrt.
"""
from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))

ORDNER = tempfile.TemporaryDirectory()
# Vor jedem Import aus `core`: der Ort wird beim Aufruf aufgeloest, aber eine
# vergessene Stelle soll hier ins Leere greifen, nicht in die echte Datei.
os.environ["XDG_CONFIG_HOME"] = ORDNER.name
os.environ.pop("MASCHERA_BENUTZER_KOPF", None)
os.environ.pop("MASCHERA_VORGABEN", None)

failures: list[str] = []


def check(ok: object, msg: str) -> None:
    if not ok:
        failures.append(msg)
        print(f"   FEHL {msg}")


try:
    import flask  # noqa: F401
except ImportError:
    print("UEBERSPRUNGEN: Flask nicht installiert.")
    raise SystemExit(0)

from app.oberflaeche import baue_mit_oberflaeche
from app.serve import Zustand, baue
from app.v1_openapi import beschreibung
from core import einstellungen

REGELN = Path(ORDNER.name) / "regeln.yaml"
# Werte, die die Muster ohne Modell finden. Keiner darf je beim Modell landen.
GEHEIM = ("079 123 45 67", "756.1234.5678.97", "anna.muster@beispiel.ch",
          "CH93 0076 2011 6238 5295 7")
TEXT = (f"Tel. {GEHEIM[0]}, AHV {GEHEIM[1]}, Mail {GEHEIM[2]}, "
        f"IBAN {GEHEIM[3]}.")

z = Zustand("ch", regeln_pfad=str(REGELN))
c = baue(z).test_client()
TAGS = sorted(t.tag for t in z.pack.get_tags())
API = beschreibung("x", TAGS)


def schema(pfad: str, methode: str = "post") -> dict:
    return API["paths"][pfad][methode]["responses"]["200"]["content"][
        "application/json"]["schema"]


# ---------------------------------------------------------------------------
print("1. /v1 antwortet in der Form, die /v1/openapi.json beschreibt")
_n = len(failures)
r = c.post("/v1/mask", json={"text": TEXT})
j = r.get_json() or {}
check(r.status_code == 200, f"/v1/mask: {r.status_code} {j}")
check(set(j) == set(schema("/v1/mask")["required"]),
      f"/v1/mask Felder {sorted(j)} != OpenAPI")
check(set(j.get("stats", {})) == set(schema("/v1/mask")["properties"]["stats"]["properties"]),
      f"/v1/mask stats {sorted(j.get('stats', {}))}")
_stelle = API["components"]["schemas"]["Entity"]["required"]
check(j.get("entities") and all(set(e) == set(_stelle) for e in j["entities"]),
      "Fundstellen haben nicht die Felder von Entity")
check(all(g not in j.get("masked", "") for g in GEHEIM),
      f"ein Wert blieb im maskierten Text: {j.get('masked')!r}")
check(all(e["text"] == j["original"][e["start"]:e["end"]] for e in j.get("entities", [])),
      "`text` einer Fundstelle passt nicht zu start/end")
a = c.post("/v1/analyze", json={"text": TEXT}).get_json() or {}
check(set(a) == set(schema("/v1/analyze")["required"]), f"/v1/analyze Felder {sorted(a)}")
check("mapping" not in a and "masked" not in a, "/v1/analyze gibt Woerterbuch oder Text mit")
u = c.post("/v1/unmask", json={"text": j.get("masked", "") + " [NAME_99]",
                               "mapping": j.get("mapping", {})}).get_json() or {}
check(set(u) == set(schema("/v1/unmask")["required"]), f"/v1/unmask Felder {sorted(u)}")
check(u.get("text") == j.get("original", "") + " [NAME_99]", "Rueckwandlung stimmt nicht")
check(u.get("not_found") == ["[NAME_99]"], f"nicht_gefunden: {u.get('not_found')}")
s = c.get("/v1/status").get_json() or {}
check(set(s) == set(schema("/v1/status", "get")["required"]), f"/v1/status Felder {sorted(s)}")
check(s.get("entity_types") == TAGS, "/v1/status nennt nicht alle Typen")
o = c.get("/v1/openapi.json").get_json() or {}
check(o.get("openapi", "").startswith("3.") and set(o.get("paths", {})) == set(API["paths"]),
      "/v1/openapi.json fehlt oder unvollstaendig")
d = c.post("/v1/mask", data={"file": (io.BytesIO(TEXT.encode()), "x.txt"),
                             "keep": '["PHONE"]'},
           content_type="multipart/form-data").get_json() or {}
check(GEHEIM[0] in d.get("masked", "") and GEHEIM[1] not in d.get("masked", ""),
      f"Datei mit keep=PHONE: {d}")
check(c.post("/v1/mask", json={"text": TEXT}).headers.get("Cache-Control") == "no-store",
      "/v1 ohne Cache-Control: no-store")
if len(failures) == _n:
    print("   OK   mask, analyze, unmask, status, openapi; Datei und keep")

# ---------------------------------------------------------------------------
print("2. Fehler unter /v1 in einer Form, auch die der Wachen")
_n = len(failures)
for name, antwort, code, status in (
        ("ohne text", c.post("/v1/mask", json={}), "feld_text", 400),
        ("leer", c.post("/v1/mask", json={"text": "  "}), "text_leer", 400),
        ("bspd ohne Bestaetigung", c.post("/v1/mask", json={"text": TEXT, "keep": ["RELIGION"]}),
         "vorliebe_bspd", 400),
        ("unbekannter Typ", c.post("/v1/mask", json={"text": TEXT, "keep": ["ERFUNDEN"]}),
         "ohne_tags_unbekannt", 400),
        ("ohne mapping", c.post("/v1/unmask", json={"text": "x"}), "feld_woerterbuch", 400),
        ("fremde Seite", c.post("/v1/mask", json={"text": TEXT},
                                headers={"Sec-Fetch-Site": "cross-site"}), "fremde_seite", 403)):
    f = (antwort.get_json() or {}).get("error") or {}
    check(antwort.status_code == status and f.get("code") == code
          and isinstance(f.get("message"), str) and isinstance(f.get("details"), dict),
          f"{name}: {antwort.status_code} {antwort.get_json()}")
    check("fehler" not in (antwort.get_json() or {}), f"{name}: Form der Oberflaeche statt /v1")
if len(failures) == _n:
    print("   OK   sechs Fehler, alle als {error: {code, message, details}}")

# ---------------------------------------------------------------------------
print("3. Im Fenster ist /v1 zu, bis der Anwender den Schalter einschaltet")
_n = len(failures)
S = "probe-sitzung"
w = baue_mit_oberflaeche(Zustand("ch", regeln_pfad=str(REGELN)), sitzung=S).test_client()
SK = {"X-Maschera-Sitzung": S}


def v1(schluessel: str | None = None, **kopf: str):
    if schluessel is not None:
        kopf["Authorization"] = f"Bearer {schluessel}"
    return w.post("/v1/mask", json={"text": TEXT}, headers=kopf)


def code(r) -> str | None:
    return ((r.get_json() or {}).get("error") or {}).get("code")


check(code(v1()) == "schnittstelle_aus" and v1().status_code == 403,
      f"Vorgabe ist nicht aus: {v1().status_code}")
check(code(v1(**SK)) == "schnittstelle_aus", "der Sitzungsschluessel oeffnet /v1")
check(w.get("/api/zustand", headers=SK).get_json().get("schnittstelle_schalter") is True,
      "Zustand meldet im Fenster keinen Schalter")
check(c.get("/api/zustand").get_json().get("schnittstelle_schalter") is False,
      "Zustand meldet ohne Fenster einen Schalter")
check(w.post("/api/schnittstelle").status_code == 403,
      "Einschalten ohne Sitzungsschluessel ging durch")
k1 = (w.post("/api/schnittstelle", headers=SK).get_json() or {}).get("schluessel", "")
check(k1.startswith("msk_") and len(k1) > 40, f"Schluessel sieht falsch aus: {k1[:8]}")
check(v1(k1).status_code == 200, f"mit Schluessel abgewiesen: {v1(k1).status_code}")
check(v1(k1).get_json().get("masked"), "mit Schluessel keine Maskierung")
check(code(v1("msk_falsch")) == "schnittstelle_schluessel" and v1("msk_falsch").status_code == 401,
      "falscher Schluessel nicht mit 401 abgewiesen")
check(code(v1()) == "schnittstelle_schluessel", "ohne Schluessel bei eingeschaltetem Schalter")
datei = einstellungen.pfad().read_text(encoding="utf-8")
check(k1 not in datei and einstellungen.lade()["schnittstelle_hash"],
      "der Schluessel steht im Klartext in der Datei, oder kein Fingerabdruck")
e = w.get("/api/einstellungen", headers=SK).get_json() or {}
check(e.get("schnittstelle_an") is True and "schnittstelle_hash" not in e,
      f"/api/einstellungen: an={e.get('schnittstelle_an')} hash={'schnittstelle_hash' in e}")
# Die Oberflaeche speichert ihre Einstellungen: der Schalter bleibt, wie er ist.
w.put("/api/einstellungen", json={**e, "schnittstelle_an": False}, headers=SK)
check(v1(k1).status_code == 200, "ein PUT der Einstellungen schaltete die Schnittstelle aus")
k2 = (w.post("/api/schnittstelle", headers=SK).get_json() or {}).get("schluessel", "")
check(k2 != k1 and v1(k2).status_code == 200 and v1(k1).status_code == 401,
      "ein neuer Schluessel ersetzt den alten nicht")
check(w.delete("/api/schnittstelle", headers=SK).status_code == 200, "Ausschalten scheitert")
check(code(v1(k2)) == "schnittstelle_aus", "nach dem Ausschalten gilt der Schluessel noch")
check(c.post("/api/schnittstelle").status_code == 409, "ohne Fenster laesst sich der Schalter setzen")
check(c.post("/v1/mask", json={"text": TEXT}).status_code == 200,
      "ohne Fenster ist /v1 nicht wie /api offen")
if len(failures) == _n:
    print("   OK   aus als Vorgabe, Schluessel nur als Fingerabdruck, ersetzt und widerrufen")

# ---------------------------------------------------------------------------
print("4. MCP: zum Modell geht nur maskierter Text, nie ein Wert")
_n = len(failures)
from werkzeug.serving import make_server

srv = make_server("127.0.0.1", 0, baue(Zustand("ch", regeln_pfad=str(REGELN))),
                  threaded=True)
threading.Thread(target=srv.serve_forever, daemon=True).start()
arbeit = Path(ORDNER.name) / "arbeit"
arbeit.mkdir()
(arbeit / "brief.txt").write_text(TEXT, encoding="utf-8")
p = subprocess.Popen(
    [sys.executable, str(WURZEL / "app" / "mcp_bruecke.py")],
    stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True,
    env={**os.environ, "MASCHERA_URL": f"http://127.0.0.1:{srv.server_port}"})
ausgaben: list[str] = []


def rpc(kennung: int | None, methode: str, params: dict | None = None) -> dict:
    n: dict = {"jsonrpc": "2.0", "method": methode}
    if kennung is not None:
        n["id"] = kennung
    if params is not None:
        n["params"] = params
    assert p.stdin and p.stdout
    p.stdin.write(json.dumps(n) + "\n")
    p.stdin.flush()
    if kennung is None:
        return {}
    zeile = p.stdout.readline()
    ausgaben.append(zeile)
    return json.loads(zeile)


def werkzeug(kennung: int, name: str, **args: object) -> tuple[str, bool]:
    r = rpc(kennung, "tools/call", {"name": name, "arguments": args})["result"]
    return r["content"][0]["text"], r["isError"]


try:
    i = rpc(1, "initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                              "clientInfo": {"name": "probe", "version": "1"}})
    check(i["result"]["protocolVersion"] == "2025-06-18"
          and "tools" in i["result"]["capabilities"], f"initialize: {i}")
    rpc(None, "notifications/initialized")
    namen = [t["name"] for t in rpc(2, "tools/list")["result"]["tools"]]
    check(namen == ["mask_file", "mask_text", "unmask_to_file"], f"Werkzeuge: {namen}")
    t, fehler = werkzeug(3, "mask_file", path=str(arbeit / "brief.txt"))
    check(not fehler and "[PHONE_1]" in t and "mask_id:" in t, f"mask_file: {t}")
    kennung = t.split("mask_id: ")[1].split()[0]
    t, _ = werkzeug(4, "mask_text", text=TEXT)
    check("[AHVN13_1]" in t, f"mask_text: {t}")
    t, fehler = werkzeug(5, "unmask_to_file", mask_id=kennung,
                         text="An [EMAIL_1], Tel. [PHONE_1], [Phone_1]",
                         path=str(arbeit / "antwort.txt"))
    check(not fehler and "Written:" in t and "Replaced: 2" in t and "[Phone_1]" in t,
          f"unmask_to_file: {t}")
    check((arbeit / "antwort.txt").read_text(encoding="utf-8")
          == f"An {GEHEIM[2]}, Tel. {GEHEIM[0]}, [Phone_1]", "Datei falsch zurueckgewandelt")
    if os.name != "nt":
        modus = (arbeit / "antwort.txt").stat().st_mode & 0o777
        check(modus == 0o600, f"Klartextdatei fuer andere lesbar: {oct(modus)}")
    t, fehler = werkzeug(6, "unmask_to_file", text="x", path=str(arbeit / "antwort.txt"))
    check(fehler and (arbeit / "antwort.txt").read_text(encoding="utf-8").startswith("An "),
          "eine bestehende Datei wurde ueberschrieben")
    _, fehler = werkzeug(7, "mask_file", path="brief.txt")
    check(fehler, "ein relativer Pfad wurde angenommen")
    _, fehler = werkzeug(8, "unmask_to_file", text="x", mask_id="erfunden",
                         path=str(arbeit / "neu.txt"))
    check(fehler and not (arbeit / "neu.txt").exists(), "unbekannte mask_id schrieb eine Datei")
    # Gegenpruefung Gemini 20.12.2026 (G16): keine Startdatei, nichts Verstecktes.
    (arbeit / ".config" / "autostart").mkdir(parents=True)
    (arbeit / "Startup").mkdir()
    for _nr, _ziel in enumerate((arbeit / "x.desktop", arbeit / ".profile.txt",
                                 arbeit / ".config" / "autostart" / "a.txt",
                                 arbeit / "Startup" / "a.txt", arbeit / "a.bat"), 20):
        _, fehler = werkzeug(_nr, "unmask_to_file", mask_id=kennung, text="x", path=str(_ziel))
        check(fehler and not _ziel.exists(), f"unmask_to_file schrieb {_ziel.name}")
    _, fehler = werkzeug(30, "unmask_to_file", mask_id=kennung, text="x",
                         path=str(arbeit / "antwort.md"))
    check(not fehler and (arbeit / "antwort.md").exists(), "eine .md wurde abgewiesen")
    # Und lesen ebenso nicht aus versteckten Orten, auch nicht ueber einen Verweis (G15).
    (arbeit / ".config" / "geheim.txt").write_text(TEXT, encoding="utf-8")
    _quellen = [arbeit / ".config" / "geheim.txt"]
    if os.name != "nt":
        (arbeit / "offen.txt").symlink_to(_quellen[0])
        _quellen.append(arbeit / "offen.txt")
    for _nr, _quelle in enumerate(_quellen, 40):
        t, fehler = werkzeug(_nr, "mask_file", path=str(_quelle))
        check(fehler and "PHONE" not in t, f"mask_file las {_quelle.name} aus einem versteckten Ordner")
    from app import mcp_bruecke as _mb
    os.environ["MASCHERA_MCP_ORDNER"] = os.pathsep.join([str(arbeit / "frei"), str(arbeit / "auch")])
    for _wo, _gut in (("frei/a.txt", True), ("auch/b.txt", True), ("brief.txt", False), ("frei/../c.txt", False)):
        for _pruefe in (_mb._quelle_erlaubt, _mb._ziel_erlaubt):
            try:
                _pruefe(arbeit / _wo)
                _ging = True
            except _mb.Fehler:
                _ging = False
            check(_ging == _gut, f"MASCHERA_MCP_ORDNER: {_wo} {_pruefe.__name__} {_ging}")
    # Gesetzt, aber ohne Ordner: keiner frei, nicht jeder (Gemini N8).
    for _leer in ("   ", os.pathsep, f" {os.pathsep} "):
        os.environ["MASCHERA_MCP_ORDNER"] = _leer
        for _pruefe in (_mb._quelle_erlaubt, _mb._ziel_erlaubt):
            try:
                _pruefe(arbeit / "frei/a.txt")
                check(False, f"MASCHERA_MCP_ORDNER={_leer!r} gibt jeden Ordner frei")
            except _mb.Fehler:
                pass
    _start = {"jsonrpc": "2.0", "id": 1, "method": "initialize"}
    os.environ["MASCHERA_MCP_ORDNER"] = str(arbeit / "frei")
    _mit = _mb.Bruecke("http://127.0.0.1:1", None).behandle(_start)["result"]["instructions"]
    del os.environ["MASCHERA_MCP_ORDNER"]
    _ohne = _mb.Bruecke("http://127.0.0.1:1", None).behandle(_start)["result"]["instructions"]
    check(_mb.OHNE_ORDNER in _ohne and _mb.OHNE_ORDNER not in _mit, "ohne freigegebene Ordner kein Hinweis")
    from app import dienst_hilfen as _dh
    check(_mb.DATEI_HOECHSTENS == _dh.MAX_UPLOAD, "die Bruecke kennt eine andere Uploadgrenze")
    _alt_h, _mb.DATEI_HOECHSTENS = _mb.DATEI_HOECHSTENS, 10
    (arbeit / "gross.txt").write_text("x" * 11)
    try:
        _mb.Bruecke("http://127.0.0.1:9", None)._datei("/v1/mask", arbeit / "gross.txt", {})
        check(False, "eine zu grosse Datei wird gelesen")
    except _mb.Fehler as _e:
        check("groesser" in str(_e), f"zu grosse Datei: {_e}")
    _mb.DATEI_HOECHSTENS = _alt_h
    check(rpc(9, "erfunden").get("error", {}).get("code") == -32601, "unbekannte Methode")
    alles = "".join(ausgaben)
    for g in GEHEIM:
        check(g not in alles and g.replace(" ", "") not in alles,
              f"ein Wert ging an das Modell: {g[:6]}…")
    # Als Feld, nicht als Wort: die Werkzeugbeschreibung erklaert das Woerterbuch.
    check('"mapping"' not in alles and '"original"' not in alles
          and "[PHONE_1]\": " not in alles,
          "Woerterbuch oder Original in einer Ausgabe der Bruecke")
finally:
    if p.stdin:
        p.stdin.close()
    p.wait(timeout=10)
    srv.shutdown()
if len(failures) == _n:
    print("   OK   drei Werkzeuge; Woerterbuch bleibt in der Bruecke, Klartext nur in neuer Datei")

# ---------------------------------------------------------------------------
print("5. MCP spricht UTF-8, auch wenn die Pipe einen anderen Zeichensatz meint (Windows)")
# Unter Windows lesen und schreiben Pipes im Zeichensatz des Systems (cp1252),
# MCP spricht UTF-8. Ohne Umstellung kam «Grüsse» als «GrÃ¼sse» bei MASCHERA
# an, und die Erkennung sah einen anderen Text; «Ł» (Łukasz) brach die
# Bruecke ganz ab, weil cp1252 das Byte 0x81 nicht kennt. PYTHONIOENCODING stellt das
# hier unter Linux nach.
_n = len(failures)
srv5 = make_server("127.0.0.1", 0, baue(Zustand("ch", regeln_pfad=str(REGELN))),
                   threaded=True)
threading.Thread(target=srv5.serve_forever, daemon=True).start()
p5 = subprocess.Popen(
    [sys.executable, str(WURZEL / "app" / "mcp_bruecke.py")],
    stdin=subprocess.PIPE, stdout=subprocess.PIPE,
    env={**os.environ, "MASCHERA_URL": f"http://127.0.0.1:{srv5.server_port}",
         "PYTHONIOENCODING": "cp1252"})
try:
    _anfrage5 = {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                 "params": {"name": "mask_text",
                            "arguments": {"text": "Grüsse von Łukasz aus Zürich, Tel. 079 123 45 67"}}}
    assert p5.stdin and p5.stdout
    p5.stdin.write((json.dumps(_anfrage5, ensure_ascii=False) + "\n").encode("utf-8"))
    p5.stdin.flush()
    _roh5 = p5.stdout.readline()
    try:
        _t5 = json.loads(_roh5.decode("utf-8"))["result"]["content"][0]["text"]
    except (ValueError, KeyError, IndexError) as _e5:
        _t5 = f"unlesbar ({type(_e5).__name__}): {_roh5[:80]!r}"
    check("Grüsse" in _t5 and "Ã" not in _t5, f"Umlaute verstuemmelt: {_t5[:80]!r}")
finally:
    if p5.stdin:
        p5.stdin.close()
    p5.wait(timeout=10)
    srv5.shutdown()
if len(failures) == _n:
    print("   OK   Umlaute kommen unversehrt an und zurueck")

print()
if failures:
    print(f"{len(failures)} Pruefung(en) fehlgeschlagen.")
    raise SystemExit(1)
print("OK: /v1 und MCP wie in specs/07_api.md.")
