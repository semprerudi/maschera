"""Der Dialog «Modell holen» beim ersten Start ohne Modell.

Seit 2.7.0 eine eigene Datei, vorher in `fenster.py` (Gesamtanalyse G3).
"""
from __future__ import annotations

import json
import os
import threading

from app.fenster_tray import BEENDEN, im_browser_oeffnen, neustart_ausloesen
from pathlib import Path
from collections.abc import Callable
from typing import Any


class Onboarding:
    """Was der Startbildschirm nach Python zurueckrufen darf.

    Die Methoden unten und sonst nichts — `tests/test_fenster.py` Punkt 23
    zaehlt sie. Hier steht bewusst keine Zahl: zweimal stimmte die Wache und
    der Satz nicht (Gegenpruefung Gemini 20.12.2026, G11). `js_api` macht jede oeffentliche Methode
    dieser Klasse fuer die Seite aufrufbar; was hier steht, ist die ganze
    Angriffsflaeche. Deshalb keine Bequemlichkeitsmethoden und kein
    Durchreichen von Pfaden — die Seite nennt nichts, sie loest nur aus.

    Der eigentliche Holweg steht in `core/modell.py` und weiss nichts von
    Fenstern; `tests/test_modell.py` prueft den Kern ohne Anzeige.
    """

    def __init__(self, m: dict[str, Any], ziel: Path, weiter_ereignis: threading.Event) -> None:
        self._m = m
        self._ziel = ziel
        self._weiter = weiter_ereignis
        self._abbruch = False
        self._faden: threading.Thread | None = None
        # ⚠️ Alles, was nicht Methode ist, beginnt mit `_`. pywebview macht
        # jedes oeffentliche Feld fuer die Seite erreichbar und steigt dafuer
        # hinein — ein oeffentliches `fenster` gaebe der Seite das ganze
        # Fensterobjekt, und unter Windows (WinForms) laeuft das Hineinsteigen
        # endlos: `native.AccessibilityObject.Bounds.Empty.Empty…`, bis der
        # Speicher voll ist. `tests/test_fenster.py` Punkt 23 haelt das fest.
        self._geholt = False
        self._fenster: Any = None     # setzt `main()`, sobald es steht
        # Stellt die Adresse mit Einmal-Token aus, ebenso von `main()` gesetzt.
        self._browser: Callable[[], str | None] | None = None

    # -- von der Seite gerufen ---------------------------------------------

    def sprache(self, code: str) -> None:
        """Die Wahl im Willkommensschritt festhalten.

        Sie gilt ueber den Start hinaus, sonst waere der Schalter eine Bedienung,
        die nichts bewirkt. Geschrieben wird in dieselbe Datei, die auch die
        Oberflaeche fuehrt.
        """
        try:
            from core import einstellungen
            e = einstellungen.lade()
            if code in einstellungen.SPRACHEN and code != e.get("sprache"):
                einstellungen.speichere({**e, "sprache": code})
        except Exception as fehler:  # noqa: BLE001
            # ⚠️ Nicht abbrechen: eine nicht gesicherte Sprachwahl ist
            # aergerlich, ein Startbildschirm, der daran stirbt, ist
            # schlimmer. Aber auch nicht still.
            print(f"  ⚠ Sprachwahl nicht gesichert ({fehler})")

    def weiter(self) -> None:
        """Vom Willkommensschritt in die Anwendung."""
        self._weiter.set()

    def spaeter(self) -> None:
        """Ohne Modell kein Betrieb — die Anwendung schliesst sich.

        Das ist kein Ausweg in einen halben Betriebszustand: ein Fenster, das
        sich ohne Modell bedienen laesst, waere eine Leckquelle mit gruener
        Anzeige. `--ohne-modell` bleibt eine Messhilfe der Kommandozeile.

        Waehrend eines laufenden Downloads heisst der Knopf ABBRECHEN. Dann wird
        dem Faden Bescheid gegeben und auf ihn GEWARTET — `core.modell` raeumt
        seine `.teil` selbst weg, und wer den Prozess vorher beendet, laesst sie
        liegen.
        """
        self._abbruch = True
        BEENDEN.set()
        faden = self._faden
        if faden is not None and faden.is_alive():
            print("MASCHERA: Abbruch, es wird aufgeraeumt …")
            faden.join(timeout=15)
        print("MASCHERA: ohne Modell kein Betrieb. Beendet.")
        # ⚠️ Damit `laden_und_starten` nicht ewig auf das Onboarding
        # wartet. Es prueft danach `BEENDEN` und kehrt zurueck.
        self._weiter.set()
        if self._fenster is None:
            return
        try:
            self._fenster.destroy()
        except Exception as fehler:  # noqa: BLE001
            # Nicht verschlucken. Schliesst sich das Fenster nicht, bliebe die
            # Anwendung offen UND `_abbruch` auf True — der naechste Klick auf
            # «Herunterladen» braeche sofort ab, und niemand wuesste warum.
            print(f"  ⚠ Das Fenster liess sich nicht schliessen "
                  f"({type(fehler).__name__}: {fehler}).")
            print("    Harter Abgang, damit nicht ein halber Zustand "
                  "stehenbleibt.")
            os._exit(0)

    def neustart(self) -> None:
        """«Speichern & neu starten» — siehe `neustart_ausloesen()`."""
        neustart_ausloesen(self._fenster)

    def im_browser(self) -> None:
        """«Im Browser oeffnen» — siehe `im_browser_oeffnen()`."""
        im_browser_oeffnen(self._browser)

    def holen(self) -> None:
        """Das Modell holen. Laeuft im eigenen Faden, meldet in die Seite.

        Eigener Faden: `js_api` ruft auf dem Faden der Anzeigeschicht, und 1,3 GB
        darin wuerden das Fenster einfrieren — genau waehrend der Anwender wissen
        will, ob noch etwas passiert.
        """
        # Den Abbruch zuruecksetzen. Sonst erbt ein zweiter Anlauf die
        # Entscheidung des ersten und bricht sofort wieder ab, bevor der erste
        # Datenblock kommt. Dasselbe gilt fuer «Nochmals versuchen» nach einem
        # gescheiterten Versuch.
        self._abbruch = False
        self._faden = threading.Thread(target=self._holen, daemon=True)
        self._faden.start()

    # -- innen --------------------------------------------------------------

    def _melde(self, ruf: str) -> None:
        try:
            if self._fenster is not None:
                self._fenster.evaluate_js(ruf)
        except Exception:  # noqa: BLE001, S110 (Fenster schon zu: die Meldung hat niemanden mehr)
            pass

    def _holen(self) -> None:
        from core import modell as kern
        gesamt = max(1, kern.groesse(self._m))
        fertige: dict[str, Any] = {}

        def melde(name: str, geholt: int, soll: int) -> None:
            # Der Balken zaehlt ueber ALLE Dateien. `melde` bekommt den Stand der
            # laufenden; ohne diese Rechnung fiele er bei jeder Datei auf null zurueck.
            fertige[name] = geholt
            anteil = min(sum(fertige.values()) / gesamt, 1.0)
            self._melde(f"fortschritt({int(anteil * 1000)}, "
                        f"{json.dumps(name)})")

        try:
            kern.hole(self._m, self._ziel, melde=melde,
                      abbruch=lambda: self._abbruch)
        except Exception as fehler:  # noqa: BLE001
            # Schluessel und Werte, nicht der fertige Satz: dieses Modul spricht
            # Deutsch, die Seite vier Sprachen. Der Rohtext faehrt mit, damit ein
            # unbekannter Fehler nicht sprachlos dasteht.
            self._melde("gescheitert({}, {}, {})".format(
                json.dumps(getattr(fehler, "schluessel", "")),
                json.dumps(getattr(fehler, "werte", {})),
                json.dumps(str(fehler))))
            return
        self._geholt = True
        self._melde("fertig()")
        self._weiter.set()
