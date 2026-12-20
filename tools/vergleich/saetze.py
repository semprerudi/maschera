"""Die drei Testsaetze des Vergleichs bauen, je mit der Vorhersage von MASCHERA.

    python3 tools/vergleich/saetze.py wiki        # 40 Wikipedia-Biografien
    python3 tools/vergleich/saetze.py frei        # 16 Alltagsdokumente
    python3 tools/vergleich/saetze.py synthetisch # 300 Uebungstexte (Haltezone)

Schreibt `runs/vergleich/<satz>.json` (nicht verfolgt). Ohne eigene Regeln und ohne
Vorlieben des Anwenders, damit jeder dieselben Zahlen bekommt. Der synthetische
Satz braucht die Nomenklaturen (`packs/ch/nomenclatures/build.py --fetch --build`).

Markierungsregeln, vor dem Markieren festgelegt (gilt fuer wiki und frei):
maskiert werden muessen Namen und Namensteile, Daten mit Tag oder Monat,
Gemeinden und Staedte, Strassen, E-Mail, Telefon, AHV, IBAN und
Organisationen (Firmen, Schulen, Parteien, Vereine). Maskiert werden DARF
(Zone «darf», weder Leck noch Uebermaskierung): Jahreszahlen allein,
Kantone, Laender, Regionen, Behoerden als Amt, Berufe, Familienrollen,
Uhrzeiten, Herkunftsadjektive.
"""
from __future__ import annotations

import argparse
import json
import random
import re
import sys
from pathlib import Path

HIER = Path(__file__).resolve().parent
WURZEL = HIER.parent.parent
sys.path[:0] = [str(WURZEL), str(WURZEL / "tools")]

from core import kette  # noqa: E402
from eval_documents import _scorer  # noqa: E402
from packs import load_pack  # noqa: E402

# Kurzzeichen der Markierung in daten/wikipedia.json
TAG = {"O": "ORG", "P": "FULLNAME", "D": "DATE", "L": "CITY"}
JAHR = re.compile(r"(?<![\w.])(1[0-9]{3}|20[0-9]{2})((/|[-–])[0-9]{2,4})?(?![\w])")


def _spannen(liste) -> list[dict]:
    return [{"start": x.start, "end": x.end, "tag": x.tag} for x in liste]


def wiki() -> list[dict]:
    """Markierte Woerter im Text suchen, in der Folge O, N, P, D, L; laengere
    zuerst, eine Stelle nur einmal. Danach die Regel «Jahreszahl allein: darf»."""
    artikel = json.loads((HIER / "daten/wikipedia.json").read_text(encoding="utf-8"))
    fehlt, aus = [], []
    for i, a in enumerate(artikel):
        t, m = a["text"], a["markierung"]
        belegt = bytearray(len(t))
        gold, neutral = [], []
        for art in ("O", "N", "P", "D", "L"):
            for wort in sorted(m.get(art, []), key=len, reverse=True):
                treffer = 0
                for x in re.finditer(r"(?<![\w])" + re.escape(wort) + r"(?![\w])", t):
                    if any(belegt[x.start():x.end()]):
                        continue
                    treffer += 1
                    for k in range(x.start(), x.end()):
                        belegt[k] = 1
                    s = {"start": x.start(), "end": x.end(), "tag": TAG.get(art, "~")}
                    (neutral if art == "N" else gold).append(s)
                if not treffer and not any(wort in w and w != wort
                                           for ar in m.values() for w in ar):
                    fehlt.append((i, art, wort))
        for x in JAHR.finditer(t):
            if not any(belegt[x.start():x.end()]):
                for k in range(x.start(), x.end()):
                    belegt[k] = 1
                neutral.append({"start": x.start(), "end": x.end(), "tag": "~"})
        aus.append({"lang": a["sprache"], "vorlage": a["titel"], "text": t,
                    "gold": gold, "neutral": neutral})
    if fehlt:
        raise SystemExit(f"Markierung nicht im Text gefunden: {fehlt}")
    return aus


def frei() -> list[dict]:
    """daten/frei.txt: ⟦TAG|Wert⟧ ist ein Personendatum, ⟦~|Wert⟧ liegt in der
    Zone «darf». AHV- und IBAN-Nummern werden mit gueltiger Pruefziffer
    eingesetzt (Keim 7), damit kein Werkzeug an einer falschen scheitert."""
    rnd = random.Random(7)

    def ahv() -> str:
        z = "756" + "".join(str(rnd.randint(0, 9)) for _ in range(9))
        s = sum(int(c) * (3 if i % 2 else 1) for i, c in enumerate(z))
        z += str((10 - s % 10) % 10)
        return f"{z[:3]}.{z[3:7]}.{z[7:11]}.{z[11:]}"

    def iban() -> str:
        b = "".join(str(rnd.randint(0, 9)) for _ in range(17))
        pz = 98 - int(b + "1217" + "00") % 97  # CH = 12 17
        roh = f"CH{pz:02d}{b}"
        return " ".join(roh[i:i + 4] for i in range(0, len(roh), 4))

    roh = (HIER / "daten/frei.txt").read_text(encoding="utf-8")
    for i in range(1, 9):
        roh = roh.replace(f"{{AHV{i}}}", ahv()).replace(f"{{IBAN{i}}}", iban())
    aus = []
    for block in roh.split("=== ")[1:]:
        kopf, _, rumpf = block.partition("\n")
        text, gold, neutral, pos = "", [], [], 0
        for m in re.finditer(r"⟦([A-Z0-9_~]+)\|([^⟧]+)⟧", rumpf):
            text += rumpf[pos:m.start()]
            (neutral if m[1] == "~" else gold).append(
                {"start": len(text), "end": len(text) + len(m[2]), "tag": m[1]})
            text += m[2]
            pos = m.end()
        text += rumpf[pos:]
        aus.append({"lang": kopf[:2], "vorlage": kopf[3:], "text": text.strip("\n"),
                    "gold": gold, "neutral": neutral})
    return aus


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("satz", choices=("wiki", "frei", "synthetisch"))
    ap.add_argument("--model", default=str(WURZEL / "runs/ch-v71f"))
    ap.add_argument("--n", type=int, default=300, help="nur synthetisch")
    ap.add_argument("--seed", type=int, default=99, help="nur synthetisch")
    ap.add_argument("--aus", default=None, help="Vorgabe: runs/vergleich/<satz>.json")
    a = ap.parse_args()
    pack = load_pack("ch")
    sc = _scorer(argparse.Namespace(onnx=None, model=a.model, max_length=512), pack)

    if a.satz == "synthetisch":
        from mess_synthetisch import baue_faelle, nomenklatur_fehlt
        f = nomenklatur_fehlt(pack.get_injector().DIST)
        if f:
            raise SystemExit(f)
        cases, meta = baue_faelle(sc, pack, n=a.n, seed=a.seed, regeln=[],
                                  melde=lambda i, n: print(i, "/", n, flush=True))
        aus = [{"lang": m[0], "vorlage": m[1], "text": t, "gold": _spannen(g),
                "maschera": _spannen(p)} for (t, g, p), m in zip(cases, meta, strict=True)]
    else:
        aus = wiki() if a.satz == "wiki" else frei()
        for d in aus:
            d["maschera"] = _spannen(kette.vorhersage(d["text"], pack, sc, []))

    ziel = Path(a.aus) if a.aus else WURZEL / "runs" / "vergleich" / f"{a.satz}.json"
    ziel.parent.mkdir(parents=True, exist_ok=True)
    ziel.write_text(json.dumps(aus, ensure_ascii=False), encoding="utf-8")
    print(f"{ziel}: {len(aus)} Dokumente, {sum(len(d['gold']) for d in aus)} Personendaten")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
