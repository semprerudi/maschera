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

Das Modell ist **austauschbar**. `Scorer` ist ein Protokoll, kein Import: die
Zusammenführung ist damit ohne ONNX, ohne torch und ohne Gewichte testbar —
und genau hier liegen die Fehler, die man sonst erst im Betrieb sieht.
"""

from __future__ import annotations

from typing import Any

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from core.user_rules import Regel
    from packs import Pack

from packs import load_pack

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from core.masking import MaskResult, Span, mask
from core.recognizers import recognize


@dataclass(frozen=True)
class Scored:
    tag: str
    start: int
    end: int
    score: float


def fensterzahl(token: int, nutz: int, step: int) -> int:
    """Wie oft die Fensterschleife laeuft — bevor sie laeuft.

    Darauf steht der Fortschrittsbalken der Oberflaeche: nach dem
    Tokenisieren ist die Zahl bekannt, also zeigt der Balken etwas
    Gemessenes und keine Schaetzung.

    Nicht `ceil(token / step)`: die Schleife bricht ab, sobald ein Fenster
    bis ans Ende reicht, und laeuft also seltener, als die einfache Teilung
    sagt. Ein Balken, der ueber 100 % hinauslaeuft, sagt dem Anwender, dass
    hier niemand zaehlt.

    Eine Funktion und nicht zweimal dieselbe Zeile: die Schleife steht in
    BEIDEN Laeufern, und zwei Laeufer duerfen kein unterschiedliches
    Verhalten haben. `tests/test_inference.py` vergleicht sie gegen die
    nachgebaute Schleife.
    """
    if token <= nutz:
        return 1
    return 1 + -(-(token - nutz) // step)


def kopf_paesse(logits: Any, kopf_alt: int | None) -> list[tuple[Any, Any]]:
    """Tokenentscheide aus den Logits: (Label-Index, Vertrauen) je Pass.

    Ein Pass: Softmax ueber alle Labels, wie bisher.

    Zwei Paesse, wenn das Modell `kopf_alt` traegt (seit 25.11.2026): die
    ersten `kopf_alt` Labels sind der Kopf eines aelteren Modells, die
    uebrigen wurden angehaengt (`train.py --start-von --nur-kopf`).
      Pass alt: Softmax NUR ueber die alten Labels. Die alten Tags entscheiden
                damit genau wie das Ausgangsmodell, Wert fuer Wert; die neuen
                Labels koennen ihnen keine Wahrscheinlichkeit wegnehmen.
      Pass neu: Softmax ueber «O» und die neuen Labels. Die neuen Tags
                kommen zusaetzlich dazu, sie ersetzen nichts.
    Anlass: in EINER Softmax senkten JOBTITLE und FAMILYROLE die
    Wahrscheinlichkeit alter Labels unter ihre Schwelle, und Lecks
    verschoben sich (ch-v67k, Schwelle 0.6: drei Lecks mehr).

    `logits` ist ein numpy-Feld (Token x Labels). Rueckgabe: Liste von
    (beste Indizes im vollen Labelraum, Vertrauen) als numpy-Felder.
    """
    import numpy as np

    def softmax(x: Any) -> Any:
        e = np.exp(x - x.max(axis=-1, keepdims=True))
        return e / e.sum(axis=-1, keepdims=True)

    zeilen = np.arange(logits.shape[0])
    n = logits.shape[-1]
    if not kopf_alt or kopf_alt >= n:
        p = softmax(logits)
        b = p.argmax(axis=-1)
        return [(b, p[zeilen, b])]
    alt = softmax(logits[:, :kopf_alt])
    b_alt = alt.argmax(axis=-1)
    idx = np.array([0] + list(range(kopf_alt, n)))
    neu = softmax(logits[:, idx])
    b_neu = neu.argmax(axis=-1)
    return [(b_alt, alt[zeilen, b_alt]), (idx[b_neu], neu[zeilen, b_neu])]


def spannen_aus_paessen(paesse: list[dict[tuple[int, int], tuple[str, float]]], text: str) -> list["Scored"]:
    """Je Pass die Tokenlabels zu Spannen machen und alles zusammenlegen.

    `paesse` ist je Pass ein dict (Offset -> (Label, Vertrauen)). Das
    Vertrauen einer Spanne ist das kleinste der Token, die sie ueberschneiden
    (Begruendung bei den Laeufern). Beide Laeufer rufen dies auf: zwei
    Laeufer, ein Verhalten.
    """
    from core.alignment import decode
    spannen: list[Scored] = []
    for results in paesse:
        geordnet = sorted(results.items())
        off = [k for k, _ in geordnet]
        lab = [v[0] for _, v in geordnet]
        for span in decode(off, lab, text):
            ueber = [v[1] for (a, b), v in geordnet
                     if a < span.end and span.start < b]
            spannen.append(Scored(span.tag, span.start, span.end,
                                  min(ueber) if ueber else 0.0))
    return _rand_saeubern(_zusammenfuegen(spannen, text), text)


# Zeichen, die an den Rand einer Berufs- oder Familienspanne nicht gehoeren
# (Feedback Test 2, 25.11.2026: «(EGBA)», «-/UID» als JOBTITLE). Der Punkt
# am Ende bleibt: «avv.», «Dr.», «Stv.» sind Abkuerzungen.
_RAND_VORN = "([{-/–—«‹\"'„“,;:"
_RAND_HINTEN = ")]}-/–—»›\"'“”,;:"


def _rand_saeubern(spannen: list["Scored"], text: str) -> list["Scored"]:
    """Nur fuer die Tags des zweiten Kopfs: Satzzeichen am Rand abschneiden.

    Eine schliessende Klammer bleibt, wenn die Spanne ihre oeffnende traegt
    («Leiter (a. i.)»). Bleibt weniger als zwei Zeichen oder kein Buchstabe,
    faellt die Spanne weg. Die alten Tags bleiben unberuehrt: dort entscheidet
    weiter allein das Modell, wie vor dem zweiten Kopf.
    """
    aus: list[Scored] = []
    for sp in spannen:
        if sp.tag not in NACHRANG:
            aus.append(sp)
            continue
        a, b = sp.start, sp.end
        while a < b and (text[a] in _RAND_VORN or text[a].isspace()):
            a += 1
        while a < b and (text[b - 1] in _RAND_HINTEN or text[b - 1].isspace()):
            if text[b - 1] == ")" and "(" in text[a:b - 1]:
                break
            b -= 1
        wert = text[a:b]
        if len(wert) < 2 or not any(c.isalpha() for c in wert):
            continue
        aus.append(sp if (a, b) == (sp.start, sp.end)
                   else Scored(sp.tag, a, b, sp.score))
    return aus


# Tags, deren Teile zusammengehoeren, wenn sie nur Leerraum oder ein
# Bindestrich trennt: «consigliere» + «federale» ist EIN Titel. Das Modell
# zerlegte mehrteilige Titel (Pruefset berufe, 25.11.2026: 89 Teiltreffer).
# Nicht fuer Namen oder Orte: «Bern Zuerich» in einer Liste sind zwei.
#
# Diese Gruppen und die Wortlisten weiter unten sind Daten des Packs
# (`packs/<pack>/nachbearbeitung.yaml`, seit 2.8.0, Gemini Ge4). Geladen wird
# der Pack dieses Prozesses; ein Prozess traegt genau einen (`Zustand`).
_LISTEN = load_pack().get_nachbearbeitung()
ZUSAMMENHAENGEND = _LISTEN["tags_zusammenhaengend"]

# Angehaengte Tags des zweiten Kopfs: in `merge` nachrangig (siehe dort).
NACHRANG = _LISTEN["tags_nachrang"]
# Namen, neben denen ein angehaengtes Tag seinen Rest behaelt (`merge`).
NAMENSTAGS = _LISTEN["tags_namen"]
# Gegen diese Tags behaelt eine angehaengte Spanne ihren Rest (siehe merge).
REST_GEGEN = NAMENSTAGS | _LISTEN["tags_rest_gegen"]


def _zusammenfuegen(spannen: list["Scored"], text: str) -> list["Scored"]:
    aus: list[Scored] = []
    for sp in sorted(spannen, key=lambda x: (x.start, x.end)):
        vor = aus[-1] if aus else None
        if (vor is not None and sp.tag == vor.tag
                and sp.tag in ZUSAMMENHAENGEND and vor.end <= sp.start
                and text[vor.end:sp.start].strip(" -\t") == ""
                and "\n" not in text[vor.end:sp.start]):
            aus[-1] = Scored(vor.tag, vor.start, sp.end,
                             min(vor.score, sp.score))
        else:
            aus.append(sp)
    return aus


class Scorer(Protocol):
    """Alles, was Zeichenspannen mit Wahrscheinlichkeit liefert."""

    def score(self, text: str) -> list[Scored]: ...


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
# stand im Klartext neben dem Platzhalter (Rueckmeldung 2.12.2026).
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
# bleibt (Abkuerzungen wie «Dr.», «AG.»); ein Bindestrich auch (Namen).
_RAND = set(" \t\n,;:«»\"„“”‚‘")
# Rollenkuerzel aus Projekten und Verwaltung: immer eine Funktion, nie eine
# Organisation (Rueckmeldung 2.12.2026: «PL ist immer Jobrole»).
ROLLENKUERZEL = _LISTEN["rollenkuerzel"]
_KUERZEL = re.compile(r"[A-ZÄÖÜ]{2,4}|(?:[A-ZÄÖÜ]\.){2,4}")
# Zwischen Name und Kuerzel: Komma, Klammer, Strich, Schraegstrich, Leerraum.
_ZWISCHEN = re.compile(r"[\s,(\-–/]*")
# Form einiger Arten, die sich an ihrem Aufbau erkennen lassen. Ein Treffer
# des Modells ohne diese Form traegt die falsche Art.
_FORM = {
    "EMAIL": lambda w: "@" in w,
    "URL": lambda w: "." in w or "://" in w,
}


# Woerter, die allein nie ein Personendatum sind: Artikel, Praepositionen,
# Anreden und allgemeine Personenwoerter, in vier Sprachen. Das Modell
# markierte sie in den Uebungstexten als Name oder Organisation («Der», «Le»,
# «Una», «Mme», «Kollegin»; Messung 2.12.2026). Klein geschrieben verglichen.
LEERWOERTER = _LISTEN["leerwoerter"]

# Gliederungswoerter von Sitzungs- und Geschaeftsunterlagen (seit 2.7.0,
# Rueckmeldung 2.12.2026: «Traktanden» stand als `[ORG_…]` im Protokoll).
# Allein sind sie nie ein Personendatum; in einem laengeren Treffer bleiben
# sie stehen, die Regel greift nur, wenn der GANZE Treffer eines ist.
GLIEDERWOERTER = _LISTEN["gliederwoerter"]
# Monat nach einem Zeitwort: kein Name (seit 2.10.0, S8-B1, siehe Regel 5b).
MONATE = _LISTEN["monate"]
ZEITWOERTER = _LISTEN["zeitwoerter"]
_WORT_DAVOR = re.compile(r"([\w'’]+)[\s-]*$")


def _monat_nach_zeitwort(text: str, a: int, b: int) -> bool:
    if text[a:b].lower() not in MONATE:
        return False
    m = _WORT_DAVOR.search(text, max(0, a - 30), a)
    return m is not None and m.group(1).lower().replace("’", "'") in ZEITWOERTER
ZIMMERWOERTER = _LISTEN["zimmerwoerter"]
BINDEWOERTER = _LISTEN["bindewoerter"]
# Nach der Zahl: Bruchteil, Strich oder Leerraum, dann das Zimmerwort
_ZIMMER_DANACH = re.compile(r"(?:½|[.,]5)?\s?-?\s?([\w.]+)")


def _bindewort(wort: str) -> bool:
    # «ET» in Grossbuchstaben ist ein Kuerzel, kein «et» (wie bei _leerwort).
    if len(wort) > 1 and wort.isupper():
        return False
    return wort.lower() in BINDEWOERTER


def _zimmerzahl(text: str, a: int, b: int) -> bool:
    """«3½» in «3½-Zimmer»: eine Wohnungsgroesse, kein Alter (seit 2.10.0)."""
    if not re.fullmatch(r"\d{1,2}(?:½|[.,]5)?", text[a:b]):
        return False
    m = _ZIMMER_DANACH.match(text, b)
    return m is not None and m.group(1).lower() in ZIMMERWOERTER


_NAMENSTEILE = NAMENSTAGS


def _gliederwort(wort: str) -> bool:
    return wort.lower().rstrip(".:") in GLIEDERWOERTER


def _leerwort(wort: str) -> bool:
    klein = wort.lower()
    # Zuerst: Ueberschriften stehen oft in Grossbuchstaben («TRAKTANDEN»).
    if klein.rstrip(".:") in GLIEDERWOERTER:
        return True
    # In Grossbuchstaben ist es ein Kuerzel («Technicienne ET»), kein Artikel.
    if len(wort.rstrip(".")) > 1 and wort.isupper():
        return False
    return klein.rstrip(".") in LEERWOERTER or klein in LEERWOERTER


# Titel und Anreden vor einem Personennamen, klein und ohne Schlusspunkt.
# Das Modell sah sie in den Uebungstexten kaum und nannte «Dr. Marco
# Berset», «Maître Olivier Favre» oder «l'Avv. Matteo Fontana» eine
# Organisation oder eine Funktion. Maskiert war der Name trotzdem; stand
# ORG oder JOBTITLE aber im Klartext, stand er ganz da (Gegenpruefung
# 4.12.2026, G19).
TITEL = _LISTEN["titel"]
# Anreden in der Mehrzahl: nach ihnen geht der Name ueber «und» weiter
# («MM. Dubois et Favre», «Herren Meier und Graf»).
_MEHRZAHL = _LISTEN["mehrzahl"]
# Abgekuerzte Anreden, genau in dieser Schreibweise (seit 2.8.0, Gegen-
# pruefung 5.12.2026, G6): «M. Lenoir», «Fr. Meier», «Hrn. Zbinden»,
# «RA Kurt Bühler». Klein geschrieben waeren «m.» und «fr.» zu viel
# (Initiale, Franken); «RA» faellt sonst unter die Regel fuer Kuerzel.
TITEL_FORM = _LISTEN["titel_form"]
# Fachrichtung nach dem Titel, nur klein geschrieben («Dr. med. Hans»):
# gross geschrieben ist «Med» eher ein Firmenname («Med ItanaSwiss GmbH»).
_TITEL_KLEIN = _LISTEN["titel_klein"]
# Woerter, die einen Treffer zur Firma machen, auch nach einem Titel:
# «Dr. Weber Consulting» ist keine Person. Dieselbe Liste wie das Muster
# fuer Firmennamen mit Bindeglied in packs/ch/patterns.yaml, dazu einige
# haeufige Firmenwoerter.
FIRMENWOERTER = _LISTEN["firmenwoerter"]
# Fuer die ORG-Kette (seit 2.9.0, M1): nie ein Personenname dort.
_ORGWOERTER = _LISTEN["orgwoerter"]
_ORTE = _LISTEN["orte"]


def _orgwort(wort: str) -> bool:
    w = wort.lower().strip(_SCHLUSS + "(«\"„“")
    return (w in _ORGWOERTER or w in _ORTE
            or (len(w) >= 7 and w.endswith(("ung", "schaft", "heit", "keit"))))
# Verbindungen zwischen zwei Namen im selben Treffer.
_UND = _LISTEN["und"]
_WORT = re.compile(r"\S+")
_SCHLUSS = ".,;:)»\"”"


def _titelwort(wort: str) -> bool:
    form = re.split(r"['’]", wort.rstrip(_SCHLUSS.replace(".", "")))[-1]
    if form.lstrip("(«\"„“") in TITEL_FORM:
        return True
    roh = re.split(r"['’]", wort.rstrip(_SCHLUSS))[-1]
    # In Grossbuchstaben ist es ein Kuerzel («SM DR EGZ»), kein Titel.
    if len(roh.rstrip(".")) > 1 and roh.isupper():
        return False
    # «l'Avv.», «dell'avv.»: das Wort nach dem Apostroph
    w = roh.lower()
    if roh.rstrip(".").islower() and w.rstrip(".") in _TITEL_KLEIN:
        return True
    return w in TITEL or w.rstrip(".") in TITEL


# Nur die Anreden aus `TITEL`: «Professorin» oder «avvocato» koennen eine
# Funktion sein (JOBTITLE) und duerfen nicht wegfallen.
_ANREDEN = _LISTEN["anreden"]


# Verbindungswoerter zwischen Person und Firma in einem Treffer («Mr John
# Smith of Example Holding AG», «Herr Meier von der Muster AG»).
_VERBINDER = frozenset({"of", "at", "von", "bei", "de", "du", "des", "chez",
                        "di", "del", "della", "presso"})

# «Zuhanden» vor einer Person, in vier Sprachen (Meldung 21.12.2026). Bleibt
# davon und von der Anrede nur das als ORG uebrig («z.H. Frau»), faellt es
# weg wie eine Anrede allein; sonst trug die Propagation «Frau» als ORG in
# jede Anrede des Briefs.
_ZUHANDEN = frozenset({"z.h.", "z.", "h.", "hd.", "z.hd.", "zhd.", "zuhanden", "z.hdn.",
                       "attn.", "attn", "attn:", "att.", "à", "a", "l’att.", "l'att.",
                       "all’att.", "all'att.", "de", "della", "del", "dello",
                       "dell’", "dell'", "c/o"})

# Anreden, die auch ohne Punkt abgekuerzt sind und nie ein Vorname.
_ANREDE_KURZ = frozenset({"hr", "hrn", "fr", "mme", "mlle", "mr", "mrs", "ms",
                          "mx", "sig", "sigg", "sig.ra"})


def _anredewort(wort: str) -> bool:
    form = wort.rstrip(_SCHLUSS.replace(".", ""))
    if form in TITEL_FORM and form not in ("RA", "RAin"):
        return True
    return wort.rstrip(_SCHLUSS).lower() in _ANREDEN


def _mehrzahl(wort: str) -> bool:
    form = wort.rstrip(_SCHLUSS.replace(".", ""))
    return form in _MEHRZAHL or form.rstrip(".").lower() in _MEHRZAHL


def _mehrzahl_davor(text: str, a: int) -> bool:
    """Steht vor dem Treffer «MM. Dubois et» oder «Herren Meier und»?

    Das Modell trennt den zweiten Namen ab («et Favre» als ORG, «Favre»
    als JOBTITLE); er gehoert aber zur Anrede in der Mehrzahl (G6).
    """
    woerter = text[max(0, a - 60):a].split()
    und = bool(woerter) and woerter[-1].lower() in _UND
    if und:
        woerter.pop()
    namen = 0
    while woerter and _namenswort(woerter[-1]) and not _titelwort(woerter[-1]) \
            and not woerter[-1].endswith((",", ";", ":")) and namen < 3:
        woerter.pop()
        namen += 1
    if not woerter or not namen or not _mehrzahl(woerter[-1]):
        return False
    # Ohne «und» davor muss der Treffer selbst mit «und» beginnen.
    return und or text[a:].split(maxsplit=1)[0].lower() in _UND


def _firma(woerter: list[str]) -> bool:
    return any(w.lower().strip(_SCHLUSS + "(«\"„“") in FIRMENWOERTER
               for w in woerter)


def _grosswort(wort: str) -> bool:
    w = wort.lstrip("(«\"„“")
    return bool(w) and w[0].isupper() and any(c.isalpha() for c in w)


def _namenswort(wort: str) -> bool:
    """Gross geschrieben, aber kein kurzes Kuerzel («dipl. ETH», «HFP»)."""
    kern = wort.strip(_SCHLUSS + "(«\"„“")
    return _grosswort(wort) and not (kern.isupper() and len(kern) <= 4)


# Klein geschriebene Namenspartikel vor einem Nachnamen, in vier Sprachen
# (Gegenpruefung G18, 12.12.2026). Ein Partikel macht keinen Namen; er
# verlaengert nur einen, der direkt nach einem Vornamen steht.
_PARTIKEL = {"von", "van", "vom", "zu", "zum", "zur", "der", "den", "ten", "ter",
             "de", "du", "des", "la", "le", "di", "da", "dal", "del", "della",
             "delle", "dello", "dei", "degli"}
_PARTIKEL_APOSTROPH = re.compile(r"(?:d|l|dell|dall)['’](?=[A-ZÀ-Ý])", re.I)


def _partikelname(text: str, a: int, b: int) -> int | None:
    """Ende eines Nachnamens mit Partikel am Anfang von text[a:b]
    («von Gunten», «van der Berg», «de la Tour», «d'Alessandro»), oder None.
    Bis zu drei Partikel, dann ein gross geschriebenes Wort."""
    woerter = list(_WORT.finditer(text, a, b))
    i = 0
    while i < min(3, len(woerter)) and woerter[i].group().lower() in _PARTIKEL:
        i += 1
    if i < len(woerter):
        w = woerter[i]
        m = _PARTIKEL_APOSTROPH.match(w.group())
        kern = w.group()[m.end():] if m else w.group()
        if (i or m) and _namenswort(kern) and not _firma([kern]) \
                and not _orgwort(kern.strip(_SCHLUSS)):
            ende = w.end()
            while ende > w.start() and text[ende - 1] in _SCHLUSS:
                ende -= 1
            return ende
    return None


def _namen_nach_titel(text: str, a: int, b: int) -> list[tuple[int, int]]:
    """Personennamen nach einem Titel innerhalb von text[a:b].

    Ein Titel (`TITEL`) direkt vor dem Treffer zaehlt mit: «Dr» und
    «. Simon» kamen als zwei Treffer. Nach dem Titel bis zu drei Woerter mit
    grossem Anfang; ein Komma, ein klein geschriebenes Wort oder ein
    weiterer Titel beendet den Namen.
    """
    davor = re.search(r"(\S+)\s*$", text[max(0, a - 24):a])
    titel_offen = davor is not None and _titelwort(davor.group(1))
    mehrzahl = davor is not None and titel_offen and _mehrzahl(davor.group(1))
    if not titel_offen and _mehrzahl_davor(text, a):
        titel_offen = mehrzahl = True
    namen: list[tuple[int, int]] = []
    lauf: list[tuple[int, int]] = []

    def schliessen() -> None:
        if lauf:
            namen.append((lauf[0][0], lauf[-1][1]))
            lauf.clear()

    woerter = list(_WORT.finditer(text, a, b))
    i = 0
    while i < len(woerter):
        m = woerter[i]
        i += 1
        wort = m.group()
        x, y = m.start(), m.end()
        while x < y and text[x] in "(«\"„“.":
            x += 1
        while y > x and text[y - 1] in _SCHLUSS:
            y -= 1
        if x >= y:
            continue
        # Ein Nachname mit Partikel nach dem Vornamen: «Verena von Gunten»,
        # «Jean-Baptiste de la Tour». Bis 12.12.2026 beendete das klein
        # geschriebene «von» den Namen, der Rest blieb ORG (G18).
        if titel_offen and lauf and len(lauf) < 3 and (
                wort.lower() in _PARTIKEL or _PARTIKEL_APOSTROPH.match(wort)):
            ende = _partikelname(text, m.start(), b)
            if ende is not None:
                lauf.append((m.start(), ende))
                while i < len(woerter) and woerter[i].start() < ende:
                    i += 1
                schliessen()
                titel_offen = False
                continue
        if _titelwort(wort):
            schliessen()
            titel_offen = True
            mehrzahl = _mehrzahl(wort)
            continue
        if mehrzahl and wort.lower() in _UND:
            schliessen()
            continue
        # Eine Initiale mit Punkt vor einem Namen: «Frau T. Meier», «Mme T.
        # Rochat» (Meldung 21.12.2026). Als Kuerzel («HFP») beendete sie den
        # Namen, und die ganze Zeile blieb ORG.
        initiale = (len(text[x:y]) == 1 and text[x:y].isupper()
                    and text[y:y + 1] == "." and i < len(woerter)
                    and _namenswort(woerter[i].group()))
        if titel_offen and (_namenswort(text[x:y]) or initiale) and len(lauf) < 3 \
                and not _leerwort(text[x:y]) and not _firma([text[x:y]]):
            lauf.append((x, y))
            if wort.endswith((",", ";", ":")):
                schliessen()
                titel_offen = False
            continue
        schliessen()
        titel_offen = False
    schliessen()
    return namen


def _rest_behalten(text: str, a: int, b: int) -> tuple[int, int] | None:
    """Was von einem Treffer neben den Namen bleibt, ohne «und» am Rand.

    Titel bleiben darin: «Étude de Maître» und «dipl.» sind Teil der
    Organisation oder der Funktion und blieben sonst als einziges Stueck im
    Klartext (synthetische Messung 4.12.2026).
    """
    woerter = [m for m in _WORT.finditer(text, a, b)]
    while woerter and woerter[0].group().lower().strip(_SCHLUSS) in _UND:
        woerter.pop(0)
    while woerter and woerter[-1].group().lower().strip(_SCHLUSS) in _UND:
        woerter.pop()
    if not woerter:
        return None
    x, y = woerter[0].start(), woerter[-1].end()
    while x < y and (text[x] in _RAND or text[x] == "."):
        x += 1
    while y > x and text[y - 1] in _RAND:
        y -= 1
    # Auch ein Leerwort bleibt hier stehen: «Monsieur» aus «Monsieur Gilles
    # Meier» war Teil des Treffers und stuende sonst allein im Klartext.
    # So heisst auch eine Firma im Handelsregister; eine Testfassung von 2.8.0 versuchte es ohne
    # und hatte auf 2000 Uebungstexten ein Leck mehr (G7, 6.12.2026).
    if not any(c.isalnum() for c in text[x:y]):
        return None
    # Nur klein geschriebene Woerter ohne Ziffer: ein Verb oder Fuellwort,
    # das das Modell mit in den Treffer zog («M. Lenoir wohnt» -> «wohnt»).
    # Kein Name, keine Firma, keine Nummer; maskiert waere es nur Laerm.
    if not any(w.group()[:1].isupper() or any(ch.isdigit() for ch in w.group())
               for w in woerter):
        return None
    return x, y


# Wie die ORG-Kette geteilt wird (seit 2.9.0, M1/O8-G11): "beleg" nur mit
# Beleg aus dem Dokument, "kette" zusaetzlich bei einer Kette mit Komma,
# "aus" gar nicht (nur fuer Vergleichsmessungen).
ORG_KETTE = "kette"


# Endungen, an denen eine gross geschriebene Funktion vor einem Namen zu
# erkennen ist, in vier Sprachen. Nur als Ausnahme oben: ein Treffer laesst
# einen Namen zu, er macht keinen.
_BERUFSENDUNG = re.compile(
    r"(?:eur|euse|rice|ier|ière|iste|ant|ante|ent|ente|ore|ora|ice|ario|aria"
    r"|er|erin|or|orin|ist|istin|ent|entin|ant|antin|eur|eurin|ent)$")


def _namenslauf(text: str, a: int, b: int) -> tuple[int, int] | None:
    """Der Name am Ende von text[a:b]: zwei Namenswoerter, davor
    hoechstens Funktion, Titel oder «z. H.». Ohne Firmenwort, ohne Titel und
    ohne Leerwort im Namen."""
    woerter = list(_WORT.finditer(text, a, b))
    lauf: list[re.Match[str]] = []
    for m in reversed(woerter):
        w = m.group().strip(_SCHLUSS + "(«\"„“")
        # Zwei Woerter, nicht drei: davor steht oft eine gross geschriebene
        # Funktion («Ingénieur Fahi Forini»), und die waere sonst der Vorname.
        # Ein zweiter Vorname bleibt dafuer unter ORG, maskiert.
        # Ein Wort mit Punkt ist eine Abkuerzung («Inh.», «S.R.L.»), kein
        # Name; es beendet den Lauf.
        if (len(lauf) < 2 and _namenswort(w) and not _leerwort(w)
                and "." not in m.group().rstrip(",;:)»\"”")
                and not _titelwort(m.group()) and not _firma([w])
                and not _orgwort(w)
                and not any(ch.isdigit() for ch in w)):
            lauf.insert(0, m)
            continue
        break
    if len(lauf) < 2:
        return None
    # Nur Grossbuchstaben ist eher eine Marke («ABSOLUT COSMETICS») als ein
    # Name; «Murat KAPTAN» bleibt, ein Wort ist normal geschrieben.
    if all(m.group().strip(_SCHLUSS + "(«\"„“").isupper() for m in lauf):
        return None
    # Ein gross geschriebenes Wort direkt davor macht den Lauf zum Ende eines
    # laengeren Eigennamens («Val Ferret Location», «Everest Nepali
    # Kitchen»). Ausnahmen: Titel, Anrede, Fuellwort und eine Funktion auf
    # eine der haeufigen Berufsendungen («Ingénieur Fahi Forini»).
    davor = [m for m in woerter if m.end() <= lauf[0].start()]
    if davor:
        v = davor[-1].group()
        vk = v.strip(_SCHLUSS + "(«\"„“")
        if (_grosswort(v) and not v.endswith(".") and not _titelwort(v)
                and not _leerwort(vk) and not _orgwort(vk)
                and not _BERUFSENDUNG.search(vk)):
            return None
    x, y = lauf[0].start(), lauf[-1].end()
    while x < y and text[x] in "(«\"„“":
        x += 1
    while y > x and text[y - 1] in _SCHLUSS:
        y -= 1
    return (x, y) if x < y else None


def _org_kette_teilen(text: str, s: Span, personen: set[str]) -> list[Span]:
    """Personennamen aus einer ORG-Spanne loesen (seit 2.9.0, M1, O8-G11).

    Das Modell zieht Ketten wie «Ingénieur Fahi Forini, MLC Immobilien AG»
    oder «Bernard Clareboets, Tabakprüferin» ganz als ORG (2000 Uebungstexte:
    368 von 11 113 Personennamen). Maskiert sind sie, aber unter der falschen
    Art; wer ORG ausschaltet, liest den Namen im Klartext.

    Ein Teil zwischen Kommas, der mit einem Namen endet, wird geteilt, wenn
    (a) der Nachname im Dokument schon als Person erkannt ist, oder
    (b) die Spanne eine Kette mit Komma ist, der Teil kein Firmenwort hat
        und nicht allein vorn steht ohne Firma oder Amt dahinter.
    Der Rest behaelt ORG; nichts faellt aus der Maskierung. Im Zweifel bleibt
    ein Organisationsteil als FULLNAME maskiert: Uebermaskierung, kein Leck.
    """
    if ORG_KETTE == "aus":
        return [s]
    # Ganz belegt (O8-G11): «Gentile Signora Bernasconi-Tognola» kam als ORG,
    # weiter unten derselbe Name als FULLNAME. Besteht die Spanne nur aus
    # Woertern, die das Dokument als Person kennt, ist sie eine Person.
    ganz = [w.strip(_SCHLUSS + "(«\"„“") for w in text[s.start:s.end].split()]
    if (ganz and all(w in personen for w in ganz) and not _firma(ganz)
            and not any(_orgwort(w) for w in ganz)):
        return [Span("FULLNAME", s.start, s.end, source=s.source)]
    stuecke: list[tuple[int, int]] = []
    a = s.start
    for i in range(s.start, s.end):
        if text[i] == ",":
            stuecke.append((a, i))
            a = i + 1
    stuecke.append((a, s.end))
    kette = ORG_KETTE == "kette" and len(stuecke) > 1
    namen: list[tuple[int, int]] = []
    for x, y in stuecke:
        woerter = text[x:y].split()
        if not woerter or _firma(woerter):
            continue
        lauf = _namenslauf(text, x, y)
        if lauf is None:
            continue
        teile = text[lauf[0]:lauf[1]].split()
        # Belegt: der Nachname steht anderswo im Dokument als Person.
        belegt = teile[-1].strip(_SCHLUSS) in personen
        # Steht der Name allein am Anfang der Kette und folgt keine Firma
        # und kein Amt, ist «Nordmat Outillage, Le Noëne» so wahrscheinlich
        # wie «Bernard Clareboets, Tabakprüferin»: nur belegt teilen.
        allein_vorn = ((x, y) == stuecke[0]
                       and not text[x:lauf[0]].strip()
                       and not any(_firma(text[p:q].split())
                                   or any(_orgwort(w.strip(_SCHLUSS))
                                          for w in text[p:q].split())
                                   for p, q in stuecke[1:]))
        if belegt or (kette and not allein_vorn):
            namen.append(lauf)
    # Mitten in der Spanne (Gegenpruefung Gemini 20.12.2026, G28): «Hans
    # Meier ist Patient» kam ganz als ORG, im naechsten Satz «Hans Meier» als
    # Person. Zwei und mehr Woerter hintereinander, die das Dokument als
    # Person kennt, sind ein Name, wo immer sie in der Spanne stehen.
    lauf_w: list[re.Match[str]] = []
    for m in [*_WORT.finditer(text, s.start, s.end), None]:
        w = m.group().strip(_SCHLUSS + "(«\"„“") if m else ""
        if m and w in personen and not _orgwort(w) and not _firma([w]):
            lauf_w.append(m)
            continue
        if len(lauf_w) >= 2:
            x, y = lauf_w[0].start(), lauf_w[-1].end()
            while y > x and text[y - 1] in _SCHLUSS:
                y -= 1
            if not any(x < q and p < y for p, q in namen):
                namen.append((x, y))
        lauf_w = []
    namen.sort()
    if not namen:
        return [s]
    aus: list[Span] = []
    stellen = [s.start, *[g for n in namen for g in n], s.end]
    for i in range(0, len(stellen), 2):
        x, y = stellen[i], stellen[i + 1]
        while x < y and (text[x] in _RAND or text[x] == "."):
            x += 1
        while y > x and text[y - 1] in _RAND:
            y -= 1
        # Anders als `_rest_behalten` bleibt auch ein klein geschriebener
        # Rest maskiert: «fishmonger» in der Kette ist eine Funktion, kein
        # Fuellwort, und stuende sonst im Klartext.
        if x < y and any(c.isalnum() for c in text[x:y]):
            aus.append(Span(s.tag, x, y, source=s.source))
    # Wie in den Uebungstexten: der erste Teil ist der Vorname, der Rest der
    # Nachname («Henri-Philippe» GIVENNAME, «Taha» FULLNAME).
    for x, y in namen:
        erstes = _WORT.match(text, x)
        trenn = erstes.end() if erstes else y
        while trenn > x and text[trenn - 1] in _SCHLUSS:
            trenn -= 1
        aus.append(Span("GIVENNAME", x, trenn, source=s.source))
        rest = re.search(r"\S", text[trenn:y])
        if rest:
            aus.append(Span("FULLNAME", trenn + rest.start(), y, source=s.source))
    return aus


def _initialen_davor(text: str, start: int, kuerzel: str) -> bool:
    """Stehen vor dem Kuerzel Woerter, deren Anfaenge es ergeben?

    «Beatrix Ammann (BA)»: BA ist hier die Person, nicht «Business
    Analyst» aus `ROLLENKUERZEL` (Gegenpruefung 4.12.2026, G19).
    """
    buchstaben = kuerzel.replace(".", "")
    davor = text[max(0, start - 80):start].rstrip(" \t\n,(-–/")
    woerter = davor.split()[-len(buchstaben):]
    return (len(woerter) == len(buchstaben)
            and all(_grosswort(w) for w in woerter)
            and "".join(w.lstrip("(«\"„“")[0] for w in woerter) == buchstaben)


def formen_pruefen(text: str, spans: list[Span]) -> list[Span]:
    """Modelltreffer saeubern und die Art pruefen (seit 2.7.0).

    1. Satzzeichen am Rand fallen weg; ein Treffer ganz ohne Buchstaben und
       Ziffern faellt weg (vorher stand etwa «.» als `[ORG_11]` im Text).
    2. Ein Rollenkuerzel (`ROLLENKUERZEL`) ist `JOBTITLE`.
    3. Ein Personenkuerzel («PA», «P.A.») direkt nach einem Namen, getrennt
       durch Komma, Klammer oder Strich, ist `FULLNAME`. Das Modell nannte es
       `EMAIL` oder `ORG`, weil Kuerzel in den Uebungstexten kaum vorkommen.
    4. `EMAIL` ohne «@», `URL` ohne Punkt: die Art stimmt nicht. Bleibt
       maskiert; ein Kuerzel wird wie unter 3. behandelt, sonst bleibt es,
       wie es ist. Im Zweifel maskiert lassen: das ist kein Leck.
    5. Ein Leerwort (`LEERWOERTER`) allein wird nicht maskiert (seit 2.7.0).
    5b. Ein Name, der nur ein Monat ist und nach einem Zeitwort steht
       («seit Juli», «depuis août»), wird nicht maskiert (seit 2.10.0).
    5c. Ein Bindewort («and», «et») ist keine Firma, Funktion oder Rolle,
        auch zwischen zwei Namen nicht; eine Zimmerzahl («3½-Zimmer») ist
        kein Alter (seit 2.10.0).
    """
    gesaeubert: list[Span] = []
    for s in spans:
        a, b = s.start, s.end
        while True:
            alt = (a, b)
            # Ein Punkt am Anfang ist nie Teil des Treffers: «Dr» und
            # «. Marco Berset» kamen als zwei Treffer (G19). Am Ende bleibt
            # er, dort gehoert er zur Abkuerzung.
            while a < b and (text[a] in _RAND or text[a] == "."):
                a += 1
            while b > a and text[b - 1] in _RAND:
                b -= 1
            # Klammern am Rand nur, wenn sie im Treffer keine Gegenklammer
            # haben: «(LF)» wird «LF», «Kanton Bern (BE)» bleibt ganz.
            teil = text[a:b]
            if teil.startswith("(") and (teil.count("(") > teil.count(")")
                                         or teil.endswith(")")):
                a += 1
            teil = text[a:b]
            if teil.endswith(")") and teil.count(")") > teil.count("("):
                b -= 1
            if (a, b) == alt:
                break
        if not any(c.isalnum() for c in text[a:b]):
            continue
        gesaeubert.append(Span(s.tag, a, b, source=s.source))

    # 5. Ein Leerwort allein faellt weg, aber nur, wenn direkt daneben kein
    #    anderer Namensteil steht: in «Tom Le» ist «Le» ein Nachname.
    namensteile = [(s.start, s.end) for s in gesaeubert if s.tag in _NAMENSTEILE]
    def allein(s: Span) -> bool:
        return not any((a, b) != (s.start, s.end)
                       and (0 <= s.start - b <= 2 or 0 <= a - s.end <= 2)
                       for a, b in namensteile)
    # Gliederungswoerter fallen auch neben einem Namen weg («Vorsitz: Petra
    # Arnold»): sie sind nie ein Nachname, anders als «Le» in «Tom Le».
    # Eine Anrede als ORG oder JOBTITLE faellt auch neben einem Namen weg
    # («Frau» vor «Wolf», G7): als Name bleibt sie, «Herr» ist auch ein
    # Nachname.
    def nur_anrede(s: Span) -> bool:
        return s.tag in ("ORG", "JOBTITLE") and all(
            _anredewort(w) or w.lower() in _ZUHANDEN
            for w in text[s.start:s.end].split())
    gesaeubert = [s for s in gesaeubert
                  if not (_gliederwort(text[s.start:s.end]) or nur_anrede(s)
                          or (_leerwort(text[s.start:s.end]) and allein(s))
                          or (s.tag in _NAMENSTEILE
                              and _monat_nach_zeitwort(text, s.start, s.end))
                          or (s.tag not in _NAMENSTEILE
                              and _bindewort(text[s.start:s.end]))
                          or _zimmerzahl(text, s.start, s.end))]

    # 6. Ein Name nach einem Titel ist eine Person, auch wenn das Modell
    #    ORG oder JOBTITLE sagt. Der Name wird FULLNAME, der Rest des
    #    Treffers (ohne Titel) behaelt seine Art (G19).
    #    Ebenso ein ORG-Treffer aus ein bis zwei grossen Woertern direkt
    #    nach einem Vornamen: «[Beatrix] [Ammann]» ist ein Nachname.
    vornamen_ende = {s.end for s in gesaeubert if s.tag == "GIVENNAME"}
    # Fuer Namen mit Partikel: auch nach einem Namen, den das Modell als
    # FULLNAME liefert («[Verena] [von Gunten]»).
    namen_ende = vornamen_ende | {s.end for s in gesaeubert if s.tag == "FULLNAME"}
    getrennt: list[Span] = []
    for s in gesaeubert:
        if s.tag not in ("ORG", "JOBTITLE"):
            getrennt.append(s)
            continue
        woerter = text[s.start:s.end].split()
        # Ein Nachname mit Partikel direkt nach einem Namen: «[Verena]
        # [von Gunten]», «[Pieter] [van der Berg, Zurich]». Das Modell nahm ihn
        # als ORG; wer ORG ausschaltet, las ihn im Klartext (G18).
        partikel = _partikelname(text, s.start, s.end) if s.tag == "ORG" else None
        if partikel is not None and any(
                0 < s.start - e <= 1 and text[e:s.start].isspace() for e in namen_ende):
            getrennt.append(Span("FULLNAME", s.start, partikel, source=s.source))
            rest = _rest_behalten(text, partikel, s.end)
            if rest:
                getrennt.append(Span(s.tag, *rest, source=s.source))
            continue
        if _firma(woerter):
            # «Mr John Smith of Example Holding AG» (seit 2.9.0, O8-G12): das
            # Firmenwort steht hinter einem Verbindungswort. Ist der Teil
            # davor eine Person nach Anrede oder Titel ohne Firmenwort, wird
            # er geteilt; das Verbindungswort bleibt lesbar.
            verb = next((m for m in _WORT.finditer(text, s.start, s.end)
                         if m.group().lower() in _VERBINDER), None)
            links = text[s.start:verb.start()].split() if verb else []
            namen_v = (_namen_nach_titel(text, s.start, verb.start())
                       if verb and links and not _firma(links) else [])
            if not namen_v or not verb:
                getrennt.append(s)
                continue
            stellen = [s.start, *[g for n in namen_v for g in n], verb.start()]
            for i in range(0, len(stellen), 2):
                rest = _rest_behalten(text, stellen[i], stellen[i + 1])
                if rest:
                    getrennt.append(Span(s.tag, *rest, source=s.source))
            getrennt.extend(Span("FULLNAME", x, y, source=s.source)
                            for x, y in namen_v)
            rest = _rest_behalten(text, verb.end(), s.end)
            if rest:
                getrennt.append(Span(s.tag, *rest, source=s.source))
            continue
        if (s.tag == "ORG" and 1 <= len(woerter) <= 2
                and all(_grosswort(w) and not _leerwort(w) for w in woerter)
                and any(0 < s.start - e <= 1 and text[e:s.start].isspace()
                        for e in vornamen_ende)):
            getrennt.append(Span("FULLNAME", s.start, s.end, source=s.source))
            continue
        namen_t = _namen_nach_titel(text, s.start, s.end)
        if not namen_t:
            getrennt.append(s)
            continue
        stellen = [s.start, *[g for n in namen_t for g in n], s.end]
        for i in range(0, len(stellen), 2):
            rest = _rest_behalten(text, stellen[i], stellen[i + 1])
            if rest:
                getrennt.append(Span(s.tag, *rest, source=s.source))
        getrennt.extend(Span("FULLNAME", x, y, source=s.source)
                        for x, y in namen_t)
    gesaeubert = sorted(getrennt, key=lambda s: (s.start, s.end))

    # 7. Personennamen in einer ORG-Kette (seit 2.9.0, M1, O8-G11). Was im
    #    Dokument schon als Person erkannt ist, zaehlt als Beleg.
    personen = {w.strip(_SCHLUSS) for p in gesaeubert if p.tag in _NAMENSTEILE
                for w in text[p.start:p.end].split()}
    gesaeubert = sorted(
        (t for p in gesaeubert
         for t in (_org_kette_teilen(text, p, personen) if p.tag == "ORG" else [p])),
        key=lambda s: (s.start, s.end))
    # Schritt 6 und 7 lassen vom Briefkopf «Madame Sandrine Pittet-Rochat»
    # (eine ORG-Spanne) den Rest «Madame» als ORG stehen, und die
    # Propagation trug ihn als `[ORG_1]` an jede Anrede im Brief. Deshalb
    # die Anrede-Regel aus Schritt 5 hier noch einmal (O8-G12).
    # Ebenso eine abgekuerzte Anrede, die das Modell als Vornamen liefert
    # («Hrn.» vor «Peter Zbinden», Pruefung vor 2.8.0): sie ist nie ein
    # Vorname. Ein einzelner Buchstabe («M.») bleibt, er kann eine Initiale
    # sein; ausgeschriebene Anreden auch, «Herr» ist ein Nachname.
    def anrede_als_vorname(s: Span) -> bool:
        w = text[s.start:s.end].strip()
        kern = w.rstrip(".")
        return (s.tag == "GIVENNAME" and " " not in w and len(kern) > 1
                and _anredewort(w)
                and (w.endswith(".") or kern.lower() in _ANREDE_KURZ))
    gesaeubert = [s for s in gesaeubert
                  if not (nur_anrede(s) or anrede_als_vorname(s))]

    namen = sorted((s.end for s in gesaeubert if s.tag == "FULLNAME"))
    out: list[Span] = []
    for s in gesaeubert:
        wort = text[s.start:s.end]
        tag = s.tag
        if _KUERZEL.fullmatch(wort) and tag not in ("GIVENNAME", "FULLNAME") \
                and _initialen_davor(text, s.start, wort):
            tag = "FULLNAME"
        elif wort in ROLLENKUERZEL:
            tag = "JOBTITLE"
        elif _KUERZEL.fullmatch(wort) and tag not in ("GIVENNAME", "FULLNAME"):
            if any(0 <= s.start - e <= 3 and _ZWISCHEN.fullmatch(text[e:s.start])
                   for e in namen):
                tag = "FULLNAME"
        pruefe = _FORM.get(tag)
        if pruefe is not None and not pruefe(wort) and _KUERZEL.fullmatch(wort):
            tag = "FULLNAME"
        out.append(Span(tag, s.start, s.end, source=s.source) if tag != s.tag else s)
    return out


# Woerter innerhalb eines Ortsnamens (siehe `orte_und_vornamen`).
_ORTSTEILE = _LISTEN["ortsteile"]
_GROSSWORT = re.compile(r"[A-ZÄÖÜÀÂÉÈÊÎÔÛÇ][\w'’.-]*")


def orte_und_vornamen(text: str, spans: list[Span]) -> list[Span]:
    """Orte und Vornamen, die das Modell halb trifft (seit 2.10.0, S8-B1).

    1. Ein Ort, der auf «und/et/e/and» endet («Zug und»): das Wort faellt weg,
       und das grosse Wort danach ist auch ein Ort («Stans»).
    2. Zwei Orte, zwischen denen nur Ortsteile stehen («Büren» «an der»
       «Aare»), sind ein Ort.
    3. Ein einzelnes grosses Wort zwischen Vor- und Nachname ist ein
       zweiter Vorname («Emil [Georg] Bührle»).
    4. Eine Initiale mit Punkt direkt vor einem Namen gehoert dazu, wenn
       davor eine Anrede oder der Zeilenanfang steht («Mme [T.] Rochat»,
       seit 3.1.0: im ganzen Brief fand das Modell nur «Rochat»).
    Alle vier maskieren nur mehr, nie weniger.
    """
    def belegt(a: int, b: int) -> bool:
        return any(x.start < b and a < x.end for x in spans)

    aus: list[Span] = []
    dazu: list[Span] = []
    for s in spans:
        woerter = list(re.finditer(r"\S+", text[s.start:s.end]))
        if (s.tag == "CITY" and len(woerter) > 1
                and woerter[-1].group().lower() in _UND):
            ende = s.start + woerter[-2].end()
            aus.append(Span(s.tag, s.start, ende, source=s.source))
            i = s.end
            while i < len(text) and text[i] == " ":
                i += 1
            m = _GROSSWORT.match(text, i)
            if m and not belegt(m.start(), m.end()):
                b = m.end()
                while b > m.start() and text[b - 1] in ".,;:":
                    b -= 1
                dazu.append(Span("CITY", m.start(), b, source=s.source))
            continue
        aus.append(s)
    aus = sorted(aus + dazu, key=lambda x: (x.start, x.end))

    # Nur Orte unter sich vergleichen: an derselben Stelle stehen oft noch
    # Treffer anderer Arten (FAMILYROLE «Büren»), die zwischen zwei Orten in
    # der Liste stuenden.
    orte = [s for s in aus if s.tag == "CITY"]
    verbunden: list[Span] = []
    for s in orte:
        v = verbunden[-1] if verbunden else None
        if v is not None and v.end < s.start:
            zwischen = text[v.end:s.start].split()
            if (zwischen and all(w in _ORTSTEILE for w in zwischen)
                    and "\n" not in text[v.end:s.start]):
                verbunden[-1] = Span("CITY", v.start, s.end, source=v.source)
                continue
        verbunden.append(s)
    namen = [s for s in aus if s.tag != "CITY"] + verbunden

    vor = [s for s in namen if s.tag == "GIVENNAME"]
    nach = {s.start: s for s in namen if s.tag == "FULLNAME"}
    for v in vor:
        m = re.match(r" (" + _GROSSWORT.pattern + r") ", text[v.end:])
        if m and v.end + m.end() in nach and "." not in m.group(1):
            namen.append(Span("GIVENNAME", v.end + 1, v.end + 1 + len(m.group(1)),
                              source=v.source))

    for k, s in enumerate(namen):
        if s.tag not in ("FULLNAME", "GIVENNAME") or s.start < 3:
            continue
        m = _INITIALE_DAVOR.search(text, max(0, s.start - 40), s.start)
        # «M. Hoxha»: «M.» ist Monsieur, keine Initiale (Messung frei).
        if m is None or m.end() != s.start or belegt(m.start(1), m.end(1)) \
                or _titelwort(m.group(1)):
            continue
        vorher = text[max(0, m.start(1) - 30):m.start(1)]
        wort = re.search(r"(\S+)\s*$", vorher)
        zeilenanfang = not vorher.strip() or vorher.rstrip(" ").endswith("\n")
        if zeilenanfang or (wort is not None and _titelwort(wort.group(1))):
            namen[k] = Span(s.tag, m.start(1), s.end, source=s.source)
    return sorted(namen, key=lambda x: (x.start, x.end))


# «T. » direkt vor einem Namen (Regel 4 in `orte_und_vornamen`).
_INITIALE_DAVOR = re.compile(r"(?<![\w.])([A-ZÄÖÜÀÂÉÈÊÎÔÛÇ]\.) $")


def _modell_filtern(text: str, model_spans: list[Scored], pack: Pack,
                    thresholds: dict[str, float],
                    dropped: list[tuple[str, str, str]],
                    stats: dict[str, Any] | None) -> list[Span]:
    """Stufe 3: Modelltreffer ueber der Schwelle, danach die Regeln nach dem
    Modell (Wortgrenzen, Kennungen, Formen, Orte und Vornamen)."""
    kept: list[Span] = []
    for treffer in model_spans:
        limit = thresholds.get(treffer.tag)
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
    kept = formen_pruefen(text, kept)
    kept = orte_und_vornamen(text, kept)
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


def _vorrang(s: Span, stages: dict[str, int]) -> tuple[int, int, int, int]:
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
    nachrang = 1 if s.tag in NACHRANG else 0
    return (vorrang, nachrang, -(s.end - s.start), rank)


def _zusammenlegen(text: str, everything: list[Span],
                   stages: dict[str, int]) -> list[Span]:
    """Ueberlappungen nach Stufenvorrang aufloesen, Reste maskiert lassen."""
    # `Belegung` beantwortet «ist diese Stelle schon belegt?» mit einer Suche
    # statt mit einem Durchlauf ueber alles bisher Behaltene — sonst waechst
    # der Aufwand quadratisch mit der Textlaenge. Das Verschmelzen ist hier
    # folgenlos: was behalten wird, ueberlappt sich per Konstruktion nicht.
    from core.masking import Belegung

    final: list[Span] = []
    belegt = Belegung()
    for s in sorted(everything, key=lambda x: _vorrang(x, stages)):
        if belegt.frei(s.start, s.end):
            belegt.belegen(s.start, s.end)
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
        if s.tag in NACHRANG:
            gegner = {f.tag for f in final if f.start < s.end and s.start < f.end}
            if not gegner or not gegner <= REST_GEGEN:
                continue
        for a, b in belegt.luecken(s.start, s.end):
            while a < b and not text[a].isalnum():
                a += 1
            while b > a and not text[b - 1].isalnum():
                b -= 1
            if s.tag in NACHRANG and len(text[a:b].split()) > 3:
                continue
            if a < b:
                rest = Span(s.tag, a, b, source=s.source)
                belegt.belegen(a, b)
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
) -> tuple[list[Span], list[tuple[str, str, str]]]:
    """Modelltreffer, Regexvorschläge und Prüfsummen zu einer Spannenliste.

    Vier Schritte, je eine Funktion (seit 2.10.0, O8-G1): Modell filtern,
    Muster holen, Pruefsummen bestaetigen, nach Vorrang zusammenlegen.
    """
    thresholds = thresholds or pack.get_thresholds()
    stages = {t.tag: t.stage for t in pack.get_tags()}
    dropped: list[tuple[str, str, str]] = []

    # --- Stufe 3: Modell, gefiltert über die Schwelle ----------------------
    kept = _modell_filtern(text, model_spans, pack, thresholds, dropped, stats)

    # --- Stufe 1 und 2: Muster ---------------------------------------------
    regex_spans = recognize(text, pack.NAME)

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
    final = _zusammenlegen(text, everything, stages)
    return sorted(final, key=lambda s: s.start), dropped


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
    model_spans = scorer.score(text) if scorer else []
    spans, dropped = merge(text, model_spans, pack,
                           stats=stats,
                           thresholds=thresholds, user_spans=user_spans)
    result: MaskResult = mask(text, spans, pack, do_propagate=propagate,
                              excluded=excluded,
                              mapping_enabled=mapping_enabled, extra=extra)
    return FilterResult(
        masked=result.text,
        dictionary=result.dictionary,
        spans=result.spans,
        dropped=dropped,
        erweitert=stats.get("erweitert", 0),
    )


# ---------------------------------------------------------------------------
# ONNX-Läufer. Braucht beim Anwender NUR onnxruntime + tokenizers, kein torch.
# ---------------------------------------------------------------------------

class OnnxScorer:
    """Modell aus einem exportierten ONNX-Verzeichnis.

    Absichtlich getrennt von der Zusammenführung: `merge` und `filter_text`
    bleiben ohne Modell testbar, und der Anwender installiert kein torch.

        pip install onnxruntime tokenizers      # ~60 MB statt ~2 GB
    """

    def __init__(self, model_dir: str | Path, max_length: int = 512, stride: int = 128,
                 datei: str = "model.onnx") -> None:
        # `datei` nur fuer `build_release.py --verify`, das die fp32- und
        # die int8-Fassung im selben Verzeichnis gegeneinander laufen
        # laesst. Der Anwender laesst die Vorgabe stehen.
        import json

        import numpy as np
        import onnxruntime as ort
        from tokenizers import Tokenizer
        # Telemetrie aus, auch unter Windows (ETW); siehe app/serve.py.
        ort.disable_telemetry_events()

        self.np = np
        path = Path(model_dir)
        meta = json.loads((path / "pack.json").read_text(encoding="utf-8"))
        self.labels = meta["labels"]
        self.label_hash = meta["label_hash"]
        self.kopf_alt = meta.get("kopf_alt")
        self.tokenizer = Tokenizer.from_file(str(path / "tokenizer.json"))

        # Die wichtigste Zeile in dieser Klasse.
        #
        # `tokenizer.json` traegt aus dem Training `truncation: {max_length: 512}`.
        # Ohne dieses Abschalten schneidet `encode()` den Text auf 512 Token ab,
        # BEVOR die Fensterschleife anfaengt — die Schleife waere toter Code, und
        # alles nach Token 512 saehe das Modell nie. Am Ende eines Dokuments stehen
        # die Signaturbloecke: Name, Firma, Strasse, Ort.
        #
        #     14 000 Zeichen, abgeschnitten      ->  512 Token
        #     14 000 Zeichen, ohne Abschneidung  -> 3603 Token
        #
        # Kurze Testdokumente koennen diesen Fehler strukturell nicht sehen.
        # `tests/test_langes_dokument.py` stellt den Fall deshalb selbst her.
        self.tokenizer.no_truncation()

        # Sondertoken JE FENSTER, nicht einmal fuer den ganzen Text.
        #
        # `encode()` setzt das Anfangs- und das Endtoken um den GANZEN Text. Wird
        # danach in Fenster geschnitten, bekommt nur das erste Fenster ein
        # Anfangs- und nur das letzte ein Endtoken — jedes Fenster dazwischen
        # erhielte eine Eingabeform, die das Modell im Training nie gesehen hat,
        # und das kostet Lecks.
        #
        # Deshalb: Offsets OHNE Sondertoken holen und beide je Fenster selbst
        # setzen — genau wie `TorchScorer`.
        #
        # Die Namen stehen in `tokenizer_config.json` und werden nicht geraten.
        # mmBERT benutzt den Gemma-2-Tokenizer: die Sondertoken heissen `<bos>`
        # und `<eos>`, nicht `[CLS]`/`[SEP]`. `AutoTokenizer` liest dieselben zwei
        # Felder, deshalb stimmt der Torch-Weg mit diesem hier ueberein.
        tconf = json.loads(
            (path / "tokenizer_config.json").read_text(encoding="utf-8"))
        cls_name = tconf.get("cls_token") or tconf.get("bos_token")
        sep_name = tconf.get("sep_token") or tconf.get("eos_token")
        self.cls_id = (self.tokenizer.token_to_id(cls_name)
                       if cls_name else None)
        self.sep_id = (self.tokenizer.token_to_id(sep_name)
                       if sep_name else None)
        if self.cls_id is None or self.sep_id is None:
            raise SystemExit(
                "ABBRUCH: Tokenizer ohne Anfangs- und Endtoken.\n"
                f"  cls/bos: {cls_name!r} -> {self.cls_id}\n"
                f"  sep/eos: {sep_name!r} -> {self.sep_id}\n"
                "  Das Modell wurde mit beiden trainiert. Ohne sie ist\n"
                "  jede Vorhersage auf einer fremden Eingabeform.")
        self.session = ort.InferenceSession(
            str(path / datei),
            providers=["CPUExecutionProvider"],
        )
        self.max_length = max_length
        self.stride = stride

    def check_contract(self, pack: Pack) -> None:
        """Labelvertrag gegen den Pack prüfen. Ohne das mappt ein alter
        Checkpoint still auf falsche Labels."""
        if self.label_hash != pack.get_label_hash():
            raise SystemExit(
                "ABBRUCH: Labelvertrag des Modells passt nicht zum Pack.\n"
                f"  Modell: {self.label_hash}\n"
                f"  Pack:   {pack.get_label_hash()}"
            )

    def score(self, text: str) -> list[Scored]:

        np = self.np
        # `add_special_tokens=False`: die Offsets sollen nur auf echten Text
        # zeigen. Die Sondertoken haben keine Stelle im Dokument; sie kommen je
        # Fenster dazu, und die Logit-Indizes verschieben sich deshalb um eins.
        enc = self.tokenizer.encode(text, add_special_tokens=False)
        offsets = enc.offsets
        ids = enc.ids

        # Lange Dokumente in überlappende Fenster schneiden. Die Überlappung
        # verhindert, dass eine Entität genau an der Schnittkante zerfällt.
        paesse: list[dict[tuple[int, int], tuple[str, float]]] = []
        nutz = self.max_length - 2          # Platz für [CLS] und [SEP]
        step = max(1, nutz - self.stride)
        # Wie im Torch-Weg: die Zahl der Fenster steht vorher fest. Zwei
        # Laeufer, ein Verhalten.
        fenster = fensterzahl(len(ids), nutz, step)
        melde = getattr(self, "melde", None)
        for nr, begin in enumerate(range(0, max(1, len(ids)), step), start=1):
            if melde is not None:
                melde(nr, fenster)
            chunk_ids = ids[begin:begin + nutz]
            chunk_off = offsets[begin:begin + nutz]
            if not chunk_ids:
                break
            arr = np.array([[self.cls_id] + list(chunk_ids) + [self.sep_id]],
                           dtype=np.int64)
            logits = self.session.run(
                None,
                {"input_ids": arr, "attention_mask": np.ones_like(arr)},
            )[0][0]
            for k, (best, conf) in enumerate(kopf_paesse(logits,
                                                         self.kopf_alt)):
                if len(paesse) <= k:
                    paesse.append({})
                results = paesse[k]
                for i, (a, b) in enumerate(chunk_off):
                    if b <= a:
                        continue
                    j = i + 1               # [CLS] steht davor
                    label = self.labels[int(best[j])]
                    p = float(conf[j])
                    # Bei Überlappung gewinnt die sicherere Vorhersage
                    prev = results.get((a, b))
                    if prev is None or p > prev[1]:
                        results[(a, b)] = (label, p)
            if begin + nutz >= len(ids):
                break

        # Vertrauen aus allen Token, die sich mit der Spanne UEBERSCHNEIDEN —
        # nicht nur aus den vollstaendig enthaltenen.
        #
        # SentencePiece haengt das fuehrende Leerzeichen an das Token: aus
        # " Schweiz" wird ein Token mit Offset (a, b), wobei a VOR dem
        # Entitaetsbeginn liegt. Verlangte man Enthaltensein, faende man bei einer
        # Entitaet aus genau einem Wort-Token gar kein Token, das Vertrauen waere
        # 0.0, und die Schwelle wuerfe die Entitaet weg — obwohl das Modell auf
        # Tokenebene richtig lag. Ziffernbasierte Tags merken davon nichts, weil
        # Zahlen in Einzelziffern zerlegt werden.
        return spannen_aus_paessen(paesse, text)


# ---------------------------------------------------------------------------
# Der torch-Laeufer: fuer Training, Messung und den Vergleich mit ONNX; die
# Pakete liefern seit 3.0.0 ONNX aus (EN-039). Seit 2.7.0 hier und nicht mehr
# in `tools/evaluate_model.py`; torch und transformers laedt erst `__init__`.
# ---------------------------------------------------------------------------

class TorchScorer:
    """Modell aus einem Trainingsordner. Braucht torch nur hier."""

    def __init__(self, model_dir: str, max_length: int = 512,
                 stride: int = 128) -> None:
        import torch
        from transformers import AutoModelForTokenClassification, AutoTokenizer

        self.torch = torch
        path = Path(model_dir)
        self.tokenizer = AutoTokenizer.from_pretrained(path, local_files_only=True)
        # ⚠️ Nur `model.safetensors`. Ohne das Flag faellt `from_pretrained`
        # still auf `pytorch_model.bin` zurueck — eine Pickle-Datei, die beim
        # Laden Code ausfuehren kann. Mit dem Flag gibt es diesen Rueckgriff
        # nicht: fehlt die safetensors-Datei, bricht das Laden ab, statt
        # etwas anderes zu oeffnen.
        # `use_kernels=False`: transformers 5.26 schaltet die Rechenkerne vom
        # Hub ohne Angabe ein (`use_kernels=None` -> True) und bricht ab, wenn
        # das Paket `kernels` fehlt (Release-Lauf 4.12.2026). MASCHERA laedt
        # keinen Code nach; die torch-Fassung der Schichten genuegt.
        self.model = AutoModelForTokenClassification.from_pretrained(
            path, use_safetensors=True, local_files_only=True,
            use_kernels=False)
        self.model.eval()
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.model.to(self.device)
        self.max_length = max_length
        self.stride = stride

        contract = path / "pack.json"
        self.labels = (
            json.loads(contract.read_text(encoding="utf-8"))["labels"]
            if contract.exists()
            else [self.model.config.id2label[i]
                  for i in range(len(self.model.config.id2label))]
        )
        self.label_hash = (
            json.loads(contract.read_text(encoding="utf-8")).get("label_hash")
            if contract.exists() else None
        )
        # Zwei Koepfe (seit 25.11.2026, `train.py --nur-kopf`), siehe
        # `core.inference.kopf_paesse`.
        self.kopf_alt = (
            json.loads(contract.read_text(encoding="utf-8")).get("kopf_alt")
            if contract.exists() else None
        )

    def check_contract(self, pack: Pack) -> None:
        # Streng wie `OnnxScorer.check_contract`: fehlt `pack.json` oder der
        # Hash darin, ist der Vertrag NICHT geprueft, und das ist ein Abbruch,
        # kein stilles Durchwinken (Gesamtanalyse 1.12.2026, G11).
        if self.label_hash is None:
            raise SystemExit(
                "ABBRUCH: Das Modell traegt keinen Labelvertrag "
                "(pack.json fehlt oder hat keinen label_hash).\n"
                "Ohne ihn ist nicht pruefbar, ob die Labels zum Pack passen."
            )
        if self.label_hash != pack.get_label_hash():
            raise SystemExit(
                "ABBRUCH: Labelvertrag des Modells passt nicht zum Pack.\n"
                f"  Modell: {self.label_hash}\n  Pack:   {pack.get_label_hash()}\n"
                "Der Datensatz wurde mit einer anderen Taxonomie erzeugt."
            )

    def score(self, text: str) -> list[Scored]:

        torch = self.torch

        # Lange Dokumente in ueberlappende Fenster schneiden.
        #
        # Mit `truncation=True` saehe das Modell alles ab Token 512 nie — und am
        # Ende einer Mail stehen die Signaturbloecke: Name, Firma, Strasse, Ort.
        # Dieselbe Fensterung wie im `OnnxScorer`: zwei Laeufer, ein Verhalten.
        #
        # `add_special_tokens=False` gilt nur fuer die OFFSETS.
        #
        #   OnnxScorer  Tokenizer.encode()       23 Token  [2, …] … […, 1]
        #   Training    hf(text) (Vorgabe)       23 Token  [2, …] … […, 1]
        #   ohne Sondertoken                     21 Token
        #
        # Ohne die Sondertoken je Fenster bekaeme das Modell eine Eingabeform, die
        # es im Training nie gesehen hat — und das kostet Lecks.
        #
        # Die Offsets bleiben ohne Sondertoken — sie haben keine Stelle im Text. Sie
        # kommen je FENSTER dazu, und die Logit-Indizes verschieben sich deshalb um
        # eins.
        cls_id = self.tokenizer.cls_token_id
        sep_id = self.tokenizer.sep_token_id
        if cls_id is None or sep_id is None:
            raise SystemExit(
                "ABBRUCH: Tokenizer ohne [CLS]/[SEP].\n"
                "  Das Modell wurde mit beiden trainiert. Ohne sie ist\n"
                "  jede Vorhersage auf einer fremden Eingabeform.")

        enc = self.tokenizer(text, return_offsets_mapping=True,
                             add_special_tokens=False)
        ids = enc["input_ids"]
        offsets = enc["offset_mapping"]

        paesse: list[dict[tuple[int, int], tuple[str, float]]] = []
        nutz = self.max_length - 2          # Platz fuer [CLS] und [SEP]
        step = max(1, nutz - self.stride)
        # ⚠️ Die Zahl der Fenster steht VOR der Rechnung fest. Das ist der
        # Grund, warum die Oberflaeche einen echten Balken zeigen kann und
        # keinen gefuehlten. `melde` bleibt None, wenn niemand zusieht —
        # auf der Kommandozeile und in den Messungen kostet das nichts.

        fenster = fensterzahl(len(ids), nutz, step)
        melde = getattr(self, "melde", None)
        for nr, begin in enumerate(range(0, max(1, len(ids)), step), start=1):
            if melde is not None:
                melde(nr, fenster)
            chunk_ids = ids[begin:begin + nutz]
            chunk_off = offsets[begin:begin + nutz]
            if not chunk_ids:
                break
            arr = torch.tensor([[cls_id] + chunk_ids + [sep_id]],
                               device=self.device)
            with torch.no_grad():
                logits = self.model(
                    input_ids=arr,
                    attention_mask=torch.ones_like(arr),
                ).logits[0]
            werte = logits.float().cpu().numpy()
            for k, (best, conf) in enumerate(kopf_paesse(werte,
                                                         self.kopf_alt)):
                if len(paesse) <= k:
                    paesse.append({})
                results = paesse[k]
                for i, (a, b) in enumerate(chunk_off):
                    if b <= a:
                        continue
                    j = i + 1               # [CLS] steht davor
                    # Bei Ueberlappung gewinnt die sicherere Vorhersage.
                    prev = results.get((a, b))
                    if prev is None or float(conf[j]) > prev[1]:
                        results[(a, b)] = (self.labels[int(best[j])],
                                           float(conf[j]))
            if begin + nutz >= len(ids):
                break

        # Vertrauen aus allen Token, die sich mit der Spanne UEBERSCHNEIDEN —
        # nicht nur aus den vollstaendig enthaltenen.
        #
        # SentencePiece haengt das fuehrende Leerzeichen an das Token: aus
        # " Schweiz" wird ein Token mit Offset (a, b), wobei a VOR dem
        # Entitaetsbeginn liegt. Verlangte man Enthaltensein, faende man bei einer
        # Entitaet aus genau einem Wort-Token gar kein Token, das Vertrauen waere
        # 0.0, und die Schwelle wuerfe die Entitaet weg — obwohl das Modell auf
        # Tokenebene richtig lag.
        return spannen_aus_paessen(paesse, text)
