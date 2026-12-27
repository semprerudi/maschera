"""Womit das Modell rechnet: Grafikkarte, wenn sie da ist und stimmt, sonst CPU.

Eine Grafikkarte darf MASCHERA schneller machen, nie
ungenauer: bevor sie gebraucht wird, rechnet sie dieselbe Probe wie der
Prozessor. Weicht ein Label ab, ist sie nicht schneller oder wirft der Treiber
einen Fehler, bleibt es beim Prozessor, ohne Rueckfrage. Faellt sie spaeter
aus (Treiber neu gestartet, Speicher voll), rechnet der Prozessor das Fenster
nach und bleibt danach zustaendig.

`MASCHERA_RECHENWERK=cpu` schaltet die Grafikkarte ab.
"""
from __future__ import annotations

import os
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

# In dieser Reihenfolge. Was das Paket nicht mitbringt, meldet onnxruntime
# nicht als vorhanden. Der Azure-Anbieter steht absichtlich nicht hier: er
# rechnet im Netz.
ANBIETER: tuple[tuple[str, dict[str, str]], ...] = (
    ("CUDAExecutionProvider", {}),
    ("DmlExecutionProvider", {}),
    ("CoreMLExecutionProvider", {"ModelFormat": "MLProgram"}),
)
CPU = "CPUExecutionProvider"
SCHALTER = "MASCHERA_RECHENWERK"

# Ein volles Fenster und ein kurzes: beide Formen kommen vor.
PROBE_LAENGEN = (512, 37)
# Unter dieser Beschleunigung lohnt sich der Wechsel nicht (eingebaute Grafik).
MINDESTENS_SCHNELLER = 1.5
# So weit duerfen die Wahrscheinlichkeiten auseinander liegen; die Schwellen
# der Tags stehen auf zwei Stellen.
HOECHSTENS_DANEBEN = 0.005

Eingabe = dict[str, Any]


def _optionen(ort: Any, anbieter: str) -> Any:
    o = ort.SessionOptions()
    if anbieter == "DmlExecutionProvider":
        # Verlangt die Dokumentation von onnxruntime fuer DirectML.
        o.enable_mem_pattern = False
        o.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
    return o


def _kerne(wurzel: Path = Path("/sys/devices/system/cpu")) -> int:
    """Physische Kerne, die dieser Prozess benutzen darf; 0 heisst unbekannt."""
    try:
        erlaubt = os.sched_getaffinity(0)
        return len({(wurzel / f"cpu{i}/topology/thread_siblings_list").read_text().strip() for i in erlaubt})
    except (AttributeError, OSError):       # nicht Linux, oder /sys fehlt
        return 0


def _proben(np: Any, cls_id: int, sep_id: int, vokabular: int) -> list[Eingabe]:
    """Feste Zahlen statt Text: es zaehlt nur, dass beide dasselbe rechnen."""
    wuerfel = np.random.default_rng(7)
    aus = []
    for n in PROBE_LAENGEN:
        ids = wuerfel.integers(0, vokabular, size=(1, n), dtype=np.int64)
        ids[0, 0], ids[0, -1] = cls_id, sep_id
        aus.append({"input_ids": ids, "attention_mask": np.ones_like(ids)})
    return aus


def _anteile(np: Any, logits: Any) -> Any:
    e = np.exp(logits - logits.max(axis=-1, keepdims=True))
    return e / e.sum(axis=-1, keepdims=True)


def _gleich(np: Any, a: Any, b: Any) -> bool:
    if a.shape != b.shape or not np.isfinite(b).all():
        return False
    return bool(np.abs(_anteile(np, a) - _anteile(np, b)).max() <= HOECHSTENS_DANEBEN)


def _dauer(sitzung: Any, probe: Eingabe) -> float:
    sitzung.run(None, probe)            # der erste Lauf richtet ein
    zeiten = []
    for _ in range(2):
        t = time.perf_counter()
        sitzung.run(None, probe)
        zeiten.append(time.perf_counter() - t)
    return min(zeiten)


class Rechenwerk:
    """Eine Sitzung von onnxruntime, die bei einem Fehler der Grafikkarte auf
    den Prozessor wechselt. `run` wie bei `InferenceSession`."""

    def __init__(self, ort: Any, np: Any, pfad: str, cls_id: int, sep_id: int,
                 vokabular: int, melden: Callable[[str], None] = lambda _: None) -> None:
        self._ort, self._pfad, self._melden = ort, pfad, melden
        self.anbieter = CPU
        self._sitzung = self._cpu()
        if os.environ.get(SCHALTER, "auto").strip().lower() == "cpu":
            return
        da = set(ort.get_available_providers())
        for name, angaben in ANBIETER:
            if name in da and self._taugt(np, name, angaben,
                                          _proben(np, cls_id, sep_id, vokabular)):
                return

    def _cpu(self) -> Any:
        """Mit fester Anzahl Faeden. Zaehlt onnxruntime selbst, bindet es jeden
        Hilfsfaden an einen Kern, den Hauptfaden aber nicht: teilt der sich mit
        einem den Kern, bleibt es bis zum Neustart halb so schnell."""
        o = self._ort.SessionOptions()
        if kerne := _kerne():
            o.intra_op_num_threads = kerne
        return self._ort.InferenceSession(self._pfad, sess_options=o, providers=[CPU])

    def _taugt(self, np: Any, name: str, angaben: dict[str, str],
               proben: list[Eingabe]) -> bool:
        try:
            karte = self._ort.InferenceSession(
                self._pfad, sess_options=_optionen(self._ort, name),
                providers=[(name, angaben), CPU])
            # Fehlt der Treiber, nimmt onnxruntime still den Prozessor.
            if karte.get_providers()[0] != name:
                return False
            for p in proben:
                if not _gleich(np, self._sitzung.run(None, p)[0], karte.run(None, p)[0]):
                    self._melden(f"{name}: rechnet anders, bleibt aus")
                    return False
            if _dauer(karte, proben[0]) * MINDESTENS_SCHNELLER > _dauer(self._sitzung, proben[0]):
                self._melden(f"{name}: nicht schneller, bleibt aus")
                return False
        except Exception as e:  # noqa: BLE001  (jeder Treiber wirft Eigenes)
            self._melden(f"{name}: {type(e).__name__}, bleibt aus")
            return False
        # Die Sitzung des Prozessors gibt ihren Speicher frei.
        self._sitzung, self.anbieter = karte, name
        return True

    def run(self, namen: Any, eingabe: Eingabe) -> Any:
        if self.anbieter == CPU:
            return self._sitzung.run(namen, eingabe)
        try:
            return self._sitzung.run(namen, eingabe)
        except Exception as e:  # noqa: BLE001
            self._melden(f"{self.anbieter}: {type(e).__name__}, weiter mit dem Prozessor")
        self._sitzung, self.anbieter = self._cpu(), CPU
        return self._sitzung.run(namen, eingabe)
