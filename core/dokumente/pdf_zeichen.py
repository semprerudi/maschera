"""Jede Zeichenkette im Seiteninhalt auf ein Zeichen kuerzen, vor dem Schwaerzen.

Warum (Befund 18.12.2026): PyMuPDF ab 2.0 verschiebt beim
Entfernen von Text den Rest der Zeile nach links, um die Breite des ersten
entfernten Zeichens. Nimmt die Redaktion «14.03.2026» aus «am 14.03.2026 hat
Frau», steht danach das «h» von «hat» unter dem Balken. Gemessen: 1.28.2
richtig, 2.0 bis 2.3 falsch, bei Word-, LibreOffice- und PyMuPDF-PDF. Zurueck
auf 1.28 geht nicht (Brotli, EN-033). Kein Leck, aber eine kaputte Seite.

Steht jedes Zeichen in einer eigenen Zeichenkette, rechnet MuPDF richtig
(gemessen: 0,0 Verschiebung). Aus `<0405060708>Tj` wird deshalb
`[<04><05><06><07><08>]TJ`, aus `[(ab)-3(cd)]TJ` wird `[<61><62>-3<63><64>]TJ`.
Das zeichnet dasselbe: aneinander stehende Zeichenketten ohne Zahl dazwischen
laufen ohne Abstand weiter.

Die Laenge eines Zeichens kommt aus der Schrift: einfache Schriften ein Byte,
Type0 mit Identity-H oder Identity-V zwei. Bei jeder anderen Codierung
bleibt die Zeichenkette, wie sie ist (dann verschiebt sich wie vorher etwas,
aber nichts wird falsch zerlegt). Kann der Strom nicht gelesen werden, bleibt
er ganz unveraendert. Formulare (Form XObjects) bleiben ebenfalls, wie sie
sind.
"""
from __future__ import annotations

import re
from typing import Any

_LEER = b" \t\r\n\f\x00"
_TRENNER = b"()<>[]{}/%"
_ESCAPE = {ord("n"): 10, ord("r"): 13, ord("t"): 9, ord("b"): 8, ord("f"): 12,
           ord("("): 40, ord(")"): 41, ord("\\"): 92}
_EI = re.compile(rb"[ \t\r\n\f\x00]EI(?=[ \t\r\n\f\x00]|$)")


def _literal(strom: bytes, i: int) -> tuple[int, bytes]:
    """Eine Zeichenkette `( … )` ab `i`: Ende und Inhalt."""
    aus = bytearray()
    tiefe, i = 1, i + 1
    while True:
        c = strom[i]
        if c == 92:  # Rueckstrich
            d = strom[i + 1]
            if d in _ESCAPE:
                aus.append(_ESCAPE[d])
                i += 2
            elif 48 <= d <= 55:
                j = i + 1
                while j < i + 4 and 48 <= strom[j] <= 55:
                    j += 1
                aus.append(int(strom[i + 1:j], 8) & 0xFF)
                i = j
            elif d == 13:
                i += 3 if strom[i + 2:i + 3] == b"\n" else 2
            elif d == 10:
                i += 2
            else:
                aus.append(d)
                i += 2
            continue
        if c == 40:
            tiefe += 1
        elif c == 41:
            tiefe -= 1
            if tiefe == 0:
                return i + 1, bytes(aus)
        if c == 13:  # Zeilenende im Text gilt als \n
            aus.append(10)
            i += 2 if strom[i + 1:i + 2] == b"\n" else 1
            continue
        aus.append(c)
        i += 1


def _einzeln(wert: bytes, laenge: int) -> bytes:
    return b"".join(b"<" + wert[k:k + laenge].hex().encode() + b">"
                    for k in range(0, len(wert), laenge))


def zerlegen(strom: bytes, laengen: dict[str, int | None],
             schrift: int | None = None) -> tuple[bytes, int | None]:
    """Den Strom mit Einzelzeichen; dazu die Schrift am Ende (fuer den
    naechsten Strom derselben Seite). Wirft bei einem unlesbaren Strom."""
    ersatz: list[tuple[int, int, bytes]] = []
    operanden: list[tuple[str, int, int, Any]] = []
    stapel: list[int | None] = []
    i, n = 0, len(strom)
    while i < n:
        c = strom[i]
        if c in _LEER:
            i += 1
        elif c == 37:  # %
            while i < n and strom[i] not in b"\r\n":
                i += 1
        elif c == 40:  # (
            j, wert = _literal(strom, i)
            operanden.append(("s", i, j, wert))
            i = j
        elif c == 60 and strom[i + 1:i + 2] == b"<":
            operanden.append(("d", i, i + 2, None))
            i += 2
        elif c == 60:
            j = strom.index(b">", i)
            roh = bytes(x for x in strom[i + 1:j] if x not in _LEER)
            if len(roh) % 2:
                roh += b"0"
            operanden.append(("s", i, j + 1, bytes.fromhex(roh.decode("ascii"))))
            i = j + 1
        elif c == 62:  # >>
            i += 2
        elif c in b"[]{}":
            operanden.append(("k", i, i + 1, chr(c)))
            i += 1
        elif c == 47:  # /Name
            j = i + 1
            while j < n and strom[j] not in _LEER and strom[j] not in _TRENNER:
                j += 1
            operanden.append(("n", i, j, strom[i + 1:j].decode("latin-1")))
            i = j
        else:
            j = i
            while j < n and strom[j] not in _LEER and strom[j] not in _TRENNER:
                j += 1
            wort = strom[i:j]
            if j == i:
                raise ValueError(f"unerwartetes Zeichen bei {i}")
            if re.fullmatch(rb"[+-]?(\d+\.?\d*|\.\d+)", wort) or wort in (b"true", b"false", b"null"):
                operanden.append(("z", i, j, wort))
                i = j
                continue
            if wort == b"Tf" and len(operanden) >= 2 and operanden[-2][0] == "n":
                schrift = laengen.get(operanden[-2][3])
            elif wort == b"q":
                stapel.append(schrift)
            elif wort == b"Q" and stapel:
                schrift = stapel.pop()
            elif wort == b"Tj" and schrift and operanden and operanden[-1][0] == "s":
                _, a, _b, wert = operanden[-1]
                if len(wert) > schrift and len(wert) % schrift == 0:
                    ersatz.append((a, j, b"[" + _einzeln(wert, schrift) + b"]TJ"))
            elif wort == b"TJ" and schrift:
                for art, a, b, wert in operanden:
                    if art == "s" and len(wert) > schrift and len(wert) % schrift == 0:
                        ersatz.append((a, b, _einzeln(wert, schrift)))
            elif wort == b"ID":  # Bild im Strom: Daten bis «EI» ueberspringen
                m = _EI.search(strom, j + 1)
                if not m:
                    raise ValueError("Bild im Strom ohne EI")
                j = m.end()
            operanden = []
            i = j
    if not ersatz:
        return strom, schrift
    aus = bytearray()
    stand = 0
    for a, b, neu in sorted(ersatz):
        aus += strom[stand:a] + neu
        stand = b
    aus += strom[stand:]
    return bytes(aus), schrift


def _laengen(seite: Any) -> dict[str, int | None]:
    """Je Schriftname der Seite die Laenge eines Zeichens in Byte."""
    aus: dict[str, int | None] = {}
    for f in seite.get_fonts(full=True):
        _xref, _ext, typ, _name, name, codierung, verweis = f[:7]
        if verweis:  # gehoert zu einem Formular, nicht zur Seite
            continue
        if typ == "Type0":
            aus[name] = 2 if codierung in ("Identity-H", "Identity-V") else None
        else:
            aus[name] = 1
    return aus


def seite_zerlegen(dok: Any, seite: Any) -> None:
    """Alle Inhaltsstroeme der Seite mit Einzelzeichen. Ein Strom, der sich
    nicht lesen laesst, bleibt unveraendert, und mit ihm der Rest der Seite
    (die Schrift waere danach unbekannt)."""
    laengen = _laengen(seite)
    schrift: int | None = None
    for xref in seite.get_contents():
        alt = dok.xref_stream(xref)
        try:
            neu, schrift = zerlegen(alt, laengen, schrift)
        except (ValueError, IndexError, UnicodeDecodeError):
            return
        if neu != alt:
            dok.update_stream(xref, neu)
