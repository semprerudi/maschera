#!/usr/bin/env python3
"""Das Modell-Manifest erzeugen — woher, wie gross, welche Pruefsumme.

    python3 tools/modell_manifest.py --pack ch --aus runs/ch-v74b \
        --repo semprerudi/maschera-ch-v74b

⚠️ **WARUM ES DIESES WERKZEUG GIBT.** Die Pruefsummen im Manifest sind das
Einzige, was zwischen «das Modell ist da» und «irgendetwas ist da» steht.
Sie von Hand einzutragen hiesse, sie einmal abzuschreiben und danach nie
wieder — und beim naechsten Modell stuenden die alten drin, waehrend das
neue geladen wird. Die Wache dagegen ist die Erzeugung selbst.

⚠️ **ES SCHREIBT NICHT, WAS ES NICHT GEMESSEN HAT.** Das Manifest entsteht
aus einem Verzeichnis, das dawar — nicht aus einer Angabe. Wer die Zahlen
zu einem Modell braucht, das er nicht hat, hat keine Zahlen.

⚠️ **UND ES SAGT NICHT, DASS ES STIMMT.** Gemessen wird das Verzeichnis
auf DIESER Maschine. Ob dieselben Bytes unter der angegebenen Adresse
liegen, weiss es nicht — das zeigt erst der erste Lauf von
`core.modell.hole()` gegen die echte Quelle. Der Hinweis am Ende sagt das,
damit niemand ein ungeprueftes Manifest fuer eine Zusage haelt.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))

from core.modell import (PFLICHT, PFLICHT_ONNX, PRUEFSUMMEN_ONNX,  # noqa: E402
                         _pruefsumme)

# Die Adresse, unter der Hugging Face eine Datei eines Repositoriums
# ausliefert. `{datei}` fuellt `core.modell.hole()` ein.
# ⚠️ Ein fester COMMIT, nicht `main` (Sicherheitspruefung 16.10.2026, E1).
# Die Pruefsummen sichern den Inhalt ohnehin; der Commit sichert, dass die
# Adresse immer DIESELBEN Dateien meint — auch wenn auf Hugging Face spaeter
# ein neues Modell unter `main` liegt. Dann bekaeme ein alter Bau sonst
# «Pruefsumme falsch» statt seines Modells. `tests/test_modell.py` Punkt 8.
VORLAGE = "https://huggingface.co/{repo}/resolve/{rev}/{{datei}}"


def main() -> int:
    ap = argparse.ArgumentParser(description="Modell-Manifest erzeugen.")
    from packs import aktiv
    ap.add_argument("--pack", default=aktiv())
    ap.add_argument("--aus", required=True,
                    help="Verzeichnis mit dem fertigen Modell")
    ap.add_argument("--repo", required=True,
                    help="z. B. benutzer/maschera-ch-v74b")
    ap.add_argument("--rev", required=True,
                    help="Commit auf Hugging Face, 40 Hexzeichen (nicht main)")
    ap.add_argument("--onnx", action="store_true",
                    help="nur den ONNX-Teil eintragen (seit 3.0.0, S12); --aus ist "
                         "dann ein Export von tools/build_release.py, der Rest des "
                         "Manifests bleibt")
    ap.add_argument("--unterordner", default="",
                    help="Ordner im Repositorium, z. B. onnx")
    ap.add_argument("--trocken", action="store_true",
                    help="nur anzeigen, nichts schreiben")
    args = ap.parse_args()

    if not __import__("re").fullmatch(r"[0-9a-f]{40}", args.rev):
        raise SystemExit(f"--rev {args.rev!r} ist kein Commit (40 Hexzeichen).")
    quelle = Path(args.aus).resolve()
    if not quelle.is_dir():
        raise SystemExit(f"{quelle} ist kein Verzeichnis.")

    if args.onnx:
        return onnx_teil(args, quelle)

    fehlend = [d for d in PFLICHT if not (quelle / d).is_file()]
    if fehlend:
        raise SystemExit(
            f"In {quelle} fehlen: {', '.join(fehlend)}\n"
            f"  Ein Manifest ueber ein unvollstaendiges Modell waere eine "
            f"Zusage ueber etwas, das es nicht gibt.")

    dateien = {}
    print(f"── {quelle.name}")
    for name in PFLICHT:
        pfad = quelle / name
        summe = _pruefsumme(pfad)
        gross = pfad.stat().st_size
        dateien[name] = {"bytes": gross, "sha256": summe}
        print(f"   {name:24} {gross / 1e6:9.1f} MB  {summe[:16]}…")

    manifest = {
        "name": quelle.name,
        "quelle": VORLAGE.format(repo=args.repo, rev=args.rev),
        "bytes": sum(d["bytes"] for d in dateien.values()),
        "dateien": dateien,
    }

    ziel = WURZEL / "packs" / args.pack / "modell.json"
    text = json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"
    if args.trocken:
        print(f"\n(trocken — {ziel} bleibt, wie es ist)")
        return 0
    ziel.write_text(text, encoding="utf-8")
    print(f"\n{ziel}")
    print(f"   {manifest['bytes'] / 1e9:.2f} GB, {len(dateien)} Datei(en)")
    print()
    print("⚠️ GEMESSEN WURDE DAS VERZEICHNIS AUF DIESER MASCHINE.")
    print("   Ob unter der angegebenen Adresse dieselben Bytes liegen, sagt")
    print("   dieses Manifest NICHT. Das zeigt erst der erste echte Lauf.")
    return 0


def onnx_teil(args: argparse.Namespace, quelle: Path) -> int:
    """Den `onnx`-Teil ins bestehende Manifest: jede Datei des Exports mit
    Groesse und Pruefsumme, ausser den Pruefsummen selbst. Holt ein Paket
    ohne torch (Flatpak, Arch), schreibt `core.modell.hole()` sie neu."""
    fehlend = [d for d in PFLICHT_ONNX if not (quelle / d).is_file()]
    if fehlend:
        raise SystemExit(f"In {quelle} fehlen: {', '.join(fehlend)}")
    ziel = WURZEL / "packs" / args.pack / "modell.json"
    manifest = json.loads(ziel.read_text(encoding="utf-8"))
    dateien = {}
    print(f"── {quelle.name} (ONNX)")
    for pfad in sorted(quelle.iterdir()):
        if not pfad.is_file() or pfad.name == PRUEFSUMMEN_ONNX:
            continue
        dateien[pfad.name] = {"bytes": pfad.stat().st_size,
                              "sha256": _pruefsumme(pfad)}
        print(f"   {pfad.name:24} {dateien[pfad.name]['bytes'] / 1e6:9.1f} MB")
    unter = args.unterordner.strip("/")
    vorlage = VORLAGE.format(repo=args.repo, rev=args.rev)
    if unter:
        vorlage = vorlage.replace("{datei}", unter + "/{datei}")
    manifest["onnx"] = {"quelle": vorlage,
                        "bytes": sum(d["bytes"] for d in dateien.values()),
                        "dateien": dateien}
    if args.trocken:
        print(f"\n(trocken — {ziel} bleibt, wie es ist)")
        return 0
    ziel.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
                    encoding="utf-8")
    print(f"\n{ziel}: ONNX-Teil, {manifest['onnx']['bytes'] / 1e9:.2f} GB")
    print("⚠️ Ob unter der Adresse dieselben Bytes liegen, zeigt erst der "
          "erste echte Lauf.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
