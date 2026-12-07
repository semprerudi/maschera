#!/usr/bin/env python3
"""MASCHERA.app und .dmg bauen — das Gegenstueck zu `windows_bauen.py`.

    python3 tools/paket/macos_bauen.py

Auf einem Mac, im Projektstamm, in einer Umgebung mit
`requirements-paket.txt`, `pywebview` und `pyinstaller`; das Modell liegt
unter `runs/ch-v71f` (oder wird vorher geholt, siehe `.github/workflows/`).

Ergebnis: `dist/MASCHERA-<fassung>-<arch>.dmg`, `<arch>` ist `arm64` oder
`x86_64` — das sind zwei Pakete (`MACOS.md` Abschnitt 2).

Seit dem 23.11.2026 unterscheiden sie sich im Laeufer:

  arm64   torch, Modell unter `runs/ch-v71f`, ab macOS 14 (die torch-Raeder
          verlangen 14.0, gemessen am 23.11.2026)
  x86_64  onnxruntime 1.23.2, dasselbe Modell als ONNX FP32 unter
          `onnx/ch-v71f`, ab macOS 13.4. Fuer x86_64 gibt es kein torch mehr
          (letztes Rad 2.2.2, nur bis Python 3.12), und onnxruntime liefert
          ab 1.24 nur noch arm64. Den Ordner nennt `MASCHERA_ONNX`, er
          entsteht mit `tools/build_release.py --no-trim --no-quantize`.

Das Minimum steht als `LSMinimumSystemVersion` in der Info.plist (macOS
meldet dann einen zu alten Mac, statt dass die App wortlos nicht startet),
und `macho_pruefen.py` haelt fest, dass keine Datei im Buendel mehr verlangt.

⚠️ **Dieser Bau ist neu und auf einem Mac noch nicht gemessen.** Er teilt
alles Teilbare mit `windows_bauen.py` — dieselben Listen (`DATEN`,
`draussen.txt`), dieselbe Zusammenstellung, dieselbe
Importliste, dieselbe Pickle-Sperre im Modellordner —, damit die zwei
Verpackungen nicht auseinanderlaufen. Was nur hier steht: PyInstaller als
`.app` statt als Ordner und `hdiutil` statt Inno Setup. Die drei Punkte in
`MACOS.md` Abschnitt 6 («Zu messen») sind damit nicht beantwortet.

Unsigniert: `MACOS.md` Abschnitt 7 beschreibt, was Gatekeeper dazu sagt.
"""
from __future__ import annotations

import importlib.util
import os
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path

# Die gemeinsamen Teile kommen aus dem Windows-Bau — nicht abgeschrieben,
# denn eine zweite Liste bliebe beim naechsten Aendern zurueck.
_spec = importlib.util.spec_from_file_location(
    "_windows_bauen", Path(__file__).with_name("windows_bauen.py"))
wb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(wb)

WURZEL = wb.WURZEL
BAU = WURZEL / "dist" / "macos-bau"
MODELL = wb.MODELL

# Das macOS-Minimum je Architektur. `MACOSX_DEPLOYMENT_TARGET` im Workflow und
# `macho_pruefen.py` lesen dieselbe Zahl; `tests/test_fenster.py` haelt sie
# zusammen.
MINIMUM = {"arm64": "14.0", "x86_64": "13.4"}

# Was vom ONNX-Ordner ins Paket geht. `model.onnx*`, weil der Exporter grosse
# Gewichte neben den Graphen legt (`model.onnx.data`) und der Verweis darauf
# im Graphen steht.
ONNX_DATEIEN = ("model.onnx*", "tokenizer.json", "tokenizer_config.json",
                "pack.json")


# Die Vorlage fuer das Symbol: 1024 Pixel, die Maske auf abgerundeter Flaeche
# wie ein macOS-Symbol. Erzeugt mit `fish tools/paket/macos_symbol_bauen.fish`.
SYMBOL_PNG = Path(__file__).with_name("macos-symbol-1024.png")


def symbol_bauen(ziel: Path) -> Path:
    """Aus der Vorlage ein `.icns` machen — mit den Bordmitteln von macOS.

    ⚠️ Ohne `--icon` zeigt macOS das allgemeine Symbol einer App (beim
    ersten Test sah es aus wie eine Diskette). PyInstaller will fuer macOS
    ein `.icns`; `sips` und `iconutil` gehoeren zu macOS und brauchen keine
    zusaetzliche Bibliothek.
    """
    satz = ziel / "MASCHERA.iconset"
    satz.mkdir(parents=True)
    for kante in (16, 32, 128, 256, 512):
        for faktor in (1, 2):
            px = kante * faktor
            name = f"icon_{kante}x{kante}{'@2x' if faktor == 2 else ''}.png"
            subprocess.run(["sips", "-z", str(px), str(px), str(SYMBOL_PNG),
                            "--out", str(satz / name)],
                           check=True, capture_output=True)
    icns = ziel / "MASCHERA.icns"
    subprocess.run(["iconutil", "-c", "icns", str(satz), "-o", str(icns)],
                   check=True)
    return icns


def minimum_eintragen(app: Path, minimum: str) -> None:
    """`LSMinimumSystemVersion` setzen und das Buendel neu ad hoc signieren.

    PyInstaller signiert das Buendel ad hoc und schreibt kein Minimum. Eine
    geaenderte Info.plist bricht diese Signatur, und auf Apple Silicon startet
    ein Programm mit gebrochener Signatur nicht. Deshalb danach `codesign
    --force` mit der Ad-hoc-Identitaet `-` und eine strenge Pruefung; das ist
    keine Signatur eines Entwicklerkontos (MACOS.md Abschnitt 7 gilt weiter).
    """
    import plistlib
    plist = app / "Contents" / "Info.plist"
    daten = plistlib.loads(plist.read_bytes())
    daten["LSMinimumSystemVersion"] = minimum
    plist.write_bytes(plistlib.dumps(daten))
    subprocess.run(["codesign", "--force", "--deep", "--sign", "-", str(app)],
                   check=True)
    subprocess.run(["codesign", "--verify", "--deep", "--strict", str(app)],
                   check=True)
    print(f"   LSMinimumSystemVersion {minimum}, ad hoc neu signiert")


def main() -> int:
    if sys.platform != "darwin":
        raise SystemExit("Dieses Skript baut unter macOS.")
    zahl = wb.fassung()
    arch = platform.machine()
    print(f"MASCHERA {zahl} ({arch})")
    if arch not in MINIMUM:
        raise SystemExit(f"Unbekannte Architektur: {arch}")
    onnx_quelle = None
    if arch == "x86_64":
        # Ohne torch. Ist es doch installiert, wuerde PyInstaller es mitnehmen
        # (die Importliste findet es), und das Paket waere 1 GB groesser.
        if importlib.util.find_spec("torch") is not None:
            raise SystemExit("x86_64 baut ohne torch: es ist installiert.")
        import onnxruntime
        print(f"   onnxruntime {onnxruntime.__version__}")
        onnx_quelle = Path(os.environ.get("MASCHERA_ONNX", ""))
        if not (onnx_quelle / "model.onnx").is_file():
            raise SystemExit("MASCHERA_ONNX zeigt nicht auf einen Ordner mit "
                             "model.onnx (tools/build_release.py "
                             "--no-trim --no-quantize).")
    else:
        # Anders als unter Windows gibt es hier keine CUDA-Rader: PyPI liefert
        # fuer macOS nur die CPU-Fassung, ohne den Zusatz `+cpu`. Die Fassung
        # wird gemeldet, nicht verlangt.
        import torch
        print(f"   torch {torch.__version__}")
        if not (WURZEL / "runs" / MODELL / "model.safetensors").is_file():
            raise SystemExit(f"Das Modell fehlt unter runs/{MODELL}.")

    if BAU.exists():
        shutil.rmtree(BAU)
    BAU.mkdir(parents=True)
    liste = wb.importe()
    # Die torch-Fassung (arm64) ohne onnxruntime, wie unter Windows; nur das
    # Intel-Paket rechnet damit (Entscheid 28.11.2026).
    if arch == "arm64" and "onnxruntime" in liste:
        raise SystemExit(wb.ONNX_FREMD)
    (BAU / "_importe.py").write_text(
        "".join(f"import {n}\n" for n in liste), encoding="utf-8")
    print(f"   {len(liste)} Importe fuer die Analyse")
    shutil.copy2(Path(__file__).with_name("windows_start.py"),
                 BAU / "windows_start.py")

    zwischen = BAU / "maschera"
    wb.zusammenstellen(zwischen)
    modell = BAU / "modell" / MODELL
    if onnx_quelle is not None:
        modell.mkdir(parents=True)
        for muster in ONNX_DATEIEN:
            for datei in onnx_quelle.glob(muster):
                shutil.copy2(datei, modell / datei.name)
        modell_ziel = f"maschera/onnx/{MODELL}"
    else:
        wb.modell_zusammenstellen(modell)
        modell_ziel = f"maschera/runs/{MODELL}"

    symbol = symbol_bauen(BAU)
    trenner = os.pathsep
    argumente = [
        str(BAU / "windows_start.py"), "--noconfirm", "--windowed",
        "--name", "MASCHERA",
        "--osx-bundle-identifier", "ch.maschera.Maschera",
        "--icon", str(symbol),
        "--paths", str(BAU),
        "--distpath", str(BAU / "dist"),
        "--workpath", str(BAU / "arbeit"),
        "--specpath", str(BAU),
    ]
    for modul in wb.AUSSCHLIESSEN:
        argumente += ["--exclude-module", modul]
    for teil in wb.DATEN:
        argumente += ["--add-data",
                      f"{zwischen / teil}{trenner}maschera/{teil}"]
    argumente += ["--add-data", f"{modell}{trenner}{modell_ziel}"]
    # Die Lizenztexte fahren mit wie in allen anderen Paketen; das Paket steht
    # unter AGPL-3.0 (LIZENZ.md). Bis 2.5.0 fehlten sie (Gegenpruefung 28.11.2026).
    for lizenz in ("LICENSE", "LICENSE-AGPL-3.0.txt", "LIZENZ.md"):
        argumente += ["--add-data", f"{WURZEL / lizenz}{trenner}lizenzen"]
    # Dazu die Lizenzen der Bibliotheken (seit 2.8.0, Ge26).
    wb.drittlizenzen(BAU / "lizenzen-dritter.txt")
    argumente += ["--add-data", f"{BAU / 'lizenzen-dritter.txt'}{trenner}lizenzen"]
    import PyInstaller.__main__
    PyInstaller.__main__.run(argumente)

    app = BAU / "dist" / "MASCHERA.app"
    if not app.is_dir():
        raise SystemExit("MASCHERA.app ist nicht entstanden")
    minimum_eintragen(app, MINIMUM[arch])
    ziel = WURZEL / "dist"
    ziel.mkdir(exist_ok=True)
    dmg = ziel / f"MASCHERA-{zahl}-{arch}.dmg"
    dmg.unlink(missing_ok=True)
    # `hdiutil` ist Teil von macOS — kein zusaetzliches Werkzeug noetig.
    #
    # ⚠️ Bis zu drei Versuche. Beim Release 2.2.3 (28.10.2026) brach es auf
    # dem GitHub-Rechner mit «create failed - Resource busy» ab, nachdem der
    # Bau selbst durchgelaufen war: ein Systemdienst hielt das Abbild kurz
    # fest. Ein bekanntes Verhalten der macOS-Rechner von GitHub, kein
    # Fehler im Bau; ein zweiter Versuch nach einer Pause geht durch.
    for versuch in range(1, 4):
        lauf = subprocess.run(["hdiutil", "create", "-volname", "MASCHERA",
                               "-srcfolder", str(app), "-ov", "-format", "UDZO",
                               str(dmg)])
        if lauf.returncode == 0:
            break
        if versuch == 3:
            raise SystemExit(f"hdiutil scheiterte dreimal (zuletzt {lauf.returncode})")
        print(f"   hdiutil scheiterte ({lauf.returncode}), neuer Versuch in 20 s")
        dmg.unlink(missing_ok=True)
        time.sleep(20)
    print(f"FERTIG: {dmg}  ({dmg.stat().st_size / 1e9:.2f} GB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
