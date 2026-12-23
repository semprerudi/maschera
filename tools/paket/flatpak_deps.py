#!/usr/bin/env python3
"""Aus einem pip-Aufloesungsbericht das Flatpak-Modul mit den Raedern bauen.

    set T (mktemp -d)
    grep -oE '^[A-Za-z0-9_.-]+==[^ ]+' tools/paket/sperre/linux-appimage.txt \\
        tools/paket/sperre/pdf.txt | cut -d: -f2 > $T/vorgabe.txt
    cp tools/paket/requirements-flatpak.txt requirements-pdf.txt $T/
    flatpak --filesystem=$T --user --devel --share=network \\
        --command=pip3 run org.kde.Sdk//6.11 \\
        install --dry-run --ignore-installed --report $T/pip-report.json \\
        -r $T/requirements-flatpak.txt -c $T/vorgabe.txt
    flatpak --filesystem=$T --user --devel --share=network \\
        --command=pip3 run org.kde.Sdk//6.11 \\
        install --dry-run --ignore-installed --no-deps \\
        --report $T/pip-report-pdf.json -r $T/requirements-pdf.txt \\
        -c $T/vorgabe.txt
    python3 tools/paket/flatpak_deps.py $T/pip-report.json $T/pip-report-pdf.json

Aus dem Projektstamm, in fish. Die Listen werden in einen eigenen Ordner
KOPIERT: der Sandkasten sah den Projektordner auch mit `--filesystem` nicht,
und pip meldete nur «Datei nicht gefunden» (17.12.2026).

Die Vorgabe (`-c`) kommt aus den Sperrlisten der AppImage: das Flatpak traegt
dieselben Fassungen wie die anderen Linux-Pakete (seit 2.9.0, O8-G4). Ohne sie
loeste es frei auf und blieb stehen, wo es zuletzt aufgeloest wurde
(transformers 5.21, als alle anderen 5.26 trugen). `test_verpackung` Punkt 46
vergleicht jedes gemeinsame Paket.

Das torch-Rad kommt EINZELN vom CPU-Index und geht als Datei in die
Aufloesung; alles andere nur von PyPI. Ein Zusatzindex in
`requirements-flatpak.txt` haette fuer jedes Paket gegolten (Dependency
Confusion, Kopf von `requirements-paket.txt`). Im Bericht steht fuer torch
deshalb eine `file://`-Adresse; `_rad_beim_index()` setzt die Adresse beim
CPU-Index ein und nimmt die Summe aus der Datei selbst.

Warum nicht `flatpak-pip-generator`: der uebliche Weg holt Adresse und
Pruefsumme ueber `https://pypi.org/pypi/<name>/<version>/json` — und
`torch/2.14.0+cpu` gibt es dort nicht (404 fuer die CPU-Fassung, 200 fuer
`torch/2.14.0`). Ein Rad von `download.pytorch.org` ist fuer ihn
unsichtbar.

MASCHERA braucht aber genau dieses Rad: die CUDA-Fassung waere ueber 2 GB
schwerer, und im Sandkasten ist keine Grafikkarte.

`--report` schreibt fuer jedes aufgeloeste Paket Adresse UND Pruefsumme.
Dieses Werkzeug uebersetzt das nur.

ES WIRD GEMESSEN, NICHT GETIPPT. Kein Name, keine Fassung und keine Summe
steht in dieser Datei.
"""
from __future__ import annotations

import hashlib
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

HIER = Path(__file__).resolve().parent
ZIEL = HIER / "flatpak-python-deps.json"

# Was transformers mitzieht, MASCHERA aber nicht braucht: `kernels` laedt
# Rechenkerne aus dem Netz nach und fehlt aus demselben Grund in Docker,
# AppImage, Windows und macOS (AUSSCHLIESSEN in windows_bauen.py, test_verpackung
# Punkt 42). Bis transformers 5.21 zog es niemand; seit 5.26 schon.
WEGLASSEN = frozenset({"kernels"})


def _von_pypi(name: str, fassung: str) -> tuple[str, str] | None:
    """Adresse und Summe desselben Pakets bei PyPI — oder None.

    Der PyTorch-Index fuehrt Kopien fremder Pakete (etwa `Jinja2`,
    `MarkupSafe`) und liefert dort KEINE Pruefsumme mit. Ein Flatpak baut
    ohne Netz und braucht fuer jedes Rad eine Summe.
    """
    netz = f"https://pypi.org/pypi/{name}/{fassung}/json"
    try:
        with urllib.request.urlopen(netz, timeout=30) as a:
            daten = json.loads(a.read().decode("utf-8"))
    except Exception:  # noqa: BLE001, ohne Antwort von PyPI kein Rad, der Aufrufer meldet es
        return None
    # Ein Rad ohne Einschraenkung auf die Fassung von Python, sonst der
    # Quelltext. `py3-none-any` zuerst — das trifft die reinen
    # Python-Pakete, um die es hier geht.
    for bevorzugt in ("py3-none-any.whl", ".whl", ".tar.gz"):
        for d in daten.get("urls", []):
            if d["filename"].endswith(bevorzugt) and d["digests"].get("sha256"):
                return d["url"], d["digests"]["sha256"]
    return None


CPU_INDEX = "https://download.pytorch.org/whl/cpu/"


def _rad_beim_index(netz: str) -> tuple[str, str]:
    """Ein lokales Rad (`file://`, das torch-Rad vom CPU-Index) auf seine
    Adresse beim CPU-Index abbilden. Die Summe kommt aus der Datei selbst;
    die Adresse ist die, auf die der Index weiterleitet, damit zwei Laeufe
    dieselbe Datei ergeben."""
    pfad = Path(urllib.parse.unquote(urllib.parse.urlparse(netz).path))
    h = hashlib.sha256()
    with pfad.open("rb") as f:
        for stueck in iter(lambda: f.read(1 << 20), b""):
            h.update(stueck)
    adresse = CPU_INDEX + urllib.parse.quote(pfad.name)
    with urllib.request.urlopen(
            urllib.request.Request(adresse, method="HEAD"), timeout=60) as a:
        adresse = a.geturl()
    return adresse, h.hexdigest()


def _selbst_hashen(netz: str) -> str:
    """Notnagel: das Rad holen und die Summe aus den Bytes nehmen."""
    h = hashlib.sha256()
    with urllib.request.urlopen(netz, timeout=300) as a:
        for stueck in iter(lambda: a.read(1 << 20), b""):
            h.update(stueck)
    return h.hexdigest()


def main(*berichte: Path) -> int:
    # Mehrere Berichte: der zweite kommt aus `requirements-pdf.txt`, aufgeloest
    # mit `--no-deps` (PyMuPDF ohne die Zusatzpakete mit onnxruntime, EN-033).
    daten = {"install": []}
    for bericht in berichte:
        daten["install"] += json.loads(
            bericht.read_text(encoding="utf-8"))["install"]
    quellen: list[dict] = []
    nachgeholt: list[str] = []
    gehasht: list[str] = []

    daten["install"] = [e for e in daten["install"]
                        if e["metadata"]["name"].lower() not in WEGLASSEN]
    for eintrag in daten["install"]:
        name = eintrag["metadata"]["name"]
        fassung = eintrag["metadata"]["version"]
        holen = eintrag["download_info"]
        netz = holen["url"]
        summe = holen.get("archive_info", {}).get("hashes", {}).get("sha256")

        if netz.startswith("file://"):
            netz, summe = _rad_beim_index(netz)
        elif not summe:
            ersatz = _von_pypi(name, fassung)
            if ersatz:
                netz, summe = ersatz
                nachgeholt.append(f"{name} {fassung}")
            else:
                summe = _selbst_hashen(netz)
                gehasht.append(f"{name} {fassung}")

        # Der Name muss entziffert werden: Flatpak legt die Datei unter dem Namen
        # aus der ADRESSE ab, und dort steht das Plus als `%2B`. pip liest aus
        # `torch-2.14.0%2Bcpu-…whl` keine Fassung und meldet «No matching
        # distribution found for torch».
        datei = urllib.parse.unquote(netz.rsplit("/", 1)[-1])
        quelle = {"type": "file", "url": netz, "sha256": summe}
        if datei != netz.rsplit("/", 1)[-1]:
            quelle["dest-filename"] = datei
        quellen.append(quelle)

    # ⚠️ Sortiert nach Adresse, damit zwei Laeufe dieselbe Datei ergeben.
    # Sonst raschelt jeder Lauf durch `git diff`, und niemand sieht mehr,
    # WAS sich geaendert hat.
    quellen.sort(key=lambda q: q["url"])

    modul = {
        "name": "python-deps",
        "buildsystem": "simple",
        "build-commands": [
            # `--no-index` ist der Kern: gebaut wird aus den Dateien, die
            # Flatpak vorher geprueft hat, und aus keiner anderen Quelle.
            # `--no-deps`: die Liste ist schon vollstaendig aufgeloest. Ohne
            # das wollte pip fuer PyMuPDF die Zusatzpakete mit onnxruntime
            # nachholen, die bewusst fehlen (EN-033, seit 2.5.1).
            "pip3 install --no-index --no-deps --find-links=. --prefix=${FLATPAK_DEST} "
            + " ".join(sorted(
                e["metadata"]["name"] for e in daten["install"])),
        ],
        "sources": quellen,
    }
    ZIEL.write_text(json.dumps(modul, indent=4) + "\n", encoding="utf-8")

    print(f"{ZIEL.name}: {len(quellen)} Raeder")
    if nachgeholt:
        print(f"  Summe bei PyPI nachgeholt: {', '.join(nachgeholt)}")
    if gehasht:
        print(f"  ⚠ selbst gehasht (PyPI kannte es nicht): "
              f"{', '.join(gehasht)}")

    # ⚠️ Seit 3.0.0 OHNE torch (S12). Bis 2.x stand hier die Wache fuer die
    # CPU-Fassung von torch; jetzt die umgekehrte: kommt torch oder
    # transformers ueber eine Abhaengigkeit zurueck, waeren das wieder
    # ueber 800 MB fuer nichts, und das Modell rechnete trotzdem ONNX.
    namen = {e["metadata"]["name"].lower() for e in daten["install"]}
    zurueck = sorted(namen & {"torch", "transformers"})
    if zurueck:
        print(f"\n⚠⚠ {', '.join(zurueck)} in der Aufloesung. Das Flatpak rechnet\n"
              "   mit onnxruntime; wer zieht es nach?")
        return 1
    if "onnxruntime" not in namen:
        print("\n⚠⚠ onnxruntime fehlt in der Aufloesung.")
        return 1
    return 0


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(f"Aufruf: {Path(sys.argv[0]).name} <pip-report.json> "
                         f"[<pip-report-pdf.json>]")
    raise SystemExit(main(*(Path(a) for a in sys.argv[1:])))
