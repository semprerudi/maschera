"""Der Mitschreiber: legt sich um einen Scorer und behaelt die Vertrauenswerte.

Seit 2.7.0 in `core/`, vorher in `tools/filter_document.py`: der Dienst
braucht ihn, und der Dienst importiert nichts aus `tools/` (Gesamtanalyse
1.12.2026, G1).
"""
from __future__ import annotations

from typing import Any
from core.masking import Span

import bisect

from core.inference import Scored


class Mitschreiber:
    """Legt sich um einen Scorer und behaelt, was er geliefert hat.

    `filter_text` gibt Spannen ohne Vertrauen zurueck — das Vertrauen wird beim
    Zusammenfuehren verbraucht. Fuer den Bericht wird es aber gebraucht: eine
    Fundstelle mit 0.31 knapp ueber der Schwelle liest sich anders als eine mit
    0.99. Deshalb dieser Umweg statt einer Aenderung an `filter_text`.
    """

    def __init__(self, inner: Any) -> None:
        self.inner = inner
        self.werte: dict[tuple[str, int, int], float] = {}
        # Nachschlagehilfe fuer `vertrauen_zu`, siehe dort. `None` heisst
        # «noch nicht gebaut»; `_stand` merkt sich, fuer wie viele Werte.
        self._nach_tag: dict[str, list[tuple[int, int, float]]] | None = None
        self._laengste: dict[str, int] = {}
        self._stand = -1

    def score(self, text: str) -> list[Scored]:
        out = self.inner.score(text)
        # Jeder neue Lauf macht das Gedaechtnis ungueltig. `_stand` allein
        # reichte nicht: liefert das naechste Dokument gleich viele Spannen,
        # galt die alte Ordnung weiter (Gegenpruefung 27.11.2026).
        self._nach_tag = None
        for s in out:
            self.werte[(s.tag, s.start, s.end)] = s.score
        return out

    def vertrauen_zu(self, span: Span) -> float | None:
        """Vertrauen einer fertigen Fundstelle — nur fuer Modelltreffer.

        Die Werte liegen unter `(tag, start, end)`, und dieser Schluessel stimmt
        in zwei Faellen nicht:

        1. `auf_wortgrenzen` dehnt Modellspannen aus, BEVOR zusammengefuehrt wird.
           Danach passt der Schluessel nicht mehr — ausgerechnet bei den
           ausgedehnten, also den unsicheren Spannen.

        2. Finden Regex und Modell dieselbe Spanne, traefe der Schluessel
           zufaellig, und an einem deterministischen Treffer stuende eine
           Modellzahl. Laut `docs/API_OBERFLAECHE.md` ist `vertrauen` bei
           `regex` und `propagation` null.

        Deshalb: Quelle zuerst, dann der exakte Schluessel, dann die
        ueberlappende Modellspanne desselben Tags. Bei mehreren die UNSICHERSTE —
        die Ausdehnung hat Zeichen dazugenommen, ueber die das Modell nichts
        gesagt hat, und die Anzeige soll nicht sicherer wirken als der Befund.

        **Die einzige Stelle, die den Schluessel aufloest.** `filter_document.py`
        und `app/serve.py` rufen sie beide auf.
        """
        if getattr(span, "source", None) != "model":
            return None
        genau = self.werte.get((span.tag, span.start, span.end))
        if genau is not None:
            return genau

        # Die Werte einmal nach Tag geordnet und nach Anfang sortiert, dann findet
        # `bisect` den Einstieg. Ein Durchlauf ueber ALLE Modellwerte je Fundstelle
        # waechst bei langen Dokumenten quadratisch. `_laengste` je Tag sagt, wie
        # weit davor eine ueberlappende Spanne beginnen kann.
        bester = self._ueberlappend(span, span.tag)
        if bester is not None:
            return bester
        # 3. `formen_pruefen` gibt Modelltreffern eine andere Art («PL» von
        #    ORG zu JOBTITLE, «Dr. Marco Berset» von ORG zu FULLNAME). Die
        #    Spanne bleibt ein Modelltreffer, ihr Wert steht unter der alten
        #    Art (Gegenpruefung 4.12.2026, G5): dann die unsicherste
        #    ueberlappende Modellspanne gleich welcher Art.
        kandidaten = [w for tag in self._geordnet()
                      if tag != span.tag
                      and (w := self._ueberlappend(span, tag)) is not None]
        return min(kandidaten) if kandidaten else None

    def _ueberlappend(self, span: Span, tag: str) -> float | None:
        """Unsicherste Modellspanne der Art `tag`, die `span` ueberlappt."""
        eintraege = self._geordnet().get(tag)
        if not eintraege:
            return None
        weit = self._laengste.get(tag, 0)
        i = bisect.bisect_left(eintraege, (span.start - weit,))
        bester = None
        for a, b, w in eintraege[i:]:
            if a >= span.end:
                break
            if b > span.start and (bester is None or w < bester):
                bester = w
        return bester

    def _geordnet(self) -> dict[str, list[tuple[int, int, float]]]:
        """Die Modellwerte nach Tag, nach Anfang sortiert. Einmal je Lauf.

        ⚠️ `_stand` statt eines Schalters: `werte` wird zwischen den
        Durchgaengen geleert und neu gefuellt, und ein Gedaechtnis, das das
        nicht merkt, antwortet mit den Zahlen des VORIGEN Dokuments. Das
        waere schlimmer als langsam.
        """
        if self._nach_tag is not None and self._stand == len(self.werte):
            return self._nach_tag
        nach_tag: dict[str, list[tuple[int, int, float]]] = {}
        laengste: dict[str, int] = {}
        for (tag, a, b), w in self.werte.items():
            nach_tag.setdefault(tag, []).append((a, b, w))
            if b - a > laengste.get(tag, 0):
                laengste[tag] = b - a
        for liste in nach_tag.values():
            liste.sort()
        self._nach_tag = nach_tag
        self._laengste = laengste
        self._stand = len(self.werte)
        return nach_tag
