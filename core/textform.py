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


def straffen_mit_karte(text: str) -> tuple[str, list[int]]:
    """Wie `absaetze_straffen`, dazu fuer jedes Zeichen des Ergebnisses die
    Stelle im Ausgangstext. Fuer das direkte Maskieren von Word und PDF: die
    Spannen beziehen sich auf den gestrafften Text, ersetzt wird im Original.

    Ein Wagenruecklauf aendert die Laenge beim Vereinheitlichen und wird mit
    `ValueError` abgewiesen, ebenso jede Abweichung von `absaetze_straffen`.
    """
    if "\r" in text:
        raise ValueError("Wagenruecklauf")
    zeichen: list[tuple[str, int]] = []
    i = 0
    for zeile in text.split("\n"):
        if not (zeile and _LEERZEILE.fullmatch(zeile)):
            zeichen.extend((c, i + j) for j, c in enumerate(zeile))
        i += len(zeile)
        if i < len(text):
            zeichen.append(("\n", i))
            i += 1
    # Hoechstens zwei Umbrueche am Stueck.
    aus: list[tuple[str, int]] = []
    for c, q in zeichen:
        if c == "\n" and len(aus) >= 2 and aus[-1][0] == aus[-2][0] == "\n":
            continue
        aus.append((c, q))
    neu = "".join(c for c, _ in aus)
    if neu != absaetze_straffen(text):
        raise ValueError("Straffung weicht ab")
    return neu, [q for _, q in aus]


# Seit 3.0.0 hier und nicht im Dienst: auch der Leseprozess maskiert Bueroformate
# ueber das Woerterbuch (`buero_maske.py`), mit derselben Regel.
_GRENZE = r"[^\W_]"


def wert_spannen(text: str, woerterbuch: dict[str, str],
                 leerraum: bool = False) -> list[tuple[int, int, str]]:
    """Jedes Vorkommen jedes Werts an Wortgrenzen, der laengere zuerst, ohne
    Ueberschneidung. `(Anfang, Ende, Platzhalter)`.

    `leerraum`: Leerraum im Wert passt auf jeden Leerraum im Text. Fuer
    Dateien, deren Lesetext Umbrueche anders zeigt als die Datei selbst (eine
    Excel-Zelle mit Umbruch mitten im Namen liest sich mit Leerzeichen)."""
    belegt = [False] * len(text)
    spannen: list[tuple[int, int, str]] = []
    for ph, wert in sorted(woerterbuch.items(), key=lambda x: -len(x[1])):
        if not wert.strip():
            continue
        kern = (r"\s+".join(re.escape(t) for t in wert.split()) if leerraum
                else re.escape(wert))
        muster = re.compile(f"(?<!{_GRENZE}){kern}(?!{_GRENZE})")
        for m in muster.finditer(text):
            if not any(belegt[m.start():m.end()]):
                belegt[m.start():m.end()] = [True] * (m.end() - m.start())
                spannen.append((m.start(), m.end(), ph))
    return sorted(spannen)
