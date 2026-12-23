"""Die Wortlisten eines Packs, wie die Nachbearbeitung sie braucht.

Quelle ist `packs/<pack>/nachbearbeitung.yaml`. Wer nachbearbeitet, bekommt die
Listen als Argument (`listen`) und holt sie nicht beim Import: bis 3.0.0 galten
fuer jedes Pack die Woerter des Packs, das beim Start aktiv war (Gemini G10).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, fields
from functools import cached_property
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from packs import Pack


def _oder(woerter: frozenset[str]) -> str:
    """Die Woerter als Auswahl fuer ein Muster, das laengste zuerst."""
    return "|".join(re.escape(w) for w in sorted(woerter, key=lambda w: (-len(w), w)))


@dataclass(frozen=True)
class Woerter:
    """Ein Feld je Eintrag der Datei. Klein geschrieben verglichen, ausser
    `titel_form`, `mehrzahl`, `berufsendungen` und `alterswoerter`."""

    # Tags, deren Teile zusammengehoeren, wenn sie nur Leerraum oder ein
    # Bindestrich trennt: «consigliere» + «federale» ist EIN Titel. Nicht fuer
    # Namen oder Orte: «Bern Zuerich» in einer Liste sind zwei.
    tags_zusammenhaengend: frozenset[str]
    # Angehaengte Tags des zweiten Kopfs: in `merge` nachrangig (siehe dort).
    tags_nachrang: frozenset[str]
    # Namen, neben denen ein angehaengtes Tag seinen Rest behaelt (`merge`).
    tags_namen: frozenset[str]
    # Dazu behaelt eine angehaengte Spanne ihren Rest auch gegen diese Tags.
    tags_rest_gegen: frozenset[str]

    # Kuerzel aus Projekten und Verwaltung: immer eine Funktion, nie eine Firma.
    rollenkuerzel: frozenset[str]
    # Allein nie ein Personendatum: Artikel, Praepositionen, Anreden, allgemeine
    # Personenwoerter. Das Modell markiert sie als Name oder Firma («Der»,
    # «Una», «Mme», «Kollegin»).
    leerwoerter: frozenset[str]
    # Gliederung von Sitzungs- und Geschaeftsunterlagen. In einem laengeren
    # Treffer bleiben sie stehen; die Regel greift nur beim GANZEN Treffer.
    gliederwoerter: frozenset[str]
    # Monat nach einem Zeitwort («seit Juli»): kein Name.
    monate: frozenset[str]
    zeitwoerter: frozenset[str]
    zimmerwoerter: frozenset[str]
    bindewoerter: frozenset[str]
    # Titel und Anreden vor einem Personennamen, ohne Schlusspunkt. Das Modell
    # nennt «Dr. Marco Berset» oder «l'Avv. Matteo Fontana» oft eine Firma oder
    # Funktion; bleibt die im Klartext, stuende der Name ganz da.
    titel: frozenset[str]
    # Abgekuerzte Anreden in genau dieser Schreibweise («M. Lenoir», «RA Kurt
    # Bühler»): klein waeren «m.» und «fr.» zu viel (Initiale, Franken).
    titel_form: frozenset[str]
    # Fachrichtung nach dem Titel, nur klein geschrieben («Dr. med. Hans»):
    # gross ist «Med» eher ein Firmenname.
    titel_klein: frozenset[str]
    # Nach einer Anrede in der Mehrzahl geht der Name ueber «und» weiter («MM.
    # Dubois et Favre»).
    mehrzahl: frozenset[str]
    # Nur die Anreden aus `titel`: «Professorin» kann eine Funktion sein und
    # darf nicht wegfallen.
    anreden: frozenset[str]
    anrede_kurz: frozenset[str]
    # Bleibt von einem Treffer nur das und die Anrede uebrig («z.H. Frau»),
    # faellt er weg; sonst truege die Propagation «Frau» als Firma in jede
    # Anrede des Briefs.
    zuhanden: frozenset[str]
    # Machen einen Treffer zur Firma, auch nach einem Titel («Dr. Weber
    # Consulting»). Dieselbe Liste wie das Muster fuer Firmennamen mit
    # Bindeglied in `patterns.yaml`, dazu haeufige Firmenwoerter.
    firmenwoerter: frozenset[str]
    # In einer ORG-Kette nie ein Personenname.
    orgwoerter: frozenset[str]
    orte: frozenset[str]
    # Woerter direkt vor einem Ort («lebt in Aarau», `orte_im_klartext`).
    vor_ort: frozenset[str]
    # Woerter innerhalb eines Ortsnamens (`orte_und_vornamen`).
    ortsteile: frozenset[str]
    # Verbindung zweier Namen im selben Treffer.
    und: frozenset[str]
    # Verbindung von Person und Firma in einem Treffer.
    verbinder: frozenset[str]
    vor_firma: frozenset[str]
    # Ein Partikel macht keinen Namen; er verlaengert nur einen, der direkt
    # nach einem Vornamen steht.
    partikel: frozenset[str]
    partikel_apostroph: frozenset[str]
    # Eine Funktion vor einem Namen erkennen. Nur als Ausnahme gebraucht: ein
    # Treffer laesst einen Namen zu, er macht keinen.
    berufsendungen: frozenset[str]
    alterswoerter: frozenset[str]
    webendungen: frozenset[str]

    @cached_property
    def rest_gegen(self) -> frozenset[str]:
        """Gegen diese Tags behaelt eine angehaengte Spanne ihren Rest."""
        return self.tags_namen | self.tags_rest_gegen

    @cached_property
    def partikel_muster(self) -> re.Pattern[str]:
        return re.compile(rf"(?:{_oder(self.partikel_apostroph)})['’](?=[A-ZÀ-Ý])", re.I)

    @cached_property
    def vor_firma_muster(self) -> re.Pattern[str]:
        return re.compile(rf"\s(?:{_oder(self.vor_firma)})\s+")

    @cached_property
    def kette_trenner(self) -> re.Pattern[str]:
        binde = _oder(self.und | self.vor_firma)
        # `(?<!\s)`: ein langer Leerraum wird nur einmal versucht, nicht ab jedem
        # seiner Zeichen (Gegenlese 23.12.2026).
        return re.compile(rf"(?<!\s)\s*[,;/]\s*(?:(?:{binde})\s+)?|(?<!\s)\s+(?:{binde})\s+")

    @cached_property
    def ort_nach_wort(self) -> re.Pattern[str]:
        """«[Frau Brunner lebt in] [Büren an der Aare]»: ein gross geschriebenes
        Wort nach einem Ortswort, dazu hoechstens zwei weitere. Klein geschrieben
        gehoert nur dazu, was in Ortsnamen steht: «in Genf sucht» endet nach
        «Genf» (Gemini N6)."""
        gross = r"[A-ZÀ-Ý][\w'’.-]*"
        return re.compile(rf"(?:^|(?<=\s))(?i:{_oder(self.vor_ort)})\s+"
                          rf"({gross}(?:[ \u00a0](?:(?:{_oder(self.ortsteile)})[ \u00a0]){{0,2}}{gross}){{0,2}})")

    @cached_property
    def binde_am_ende(self) -> re.Pattern[str]:
        return re.compile(rf"(?<!\s)\s+(?:{_oder(self.und | self.vor_firma)})\s*$")

    @cached_property
    def weiterer_ort(self) -> re.Pattern[str]:
        """« und Thun», «, Chur»: das naechste Glied einer Aufzaehlung."""
        return re.compile(rf"(?:,\s+|\s+(?:{_oder(self.und | {'sowie', 'ou', 'o', 'oder', 'or'})})\s+)"
                          r"([A-ZÀ-Ý][\w’'-]*)")

    @cached_property
    def alter_klammer(self) -> re.Pattern[str]:
        """«Deniz (7)», «Ela Kaya (4 ans)»: nur die Zahl ist das Alter."""
        return re.compile(rf"[ \u00a0]\((\d{{1,3}})(?:[ \u00a0-]?(?:{_oder(self.alterswoerter)}))?\)")

    @cached_property
    def webname(self) -> re.Pattern[str]:
        """Eine Webadresse ohne «https://» und «www.»: nur mit bekannter Endung,
        sonst waere jeder Satz ohne Leerzeichen nach dem Punkt eine."""
        return re.compile(
            r"(?<![\w@.-])(?:[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?\.)+"
            rf"(?:{_oder(self.webendungen)})(?![\w@-]|\.\w)")


def woerter(pack: Pack) -> Woerter:
    """Die Listen dieses Packs. Fehlt eine in seiner Datei, ist sie leer: ein
    Pack ohne «Zimmerwoerter» hat diese Regel eben nicht."""
    roh = pack.get_nachbearbeitung()
    namen = {f.name for f in fields(Woerter)}
    fremd = set(roh) - namen
    if fremd:
        raise ValueError(f"nachbearbeitung.yaml: unbekannte Listen {sorted(fremd)}")
    return Woerter(**{n: roh.get(n, frozenset()) for n in namen})
