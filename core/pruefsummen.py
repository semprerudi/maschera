"""Pruefsummen, die nicht an ein Land gebunden sind (seit 2.7.0).

Die IBAN (ISO 13616) gilt in jedem Land gleich. Sie stand im Schweizer
Pack, und der Kern holte sie von dort (`core/detectors.py`); ein zweiter
Pack haette dafuer den Schweizer importieren muessen. Laenderpruefungen
(AHV-Nummer, UID, GLN) bleiben im Pack.
"""
from __future__ import annotations

import re

_NON_ALNUM = re.compile(r"[^0-9A-Za-z]")


def is_valid_iban(value: str, countries: tuple[str, ...] = ("CH", "LI")) -> bool:
    """IBAN nach ISO 13616. Standardmässig auf CH/LI beschränkt (21 Zeichen)."""
    iban = _NON_ALNUM.sub("", value).upper()
    if len(iban) < 15 or len(iban) > 34:
        return False
    if not iban[:2].isalpha() or not iban[2:4].isdigit():
        return False
    if countries and iban[:2] not in countries:
        return False
    if iban[:2] in ("CH", "LI") and len(iban) != 21:
        return False
    rearranged = iban[4:] + iban[:4]
    numeric = "".join(
        str(ord(c) - 55) if c.isalpha() else c for c in rearranged
    )
    if not numeric.isdigit():
        return False
    return int(numeric) % 97 == 1
