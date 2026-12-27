#!/usr/bin/env python3
"""Grosse gemischte Dateien ganz durch den Dienst: sicher, heil und schnell genug (seit 3.5.0).

    python3 tools/mess_dateien.py                         gegen http://127.0.0.1:4141
    python3 tools/mess_dateien.py --ueber "docker exec -i maschera" --ablage ORDNER

Zwei Fragen, zwei Haltepunkte:

1. Steht ein erfundener Name noch irgendwo, oder ist eine Datei kaputt? Dann
   ist das Ergebnis immer rot. Dieselben Pruefungen laufen klein in
   `tests/test_mischdateien.py`, dort ohne Modell.
2. Ist ein Schritt mehr als `--grenze` Prozent langsamer als in der letzten
   Fassung auf demselben Rechner? Dann wird die Gruppe noch zweimal gemessen,
   und es zaehlt die kuerzeste Zeit. Bleibt es dabei, ist es rot.

`--ueber` nennt den Befehl, mit dem ein Programm im Container laeuft; gemessen
wird dann dort, ohne das Netz dazwischen. `--ablage` haelt je Fassung ein
Ergebnis fest. Verglichen wird mit dem letzten gruenen einer anderen Fassung.
"""
from __future__ import annotations

import argparse
import io
import json
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path
from typing import Any
from xml.etree import ElementTree

import numpy as np
import pymupdf

WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL / "tools"))
sys.path.insert(0, str(WURZEL))

from mischdateien import NEUTRAL, Datei, gruppen  # noqa: E402

from core.dokumente import lies_daten  # noqa: E402

SCHRITTE = {"lesen": "Einlesen", "maskieren": "Maskieren", "datei": "Datei bauen", "zurueck": "Zurueck"}
# Darunter entscheidet der Zufall, nicht das Programm.
_AB_SEKUNDEN = 1.0


def offene(text: str, geheim: set[str]) -> list[str]:
    """Welche der Werte im Text stehen, als ganze Woerter."""
    woerter = set(re.findall(r"[\w.@+-]*\w", text)) | set(re.findall(r"\w+", text))
    return sorted(w for w in geheim if (w in text if " " in w else w in woerter))


def _grau(seite: pymupdf.Page, r: tuple[float, ...]) -> np.ndarray:
    return _werte(seite.get_pixmap(clip=pymupdf.Rect(r), dpi=100, colorspace=pymupdf.csGRAY))


def _werte(p: pymupdf.Pixmap) -> np.ndarray:
    return np.frombuffer(p.samples, np.uint8).reshape(p.height, p.width).astype(np.int16)


# Ein schwarzer Fleck in einem Foto ohne Schrift ist kein Leck und keine kaputte
# Datei: aus Koernung liest die Texterkennung ab und zu «zug» oder «Rad». Wer das
# verwirft, verliert auch echte kurze Namen (11 von 63, gemessen 25.12.2026).
# Gezaehlt und gemeldet wird er, und zu viele davon sind rot.
FLECK = "Foto geschwaerzt"
_FLECKEN_BIS = 0.05


def zu_viele(flecken: int, fotos: int) -> bool:
    return flecken > max(1, _FLECKEN_BIS * fotos)


def fotozahl(d: Datei) -> int:
    if d.name.endswith(".pdf"):
        return len(d.fotos)
    return 0 if d.name.endswith(".txt") else len(_paket(d.daten)[1])


def pruefe_pdf(d: Datei, neu: bytes) -> list[str]:
    f = []
    with pymupdf.open("pdf", neu) as nachher, pymupdf.open("pdf", d.daten) as vorher:
        if len(nachher) != len(vorher):
            return [f"{len(nachher)} statt {len(vorher)} Seiten"]
        text = [s.get_text() for s in nachher]
        if auf := offene("\n".join(text), d.geheim):
            f.append(f"offen im Text: {auf[:5]} ({len(auf)})")
        for nr, r in d.schwarz:
            # Der Rahmen des Worts reicht ueber die Oberlaengen hinaus; gezaehlt wird,
            # wo Buchstaben stehen.
            hoch = (r[3] - r[1]) / 5
            innen = _grau(nachher[nr], (r[0], r[1] + hoch * 1.5, r[2], r[3] - hoch))
            if (dunkel := float((innen[1:-1, 1:-1] < 60).mean())) < 0.95:
                f.append(f"Seite {nr + 1}: Name im Bild nur zu {dunkel:.0%} gedeckt")
        for nr, r in d.fotos:
            if (weg := float(np.abs(_grau(nachher[nr], r) - _grau(vorher[nr], r)).mean())) > 6:
                f.append(f"{FLECK}: Seite {nr + 1} ({weg:.0f})")
        fehlt = [i + 1 for i, (a, b) in enumerate(zip(vorher, text, strict=True)) if NEUTRAL in a.get_text() and NEUTRAL not in b]
        if fehlt:
            f.append(f"gewoehnlicher Satz fehlt auf Seite {fehlt[:5]}")
    return f


def _paket(roh: bytes) -> tuple[str, dict[str, bytes], dict[str, int]]:
    """Aller Text eines Office-Pakets, seine Bilder und wie viel Aufbau es hat."""
    text, bilder, bau = [], {}, {"tbl": 0, "tr": 0, "row": 0, "pic": 0, "sld": 0}
    with zipfile.ZipFile(io.BytesIO(roh)) as z:
        if z.testzip():
            raise zipfile.BadZipFile("Pruefsumme")
        for n in z.namelist():
            inhalt = z.read(n)
            if "/media/" in n:
                bilder[n] = inhalt
            elif n.endswith((".xml", ".rels")):
                for e in ElementTree.fromstring(inhalt).iter():  # noqa: S314 (eigene Datei)
                    art = str(e.tag).rpartition("}")[2]
                    if art in bau:
                        bau[art] += 1
                    text += [e.text or "", *e.attrib.values()]
                    if art in ("p", "si", "c"):
                        text.append("\n")
    return " ".join(text), bilder, bau


def _abstand(a: bytes, b: bytes) -> float:
    """Wie verschieden zwei Bilder sind; unendlich, wenn eines nicht mehr
    dieselbe Groesse hat."""
    if a == b:
        return 0
    x, y = (_werte(pymupdf.Pixmap(pymupdf.csGRAY, pymupdf.Pixmap(v))) for v in (a, b))
    return float(np.abs(x - y).mean()) if x.shape == y.shape else float("inf")


def pruefe_office(d: Datei, neu: bytes, zurueck: bytes) -> list[str]:
    f = []
    _, bilder, bau = _paket(d.daten)
    for was, roh in (("maskiert", neu), ("zurueck", zurueck)):
        try:
            text, b, a = _paket(roh)
        except (zipfile.BadZipFile, ElementTree.ParseError) as e:
            f.append(f"{was}: Datei kaputt ({e})")
            continue
        if was == "maskiert" and (auf := offene(text, d.geheim)):
            f.append(f"offen in der Datei: {auf[:5]} ({len(auf)})")
        if b.keys() != bilder.keys():
            f.append(f"{was}: {len(b)} statt {len(bilder)} Bilder")
        else:
            weg = {n: _abstand(b[n], bilder[n]) for n in b}
            if kaputt := [n for n, w in weg.items() if w == float("inf")]:
                f.append(f"{was}: Bild hat eine andere Groesse: {kaputt[:3]}")
            if was == "maskiert":
                f += [f"{FLECK}: {n} ({w:.0f})" for n, w in weg.items() if 6 < w < float("inf")]
        if a != bau:
            f.append(f"{was}: Aufbau {a} statt {bau}")
    return f


def _ohne_bilder(roh: bytes) -> bytes:
    """Dasselbe Paket ohne Fotos: den Text der Bilder prueft `_abstand`,
    und jedes hier dreimal zu lesen, dauerte laenger als der ganze Rest."""
    if not roh.startswith(b"PK"):
        return roh
    puffer = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(roh)) as alt, zipfile.ZipFile(puffer, "w") as neu:
        for n in alt.namelist():
            if "/media/" not in n:
                neu.writestr(n, alt.read(n))
    return puffer.getvalue()


def pruefe(d: Datei, neu: bytes, zurueck: bytes, rest: str = "") -> list[str]:
    """Was an der maskierten und der zurueckgewandelten Datei nicht stimmt."""
    f = [f"nicht ersetzt laut Dienst: {rest[:120]}"] if rest else []
    if d.name.endswith(".pdf"):
        return f + pruefe_pdf(d, neu)
    if d.name.endswith(".txt"):
        if auf := offene(neu.decode(), d.geheim):
            f.append(f"offen in der Datei: {auf[:5]} ({len(auf)})")
    else:
        f += pruefe_office(d, neu, zurueck)
    try:
        vorher, maskiert, nachher = (lies_daten(_ohne_bilder(x), d.name)[0].text for x in (d.daten, neu, zurueck))
    except (Exception, SystemExit) as e:  # noqa: BLE001
        return [*f, f"nicht mehr lesbar: {type(e).__name__}"]
    if maskiert.count(NEUTRAL) != vorher.count(NEUTRAL):
        f.append(f"gewoehnlicher Satz {maskiert.count(NEUTRAL)} statt {vorher.count(NEUTRAL)} Mal")
    if nachher != vorher:
        f.append("nach dem Zurueckwandeln steht nicht derselbe Text")
    return f


def oeffnet(d: Datei, neu: bytes) -> str:
    """Geht die Datei in LibreOffice auf? Leer heisst ja (oder nicht installiert)."""
    if d.name.endswith((".pdf", ".txt")) or shutil.which("soffice") is None:
        return ""
    with tempfile.TemporaryDirectory() as o:
        (Path(o) / d.name).write_bytes(neu)
        subprocess.run(["soffice", "--headless", f"-env:UserInstallation=file://{o}/profil", "--convert-to", "pdf",
                        "--outdir", o, str(Path(o) / d.name)], capture_output=True, timeout=300, check=False)
        aus = Path(o) / (Path(d.name).stem + ".pdf")
        if not aus.is_file():
            return "geht in LibreOffice nicht auf"
        with pymupdf.open(aus) as p:
            return "" if len(p) else "ist in LibreOffice leer"


def langsamer(jetzt: dict[str, Any], vorher: dict[str, Any], grenze: float) -> list[str]:
    """Schritte, die gegen die letzte Fassung mehr als `grenze` Prozent verlieren."""
    aus = []
    for s, alt in vorher.get("zeiten", {}).items():
        neu = jetzt["zeiten"].get(s, 0.0)
        if neu > alt * (1 + grenze / 100) and neu - alt > _AB_SEKUNDEN:
            aus.append(f"{SCHRITTE[s]} {neu:.1f} s statt {alt:.1f} s")
    alt, neu = vorher.get("speicher", 0), jetzt.get("speicher", 0)
    if alt and neu > alt * (1 + grenze / 100):
        aus.append(f"Arbeitsspeicher {neu / 1e9:.1f} GB statt {alt / 1e9:.1f} GB")
    return aus


def letzte(ablage: Path, fassung: str) -> dict[str, Any]:
    """Das juengste gruene Ergebnis einer anderen Fassung."""
    alle = [json.loads(p.read_text(encoding="utf-8")) for p in ablage.glob("*.json")]
    alle = [e for e in alle if e["gruen"] and e["fassung"] != fassung]
    return max(alle, key=lambda e: e["wann"], default={})


def nachweis(ablage: Path, commit: str) -> bool:
    """Ein gruenes Ergebnis fuer genau diesen Commit?"""
    return any(e["gruen"] and commit and e["commit"] == commit
               for e in (json.loads(p.read_text(encoding="utf-8")) for p in ablage.glob("*.json")))


def messen(was: dict[str, list[Datei]], ueber: str, wirt: str, port: int) -> tuple[dict[str, Any], zipfile.ZipFile]:
    puffer = io.BytesIO()
    with zipfile.ZipFile(puffer, "w") as z:
        z.writestr("auftrag.json", json.dumps({"wirt": wirt, "port": port,
                                               # Ohne Container steht dort der ganze Rechner.
                                               "speicher": [] if ueber else ["/nicht/da"],
                                               "gruppen": {g: [d.name for d in l] for g, l in was.items()}}))
        for g, l in was.items():
            for d in l:
                z.writestr(f"{g}/{d.name}", d.daten)
    quelle = WURZEL / "tools" / "dateilauf.py"
    if ueber:
        # Der Quelltext reist als Teil der Eingabe mit, der Container braucht ihn nicht.
        with zipfile.ZipFile(puffer, "a") as z:
            z.write(quelle, "dateilauf.py")
        start = ('import io,sys,zipfile; b = sys.stdin.buffer.read(); m = {"__name__": "fern"}; '
                 'exec(zipfile.ZipFile(io.BytesIO(b)).read("dateilauf.py"), m); m["haupt"](b)')
        befehl = shlex.split(ueber)
        # ssh reicht den Rest als eine Zeile an die ferne Shell weiter.
        befehl += ["python", "-c", shlex.quote(start) if befehl[0] == "ssh" else start]
    else:
        befehl = [sys.executable, str(quelle)]
    lauf = subprocess.run(befehl, input=puffer.getvalue(), stdout=subprocess.PIPE, check=False)
    if lauf.returncode:
        raise SystemExit(f"⛔ Der Lauf brach ab (Rueckgabewert {lauf.returncode})")
    aus = zipfile.ZipFile(io.BytesIO(lauf.stdout))
    return json.loads(aus.read("bericht.json")), aus


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--wirt", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=4141)
    ap.add_argument("--ueber", default="", help="Befehl, der ein Programm im Container startet")
    ap.add_argument("--ablage", type=Path, help="Ordner mit einem Ergebnis je Fassung")
    ap.add_argument("--fassung", default="", help="gemessene Fassung, Vorgabe aus app/serve.py")
    ap.add_argument("--commit", default="")
    ap.add_argument("--grenze", type=float, default=30, help="so viele Prozent langsamer sind erlaubt")
    ap.add_argument("--klein", action="store_true", help="die kleinen Dateien, ohne Vergleich")
    ap.add_argument("--nachweis", action="store_true", help="nur nachsehen: gibt es ein gruenes Ergebnis fuer --commit?")
    ap.add_argument("--nur", default="", help="nur diese Gruppe")
    args = ap.parse_args()

    if args.nachweis:
        return 0 if nachweis(args.ablage, args.commit) else 1
    fassung = args.fassung or re.search(r'^VERSION = "([^"]+)"', (WURZEL / "app/serve.py").read_text(encoding="utf-8"),
                                        re.M).group(1)  # type: ignore[union-attr]
    beginn = time.perf_counter()
    was = {g: l for g, l in gruppen(not args.klein).items() if args.nur in ("", g)}
    print(f"Fassung {fassung}: {sum(map(len, was.values()))} Dateien, {sum(len(d.daten) for l in was.values() for d in l) / 1e6:.1f} MB")
    bericht, aus = messen(was, args.ueber, args.wirt, args.port)

    fehler: list[str] = []
    for g, l in was.items():
        if "fehler" in bericht[g]:
            fehler.append(f"{g}: {bericht[g]['fehler']}")
            continue
        for d in l:
            neu = aus.read(f"{g}/neu/{d.name}")
            fehler += [f"{g} {d.name}: {x}" for x in pruefe(d, neu, aus.read(f"{g}/zurueck/{d.name}"), bericht[g]["rest"][d.name])]
            if x := oeffnet(d, neu):
                fehler.append(f"{g} {d.name}: {x}")

    vergleich = letzte(args.ablage, fassung) if args.ablage and not args.klein else {}
    alt = vergleich.get("gruppen", {})
    flecken, fotos = [x for x in fehler if FLECK in x], sum(fotozahl(d) for l in was.values() for d in l)
    if not zu_viele(len(flecken), fotos):
        fehler = [x for x in fehler if FLECK not in x]
    traege = {g for g in was if "zeiten" in bericht[g] and langsamer(bericht[g], alt.get(g, {}), args.grenze)}
    for nr in (2, 3):
        if not traege:
            break
        print(f"Langsamer als {vergleich['fassung']}, Messung {nr}: {', '.join(sorted(traege))}")
        nochmal, _ = messen({g: was[g] for g in was if g in traege}, args.ueber, args.wirt, args.port)
        for g in list(traege):
            for s, t in nochmal[g].get("zeiten", {}).items():
                bericht[g]["zeiten"][s] = min(t, bericht[g]["zeiten"][s])
            bericht[g]["speicher"] = min(nochmal[g].get("speicher") or bericht[g]["speicher"], bericht[g]["speicher"])
            if not langsamer(bericht[g], alt.get(g, {}), args.grenze):
                traege.discard(g)
    fehler += [f"{g}: {x}" for g in sorted(traege) for x in langsamer(bericht[g], alt[g], args.grenze)]

    print(f"\n  {'':<12}" + "".join(f"{n:>14}" for n in SCHRITTE.values()) + f"{'Speicher':>12}")
    for g in was:
        b, a = bericht[g], alt.get(g, {})
        if "zeiten" in b:
            print(f"  {g:<12}" + "".join(f"{b['zeiten'].get(s, 0):>12.1f} s" for s in SCHRITTE) + f"{b['speicher'] / 1e9:>9.1f} GB")
            if a:
                print(f"  {'vorher':>12}" + "".join(f"{a['zeiten'].get(s, 0):>12.1f} s" for s in SCHRITTE) + f"{a['speicher'] / 1e9:>9.1f} GB")
    print(f"\nVerglichen mit {vergleich['fassung']}." if vergleich else "\nKein frueheres Ergebnis zum Vergleichen.")
    print(f"Gesamtdauer {(time.perf_counter() - beginn) / 60:.1f} Minuten.")
    if args.ablage and not args.klein and not args.nur:
        args.ablage.mkdir(parents=True, exist_ok=True)
        (args.ablage / f"{fassung}.json").write_text(json.dumps(
            {"fassung": fassung, "commit": args.commit, "wann": time.strftime("%Y-%m-%dT%H:%M:%S"), "gruen": not fehler,
             "fehler": fehler, "flecken": flecken, "fotos": fotos, "gruppen": {g: {k: b.get(k) for k in ("zeiten", "speicher")} for g, b in bericht.items()}},
            ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"Unnoetig geschwaerzte Fotos: {len(flecken)} von {fotos}.")
    for x in flecken:
        print(f"   {x}")
    for x in fehler:
        print(f"⛔ {x}")
    print("⛔ NICHT AUSLIEFERN" if fehler else "✅ Kein Name offen, alle Dateien heil, nichts langsamer.")
    return 1 if fehler else 0


if __name__ == "__main__":
    raise SystemExit(main())
