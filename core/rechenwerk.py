"""Womit das Modell rechnet: Grafikkarte, wenn sie da ist und stimmt, sonst CPU.

Eine Grafikkarte darf MASCHERA schneller machen, nie
ungenauer: bevor sie gebraucht wird, rechnet sie dieselbe Probe wie der
Prozessor. Weicht ein Label ab, ist sie nicht schneller oder wirft der Treiber
einen Fehler, bleibt es beim Prozessor, ohne Rueckfrage. Faellt sie spaeter
aus (Treiber neu gestartet, Speicher voll), rechnet der Prozessor das Fenster
nach und bleibt danach zustaendig.

`MASCHERA_RECHENWERK=cpu` schaltet die Grafikkarte ab.

`auskunft()` sagt, wer rechnet und warum: fuer die Systeminfo unter «Fehler
melden». Nur Schluessel und Zahlen, nie der Text eines Treibers.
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

# Wie die Oberflaeche den Anbieter nennt.
NAMEN = {"CUDAExecutionProvider": "CUDA", "DmlExecutionProvider": "DirectML",
         "CoreMLExecutionProvider": "Core ML", CPU: None}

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


def _abstand(np: Any, a: Any, b: Any) -> float:
    """Die groesste Abweichung einer Wahrscheinlichkeit; unendlich, wenn die
    Form nicht stimmt oder keine Zahl herauskam."""
    if a.shape != b.shape or not np.isfinite(b).all():
        return float("inf")
    return float(np.abs(_anteile(np, a) - _anteile(np, b)).max())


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
        # `grund`: keine_im_paket, abgeschaltet, kein_treiber, rechnet_anders,
        # nicht_schneller, uebernommen, ausgefallen.
        self.grund = "keine_im_paket"
        self.geprueft: str | None = None        # der zuletzt gepruefte Anbieter
        self.fehlerart: str | None = None       # Art der Ausnahme, nie ihr Text
        self._messung: dict[str, float] = {}
        self._sitzung = self._cpu()
        if os.environ.get(SCHALTER, "auto").strip().lower() == "cpu":
            self.grund = "abgeschaltet"
            return
        da = set(ort.get_available_providers())
        for name, angaben in ANBIETER:
            if name in da and self._taugt(np, name, angaben,
                                          _proben(np, cls_id, sep_id, vokabular)):
                return

    def auskunft(self) -> dict[str, Any]:
        """Wer rechnet und warum, fuer `/api/zustand`."""
        return {"grafikkarte": self.anbieter != CPU,
                "anbieter": NAMEN.get(self.geprueft or CPU),
                "grund": self.grund, "fehlerart": self.fehlerart, **self._messung}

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
        self.geprueft, self.fehlerart, self._messung = name, None, {}
        self.grund = "kein_treiber"
        try:
            karte = self._ort.InferenceSession(
                self._pfad, sess_options=_optionen(self._ort, name),
                providers=[(name, angaben), CPU])
            # Fehlt der Treiber, nimmt onnxruntime still den Prozessor.
            if karte.get_providers()[0] != name:
                return False
            for p in proben:
                weit = _abstand(np, self._sitzung.run(None, p)[0], karte.run(None, p)[0])
                if weit < float("inf"):         # unendlich gibt es in JSON nicht
                    self._messung["abweichung"] = max(weit, self._messung.get("abweichung", 0.0))
                if not weit <= HOECHSTENS_DANEBEN:
                    self.grund = "rechnet_anders"
                    self._melden(f"{name}: rechnet anders, bleibt aus")
                    return False
            schnell, bisher = _dauer(karte, proben[0]), _dauer(self._sitzung, proben[0])
            self._messung.update(ms_grafikkarte=round(schnell * 1000, 1),
                                 ms_prozessor=round(bisher * 1000, 1))
            if schnell * MINDESTENS_SCHNELLER > bisher:
                self.grund = "nicht_schneller"
                self._melden(f"{name}: nicht schneller, bleibt aus")
                return False
        except Exception as e:  # noqa: BLE001  (jeder Treiber wirft Eigenes)
            self.fehlerart = type(e).__name__
            self._melden(f"{name}: {type(e).__name__}, bleibt aus")
            return False
        self.grund = "uebernommen"
        # Die Sitzung des Prozessors gibt ihren Speicher frei.
        self._sitzung, self.anbieter = karte, name
        return True

    def run(self, namen: Any, eingabe: Eingabe) -> Any:
        if self.anbieter == CPU:
            return self._sitzung.run(namen, eingabe)
        try:
            return self._sitzung.run(namen, eingabe)
        except Exception as e:  # noqa: BLE001
            self.grund, self.fehlerart = "ausgefallen", type(e).__name__
            self._melden(f"{self.anbieter}: {type(e).__name__}, weiter mit dem Prozessor")
        self._sitzung, self.anbieter = self._cpu(), CPU
        return self._sitzung.run(namen, eingabe)
