"""Die Tabelle der Buchstabenpaare fuer die Texterkennung bauen.

    python3 tools/buchstabenpaare.py        # schreibt sie ins Pack

Ein Bild mit einem einzigen Namen liest Tesseract auch auf dem Kopf als
Buchstabenfolge («YAINNATIINA IWLNVHO» statt «CHANTAL VUILLEUMIER»). Welche Lage
stimmt, zeigt, wie ueblich ihre Buchstabenpaare sind. Gezaehlt werden Vornamen,
Nachnamen und Ortschaften (ohne die Haltezone der Tests) und die Woerter der
eigenen Dokumentation in vier Sprachen. In der Tabelle stehen nur Ziffern von 0
(kommt kaum vor) bis 9 (haeufig), eine Zeile je erstem Buchstaben.

Braucht die Nomenklaturen (`packs/ch/nomenclatures/build.py --fetch --build`).
"""
from __future__ import annotations

import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))

from core.dokumente.aufrecht import BUCHSTABEN, buchstabenpaare  # noqa: E402
from packs import load_pack  # noqa: E402

DOKUMENTE = ("README.de.md", "README.md", "docs/FICHE_TECHNIQUE.md",
             "docs/SCHEDA_TECNICA.md", "docs/DATENBLATT.md")
NAMEN = {"vornamen": 1.0, "nachnamen": 1.0, "ortschaften": 0.5}
WORT = re.compile(r"[^\W\d_]{2,}")


def tabelle() -> list[str]:
    injector = load_pack().get_injector()
    namen: Counter[str] = Counter()
    for liste, anteil in NAMEN.items():
        daten = json.loads((injector.DIST / f"{liste}.json").read_text(encoding="utf-8"))
        for x in daten["entries"]:
            if injector._in_haltezone(x["name"]):
                continue
            for wort in WORT.findall(x["name"]):
                for paar in buchstabenpaare(wort):
                    namen[paar] += anteil * math.log1p(x.get("weight", 1))
    texte = Counter(paar for d in DOKUMENTE
                    for wort in WORT.findall((WURZEL / d).read_text(encoding="utf-8"))
                    for paar in buchstabenpaare(wort))
    a, b = sum(namen.values()), sum(texte.values())
    zeilen = []
    for erster in BUCHSTABEN:
        wert = [0.6 * namen[erster + z] / a + 0.4 * texte[erster + z] / b + 2e-6
                for z in BUCHSTABEN]
        zeilen.append("".join(str(min(9, max(0, round(9 + 1.5 * math.log(w / sum(wert))))))
                              for w in wert))
    return zeilen


def main() -> int:
    datei = load_pack().PACK_DIR / "texterkennung.yaml"
    text = datei.read_text(encoding="utf-8")
    neu = re.sub(r"(?m)^paare: \|\n(?:  \d+\n)*",
                 "paare: |\n" + "".join(f"  {z}\n" for z in tabelle()), text)
    datei.write_text(neu, encoding="utf-8")
    print(f"{datei.name}: {len(BUCHSTABEN)} Zeilen")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
