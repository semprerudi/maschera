#!/usr/bin/env python3
"""Trainiertes Modell auswerten (SPEC §4, §11).

    python3 tools/evaluate_model.py --model runs/ch-v71f --data eval.jsonl
    python3 tools/evaluate_model.py --model runs/ch-v71f --data eval.jsonl --show 5

Misst die **Leckrate** — den gewichteten Anteil der Personendaten, die
unmaskiert ans Frontier-Modell durchgehen. Micro-F1 steht daneben, ist aber
nicht die Zielgroesse: ein Modell mit F1 0.98 kann untauglich sein, wenn die
fehlenden zwei Prozent AHV-Nummern sind.

Ausgewertet wird die VOLLE Kette: Modell plus Regex plus Pruefsummen-Override,
also das, was der Anwender tatsaechlich bekommt — nicht die nackte
Modellleistung. Mit --no-rules laesst sich der Modellanteil isolieren.

**Was diese Zahl NICHT sagt:** Der Auswertungssatz stammt aus denselben
Vorlagen wie das Training, nur mit anderem Zufallsstartwert. Er misst, ob das
Modell ueber WERTE verallgemeinert — nicht ueber Dokumentarten. Ein Dokument,
dessen Satzbau in keiner Vorlage vorkommt, ist damit nicht geprueft. Dafuer
braucht es das Dokument-Testset aus echten Unterlagen (SPEC §11).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.evaluate import evaluate, format_report
from core import user_rules
from core.inference import merge
from core.masking import Span, mask
from packs import load_pack


# Der torch-Laeufer liegt seit 2.7.0 in `core/inference.py`, neben dem
# ONNX-Laeufer: der Dienst importiert ihn von dort, nicht aus `tools/`
# (Gesamtanalyse 1.12.2026, G1). Hier nur weitergereicht fuer die Werkzeuge.
from core.inference import TorchScorer

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--data", required=True)
    from packs import aktiv
    ap.add_argument("--pack", default=aktiv())
    ap.add_argument("--regeln", default=None,
                    help="eigene Regeln, Vorgabe ~/.config/maschera/regeln.yaml")
    ap.add_argument("--limit", type=int, default=0, help="0 = alle")
    ap.add_argument("--max-length", type=int, default=512)
    ap.add_argument("--no-rules", action="store_true",
                    help="nur das Modell, ohne Regex und Pruefsummen")
    ap.add_argument("--show", type=int, default=0,
                    help="so viele maskierte Beispiele ausgeben")
    args = ap.parse_args()

    pack = load_pack(args.pack)
    # Dieselbe Kette messen, die im Betrieb laeuft — inklusive Benutzerregeln.
    regeln = user_rules.lade(args.regeln, pack)
    if regeln:
        print(f"Eigene Regeln ({len(regeln)}): "
              + ", ".join(r.bezeichnung for r in regeln))

    rows = []
    with open(args.data, encoding="utf-8") as fh:
        for line in fh:
            obj = json.loads(line)
            if "_meta" in obj:
                if obj["_meta"].get("label_hash") not in (None, pack.get_label_hash()):
                    raise SystemExit(
                        "ABBRUCH: Labelvertrag des Datensatzes passt nicht zum Pack."
                    )
                continue
            rows.append(obj)
    if args.limit:
        rows = rows[:args.limit]

    print(f"Modell laden: {args.model}")
    scorer = TorchScorer(args.model, args.max_length)
    scorer.check_contract(pack)
    print(f"Geraet: {scorer.device}, {len(rows)} Beispiele\n")

    cases = []
    for i, row in enumerate(rows):
        if i and i % 200 == 0:
            print(f"  {i}/{len(rows)} …")
        text = row["text"]
        gold = [Span(s["tag"], s["start"], s["end"]) for s in row["spans"]]
        model_spans = scorer.score(text)
        if args.no_rules:
            thresholds = pack.get_thresholds()
            pred = [
                Span(s.tag, s.start, s.end, source="model")
                for s in model_spans
                if s.score >= thresholds.get(s.tag, 0.0)
            ]
        else:
            pred, _ = merge(text, model_spans, pack,
                        user_spans=user_rules.erkenne(text, regeln))
        cases.append((text, gold, pred))

    report = evaluate(cases, pack)
    print()
    print("Kette:", "nur Modell" if args.no_rules else "Modell + Regex + Pruefsummen")
    print(format_report(report, top=10))

    for text, _gold, pred in cases[:args.show]:
        print("\n" + "-" * 68)
        print(mask(text, pred, pack).text)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
