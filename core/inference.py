"""Inferenz: die drei Stufen zusammenführen (SPEC §3, §4).

Das ist das Stück, das aus Modell und Mustern den eigentlichen Filter macht.

Reihenfolge und Vorrang:

  Stufe 1  Prüfsumme. Gültig -> maskieren, auch wenn das Modell schweigt.
           Ungültig -> verwerfen, auch wenn das Modell anschlägt.
           Schlägt alles andere.

  Stufe 2  Regex mit Kontextanker. Vorschlag, kein Vetorecht. Verstärkt einen
           Modelltreffer und kann allein stehen.

  Stufe 3  Modell. Entscheidet über die Schwelle aus dem Fehlerbudget:
           R = 0.30, A = 0.50, P = 0.70 — Recall-first-Tags dürfen schon bei
           geringer Sicherheit maskieren, Precision-first-Tags erst bei hoher.

Das Modell ist **austauschbar**. `Scorer` (`core/laeufer.py`) ist ein Protokoll, kein Import: die
Zusammenführung ist damit ohne ONNX, ohne torch und ohne Gewichte testbar —
und genau hier liegen die Fehler, die man sonst erst im Betrieb sieht.
"""

from __future__ import annotations

from bisect import bisect_right, insort
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any

from core.felder import beschriftete_felder
from core.laeufer import Scored, Scorer
from core.masking import MaskResult, Span, mask
from core.nachbearbeitung import (alter_nach_namen, auf_kennungen, auf_wortgrenzen, beschriftung_frei, feldnamen_frei,
                                  firma_hinter_person, firma_statt_ort, formen_pruefen, namen_angleichen,
                                  namen_im_klartext, orte_im_klartext, orte_und_vornamen,
                                  sachwoerter, strassen_ganz, webname_ganz, zeitmarken_frei)
from core.recognizers import recognize
from core.textform import sperrung_fuegen
from core.woerter import Woerter, woerter

if TYPE_CHECKING:
    from core.user_rules import Regel
    from packs import Pack


@dataclass
class FilterResult:
    masked: str
    dictionary: dict[str, str]
    spans: list[Span]
    dropped: list[tuple[str, str, str]]  # (Tag, Wert, Grund)
    erweitert: int = 0   # Modellspannen, die auf Wortgrenzen gezogen wurden

    def to_json(self, **kw: Any) -> str:
        return self.dictionary and __import__("json").dumps(
            self.dictionary, ensure_ascii=False, **kw
        ) or "{}"


def _modell_filtern(text: str, model_spans: list[Scored], pack: Pack,
                    thresholds: dict[str, float],
                    dropped: list[tuple[str, str, str]],
                    stats: dict[str, Any] | None, listen: Woerter) -> list[Span]:
    """Stufe 3: Modelltreffer ueber der Schwelle, danach die Regeln nach dem
    Modell (Wortgrenzen, Kennungen, Formen, Orte und Vornamen)."""
    kept: list[Span] = []
    namensschwelle = thresholds.get("FULLNAME", 1.0)
    for treffer in model_spans:
        limit = thresholds.get(treffer.tag)
        # Zu schwach fuer die eigene Art, aber stark genug fuer eine Person: das
        # Gewicht verteilt sich («Dr. Patrick Moser»: Firma 0.33, Person 0.48).
        # Bis 3.0.0 fiel ein solcher Name weg und blieb lesbar (Gemini G19).
        if (limit is not None and treffer.score < limit
                and treffer.person >= namensschwelle and treffer.tag not in listen.tags_nachrang
                and any(c.isalpha() for c in text[treffer.start:treffer.end])):
            treffer = replace(treffer, score=max(limit, namensschwelle, treffer.person),
                              tag=treffer.tag if treffer.tag in listen.tags_namen else "FULLNAME")
        if limit is not None and treffer.score < limit:
            dropped.append((treffer.tag, text[treffer.start:treffer.end],
                            f"unter Schwelle {limit:.2f} ({treffer.score:.2f})"))
            continue
        kept.append(Span(treffer.tag, treffer.start, treffer.end, source="model"))

    # Modellspannen auf Wortgrenzen ziehen, bevor irgendetwas zusammengefuehrt
    # wird — sonst konkurriert eine halbe Spanne mit einer ganzen und gewinnt
    # womoeglich ueber die Laenge.
    kept, erweitert = auf_wortgrenzen(text, kept)
    kept, mehr = auf_kennungen(
        text, kept, {t.tag for t in pack.get_tags() if t.kennung})
    erweitert += mehr
    kept = formen_pruefen(text, kept, listen)
    kept = orte_und_vornamen(text, kept, listen)
    if stats is not None:
        stats["erweitert"] = erweitert

    return kept


def _pruefsummen_bestaetigen(text: str, kept: list[Span], pack: Pack,
                             checksum_tags: set[str],
                             dropped: list[tuple[str, str, str]]) -> list[Span]:
    """Modelltreffer auf Pruefsummen-Tags nur mit gueltiger Pruefziffer."""
    # Modelltreffer auf einem Prüfsummen-Tag, den die Prüfung nicht bestätigt,
    # wird verworfen. Das ist die Precision-Garantie: eine "AHV-Nummer" ohne
    # gültige Prüfziffer ist keine.
    survivors: list[Span] = []
    for s in kept:
        if s.tag not in checksum_tags:
            survivors.append(s)
            continue
        value = text[s.start:s.end]
        validator = pack.get_validators().get(s.tag)
        if validator and validator(value):
            survivors.append(s)
        else:
            dropped.append((s.tag, value, "Pruefsumme ungueltig"))
    return survivors


def _vorrang(s: Span, stages: dict[str, int], listen: Woerter) -> tuple[int, int, int, int]:
    """Reihenfolge der Zusammenfuehrung: wer zuerst kommt, belegt die Stelle."""
    stage = stages.get(s.tag, 3)
    # `benutzer` steht ausdruecklich in der Tabelle, gleichrangig mit den
    # Packmustern. Ohne Eintrag zaehlte die Quelle wie das Modell und gewaenne
    # bei gleicher Laenge nur durch einen Zufall der Reihenfolge.
    # `tests/test_user_rules.py` Punkt 5 haelt alle drei Faelle fest.
    # Seit 2.7.0 gewinnt bei gleicher Laenge die eigene Regel vor dem
    # Packmuster: der Anwender hat diesen Platzhalter ausdruecklich gewollt.
    # Anlass war das neue Aktenzeichen-Muster, das «Dossier-Nr. 123» sonst
    # einer eigenen Regel fuer genau dieses Etikett wegnahm.
    rank = {"benutzer": -1, "regex": 0, "model": 1}.get(s.source, 1)
    # Reihenfolge: Stufe, dann LAENGE, dann Quelle.
    #
    # Die Laenge muss vor die Quelle. Sonst schluege ein kurzer Regextreffer
    # eine laengere, richtige Modellspanne derselben Stufe: aus "P-2024-0815"
    # (PATIENT_ID) wuerde "2024-0815" (CASE_ID), und das "P-" bliebe im
    # Klartext.
    #
    # Wo die Spannen gleich lang sind, gewinnt die Regex: dort ist sie das
    # praezisere Signal. Nur Stufe 1 (Pruefsumme) hat absoluten Vorrang.
    # Stufe 2 ist ein Vorschlag ohne Vetorecht (SPEC §3) und darf eine
    # laengere, richtige Modellspanne nicht verdraengen.
    vorrang = 1 if stage == 1 else 2
    # Seit 25.11.2026: angehaengte Tags (zweiter Kopf) kommen NACH allen
    # anderen. Ueberschneiden sie eine Spanne eines alten Tags, gewinnt das
    # alte, auch wenn die neue Spanne laenger ist. So behalten die alten
    # Tags ihr Verhalten; die neuen maskieren nur, wo sonst nichts steht.
    # Ohne das verdraengte eine lange FAMILYROLE-Spanne eine richtige
    # Strasse (STREET-Recall 0.33 statt wie ch-v63b).
    nachrang = 1 if s.tag in listen.tags_nachrang else 0
    return (vorrang, nachrang, -(s.end - s.start), rank)


def _zusammenlegen(text: str, everything: list[Span],
                   stages: dict[str, int], listen: Woerter) -> list[Span]:
    """Ueberlappungen nach Stufenvorrang aufloesen, Reste maskiert lassen."""
    # `Belegung` beantwortet «ist diese Stelle schon belegt?» mit einer Suche
    # statt mit einem Durchlauf ueber alles bisher Behaltene — sonst waechst
    # der Aufwand quadratisch mit der Textlaenge. Das Verschmelzen ist hier
    # folgenlos: was behalten wird, ueberlappt sich per Konstruktion nicht.
    from core.masking import Belegung

    final: list[Span] = []
    lage: list[tuple[int, int, str]] = []       # `final`, nach Anfang geordnet
    belegt = Belegung()
    for s in sorted(everything, key=lambda x: _vorrang(x, stages, listen)):
        if belegt.frei(s.start, s.end):
            belegt.belegen(s.start, s.end)
            insort(lage, (s.start, s.end, s.tag))
            final.append(s)
            continue
        # Verloren, aber nur zum Teil ueberdeckt: der Rest bleibt maskiert.
        # «Plaque VD 12345»: das Modell meldete «Plaque VD» als ORG, das Muster
        # «VD 12345» als PLATE. ORG war laenger und gewann, und «12345» stand
        # im Klartext (Schreibweisen-Sammlung, 27.11.2026). Ein Rest unter
        # demselben Tag ist hoechstens eine Uebermaskierung, nie ein Leck.
        # Nicht fuer die angehaengten Tags: dort gilt der Vorrang der alten
        # ohne Ausnahme (siehe oben, T-INFERENCE-Z4).
        # Fuer die angehaengten Tags nur in einem Fall: die Spanne ueberlappt
        # allein einen Namen, wie «fille Léa» neben GIVENNAME «Léa». Der zweite
        # Kopf greift dort gern ein Stueck des Namens mit, verlor ganz, und
        # «fille», «beau-frère», «zio» standen im Klartext (Gegenpruefung
        # 27.11.2026). Gegen Strasse, Ort oder Organisation bleibt der Vorrang
        # ohne Rest (T-INFERENCE-Z4): dort waere der Rest meist Fuelltext.
        #
        # Seit 2.7.0 auch gegen ORG: «Sostituto verificatore FFS» (JOBTITLE
        # 0.94) verlor gegen ORG «FFS Marco Rossi», und «Sostituto
        # verificatore» stand im Klartext. Die ORG-Spanne bleibt unangetastet,
        # maskiert wird nur, was sonst niemand deckt, hoechstens drei Woerter.
        # Gemessen (2000 synthetische Texte): JOBTITLE war mit 292 von 343
        # Lecks die groesste Quelle, meist genau dieses Kopfwort.
        if s.tag in listen.tags_nachrang:
            # Die behaltenen Spannen liegen nie uebereinander: nur der Nachbar
            # davor und alle bis zum Ende koennen sich ueberschneiden.
            i = max(0, bisect_right(lage, (s.start, len(text) + 1, "")) - 1)
            gegner = set()
            while i < len(lage) and lage[i][0] < s.end:
                if s.start < lage[i][1]:
                    gegner.add(lage[i][2])
                i += 1
            if not gegner or not gegner <= listen.rest_gegen:
                continue
        for a, b in belegt.luecken(s.start, s.end):
            while a < b and not text[a].isalnum():
                a += 1
            while b > a and not text[b - 1].isalnum():
                b -= 1
            if s.tag in listen.tags_nachrang and len(text[a:b].split()) > 3:
                continue
            if a < b:
                rest = Span(s.tag, a, b, source=s.source)
                belegt.belegen(a, b)
                insort(lage, (a, b, s.tag))
                final.append(rest)

    # ⚠️ Am 25.11.2026 versucht und verworfen: JOBTITLE durfte eine ORG-Spanne,
    # die es ganz abdeckt, ersetzen («Bundesrichter» als JOBTITLE statt ORG).
    # Recall JOBTITLE stieg von 41 auf 56 %, aber ch-v63b liest ganze Zeilen
    # wie «Bundesrichter X, Praesident» als ORG; mit JOBTITLE im Klartext
    # leckten dann die Namen darin (Pruefset familie: 9). Der Vorrang der alten
    # Tags bleibt ohne Ausnahme.
    return final


def merge(
    text: str,
    model_spans: list[Scored],
    pack: Pack,
    stats: dict[str, Any] | None = None,
    thresholds: dict[str, float] | None = None,
    user_spans: list[Span] | None = None,
    ohne: set[str] | None = None,
) -> tuple[list[Span], list[tuple[str, str, str]]]:
    """Modelltreffer, Regexvorschläge und Prüfsummen zu einer Spannenliste.

    Vier Schritte, je eine Funktion (seit 2.10.0, O8-G1): Modell filtern,
    Muster holen, Pruefsummen bestaetigen, nach Vorrang zusammenlegen.
    """
    listen = woerter(pack)
    thresholds = thresholds or pack.get_thresholds()
    stages = {t.tag: t.stage for t in pack.get_tags()}
    dropped: list[tuple[str, str, str]] = []

    # --- Stufe 3: Modell, gefiltert über die Schwelle ----------------------
    kept = _modell_filtern(text, model_spans, pack, thresholds, dropped, stats, listen)

    # --- Stufe 1 und 2: Muster ---------------------------------------------
    regex_spans = firma_statt_ort(text, recognize(text, pack.NAME), listen)
    if "ORG" in (ohne or set()):
        regex_spans = firma_hinter_person(text, regex_spans, kept, listen)

    # Benutzerregeln laufen wie Packmuster. Sie sind vom Anwender ausdruecklich
    # erklaert — deshalb kein Vetorecht gegen Stufe 1, aber gleichrangig mit
    # Stufe 2, und die Zusammenfuehrung entscheidet ueber die Laenge.
    if user_spans:
        regex_spans = list(regex_spans) + list(user_spans)

    # --- Stufe-1-Override: die Prüfsumme entscheidet -----------------------
    checksum_tags = {t.tag for t in pack.get_tags() if t.stage == 1}
    valid: list[Span] = [s for s in regex_spans if s.tag in checksum_tags]

    kept = _pruefsummen_bestaetigen(text, kept, pack, checksum_tags, dropped)

    # --- Alles zusammen, Überlappungen nach Stufenvorrang ------------------
    everything = valid + [s for s in regex_spans if s.tag not in checksum_tags] + kept
    final = _zusammenlegen(text, everything, stages, listen)
    return sorted(final, key=lambda s: s.start), dropped


def _bewerten(text: str, scorer: Scorer) -> list[Scored]:
    """Das Modell liest gesperrt geschriebene Woerter am Stueck; die Spannen
    zeigen auf den Text, wie er ist."""
    gefuegt = sperrung_fuegen(text)
    if gefuegt is None:
        return scorer.score(text)
    kurz, karte = gefuegt
    return [replace(s, start=karte[s.start], end=karte[s.end - 1] + 1)
            for s in scorer.score(kurz) if s.end > s.start]


def filter_text(
    text: str,
    pack: Pack,
    scorer: Scorer | None = None,
    propagate: bool = True,
    thresholds: dict[str, float] | None = None,
    excluded: set[str] | None = None,
    mapping_enabled: bool = True,
    rules: list[Regel] | None = None,
) -> FilterResult:
    """Der vollständige Durchlauf: erkennen, zusammenführen, maskieren.

    Ohne `scorer` läuft nur Stufe 1 und 2 — brauchbar als Grundlinie und für
    Selbstprüfungen, aber Namen, Daten und Adressen bleiben dann im Klartext.
    """
    listen = woerter(pack)
    stats: dict[str, Any] = {}
    extra: dict[str, Any] = {}
    user_spans: list[Span] = []
    if rules:
        from core import user_rules
        user_spans = user_rules.erkenne(text, rules)
        extra = {
            "actions": user_rules.aktionen(rules),
            "placeholders": user_rules.platzhalter(rules),
            "stages": user_rules.stufen(rules),
        }
    model_spans = _bewerten(text, scorer) if scorer else []
    if excluded:
        model_spans = namen_im_klartext(text, model_spans, excluded, listen)
        model_spans = orte_im_klartext(text, model_spans, excluded, listen)
    spans, dropped = merge(text, model_spans, pack,
                           stats=stats,
                           thresholds=thresholds, user_spans=user_spans, ohne=excluded)
    # Laesst der Anwender Vor- oder Nachnamen im Klartext, wuerde ein anderer
    # Tag einen Namen aufdecken.
    if not {"FULLNAME", "GIVENNAME"} & (excluded or set()):
        spans = namen_angleichen(text, spans, listen)
    spans = alter_nach_namen(text, spans, listen)
    spans = strassen_ganz(text, spans, listen)
    spans = beschriftete_felder(text, spans, listen, (excluded or set()).__contains__)
    spans = beschriftung_frei(text, feldnamen_frei(text, zeitmarken_frei(text, spans)), listen)
    if "URL" not in (excluded or set()):
        spans = webname_ganz(text, spans, listen)
    result: MaskResult = mask(text, spans, pack, do_propagate=propagate,
                              excluded=excluded,
                              mapping_enabled=mapping_enabled, extra=extra,
                              sachen=sachwoerter(text, spans, listen))
    return FilterResult(
        masked=result.text,
        dictionary=result.dictionary,
        spans=result.spans,
        dropped=dropped,
        erweitert=stats.get("erweitert", 0),
    )
