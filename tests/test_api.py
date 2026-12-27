#!/usr/bin/env python3
"""Die Endpunkte aus `specs/07_api.md`.

    python3 tests/test_api.py

Laeuft OHNE Modell — Stufe 1 und 2 genuegen, um die FORM der Antwort zu
pruefen. Was das Modell erkennt, misst `eval_documents.py` und nicht dieser
Test; hier geht es um den Vertrag zwischen Kern und Oberflaeche.

⚠️ Was hier besonders geprueft wird, weil es in der Oberflaeche NICHT
auffaellt:

  - `nicht_gefunden` bei der Rueckwandlung. Ein Sprachmodell schreibt
    Platzhalter um; wenn der Server das verschweigt, steht am Ende ein
    `[FULLNAME_1]` im Brief und niemand hat es bemerkt.
  - `PUT /api/regeln` mit kaputtem YAML. Eine abgelehnte Regeldatei darf die
    bestehende nicht ueberschreiben — sonst laeuft der naechste Lauf ohne
    Regeln, und das Messergebnis aendert sich still.
  - `bspd` ohne `auch_bspd`. Besonders schuetzenswerte Personendaten duerfen
    nicht ueber einen Schalter im Klartext landen, den man einmal umlegt.
"""
import io
import sys
import tempfile
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))
# Fuer die Pruefungen, die Werkzeuge mit der App vergleichen (Punkt 14).
# Die App selbst legt `tools/` seit 2.7.0 nicht mehr auf den Suchpfad.
sys.path.insert(0, str(WURZEL / "tools"))

failures: list[str] = []


def check(ok, msg):
    if not ok:
        failures.append(msg)
        print(f"   FEHL {msg}")


try:
    import flask  # noqa: F401
except ImportError:
    # Die Marke, an der `tools/run_tests.py` es erkennt.
    print("UEBERSPRUNGEN: Flask nicht installiert.")
    raise SystemExit(0)

from app.serve import Zustand, baue

# Eigene Regeldatei, damit der Test die des Anwenders nicht anfasst.
ORDNER = tempfile.TemporaryDirectory()
REGELN = Path(ORDNER.name) / "regeln.yaml"

z = Zustand("ch", regeln_pfad=str(REGELN))
app = baue(z)
c = app.test_client()

TEXT = (
    "Sehr geehrte Damen und Herren\n\n"
    "Betreffend Dossier 2024-77310 melde ich einen Wohnungswechsel.\n"
    "Meine AHV-Nummer lautet 756.1234.5678.97.\n"
    "Erreichbar bin ich unter andrea.bruelhart@example.ch, 031 322 11 22.\n"
    "Neue Adresse: Sonnenbergstrasse 14, 3011 Bern.\n"
    "Freundliche Gruesse, A. Brülhart\n"
)

print("1. Zustand")
r = c.get("/api/zustand")
check(r.status_code == 200, f"zustand {r.status_code}")
d = r.get_json()
check(d["dienst"] == "maschera", "Dienstname fehlt")
check(d["tags"] == 47, f"47 Tags erwartet, {d['tags']}")
check(len(d["label_hash"]) == 64, "Labelvertrag-Fingerabdruck fehlt")
check(d["ohne_modell"] is True, "ohne_modell nicht gemeldet")
check(d["hinweise"], "ohne Modell ohne Hinweis — das ist eine Leckquelle")
# ⚠️ Die Obergrenze kommt aus dem Endpunkt, nicht aus dem Hilfetext.
# Gegen `MAX_UPLOAD` gerechnet und nicht gegen eine abgeschriebene Zahl —
# sonst waere die Wache selbst der zweite Verwalter, den sie verhindern
# soll. Dieselbe Lehre wie bei der ORG-Schwelle sechs Zeilen tiefer.
from app.serve import MAX_UPLOAD as _max
check(d["max_mb"] == _max // (1024 * 1024),
      f"max_mb {d.get('max_mb')} passt nicht zu MAX_UPLOAD")
check(d["max_mb"] > 0, "die Hilfe bekaeme eine Null als Obergrenze")

print("2. Tags")
r = c.get("/api/tags")
d = r.get_json()
check(len(d["tags"]) == 47, f"47 Tags erwartet, {len(d['tags'])}")
eintraege = {t["tag"]: t for t in d["tags"]}
check(all(t["bezeichnung"] for t in d["tags"]),
      "Tag ohne Bezeichnung — leerer Menueeintrag in der Oberflaeche")
# ⚠️ Gegen den Pack pruefen, nicht gegen eine abgeschriebene Zahl: die
# Zeile prueft, dass die Oberflaeche dieselbe Schwelle sieht wie die
# Kette. Eine abgeschriebene Zahl wird rot, sobald sich die Schwelle durch
# eine Messung aendert, obwohl der Endpunkt richtig antwortet.
from packs import load_pack as _load_pack
_schwellen = _load_pack().get_thresholds()
_ab = {tag: (e["schwelle"], _schwellen[tag]) for tag, e in eintraege.items()
       if tag in _schwellen and e["schwelle"] != _schwellen[tag]}
check(not _ab, f"Endpunkt und Pack uneins ueber die Schwelle: {_ab}")
check(eintraege["CANTON"]["aktion"] == "tag_only", "CANTON nicht tag_only")
check(eintraege["AHVN13"]["pruefsumme"] is True, "AHVN13 ohne Pruefsumme")
check(eintraege["NATIONALITY"]["bspd"] is True, "NATIONALITY nicht bspd")
check(d["sprache"] == "de", "Sprache fehlt in der Antwort")
# Seit 2.8.0: «Haeufig» und eigene Farben vom Pack (Ge4).
_ob = _load_pack().get_oberflaeche()
check(d.get("haeufig") == _ob["haeufig"] and len(d["haeufig"]) >= 5,
      f"`haeufig` nicht wie der Pack: {d.get('haeufig')}")
check(eintraege["AHVN13"].get("farbe") == _ob["farben"]["AHVN13"]
      and eintraege["NATIONALITY"].get("farbe") is None,
      "`farbe` je Tag nicht wie der Pack")

# Vier Sprachen, jede vollstaendig. Eine Oberflaeche mit leeren
# Menueeintraegen ist der Grund, warum das hier geprueft wird.
for sprache, probe, erwartet in [("fr", "PLACE_OF_ORIGIN", "Lieu d'origine"),
                                 ("it", "PLACE_OF_ORIGIN", "Luogo di attinenza"),
                                 ("en", "PLACE_OF_ORIGIN", "Place of origin")]:
    ds = c.get(f"/api/tags?sprache={sprache}").get_json()
    check(len(ds["tags"]) == 47, f"{sprache}: 47 Tags erwartet")
    check(all(t["bezeichnung"] for t in ds["tags"]),
          f"{sprache}: Tag ohne Bezeichnung")
    treffer = {t["tag"]: t["bezeichnung"] for t in ds["tags"]}
    check(treffer[probe] == erwartet,
          f"{sprache}: {probe} ist {treffer[probe]!r}, erwartet {erwartet!r}")
check(c.get("/api/tags?sprache=rm").status_code == 400,
      "unbekannte Sprache nicht abgewiesen — sie faellt sonst still auf Deutsch")

print("3. Maskieren")
r = c.post("/api/anonymisieren", json={"text": TEXT})
check(r.status_code == 200, f"anonymisieren {r.status_code}")
d = r.get_json()
check(d["original"] == TEXT, "Original nicht unveraendert zurueck")
check("756.1234.5678.97" not in d["maskiert"], "AHV-Nummer nicht maskiert")
check("[AHVN13_1]" in d["maskiert"], "Platzhalter [AHVN13_1] fehlt")
check(d["kennzahlen"]["zeichen"] == len(TEXT), "Zeichenzahl falsch")
check(d["kennzahlen"]["fundstellen"] == len(d["spans"]), "Fundstellen != spans")
check(d["hinweise"], "Hinweis ohne Modell fehlt")

felder = {"tag", "start", "end", "platzhalter", "quelle", "vertrauen",
          "bspd", "budget", "zeile"}
check(all(felder <= set(s) for s in d["spans"]),
      "einer Fundstelle fehlen Felder aus API_OBERFLAECHE.md")
ahv = [s for s in d["spans"] if s["tag"] == "AHVN13"]
check(len(ahv) == 1, f"eine AHVN13 erwartet, {len(ahv)}")
if ahv:
    check(ahv[0]["quelle"] in ("regex", "checksum"),
          f"AHVN13 aus {ahv[0]['quelle']}")
    check(TEXT[ahv[0]["start"]:ahv[0]["end"]] == "756.1234.5678.97",
          "Positionen zeigen nicht ins ORIGINAL")
    check(ahv[0]["vertrauen"] is None, "Vertrauen bei Muster nicht null")

print("3b. Vertrauen wird richtig zugeordnet")
# Ein erfundener Laeufer, damit der Test ohne Modell prueft, was nur MIT
# Modell auffiel: eine ausgedehnte Spanne verliert ihren Schluessel, und ein
# Regextreffer erbt zufaellig eine Modellzahl.
from core.laeufer import Scored


class Probelaeufer:
    """Meldet eine halbe Spanne mitten im Wort und eine, die auf einem
    Regextreffer sitzt."""

    def __init__(self, treffer):
        self.treffer = treffer

    def score(self, text):
        return list(self.treffer)


TEXT2 = "Die Mitarbeiterin Bruelhart schrieb an a@b.ch."
i = TEXT2.index("Bruelhart")
j = TEXT2.index("a@b.ch")
from app.serve import Mitschreiber

z2 = Zustand("ch", regeln_pfad=str(Path(ORDNER.name) / "leer.yaml"))
z2.scorer = Mitschreiber(Probelaeufer([
    Scored("FULLNAME", i, i + 4, 0.42),      # halbes Wort -> wird ausgedehnt
    Scored("EMAIL", j, j + 6, 0.99),         # deckungsgleich mit der Regex
]))
z2.modellname = "probe"
c2 = baue(z2).test_client()
d8 = c2.post("/api/anonymisieren", json={"text": TEXT2}).get_json()
nach = {s["tag"]: s for s in d8["spans"]}
check(nach["FULLNAME"]["vertrauen"] == 0.42,
      f"ausgedehnte Modellspanne ohne Vertrauen: {nach['FULLNAME']}")
check(nach["EMAIL"]["quelle"] != "model" and nach["EMAIL"]["vertrauen"] is None,
      f"Regextreffer traegt eine Modellzahl: {nach['EMAIL']}")

print("4. Rueckwandeln")
wb = d["woerterbuch"]
check(wb, "Woerterbuch leer")
antwort = "Die Person mit [AHVN13_1] schreibt von [EMAIL_1] aus."
r = c.post("/api/zurueckwandeln", json={"text": antwort, "woerterbuch": wb})
d2 = r.get_json()
check("756.1234.5678.97" in d2["text"], "AHV-Nummer nicht zurueckgeschrieben")
check("example.ch" in d2["text"], "Mailadresse nicht zurueckgeschrieben")
check(d2["ersetzt"] >= 1, "nichts ersetzt")
check(d2["nicht_gefunden"] == [], f"unerwartet offen: {d2['nicht_gefunden']}")

# Der eigentliche Fall: das Sprachmodell hat den Platzhalter umgeschrieben.
r = c.post("/api/zurueckwandeln",
           json={"text": "Herr [FULLNAME_9] und [ahvn13_1].", "woerterbuch": wb})
d2 = r.get_json()
check("[FULLNAME_9]" in d2["nicht_gefunden"],
      "erfundener Platzhalter nicht gemeldet")
check("[FULLNAME_9]" in d2["text"], "erfundener Platzhalter still entfernt")
check(any(h["schluessel"] == "schreibweise" for h in d2["hinweise"]),
      "abweichende Schreibweise nicht gemeldet")

print("5. Ohne Woerterbuch — endgueltig")
r = c.post("/api/anonymisieren", json={"text": TEXT, "woerterbuch": False})
d3 = r.get_json()
check(d3["woerterbuch"] == {}, "Woerterbuch trotz woerterbuch=false gefuellt")
check("[AHVN13_1]" in d3["maskiert"], "Nummerierung fehlt trotzdem")
# ⚠️ «Rückwandlung» mit Umlaut. Die Hinweise sind SICHTBARER Text und
# tragen echte Umlaute; die Ersatzschreibung ist die Regel fuer
# Kommentare, nicht fuer die Oberflaeche.
check(any(h["schluessel"] == "ohne_woerterbuch" for h in d3["hinweise"]),
      "fehlende Umkehrbarkeit nicht gemeldet")

print("6. Klartext-Tags und bsPD")
r = c.post("/api/anonymisieren", json={"text": TEXT, "ohne": ["EMAIL"]})
d4 = r.get_json()
check("andrea.bruelhart@example.ch" in d4["maskiert"],
      "EMAIL trotz `ohne` maskiert")
mail = [s for s in d4["spans"] if s["tag"] == "EMAIL"]
check(mail and mail[0]["platzhalter"] is None,
      "nicht ersetztes Tag traegt einen Platzhalter")
# Seit 2.0: die Spanne sagt selbst, dass sie bewusst im Klartext bleibt —
# 02 rahmt sie hellgrau. `platzhalter: null` allein reicht dafuer nicht, das
# gilt auch bei `"woerterbuch": false` (Abschnitt 5).
check(mail and mail[0].get("klartext") is True,
      "Klartext-Spanne traegt nicht `klartext: true`")
check(all(sp.get("klartext") is False for sp in d3["spans"]),
      "ohne Woerterbuch gilt eine ersetzte Spanne als Klartext")
r = c.post("/api/anonymisieren", json={"text": TEXT, "ohne": ["NATIONALITY"]})
check(r.status_code == 400,
      "bsPD im Klartext ohne auch_bspd durchgelassen")
r = c.post("/api/anonymisieren",
           json={"text": TEXT, "ohne": ["NATIONALITY"], "auch_bspd": True})
check(r.status_code == 200, "auch_bspd wirkt nicht")
r = c.post("/api/anonymisieren", json={"text": TEXT, "ohne": ["GIBTESNICHT"]})
check(r.status_code == 400, "unbekanntes Tag nicht abgewiesen")

print("7. Leerer und fehlender Text")
check(c.post("/api/anonymisieren", json={"text": "   "}).status_code == 400,
      "leerer Text nicht abgewiesen")
check(c.post("/api/anonymisieren", json={}).status_code == 400,
      "fehlender Text nicht abgewiesen")

print("8. Datei statt Text")
with tempfile.TemporaryDirectory() as ordner:
    p = Path(ordner) / "ticket.txt"
    p.write_bytes(TEXT.encode("cp1252"))  # Umlaut -> nicht als UTF-8 lesbar
    with p.open("rb") as fh:
        r = c.post("/api/anonymisieren", data={"datei": (fh, "ticket.txt")},
                   content_type="multipart/form-data")
    d5 = r.get_json()
    check(r.status_code == 200, f"Datei {r.status_code}")
    check("[AHVN13_1]" in d5["maskiert"], "Datei nicht maskiert")
    check(any(h["werte"].get("kodierung") == "cp1252"
              for h in d5["hinweise"]),
          f"Kodierung nicht gemeldet: {d5['hinweise']}")

    # Gegenprobe: eine gewoehnliche UTF-8-Datei darf KEINEN Kodierungshinweis
    # ausloesen — `utf-8-sig` trifft auch ohne BOM.
    p3 = Path(ordner) / "sauber.txt"
    p3.write_text(TEXT, encoding="utf-8")
    with p3.open("rb") as fh:
        r = c.post("/api/anonymisieren", data={"datei": (fh, "sauber.txt")},
                   content_type="multipart/form-data")
    check(not any(h["schluessel"] == "kodierung"
                  for h in r.get_json()["hinweise"]),
          "UTF-8 loest einen Kodierungshinweis aus")

    p2 = Path(ordner) / "bild.png"
    p2.write_bytes(b"\x89PNG")
    with p2.open("rb") as fh:
        r = c.post("/api/anonymisieren", data={"datei": (fh, "bild.png")},
                   content_type="multipart/form-data")
    check(r.status_code == 400, "unlesbares Format nicht abgewiesen")

print("8a. Ein boesartiger Dateiname bricht nichts auf und stuerzt nicht ab")
# ⚠️⚠️ `_datei_lesen` nimmt den Namen aus dem Formular. Zwei Fragen, zwei
# Antworten:
#
#   AUSBRUCH   `Path(name).name` streift das Verzeichnis ab. Der Name
#              landet IMMER im temporaeren Ordner, nie darueber.
#
#   ABSTURZ    Bei `..`, `.` und `/` bleibt nach dem Abstreifen nichts
#              (bzw. `..`) uebrig, `pfad` zeigte auf das VERZEICHNIS, und
#              `datei.save()` wuerfe `IsADirectoryError` am Behandler
#              vorbei: HTTP 500 mit HTML-Rueckverfolgung, wo
#              `specs/07_api.md` eine JSON-Absage zusagt.
#
# Geprueft wird die EIGENSCHAFT: kein 5xx, egal was im Namen steht. Die
# Liste unten ist die Stichprobe, die Bedingung ist allgemein.
for _name in ("..", ".", "/", "", "../../etc/passwd", "..\\..\\boese.txt",
              "x/../../y.txt", "a" * 300 + ".txt", "\x00.txt", "-.txt"):
    r = c.post("/api/lesen",
               data={"datei": (io.BytesIO(b"Hallo Welt"), _name)},
               content_type="multipart/form-data")
    check(r.status_code < 500,
          f"Dateiname {_name!r} ergibt {r.status_code} — der Server "
          f"stuerzt an einem Namen ab, statt ihn abzuweisen")
    check(r.headers.get("Content-Type", "").startswith("application/json"),
          f"Dateiname {_name!r}: Antwort ist kein JSON "
          f"({r.headers.get('Content-Type')!r}) — der Vertrag sagt JSON")
print("   OK   10 Namen, kein 5xx, jede Antwort JSON")

print("8b. /api/lesen liest — und maskiert NICHT")
# ⚠️ Eine abgelegte Datei wird nur GELESEN, nicht maskiert — sonst fuehre
# ein Ablegen die ganze Kette, ohne dass jemand MASKIEREN gedrueckt hat.
# Hier steht der Vertrag dazu: Klartext zurueck, KEIN `maskiert`, KEIN
# Woerterbuch.
with tempfile.TemporaryDirectory() as ordner:
    p = Path(ordner) / "ticket.txt"
    p.write_bytes(TEXT.encode("cp1252"))
    with p.open("rb") as fh:
        r = c.post("/api/lesen", data={"datei": (fh, "ticket.txt")},
                   content_type="multipart/form-data")
    d8 = r.get_json()
    check(r.status_code == 200, f"lesen {r.status_code}")
    check(d8.get("original", "").strip() == TEXT.strip(),
          "der gelesene Text stimmt nicht mit dem Original ueberein")
    check("maskiert" not in d8, "lesen hat trotzdem maskiert")
    check("woerterbuch" not in d8, "lesen liefert ein Woerterbuch")
    check("spans" not in d8, "lesen liefert Fundstellen")
    # Die Meldungen des Lesers gehen mit — sie aendern, was in Spalte 1 steht.
    check(any(h["werte"].get("kodierung") == "cp1252"
              for h in d8.get("hinweise", [])),
          f"Kodierung nicht gemeldet: {d8.get('hinweise')}")

    # Dieselben Wachen wie am Dateizweig von `/api/anonymisieren`. Sie duerfen
    # nicht schwaecher sein, sonst ist der neue Endpunkt der bequeme Weg
    # daran vorbei.
    p2 = Path(ordner) / "bild.png"
    p2.write_bytes(b"\x89PNG")
    with p2.open("rb") as fh:
        r = c.post("/api/lesen", data={"datei": (fh, "bild.png")},
                   content_type="multipart/form-data")
    check(r.status_code == 400, "unlesbares Format nicht abgewiesen")

    # ⚠️ Ein leerer Befund ist keine Entwarnung — auch hier nicht.
    p3 = Path(ordner) / "leer.txt"
    p3.write_text("   \n", encoding="utf-8")
    with p3.open("rb") as fh:
        r = c.post("/api/lesen", data={"datei": (fh, "leer.txt")},
                   content_type="multipart/form-data")
    check(r.status_code == 400, "leere Datei nicht abgewiesen")
    check("fehler" in r.get_json(), "leere Datei ohne Begruendung abgewiesen")

r = c.post("/api/lesen", json={"text": "ohne Datei"})
check(r.status_code == 400, "ohne Datei nicht abgewiesen")

print("9. Eigene Regeln")
GUT = """
version: 1
regeln:
  - id: vertrag
    bezeichnung: Vertragsnummer
    platzhalter: Vertrag
    art: etikett
    etiketten: ["Vertrag Nr.", "Vertragsnummer"]
    wertform: ziffern_gruppiert
    min: 6
    max: 16
"""
r = c.put("/api/regeln", json={"yaml": GUT})
check(r.status_code == 200, f"gute Regeln abgelehnt: {r.get_json()}")
# Issue #24: die Meldung nennt, wie viele Regeln geladen wurden.
check((r.get_json().get("warnung_werte") or {}).get("anzahl") == 1,
      f"Speichern nennt die Zahl der Regeln nicht: {r.get_json().get('warnung_werte')}")
check(REGELN.is_file(), "Regeldatei nicht geschrieben")
r = c.get("/api/regeln")
d6 = r.get_json()
check(len(d6["regeln"]) == 1, f"eine Regel erwartet, {len(d6['regeln'])}")
check(d6["regeln"][0]["tag"] == "X_vertrag", "Regeltag falsch")
check(d6["warnung"], "Warnung zum Messergebnis fehlt")

r = c.post("/api/anonymisieren",
           json={"text": "Der Vertrag Nr. 12 345 678 ist erledigt."})
d7 = r.get_json()
check("[Vertrag_1]" in d7["maskiert"],
      f"eigene Regel greift nicht: {d7['maskiert']}")
r = c.post("/api/anonymisieren",
           json={"text": "Der Vertrag Nr. 12 345 678 ist erledigt.",
                 "regeln": False})
check("[Vertrag_1]" not in r.get_json()["maskiert"],
      "regeln=false wirkt nicht")

# Kaputte Regeln duerfen die guten nicht ueberschreiben.
vorher = REGELN.read_text(encoding="utf-8")
for schlecht, warum in [
    ("version: 1\nregeln:\n  - id: 'GROSS'\n    art: wortliste\n"
     "    woerter: [Seerose]\n", "Kennung in Grossbuchstaben"),
    ("version: 1\nregeln:\n  - id: kollision\n    platzhalter: FULLNAME\n"
     "    art: wortliste\n    woerter: [Seerose]\n", "Platzhalter des Packs"),
    ("dies: ist: kein: yaml\n", "kaputtes YAML"),
    ("schema_version: 1\npatterns:\n  EIGENE_TEST:\n    tag: ORG\n"
     "    pattern: 'Appenzeller'\n", "fremdes Format (Issue #24)"),
]:
    r = c.put("/api/regeln", json={"yaml": schlecht})
    check(r.status_code == 400, f"angenommen trotz {warum}")
check(REGELN.read_text(encoding="utf-8") == vorher,
      "abgelehnte Regeln haben die Datei ueberschrieben")

print("10. Kein /api/senden")
r = c.post("/api/senden", json={"prompt": "x"})
check(r.status_code == 404,
      "/api/senden existiert — solange die Anbieterfrage offen ist, darf es "
      "das nicht")

print("10b. Ein fremder Wirtsname kommt nicht durch")
# ⚠️⚠️ «Der Dienst hoert nur auf 127.0.0.1, also kann ihn niemand von
# aussen rufen» ist eine Aussage ueber die ADRESSE. Der Browser schickt
# aber einen NAMEN mit, und ein Angreifer laesst seinen eigenen auf
# 127.0.0.1 zeigen (DNS-Rebinding) — fuer den Browser derselbe Ursprung,
# also ohne CORS-Schranke und mit lesbarer Antwort. `GET /api/vorlagen`
# gaebe die Prompts des Anwenders heraus, `GET /api/regeln` die
# Regeldatei im Rohtext.
#
# ⚠️ Geprueft wird an `/api/zustand`, dem harmlosesten Endpunkt. Trifft
# die Wache SCHON DEN, sitzt sie vor allen — sie haengt an
# `before_request` und nicht an einer Liste von Endpunkten, die beim
# naechsten wieder unvollstaendig waere.
import os as _os2
from app.serve import erlaubte_wirte as _ew, wirt_von as _wv

_wirt_vorher = _os2.environ.get("MASCHERA_WIRT")
try:
    _os2.environ.pop("MASCHERA_WIRT", None)
    for _h in ("127.0.0.1:4141", "localhost:4141", "[::1]:4141"):
        check(c.get("/api/zustand", headers={"Host": _h}).status_code == 200,
              f"der eigene Rechner wird abgewiesen: {_h}")
    for _h in ("boese.example.com", "maschera.example.ch:443", "0.0.0.0:4141"):
        _r = c.get("/api/zustand", headers={"Host": _h})
        check(_r.status_code == 403,
              f"fremder Wirt {_h} bekommt {_r.status_code} statt 403")
        check(_r.get_json().get("fehler_schluessel") == "wirt_unbekannt",
              "die Absage traegt keinen Schluessel zum Uebersetzen")

    # Der Betriebsfall: hinter dem Proxy antwortet der Dienst unter SEINEM
    # Namen — und der eigene Rechner bleibt trotzdem drin, sonst schluege
    # der HEALTHCHECK des Abbilds fehl, der 127.0.0.1 ruft.
    _os2.environ["MASCHERA_WIRT"] = "maschera.example.ch"
    check(c.get("/api/zustand",
                headers={"Host": "maschera.example.ch"}).status_code == 200,
          "der eingetragene Wirt wird abgewiesen")
    check(c.get("/api/zustand",
                headers={"Host": "127.0.0.1:4141"}).status_code == 200,
          "127.0.0.1 faellt heraus, sobald MASCHERA_WIRT gesetzt ist — "
          "dann scheitert der HEALTHCHECK im Abbild")
    check(c.get("/api/zustand",
                headers={"Host": "boese.example.com"}).status_code == 403,
          "mit gesetztem MASCHERA_WIRT kommt jeder durch")

    # «100% lokal» nur unter einem lokalen Namen; hinter dem Proxy sagt die
    # Oberflaeche «Speichert nichts» (Feedback 25.10.2026).
    for _h, _soll in (("127.0.0.1:4141", True), ("localhost", True),
                      ("[::1]:4141", True), ("maschera.example.ch", False)):
        _l = c.get("/api/zustand", headers={"Host": _h}).get_json()
        check(_l.get("lokal") is _soll,
              f"lokal unter {_h}: {_l.get('lokal')!r} statt {_soll}")

    # Und der Ausweg, ausdruecklich und nicht als Nebenwirkung.
    _os2.environ["MASCHERA_WIRT"] = "*"
    check(_ew() is None, "`*` schaltet die Pruefung nicht ab")
    check(c.get("/api/zustand",
                headers={"Host": "boese.example.com"}).status_code == 200,
          "`*` wirkt nicht")
finally:
    _os2.environ.pop("MASCHERA_WIRT", None)
    if _wirt_vorher is not None:
        _os2.environ["MASCHERA_WIRT"] = _wirt_vorher

# ⚠️ IPv6 steht im `Host:`-Kopf in Klammern. Ein blosses `rsplit(":", 1)`
# machte aus `[::1]:4141` ein `[::1` — die Wache haette den eigenen
# Rechner nicht mehr erkannt und sich selbst ausgesperrt.
check(_wv("[::1]:4141") == "::1", "IPv6 in Klammern falsch zerlegt")
check(_wv("127.0.0.1:4141") == "127.0.0.1", "Port nicht abgeschnitten")
check(_wv("X.Example.CH:8080") == "x.example.ch", "nicht kleingeschrieben")
print("   OK   eigener Rechner ja, fremder Name 403, MASCHERA_WIRT und `*`")

print("11. Klartext-Vorlieben lesen und schreiben")
# ⚠️ `/api/anonymisieren` liest die Vorlieben bei fehlendem `ohne` selbst
# aus; ohne diesen Endpunkt koennte die Oberflaeche sie anzeigen, aber
# nicht sichern.
import core.vorlieben as _v
_v.PFAD = Path(ORDNER.name) / "klartext.json"

r = c.get("/api/vorlieben")
check(r.status_code == 200, f"GET /api/vorlieben -> {r.status_code}")
d = r.get_json()
for feld in ("klartext", "bspd", "unbekannt", "pfad", "warnung"):
    check(feld in d, f"Feld `{feld}` fehlt")

r = c.put("/api/vorlieben", json={"klartext": ["DATE", "ORG"]})
check(r.status_code == 200, f"PUT -> {r.status_code}: {r.get_json()}")
check(r.get_json()["klartext"] == ["DATE", "ORG"], "nicht gespeichert")
check(c.get("/api/vorlieben").get_json()["klartext"] == ["DATE", "ORG"],
      "beim Lesen kommt etwas anderes zurueck als beim Schreiben")

# ⚠️ Ein Tippfehler muss ABGELEHNT werden, nicht ignoriert. Sonst meldet das
# Werkzeug eine Einstellung als gesetzt, die nichts bewirkt — und der
# Anwender glaubt, das Datum bleibe im Klartext.
r = c.put("/api/vorlieben", json={"klartext": ["DATUM"]})
check(r.status_code == 400, f"Tippfehler durchgelassen: {r.status_code}")
check(c.get("/api/vorlieben").get_json()["klartext"] == ["DATE", "ORG"],
      "abgelehnte Liste hat die bestehende ueberschrieben")

# ⚠️ Dieselbe Wache wie bei `ohne` in `/api/anonymisieren`. Waere sie hier
# schwaecher, liesse sie sich umgehen, indem man den Tag dauerhaft setzt
# statt ihn einmal mitzuschicken.
r = c.put("/api/vorlieben", json={"klartext": ["NATIONALITY"]})
check(r.status_code == 400, "bsPD ohne auch_bspd durchgelassen")
r = c.put("/api/vorlieben",
          json={"klartext": ["NATIONALITY"], "auch_bspd": True})
check(r.status_code == 200, f"bsPD mit auch_bspd -> {r.status_code}")
check(r.get_json()["bspd"] == ["NATIONALITY"], "bsPD nicht ausgewiesen")

r = c.put("/api/vorlieben", json={"klartext": "DATE"})
check(r.status_code == 400, "Zeichenkette statt Liste durchgelassen")
r = c.put("/api/vorlieben", json={})
check(r.status_code == 400, "fehlendes Feld durchgelassen")

c.put("/api/vorlieben", json={"klartext": []})
print("   OK   gelesen, geschrieben, beide Wachen greifen")

print("12. Vorlagen")
# ⚠️ Eigene Datei, damit der Test die Vorlagen des Anwenders nicht anfasst.
# `vorlieben` oben tut das nicht, und das ist ein offener Punkt — hier nicht
# noch einen dazulegen.
from core import vorlagen

vorlagen.PFAD = Path(ORDNER.name) / "vorlagen.json"

r = c.get("/api/vorlagen")
check(r.status_code == 200, f"vorlagen {r.status_code}")
d = r.get_json()
# ⚠️ Ein umgelenkter Pfad, der trotzdem am regulaeren Ort liest, ist eine
# Wache, die sich selbst aushebelt — die Pruefung saehe dann die echten
# Vorlagen des Anwenders.
check(d["vorlagen"] == [], "frische Ablage nicht leer")
check("Klartext" in d["warnung"],
      "keine Warnung — ein Prompt kann Personendaten enthalten")

gut = [{"name": "Danke, 4 Wochen", "text": "Antworte freundlich …"},
       {"name": "Zusammenfassen", "text": "Fasse den Sachverhalt zusammen."}]
r = c.put("/api/vorlagen", json={"vorlagen": gut})
check(r.status_code == 200, f"speichern {r.status_code}")
check(len(r.get_json()["vorlagen"]) == 2, "nicht beide gespeichert")
check(c.get("/api/vorlagen").get_json()["vorlagen"][0]["name"]
      == "Danke, 4 Wochen", "Reihenfolge nicht erhalten")

# ⚠️ Abgelehnte Listen duerfen die bestehende Datei nicht ueberschreiben —
# dieselbe Wache wie bei `PUT /api/regeln`. Sonst waere eine Vorlage weg,
# weil eine ANDERE fehlerhaft war.
for schlecht, was in [
        ([{"name": "", "text": "x"}], "leerer Name"),
        ([{"name": "A", "text": "  "}], "leerer Text"),
        ([{"name": "A", "text": "x"}, {"name": "a", "text": "y"}],
         "Name zweimal"),
        (["nur ein Text"], "kein Objekt"),
        ("keine Liste", "Zeichenkette statt Liste"),
        (None, "Feld fehlt"),
        ([{"name": "A", "text": "x" * 20_001}], "Text zu lang"),
        ([{"name": "N" * 81, "text": "x"}], "Name zu lang")]:
    r = c.put("/api/vorlagen", json={"vorlagen": schlecht})
    check(r.status_code == 400, f"{was} durchgelassen")
check(len(c.get("/api/vorlagen").get_json()["vorlagen"]) == 2,
      "eine abgelehnte Liste hat die bestehenden Vorlagen ueberschrieben")

c.put("/api/vorlagen", json={"vorlagen": []})
check(c.get("/api/vorlagen").get_json()["vorlagen"] == [], "Leeren ging nicht")
print("   OK   gelesen, geschrieben, 8 Faelle abgewiesen")

print("13. Einstellungen")
from core import einstellungen

einstellungen.PFAD = Path(ORDNER.name) / "einstellungen.json"

d = c.get("/api/einstellungen").get_json()
check(d["adresse"] == "127.0.0.1", "Vorgabeadresse fehlt")
check(d["port"] == 4141, f"Vorgabeport {d['port']}")
check(any(x["id"] == "claude" for x in d["dienste"]), "Claude fehlt")
# G7 (Gemini 4.12.2026): eine verdorbene Datei liefert die Vorgabe UND sagt es.
check(d.get("kaputt") is False, f"ohne Datei als kaputt gemeldet: {d.get('kaputt')!r}")
if not einstellungen.PFAD.exists():
    for _roh7 in ("{kein json", '{"dienste": "falsch"}'):
        einstellungen.PFAD.write_text(_roh7, encoding="utf-8")
        _d7 = c.get("/api/einstellungen").get_json()
        check(_d7.get("kaputt") is True, f"verdorbene Datei {_roh7!r} nicht gemeldet")
        check(_d7["port"] == 4141, "verdorbene Datei liefert nicht die Vorgabe")
    einstellungen.PFAD.unlink()
# Die Vorgabe der Dienste: alphabetisch nach Name, Mistral dabei, gewaehlt bleibt
# Claude. Mistral fehlte bis 1.0.2 — die Oberflaeche kannte es, der Server nicht,
# und die Liste kommt vom Server.
_namen = [x["name"] for x in d["dienste"]]
check(_namen == sorted(_namen, key=str.lower),
      f"die Vorgabe der Dienste ist nicht alphabetisch: {_namen}")
check("Mistral" in _namen and any(x["url"] == "https://chat.mistral.ai/chat"
                                  for x in d["dienste"]),
      f"Mistral fehlt in der Vorgabe: {_namen}")
check(d.get("dienst") == "claude",
      f"gewaehlt ist nicht Claude, sondern {d.get('dienst')!r}")
check(d["schriftgroesse"] == 100 and d["schriftart"] == "werk",
      "Schriftvorgabe fehlt")

gut = {"adresse": "127.0.0.1", "port": "9000", "eigenes_fenster": False,
       "dienst": "eigen", "schriftgroesse": 125, "schriftart": "serif",
       "dienste": [{"id": "eigen", "name": "Eigene KI",
                    "url": "https://ki.example.ch"}]}
r = c.put("/api/einstellungen", json=gut)
check(r.status_code == 200, f"speichern {r.status_code}")
check(r.get_json()["port"] == 9000, "Port nicht als Zahl uebernommen")
check(c.get("/api/einstellungen").get_json()["eigenes_fenster"] is False,
      "Fensterschalter nicht gespeichert")
# Mit oder ohne Tags in der Datei (seit 3.0.0): Vorgabe mit, gemerkt wie
# die uebrigen Schalter.
check(r.get_json().get("dokument_tags") is True, "Vorgabe fuer `dokument_tags` nicht True")
check(c.put("/api/einstellungen", json={**gut, "dokument_tags": False}).status_code == 200
      and c.get("/api/einstellungen").get_json().get("dokument_tags") is False,
      "`dokument_tags` nicht gespeichert")
c.put("/api/einstellungen", json=gut)

# ⚠️ Die Adresse landet in `window.open`. `javascript:` liefe dort im
# Zusammenhang der eigenen Seite — mit Zugriff auf Woerterbuch und
# Originaltext. Dass der Anwender sie selbst eingetippt hat, hilft nicht:
# er tippt sie ab, weil sie irgendwo stand.
for schlecht, was in [
        ({**gut, "dienste": [{"name": "X", "url": "javascript:alert(1)"}]},
         "javascript:-Adresse"),
        ({**gut, "dienste": [{"name": "X", "url": "file:///etc/passwd"}]},
         "file:-Adresse"),
        ({**gut, "dienste": [{"name": "", "url": "https://a.ch"}]},
         "Dienst ohne Namen"),
        ({**gut, "dienste": [{"id": "a", "name": "A", "url": "https://a.ch"},
                             {"id": "a", "name": "B", "url": "https://b.ch"}]},
         "Kennung zweimal"),
        ({**gut, "port": 0}, "Port 0"),
        ({**gut, "port": 70000}, "Port 70000"),
        ({**gut, "adresse": "  "}, "leere Adresse"),
        ({**gut, "eigenes_fenster": "ja"}, "Schalter als Text"),
        ({**gut, "dokument_tags": "nein"}, "Tags-Schalter als Text"),
        ({**gut, "schriftgroesse": 117}, "Schriftgroesse dazwischen"),
        ({**gut, "schriftart": "comic"}, "unbekannte Schriftart"),
        ("kein Objekt", "Zeichenkette statt Objekt")]:
    r = c.put("/api/einstellungen", json=schlecht)
    check(r.status_code == 400, f"{was} durchgelassen")
d = c.get("/api/einstellungen").get_json()
check(d["port"] == 9000,
      "eine abgelehnte Einstellung hat die bestehende ueberschrieben")
check(d["schriftgroesse"] == 125 and d["schriftart"] == "serif",
      "Schrifteinstellung nicht gespeichert")
check(d["dienst"] == "eigen", "gewaehlter Dienst nicht gespeichert")

# ⚠️ Wer den gewaehlten Dienst loescht, bekommt den ersten. Sonst zeigte der
# Sendeknopf einen Namen, zu dem keine Adresse mehr gehoert.
r = c.put("/api/einstellungen", json={**gut, "dienst": "weg",
                                      "dienste": [{"id": "a", "name": "A",
                                                   "url": "https://a.ch"}]})
check(r.get_json()["dienst"] == "a", "verwaister Dienst nicht ersetzt")
print("   OK   gelesen, geschrieben, 11 Faelle abgewiesen")

print("14. Die schnelle Zeilennummer sagt dasselbe wie die langsame")
# ⚠️ `serve.py` stellt die Zeilenumbrueche einmal auf und sucht mit
# `bisect`, statt je Spanne von vorne zu zaehlen — bei 124 000 Zeichen und
# tausenden Spannen waere das quadratisch.
#
# Sagt die schnelle Fassung eine andere Zahl, zeigt ein Befund auf die
# falsche Zeile — und der Anwender sucht an der falschen Stelle in seinem
# Dokument. Das faellt niemandem auf, deshalb steht es hier.
import bisect as _bi
import random as _rnd

from filter_document import _zeile as _zeile_langsam

_zf = _rnd.Random(20260830)
_text = "".join(_zf.choice("aaabb \n\n.,x") for _ in range(4000))
_um = [i for i, ch in enumerate(_text) if ch == "\n"]
_falsch = 0
for _ in range(1000):
    _pos = _zf.randrange(0, len(_text) + 1)
    if _bi.bisect_left(_um, _pos) + 1 != _zeile_langsam(_text, _pos):
        _falsch += 1
# Die Raender ausdruecklich mit: Anfang, Ende, und direkt auf einem Umbruch.
for _pos in [0, len(_text)] + [i for i in _um[:20]] + [i + 1 for i in _um[:20]]:
    if _bi.bisect_left(_um, _pos) + 1 != _zeile_langsam(_text, _pos):
        _falsch += 1
check(_falsch == 0, f"{_falsch} Abweichung(en) bei der Zeilennummer")
print("   OK   1040 Stellen, gleiche Zeile")

print("15. Der Fortschritt ist abfragbar, waehrend gerechnet wird")
r = c.get("/api/fortschritt")
check(r.status_code == 200, f"/api/fortschritt -> {r.status_code}")
d = r.get_json()
for feld in ("aktiv", "schritt", "von", "phase"):
    check(feld in d, f"/api/fortschritt ohne `{feld}`")
check(d["aktiv"] is False, "es laeuft nichts, und trotzdem meldet er `aktiv`")
# ⚠️ Er darf `z.sperre` NICHT nehmen. Sonst antwortet er erst, wenn es
# nichts mehr zu melden gibt — eine Anzeige, die nach dem Ende erscheint.
import inspect as _insp

from app import serve as _serve

from app import dienst_maskieren as _dmask
_quelle = _insp.getsource(_dmask.registriere)   # seit 2.7.0 dort (G3)
_fort = _quelle.split("/api/fortschritt")[1].split("@app.")[0]
# ⚠️ `with z.sperre`, nicht bloss `z.sperre`: der Text der Begruendung
# steht als Kommentar IN diesem Endpunkt und nennt sie beim Namen. Beim
# ersten Versuch schlug die Pruefung an ihrer eigenen Erklaerung an.
check("with z.sperre" not in _fort,
      "/api/fortschritt nimmt die Sperre — dann wartet er bis zum Schluss")
check("dauer_ms" in _insp.getsource(_serve._durchlauf),
      "die Antwort traegt die gemessene Dauer nicht mehr")
if not failures:
    print("   OK   vier Felder, ohne Sperre, Dauer in den Kennzahlen")

print("16. Das Modell wird im Konstruktor geladen")
# ⚠️ Mit Modell baut `Zustand.__init__` den `TorchScorer`. Rutscht dieser
# Block je hinter ein `return` oder in eine andere Methode, bleibt
# `z.scorer` None, und das Werkzeug laeuft OHNE MODELL — waehrend alle
# anderen Pruefungen gruen bleiben, weil sie `Zustand("ch")` aus Kosten-
# gruenden ohne Modell bauen.
#
# «Ohne Modell leckt jeder Name.» Diese Pruefung ist billig und deckt
# genau diesen Weg ab.
_quelle_init = _insp.getsource(_serve.Zustand.__init__)
for name in ("TorchScorer", "OnnxScorer", "Mitschreiber"):
    check(name in _quelle_init,
          f"`{name}` steht nicht mehr in Zustand.__init__ — laedt das "
          f"Modell noch jemand?")
check("return" not in _quelle_init,
      "in Zustand.__init__ steht ein `return` — dahinter wird nichts mehr "
      "geladen")
print("   OK   beide Laeufer werden im Konstruktor gebaut")

print("17. Die Schriftgroessen haben vier Verwalter, die sich einig sind")
# Die Liste steht an VIER Stellen — in `core/einstellungen.py`, in
# `app/static/js/`, im Auswahlfeld von `index.html` und im Vertrag.
#
# Fehlt eine, hat der Anwender die Wahl im Feld und bekommt vom Server
# eine 400 zurueck. Oder umgekehrt: der Server nimmt einen Wert an, den
# niemand auswaehlen kann. Beides faellt erst dem auf, der es probiert.
#
# Dasselbe Muster wie der Vorgabeport, der einmal an NEUN Stellen stand.
import re as _re

_html = (WURZEL / "app" / "static" / "index.html").read_text(encoding="utf-8")
from oberflaeche_quelle import js_dateien, js_text
_js = js_text()
_vertrag = (WURZEL / "specs" / "07_api.md").read_text(encoding="utf-8")

from core.einstellungen import GROESSEN as _QUELLE

_feld = _re.search(r'<select id="einst-schriftgroesse">(.*?)</select>',
                   _html, _re.S)
check(_feld is not None, "kein Auswahlfeld fuer die Schriftgroesse im HTML")
_im_feld = tuple(int(x) for x in _re.findall(r'value="(\d+)"', _feld.group(1))) \
    if _feld else ()
_m_js = _re.search(r"const GROESSEN = \[([^\]]*)\]", _js)
check(_m_js is not None, "keine GROESSEN in app/static/js/einstellungen.js")
_im_js = tuple(int(x) for x in _re.findall(r"\d+", _m_js.group(1))) \
    if _m_js else ()
_m_v = _re.search(r'"schriftgroesse": \d+,\s*//([^\n]*)', _vertrag)
_im_vertrag = tuple(int(x) for x in _re.findall(r"\d+", _m_v.group(1))) \
    if _m_v else ()

check(_im_feld == tuple(_QUELLE),
      f"das Auswahlfeld bietet {_im_feld}, der Server nimmt {tuple(_QUELLE)}")
check(_im_js == tuple(_QUELLE),
      f"app/static/js/ kennt {_im_js}, der Server nimmt {tuple(_QUELLE)}")
check(_im_vertrag == tuple(_QUELLE),
      f"API_OBERFLAECHE.md nennt {_im_vertrag}, der Server nimmt "
      f"{tuple(_QUELLE)}")

# ⚠️ DIESELBE KLAMMER FUER DIE VIER SPRACHEN.
#
# Die Liste der Bediensprachen hat VIER Verwalter: `core/einstellungen.py`,
# die Flaggenknoepfe in `index.html`, die Saetze des Startbildschirms in
# `app/fenster.py` und der Vertrag. Fehlt einer eine Sprache, bietet die
# Oberflaeche einen Knopf an, den der Server ablehnt — und keine andere
# Pruefung merkt es.
from core.einstellungen import SPRACHEN as _SPR
from app import fenster as _fenster_spr

# Seit 25.10.2026 zwei Gruppen (Kopf und Willkommensschirm); JEDE bietet
# genau die Sprachen des Servers.
_gruppen = _re.findall(r'class="gruppe sprachgruppe"[^>]*>(.*?)</div>', _html, _re.S)
check(len(_gruppen) == 2, f"{len(_gruppen)} Sprachgruppen statt 2 (Kopf, Willkommen)")
check(len(_re.findall(r'data-sprache="', _html))
      == sum(g.count('data-sprache="') for g in _gruppen),
      "ein Sprachknopf steht ausserhalb der Sprachgruppen")
for _g in _gruppen:
    _im_html = tuple(_re.findall(r'data-sprache="([a-z]{2})"', _g))
    check(_im_html == tuple(_SPR),
          f"die Flaggenknoepfe bieten {_im_html}, der Server nimmt {tuple(_SPR)}")
check(tuple(_fenster_spr.START_SAETZE) == tuple(_SPR),
      f"der Startbildschirm kennt {tuple(_fenster_spr.START_SAETZE)}, "
      f"der Server nimmt {tuple(_SPR)}")
_m_vspr = _re.search(r'"sprache": "de",\s*//([^\n]*)', _vertrag)
_im_vspr = tuple(_re.findall(r"[a-z]{2}", _m_vspr.group(1))) \
    if _m_vspr else ()
check(_im_vspr == tuple(_SPR),
      f"API_OBERFLAECHE.md nennt {_im_vspr}, der Server nimmt {tuple(_SPR)}")

# Und der Weg hin und zurueck.
r = c.put("/api/einstellungen", json={**gut, "sprache": "it"})
check(r.status_code == 200, f"PUT sprache=it -> {r.status_code}")
check(c.get("/api/einstellungen").get_json()["sprache"] == "it",
      "die Sprache kommt anders zurueck, als sie geschrieben wurde")
r = c.put("/api/einstellungen", json={**gut, "sprache": "xx"})
check(r.status_code == 400, f"unbekannte Sprache durchgelassen: {r.status_code}")
check(r.get_json().get("fehler_schluessel") == "oberflaechensprache_unbekannt",
      "die Ablehnung traegt den falschen Schluessel: "
      f"{r.get_json().get('fehler_schluessel')!r}")
check(c.get("/api/einstellungen").get_json()["sprache"] == "it",
      "die abgelehnte Sprache hat die bestehende ueberschrieben")

# Und die Probe aufs Exempel: jede angebotene Groesse muss durchgehen.
for _g in _QUELLE:
    _r = c.put("/api/einstellungen", json={**gut, "schriftgroesse": _g})
    check(_r.status_code == 200,
          f"Schriftgroesse {_g} steht im Feld, der Server weist sie ab")
c.put("/api/einstellungen", json=gut)
if not failures:
    print(f"   OK   {len(_QUELLE)} Groessen, vier Verwalter einig, alle "
          f"angenommen")

# ---------------------------------------------------------------------------
import re
print("\n18. Jeder Hinweis-Schluessel steht in allen vier Sprachen")
# ⚠️ Ein Hinweis besteht aus zwei Haelften an zwei Orten: dem Schluessel im
# Server und den vier Saetzen in `app/static/js/`. Wer nur die erste Haelfte
# schreibt, bekommt keinen Fehler — die Oberflaeche faellt still auf die
# deutsche Fassung zurueck, und unter einer italienischen Oberflaeche
# stehen deutsche Zeilen. Diese Pruefung macht das laut.

DOKUMENTLESER = sorted((WURZEL / "core" / "dokumente").glob("*.py"))
check(len(DOKUMENTLESER) >= 6, f"core/dokumente/ hat nur {len(DOKUMENTLESER)} Teile")
QUELLEN = [WURZEL / "app" / "serve.py", *sorted((WURZEL / "app").glob("dienst_*.py")), *DOKUMENTLESER]
benutzt = set()
for datei in QUELLEN:
    benutzt |= set(re.findall(r'hinweis\(\s*"([a-z_]+)"', datei.read_text()))
# Die Teilnamen aus `nicht_gelesen` reisen als Werte, nicht als Aufruf.
# Seit 3.0.0-test.54 setzt die Oberflaeche selbst Saetze zusammen: die
# Sammelzeile `nicht_uebernommen` und ihre Woerter `r_…` (`grund.js`).
_grund = (WURZEL / "app" / "static" / "js" / "grund.js").read_text()
benutzt |= set(re.findall(r'"(r_[a-z]+)"', _grund))
benutzt |= set(re.findall(r'tab\.([a-z_]+) \|\|', _grund))
benutzt |= set(re.findall(r'"(t_[a-z]+)":',
                          "".join(d.read_text() for d in DOKUMENTLESER)))
check(len(benutzt) >= 15, f"zu wenige Schluessel gefunden: {sorted(benutzt)}")

js = js_text()
bloecke = re.findall(r"hinweise: \{(.*?)\n  \},", js, re.S)
check(len(bloecke) == 4, f"{len(bloecke)} Hinweistabellen statt vier")
for nr, block in enumerate(bloecke):
    da = set(re.findall(r"^\s+([a-z_]+):", block, re.M))
    fehlt = sorted(benutzt - da)
    check(not fehlt, f"Sprachtabelle {nr + 1} ohne: {fehlt}")
    zuviel = sorted(da - benutzt)
    check(not zuviel, f"Sprachtabelle {nr + 1} hat unbenutzte: {zuviel}")
if not failures:
    print(f"   OK   {len(benutzt)} Schluessel, vier Tabellen, keine Luecke")


print("\n19. Jeder Meldungs-Schluessel steht in allen vier Sprachen")
# ⚠️ Dieselbe Pruefung wie 18, eine Etage tiefer: der Server schickt an
# drei Stellen Text an die Oberflaeche — Hinweise, Fehler, Warnungen.
# Eine Pruefung, die nur ihren eigenen Fall kennt, meldet Ruhe ueber den
# Nachbarn.
#
# ⚠️ Gelesen wird die QUELLE, nicht der laufende Server. Ein Schluessel,
# der nur in einem selten getroffenen Zweig steht, wuerde von keinem
# Testaufruf erreicht — und genau der bliebe dann unuebersetzt.

MELDEQUELLEN = [WURZEL / "app" / "serve.py", *sorted((WURZEL / "app").glob("dienst_*.py")),
                WURZEL / "core" / "vorlagen.py",
                WURZEL / "core" / "vorlieben.py",
                WURZEL / "core" / "einstellungen.py",
                # Seit 0.9.61 mit eigenen Schluesseln statt `{grund}`
                WURZEL / "core" / "user_rules.py",
                # Seit 2.9.0: die zentralen Vorgaben der IT
                WURZEL / "core" / "vorgaben.py",
                # Seit 3.1.0: der abgebrochene Lauf
                WURZEL / "core" / "fortschritt.py",
                *DOKUMENTLESER]
gesetzt = set()
for datei in MELDEQUELLEN:
    roh = datei.read_text()
    # Eine Form, ueberall: `schluessel="..."` als Schluesselwort. Positionell
    # ginge auch und waere hier nicht auffindbar — deshalb nehmen
    # `fehler`, `warnung` und `Abgelehnt` den Namen ausdruecklich entgegen.
    gesetzt |= set(re.findall(r'schluessel="([a-z_]+)"', roh))
    # Die eine Antwort, die einen Fehler mit Kennung 200 traegt: die
    # kaputte Regeldatei in `GET /api/regeln`. Sie baut das Feld von Hand,
    # weil sie den Rohtext trotzdem mitliefert.
    gesetzt |= set(re.findall(r'"fehler_schluessel": "([a-z_]+)"', roh))
check(len(gesetzt) >= 40, f"zu wenige Schluessel gefunden: {len(gesetzt)}")

bloecke = re.findall(r"meldungen: \{(.*?)\n  \},", js, re.S)
check(len(bloecke) == 4, f"{len(bloecke)} Meldungstabellen statt vier")
for nr, block in enumerate(bloecke):
    da = set(re.findall(r"^\s+([a-z_]+):", block, re.M))
    fehlt = sorted(gesetzt - da)
    check(not fehlt, f"Sprachtabelle {nr + 1} ohne: {fehlt}")
    zuviel = sorted(da - gesetzt)
    check(not zuviel, f"Sprachtabelle {nr + 1} hat unbenutzte: {zuviel}")

# ⚠️ Und die PLATZHALTER muessen mitwandern. Ein Satz, der `{grund}` im
# Deutschen einsetzt und im Italienischen nicht, verliert genau die
# Auskunft, um derentwillen die Meldung existiert — lautlos, weil ein
# fehlender Platzhalter kein Fehler ist, sondern nur eine kuerzere Zeile.
if len(bloecke) == 4:
    felder = []
    for block in bloecke:
        felder.append({k: set(re.findall(r"\{([a-z_]+)\}", v)) for k, v in
                       re.findall(r"^\s+([a-z_]+): (.*),$", block, re.M)})
    for nr in range(1, 4):
        for k, wollte in felder[0].items():
            hat = felder[nr].get(k, set())
            check(hat == wollte,
                  f"Sprachtabelle {nr + 1}, {k}: Platzhalter "
                  f"{sorted(hat)} statt {sorted(wollte)}")
# ⚠️ KEIN ROHTEXT ALS BEGRUENDUNG. Bis 0.9.61 setzte der Server `str(e)`
# als `{grund}` in einen uebersetzten Satz: deutsch aus der Regelpruefung,
# englisch aus PyMuPDF samt temporaerem Pfad, in der Sprache von Windows
# aus dem Betriebssystem. Uebersetzbar ist nur, was einen Schluessel hat.
for datei in MELDEQUELLEN:
    roh = datei.read_text()
    check("grund=str(" not in roh,
          f"{datei.name} setzt den Text einer Ausnahme als Wert ein")
    # Mit Text, nicht der Programmausgang `raise SystemExit(main())`.
    check(not re.search(r"raise SystemExit\(\s*f?[\"']", roh),
          f"{datei.name} bricht ohne Schluessel ab — `Abbruch` nehmen")
check("{grund}" not in js, "eine Meldung setzt noch `{grund}` ein")

# Und am laufenden Server: die Begruendung kommt als eigener Schluessel,
# ein Fremdtext gar nicht.
r = c.put("/api/regeln", json={"yaml": "rules:\n  - id: x1\n    type: wordlist\n    words: [AG]\n"})
d = r.get_json()
check(r.status_code == 400 and d.get("fehler_schluessel") == "regel_woerter_kurz"
      and d.get("fehler_werte", {}).get("kurz") == "AG",
      f"zu kurzes Wort nicht mit eigenem Schluessel: {d}")
r = c.put("/api/regeln", json={"yaml": "rules: [\n"})
d = r.get_json()
check(d.get("fehler_schluessel") == "regeln_kein_yaml"
      and isinstance(d.get("fehler_werte", {}).get("zeile"), int),
      f"kaputtes YAML ohne Zeile: {d}")
import io as _io
r = c.post("/api/lesen", data={"datei": (_io.BytesIO(b"kein pdf"), "x.pdf")},
           content_type="multipart/form-data")
d = r.get_json()
check(d.get("fehler_schluessel") == "datei_unlesbar"
      and not d.get("fehler_werte"),
      f"kaputtes PDF traegt Fremdtext in die Oberflaeche: {d}")
# ⚠️ Und auch NICHT in `fehler`. Bis 1.0.1 blieb dort der Text der Bibliothek
# samt temporaerem Pfad stehen («fuer die Kommandozeile und die API»); bei der
# Docker-Fassung im Netz verriet das Serverpfade an jeden Aufrufer (CodeQL
# `py/stack-trace-exposure`). Geprueft am echten Aufruf, mit dem Temp-Ordner
# als Suchwort.
import tempfile as _tf_api
check(_tf_api.gettempdir() not in str(d.get("fehler", "")),
      f"die Antwort nennt einen temporaeren Pfad: {d.get('fehler')}")
check(str(d.get("fehler", "")) == "Datei nicht lesbar",
      f"die Antwort traegt mehr als den eigenen Satz: {d.get('fehler')!r}")
r = c.post("/api/lesen", data={"datei": (_io.BytesIO(b"PK\x03\x04kaputt"), "x.docx")},
           content_type="multipart/form-data")
d = r.get_json()
check(d.get("fehler_schluessel") == "docx_kaputt",
      f"kaputtes DOCX ohne eigenen Schluessel: {d}")
# Seit 2.10.0 (S14): die Bueroformate mit eigenem Schluessel und Format.
for _endung, _format in ((".xlsx", "Excel"), (".pptx", "PowerPoint"),
                         (".ods", "OpenDocument")):
    r = c.post("/api/lesen", data={"datei": (_io.BytesIO(b"PK\x03\x04kaputt"),
                                             "x" + _endung)},
               content_type="multipart/form-data")
    d = r.get_json()
    check(d.get("fehler_schluessel") == "buero_kaputt"
          and d.get("fehler_werte", {}).get("format") == _format,
          f"kaputtes {_endung} ohne eigenen Schluessel: {d}")
r = c.post("/api/lesen", data={"datei": (_io.BytesIO(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"
                                                     + b"\0" * 600), "alt.xls")},
           content_type="multipart/form-data")
d = r.get_json()
check(d.get("fehler_schluessel") == "buero_alt"
      and d.get("fehler_werte", {}).get("neu") == ".xlsx",
      f".xls ohne Hinweis auf .xlsx: {d}")
r = c.post("/api/lesen", data={"datei": (_io.BytesIO(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"
                                                     + b"\0" * 600), "alt.doc")},
           content_type="multipart/form-data")
check(r.get_json().get("fehler_schluessel") == "word_alt",
      f".doc kam ohne Hinweis auf .docx zurueck: {r.get_json()}")
import zipfile as _zf_api
_puffer = _io.BytesIO()
with _zf_api.ZipFile(_puffer, "w") as _z:
    _z.writestr("content.xml",
                '<office:document-content xmlns:office="urn:oasis:names:tc:'
                'opendocument:xmlns:office:1.0" xmlns:text="urn:oasis:names:tc:'
                'opendocument:xmlns:text:1.0"><office:body><office:text><text:p>'
                'Anna Beispiel</text:p></office:text></office:body>'
                '</office:document-content>')
r = c.post("/api/lesen", data={"datei": (_io.BytesIO(_puffer.getvalue()), "brief.odt")},
           content_type="multipart/form-data")
d = r.get_json()
check(r.status_code == 200 and "Anna Beispiel" in str(d.get("text", d)),
      f".odt kam nicht durch den Dienst: {r.status_code} {d}")

if not failures:
    print(f"   OK   {len(gesetzt)} Schluessel, vier Tabellen, "
          "Platzhalter gleich, kein Rohtext")

# ---------------------------------------------------------------------------
print("\n20. Der Einstellungsdialog schickt JEDES Feld zurueck")
# ⚠️ `PUT /api/einstellungen` prueft das GANZE Objekt und setzt fuer jedes
# fehlende Feld die Vorgabe ein. Laesst `sichereEinstellungen()` in
# `app/static/js/einstellungen.js` ein Feld aus, setzt jedes Schliessen des Dialogs diese
# Einstellung still zurueck — «die Einstellung greift nicht, und nach dem
# Neustart ist sie wieder weg».
#
# Deshalb steht die Pruefung gegen `VORGABE` und nicht gegen einzelne
# Namen: so faengt sie den NAECHSTEN neuen Schluessel mit.
from core.einstellungen import EIGENER_WEG as _EIGEN, VORGABE as _VORG
# Die Schnittstellenfelder (seit 2.10.0) gehen ueber `/api/schnittstelle`
# und ueberleben jedes PUT von selbst; das prueft `test_schnittstelle.py`
# Punkt 3. Sie stehen in EINER benannten Liste, nicht hier abgeschrieben.
_VORG = {_k: _v for _k, _v in _VORG.items() if _k not in _EIGEN}

_m_s = _re.search(r"async function sichereEinstellungen\(\) \{(.*?)\n  \}\);",
                  _js, _re.S)
check(_m_s is not None, "sichereEinstellungen() in app/static/js/einstellungen.js nicht gefunden")
# ⚠️ NICHT nur zeilenanfangs. `port` steht mitten in einer Zeile —
# `...(portFeld() ? { port: portFeld() } : {})`, weil ein leeres Feld das
# Feld absichtlich weglaesst und den Server seine eigene Vorgabe setzen
# laesst. Kommentarzeilen fliegen vorher raus, sonst zaehlt ein «heisst:»
# im Satz als Feldname.
_rumpf_s = _re.sub(r"//[^\n]*", "", _m_s.group(1)) if _m_s else ""
_gesendet = set(_re.findall(r"\b([a-z_]+):", _rumpf_s))
_fehlt = set(_VORG) - _gesendet
check(not _fehlt,
      f"sichereEinstellungen() schickt {sorted(_fehlt)} nicht mit — "
      "der Server setzt das Feld beim Schliessen des Dialogs auf die Vorgabe")

# ⚠️ Ein Stand, der sich in JEDEM Feld von der Vorgabe unterscheidet.
# Die Gleichheit der Schluessel ist mitgeprueft: wer `VORGABE` erweitert,
# muss hier einen abweichenden Wert nachtragen, sonst bricht die Wache —
# und genau das ist der Zweck. Ein `dict`, das stillschweigend altert,
# waere der zwoelfte Verwalter dieses Projekts.
_abweichend = {"adresse": "127.0.0.2", "port": 9001, "eigenes_fenster": False,
               "dienst": "eigen", "schriftgroesse": 125, "schriftart": "serif",
               "sprache": "it", "tray": False,
               "fenstermodus": "voll", "thema": "dunkel",
               "marken": ["beispiel", "willkommen"], "dokument_tags": False,
               "dienste": [{"id": "eigen", "name": "Eigene KI",
                            "url": "https://ki.example.ch"}]}
check(set(_abweichend) == set(_VORG),
      f"die Probe kennt {sorted(set(_abweichend) ^ set(_VORG))} nicht wie "
      "die Vorgabe")
for _k in set(_abweichend) & set(_VORG):
    check(_abweichend[_k] != _VORG[_k],
          f"«{_k}» steht in der Probe auf dem Vorgabewert und beweist nichts")

check(c.put("/api/einstellungen", json=_abweichend).status_code == 200,
      "der abweichende Stand liess sich nicht schreiben")
# Und jetzt genau das, was der Dialog beim Schliessen schickt.
_nach = c.put("/api/einstellungen",
              json={_k: _abweichend[_k] for _k in _gesendet
                    if _k in _abweichend}).get_json()
for _k in _VORG:
    check(_nach.get(_k) == _abweichend[_k],
          f"«{_k}» hat das Schliessen des Einstellungsdialogs nicht "
          f"ueberlebt: {_nach.get(_k)!r} statt {_abweichend[_k]!r}")
if not failures:
    print(f"   OK   {len(_VORG)} Felder, keines faellt auf die Vorgabe")


print("21. Jede Wahlliste hat EINEN Verwalter")
# ⚠️⚠️ WAHLLISTEN MIT MEHREREN VERWALTERN. `THEMEN` und `SCHRIFTEN` stehen
# in `app/static/js/einstellungen.js`, in `core/einstellungen.py` und in `index.html`. Ein
# Wert, der an einer Stelle fehlt, ist ein Knopf ohne Wirkung oder eine
# Einstellung, die der Server ablehnt.
#
# Geprueft wird die BEZIEHUNG, nicht der Wert: keine abgeschriebene
# Aufzaehlung hier, sondern der Vergleich der Verwalter gegeneinander.
# Eine Wache, die eine Liste festnagelt, verbietet die richtige Aenderung
# mit.
from core import einstellungen as _E

# ⚠️ NACH DER SACHE FRAGEN, NICHT NACH DER BAUFORM. Gefragt wird: WELCHE
# WERTE bietet die Oberflaeche an dieser Kennung an — gleich ob als
# `value=` in Optionen oder als `data-thema=` an Knoepfen. Eine Suche nach
# `<select id="…">` wuerde rot, sobald aus der Auswahl eine Knopfreihe
# wird, ohne dass etwas kaputt ist.
def _angeboten(kennung: str) -> tuple:
    _i = _html.find('id="' + kennung + '"')
    if _i < 0:
        return ()
    _auf = _html.rfind("<", 0, _i)
    _tag = _html[_auf:_auf + 40].split()[0].lstrip("<")
    _zu = _html.find("</" + _tag + ">", _i)
    _block = _html[_i:_zu if _zu > 0 else _i + 900]
    return tuple(_re.findall(r'(?:value|data-thema)="([a-z]+)"', _block))

for _name, _select, _jsmuster in [
        ("THEMEN", "einst-thema", r"const THEMEN = \[([^\]]*)\]"),
        ("SCHRIFTEN", "einst-schriftart", r"const SCHRIFTEN = \{([^}]*)\}")]:
    _quelle = tuple(getattr(_E, _name))

    _im_html = _angeboten(_select)
    check(_im_html, f"die Oberflaeche bietet unter «{_select}» gar nichts an")
    check(set(_im_html) == set(_quelle),
          f"{_select} bietet {_im_html}, der Server nimmt {_quelle}")

    _m = _re.search(_jsmuster, _js, _re.S)
    check(_m is not None, f"kein {_name} in app/static/js/einstellungen.js")
    # ⚠️ Zwei Schreibweisen: `THEMEN` ist eine Liste aus Zeichenketten,
    # `SCHRIFTEN` ein Objekt — dort stehen die Namen als SCHLUESSEL, ohne
    # Anfuehrung. Beides einsammeln, sonst prueft die Wache bei einem der
    # zwei ins Leere und meldet dabei nichts.
    _im_js = tuple(_re.findall(r'"([a-z]+)"', _m.group(1))
                   or _re.findall(r'(?m)^\s*([a-z]+)\s*:', _m.group(1))) \
        if _m else ()
    check(set(_im_js) == set(_quelle),
          f"app/static/js/ kennt fuer {_name} {_im_js}, der Server nimmt "
          f"{_quelle}")

# ⚠️ `FENSTERMODI` hatte zwar eine Wache — sie nagelte aber den WERT fest
# (`== ("voll", "widget")`), statt die Verwalter zu vergleichen. Damit
# haette eine Umbenennung sie rot gemacht, eine Abweichung zwischen
# Server und Oberflaeche aber NICHT. Hier die Beziehung.
_modi = tuple(_E.FENSTERMODI)
for _m in _modi:
    check(f'"{_m}"' in _js,
          f"die Oberflaeche kennt den Fenstermodus «{_m}» nicht")

# ⚠️ Und die Gegenrichtung: `THEMEN` darf nicht in `app/serve.py` ein
# drittes Mal stehen. Der Endpunkt liest die Liste, er kopiert sie nicht.
_serve = "\n".join(_p.read_text(encoding="utf-8") for _p in [WURZEL / "app" / "serve.py", *sorted((WURZEL / "app").glob("dienst_*.py"))])
check('"automatisch"' not in _serve,
      "serve.py schreibt die Themenliste ein zweites Mal aus")
# Eine abgeloeste Schrift in einer alten Einstellungsdatei wird umgesetzt,
# nicht abgewiesen: abgewiesen fiele `lade()` auf die GANZE Vorgabe zurueck,
# und Dienste, Port und Sprache waeren mit weg.
try:
    # Dazu `schrift_ueberall`, das es bis 2.0 gab: wird uebergangen.
    _alt = _E.pruefe({**_E.VORGABE, "schriftart": "sans", "sprache": "fr",
                      "schrift_ueberall": True})
except _E.Abgelehnt:
    _alt = {}
check(_alt.get("schriftart") == "werk" and _alt.get("sprache") == "fr",
      "alte Schrift «sans» wird abgewiesen statt umgesetzt — lade() verwirft "
      "dann alle Einstellungen")
if not failures:
    print(f"   OK   {len(_E.THEMEN)}+{len(_E.SCHRIFTEN)}+{len(_modi)} "
          "Eintraege, je ein Verwalter")


print("21b. Die Hilfe hat in allen vier Sprachen denselben Bau")
# ⚠️⚠️ Die Zusage «es wird nichts nachgeladen» gilt fuer den BETRIEB — die
# schlanken Pakete holen das Modell einmal beim ersten Start. Der Satz
# steht in `seiten.js` VIERMAL, einmal je Sprache, ausgeschrieben.
#
# ⚠️ Das ist die gefaehrlichste Sorte Doppelfuehrung. Ein vergessener
# Schluessel faellt auf (Punkt 18 und 19 zaehlen sie); vergessene PROSA
# faellt niemandem auf, weil in der anderen Sprache ja etwas dasteht. Es
# stuende nur etwas Falsches da — ueber den Umgang mit Personendaten,
# gegenueber jemandem, der die deutsche Fassung nie zu Gesicht bekommt.
#
# ⚠️ Geprueft wird der BAU und nicht der Wortlaut. Gleich viele Absaetze
# und gleich viele Ueberschriften heisst: wer einen Absatz ergaenzt, hat
# ihn in allen vier ergaenzt oder faellt hier auf.
_roh = (WURZEL / "app" / "static" / "seiten.js").read_text(encoding="utf-8")
_bau = {}
for _spr in ("DE", "FR", "IT", "EN"):
    _start = _roh.find(f"const HILFE_{_spr} = [")
    check(_start != -1, f"HILFE_{_spr} fehlt in seiten.js")
    if _start == -1:
        continue
    _naechst = _roh.find("\nconst ", _start + 10)
    _teil = _roh[_start:_naechst if _naechst != -1 else len(_roh)]
    _bau[_spr] = (_teil.count('["p",') + _teil.count('["p", ['),
                  _teil.count('["h",'))
_werte = set(_bau.values())
check(len(_werte) <= 1,
      f"die vier Hilfetexte sind verschieden gebaut: {_bau} — "
      f"(Absaetze, Ueberschriften). Wer eine Sprache aendert, aendert "
      f"alle vier, sonst steht in dreien etwas Ueberholtes")
if not failures and _bau:
    _a, _u = next(iter(_werte))
    print(f"   OK   4 Sprachen, je {_a} Abs\u00e4tze und {_u} \u00dcberschriften")

print("21c. Die Anwendertexte siezen — in JEDER Sprache")
# ⚠️⚠️ DIE OBERFLAECHE SIEZT: de «Sie», fr «vous» (Englisch kennt den
# Unterschied nicht). ITALIENISCH WEDER «tu» NOCH «Lei» (Anwender
# 18.12.2026: «so redet niemand», «einfach nicht duzen»): Aufforderungen
# in der Grundform («Incollare il testo»), sonst unpersoenlich («si
# copia», «il dispositivo»). Entscheid vom
# 6.12.2026, specs/14_regeln.md; bis 2.7.0 galt das Gegenteil, und diese
# Wache verlangte die Du-Form.
#
# ⚠️ Warum das keine Geschmacksfrage ist: das Werkzeug richtet sich an
# Fachleute in Verwaltung, Kanzlei und Praxis. Siezt der Modell-Dialog
# und duzt die Hilfe zwei Klicks spaeter, liest es sich wie aus zwei
# Haenden. Bei einem, das um Vertrauen im Umgang mit Personendaten
# bittet, ist der Ton kein Beiwerk.
#
# ⚠️ Geprueft wird nur INNERHALB von Zeichenketten (und in index.html der
# ganze Text): in `kontext.js` heisst eine Variable `tu`.
#
# Ausgenommen bleibt der Beispielbrief `BEISPIEL` in `grund.js`: er ist
# ein Dokument, das durch das Werkzeug laeuft, nicht die Anrede des
# Anwenders. Der Beispiel-Prompt «Beantworte diese E-Mail …» ist ein
# Befehl des Anwenders an die KI und faellt durch kein Muster.
import re as _r5

_DUFORM = {
    "de": _r5.compile(r"\b(du|dich|dir|dein|deine[nmrs]?)\b", _r5.I),
    "fr": _r5.compile(r"\b(tu|toi|ton|tes)\b|\bt’|\bs’il te\b", _r5.I),
    "it": _r5.compile(r"\b(tuo|tua|tuoi|tue)\b"),
    # Die Mehrzahl-Hoeflichkeit gilt nicht: bis 1.0.0 stand im Impressum
    # der App «i vostri documenti … spetta a voi», unbemerkt.
    "it-voi": _r5.compile(r"\b(voi|vostr[aeio])\b", _r5.I),
    # Die Hoeflichkeitsform mit grossem Anfangsbuchstaben und die
    # Befehlsformen, die bis test.46 in den Beschriftungen, seiten.js und im
    # Startfenster standen. Kleingeschrieben «sua» (ihr/sein) bleibt frei.
    "it-lei": _r5.compile(
        r"\b(Lei|Suo|Sua|Suoi|Sue)\b|\b(?:[Ii]ncolli|[Tt]rascini|[Ss]celga|[Cc]licchi|"
        r"[Cc]ontrolli|[Vv]erifichi|[Rr]iprovi|[Ii]nserisca|[Ss]alvi|[Ss]carichi|"
        r"[Dd]escriva|[Mm]ascheri|[Rr]iavvii|[Rr]ilegga|[Rr]inomini|[Pp]rovi|[Ll]egga)\b"),
}
_ZEICHENKETTE = _r5.compile(r'"((?:[^"\\\n]|\\.)*)"')


def _ohne_beispiel(text: str) -> str:
    """Den Beispielbrief herausschneiden. Er ist ein Dokument."""
    i = text.find("const BEISPIEL = {")
    if i == -1:
        return text
    j = text.find("\nconst ", i + 10)
    return text[:i] + text[j if j != -1 else len(text):]


# ⚠️⚠️ IN `fenster.py` NUR `START_SAETZE`. Dort steht der gesamte deutsche
# Anwendertext dieser Datei; die `print()`-Meldungen daneben gehen ins
# Terminal, nicht in die Oberflaeche.
def _nur_saetze(text: str) -> str:
    i = text.find("START_SAETZE = {")
    if i == -1:
        return ""
    j = text.find("\n\n\ndef ", i)
    return text[i:j if j != -1 else len(text)]


# ⚠️ Die Muster gelten je SPRACHBLOCK: das franzoesische «du» (de + le)
# ist kein deutsches. Ein Block beginnt mit `const I18N_DE` (texte_de.js),
# `"de": {` (fenster_start.py) oder `const HILFE_DE` (seiten.js);
# index.html traegt die deutsche Grundfassung. Ausserhalb eines Blocks
# gelten alle Muster.
_BLOCK = _r5.compile(r'^\s*(?:"?(de|fr|it|en)"?\s*:\s*\{|const \w+_(DE|FR|IT|EN)\b)')
# ⚠️ Bis 2.7.0 stand hier `app/fenster.py` — die Saetze waren aber
# laengst nach `fenster_start.py` umgezogen. Die Wache pruefte dort
# einen leeren Ausschnitt und meldete OK; der Willkommensdialog des
# Startfensters duzte unbemerkt weiter.
_geduzt = []
_geprueft = 0
for _d in (*(str(_p.relative_to(WURZEL)) for _p in js_dateien()),
           "app/static/seiten.js", "app/static/index.html",
           "app/fenster_start.py"):
    _roh = (WURZEL / _d).read_text(encoding="utf-8")
    _roh = _nur_saetze(_roh) if _d.endswith(".py") else _ohne_beispiel(_roh)
    check(bool(_roh.strip()), f"{_d}: nichts zu pruefen gefunden — ist der "
          f"Anwendertext umgezogen?")
    _sprache = "de" if _d.endswith(".html") else None
    for _nr, _z in enumerate(_roh.splitlines(), 1):
        _b = _BLOCK.match(_z)
        if _b:
            _sprache = (_b.group(1) or _b.group(2)).lower()
        if _z.strip().startswith(("*", "//", "#", "/*", "<!--")):
            continue
        _teile = ([_z] if _d.endswith(".html")
                  else [m.group(1) for m in _ZEICHENKETTE.finditer(_z)])
        for _t in _teile:
            _geprueft += 1
            for _spr, _muster in _DUFORM.items():
                if _sprache and not _spr.startswith(_sprache):
                    continue
                for _m in _muster.finditer(_t):
                    _geduzt.append(f"{_d}:{_nr} [{_spr}] {_m.group(0)!r}")
# ⚠️ Italienische Knoepfe und Menuepunkte im INFINITIV («Segnalare un
# problema», «Scaricare»), wie fr «Signaler» und de «Kopieren». Die
# Befehlsform «Segnala», «Scarica» ist die Du-Form und fiel durch die
# Pronomen-Muster (Anwender 6.12.2026, Bildschirmfoto des Menues).
# «Salva con nome» ist der Menuepunkt von Outlook und bleibt, wie er dort heisst.
_IMPERATIV_IT = _r5.compile(
    r'^(Aggiungi|Annulla|Applica|Apri|Carica|Cerca|Chiudi|Conferma|Continua|'
    r'Copia|Elimina|Incolla|Ingrandisci|Modifica|Prova|Riduci|Rimuovi|'
    r'Riprendi|Ripristina|Salva|Scarica|Segnala|Svuota|Taglia|Togli|'
    r'Verifica|Maschera|Riprova|Riavvia|Scegli|Usa|Trascina|Attiva|Disattiva)\b')
# Seit 2.10.0 auch mitten im Satz: nach «e» («Salvare e chiudi») und mit
# angehaengtem Pronomen («Aprilo … salvalo»). Beide standen unbemerkt in
# den Beschriftungen, weil das Muster oben nur den Anfang einer Zeichenkette sah.
_STAMM_IT = (r'(?:aggiungi|annulla|applica|apri|attiva|carica|cerca|chiudi|conferma|'
             r'controlla|copia|disattiva|elimina|incolla|modifica|prova|rimuovi|'
             r'riprova|riavvia|salva|scarica|scegli|svuota|togli|usa|trascina)')
_IMPERATIV_IT_INNEN = _r5.compile(
    rf'\b(?:e|poi|quindi) {_STAMM_IT}\b(?! con nome)|\b{_STAMM_IT}(?:lo|la|li|le|ne)\b',
    _r5.IGNORECASE)
for _d in ("app/static/js/texte_it.js", "app/fenster_start.py"):
    _roh = (WURZEL / _d).read_text(encoding="utf-8")
    _sprache = None
    for _nr, _z in enumerate(_roh.splitlines(), 1):
        _b = _BLOCK.match(_z)
        if _b:
            _sprache = (_b.group(1) or _b.group(2)).lower()
        if _sprache != "it":
            continue
        for _m in _ZEICHENKETTE.finditer(_z):
            for _t in [_m.group(1)] + _r5.findall(r"«([^»]+)»", _m.group(1)):
                if _IMPERATIV_IT.match(_t) and not _t.startswith("Salva con nome"):
                    _geduzt.append(f"{_d}:{_nr} [it-Befehl] {_t[:30]!r}")
                for _mi in _IMPERATIV_IT_INNEN.finditer(_t):
                    _geduzt.append(f"{_d}:{_nr} [it-Befehl] {_mi.group(0)!r}")
check(not _geduzt,
      f"Anwendertext duzt: {'; '.join(_geduzt[:8])} — entschieden ist "
      f"durchgehend siezen (Sie, vous; italienisch Grundform, weder tu noch Lei), und eine halb geduzte "
      f"Oberflaeche liest sich wie aus zwei Haenden")
if not failures:
    print(f"   OK   {_geprueft} Zeichenketten, keine Du-Form "
          f"(Beispielbrief ausgenommen)")

print("22. Die Hilfe nennt keine Formate, die der Server ablehnt")
# ⚠️⚠️ Die Formatliste steht in `core/dokumente/gemeinsam.py` (`ALLE`) — und ein
# zweites Mal in `app/static/seiten.js`, ausgeschrieben, in VIER Sprachen.
# Vier weitere Verwalter.
#
# ⚠️ Warum das kein Schoenheitsfehler ist: die Hilfe ist das, worauf sich
# der Anwender verlaesst, wenn ihm eine Datei abgewiesen wird — steht dort
# ein Format, das der Server nicht nimmt, sucht er den Fehler bei sich.
#
# ⚠️ Geprueft wird die BEZIEHUNG, nicht eine abgeschriebene Liste, und in
# BEIDE Richtungen. `.log`, `.text` und die endungslose Datei bleiben
# ungenannt — sie sind Aliasse desselben Textwegs, den `txt` schon
# vertritt. Deshalb verlangt die Wache nicht jede Endung, sondern JEDEN
# LESEWEG: ein Weg, den die Hilfe verschweigt, ist ein Weg, von dem
# niemand weiss.
import dokumente as _dok

_seiten_roh = (WURZEL / "app" / "static" / "seiten.js").read_text(
    encoding="utf-8")
_erlaubt = {e.lstrip(".") for e in _dok.ALLE if e}

# ⚠️ ERST DIE ZEICHENKETTEN ZUSAMMENSETZEN. Die Aufzaehlung ist im
# Quelltext ueber `"…" + "…"` umgebrochen, und die Umbruchstelle liegt in
# jeder Sprache woanders.
#
# ⚠️ Verlangt sind genau vier Fassungen, keine untere Schranke: eine Wache
# mit «3+ erwartet» uebersaehe genau den Fall, fuer den sie da ist — dass
# eine Sprache fehlt.
_seiten = _re.sub(r'"\s*\+\s*"', "", _seiten_roh)

_zeilen = _re.findall(r"txt, md, csv, json, ([a-z, ]+?)\)?\.", _seiten)
check(len(_zeilen) == 4,
      f"{len(_zeilen)} Formatzeilen in seiten.js, genau vier erwartet — "
      "eine Sprache nennt andere Formate oder gar keine")

# ⚠️ Alles, was irgendwo in `seiten.js` wie eine Endungsaufzaehlung
# aussieht, gegen den Server halten.
_genannt = set()
for _m in _re.finditer(r"\b((?:txt|md|csv|json|eml|msg|mbox|pdf|docx|doc|"
                       r"rtf|odt|xlsx|png)(?:, ?[a-z0-9]+)*)\b", _seiten):
    for _e in _m.group(1).split(","):
        _genannt.add(_e.strip())
_zuviel = sorted(_genannt - _erlaubt)
check(not _zuviel,
      f"die Hilfe nennt {_zuviel} — der Server weist sie ab, und der "
      "Anwender sucht den Fehler bei sich")

# Und jeder Leseweg kommt vor. Ein Weg, den die Hilfe verschweigt, ist
# ein Weg, von dem niemand weiss.
for _weg, _vertreter in [("Text", {"txt", "md", "csv", "json"}),
                         ("Mail", {"eml", "msg", "mbox"}),
                         ("PDF", {"pdf"}),
                         ("DOCX", {"docx"}),
                         # Seit 3.0.0: Bilder und die uebrigen Bueroformate.
                         ("Bild", {"png", "jpg", "jpeg"}),
                         ("Buero", {"xlsx", "pptx", "odt"}),
                         ("Vorlage", {"dotx", "potx", "xltx", "ott"})]:
    check(_vertreter & _genannt,
          f"die Hilfe verschweigt den Leseweg «{_weg}» ganz")

# ⚠️ Und die vier Sprachen nennen DIESELBEN Formate. Eine franzoesische
# Hilfe, die ein Format weniger kennt, ist derselbe Fehler wie eine
# deutsche Beschriftung unter italienischer Oberflaeche.
_pro_sprache = [set(z.replace(" ", "").split(",")) for z in _zeilen]
# Seit 3.5.0 nennt die Uebersicht «Welche Dateien gehen, hin und zurueck» jede
# Endung, in jeder Sprache (`.text` ist dasselbe wie `.txt`).
_hilfen = _re.split(r"const HILFE_[A-Z]{2} =", _seiten)[1:5]
for _nr, _h in enumerate(_hilfen):
    _fehlt = sorted(e for e in _erlaubt - {"text"} if not _re.search(rf"[ ,]{e}[,.]", _h))
    check(not _fehlt, f"Hilfe {_nr + 1} nennt nicht: {_fehlt}")
check(all(x == _pro_sprache[0] for x in _pro_sprache),
      f"die Sprachfassungen nennen verschiedene Formate: {_pro_sprache}")
if not failures:
    print(f"   OK   {len(_genannt)} Formate, {len(_zeilen)} Sprachen, "
          "alle Lesewege")


print("\n23. Nach Updates suchen: eine feste Adresse, nur die Nummer, nur auf POST")
# ⚠️ Die zweite Tuer nach aussen. Geprueft wird, was sie eng haelt — ohne
# Netz: `NEUESTE_HOLEN` ersetzt den Abruf.
from core import neueste as _neu
import json as _json21
_gefragt = []


def _holen21(antwort):
    def holen(adresse):
        _gefragt.append(adresse)
        if isinstance(antwort, Exception):
            raise antwort
        return antwort
    return holen


def _frage21(antwort, **kw):
    app.config["NEUESTE_HOLEN"] = _holen21(antwort)
    try:
        return c.post("/api/neueste", **kw)
    finally:
        app.config.pop("NEUESTE_HOLEN", None)


_r = _frage21(_json21.dumps({"tag_name": "v999.0.0",
                             "html_url": "https://boese.example/"}).encode())
_d = _r.get_json() or {}
check(_r.status_code == 200 and _d.get("neueste") == "999.0.0"
      and _d.get("neuer") is True,
      f"neuere Fassung nicht erkannt: {_r.status_code} {_d}")
check("boese" not in _r.get_data(as_text=True),
      "die Antwort reicht eine Adresse von GitHub weiter")
from app.serve import VERSION as _V21
_r = _frage21(_json21.dumps({"tag_name": "v" + _V21}).encode())
_d = _r.get_json() or {}
check(_r.status_code == 200 and _d.get("neuer") is False
      and _d.get("aktuell") == _V21,
      f"gleiche Fassung gilt als neuer: {_d}")
_r = _frage21(_json21.dumps({"tag_name": "v0.0.1"}).encode())
check((_r.get_json() or {}).get("neuer") is False,
      "eine AELTERE Fassung gilt als neuer")
_r = _frage21(OSError("kein Netz"))
check(_r.status_code == 503 and (_r.get_json() or {}).get(
          "fehler_schluessel") == "neueste_nicht_erreichbar",
      f"ohne Netz kein 503 mit Schluessel: {_r.status_code}")
for _roh in (b"<html>", _json21.dumps({"tag_name": "neueste"}).encode(),
             _json21.dumps(["v1.2.3"]).encode(),
             b"x" * (_neu.HOECHSTENS + 2)):
    _r = _frage21(_roh)
    check(_r.status_code == 502 and (_r.get_json() or {}).get(
              "fehler_schluessel") == "neueste_unlesbar",
          f"unlesbare Antwort {_roh[:20]!r} nicht abgewiesen: {_r.status_code}")
# Die Anfrage kann KEINE Adresse vorgeben.
_gefragt.clear()
_frage21(b'{"tag_name": "v1.0.0"}',
         json={"adresse": "http://169.254.169.254/", "url": "http://x/"})
check(_gefragt == [_neu.ADRESSE],
      f"gefragt wurde nicht die feste Adresse: {_gefragt}")
check(_neu.ADRESSE.startswith("https://api.github.com/repos/"),
      f"feste Adresse unerwartet: {_neu.ADRESSE}")
# GET loest nichts aus (kein <img> einer fremden Seite).
_gefragt.clear()
app.config["NEUESTE_HOLEN"] = _holen21(b'{"tag_name": "v1.0.0"}')
_r = c.get("/api/neueste")
app.config.pop("NEUESTE_HOLEN", None)
check(_r.status_code == 405 and not _gefragt,
      f"GET /api/neueste antwortet {_r.status_code}, gefragt: {_gefragt}")
# Der Menueeintrag zeigt auf DASSELBE Repository.
_adr = _json21.loads((WURZEL / "app" / "static" / "adressen.json")
                     .read_text(encoding="utf-8"))
_ein = [e for e in _adr["eintraege"] if e.get("aktion") == "neueste"]
check(len(_ein) == 1 and _ein[0].get("url", "").startswith(
          f"https://github.com/{_neu.REPO}/releases"),
      f"adressen.json: Eintrag «neueste» fehlt oder zeigt woanders hin: {_ein}")
# Die Oberflaeche bleibt bei Loopback.
_csp = c.get("/").headers.get("Content-Security-Policy", "")
check("github" not in _csp, f"die CSP oeffnet GitHub fuer das Fenster: {_csp}")
if not failures:
    print("   OK   neuer/gleich/aelter, 503 und 502 mit Schluessel, feste "
          "Adresse, kein GET, CSP unveraendert")


print("\n24. Jeder Endpunkt des Servers steht im Vertrag")
# Gefunden beim Bau von `/api/neueste`: der Vertrag haette einen neuen
# Endpunkt nicht vermisst. Jetzt geht es umgekehrt — vom Server zum Text.
_routen = sorted({r.rule for r in app.url_map.iter_rules()
                  if r.rule.startswith("/api/")})
_fehlt22 = [r for r in _routen if f"/api/{r[5:]}`" not in _vertrag
            and f"{r}`" not in _vertrag]
check(not _fehlt22, f"nicht in API_OBERFLAECHE.md: {_fehlt22}")
if not failures:
    print(f"   OK   {len(_routen)} Endpunkte, alle beschrieben")


print("\n25. MASCHERA_WIRT=* meldet sich laut, auf allen drei Startwegen")
# Sicherheitspruefung 16.10.2026 (E6). Fehlt die Variable, gab es schon eine
# Warnung — schaltete `*` die Pruefung ganz ab, sagte niemand etwas.
import os
from app.serve import wirt_warnung as _ww
_alt25 = os.environ.get("MASCHERA_WIRT")
os.environ["MASCHERA_WIRT"] = "*"
check(bool(_ww()) and "AUS" in _ww(), "MASCHERA_WIRT=* warnt nicht")
os.environ["MASCHERA_WIRT"] = "maschera.example"
check(_ww() is None, "ein benannter Wirt loest die Warnung aus")
os.environ.pop("MASCHERA_WIRT", None)
check(_ww() is None, "ohne Variable warnt wirt_warnung (dafuer gibt es die andere)")
if _alt25 is not None:
    os.environ["MASCHERA_WIRT"] = _alt25
# Seit 2.7.0 am Verhalten: die Einstiege werden gestartet, und die Warnung
# muss in ihrer Ausgabe stehen (`tests/start_probe.py`). wsgi ebenso, ueber
# einen Import mit derselben Umgebung.
from start_probe import starte as _starte25
for _start in ("app/oberflaeche.py", "app/serve.py"):
    _aus25, _ = _starte25(_start, {"MASCHERA_WIRT": "*"})
    check("http://" in _aus25 and "AUS" in _aus25,
          f"{_start} gibt die Warnung nicht aus: {_aus25[-300:]!r}")
import subprocess as _sp25
_w25 = _sp25.run([sys.executable, "-c", "import app.wsgi"], cwd=WURZEL,
                 env={**{k: v for k, v in os.environ.items() if not k.startswith("MASCHERA_")},
                      "MASCHERA_OHNE_MODELL": "1", "MASCHERA_WIRT": "*"},
                 capture_output=True, text=True, timeout=120)
check(_w25.returncode == 0 and "AUS" in _w25.stderr,
      f"app/wsgi.py gibt die Warnung nicht aus: {_w25.stderr[-300:]!r}")
if not failures:
    print("   OK   * warnt, benannt und leer nicht; app, serve, wsgi geben sie aus")


print("\n26. Der Name einer hochgeladenen Datei wird nie zum Pfad")
# E7: unter Windows sind `con.txt` und `aux.pdf` Geraete. Die temporaere Kopie
# heisst deshalb immer `eingabe.<endung>`.
import io as _io26
_q26 = "\n".join(_p.read_text(encoding="utf-8") for _p in [WURZEL / "app" / "serve.py", *sorted((WURZEL / "app").glob("dienst_*.py"))])
# Seit 2.9.0 (O8-G5) gibt es keine temporaere Kopie mehr; der Name in
# Meldungen ist weiter fest.
_qm26 = (WURZEL / "app" / "dienst_maskieren.py").read_text(encoding="utf-8")
check('lies_daten(datei.read(), "eingabe" + endung)' in _qm26
      and "datei.save(" not in _qm26 and "tempfile" not in _qm26,
      "der Dienst legt das Dokument wieder auf die Platte oder nennt es beim Namen des Anwenders")
for _n26 in ("con.txt", "AUX.txt", "nul.eml"):
    _r26 = c.post("/api/lesen", data={"datei": (_io26.BytesIO(
        "Sehr geehrte Frau Muster".encode()), _n26)},
        content_type="multipart/form-data")
    check(_r26.status_code == 200, f"{_n26}: {_r26.status_code}")
if not failures:
    print("   OK   fester Name eingabe.<endung>; con.txt, AUX.txt, nul.eml lesbar")



print("\n27. Ohne Dienst wird nicht gespeichert — aber eine alte Datei laedt")
# Issue #11: alle Dienste entfernt, gespeichert, «es passiert nichts». Der
# Server weist eine leere Liste beim SPEICHERN ab, mit Schluessel, damit die
# Oberflaeche die Meldung bei den Diensten zeigt. Beim LADEN nicht: eine
# Datei, die eine fruehere Fassung mit leerer Liste geschrieben hat, fiele sonst ganz auf die
# Vorgabe zurueck, samt Schrift und Thema.
_r27 = c.put("/api/einstellungen", json={**gut, "dienste": []})
check(_r27.status_code == 400, f"leere Dienstliste gespeichert: {_r27.status_code}")
check((_r27.get_json() or {}).get("fehler_schluessel") == "dienste_leer",
      f"falscher Schluessel: {(_r27.get_json() or {}).get('fehler_schluessel')}")
import json as _json27
_alt27 = einstellungen.pfad().read_text(encoding="utf-8") \
    if einstellungen.pfad().exists() else None
einstellungen.pfad().write_text(_json27.dumps(
    {**gut, "dienste": [], "schriftgroesse": 125}), encoding="utf-8")
_l27 = einstellungen.lade()
check(_l27["schriftgroesse"] == 125,
      "eine alte Datei mit leerer Dienstliste verliert beim Laden die Schrift")
if _alt27 is None:
    einstellungen.pfad().unlink()
else:
    einstellungen.pfad().write_text(_alt27, encoding="utf-8")
if not failures:
    print("   OK   PUT [] -> 400 dienste_leer; lade() behaelt die uebrigen Werte")


print("\n28. Eine Testfassung liegt VOR der gleichnamigen fertigen")
# Teststufe (18.10.2026): wer `3.1.4-test.2` faehrt, soll `3.1.4` angeboten
# bekommen, aber nicht `2.9.9`.
from core import neueste as _n28
for _neu28, _alt28, _soll28 in (("3.1.4", "3.1.4-test.2", True),
                                ("2.9.9", "3.1.4-test.2", False),
                                ("3.1.4-test.2", "3.1.4-test.2", False),
                                ("3.1.4-test.2", "3.1.4", False),
                                ("3.1.5", "3.1.4", True)):
    check(_n28.ist_neuer(_neu28, _alt28) is _soll28,
          f"ist_neuer({_neu28!r}, {_alt28!r}) ist nicht {_soll28}")
check(_n28.nachsehen(lambda _a: b'{"tag_name": "v3.1.4-test.2"}')
      == "3.1.4-test.2", "der Vorabteil geht beim Lesen verloren")
if not failures:
    print("   OK   Vorabfassung vor fertiger, Vorabteil bleibt erhalten")


print("\n29. Das GitHub-Abfragelimit heisst nicht «nicht erreichbar»")
# Gemessen am 17.10.2026: 0 von 60 Abfragen, GitHub antwortet 403 mit
# `X-RateLimit-Remaining: 0`, und die App sagte «nicht erreichbar» — bei
# laufendem Netz.
import urllib.error as _ue29
def _wirft29(code, rest):
    def holen(_a):
        raise _ue29.HTTPError(_n28.ADRESSE, code, "x",
                              {"X-RateLimit-Remaining": rest} if rest is not None else {}, None)
    return holen
for _code29, _rest29, _soll29 in ((403, "0", "neueste_begrenzt"),
                                  (429, None, "neueste_begrenzt"),
                                  (403, None, "neueste_nicht_erreichbar"),
                                  (500, None, "neueste_nicht_erreichbar")):
    app.config["NEUESTE_HOLEN"] = _wirft29(_code29, _rest29)
    _r29 = c.post("/api/neueste")
    check(_r29.status_code == 503
          and (_r29.get_json() or {}).get("fehler_schluessel") == _soll29,
          f"HTTP {_code29} (Rest {_rest29}): {_r29.status_code} "
          f"{(_r29.get_json() or {}).get('fehler_schluessel')} statt {_soll29}")
app.config.pop("NEUESTE_HOLEN", None)
if not failures:
    print("   OK   403 mit Rest 0 und 429 → begrenzt; anderes 403/500 → nicht erreichbar")

print("30. Jedes Feld einer echten Antwort steht im Vertrag")
# Ein neues Feld ohne Eintrag ist ein Vertrag, der hinterherlaeuft. Nicht das
# Beispiel wird verglichen, sondern das, was der Dienst wirklich antwortet.
_v30 = (WURZEL / "specs" / "07_api.md").read_text(encoding="utf-8")


def _abschnitt(kopf):
    t = _v30.split(kopf, 1)
    check(len(t) == 2, f"07_api.md: Abschnitt {kopf} fehlt")
    return t[-1].split("\n### ", 1)[0]


_a30 = c.post("/api/anonymisieren", json={"text": "Tel. 079 123 45 67"})
_b30 = c.post("/api/zurueckwandeln",
              json={"text": "x", "woerterbuch": {"[A_1]": "y"}})
for kopf, antwort in (("### `GET /api/zustand`", c.get("/api/zustand")),
                      ("### `POST /api/anonymisieren`", _a30),
                      ("### `POST /api/zurueckwandeln`", _b30),
                      ("### `GET /api/tags`", c.get("/api/tags"))):
    _text = _abschnitt(kopf)
    daten = antwort.get_json()
    check(isinstance(daten, dict), f"{kopf}: keine Objektantwort")
    for feld in daten or ():
        check(feld in _text, f"{kopf}: Feld `{feld}` steht nicht im Vertrag")
if not failures:
    print("   OK   vier Antworten, jedes Feld beschrieben")

print("31. Gegenpruefung 27.11.2026: fremde Seiten, falsche Typen, Herkunft")
# Fremde Seite: POST und PUT werden abgewiesen, bevor etwas geschieht. Die
# Abfrage bei GitHub darf nicht einmal versucht werden.
_gerufen31 = []
def _holen31(*_a, **_k):
    _gerufen31.append(1)
    raise RuntimeError("darf nicht laufen")
app.config["NEUESTE_HOLEN"] = _holen31
for _kopf31 in ({"Sec-Fetch-Site": "cross-site"}, {"Sec-Fetch-Site": "same-site"},
                {"Origin": "https://fremd.example"}, {"Origin": "null"}):
    r = c.post("/api/neueste", data="x", content_type="text/plain", headers=_kopf31)
    check(r.status_code == 403 and (r.get_json() or {}).get("fehler_schluessel") == "fremde_seite",
          f"/api/neueste mit {_kopf31}: {r.status_code}")
    r = c.post("/api/anonymisieren", json={"text": "Hallo"}, headers=_kopf31)
    check(r.status_code == 403, f"/api/anonymisieren mit {_kopf31}: {r.status_code}")
    r = c.put("/api/vorlieben", json={"klartext": []}, headers=_kopf31)
    check(r.status_code == 403, f"/api/vorlieben mit {_kopf31}: {r.status_code}")
check(not _gerufen31, "eine fremde Seite loest die Abfrage bei GitHub aus")
app.config.pop("NEUESTE_HOLEN", None)
for _kopf31 in ({"Sec-Fetch-Site": "same-origin"}, {"Sec-Fetch-Site": "none"},
                {"Origin": "http://localhost"}, {}):
    r = c.post("/api/anonymisieren", json={"text": "Hallo"}, headers=_kopf31)
    check(r.status_code == 200, f"eigene Seite {_kopf31} abgewiesen: {r.status_code}")
r = c.get("/api/zustand", headers={"Sec-Fetch-Site": "cross-site"})
check(r.status_code == 200, "GET von fremder Seite abgewiesen: das Lesen schuetzt CORS")

# Falsche Typen: 400 mit Schluessel, nie 500.
for _weg, _art, _koerper in [
        ("/api/anonymisieren", "post", [1, 2, 3]),
        ("/api/anonymisieren", "post", {"text": "Hallo", "ohne": 123}),
        ("/api/anonymisieren", "post", {"text": "Hallo", "ohne": [["DATE"]]}),
        ("/api/anonymisieren", "post", {"text": "Hallo", "ohne": [123]}),
        ("/api/zurueckwandeln", "post", [1]),
        ("/api/zurueckwandeln", "post", {"text": "[FULLNAME_1]", "woerterbuch": {"[FULLNAME_1]": 123}}),
        ("/api/einstellungen", "put", {"schriftart": []}),
        ("/api/einstellungen", "put", [1]),
        ("/api/vorlieben", "put", [1]),
        ("/api/vorlagen", "put", [1]),
        ("/api/regeln", "put", [1])]:
    r = getattr(c, _art)(_weg, json=_koerper)
    check(r.status_code == 400 and (r.get_json() or {}).get("fehler_schluessel"),
          f"{_weg} {_koerper!r}: {r.status_code}")

# Ein kaputtes Word nennt keinen Pfad des Servers.
r = c.post("/api/lesen", data={"datei": (io.BytesIO(b"kein zip"), "kaputt.docx")},
           content_type="multipart/form-data")
check(tempfile.gettempdir() not in (r.get_json() or {}).get("fehler", ""),
      f"Fehlermeldung verraet den Pfad: {r.get_json()}")

# Herkunft in den Worten des Vertrags: checksum, regex, rule.
_REGELN31 = Path(ORDNER.name) / "regeln31.yaml"
_REGELN31.write_text("rules:\n  - id: proj\n    type: wordlist\n"
                     "    words: [Nordwind]\n    placeholder: Projekt\n",
                     encoding="utf-8")
_c31 = baue(Zustand("ch", regeln_pfad=str(_REGELN31))).test_client()
r = _c31.post("/api/anonymisieren",
              json={"text": "AHV 756.9217.0769.85, Tel. 044 500 12 34, Projekt Nordwind"})
_q31 = {s["tag"]: s["quelle"] for s in r.get_json()["spans"]}
check(_q31.get("AHVN13") == "checksum", f"AHV: {_q31}")
check(_q31.get("PHONE") == "regex", f"Telefon: {_q31}")
check(_q31.get("X_proj") == "rule", f"eigene Regel: {_q31}")
if not failures:
    print("   OK   fremde Seiten 403, falsche Typen 400, kein Pfad, Herkunft wie im Vertrag")

print("32. Jeder schreibende Endpunkt ueberlebt falsche Typen (kein 500)")
# Allgemein statt aufgezaehlt: jeder POST- und PUT-Endpunkt aus der
# Routentabelle, jeder Koerper aus der Liste. Ein neuer Endpunkt ist damit
# von selbst dabei (Gegenpruefung 27.11.2026, elf Abstuerze mit 500).
_KOERPER32 = [None, [], [1], "x", 1, True, {"text": 1}, {"text": ["a"]},
              {"text": {"a": 1}}, {"ohne": {}}, {"woerterbuch": []},
              {"klartext": "x"}, {"yaml": 1}, {"vorlagen": "x"}, {"dienste": 1},
              {"text": "Hallo", "ohne": None}, {"text": "[X_1]", "woerterbuch": {"[X_1]": None}}]
_wege32 = sorted({(r.rule, m) for r in app.url_map.iter_rules()
                  for m in (r.methods or ()) if m in ("POST", "PUT")
                  and r.rule.startswith("/api/") and "<" not in r.rule
                  and r.rule != "/api/neueste"})
check(len(_wege32) >= 6, f"zu wenige schreibende Endpunkte gefunden: {_wege32}")
for _weg, _art in _wege32:
    for _k in _KOERPER32:
        r = c.open(_weg, method=_art, json=_k)
        check(r.status_code < 500, f"{_art} {_weg} {_k!r}: {r.status_code}")
        if r.status_code >= 400:
            check(bool((r.get_json(silent=True) or {}).get("fehler_schluessel")),
                  f"{_art} {_weg} {_k!r}: {r.status_code} ohne Schluessel")
if not failures:
    print(f"   OK   {len(_wege32)} Endpunkte x {len(_KOERPER32)} Koerper, nie 500")

print("33. `auch_bspd` als Text: «false» ist nein, auch bei den Vorlieben")
_bspd33 = sorted(t.tag for t in z.pack.get_tags() if t.bspd)
check(bool(_bspd33), "kein besonders schuetzenswertes Tag im Pack")
for _wert33 in ("false", "0", "nein", ""):
    r = c.put("/api/vorlieben", json={"klartext": _bspd33[:1], "auch_bspd": _wert33})
    check(r.status_code == 400, f"auch_bspd={_wert33!r} gilt als ja: {r.status_code}")
r = c.put("/api/vorlieben", json={"klartext": []})
check(r.status_code == 200, f"Vorlieben zuruecksetzen: {r.status_code}")
if not failures:
    print("   OK   «false», «0», «nein» und leer bestaetigen nichts")

print("34. Gespeicherte, bestaetigte Klartext-Tags blockieren das Maskieren nicht")
_bspd34 = sorted(t.tag for t in z.pack.get_tags() if t.bspd)[:1]
r = c.put("/api/vorlieben", json={"klartext": _bspd34, "auch_bspd": True})
check(r.status_code == 200, f"bestaetigt speichern: {r.status_code}")
r = c.post("/api/anonymisieren", json={"text": "Hallo Welt."})
check(r.status_code == 200, f"Maskieren mit gespeicherter Vorliebe: {r.status_code} {r.get_json()}")
r = c.post("/api/anonymisieren", json={"text": "Hallo", "ohne": _bspd34})
check(r.status_code == 400, f"mitgeschicktes ohne ohne Bestaetigung: {r.status_code}")
c.put("/api/vorlieben", json={"klartext": []})
if not failures:
    print("   OK   gespeichert gilt, je Lauf braucht es die Bestaetigung")

print("35. Leere Mail mit eigenem Grund; kaputte Einstellungsdateien")
r = c.post("/api/lesen", data={"datei": (io.BytesIO(b"Content-Type: image/png\r\n\r\nxx"), "bild.eml")},
           content_type="multipart/form-data")
check(r.status_code == 400 and (r.get_json() or {}).get("fehler_schluessel") == "kein_textteil",
      f"leere Mail: {r.status_code} {(r.get_json() or {}).get('fehler_schluessel')}")
from core import vorlieben as _vl35, vorlagen as _vg35
for _mod35, _weg35 in ((_vl35, "/api/vorlieben"), (_vg35, "/api/vorlagen")):
    # Nur im Temporaerordner dieser Pruefung, nie in den echten Einstellungen.
    if not str(_mod35.PFAD).startswith(ORDNER.name):
        check(False, f"{_mod35.PFAD} liegt nicht im Temporaerordner")
        continue
    _alt35 = _mod35.PFAD.read_text(encoding="utf-8") if _mod35.PFAD.exists() else None
    _mod35.PFAD.parent.mkdir(parents=True, exist_ok=True)
    _mod35.PFAD.write_text("[]", encoding="utf-8")
    try:
        r = c.get(_weg35)
        check(r.status_code == 200, f"{_weg35} mit [] in der Datei: {r.status_code}")
        # G6 (Gesamtanalyse 1.12.2026): die kaputte Datei wird gemeldet.
        check((r.get_json() or {}).get("kaputt") is True, f"{_weg35}: kaputte Datei nicht gemeldet")
        r = c.post("/api/anonymisieren", json={"text": "Hallo"})
        check(r.status_code == 200, f"Maskieren mit [] in {_mod35.PFAD.name}: {r.status_code}")
    finally:
        if _alt35 is None:
            _mod35.PFAD.unlink()
        else:
            _mod35.PFAD.write_text(_alt35, encoding="utf-8")
    check(c.get(_weg35).get_json().get("kaputt") is False, f"{_weg35}: heile oder fehlende Datei als kaputt gemeldet")
if not failures:
    print("   OK   kein_textteil statt text_leer; [] in den Dateien kein Absturz")

print("36. Gegenpruefung 28.11.2026: kaputter Origin, ohne-Typen, kurze Pfade, Einstellungen, Regeldatei")
r = c.post("/api/zurueckwandeln", json={"text": "x", "woerterbuch": {}}, headers={"Origin": "http://[::1:4141"})
check(r.status_code == 403, f"kaputter Origin: {r.status_code}")
for _o36 in (False, 0, None, {}):
    r = c.post("/api/anonymisieren", json={"text": "Hallo", "ohne": _o36})
    check(r.status_code == 400 and (r.get_json() or {}).get("fehler_schluessel") == "feld_ohne",
          f"ohne={_o36!r}: {r.status_code}")
_heim36 = str(Path.home())
for _weg36 in ("/api/regeln", "/api/vorlieben", "/api/vorlagen", "/api/einstellungen", "/api/zustand"):
    r = c.get(_weg36)
    check(_heim36 not in r.get_data(as_text=True), f"{_weg36} nennt den Heimordner")
for _koerper36, _soll36 in (({"adresse": "not an ip\n--flag"}, "adresse_ungueltig"),
                            ({"dienste": [{"name": "X", "url": "https://"}]}, "dienst_adresse_ungueltig"),
                            ({"dienste": [{"name": "X" * 5000, "url": "https://x.example"}]}, "dienst_zu_lang")):
    r = c.put("/api/einstellungen", json=_koerper36)
    check(r.status_code == 400 and (r.get_json() or {}).get("fehler_schluessel") == _soll36,
          f"{_soll36}: {r.status_code} {(r.get_json() or {}).get('fehler_schluessel')}")
r = c.put("/api/regeln", json={"yaml": "a: &a [x, x]\nb: [*a, *a]\nrules: []\n"})
check(r.status_code == 400 and (r.get_json() or {}).get("fehler_schluessel") == "regeln_alias",
      f"YAML-Verweise: {r.status_code} {(r.get_json() or {}).get('fehler_schluessel')}")
_alt36 = REGELN.read_text(encoding="utf-8") if REGELN.exists() else None
REGELN.write_text("rules: [{id: r1, type: wordlist, words: 123}]\n", encoding="utf-8")
try:
    check(c.get("/api/regeln").status_code < 500, "GET /api/regeln mit falschem Feldtyp: 500")
    check(c.post("/api/anonymisieren", json={"text": "Hallo"}).status_code < 500,
          "Maskieren mit falschem Feldtyp in der Regeldatei: 500")
finally:
    if _alt36 is None:
        REGELN.unlink()
    else:
        REGELN.write_text(_alt36, encoding="utf-8")
if not failures:
    print("   OK   403 statt 500, ohne streng, kurze Pfade, Einstellungen, Verweise, Feldtyp")

print("37. Gegenpruefung 28.11.2026 (mittel): Ziffern, Kopfzeilen, Regeldatei, Cache, Schalter")
_n37 = len(failures)
for _koerper37 in ({"port": "²"}, {"schriftgroesse": "²"}, {"schriftgroesse": 100.0},
                   {"port": 4141.0},
                   {"dienste": [{"name": "Test", "url": "https://x.example\r\nX-Injected: 1"}]}):
    r = c.put("/api/einstellungen", json=_koerper37)
    check(r.status_code == 400 and r.is_json, f"{_koerper37!r}: {r.status_code}")
_alt37 = REGELN.read_bytes() if REGELN.exists() else None
try:
    REGELN.write_bytes(b"\xff\xfe\x00\x80rules: []")
    for _r37 in (c.get("/api/regeln"), c.post("/api/anonymisieren", json={"text": "Hallo"})):
        check(_r37.status_code < 500, f"Regeldatei nicht UTF-8: {_r37.status_code}")
    r = c.post("/api/anonymisieren", json={"text": "Hallo"})
    check((r.get_json() or {}).get("fehler_schluessel") == "regeln_kein_utf8",
          f"kein eigener Grund: {(r.get_json() or {}).get('fehler_schluessel')}")
    REGELN.write_text("rules: [\n  unclosed", encoding="utf-8")
    r = c.post("/api/anonymisieren", json={"text": "Hallo"})
    _f37 = str((r.get_json() or {}).get("fehler", ""))
    check("parsing" not in _f37 and "unicode string" not in _f37, f"YAML-Text in der Antwort: {_f37!r}")
    check((r.get_json() or {}).get("fehler_schluessel") == "regeln_kein_yaml", f"Grund: {_f37!r}")
finally:
    if _alt37 is None:
        REGELN.unlink(missing_ok=True)
    else:
        REGELN.write_bytes(_alt37)
for _weg37 in ("/api/zustand", "/api/vorlagen", "/api/regeln", "/api/vorlieben"):
    check(c.get(_weg37).headers.get("Cache-Control") == "no-store", f"{_weg37} ohne no-store")
for _wert37 in ("faux", "non", "falso", [False], ["false"], {"x": 1}, "vielleicht", 2):
    r = c.put("/api/vorlieben", json={"klartext": _bspd33[:1], "auch_bspd": _wert37})
    check(r.status_code == 400, f"auch_bspd={_wert37!r} gilt als ja: {r.status_code}")
r = c.put("/api/vorlieben", json={"klartext": _bspd33[:1], "auch_bspd": "oui"})
check(r.status_code == 200, f"auch_bspd='oui' gilt nicht: {r.status_code}")
c.put("/api/vorlieben", json={"klartext": []})
if len(failures) == _n37:
    print("   OK   «²» und 100.0 abgewiesen, Steuerzeichen, Regeldatei 400 ohne Fremdtext, no-store, Schalter streng")

print("38. Gesamtanalyse 1.12.2026: eine Datei je Anfrage, ehrlicher Hinweis ohne Woerterbuch")
_n38 = len(failures)
# G14: zwei Dateien in einem Upload. Vorher las MASCHERA still nur die erste.
for _ziel in ("/api/lesen", "/api/anonymisieren"):
    r = c.post(_ziel, data={"a": (io.BytesIO(b"Erste Datei"), "a.txt"),
                            "b": (io.BytesIO(b"Zweite Datei"), "b.txt")},
               content_type="multipart/form-data")
    check(r.status_code == 400 and r.get_json().get("fehler_schluessel") == "mehrere_dateien",
          f"{_ziel}: zwei Dateien nicht abgewiesen: {r.status_code} {r.get_data()[:80]!r}")
    r = c.post(_ziel, data={"a": [(io.BytesIO(b"Eins"), "a.txt"), (io.BytesIO(b"Zwei"), "b.txt")]},
               content_type="multipart/form-data")
    check(r.status_code == 400, f"{_ziel}: zwei Dateien unter einem Feld nicht abgewiesen: {r.status_code}")
# Gegenprobe: eine Datei geht weiter durch.
r = c.post("/api/lesen", data={"a": (io.BytesIO(b"Erste Datei"), "a.txt")},
           content_type="multipart/form-data")
check(r.status_code == 200, f"eine Datei abgewiesen: {r.status_code}")
# G24: ohne Woerterbuch ist der Text NICHT anonymisiert; der Hinweis sagt das nicht mehr.
_h38 = [h for h in d3["hinweise"] if h["schluessel"] == "ohne_woerterbuch"]
check(_h38 and "anonym" not in _h38[0]["text"].lower(), f"Hinweis verspricht Anonymisierung: {_h38}")
_js38 = js_text()
_seiten38 = (WURZEL / "app" / "static" / "seiten.js").read_text(encoding="utf-8")
for _satz in ("anonymisiert, keine", "anonymisé définitivement", "anonimizzato definitivamente",
              "anonymised for good", "Die KI sieht deine Daten nie", "never sees your data",
              "ne voit jamais tes données", "non vede mai i tuoi dati"):
    check(_satz not in _js38 + _seiten38, f"Uebertriebene Zusage steht noch da: {_satz!r}")
# G25: die Quellenangaben, die README und specs/01 verlangen, stehen im
# Impressum der App, in allen vier Sprachen.
import re as _re38
_imp38 = _seiten38[_seiten38.index("const IMPRESSUM_DE"):_seiten38.index("impressum: {")]
_imp38 = _re38.sub(r'"\s*\+\s*"', "", _imp38)   # Zeilenumbrueche im Quelltext
for _quelle in ("swisstopo", "eCH-0135", "Zefix", "LINDAS", "CH-ISCO-19", "ESCO",
                "mmBERT-base", "rizzo-pii", "PyMuPDF", "Open Font License"):
    check(_imp38.count(_quelle) >= 4, f"Impressum nennt {_quelle!r} nicht in allen Sprachen")
# G12: der Hostname im Origin zaehlt ohne Ruecksicht auf die Schreibweise.
r = c.post("/api/anonymisieren", json={"text": "Hallo"},
           headers={"Host": "localhost:4141", "Origin": "http://LOCALHOST:4141"})
check(r.status_code != 403, f"Origin in Grossbuchstaben als fremd abgewiesen: {r.status_code}")
r = c.post("/api/anonymisieren", json={"text": "Hallo"},
           headers={"Host": "localhost:4141", "Origin": "http://boese.example:4141"})
check(r.status_code == 403, f"fremder Origin nicht abgewiesen: {r.status_code}")
# G23: Systeminfo-Felder, grob und ohne Pfad.
_z38 = c.get("/api/zustand").get_json()
check(_z38.get("paket") in ("AppImage", "Flatpak", "Windows", "macOS", "Docker", "Quellcode", "gebaut"),
      f"paket unbekannt: {_z38.get('paket')!r}")
check(isinstance(_z38.get("system"), str) and "/" not in _z38["system"] and len(_z38["system"]) < 40,
      f"system zu genau oder mit Pfad: {_z38.get('system')!r}")
# Seit 4.0.0: wer rechnet. Ohne Modell nichts, mit Modell die Auskunft des Rechenwerks.
check("rechnet" in _z38 and _z38["rechnet"] is None, f"rechnet ohne Modell: {_z38.get('rechnet')!r}")
check("self.rechenwerk = roh.session\n" in (WURZEL / "app/serve.py").read_text(encoding="utf-8"),
      "serve.py reicht das Rechenwerk nicht weiter")
# Leerzeilen (seit 2.7.0, Rueckmeldung 2.12.2026): hoechstens eine am Stueck,
# auch aus Leerzeichen, geschuetzten Leerzeichen und \r\n. Die Antwort traegt
# den gestrafften Text als `original`, und die Spannen zeigen in ihn.
from core.textform import absaetze_straffen as _straff
check(_straff("\n\nA\r\n\r\n\r\n \u00a0\n\t\nB\n\n\n") == "\n\nA\n\nB\n\n",
      f"straffen: {_straff(chr(10)*2+'A'+chr(10)*5+'B')!r}")
check(_straff(TEXT) == TEXT, "ein Text ohne Leerzeilen wurde veraendert")
check(_straff("A\nB\n\nC") == "A\nB\n\nC", "ein Absatz wurde angetastet")
r = c.post("/api/anonymisieren", json={"text": "Hallo Erika Muster,\n\n\n\n\n\nAHV-Nr. 756.9217.0769.85\n\n\n\n"})
_d39 = r.get_json()
check(r.status_code == 200 and "\n\n\n" not in _d39["maskiert"] and "\n\n\n" not in _d39["original"],
      f"Leerzeilen nicht zusammengefasst: {_d39.get('maskiert')!r}")
for _sp in _d39.get("spans", []):
    if _sp.get("tag") == "AHVN13":
        check(_d39["original"][_sp["start"]:_sp["end"]].startswith("756"),
              f"Spanne zeigt nicht in den gestrafften Text: {_sp}")
r = c.post("/api/lesen", data={"a": (io.BytesIO(b"Eins\n\n\n\n\nZwei"), "a.txt")},
           content_type="multipart/form-data")
check(r.get_json().get("original") == "Eins\n\nZwei", f"Lesen strafft nicht: {r.get_json()!r}")
if len(failures) == _n38:
    print("   OK   zwei Dateien 400, eine 200, kein «anonymisiert» ohne Woerterbuch, Quellen im Impressum")

print("39. Einstellungen nur fuer den Anwender lesbar (Ge16)")
# Regeln und Vorlagen koennen Namen tragen. Bis 2.7.0 entstanden die Dateien
# mit den Vorgaberechten, meist 0644: jeder Benutzer der Maschine las mit.
_n39b = len(failures)
if _os2.name != "nt":
    import stat as _st39
    from core import pfade as _pf39
    for _d in (REGELN, _v.PFAD, vorlagen.PFAD, einstellungen.PFAD):
        if not _d.exists():
            check(False, f"{_d.name}: nicht geschrieben, Rechte nicht pruefbar")
            continue
        _m = _st39.S_IMODE(_d.stat().st_mode)
        check(_m == 0o600, f"{_d.name}: Rechte {oct(_m)} statt 0o600")
    # Der eigene Ordner wird 0700, eine schon offene Datei wird zugezogen.
    with tempfile.TemporaryDirectory() as _t39:
        _ord = Path(_t39) / _pf39.NAME
        _ord.mkdir(mode=0o755)
        _alt = _ord / "alt.json"
        _alt.write_text("{}", encoding="utf-8")
        _alt.chmod(0o644)
        _pf39.schreibe_privat(_alt, "{}\n")
        check(_st39.S_IMODE(_ord.stat().st_mode) == 0o700,
              f"eigener Ordner {oct(_st39.S_IMODE(_ord.stat().st_mode))} statt 0o700")
        check(_st39.S_IMODE(_alt.stat().st_mode) == 0o600,
              "eine schon vorhandene offene Datei blieb offen")
        check(_alt.read_text(encoding="utf-8") == "{}\n"
              and not [x for x in _ord.iterdir() if x.name.endswith(".neu")],
              "Inhalt falsch oder Ersatzdatei liegen geblieben")
        # Scheitert das Schreiben, bleibt die alte Datei ganz.
        try:
            _pf39.schreibe_privat(_alt, 42)  # type: ignore[arg-type]
        except TypeError:
            pass
        check(_alt.read_text(encoding="utf-8") == "{}\n",
              "ein gescheiterter Schreibvorgang hat die alte Datei verdorben")
        check(not [x for x in _ord.iterdir() if x.name.endswith(".neu")],
              "nach dem Fehler liegt eine Ersatzdatei herum")
        # Ein fremder Ordner (eigener Pfad fuer --regeln) bleibt, wie er ist.
        _fremd = Path(_t39) / "anderswo"
        _fremd.mkdir()
        _fremd.chmod(0o755)   # ausdruecklich: mkdir folgt der umask (Qwen D-1)
        _vor39 = _st39.S_IMODE(_fremd.stat().st_mode)
        _pf39.schreibe_privat(_fremd / "r.yaml", "x\n")
        check(_vor39 == 0o755 and _st39.S_IMODE(_fremd.stat().st_mode) == _vor39,
              "ein fremder Ordner wurde umgestellt")
    if len(failures) == _n39b:
        print("   OK   vier Dateien 0600, eigener Ordner 0700, fremder Ordner unberuehrt")
else:
    print("   (Windows: Zugriffslisten statt chmod, nicht geprueft)")

print("40. Im Fenster gehoert die Schnittstelle der eigenen Oberflaeche (Qwen G8)")
# Seit 2.8.0: mit Schluessel (wie im Fenster) bekommt jede Anfrage an /api/
# ohne Cookie oder Kopfzeile 403, auch GET (Regeln und Vorlagen tragen Namen).
# Ohne Schluessel (alle Punkte oben, Server, Browserbetrieb) wie bisher.
_n40 = len(failures)
from app.oberflaeche import baue_mit_oberflaeche as _bmo40
from app.dienst_waechter import SITZUNG_COOKIE as _SC40, SITZUNG_KOPF as _SK40
_s40 = "probe-schluessel-40"
_app40 = _bmo40(Zustand("ch", regeln_pfad=str(REGELN)), sitzung=_s40)
_c40 = _app40.test_client()
for _m40, _u40 in (("get", "/api/zustand"), ("get", "/api/regeln"),
                   ("post", "/api/anonymisieren")):
    _r40 = getattr(_c40, _m40)(_u40, json={"text": "Tel. 079 123 45 67"} if _m40 == "post" else None)
    check(_r40.status_code == 403 and (_r40.get_json() or {}).get("fehler_schluessel") == "sitzung_fehlt",
          f"{_m40.upper()} {_u40} ohne Schluessel: {_r40.status_code}")
check(_c40.get("/api/zustand", headers={_SK40: "falsch"}).status_code == 403,
      "ein falscher Schluessel kam durch")
check(_c40.get("/api/zustand", headers={_SK40: _s40}).status_code == 200,
      "der richtige Schluessel in der Kopfzeile wurde abgewiesen")
check(_c40.get("/").status_code == 200, "die Oberflaeche selbst braucht keinen Schluessel")
_f40 = _c40.get("/?sitzung=falsch")
check(_f40.status_code == 303 and _SC40 not in (_f40.headers.get("Set-Cookie") or ""),
      "ein falscher Schluessel in der Adresse setzte ein Cookie")
_r40 = _c40.get(f"/?sitzung={_s40}")
_keks40 = _r40.headers.get("Set-Cookie") or ""
check(_r40.status_code == 303 and _r40.headers.get("Location", "").endswith("/")
      and "sitzung=" not in _r40.headers.get("Location", ""),
      f"nach dem Schluessel keine Umleitung ohne ihn: {_r40.status_code} {_r40.headers.get('Location')}")
check(f"{_SC40}={_s40}" in _keks40 and "HttpOnly" in _keks40 and "SameSite=Strict" in _keks40,
      f"Cookie ohne HttpOnly oder SameSite=Strict: {_keks40!r}")
check(_c40.get("/api/zustand").status_code == 200,
      "mit dem Cookie wird die Schnittstelle weiter abgewiesen")
check(_c40.post("/api/anonymisieren", json={"text": "Tel. 079 123 45 67"}).status_code == 200,
      "mit dem Cookie wird POST abgewiesen")
# Ohne Schluessel gebaut: kein Cookie noetig, auch fuer ein Skript.
_ohne40 = _bmo40(Zustand("ch", regeln_pfad=str(REGELN))).test_client()
check(_ohne40.get("/api/zustand").status_code == 200, "ohne Schluessel gebaut wird trotzdem verlangt")
# Seit 2.9.0 (O8-G3): «Im Browser oeffnen» bringt ein Einmal-Token, nie den
# Schluessel; die Adresse wird Argument eines Prozesses und steht in `ps`.
from app.oberflaeche import einmal_ausstellen as _ea40
_e40 = _app40.test_client()
_t40 = _ea40(_app40)
check(_s40 not in _t40, "das Einmal-Token enthaelt den Schluessel")
_r40 = _e40.get(f"/?einmal={_t40}")
check(_r40.status_code == 303 and f"{_SC40}={_s40}" in (_r40.headers.get("Set-Cookie") or "")
      and "einmal=" not in _r40.headers.get("Location", ""),
      f"Einmal-Token setzte kein Cookie: {_r40.status_code} {_r40.headers.get('Set-Cookie')!r}")
_z40 = _app40.test_client().get(f"/?einmal={_t40}")
check(_SC40 not in (_z40.headers.get("Set-Cookie") or ""),
      "ein Einmal-Token galt zweimal")
check(_SC40 not in (_app40.test_client().get("/?einmal=erfunden").headers.get("Set-Cookie") or ""),
      "ein erfundenes Einmal-Token setzte ein Cookie")
_alt40 = _ea40(_app40)
_app40.config["EINMAL"][_alt40] = 0.0       # abgelaufen
check(_SC40 not in (_app40.test_client().get(f"/?einmal={_alt40}").headers.get("Set-Cookie") or ""),
      "ein abgelaufenes Einmal-Token setzte ein Cookie")
# Und das Fenster gibt dem Browser nur noch ein Token: kein `?sitzung=` in
# dem, was `im_browser_oeffnen` bekommt.
_fq40 = (WURZEL / "app" / "fenster.py").read_text(encoding="utf-8")
check("_browser = self.browser_adresse" in _fq40
      and not re.search(r"_browser\s*=\s*f?[\"'].*sitzung=", _fq40)
      and "?einmal={einmal_ausstellen(" in _fq40,
      "fenster.py gibt dem Browser wieder den Schluessel statt eines Einmal-Tokens")
if len(failures) == _n40:
    print("   OK   ohne Schluessel 403 (GET und POST), Cookie HttpOnly/Strict, Umleitung ohne Schluessel; "
          "Einmal-Token einmal, nicht erfunden, nicht abgelaufen, Fenster ohne Schluessel im Browser")

print("\n41. Die letzten technischen Fehler, ohne Text, nur lokal (Gemini Ge24)")
# Seit 2.8.0. Wer per Doppelklick startet, sieht stderr nie. `/api/zustand`
# traegt deshalb die letzten fuenf Fehler: Zeit, Schluessel, Art. Nie den
# Text der Ausnahme, der einen Pfad oder Dateinamen tragen kann.
_n41 = len(failures)
_geheim41 = "geheimer_dateiname_41.pdf"
for _ in range(7):
    c.post("/api/lesen", data={"datei": (_io.BytesIO(b"kein pdf"), _geheim41)},
           content_type="multipart/form-data")
_z41 = c.get("/api/zustand").get_json()
_ev41 = _z41.get("ereignisse")
check(isinstance(_ev41, list) and len(_ev41) == 5,
      f"nicht genau die letzten fuenf Fehler: {_ev41}")
check(all(set(e) == {"zeit", "schluessel", "art"} for e in _ev41 or []),
      f"ein Ereignis traegt mehr als Zeit, Schluessel und Art: {_ev41}")
check(any(e.get("schluessel") == "datei_unlesbar" for e in _ev41 or []),
      f"der Lesefehler fehlt in den Ereignissen: {_ev41}")
_roh41 = str(_ev41)
check("geheim" not in _roh41 and _tf_api.gettempdir() not in _roh41,
      f"ein Ereignis nennt Dateiname oder Pfad: {_roh41}")
# Unter einem fremden Namen (Server hinter Proxy) bleibt die Liste leer.
import os as _os41
_alt41 = _os41.environ.get("MASCHERA_WIRT")
_os41.environ["MASCHERA_WIRT"] = "maschera.example.ch"
try:
    _zf41 = c.get("/api/zustand", headers={"Host": "maschera.example.ch"}).get_json() or {}
finally:
    if _alt41 is None:
        _os41.environ.pop("MASCHERA_WIRT", None)
    else:
        _os41.environ["MASCHERA_WIRT"] = _alt41
check(_zf41.get("ereignisse") == [], f"unter fremdem Namen sichtbar: {_zf41.get('ereignisse')}")
if len(failures) == _n41:
    print("   OK   fuenf Ereignisse, nur Zeit/Schluessel/Art, kein Name, kein Pfad")

# Die Antwortformen als Typen (seit 2.9.0, O8-G10): mypy prueft die Stellen,
# die eine Antwort bauen; hier wird geprueft, dass eine echte Antwort genau
# die Schluessel der Form traegt. Sonst koennte die Form im Code und die
# Antwort auf dem Draht still auseinanderlaufen.
print("42. Antworten haben die Schluessel ihrer Form (app/antwortformen.py)")
from app import antwortformen as _af42
_n42 = len(failures)
_m42 = c.post("/api/anonymisieren", json={"text": TEXT}).get_json()
_z42 = c.post("/api/zurueckwandeln", json={"text": _m42["maskiert"],
              "woerterbuch": _m42["woerterbuch"]}).get_json()
_s42 = c.get("/api/zustand").get_json()
for _name42, _form42, _ant42 in (
        ("anonymisieren", _af42.MaskierAntwort, _m42),
        ("anonymisieren/kennzahlen", _af42.Kennzahlen, _m42["kennzahlen"]),
        ("anonymisieren/spans", _af42.Spanne, _m42["spans"][0] if _m42["spans"] else None),
        ("zurueckwandeln", _af42.ZurueckAntwort, _z42),
        ("zustand", _af42.ZustandAntwort, _s42)):
    check(_ant42 is not None, f"{_name42}: keine Antwort zum Vergleichen")
    if _ant42 is not None:
        _soll42 = set(_form42.__annotations__)
        check(set(_ant42) == _soll42,
              f"{_name42}: Schluessel weichen ab, zu viel {sorted(set(_ant42) - _soll42)}, "
              f"fehlt {sorted(_soll42 - set(_ant42))}")
if len(failures) == _n42:
    print("   OK   anonymisieren, Spannen, Kennzahlen, zurueckwandeln, zustand")

print("\n43. Ein hochgeladenes Dokument beruehrt die Platte nicht (O8-G5)")
# Bis 2.8 lag jede Datei als `eingabe.<endung>` im temporaeren Ordner, eine
# ueber 500 KB vorher schon in Werkzeugs eigener Datei, und eine `.mbox` mit
# UTF-8-Kennung in einer dritten. Ein Absturz liess sie liegen. Geprueft am
# Verhalten: jeder Weg zu einer temporaeren Datei zaehlt waehrend der Anfrage.
_n43 = len(failures)
import tempfile as _tf43
import werkzeug.formparser as _wf43
import zipfile as _zf43
_aufrufe43: list[str] = []
_echt43 = {}
for _ort43, _name43 in ((_tf43, "mkstemp"), (_tf43, "mkdtemp"), (_tf43, "TemporaryFile"),
                        (_tf43, "NamedTemporaryFile"), (_tf43, "SpooledTemporaryFile"),
                        (_tf43, "TemporaryDirectory"), (_wf43, "SpooledTemporaryFile")):
    if hasattr(_ort43, _name43):
        _echt43[(_ort43, _name43)] = getattr(_ort43, _name43)
        def _zaehle43(*a, _n=_name43, _o=_echt43[(_ort43, _name43)], **k):
            _aufrufe43.append(_n)
            return _o(*a, **k)
        setattr(_ort43, _name43, _zaehle43)
_docx43 = _io26.BytesIO()
with _zf43.ZipFile(_docx43, "w") as _z43:
    _z43.writestr("[Content_Types].xml", '<?xml version="1.0"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>')
    _z43.writestr("word/document.xml",
                  '<?xml version="1.0"?><w:document xmlns:w="http://schemas.openxmlformats.org/'
                  'wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>Frau Muster</w:t>'
                  '</w:r></w:p></w:body></w:document>')
_proben43 = [
    ("gross.txt", ("Sehr geehrte Frau Muster\n" * 30000).encode(), "Muster"),
    ("brief.docx", _docx43.getvalue(), "Muster"),
    ("post.mbox", b"\xef\xbb\xbfFrom a@b Mon\nSubject: Hallo\n\nFrau Muster\n", "Muster"),
]
try:
    import pymupdf as _pm43
    _d43 = _pm43.open()
    _d43.new_page().insert_text((72, 72), "Frau Muster wohnt in Bern.")
    _proben43.append(("akte.pdf", _d43.tobytes(), "Muster"))
    _d43.close()
except ImportError:
    print("   (ohne pymupdf: PDF nicht geprueft)")
try:
    for _dn43, _roh43, _soll43 in _proben43:
        _aufrufe43.clear()
        _r43 = c.post("/api/lesen", data={"datei": (_io26.BytesIO(_roh43), _dn43)},
                      content_type="multipart/form-data")
        check(_r43.status_code == 200 and _soll43 in (_r43.get_json() or {}).get("original", ""),
              f"{_dn43}: {_r43.status_code} {str(_r43.get_json())[:120]}")
        check(not _aufrufe43, f"{_dn43} ({len(_roh43)} Bytes): temporaere Datei angelegt: {_aufrufe43}")
finally:
    for (_ort43, _name43), _o43 in _echt43.items():
        setattr(_ort43, _name43, _o43)
if len(failures) == _n43:
    print(f"   OK   750 KB Text, Word, mbox mit Kennung{', PDF' if len(_proben43) > 3 else ''}: gelesen, keine temporaere Datei")
# Dieselbe Frage an die Regeln: `PUT /api/regeln` prueft vor dem Speichern,
# und das ging bis 2.8 ueber eine temporaere Datei. Regeln tragen Namen.
_n43b = len(failures)
_qe43 = (WURZEL / "app" / "dienst_einstellungen.py").read_text(encoding="utf-8")
check("tempfile" not in _qe43 and "user_rules.lade_text(roh" in _qe43,
      "PUT /api/regeln prueft die Regeln wieder ueber eine temporaere Datei")
if len(failures) == _n43b:
    print("   OK   Regeln werden aus dem Text geprueft, nicht ueber die Platte")

print("44. Jeder Benutzer hat eigene Einstellungen (MASCHERA_BENUTZER_KOPF, seit 2.9.0)")
# Firmenfassung: bis 2.8 teilten sich alle Anwender eines Servers einen
# Ordner, jeder sah die Vorlagen der anderen. Hier ueber den echten Weg
# (`pfade.konfig`), nicht ueber die umgelenkten `PFAD` der Punkte oben.
_n44 = len(failures)
from core import einstellungen as _e44
_alt44 = {m: m.PFAD for m in (vorlagen, _v, _e44)}
_umg44 = {k: os.environ.get(k) for k in
          ("XDG_CONFIG_HOME", "MASCHERA_BENUTZER_KOPF", "MASCHERA_REGELN")}
_ord44 = tempfile.TemporaryDirectory()
try:
    for _m44 in _alt44:
        _m44.PFAD = None
    os.environ["XDG_CONFIG_HOME"] = _ord44.name
    os.environ.pop("MASCHERA_REGELN", None)
    os.environ["MASCHERA_BENUTZER_KOPF"] = "X-Forwarded-User"
    _c44 = baue(Zustand("ch")).test_client()
    _basis44 = Path(_ord44.name) / "maschera"

    def _als44(wer: str | None) -> dict[str, str]:
        return {} if wer is None else {"X-Forwarded-User": wer}

    # Ohne Kopfzeile: abgelehnt, nie der gemeinsame Ordner.
    for _weg44 in ("/api/vorlagen", "/api/zustand", "/"):
        _r44 = _c44.get(_weg44)
        check(_r44.status_code == 403
              and (_r44.get_json() or {}).get("fehler_schluessel") == "benutzer_fehlt",
              f"{_weg44} ohne Benutzer: {_r44.status_code}, nicht abgelehnt")
    for _schlecht44 in ("", "   ", "a\x01b", "x" * 201):
        _r44 = _c44.get("/api/vorlagen", headers=_als44(_schlecht44))
        check(_r44.status_code == 403,
              f"ungueltiger Benutzer {_schlecht44[:10]!r}: {_r44.status_code}")

    # Vorlagen, Vorlieben und Regeln von Anna sieht Bert nicht.
    _anna44, _bert44 = _als44("Anna.Muster@firma.ch"), _als44("bert")
    _r44 = _c44.put("/api/vorlagen", headers=_anna44,
                    json={"vorlagen": [{"name": "Fall Muster", "text": "x"}]})
    check(_r44.status_code == 200, f"Anna speichert Vorlage: {_r44.status_code}")
    _c44.put("/api/vorlieben", headers=_anna44, json={"klartext": ["DATE"]})
    _c44.put("/api/regeln", headers=_anna44, json={"yaml": GUT})
    check(_c44.get("/api/vorlagen", headers=_bert44).get_json()["vorlagen"] == [],
          "Bert sieht Annas Vorlage")
    check(_c44.get("/api/vorlieben", headers=_bert44).get_json()["klartext"] == [],
          "Annas Klartext-Vorliebe gilt auch fuer Bert")
    check(_c44.get("/api/regeln", headers=_bert44).get_json()["regeln"] == [],
          "Annas Regel gilt auch fuer Bert")
    check([v["name"] for v in
           _c44.get("/api/vorlagen", headers=_anna44).get_json()["vorlagen"]]
          == ["Fall Muster"], "Anna sieht ihre eigene Vorlage nicht")
    # Dieselbe Person, anders geschrieben, ist derselbe Ordner.
    check(len(_c44.get("/api/vorlagen", headers=_als44("anna.muster@FIRMA.ch"))
              .get_json()["vorlagen"]) == 1,
          "Gross- und Kleinschreibung trennt dieselbe Person")
    # Die Maskierung liest die Vorlieben des Benutzers: bei Anna bleibt ein
    # Datum stehen, bei Bert nicht.
    _txt44 = "Termin am 12. März 2026 bei Frau Brülhart."
    _ma44 = _c44.post("/api/anonymisieren", headers=_anna44, json={"text": _txt44})
    _mb44 = _c44.post("/api/anonymisieren", headers=_bert44, json={"text": _txt44})
    check(_ma44.status_code == 200 and "12. März 2026" in _ma44.get_json()["maskiert"],
          "Annas Klartext-Vorliebe wirkt beim Maskieren nicht")
    check(_mb44.status_code == 200 and "12. März 2026" not in _mb44.get_json()["maskiert"],
          "Annas Klartext-Vorliebe wirkt bei Bert")

    # Ablage: je Benutzer ein Ordner, nichts im gemeinsamen.
    check((_basis44 / "benutzer" / "anna.muster@firma.ch" / "vorlagen.json").is_file(),
          "Annas Vorlagen nicht in ihrem Ordner")
    check(not (_basis44 / "vorlagen.json").exists(),
          "eine Vorlage liegt im gemeinsamen Ordner")
    if os.name != "nt":
        check(((_basis44 / "benutzer").stat().st_mode & 0o777) == 0o700,
              "Sammelordner der Benutzer fuer andere Konten lesbar")
    # Ein Name, der aus dem Ordner hinausfuehren wuerde, bleibt darin.
    _c44.put("/api/vorlagen", headers=_als44("../../ausbruch"),
             json={"vorlagen": [{"name": "y", "text": "y"}]})
    _alle44 = [p.relative_to(_ord44.name).as_posix()
               for p in Path(_ord44.name).rglob("vorlagen.json")]
    check(all(p.startswith("maschera/benutzer/") and ".." not in p
              for p in _alle44) and len(_alle44) == 2,
          f"Pfadtrick im Benutzernamen: {_alle44}")

    # K9-B6: ein Proxy schickt UTF-8, WSGI liest Latin-1. So, wie der Wert
    # im Dienst ankommt: die UTF-8-Bytes als Latin-1-Zeichen.
    from core import pfade

    def _utf44(wer: str) -> dict[str, str]:
        return _als44(wer.encode("utf-8").decode("latin-1"))
    for _n44 in ("mirković", "šimić", "nicolà", "jérôme"):
        _r44 = _c44.get("/api/vorlagen", headers=_utf44(_n44))
        check(_r44.status_code == 200, f"UTF-8-Name {_n44!r} abgewiesen: {_r44.status_code}")
    _c44.put("/api/vorlagen", headers=_utf44("mirković"),
             json={"vorlagen": [{"name": "M", "text": "m"}]})
    # `or {}`: ohne Korrektur antwortet der Dienst 403, und ein KeyError
    # braeche den Lauf ab, bevor die Pruefungen darunter laufen.
    check((_c44.get("/api/vorlagen", headers=_als44("mirkovic")).get_json() or {})
          .get("vorlagen") == [], "«mirković» und «mirkovic» teilen sich einen Ordner")
    check(len((_c44.get("/api/vorlagen", headers=_utf44("mirković")).get_json() or {})
              .get("vorlagen") or []) == 1, "«mirković» findet die eigene Vorlage nicht")
    # Ein Proxy, der wirklich Latin-1 schickt, bleibt lesbar wie gemeint.
    check(pfade.kopf_name("m\xfcller") == "müller", "Latin-1-Name falsch gelesen")
    # «nicolà» verlor sein halbes «à» an strip() und landete bei «nicolÃ».
    check(pfade.ordnername(pfade.kopf_name("nicolà".encode().decode("latin-1")))
          != pfade.ordnername("nicolÃ"), "«nicolà» und «nicolÃ» teilen sich einen Ordner")
    # lower() faltet das Kelvinzeichen zu k: kein lesbarer Ordner von «kurt».
    check(pfade.ordnername("Kurt") != pfade.ordnername("kurt"),
          "Kelvin-«Kurt» teilt sich den Ordner von «kurt»")

    # Die Gesundheitspruefung des Abbilds, genau so, wie sie im Dockerfile
    # steht, als eigener Prozess gegen einen echten Server: ohne Kopfzeile
    # stand der Container nie auf healthy (B1).
    import re as _re44
    import subprocess as _sp44
    import threading as _th44
    from werkzeug.serving import make_server as _ms44
    _df44 = (WURZEL / "tools" / "paket" / "Dockerfile").read_text(encoding="utf-8")
    _hc44 = _re44.search(r'HEALTHCHECK[^\n]*\\\n\s*CMD python -c "(.*?)" \|\| exit 1',
                         _df44, _re44.S)
    check(_hc44 is not None, "HEALTHCHECK im Dockerfile nicht gefunden")
    if _hc44:
        _srv44 = _ms44("127.0.0.1", 0, _c44.application, threaded=True)
        _th44.Thread(target=_srv44.serve_forever, daemon=True).start()
        try:
            _code44 = (_hc44.group(1).replace("\\\n", "")
                       .replace("127.0.0.1:4141", f"127.0.0.1:{_srv44.server_port}"))
            _p44 = _sp44.run([sys.executable, "-c", _code44], capture_output=True,
                             text=True, timeout=60, env=dict(os.environ))
            check(_p44.returncode == 0,
                  f"Gesundheitspruefung mit Benutzerkopf scheitert: {(_p44.stderr.strip().splitlines() or [""])[-1][:120]}")
        finally:
            _srv44.shutdown()

    # Ein fester Regelpfad hebt die Trennung auf: Start wird abgebrochen.
    for _fest44 in ({"regeln_pfad": str(REGELN)}, {}):
        if not _fest44:
            os.environ["MASCHERA_REGELN"] = str(REGELN)
        try:
            Zustand("ch", **_fest44)
            check(False, f"fester Regelpfad mit Benutzern gestartet: {_fest44 or 'MASCHERA_REGELN'}")
        except SystemExit as _e:
            check("MASCHERA_BENUTZER_KOPF" in str(_e), f"Abbruch ohne Grund: {_e}")
        os.environ.pop("MASCHERA_REGELN", None)

    # Ohne die Variable: wie bis 2.8, ein Ordner, keine Kopfzeile noetig.
    os.environ.pop("MASCHERA_BENUTZER_KOPF")
    _r44 = _c44.put("/api/vorlagen", json={"vorlagen": [{"name": "z", "text": "z"}]})
    check(_r44.status_code == 200 and (_basis44 / "vorlagen.json").is_file(),
          f"ohne MASCHERA_BENUTZER_KOPF nicht wie vorher: {_r44.status_code}")
finally:
    for _m44, _p44 in _alt44.items():
        _m44.PFAD = _p44
    for _k44, _w44 in _umg44.items():
        if _w44 is None:
            os.environ.pop(_k44, None)
        else:
            os.environ[_k44] = _w44
    _ord44.cleanup()
if len(failures) == _n44:
    print("   OK   ohne Kopfzeile abgelehnt, Vorlagen, Vorlieben und Regeln je "
          "Benutzer, Maskierung mit den eigenen Vorlieben, kein Pfadtrick")

print("45. Zentrale Vorgaben der IT (MASCHERA_VORGABEN, seit 2.9.0)")
# Was die IT festlegt, kann ein Benutzer nicht aendern: Update-Suche,
# Pflicht-Tags, Dienste, zentrale Regeln. Eine fehlerhafte Vorgabe bricht
# den Start ab, statt still nicht zu gelten.
_n45 = len(failures)
import json as _json45
from core.hinweise import Abbruch as _Abbruch45
_alt45 = {m: m.PFAD for m in (vorlagen, _v, _e44)}
_umg45 = {k: os.environ.get(k) for k in
          ("XDG_CONFIG_HOME", "MASCHERA_VORGABEN", "MASCHERA_BENUTZER_KOPF",
           "MASCHERA_REGELN")}
_ord45 = tempfile.TemporaryDirectory()
_vg45 = Path(_ord45.name) / "vorgaben"
_vg45.mkdir()
_REGEL45 = """
version: 1
regeln:
  - id: kunde
    bezeichnung: Kundennummer
    platzhalter: Kunde
    art: etikett
    etiketten: ["Kunde Nr."]
    wertform: ziffern_gruppiert
    min: 5
    max: 8
"""


def _vorgaben45(daten: object, regeln: str | None = None) -> None:
    (_vg45 / "vorgaben.json").write_text(
        daten if isinstance(daten, str) else _json45.dumps(daten),
        encoding="utf-8")
    (_vg45 / "regeln.yaml").unlink(missing_ok=True)
    if regeln is not None:
        (_vg45 / "regeln.yaml").write_text(regeln, encoding="utf-8")


try:
    for _m45 in _alt45:
        _m45.PFAD = None
    os.environ["XDG_CONFIG_HOME"] = str(Path(_ord45.name) / "konfig")
    for _k45 in ("MASCHERA_BENUTZER_KOPF", "MASCHERA_REGELN"):
        os.environ.pop(_k45, None)
    os.environ["MASCHERA_VORGABEN"] = str(_vg45)
    _vorgaben45({
        "update_suche": False,
        "pflicht_tags": ["FULLNAME", "DATE"],
        "hinweis": {"de": "Bitte die KI-Weisung beachten.",
                    "en": "Please follow the AI policy."},
        "hinweis_link": "https://intranet.example.ch/ki",
        "dienste": [{"id": "copilot", "name": "Copilot",
                     "url": "https://copilot.example.ch"}],
    }, _REGEL45)
    _c45 = baue(Zustand("ch")).test_client()

    _zv45 = _c45.get("/api/zustand").get_json()["vorgaben"]
    check(_zv45 == {"aktiv": True, "update_suche": False,
                    "pflicht_tags": ["DATE", "FULLNAME"],
                    "hinweis": {"de": "Bitte die KI-Weisung beachten.",
                                "en": "Please follow the AI policy."},
                    "hinweis_link": "https://intranet.example.ch/ki",
                    "dienste_fest": True, "regeln": 1},
          f"/api/zustand nennt die Vorgaben nicht: {_zv45}")

    # Update-Suche aus: 403, und es wird nicht gefragt.
    _gefragt45: list[int] = []
    _c45.application.config["NEUESTE_HOLEN"] = lambda *_a, **_k: _gefragt45.append(1)
    _r45 = _c45.post("/api/neueste")
    check(_r45.status_code == 403 and not _gefragt45
          and _r45.get_json().get("fehler_schluessel") == "vorgabe_update_aus",
          f"Update-Suche trotz Vorgabe: {_r45.status_code}, gefragt {len(_gefragt45)}")

    # Pflicht-Tags: nicht speicherbar, nicht als `ohne`, alte Vorliebe wirkungslos.
    _r45 = _c45.put("/api/vorlieben", json={"klartext": ["DATE", "ORG"]})
    check(_r45.status_code == 400
          and _r45.get_json().get("fehler_schluessel") == "vorgabe_pflicht_tag",
          f"Pflicht-Tag als Vorliebe gespeichert: {_r45.status_code}")
    _txt45 = "Termin am 12. März 2026 bei der Kunde Nr. 445566."
    _r45 = _c45.post("/api/anonymisieren", json={"text": _txt45, "ohne": ["DATE"]})
    check(_r45.status_code == 400
          and _r45.get_json().get("fehler_schluessel") == "vorgabe_pflicht_tag",
          f"Pflicht-Tag als `ohne` angenommen: {_r45.status_code}")
    # Eine Vorliebe aus der Zeit vor der Vorgabe: liegt in der Datei, gilt nicht.
    _v.speichere({"DATE"}, z.pack)
    check(_c45.get("/api/vorlieben").get_json()["klartext"] == [],
          "alte Vorliebe fuer einen Pflicht-Tag wird als gesetzt gemeldet")
    _r45 = _c45.post("/api/anonymisieren", json={"text": _txt45})
    _m45 = _r45.get_json().get("maskiert", "")
    check(_r45.status_code == 200 and "12. März 2026" not in _m45,
          f"Pflicht-Tag blieb aus alter Vorliebe Klartext: {_m45!r}")
    _hv45 = [h for h in _r45.get_json().get("hinweise", [])
             if h.get("schluessel") == "vorlieben"]
    check(not any("DATE" in str(h) for h in _hv45),
          f"Hinweis nennt einen Pflicht-Tag als Klartext: {_hv45}")

    # Zentrale Regel: greift, auch wenn der Benutzer seine Regeln abschaltet.
    for _an45 in (True, False):
        _r45 = _c45.post("/api/anonymisieren",
                         json={"text": _txt45, "regeln": _an45})
        check("445566" not in _r45.get_json().get("maskiert", "445566"),
              f"zentrale Regel greift nicht (regeln={_an45})")
    # Eine eigene Regel mit derselben Kennung ersetzt die zentrale nicht,
    # und sie wird abgewiesen statt als gespeichert gemeldet und still
    # uebergangen (B2). Ebenso ein Platzhalter der IT (B3).
    _r45 = _c45.put("/api/regeln", json={"yaml": _REGEL45.replace("min: 5", "min: 7")})
    check(_r45.status_code == 400
          and _r45.get_json().get("fehler_schluessel") == "regeln_kennung_zentral",
          f"eigene Regel mit Kennung der IT angenommen: {_r45.status_code}")
    _r45 = _c45.put("/api/regeln", json={"yaml": _REGEL45.replace("id: kunde", "id: projekt")})
    check(_r45.status_code == 400
          and _r45.get_json().get("fehler_schluessel") == "regel_platzhalter_zentral",
          f"eigene Regel mit Platzhalter der IT angenommen: {_r45.status_code}")
    _r45 = _c45.post("/api/anonymisieren", json={"text": _txt45})
    check("445566" not in _r45.get_json().get("maskiert", "445566"),
          "eigene Regel mit gleicher Kennung hebt die zentrale auf")
    _z45 = _c45.get("/api/regeln").get_json().get("zentral")
    check(_z45 == [{"id": "kunde", "bezeichnung": "Kundennummer", "platzhalter": "Kunde"}],
          f"GET /api/regeln nennt die Regeln der IT nicht: {_z45}")
    # Eine Datei von vorher, die mit einer spaeter zentralen Regel
    # kollidiert: das Maskieren sagt es, statt die eigene Regel zu verlieren.
    from core import user_rules as _ur45
    _pfad45 = _ur45.vorgabe()
    _pfad45.parent.mkdir(parents=True, exist_ok=True)
    _pfad45.write_text(_REGEL45, encoding="utf-8")
    _r45 = _c45.post("/api/anonymisieren", json={"text": _txt45})
    check(_r45.status_code == 400
          and _r45.get_json().get("fehler_schluessel") == "regeln_kennung_zentral",
          f"gespeicherte Kollision still uebergangen: {_r45.status_code}")
    _r45 = _c45.get("/api/regeln").get_json()
    check(_r45.get("fehler_schluessel") == "regeln_kennung_zentral",
          f"Editor zeigt die Kollision nicht: {_r45.get('fehler_schluessel')}")
    # Und er nennt dabei die Regel der IT, an der es scheitert (D9-D8).
    check(_r45.get("zentral") == _z45,
          f"Editor nennt bei der Kollision die Regeln der IT nicht: {_r45.get('zentral')}")
    _pfad45.unlink()

    # Dienste: fest, auch wenn der Benutzer andere schickt; der Rest speichert.
    _vorher45 = einstellungen.lade()["dienste"]
    _e45 = _c45.get("/api/einstellungen").get_json()
    check(_e45["dienste_fest"] and [d["id"] for d in _e45["dienste"]] == ["copilot"],
          f"Dienste der IT nicht gemeldet: {_e45.get('dienste')}")
    _r45 = _c45.put("/api/einstellungen", json={
        **{k: w for k, w in _e45.items() if k not in ("kaputt", "pfad", "dienste_fest")},
        "sprache": "fr",
        "dienste": [{"id": "eigen", "name": "Eigen", "url": "https://x.example"}]})
    _e45 = _c45.get("/api/einstellungen").get_json()
    check(_r45.status_code == 200 and _e45["sprache"] == "fr"
          and [d["id"] for d in _e45["dienste"]] == ["copilot"],
          f"eigene Dienste trotz Vorgabe: {_r45.status_code}, {_e45.get('dienste')}")
    # Gespeichert bleiben die eigenen von vorher, nicht die Liste der IT, die
    # die Oberflaeche zurueckschickt, und nicht die geschickten.
    _datei45 = einstellungen.lade()["dienste"]
    check(_datei45 == _vorher45 and _datei45 != _e45["dienste"],
          f"feste Dienste in die eigenen Einstellungen geschrieben: {_datei45}")

    # Fehlerhaft: der Start bricht ab, mit Grund.
    for _schlecht45, _was45 in [
            ("{kaputt", "unlesbar"),
            ({"pflicht_tag": ["DATE"]}, "Tippfehler im Feldnamen"),
            ({"pflicht_tags": ["NAME"]}, "unbekannter Tag"),
            ({"pflicht_tags": ["CANTON"]}, "Tag, den der Pack nie ersetzt"),
            ({"update_suche": "nein"}, "kein Wahrheitswert"),
            ({"hinweis_link": "javascript:alert(1)"}, "Link ohne https"),
            ({"hinweis": {"rm": "Allegra"}}, "unbekannte Sprache"),
            ({"dienste": [{"name": "X", "url": "javascript:x"}]}, "Dienst ohne https"),
            ({}, "ungueltige zentrale Regel")]:
        _vorgaben45(_schlecht45, "version: 1\nregeln: [{id: x}]\n"
                    if _was45 == "ungueltige zentrale Regel" else None)
        try:
            Zustand("ch")
            check(False, f"fehlerhafte Vorgabe gestartet: {_was45}")
        except _Abbruch45 as _e:
            check(_e.schluessel == "vorgaben_ungueltig",
                  f"{_was45}: Abbruch mit {_e.schluessel}")
    # Ein Ordner, den der Dienst nicht lesen darf: Grund statt Traceback (B9).
    # Python 3.13 (im Abbild) wirft dort PermissionError aus `is_file()`,
    # 3.14 meldet «nein»; deshalb erzwungen statt ueber chmod.
    _vorgaben45({})
    _echt45 = Path.is_file

    def _gesperrt45(self: Path) -> bool:
        if self.parent == _vg45:
            raise PermissionError(13, "Permission denied", str(self))
        return _echt45(self)

    Path.is_file = _gesperrt45  # type: ignore[method-assign]
    try:
        Zustand("ch")
        check(False, "unlesbarer Vorgabenordner gestartet")
    except _Abbruch45 as _e:
        check(_e.schluessel == "vorgaben_ungueltig",
              f"unlesbarer Ordner: Abbruch mit {_e.schluessel}")
    except PermissionError as _e:
        check(False, f"unlesbarer Ordner: roher {type(_e).__name__}")
    finally:
        Path.is_file = _echt45  # type: ignore[method-assign]
    # Am Systemort liegt eine Vorgabe: ein eigener Ordner ueber
    # MASCHERA_VORGABEN hebt sie nicht auf (D4).
    from core import vorgaben as _vgs45
    _sys45 = Path(_ord45.name) / "system"
    _sys45.mkdir()
    (_sys45 / "vorgaben.json").write_text('{"update_suche": false}', encoding="utf-8")
    _leer45 = Path(_ord45.name) / "leer"
    _leer45.mkdir()
    (_leer45 / "vorgaben.json").write_text("{}", encoding="utf-8")
    _echtort45 = _vgs45.systemort
    _vgs45.systemort = lambda: _sys45
    os.environ["MASCHERA_VORGABEN"] = str(_leer45)
    try:
        _zs45 = baue(Zustand("ch")).test_client().get("/api/zustand").get_json()["vorgaben"]
        check(_zs45["aktiv"] and _zs45["update_suche"] is False,
              f"eigener Ordner hebt die Vorgabe am Systemort auf: {_zs45}")
    finally:
        _vgs45.systemort = _echtort45
    os.environ["MASCHERA_VORGABEN"] = str(Path(_ord45.name) / "gibt-es-nicht")
    try:
        Zustand("ch")
        check(False, "MASCHERA_VORGABEN ohne Ordner gestartet")
    except _Abbruch45 as _e:
        check(_e.schluessel == "vorgaben_ungueltig", "ohne Ordner: falscher Abbruch")

    # Ohne Variable und ohne Systemort: alles offen wie bis 2.8.
    os.environ.pop("MASCHERA_VORGABEN")
    from core import vorgaben as _vgm45
    if not _vgm45.systemort().exists():
        _c45b = baue(Zustand("ch")).test_client()
        check(_c45b.get("/api/zustand").get_json()["vorgaben"]["aktiv"] is False,
              "ohne Vorgaben gilt etwas als vorgegeben")
finally:
    for _m45, _p45 in _alt45.items():
        _m45.PFAD = _p45
    for _k45, _w45 in _umg45.items():
        if _w45 is None:
            os.environ.pop(_k45, None)
        else:
            os.environ[_k45] = _w45
    _ord45.cleanup()
if len(failures) == _n45:
    print("   OK   Update-Suche aus, Pflicht-Tags, zentrale Regel, feste Dienste, "
          "Hinweis im Zustand, keine Kollision mit Regeln der IT; neun fehlerhafte Vorgaben und ein unlesbarer Ordner brechen den Start ab")

print("46. Die Referenzbriefe der Pakete stimmen mit diesem Stand (tests/referenz_mac)")
# Der Rauchtest der Windows- und Mac-Pakete vergleicht die Maskierung von vier
# Briefen mit `tests/referenz_mac/referenz.json`. Er lief nur auf GitHub: beim
# Release 2.9.0 hatte O8-G11 den italienischen Brief verbessert, die Referenz
# stand noch auf 2.8.0, und erst der Lauf nach dem Tag hielt an.
_n46 = len(failures)
import json as _json46
_sys46 = sys
_sys46.path.insert(0, str(WURZEL / "tools"))
from onnx_vergleich import TEXTE as _TEXTE46
_umg46 = os.environ.get("XDG_CONFIG_HOME")
_ord46 = tempfile.TemporaryDirectory()
_alt46 = {m: m.PFAD for m in (vorlagen, _v, _e44)}
try:
    for _m46 in _alt46:
        _m46.PFAD = None
    os.environ["XDG_CONFIG_HOME"] = _ord46.name
    _soll46 = _json46.loads((WURZEL / "tests" / "referenz_mac" / "referenz.json")
                            .read_text(encoding="utf-8"))
    from core import modell as _mo46
    _pfad46 = _mo46.suche(_soll46["_modell"])
    if _pfad46 is None and (WURZEL / "runs" / _soll46["_modell"]).is_dir():
        _pfad46 = WURZEL / "runs" / _soll46["_modell"]
    if _pfad46 is None:
        print(f"   --   uebersprungen: Modell {_soll46['_modell']} nicht da")
        _TEXTE46 = {}
    else:
        _c46 = baue(Zustand("ch", str(_pfad46))).test_client()
    for _s46, _t46 in _TEXTE46.items():
        _ist46 = _c46.post("/api/anonymisieren",
                           json={"text": _t46, "sprache": _s46}).get_json()["maskiert"]
        check(_ist46 == _soll46.get(_s46),
              f"Referenzbrief {_s46} weicht ab (tools/paket/referenz_pruefen.py --anlegen):\n"
              f"      soll {_soll46.get(_s46)!r}\n      ist  {_ist46!r}")
finally:
    for _m46, _p46 in _alt46.items():
        _m46.PFAD = _p46
    if _umg46 is None:
        os.environ.pop("XDG_CONFIG_HOME", None)
    else:
        os.environ["XDG_CONFIG_HOME"] = _umg46
    _ord46.cleanup()
if len(failures) == _n46:
    print("   OK   vier Briefe wie die Referenz, die der Rauchtest der Pakete erwartet")

print("47. Kein Text in der Konsole, auch nicht bei einem Fehler (seit 2.10.0)")
# Im Serverbetrieb sammelt Docker die Konsole auf der Platte. Bis 2.10.0 kam
# die Meldung einer Ausnahme dorthin: beim Lesen wörtlich, beim Rückwandeln
# und Maskieren als ganzer Fehlerbericht von Flask, aus dem Leseprozess die
# letzten 500 Zeichen. Die Meldung einer Bibliothek kann ein Stück des Textes
# tragen. Hier trägt jede eingeschleuste Ausnahme ein Geheimnis, und es darf
# weder in der Konsole noch in der Antwort ankommen.
_n47 = len(failures)
import contextlib as _ctx47
import app.dienst_maskieren as _dm47
from core.dokumente.leser import fehlerart as _art47
_GEHEIM47 = "Keller-4711-Zug"


def _wirft47(*_a, **_k):
    raise ValueError(f"kaputt bei {_GEHEIM47}")


_alt47 = (_dm47.lies_daten, _dm47.restore)
_puffer47 = io.StringIO()
try:
    _dm47.lies_daten = _wirft47
    _dm47.restore = _wirft47
    with _ctx47.redirect_stderr(_puffer47):
        _r47a = c.post("/api/lesen",
                       data={"datei": (io.BytesIO(b"PK"), "brief.docx")},
                       content_type="multipart/form-data")
        _r47b = c.post("/api/zurueckwandeln",
                       json={"text": "[CITY_1]", "woerterbuch": {"[CITY_1]": "Zug"}})
        _r47c = c.post("/v1/unmask",
                       json={"text": "[CITY_1]", "mapping": {"[CITY_1]": "Zug"}})
finally:
    _dm47.lies_daten, _dm47.restore = _alt47
_konsole47 = _puffer47.getvalue()
check(_r47a.status_code == 400 and (_r47a.get_json() or {}).get("fehler_schluessel")
      == "datei_unlesbar", f"Lesen mit Ausnahme: {_r47a.status_code}")
check(_r47b.status_code == 500 and (_r47b.get_json() or {}).get("fehler_schluessel")
      == "intern", f"Rueckwandeln mit Ausnahme: {_r47b.status_code}, "
      f"{_r47b.get_data(as_text=True)[:80]!r}")
check(_r47c.status_code == 500 and (_r47c.get_json() or {}).get("error", {})
      .get("code") == "intern", f"/v1/unmask mit Ausnahme: {_r47c.status_code}")
check("ValueError" in _konsole47,
      "die Konsole nennt die Art des Fehlers nicht mehr")
check(_GEHEIM47 not in _konsole47,
      f"Text der Ausnahme in der Konsole: {_konsole47.strip()[:160]!r}")
check("Traceback" not in _konsole47,
      "Flask schreibt einen ganzen Fehlerbericht in die Konsole")
for _r47 in (_r47a, _r47b, _r47c):
    check(_GEHEIM47 not in _r47.get_data(as_text=True),
          "Text der Ausnahme in der Antwort")
# Der Leseprozess: aus seiner Fehlerausgabe nur der Name der Ausnahme.
check(_art47(f"Traceback (most recent call last):\n  ...\nValueError: {_GEHEIM47}")
      == "ValueError", "fehlerart erkennt ValueError nicht")
check(_art47("MemoryError") == "MemoryError", "fehlerart: MemoryError")
for _zeile47 in (_GEHEIM47, f"Keller: {_GEHEIM47}", "Anna Keller", ""):
    check(_art47(_zeile47) == "unbekannt",
          f"fehlerart gibt Text weiter: {_art47(_zeile47)!r}")
if len(failures) == _n47:
    print("   OK   Konsole nennt nur die Art des Fehlers, Antwort ohne Text")

print("48. Eigene Regeln ein und aus, ohne sie zu loeschen; Beispiel ohne Datei (seit 2.10.0)")
_n48 = len(failures)
_R48 = Path(ORDNER.name) / "regeln48.yaml"
_c48 = baue(Zustand("ch", regeln_pfad=str(_R48))).test_client()
_T48 = {"text": "Dossier-Nr. 2024.118, Personen-Nr. P48213."}
# Ohne Datei: zwei Beispiele im Feld, ausgeschaltet, nichts angewendet.
_g48 = _c48.get("/api/regeln").get_json()
check(_g48.get("beispiel") is True and _g48.get("an") is False,
      f"ohne Datei: beispiel/an {_g48.get('beispiel')}/{_g48.get('an')}")
check("Dossier-Nr." in _g48.get("yaml", "") and "Personen-Nr." in _g48.get("yaml", ""),
      "die zwei Beispiele stehen nicht im Feld")
_m48 = _c48.post("/api/anonymisieren", json=_T48).get_json()["maskiert"]
check("[Dossier_" not in _m48 and "P48213" in _m48, f"Beispiel ohne Datei angewendet: {_m48}")
# Einschalten speichert und wendet an; der Satzpunkt bleibt draussen.
_p48 = _c48.put("/api/regeln", json={"yaml": _g48["yaml"], "an": True})
check(_p48.status_code == 200 and _p48.get_json().get("an") is True, f"Einschalten: {_p48.status_code}")
_m48 = _c48.post("/api/anonymisieren", json=_T48).get_json()["maskiert"]
check("[Dossier_1]" in _m48 and "[PersNr_1]." in _m48, f"eingeschaltet nicht angewendet: {_m48}")
# Ausschalten: Datei bleibt, Regeln gelten nicht, auch nicht ueber /v1.
_p48 = _c48.put("/api/regeln", json={"yaml": _g48["yaml"], "an": False})
check(_p48.get_json().get("warnung_schluessel") == "regeln_aus" and _p48.get_json().get("an") is False,
      f"Ausschalten: {_p48.get_json()}")
check(_R48.read_text(encoding="utf-8").startswith("active: false\n")
      and "Dossier-Nr." in _R48.read_text(encoding="utf-8"), "Datei nach dem Ausschalten")
_m48 = _c48.post("/api/anonymisieren", json=_T48).get_json()["maskiert"]
check("[Dossier_" not in _m48 and "P48213" in _m48, f"ausgeschaltet trotzdem angewendet: {_m48}")
_g48 = _c48.get("/api/regeln").get_json()
check(_g48.get("an") is False and _g48.get("beispiel") is False
      and "active" not in _g48.get("yaml", ""), f"GET nach dem Ausschalten: {_g48.get('an')}")
# Ohne `an` bleibt der Stand aus dem Text; ein falscher Typ ist eine Absage.
check(_c48.put("/api/regeln", json={"yaml": "rules: []", "an": "nein"}).status_code == 400,
      "`an: \"nein\"` angenommen")
check(_c48.put("/api/regeln", json={"yaml": "active: nein\nrules: []"}).status_code == 400,
      "`active: nein` in der Datei angenommen")
if len(failures) == _n48:
    print("   OK   Beispiel aus, Schalter speichert als `active:`, aus heisst nicht angewendet, Text bleibt")

print("\n49. Word direkt maskieren: ein Lauf, ein Woerterbuch, Koerper wie beim Lesen")
# Seit 3.0.0 (P30-2). Die Adresse steht im Text (ueber zwei Laeufe), in der
# Kopfzeile und im geloeschten Text; die Autorin der Aenderung in Kommentar und Eigenschaften.
# Nach dem Maskieren darf keiner der Werte mehr irgendwo in der Datei stehen,
# und derselbe Name hat ueberall denselben Platzhalter.
import zipfile as _zf49
_n49 = len(failures)
_NS49 = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
         'xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" '
         'xmlns:w14="http://schemas.microsoft.com/office/word/2010/wordml" mc:Ignorable="w14"')
_DOC49 = (f'<?xml version="1.0" encoding="UTF-8"?><w:document {_NS49}><w:body>'
          '<w:p><w:r><w:t xml:space="preserve">Sehr geehrter Herr </w:t></w:r>'
          '<w:r><w:t>Muster, Mail </w:t></w:r><w:r><w:rPr><w:b/></w:rPr><w:t>hans.mu</w:t></w:r>'
          '<w:r><w:t>ster@beispiel.ch</w:t></w:r>'
          '<w:r><w:t>, Ihre AHV-Nummer lautet 756.9217.0769.85.</w:t></w:r></w:p>'
          '<w:tbl><w:tr><w:tc><w:p><w:r><w:t>Adresse</w:t></w:r></w:p></w:tc>'
          '<w:tc><w:p><w:r><w:t>Postfach, 3011 Bern</w:t></w:r></w:p></w:tc></w:tr></w:tbl>'
          '<w:p><w:del w:author="Petra Keller" w:id="1"><w:r><w:delText>alt: hans.muster@beispiel.ch'
          '</w:delText></w:r></w:del></w:p></w:body></w:document>')
_HDR49 = (f'<?xml version="1.0"?><w:hdr {_NS49}><w:p><w:r><w:t>Betrifft: hans.muster@beispiel.ch, '
          '756.9217.0769.85</w:t></w:r></w:p></w:hdr>')
_CORE49 = ('<?xml version="1.0"?><cp:coreProperties xmlns:cp="http://schemas.'
           'openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://'
           'purl.org/dc/elements/1.1/"><dc:creator>Petra Keller</dc:creator>'
           '</cp:coreProperties>')
_b = io.BytesIO()
with _zf49.ZipFile(_b, "w", _zf49.ZIP_DEFLATED) as _z:
    _z.writestr("word/document.xml", _DOC49)
    _z.writestr("word/header1.xml", _HDR49)
    _z.writestr("docProps/core.xml", _CORE49)
_ROH49 = _b.getvalue()
_l49 = c.post("/api/lesen", data={"datei": (io.BytesIO(_ROH49), "brief.docx")},
              content_type="multipart/form-data").get_json()
_r49 = c.post("/api/anonymisieren", data={"datei": (io.BytesIO(_ROH49), "brief.docx"),
                                          "als": "docx"},
              content_type="multipart/form-data")
_a49 = _r49.get_json() or {}
check(_r49.status_code == 200 and _a49.get("word") is True,
      f"Word direkt: {_r49.status_code} {_a49.get('fehler_schluessel')}")
check(_a49.get("original") == _l49.get("original"),
      f"Koerper weicht vom gelesenen Text ab: {_a49.get('original')!r} / {_l49.get('original')!r}")
_wb49 = _a49.get("woerterbuch", {})
_ph49 = next((k for k, v in _wb49.items() if v == "hans.muster@beispiel.ch"), None)
check(_ph49 is not None and _ph49 in _a49.get("maskiert", ""),
      f"Name nicht im Woerterbuch oder nicht im Text: {_wb49}")

def _word49(wb):
    r = c.post("/api/dokument", data={"datei": (io.BytesIO(_ROH49), "brief.docx"),
                                      "woerterbuch": _json49.dumps(wb)},
               content_type="multipart/form-data")
    check(r.status_code == 200, f"/api/dokument: {r.status_code} {r.get_json(silent=True)}")
    return _zf49.ZipFile(io.BytesIO(r.data))


import json as _json49
_z49 = _word49(_wb49)
_alles49 = "".join(_z49.read(n).decode() for n in _z49.namelist())
for _wert49 in ("hans.mu", "ster@", "beispiel.ch", "756.9217", "3011", "Petra", "Keller"):
    check(_wert49 not in _alles49, f"{_wert49} steht noch in der Word-Datei")
check(_ph49 is not None and _z49.read("word/header1.xml").decode().count(_ph49) == 1,
      "die Kopfzeile hat nicht denselben Platzhalter")
# Eigener Lauf mit der Formatierung des ersten Laufs, schwarz hinterlegt und
# weiss beschriftet (seit 3.0.0, `schwarz.py`).
check('<w:b/><w:color w:val="FFFFFF"/><w:highlight w:val="black"/></w:rPr>'
      '<w:t xml:space="preserve">' + str(_ph49) in _z49.read("word/document.xml").decode(),
      "der Platzhalter steht nicht schwarz im ersten, fetten Lauf")
# Von Hand geaendert: eine Maske weg (die AHV-Nummer bleibt stehen), eine
# dazu (Postfach). Die Datei folgt dem Woerterbuch, nicht dem ersten Lauf.
_wb49b = {k: v for k, v in _wb49.items() if not v.startswith("756.")}
_wb49b["[ORG_9]"] = "Postfach"
_d49 = _word49(_wb49b).read("word/document.xml").decode()
check("756.9217.0769.85" in _d49 and "Postfach" not in _d49 and "[ORG_9]" in _d49,
      "die Datei folgt den Aenderungen von Hand nicht")
check(c.post("/api/dokument", data={"datei": (io.BytesIO(_ROH49), "brief.docx"),
                                    "woerterbuch": "[]"},
             content_type="multipart/form-data").status_code == 400,
      "ein Woerterbuch, das keines ist, wurde angenommen")
_r49 = c.post("/api/anonymisieren", data={"datei": (io.BytesIO(b"Hans"), "brief.txt"),
                                          "als": "docx"},
              content_type="multipart/form-data")
check(_r49.status_code == 400 and (_r49.get_json() or {}).get("fehler_schluessel") == "als_nur_docx",
      f"Text als Word angenommen: {_r49.status_code}")
if len(failures) == _n49:
    print("   OK   Koerper gleich, ein Platzhalter ueberall, keine Werte und Autoren mehr in der Datei")

print("\n50. PDF direkt schwaerzen: Wert aus dem Inhalt entfernt, nicht nur verdeckt")
# Seit 3.0.0 (P30-3). Der Wert steht im Fliesstext, auf Seite 2 und in einer
# Zeile mit Leerzeilen davor (der Dienst strafft sie, die Spannen muessen
# trotzdem treffen). Dazu Angaben, Lesezeichen, Notiz, Link und Anhang mit
# dem Namen. Gegenprobe gegen «nur ein Kasten darueber»: kein Datenstrom der
# fertigen Datei enthaelt den Wert noch, ausgepackt.
_n50 = len(failures)
try:
    import pymupdf as _pm50
except ImportError:
    _pm50 = None
    print("   (ohne pymupdf: PDF nicht geprueft)")
if _pm50 is not None:
    _d50 = _pm50.open()
    _s50 = _d50.new_page()
    _s50.insert_text((72, 72), "Mail an hans.muster@beispiel.ch, AHV 756.9217.0769.85.")
    _s50.insert_text((72, 90), "   ")
    _s50.insert_text((72, 108), "   ")
    _s50.insert_text((72, 126), "Zweite Zeile: Postfach 12, Bern")
    _s50.add_text_annot((300, 300), "Notiz: hans.muster@beispiel.ch")
    _s50.insert_link({"kind": _pm50.LINK_URI, "from": _pm50.Rect(300, 500, 400, 520),
                      "uri": "mailto:hans.muster@beispiel.ch"})
    _d50.new_page().insert_text((72, 72), "Seite 2: hans.muster@beispiel.ch")
    _d50.set_metadata({"author": "hans.muster@beispiel.ch", "title": "Brief"})
    _d50.set_toc([[1, "hans.muster@beispiel.ch", 1]])
    _d50.embfile_add("anhang.txt", b"hans.muster@beispiel.ch")
    _ROH50 = _d50.tobytes()
    _l50 = c.post("/api/lesen", data={"datei": (io.BytesIO(_ROH50), "brief.pdf")},
                  content_type="multipart/form-data").get_json()
    _a50 = c.post("/api/anonymisieren", json={"text": _l50["original"]}).get_json()
    _wb50 = _a50["woerterbuch"]
    check("hans.muster@beispiel.ch" in _wb50.values() and "756.9217.0769.85" in _wb50.values(),
          f"E-Mail oder AHV nicht im Woerterbuch: {_wb50}")

    def _pdf50(wb, name="brief.pdf", roh=_ROH50):
        return c.post("/api/dokument", data={"datei": (io.BytesIO(roh), name),
                                             "woerterbuch": _json49.dumps(wb)},
                      content_type="multipart/form-data")

    def _stroeme50(roh):
        with _pm50.open(stream=roh, filetype="pdf") as d:
            teile = [d.xref_object(x) for x in range(1, d.xref_length())]
            teile += [(d.xref_stream(x) or b"").decode("latin-1")
                      for x in range(1, d.xref_length()) if d.xref_is_stream(x)]
        return "\n".join(teile)

    _r50 = _pdf50(_wb50)
    check(_r50.status_code == 200 and _r50.mimetype == "application/pdf",
          f"/api/dokument PDF: {_r50.status_code} {_r50.get_json(silent=True)}")
    if _r50.status_code == 200:
        _roh50 = _r50.data
        _alles50 = _stroeme50(_roh50)
        for _w50 in ("hans.muster", "beispiel.ch", "756.9217"):
            check(_w50 not in _alles50, f"{_w50} steht noch in einem Strom der PDF-Datei")
        with _pm50.open(stream=_roh50, filetype="pdf") as _x50:
            _t50 = "".join(s.get_text() for s in _x50)
            check(not _x50.get_toc() and not (_x50.metadata or {}).get("author")
                  and not _x50.embfile_count()
                  and not any(list(s.annots() or ()) or s.get_links() for s in _x50),
                  "Lesezeichen, Angaben, Anhang, Notiz oder Link noch da")
        _ph50 = next(k for k, v in _wb50.items() if v == "hans.muster@beispiel.ch")
        check(_t50.count(_ph50) == 2, f"Platzhalter nicht auf beiden Seiten: {_t50!r}")
        check("Zweite Zeile" in _t50 and "Postfach 12" in _t50 and "Seite 2:" in _t50,
              f"Nachbartext beschaedigt: {_t50!r}")
    # Von Hand: AHV-Maske weg, Postfach dazu. Das PDF folgt dem Woerterbuch.
    _wb50b = {k: v for k, v in _wb50.items() if not v.startswith("756.")}
    _wb50b["[ORG_9]"] = "Postfach"
    _r50 = _pdf50(_wb50b)
    if _r50.status_code == 200:
        with _pm50.open(stream=_r50.data, filetype="pdf") as _x50:
            _t50 = "".join(s.get_text() for s in _x50)
        check("756.9217.0769.85" in _t50 and "Postfach" not in _t50 and "[ORG_9]" in _t50,
              f"das PDF folgt den Aenderungen von Hand nicht: {_t50!r}")
    _r50 = _pdf50(_wb50, name="brief.zip", roh=b"Hans")
    check(_r50.status_code == 400
          and (_r50.get_json() or {}).get("fehler_schluessel") == "dokument_format",
          f"ZIP als Dokument angenommen: {_r50.status_code}")
if len(failures) == _n50:
    print("   OK   Wert in keinem Strom mehr, Platzhalter auf jeder Seite, Angaben/Lesezeichen/Notiz/Link/Anhang weg")

print("\n51. Gescannte Seite: Texterkennung beim Lesen, Balken im Bild beim Schwaerzen")
# Seit 3.0.0. Seite 1 ist ein Bild des Briefs (keine Textebene), darueber
# eine verschobene unsichtbare Textebene wie von einem Scanner; Seite 2 ist
# digital. Lesen liefert den erkannten Text und meldet die Seite; das
# Schwaerzen leert die Bildpunkte unter den Werten, nimmt die unsichtbare
# Ebene ganz weg, und eine neue Texterkennung des fertigen PDF findet keinen
# Wert mehr. Ohne Sprachdaten wird nichts geschwaerzt, sondern abgewiesen.
_n51 = len(failures)
if _pm50 is not None:
    from core.dokumente import ocr as _ocr51
    from core.dokumente import pdf_maske as _pdfm51
    _q51 = _pm50.open()
    _s51 = _q51.new_page()
    for _i51, _z51 in enumerate(("Sehr geehrter Herr Hans Muster", "Mail hans.muster@beispiel.ch, "
                                 "AHV 756.9217.0769.85.", "Freundliche Gruesse aus Bern")):
        _s51.insert_text((72, 90 + 20 * _i51), _z51, fontsize=12, fontname="tiro")
    _bild51 = _s51.get_pixmap(dpi=200, colorspace=_pm50.csGRAY).tobytes("png")
    _d51 = _pm50.open()
    _p51 = _d51.new_page()
    _p51.insert_image(_p51.rect, stream=_bild51)
    _p51.insert_text((90, 400), "Hans Muster 756.9217.0769.85", render_mode=3)
    _d51.new_page().insert_text((72, 72), "Digital: Hans Muster, Bern")
    _ROH51 = _d51.tobytes()
    _r51 = c.post("/api/lesen", data={"datei": (io.BytesIO(_ROH51), "scan.pdf")},
                  content_type="multipart/form-data")
    _l51 = _r51.get_json() or {}
    _orig51 = _l51.get("original", "")
    check(_ocr51.verfuegbar(), "Sprachdaten der Texterkennung fehlen oder sind veraendert")
    check("hans.muster@beispiel.ch" in _orig51 and "756.9217.0769.85" in _orig51
          and "Hans Muster" in _orig51, f"Scan nicht erkannt: {_orig51!r}")
    check(any(h.get("schluessel") == "pdf_erkannt" for h in _l51.get("hinweise", [])),
          f"Hinweis auf die Texterkennung fehlt: {_l51.get('hinweise')}")
    _wb51 = {"[PERSON_1]": "Hans Muster", "[EMAIL_1]": "hans.muster@beispiel.ch",
             "[AHV_1]": "756.9217.0769.85"}
    _r51 = _pdf50(_wb51, name="scan.pdf", roh=_ROH51)
    check(_r51.status_code == 200, f"Scan nicht geschwaerzt: {_r51.status_code} "
                                   f"{_r51.get_json(silent=True)}")
    if _r51.status_code == 200:
        _alles51 = _stroeme50(_r51.data)
        for _w51 in ("Muster", "beispiel.ch", "756.9217"):
            check(_w51 not in _alles51, f"{_w51} steht noch in der Datei (Textebene?)")
        with _pm50.open(stream=_r51.data, filetype="pdf") as _x51:
            _e51 = _x51[0]
            _neu51 = _e51.get_text(textpage=_ocr51.textseite(_e51))
            _dig51 = _x51[1].get_text()
            # Das Bild allein, ohne die Balken darueber: ein schwarzer Kasten
            # ueber stehen gebliebenen Bildpunkten ist das klassische Leck.
            for _bx51 in _e51.get_images(full=True):
                _pix51 = _pm50.Pixmap(_x51, _bx51[0])
                _y51, _, _bt51, _ = _ocr51.bild_lesen(_pix51.tobytes("png"), "png")
                _y51.close()
                for _w51 in ("Muster", "beispiel", "756.9217"):
                    check(_w51 not in _bt51, f"{_w51} steht noch in den Bildpunkten: {_bt51!r}")
        for _w51 in ("Muster", "beispiel", "756.9217"):
            check(_w51 not in _neu51, f"{_w51} ist im geschwaerzten Bild noch lesbar: {_neu51!r}")
        check("Bern" in _neu51 and "geehrter" in _neu51 and "[AHV_1]" in _alles51,
              f"Nachbartext oder Platzhalter fehlt: {_neu51!r}")
        check("Digital:" in _dig51 and "Bern" in _dig51 and "Muster" not in _dig51,
              f"digitale Seite falsch geschwaerzt: {_dig51!r}")
    # Eine Stelle, die nicht zum Text passt (eine andere Texterkennung als
    # beim Lesen), bricht ab, statt daneben zu schwaerzen.
    try:
        _pdfm51.schwaerzen(_ROH51, [(0, 4, "[X_1]", "Nein")])
        check(False, "eine Stelle mit falschem Wert wurde geschwaerzt")
    except (Exception, SystemExit) as _e51x:  # noqa: BLE001
        check(getattr(_e51x, "schluessel", None) == "pdf_karte", f"falscher Abbruch: {_e51x!r}")
    # Ohne Sprachdaten: abgewiesen, nicht geschwaerzt.
    _alt51 = _ocr51.ORDNER
    try:
        _ocr51.ORDNER = _alt51 / "fehlt"
        _ocr51.verfuegbar.cache_clear()
        _pdfm51.schwaerzen(_ROH51, [])
        check(False, "ohne Sprachdaten wurde ein Scan geschwaerzt")
    except (Exception, SystemExit) as _e51x:  # noqa: BLE001
        check(getattr(_e51x, "schluessel", None) == "pdf_scan_nicht",
              f"ohne Sprachdaten falscher Abbruch: {_e51x!r}")
    finally:
        _ocr51.ORDNER = _alt51
        _ocr51.verfuegbar.cache_clear()
if len(failures) == _n51:
    print("   OK   Scan gelesen und gemeldet, Bildpunkte und unsichtbare Ebene weg, Nachlese leer")

print("\n52. Bilder in Word: Text erkannt, im Bild geschwaerzt, Bild ohne Wert unberuehrt")
# Seit 3.0.0. Die AHV-Nummer steht NUR im Bild: sie muss trotzdem ins
# Woerterbuch, und im fertigen Bild darf die Texterkennung sie nicht mehr
# finden. Ein Bild ohne Text bleibt Byte fuer Byte; es wird gemeldet.
_n52 = len(failures)
if _pm50 is not None:
    _q52 = _pm50.open()
    _s52 = _q52.new_page(width=420, height=110)
    _s52.insert_text((20, 40), "Ausweis von Hans Muster", fontsize=14)
    _s52.insert_text((20, 72), "AHV 756.9217.0769.85", fontsize=14)
    _bild52 = _s52.get_pixmap(dpi=150).tobytes("png")
    _leer52 = _pm50.Pixmap(_pm50.csRGB, _pm50.IRect(0, 0, 60, 40), False)
    _leer52.clear_with(255)
    _leer52 = _leer52.tobytes("png")
    _b52 = io.BytesIO()
    with _zf49.ZipFile(_b52, "w", _zf49.ZIP_DEFLATED) as _z:
        _z.writestr("word/document.xml", _DOC49.replace("Postfach, 3011 Bern", "siehe Bild"))
        _z.writestr("word/media/image1.png", _bild52)
        _z.writestr("word/media/image2.png", _leer52)
    _ROH52 = _b52.getvalue()
    _r52 = c.post("/api/anonymisieren", data={"datei": (io.BytesIO(_ROH52), "brief.docx"),
                                              "als": "docx"},
                  content_type="multipart/form-data")
    _a52 = _r52.get_json() or {}
    _wb52 = _a52.get("woerterbuch", {})
    check(_r52.status_code == 200 and "756.9217.0769.85" in _wb52.values(),
          f"AHV aus dem Bild nicht im Woerterbuch: {_r52.status_code} {_wb52}")
    check("Ausweis" not in _a52.get("original", ""),
          "der Bildtext steht im Koerper statt dahinter")
    check(any("t_fotos" in (h.get("werte") or {}).get("teile", [])
              for h in _a52.get("hinweise", [])),
          f"das Bild ohne Text wird nicht gemeldet: {_a52.get('hinweise')}")
    _r52 = c.post("/api/dokument", data={"datei": (io.BytesIO(_ROH52), "brief.docx"),
                                         "woerterbuch": _json49.dumps(_wb52)},
                  content_type="multipart/form-data")
    check(_r52.status_code == 200, f"/api/dokument mit Bild: {_r52.status_code} "
                                   f"{_r52.get_json(silent=True)}")
    if _r52.status_code == 200:
        _z52 = _zf49.ZipFile(io.BytesIO(_r52.data))
        _neu52 = _z52.read("word/media/image1.png")
        check(_neu52 != _bild52 and _neu52.startswith(b"\x89PNG"),
              "das Bild mit Wert ist unveraendert oder kein PNG mehr")
        check(_pm50.Pixmap(_neu52).width == _pm50.Pixmap(_bild52).width,
              "das geschwaerzte Bild hat eine andere Groesse")
        _x52, _, _t52, _ = _ocr51.bild_lesen(_neu52, "png")
        _x52.close()
        check("756.9217" not in _t52 and "Ausweis" in _t52,
              f"AHV im Bild noch lesbar oder Nachbartext weg: {_t52!r}")
        check(_z52.read("word/media/image2.png") == _leer52,
              "ein Bild ohne Wert wurde veraendert")
if len(failures) == _n52:
    print("   OK   Wert nur im Bild im Woerterbuch, im Bild geschwaerzt, leeres Bild unberuehrt")

print("\n53. Bild auf einer Textseite im PDF: gelesen, gemeldet, im Bild geschwaerzt")
# Seit 3.0.0. Ein Brief mit Text und einem eingefuegten Ausweis. Die AHV-Nummer
# steht nur im Bild: sie muss in den Lesetext (hinter den Text der Seite),
# und nach dem Schwaerzen darf sie weder im Bild allein noch auf der
# gerenderten Seite stehen. Der Text der Seite bleibt Text.
_n53 = len(failures)
if _pm50 is not None:
    _q53 = _pm50.open()
    _s53 = _q53.new_page(width=300, height=80)
    _s53.insert_text((10, 30), "Ausweis Hans Muster", fontsize=14)
    _s53.insert_text((10, 60), "AHV 756.9217.0769.85", fontsize=14)
    _d53 = _pm50.open()
    _p53 = _d53.new_page()
    _p53.insert_text((72, 72), "Sehr geehrte Frau Keller, anbei der Ausweis.")
    _p53.insert_image(_pm50.Rect(72, 100, 372, 180),
                      stream=_s53.get_pixmap(dpi=200).tobytes("png"))
    _p53.insert_text((72, 220), "Freundliche Gruesse aus Bern")
    _ROH53 = _d53.tobytes()
    _l53 = c.post("/api/lesen", data={"datei": (io.BytesIO(_ROH53), "brief.pdf")},
                  content_type="multipart/form-data").get_json() or {}
    _o53 = _l53.get("original", "")
    check("756.9217.0769.85" in _o53 and _o53.startswith("Sehr geehrte"),
          f"Bildtext nicht hinter dem Seitentext: {_o53!r}")
    check(any(h.get("schluessel") == "pdf_bildtext" for h in _l53.get("hinweise", [])),
          f"Hinweis auf gelesene Bilder fehlt: {_l53.get('hinweise')}")
    _r53 = _pdf50({"[AHV_1]": "756.9217.0769.85", "[PERSON_1]": "Hans Muster"},
                  name="brief.pdf", roh=_ROH53)
    check(_r53.status_code == 200, f"Bild auf Textseite nicht geschwaerzt: "
                                   f"{_r53.status_code} {_r53.get_json(silent=True)}")
    if _r53.status_code == 200:
        with _pm50.open(stream=_r53.data, filetype="pdf") as _x53:
            _e53 = _x53[0]
            _t53 = _e53.get_text()
            _g53 = _e53.get_text(textpage=_ocr51.textseite(_e53))
            _b53 = ""
            for _bx53 in _e53.get_images(full=True):
                _y53, _, _bt53, _ = _ocr51.bild_lesen(
                    _pm50.Pixmap(_x53, _bx53[0]).tobytes("png"), "png")
                _y53.close()
                _b53 += _bt53
        for _w53 in ("756.9217", "Muster"):
            check(_w53 not in _g53 and _w53 not in _b53,
                  f"{_w53} im Bild noch lesbar: {_g53!r} / {_b53!r}")
        check("Sehr geehrte Frau Keller" in _t53 and "Bern" in _t53 and "Ausweis" in _b53,
              f"Seitentext oder Nachbarwort im Bild beschaedigt: {_t53!r} / {_b53!r}")
if len(failures) == _n53:
    print("   OK   Bildtext gelesen und gemeldet, im Bild geschwaerzt, Seitentext unberuehrt")

print("\n54. Bilddateien: gelesen, im Bild geschwaerzt, als Bild zurueck (FA-080)")
# Seit 3.0.0. Ein PNG und ein JPEG mit Namen und AHV-Nummer. Zurueck kommt
# dasselbe Format in derselben Groesse, der Wert ist auch fuer eine neue
# Texterkennung weg, das Nachbarwort bleibt. Das JPEG traegt eine EXIF-Angabe
# mit einem Namen: sie darf nicht mitkommen.
_n54 = len(failures)
if _pm50 is not None:
    _q54 = _pm50.open()
    _s54 = _q54.new_page(width=300, height=80)
    _s54.insert_text((10, 30), "Ausweis Hans Muster", fontsize=14)
    _s54.insert_text((10, 60), "AHV 756.9217.0769.85", fontsize=14)
    _pix54 = _s54.get_pixmap(dpi=200)
    _png54 = _pix54.tobytes("png")
    _jpg54 = _pix54.tobytes("jpeg", jpg_quality=95)
    # Ein APP1-Abschnitt (EXIF) gleich hinter SOI, mit einem Namen darin.
    _exif54 = b"Exif\x00\x00Kamera von Hans Muster"
    _jpg54 = (_jpg54[:2] + b"\xff\xe1" + (len(_exif54) + 2).to_bytes(2, "big")
              + _exif54 + _jpg54[2:])
    _wb54 = {"[AHV_1]": "756.9217.0769.85", "[PERSON_1]": "Hans Muster"}
    for _name54, _roh54, _art54 in (("ausweis.png", _png54, "image/png"),
                                    ("ausweis.jpeg", _jpg54, "image/jpeg")):
        _l54 = c.post("/api/lesen", data={"datei": (io.BytesIO(_roh54), _name54)},
                      content_type="multipart/form-data")
        _j54 = _l54.get_json() or {}
        check(_l54.status_code == 200 and "756.9217.0769.85" in _j54.get("original", ""),
              f"{_name54} nicht gelesen: {_l54.status_code} {_j54!r}")
        check(any(h.get("schluessel") == "bild_erkannt" for h in _j54.get("hinweise", [])),
              f"{_name54}: Hinweis bild_erkannt fehlt: {_j54.get('hinweise')}")
        _r54 = _pdf50(_wb54, name=_name54, roh=_roh54)
        check(_r54.status_code == 200 and _r54.mimetype == _art54,
              f"{_name54} nicht geschwaerzt: {_r54.status_code} {_r54.mimetype} "
              f"{_r54.get_json(silent=True)}")
        if _r54.status_code == 200:
            _x54 = _pm50.Pixmap(_r54.data)
            check((_x54.width, _x54.height) == (_pix54.width, _pix54.height),
                  f"{_name54}: Groesse {_x54.width}x{_x54.height} statt "
                  f"{_pix54.width}x{_pix54.height}")
            _y54, _, _t54, _ = _ocr51.bild_lesen(_r54.data, _art54.split("/")[1])
            _y54.close()
            for _w54 in ("756.9217", "Muster"):
                check(_w54 not in _t54, f"{_name54}: {_w54} im Bild noch lesbar: {_t54!r}")
            check("Ausweis" in _t54, f"{_name54}: Nachbarwort beschaedigt: {_t54!r}")
            check(b"Exif" not in _r54.data and b"Muster" not in _r54.data,
                  f"{_name54}: Angaben der Datei kommen mit")
    # Ein Bild ohne Text ist ein leerer Befund, keine Entwarnung.
    _leer54 = _pm50.Pixmap(_pm50.csRGB, _pm50.IRect(0, 0, 200, 100), False)
    _leer54.clear_with(255)
    _l54 = c.post("/api/lesen", data={"datei": (io.BytesIO(_leer54.tobytes("png")),
                                                "foto.png")},
                  content_type="multipart/form-data")
    check(_l54.status_code == 400 and "bild_ohne_text" in _l54.get_data(as_text=True),
          f"Bild ohne Text nicht als leerer Befund gemeldet: {_l54.status_code} "
          f"{_l54.get_data(as_text=True)[:200]}")
    # Ein TIFF mit zwei Seiten (Scanner, Fax) kommt als PDF mit zwei Seiten
    # zurueck, ohne die Werte (seit 3.5.0). Von Hand gebaut: Graustufen, ungepresst.
    def _tiff54(bilder: list, bits: int = 8, predictor: int = 1) -> bytes:
        aus = b"II*\x00" + (8).to_bytes(4, "little")
        for nr, p in enumerate(bilder):
            daten = len(aus) + 2 + 10 * 12 + 4
            felder = ((256, 4, p.width), (257, 4, p.height), (258, 3, bits), (259, 3, 1), (262, 3, 1),
                      (273, 4, daten), (277, 3, 1), (278, 4, p.height), (279, 4, len(p.samples)), (317, 3, predictor))
            aus += len(felder).to_bytes(2, "little")
            for marke, art, wert in felder:
                aus += (marke.to_bytes(2, "little") + art.to_bytes(2, "little") + (1).to_bytes(4, "little")
                        + wert.to_bytes(4, "little"))
            ende = daten + len(p.samples)
            aus += (0 if nr == len(bilder) - 1 else ende).to_bytes(4, "little") + p.samples
        return aus

    _grau54 = [_pm50.Pixmap(_pm50.csGRAY, _pix54)]
    _s54.insert_text((210, 30), "Olten", fontsize=14)
    _grau54.append(_s54.get_pixmap(dpi=200, colorspace=_pm50.csGRAY))
    _l54 = c.post("/api/lesen", data={"datei": (io.BytesIO(_tiff54(_grau54)), "fax.tif")},
                  content_type="multipart/form-data")
    _o54 = (_l54.get_json() or {}).get("original", "")
    check(_l54.status_code == 200 and _o54.count("756.9217.0769.85") == 2 and "Olten" in _o54,
          f"TIFF mit zwei Seiten: {_l54.status_code} {_o54!r}")
    _r54 = _pdf50(_wb54, name="fax.tif", roh=_tiff54(_grau54))
    check(_r54.status_code == 200 and _r54.mimetype == "application/pdf"
          and "fax_masc_and_tags.pdf" in _r54.headers.get("Content-Disposition", ""),
          f"TIFF nicht als PDF zurueck: {_r54.status_code} {_r54.mimetype} {_r54.headers.get('Content-Disposition')}")
    if _r54.mimetype == "application/pdf":
        with _pm50.open(stream=_r54.data) as _d54:
            check(_d54.page_count == 2, f"TIFF: {_d54.page_count} Seiten zurueck")
            for _p54 in _d54:
                _y54, _, _t54, _ = _ocr51.bild_lesen(_p54.get_pixmap(dpi=200).tobytes("png"), "png")
                _y54.close()
                check("Ausweis" in _t54 and "756.9217" not in _t54 and "Muster" not in _t54,
                      f"TIFF Seite {_p54.number}: {_t54!r}")
    # 16 Bit mit Predictor liest MuPDF verschmiert, ohne es zu merken: abweisen.
    for _roh54 in (_tiff54(_grau54[:1], 16, 2), _tiff54(_grau54, 16, 2)):
        _l54 = c.post("/api/lesen", data={"datei": (io.BytesIO(_roh54), "foto.tif")},
                      content_type="multipart/form-data")
        check(_l54.status_code == 400 and "bild_format" in _l54.get_data(as_text=True),
              f"TIFF mit 16 Bit nicht abgewiesen: {_l54.status_code} {_l54.get_data(as_text=True)[:200]}")
    # WebP oeffnet PyMuPDF nicht: abweisen mit Ausweg, nicht als Binaerdatei.
    _l54 = c.post("/api/lesen", data={"datei": (io.BytesIO(b"RIFF\x00\x00\x00\x00WEBP"),
                                                "foto.webp")},
                  content_type="multipart/form-data")
    check(_l54.status_code == 400 and "bild_format" in _l54.get_data(as_text=True),
          f"WebP nicht mit bild_format abgewiesen: {_l54.status_code} "
          f"{_l54.get_data(as_text=True)[:200]}")
if len(failures) == _n54:
    print("   OK   PNG und JPEG gelesen, im Bild geschwaerzt, gleiche Groesse, ohne EXIF; "
          "TIFF mit zwei Seiten als PDF; leeres Bild, 16-Bit-TIFF und WebP abgewiesen")

print("\n55. PowerPoint, Excel, OpenDocument maskiert als Datei (FA-081)")
# Seit 3.0.0. Ueber den Dienst und den Leseprozess: dieselbe Datei kommt als
# .pptx zurueck, der Wert ist in keinem Teil mehr, das Nachbarwort bleibt.
_n55 = len(failures)
_P55 = "http://schemas.openxmlformats.org/presentationml/2006/main"
_A55 = "http://schemas.openxmlformats.org/drawingml/2006/main"
_R55 = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_PR55 = "http://schemas.openxmlformats.org/package/2006/relationships"
_b55 = io.BytesIO()
with _zf_api.ZipFile(_b55, "w") as _z55:
    _z55.writestr("_rels/.rels", f'<Relationships xmlns="{_PR55}"><Relationship Id="r1" '
                  f'Type="{_R55}/officeDocument" Target="ppt/presentation.xml"/></Relationships>')
    _z55.writestr("ppt/presentation.xml", f'<p:presentation xmlns:p="{_P55}" xmlns:r="{_R55}">'
                  '<p:sldIdLst><p:sldId id="256" r:id="r2"/></p:sldIdLst></p:presentation>')
    _z55.writestr("ppt/_rels/presentation.xml.rels", f'<Relationships xmlns="{_PR55}">'
                  f'<Relationship Id="r2" Type="{_R55}/slide" Target="slides/slide1.xml"/>'
                  '</Relationships>')
    _z55.writestr("ppt/slides/slide1.xml", f'<p:sld xmlns:p="{_P55}" xmlns:a="{_A55}">'
                  '<p:cSld><p:spTree><p:sp><p:txBody><a:p><a:r><a:t>Projekt mit Hans Muster'
                  '</a:t></a:r></a:p></p:txBody></p:sp></p:spTree></p:cSld></p:sld>')
_r55 = c.post("/api/dokument", data={"datei": (io.BytesIO(_b55.getvalue()), "folien.pptx"),
                                     "woerterbuch": _json49.dumps({"[PERSON_1]": "Hans Muster"})},
              content_type="multipart/form-data")
check(_r55.status_code == 200 and _r55.mimetype.endswith("presentationml.presentation"),
      f"PowerPoint nicht maskiert: {_r55.status_code} {_r55.get_json(silent=True)}")
if _r55.status_code == 200:
    _f55 = _zf_api.ZipFile(io.BytesIO(_r55.data)).read("ppt/slides/slide1.xml").decode()
    check("Projekt mit </a:t>" in _f55 and "<a:highlight><a:srgbClr val=\"000000\"/>"
          "</a:highlight></a:rPr><a:t>[PERSON_1]</a:t>" in _f55 and "Muster" not in _f55,
          f"Folie nicht maskiert: {_f55}")
# Excel und OpenDocument ueber denselben Weg (Endung und Dateityp).
_xb55 = io.BytesIO()
_S55 = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
with _zf_api.ZipFile(_xb55, "w") as _z55:
    _z55.writestr("_rels/.rels", f'<Relationships xmlns="{_PR55}"><Relationship Id="r1" '
                  f'Type="{_R55}/officeDocument" Target="xl/workbook.xml"/></Relationships>')
    _z55.writestr("xl/workbook.xml", f'<workbook xmlns="{_S55}" xmlns:r="{_R55}"><sheets>'
                  '<sheet name="Blatt" sheetId="1" r:id="r2"/></sheets></workbook>')
    _z55.writestr("xl/_rels/workbook.xml.rels", f'<Relationships xmlns="{_PR55}">'
                  f'<Relationship Id="r2" Type="{_R55}/worksheet" '
                  'Target="worksheets/sheet1.xml"/></Relationships>')
    _z55.writestr("xl/worksheets/sheet1.xml", f'<worksheet xmlns="{_S55}"><sheetData><row r="1">'
                  '<c r="A1" t="inlineStr"><is><t>Hans Muster</t></is></c>'
                  '<c r="B1"><v>791234567</v></c></row></sheetData></worksheet>')
_ob55 = io.BytesIO()
with _zf_api.ZipFile(_ob55, "w") as _z55:
    _z55.writestr("mimetype", "application/vnd.oasis.opendocument.text")
    _z55.writestr("content.xml", '<office:document-content xmlns:office="urn:oasis:names:tc:'
                  'opendocument:xmlns:office:1.0" xmlns:text="urn:oasis:names:tc:opendocument:'
                  'xmlns:text:1.0"><office:body><office:text><text:p>Brief an Hans Muster'
                  '</text:p></office:text></office:body></office:document-content>')
for _e55, _b55x, _teil55, _mime55 in (
        (".xlsx", _xb55, "xl/worksheets/sheet1.xml", "spreadsheetml.sheet"),
        (".odt", _ob55, "content.xml", "opendocument.text")):
    _r55 = c.post("/api/dokument", data={
        "datei": (io.BytesIO(_b55x.getvalue()), "datei" + _e55),
        "woerterbuch": _json49.dumps({"[PERSON_1]": "Hans Muster", "[TEL_1]": "791234567"})},
        content_type="multipart/form-data")
    check(_r55.status_code == 200 and _r55.mimetype.endswith(_mime55),
          f"{_e55} nicht maskiert: {_r55.status_code} {_r55.get_json(silent=True)}")
    if _r55.status_code == 200:
        _f55 = _zf_api.ZipFile(io.BytesIO(_r55.data)).read(_teil55).decode()
        check("[PERSON_1]" in _f55 and "Muster" not in _f55 and "791234567" not in _f55,
              f"{_e55}: nicht maskiert: {_f55}")
if len(failures) == _n55:
    print("   OK   .pptx, .xlsx, .odt zurueck, Wert ersetzt, Nachbarwort bleibt")

print("\n56. Ohne Tags: Word mit Block, PDF mit leerem Balken, `tags` nur 0 oder 1")
# Seit 3.0.0 (Haekchen «Tags» in 02). Ueber den Leseprozess, der den Schalter
# aus der Kopfzeile setzt: ohne Tags steht kein Platzhalter in der Datei.
_n56 = len(failures)
_PH56 = re.compile(r"\[[A-Z0-9_]+_\d+[a-z]*\]")
_BLOCK56 = "\u2588" * 6
_r56 = c.post("/api/dokument", data={"datei": (io.BytesIO(_ROH49), "brief.docx"),
                                     "woerterbuch": _json49.dumps(_wb49), "tags": "0"},
              content_type="multipart/form-data")
check(_r56.status_code == 200, f"Word ohne Tags: {_r56.status_code} {_r56.get_json(silent=True)}")
if _r56.status_code == 200:
    _z56 = _zf49.ZipFile(io.BytesIO(_r56.data))
    _a56 = "".join(_z56.read(n).decode() for n in _z56.namelist())
    _d56 = _z56.read("word/document.xml").decode()
    check(not _PH56.search(_a56), f"Word: Platzhalter lesbar: {_PH56.findall(_a56)[:3]}")
    check('<w:color w:val="000000"/><w:highlight w:val="black"/></w:rPr>'
          '<w:t xml:space="preserve">' + _BLOCK56 in _d56,
          "Word: kein schwarzer Block auf Schwarz")
    check("hans.muster@beispiel.ch" not in _a56 and "756.9217" not in _a56,
          "Word: ein Wert steht noch in der Datei")
if _pm50 is not None:
    _r56 = c.post("/api/dokument", data={"datei": (io.BytesIO(_ROH50), "brief.pdf"),
                                         "woerterbuch": _json49.dumps(_wb50), "tags": "0"},
                  content_type="multipart/form-data")
    check(_r56.status_code == 200, f"PDF ohne Tags: {_r56.status_code}")
    if _r56.status_code == 200:
        with _pm50.open(stream=_r56.data, filetype="pdf") as _p56:
            _t56 = "".join(s.get_text() for s in _p56)
        check(not _PH56.search(_t56) and "hans.muster" not in _t56,
              f"PDF ohne Tags: Platzhalter oder Wert im Text: {_t56!r}")
    # Mit Tags (Vorgabe) steht der Platzhalter weiss im Balken.
    with _pm50.open(stream=_pdf50(_wb50).data, filetype="pdf") as _p56:
        check(_PH56.search(_p56[0].get_text()) is not None,
              "PDF mit Tags: kein Platzhalter im Balken")
_r56 = c.post("/api/dokument", data={"datei": (io.BytesIO(_ROH49), "brief.docx"),
                                     "woerterbuch": _json49.dumps(_wb49), "tags": "ja"},
              content_type="multipart/form-data")
check(_r56.status_code == 400 and (_r56.get_json() or {}).get("fehler_schluessel") == "feld_tags",
      f"`tags=ja` angenommen: {_r56.status_code}")
if len(failures) == _n56:
    print("   OK   Word mit Block, PDF ohne Schrift im Balken, Vorgabe mit Tags, 400 bei Unsinn")

print("\n57. Gegenpruefung 12.12.2026: Nebenstellen in Word, PDF gedreht, umbrochen, am Rand")
# G3 und Qwen 1a-2: Formularfeld, Inhaltssteuerelement, Vorlage, eigene
# Eigenschaft, eigener customXml-Teil, Alternativtext. G1: senkrechter Text.
# G2: Name ueber einen Zeilenumbruch. Qwen 1a-1: Text ausserhalb der Seite.
_n57 = len(failures)
_W57 = "Lukas Brülhart"
_wb57 = {"[FULLNAME_1]": _W57, "[PHONE_1]": "079 412 88 31"}
_D57 = (f'<w:document {_NS49} xmlns:wp="urn:wp"><w:body>'
        f'<w:p><w:r><w:t>Brief an {_W57}.</w:t></w:r></w:p>'
        '<w:p><w:r><w:fldChar w:fldCharType="begin"><w:ffData><w:name w:val="Kunde"/>'
        f'<w:textInput><w:default w:val="{_W57}"/></w:textInput></w:ffData></w:fldChar></w:r></w:p>'
        f'<w:sdt><w:sdtPr><w:alias w:val="Kunde {_W57}"/><w:tag w:val="079 412 88 31"/></w:sdtPr>'
        '<w:sdtContent><w:p><w:r><w:t>Inhalt</w:t></w:r></w:p></w:sdtContent></w:sdt>'
        f'<w:p><w:r><wp:docPr id="1" name="Bild" altTxt="{_W57}"/></w:r></w:p>'
        '<w:p><w:r><w:t>Unterschrift: Lukas</w:t></w:r></w:p><w:p><w:r><w:t>Brülhart</w:t>'
        '</w:r></w:p><w:sectPr/></w:body></w:document>')
_b57 = io.BytesIO()
with _zf49.ZipFile(_b57, "w") as _z:
    _z.writestr("word/document.xml", _D57)
    _z.writestr("docProps/app.xml", f'<Properties xmlns="urn:a"><Template>Vorlage {_W57}.dotx'
                '</Template><AppVersion>16.0000</AppVersion></Properties>')
    _z.writestr("docProps/custom.xml", f'<Properties xmlns="urn:c"><property pid="2" '
                f'name="Kunde {_W57}"><v>x</v></property></Properties>')
    _z.writestr("customXml/extraData.xml", f"<kunde>{_W57}</kunde>")
_r57 = c.post("/api/dokument", data={"datei": (io.BytesIO(_b57.getvalue()), "brief.docx"),
                                     "woerterbuch": _json49.dumps(_wb57)},
              content_type="multipart/form-data")
check(_r57.status_code == 200, f"Word mit Nebenstellen: {_r57.status_code} {_r57.get_json(silent=True)}")
if _r57.status_code == 200:
    _z57 = _zf49.ZipFile(io.BytesIO(_r57.data))
    _a57 = {n: _z57.read(n).decode() for n in _z57.namelist()}
    _rest57 = [n for n, t in _a57.items() if "Brülhart" in t or "412 88" in t]
    check(not _rest57, f"Word: Wert in {_rest57}")
    check('w:tag w:val="[PHONE_1]"' in _a57["word/document.xml"],
          "Word: Inhaltssteuerelement nicht ersetzt")
if _pm50 is not None:
    def _pdf57(seite_bauen):
        d = _pm50.open()
        seite_bauen(d.new_page())
        r = c.post("/api/dokument", data={"datei": (io.BytesIO(d.tobytes()), "x.pdf"),
                                          "woerterbuch": _json49.dumps(_wb57)},
                   content_type="multipart/form-data")
        if r.status_code != 200:
            return f"HTTP {r.status_code}"
        with _pm50.open(stream=r.data, filetype="pdf") as p:
            return "".join(s.get_text(clip=_pm50.INFINITE_RECT()) for s in p)
    _g1 = _pdf57(lambda s: s.insert_text((300, 500), "Randvermerk: Lukas Brülhart 079 412 88 31",
                                         rotate=90))
    _g1rest = re.sub(r"\[[A-Z_0-9]+\]|Randvermerk:", "", _g1)
    check(not any(ch.isalnum() for ch in _g1rest),
          f"PDF senkrecht: Rest des Werts stehen geblieben: {_g1!r}")
    _g2 = _pdf57(lambda s: (s.insert_text((72, 72), "Unterschrift: Lukas"),
                            s.insert_text((72, 90), "Brülhart")))
    check("Lukas" not in _g2 and "Brülhart" not in _g2,
          f"PDF: Name ueber den Zeilenumbruch stehen geblieben: {_g2!r}")
    # Ab x=540 reicht die Zeile ueber den Rand (595): gelesen wird nur der
    # Anfang, der Rest stand unsichtbar in der Datei.
    _q1 = _pdf57(lambda s: (s.insert_text((72, 72), "Zeile auf der Seite."),
                            s.insert_text((540, 100), "Herr Lukas Brülhart, 17.03.1974")))
    check("1974" not in _q1 and "lhart" not in _q1 and "Zeile auf der Seite." in _q1,
          f"PDF: Text ausserhalb der Seite steht noch in der Datei: {_q1!r}")
if len(failures) == _n57:
    print("   OK   Word ohne Wert in Nebenstellen; PDF senkrecht, umbrochen, am Rand sauber")

print("\n58. Der Name der Datei, die zurueckgeht: wie die abgelegte, mit Endung (seit 3.0.0)")
# Entscheid 13.12.2026: der Name bleibt genau wie er ist, dazu
# `_masc_and_tags` oder `_black_no_tags`. Maskiert («ORG_DATE_tags») half er
# niemandem.
_n58 = len(failures)


def _name58(name, tags):
    r = c.post("/api/dokument", data={"datei": (io.BytesIO(_ROH49), name),
                                      "woerterbuch": _json49.dumps({}), "tags": tags},
               content_type="multipart/form-data")
    check(r.status_code == 200, f"/api/dokument {name}: {r.status_code}")
    kopf = r.headers.get("Content-Disposition", "")
    m = re.search(r"filename\*=UTF-8''([^;]+)", kopf) or re.search(r'filename="?([^";]+)', kopf)
    from urllib.parse import unquote
    return unquote(m.group(1)) if m else ""


_k58 = _name58("Kündigung Hans Muster.docx", "1")
check(_k58 == "Kündigung Hans Muster_masc_and_tags.docx", f"mit Tags: {_k58!r}")
_s58 = _name58("Kündigung Hans Muster.docx", "0")
check(_s58 == "Kündigung Hans Muster_black_no_tags.docx", f"geschwaerzt: {_s58!r}")
if len(failures) == _n58:
    print("   OK   Originalname, _masc_and_tags und _black_no_tags")

print("\n59. Fehler melden nur auf der Teststufe mit Meldefach (seit 3.0.0-test.24)")
# Die Ausnahme von «Nichts wird geschrieben» ist doppelt eng: eine Teststufe
# (`-test` in der Fassung oder MASCHERA_TESTSTUFE=1) UND ein Meldefach aus dem Betrieb. Fehlt eines, ist es ein 404
# wie `/api/senden`, und /api/zustand bietet das Formular nicht an.
_n59 = len(failures)
import json as _json59
import os as _os59
from app import dienst_meldung as _dm
_PNG59 = b"\x89PNG\r\n\x1a\n" + b"\x00" * 40


def _melde59(cl, **felder):
    daten = {"text": felder.get("text", "Knopf steht schief"),
             "protokoll": felder.get("protokoll", _json59.dumps({"eintraege": []}))}
    if "bild" in felder:
        daten["bild"] = felder["bild"]
    if "datei" in felder:
        daten["datei"] = felder["datei"]
    return cl.post("/api/meldung", data=daten, content_type="multipart/form-data")


_alt59 = _os59.environ.pop("MASCHERA_MELDUNGEN", None)
_altstufe59 = _os59.environ.pop("MASCHERA_TESTSTUFE", None)
with tempfile.TemporaryDirectory() as _fach59:
    # Ohne Meldefach: 404, auch auf einer Teststufe.
    r = _melde59(c)
    check(r.status_code == 404, f"ohne Meldefach: {r.status_code}")
    check(c.get("/api/zustand").get_json().get("meldungen") is False,
          "zustand meldet ein Formular ohne Meldefach")
    _os59.environ["MASCHERA_MELDUNGEN"] = _fach59
    # Mit Meldefach, aber Fassung ohne «-test»: 404.
    _ta = _dm.fach("9.9.9")
    check(_ta is None, "eine Release-Fassung nimmt Meldungen an")
    check(_dm.fach("9.9.9-test.1") is not None, "Teststufe mit Fach nimmt nichts an")
    # Die Testumgebung behaelt nach einem Release dessen Fassung und bleibt
    # Test (Rueckmeldung 23.12.2026); nur «1» zaehlt.
    from app.serve import VERSION as _v59
    check(c.get("/api/zustand").get_json().get("teststufe") is ("-test" in _v59),
          "zustand: `teststufe` ohne Testumgebung folgt nicht der Fassung")
    _os59.environ["MASCHERA_TESTSTUFE"] = "1"
    check(_dm.fach("9.9.9") is not None, "Testumgebung mit Release: Melden ist aus")
    _zu59 = c.get("/api/zustand").get_json()
    check(_zu59.get("teststufe") is True and _zu59.get("meldungen") is True,
          "Testumgebung: zustand meldet Teststufe oder Meldefach nicht")
    _os59.environ["MASCHERA_TESTSTUFE"] = "0"
    check(_dm.fach("9.9.9") is None, "MASCHERA_TESTSTUFE=0 macht eine Teststufe")
    _os59.environ.pop("MASCHERA_TESTSTUFE")
    _app59 = __import__("flask").Flask("probe59")
    _dm.registriere(_app59, z, "9.9.9")
    check(_app59.test_client().post("/api/meldung", data={"text": "x"}).status_code == 404,
          "Release-Fassung: /api/meldung ist nicht 404")
    _app59t = __import__("flask").Flask("probe59t")
    _dm.registriere(_app59t, z, "9.9.9-test.1")
    _ct = _app59t.test_client()
    # Ein Bild, das keines ist, wird abgewiesen, und nichts liegt danach.
    r = _melde59(_ct, bild=[(io.BytesIO(b"<svg></svg>"), "a.png")])
    check(r.status_code == 400 and r.get_json().get("fehler_schluessel") == "meldung_bildart",
          f"Nichtbild: {r.status_code} {r.get_json()}")
    check(not any(Path(_fach59).iterdir()), "nach Abweisung liegt etwas im Fach")
    r = _melde59(_ct, text=" ", protokoll="[]")
    check(r.status_code == 400 and r.get_json().get("fehler_schluessel") == "meldung_leer",
          f"leere Meldung: {r.status_code}")
    r = _melde59(_ct, protokoll="{kein json")
    check(r.status_code == 400, f"kaputtes Protokoll: {r.status_code}")
    # Gueltig: Text, zwei Bilder, Protokoll.
    r = _melde59(_ct, bild=[(io.BytesIO(_PNG59), "eins.png"),
                            (io.BytesIO(b"\xff\xd8\xff\xe0" + b"\x00" * 20), "zwei.jpg")])
    check(r.status_code == 200 and r.get_json().get("bilder") == 2,
          f"gueltige Meldung: {r.status_code} {r.get_data(as_text=True)[:200]}")
    _ordner59 = [p for p in Path(_fach59).iterdir()]
    check(len(_ordner59) == 1, f"{len(_ordner59)} Ordner im Fach statt einem")
    if _ordner59:
        _namen59 = sorted(p.name for p in _ordner59[0].iterdir())
        check(_namen59 == ["bild-01.png", "bild-02.jpg", "protokoll.json", "text.md"],
              f"Inhalt der Meldung: {_namen59}")
        _pr59 = _json59.loads((_ordner59[0] / "protokoll.json").read_text())
        check(_pr59.get("fassung") == "9.9.9-test.1" and "oberflaeche" in _pr59,
              "Protokoll ohne Fassung oder Oberflaeche")
        # Der Dateiname des Bildes geht NICHT mit: er kann einen Namen tragen.
        check("eins" not in (_ordner59[0] / "protokoll.json").read_text(),
              "der Bildname steht in der Meldung")
    # Testdateien (seit 3.0.0-test.26, Meldung 15.12.2026): beliebige Art,
    # unter eigener Nummer, ohne Pfadteil und ohne Punkt am Anfang.
    r = _melde59(_ct, text="", datei=[(io.BytesIO(b"PK\x03\x04 pptx"), "../../Vorlage 1.pptx"),
                                      (io.BytesIO(b"hallo"), ".versteckt"),
                                      (io.BytesIO(b"x"), "")])
    check(r.status_code == 200 and r.get_json().get("dateien") == 3,
          f"Meldung nur mit Dateien: {r.status_code} {r.get_data(as_text=True)[:200]}")
    _neu59 = [p for p in Path(_fach59).iterdir() if p not in _ordner59]
    check(len(_neu59) == 1, f"{len(_neu59)} neue Ordner statt einem")
    if _neu59:
        _d59 = sorted(p.name for p in _neu59[0].iterdir())
        check(_d59 == ["datei-01-Vorlage_1.pptx", "datei-02-versteckt", "datei-03-ohne-name",
                       "protokoll.json", "text.md"], f"Testdateien im Fach: {_d59}")
        check((_neu59[0] / "datei-01-Vorlage_1.pptx").read_bytes() == b"PK\x03\x04 pptx",
              "Testdatei veraendert abgelegt")
    r = _melde59(_ct, datei=[(io.BytesIO(b"x"), f"{i}.txt")
                             for i in range(_dm.DATEIEN_HOECHSTENS + 1)])
    check(r.status_code == 400 and r.get_json().get("fehler_schluessel") == "meldung_dateien",
          f"zu viele Dateien: {r.status_code}")
    # Zu viele Bilder.
    r = _melde59(_ct, bild=[(io.BytesIO(_PNG59), f"{i}.png")
                            for i in range(_dm.BILDER_HOECHSTENS + 1)])
    check(r.status_code == 400 and r.get_json().get("fehler_schluessel") == "meldung_bilder",
          f"zu viele Bilder: {r.status_code}")
    _os59.environ.pop("MASCHERA_MELDUNGEN", None)
if _alt59 is not None:
    _os59.environ["MASCHERA_MELDUNGEN"] = _alt59
if _altstufe59 is not None:
    _os59.environ["MASCHERA_TESTSTUFE"] = _altstufe59
if len(failures) == _n59:
    print("   OK   404 ohne Fach oder als Release, Bilder geprueft, Testdateien, Meldung abgelegt")

print("\n60. Bleibt ein Wert stehen, kommt die Datei trotzdem, mit Warnung (seit 3.0.0-test.26)")
# Entscheid 15.12.2026: «Nichts tun und nichts liefern ist keine Option.»
# Die Datei geht hinaus; `X-Maschera-Rest` nennt Platzhalter und Teil, nie
# den Wert. Ein Wert in einem Attribut, das kein Maskierer kennt, bleibt
# stehen und ist genau so ein Fall.
_n60 = len(failures)
_b60 = io.BytesIO()
with _zf49.ZipFile(_b60, "w") as _z:
    _z.writestr("word/document.xml", _D57)
    # Ein Teil ausserhalb von `word/`, den kein Maskierer kennt.
    _z.writestr("fremd/notiz.xml", f"<notiz>Rueckruf {_W57}</notiz>")
for _tags60 in ("1", "0"):
    _r60 = c.post("/api/dokument", data={"datei": (io.BytesIO(_b60.getvalue()), "brief.docx"),
                                         "woerterbuch": _json49.dumps(_wb57), "tags": _tags60},
                  content_type="multipart/form-data")
    check(_r60.status_code == 200, f"Rest haelt die Datei zurueck: {_r60.status_code} "
                                   f"{_r60.get_json(silent=True)}")
    _k60 = _r60.headers.get("X-Maschera-Rest", "")
    check(_k60.isascii() and _W57 not in _k60 and "Br" not in _k60, f"Kopf traegt den Wert: {_k60}")
    _l60 = _json49.loads(_k60 or "[]")
    check(any(e.get("schluessel") == "docx_nachlese"
              and e.get("werte", {}).get("platzhalter") == "FULLNAME_1"
              and e.get("werte", {}).get("teil") == "fremd/notiz.xml" for e in _l60),
          f"Kopf nennt Platzhalter und Teil nicht: {_l60}")
# Ohne Rest kein Kopf.
_r60b = c.post("/api/dokument", data={"datei": (io.BytesIO(_b57.getvalue()), "brief.docx"),
                                      "woerterbuch": _json49.dumps(_wb57)},
               content_type="multipart/form-data")
check("X-Maschera-Rest" not in _r60b.headers, "Kopf ohne Rest gesetzt")
# Ausserhalb der Oberflaeche bricht die Nachlese weiter ab.
from core.dokumente import paketmaske as _pk60
try:
    _pk60.gesamtnachlese(_b60.getvalue(), _wb57, "docx_nachlese")
    check(False, "direkter Aufruf bricht nicht mehr ab")
except SystemExit as _e60:
    check(getattr(_e60, "schluessel", "") == "docx_nachlese", f"falscher Abbruch: {_e60}")
if len(failures) == _n60:
    print("   OK   Datei mit Kopf (Platzhalter, Teil), ohne Rest kein Kopf, direkt weiter Abbruch")

print("\n61. PDF: Haftnotiz mit Popup, Fotoangaben und Ebenennamen gehen nicht mit")
# Gegenpruefung Gemini 20.12.2026, G1 bis G3. Eine Haftnotiz verlor beim
# Entfernen des Randtexts den Verweis auf ihr Popup und blieb darueber in der
# Datei; ein Foto ohne Text trug EXIF und Kommentar; eine Ebene hiess wie
# die Akte. Alle drei still, ohne Warnung.
_n61 = len(failures)
if _pm50 is not None:
    from core.dokumente import pdf_maske as _pdfm61
    _d61 = _pm50.open()
    _s61 = _d61.new_page()
    _s61.insert_text((72, 100), "Brief an Firma Muster.", fontsize=11)
    _s61.insert_text((560, 200), "Randtext ueber die Kante 14.03.1978", fontsize=11)
    _s61.add_text_annot((100, 300), "Notiz: Sandro Bernasconi")
    _px61 = _pm50.Pixmap(_pm50.csRGB, _pm50.IRect(0, 0, 64, 64))
    _px61.set_rect(_px61.irect, (200, 120, 50))
    _jp61 = _px61.tobytes("jpeg")
    _ex61 = b"Exif\x00\x00Kaspar Gunten"
    _ko61 = b"Ferienfoto Bern"
    _jp61 = (_jp61[:2] + b"\xff\xe1" + (len(_ex61) + 2).to_bytes(2, "big") + _ex61
             + b"\xff\xfe" + (len(_ko61) + 2).to_bytes(2, "big") + _ko61 + _jp61[2:])
    _s61.insert_image(_pm50.Rect(72, 400, 136, 464), stream=_jp61)
    _d61.add_ocg("Akte Kaspar Gunten")
    _ROH61 = _d61.tobytes()
    _r61 = _pdf50({"[PERSON_1]": "Sandro Bernasconi", "[PERSON_2]": "Kaspar Gunten"},
                  roh=_ROH61)
    check(_r61.status_code == 200, f"nicht geschwaerzt: {_r61.status_code}")
    for _w61 in (b"Sandro", b"Kaspar", b"Ferienfoto"):
        check(_w61 not in _r61.data, f"{_w61!r} steht noch in der Datei")
    check("X-Maschera-Rest" not in _r61.headers, "Rest gemeldet (X-Maschera-Rest)")
    with _pm50.open(stream=_r61.data, filetype="pdf") as _x61:
        check(_x61[0].get_images() and _x61.extract_image(_x61[0].get_images()[0][0])
              .get("ext") == "jpeg", "das Foto ist kein JPEG mehr")
        check(list((_x61.get_ocgs() or {}).values())[0].get("name") == "Ebene 1",
              f"Ebene: {_x61.get_ocgs()}")
    # Gegenprobe der Nachlese: jede der drei Stellen allein schlaegt an.
    for _was61 in ("notiz", "foto", "ebene"):
        _e61 = _pm50.open()
        _p61 = _e61.new_page()
        if _was61 == "notiz":
            _a61 = _p61.add_text_annot((100, 300), "x")
            _e61.xref_set_key(_p61.xref, "Annots", "null")
        elif _was61 == "foto":
            _p61.insert_image(_pm50.Rect(72, 400, 136, 464), stream=_jp61)
        else:
            _e61.add_ocg("Akte")
        _y61 = _pm50.open(stream=_e61.tobytes(), filetype="pdf")
        check(_pdfm61._angaben_uebrig(_y61), f"Nachlese blind fuer {_was61}")
        _y61.close()
if len(failures) == _n61:
    print("   OK   Notiz, Fotoangaben und Ebenenname weg, Foto bleibt JPEG; Nachlese sieht jede Stelle")

print("\n62. Bild: die Nachlese sucht jeden Wert des Woerterbuchs, nicht nur die gefundenen")
# Gegenpruefung Gemini 20.12.2026, G6 (Register R4): `bild.schwaerzen` gab
# `alle` nicht weiter. Ein Wert, den das Lesen verfehlte, stand ungeprueft
# im fertigen Bild.
_n62 = len(failures)
if _pm50 is not None:
    from core.dokumente import bild as _bild62
    from core.dokumente import ocr as _ocr62
    _q62 = _pm50.open()
    _s62 = _q62.new_page(width=420, height=80)
    _s62.insert_text((20, 45), "Termin mit Hans Muster", fontsize=22, fontname="helv")
    _png62 = _s62.get_pixmap(dpi=150).tobytes("png")
    if _ocr62.verfuegbar():
        _bild62.schwaerzen(_png62, ".png", [])      # Gegenprobe: ohne Wert kein Befund
        try:
            _bild62.schwaerzen(_png62, ".png", [], ["Hans Muster"])
            check(False, "Wert im Bild, nicht unter den Stellen: Nachlese still")
        except SystemExit as _e62:
            check(getattr(_e62, "schluessel", "") == "pdf_nachlese", f"falscher Abbruch: {_e62}")
    _src62 = (WURZEL / "app" / "dienst_maskieren.py").read_text(encoding="utf-8")
    _b62 = _src62[_src62.index("neu = bild_maskieren("):]
    check("wb" in _b62[:_b62.index(")")],
          "der Dienst gibt dem Bild das Woerterbuch nicht mit")
if len(failures) == _n62:
    print("   OK   Wert nur im Woerterbuch: Bild-Nachlese schlaegt an; der Dienst gibt alle Werte mit")

print("\n63. Word: Leerzeichen am Rand einer Tabellenzelle (Meldung 21.12.2026)")
# Eine Word-Datei mit Tabelle gab es nach dem Maskieren nur noch als Text:
# der Leser streift den Rand einer Zelle ab, die Zuordnung suchte das
# Textelement samt Leerzeichen und fand es nicht (`docx_karte`). Der Rand
# bleibt jetzt in der Datei stehen, der Name wird ersetzt.
_n63 = len(failures)
_D63 = (f'<w:document {_NS49}><w:body><w:p><w:r><w:t>Planung</w:t></w:r></w:p>'
        '<w:tbl><w:tr><w:tc><w:p><w:r><w:t xml:space="preserve"> Lukas Brülhart </w:t></w:r></w:p></w:tc>'
        '<w:tc><w:p><w:r><w:t xml:space="preserve">Bern </w:t></w:r></w:p></w:tc>'
        '<w:tc><w:p><w:r><w:t xml:space="preserve">  </w:t></w:r></w:p></w:tc></w:tr></w:tbl>'
        '<w:sectPr/></w:body></w:document>')
_b63 = io.BytesIO()
with _zf49.ZipFile(_b63, "w") as _z:
    _z.writestr("word/document.xml", _D63)
_r63 = c.post("/api/anonymisieren", data={"datei": (io.BytesIO(_b63.getvalue()), "plan.docx"),
                                          "als": "docx"},
              content_type="multipart/form-data")
_a63 = _r63.get_json() or {}
check(_a63.get("word") is True, f"Word mit Zellenrand nur als Text: {_a63.get('hinweise')}")
_wb63 = {"[FULLNAME_1]": "Lukas Brülhart"}
_o63 = c.post("/api/dokument", data={"datei": (io.BytesIO(_b63.getvalue()), "plan.docx"),
                                     "woerterbuch": _json49.dumps(_wb63)},
              content_type="multipart/form-data")
check(_o63.status_code == 200, f"/api/dokument: {_o63.status_code} {_o63.get_json(silent=True)}")
if _o63.status_code == 200:
    _x63 = _zf49.ZipFile(io.BytesIO(_o63.data)).read("word/document.xml").decode()
    check("Brülhart" not in _x63, "Name blieb in der Tabelle")
    import re as _re63
    _zelle63 = _x63[_x63.find("<w:tc>"):_x63.find("</w:tc>")]
    _text63 = "".join(_re63.findall(r"<w:t[^>]*>([^<]*)</w:t>", _zelle63))
    check(_text63 == " [FULLNAME_1] ", f"Rand der Zelle nicht erhalten: {_text63!r}")
if len(failures) == _n63:
    print("   OK   Word bleibt Word, Name ersetzt, Zellenrand erhalten")

print("\n64. PDF: Alternativtexte, Ziele und Programmdaten gehen nicht mit (seit 3.1.0)")
# Word schreibt den Alternativtext eines Bilds in den Strukturbaum des PDF.
# Er steht nicht im Lesetext, und bis 3.0.0 blieb er samt Namen in der
# geschwaerzten Datei, ohne Warnung. Dasselbe in jedem Schluessel von Katalog
# und Seite, den die Anzeige nicht braucht.
_n64 = len(failures)
if _pm50 is not None:
    from core.dokumente import pdf_maske as _pdfm64
    _W64 = "Rudolf Zumsteg"
    _H64 = "<FEFF" + _W64.encode("utf-16-be").hex().upper() + ">"

    def _neu64(d, objekt):
        x = d.get_new_xref()
        d.update_object(x, objekt)
        return x

    def _pdf64(was: str) -> bytes:
        d = _pm50.open()
        s = d.new_page()
        s.insert_text((72, 100), f"Brief von {_W64} an die Firma.", fontsize=11)
        k = d.pdf_catalog()
        if was == "alternativtext":
            e = _neu64(d, f"<</Type/StructElem/S/Figure/Alt{_H64}>>")
            w = _neu64(d, f"<</Type/StructTreeRoot/K {e} 0 R>>")
            d.xref_set_key(k, "StructTreeRoot", f"{w} 0 R")
        elif was == "ziel":
            d.xref_set_key(k, "Names", f"<</Dests<</Names[({_W64}) [{s.xref} 0 R /Fit]]>>>>")
        elif was == "seitenbeschriftung":
            d.xref_set_key(k, "PageLabels", f"<</Nums[0<</P({_W64})>>]>>")
        elif was == "programmdaten":
            d.xref_set_key(s.xref, "PieceInfo", f"<</Word<</Private({_W64})>>>>")
        elif was == "formular":
            f = _neu64(d, f"<</FT/Tx/T({_W64})/V({_W64})>>")
            d.xref_set_key(k, "AcroForm", f"<</Fields[{f} 0 R]>>")
        return d.tobytes()

    def _steht64(daten: bytes) -> bool:
        with _pm50.open(stream=daten, filetype="pdf") as d:
            alles = " ".join(d.xref_object(x) for x in range(1, d.xref_length()))
        return _W64 in alles or _H64 in alles.replace(" ", "")

    for _was64 in ("alternativtext", "ziel", "seitenbeschriftung", "programmdaten", "formular"):
        _roh64 = _pdf64(_was64)
        check(_steht64(_roh64), f"{_was64}: die Probe traegt den Namen nicht")
        with _pm50.open(stream=_roh64, filetype="pdf") as _x64:
            check(_pdfm64._werte_in_objekten(_x64, {_W64}), f"Nachlese blind fuer {_was64}")
        _r64 = _pdf50({"[FULLNAME_1]": _W64}, roh=_roh64)
        check(_r64.status_code == 200 and not _steht64(_r64.data),
              f"{_was64}: Name noch in der Datei ({_r64.status_code})")
        check("X-Maschera-Rest" not in _r64.headers, f"{_was64}: Rest gemeldet")
if len(failures) == _n64:
    print("   OK   fuenf Orte leer, die Nachlese sieht jeden davon")

print("65. Ein halbes Emoji im Text bringt den Dienst nicht zu Fall (seit 3.1.0)")
_n65 = len(failures)
_k65 = '"text":"Hallo \\ud83d du \\ud83d\\ude00 031 322 11 22"'
for _p65, _koerper65 in (("/api/anonymisieren", "{" + _k65 + ',"sprache":"de"}'),
                         ("/v1/mask", "{" + _k65 + ',"language":"de"}'),
                         ("/api/zurueckwandeln", "{" + _k65 + ',"woerterbuch":{"[A_1]":"\\udc00"}}')):
    _r65 = c.post(_p65, data=_koerper65, content_type="application/json")
    check(_r65.status_code == 200, f"{_p65}: {_r65.status_code} bei einem halben Emoji")
    check("\U0001f600" in _json21.dumps(_r65.get_json(), ensure_ascii=False),
          f"{_p65}: ganzes Emoji verloren")
if len(failures) == _n65:
    print("   OK   halbes Zeichen ersetzt, ganzes Emoji bleibt")

print("66. Jede Anfrage hat ihren eigenen Stand, und Abbrechen beendet sie (seit 3.1.0)")
# Ein gemeinsamer Stand zeigte im Serverbetrieb den Balken des Nachbarn, und ein
# abgebrochener Scan las bis zu 15 Minuten weiter (Gemini G6).
_n66 = len(failures)
from core import fortschritt as _fs66
from core.dokumente import leser as _ls66
_a66, _b66 = "a" * 32, "b" * 32
with z.lauf(_a66, 1):
    z.melde(_a66, 3, 10, "modell")
    _staende = [c.get(f"/api/fortschritt{q}").get_json() for q in
                (f"?lauf={_a66}", f"?lauf={_b66}", "", "?lauf=../x")]
    check(_staende[0]["aktiv"] and _staende[0]["schritt"] == 3
          and not any(s["aktiv"] for s in _staende[1:]), f"fremder Stand sichtbar: {_staende}")
check(not c.get(f"/api/fortschritt?lauf={_a66}").get_json()["aktiv"], "der Stand bleibt stehen")
check(c.post("/api/abbruch", json={"lauf": "x"}).status_code == 400, "eine ungueltige Kennung geht durch")
check(c.post("/api/abbruch", json={"lauf": _b66}).get_json() == {"abgebrochen": False}, "Abbruch ohne Lauf")
# Schon abgesagt, bevor die Anfrage an der Reihe war: sie rechnet nicht mehr.
_r66 = c.post("/api/anonymisieren", json={"text": TEXT}, headers={"X-Maschera-Lauf": _b66})
check(_r66.status_code == 400 and _r66.get_json().get("fehler_schluessel") == "lauf_abgebrochen",
      f"eine abgesagte Anfrage rechnet trotzdem: {_r66.status_code}")
# Ein Leser mit eigenem Unterprozess, wie bei der Texterkennung: beide enden.
if os.name != "nt":
    import threading as _th66
    import time as _ti66
    _kind66 = ("import subprocess,sys,time; p=subprocess.Popen([sys.executable,'-c','import time; "
               "time.sleep(60)']); print(p.pid, file=sys.stderr, flush=True); time.sleep(60)")
    _fehler66: list[str] = []
    _pids66: list[int] = []

    def _lauf66() -> None:
        with z.lauf("c" * 32, 1):
            try:
                _ls66._ausfuehren([sys.executable, "-c", _kind66], b"")
            except _Abbruch45 as e:
                _fehler66.append(e.schluessel)
    _t66 = _ti66.monotonic()
    _faden66 = _th66.Thread(target=_lauf66)
    _faden66.start()
    while not _ls66._laufend and _ti66.monotonic() - _t66 < 10:
        _ti66.sleep(0.02)
    _ti66.sleep(0.5)
    _gruppe66 = next(iter(_ls66._laufend)).pid
    check(c.post("/api/abbruch", json={"lauf": "c" * 32}).get_json()["abgebrochen"], "der Lauf ist unbekannt")
    _faden66.join(timeout=10)
    check(_fehler66 == ["lauf_abgebrochen"] and _ti66.monotonic() - _t66 < 15,
          f"der Leser lief weiter: {_fehler66}")

    def _lebt66(gruppe: int) -> bool:
        """Lebt in der Gruppe noch jemand? Ein beendeter Prozess, den im Container
        niemand abholt (PID 1 ist dort kein init), zaehlt nicht als lebend."""
        try:
            os.killpg(gruppe, 0)
        except ProcessLookupError:
            return False
        proc = Path("/proc")
        if not (proc / "self/stat").is_file():
            return True             # macOS: kein /proc, dort raeumt launchd auf
        for stat in proc.glob("[0-9]*/stat"):
            try:
                zustand, _, pgrp = stat.read_text().rpartition(")")[2].split()[:3]
            except OSError:
                continue
            if int(pgrp) == gruppe and zustand not in "ZX":
                return True
        return False
    _bis66 = _ti66.monotonic() + 5
    while _lebt66(_gruppe66) and _ti66.monotonic() < _bis66:
        _ti66.sleep(0.05)
    check(not _lebt66(_gruppe66), "ein Unterprozess des Lesers lebt noch")
# Und das Modell: nach dem Abbruch kein weiteres Fenster.
with z.lauf("d" * 32, 0):
    _stand66 = _fs66.aktuell()
    z.abbrechen("d" * 32)
    try:
        _stand66.pruefen()  # type: ignore[union-attr]
        check(False, "die Rechnung im Dienst laeuft weiter")
    except _Abbruch45:
        pass
check(not z._laeufe and not z._staende, "nach den Laeufen bleibt etwas im Speicher")
if len(failures) == _n66:
    print("   OK   eigener Stand je Kennung, Abbruch trifft Leser, Unterprozess und Modell")

print("67. 80 MB: jede Grenze hinter dem Upload traegt sie (seit 3.1.0)")
# Ein Scan von 30 Seiten (12 MB) fiel an der Auspackgrenze durch, weil seine
# Bildpunkte wie Text zaehlten. Kleine Grenzen, damit es schnell geht.
_n67 = len(failures)
from core.dokumente import paket as _pk67
from core.dokumente import pdf as _pdf67
check(_max == 80 * 1024 * 1024, f"Uploadgrenze: {_max}")
# Die Datei nennt den eigenen Server und fehlt im oeffentlichen Paket (Gemini N2).
_traefik67 = WURZEL / "tools/paket/compose.traefik.yaml"
if _traefik67.is_file() or (WURZEL / "tools/intern.txt").is_file():
    _proxy67 = re.search(r"maxRequestBodyBytes=(\d+)", _traefik67.read_text())
    check(_proxy67 is not None and int(_proxy67[1]) > _max, "der Proxy schneidet vor MASCHERA ab")
_warten67 = re.search(r"WARTEN_HOECHSTENS = (\d+) \* 60", (WURZEL / "app/static/js/warten.js").read_text())
check(_ls66._zeitlimit(b"x") == _ls66.PDF_ZEITLIMIT < _ls66._zeitlimit(bytes(_max)) < int(_warten67[1]) * 60,  # type: ignore[index]
      "Zeitgrenze des Lesers passt nicht zwischen Vorgabe und Oberflaeche")
check(_pk67.BILDER_HOECHSTENS > _max, "ein Buero-Paket voller Bilder passt nicht")
_z67 = io.BytesIO()
with __import__("zipfile").ZipFile(_z67, "w") as _f67:
    _f67.writestr("word/media/a.png", b"x" * 3000)
    _f67.writestr("word/a.xml", b"x" * 3000)
_alt67 = (_pk67.HOECHSTENS, _pk67.BILDER_HOECHSTENS, _pdf67.PDF_AUSGEPACKT_HOECHSTENS, _pdf67.PDF_BILDER_HOECHSTENS)


def _teil67(name: str) -> bool:
    try:
        return len(_pk67.Paket(_z67.getvalue(), "x", "docx").bytes(name)) == 3000
    except _Abbruch45:
        return False


try:
    _pk67.HOECHSTENS, _pk67.BILDER_HOECHSTENS = 1000, 5000
    check(_teil67("word/media/a.png") and not _teil67("word/a.xml"), "Bild und XML teilen eine Grenze")
    _pk67.HOECHSTENS, _pk67.BILDER_HOECHSTENS = 5000, 1000
    check(not _teil67("word/media/a.png") and _teil67("word/a.xml"), "Bilder haben keine Grenze")
    import pymupdf as _mu67
    with _mu67.open() as _d67:
        _s67 = _d67.new_page()
        _s67.insert_image((0, 0, 200, 200), pixmap=_mu67.Pixmap(_mu67.csRGB, (0, 0, 200, 200), False))
        for _text67, _bild67, _geht67 in ((50_000, 500_000, True), (50_000, 50_000, False), (10, 500_000, False)):
            _pdf67.PDF_AUSGEPACKT_HOECHSTENS, _pdf67.PDF_BILDER_HOECHSTENS = _text67, _bild67
            try:
                _pdf67.pdf_pruefen(_d67)
                _ging67 = True
            except _Abbruch45:
                _ging67 = False
            check(_ging67 == _geht67, f"PDF: Text {_text67}, Bilder {_bild67}: {_ging67}")
    # Ein einzelnes Bild wird VOR dem Auspacken geschaetzt (Gemini N5): im
    # Kopf ehrlich, im Kopf gelogen, doppelt gepackt, als JPEG.
    import zlib as _zl67
    _pdf67.PDF_AUSGEPACKT_HOECHSTENS, _pdf67.PDF_BILDER_HOECHSTENS = _alt67[2:]
    _alt_b67, _pdf67.PDF_BILD_HOECHSTENS = _pdf67.PDF_BILD_HOECHSTENS, 1_000_000
    _leer67 = _zl67.compress(bytes(2_000_000))
    _jpeg67 = _mu67.Pixmap(_mu67.csRGB, (0, 0, 1200, 900), False).tobytes("jpeg")
    _echt67 = _mu67.Document.xref_stream
    try:
        for _was67, _kopf67, _roh67, _soll67 in (
                ("ehrlich", "/Width 2000/Height 1000/Filter/FlateDecode", _leer67, False),
                ("gelogen", "/Width 10/Height 10/Filter/FlateDecode", _leer67, False),
                ("doppelt", "/Width 10/Height 10/Filter[/FlateDecode/FlateDecode]", _zl67.compress(_leer67), False),
                ("JPEG", "/Width 10/Height 10/Filter/DCTDecode", _jpeg67, False),
                ("JPEG mit Muellbyte", "/Width 10/Height 10/Filter/DCTDecode", _jpeg67[:2] + b"x" + _jpeg67[2:], False),
                ("JPEG in Flate", "/Width 10/Height 10/Filter[/FlateDecode/DCTDecode]", _zl67.compress(_jpeg67), False),
                ("klein", "/Width 900/Height 1000/Filter/FlateDecode", _zl67.compress(bytes(900_000)), True)):
            with _mu67.open() as _d67:
                _d67.new_page()
                _x67 = _d67.get_new_xref()
                _d67.update_object(_x67, "<<>>")
                _d67.update_stream(_x67, _roh67, compress=False)
                _d67.update_object(_x67, f"<</Type/XObject/Subtype/Image/BitsPerComponent 8/ColorSpace/DeviceGray{_kopf67}>>")
                _gelesen67: list[int] = []
                _mu67.Document.xref_stream = lambda s, x, g=_gelesen67: g.append(x) or _echt67(s, x)
                try:
                    _pdf67.pdf_pruefen(_d67)
                    _ging67 = True
                except _Abbruch45 as _e67:
                    _ging67 = _e67.schluessel != "pdf_zu_gross"
                check(_ging67 == _soll67, f"Bild {_was67}: {'gelesen' if _ging67 else 'abgewiesen'}")
                check(_soll67 or _x67 not in _gelesen67, f"Bild {_was67}: erst ausgepackt, dann abgewiesen")
    finally:
        _mu67.Document.xref_stream = _echt67
        _pdf67.PDF_BILD_HOECHSTENS = _alt_b67
finally:
    (_pk67.HOECHSTENS, _pk67.BILDER_HOECHSTENS, _pdf67.PDF_AUSGEPACKT_HOECHSTENS,
     _pdf67.PDF_BILDER_HOECHSTENS) = _alt67
if len(failures) == _n67:
    print("   OK   Proxy, Auspackschutz und Zeitgrenze passen, Bilder und Text zaehlen getrennt, ein Riesenbild wird nie ausgepackt")

print("68. Ein grosses Woerterbuch geht mit der Datei durch (seit 3.5.0)")
# Eine Tabelle mit 10 000 Zeilen hat ueber 20 000 Werte. Flask nahm nur
# 500 KB je Formularfeld an, die Datei kam nie: 413 (gemessen 23.12.2026).
_n68 = len(failures)
_wb68 = {f"[FULLNAME_{i}]": f"Person{i} Beispiel" for i in range(25000)}
check(len(_json49.dumps(_wb68)) > 900_000, "Woerterbuch zu klein fuer die Probe")
_r68 = c.post("/api/dokument", data={"datei": (io.BytesIO(_ROH49), "brief.docx"),
                                     "woerterbuch": _json49.dumps(_wb68)})
check(_r68.status_code == 200, f"25 000 Werte: {_r68.status_code} {_r68.get_data()[:80]!r}")
if len(failures) == _n68:
    print("   OK   25 000 Werte")

print("69. Ein PDF mit Passwort laesst sich oeffnen (seit 3.5.0)")
_n69 = len(failures)
with _mu67.open() as _d69:
    _d69.new_page().insert_text((70, 100), "Ida Zumsteg wohnt in Olten", fontsize=11)
    _zu69 = {_name: _d69.tobytes(encryption=_art, owner_pw="Herr", user_pw="Gemüse 12")
             for _name, _art in (("AES 256", _mu67.PDF_ENCRYPT_AES_256),
                                 ("AES 128", _mu67.PDF_ENCRYPT_AES_128),
                                 ("RC4", _mu67.PDF_ENCRYPT_RC4_128))}
_auf69 = lambda roh, pw, name="brief.pdf": c.post(
    "/api/entsperren", data={"datei": (io.BytesIO(roh), name), "passwort": pw})
for _name69, _roh69 in _zu69.items():
    _pw69 = "Gemüse 12" if _name69 != "RC4" else "Herr"
    _r69 = _auf69(_roh69, _pw69)
    check(_r69.status_code == 200 and _r69.mimetype == "application/pdf", f"{_name69}: {_r69.status_code}")
    _l69 = c.post("/api/lesen", data={"datei": (io.BytesIO(_r69.get_data()), "brief.pdf")}).get_json()
    check("Zumsteg" in str(_l69.get("original")), f"{_name69}: nach dem Oeffnen nicht lesbar: {_l69}")
    _m69 = c.post("/api/dokument", data={"datei": (io.BytesIO(_r69.get_data()), "brief.pdf"),
                                         "woerterbuch": _json49.dumps({"[FULLNAME_1]": "Zumsteg"})})
    with _mu67.open(stream=_m69.get_data(), filetype="pdf") as _e69:
        check(not _e69.needs_pass and "Zumsteg" not in _e69[0].get_text(), f"{_name69}: nicht geschwaerzt")
for _pw69 in ("falsch", ""):
    _r69 = _auf69(_zu69["AES 256"], _pw69)
    check(_r69.status_code == 400 and _r69.get_json()["fehler_schluessel"] == "pdf_passwort_falsch"
          and "falsch" not in _r69.get_data(as_text=True).replace("pdf_passwort_falsch", ""),
          f"falsches Passwort: {_r69.status_code} {_r69.get_data()[:120]!r}")
check(_auf69(b"PK", "x", "brief.docx").get_json()["fehler_schluessel"] == "passwort_nur_pdf", "Word nimmt ein Passwort an")
check(_auf69(b"kein PDF", "x").status_code == 400, "Unsinn als PDF")
# Die Befehlszeile eines Prozesses sieht jeder auf dem Rechner.
import core.dokumente.leser as _le69
_echt69, _befehle69 = _le69._leser_befehl, []
_le69._leser_befehl = lambda *a: _befehle69.append(_echt69(*a)) or _echt69(*a)
try:
    _auf69(_zu69["AES 256"], "Gemüse 12")
finally:
    _le69._leser_befehl = _echt69
check(_befehle69 and "Gemüse" not in str(_befehle69), f"Passwort in der Befehlszeile: {_befehle69}")
if len(failures) == _n69:
    print("   OK   drei Verschluesselungen, falsches Passwort, nie in der Befehlszeile")

print("70. Eine bearbeitete Datei zurueckwandeln (seit 3.5.0)")
_n70 = len(failures)
_wb70 = _json49.dumps({"[FULLNAME_1]": "Ida Zumsteg", "[CITY_1]": "Olten"})
_z70 = lambda roh, name, wb=_wb70: c.post(
    "/api/dokument-zurueck", data={"datei": (io.BytesIO(roh), name), "woerterbuch": wb})
_r70 = _z70("Für [FULLNAME_1] in [CITY_1], [CITY_9]".encode(), "Brief Ä_masc_and_tags.txt")
check(_r70.status_code == 200 and _r70.get_data(as_text=True) == "Für Ida Zumsteg in Olten, [CITY_9]",
      f"{_r70.status_code} {_r70.get_data()!r}")
check(_json49.loads(_r70.headers.get("X-Maschera-Rueckweg", "{}")) == {"ersetzt": 2, "fehlend": ["[CITY_9]"]},
      f"Kopf: {_r70.headers}")
check("_unmasked.txt" in _r70.headers["Content-Disposition"] and "_masc_" not in _r70.headers["Content-Disposition"],
      f"Name: {_r70.headers['Content-Disposition']}")
for _was70, _antwort70, _soll70 in (
        ("PDF", _z70(b"%PDF-1.4", "a.pdf"), "rueckweg_format"), ("ohne Vokabular", _z70(b"[CITY_1]", "a.txt", "{}"), "feld_woerterbuch"),
        ("kein JSON", _z70(b"[CITY_1]", "a.txt", "x"), "feld_woerterbuch"), ("nichts drin", _z70(b"leer", "a.md"), "rueckweg_nichts"),
        ("kaputt", _z70(b"PK", "a.docx"), "buero_kaputt"),
        ("keine Datei", c.post("/api/dokument-zurueck", data={"woerterbuch": _wb70}), "mehrere_dateien")):
    check(_antwort70.status_code == 400 and _antwort70.get_json()["fehler_schluessel"] == _soll70,
          f"{_was70}: {_antwort70.status_code} {_antwort70.get_data()[:120]!r}")
if len(failures) == _n70:
    print("   OK   Text, Name, Zaehler im Kopf, sechs Absagen")

print("71. Textdateien maskiert im eigenen Format, Word ganz gelesen (seit 3.5.0)")
_n71 = len(failures)
for _name71, _roh71, _soll71, _endung71 in (
        ("Brief.html", "<p>Ida <b>Zumsteg</b></p>", "<p>[FULLNAME_1]<b></b></p>", ".html"),
        ("a.json", '{"n":"Ida Zumsteg"}', '{"n":"[FULLNAME_1]"}', ".json"),
        ("a.csv", "Ida Zumsteg;Olten\r\n", "[FULLNAME_1];[CITY_1]\r\n", ".csv"),
        ("a.txt", "in Olten", "in [CITY_1]", ".txt"), ("a.rtf", "{\\rtf1 in Olten}", "in [CITY_1]", ".txt")):
    _r71 = c.post("/api/dokument", data={"datei": (io.BytesIO(_roh71.encode()), _name71), "woerterbuch": _wb70})
    check(_r71.status_code == 200 and _r71.get_data() == _soll71.encode(), f"{_name71}: {_r71.status_code} {_r71.get_data()!r}")
    check(f"{_name71.split('.')[0]}_masc_and_tags{_endung71}" in _r71.headers.get("Content-Disposition", ""),
          f"{_name71}: {_r71.headers.get('Content-Disposition')}")
_r71 = c.post("/api/dokument", data={"datei": (io.BytesIO(b"\x89PNG\r\n\x1a\n\0"), "a.html"), "woerterbuch": _wb70})
check(_r71.status_code == 400 and _r71.get_json()["fehler_schluessel"] == "datei_binaer", f"Bild als HTML: {_r71.status_code}")
# Ein Name nur in der Kopfzeile: ohne ihn in 01 bliebe er im ZIP stehen.
_w71 = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
_o71 = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_p71 = '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="r1" Type="%s/%s" Target="%s"/></Relationships>'
_b71 = io.BytesIO()
import zipfile as _zip71
with _zip71.ZipFile(_b71, "w") as _z71:
    _z71.writestr("[Content_Types].xml", '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>')
    _z71.writestr("_rels/.rels", _p71 % (_o71, "officeDocument", "word/document.xml"))
    _z71.writestr("word/_rels/document.xml.rels", _p71 % (_o71, "comments", "comments.xml"))
    _z71.writestr("word/document.xml", f'<w:document xmlns:w="{_w71}"><w:body><w:p><w:r><w:t>Haupttext</w:t></w:r></w:p></w:body></w:document>')
    _z71.writestr("word/comments.xml", f'<w:comments xmlns:w="{_w71}"><w:comment w:id="0"><w:p><w:r><w:t>Notiz Zumsteg</w:t></w:r></w:p></w:comment></w:comments>')
_l71 = {g: c.post("/api/lesen", data={"datei": (io.BytesIO(_b71.getvalue()), "a.docx"), **({"ganz": "1"} if g else {})}).get_json()
        for g in (False, True)}
check("Haupttext" in _l71[True].get("original", "") and "Notiz Zumsteg" in _l71[True].get("original", ""), f"ganz: {_l71[True]}")
check(c.post("/api/lesen", data={"datei": (io.BytesIO(b"PK"), "a.docx"), "ganz": "1"}).get_json().get("fehler_schluessel")
      == c.post("/api/lesen", data={"datei": (io.BytesIO(b"PK"), "a.docx")}).get_json().get("fehler_schluessel"), "kaputtes Word: anderer Grund")
if len(failures) == _n71:
    print("   OK   fuenf Formate mit Name und Endung, Bild als HTML abgewiesen, Kommentar steht in 01")

print()
if failures:
    print(f"{len(failures)} Pruefung(en) fehlgeschlagen.")
    raise SystemExit(1)
print("OK: Endpunkte entsprechen specs/07_api.md.")
