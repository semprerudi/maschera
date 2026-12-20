"""Die Kette, wie das Produkt sie laufen laesst: eine Quelle (seit 2.10.0, O8-G2).

Bis dahin setzten der Dienst (`app/serve.py`), `tools/filter_document.py` und
`tools/mess_nfa.py` die Kette je selbst zusammen: Aktionen aus dem Pack, dazu die
eigenen Regeln, dazu die Tags im Klartext, die Schwellen, die Straffung der
Leerzeilen. Eine Aenderung an einer Stelle aenderte das Produkt, aber nicht die
Messung, oder umgekehrt. So zaehlte `filter_document.py` die Tags aus `--ohne` in
der Deckung als maskiert, obwohl die Kette sie im Klartext liess.

Hier steht die Reihenfolge einmal:

1. `absaetze_straffen`: alle Positionen beziehen sich auf den gestrafften Text.
2. Aktionen: Pack, dann eigene Regeln (`mask`), dann `ohne` (`tag_only`). `ohne`
   gewinnt, wie in `core/masking.py`.
3. `filter_text` mit den Schwellen des Packs, wenn keine anderen gegeben sind.

Die Messung (`eval_documents.py`, `mess_synthetisch.py`) lief bis 2.10.0 ueber
`merge()` allein, also ohne Propagation. Seit dem Entscheid vom 9.12.2026 laeuft
sie ueber `vorhersage()`: derselbe Weg wie das Produkt, nur ohne Straffung, weil
die Goldspannen auf den Originaltext zeigen. `--nur-merge` rechnet den alten Weg,
damit veroeffentlichte Zahlen nachpruefbar bleiben.
"""
from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING, Any

from core.inference import FilterResult, Span, filter_text, merge
from core.textform import absaetze_straffen

if TYPE_CHECKING:
    from packs import Pack


def aktionen(pack: Pack, regelsatz: Iterable[Any] = (),
             ohne: Iterable[str] = ()) -> dict[str, str]:
    """Was mit jedem Tag geschieht: `mask` oder `tag_only`."""
    tabelle = dict(pack.get_actions())
    tabelle.update({r.tag: "mask" for r in regelsatz})
    for tag in ohne:
        tabelle[tag] = "tag_only"
    return tabelle


def maskiere(text: str, pack: Pack, scorer: Any, *,
             ohne: Iterable[str] = (), regelsatz: list[Any] | None = None,
             woerterbuch: bool = True, propagation: bool = True,
             schwellen: dict[str, float] | None = None,
             ) -> tuple[str, FilterResult]:
    """Ein Text durch die Kette. Gibt den gestrafften Text mit zurueck: auf ihn,
    nicht auf den uebergebenen, beziehen sich alle Positionen."""
    text = absaetze_straffen(text)
    ergebnis = filter_text(
        text, pack, scorer,
        propagate=propagation,
        thresholds=pack.get_thresholds() if schwellen is None else schwellen,
        excluded=set(ohne),
        mapping_enabled=woerterbuch,
        rules=regelsatz or [],
    )
    return text, ergebnis


def vorhersage(text: str, pack: Pack, scorer: Any,
               regelsatz: list[Any] | None = None, *,
               nur_merge: bool = False) -> list[Span]:
    """Die Spannen, die das Produkt in `text` findet: Modell, Muster, eigene
    Regeln, Schwellen des Packs und Propagation, wie in `maskiere()`.

    Ohne Straffung: die Goldspannen der Messung zeigen auf den Originaltext.
    `nur_merge` rechnet den Messweg bis 2.10.0 (ohne Propagation).
    """
    if nur_merge:
        from core import user_rules
        modell = scorer.score(text) if scorer else []
        spannen, _ = merge(text, modell, pack,
                           user_spans=user_rules.erkenne(text, regelsatz or []))
        return spannen
    return filter_text(text, pack, scorer, propagate=True,
                       thresholds=pack.get_thresholds(), rules=regelsatz or [],
                       mapping_enabled=False).spans
