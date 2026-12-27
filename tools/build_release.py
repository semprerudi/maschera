#!/usr/bin/env python3
"""Vom trainierten Checkpoint zum auslieferbaren CPU-Modell (SPEC §12).

    python3 tools/build_release.py --checkpoint runs/ch-v83 --out release/ch-v83 --no-trim --verify

Drei Schritte:

  1. VOKABULAR BESCHNEIDEN  — ZURZEIT GESPERRT, `--no-trim` ist Pflicht.
     `kept_token_ids` landet in `pack.json` und wird von NIEMANDEM gelesen.
     Ohne Umbildung in `OnnxScorer` entstuende ein Modell, das laeuft und
     falsch liegt. Siehe die Sperre in `main()`.
     mmBERT nutzt den Gemma-2-Tokenizer mit 256'000 Token fuer 1833 Sprachen.
     Der Pack deckt vier ab; die Embedding-Matrix ist 64-70 % des Modells.
     Ein beschnittenes Vokabular machte einen Namen in fremder Schrift
     still unmaskierbar.

  2. NACH ONNX EXPORTIEREN
     Damit braucht der Anwender kein torch. onnxruntime + tokenizers sind
     zusammen ~60 MB statt ~2 GB.

  3. INT8-QUANTISIERUNG (dynamisch)
     Nochmals Faktor 4 kleiner und auf CPU schneller. Dynamisch, nicht
     statisch: kein Kalibrierdatensatz noetig. WIRD GEMESSEN, nicht
     angenommen — `--verify` laesst torch fp32, ONNX fp32 und ONNX int8
     gegen dieselben Haltezone-Dokumente laufen und stellt Micro-F1, Lecks
     und Uebermaskierungen nebeneinander.

Ergebnis in `out/`:
    model.onnx        INT8-quantisiert
    tokenizer.json
    pack.json         Labelvertrag, Hash, Basismodell
"""
from __future__ import annotations

import argparse, importlib, json, sys
from itertools import pairwise
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from packs import load_pack


def _groesse(pfad: Path) -> int:
    """Groesse eines ONNX-Modells MITSAMT externer Gewichte.

    `stat().st_size` allein misst nur den Graphen und meldete fuer ein
    681-MB-Modell «0 MB».
    """
    return sum(x.stat().st_size for x in pfad.parent.glob(pfad.name + "*"))


def collect_used_tokens(tokenizer, texts, extra_words, keep_top=8000):
    """Alle Token-IDs, die tatsaechlich gebraucht werden."""
    used = set()
    for t in texts:
        used.update(tokenizer(t)["input_ids"])
    for w in extra_words:
        for variant in (w, " " + w, w.lower(), w.upper()):
            used.update(tokenizer(variant, add_special_tokens=False)["input_ids"])
    # Sonderzeichen und die haeufigsten Token als Puffer: unbekannte Eingaben
    # sollen nicht komplett auf [UNK] fallen.
    used.update(tokenizer.all_special_ids)
    used.update(range(keep_top))
    return sorted(used)


def tabelle_halbieren(datei: Path) -> tuple[int, int]:
    """Die Wortschatz-Tabelle als fp16 ablegen, gerechnet wird weiter mit fp32.

    Die Tabelle ist zwei Drittel des Modells (256 000 x 768) und wird nur
    nachgeschlagen: `Gather`, dahinter steht jetzt ein `Cast` auf fp32. Kein
    anderes Gewicht aendert sich, das Modell wird rund 390 MB kleiner. Nur
    verlustfrei: die Werte muessen schon auf fp16 gerundet sein
    (`tools/tabelle_runden.py`), sonst wiche das Paket vom Gemessenen ab. Gibt die Groesse in Byte vorher und nachher zurueck.
    """
    import numpy as np
    import onnx
    from onnx import TensorProto, helper, numpy_helper

    vorher = _groesse(datei)
    graph_modell = onnx.load(str(datei))            # samt externer Gewichte
    g = graph_modell.graph
    tabelle = max(g.initializer, key=lambda w: int(np.prod(w.dims)))
    nutzer = [k for k in g.node if tabelle.name in k.input]
    if (len(nutzer) != 1 or nutzer[0].op_type != "Gather" or nutzer[0].input[0] != tabelle.name
            or tabelle.data_type != TensorProto.FLOAT):
        raise SystemExit("ABBRUCH: groesstes Gewicht ist keine reine Wortschatz-Tabelle: "
                         f"{tabelle.name}, {[k.op_type for k in nutzer]}")
    werte = numpy_helper.to_array(tabelle)
    halb = werte.astype(np.float16)
    if not np.array_equal(halb.astype(np.float32), werte):
        raise SystemExit("ABBRUCH: die Wortschatz-Tabelle passt nicht verlustfrei in fp16.\n"
                         "  Zuerst `tools/tabelle_runden.py`, dann messen, dann umwandeln.")
    tabelle.CopyFrom(numpy_helper.from_array(halb, tabelle.name))
    holen = nutzer[0]
    ergebnis = holen.output[0]
    holen.output[0] = ergebnis + "_fp16"
    # Was der Graph ueber Typen notiert hat, gilt fuer diese zwei nicht mehr.
    for liste in (g.value_info, g.input):
        for v in [v for v in liste if v.name in (tabelle.name, holen.output[0])]:
            liste.remove(v)
    g.node.insert(list(g.node).index(holen) + 1, helper.make_node(
        "Cast", [holen.output[0]], [ergebnis], to=TensorProto.FLOAT))
    for teil in datei.parent.glob(datei.name + "*"):
        teil.unlink()
    onnx.save(graph_modell, str(datei), save_as_external_data=True, all_tensors_to_one_file=True,
              location=datei.name + ".data")
    onnx.checker.check_model(str(datei))
    return vorher, _groesse(datei)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--checkpoint", required=True)
    ap.add_argument("--out", default="release/ch")
    ap.add_argument("--data", default=None,
                    help="dataset.jsonl, bestimmt das beschnittene Vokabular")
    from packs import aktiv
    ap.add_argument("--pack", default=aktiv())
    ap.add_argument("--no-trim", action="store_true")
    ap.add_argument("--no-quantize", action="store_true")
    ap.add_argument("--tabelle-halb", action="store_true",
                    help="Wortschatz-Tabelle als fp16, rund 390 MB kleiner")
    ap.add_argument("--verify", action="store_true",
                    help="Genauigkeit vor/nach Quantisierung vergleichen")
    ap.add_argument("--verify-n", type=int, default=200,
                    help="Dokumente fuer --verify (Vorgabe 200)")
    a = ap.parse_args()

    try:
        import torch
        from transformers import AutoModelForTokenClassification, AutoTokenizer
    except ImportError as exc:
        raise SystemExit(
            f"{exc}\n\nAuf der Trainingsmaschine:\n"
            "  pip install torch transformers onnx onnxruntime "
            "optimum[onnxruntime] --break-system-packages"
        )

    pack = load_pack(a.pack)
    ckpt, out = Path(a.checkpoint), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    tokenizer = AutoTokenizer.from_pretrained(ckpt)
    # Nur safetensors, kein stiller Rueckgriff auf eine Pickle-Datei (siehe
    # `TorchScorer` in `core/laeufer.py`).
    # `eager` (23.11.2026): kein Flash-Attention und kein Entpolstern im Graphen.
    # ModernBERT entpolstert nur unter Flash-Attention; mit eager bleibt der
    # Graph fuer jede Laenge und jedes Gerät derselbe, und onnxruntime braucht
    # keine Sonderoperatoren.
    model = AutoModelForTokenClassification.from_pretrained(
        ckpt, use_safetensors=True, attn_implementation="eager",
        # Wie core/laeufer.py: ohne die Angabe bricht transformers 5.26
        # ab, wenn das Paket `kernels` fehlt (Job onnx-export, 7.12.2026).
        use_kernels=False)
    before = sum(p.numel() for p in model.parameters())
    print(f"Checkpoint: {before/1e6:.0f}M Parameter, "
          f"Vokabular {model.config.vocab_size}")

    # Das Beschneiden ist gesperrt, bis `OnnxScorer` umbildet.
    #
    # `pack.json` traegt `kept_token_ids`, und NICHTS liest sie. Der
    # mitgelieferte Tokenizer hat 256 000 Eintraege, die beschnittene
    # Einbettungsmatrix rund 77 000 Zeilen. Weil `range(keep_top)` mitgenommen
    # wird, stimmen die IDs unter 8000 zufaellig — darueber zeigt jede Zerlegung
    # auf die falsche Zeile.
    #
    # Das Ergebnis waere kein Absturz, sondern ein Modell, das laeuft und
    # falsch liegt. Deshalb ABBRUCH statt Warnung.
    if not a.no_trim:
        raise SystemExit(
            "ABBRUCH: --no-trim ist zurzeit Pflicht.\n"
            "  Das beschnittene Vokabular braucht eine Umbildung der\n"
            "  Token-IDs in core/laeufer.py (OnnxScorer). Die gibt es\n"
            "  nicht — `kept_token_ids` wird geschrieben und nie gelesen.\n"
            "  Ohne sie entsteht ein Modell, das laeuft und falsch liegt.")

    kept_ids = None
    if False:
        texts = []
        if a.data:
            with open(a.data, encoding="utf-8") as fh:
                for line in fh:
                    o = json.loads(line)
                    if "text" in o:
                        texts.append(o["text"])
        words = []
        # Nicht glob("*.json") — `_fingerabdruck.json` hat kein `entries`. Die
        # Konvention steht in `nomenklaturdateien()`.
        nomenklaturdateien = importlib.import_module(
            f"packs.{a.pack}.nomenclatures.build").nomenklaturdateien
        dist = (Path(__file__).resolve().parent.parent
                / f"packs/{a.pack}/nomenclatures/dist")
        for datei in nomenklaturdateien(dist):
            for e in json.loads(datei.read_text(encoding="utf-8"))["entries"]:
                words.append(e["name"] if isinstance(e, dict) else e)
        print(f"  Vokabularbasis: {len(texts)} Texte, {len(words)} Nomenklatureintraege")
        kept_ids = collect_used_tokens(tokenizer, texts, words)
        print(f"  behalten: {len(kept_ids)} von {model.config.vocab_size} Token")

        emb = model.get_input_embeddings().weight.data
        model.resize_token_embeddings(len(kept_ids))
        model.get_input_embeddings().weight.data.copy_(emb[kept_ids])
        after = sum(p.numel() for p in model.parameters())
        print(f"  {before/1e6:.0f}M -> {after/1e6:.0f}M Parameter "
              f"({100*(1-after/before):.0f} % kleiner)")

    onnx_path = out / "model.onnx"
    # Das Ziel steht VOR dem Export fest und wird nie umbenannt.
    #
    # Der torch-Exporter legt die Gewichte EXTERN ab: neben `x.onnx` entsteht
    # `x.onnx.data`, und der Verweis darauf steckt als Zeichenkette IM Graphen.
    # Ein `rename()` der .onnx-Datei bricht ihn, ohne dass etwas meldet, und
    # laesst die .data-Datei als Waise zurueck.
    fp32_path = out / "model.fp32.onnx"
    ziel = fp32_path if not a.no_quantize else onnx_path
    print(f"\nONNX-Export -> {ziel}")
    model.eval()
    dummy = torch.ones(1, 16, dtype=torch.long)
    # opset 18, nicht 17.
    #
    # Der Exporter kann nur >= 18 und warnt selbst, die Rueckumwandlung koenne
    # scheitern. Sie scheitert: mit 17 entsteht ein Split-Knoten mit dem
    # Attribut `num_outputs` aus opset 18, und onnxruntime weist den Graphen ab
    # — `InvalidGraph`.
    torch.onnx.export(
        model, (dummy, torch.ones_like(dummy)), str(ziel),
        input_names=["input_ids", "attention_mask"], output_names=["logits"],
        dynamic_axes={k: {0: "batch", 1: "seq"} for k in
                      ("input_ids", "attention_mask", "logits")},
        opset_version=18,
    )
    print(f"  fp32: {_groesse(ziel)/1e6:.0f} MB")

    if a.tabelle_halb:
        gross, klein = tabelle_halbieren(ziel)
        print(f"  Wortschatz-Tabelle fp16: {klein/1e6:.0f} MB (vorher {gross/1e6:.0f} MB)")

    if not a.no_quantize:
        from onnxruntime.quantization import QuantType, quantize_dynamic
        vorher = _groesse(fp32_path)
        quantize_dynamic(str(fp32_path), str(onnx_path),
                         weight_type=QuantType.QInt8)
        print(f"  INT8: {_groesse(onnx_path)/1e6:.0f} MB "
              f"(vorher {vorher/1e6:.0f} MB)")

    tokenizer.save_pretrained(out)
    (out / "pack.json").write_text(json.dumps({
        "pack": a.pack,
        "label_hash": pack.get_label_hash(),
        "labels": list(pack.get_labels()),
        "trimmed_vocab": kept_ids is not None,
        "vocab_size": len(kept_ids) if kept_ids else model.config.vocab_size,
        "kept_token_ids": kept_ids,
        # Zwei Koepfe (seit 25.11.2026): ohne diese Zahl entschiede der
        # ONNX-Laeufer alle Labels in einer Softmax und verhielte sich anders
        # als der Torch-Laeufer mit demselben Modell.
        **({"kopf_alt": _kopf_alt} if (_kopf_alt := json.loads(
            (ckpt / "pack.json").read_text(encoding="utf-8")).get("kopf_alt"))
           else {}),
    }, ensure_ascii=False), encoding="utf-8")

    if a.verify:
        # Gemessen wird die KETTE, nicht die Logits: dieselben Faelle, dieselbe
        # Rechnung wie `mess_synthetisch.py` und `eval_documents.py`. Eine dritte
        # Zahl aus einem dritten Testset waere nicht vergleichbar.
        from core import user_rules, vorlieben
        from core.evaluate import evaluate
        from core.laeufer import OnnxScorer
        from evaluate_model import TorchScorer
        from mess_synthetisch import baue_faelle

        print(f"\n--verify: torch gegen INT8, {a.verify_n} Dokumente "
              "aus der Haltezone")
        regeln = user_rules.lade(None, pack)
        ohne = vorlieben.lade()
        zeilen = []
        # DREI Punkte, nicht zwei.
        #
        # torch fp32 direkt gegen ONNX int8 misst zwei Unterschiede auf einmal: die
        # Zahlendarstellung UND zwei getrennte Laeufer mit eigener Fensterung und
        # eigener Rueckbildung von Subwort auf Zeichen. Die quantisierte Fassung
        # kann dabei sogar besser herauskommen — was Quantisierung nicht leisten
        # kann.
        #
        #   torch fp32  ->  ONNX fp32   isoliert Export und Laeufer
        #   ONNX fp32   ->  ONNX int8   isoliert die Quantisierung
        punkte = [("torch fp32", TorchScorer(str(ckpt), 512))]
        if fp32_path.is_file():
            punkte.append(("ONNX fp32", OnnxScorer(str(out), 512,
                                                   datei=fp32_path.name)))
        punkte.append(("ONNX int8", OnnxScorer(str(out), 512)))
        for name, scorer in punkte:
            scorer.check_contract(pack)
            faelle, _ = baue_faelle(scorer, pack, n=a.verify_n,
                                    regeln=regeln)
            r = evaluate(faelle, pack, excluded=ohne)
            gold = sum(s.gold for s in r.per_tag.values())
            zeilen.append((name, r.micro_f1, len(r.leaked), len(r.over),
                           gold))

        print(f"\n  {'':<14}{'Micro-F1':>10}{'Lecks':>8}"
              f"{'Uebermask':>11}")
        for name, f1, lecks, over, _gold in zeilen:
            print(f"  {name:<14}{f1:>10.4f}{lecks:>8}{over:>11}")
        for a_, b_ in pairwise(zeilen):
            print(f"  {'  ' + a_[0] + ' -> ' + b_[0]:<14}"
                  f"{b_[1] - a_[1]:>+10.4f}{b_[2] - a_[2]:>+8}"
                  f"{b_[3] - a_[3]:>+11}")
        print(f"\n  {zeilen[0][4]} Goldspannen. "
              "Mehr Lecks nach der Quantisierung sind ein Rueckschritt,\n"
              "  mehr Uebermaskierungen sind es nicht — "
              "ein unterdruecktes Datum\n  ist billiger als eines zuviel.")

    # Die fp32-Fassung samt externer Gewichte raeumen — sonst blieben
    # Hunderte MB Waisen im Ausgabeverzeichnis.
    for teil in sorted(out.glob("model.fp32.onnx*")):
        teil.unlink()

    # Pruefsummen zuletzt, ueber das, was liegen bleibt: `app/serve.py`
    # startet ein ONNX-Modell nur mit ihnen (seit 2.10.0, S12).
    from core import modell as _modell
    _modell.schreibe_pruefsummen_onnx(out, herkunft=ckpt.name)

    print(f"\nFertig: {out}")
    print("Anwenderseitig genuegt:  pip install onnxruntime tokenizers")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
