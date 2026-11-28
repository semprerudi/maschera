#!/usr/bin/env python3
"""Schreibweisen: einzelne Formen, die nicht durchrutschen duerfen, MIT Modell.

    python3 tests/test_schreibweisen.py

Die Leckrate misst im Durchschnitt ueber Golddokumente und synthetische
Texte. Eine seltene Form, `+41 (0)44 …` oder eine E-Mail mit Umlaut, faellt
dort nicht auf, auch wenn sie jedes Mal leckt. Die Gegenpruefung vom
27.11.2026 fand fuenf solche Formen. Diese Sammlung haelt jede einzeln fest,
in den vier Sprachen, und waechst mit jedem Befund.

Je Zeile: der Text und die Stuecke, die danach NICHT mehr im Klartext stehen
duerfen. Geprueft wird der ganze Weg (`filter_text` mit dem Modell), nicht
nur ein Muster: was das Modell faengt, zaehlt auch.

Ohne Modell meldet sich die Pruefung mit UEBERSPRUNGEN; ohne Modell leckt
ohnehin jeder Name.

Alle Namen, Nummern und Adressen sind erfunden. IBAN, AHV und Karten tragen
gueltige Pruefziffern, sonst pruefte die Sammlung die Pruefziffer statt der
Schreibweise.
"""
from __future__ import annotations

import sys
from pathlib import Path

WURZEL = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(WURZEL), str(WURZEL / "tools")]

from core import modell  # noqa: E402

ORT = modell.suche(modell.manifest("ch")["name"])
if ORT is None:
    print("UEBERSPRUNGEN: kein Modell (runs/ oder ~/.local/share/maschera/modelle/)")
    raise SystemExit(0)

from core.inference import filter_text  # noqa: E402
from evaluate_model import TorchScorer  # noqa: E402
from packs import load_pack  # noqa: E402

PACK = load_pack("ch")
SCORER = TorchScorer(str(ORT), 512)

# (Text, Stuecke, die nicht stehen bleiben duerfen)
SAMMLUNG: list[tuple[str, tuple[str, ...]]] = [
    # --- IBAN
    ("IBAN: CH93 0076 2011 6238 5295 7", ("6238", "2957")),
    ("IBAN: ch93 0076 2011 6238 5295 7", ("6238", "2957")),
    ("IBAN: CH93 00762011623852957", ("00762011623852957",)),
    ("IBAN: DE89 37040044 0532013000", ("37040044", "0532013000")),
    ("Compte IBAN FR76 3000 6000 0112 3456 7890 189", ("3456", "7890")),
    # --- Telefon
    ("Tel. +41 (0)44 500 12 34", ("500 12 34",)),
    ("Téléphone : 0041 (0)21 312 45 67", ("312 45 67",)),
    ("Telefono 091 825 44 10", ("825 44 10",)),
    ("Phone +41 79 123 45 67", ("123 45 67",)),
    ("Mobile: 079/123.45.67", ("123.45.67",)),
    # --- E-Mail
    ("Mail an andré.brülhart@beispiel.ch", ("brülhart", "andré")),
    ("Écrire à info@müller-bau.ch", ("müller-bau",)),
    ("Contatto: giulia.rossi@comune-esempio.ch", ("giulia", "rossi")),
    # --- AHV
    ("AHV-Nr. 756.9217.0769.85", ("9217", "0769")),
    ("No AVS 756-9217-0769-85", ("9217", "0769")),
    ("AHV 7569217076985", ("7569217076985",)),
    ("AHV 756/9217/0769/85", ("9217", "0769", "/85")),
    # --- Kontrollschild und Karten
    ("Kontrollschild ZH 123 456", ("123 456", "456")),
    ("Plaque VD 12345", ("12345",)),
    ("Karte 3782 822463 10005", ("822463", "10005")),
    ("Carta 4111 1111 1111 1111", ("1111 1111",)),
    # --- Betraege (Gegenpruefung 28.11.2026, mittel)
    ("Rechnung über EUR 12.500,00 fällig.", (".500,00", "12.500")),
    ("Guthaben: CHF 125.5", ("125.5", ".5")),
    ("Montant dû : Frs. 1'200.–", ("1'200",)),
    ("Il versamento di Frs. 2'400.– è arrivato.", ("2'400",)),
    ("Am 12.5.2026 wurden CHF 30 überwiesen.", ("CHF 30",)),
    # --- Postleitzahl und Ort
    ("Adresse: Bahnhofstrasse 4, 3011 Bern", ("Bahnhofstrasse", "3011")),
    ("Route de la Gare 12, 1024 Écublens", ("Route de la Gare", "1024")),
    ("Via Cantonale 3, 6900 Lugano", ("Via Cantonale", "6900")),
    # --- Datum in vier Sprachen
    ("Geboren am 15. Januar 1985.", ("15. Januar 1985",)),
    ("Geboren am 15.01.1985.", ("15.01.1985",)),
    ("Né le 1er janvier 1985 à Lausanne.", ("1er janvier 1985",)),
    ("Nata il 1° maggio 1985 a Bellinzona.", ("1° maggio 1985",)),
    ("Born on March 15, 1985 in Zurich.", ("March 15, 1985",)),
    # --- Familienrolle direkt vor dem Namen (Gegenpruefung 27.11.2026)
    # Im Zusammenhang wie im Bericht: allein meldet ch-v71f «fille» gar nicht als
    # Rolle, das ist eine Grenze des Modells, nicht des Zusammenfuehrens.
    ("Je vous écris au sujet de ma fille Léa Mercier. Mon beau-frère "
     "Marc-Antoine Delacroix est menuisier.",
     ("fille", "Léa", "Mercier", "beau-frère", "Marc-Antoine", "Delacroix")),
    # --- Namen in Formen, die die Weitergabe nicht kennt
    ("Frau Andrea Brülhart meldete sich. BRÜLHART bestätigte Brülharts Antrag.",
     ("Andrea", "BRÜLHART", "Brülharts")),
]

failures: list[str] = []
print("1. Jede Schreibweise ist ganz maskiert")
for text, stuecke in SAMMLUNG:
    maskiert = filter_text(text, PACK, SCORER).masked
    rest = [s for s in stuecke if s in maskiert]
    if rest:
        failures.append(f"{text!r}: Rest {rest} -> {maskiert!r}")
        print(f"   FEHL {text!r:<60} -> {maskiert!r}")
if not failures:
    print(f"   OK   {len(SAMMLUNG)} Schreibweisen, kein Rest im Klartext")

print()
if failures:
    print(f"{len(failures)} Pruefung(en) fehlgeschlagen.")
    raise SystemExit(1)
print("Schreibweisen in Ordnung.")
