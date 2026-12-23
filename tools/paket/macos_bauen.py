#!/usr/bin/env python3
"""MASCHERA.app und .dmg bauen — das Gegenstueck zu `windows_bauen.py`.

    python3 tools/paket/macos_bauen.py

Auf einem Mac, im Projektstamm, in einer Umgebung aus den Sperrlisten
(`sperre/macos.txt` bzw. `sperre/macos-intel.txt`); das Modell kommt als
ONNX FP32 aus dem Ordner, den `MASCHERA_ONNX` nennt (siehe
`.github/workflows/pakete.yml`, Job `onnx-export`).

Ergebnis: `dist/MASCHERA-<fassung>-<arch>.dmg`, `<arch>` ist `arm64` oder
`x86_64` — das sind zwei Pakete (`MACOS.md` Abschnitt 2).

Beide rechnen seit 2.10.0 (S12 Schritt 3) mit onnxruntime 1.23.2 und
demselben Modell als ONNX FP32 unter `onnx/ch-v74b`, wie Windows, AppImage
und Docker. Sie unterscheiden sich im Minimum:

  arm64   ab macOS 14 (bis 2.9 rechnete es mit torch, dessen Raeder 14.0
          verlangten; das Minimum bleibt, bis es auf einem Mac 13
          gemessen ist)
  x86_64  ab macOS 13.4. onnxruntime 1.23.2 ist das letzte Rad fuer x86_64
          und verlangt 13.4.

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
# `macho_pruefen.py` lesen dieselbe Zahl; `tests/test_verpackung.py` haelt sie
# zusammen.
MINIMUM = {"arm64": "14.0", "x86_64": "13.4"}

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
    # Ohne torch und transformers, mit onnxruntime (dieselbe Pruefung wie
    # unter Windows).
    onnx_quelle = wb.onnx_quelle()

    if BAU.exists():
        shutil.rmtree(BAU)
    BAU.mkdir(parents=True)
    liste = wb.importe()
    if "onnxruntime" not in liste:
        raise SystemExit("onnxruntime fehlt in der Importliste")
    (BAU / "_importe.py").write_text(
        "".join(f"import {n}\n" for n in liste), encoding="utf-8")
    print(f"   {len(liste)} Importe fuer die Analyse")
    shutil.copy2(Path(__file__).with_name("windows_start.py"),
                 BAU / "windows_start.py")

    zwischen = BAU / "maschera"
    wb.zusammenstellen(zwischen)
    modell = BAU / "modell" / MODELL
    wb.onnx_zusammenstellen(onnx_quelle, modell)
    modell_ziel = f"maschera/onnx/{MODELL}"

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
    for modul in (*wb.AUSSCHLIESSEN, *wb.ballast_module()):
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
