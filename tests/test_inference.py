"""Test der Stufenzusammenfuehrung (SPEC §3, §4).

    python3 tests/test_inference.py

Ohne Modell: der Scorer ist ein Attrappen-Objekt. Genau so soll es sein — die
Zusammenfuehrung muss ohne ONNX und ohne Gewichte pruefbar bleiben.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.laeufer import Scored
from core.inference import filter_text, merge
from packs import load_pack

PACK = load_pack("ch")
failures = []


def check(c, m):
    if not c:
        failures.append(m)


class Mock:
    def __init__(self, spans): self.spans = spans
    def score(self, text): return self.spans


print("1. Schwelle aus dem Fehlerbudget")
text = "Hans Meier wohnt in Zuerich, 8001, bei der Alpin Treuhand AG."
# FULLNAME = Budget R (0.30), CITY = A (0.50), ZIPCODE = P (0.70).
#
# Ein Test, der ein Beispiel fuer eine REGEL nennt, darf keinen Tag nehmen,
# der eine Ausnahme werden kann. Deshalb ZIPCODE fuer P und ORG
# ausdruecklich als Ausnahmefall daneben.
cases = [
    ("FULLNAME", 5, 10, 0.35, True,  "R laesst 0.35 durch"),
    ("CITY",    20, 27, 0.35, False, "A verwirft 0.35"),
    ("CITY",    20, 27, 0.55, True,  "A laesst 0.55 durch"),
    ("ZIPCODE", 29, 33, 0.55, False, "P verwirft 0.55"),
    ("ZIPCODE", 29, 33, 0.75, True,  "P laesst 0.75 durch"),
]

# ⚠️ ORG kann eine Ausnahme tragen, und ihr Wert darf sich mit jeder
# Kalibrierung verschieben. Ein Tag, der eine Ausnahme werden kann, taugt
# weder als Beispiel fuer eine Regel noch als Beispiel mit FESTER ZAHL fuer
# die Ausnahme.
#
# Deshalb steht hier kein Wert, sondern der MECHANISMUS: was immer in
# `taxonomy.yaml` fuer ORG steht — knapp darunter wird verworfen, knapp
# darueber durchgelassen. Der Test ueberlebt jede Neukalibrierung und
# faellt trotzdem, wenn die Ausnahme nicht mehr greift.
org = PACK.get_thresholds()["ORG"]
check(org != PACK.get_thresholds()["ZIPCODE"],
      "ORG traegt denselben Wert wie ein gewoehnliches P-Tag — dann ist "
      "die Ausnahme wirkungslos und gehoert gestrichen")
for p_wert, want, why in ((org - 0.05, False, "knapp unter der Ausnahme"),
                          (org + 0.05, True,  "knapp ueber der Ausnahme")):
    spans, _ = merge(text, [Scored("ORG", 43, 60, p_wert)], PACK)
    got = any(s.tag == "ORG" for s in spans)
    check(got == want, f"ORG {why}: erwartet {want}, erhalten {got}")
    print(f"   {'OK  ' if got == want else 'FEHL'} {'ORG':<10} "
          f"p={p_wert:.2f}  {why} ({org:.2f})")
for tag, a, b, p, want, why in cases:
    spans, dropped = merge(text, [Scored(tag, a, b, p)], PACK)
    got = any(s.tag == tag for s in spans)
    check(got == want, f"{why}: erwartet {want}, erhalten {got}")
    print(f"   {'OK  ' if got == want else 'FEHL'} {tag:<10} p={p:.2f}  {why}")

print("\n2. Stufe-1-Override in beide Richtungen")
gut = "Versichertennummer 756.9217.0769.85"
spans, _ = merge(gut, [], PACK)   # Modell schweigt
found = [s for s in spans if s.tag == "AHVN13"]
check(len(found) == 1, "gueltige AHV-Nummer muss auch ohne Modell maskiert werden")
print("   OK   Modell schweigt, Pruefsumme gueltig -> maskiert")

# Ohne AHV-Etikett: die Pruefziffer entscheidet, auch gegen ein sicheres
# Modell. «Referenz» ist kein AHV-Etikett.
schlecht = "Referenz 7569217076986"
spans, dropped = merge(schlecht, [Scored("AHVN13", 9, 22, 0.99)], PACK)
found = [s for s in spans if s.tag == "AHVN13"]
check(not found, "ungueltige Pruefziffer ohne Etikett muss verworfen werden, trotz p=0.99")
check(any("Pruefsumme" in d[2] for d in dropped), f"Grund nicht vermerkt: {dropped}")
print("   OK   Modell sicher (p=0.99), Pruefsumme ungueltig, kein Etikett -> verworfen")
print(f"        Grund: {dropped[0][2]!r}")
# Mit AHV-Etikett: maskiert, seit 2.6.0 (specs/06, Ausnahme zu Stufe 1). Ein
# Tippfehler in der Pruefziffer macht die Nummer nicht zu etwas anderem.
mit_etikett = "Versichertennummer 756.9217.0769.86"
spans, _ = merge(mit_etikett, [], PACK)
check(any(s.tag == "AHVN13" for s in spans),
      "ungueltige Pruefziffer MIT AHV-Etikett muss maskiert werden")
print("   OK   Pruefsumme ungueltig, aber AHV-Etikett davor -> maskiert")

print("\n3. Stufenvorrang bei Ueberlappung")
t = "AHV 756.9217.0769.85 hier"
overlapping = [Scored("CASE_ID", 4, 20, 0.99)]
spans, _ = merge(t, overlapping, PACK)
tags = {s.tag for s in spans}
check("AHVN13" in tags and "CASE_ID" not in tags,
      f"Stufe 1 muss Stufe 2 schlagen: {tags}")
print("   OK   Stufe 1 (AHVN13) schlaegt Modelltreffer (CASE_ID)")

print("\n4. Vollstaendiger Durchlauf mit Attrappe")
doc = """Einwohnerdienste Bern
Sehr geehrter Herr Meier
Hans Peter Meier, von Hautemorges VD, Marktgasse 12, 3011 Bern
Versichertennummer: 756.9217.0769.85
Die Gebuehr betraegt CHF 50.00.
Meier reichte verspaetet ein."""
model = Mock([
    Scored("FULLNAME", doc.index("Hans Peter Meier"), doc.index("Hans Peter Meier")+16, 0.91),
    Scored("STREET", doc.index("Marktgasse"), doc.index("Marktgasse")+10, 0.88),
    Scored("BUILDINGNUM", doc.index("Marktgasse")+11, doc.index("Marktgasse")+13, 0.80),
    Scored("CITY", doc.index("Einwohnerdienste Bern")+17, doc.index("Einwohnerdienste Bern")+21, 0.75),
])
r = filter_text(doc, PACK, scorer=model)
print()
print(r.masked)
check("Meier" not in r.masked, "nackte Nachnamen muessen propagiert werden")
check("756.9217.0769.85" not in r.masked, "AHV-Nummer nicht maskiert")
check("Hautemorges VD" not in r.masked,
      "Heimatort muss maskiert werden")
check("Gebuehr betraegt CHF 50.00" in r.masked, "Gebuehr-Decoy faelschlich maskiert")
print(f"   {len(r.dictionary)} Woerterbucheintraege, {len(r.dropped)} verworfen")

print("\n5. Ohne Modell laeuft Stufe 1+2 weiter")
r2 = filter_text(doc, PACK, scorer=None)
check("756.9217.0769.85" not in r2.masked, "AHV-Nummer muss auch ohne Modell weg")
check("Meier" in r2.masked, "ohne Modell bleiben Namen im Klartext — erwartet")
print("   OK   AHV-Nummer maskiert, Namen bleiben (erwartet, Stufe 3 fehlt)")

# --- 6. Ein perfektes Modell darf nichts verlieren -------------------------
print("\n6. Zusammenfuehrung mit einem PERFEKTEN Modell")
print("   Gibt das Modell exakt die Wahrheit aus, darf die Zusammenfuehrung")
print("   nichts verschlucken — ein Verlust hier zeigt sich sonst erst,")
print("   wenn ein echtes Modell dieselbe Kette durchlaeuft.\n")

import collections
from packs.ch.generators import injector as _inj
from packs.ch.generators.injector import generate

# ⚠️⚠️ DIESER PUNKT BRAUCHT DIE GEBAUTE NOMENKLATUR. Ohne
# `packs/ch/nomenclatures/dist/` greift der Notvorrat im Injektor, und der
# ist ein paar Dutzend Werte gross: dieselben Namen stehen dann in jedem
# zweiten Dokument, geraten nebeneinander und ergeben Spannen, die es mit
# echten Daten nicht gibt. Der Punkt meldete dann einen Verlust, der
# keiner ist.
#
# ⚠️ Das ist KEINE Entwarnung, und es wird auch nicht als eine
# geschrieben. Ohne Nomenklatur ist die Zusammenfuehrung hier NICHT
# geprueft — der Satz sagt das.
#
# ⚠️ Die Marke `UEBERSPRUNGEN` traegt er trotzdem nicht: sie meldete dem
# Laeufer die GANZE Datei als ausgelassen, und die uebrigen Punkte laufen.
if not _inj._nomenclatures():
    print("   —    keine Nomenklatur gebaut "
          "(packs/ch/nomenclatures/dist/) — die Zusammenfuehrung ist an "
          "erfundenen Dokumenten HIER NICHT geprueft.")
    print("        `python3 packs/ch/nomenclatures/build.py` baut sie.")
    _ueberspringen_6 = True
else:
    _ueberspringen_6 = False

# ⚠️⚠️ DREI TOEPFE, NICHT ZWEI.
#
# «Deckungsgleich, anderes Tag» ist kein Leck. Ebensowenig dies:
#
#     Gold      ORG  "Office de l'état civil"
#     Ausgabe   ORG  "Office de l'état civil has"
#
# Gleiches Tag, Aktion `mask`, die Goldspanne liegt VOLLSTAENDIG darin —
# es leckt nichts, die Grenze ist nur um ein Wort gewandert. Das ist eine
# Uebermaskierung, und «Uebermaskierung ≠ Leck».
#
# ⚠️ DIE STRENGE BLEIBT. Die Ausweitung zaehlt weiter als Fehlschlag — sie
# bekommt nur einen eigenen Namen und eine eigene Meldung. Faengt `merge`
# eines Tages an, Spannen um ein Wort zu verbreitern, soll die Meldung
# nicht «verliert Spannen» lauten und den Naechsten auf die Suche nach
# einem Leck schicken, das es nicht gibt. Eine Wache, die rot steht und das
# Falsche sagt, kostet dieselbe Runde wie eine, die gruen ist und nichts
# prueft.
ACTIONS = PACK.get_actions()
echt = collections.Counter()
umetikettiert = collections.Counter()
ausgeweitet = collections.Counter()
geteilt = collections.Counter()
gesamt = 0
for e in ([] if _ueberspringen_6 else generate(400, seed=999)):
    gesamt += len(e.spans)
    final, _ = merge(e.text, [Scored(s.tag, s.start, s.end, 1.0) for s in e.spans],
                     PACK)
    fertig = {(s.tag, s.start, s.end) for s in final}
    for s in e.spans:
        if (s.tag, s.start, s.end) in fertig:
            continue
        # Dieselbe Spanne ohne Satzzeichen am Rand gilt als unveraendert
        # (seit 2.7.0, `formen_pruefen`).
        _ra, _rb = s.start, s.end
        while _ra < _rb and e.text[_ra] in ' ,;:«»"„“”‚‘':
            _ra += 1
        while _rb > _ra and e.text[_rb - 1] in ' ,;:«»"„“”‚‘':
            _rb -= 1
        if (s.tag, _ra, _rb) in fertig:
            continue
        ueber = [x for x in final if x.start < s.end and s.start < x.end]
        gleiche_spanne = (ueber and ueber[0].start == s.start
                          and ueber[0].end == s.end
                          and ACTIONS.get(ueber[0].tag) == "mask")
        # ⚠️ Ueber ALLE Spannen der Ausgabe, nicht nur ueber `ueber[0]`.
        # Welche zuerst kommt, entscheidet die Sortierung; ob der Wert
        # maskiert ist, entscheidet die Ueberdeckung.
        # Satzzeichen am Rand der Goldspanne (Anfuehrungszeichen um einen
        # Firmennamen) sind keine Daten; seit 2.7.0 schneidet `formen_pruefen`
        # sie ab. Gezaehlt wird, ob der Inhalt ueberdeckt ist.
        _ga, _gb = s.start, s.end
        while _ga < _gb and e.text[_ga] in ' ,;:«»"„“”‚‘':
            _ga += 1
        while _gb > _ga and e.text[_gb - 1] in ' ,;:«»"„“”‚‘':
            _gb -= 1
        ueberdeckt = any(x.start <= _ga and _gb <= x.end
                         and ACTIONS.get(x.tag) == "mask" for x in final)
        # Seit 2.9.0 (M1): eine ORG-Kette «Firma, Vorname Name» wird geteilt,
        # der Name als Person. Jedes Zeichen bleibt maskiert, nur nicht von
        # einer Spanne. Eigene Zahl, kein Fehler: das ist die Absicht der
        # Regel, und ein Zeichen ohne Maske faellt weiter unter `echt`.
        stueckweise = len(ueber) > 1 and all(
            any(x.start <= i < x.end and ACTIONS.get(x.tag) == "mask"
                for x in final)
            for i in range(_ga, _gb)
            if not e.text[i].isspace() and e.text[i] not in ",;:")
        if gleiche_spanne:
            # Identische Spanne, anderes maskiertes Tag: kein Leck. "KL-2023-4471"
            # sieht aus wie eine Dossiernummer, und beide Tags maskieren.
            umetikettiert[(s.tag, ueber[0].tag)] += 1
        elif not ueberdeckt and stueckweise and s.tag == "ORG":
            geteilt[s.tag] += 1
        elif ueberdeckt:
            # Vollstaendig ueberdeckt, aber nicht deckungsgleich: der Wert
            # ist maskiert, die Grenze ist gewandert.
            ausgeweitet[s.tag] += 1
        else:
            echt[s.tag] += 1

if not _ueberspringen_6:
    check(not echt, f"Zusammenfuehrung verliert Spannen — der Wert steht "
                    f"unmaskiert da: {dict(echt)}")
    # ⚠️ EIGENE Meldung, nicht dieselbe. Sie sagt, was zu suchen ist:
    # nicht ein Leck, sondern eine gewanderte Grenze.
    check(not ausgeweitet,
          f"Zusammenfuehrung weitet Spannen aus — kein Leck, der Wert "
          f"bleibt maskiert, aber die Grenzen wandern und der Platzhalter "
          f"frisst Nachbartext: {dict(ausgeweitet)}")
    _rot = echt or ausgeweitet
    print(f"   {'FEHL' if _rot else 'OK  '} {gesamt} Spannen, "
          f"{sum(echt.values())} echte Verluste, "
          f"{sum(ausgeweitet.values())} ausgeweitet")
    print(f"        {sum(umetikettiert.values())} nur umetikettiert bei "
          f"gleicher Spanne (kein Leck): {dict(umetikettiert) or 'keine'}")
    print(f"        {sum(geteilt.values())} ORG-Ketten in Firma und Person "
          f"geteilt, jedes Zeichen maskiert (kein Leck, seit 2.9.0)")

# --- Fensterzahl: angesagt == wirklich gelaufen -----------------------------
# ⚠️ Die Ansage darf nicht `ceil(token / step)` sein: die Schleife bricht
# ab, sobald ein Fenster bis ans Ende reicht, und laeuft deshalb seltener.
# Der Fortschrittsbalken sagte sonst «Fenster 63 von 62».
#
# Ein Balken, der ueber 100 % hinauslaeuft, sagt dem Anwender genau eines:
# dass hier niemand zaehlt. Und er ist die einzige Rueckmeldung waehrend
# eines Laufs, der Minuten dauern kann.
from core.laeufer import fensterplan, zeilenschnitte


def _wirklich(token: int, nutz: int, step: int) -> list[tuple[int, int]]:
    """Fliesstext: feste Schritte bis zu dem Fenster, das ans Ende reicht."""
    plan = []
    for begin in range(0, max(1, token), step):
        plan.append((begin, min(begin + nutz, token)))
        if begin + nutz >= token:
            break
    return plan


_daneben = []
for _nutz, _step in ((510, 382), (510, 128), (254, 190), (126, 64)):
    for _n in list(range(0, 2500)) + [11701, 23401, 24000, 46801, 93601]:
        if fensterplan(_n, _nutz, _step) != _wirklich(_n, _nutz, _step):
            _daneben.append((_n, _nutz, _step))
check(not _daneben,
      f"{len(_daneben)} Faelle, in denen der Plan nicht der festen "
      f"Ueberlappung entspricht, z. B. {_daneben[:3]}")
print(f"   {'OK  ' if not _daneben else 'FEHL'} Fensterplan: Fliesstext in "
      f"festen Schritten, 4 Zuschnitte")

# T-INFERENCE-Z41 (seit 3.5.0): Tabellen werden zwischen zwei Zeilen geschnitten.
# Ein Token je Wort, wie es der Tokenizer mit seinen Stellen liefert.
import random as _random
import re as _re
print("\nZ41. Eine lange Tabelle wird zwischen zwei Zeilen geschnitten (seit 3.5.0)")
_vor_z41 = len(failures)
_w41 = _random.Random(3)


def _stellen41(text: str) -> list[tuple[int, int]]:
    return [m.span() for m in _re.finditer(r"\n|\s?[^\s]+", text)]


for _breit in (4, 20, 90, 200):
    _t41 = "Ein Absatz davor. " * 40 + "\n" + "\n".join(
        "\t".join(f"w{i}" for i in range(_w41.randrange(2, _breit + 2))) for _ in range(400)) + "\nDanach ein Satz. " * 60
    _o41 = _stellen41(_t41)
    _plan = fensterplan(len(_o41), 510, 382, zeilenschnitte(_t41, _o41))
    _fest = fensterplan(len(_o41), 510, 382)
    check(_plan[0][0] == 0 and _plan[-1][1] == len(_o41)
          and all(a < c <= b < d and b - a <= 510 for (a, b), (c, d) in zip(_plan, _plan[1:], strict=False)),
          f"Z41: der Plan laesst Token aus oder sprengt das Fenster (Breite {_breit})")
    check(len(_plan) <= len(_fest), f"Z41: mehr Fenster als vorher (Breite {_breit})")
    # Jede Zeile bis zur Laenge der Ueberlappung steht in einem Fenster ganz.
    _ort = 0
    for _z in _t41.splitlines(keepends=True):
        _von, _bis = _ort, _ort + len(_z.rstrip("\n"))
        _ort += len(_z)
        _tok = [i for i, (a, b) in enumerate(_o41) if a >= _von and b <= _bis]
        if "\t" in _z and len(_tok) <= 128:
            check(any(a <= _tok[0] and _tok[-1] < b for a, b in _plan),
                  f"Z41: eine Zeile steht in keinem Fenster ganz (Breite {_breit})")
    if _breit == 4:
        check(len(_plan) < 0.85 * len(_fest), f"Z41: spart nichts, {len(_plan)} statt {len(_fest)}")
check(not zeilenschnitte("Kein Tabulator.\nNoch eine Zeile.", _stellen41("Kein Tabulator.\nNoch eine Zeile.")),
      "Z41: Fliesstext wird am Zeilenende geschnitten")
print("   OK   Z41: Tabellen enden zwischen zwei Zeilen, kein Token fehlt, ein Fuenftel weniger Fenster"
      if len(failures) == _vor_z41 else "   FEHL Z41")

# --- Zwei Koepfe (seit 25.11.2026) --------------------------------------------
# Ein Modell mit angehaengten Labels (`train.py --nur-kopf`) traegt `kopf_alt`.
# Die alten Labels entscheiden dann nur untereinander: ihr Ergebnis muss genau
# das eines Modells sein, das nur die alten Zeilen hat. Die neuen kommen in
# einem zweiten Pass dazu und duerfen nur O oder ein neues Label sein.
print("\nZ. Zwei Koepfe: alte Labels wie das Ausgangsmodell, neue nur dazu")
import numpy as _np
from core.laeufer import kopf_paesse
_rng = _np.random.default_rng(7)
_logits = _rng.normal(size=(50, 95)) * 4
_alt_allein = kopf_paesse(_logits[:, :91], None)[0]
_zwei = kopf_paesse(_logits, 91)
check(len(_zwei) == 2, "mit kopf_alt muessen es zwei Paesse sein")
check(bool((_zwei[0][0] == _alt_allein[0]).all())
      and _np.allclose(_zwei[0][1], _alt_allein[1]),
      "Pass alt weicht vom Modell mit nur den alten Zeilen ab")
check(set(_zwei[1][0].tolist()) <= {0, 91, 92, 93, 94},
      "Pass neu liefert ein altes Label")
check(len(kopf_paesse(_logits, None)) == 1, "ohne kopf_alt ein Pass")
print("   OK   Pass alt == Ausgangsmodell, Pass neu nur O und neue Labels"
      if not failures else "   FEHL siehe oben")

print("\nZ2. Zerstueckelte Titel werden eine Spanne, Namen und Orte nicht")
from core.laeufer import Scored as _Sc, _zusammenfuegen
from core.woerter import woerter as _woerter
_LISTEN = _woerter(PACK)
_t = "il consigliere federale Rossi, Bern Zürich\nMutter\nVater"
_r = _zusammenfuegen([_Sc("JOBTITLE", 3, 14, .9), _Sc("JOBTITLE", 15, 23, .7),
                      _Sc("CITY", 31, 35, .9), _Sc("CITY", 36, 42, .9),
                      _Sc("FAMILYROLE", 43, 49, .9),
                      _Sc("FAMILYROLE", 50, 55, .9)], _t, _LISTEN)
_w = [(x.tag, _t[x.start:x.end]) for x in _r]
check(("JOBTITLE", "consigliere federale") in _w,
      f"Titelteile nicht zusammengefuegt: {_w}")
check(("CITY", "Bern") in _w and ("CITY", "Zürich") in _w,
      f"Orte zusammengefuegt: {_w}")
check(("FAMILYROLE", "Mutter") in _w and ("FAMILYROLE", "Vater") in _w,
      f"ueber einen Zeilenumbruch zusammengefuegt: {_w}")
print("   OK   ein Titel, zwei Orte, keine Verbindung ueber die Zeile"
      if not failures else "   FEHL siehe oben")

print("\nZ3. Satzzeichen am Rand von JOBTITLE/FAMILYROLE fallen weg, alte Tags bleiben")
from core.laeufer import _rand_saeubern
_vorher = len(failures)
_t = "Stand (EGBA) -/UID, avv. Rossi, Leiter (a. i.); Mutter: (Bern) -/"
def _st(teil, tag="JOBTITLE"):
    i = _t.index(teil)
    return _Sc(tag, i, i + len(teil), .9)
_r = _rand_saeubern([_st("(EGBA)"), _st("-/UID,"), _st("avv."),
                     _st("Leiter (a. i.);"), _st("Mutter:", "FAMILYROLE"),
                     _st("(Bern)", "CITY"), _st("-/")], _t, _LISTEN)
_w = [(x.tag, _t[x.start:x.end]) for x in _r]
check(("JOBTITLE", "EGBA") in _w, f"Klammern nicht abgeschnitten: {_w}")
check(("JOBTITLE", "UID") in _w, f"«-/» und Komma nicht abgeschnitten: {_w}")
check(("JOBTITLE", "avv.") in _w, f"Abkuerzungspunkt abgeschnitten: {_w}")
check(("JOBTITLE", "Leiter (a. i.)") in _w, f"eigene Klammer abgeschnitten: {_w}")
check(("FAMILYROLE", "Mutter") in _w, f"Doppelpunkt nicht abgeschnitten: {_w}")
check(("CITY", "(Bern)") in _w, f"altes Tag veraendert: {_w}")
check(not any(v == "-/" or v == "" for _, v in _w), f"Spanne ohne Buchstaben blieb: {_w}")
import inspect as _insp
from core.laeufer import spannen_aus_paessen as _sap
check("_rand_saeubern(" in _insp.getsource(_sap),
      "spannen_aus_paessen saeubert die Raender nicht (beide Laeufer gehen dort durch)")
print("   OK   EGBA, UID, avv., Leiter (a. i.), Mutter; CITY unveraendert, «-/» weg"
      if len(failures) == _vorher else "   FEHL siehe oben")

print("\nZ4. Alte Tags gewinnen gegen JOBTITLE/FAMILYROLE, auch gegen laengere Spannen")
# Die Zusage aus CHANGELOG und specs/06: die angehaengten Tags maskieren nur
# zusaetzlich. Ohne den Nachrang verdraengte eine lange FAMILYROLE-Spanne
# eine richtige Strasse (Befund 25.11.2026).
_vorher = len(failures)
_t = "Die Mutter wohnt an der Lindenstrasse in Bern."
_i, _j = _t.index("Lindenstrasse"), _t.index("Lindenstrasse") + len("Lindenstrasse")
_m = _t.index("Mutter")
spans, _ = merge(_t, [Scored("STREET", _i, _j, 0.95),
                      Scored("FAMILYROLE", _m, _j, 0.99),
                      Scored("JOBTITLE", _i - 4, _j + 3, 0.99)], PACK)
_w = [(x.tag, _t[x.start:x.end]) for x in spans]
check(("STREET", "Lindenstrasse") in _w,
      f"die laengere neue Spanne verdraengt die Strasse: {_w}")
check(not any(tg in ("FAMILYROLE", "JOBTITLE") for tg, _ in _w),
      f"eine ueberlappende neue Spanne blieb neben der alten stehen: {_w}")
print("   OK   STREET bleibt, die laengeren FAMILYROLE/JOBTITLE fallen weg"
      if len(failures) == _vorher else "   FEHL siehe oben")

print("\nZ5. Eine auslaendische IBAN aus dem Modell bleibt maskiert")
# Mit `/` getrennt: die festen Muster sehen sie nicht, nur das Modell. Dann
# entscheidet allein die Pruefziffer, und die liess bis 2.5 nur CH/LI gelten.
_t5 = "IBAN: DE89/3704/0044/0532/0130/00"
_w5, _v5 = merge(_t5, [Scored("IBAN", 6, len(_t5), 0.99)], PACK)
check(any(s.tag == "IBAN" for s in _w5), f"DE-IBAN verworfen: {_v5}")
_w5, _v5 = merge("IBAN: DE89/3704/0044/0532/0130/01",
                 [Scored("IBAN", 6, 33, 0.99)], PACK)
check(not any(s.tag == "IBAN" for s in _w5), "eine IBAN mit falscher Pruefziffer gilt")
print("   OK   gueltige DE-IBAN bleibt, falsche Pruefziffer faellt")

print("\nZ6. Der nicht ueberdeckte Rest einer verlorenen Spanne bleibt maskiert")
_t6 = "Plaque VD 12345"
_w6, _ = merge(_t6, [Scored("ORG", 0, 9, 0.9)], PACK)
_m6 = {(_t6[s.start:s.end], s.tag) for s in _w6}
check(("12345", "PLATE") in _m6, f"Rest der Autonummer im Klartext: {_m6}")
check(("Plaque VD", "ORG") in _m6, f"die laengere Spanne gewinnt nicht mehr: {_m6}")
print("   OK   ORG gewinnt, der Rest bleibt PLATE")

print("\nZ7. Eine Familienrolle vor einem Namen behaelt ihren Rest")
# «fille Lé» (FAMILYROLE) ueberlappt GIVENNAME «Léa» und verlor ganz;
# «fille» stand im Klartext (Gegenpruefung 27.11.2026).
_t7 = "ma fille Léa Mercier"
_w7, _ = merge(_t7, [Scored("FAMILYROLE", 3, 11, 0.6), Scored("GIVENNAME", 9, 12, 0.99)],
               PACK)
_m7 = {(_t7[s.start:s.end], s.tag) for s in _w7}
check(("fille", "FAMILYROLE") in _m7, f"«fille» im Klartext: {_m7}")
check(("Léa", "GIVENNAME") in _m7, f"der Name verliert: {_m7}")
print("   OK   GIVENNAME gewinnt, «fille» bleibt FAMILYROLE; gegen STREET weiter ohne Rest (Z4)")

print()
print("\nZ8. Ein Stueck eines Aktenzeichens wird zur ganzen Nummer, ein blosses Satzzeichen faellt weg")
# Rueckmeldung 2.12.2026: das Modell traf von «526.4-1441/3/2/1» nur «-», «/»
# und «1»; die Ziffern dazwischen standen im Klartext.
_t8 = "Notiz zu 526.4-1441/3/2/1 und mehr"
_a8 = _t8.index("526")
_stuecke = [Scored("CASE_ID", _a8 + 5, _a8 + 6, 0.9),            # «-»
            Scored("CASE_ID", _a8 + len("526.4-1441/3/2/"), _a8 + len("526.4-1441/3/2/1"), 0.9)]
_sp8, _ = merge(_t8, _stuecke, PACK)
_ca8 = [(_s.start, _s.end) for _s in _sp8 if _s.tag == "CASE_ID"]
check(_ca8 and all(_t8[a:b] == "526.4-1441/3/2/1" for a, b in _ca8),
      f"Aktenzeichen nicht ganz: {[_t8[a:b] for a, b in _ca8]}")
_sp8b, _ = merge("Seite 3 - 4", [Scored("CASE_ID", 8, 9, 0.9)], PACK)
check(not any(_s.tag == "CASE_ID" for _s in _sp8b), "ein blosser Strich wurde als Aktenzeichen behalten")
_sp8c, _ = merge("Fall 2024-77310.", [Scored("CASE_ID", 5, 9, 0.9)], PACK)
check(["Fall 2024-77310."[_s.start:_s.end] for _s in _sp8c if _s.tag == "CASE_ID"] == ["2024-77310"],
      "der Punkt am Satzende gehoert zum Aktenzeichen")
if not [f for f in failures if "Aktenzeichen" in f or "Strich" in f or "Punkt" in f]:
    print("   OK   ganz statt Stuecke, Strich allein faellt weg, Satzpunkt bleibt draussen")

print("\nZ9. Rand, Rollenkuerzel, Personenkuerzel und Form der Modelltreffer")
# Rueckmeldung 2.12.2026: «.» als [ORG_11], «, TPL Rechtsetzung» mit Komma,
# «PL» als ORG («PL ist immer Jobrole»), «PA» nach einem Namen als EMAIL.
_n9 = len(failures)
def _m9(t, treffer):
    sp, _ = merge(t, [Scored(a, t.index(w), t.index(w) + len(w), 0.95) for a, w in treffer], PACK)
    return [(x.tag, t[x.start:x.end]) for x in sp]
_f9 = [
    (("Lea Frei (LF) kommt", [("GIVENNAME", "Lea"), ("FULLNAME", "Frei"), ("ORG", "(LF)")]), ("FULLNAME", "LF")),
    (("Vorsitz: Petra Arnold, PA", [("GIVENNAME", "Petra"), ("FULLNAME", "Arnold"), ("EMAIL", "PA")]), ("FULLNAME", "PA")),
    (("Die Projektleitung (PL) meldet", [("ORG", "PL)")]), ("JOBTITLE", "PL")),
    (("Liste: , TPL Rechtsetzung; .", [("ORG", ", TPL Rechtsetzung")]), ("ORG", "TPL Rechtsetzung")),
    (("Kanton Bern (BE) hier", [("ORG", "Kanton Bern (BE)")]), ("ORG", "Kanton Bern (BE)")),
    (("Mail an petra@example.ch", [("EMAIL", "petra@example.ch")]), ("EMAIL", "petra@example.ch")),
]
for (_t, _tr), _soll in _f9:
    check(_soll in _m9(_t, _tr), f"{_t!r}: {_soll} fehlt in {_m9(_t, _tr)}")
check(not any(w in (".", ",") for _, w in _m9("Liste: x ; .", [("ORG", ".")])),
      "ein blosser Punkt wurde maskiert")
# Leerwoerter allein (seit 2.7.0): «Der» faellt weg, «Le» neben «Tom» bleibt,
# «ET» in Versalien ist ein Kuerzel.
check(_m9("Der Tag war lang", [("FULLNAME", "Der")]) == [], "«Der» allein wurde maskiert")
check(("FULLNAME", "Le") in _m9("Ciao Tom Le, come va", [("GIVENNAME", "Tom"), ("FULLNAME", "Le")]),
      "der Nachname «Le» neben einem Vornamen fiel weg")
check(("ORG", "ET") in _m9("Technicienne ET suit", [("ORG", "ET")]), "das Kuerzel «ET» fiel weg")
# Gliederungswoerter allein (seit 2.7.0): «Traktanden» als ORG faellt weg,
# auch in Versalien und mit Doppelpunkt; in einem laengeren Treffer bleibt es.
check(_m9("Traktanden\n1. Begruessung", [("ORG", "Traktanden")]) == [], "«Traktanden» allein wurde maskiert")
check(_m9("TRAKTANDEN:\n1. Begruessung", [("ORG", "TRAKTANDEN:")]) == [], "«TRAKTANDEN:» wurde maskiert")
check(_m9("Procès-verbal de la séance", [("ORG", "Procès-verbal")]) == [], "«Procès-verbal» allein wurde maskiert")
check(_m9("Vorsitz: Petra Arnold", [("JOBTITLE", "Vorsitz"), ("GIVENNAME", "Petra"), ("FULLNAME", "Arnold")])
      == [("GIVENNAME", "Petra"), ("FULLNAME", "Arnold")], "die Feldbezeichnung «Vorsitz» wurde maskiert")
check(("ORG", "Protokollstelle Bern AG") in _m9("an die Protokollstelle Bern AG", [("ORG", "Protokollstelle Bern AG")]),
      "ein Firmenname mit Gliederungswort fiel weg")
if len(failures) == _n9:
    print("   OK   Satzzeichen weg, PL als Rolle, PA nach Namen als Person, E-Mail mit @ bleibt")

print("\nZ10. Ein Beruf behaelt gegen ORG seinen ungedeckten Rest (seit 2.7.0)")
# «Sostituto verificatore FFS» (JOBTITLE) verlor gegen ORG «FFS Marco Rossi»
# und stand im Klartext. Die ORG-Spanne bleibt, der Rest wird JOBTITLE; gegen
# STREET bleibt es ohne Rest (Z4). Gemessen: synthetische Lecks 343 -> 59.
_n10 = len(failures)
_t10 = "Il Sostituto verificatore FFS Marco Rossi ha firmato."
_a10, _b10 = _t10.index("Sostituto"), _t10.index("FFS") + 3
_c10 = _t10.index("FFS")
_w10, _ = merge(_t10, [Scored("JOBTITLE", _a10, _b10, 0.94),
                       Scored("ORG", _c10, _t10.index("Rossi") + 5, 0.81)], PACK)
_m10 = {(_t10[x.start:x.end], x.tag) for x in _w10}
check(("FFS Marco Rossi", "ORG") in _m10, f"die ORG-Spanne wurde angetastet: {_m10}")
check(("Sostituto verificatore", "JOBTITLE") in _m10, f"Rest des Berufs im Klartext: {_m10}")
if len(failures) == _n10:
    print("   OK   ORG bleibt, «Sostituto verificatore» bleibt JOBTITLE")

print("\nZ11. Ein Name nach einem Titel ist eine Person, auch wenn das Modell ORG sagt")
# Gegenpruefung 4.12.2026 (G19), mit ch-v71f nachgestellt: «Dr. Marco
# Berset», «Maître Olivier Favre», «l'Avv. Matteo Fontana» kamen als ORG
# oder JOBTITLE. Maskiert war der Name; mit ORG im Klartext stand er ganz
# da. Dazu: «Dr» und «. Simon» als zwei Treffer (fuehrender Punkt), und
# «Beatrix Ammann (BA)» machte BA zum Rollenkuerzel. Die Treffer unten
# sind die des Modells, hier als Attrappe.
_n11 = len(failures)


class _Fest:
    def __init__(self, roh):
        self.roh = roh

    def score(self, text):
        return self.roh


def _orte(text, *stuecke):
    out = []
    for tag, stueck, w in stuecke:
        a = text.index(stueck)
        out.append(Scored(tag, a, a + len(stueck), w))
    return out


_faelle11 = [
    ("Gruss, Dr. Marco Berset, Rechtsanwalt.",
     [("ORG", "Gruss, Dr. Marco Berset, Rechtsanwalt.", 0.6)], ("Marco", "Berset")),
    ("Could you follow up with Dr. Thomas Keller and Prof. Elena Rossi?",
     [("ORG", "Dr. Thomas Keller and Prof. Elena Rossi", 0.6)],
     ("Thomas", "Keller", "Elena", "Rossi")),
    ("Veuillez contacter Maître Olivier Favre à Lausanne.",
     [("ORG", "Maître Olivier Favre à Lausanne", 0.6)], ("Olivier", "Favre")),
    ("Si prega di contattare l'Avv. Matteo Fontana a Lugano.",
     [("JOBTITLE", "l'Avv. Matteo Fontana", 0.6)], ("Matteo", "Fontana")),
    ("Best regards,\nDr. Simon Graf, CFO",
     [("GIVENNAME", "Dr", 0.6), ("ORG", ". Simon", 0.6), ("FULLNAME", "Graf", 0.9)],
     ("Simon", "Graf")),
    ("Sehr geehrter Herr Dr. Peter Muster",
     [("ORG", ". Peter Muster", 0.6)], ("Peter", "Muster")),
    ("Vorsitz: Beatrix Ammann (BA)",
     [("GIVENNAME", "Beatrix", 0.9), ("ORG", "Ammann", 0.6), ("JOBTITLE", "BA", 0.6)],
     ("Ammann", "BA")),
]
for _t11, _roh11, _namen11 in _faelle11:
    _r11 = filter_text(_t11, PACK, _Fest(_orte(_t11, *_roh11)),
                       excluded={"ORG", "JOBTITLE"})
    for _n in _namen11:
        check(_n not in _r11.masked,
              f"«{_n}» steht mit ORG/JOBTITLE im Klartext da: {_r11.masked!r}")
    check(not any(_t11[x.start] == "." for x in _r11.spans),
          f"Treffer beginnt mit einem Punkt: {_r11.masked!r}")
# Eine Firma nach einem Titel bleibt eine Firma, ein Kuerzel in
# Grossbuchstaben ist kein Titel, «PL» nach einem Namen bleibt eine Rolle.
for _t11, _roh11, _tag11 in [
    ("Between Dr. Weber Consulting, company", [("ORG", "Dr. Weber Consulting", 0.9)], "ORG"),
    ("Shahadije Hänni, SM DR EGZ", [("ORG", "DR EGZ", 0.9)], "ORG"),
    ("Verantwortlich: Hans Muster, PL", [("FULLNAME", "Hans Muster", 0.9),
                                        ("ORG", "PL", 0.9)], "JOBTITLE"),
]:
    _w11, _ = merge(_t11, _orte(_t11, *_roh11), PACK)
    _letzte = _roh11[-1][1]
    check(any(_t11[x.start:x.end] == _letzte and x.tag == _tag11 for x in _w11),
          f"«{_letzte}» ist nicht mehr {_tag11}: "
          f"{[(x.tag, _t11[x.start:x.end]) for x in _w11]}")
if len(failures) == _n11:
    print("   OK   Namen nach Dr./Prof./Maître/Avv./Herr maskiert, kein Punkt am "
          "Anfang, BA nach Beatrix Ammann ist die Person; Firma und PL bleiben")

print("\nZ12. Jede Anrede, voll und abgekuerzt, in vier Sprachen, mit ORG und JOBTITLE im Klartext")
# Gegenpruefung 5.12.2026 (G6): 2.7.0 kannte «Monsieur» und «Herr», nicht
# «M.», «Fr.», «Hrn.», «RA». Mit ORG im Klartext standen die Namen da.
# Eine Achse statt Einzelfaelle: jede Form mal Sprache mal Klartext-Art.
_n12 = len(failures)
_saetze12 = {
    "de": ("Rückruf an {a} Kurt Bühler bis Montag.", ("Kurt", "Bühler")),
    "fr": ("Nous avons reçu {a} Pascal Lenoir hier.", ("Pascal", "Lenoir")),
    "it": ("Abbiamo sentito {a} Luca Fontana ieri.", ("Luca", "Fontana")),
    "en": ("We met {a} John Carter yesterday.", ("John", "Carter")),
}
_formen12 = {
    "de": "Herr Herrn Hr. Hrn. Hr Hrn Frau Fr. RA RAin Dr. Dr Prof. Dres.",
    "fr": "Monsieur M. MM. Madame Mme Mlle Me Maître Dr",
    "it": "Signor Signora Sig. Sig.ra Sigg. Avv. Dott. Ing. Egr.",
    "en": "Mr Mr. Mrs Mrs. Ms Ms. Mx Dr. Prof.",
}
_aus12 = []
for _sp, (_vorlage, _teile) in _saetze12.items():
    for _a in _formen12[_sp].split():
        _t = _vorlage.format(a=_a)
        _stueck = f"{_a} {_teile[0]} {_teile[1]}"
        for _art in ("ORG", "JOBTITLE"):
            _r = filter_text(_t, PACK, _Fest(_orte(_t, (_art, _stueck, 0.6))),
                             excluded={_art})
            for _n in _teile:
                if _n in _r.masked:
                    _aus12.append(f"{_sp} {_a!r} {_art}: {_r.masked!r}")
                    break
# Mehrzahl: der zweite Name nach «und» gehoert noch zur Anrede.
for _t, _vor, _nach in [("MM. Dubois et Favre sont présents.", "MM.", ("Dubois", "Favre")),
                        ("Die Herren Meier und Graf kommen.", "Herren", ("Meier", "Graf")),
                        ("Egr. Sigg. Rossi e Bianchi, buongiorno.", "Sigg.", ("Rossi", "Bianchi")),
                        ("Messrs. Smith and Jones agreed.", "Messrs.", ("Smith", "Jones"))]:
    _stueck = f"{_vor} {_nach[0]} " + _t.split(_nach[0] + " ")[1].split(_nach[1])[0] + _nach[1]
    for _art in ("ORG", "JOBTITLE"):
        _r = filter_text(_t, PACK, _Fest(_orte(_t, (_art, _stueck, 0.6))), excluded={_art})
        if any(_n in _r.masked for _n in _nach):
            _aus12.append(f"Mehrzahl {_vor!r} {_art}: {_r.masked!r}")
# So trennte ch-v71f es wirklich: «Dubois» als Name, «et Favre» als ORG
# und «Favre» noch einmal als JOBTITLE.
_t = "MM. Dubois et Favre sont présents."
_r = filter_text(_t, PACK, _Fest(_orte(_t, ("FULLNAME", "Dubois", 0.78),
                                       ("ORG", "et Favre", 0.55),
                                       ("JOBTITLE", "Favre", 0.97))),
                 excluded={"ORG", "JOBTITLE"})
if "Favre" in _r.masked:
    _aus12.append(f"Mehrzahl getrennt: {_r.masked!r}")
check(not _aus12, f"Namen nach Anrede im Klartext ({len(_aus12)}): {_aus12[:5]}")
# Ein klein geschriebener Rest ist Laerm, kein Datum: die AppImage 2.7.1-test.1
# maskierte «M. Lenoir wohnt» zu «[ORG_1] [FULLNAME_2] [ORG_2]», mit «wohnt»
# als Organisation. Der Name bleibt maskiert, das Verb steht wieder da.
_t = "M. Lenoir wohnt in Bern."
_r = filter_text(_t, PACK, _Fest(_orte(_t, ("ORG", "M. Lenoir wohnt", 0.6))))
check("Lenoir" not in _r.masked and "wohnt" in _r.masked,
      f"Rest aus Kleinwoertern: {_r.masked!r}")
# G7: eine Anrede allein ist kein Personendatum, auch neben einem Namen;
# eine Funktion wie «Professorin» bleibt maskiert.
_t = "Herr Koch und Frau Wolf trafen Monsieur Blanc."
_w12, _ = merge(_t, _orte(_t, ("FULLNAME", "Koch", 0.9), ("ORG", "Frau", 0.6),
                          ("FULLNAME", "Wolf", 0.9), ("ORG", "Monsieur", 0.6),
                          ("FULLNAME", "Blanc", 0.9)), PACK)
check(not any(_t[x.start:x.end] in ("Frau", "Monsieur") for x in _w12),
      f"Anrede als eigener Treffer: {[(x.tag, _t[x.start:x.end]) for x in _w12]}")
_t = "Sie ist Professorin an der Universität."
_w12, _ = merge(_t, _orte(_t, ("JOBTITLE", "Professorin", 0.9)), PACK)
check(any(_t[x.start:x.end] == "Professorin" for x in _w12),
      "«Professorin» als Funktion fiel weg")
_t = "Herr Hans Herr wohnt hier."
_w12, _ = merge(_t, _orte(_t, ("FULLNAME", "Hans Herr", 0.9)), PACK)
check(any(_t[x.start:x.end] == "Hans Herr" for x in _w12),
      "der Nachname «Herr» fiel weg")
if len(failures) == _n12:
    print("   OK   41 Anredeformen und 4 in der Mehrzahl x 2 Klartext-Arten: kein Name lesbar; Anrede allein "
          "faellt weg, Professorin und Nachname Herr bleiben")

print("\nZ13. Eine ORG-Kette «Name, Funktion, Firma» gibt den Namen frei (seit 2.9.0, M1)")
# Das Modell zieht in Briefkoepfen und Empfaengerzeilen gern alles bis zur
# Firma in eine ORG-Spanne. Maskiert war der Name; mit ORG im Klartext stand
# er da. Gemessen an 2000 synthetischen Dokumenten: Namen unter ORG von 368
# auf 179, Lecks und F1 unveraendert, Gold in allen vier Arten gleich.
# Teilt nur an Kommas, nur ohne Firmen- oder Amtswort im Stueck.
_n13 = len(failures)
_faelle13 = [
    ("Ingénieur Fahi Forini, MLC Immobilien AG, Lausanne",
     [("ORG", "Ingénieur Fahi Forini, MLC Immobilien AG", 0.6)], ("Fahi", "Forini")),
    ("z. H. Alex Afdal, Propagandaleiter, Muster Werke GmbH",
     [("ORG", "Alex Afdal, Propagandaleiter, Muster Werke GmbH", 0.6)],
     ("Alex", "Afdal")),
]
for _t13, _roh13, _namen13 in _faelle13:
    _r13 = filter_text(_t13, PACK, _Fest(_orte(_t13, *_roh13)),
                       excluded={"ORG", "JOBTITLE"})
    for _n in _namen13:
        check(_n not in _r13.masked,
              f"«{_n}» steht mit ORG im Klartext da: {_r13.masked!r}")
# Belegt: derselbe Name steht anderswo im Dokument als Person.
_t13 = "Bernard Clareboets, Tabakprüferin. Clareboets unterschreibt."
_w13, _ = merge(_t13, [Scored("ORG", 0, len("Bernard Clareboets, Tabakprüferin"), 0.6),
                       Scored("FULLNAME", _t13.rindex("Clareboets"),
                              _t13.rindex("Clareboets") + 10, 0.9)], PACK)
check(any(_t13[x.start:x.end] == "Clareboets" and x.tag == "FULLNAME"
          and x.start == 8 for x in _w13),
      f"belegter Name blieb ORG: {[(x.tag, _t13[x.start:x.end]) for x in _w13]}")
# Ganz belegt (O8-G11): ein Doppelname als ORG, derselbe weiter unten als
# Person. Mit ORG im Klartext stand er vorne da. Mit Vorname oder Anrede
# davor fing das schon Z11/Z12; ohne beides nicht.
_t13 = "Rapporto su Ferrari-Bodmer,\nla signora Ferrari-Bodmer conferma."
_a13 = _t13.index("Ferrari-Bodmer")
_b13 = _t13.rindex("Ferrari-Bodmer")
_r13 = filter_text(_t13, PACK, _Fest([
    Scored("ORG", _a13, _a13 + 14, 0.52),
    Scored("FULLNAME", _b13, _b13 + 14, 0.9)]), excluded={"ORG"})
check("Ferrari-Bodmer" not in _r13.masked,
      f"belegter Doppelname steht mit ORG im Klartext da: {_r13.masked!r}")
# Mitten in der Spanne (Gegenpruefung Gemini 20.12.2026, G28): «Hans Meier
# ist Patient» kam ganz als ORG, derselbe Name im naechsten Satz als Person.
_t13 = "Hans Meier ist Patient. Rueckfragen bitte an Hans Meier."
_b13 = _t13.rindex("Hans")
_r13 = filter_text(_t13, PACK, _Fest([
    Scored("ORG", 0, len("Hans Meier ist Patient"), 0.6),
    Scored("GIVENNAME", _b13, _b13 + 4, 0.9),
    Scored("FULLNAME", _b13 + 5, _b13 + 10, 0.9)]), excluded={"ORG"})
check("Meier" not in _r13.masked and "ist Patient" in _r13.masked,
      f"belegter Name mitten in ORG steht im Klartext da: {_r13.masked!r}")
# Ein Wort allein reicht nicht: «Meier Treuhand» bleibt ganz ORG.
_t13 = "Meier Treuhand. Herr Meier kommt."
_w13, _ = merge(_t13, [Scored("ORG", 0, 14, 0.6),
                       Scored("FULLNAME", _t13.rindex("Meier"), _t13.rindex("Meier") + 5, 0.9)],
                PACK)
check(any(x.tag == "ORG" and _t13[x.start:x.end] == "Meier Treuhand" for x in _w13),
      f"ein einzelnes belegtes Wort teilt die Firma: {[(x.tag, _t13[x.start:x.end]) for x in _w13]}")
# Mehrzahl-Anrede «Mmes»/«Mlles» (G28): der Name danach ist eine Person.
_t13 = "Mmes Sophie Rochat et Claire Favre ont signé."
_r13 = filter_text(_t13, PACK, _Fest([Scored("ORG", 0, len("Mmes Sophie Rochat"), 0.6)]),
                   excluded={"ORG"})
check("Rochat" not in _r13.masked, f"Name nach «Mmes» im Klartext: {_r13.masked!r}")
# Aemter und Abteilungen bleiben ganz ORG, auch an Kommas.
for _t13 in ("Kantonspolizei Bern, Abteilung Verkehr",
             "Tribunal cantonal, Cour civile",
             "Ufficio della migrazione, Sezione permessi"):
    _w13, _ = merge(_t13, [Scored("ORG", 0, len(_t13), 0.9)], PACK)
    check(all(x.tag == "ORG" for x in _w13),
          f"Amt geteilt: {[(x.tag, _t13[x.start:x.end]) for x in _w13]}")
if len(failures) == _n13:
    print("   OK   Namen aus ORG-Ketten herausgeloest, belegter Name wird Person, "
          "Aemter bleiben ORG")

print("\nZ14. Anrede im Briefkopf, abgekuerzte Anrede als Vorname, Person vor «of … AG» (seit 2.9.0, O8-G12)")
# Die Form, die das Modell wirklich liefert: EINE ORG-Spanne «Anrede Name» im
# Adressblock, dazu die Anrede weiter unten im Brief. Mit Propagation, also
# durch `filter_text`. Bis 2.8 stand die Anrede danach im ganzen Brief als
# `[ORG_1]` (Gegenpruefung 7.12.2026, G12).
_n14 = len(failures)
for _a14, _n14name, _gruss in (("Madame", "Sandrine Pittet-Rochat", "Veuillez agréer, Madame,"),
                               ("Frau", "Annelies Zbinden-Wyss", "Sehr geehrte Frau Zbinden-Wyss,"),
                               ("Signora", "Lucia Bernasconi", "Gentile Signora,"),
                               ("Mrs", "Helen Carter", "Dear Mrs Carter,")):
    _kopf14 = f"{_a14} {_n14name}"
    _t14 = f"{_kopf14}\nChemin des Vignes 8\n\n{_gruss}\nmerci."
    _r14 = filter_text(_t14, PACK, _Fest([Scored("ORG", 0, len(_kopf14), 0.94)]))
    check(_r14.masked.count(_a14) == _t14.count(_a14),
          f"Anrede «{_a14}» maskiert: {_r14.masked!r}")
    check(_n14name.split()[-1] not in _r14.masked,
          f"Name lesbar: {_r14.masked!r}")
# Eine abgekuerzte Anrede als Vorname bleibt lesbar, eine Initiale nicht.
_t14 = "Hrn. Peter Zbinden\nBern"
_r14 = filter_text(_t14, PACK, _Fest(_orte(_t14, ("GIVENNAME", "Hrn.", 0.9),
                                           ("GIVENNAME", "Peter", 0.9),
                                           ("FULLNAME", "Zbinden", 0.9))))
check(_r14.masked.startswith("Hrn. ") and "Zbinden" not in _r14.masked,
      f"«Hrn.» als Vorname: {_r14.masked!r}")
_t14 = "M. Lenoir est venu."
_r14 = filter_text(_t14, PACK, _Fest(_orte(_t14, ("GIVENNAME", "M.", 0.9),
                                           ("FULLNAME", "Lenoir", 0.9))))
check(not _r14.masked.startswith("M. "), f"Initiale «M.» lesbar: {_r14.masked!r}")
# Person vor einem Verbindungswort und einer Firma: mit ORG im Klartext ist
# der Name maskiert, die Firma bleibt ORG. Eine Firma mit Personennamen
# («Étude de Maître Favre SA») bleibt ganz.
for _t14, _w14, _name14 in (
        ("Please contact Mr John Smith of Example Holding AG at 12 Lake Road.",
         "Mr John Smith of Example Holding AG", ("John", "Smith")),
        ("Rückruf an Herrn Kurt Meier von der Muster Treuhand AG bis Montag.",
         "Herrn Kurt Meier von der Muster Treuhand AG", ("Kurt", "Meier"))):
    _a = _t14.index(_w14)
    _r14 = filter_text(_t14, PACK, _Fest([Scored("ORG", _a, _a + len(_w14), 0.9)]),
                       excluded={"ORG"})
    for _n in _name14:
        check(_n not in _r14.masked, f"«{_n}» mit ORG im Klartext lesbar: {_r14.masked!r}")
    _w = merge(_t14, [Scored("ORG", _a, _a + len(_w14), 0.9)], PACK)[0]
    check(any(x.tag == "ORG" and "AG" in _t14[x.start:x.end] for x in _w),
          f"Firma nicht mehr ORG: {[(x.tag, _t14[x.start:x.end]) for x in _w]}")
_t14 = "Étude de Maître Favre SA, Lausanne"
_w = merge(_t14, [Scored("ORG", 0, len("Étude de Maître Favre SA"), 0.9)], PACK)[0]
check([(x.tag, _t14[x.start:x.end]) for x in _w] == [("ORG", "Étude de Maître Favre SA")],
      f"Firma mit Personennamen geteilt: {[(x.tag, _t14[x.start:x.end]) for x in _w]}")
if len(failures) == _n14:
    print("   OK   Anrede im Briefkopf in vier Sprachen lesbar, Hrn. lesbar, M. maskiert, "
          "Person vor of/von getrennt, Étude bleibt Firma")

print("\nZ15. Eine Kette fuer Dienst und Werkzeuge: core/kette.py (seit 2.10.0, O8-G2)")
_n15 = len(failures)
from core import kette
# Die Reihenfolge: Pack, dann eigene Regeln (`mask`), dann `ohne` (`tag_only`).
class _R15:
    tag = "X_KUNDE"
_a15 = kette.aktionen(PACK, [_R15()], {"ORG", "X_KUNDE"})
check(_a15["ORG"] == "tag_only" and _a15["X_KUNDE"] == "tag_only"
      and _a15["FULLNAME"] == "mask",
      f"Aktionen falsch zusammengesetzt: ORG={_a15.get('ORG')} X_KUNDE={_a15.get('X_KUNDE')}")
check(kette.aktionen(PACK, [_R15()])["X_KUNDE"] == "mask", "eigene Regel maskiert nicht")
# Gestrafft wird in der Kette, und die Positionen gehoeren zum gestrafften Text.
_t15 = "Herr Zbinden\r\n\r\n\r\n\r\nwohnt in Bern."
_g15, _r15 = kette.maskiere(_t15, PACK, _Fest([]))
check(_g15 == "Herr Zbinden\n\nwohnt in Bern.", f"Kette strafft nicht: {_g15!r}")
check(all(0 <= s.start < s.end <= len(_g15) for s in _r15.spans),
      "Positionen ausserhalb des gestrafften Texts")
# Niemand ausser der Kette ruft `filter_text` oder strafft vor dem Maskieren
# selbst: Dienst, `filter_document.py` und `mess_nfa.py` gehen ueber `kette`.
_wurzel15 = Path(__file__).resolve().parent.parent
for _datei15 in ("app/serve.py", "tools/filter_document.py", "tools/mess_nfa.py"):
    _q15 = (_wurzel15 / _datei15).read_text(encoding="utf-8")
    check("filter_text(" not in _q15 and "absaetze_straffen(" not in _q15
          and "kette.maskiere(" in _q15,
          f"{_datei15} setzt die Kette wieder selbst zusammen")
# Wer `ohne` in eine Aktionstabelle einmischt, tut es ueber `kette.aktionen`.
for _datei15 in ("app/serve.py", "tools/filter_document.py",
                 "tools/eval_documents.py", "core/evaluate.py"):
    _q15 = (_wurzel15 / _datei15).read_text(encoding="utf-8")
    check('] = "tag_only"' not in _q15,
          f"{_datei15} baut die Aktionen wieder selbst")
# Seit dem Entscheid 9.12.2026 misst die Messung den Weg des Produkts:
# `vorhersage` traegt einen erkannten Namen auf das zweite Vorkommen weiter,
# `nur_merge` (der alte Weg) nicht. Ohne Straffung: Positionen im Original.
_t16 = "Herr Zbinden kam.\n\n\n\nZbinden ging."
_p16 = kette.vorhersage(_t16, PACK, _Fest([Scored("FULLNAME", 5, 12, 0.99)]))
_m16 = kette.vorhersage(_t16, PACK, _Fest([Scored("FULLNAME", 5, 12, 0.99)]),
                        nur_merge=True)
check(sum(_t16[s.start:s.end] == "Zbinden" for s in _p16) == 2,
      f"vorhersage traegt den Namen nicht weiter: {[(s.tag, s.start) for s in _p16]}")
check(sum(_t16[s.start:s.end] == "Zbinden" for s in _m16) == 1,
      "nur_merge rechnet nicht mehr den alten Weg ohne Propagation")
for _datei15 in ("tools/eval_documents.py", "tools/mess_synthetisch.py"):
    _q15 = (_wurzel15 / _datei15).read_text(encoding="utf-8")
    check("kette.vorhersage(" in _q15 and "--nur-merge" in _q15,
          f"{_datei15} misst nicht ueber kette.vorhersage")
if len(failures) == _n15:
    print("   OK   Aktionen in einer Reihenfolge, Straffung in der Kette, "
          "keine zweite Zusammensetzung in Dienst und Werkzeugen, Messung "
          "mit Propagation")

print("\nZ16. Sendungsnummern und auslaendische Mehrwertsteuernummern mit Etikett (seit 2.10.0)")
_n16 = len(failures)
for _t16, _w16 in (
        ("Sendungsnummer: \t92303.006481342967\nEmpfängerportal", "92303.006481342967"),
        ("numéro de suivi: 99.60.123456.12345678", "99.60.123456.12345678"),
        ("München HRA 49621, Ust-Id Nr.: DE 129 735 021\nPers. haftende", "DE 129 735 021"),
        ("N° TVA intracommunautaire : FR 40 303 265 045", "FR 40 303 265 045"),
        ("Partita IVA: IT01234567890 Sede legale", "IT01234567890"),
        ("VAT No. ATU12345678", "ATU12345678")):
    _s16, _ = merge(_t16, [], PACK)
    check(any(s.tag == "CASE_ID" and _t16[s.start:s.end] == _w16 for s in _s16),
          f"nicht ganz als CASE_ID: {_w16!r} in {[(s.tag, _t16[s.start:s.end]) for s in _s16]}")
# Ohne Etikett nichts, und das naechste Wort kommt nicht mit.
_s16, _ = merge("Die DE 129 735 021 ohne Etikett", [], PACK)
check(not any(s.tag == "CASE_ID" for s in _s16), "MWST-Nummer ohne Etikett maskiert")
_t16 = "USt-IdNr. DE 129 735 021 AG Zürich"
_s16, _ = merge(_t16, [], PACK)
check(not any("AG" in _t16[s.start:s.end] for s in _s16), "naechstes Wort mitgenommen")
if len(failures) == _n16:
    print("   OK   Sendungsnummer und MWST-Nummer ganz, ohne Etikett nichts")

print("\nZ17. Ein Wochentag vor einem Datum ist selbst ein Datum, eigene Stelle (seit 2.10.0)")
_n17 = len(failures)
for _t17, _w17 in (("Datum: \tFri, 24 Jul 2026 11:00:47 +0200", "Fri, 24 Jul 2026"),
                   ("Envoyé : vendredi 24 juillet 2026 11:00", "vendredi 24 juillet 2026"),
                   ("Am Freitag, 24.07.2026 kam er", "Freitag, 24.07.2026"),
                   ("Inviato: ven 24 lug. 2026", "ven 24 lug. 2026")):
    # Auch wenn das Modell nur das Datum trifft, wird der Wochentag mitgenommen.
    _a17 = _t17.index(_w17.split(" ", 1)[1].lstrip())
    _s17, _ = merge(_t17, [Scored("DATE", _a17, _t17.index(_w17) + len(_w17), 0.99)], PACK)
    _tag17, _dat17 = _w17.split(" ", 1)
    _tag17 = _tag17.rstrip(",")
    check(any(s.tag == "DATE" and _t17[s.start:s.end] == _tag17 for s in _s17)
          and any(s.tag == "DATE" and _t17[s.start:s.end] == _dat17.lstrip() for s in _s17),
          f"Wochentag nicht als eigenes Datum: {[(s.tag, _t17[s.start:s.end]) for s in _s17]}")
for _t17 in ("Wir treffen uns am Freitag.", "Mo, Di und Mi geöffnet"):
    _s17, _ = merge(_t17, [], PACK)
    check(not _s17, f"Wochentag ohne Datum maskiert: {_t17!r}")
if len(failures) == _n17:
    print("   OK   Wochentag vor Datum maskiert, ohne Datum nichts")

print("\nZ18. Ein Bindestrich zwischen Buchstaben haelt das Wort zusammen (seit 2.10.0)")
_n18 = len(failures)
for _t18, _a18, _b18, _tag18, _w18 in (
        ("Mon arrière-grand-père vit", 4, 11, "FAMILYROLE", "arrière-grand-père"),
        ("my sister-in-law came", 3, 9, "FAMILYROLE", "sister-in-law"),
        ("à Farvagny-le-Petit FR", 2, 10, "CITY", "Farvagny-le-Petit"),
        ("son ex-conjointe", 7, 16, "FAMILYROLE", "ex-conjointe")):
    _s18, _ = merge(_t18, [Scored(_tag18, _a18, _b18, 0.99)], PACK)
    check(any(_t18[s.start:s.end] == _w18 for s in _s18),
          f"Bindestrich-Wort nur teilweise: {[(s.tag, _t18[s.start:s.end]) for s in _s18]}")
# Ein freistehender Gedankenstrich verbindet nichts.
_t18 = "Herr Müller - der Chef"
_s18, _ = merge(_t18, [Scored("FULLNAME", 5, 11, 0.99)], PACK)
check([_t18[s.start:s.end] for s in _s18] == ["Müller"],
      f"ueber freistehenden Strich ausgedehnt: {[_t18[s.start:s.end] for s in _s18]}")
# Ergaenzungsstrich («Müller- und Meier-Stiftung») verbindet auch nicht.
_t18 = "die Müller- und Meier-Stiftung"
_s18, _ = merge(_t18, [Scored("FULLNAME", 4, 10, 0.99)], PACK)
check([_t18[s.start:s.end] for s in _s18] == ["Müller"],
      f"ueber Ergaenzungsstrich ausgedehnt: {[_t18[s.start:s.end] for s in _s18]}")
if len(failures) == _n18:
    print("   OK   Bindestrich-Woerter ganz, freistehender Strich nicht")

print("\nZ19. Ein Monat nach einem Zeitwort ist kein Name (seit 2.10.0, S8-B1)")
_n19 = len(failures)
for _t19, _w19 in (("Sie wohnt seit Juli in Thun", "Juli"),
                   ("Il habite depuis août à Sion", "août"),
                   ("Elle commence fin septembre", "septembre"),
                   ("Vive qui da settembre", "settembre"),
                   ("She has lived here since June", "June"),
                   ("Sie kamen im Mai", "Mai")):
    _a19 = _t19.index(_w19)
    for _tag19 in ("GIVENNAME", "FULLNAME"):
        _s19, _ = merge(_t19, [Scored(_tag19, _a19, _a19 + len(_w19), 0.99)], PACK)
        check(not _s19, f"Monat als {_tag19} maskiert: {_t19!r} -> "
                        f"{[(s.tag, _t19[s.start:s.end]) for s in _s19]}")
# Gegenrichtung: ohne Zeitwort davor bleibt der Name. «August», «June»,
# «April» sind auch Vornamen.
for _t19, _w19 in (("August Meier kam", "August"), ("Frau June Weber", "June"),
                   ("mit April Graf", "April")):
    _a19 = _t19.index(_w19)
    _s19, _ = merge(_t19, [Scored("GIVENNAME", _a19, _a19 + len(_w19), 0.99)], PACK)
    check([_t19[s.start:s.end] for s in _s19] == [_w19],
          f"Vorname ohne Zeitwort verloren: {_t19!r}")
# Hinweiswoerter vor einem Personendatum sind selbst keines (Wikipedia-Satz:
# «heimatberechtigt» als FAMILYROLE, «geb.» als FULLNAME).
for _t19, _w19, _tag19 in (("Er ist heimatberechtigt in Luzern", "heimatberechtigt", "FAMILYROLE"),
                           ("Anna Muster, geb. 1950", "geb", "FULLNAME")):
    _a19 = _t19.index(_w19)
    _s19, _ = merge(_t19, [Scored(_tag19, _a19, _a19 + len(_w19), 0.99)], PACK)
    check(not _s19, f"Hinweiswort maskiert: {_t19!r}")
if len(failures) == _n19:
    print("   OK   Monat nach seit/depuis/da/since/im kein Name, Vorname «August» bleibt")

print("\nZ20. Orte und Vornamen, die das Modell halb trifft (seit 2.10.0, S8-B1)")
_n20 = len(failures)
def _z20(text, spannen):
    aus, _ = merge(text, [Scored(t, text.index(w), text.index(w) + len(w), 0.99)
                          for t, w in spannen], PACK)
    return [(s.tag, text[s.start:s.end]) for s in aus]
# 1. «Zug und» als Ort: das Verbindungswort gehoert nicht dazu, der naechste
#    grosse Name ist auch ein Ort.
_e20 = _z20("Er besuchte das Gymnasium in Zug und Stans, dann", [("CITY", "Zug und")])
check(_e20 == [("CITY", "Zug"), ("CITY", "Stans")], f"Ort nach «und»: {_e20}")
_e20 = _z20("à Sion et Martigny.", [("CITY", "Sion et")])
check(_e20 == [("CITY", "Sion"), ("CITY", "Martigny")], f"Ort nach «et»: {_e20}")
# Gegenrichtung: nach «und» ein kleines Wort, kein Ort.
_e20 = _z20("in Zug und danach", [("CITY", "Zug und")])
check(_e20 == [("CITY", "Zug")], f"kleines Wort nach «und» als Ort: {_e20}")
# 2. Zwei Ortsteile mit «an der», «am», «sur» dazwischen sind ein Ort.
_e20 = _z20("wine from Büren an der Aare. While", [("CITY", "Büren"), ("CITY", "Aare")])
check(_e20 == [("CITY", "Büren an der Aare")], f"Ort mit «an der»: {_e20}")
_e20 = _z20("née à Romanel-sur-Lausanne et Chavannes près Renens", [("CITY", "Chavannes"), ("CITY", "Renens")])
check(_e20[-1] == ("CITY", "Chavannes près Renens"), f"Ort mit «près»: {_e20}")
# Gegenrichtung: «und» verbindet zwei Orte, macht aber keinen daraus.
_e20 = _z20("Zürich und Bern", [("CITY", "Zürich"), ("CITY", "Bern")])
check(_e20 == [("CITY", "Zürich"), ("CITY", "Bern")], f"zwei Orte verschmolzen: {_e20}")
# 3. Ein grosses Wort zwischen Vor- und Nachname ist ein zweiter Vorname.
_e20 = _z20("daughter of Emil Georg Bührle, who", [("GIVENNAME", "Emil"), ("FULLNAME", "Bührle")])
check(("GIVENNAME", "Georg") in _e20 or ("GIVENNAME", "Emil Georg") in _e20,
      f"zweiter Vorname offen: {_e20}")
# Gegenrichtung: ein kleines Wort dazwischen bleibt lesbar.
_e20 = _z20("Anna und Meier", [("GIVENNAME", "Anna"), ("FULLNAME", "Meier")])
check(_e20 == [("GIVENNAME", "Anna"), ("FULLNAME", "Meier")], f"«und» als Vorname: {_e20}")
if len(failures) == _n20:
    print("   OK   Ort nach «und», Ort mit «an der», zweiter Vorname")

print("\nZ21. Bindewort und Zimmerzahl sind keine Personendaten (seit 2.10.0, S8-B1)")
_n21 = len(failures)
# Wikipedia-Satz: «and» zwischen zwei Fahrernamen als ORG, «du» als JOBTITLE.
for _t21, _w21, _tag21 in (("Helmut Kelleners and Siegfried Müller", "and", "ORG"),
                           ("le Brandao du Jura", "du", "JOBTITLE"),
                           ("Anna Meier et Paul Roth", "et", "ORG")):
    _a21 = _t21.index(" " + _w21 + " ") + 1
    # Namen direkt daneben: dort greift die Leerwortregel nicht («Tom Le»)
    _r21 = [Scored("FULLNAME", 0, _a21 - 1, 0.99),
            Scored("FULLNAME", _a21 + len(_w21) + 1, len(_t21), 0.99)]
    _s21, _ = merge(_t21, _r21 + [Scored(_tag21, _a21, _a21 + len(_w21), 0.99)], PACK)
    check(_w21 not in [_t21[s.start:s.end] for s in _s21],
          f"Bindewort als {_tag21} maskiert: {_t21!r} -> "
          f"{[(s.tag, _t21[s.start:s.end]) for s in _s21]}")
# Alltagssatz: Wohnungsgroesse als AGE oder PARCEL.
for _t21, _w21, _tag21 in (("eine 3½-Zimmerwohnung in Thun", "3½", "AGE"),
                           ("I give notice on my 2.5-room flat", "2", "PARCEL"),
                           ("un appartement de 4,5 pièces", "4,5", "AGE"),
                           ("un appartamento di 3 locali", "3", "AGE")):
    _a21 = _t21.index(_w21)
    _s21, _ = merge(_t21, [Scored(_tag21, _a21, _a21 + len(_w21), 0.99)], PACK)
    check(not _s21, f"Zimmerzahl als {_tag21} maskiert: {_t21!r}")
# Gegenrichtung: ein Alter bleibt, eine Parzelle bleibt, und ein Bindewort
# als Name bleibt (Nachname «Du», wie «Le» in «Tom Le»).
for _t21, _w21, _tag21 in (("Sie ist 34 Jahre alt", "34", "AGE"),
                           ("Parzelle 2 in Zug", "2", "PARCEL"),
                           ("Frau Mei Du kam", "Du", "FULLNAME")):
    _a21 = _t21.index(_w21)
    _v21 = [Scored("GIVENNAME", 5, 8, 0.99)] if _w21 == "Du" else []
    _s21, _ = merge(_t21, _v21 + [Scored(_tag21, _a21, _a21 + len(_w21), 0.99)], PACK)
    check(_w21 in [_t21[s.start:s.end] for s in _s21],
          f"Personendatum verloren: {_t21!r} -> {_s21}")
if len(failures) == _n21:
    print("   OK   «and/du/et» als ORG/JOBTITLE weg, «3½-Zimmer» kein Alter, «34 Jahre» bleibt")

print("\nZ22. Nachname mit Partikel bleibt Person, auch wenn das Modell ORG sagt (G18)")
# Gegenpruefung 12.12.2026: «von Gunten», «de la Tour», «d'Alessandro»,
# «van der Berg» kamen als ORG; wer ORG ausschaltet, las sie im Klartext.
_n22 = len(failures)
_NT22 = _LISTEN.tags_namen
for _t22, _treffer22, _name22 in (
        ("Auftraggeberin: Dr. phil. Verena von Gunten, Thun",
         [("ORG", "Dr. phil. Verena von Gunten, Thun")], "von Gunten"),
        ("Médecin: Me Jean-Baptiste de la Tour, avocat",
         [("ORG", "Me Jean-Baptiste de la Tour")], "de la Tour"),
        ("Witness: Mr. Pieter van der Berg, Zurich",
         [("FULLNAME", "Pieter"), ("ORG", "van der Berg, Zurich")], "van der Berg"),
        ("Patiente: Mme Amélie d'Alessandro",
         [("GIVENNAME", "Amélie"), ("ORG", "d'Alessandro")], "d'Alessandro")):
    _v22 = [Scored(tag, _t22.index(w), _t22.index(w) + len(w), 0.99) for tag, w in _treffer22]
    _s22, _ = merge(_t22, _v22, PACK)
    _a22 = _t22.index(_name22)
    _e22 = _a22 + len(_name22)
    check(any(s.tag in _NT22 and s.start <= _a22 and _e22 <= s.end for s in _s22),
          f"{_name22!r} nicht als Person: {[(s.tag, _t22[s.start:s.end]) for s in _s22]}")
    check(not any(s.tag == "ORG" and s.start < _e22 and _a22 < s.end for s in _s22),
          f"{_name22!r} noch unter ORG: {[(s.tag, _t22[s.start:s.end]) for s in _s22]}")
# Ohne Namen davor macht ein Partikel keinen Namen.
_t22 = "Die Firma Müller von Allmen AG liefert."
_s22, _ = merge(_t22, [Scored("ORG", 10, 30, 0.99)], PACK)
check([(s.tag, _t22[s.start:s.end]) for s in _s22] == [("ORG", "Müller von Allmen AG")],
      f"Firma mit «von» geteilt: {[(s.tag, _t22[s.start:s.end]) for s in _s22]}")
if len(failures) == _n22:
    print("   OK   von Gunten, de la Tour, van der Berg, d'Alessandro als Person; Firma mit «von» bleibt")

print("\nZ23. Monat und Jahr ohne Tag sind ein Datum, auch wenn das Modell sie zerlegt (seit 3.0.0)")
_n23 = len(failures)
for _t23, _w23, _v23 in (
        ("Stand: 09.26", "09.26", [("IPADDRESS", "09"), ("BUILDINGNUM", "26")]),
        ("Stand 09.26, Ausgabe 12.25", "09.26", []),
        ("Stand 09.26, Ausgabe 12.25", "12.25", []),
        ("gültig ab 12/25", "12/25", []),
        ("état au 03.27", "03.27", []),
        ("Termin\n1\t12/2026", "12/2026", []),
        ("Zeitraum 04.2026 bis 6.2026", "04.2026", []),
        ("Zeitraum 04.2026 bis 6.2026", "6.2026", [])):
    _m23 = [Scored(tag, _t23.rindex(w), _t23.rindex(w) + len(w), 0.9) for tag, w in _v23]
    _s23, _ = merge(_t23, _m23, PACK)
    _a23 = _t23.index(_w23)
    check(any(s.tag == "DATE" and s.start == _a23 and s.end == _a23 + len(_w23) for s in _s23),
          f"{_w23!r} nicht ganz als DATE: {[(s.tag, _t23[s.start:s.end]) for s in _s23]}")
# Preis, Fassung und Aktenzeichen bleiben stehen.
for _t23 in ("Preis CHF 12.25", "Version 10.12", "Kapitel 3.50 lesen",
             "Geschäft Nr. 3-2024", "Seite 12/30"):
    _s23, _ = merge(_t23, [], PACK)
    check(not any(s.tag == "DATE" for s in _s23),
          f"kein Datum, trotzdem DATE: {_t23!r} {[(s.tag, _t23[s.start:s.end]) for s in _s23]}")
if len(failures) == _n23:
    print("   OK   12/2026, 09.26 mit Etikett ganz als DATE; Preis und Fassung bleiben")

print("\nZ24. «z.H. Frau T. Meier»: Initiale nach Anrede ist Person, «z.H. Frau» faellt weg (seit 3.1.0)")
# Meldung 21.12.2026: das Modell nahm die ganze Zeile «z.H. Frau T. Meier»
# als ORG. Die Initiale «T» galt als Kuerzel und beendete den Namen; mit ORG
# im Klartext stand die Person da, und «Frau» wanderte als ORG in die Anrede.
_n24 = len(failures)
_faelle24 = [
    ("Aare AG\nz.H. Frau T. Meier\nMarktgasse 5", "z.H. Frau T. Meier", "T. Meier", "Frau"),
    ("Régie SA\nÀ l’att. de Mme T. Rochat\nRue Centrale 14", "Mme T. Rochat", "T. Rochat", "Mme"),
    ("Ceresio SA\nAll’att. della signora T. Pedrazzini\nVia Nassa 20",
     "All’att. della signora T. Pedrazzini", "T. Pedrazzini", "signora"),
    ("Limmat Ltd\nAttn. Ms T. Meier\nBahnhofstrasse 40", "Attn. Ms T. Meier", "T. Meier", "Ms"),
]
for _t24, _org24, _name24, _anrede24 in _faelle24:
    _s24, _ = merge(_t24, _orte(_t24, ("ORG", _org24, 0.6)), PACK)
    _st24 = [(s.tag, _t24[s.start:s.end]) for s in _s24]
    check(("FULLNAME", _name24) in _st24, f"{_name24!r} nicht als Person: {_st24}")
    check(not any(_anrede24 in w and tag == "ORG" for tag, w in _st24),
          f"Anrede {_anrede24!r} bleibt ORG: {_st24}")
    _r24 = filter_text(_t24, PACK, _Fest(_orte(_t24, ("ORG", _org24, 0.6))),
                       excluded={"ORG", "JOBTITLE"})
    check(_name24.split()[-1] not in _r24.masked,
          f"{_name24!r} steht mit ORG im Klartext da: {_r24.masked!r}")
# Ohne Namen danach bleibt ein Grossbuchstabe ein Kuerzel.
_t24 = "z.H. Abteilung HR. Danke"
_s24, _ = merge(_t24, _orte(_t24, ("ORG", "z.H. Abteilung HR", 0.6)), PACK)
check(not any(s.tag == "FULLNAME" for s in _s24),
      f"Kuerzel wurde Person: {[(s.tag, _t24[s.start:s.end]) for s in _s24]}")
if len(failures) == _n24:
    print("   OK   de, fr, it, en: Person statt ORG, kein «Frau» als ORG")

print("\nZ25. Initiale vor einem gefundenen Namen gehoert dazu (seit 3.1.0)")
# Im ganzen Beispielbrief fand das Modell nur «Rochat», und «Mme T.» blieb
# stehen; einzeln fand es «T. Rochat». Regel 4 in `orte_und_vornamen`.
_n25 = len(failures)
for _t25, _ganz25 in [("À l’att. de Mme T. Rochat\nRue Centrale 14", "T. Rochat"),
                      ("Sehr geehrte Frau T. Meier", "T. Meier"),
                      ("Régie SA\nT. Rochat\nRue Centrale 14", "T. Rochat")]:
    _s25, _ = merge(_t25, _orte(_t25, ("FULLNAME", _ganz25.split()[-1], 0.9)), PACK)
    _st25 = [(s.tag, _t25[s.start:s.end]) for s in _s25]
    check(("FULLNAME", _ganz25) in _st25, f"Initiale bleibt stehen: {_st25}")
# «M.» am Zeilenanfang ist Monsieur, keine Initiale (Messung frei, 22.12.2026).
_t25 = "Dossier 12\nM. Hoxha a signé"
_s25, _ = merge(_t25, _orte(_t25, ("FULLNAME", "Hoxha", 0.9)), PACK)
check(("FULLNAME", "Hoxha") in [(s.tag, _t25[s.start:s.end]) for s in _s25],
      f"Anrede «M.» mitmaskiert: {[(s.tag, _t25[s.start:s.end]) for s in _s25]}")
# Kein Titel, kein Zeilenanfang: die Initiale bleibt draussen.
_t25 = "Siehe Anhang B. Meier hat unterschrieben"
_s25, _ = merge(_t25, _orte(_t25, ("FULLNAME", "Meier", 0.9)), PACK)
check(("FULLNAME", "Meier") in [(s.tag, _t25[s.start:s.end]) for s in _s25],
      f"Initiale ohne Anrede mitgenommen: {[(s.tag, _t25[s.start:s.end]) for s in _s25]}")
if len(failures) == _n25:
    print("   OK   nach Anrede und am Zeilenanfang dabei, sonst nicht")

print("\nZ26. Ein Name, den das Modell fuer eine Firma haelt, bleibt mit Firmen im Klartext maskiert (seit 3.1.0)")
# Anlass: eigene Leckprobe vom 22.12.2026, 93 Werte in vier Sprachen. Mit
# ORG im Klartext standen ueber 20 Namen offen («Josiane Pittet», «Nguyen Thi
# Mai»), weil das Modell sie ORG nannte. Das Gewicht auf «Person» lag daneben.
from core.laeufer import Scored as _Sc26
from core.laeufer import artgewicht as _ag26

_n26 = len(failures)


class _Fest26:
    """Ein Scorer mit festen Spannen: (Wert, Tag, Personengewicht)."""
    def __init__(self, *werte):
        self.werte = werte

    def score(self, text):
        return [_Sc26(tag, text.index(w), text.index(w) + len(w), 0.9, person)
                for w, tag, person in self.werte]


_t26 = "Das Kind lebt bei Josiane Pittet. Rechnung an Livit AG, Kopie an Migros."
_sc26 = _Fest26(("Josiane Pittet", "ORG", 0.2), ("Livit AG", "ORG", 0.3), ("Migros", "ORG", 0.01))
_m26 = filter_text(_t26, PACK, _sc26, excluded={"ORG"}).masked
check("Pittet" not in _m26 and "Josiane" not in _m26, f"Name als Firma bleibt offen: {_m26}")
check("Livit AG" in _m26 and "Migros" in _m26, f"eine Firma im Klartext wurde maskiert: {_m26}")
_m26 = filter_text(_t26, PACK, _sc26).masked
check(_m26.count("[ORG_") == 3, f"ohne Klartext-Art aendert sich der Tag: {_m26}")
# Eine Person vor ihrer Firma im selben Treffer, ein Titel in Grossbuchstaben,
# eine nackte Zahl (Foliennummer).
_t26 = "Sandro Bernasconi bei Muster Treuhand AG. DR. MED. CHRISTINE ZURBRIGGEN. PROF. DR. ANNA KELLER. SM DR EGZ. ## 1"
_sc26 = _Fest26(("Sandro Bernasconi bei Muster Treuhand AG", "ORG", 0.0),
                ("DR. MED. CHRISTINE ZURBRIGGEN", "ORG", 0.0),
                ("PROF. DR. ANNA KELLER", "ORG", 0.0), ("SM DR EGZ", "ORG", 0.0),
                ("1", "ORG", 0.0))
_m26 = filter_text(_t26, PACK, _sc26, excluded={"ORG"}).masked
check(all(w not in _m26 for w in ("Sandro", "Bernasconi", "CHRISTINE", "ZURBRIGGEN",
                                   "ANNA", "KELLER")),
      f"Name in einer Firmenspanne bleibt offen: {_m26}")
check("Muster Treuhand AG" in _m26 and "SM DR EGZ" in _m26, f"Firma oder Kuerzel maskiert: {_m26}")
_m26 = filter_text(_t26, PACK, _sc26).masked
check(_m26.endswith("## 1"), f"eine nackte Zahl wurde als Firma maskiert: {_m26}")
# Das Gewicht: gerechnet ueber die alten Labels, nur Namenstags.
_lab26 = ["O", "B-FULLNAME", "I-FULLNAME", "B-ORG", "B-JOBTITLE"]
_w26 = _ag26(_np.array([[0.0, 2.0, 2.0, 3.0, 50.0], [9.0, 0.0, 0.0, 0.0, 0.0]]), _lab26, 4, _LISTEN.tags_namen)
_e26 = 2 * _np.exp(2.0) / (1 + 2 * _np.exp(2.0) + _np.exp(3.0))
check(abs(_w26[0] - _e26) < 1e-9 and _w26[1] < 0.001, f"Personengewicht falsch: {_w26}")
if len(failures) == _n26:
    print("   OK   Name maskiert, Firmen bleiben, ohne Klartext-Art unveraendert")

print("\nZ27. Dieselbe Person bekommt im ganzen Text denselben Platzhalter (seit 3.1.0)")
# Anlass: der Beispielbrief der Webseite. Die Spannen sind die, die ch-v71f
# dort liefert: im Briefkopf anders zerlegt als in Anrede und Gruss.
import re

from core.nachbearbeitung import namen_angleichen as _an27
from core.masking import Span as _Sp27
from core.masking import restore as _re27

_n27 = len(failures)


class _Fest27:
    """Ein Scorer mit festen Stellen: (Wert, Tag, wievieltes Vorkommen)."""
    def __init__(self, *werte):
        self.werte = werte

    def score(self, text):
        aus = []
        for wert, tag, n in self.werte:
            a = [m.start() for m in re.finditer(re.escape(wert), text)][n]
            aus.append(_Sc26(tag, a, a + len(wert), 0.95, 0.0))
        return aus


def _m27(text, *werte, **kw):
    r = filter_text(text, PACK, _Fest27(*werte), **kw)
    check(_re27(r.masked, r.dictionary) == text, f"Rueckfuehrung falsch: {r.masked}")
    return r.masked


_t27 = "Markus Muster\nz.H. Frau T. Meier\nSehr geehrte Frau Meier\nMarkus Muster"
_a27 = _m27(_t27, ("Markus", "FULLNAME", 0), ("Muster", "FULLNAME", 0), ("T. Meier", "FULLNAME", 0),
            ("Meier", "FULLNAME", 1), ("Markus", "GIVENNAME", 1), ("Muster", "FULLNAME", 1))
check(_a27 == "[GIVENNAME_1] [FULLNAME_1]\nz.H. Frau [GIVENNAME_2] [FULLNAME_2]\n"
              "Sehr geehrte Frau [FULLNAME_2]\n[GIVENNAME_1] [FULLNAME_1]", f"Brief de: {_a27}")
_a27 = _m27("Della signora T. Pedrazzini\nGentile signora Pedrazzini", ("T", "GIVENNAME", 0),
            ("Pedrazzini", "FULLNAME", 0), ("Pedrazzini", "GIVENNAME", 1))
check(_a27 == "Della signora [GIVENNAME_1] [FULLNAME_1]\nGentile signora [FULLNAME_1]",
      f"Brief it: {_a27}")
# Was NICHT angefasst wird
_t27 = "Martin Huber traf Paul Martin."
_w27 = [_Sp27("GIVENNAME", 0, 6), _Sp27("FULLNAME", 7, 12), _Sp27("GIVENNAME", 18, 22),
        _Sp27("FULLNAME", 23, 29)]
check(_an27(_t27, _w27, _LISTEN) == _w27, "Martin ist einmal Vor- und einmal Nachname: bleibt")
_a27 = _m27("Hans-Peter Muster kam. Herr Muster ging. Peter blieb.",
            ("Hans-Peter Muster", "FULLNAME", 0), ("Muster", "FULLNAME", 1))
check("Peter" not in _a27, f"Teil eines Vornamens mit Bindestrich steht offen: {_a27}")
_a27 = _m27("Anna Weber schreibt. Frau Weber wartet.", ("Anna Weber", "FULLNAME", 0),
            ("Weber", "FULLNAME", 1), excluded={"GIVENNAME"})
check("Anna" not in _a27, f"Vornamen im Klartext decken einen Namen auf: {_a27}")
if len(failures) == _n27:
    print("   OK   Vorname, Nachname, Initiale gleich im ganzen Text, nichts wird offener")

print("\nZ28. Das Alter in Klammern hinter einem Namen (seit 3.1.0)")
# «Deniz (7)» und «Ela (4)» standen in der Leckprobe vom 22.12.2026 offen.
import re as _neu28_re
_n28 = len(failures)
_t28 = "Kinder: Deniz (7), Ela Kaya (4 ans), Mia (112) und Livit (12). Siehe Anhang (3)."
_sc28 = _Fest26(("Deniz", "GIVENNAME", 0.9), ("Ela Kaya", "FULLNAME", 0.9),
                ("Mia", "GIVENNAME", 0.9), ("Livit", "ORG", 0.0))
_m28 = filter_text(_t28, PACK, _sc28).masked
check(_neu28_re.search(r"\] \(\[AGE_\d+\]\), .*\(\[AGE_\d+\] ans\)", _m28) is not None,
      f"Alter hinter dem Namen bleibt offen: {_m28}")
check(all(z in _m28 for z in ("(112)", "(12)", "Anhang (3)")) and _m28.count("[AGE_") == 2,
      f"eine andere Zahl in Klammern wurde maskiert: {_m28}")
_m28 = filter_text(_t28, PACK, _sc28, excluded={"AGE"}).masked
check("(7)" in _m28 and "(4 ans)" in _m28, f"Alter im Klartext gewaehlt, trotzdem maskiert: {_m28}")
if len(failures) == _n28:
    print("   OK   hinter Personen maskiert, hinter Firmen und Verweisen nicht")

print("\nZ29. Ausweiskategorie nach dem Etikett, Webadresse als Ganzes (seit 3.1.0)")
_n29 = len(failures)
for _t29 in ("Ausweiskategorie: B", "Aufenthaltsbewilligung (C)", "Permis de séjour : B",
             "Type de permis: L", "Permesso di soggiorno: Ci", "Residence permit: B",
             "Permit type: G", "Permit category: C", "Permit type:  L",
             "Ausweiskategorie\tB", "Schutzstatus: S", "Aufenthaltstitel: B",
             "Titre de séjour : C", "Titolo di soggiorno: B",
             "holds a residence permit\n(B)"):
    _m29 = filter_text(_t29 + "\nweiter", PACK, _Fest26()).masked
    check("[PERMIT_TYPE_1]" in _m29 and not re.search(r"[:(\t]\s*(?:Ci|[BCLGS])\b", _m29),
          f"Kategorie offen: {_m29}")
for _t29 in ("Permis: L'office décide", "Bewilligung: Bern", "Punkt B", "Ausweis: b) Kopie",
             "Ausweis\n\n(B) Beilagen", "Siehe Bewilligung, Punkt (B).", "Ausweis: S. 3",
             "Permit: N/A"):
    check("[PERMIT_TYPE" not in filter_text(_t29, PACK, _Fest26()).masked,
          f"keine Kategorie, trotzdem maskiert: {_t29}")
_sc29 = _Fest26(("muster-treuhand", "ORG", 0.9), ("ch", "EMAIL", 0.9))
_m29 = filter_text("Siehe muster-treuhand.ch im Netz", PACK, _sc29).masked
check(_m29 == "Siehe [URL_1] im Netz", f"Webadresse nur in Teilen maskiert: {_m29}")
_m29 = filter_text("Siehe muster-treuhand.ch im Netz", PACK, _sc29, excluded={"URL"}).masked
check("muster-treuhand" not in _m29, f"Webadressen im Klartext decken die Firma auf: {_m29}")
_sc29 = _Fest26(("Zürich", "CITY", 0.9), ("Meier", "FULLNAME", 0.9))
check(filter_text("Ort Zürich.Meier kommt", PACK, _sc29).masked == "Ort [CITY_1].[FULLNAME_1] kommt",
      "ein fehlendes Leerzeichen gilt als Webadresse")
if len(failures) == _n29:
    print("   OK   vier Sprachen, nur mit Etikett; Adresse ein Platzhalter")

print("\nZ30. Verteiltes Gewicht und Vorname vor Nachname (seit 3.1.0)")
_n30 = len(failures)


class _Gewicht30:
    """Ein Modell mit vorgegebenen Treffern: (Wert, Art, Gewicht, Person)."""

    def __init__(self, *treffer):
        self.treffer = treffer

    def score(self, text):
        return [Scored(a, text.index(w), text.index(w) + len(w), g, p)
                for w, a, g, p in self.treffer]


_t30 = "our case officer Dr. Patrick Moser at noon"
for _art30, _g30, _p30, _soll30 in (
        ("ORG", 0.33, 0.48, True), ("CITY", 0.10, 0.48, True),
        ("GIVENNAME", 0.25, 0.49, True), ("ORG", 0.33, 0.10, False)):
    _m30 = filter_text(_t30, PACK, _Gewicht30(("Patrick Moser", _art30, _g30, _p30))).masked
    check(("Moser" not in _m30) == _soll30,
          f"{_art30} {_g30}, Person {_p30}: {_m30}")
_t30 = "Sandro Bernasconi, Helvetia Treuhand AG, und Frau Regula Meier"
_m30 = filter_text(_t30, PACK, _Gewicht30(
    ("Sandro", "ORG", 0.95, 0.04), ("Bernasconi", "FULLNAME", 0.9, 0.9),
    (", Helvetia Treuhand AG, und Frau", "ORG", 0.9, 0.06),
    ("Regula Meier", "FULLNAME", 0.9, 0.9)), excluded={"ORG"}).masked
check("Sandro" not in _m30, f"Vorname vor dem Nachnamen offen: {_m30}")
check("Helvetia Treuhand AG" in _m30, f"Firma mit Anhang als Name maskiert: {_m30}")
_m30 = filter_text("Nestlé Keller und Stiftung Meier", PACK, _Gewicht30(
    ("Stiftung", "ORG", 0.9, 0.0), ("Meier", "FULLNAME", 0.9, 0.9)), excluded={"ORG"}).masked
check("Stiftung" in _m30, f"ein Firmenwort vor einem Namen gilt als Vorname: {_m30}")
if len(failures) == _n30:
    print("   OK   Person ueber der Schwelle bleibt; Vorname gehoert zum Nachnamen")

print("\nZ31. Ein Ort, den das Modell fuer eine Firma haelt, bleibt mit Firmen im Klartext maskiert (seit 3.1.0)")
# Anlass: «Frau Brunner lebt in Aarau, E-Mail …» war ein einziger Firmentreffer;
# mit ORG im Klartext blieb der Ort offen, in allen 16 geprobten Orten.
_n31 = len(failures)


class _Ort31:
    """Ein Modell mit vorgegebenen Firmentreffern: (Wert, Ortsgewicht)."""

    def __init__(self, *treffer):
        self.treffer = treffer

    def score(self, text):
        return [Scored("ORG", text.index(w), text.index(w) + len(w), 0.6, 0.0, o)
                for w, o in self.treffer]


for _t31, _w31, _o31, _weg31, _da31 in (
        ("Kontakt: sie lebt in Aarau, E-Mail folgt.", "sie lebt in Aarau", 0.03, "Aarau", "lebt in"),
        ("Elle habite à Vevey, tél. 1", "Elle habite à Vevey", 0.03, "Vevey", "habite à"),
        ("Vive a Locarno, tel. 1", "Vive a Locarno", 0.03, "Locarno", "Vive a"),
        ("She moved to Chur, email 1", "She moved to Chur", 0.03, "Chur", "moved to"),
        ("Wohnort Wil, Tel. 1", "Wohnort Wil", 0.006, "Wil", "Wohnort"),
        ("Sie lebt in Aarau, Tel. 1", "Aarau", 0.03, "Aarau", "lebt in"),
        ("Er zog nach Büren an der Aare.", "Er zog nach Büren an der Aare", 0.03, "Aare", "zog nach"),
        ("Treffpunkt Olten, 14 Uhr", "Olten", 0.4, "Olten", "Treffpunkt"),
        ("Er arbeitet in Muster Treuhand AG.", "Muster Treuhand AG", 0.3, None, "Muster Treuhand AG"),
        ("Hilfe für Kinder in Not, Spende", "Kinder in Not", 0.0, None, "Kinder in Not"),
        ("Bestellung bei Migros.", "Migros", 0.02, None, "Migros"),
        # Gemini N6, 23.12.2026
        ("Ärzte ohne Grenzen in Genf sucht Personal.", "Ärzte ohne Grenzen in Genf sucht", 0.026, "Genf", "sucht Personal"),
        ("Bei Helvetia Treuhand AG in Bern.", "Helvetia Treuhand AG in Bern", 0.0, "Bern", "Helvetia Treuhand AG in"),
        ("La Banque Romande SA à Vevey, tél.", "Banque Romande SA à Vevey", 0.0, "Vevey", "Banque Romande SA à"),
        ("Gemeinde Bern, Schalter 1", "Bern", 0.0, "Bern", "Gemeinde"),
        ("À Luzern et Chavannes, ok", "et Chavannes", 0.19, "Chavannes", " et "),
        ("Raiffeisen in La Chaux-de-Fonds, Schalter", "Raiffeisen in La Chaux-de-Fonds", 0.0, "La Chaux-de-Fonds", "Raiffeisen in"),
        ("Die Muster AG in Bern und Thun sowie Chur.", "Muster AG in Bern und Thun sowie Chur", 0.0, "Thun", "Muster AG in"),
        ("Konto bei Banque de Genève.", "Banque de Genève", 0.0, None, "Banque de Genève")):
    _m31 = filter_text(_t31, PACK, _Ort31((_w31, _o31)), excluded={"ORG"}).masked
    check(_weg31 is None or _weg31 not in _m31, f"Ort als Firma offen: {_m31}")
    check(_da31 in _m31, f"mehr als der Ort maskiert: {_m31}")
_t31 = "Kontakt: sie lebt in Aarau, E-Mail folgt."
_m31 = filter_text(_t31, PACK, _Ort31(("sie lebt in Aarau", 0.03)), excluded={"ORG", "CITY"}).masked
check("Aarau" in _m31, f"Orte sind im Klartext gewollt, trotzdem maskiert: {_m31}")
_m31 = filter_text(_t31, PACK, _Ort31(("sie lebt in Aarau", 0.03))).masked
check(_m31.count("[ORG_") == 1 and "Aarau" not in _m31, f"ohne Klartext-Art aendert sich der Tag: {_m31}")
if len(failures) == _n31:
    print("   OK   Ort nach einem Ortswort abgetrennt, Firmen bleiben")

print("\nZ32. Personen zwischen Firmen in einem einzigen Treffer (seit 3.1.0)")
# Gemini N4, 23.12.2026: der Treffer endet auf eine Firma, also blieb er mit
# ORG im Klartext ganz stehen, samt den Personen darin.
_n32 = len(failures)


class _Kette32:
    """Ein Modell mit einem Firmentreffer und seinem Personengewicht."""

    def __init__(self, wert, person):
        self.wert, self.person = wert, person

    def score(self, text):
        a = text.index(self.wert)
        return [Scored("ORG", a, a + len(self.wert), 0.4, self.person, 0.0)]


for _w32, _p32, _weg32, _da32 in (
        (", Banque Romande SA, et Mme Claire Rochat chez Migros SA", 0.0, ["Claire", "Rochat"], ["Banque Romande SA", "Migros SA"]),
        ("Studio Rossi Sagl, e Signora Giulia Conti presso Coop SA", 0.0, ["Giulia", "Conti"], ["Studio Rossi Sagl", "Coop SA"]),
        ("Keller Bau AG und Peter Meier, Helvetia Treuhand AG", 0.02, ["Peter", "Meier"], ["Keller Bau AG", "Helvetia Treuhand AG"]),
        ("Deniz, Muster Immobilien AG, und", 0.06, ["Deniz"], ["Muster Immobilien AG"]),
        ("chat, Hug & Partner GmbH", 0.4, ["chat"], ["Hug & Partner GmbH"]),
        # Gegenlese 23.12.2026: Bindewort vor der Firma, Gewicht nahe null, und das
        # Muster ORG_FIRMA nahm «Rochat und Muster Bau GmbH» als eine Firma.
        ("Claire Rochat und Muster Bau GmbH", 0.0, ["Claire", "Rochat"], ["Muster Bau GmbH"]),
        ("Migros SA, Claire Rochat et Nestlé SA", 0.002, ["Claire", "Rochat"], ["Migros SA", "Nestlé SA"]),
        ("Rossi SA, Giulia Ferrari e Bianchi SA.", 0.004, ["Giulia", "Ferrari"], ["Rossi SA", "Bianchi SA"]),
        ("Beat Lüthi and Example Trading Ltd", 0.0, ["Beat", "Lüthi"], ["Example Trading Ltd"]),
        ("Claire Rochat und", 0.29, ["Claire", "Rochat"], []),
        # «von der Emmi» koennte ein Nachname sein: die zweite Firma geht mit.
        ("Gerber AG aus Thun und Frau Lüthi von der Emmi AG", 0.0, ["Lüthi"], ["Gerber AG"]),
        ("Strub und Partner AG", 0.0, [], ["Strub und Partner AG"]),
        ("Helvetia Treuhand AG, Migros, Coop und Livit AG", 0.05, [], ["Helvetia Treuhand AG", "Migros", "Coop", "Livit AG"])):
    _t32 = ("Ro" if _w32.startswith("chat") else "Notiz ") + _w32 + " liegt vor."
    _m32 = filter_text(_t32, PACK, _Kette32(_w32, _p32), excluded={"ORG"}).masked
    check(not any(w in _m32 for w in _weg32), f"Person in der Firmenkette offen: {_m32}")
    check(all(w in _m32 for w in _da32), f"eine sichtbare Firma ging verloren: {_m32}")
if len(failures) == _n32:
    print("   OK   elf Ketten geteilt, zwei reine Firmenketten bleiben")

print("\nZ33. Grosse Tabellen: die Suche je Treffer geht nicht durch alle Token (seit 3.5.0)")
# 3000 Zeilen brauchten 82 Sekunden, vier Fuenftel davon in dieser Suche.
_n33 = len(failures)
from time import process_time as _uhr33

from core.laeufer import spannen_aus_paessen as _sap33
_t33 = "Rita Olten " * 20000
_p33 = {}
for _i33 in range(20000):
    _p33[_i33 * 11, _i33 * 11 + 4] = ("B-GIVENNAME", 0.5 + _i33 / 50000)
    _p33[_i33 * 11 + 5, _i33 * 11 + 10] = ("O", 0.9)
_a33 = _uhr33()
_s33 = _sap33([_p33], _t33, _woerter(PACK), {(11, 15): 0.7})
_d33 = _uhr33() - _a33
check(len(_s33) == 20000, f"{len(_s33)} Treffer statt 20000")
check(all(abs(s.score - (0.5 + i / 50000)) < 1e-9 for i, s in enumerate(_s33)), "falsches Vertrauen")
check(_s33[1].person == 0.7 and _s33[0].person == 0.0, "Personengewicht am falschen Treffer")
check(_d33 < 8, f"20000 Treffer brauchten {_d33:.0f} s")
if len(failures) == _n33:
    print("   OK   20000 Treffer, jeder mit seinem Vertrauen")

print("\nZ34. Gesperrt geschriebene Namen liest das Modell am Stueck (seit 3.5.0)")
# Briefkoepfe: «R e n a t e  Z u m s t e g» blieb bis zu vier von fuenf Mal offen.
_n34 = len(failures)
from core.textform import sperrung_fuegen as _sf34


class _Zumsteg34:
    """Kennt nur die ganzen Woerter, wie das Modell."""

    def score(self, text: str) -> list[Scored]:
        return [Scored(tag, m.start(), m.end(), 0.95)
                for tag, w in (("GIVENNAME", "Renate"), ("FULLNAME", "Zumsteg"), ("FULLNAME", "ZUMSTEG"))
                for m in re.finditer(w, text)]


for _t34, _soll34 in (
        ("R e n a t e  Z u m s t e g\nLindenweg 3", "Renate  Zumsteg\nLindenweg 3"),
        ("R e n a t e Z u m s t e g, Thun", "Renate Zumsteg, Thun"),
        ("Praxis\u00a0 Z\u00a0U\u00a0M\u00a0S\u00a0T\u00a0E\u00a0G", "Praxis\u00a0 ZUMSTEG"),
        ("(Z u m s t e g)", "(Zumsteg)"),
        # Aufzaehlungen, Kuerzel und Ziffern sind keine gesperrte Schrift.
        ("Variante a b c gewaehlt", None), ("A B 1 2 3 4 5", None), ("Renate Zumsteg", None)):
    _g34 = _sf34(_t34)
    check((_g34[0] if _g34 else None) == _soll34, f"Sperrung in {_t34!r}: {_g34 and _g34[0]!r}")
    if _g34:
        check(all(_t34[i] == c for c, i in zip(*_g34, strict=True)), f"Karte falsch: {_t34!r}")
        _m34 = filter_text(_t34, PACK, _Zumsteg34())
        check("t e g" not in _m34.masked and "T\u00a0E" not in _m34.masked and "[FULLNAME_1]" in _m34.masked,
              f"gesperrter Name offen: {_m34.masked!r}")
        check(all(w in _t34 for w in _m34.dictionary.values()), "Wert steht so nicht im Text")
check(filter_text("Vor Z u m s t e g, dann Renate.", PACK, _Zumsteg34()).masked.startswith("Vor [FULLNAME_1], dann "),
      "Umgebung verschoben")
if len(failures) == _n34:
    print("   OK   gesperrt gelesen, an der richtigen Stelle ersetzt")

print("\nZ35. Eine nackte Zahl bei einem Mengenwort ist keine Nummer (seit 3.5.0)")
_n35 = len(failures)


class _Zahl35:
    def __init__(self, tag: str) -> None:
        self.tag = tag

    def score(self, text: str) -> list[Scored]:
        return [Scored(self.tag, m.start(), m.end(), 0.99) for m in re.finditer(r"\d[\d.,]*", text)]


for _t35, _tag35, _weg35 in (
        ("Kilometerstand 49889", "CASE_ID", False), ("Rückstellung 23922, geprüft", "CASE_ID", False),
        ("Bénéfice: 5289439 contre", "CASE_ID", False), ("Utile 7274", "ZIPCODE", False),
        ("Produziert: 7069 Stück", "ZIPCODE", False),
        # was eine Nummer sein kann, bleibt verdeckt
        ("Zähler 49889", "CASE_ID", True), ("Rechnung 23922", "CASE_ID", True),
        ("Umsatz 3600 Thun", "ZIPCODE", True), ("Schaden Thun 40718", "CASE_ID", True),
        ("Umsatz\n40718 erledigt", "CASE_ID", True), ("Nettoumsatz-Akte 40718", "CASE_ID", True),
        # nur die zwei Tags: eine Telefonnummer bleibt eine
        ("Umsatz 40718", "PHONE", True)):
    _m35 = filter_text(_t35, PACK, _Zahl35(_tag35)).masked
    check((f"[{_tag35}_1]" in _m35) is _weg35, f"{_t35!r} als {_tag35}: {_m35!r}")
# Ein Muster («Dossier-Nr.») geht vor, auch wenn eine Einheit folgt.
check("40718" not in filter_text("Dossier-Nr. 40718 km", PACK, _Zahl35("CASE_ID")).masked,
      "Aktennummer mit Etikett offen")
if len(failures) == _n35:
    print("   OK   Mengen bleiben lesbar, Nummern mit Etikett oder Ort verdeckt")

print("\nZ36. Adressen mit der Hausnummer voran und mit Nummernwort sind ganz verdeckt (seit 3.5.0)")
_n36 = len(failures)


class _Strasse36:
    """Findet wie das Modell nur ein Stueck: den Namen in den Klammern."""
    def __init__(self, tag: str, wort: str) -> None:
        self.tag, self.wort = tag, wort

    def score(self, text: str) -> list[Scored]:
        a = text.find(self.wort) if self.wort else -1
        return [Scored(self.tag, a, a + len(self.wort), 0.99)] if a >= 0 else []


for _t36, _tag36, _w36, _soll36 in (
        ("au 3A, avenue de la Gare.", "STREET", "", "au [BUILDINGNUM_1], [STREET_1]."),
        ("Marie, 8 bis, rue du Lac, 1009", "STREET", "Lac", "Marie, [BUILDINGNUM_1], [STREET_1], 1009"),
        ("8 bis, rue du Lac", "ORG", "bis", "[BUILDINGNUM_1], [STREET_1]"),
        ("12 rue de l’Hôpital", "STREET", "Hôpital", "[BUILDINGNUM_1] [STREET_1]"),
        ("12 rue du Lac Vevey", "CITY", "Vevey", "[BUILDINGNUM_1] [STREET_1] [CITY_1]"),
        ("5, Grand-Rue", "STREET", "", "[BUILDINGNUM_1], [STREET_1]"),
        ("at 221B Park Avenue, now", "CITY", "Avenue", "at [BUILDINGNUM_1] [STREET_1], now"),
        ("Bahnhofstr. Nr. 8, 2. Stock", "STREET", "Bahnhofstr", "[STREET_1]. Nr. [BUILDINGNUM_1], 2. Stock"),
        ("Obere Gasse 16/3, da", "STREET", "Obere Gasse", "[STREET_1] [BUILDINGNUM_1], da"),
        ("rue du Lac n° 8.", "STREET", "rue du Lac", "[STREET_1] n° [BUILDINGNUM_1]."),
        # keine Adresse: Uhrzeit, Strecke, Grad, Betrag, Aufzaehlung
        ("vers 23 h 20, rue du Lac", "STREET", "rue du Lac", "vers 23 h 20, [STREET_1]"),
        ("Bahnhofstrasse 30 km lang", "STREET", "Bahnhofstrasse", "[STREET_1] 30 km lang"),
        ("Bahnhofstrasse 12.50", "STREET", "Bahnhofstrasse", "[STREET_1] 12.50"),
        ("3 places libres, 12 routes", "STREET", "", "3 places libres, 12 routes")):
    _m36 = filter_text(_t36, PACK, _Strasse36(_tag36, _w36)).masked
    check(_m36 == _soll36, f"{_t36!r}: {_m36!r} statt {_soll36!r}")
if len(failures) == _n36:
    print("   OK   Nummer und Strasse je ein Platzhalter, Uhrzeit und Strecke bleiben")

print("\nZ37. Zeitmarken in Untertiteln bleiben, die Uhrzeit im Text nicht (seit 3.5.0)")
_n37 = len(failures)
for _t37, _w37, _soll37 in (
        ("1\n00:01:02,500 --> 00:01:04,000\nIda", "00:01:02", "1\n00:01:02,500 --> 00:01:04,000\nIda"),
        ("WEBVTT\n\n01:02.500 --> 01:04.000 line:0\nIda", "01:04.000", "WEBVTT\n\n01:02.500 --> 01:04.000 line:0\nIda"),
        ("00:01:02,500 --> 00:01:04,000\num 14:32:10", "14:32:10", "00:01:02,500 --> 00:01:04,000\num [TIME_1]"),
        ("von 01:02 --> 01:04 Uhr", "01:02", "von [TIME_1] --> 01:04 Uhr")):
    _m37 = filter_text(_t37, PACK, _Strasse36("TIME", _w37), propagate=False).masked
    check(_m37 == _soll37, f"{_t37!r}: {_m37!r} statt {_soll37!r}")
if len(failures) == _n37:
    print("   OK   SRT und VTT, mit und ohne Stunden")

print("\nZ38. Feldnamen in JSON, XML, YAML und INI bleiben lesbar, ihre Werte nicht (seit 3.5.0)")
_n38 = len(failures)
for _t38, _tag38, _w38, _soll38 in (
        ('{"kundin": "Beraterin"}', "JOBTITLE", "kundin", '{"kundin": "Beraterin"}'),
        ('{"beruf": "Beraterin"}', "JOBTITLE", "Beraterin", '{"beruf": "[JOBTITLE_1]"}'),
        ('{"Zumsteg": 5}', "FULLNAME", "Zumsteg", '{"[FULLNAME_1]": 5}'),
        ("<arbeitgeber>Kern</arbeitgeber>", "ORG", "arbeitgeber", "<arbeitgeber>Kern</arbeitgeber>"),
        ("<Kern AG>", "ORG", "Kern", "<[ORG_1] AG>"),
        ("kunde:\n  mutter: Ida", "FAMILYROLE", "mutter", "kunde:\n  mutter: Ida"),
        ("berater=Ida", "JOBTITLE", "berater", "berater=Ida"),
        ("Berater: Ida", "JOBTITLE", "Berater", "[JOBTITLE_1]: Ida"),
        ("Er ist berater: gut", "JOBTITLE", "berater", "Er ist [JOBTITLE_1]: gut"),
        ('Sie sagte "Anwalt": gut', "ORG", "Anwalt", 'Sie sagte "[ORG_1]": gut')):
    _m38 = filter_text(_t38, PACK, _Strasse36(_tag38, _w38), propagate=False).masked
    check(_m38 == _soll38, f"{_t38!r}: {_m38!r} statt {_soll38!r}")
if len(failures) == _n38:
    print("   OK   vier Schreibweisen, Werte, Namen und gewoehnliche Saetze bleiben verdeckt")

print("\nZ39. Der hintere Teil von «Odermatt-Knie» ist eine Sache, der von «Meier-Zumsteg» ein Name (seit 3.5.0)")
_n39 = len(failures)


class _Doppel39:
    def __init__(self, muster: str) -> None:
        self.muster = muster

    def score(self, text: str) -> list[Scored]:
        return [Scored("FULLNAME", m.start(), m.end(), score=0.99)
                for m in re.finditer(self.muster, text)]


for _t39, _w39, _offen39, _soll39 in (
        ("Das Odermatt-Knie. Zwei Knie, ein linkes Knie.", "Odermatt-Knie", "Knie", True),
        ("Das Odermatt-Knie. Zwei Knie. Odermatt kam.", "Odermatt-Knie", "Knie", False),     # nur ein Beleg
        ("Frau Meier-Zumsteg. Zumsteg kam, das weiss Zumsteg.", "Meier-Zumsteg", "Zumsteg", False),
        ("Das Odermatt-Knie. Zwei Knie, linkes Knie. Odermatt kam.", "Odermatt-Knie", "Odermatt", False),
        ("Fredy Knie, Odermatt-Knie. Zwei Knie, linkes Knie.", "Fredy Knie|Odermatt-Knie", "Knie", False)):
    _m39 = filter_text(_t39, PACK, _Doppel39(_w39)).masked
    check((_offen39 in _m39) == _soll39, f"{_t39!r}: {_m39!r}")
    check("-" not in _m39, f"das Doppelwort blieb offen: {_m39!r}")
if len(failures) == _n39:
    print("   OK   zwei Belege braucht es, und ein «Fredy Knie» hebt sie auf")

print("\nZ40. Eine umgebrochene Nummer ist dieselbe Nummer (seit 3.5.0)")
_n40 = len(failures)
_t40 = "Tel. 031 309 37\n91 heute.\nTel. 031 309 37 91 morgen."
_e40 = filter_text(_t40, PACK)
check(_e40.masked == "Tel. [PHONE_1a] heute.\nTel. [PHONE_1] morgen.", f"zwei Nummern statt einer: {_e40.masked!r}")
check(_re27(_e40.masked, _e40.dictionary) == _t40, "der Umbruch kommt nicht zurueck")
from core.wortsuche import fest as _fest40

check(_fest40({"[PHONE_1a]": "031 309 37\n91", "[PHONE_1]": "031 309 37 91"}).reihe[0][0] == "[PHONE_1]",
      "in einer Datei gilt die umgebrochene Fassung")
if len(failures) == _n40:
    print("   OK   ein Platzhalter mit Variante, zeichengenau zurueck")

print("\nZ42. Name vor «de Firma SA» und Spitaeler, wenn Firmen im Klartext bleiben (seit 3.5.0)")
_n42 = len(failures)


class _Teile42:
    """Ein Modell mit festen Treffern."""

    def __init__(self, *teile):
        self.teile = teile

    def score(self, text):
        return [Scored(tag, text.index(w), text.index(w) + len(w), 0.9, 0.0, 0.0) for tag, w in self.teile]


for _t42, _s42, _weg42, _da42 in (
        ("Mit Jean-Luc Rochat de Banque Cantonale SA.", [("GIVENNAME", "Jean"), ("ORG", "-Luc Rochat de Banque Cantonale SA")],
         ["Jean", "Luc", "Rochat"], "Banque Cantonale SA"),
        ("Mit Jean-Luc Rochat de Banque Cantonale SA.", [("GIVENNAME", "Jean-Luc"), ("ORG", "Rochat de Banque Cantonale SA")],
         ["Jean", "Luc", "Rochat"], "Banque Cantonale SA"),
        ("Bei Studio Rossi di Lugano SA.", [("ORG", "Studio Rossi di Lugano SA")], [], "Studio Rossi di Lugano SA"),
        ("Ärztin am Kantonsspital Aarau heute.", [("ORG", "Kantonsspital Aarau")], ["spital", "Aarau"], "Ärztin"),
        ("Patient de l'Hôpital de Sion hier.", [("ORG", "Hôpital de Sion")], ["Hôpital", "Sion"], "Patient"),
        ("Mitarbeiterin der Spitex Bern AG heute.", [("ORG", "Spitex Bern AG")], ["Spitex"], "Mitarbeiterin"),
        ("Auftrag an Hospitality Partner AG heute.", [("ORG", "Hospitality Partner AG")], [], "Hospitality Partner AG")):
    _m42 = filter_text(_t42, PACK, _Teile42(*_s42), excluded={"ORG"}).masked
    check(not any(w in _m42 for w in _weg42) and _da42 in _m42, f"{_t42!r} wird {_m42!r}")
if len(failures) == _n42:
    print("   OK   Name bis zum Bindewort verdeckt, Spital bleibt verdeckt, Firmen lesbar")

print("\nZ43. «von Muster Bau AG» ist eine Firma, «von Baden AG» ein Heimatort; Beschriftungen bleiben lesbar (seit 3.5.0)")
_n43 = len(failures)
for _t43, _tag43 in (("Rechnung von Muster Bau AG", "ORG"), ("Offerte von Keller AG", "ORG"),
                     ("Hans, von Baden AG", "PLACE_OF_ORIGIN"), ("Hans, von Beinwil am See AG", "PLACE_OF_ORIGIN"),
                     ("Hans, von Full-Reuenthal AG", "PLACE_OF_ORIGIN"), ("Hans, von Rüti bei Lyssach BE", "PLACE_OF_ORIGIN"),
                     ("Hans, geb. 1946, von Zurazch AG", "PLACE_OF_ORIGIN"),
                     ("Heimatort: Musterdorf AG", "PLACE_OF_ORIGIN"), ("Bürger von Aarau und Baden AG", "PLACE_OF_ORIGIN")):
    _m43 = filter_text(_t43, PACK, None).masked
    check(f"[{_tag43}_1]" in _m43, f"{_t43!r} wird {_m43!r}")
check("Muster Bau AG" in filter_text("Rechnung von Muster Bau AG", PACK, None, excluded={"ORG"}).masked,
      "Firmen im Klartext: «Muster Bau AG» trotzdem verdeckt")
for _t43 in ("Heimatberechtigt in Aarau und Baden AG", "Bürger von Olten und Wettingen AG"):
    _m43 = filter_text(_t43, PACK, None, excluded={"ORG"}).masked
    check(not any(w in _m43 for w in ("Aarau", "Baden", "Olten", "Wettingen")), f"Firmen im Klartext: {_t43!r} wird {_m43!r}")
for _t43, _wort43, _frei43 in (
        ("Cassa malati: Helsana", "Cassa malati", True), ("Caisse-maladie\tHelsana", "Caisse", True),
        ("Stato civile", "Stato civile", True), ("Assicurazione malattia: Helsana", "Assicurazione", True),
        ("Nr.\tMedico curante\tOrt", "curante", True),
        ("Arbeitgeber: Versicherung", "Versicherung", False), ("Firma\tVersicherung", "Versicherung", False),
        ("Rechtsschutz\nCAP\nOlten", "CAP", False), ("Brief der Krankenkasse Muster", "Krankenkasse Muster", False)):
    _m43 = filter_text(_t43, PACK, _Teile42(("ORG", _wort43))).masked
    check((_wort43 in _m43) == _frei43, f"{_t43!r} wird {_m43!r}")
if len(failures) == _n43:
    print("   OK   neun Orte und Firmen, neun Beschriftungen und Werte")

if failures:
    print(f"FEHLGESCHLAGEN — {len(failures)}:")
    for f in failures: print(f"  - {f}")
    raise SystemExit(1)
print("Alle Pruefungen bestanden.")
