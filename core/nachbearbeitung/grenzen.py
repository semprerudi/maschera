"""Spannen auf ganze Woerter und ganze Kennungen ziehen."""
from __future__ import annotations

from core.masking import Span

# ---------------------------------------------------------------------------
# Wortgrenzen
# ---------------------------------------------------------------------------
_BINDESTRICHE = set("-‐‑")


def _wortzeichen(c: str) -> bool:
    return c.isalnum() or c in "_'’"


def auf_wortgrenzen(text: str, spans: list[Span],
                    grenze: int = 50) -> tuple[list[Span], int]:
    """Modellspannen, die MITTEN in einem Wort beginnen oder enden, ausdehnen.

    Das Modell sagt auf Tokenebene vorher. Bei Text ausserhalb seines
    Trainingsbereichs — etwa italienischer und franzoesischer Fliesstext —
    schlaegt es auf einzelnen Subwort-Stuecken an:

        Settore giuri[ORG_1]e vigil[ORG_2]      (giuridico, vigilanza)
        m'inté[VOTING_RIGHTS_1]ait              (m'intéresserait)

    Ein Platzhalter, der Vollstaendigkeit vortaeuscht, waehrend Zeichen
    daneben im Klartext stehen — bei einem Namen waere es ein Leck.

    **Ausdehnen, nicht verwerfen.** Verwerfen waere die Wette, dass die
    Vorhersage falsch ist; ausdehnen ist die sichere Richtung — im Zweifel
    MEHR maskieren. Ein zuviel maskiertes Wort ist haesslich, ein zuwenig
    maskiertes ist ein Leck.

    Die Zahl der ausgedehnten Spannen ist zugleich eine Diagnose: steigt sie,
    sieht das Modell Text, den es nicht kennt.

    Ein Bindestrich zwischen zwei Buchstaben haelt ein Wort zusammen
    (seit 2.10.0): «Arrière-grand-père», «Beau-frère», «Sister-in-law»,
    «Farvagny-le-Petit» blieben sonst zur Haelfte stehen, wenn das Modell
    nur ein Glied traf (synthetische Messung 9.12.2026).
    """
    def bindestrich(i: int) -> bool:
        return (0 < i < len(text) - 1 and text[i] in _BINDESTRICHE
                and text[i - 1].isalpha() and text[i + 1].isalpha())

    out: list[Span] = []
    erweitert = 0
    for s in spans:
        a, b = s.start, s.end
        while a > 0 and a > s.start - grenze:
            if _wortzeichen(text[a - 1]) and _wortzeichen(text[a]):
                a -= 1
            elif a > 1 and bindestrich(a - 1) and text[a].isalpha():
                a -= 2
            else:
                break
        while b < len(text) and b < s.end + grenze:
            if _wortzeichen(text[b]) and _wortzeichen(text[b - 1]):
                b += 1
            elif bindestrich(b) and text[b - 1].isalpha():
                b += 2
            else:
                break
        if (a, b) != (s.start, s.end):
            erweitert += 1
        out.append(Span(s.tag, a, b, source=s.source))
    return out, erweitert

# Kennungen: Aktenzeichen, Patienten-, Ausweis-, Kartennummern. Sie bestehen
# aus Ziffern und Buchstaben mit Punkt, Strich und Schraegstrich dazwischen
# («526.4-1441/3/2/1»). Das Modell traf davon oft nur ein Stueck, und der Rest
# stand im Klartext neben dem Platzhalter.
# Welche Tags Kennungen sind, sagt der Pack (`kennung: true`, seit 2.7.0).
_KENNUNGSZEICHEN = set("./-_")


def auf_kennungen(text: str, spans: list[Span], kennungen: set[str],
                  grenze: int = 60) -> tuple[list[Span], int]:
    """Kennungs-Spannen auf die ganze zusammenhaengende Nummer ausdehnen.

    Wie `auf_wortgrenzen`, aber ueber Punkt, Strich und Schraegstrich hinweg:
    die laufen in einer Kennung durch, in einem Wort nicht. Ein Satzzeichen
    am Ende («… 2024-77310.») gehoert nicht dazu. Eine Spanne ohne Ziffer und
    ohne Buchstaben (nur «-» oder «/») faellt weg, wenn sie sich nicht zu einer
    Nummer ausdehnen laesst: sie verdeckt nichts und taeuscht Schutz vor.
    """
    def zeichen(c: str) -> bool:
        return c.isalnum() or c in _KENNUNGSZEICHEN

    out: list[Span] = []
    erweitert = 0
    for s in spans:
        if s.tag not in kennungen:
            out.append(s)
            continue
        a, b = s.start, s.end
        while a > 0 and a > s.start - grenze and zeichen(text[a - 1]):
            a -= 1
        while b < len(text) and b < s.end + grenze and zeichen(text[b]):
            b += 1
        while b > a and text[b - 1] in _KENNUNGSZEICHEN:
            b -= 1
        while a < b and text[a] in _KENNUNGSZEICHEN:
            a += 1
        if not any(c.isalnum() for c in text[a:b]):
            continue
        if (a, b) != (s.start, s.end):
            erweitert += 1
        out.append(Span(s.tag, a, b, source=s.source))
    return out, erweitert

# Was am Rand eines Modelltreffers nichts zu suchen hat: Satzzeichen, die
# zwischen Eintraegen stehen, und lose Anfuehrungszeichen. Ein Punkt am Ende
