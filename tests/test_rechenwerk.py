#!/usr/bin/env python3
"""Das Rechenwerk: Grafikkarte nur, wenn sie dasselbe rechnet und schneller ist.
Ohne Karte pruefbar: eine Attrappe steht fuer onnxruntime."""
from __future__ import annotations

import json
import os
import sys
import tempfile
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from core import rechenwerk
from core.rechenwerk import ANBIETER, CPU, SCHALTER, Rechenwerk

failures: list[str] = []


def check(gut: bool, text: str) -> None:
    if not gut:
        failures.append(text)
        print("   FEHL", text)


DML = "DmlExecutionProvider"


def welt(karte: str = "gut", da: tuple[str, ...] = (DML, CPU)) -> tuple[Any, list[Any]]:
    """`karte`: gut, langsam, falsch, nan, laedt_nicht, still_cpu, stirbt."""
    gebaut: list[Any] = []

    class Sitzung:
        def __init__(self, pfad: str, sess_options: Any = None, providers: Any = ()) -> None:
            erster = providers[0]
            self.name = erster if isinstance(erster, str) else erster[0]
            self.optionen, self.laeufe = sess_options, 0
            if self.name != CPU and karte == "laedt_nicht":
                raise RuntimeError("kein Treiber")
            gebaut.append(self)

        def get_providers(self) -> list[str]:
            return [CPU] if karte == "still_cpu" else [self.name, CPU]

        def run(self, _namen: Any, e: Any) -> list[Any]:
            self.laeufe += 1
            aus = np.stack([(e["input_ids"] * k % 7).astype(np.float32) for k in (1, 2, 3)], axis=-1)
            if self.name == CPU:
                time.sleep(0.004)
                return [aus]
            if karte == "langsam":
                time.sleep(0.004)
            if karte == "stirbt" and self.laeufe > 5:
                raise RuntimeError("Karte weg")
            if karte == "falsch" and e["input_ids"].shape[1] < 100:
                aus = aus[..., ::-1]
            if karte == "nan":
                aus = aus * np.nan
            return [aus]

    ort = SimpleNamespace(InferenceSession=Sitzung, SessionOptions=SimpleNamespace,
                          ExecutionMode=SimpleNamespace(ORT_SEQUENTIAL="folge"),
                          get_available_providers=lambda: list(da))
    return ort, gebaut


def bau(ort: Any, gesagt: list[str] | None = None) -> Rechenwerk:
    return Rechenwerk(ort, np, "x.onnx", 1, 2, 1000, (gesagt if gesagt is not None else []).append)


os.environ.pop(SCHALTER, None)
E1 = {"input_ids": np.arange(40, dtype=np.int64)[None], "attention_mask": np.ones((1, 40), np.int64)}

print("1. Die Grafikkarte rechnet nur, wenn sie taugt")
ort, gebaut = welt()
w = bau(ort)
check(w.anbieter == DML, f"gute Karte nicht genommen: {w.anbieter}")
check(gebaut[1].optionen.enable_mem_pattern is False and gebaut[1].optionen.execution_mode == "folge",
      "DirectML ohne die verlangten Einstellungen")
for art in ("langsam", "falsch", "nan", "laedt_nicht", "still_cpu"):
    gesagt: list[str] = []
    check(bau(welt(art)[0], gesagt).anbieter == CPU, f"Karte «{art}» wird genommen")
    check(art == "still_cpu" or len(gesagt) == 1, f"«{art}» ohne Grund: {gesagt}")
if not failures:
    print("   OK   gut genommen; langsam, falsch, NaN, ohne Treiber abgelehnt")

print("2. Faellt die Karte aus, rechnet der Prozessor dasselbe Fenster nach")
vor = len(failures)
ort, _ = welt("stirbt")
gesagt = []
w = bau(ort, gesagt)
check(w.anbieter == DML, "die Karte taugte beim Start")
soll = welt()[0].InferenceSession("x", providers=[CPU]).run(None, E1)[0]
for _ in range(6):
    check(bool((w.run(None, E1)[0] == soll).all()), "ein Fenster ging verloren oder ist anders")
check(w.anbieter == CPU and len(gesagt) == 1, f"kein Wechsel: {w.anbieter} {gesagt}")
if len(failures) == vor:
    print("   OK   kein Fenster verloren, danach Prozessor")

print("3. Abschalten, kein Netz, kein Pack ohne Karte")
vor = len(failures)
os.environ[SCHALTER] = "cpu"
check(bau(welt()[0]).anbieter == CPU, "MASCHERA_RECHENWERK=cpu gilt nicht")
del os.environ[SCHALTER]
ort, gebaut = welt(da=("AzureExecutionProvider", CPU))
check(bau(ort).anbieter == CPU and len(gebaut) == 1, "ein Anbieter im Netz wird gebraucht")
check(all("Azure" not in n for n, _ in ANBIETER), "Azure steht in der Liste")
if len(failures) == vor:
    print("   OK   Schalter gilt, Azure nie")

print("4. Der Prozessor rechnet mit fester Fadenzahl (seit 3.5.0)")
vor = len(failures)
with tempfile.TemporaryDirectory() as _o:
    for _i, _paar in enumerate(("0,2", "1,3", "0,2", "1,3")):
        _f = Path(_o) / f"cpu{_i}/topology/thread_siblings_list"
        _f.parent.mkdir(parents=True)
        _f.write_text(_paar + "\n")
    _alt = getattr(os, "sched_getaffinity", None)
    os.sched_getaffinity = lambda _pid: {0, 1, 2, 3}        # type: ignore[attr-defined]
    try:
        check(rechenwerk._kerne(Path(_o)) == 2, f"vier Faeden auf zwei Kernen: {rechenwerk._kerne(Path(_o))}")
        os.sched_getaffinity = lambda _pid: {0, 2}          # type: ignore[attr-defined]
        check(rechenwerk._kerne(Path(_o)) == 1, "ein zugeteilter Kern zaehlt als mehrere")
        check(rechenwerk._kerne(Path(_o) / "fehlt") == 0, "ohne /sys keine Null")
    finally:
        if _alt:
            os.sched_getaffinity = _alt                     # type: ignore[attr-defined]
        else:
            del os.sched_getaffinity                        # type: ignore[attr-defined]
_kerne = rechenwerk._kerne
for _soll in (6, 0):
    rechenwerk._kerne = lambda _n=_soll: _n                 # type: ignore[assignment]
    ort, gebaut = welt(da=(CPU,))
    bau(ort)
    check(getattr(gebaut[0].optionen, "intra_op_num_threads", 0) == _soll, f"Fadenzahl {_soll} nicht gesetzt")
rechenwerk._kerne = _kerne
if len(failures) == vor:
    print("   OK   ein Faden je zugeteiltem Kern, sonst entscheidet onnxruntime")

print("5. Die Auskunft nennt, wer rechnet und warum (seit 4.0.0)")
vor = len(failures)
for art, grund in (("gut", "uebernommen"), ("langsam", "nicht_schneller"), ("falsch", "rechnet_anders"),
                   ("nan", "rechnet_anders"), ("laedt_nicht", "kein_treiber"), ("still_cpu", "kein_treiber")):
    a = bau(welt(art)[0]).auskunft()
    check(a["grund"] == grund and a["grafikkarte"] == (art == "gut") and a["anbieter"] == "DirectML",
          f"Karte «{art}»: {a}")
    check(("ms_grafikkarte" in a and "ms_prozessor" in a) == (art in ("gut", "langsam")), f"«{art}»: Zeiten {a}")
    # Unendlich und NaN gibt es in JSON nicht, der Browser wiese die ganze Antwort ab.
    check("Infinity" not in json.dumps(a) and "NaN" not in json.dumps(a), f"«{art}»: kein gueltiges JSON: {a}")
    check("Treiber" not in str(a), f"der Text des Treibers steht in der Auskunft: {a}")
check(bau(welt("laedt_nicht")[0]).auskunft()["fehlerart"] == "RuntimeError", "die Art des Fehlers fehlt")
w = bau(welt("stirbt")[0])
for _ in range(6):
    w.run(None, E1)
a = w.auskunft()
check(a["grund"] == "ausgefallen" and not a["grafikkarte"] and a["fehlerart"] == "RuntimeError", f"Ausfall: {a}")
a = bau(welt(da=(CPU,))[0]).auskunft()
check(a["grund"] == "keine_im_paket" and a["anbieter"] is None and not a["grafikkarte"], f"Paket ohne Karte: {a}")
os.environ[SCHALTER] = "cpu"
check(bau(welt()[0]).auskunft()["grund"] == "abgeschaltet", "der Schalter steht nicht in der Auskunft")
del os.environ[SCHALTER]
if len(failures) == vor:
    print("   OK   sieben Gruende, Messwerte, kein Text eines Treibers")

print()
if failures:
    print(f"{len(failures)} Pruefung(en) fehlgeschlagen.")
    raise SystemExit(1)
print("Das Rechenwerk waehlt richtig.")
