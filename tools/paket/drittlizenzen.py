#!/usr/bin/env python3
"""Lizenzen der mitgelieferten Python-Bibliotheken in eine Datei schreiben.

    python tools/paket/drittlizenzen.py --aus lizenzen-dritter.txt
    python tools/paket/drittlizenzen.py --pfad usr/lib/python --aus …

Seit 2.8.0 (Gemini Ge26). BSD, MIT und Apache verlangen, dass ihr
Lizenztext jede weitergegebene Kopie begleitet. Bis dahin standen in den
Paketen nur die eigenen Lizenzen (`LICENSE`, `LICENSE-AGPL-3.0.txt`,
`LIZENZ.md`); die der Bibliotheken lagen allenfalls verstreut in
`*.dist-info`, und im eingefrorenen Windows- und Mac-Paket gar nicht.

Gelesen wird aus den installierten Metadaten der Bauumgebung, so wie sie
die Sperrlisten (`tools/paket/sperre/`) hinterlassen: je Paket Name,
Fassung, Lizenzangabe und jeder Lizenztext, den das Paket selbst
mitbringt (`License-File`). Die Schriften haben ihren Text daneben
(`app/static/schriften/OFL.txt`).

Ein Paket ohne jeden Lizenztext wird mit Namen gemeldet, aber nicht
erfunden: dort steht dann nur die Angabe aus den Metadaten.
"""
from __future__ import annotations

import argparse
import importlib.metadata as md
import sys
from pathlib import Path

# Werkzeuge, die nur bauen und nicht ins Paket gehen. PyInstaller fehlt
# hier mit Absicht: seine Laufzeit-Haken liegen im Paket (sbom_liste.py).
NUR_BAU = {"pip", "altgraph", "pefile", "macholib", "pywin32-ctypes",
           "pyinstaller-hooks-contrib"}


# Diese bringen ihren Text nicht in `*.dist-info` mit, sondern im Modulordner.
IM_ORDNER = {"onnxruntime": "onnxruntime/", "onnxruntime-directml": "onnxruntime/"}
# Was ein Rad an Fremdem mitbringt, ohne es in den Metadaten zu nennen.
BEIGELEGT = {"onnxruntime-directml": (
    "DirectML.dll (Microsoft.AI.DirectML 1.15.4) ist nicht quelloffen. Es gelten die\n"
    "Microsoft Software License Terms, nur fuer Windows und Xbox:\n"
    "https://www.nuget.org/packages/Microsoft.AI.DirectML/1.15.4/License")}


def _name(dist: md.Distribution) -> str:
    return (dist.metadata["Name"] or "").strip()


def lizenzangabe(dist: md.Distribution) -> str:
    """Die Lizenz, wie das Paket sie nennt: Ausdruck, Feld oder Klassifikator."""
    m = dist.metadata
    ausdruck = m.get("License-Expression")
    if ausdruck:
        return ausdruck.strip()
    feld = (m.get("License") or "").strip()
    if feld and "\n" not in feld and len(feld) < 120:
        return feld
    klassen = [k.split("::")[-1].strip() for k in m.get_all("Classifier") or []
               if k.startswith("License ::")]
    if klassen:
        return ", ".join(klassen)
    return feld.splitlines()[0][:120] if feld else "unbekannt"


def lizenztexte(dist: md.Distribution) -> list[tuple[str, str]]:
    """(Dateiname, Text) jeder Lizenzdatei, die das Paket mitbringt."""
    texte: list[tuple[str, str]] = []
    gesehen: set[str] = set()
    # Was in `*.dist-info` nach Lizenz aussieht; `License-File` nennt nicht
    # jedes Paket, und manche legen den Text nur unter `licenses/` ab.
    ordner = IM_ORDNER.get(_name(dist).lower())
    kandidaten = [f for f in (dist.files or [])
                  if (".dist-info/" in str(f).replace("\\", "/")
                      or (ordner and str(f.parent).replace("\\", "/") + "/" == ordner))
                  and any(w in f.name.upper() for w in ("LICEN", "COPYING", "NOTICE"))]
    for f in kandidaten:
        pfad = Path(str(dist.locate_file(f)))
        if not pfad.is_file() or str(pfad) in gesehen:
            continue
        gesehen.add(str(pfad))
        texte.append((f.name, pfad.read_text(encoding="utf-8", errors="replace").strip()))
    return texte


def schreiben(dists: list[md.Distribution], aus: Path) -> tuple[int, list[str]]:
    teile = [
        "MASCHERA: Lizenzen der mitgelieferten Python-Bibliotheken",
        "",
        "Erzeugt beim Bau von tools/paket/drittlizenzen.py aus den Metadaten der",
        "installierten Pakete. MASCHERA selbst steht unter MIT, die Pakete unter",
        "AGPL-3.0 (LIZENZ.md). Die Schriften: schriften/OFL.txt.",
        "",
    ]
    ohne_text: list[str] = []
    for dist in dists:
        teile += ["=" * 72, f"{_name(dist)} {dist.version}",
                  f"Lizenz: {lizenzangabe(dist)}", "=" * 72, ""]
        if dazu := BEIGELEGT.get(_name(dist).lower()):
            teile += [dazu, ""]
        texte = lizenztexte(dist)
        if not texte:
            ohne_text.append(_name(dist))
            teile += ["(Das Paket bringt keinen eigenen Lizenztext mit.)", ""]
        for datei, text in texte:
            teile += [f"--- {datei} ---", text, ""]
    aus.write_text("\n".join(teile) + "\n", encoding="utf-8")
    return len(dists), ohne_text


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--aus", type=Path, required=True)
    ap.add_argument("--pfad", type=Path, action="append",
                    help="nur Pakete unter diesem Ordner (z.B. --target der AppImage)")
    a = ap.parse_args(argv)
    quelle = (md.distributions(path=[str(p) for p in a.pfad]) if a.pfad
              else md.distributions())
    eindeutig: dict[str, md.Distribution] = {}
    for d in quelle:
        n = _name(d)
        if n and n.lower() not in NUR_BAU:
            eindeutig.setdefault(n.lower(), d)
    dists = sorted(eindeutig.values(), key=lambda d: _name(d).lower())
    if len(dists) < 10:
        print(f"HALT  nur {len(dists)} Pakete gefunden", file=sys.stderr)
        return 1
    zahl, ohne = schreiben(dists, a.aus)
    print(f"{zahl} Pakete -> {a.aus}"
          + (f"; ohne eigenen Lizenztext: {', '.join(ohne)}" if ohne else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
