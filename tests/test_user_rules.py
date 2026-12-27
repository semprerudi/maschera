#!/usr/bin/env python3
"""Eigene Regeln des Anwenders — Schritt 11."""
import sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core import user_rules
from core.inference import filter_text
from packs import load_pack

failures: list[str] = []
def check(ok, msg):
    if not ok:
        failures.append(msg)
        print(f"   FEHL {msg}")

pack = load_pack("ch")
print("1. Etikett, Wortliste, Kollisionen")

# ⚠️ ENGLISCHE Schluessel — und das ist der Punkt dieser Pruefung. Die
# deutschen werden weiter gelesen; eine Pruefung, die auf ihnen fuhre,
# bliebe gruen und pruefte den Rueckfall statt des Formats.
YAML = """
version: 1
rules:
  - id: dossier
    name: Dossier number
    placeholder: Dossier
    type: label
    labels: ["Dossier-Nr.", "Dossier Nr."]
    value_form: digits_grouped
    min: 6
    max: 16
  - id: projekte
    placeholder: Projekt
    type: wordlist
    words: ["Seerose", "Nordwind"]
"""

def schreibe(inhalt):
    f = tempfile.NamedTemporaryFile("w", suffix=".yaml", delete=False,
                                    encoding="utf-8")
    f.write(inhalt); f.close()
    return f.name

regeln = user_rules.lade(schreibe(YAML), pack)
check(len(regeln) == 2, f"2 Regeln erwartet, {len(regeln)}")

TEXT = ("Betreffend Dossier Nr. 19 047 789 laeuft das Projekt Seerose.\n"
        "Die Dossier-Nr. 12 345 678 wurde korrigiert.\n"
        "Die Gebuehr betraegt CHF 50.00.")
e = filter_text(TEXT, pack, None, rules=regeln)
check("[Dossier_1]" in e.masked, "Dossiernummer nicht maskiert")
check("[Projekt_1]" in e.masked, "Projektname nicht maskiert")
check("19 047 789" not in e.masked, "Nummer blieb im Klartext")
check("CHF 50.00" in e.masked, "Gebuehr faelschlich maskiert")
print(f"   {e.masked.splitlines()[0]}")

print("\n2. Wachen gegen Fehleingaben")
# Zweistellige Kennungen und der erwartete Schluessel je Fall: mit `id: a`
# scheiterten vier von fuenf schon an der Kennung und prueften ihre Wache nie
# (Gegenpruefung 28.11.2026).
for inhalt, grund, soll in [
    ("rules: [{id: aa, type: wordlist, words: ['AG','Wil']}]",
     "zu kurze Woerter", "regel_woerter_kurz"),
    ("rules: [{id: bb, type: label, labels: []}]",
     "Etikett fehlt — Wertform traefe jede Zahl", "regel_etiketten_leer"),
    ("rules: [{id: 'Gross', type: wordlist, words: ['Test']}]",
     "Kennung mit Grossbuchstaben", "regel_kennung"),
    ("rules: [{id: cc, placeholder: FULLNAME, type: wordlist, words: ['Test']}]",
     "Platzhalter kollidiert mit dem Pack", "regel_platzhalter_vergeben"),
    ("rules: [{id: dd, type: regex, pattern: '(('}]",
     "ungueltiges Regex", "regel_muster_ungueltig"),
]:
    try:
        user_rules.lade(schreibe(inhalt), pack)
        check(False, f"haette abbrechen muessen: {grund}")
    except SystemExit as e:
        check(getattr(e, "schluessel", None) == soll,
              f"{grund}: abgelehnt mit {getattr(e, 'schluessel', None)}, erwartet {soll}")
        print(f"   OK   abgelehnt: {grund}")

print("\n2b. Die alten deutschen Schluessel werden gelesen — aber gemeldet")
# ⚠️ Das Format ist englisch. Ein hartes Abweisen der deutschen
# Schluessel legte eine laufende Einrichtung lahm; ein stilles Annehmen
# liesse zwei Formate nebeneinander stehen. Also: lesen und sagen.
ALT = """
version: 1
regeln:
  - id: projekte
    bezeichnung: interne Projektnamen
    platzhalter: Projekt
    art: wortliste
    woerter: ["Seerose", "Nordwind"]
"""
_alt: set = set()
_r = user_rules.lade(schreibe(ALT), pack, _alt)
check(len(_r) == 1, f"die alte Datei wurde nicht gelesen: {len(_r)} Regeln")
check(_r[0].bezeichnung == "interne Projektnamen",
      f"die Bezeichnung ging verloren: {_r[0].bezeichnung!r}")
# ⚠️ Jede Umbenennung wird BEIM NAMEN genannt. Eine Warnung «irgendwas ist
# alt» zwingt den Anwender zum Suchen; die Namen stehen ohnehin schon da.
for _paar in ("regeln → rules", "bezeichnung → name", "art → type",
              "woerter → words", "platzhalter → placeholder",
              "wortliste → wordlist"):
    check(_paar in _alt, f"nicht gemeldet: {_paar} (gemeldet: {sorted(_alt)})")

# Und andersherum: eine englische Datei meldet NICHTS. Sonst stuende die
# Warnung dauerhaft da und waere nach einer Woche unsichtbar.
_sauber: set = set()
user_rules.lade(schreibe(YAML), pack, _sauber)
check(not _sauber, f"die englische Datei meldet Altlasten: {sorted(_sauber)}")
print(f"   OK   {len(_alt)} Umbenennungen gemeldet, englisch meldet nichts")

print("\n3. Benutzertags koennen nie ins Training gelangen")
# `X_<id>` steht in keiner taxonomy.yaml. Geriete ein solcher Tag je in einen
# Trainingssatz, wirft align() KeyError — lauter Fehler statt stillem
# Labelverlust. Das ist die Bauweise, keine Absicht.
#
# Den Beleg dafuer fuehrt `tests/test_alignment.py` Punkt 5: dort wirft
# `align()` auf einem unbekannten Tag wirklich `KeyError`. Hier wird
# geprueft, was hierher gehoert: dass `X_dossier` kein Tag des
# Labelvertrags ist.
tags = {t.tag for t in pack.get_tags()}
check("X_dossier" not in tags, "Benutzertag steht in der Taxonomie")
print("   OK   X_dossier ist kein Tag des Labelvertrags")

print("\n4. MASCHERA_REGELN zeigt auf die Regeln")
import os as _os
from pathlib import Path as _Path
import tempfile as _tempfile

_ordner = _tempfile.TemporaryDirectory()
_datei = _Path(_ordner.name) / "regeln.yaml"
_datei.write_text(
    "version: 1\nregeln:\n  - id: probe\n    platzhalter: Probe\n"
    "    art: wortliste\n    woerter: [\"Testfirma\"]\n",
    encoding="utf-8")

_alt = _os.environ.pop("MASCHERA_REGELN", None)
_os.environ["MASCHERA_REGELN"] = str(_datei)
try:
    _regeln = user_rules.lade(pack=pack)
    check(len(_regeln) == 1 and _regeln[0].id == "probe",
          "MASCHERA_REGELN wurde nicht gelesen — Regeln still weg")
finally:
    _os.environ.pop("MASCHERA_REGELN", None)
    if _alt is not None:
        _os.environ["MASCHERA_REGELN"] = _alt
print("   OK   MASCHERA_REGELN gelesen")

print("\n5. Eigene Regeln: Wettbewerb ueber die Laenge, keine Stufe")
# ⚠️⚠️ WAS WIRKLICH GILT: eine eigene Regel steht gleichrangig neben den
# Packmustern, und die LAENGERE Spanne gewinnt. Bei GLEICHER Laenge gewinnt
# die Regel, seit 2.7.0 auch vor einem Packmuster — getragen von der
# Rangtabelle in `merge`, nicht von der
# Reihenfolge in einer Liste. Ein Feld `stage`, das dokumentiert ist und
# nichts bewirkt, waere ein Knopf ohne Wirkung.
from core.inference import merge as _merge
from core.laeufer import Scored as _Scored

_R5 = """
version: 1
rules:
  - id: probe
    name: Probe
    placeholder: Probe
    type: label
    labels: ["Dossier-Nr."]
    value_form: digits_grouped
    min: 6
    max: 14
"""
# ⚠️ EIN MEHRWORTIGER WERT, MIT ABSICHT. Trifft die Regel ein einziges
# Wort («123456»), zieht `auf_wortgrenzen` eine kuerzere Modellspanne darin
# («2345») VOR dem Zusammenfuehren auf das ganze Wort auf: aus «kuerzer»
# wird still «gleich lang», und der Fall prueft zweimal dasselbe.
#
# Echt kuerzer geht nur, wenn die Regel mehrere Woerter trifft: die
# Modellspanne liegt dann auf EINEM davon und bleibt kuerzer.
_t5 = "Betreff: Dossier-Nr. 19 047 789 zur Kenntnis."
_u5 = user_rules.erkenne(_t5, user_rules.lade(schreibe(_R5), pack))
check(len(_u5) == 1 and _t5[_u5[0].start:_u5[0].end] == "19 047 789",
      f"die Probe-Regel trifft nicht wie erwartet: "
      f"{[_t5[s.start:s.end] for s in _u5]}")
_w5 = _t5.index("19 047 789")
_m5 = _t5.index("047")
for _name, (_a, _b), _soll in (
        ("laenger", (_t5.index("Dossier-Nr."), _w5 + 10), "model"),
        ("gleich lang", (_w5, _w5 + 10), "benutzer"),
        ("kuerzer", (_m5, _m5 + 3), "benutzer")):
    _s5, _ = _merge(_t5, [_Scored("CASE_ID", _a, _b, 0.99)], pack,
                    user_spans=_u5)
    _ist = [s.source for s in _s5]
    check(_ist == [_soll],
          f"Modellspanne {_name}: gewonnen hat {_ist}, erwartet [{_soll!r}]")

print("\n5b. Ein altes `stage` bricht nichts — und wird gemeldet")
# ⚠️ Nicht abweisen, sonst legt eine bestehende Regeldatei ueber Nacht die
# Einrichtung lahm. Und nicht still: sonst glaubt der Anwender weiter an
# einen Vorrang, den es nie gab. Beides zusammen ist die Zusage.
for _schl in ("stage", "stufe"):
    _alt5: set = set()
    _r5b = user_rules.lade(
        schreibe(_R5.replace("    max: 14\n", f"    max: 14\n    {_schl}: 1\n")),
        pack, _alt5)
    check(len(_r5b) == 1, f"`{_schl}: 1` bricht die Regeldatei")
    check(f"{_schl} → ✕" in _alt5,
          f"`{_schl}` wird nicht gemeldet (gemeldet: {sorted(_alt5)})")
    check(_r5b and _r5b[0].recognizer.stage == 2,
          f"`{_schl}: 1` wirkt noch — die Regel hat Stufe "
          f"{_r5b[0].recognizer.stage if _r5b else '?'}")
if not failures:
    print("   OK   laenger gewinnt, gleich lang und kuerzer die Regel; "
          "`stage` gemeldet und ohne Wirkung")

print("\n6. Gegenpruefung 27.11.2026: Platzhalter, Abstand in Woertern, letter_digits")
def _lade6(yaml_text):
    try:
        return user_rules.lade(schreibe(yaml_text), pack)
    except SystemExit as e:
        return e
_e6 = _lade6("rules:\n  - id: r1\n    type: wordlist\n    words: [Geheimwort]\n    placeholder: 2026Case\n")
check(getattr(_e6, "schluessel", None) == "regel_platzhalter",
      f"Platzhalter mit Ziffer vorne angenommen: {_e6!r}")
_e6 = _lade6("rules:\n  - id: r_a\n    type: wordlist\n    words: [AlphaWert]\n    placeholder: Fall\n"
             "  - id: r_b\n    type: wordlist\n    words: [BetaWert]\n    placeholder: Fall\n")
check(getattr(_e6, "schluessel", None) == "regel_platzhalter_doppelt",
      f"doppelter Platzhalter angenommen: {_e6!r}")
_r6 = _lade6("rules:\n  - id: dossier\n    type: label\n    labels: ['Dossier-Nr.']\n"
             "    value_form: digits\n    min: 4\n    max: 8\n")
_t6 = "Dossier-Nr. des Kunden 123456, Dossier-Nr.:   654321, Dossier-Nr. a b c d 777777"
_m6 = filter_text(_t6, pack, None, rules=_r6).masked
check("123456" not in _m6 and "654321" not in _m6,
      f"Abstand zaehlt Zeichen statt Woerter: {_m6!r}")
check("777777" in _m6, f"vier Woerter dazwischen sollten nicht mehr reichen: {_m6!r}")
_r6 = _lade6("rules:\n  - id: kurz\n    type: label\n    labels: ['Nr']\n"
             "    value_form: letter_digits\n    min: 2\n    max: 2\n")
check(r"\d{2,2}" in _r6[0].recognizer.regex.pattern,
      f"letter_digits zieht 2 ab: {_r6[0].recognizer.regex.pattern}")
if not failures:
    print("   OK   Platzhalter mit Buchstabe vorne und einmalig, Abstand in Woertern")

print("\n7. Wortlisten mit Satzzeichen am Rand; die Datei muss `rules:` tragen")
_r7 = _lade6("rules:\n  - id: wl\n    type: wordlist\n    words: ['Dr.', 'C++', 'Seerose']\n")
_t7 = "Kontakt: Dr. Meier kennt C++, Seerosen und die Seerose."
_g7 = [_t7[s.start:s.end] for s in user_rules.erkenne(_t7, _r7)]
check(_g7 == ["Dr.", "C++", "Seerose"], f"Wortliste: {_g7}")
# Issue #24 (8.12.2026): eine Datei in einem anderen Format (`patterns:`)
# ergab still null Regeln, und die Oberflaeche meldete «Gespeichert».
for _y7 in ("- a\n- b\n", "rules: 5\n",
            "schema_version: 1\npatterns:\n  X:\n    tag: ORG\n    pattern: Appenzeller\n",
            # Auch neben gueltigen Regeln: der fremde Teil fiel still weg (B4).
            "rules:\n  - id: akte\n    type: regex\n    pattern: 'AK-[0-9]{4}'\n"
            "patterns:\n  - id: dossier\n    regex: 'DS-[0-9]{4}'\n"):
    _e7 = _lade6(_y7)
    check(getattr(_e7, "schluessel", None) == "regeln_form",
          f"{_y7!r} still als leere Regeln gelesen: {_e7!r}")
for _y7 in ("version: 1\n", "version: 1\nrules: []\n", "version: 1\nregeln: []\n"):
    check(isinstance(_lade6(_y7), list), f"{_y7!r} ist gueltig und leer, wurde abgewiesen")
# Gegen die Regeln der IT (B2, B3): gleiche Kennung, gleicher Platzhalter.
_z7 = _lade6("rules:\n  - id: kunde\n    type: regex\n    pattern: 'KD-[0-9]{6}'\n    placeholder: Kunde\n")
for _y7, _s7 in (
        ("rules:\n  - id: kunde\n    type: regex\n    pattern: 'AK-[0-9]{4}'\n    placeholder: Akte\n",
         "regeln_kennung_zentral"),
        ("rules:\n  - id: projekt\n    type: regex\n    pattern: 'PR-[0-9]{4}'\n    placeholder: KUNDE\n",
         "regel_platzhalter_zentral")):
    try:
        user_rules.gegen_zentral(_lade6(_y7), _z7)
        check(False, f"Kollision mit der IT angenommen: {_s7}")
    except SystemExit as _e:
        check(getattr(_e, "schluessel", None) == _s7, f"falscher Grund: {_e!r}")
user_rules.gegen_zentral(_lade6("rules:\n  - id: akte\n    type: regex\n    pattern: 'AK-[0-9]{4}'\n"), _z7)
if not failures:
    print("   OK   «Dr.» und «C++» treffen, «Seerosen» nicht; Liste statt Objekt und fremdes Format abgewiesen, "
          "auch neben Regeln; Kennung und Platzhalter der IT abgewiesen")

print("\n8. Gegenpruefung 28.11.2026: Wertformen, Grossschreibung, not_after, Backtracking, Typen")
def _f8(yaml_text, text):
    return filter_text(text, pack, None, rules=_lade6(yaml_text)).masked
_m8 = _f8("rules:\n  - id: kunde\n    type: label\n    labels: ['Kunden-Nr.']\n    value_form: alphanumeric\n    min: 4\n    max: 6\n",
          "Kunden-Nr. AB12 aktiv.")
check(_m8 == "Kunden-Nr. [kunde_1] aktiv.", f"alphanumeric min 4 oder ein Wert je Etikett: {_m8!r}")
_m8 = _f8("rules:\n  - id: dos\n    type: label\n    labels: ['Dossier-Nr.']\n    value_form: digits_grouped\n    min: 3\n    max: 10\n",
          "Dossier-Nr. 123\n2026 Text.")
check("[dos_1]\n" in _m8, f"digits_grouped ueber den Zeilenumbruch: {_m8!r}")
_m8 = _f8("rules:\n  - id: betreff\n    type: label\n    labels: ['Betreff:']\n    value_form: to_end_of_line\n    min: 5\n    max: 20\n",
          "Betreff: Geheimprojekt 2026\nEnde")
check(_m8 == "Betreff: [betreff_1]\nEnde", f"to_end_of_line zerschnitten: {_m8!r}")
_m8 = _f8("rules:\n  - id: proj\n    type: regex\n    pattern: 'PRJ-[0-9]{4}'\n    ignore_case: true\n",
          "Codes: PRJ-1234 und prj-5678.")
check("prj-5678" not in _m8, f"ignore_case bei regex wirkungslos: {_m8!r}")
for _t8 in ("Projekt Nordwind ist ein Test.", "Attest fuer Projekt Nordwind."):
    _m8 = _f8("rules:\n  - id: nw\n    type: wordlist\n    words: [Nordwind]\n    not_after: [Test]\n", _t8)
    check("Nordwind" not in _m8, f"not_after greift danach oder in Teilwoertern: {_m8!r}")
check("Nordwind" in _f8("rules:\n  - id: nw\n    type: wordlist\n    words: [Nordwind]\n    not_after: [Test]\n",
                         "Test Nordwind"), "not_after davor wirkt nicht mehr")
check(getattr(_lade6("rules:\n  - id: redos\n    type: regex\n    pattern: '(a+)+b'\n"), "schluessel", None) == "regel_zu_langsam",
      "(a+)+b wird angenommen")
check(isinstance(_lade6("rules:\n  - id: fall_nr\n    type: wordlist\n    words: [Geheimwort]\n"), list),
      "id mit Unterstrich ohne placeholder abgelehnt")
check(getattr(_lade6("rules:\n  - id: ff\n    type: wordlist\n    words: [Geheimwort]\n    placeholder: fullname\n"),
              "schluessel", None) == "regel_platzhalter_vergeben", "fullname neben FULLNAME angenommen")
check(getattr(_lade6("rules:\n  - id: r1\n    type: wordlist\n    words: 123\n"), "schluessel", None) == "regel_feldtyp",
      "falscher Feldtyp ist kein Abbruch")
check(getattr(_lade6("a: &a [x]\nrules: []\nb: *a\n"), "schluessel", None) == "regeln_alias",
      "YAML-Verweise angenommen")
if not failures:
    print("   OK   Wertformen, ein Wert je Etikett, Grossschreibung, not_after davor, Backtracking, Typen, Verweise")

print("\n9. Letzte Gegenpruefung 28.11.2026: letter_digits, to_end_of_line, digits_grouped min 1")
_m9 = _f8("rules:\n  - id: akte\n    type: label\n    labels: ['Akte:']\n    value_form: letter_digits\n    min: 3\n    max: 5\n",
          "Akte: AB\n1234")
check("1234" in _m9, f"letter_digits greift ueber den Zeilenumbruch: {_m9!r}")
_m9 = _f8("rules:\n  - id: akte\n    type: label\n    labels: ['Akte:']\n    value_form: letter_digits\n    min: 3\n    max: 5\n",
          "Akte: FA12345")
check(_m9 == "Akte: [akte_1]", f"letter_digits: {_m9!r}")
_m9 = _f8("rules:\n  - id: betreff\n    type: label\n    labels: ['Betreff:']\n    value_form: to_end_of_line\n    min: 3\n    max: 25\n",
          "Prefix: A | Betreff: Geheimprojekt Nordwind Alpha")
check(_m9 == "Prefix: A | Betreff: [betreff_1]", f"to_end_of_line laesst ein Ende stehen: {_m9!r}")
_m9 = _f8("rules:\n  - id: nr\n    type: label\n    labels: ['Nr.']\n    value_form: digits_grouped\n    min: 1\n    max: 6\n",
          "Nr. 7")
check(_m9 == "Nr. [nr_1]", f"digits_grouped min 1: {_m9!r}")
if not failures:
    print("   OK   letter_digits mit Grenzen, bis Zeilenende, eine Ziffer")

print("\n10. Gegenpruefung 28.11.2026 (mittel): Leertreffer, Backtracking, Kollisionen, negative Abstaende")
import time as _time10
_n10 = len(failures)
for _p10 in ("'foo|'", "'a*'", "'(x)?'", "'\\b'"):
    _e10 = _lade6(f"rules:\n  - id: r1\n    type: regex\n    pattern: {_p10}\n")
    check(getattr(_e10, "schluessel", None) == "regel_muster_leer", f"Leertreffer {_p10} angenommen: {_e10!r}")
for _p10 in ("'(X{1,5})+!'", "'(b|bb)+z'", "'((b+)c?)+z'", "'(\\d|\\d\\d)+z'"):
    _t10 = _time10.perf_counter()
    _e10 = _lade6(f"rules:\n  - id: r1\n    type: regex\n    pattern: {_p10}\n")
    _d10 = _time10.perf_counter() - _t10
    check(getattr(_e10, "schluessel", None) == "regel_zu_langsam", f"Backtracking {_p10} angenommen: {_e10!r}")
    check(_d10 < 1.0, f"Pruefung von {_p10} dauerte {_d10:.2f} s")
# Gegenprobe: gewoehnliche Muster bleiben erlaubt und die Pruefung ist schnell.
_t10 = _time10.perf_counter()
for _p10 in ("'FALL-\\d{4}-\\d{3}'", "'[A-Z]{2}\\d{6}'", "'(?:Akte|Dossier) \\d+'",
             "'\\d{1,3}(?:\\.\\d{3})+'", "'[a-z]+@[a-z]+\\.ch'"):
    _e10 = _lade6(f"rules:\n  - id: r1\n    type: regex\n    pattern: {_p10}\n")
    check(isinstance(_e10, list), f"gewoehnliches Muster {_p10} abgelehnt: {_e10!r}")
check(_time10.perf_counter() - _t10 < 1.0, "Pruefung gewoehnlicher Muster zu langsam")


class _Stockt10:
    """Eine Uhr, die einmal 20 ms springt, wie auf einem ausgelasteten Rechner."""

    def __init__(self, wann: int) -> None:
        self.rest, self.dazu = wann, 0.0

    def perf_counter(self) -> float:
        self.rest -= 1
        if self.rest == 0:
            self.dazu = 0.02
        return _time10.perf_counter() + self.dazu


for _wann10 in range(40, 60):
    user_rules.time = _Stockt10(_wann10)  # type: ignore[attr-defined]
    try:
        _e10 = _lade6("rules:\n  - id: r1\n    type: regex\n    pattern: 'FALL-\\d{4}-\\d{3}'\n")
    finally:
        user_rules.time = _time10  # type: ignore[attr-defined]
    check(isinstance(_e10, list), f"Rechner stockt einmal (Ablesung {_wann10}), Regel abgelehnt: {_e10!r}")
_e10 = _lade6("rules:\n  - id: r_a\n    type: wordlist\n    words: [AlphaWert]\n    placeholder: Fall\n"
              "  - id: r_b\n    type: wordlist\n    words: [BetaWert]\n    placeholder: fall\n")
check(getattr(_e10, "schluessel", None) == "regel_platzhalter_doppelt", f"Fall/fall angenommen: {_e10!r}")
for _f10 in ("window: -10", "max_distance: -1"):
    _e10 = _lade6(f"rules:\n  - id: code\n    type: label\n    labels: ['Code:']\n    value_form: digits_grouped\n"
                  f"    min: 3\n    max: 8\n    {_f10}\n")
    check(getattr(_e10, "schluessel", None) == "regel_feldtyp", f"{_f10} angenommen: {_e10!r}")
check("Hallo Welt" == filter_text("Hallo Welt", pack, None, rules=[]).masked, "leerer Regelsatz veraendert Text")
if len(failures) == _n10:
    print("   OK   Leertreffer, exponentielle Muster schnell abgelehnt, Fall/fall, negative Abstaende")

print("\n11. Gesamtanalyse 1.12.2026 (G13): wiederholte Stuecke, harte Zeitgrenze beim Anwenden")
_n11 = len(failures)
for _p11 in ("'(xy|xyxy)+!'", "'(ab|abab)+c'", "'(Fall|FallFall)+;'"):
    _t11 = _time10.perf_counter()
    _e11 = _lade6(f"rules:\n  - id: r1\n    type: regex\n    pattern: {_p11}\n")
    check(getattr(_e11, "schluessel", None) == "regel_zu_langsam", f"{_p11} angenommen: {_e11!r}")
    check(_time10.perf_counter() - _t11 < 1.0, f"Pruefung von {_p11} zu langsam")
# Die Grenze beim Anwenden: eine Regel, die an der Vorpruefung vorbeikaeme,
# wird nach LAUFZEIT_JE_REGEL abgebrochen statt den Dienst aufzuhalten.
import regex as _rx11
_r11 = user_rules._baue({"id": "r1", "type": "regex", "pattern": "FALL-\\d{4}"})
import dataclasses as _dc11
_r11 = _dc11.replace(_r11, recognizer=_dc11.replace(_r11.recognizer, regex=_rx11.compile(r"(xy|xyxy)+!")))
_alt11 = user_rules.LAUFZEIT_JE_REGEL
user_rules.LAUFZEIT_JE_REGEL = 0.2
try:
    _t11 = _time10.perf_counter()
    try:
        user_rules.erkenne("xy" * 60 + "?", [_r11])
        _e11 = None
    except SystemExit as e:
        _e11 = e
    _d11 = _time10.perf_counter() - _t11
finally:
    user_rules.LAUFZEIT_JE_REGEL = _alt11
check(getattr(_e11, "schluessel", None) == "regel_zu_langsam", f"langsame Regel nicht abgebrochen: {_e11!r}")
check(_d11 < 2.0, f"Abbruch erst nach {_d11:.2f} s")
# Gegenprobe: eine gewoehnliche Regel trifft wie vorher.
_g11 = user_rules._baue({"id": "r2", "type": "regex", "pattern": "FALL-\\d{4}"})
check([(x.start, x.end) for x in user_rules.erkenne("Siehe FALL-2026.", [_g11])] == [(6, 15)],
      "gewoehnliche Regel trifft nicht mehr")
# Der Server faengt den Abbruch, statt den Arbeitsprozess zu verlieren.
_app11 = _Path(__file__).resolve().parent.parent / "app"
_serve11 = "\n".join(_p.read_text(encoding="utf-8") for _p in [_app11 / "serve.py", *sorted(_app11.glob("dienst_*.py"))])
check("except Abbruch as e:" in _serve11.split("def anonymisieren", 1)[1].split("@app.", 1)[0],
      "anonymisieren faengt den Abbruch einer Regel nicht")
if len(failures) == _n11:
    print("   OK   (xy|xyxy)+! abgelehnt, Abbruch nach der Zeitgrenze, gewoehnliche Regel trifft")

print()
print("\n12. Beispiel und Anleitung in der Oberflaeche (seit 2.10.0)")
# Das Beispiel im Regelfeld muss die Pruefung bestehen, und die Anleitung
# nennt jede Wertform in allen vier Sprachen: kommt eine dazu, faellt es hier
# auf und nicht erst einer Anwenderin.
_bsp = user_rules.lade_text(user_rules.BEISPIEL, pack)
check([r.id for r in _bsp] == ["dossier", "personen_nr"], f"Beispiel: {[r.id for r in _bsp]}")
_txt = "\n".join((Path(__file__).resolve().parent.parent / f"app/static/js/texte_{_s}.js").read_text(encoding="utf-8")
                 for _s in ("de", "fr", "it", "en"))
_felder = [z for z in _txt.splitlines() if z.strip().startswith("regelnFelder:")]
check(len(_felder) == 4, f"Anleitung in {len(_felder)} statt 4 Sprachen")
for _z in _felder:
    for _form in user_rules.WERTFORMEN:
        check(f'["{_form}",' in _z, f"Anleitung ohne Wertform {_form}")

if failures:
    print(f"FEHLGESCHLAGEN — {len(failures)}:")
    for f in failures:
        print("  -", f)
    sys.exit(1)
print("Alle Pruefungen bestanden.")
