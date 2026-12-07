"""Die Form eines Textes vor der Erkennung: Leerzeilen zusammenfassen.

Mails und PDF bringen oft Dutzende Leerzeilen mit, Zeilen aus blossen
Leerzeichen, geschuetzten Leerzeichen oder unsichtbaren Zeichen. Fuer die
Erkennung tragen sie nichts, und im maskierten Text stehen sie als lange
Luecken (Rueckmeldung 2.12.2026). Ein Absatz bleibt ein Absatz: hoechstens
eine Leerzeile am Stueck, also zwei Zeilenumbrueche.

Laeuft im Server VOR der Kette. Die Antwort traegt den gestrafften Text als
`original`, und alle Positionen beziehen sich auf ihn; die Oberflaeche rechnet
mit diesem Text, nicht mit dem eingefuegten.
"""
from __future__ import annotations

import re

# Leer heisst hier auch: geschuetztes Leerzeichen, schmale Leerzeichen,
# unsichtbare Trenner und Tabulatoren. Sichtbare Zeichen bleiben.
_LEERZEILE = re.compile(r"^[ \t\u00a0\u2000-\u200b\u202f\u205f\u3000\ufeff]+$", re.M)
_ZU_VIEL = re.compile(r"\n{3,}")


def absaetze_straffen(text: str) -> str:
    """Zeilenenden vereinheitlichen, leere Zeilen leeren, hoechstens eine
    Leerzeile am Stueck. Ein Text ohne solche Stellen bleibt unveraendert,
    auch ein einzelner Zeilenumbruch am Ende."""
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = _LEERZEILE.sub("", text)
    return _ZU_VIEL.sub("\n\n", text)
