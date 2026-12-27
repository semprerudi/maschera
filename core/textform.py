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
from collections.abc import Mapping

from core.wortsuche import fest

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


_TRENNSTELLE = re.compile(r"([^\W\d_])[-\u00ad\u2010][ \t]?\n([^\W\d_]+)")
_ADRESSTEIL = re.compile(r"[@/.\d]\S*\Z")


def trennungen_fuegen(text: str, bleibt: frozenset[str]) -> tuple[str, list[int]]:
    """Woerter wieder ganz machen, die am Zeilenende getrennt sind, und je
    Zeichen des Ergebnisses die Stelle im Ausgangstext.

    Fuer PDF: dort steht «Zusam-» und «menhang» auf zwei Zeilen, und die
    Bruchstuecke hielt das Modell fuer Namen (Meldung 23.12.2026, ein
    Zeitungsartikel in Spalten). Getrennt wird nur zwischen Kleinbuchstaben:
    «Meier-» und «Mueller» bleibt ein Doppelname. `bleibt`: Woerter, vor denen
    der Strich ein Ergaenzungsstrich ist («Kinder- und Jugendheim»). Adressen
    (Punkt, Schraegstrich, @) behalten ihren Strich."""
    fort: set[int] = set()
    for m in _TRENNSTELLE.finditer(text):
        if (m[1].islower() and m[2][0].islower() and m[2] not in bleibt
                and not _ADRESSTEIL.search(text[max(0, m.start() - 80):m.end(1)])):
            fort.update(range(m.end(1), m.start(2)))
    karte = [i for i in range(len(text)) if i not in fort]
    return "".join(text[i] for i in karte), karte


# Mindestens vier einzelne Buchstaben mit je einem Leerzeichen dazwischen.
_GESPERRT = re.compile(r"(?<![^\s(«\"])[^\W\d_](?:[ \u00a0][^\W\d_]){3,}(?![^\s,.;:)»\"])")


def sperrung_fuegen(text: str) -> tuple[str, list[int]] | None:
    """«R e n a t e  Z u m s t e g» als «Renate Zumsteg», dazu je Zeichen die
    Stelle im Ausgangstext, oder None, wenn nichts gesperrt geschrieben ist.

    Nur fuer die Erkennung: Briefkoepfe setzen Namen gesperrt, und das Modell
    liess davon je nach Schreibweise bis zu vier von fuenf offen (gemessen
    24.12.2026). Der Text selbst bleibt, wie er ist. Wo auf einen kleinen ein
    grosser Buchstabe folgt, beginnt ein neues Wort."""
    fort: set[int] = set()
    for m in _GESPERRT.finditer(text):
        fort.update(i for i in range(m.start() + 1, m.end(), 2)
                    if not (text[i - 1].islower() and text[i + 1].isupper()))
    if not fort:
        return None
    karte = [i for i in range(len(text)) if i not in fort]
    return "".join(text[i] for i in karte), karte


# Seit 3.0.0 hier und nicht im Dienst: auch der Leseprozess maskiert Bueroformate
# ueber das Woerterbuch (`buero_maske.py`), mit derselben Regel.

_PLATZHALTER = re.compile(r"\[?\b([A-Z][A-Z0-9_]*_\d+[a-z]*)\b\]?")


def wert_spannen(text: str, woerterbuch: Mapping[str, str],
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
    werte = fest(woerterbuch)
    # Belegt je Stelle, erst wenn etwas vorkommt: die meisten Texte sind
    # kurze Attribute ohne Treffer.
    belegt: bytearray | None = None
    spannen: list[tuple[int, int, str]] = []
    for nr, orte in werte.plan(leerraum).treffer(text):
        if belegt is None:
            belegt = bytearray(len(text))
        for von, bis in orte:
            if not any(belegt[von:bis]):
                belegt[von:bis] = b"\1" * (bis - von)
                spannen.append((von, bis, werte.reihe[nr][0]))
    if spannen and "_" in text:
        # Die 5 in «[FULLNAME_5]» ist nicht die Hausnummer 5: die Kontrolle
        # der fertigen Datei meldete sonst einen Rest (23.12.2026). Nur
        # Platzhalter dieses Woerterbuchs, auch ohne Klammern (Blattnamen).
        eigene = [m.span() for m in _PLATZHALTER.finditer(text) if f"[{m[1]}]" in werte]
        spannen = [s for s in spannen if not any(a <= s[0] and s[1] <= b for a, b in eigene)]
    return sorted(spannen)
