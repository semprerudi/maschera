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
sys.path.insert(0, str(WURZEL / "app"))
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

from serve import Zustand, baue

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
from serve import MAX_UPLOAD as _max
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
from core.inference import Scored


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
from serve import Mitschreiber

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
#              `docs/API_OBERFLAECHE.md` eine JSON-Absage zusagt.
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
from serve import erlaubte_wirte as _ew, wirt_von as _wv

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

import serve as _serve

import dienst_maskieren as _dmask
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
import fenster as _fenster_spr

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
benutzt |= set(re.findall(r'"(t_[a-z]+)":',
                          "".join(d.read_text() for d in DOKUMENTLESER)))
check(len(benutzt) >= 15, f"zu wenige Schluessel gefunden: {sorted(benutzt)}")

js = js_text()
bloecke = re.findall(r"hinweise: \{(.*?)\n        \},", js, re.S)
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

bloecke = re.findall(r"meldungen: \{(.*?)\n        \},", js, re.S)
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
from core.einstellungen import VORGABE as _VORG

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
               "marken": ["beispiel", "willkommen"],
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
# ⚠️⚠️ DIE OBERFLAECHE SIEZT, IN JEDER SPRACHE: de «Sie», fr «vous»,
# it «Lei» (Englisch kennt den Unterschied nicht). Entscheid vom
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
# ist kein deutsches. Ein Block beginnt mit `de: {` (texte.js),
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
    r'Verifica|Maschera|Riprova|Riavvia|Scegli|Usa|Trascina)\b')
for _d in ("app/static/js/texte.js", "app/fenster_start.py"):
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
check(not _geduzt,
      f"Anwendertext duzt: {'; '.join(_geduzt[:8])} — entschieden ist "
      f"durchgehend siezen (Sie, vous, Lei), und eine halb geduzte "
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
                       r"rtf|odt|xlsx)(?:, ?[a-z0-9]+)*)\b", _seiten):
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
                         ("DOCX", {"docx"})]:
    check(_vertreter & _genannt,
          f"die Hilfe verschweigt den Leseweg «{_weg}» ganz")

# ⚠️ Und die vier Sprachen nennen DIESELBEN Formate. Eine franzoesische
# Hilfe, die ein Format weniger kennt, ist derselbe Fehler wie eine
# deutsche Beschriftung unter italienischer Oberflaeche.
_pro_sprache = [set(z.replace(" ", "").split(",")) for z in _zeilen]
check(all(x == _pro_sprache[0] for x in _pro_sprache),
      f"die Sprachfassungen nennen verschiedene Formate: {_pro_sprache}")
if not failures:
    print(f"   OK   {len(_genannt)} Formate, {len(_zeilen)} Sprachen, "
          "vier Lesewege")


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
from serve import VERSION as _V21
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
from serve import wirt_warnung as _ww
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
check('Path(ordner) / ("eingabe" + endung)' in _q26
      and "Path(ordner) / name" not in _q26,
      "die temporaere Datei traegt wieder den Namen des Anwenders")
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
        _fremd.mkdir(mode=0o755)
        _pf39.schreibe_privat(_fremd / "r.yaml", "x\n")
        check(_st39.S_IMODE(_fremd.stat().st_mode) == 0o755,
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
sys.path.insert(0, str(WURZEL / "app"))
from oberflaeche import baue_mit_oberflaeche as _bmo40
from dienst_waechter import SITZUNG_COOKIE as _SC40, SITZUNG_KOPF as _SK40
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
if len(failures) == _n40:
    print("   OK   ohne Schluessel 403 (GET und POST), Cookie HttpOnly/Strict, Umleitung ohne Schluessel")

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

print()
if failures:
    print(f"{len(failures)} Pruefung(en) fehlgeschlagen.")
    raise SystemExit(1)
print("OK: Endpunkte entsprechen specs/07_api.md.")
