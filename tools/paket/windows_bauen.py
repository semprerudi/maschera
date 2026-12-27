#!/usr/bin/env python3
"""Den Windows-Installer bauen — das Gegenstueck zu `appimage_bauen.fish`.

    .venv\\Scripts\\python.exe tools\\paket\\windows_bauen.py

Auf einer Windows-Maschine, im Projektstamm, in einer Umgebung aus
`sperre/windows.txt` und `sperre/pdf.txt` (siehe `tools/paket/WINDOWS.md`).
Das Modell kommt als ONNX FP32 aus dem Ordner, den `MASCHERA_ONNX` nennt;
er entsteht mit `tools/build_release.py --no-trim --no-quantize
--tabelle-halb` (im Workflow: Job `onnx-export`, streng gegen torch verglichen).

Ergebnis: `dist/MASCHERA-<fassung>-x64-setup.exe`.

Drei Schritte:

1. **Die Fassung** kommt aus `app/serve.py` — die einzige Quelle. Sie geht
   in den Namen des Installers und an Inno Setup.
2. **PyInstaller** friert nur `windows_start.py` ein. Der Quellcode liegt
   unveraendert als Daten daneben. Damit PyInstaller trotzdem jede
   Bibliothek einpackt, sammelt dieses Skript alle Importe aus dem
   Quellcode und schreibt sie nach `_importe.py` — eine Liste, die mit dem
   Code mitwaechst, statt von Hand nachgefuehrt zu werden.
3. **Inno Setup** schnuert daraus einen Installer, der ohne
   Administratorrechte in den Benutzerordner installiert.

**Signieren** (seit 3.0.0, S10), nur im Release-Lauf und erst NACH dem Bau,
damit der Bau das Zertifikat nie sieht:

    python tools/paket/windows_bauen.py --signieren

signiert `MASCHERA.exe` aus dem fertigen PyInstaller-Ordner mit dem
Certum-Zertifikat und schnuert den Installer neu, den Inno Setup dabei
selbst signiert (Installer und Deinstallierer). Erwartet `MASCHERA_SIGNTOOL`
und `MASCHERA_SIGNATUR` (Fingerabdruck), die `certum_anmelden.ps1` setzt.

Seit 2.10.0 (S12 Schritt 3) ohne torch und ohne transformers, wie AppImage,
Docker und beide Macs: das Modell rechnet mit onnxruntime. Liegt torch in
der Bauumgebung, bricht das Skript ab, sonst naehme PyInstaller es mit.

**Testpaket mit Grafikkarte** (fuer 4.0.0), nur auf Ansage:

    python tools/paket/windows_bauen.py --grafikkarte

baut in einer Umgebung aus `sperre/windows-grafikkarte.txt`, also mit
`onnxruntime-directml` statt `onnxruntime`. Eigener Name, eigene Kennung,
eigener Ordner: es steht neben einem normalen MASCHERA und ersetzt es nicht.
Ohne den Schalter entsteht das normale Paket.
"""
from __future__ import annotations

import ast
import importlib.metadata
import importlib.util
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent.parent
BAU = WURZEL / "dist" / "windows-bau"
MODELL = "ch-v83"

# Was der Quellcode zur Laufzeit liest — als Daten, unveraendert.
DATEN = ("app", "core", "packs")

# Module, die PyInstaller nicht mitnehmen darf. `kernels` zieht transformers
# seit 5.2x als Abhaengigkeit; es laedt Rechenkerne vom Hub nach (fuer
# MASCHERA unerwuenscht) und braucht Datendateien, die PyInstaller nicht
# einpackt: eingefroren brach der Start mit `Cannot load dependency data`
# ab (Release-Lauf 4.12.2026, Windows und Mac arm64). Ohne das Modul meldet
# transformers `is_kernels_available()` falsch und laeuft ohne.
AUSSCHLIESSEN = ("kernels",)
# Dazu, was die Laufzeit nie laedt, aus `ballast.txt` (seit 2.10.0): sympy und
# mpmath kommen mit onnxruntime, huggingface_hub und hf_xet mit tokenizers.
# Dieselbe Liste wie in AppImage und Docker; dort steht die Messung.
BALLAST = Path(__file__).with_name("ballast.txt")
# Aus `tools/` faehrt seit 2.7.0 nichts mehr mit: Dokumentleser,
# Mitschreiber und torch-Laeufer liegen in `core/` (Gesamtanalyse G1).
# Was nur zum Erzeugen und Messen da ist, steht in `draussen.txt` — der
# einen Quelle fuer alle Verpackungen.
DRAUSSEN = Path(__file__).with_name("draussen.txt")
# Was im Modellordner NICHT mitfaehrt: Zwischenstaende des Trainings und
# alles, was Pickle sein kann (`training_args.bin` ist eine). Die Dateien
# werden zur Laufzeit nicht gelesen (`core/modell.py`, `PFLICHT`), und eine
# Pickle-Datei in einem Paket kann beim Oeffnen Code ausfuehren. Dieselbe
# Liste steht in `.dockerignore` und `appimage_bauen.fish`;
# `tests/test_verpackung.py` Punkt 25 haelt die drei zusammen.
MODELL_DRAUSSEN = ("checkpoint-*", "*.bin", "*.pt", "*.pth", "*.pkl",
                   "*.ckpt", "*.pickle")


def draussen() -> list[str]:
    zeilen = [z.strip() for z in DRAUSSEN.read_text(encoding="utf-8")
              .splitlines()]
    liste = [z for z in zeilen if z and not z.startswith("#")]
    if not liste:
        raise SystemExit(f"{DRAUSSEN.name} ist leer — Abbruch statt "
                         "eines Pakets mit allem")
    return liste

# Die eigenen Module. Sie werden nicht eingefroren, sondern als Quellcode
# mitgeliefert; in der Importliste haben sie deshalb nichts zu suchen.
EIGENE = {"app", "core", "packs", "serve", "fenster", "_importe"}


def fassung() -> str:
    text = (WURZEL / "app" / "serve.py").read_text(encoding="utf-8")
    m = re.search(r'^VERSION = "([^"]+)"', text, re.M)
    if not m:
        raise SystemExit("keine VERSION in app/serve.py")
    return m.group(1)


def ballast_module() -> list[str]:
    """Die Modulnamen aus `ballast.txt` fuer `--exclude-module`."""
    zeilen = [z.strip() for z in BALLAST.read_text(encoding="utf-8").splitlines()]
    return [z.removesuffix(".py") for z in zeilen if z and not z.startswith("#")]


TORCH_FREMD = ("{0} liegt in der Bauumgebung. Seit 2.10.0 rechnet das Paket mit "
               "onnxruntime;\n  eine frische Umgebung aus den Sperrlisten nehmen.")


# Beide Pakete fuellen denselben Ordner `onnxruntime`: liegen zwei in der
# Umgebung, gewinnt das zuletzt installierte, und niemand sieht welches.
LAUFZEIT = "onnxruntime"
LAUFZEIT_GRAFIK = "onnxruntime-directml"
ONNX_FREMD = ("In der Bauumgebung liegt {0} statt genau {1}.\n"
              "  Eine frische Umgebung aus sperre/{2} nehmen.")
# Ohne diese Datei naehme Windows eine aeltere aus System32 oder keine.
DIRECTML = "DirectML.dll"


def laufzeit_pruefen(grafikkarte: bool, namen: list[str] | None = None) -> None:
    """Genau das eine onnxruntime, das zur Variante gehoert."""
    if namen is None:
        namen = [d.metadata["Name"] or "" for d in importlib.metadata.distributions()]
    da = sorted({n.lower().replace("_", "-") for n in namen
                 if n.lower().startswith("onnxruntime")})
    soll = LAUFZEIT_GRAFIK if grafikkarte else LAUFZEIT
    if da != [soll]:
        raise SystemExit(ONNX_FREMD.format(
            ", ".join(da) or "kein onnxruntime", soll,
            "windows-grafikkarte.txt" if grafikkarte else "windows.txt"))


def directml_pruefen(ordner: Path, grafikkarte: bool) -> None:
    """`DirectML.dll` liegt neben der Laufzeit, und nur im Testpaket."""
    gefunden = [p for p in ordner.rglob("*.dll") if p.name.lower() == DIRECTML.lower()]
    if not grafikkarte and gefunden:
        raise SystemExit(f"{DIRECTML} liegt in {ordner.name}: das ist das Testpaket "
                         "mit Grafikkarte, nicht das normale.")
    if grafikkarte and not any(p.parent.name == "capi" and p.parent.parent.name == "onnxruntime"
                               for p in gefunden):
        raise SystemExit(f"{DIRECTML} fehlt neben onnxruntime im Paket")


def onnx_quelle(grafikkarte: bool = False) -> Path:
    """Den Bau ohne torch vorbereiten und den ONNX-Ordner nennen.

    Ist torch oder transformers installiert, findet die Importliste es, und
    das Paket waere ein GB groesser. onnxruntime muss da sein.
    """
    for fremd in ("torch", "transformers"):
        if importlib.util.find_spec(fremd) is not None:
            raise SystemExit(TORCH_FREMD.format(fremd))
    laufzeit_pruefen(grafikkarte)
    import onnxruntime
    print(f"   onnxruntime {onnxruntime.__version__}")
    quelle = Path(os.environ.get("MASCHERA_ONNX", ""))
    if not (quelle / "model.onnx").is_file():
        raise SystemExit("MASCHERA_ONNX zeigt nicht auf einen Ordner mit "
                         "model.onnx (tools/build_release.py "
                         "--no-trim --no-quantize --tabelle-halb).")
    return quelle


def onnx_zusammenstellen(quelle: Path, ziel: Path) -> None:
    """Den ganzen ONNX-Ordner ohne Pickle nach `ziel`, dann gegen seine
    Pruefsummen.

    Der ganze Ordner, keine Auswahl: `pruefsummen.json` nennt jede Datei des
    Exports, und fehlt eine, startet das Paket nicht (`app/serve.py`). Bis
    2.10.0-test.4 nahm der Mac-Bau eine feste Liste ohne `pruefsummen.json`.
    Geprueft wird hier, damit der Bau abbricht und nicht der Start beim
    Anwender.
    """
    shutil.copytree(quelle, ziel, ignore=shutil.ignore_patterns(*MODELL_DRAUSSEN))
    sys.path.insert(0, str(WURZEL))
    from core import modell as _modell
    schaeden = _modell.pruefe_onnx_beim_start(ziel)
    if schaeden:
        raise SystemExit("Der ONNX-Ordner im Paket stimmt nicht mit seinen "
                         "Pruefsummen: " + "; ".join(schaeden))
    print(f"   ONNX {ziel.name}: {len(list(ziel.iterdir()))} Dateien, Pruefsummen ok")


def windows_pakete_pruefen() -> None:
    """`pystray` und `Pillow` bauen das Symbol im Infobereich. Fehlen sie,
    entstuende still ein Installer ohne — der Schalter stuende da und
    bewirkte nichts."""
    for name in ("pystray", "PIL"):
        if importlib.util.find_spec(name) is None:
            raise SystemExit(f"{name} fehlt: pip install pystray pillow")


def zusammenstellen(zwischen: Path) -> None:
    """Was der Anwender bekommt, in einen Zwischenstand — `--add-data`
    nimmt ein Verzeichnis ganz oder gar nicht. `tests/test_verpackung.py`
    Punkt 12 ruft das auf Linux auf und sieht nach, was darin liegt."""
    kein_cache = shutil.ignore_patterns("__pycache__", "*.pyc")
    for teil in DATEN:
        shutil.copytree(WURZEL / teil, zwischen / teil, ignore=kein_cache)
    for muster in draussen():
        for treffer in zwischen.glob(muster):
            if treffer.is_dir():
                shutil.rmtree(treffer)
            else:
                treffer.unlink()


def importe() -> list[str]:
    """Jeder Import aus dem Quellcode, der in dieser Umgebung aufloesbar ist."""
    # Ohne die Werkstattdateien aus `draussen.txt`: die kommen nicht ins
    # Paket, ihre Importe (onnxruntime aus dem Generator in packs/*/generators/) gehoeren nicht
    # in die Liste des Eingefrorenen (Gegenpruefung 28.11.2026).
    weg: set[Path] = set()
    for muster in draussen():
        for treffer in WURZEL.glob(muster):
            weg.update(treffer.rglob("*.py") if treffer.is_dir() else [treffer])
    dateien = [p for teil in ("app", "core", "packs")
               for p in (WURZEL / teil).rglob("*.py") if p not in weg]
    namen: set[str] = set()
    for datei in dateien:
        baum = ast.parse(datei.read_text(encoding="utf-8"))
        for k in ast.walk(baum):
            if isinstance(k, ast.Import):
                namen.update(a.name for a in k.names)
            elif isinstance(k, ast.ImportFrom) and k.level == 0 and k.module:
                namen.add(k.module)
    gefunden = []
    for name in sorted(namen):
        # `dienst_*` und `fenster_*` sind die Teile von `serve.py` und
        # `fenster.py` (seit 2.7.0), eigene Module.
        if name.split(".")[0] in EIGENE or name.startswith(("dienst_", "fenster_")):
            continue
        # Plattformfremdes (fcntl, gi, PyQt …) steht im Code hinter
        # Bedingungen und ist hier nicht installiert — dann nicht nennen.
        try:
            if importlib.util.find_spec(name) is None:
                continue
        except (ImportError, ValueError):
            continue
        gefunden.append(name)
    return gefunden


def iscc() -> Path:
    for ort in (Path(os.environ.get("LOCALAPPDATA", "")) / "Programs"
                / "Inno Setup 6" / "ISCC.exe",
                Path(os.environ.get("ProgramFiles(x86)", ""))
                / "Inno Setup 6" / "ISCC.exe",
                Path(os.environ.get("ProgramFiles", ""))
                / "Inno Setup 6" / "ISCC.exe"):
        if ort.is_file():
            return ort
    raise SystemExit("Inno Setup (ISCC.exe) nicht gefunden")


def drittlizenzen(aus: Path) -> None:
    """Lizenzen der Bibliotheken der Bauumgebung (seit 2.8.0, Ge26).

    Der Installer legt die Datei neben die eigenen Lizenzen
    (`maschera.iss`), das Mac-Paket nimmt sie als Daten mit.
    """
    subprocess.run([sys.executable, str(Path(__file__).with_name("drittlizenzen.py")),
                    "--aus", str(aus)], check=True)


ZEITSTEMPEL = "http://time.certum.pl"


def signtool_befehl() -> list[str]:
    """signtool mit dem Certum-Zertifikat, SHA-256 und Zeitstempel. Ohne
    Zeitstempel waere die Signatur mit dem Zertifikat abgelaufen."""
    werkzeug = os.environ.get("MASCHERA_SIGNTOOL", "")
    daumen = os.environ.get("MASCHERA_SIGNATUR", "")
    if not werkzeug or not daumen:
        raise SystemExit("MASCHERA_SIGNTOOL oder MASCHERA_SIGNATUR fehlt "
                         "(tools/paket/certum_anmelden.ps1)")
    return [werkzeug, "sign", "/fd", "SHA256", "/tr", ZEITSTEMPEL,
            "/td", "SHA256", "/sha1", daumen,
            "/d", "MASCHERA", "/du", "https://www.maschera.ch"]


def pruefen(datei: Path) -> None:
    """Signatur und Zeitstempel nachpruefen, nicht dem Rueckgabewert glauben."""
    subprocess.run([os.environ["MASCHERA_SIGNTOOL"], "verify", "/pa", "/tw",
                    str(datei)], check=True)


def installer_name(zahl: str, grafikkarte: bool = False) -> str:
    """Wie `OutputBaseFilename` in `maschera.iss`."""
    return f"MASCHERA-{zahl}-x64-{'grafikkarte-test-' if grafikkarte else ''}setup.exe"


def installer_bauen(zahl: str, signieren: bool, grafikkarte: bool = False) -> Path:
    ziel = WURZEL / "dist"
    befehl = [str(iscc()), f"/DFassung={zahl}",
              f"/DQuelle={BAU / 'dist' / 'MASCHERA'}", f"/O{ziel}"]
    if grafikkarte:
        befehl.append("/DGrafikkarte")
    if signieren:
        # `$q` setzt Inno als Anfuehrungszeichen, `$f` als Datei (schon in
        # Anfuehrungszeichen).
        teile = signtool_befehl()
        werkzeug = "$q" + teile[0] + "$q " + " ".join(
            f"$q{t}$q" if " " in t else t for t in teile[1:]) + " $f"
        befehl += ["/DSignieren", f"/Smaschera={werkzeug}"]
    befehl.append(str(Path(__file__).with_name("maschera.iss")))
    subprocess.run(befehl, check=True)
    installer = ziel / installer_name(zahl, grafikkarte)
    if not installer.is_file():
        raise SystemExit(f"{installer.name} ist nicht entstanden")
    return installer


def signieren() -> int:
    """Den fertigen Bau signieren und den Installer neu schnueren."""
    zahl = fassung()
    exe = BAU / "dist" / "MASCHERA" / "MASCHERA.exe"
    if not exe.is_file():
        raise SystemExit(f"{exe} fehlt: zuerst bauen")
    directml_pruefen(exe.parent, grafikkarte=False)
    subprocess.run([*signtool_befehl(), str(exe)], check=True)
    pruefen(exe)
    installer = installer_bauen(zahl, signieren=True)
    pruefen(installer)
    print(f"SIGNIERT: {exe.name}, {installer.name}")
    return 0


def main() -> int:
    if os.name != "nt":
        raise SystemExit("Dieses Skript baut unter Windows.")
    grafikkarte = "--grafikkarte" in sys.argv[1:]
    if "--signieren" in sys.argv[1:]:
        if grafikkarte:
            raise SystemExit("Das Testpaket mit Grafikkarte wird nicht signiert.")
        return signieren()
    zahl = fassung()
    print(f"MASCHERA {zahl}" + (" (Testpaket mit Grafikkarte)" if grafikkarte else ""))
    quelle = onnx_quelle(grafikkarte)
    windows_pakete_pruefen()

    if BAU.exists():
        shutil.rmtree(BAU)
    BAU.mkdir(parents=True)
    liste = importe()
    # Der Laeufer muss in der Liste stehen, sonst friert PyInstaller ein
    # Paket ein, das kein Modell rechnen kann.
    if "onnxruntime" not in liste:
        raise SystemExit("onnxruntime fehlt in der Importliste")
    (BAU / "_importe.py").write_text(
        "".join(f"import {n}\n" for n in liste), encoding="utf-8")
    print(f"   {len(liste)} Importe fuer die Analyse")
    shutil.copy2(Path(__file__).with_name("windows_start.py"),
                 BAU / "windows_start.py")

    zwischen = BAU / "maschera"
    zusammenstellen(zwischen)
    drittlizenzen(BAU / "lizenzen-dritter.txt")

    trenner = os.pathsep
    argumente = [
        str(BAU / "windows_start.py"), "--noconfirm", "--windowed",
        "--name", "MASCHERA",
        "--icon", str(WURZEL / "app" / "static" / "favicon.ico"),
        "--paths", str(BAU),
        "--distpath", str(BAU / "dist"),
        "--workpath", str(BAU / "arbeit"),
        "--specpath", str(BAU),
    ]
    for modul in (*AUSSCHLIESSEN, *ballast_module()):
        argumente += ["--exclude-module", modul]
    for teil in DATEN:
        argumente += ["--add-data",
                      f"{zwischen / teil}{trenner}maschera/{teil}"]
    # Unter `onnx/<name>`, wo `core/modell.suche_onnx` es findet.
    modell = BAU / "modell" / MODELL
    onnx_zusammenstellen(quelle, modell)
    argumente += ["--add-data",
                  f"{modell}{trenner}maschera/onnx/{MODELL}"]
    import PyInstaller.__main__
    PyInstaller.__main__.run(argumente)
    directml_pruefen(BAU / "dist" / "MASCHERA", grafikkarte)

    installer = installer_bauen(zahl, signieren=False, grafikkarte=grafikkarte)
    print(f"FERTIG: {installer}  "
          f"({installer.stat().st_size / 1e9:.2f} GB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
