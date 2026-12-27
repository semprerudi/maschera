#!/usr/bin/env python3
"""Der Anforderungskatalog in `specs/` bleibt wahr.

    python3 tests/test_specs.py

Der Katalog soll reichen, um MASCHERA neu zu bauen. Das haelt er nur, wenn
er nicht zurueckbleibt: `SPEC.md` stand vom 26.9. bis 30.10.2026 still, und nichts
schlug an. Hier schlaegt es an.

⚠️ Geprueft wird die FORM, nicht die Wahrheit jedes Satzes: erzeugte Teile
aktuell, Kennungen eindeutig, jeder Verweis vorhanden, jede Anforderung mit
Pruefung oder ausdruecklichem Vermerk. Ob ein Satz stimmt, liest ein Mensch.
"""
import re
import sys
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))
sys.path.insert(0, str(WURZEL / "tools"))
import specs_bauen

SPECS = WURZEL / "specs"
failures: list[str] = []


def check(ok, msg):
    if not ok:
        failures.append(msg)
        print(f"   FEHL {msg}")


def handdateien() -> list[Path]:
    return sorted(SPECS.glob("*.md"))


def ohne_code(text: str) -> str:
    """Text ohne Codebloecke: dort darf stehen, was der Code enthaelt."""
    return re.sub(r"^```.*?^```", "", text, flags=re.S | re.M)


KAPITEL = ("README", "01_ziele", "02_funktional", "03_nichtfunktional",
           "04_architektur", "05_ablaeufe", "06_erkennung", "07_api",
           "08_synthese_training", "09_evaluation", "10_oberflaeche",
           "11_design", "12_pakete_release", "13_sicherheit", "14_regeln",
           "15_entscheide", "16_neubau")

print("1. Alle Kapitel sind da")
for name in KAPITEL:
    check((SPECS / f"{name}.md").is_file(), f"specs/{name}.md fehlt")
check(len(handdateien()) == len(KAPITEL),
      "ein Kapitel in specs/ ist nicht in der Liste KAPITEL")

print("\n2. Die erzeugten Teile sind aktuell")
for name, inhalt in specs_bauen.erzeuge().items():
    pfad = SPECS / "erzeugt" / name
    check(pfad.is_file() and pfad.read_text(encoding="utf-8") == inhalt,
          f"specs/erzeugt/{name} ist veraltet: python3 tools/specs_bauen.py")

print("\n3. Jede Kennung ist einmal vergeben")
KENNUNG = r"(?:FA|NFA|EN)-\d{3}"
vergeben: dict[str, str] = {}
for pfad in handdateien():
    for k in re.findall(rf"^#+ ({KENNUNG})\b", pfad.read_text(encoding="utf-8"),
                        flags=re.M):
        check(k not in vergeben, f"{k} doppelt: {vergeben.get(k)}, {pfad.name}")
        vergeben[k] = pfad.name

print("\n4. Jeder Verweis zeigt auf etwas")
pruefpunkte = specs_bauen.alle_testkennungen()
for pfad in handdateien():
    text = pfad.read_text(encoding="utf-8")
    for k in set(re.findall(rf"\b{KENNUNG}\b", text)):
        check(k in vergeben, f"{pfad.name} nennt {k}, das es nicht gibt")
    for k in set(re.findall(specs_bauen.TESTKENNUNG, text)):
        check(k in pruefpunkte, f"{pfad.name} nennt {k}, das es nicht gibt")

print("\n5. Jede Anforderung hat eine Pruefung oder sagt, dass sie keine hat")
for name in ("02_funktional.md", "03_nichtfunktional.md"):
    text = (SPECS / name).read_text(encoding="utf-8")
    teile = re.split(r"^(?=#+ (?:FA|NFA)-\d{3}\b)", text, flags=re.M)
    for teil in teile[1:]:
        kopf = teil.split("\n", 1)[0]
        check(re.search(r"\bT-[A-Z]", teil) or "ohne Prüfung" in teil,
              f"{name}: «{kopf}» nennt keine Pruefung")

print("\n6. Keine toten Links")
for pfad in sorted(SPECS.rglob("*.md")):
    for ziel in re.findall(r"\]\(([^)#\s]+)(?:#[^)]*)?\)",
                           ohne_code(pfad.read_text(encoding="utf-8"))):
        if re.match(r"[a-z]+:", ziel):
            continue
        check((pfad.parent / ziel).exists(),
              f"{pfad.relative_to(WURZEL)}: Link {ziel} zeigt ins Leere")

print("\n7. Kein Gedankenstrich in den Texten")
for pfad in handdateien():
    for _nr, zeile in enumerate(ohne_code(pfad.read_text(encoding="utf-8"))
                               .splitlines(), 1):
        check(not re.search(r"[—–]", zeile),
              f"{pfad.name}: Gedankenstrich in «{zeile.strip()[:50]}»")

print("\n8. Jeder Endpunkt und jedes Tag ist beschrieben")
_api = (SPECS / "07_api.md").read_text(encoding="utf-8")
for pfad in sorted(set(re.findall(r"`(/api/[a-z_]+)`",
                                  specs_bauen.endpunkte()))):
    check(pfad in _api, f"07_api.md beschreibt {pfad} nicht")
_erkennung = (SPECS / "06_erkennung.md").read_text(encoding="utf-8")
for tag in re.findall(r"^\| \d+ \| `([A-Z0-9_]+)`", specs_bauen.tags(), re.M):
    check(f"`{tag}`" in _erkennung, f"06_erkennung.md nennt {tag} nicht")

print("\n9. Jeder neue Pruefpunkt gehoert zu einer Anforderung")
# Eine Sperrklinke: die Altliste darf nur schrumpfen. Ein neuer Punkt ohne
# Anforderung ist eine Funktion, die der Katalog nicht kennt.
ALTLISTE = WURZEL / "tests" / "specs_altliste.txt"
_alt = {z.strip() for z in ALTLISTE.read_text(encoding="utf-8").splitlines()
        if z.strip() and not z.startswith("#")}
_genannt = set()
for pfad in handdateien():
    _genannt |= set(re.findall(specs_bauen.TESTKENNUNG,
                               pfad.read_text(encoding="utf-8")))
for k in sorted(pruefpunkte - _genannt - _alt):
    check(False, f"{k} steht in keiner Anforderung: in specs/ eintragen")
for k in sorted(_alt & _genannt):
    check(False, f"{k} ist jetzt zugeordnet: aus der Altliste streichen")
for k in sorted(_alt - pruefpunkte):
    check(False, f"{k} gibt es nicht mehr: aus der Altliste streichen")

print("\n10. Ein Release ohne Durchsicht des Katalogs haelt an")
_kapitel = ["specs/02_funktional.md"]
_log = "## 9.1.0 (2026-01-01)\n\nText.\n\n## 9.0.0 (2025-01-01)\n\n"
_gut = "| 9.1.x | ja |\n| 9.1.x | yes |\n"
_rb = specs_bauen.release_befunde
check(not _rb(_kapitel, _log, _gut, "9.1.0"), "Kapitel geaendert wird abgewiesen")
check(_rb(["app/serve.py"], _log, _gut, "9.1.0"),
      "Release ohne Kapitel laeuft durch")
check(_rb(["specs/erzeugt/tags.md"], _log, _gut, "9.1.0"),
      "Erzeugtes zaehlt als Durchsicht")
_grund = _log.replace("Text.", "Text.\n\nKatalog unverändert: nur Pakete.")
check(not _rb(["app/serve.py"], _grund, _gut, "9.1.0"),
      "die begruendete Zeile wirkt nicht")
_fremd = _log.replace("## 9.0.0 (2025-01-01)\n\n",
                      "## 9.0.0 (2025-01-01)\n\nKatalog unverändert: alt.\n")
check(_rb(["app/serve.py"], _fremd, _gut, "9.1.0"),
      "die Zeile eines aelteren Release gilt mit")
check(_rb(["app/serve.py"], _log.replace("Text.", "Katalog unverändert:"),
          _gut, "9.1.0"), "die Zeile ohne Grund gilt")

print("\n11. SECURITY.md nennt die Fassungsreihe des Release")
check(_rb(_kapitel, _log, "| 9.0.x | ja |\n| 9.0.x | yes |\n", "9.1.0"),
      "alte Fassungsreihe in SECURITY.md laeuft durch")
check(len(_rb(_kapitel, _log, "| 9.1.x | ja |\n", "9.1.0")) == 1,
      "die englische Zeile wird nicht verlangt")

print("\n12. Die Werte im Text sind die Werte im Code")
# Der Katalog sagte, der Heimatort bleibe lesbar; `taxonomy.yaml` maskiert ihn.
# Das fand nur ein Leser. Was sich vergleichen laesst, wird verglichen.
import yaml

def _lies(rel):
    return (WURZEL / rel).read_text(encoding="utf-8")

def _steht(rel, *teile):
    text = re.sub(r"\s+", " ", _lies(rel))
    for t in teile:
        check(str(t) in text, f"{rel} nennt {t} nicht mehr, der Code schon")

_tax = yaml.safe_load(_lies("packs/ch/taxonomy.yaml"))
_tags = {t["tag"]: t for t in _tax["tags"]}
_zeilen = 0
_stufe = None
_text06 = _lies("specs/06_erkennung.md").split("## Fehlerbudgets")[0]
for z in _text06.splitlines():
    t = re.match(r"### Stufe (\d)", z)
    if t:
        _stufe = int(t.group(1))
        continue
    if z.startswith("### "):
        _stufe = None
    if _stufe is None or not z.startswith("| `"):
        continue
    zellen = [c.strip() for c in z.strip("|").split("|")]
    for tag in re.findall(r"`([A-Z0-9_]+)`", zellen[0]):
        _zeilen += 1
        e = _tags.get(tag)
        check(e is not None, f"06_erkennung.md nennt das Tag {tag}, das es nicht gibt")
        if e is None:
            continue
        check(e["stage"] == _stufe,
              f"{tag}: Text Stufe {_stufe}, Code Stufe {e['stage']}")
        _soll = "M" if e["action"] == "mask" else "T"
        _aktion = [c.strip("*") for c in zellen[1:] if c.strip("*") in ("M", "T")]
        check(_aktion == [_soll], f"{tag}: Text {_aktion}, Code {_soll}")
        if e.get("budget"):
            _budget = [c.strip("*")[0] for c in zellen[1:]
                       if re.match(r"\*{0,2}[RAP]( |\*|$)", c)]
            check(not _budget or _budget[0] == e["budget"],
                  f"{tag}: Text Budget {_budget}, Code {e['budget']}")
check(_zeilen == len(_tags),
      f"06_erkennung.md fuehrt {_zeilen} Tags in den Stufen, es sind {len(_tags)}")

from core.einstellungen import (GROESSEN, GEMESSENE_MINDESTBREITE,
                                VORGABE_PORT, WIDGET_BREITE, WIDGET_RAHMEN)
from core.masking import MIN_PART_LEN
# Seit 2.7.0 im Pack (`weiterverfolgen`), nicht mehr als Liste im Kern.
PROPAGATE_TAGS = {_t["tag"] for _t in _tax["tags"] if _t.get("weiterverfolgen")}

_steht("specs/02_funktional.md", f"127.0.0.1:{VORGABE_PORT}")
_sw = _tax["thresholds"]
_steht("specs/06_erkennung.md",
       *(f"`{k}` = {_sw[k]:.2f}" for k in ("R", "A", "P")))
_steht("specs/04_architektur.md", *(f"`{t}`" for t in sorted(PROPAGATE_TAGS)),
       f"ab {MIN_PART_LEN} Zeichen", "Überlappung 128", "Schritt 382",
       "davon 510 nutzbar")
_steht("specs/10_oberflaeche.md",
       f"Breite {WIDGET_BREITE} px ({GEMESSENE_MINDESTBREITE} Inhalt, "
       f"{WIDGET_RAHMEN} Rahmen)",
       f"Grösse {GROESSEN[0]} bis {GROESSEN[-1]} %")

from oberflaeche_quelle import js_text
_js = js_text()
_weg = re.findall(r'"([\w-]+)"', re.search(
    r"const ARBEITSWEG = \[(.*?)\];", _js, re.S).group(1))
_stand = _lies("specs/10_oberflaeche.md").split("## Tastatur")[1]
_orte = [_stand.find(f"`{k}`") for k in _weg]
check(-1 not in _orte, "10_oberflaeche.md: ein Element des Tab-Wegs fehlt")
check(_orte == sorted(_orte),
      "10_oberflaeche.md: der Tab-Weg steht in anderer Folge als ARBEITSWEG")
_accept = re.search(r'id="datei"[^>]*?accept="([^"]+)"',
                    _lies("app/static/index.html")).group(1).split(",")
_steht("specs/10_oberflaeche.md", *(f"`{e}`" for e in _accept))
_adr = yaml.safe_load(_lies("app/static/adressen.json"))["eintraege"]
_burger = _stand = _lies("specs/10_oberflaeche.md").split("## Burgermenü")[1]
_i18n_de = specs_bauen._flach(specs_bauen._i18n()["de"])
_orte = [_burger.find(_i18n_de[e["schluessel"]]) for e in _adr]
check(-1 not in _orte and _orte == sorted(_orte),
      "10_oberflaeche.md: das Burgermenue weicht von adressen.json ab")

_serve = "\n".join([_lies("app/serve.py")] + [_lies(f"app/{_p.name}") for _p in sorted((WURZEL / "app").glob("dienst_*.py"))])
for teil in re.findall(r'^\s+"([a-z-]+-src|object-src|base-uri|frame-ancestors)'
                       r' ', _serve, re.M):
    check(teil.split("-")[0] in _lies("specs/13_sicherheit.md"),
          f"13_sicherheit.md nennt {teil} nicht")

_train = _lies("train.py")
_08 = _lies("specs/08_synthese_training.md")
for name, zeile in (("--epochs", "| Epochen | 3 |"),
                    ("--lr", "| Lernrate | 3e-5 |"),
                    ("--max-length", "| Sequenzlänge | 512 |")):
    wert = re.search(name + r'", type=\w+, default=([\w.-]+)', _train).group(1)
    soll = zeile.split("|")[2].strip()
    check(float(wert) == float(soll), f"train.py {name}={wert}, Katalog {soll}")
    check(zeile in _08, f"08 fuehrt die Zeile {zeile} nicht")
# `remove_unused_columns=False`: sonst wirft der Trainer `lehrer_frei` still weg
# (ch-v71c, 25.11.2026, trainierte deshalb mit Lehrer ueberall).
for wert in ("{\"warmup_ratio\": 0.1}", "{\"warmup_steps\": 0.1}", "weight_decay=0.01",
             "remove_unused_columns=False", "kommt im Training nicht an"):
    check(wert in _train, f"train.py: {wert} nicht mehr gefunden")

print("\n13. Niemand verweist auf ein Dokument, das nur noch Wegweiser ist")
# Seit 30.10.2026 steht die Spezifikation in specs/; sechs Dateien unter docs/
# sagen nur noch «umgezogen». Kommentare im Code zeigten bis 8.12.2026 an
# 16 Stellen weiter dorthin (Gegenpruefung, O8-G9): ein Werkzeug, das dem
# Verweis folgt, findet einen Satz statt des Vertrags.
import subprocess
_weg13 = sorted(d.relative_to(WURZEL).as_posix() for d in (WURZEL / "docs").glob("*.md")
                if "umgezogen" in d.read_text(encoding="utf-8"))
check(len(_weg13) >= 6, f"nur {len(_weg13)} Wegweiser unter docs/ erkannt")
_verfolgt13 = subprocess.run(["git", "ls-files"], cwd=WURZEL, capture_output=True,
                             text=True).stdout.split()
for _f13 in _verfolgt13:
    # docs/ selbst; die README unter packs/*/eval/real|markup liegen in einem
    # Ordner auf der Sperrliste und werden nicht gelesen (CLAUDE.md, Personendaten).
    if _f13.startswith("docs/") or re.match(r"packs/[^/]+/eval/(real|markup)/", _f13):
        continue
    _pf13 = WURZEL / _f13
    if _pf13.suffix not in {".py", ".js", ".fish", ".css", ".html", ".yml", ".yaml",
                            ".md", ".toml", ".txt"} and _pf13.name != ".gitignore":
        continue
    if not _pf13.is_file():
        continue
    _t13 = _pf13.read_text(encoding="utf-8", errors="ignore")
    for _w13 in _weg13:
        check(_w13 not in _t13, f"{_f13} verweist auf {_w13}, das nur noch Wegweiser ist")
print(f"   {len(_weg13)} Wegweiser, {len(_verfolgt13)} verfolgte Dateien durchsucht")

print("\n14. Das englische Bedrohungsmodell haelt Schritt mit Kapitel 13")
# Strategiebericht S17 (seit 2.9.0): docs/THREAT_MODEL.md fasst Kapitel 13
# englisch zusammen. Jede Pruefung, die Kapitel 13 nennt, muss dort auch
# stehen; sonst ist eine neue Massnahme nur auf Deutsch dokumentiert.
_tm14 = (WURZEL / "docs" / "THREAT_MODEL.md").read_text(encoding="utf-8")
_k14 = set(re.findall(specs_bauen.TESTKENNUNG, (WURZEL / "specs" / "13_sicherheit.md").read_text(encoding="utf-8")))
check(len(_k14) >= 5, f"Kapitel 13 nennt nur {len(_k14)} Pruefungen, die Suche greift nicht")
for _t14 in sorted(_k14 - set(re.findall(specs_bauen.TESTKENNUNG, _tm14))):
    check(False, f"docs/THREAT_MODEL.md nennt {_t14} aus Kapitel 13 nicht")
check("umgezogen" not in _tm14, "docs/THREAT_MODEL.md ist ein Wegweiser geworden")
print(f"   {len(_k14)} Pruefungen aus Kapitel 13 auch im Bedrohungsmodell")

print("\n15. Datenblatt und Serveranleitung: vier Sprachen, bestehende Pruefungen, aktuelle Fassung")
# Seit 2.9.0 (Firmenfassung, Ge25): vier Dokumente fuer die IT einer Organisation.
# Sie nennen Pruefungen und eine Fassung; beides veraltet still, wenn niemand
# hinsieht. Die deutsche und die englische Fassung muessen dieselben Pruefungen
# nennen, jede muss im Testkatalog stehen, und die Fassung im Text darf nicht
# hinter VERSION zurueckfallen.
_kat15 = (WURZEL / "specs" / "erzeugt" / "testkatalog.md").read_text(encoding="utf-8")
_ver15 = re.search(r'^VERSION = "(\d+)\.(\d+)\.', (WURZEL / "app" / "serve.py").read_text(encoding="utf-8"), re.M)
check(_ver15 is not None, "VERSION in app/serve.py nicht gefunden")
_fass15: set[str] = set()
# Seit 2.9.2 (nachgereicht) auch franzoesisch und italienisch: jede Uebersetzung nennt dieselben
# Pruefungen wie die deutsche Fassung und dieselbe Fassungsnummer.
for _de15, *_andere15 in (("DATENBLATT.md", "DATASHEET.md", "FICHE_TECHNIQUE.md", "SCHEDA_TECNICA.md"),
                          ("SERVERBETRIEB.md", "SERVER_SETUP.md", "GUIDE_SERVEUR.md", "GUIDA_SERVER.md")):
    _t15 = {n: (WURZEL / "docs" / n).read_text(encoding="utf-8") for n in (_de15, *_andere15)}
    _ids15 = {n: set(re.findall(specs_bauen.TESTKENNUNG, t)) for n, t in _t15.items()}
    for _en15 in _andere15:
        check(_ids15[_de15] == _ids15[_en15],
              f"docs/{_de15} und docs/{_en15} nennen verschiedene Pruefungen: "
              f"{sorted(_ids15[_de15] ^ _ids15[_en15])}")
    for _n15, _menge15 in _ids15.items():
        for _id15 in sorted(_menge15):
            check(f"### {_id15}:" in _kat15, f"docs/{_n15} nennt {_id15}, das es nicht gibt")
    for _n15, _text15 in _t15.items():
        _fass15 |= set(re.findall(r"(?:Fassung|release|[Vv]ersione?|maschera:|refs/tags/v)\s?(\d+\.\d+\.\d+)", _text15))
check(len(_fass15) == 1, f"die acht Dokumente nennen verschiedene Fassungen: {sorted(_fass15)}")
if _ver15 and _fass15:
    _doc15 = max(tuple(int(x) for x in f.split(".")[:2]) for f in _fass15)
    _min15 = min(tuple(int(x) for x in f.split(".")[:2]) for f in _fass15)
    check(_min15 >= (int(_ver15.group(1)), int(_ver15.group(2))),
          f"Datenblatt und Serveranleitung nennen {sorted(_fass15)}, VERSION ist weiter")
print(f"   acht Dokumente, Fassung {sorted(_fass15)}")

print("\n16. Paketgroessen und Windows-Signatur: ueberall dieselbe Angabe")
# Gegenpruefung Gemini 12.12.2026 (G23): README, Datenblaetter und Kapitel 12
# nannten nach dem Wechsel auf ONNX noch die alten Groessen und einen
# unsignierten Windows-Installer. Kapitel 12 ist die Quelle.
_k16 = (WURZEL / "specs/12_pakete_release.md").read_text(encoding="utf-8")


def _gb16(text: str, zeile: str) -> set[str]:
    return {m.replace(".", ",") for m in re.findall(
        rf"{zeile}[^\n]*?(?:rund|about|circa|environ) (\d+[.,]\d) (?:GB|Go)", text)}


_soll16 = {art: _gb16(_k16, rf"\| (?:\*\*)?{art}") for art in ("AppImage", "Docker")}
check(all(len(v) == 1 for v in _soll16.values()), f"Kapitel 12 uneinig: {_soll16}")
for _d16, _zeilen in (("README.md", {"AppImage": r"\| \*\*AppImage", "Docker": r"\| \*\*Docker"}),
                      ("README.de.md", {"AppImage": r"\| \*\*AppImage", "Docker": r"\| \*\*Docker"}),
                      ("docs/DATASHEET.md", {"Docker": r"\| Size"}),
                      ("docs/DATENBLATT.md", {"Docker": r"\| Grösse"}),
                      ("docs/SCHEDA_TECNICA.md", {"Docker": r"\| Dimensione"}),
                      ("docs/FICHE_TECHNIQUE.md", {"Docker": r"\| Taille"})):
    _t16 = (WURZEL / _d16).read_text(encoding="utf-8")
    for _art, _z in _zeilen.items():
        check(_gb16(_t16, _z) == _soll16[_art],
              f"{_d16}: {_art} {_gb16(_t16, _z)} statt {_soll16[_art]} wie in Kapitel 12")
# Gegenpruefung Gemini 20.12.2026 (G23): nur AppImage und Docker wurden
# verglichen; Flatpak, Windows und macOS standen ueberall zu gross, auch auf
# der Release-Seite und der Webseite. Jetzt alle fuenf, auch dort.
_alle16 = {"AppImage": r"\| AppImage", "Flatpak": r"\| Flatpak", "Windows": r"\| Windows-Installer",
           "arm64": r"\| macOS arm64", "Intel": r"\| macOS Intel"}
_q16 = {a: _gb16(_k16, z) for a, z in _alle16.items()}
check(all(len(v) == 1 for v in _q16.values()), f"Kapitel 12 ohne Groesse: {_q16}")
for _d16, _zeilen in (
        ("README.md", {"Flatpak": r"\| \*\*Flatpak", "Windows": r"\| \*\*Windows installer",
                       "arm64": r"\| \*\*macOS disk image, Apple", "Intel": r"\| \*\*macOS disk image, Intel"}),
        ("README.de.md", {"Flatpak": r"\| \*\*Flatpak", "Windows": r"\| \*\*Windows-Installer",
                          "arm64": r"\| \*\*macOS-Abbild, Apple", "Intel": r"\| \*\*macOS-Abbild, Intel"})):
    _t16 = (WURZEL / _d16).read_text(encoding="utf-8")
    for _art, _z in _zeilen.items():
        check(_gb16(_t16, _z) == _q16[_art],
              f"{_d16}: {_art} {_gb16(_t16, _z)} statt {_q16[_art]} wie in Kapitel 12")
# Gegenpruefung Gemini 22.12.2026 (G24): die Datenblaetter trugen die Leckrate
# des Modells davor, und drei Dateien eine alte PyMuPDF.
_leck16 = re.search(r"Leckrate\) \| \*\*(\d,\d\d) %", (WURZEL / "README.de.md").read_text(encoding="utf-8"))
check(_leck16 is not None, "README.de.md nennt keine Leckrate mehr")
for _d16 in ("DATASHEET", "DATENBLATT", "FICHE_TECHNIQUE", "SCHEDA_TECNICA"):
    _r16 = set(re.findall(r"\b0[.,]0\d(?= %)", (WURZEL / f"docs/{_d16}.md").read_text(encoding="utf-8")))
    check(_leck16 is not None and {w.replace(".", ",") for w in _r16} == {_leck16[1]},
          f"docs/{_d16}.md: Leckrate {_r16} statt {_leck16 and _leck16[1]} wie im README")
_mu16 = re.search(r"^pymupdf==(\d+\.\d+)", (WURZEL / "tools/paket/sperre/pdf.txt").read_text(), re.M)
for _d16, _wort in (("README.md", "current PyMuPDF "), ("README.de.md", "aktuelle PyMuPDF "),
                    ("specs/12_pakete_release.md", "PyMuPDF 1.28.2 statt ")):
    check(_mu16 is not None and f"{_wort}{_mu16[1]}" in (WURZEL / _d16).read_text(encoding="utf-8"),
          f"{_d16}: andere PyMuPDF als in der Sperrliste ({_mu16 and _mu16[1]})")
_ru16 = (WURZEL / "tools/paket/release-unten.md").read_text(encoding="utf-8")
for _art, _datei in (("AppImage", "x86_64.AppImage`"), ("Flatpak", "x86_64.flatpak`"),
                     ("Windows", "x64-setup.exe`"), ("arm64", "arm64.dmg`"), ("Intel", "x86_64.dmg`")):
    _m16 = re.search(re.escape(_datei) + r"[^\n]*?\| (\d+[.,]\d) GB", _ru16)
    check(bool(_m16) and {_m16.group(1).replace(".", ",")} == _q16[_art],
          f"release-unten.md: {_art} {_m16 and _m16.group(1)} statt {_q16[_art]}")
for _s16 in ("site/index.html", "site/fr/index.html", "site/it/index.html", "site/en/index.html"):
    # Die Webseite liegt nur im Arbeitsbaum, nicht im oeffentlichen Paket.
    # Dort fehlt sie ganz; hier faellt eine einzelne fehlende Seite auf.
    if not (WURZEL / "site").is_dir():
        break
    _t16 = (WURZEL / _s16).read_text(encoding="utf-8")
    for _art, _datei in (("AppImage", "appimage"), ("Flatpak", "flatpak"), ("Windows", "windows"),
                         ("arm64", "macos"), ("Intel", "macos-intel")):
        _m16 = re.search(rf'data-datei="{_datei}">.*?class="groesse">(\d+[.,]\d) G', _t16)
        check(bool(_m16) and {_m16.group(1).replace(".", ",")} == _q16[_art],
              f"{_s16}: {_art} {_m16 and _m16.group(1)} statt {_q16[_art]}")
if re.search(r"seit \d+\.\d+\.\d+ signiert", _k16):
    for _d16 in ("README.md", "README.de.md", "docs/THREAT_MODEL.md", "tools/paket/RELEASE-NOTES.md"):
        _t16 = (WURZEL / _d16).read_text(encoding="utf-8")
        check(not re.search(r"(?i)(Windows[- ]installer|installer)[^.]{0,40}(is not|ist|sind weiter)\s+"
                            r"(nicht )?(not )?signed|Windows-Installer[^.]{0,30}nicht signiert", _t16),
              f"{_d16}: Windows-Installer noch als unsigniert beschrieben")
    # Gegenpruefung Gemini 20.12.2026 (G24): WINDOWS.md nannte eine
    # Fassung als signiert, die unsigniert hinausging.
    _seit16 = set(re.findall(r"seit (\d+\.\d+\.\d+) signiert", _k16))
    _win16 = (WURZEL / "tools/paket/WINDOWS.md").read_text(encoding="utf-8")
    check(set(re.findall(r"[Ss]eit (\d+\.\d+\.\d+) signier", _win16)) <= _seit16,
          f"WINDOWS.md nennt eine andere Fassung als Kapitel 12 ({_seit16})")
else:
    # Umgekehrt (3.0.0): solange Kapitel 12 «nicht signiert» sagt, behauptet
    # kein Text fuer Leser das Gegenteil.
    for _d16 in ("README.md", "README.de.md", "docs/THREAT_MODEL.md", "tools/paket/RELEASE-NOTES.md",
                 "tools/paket/RELEASE-NOTES.fr.md", "tools/paket/RELEASE-NOTES.it.md",
                 "tools/paket/release-unten.md", "tools/paket/WINDOWS.md"):
        _t16 = (WURZEL / _d16).read_text(encoding="utf-8")
        check(not re.search(r"(?i)(installer|installateur|installazione)[^.]{0,40}"
                            r"(is signed|ist signiert|sind[^.]{0,20}signiert|est signé|è firmato)"
                            r"|signed with a Certum|mit einem Certum-Zertifikat signiert", _t16),
              f"{_d16}: Windows-Installer als signiert beschrieben, Kapitel 12 sagt nicht signiert")
print("   alle fuenf Pakete gleich gross, auch Release-Seite und Webseite; Windows-Signatur ueberall gleich")

print()
if failures:
    print(f"{len(failures)} FEHLER")
    sys.exit(1)
print("OK: der Katalog ist vollstaendig verdrahtet")
