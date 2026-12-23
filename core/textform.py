"""Die Form eines Textes vor der Erkennung: unsichtbare Zeichen weg,
Leerzeilen zusammenfassen.

Mails und PDF bringen oft Dutzende Leerzeilen mit, Zeilen aus blossen
Leerzeichen, geschuetzten Leerzeichen oder unsichtbaren Zeichen. Fuer die
Erkennung tragen sie nichts, und im maskierten Text stehen sie als lange
Luecken. Ein Absatz bleibt ein Absatz: hoechstens
eine Leerzeile am Stueck, also zwei Zeilenumbrueche.

Ein unsichtbares Zeichen mitten in einem Wert trennt ihn fuer jedes Muster und
fuer das Modell: `756.1234<weiches Trennzeichen>.5678.97` sieht aus wie eine
AHV-Nummer und blieb bis 3.0.0 stehen. Word setzt weiche Trennzeichen beim
Umbrechen, Windows Richtungszeichen um kopierte Telefonnummern.

Laeuft im Server VOR der Kette. Die Antwort traegt den gestrafften Text als
`original`, und alle Positionen beziehen sich auf ihn; die Oberflaeche rechnet
mit diesem Text, nicht mit dem eingefuegten.
"""
from __future__ import annotations

import re
from functools import lru_cache

# Leer heisst hier auch: geschuetztes Leerzeichen, schmale Leerzeichen,
# unsichtbare Trenner und Tabulatoren. Sichtbare Zeichen bleiben.
_LEERZEILE = re.compile(r"^[ \t\u00a0\u2000-\u200b\u202f\u205f\u3000\ufeff]+$", re.M)
_ZU_VIEL = re.compile(r"\n{3,}")
# Weiches Trennzeichen, nullbreite Zeichen, Richtungszeichen und die
# Tag-Zeichen, mit denen sich Text vor Menschen verstecken laesst. Die beiden
# Verbinder (200c, 200d) nur nach lateinischer Schrift: in Emojis und in
# arabischer Schrift tragen sie Bedeutung.
_UNSICHTBAR = re.compile(
    "[\u00ad\u061c\u180e\u200b\u200e\u200f\u202a-\u202e\u2060\u2066-\u2069\ufeff"
    "\U000e0000-\U000e007f]|(?<=[\u0020-\u024f])[\u200c\u200d]+")


def ohne_unsichtbare(text: str) -> str:
    """Der Text ohne Zeichen, die niemand sieht."""
    return _UNSICHTBAR.sub("", text)


def absaetze_straffen(text: str) -> str:
    """Unsichtbare Zeichen entfernen, Zeilenenden vereinheitlichen, leere
    Zeilen leeren, hoechstens eine Leerzeile am Stueck. Ein Text ohne solche Stellen bleibt unveraendert,
    auch ein einzelner Zeilenumbruch am Ende."""
    text = ohne_unsichtbare(text).replace("\r\n", "\n").replace("\r", "\n")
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
    fort = {i for m in _UNSICHTBAR.finditer(text) for i in range(*m.span())}
    zeichen: list[tuple[str, int]] = []
    i = 0
    for zeile in text.split("\n"):
        if not (zeile and _LEERZEILE.fullmatch(ohne_unsichtbare(zeile))):
            zeichen.extend((c, i + j) for j, c in enumerate(zeile) if i + j not in fort)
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


@lru_cache(maxsize=16)
def _suchplan(werte: tuple[tuple[str, str], ...], leerraum: bool,
              ) -> tuple[re.Pattern[str] | None, list[tuple[str, re.Pattern[str]]]]:
    """Die Muster zu einem Woerterbuch, einmal uebersetzt: eines fuer die
    Frage, ob ueberhaupt ein Wert vorkommt, und je Wert eines.

    Beim Schreiben einer Word-Datei wird jedes Attribut gefragt. Mit 138
    Werten waren das drei Millionen Muster und auf dem Server ueber 40
    Sekunden (gemessen 22.12.2026), fast immer fuer die Antwort «nein»."""
    einzeln = []
    for ph, wert in sorted(werte, key=lambda x: -len(x[1])):
        if not wert.strip():
            continue
        kern = (r"\s+".join(re.escape(t) for t in wert.split()) if leerraum
                else re.escape(wert))
        einzeln.append((ph, kern))
    if not einzeln:
        return None, []
    alle = "|".join(k for _, k in einzeln)
    return (re.compile(f"(?<!{_GRENZE})(?:{alle})(?!{_GRENZE})"),
            [(ph, re.compile(f"(?<!{_GRENZE}){k}(?!{_GRENZE})")) for ph, k in einzeln])


def wert_spannen(text: str, woerterbuch: dict[str, str],
                 leerraum: bool = False) -> list[tuple[int, int, str]]:
    """Jedes Vorkommen jedes Werts an Wortgrenzen, der laengere zuerst, ohne
    Ueberschneidung. `(Anfang, Ende, Platzhalter)`.

    `leerraum`: Leerraum im Wert passt auf jeden Leerraum im Text. Fuer
    Dateien, deren Lesetext Umbrueche anders zeigt als die Datei selbst (eine
    Excel-Zelle mit Umbruch mitten im Namen liest sich mit Leerzeichen).
    Unsichtbare Zeichen im Text stoeren dabei nicht; die Spanne nimmt sie mit."""
    if leerraum and _UNSICHTBAR.search(text):
        stellen = list(range(len(text)))
        for m in _UNSICHTBAR.finditer(text):
            for i in range(*m.span()):
                stellen[i] = -1
        stellen = [i for i in stellen if i >= 0]
        return [(stellen[a], stellen[b - 1] + 1, ph) for a, b, ph
                in wert_spannen("".join(text[i] for i in stellen), woerterbuch, True)]
    irgendeiner, muster_je_wert = _suchplan(tuple(woerterbuch.items()), leerraum)
    if irgendeiner is None or not irgendeiner.search(text):
        return []
    belegt = [False] * len(text)
    spannen: list[tuple[int, int, str]] = []
    for ph, muster in muster_je_wert:
        for m in muster.finditer(text):
            if not any(belegt[m.start():m.end()]):
                belegt[m.start():m.end()] = [True] * (m.end() - m.start())
                spannen.append((m.start(), m.end(), ph))
    return sorted(spannen)
