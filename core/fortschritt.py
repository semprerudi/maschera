"""Fortschritt beim Lesen und Schwaerzen von Seiten.

Ein gescanntes PDF braucht je Seite eine Texterkennung, und beim Schwaerzen
laeuft sie zweimal: zum Lesen und fuer die Nachlese. Vorher
wanderte der Balken dabei minutenlang ohne Aussage.

Gemeldet wird, was feststeht: die Zahl der Seiten eines Durchgangs, bevor er
beginnt. Ein Durchgang ist eine Schleife ueber die Seiten (`seiten()`); wie
viele es in einer Anfrage sind, sagt der Endpunkt (`lauf(..., anzahl)`). Der
Stand geht als Promille an denselben Melder wie die Fenster des Modells und
erscheint unter `/api/fortschritt`. Ohne `lauf()` tut `seiten()` nichts: die
Kommandozeile und die Tests rechnen ohne Anzeige.

⚠️ Gelesen und geschwaerzt wird in einem EIGENEN PROZESS
(`leser._prozess`). Dort gibt es keinen Melder; der Leser schreibt seine
Seiten als Zeilen mit `MARKE` auf stderr (`kind_kanal`), und der Dienst
reicht sie ueber `bruecke()` an den Lauf der Anfrage weiter. Ohne diesen Weg
kam von den Seiten nichts an (gemessen 13.12.2026).

Je Anfrage, nicht global: zwei Anfragen zugleich mischen ihre Seiten nicht.
Geschrieben wird nichts, und es stehen keine Inhalte darin, nur Zahlen.

Derselbe Lauf kennt auch die Leseprozesse seiner Anfrage: bricht der Anwender
ab, enden sie sofort, samt den Prozessen, die sie selbst gestartet haben
(Gemini G6, 23.12.2026). Vorher las ein abgebrochener Scan bis zu 15 Minuten
weiter und hielt die naechsten Anfragen auf.
"""
from __future__ import annotations

import os
import signal
import subprocess
import threading
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from typing import TextIO

from core.hinweise import Abbruch

Melder = Callable[[int, int, str], None]

MARKE = "MASCHERA-SEITEN "
# Was ein Durchgang tut. Feste Woerter: die Oberflaeche uebersetzt sie.
SCHRITTE = ("lesen", "vorbereiten", "ersetzen", "schwaerzen", "kontrolle")

_lokal = threading.local()
_kanal: TextIO | None = None


class _Lauf:
    """Der Stand einer Anfrage. Ein Objekt und kein Fadenspeicher, damit der
    Faden, der den Leser abhoert, denselben Stand weiterfuehrt."""

    def __init__(self, melder: Melder, anzahl: int) -> None:
        self.melder, self.nr, self.anzahl = melder, 0, anzahl
        self.sperre = threading.Lock()
        self.ende = threading.Event()
        self._prozesse: set[subprocess.Popen[bytes]] = set()

    def beenden(self) -> None:
        """Der Anwender hat abgebrochen: alle Leseprozesse dieser Anfrage enden,
        und `pruefen()` bricht die Rechnung im Dienst ab."""
        with self.sperre:
            self.ende.set()
            for p in self._prozesse:
                gruppe_beenden(p)

    def pruefen(self) -> None:
        if self.ende.is_set():
            raise Abbruch("Abgebrochen", schluessel="lauf_abgebrochen")

    @contextmanager
    def prozess(self, p: subprocess.Popen[bytes]) -> Iterator[None]:
        with self.sperre:
            self._prozesse.add(p)
            if self.ende.is_set():
                gruppe_beenden(p)
        try:
            yield
        finally:
            # Unter der Sperre: danach ist die Nummer frei, und `beenden()`
            # traefe sonst einen fremden Prozess.
            with self.sperre:
                self._prozesse.discard(p)

    def seiten(self, von: int, was: str = "lesen", zaehlbar: bool = True
               ) -> Callable[[int], None]:
        if self.anzahl < 1:
            return _still
        with self.sperre:
            nr = self.nr
            self.nr += 1

        def melde(n: int) -> None:
            anteil = (nr + min(n, von) / von) / self.anzahl
            # Nie 1000: nach der letzten Seite kommt noch das Zusammensetzen.
            stelle = f":{min(n + 1, von)}:{von}" if zaehlbar else ""
            self.melder(min(999, int(anteil * 1000)), 1000, f"seiten:{was}{stelle}")
        melde(0)
        return melde


def gruppe_beenden(p: subprocess.Popen[bytes]) -> None:
    """Einen Leseprozess und alles, was er gestartet hat, sofort beenden. Er
    ist dafuer Kopf einer eigenen Gruppe (`leser._ausfuehren`); Windows kennt
    keine Gruppen, dort geht `taskkill` den Baum durch."""
    if p.poll() is not None:
        return
    try:
        if os.name == "nt":
            taskkill = os.path.join(os.environ.get("SYSTEMROOT", r"C:\Windows"),
                                    "System32", "taskkill.exe")
            subprocess.run([taskkill, "/T", "/F", "/PID", str(p.pid)],  # noqa: S603 (fester Befehl)
                           capture_output=True, timeout=10, check=False)
        elif os.getpgid(p.pid) == p.pid:
            os.killpg(p.pid, signal.SIGKILL)
    except (OSError, subprocess.SubprocessError):
        pass
    p.kill()


@contextmanager
def lauf(melder: Melder, aus: Callable[[], None], anzahl: int) -> Iterator[_Lauf]:
    """Fuer die Dauer einer Anfrage melden; `anzahl` Durchgaenge erwartet (0:
    die Seiten bleiben still, etwa beim Maskieren, wo die Fenster des Modells
    zaehlen). Danach in jedem Fall `aus()`, sonst stuende die Anzeige auf
    «laeuft»."""
    _lokal.lauf = _Lauf(melder, anzahl)
    try:
        yield _lokal.lauf
    finally:
        _lokal.lauf = None
        aus()


def aktuell() -> _Lauf | None:
    """Der Lauf der Anfrage, die dieser Faden bearbeitet."""
    stand: _Lauf | None = getattr(_lokal, "lauf", None)
    return stand


def im_leseprozess() -> bool:
    return _kanal is not None


def _still(n: int) -> None:
    return None


def seiten(von: int, was: str = "lesen", zaehlbar: bool = True) -> Callable[[int], None]:
    """Beginnt einen Durchgang ueber `von` Seiten. Die Rueckgabe meldet,
    wie viele davon fertig sind. `was` ist eines von `SCHRITTE`. Ohne
    `zaehlbar` sind es keine Seiten, sondern ein Mass fuer die Arbeit (in
    Bueroformaten die Groesse der Teile): dann gibt es nur Prozente."""
    if von <= 0:
        return _still
    kanal = _kanal
    if kanal is not None:
        kanal.write(f"{MARKE}S {von} {was} {int(zaehlbar)}\n")
        kanal.flush()

        def zeile(n: int) -> None:
            kanal.write(f"{MARKE}N {n}\n")
            kanal.flush()
        return zeile
    stand = aktuell()
    return stand.seiten(von, was, zaehlbar) if stand is not None else _still


def zaehler(von: int, was: str = "lesen") -> Callable[[], None]:
    """Ein Durchgang, dessen Seiten in beliebiger Reihenfolge fertig werden."""
    melde = seiten(von, was)
    n = 0

    def weiter() -> None:
        nonlocal n
        n += 1
        melde(min(n, von))
    return weiter


def teile(groessen: dict[str, int], was: str) -> Callable[[str, float], None]:
    """Ein Durchgang ueber die Teile einer Bueroformat-Datei. Die Rueckgabe
    meldet, welcher Teil dran ist und wie weit (0 bis 1)."""
    gesamt = sum(groessen.values())
    vorher, bisher = {}, 0
    for name, g in groessen.items():
        vorher[name] = bisher
        bisher += g
    melde = seiten(gesamt, was, zaehlbar=False)
    stand = 0

    def weiter(name: str, anteil: float = 1.0) -> None:
        nonlocal stand
        neu = int(vorher.get(name, 0) + groessen.get(name, 0) * anteil)
        # Ein Hundertstel genuegt; jede Meldung ist eine Zeile an den Dienst.
        if neu > stand and (neu - stand) * 100 >= gesamt or neu >= gesamt > stand:
            stand = neu
            melde(neu)
    return weiter


def kind_kanal(strom: TextIO) -> None:
    """Im Leseprozess: Seiten als Zeilen auf `strom` statt an einen Melder."""
    global _kanal
    _kanal = strom


def bruecke() -> Callable[[str], None] | None:
    """Im Dienst, vor dem Start des Leseprozesses: nimmt dessen Zeilen (ohne
    `MARKE`) und fuehrt damit den Lauf DIESER Anfrage weiter. Ohne Lauf
    `None`."""
    stand = aktuell()
    if stand is None:
        return None
    jetzt: list[Callable[[int], None]] = [_still]

    def weiter(zeile: str) -> None:
        teile = zeile.split()
        if len(teile) not in (2, 4) or not teile[1].isdigit():
            return
        if teile[0] == "S" and int(teile[1]) > 0 and len(teile) == 4 and teile[2] in SCHRITTE:
            jetzt[0] = stand.seiten(int(teile[1]), teile[2], teile[3] == "1")
        elif teile[0] == "N":
            jetzt[0](int(teile[1]))
    return weiter
