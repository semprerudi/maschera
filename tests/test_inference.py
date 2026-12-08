"""Test der Stufenzusammenfuehrung (SPEC §3, §4).

    python3 tests/test_inference.py

Ohne Modell: der Scorer ist ein Attrappen-Objekt. Genau so soll es sein — die
Zusammenfuehrung muss ohne ONNX und ohne Gewichte pruefbar bleiben.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.inference import Scored, filter_text, merge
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
schlecht = "Referenz 756.9217.0769.86"
spans, dropped = merge(schlecht, [Scored("AHVN13", 9, 25, 0.99)], PACK)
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
from core.inference import fensterzahl


def _wirklich(token: int, nutz: int, step: int) -> int:
    """Die Schleife aus beiden Laeufern, nachgebaut — nur gezaehlt."""
    z = 0
    for begin in range(0, max(1, token), step):
        if token and begin >= token:
            break
        z += 1
        if begin + nutz >= token:
            break
    return z


_daneben = []
for _nutz, _step in ((510, 382), (510, 128), (254, 190), (126, 64)):
    for _n in list(range(0, 2500)) + [11701, 23401, 24000, 46801, 93601]:
        if fensterzahl(_n, _nutz, _step) != _wirklich(_n, _nutz, _step):
            _daneben.append((_n, _nutz, _step))
check(not _daneben,
      f"{len(_daneben)} Faelle, in denen die Ansage nicht der Schleife "
      f"entspricht, z. B. {_daneben[:3]}")
print(f"   {'OK  ' if not _daneben else 'FEHL'} Fensterzahl: Ansage == "
      f"Schleife in 4 Zuschnitten")

# --- Zwei Koepfe (seit 25.11.2026) --------------------------------------------
# Ein Modell mit angehaengten Labels (`train.py --nur-kopf`) traegt `kopf_alt`.
# Die alten Labels entscheiden dann nur untereinander: ihr Ergebnis muss genau
# das eines Modells sein, das nur die alten Zeilen hat. Die neuen kommen in
# einem zweiten Pass dazu und duerfen nur O oder ein neues Label sein.
print("\nZ. Zwei Koepfe: alte Labels wie das Ausgangsmodell, neue nur dazu")
import numpy as _np
from core.inference import kopf_paesse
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
from core.inference import Scored as _Sc, _zusammenfuegen
_t = "il consigliere federale Rossi, Bern Zürich\nMutter\nVater"
_r = _zusammenfuegen([_Sc("JOBTITLE", 3, 14, .9), _Sc("JOBTITLE", 15, 23, .7),
                      _Sc("CITY", 31, 35, .9), _Sc("CITY", 36, 42, .9),
                      _Sc("FAMILYROLE", 43, 49, .9),
                      _Sc("FAMILYROLE", 50, 55, .9)], _t)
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
from core.inference import _rand_saeubern
_vorher = len(failures)
_t = "Stand (EGBA) -/UID, avv. Rossi, Leiter (a. i.); Mutter: (Bern) -/"
def _st(teil, tag="JOBTITLE"):
    i = _t.index(teil)
    return _Sc(tag, i, i + len(teil), .9)
_r = _rand_saeubern([_st("(EGBA)"), _st("-/UID,"), _st("avv."),
                     _st("Leiter (a. i.);"), _st("Mutter:", "FAMILYROLE"),
                     _st("(Bern)", "CITY"), _st("-/")], _t)
_w = [(x.tag, _t[x.start:x.end]) for x in _r]
check(("JOBTITLE", "EGBA") in _w, f"Klammern nicht abgeschnitten: {_w}")
check(("JOBTITLE", "UID") in _w, f"«-/» und Komma nicht abgeschnitten: {_w}")
check(("JOBTITLE", "avv.") in _w, f"Abkuerzungspunkt abgeschnitten: {_w}")
check(("JOBTITLE", "Leiter (a. i.)") in _w, f"eigene Klammer abgeschnitten: {_w}")
check(("FAMILYROLE", "Mutter") in _w, f"Doppelpunkt nicht abgeschnitten: {_w}")
check(("CITY", "(Bern)") in _w, f"altes Tag veraendert: {_w}")
check(not any(v == "-/" or v == "" for _, v in _w), f"Spanne ohne Buchstaben blieb: {_w}")
import inspect as _insp
from core.inference import spannen_aus_paessen as _sap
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

if failures:
    print(f"FEHLGESCHLAGEN — {len(failures)}:")
    for f in failures: print(f"  - {f}")
    raise SystemExit(1)
print("Alle Pruefungen bestanden.")
