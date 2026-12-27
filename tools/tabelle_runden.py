#!/usr/bin/env python3
"""Die Wortschatz-Tabelle eines Modells auf fp16-Werte runden.

    python3 tools/tabelle_runden.py runs/<modell> runs/<ziel>

Der letzte Schritt nach dem Training, VOR dem Messen. Danach legt
`build_release.py --tabelle-halb` die Tabelle verlustfrei als fp16 ab: das
Paket wird rund 390 MB kleiner und rechnet genau das, was gemessen wurde.
Der Zahlentyp in der Datei bleibt, nur die Werte aendern sich.
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

NAME = "embeddings.tok_embeddings.weight"


def main() -> int:
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    from safetensors import safe_open
    from safetensors.torch import save_file

    quelle, ziel = Path(sys.argv[1]), Path(sys.argv[2])
    if ziel.exists():
        raise SystemExit(f"ABBRUCH: {ziel} gibt es schon")
    with safe_open(str(quelle / "model.safetensors"), "pt") as datei:
        werte = {k: datei.get_tensor(k) for k in datei.keys()}
        angaben = datei.metadata()
    namen = [k for k in werte if k.endswith(NAME)]
    if len(namen) != 1:
        raise SystemExit(f"ABBRUCH: Wortschatz-Tabelle nicht eindeutig: {namen}")
    alt = werte[namen[0]]
    neu = alt.half().to(alt.dtype)
    if not neu.isfinite().all():
        raise SystemExit("ABBRUCH: ein Wert der Tabelle passt nicht in fp16")
    werte[namen[0]] = neu
    shutil.copytree(quelle, ziel, ignore=shutil.ignore_patterns("checkpoint*", "model.safetensors"))
    save_file(werte, str(ziel / "model.safetensors"), metadata=angaben)
    print(f"{ziel}: groesste Aenderung {float((neu - alt).abs().max()):.1e}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
