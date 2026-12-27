#!/usr/bin/env python3
"""Das Windows-Testpaket mit Grafikkarte: DirectML drin, das normale Paket unveraendert.

Ohne Windows pruefbar: Listen, Rezept, Workflow und die Wachen im Bauskript."""
from __future__ import annotations

import importlib.util
import re
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import yaml

WURZEL = Path(__file__).resolve().parent.parent
PAKET = WURZEL / "tools" / "paket"
sys.path.insert(0, str(WURZEL))

failures: list[str] = []


def check(gut: bool, text: str) -> None:
    if not gut:
        failures.append(text)
        print("   FEHL", text)


def lade(name: str) -> Any:
    spec = importlib.util.spec_from_file_location("_" + name, PAKET / f"{name}.py")
    assert spec and spec.loader
    modul = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modul)
    return modul


def bricht_ab(aufruf: Any) -> bool:
    try:
        aufruf()
    except SystemExit:
        return True
    return False


wb = lade("windows_bauen")

print("1. Die Sperrliste ist die normale, nur mit DirectML statt onnxruntime")


def bloecke(name: str) -> dict[str, str]:
    text = re.sub(r"(?m)^#.*\n?", "", (PAKET / "sperre" / name).read_text(encoding="utf-8")).strip()
    return {b.split("==")[0]: b for b in re.split(r"\n(?=[a-z0-9])", text)}


vor = len(failures)
normal, grafik = bloecke("windows.txt"), bloecke("windows-grafikkarte.txt")
check("onnxruntime" in normal and "onnxruntime-directml" not in normal,
      "windows.txt: das normale Paket traegt nicht genau onnxruntime")
check("onnxruntime-directml" in grafik and "onnxruntime" not in grafik,
      "windows-grafikkarte.txt: nicht genau onnxruntime-directml")
anders = {k for k in normal.keys() | grafik.keys() if normal.get(k) != grafik.get(k)}
check(anders == {"onnxruntime", "onnxruntime-directml"}, f"die Listen unterscheiden sich auch in {sorted(anders)}")
if len(failures) == vor:
    print(f"   OK   {len(grafik)} Pakete, eines anders")

print("2. Der Bau nimmt genau das onnxruntime seiner Variante")
vor = len(failures)
BEIDE = ["numpy", "onnxruntime", "onnxruntime-directml"]
for namen, karte, gut in ((["numpy", "onnxruntime"], False, True), (["onnxruntime_directml"], True, True),
                          (["onnxruntime-directml"], False, False), (["onnxruntime"], True, False),
                          (["onnxruntime-gpu"], False, False), (BEIDE, False, False), (BEIDE, True, False),
                          (["numpy"], False, False), (["numpy"], True, False)):
    check(bricht_ab(lambda n=namen, k=karte: wb.laufzeit_pruefen(k, n)) != gut,
          f"laufzeit_pruefen(grafikkarte={karte}) bei {namen}: {'Abbruch' if gut else 'kein Abbruch'}")
with tempfile.TemporaryDirectory() as o:
    ordner = Path(o)
    check(bricht_ab(lambda: wb.directml_pruefen(ordner, True)), "Testpaket ohne DirectML.dll geht durch")
    (ordner / "DirectML.dll").touch()
    check(bricht_ab(lambda: wb.directml_pruefen(ordner, True)), "DirectML.dll am falschen Ort geht durch")
    ziel = ordner / "_internal" / "onnxruntime" / "capi"
    ziel.mkdir(parents=True)
    (ziel / "DirectML.dll").touch()
    check(not bricht_ab(lambda: wb.directml_pruefen(ordner, True)), "DirectML.dll neben onnxruntime wird abgewiesen")
    check(bricht_ab(lambda: wb.directml_pruefen(ordner, False)), "das normale Paket nimmt DirectML.dll mit")
quelle = (PAKET / "windows_bauen.py").read_text(encoding="utf-8")
haupt = quelle.split("def main()", 1)[1]
check("    laufzeit_pruefen(grafikkarte)\n" in quelle.split("def onnx_quelle(", 1)[1].split("\ndef ")[0]
      and "quelle = onnx_quelle(grafikkarte)" in haupt
      and haupt.index("PyInstaller.__main__.run") < haupt.index('directml_pruefen(BAU / "dist" / "MASCHERA", grafikkarte)')
      < haupt.index("installer_bauen("), "main() prueft die Laufzeit oder DirectML.dll nicht")
check("directml_pruefen(exe.parent, grafikkarte=False)" in quelle.split("def signieren()", 1)[1].split("def main()")[0],
      "ein Testpaket liesse sich als normales signieren")
if len(failures) == vor:
    print("   OK   zwei, fremde und fehlende Laufzeiten brechen ab; DirectML.dll nur im Testpaket")

print("3. Eigener Installer neben dem normalen")
vor = len(failures)


def rezept(grafikkarte: bool) -> dict[str, str]:
    """`maschera.iss`, soweit noetig vorverarbeitet: #ifdef, #define, {#Name}."""
    werte = {"Fassung": "9.8.7", "Quelle": "q", **({"Grafikkarte": ""} if grafikkarte else {})}
    an, zeilen = [True], []
    for z in (PAKET / "maschera.iss").read_text(encoding="utf-8").splitlines():
        t = z.strip()
        if m := re.match(r"#(ifn?def) (\w+)", t):
            an.append(an[-1] and ((m[2] in werte) == (m[1] == "ifdef")))
        elif t == "#else":
            an[-1] = an[-2] and not an[-1]
        elif t == "#endif":
            an.pop()
        elif an[-1] and (m := re.match(r'#define (\w+) "(.*)"', t)):
            werte[m[1]] = m[2]
        elif an[-1] and not t.startswith(";"):
            zeilen.append(re.sub(r"\{#(\w+)\}", lambda k: werte[k[1]], z))
    text = "\n".join(zeilen)
    aus = dict(re.findall(r"(?m)^(\w+)=(.*)$", text))
    aus.update({f"_{ort}": ziel for ort, ziel in re.findall(r'(?m)^Name: "\{auto(\w+)\}([^"]*)"', text)})
    aus["_start"] = " ".join(re.findall(r"\{cm:LaunchProgram,([^}]*)\}", text))
    return aus


n, g = rezept(False), rezept(True)
# Woertlich, was bis 3.5.0 im Rezept stand: eine andere Kennung hiesse fuer
# jeden Anwender eine zweite Installation statt eines Updates.
soll = {"AppId": "{{525570EC-5046-4E6B-B22F-10BCDF2732AE}", "AppName": "MASCHERA", "AppVerName": "MASCHERA 9.8.7",
        "DefaultDirName": "{autopf}\\MASCHERA", "DefaultGroupName": "MASCHERA",
        "OutputBaseFilename": "MASCHERA-9.8.7-x64-setup",
        "_programs": "\\MASCHERA", "_desktop": "\\MASCHERA", "_start": "MASCHERA"}
for k, v in soll.items():
    check(n.get(k) == v, f"normaler Installer: {k} ist {n.get(k)!r} statt {v!r}")
    check(g.get(k) not in (None, "", v), f"Testpaket: {k} wie im normalen Installer ({g.get(k)!r})")
check({k: v for k, v in n.items() if k not in soll} == {k: v for k, v in g.items() if k not in soll},
      "die Installer unterscheiden sich in mehr als Name, Ordner und Kennung")
for karte, r in ((False, n), (True, g)):
    check(wb.installer_name("9.8.7", karte) == r["OutputBaseFilename"] + ".exe",
          f"windows_bauen.py sucht {wb.installer_name('9.8.7', karte)}, Inno schreibt {r['OutputBaseFilename']}.exe")
check('if grafikkarte:\n        befehl.append("/DGrafikkarte")' in quelle, "windows_bauen.py sagt Inno die Variante nicht")
if len(failures) == vor:
    print("   OK   normal wie bisher; das Testpaket mit eigenem Namen, Ordner und eigener Kennung")

print("4. Auf GitHub nur auf Knopfdruck, nie im Release")
vor = len(failures)
flow = yaml.safe_load((WURZEL / ".github/workflows/pakete.yml").read_text(encoding="utf-8"))
ausloeser = flow.get("on", flow.get(True))      # YAML 1.1 liest `on` als wahr
schalter = ausloeser["workflow_dispatch"]["inputs"].get("grafikkarte", {})
check(schalter.get("type") == "boolean" and schalter.get("default") is False, "der Schalter ist nicht aus als Vorgabe")
check("grafikkarte" not in ausloeser["workflow_call"]["inputs"], "der Release-Lauf koennte das Testpaket bauen")
check("grafikkarte" not in (WURZEL / ".github/workflows/release.yml").read_text(encoding="utf-8").lower(),
      "release.yml kennt das Testpaket")
job = flow["jobs"].get("windows-grafikkarte", {})
laeufe = "\n".join(s.get("run", "") for s in job.get("steps", []))
check(job.get("if") == "${{ inputs.grafikkarte }}", "der Job laeuft ohne den Schalter")
check("environment" not in job and "secrets." not in str(job), "der Job sieht Geheimnisse")
for teil in ("sperre/windows-grafikkarte.txt", "windows_bauen.py --grafikkarte", "referenz_pruefen.py http",
             "r['anbieter'] == 'DirectML' and r['grund'] != 'keine_im_paket'",
             "grep -q '^onnxruntime-directml==' pakete-windows-grafikkarte.txt"):
    check(teil in laeufe, f"Job windows-grafikkarte: es fehlt «{teil}»")
normal_job = str(flow["jobs"]["windows"]).lower()
check("grafikkarte" not in normal_job and "directml" not in normal_job, "der normale Windows-Job kennt die Variante")
if len(failures) == vor:
    print("   OK   Schalter aus, eigener Job ohne Geheimnisse, der normale unberuehrt")

print("5. Lizenzen: MIT-Text aus dem Modulordner und die Bedingungen von DirectML")
vor = len(failures)
dl = lade("drittlizenzen")
with tempfile.TemporaryDirectory() as o:
    (Path(o) / "onnxruntime").mkdir()
    (Path(o) / "onnxruntime" / "LICENSE").write_text("ERFUNDENER MIT-TEXT", encoding="utf-8")
    dateien = [Path("onnxruntime/LICENSE"), Path("onnxruntime/capi/LICENSE")]
    for name, mit, directml in (("onnxruntime-directml", True, True), ("onnxruntime", True, False), ("anderes", False, False)):
        dist = SimpleNamespace(metadata={"Name": name, "License-Expression": "MIT"}, version="1", files=dateien,
                               locate_file=lambda f, o=o: Path(o) / f)
        dl.schreiben([dist], Path(o) / "aus.txt")
        text = (Path(o) / "aus.txt").read_text(encoding="utf-8")
        check(("ERFUNDENER MIT-TEXT" in text) == mit and ("Microsoft.AI.DirectML" in text) == directml,
              f"drittlizenzen bei {name}: Lizenztext oder Bedingungen von DirectML stimmen nicht")
if len(failures) == vor:
    print("   OK   der MIT-Text steht in jedem Paket, DirectML nur im Testpaket")

print("6. Die Testanleitung erklaert jeden Grund, den das Programm nennen kann")
vor = len(failures)
menue = (WURZEL / "app/static/js/menue.js").read_text(encoding="utf-8")
saetze = dict(re.findall(r'^  (\w+): "([^"]+)",$', menue.split("const RECHNET_GRUND = {", 1)[1].split("};", 1)[0], re.M))
werk = (WURZEL / "core/rechenwerk.py").read_text(encoding="utf-8")
gruende = set(re.findall(r'self\.grund(?:, self\.fehlerart)? = "(\w+)"', werk))
check(len(gruende) == 7 and gruende == set(saetze), f"Gruende ohne Satz oder Satz ohne Grund: {sorted(gruende ^ set(saetze))}")
liste = (PAKET / "GRAFIKKARTE-TESTLISTE.md").read_text(encoding="utf-8")
for k, satz in saetze.items():
    check(k == "abgeschaltet" or satz in liste, f"GRAFIKKARTE-TESTLISTE.md erklaert «{satz}» nicht")
check(g["AppName"] in liste and "MASCHERA_RECHENWERK" in liste, "die Anleitung nennt das Programm oder den Notweg nicht")
if len(failures) == vor:
    print(f"   OK   {len(gruende)} Gruende, jeder mit Satz")

print()
if failures:
    print(f"{len(failures)} Pruefung(en) fehlgeschlagen.")
    raise SystemExit(1)
print("Das Testpaket mit Grafikkarte ist vorbereitet, das normale unveraendert.")
