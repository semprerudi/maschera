"""Regeln nach dem Modell: Spannen geraderuecken, teilen, umbenennen, verwerfen.

Jede Regel nimmt Text, Spannen und die Wortlisten des Packs (`core/woerter.py`)
und gibt Spannen zurueck. Reihenfolge und Vorrang stehen in `core/inference.py`.
"""
from __future__ import annotations

from core.nachbearbeitung.grenzen import auf_kennungen, auf_wortgrenzen
from core.nachbearbeitung.formen import formen_pruefen, ORG_KETTE
from core.nachbearbeitung.angleichen import (
    alter_nach_namen,
    beschriftung_frei,
    feldnamen_frei,
    namen_angleichen,
    orte_und_vornamen,
    sachwoerter,
    strassen_ganz,
    webname_ganz,
    zeitmarken_frei,
)
from core.nachbearbeitung.klartext import (
    EINZELN_AB,
    firma_hinter_person,
    firma_statt_ort,
    namen_im_klartext,
    ORT_ALLEIN,
    ORT_NACH_WORT,
    orte_im_klartext,
    PAAR_AB,
    PERSON_AB,
    VORN_AB,
)

__all__ = [
    "alter_nach_namen",
    "auf_kennungen",
    "auf_wortgrenzen",
    "beschriftung_frei",
    "EINZELN_AB",
    "feldnamen_frei",
    "firma_hinter_person",
    "firma_statt_ort",
    "formen_pruefen",
    "namen_angleichen",
    "namen_im_klartext",
    "ORG_KETTE",
    "ORT_ALLEIN",
    "ORT_NACH_WORT",
    "orte_im_klartext",
    "orte_und_vornamen",
    "PAAR_AB",
    "PERSON_AB",
    "sachwoerter",
    "strassen_ganz",
    "VORN_AB",
    "webname_ganz",
    "zeitmarken_frei",
]
