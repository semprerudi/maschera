"""Eigene Regeln des Anwenders — branchenspezifische Bezeichner.

Jede Stelle hat Identifikatoren, die nur bei ihr vorkommen: die Dossiernummer
einer Kanzlei, die Kundennummer einer Firma, die Fallnummer einer
Fachanwendung, das Kuerzel eines Registers. Keine davon gehoert in die Taxonomie — es gibt
zu viele, sie aendern sich, und sie sind nicht schweizweit einheitlich.

**Warum das ohne Neutraining geht.** Der Labelvertrag deckt nur ab, was das
MODELL vorhersagt. Eine Benutzerregel laeuft wie ein Packmuster der
Stufe 2, rein deterministisch, und beruehrt weder BIO-Labels noch
Checkpoint (Architekturprinzip 1: Erkennen und Maskieren sind zwei Achsen).

**Warum diese Tags nie ins Training gelangen koennen.** Sie heissen `X_<id>`
und stehen in keiner `taxonomy.yaml`. Geriete eine je in einen
Trainingssatz, wirft `align()` einen `KeyError` — lauter Fehler statt
stillem Labelverlust. Das ist keine Absicht, die man vergessen kann,
sondern die Bauweise.

Drei Arten, absteigend nach Sicherheit:

  wordlist    feste Zeichenketten, Wortgrenzen zwingend. Kein Regex.
  label       Etikett + Wertform. Der Anwender fuellt Felder aus, die Engine
              baut das verankerte Muster — inklusive Umlaut- und
              Diakritikavarianten.
  regex       eigenes Muster. Wird beim Laden auf Laufzeit geprueft.

## Ablageort

Vorgabe `~/.config/maschera/regeln.yaml`, ueberschreibbar ueber
`MASCHERA_REGELN` oder `--regeln`. Ausserhalb des Repositoriums — die Datei
enthaelt betriebsinterne Bezeichner und geht niemanden sonst etwas an.

## Format

**Die Schluessel sind englisch**, weil diese Datei der Anwender schreibt und
die Schweiz mehrsprachig ist. Der restliche Quelltext bleibt deutsch. Die
WERTE bleiben in der Sprache des Dokuments: `labels` sind die Etiketten,
wie sie im Text stehen, und eine Regel darf mehrere Sprachen zugleich
fuehren.

```yaml
version: 1
rules:
  - id: dossier
    name: Dossier number
    placeholder: Dossier
    type: label
    labels: ["Dossier-Nr.", "Dossier Nr.", "No de dossier",
             "N. dossier", "Dossiernummer"]
    value_form: digits_grouped
    min: 6
    max: 14

  - id: case_number
    name: Case number
    placeholder: Case
    type: label
    labels: ["Fall-Nr.", "No de cas", "N. caso", "Case no."]
    value_form: digits
    min: 3
    max: 8

  - id: project_names
    name: internal project names
    placeholder: Project
    type: wordlist
    words: ["Seerose", "Kirschbaum", "Nordwind"]
```

**Die Felder:**

| | |
|---|---|
| `id` | Kleinbuchstaben, Ziffern, Unterstrich. Wird zu `X_<id>` |
| `name` | wie die Regel in der Oberflaeche heisst |
| `placeholder` | landet als `[<placeholder>_1]` im Text |
| `type` | `label`, `wordlist` oder `regex` |
| `labels` | die Etiketten im Text — bei `label` noetig |
| `value_form` | `digits`, `digits_grouped`, `alphanumeric`, `letter_digits`, `to_end_of_line` |
| `min` / `max` | Laenge des Wertes |
| `words` | bei `wordlist` — mindestens drei Zeichen je Wort |
| `ignore_case` | Gross- und Kleinschreibung egal |
| `pattern` | bei `regex` — eigenes Muster |
| `window` | wie weit das Etikett entfernt stehen darf. Vorgabe 40 |
| `same_line` | Etikett auf derselben Zeile. Vorgabe `true` |
| `max_distance` | hoechstens so viele Woerter dazwischen. Vorgabe 3 |
| `not_after` | Woerter, nach denen NICHT gegriffen wird |

Deutsche Schluessel (`regeln`, `art`, `woerter` …) und das Feld `stage`
werden gelesen, aber nicht still: `GET /api/regeln` meldet jeden davon.
Alle Regeln laufen wie Stufe 2; eine Stufenwahl gibt es nicht.
"""

from __future__ import annotations

from typing import Any

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from packs import Pack

import os
import re
import time
from dataclasses import dataclass
from pathlib import Path

import regex as _rx
import yaml

from core.masking import Span
from core.recognizers import Recognizer, anchor_variants

from core import pfade
from core.hinweise import Abbruch

def vorgabe() -> Path:
    """Die Regeldatei ohne ausdruecklichen Pfad: `MASCHERA_REGELN`, sonst der
    Ort nach XDG. Beim Aufruf aufgeloest (seit 2.7.0, G4); vorher stand hier
    eine Konstante, die `MASCHERA_REGELN` nicht kannte."""
    return Path(os.environ.get("MASCHERA_REGELN") or pfade.konfig("regeln.yaml"))

# Das Regelformat ist englisch — diese Datei schreibt der Anwender, und in
# der Schweiz sind das vier Sprachen.
#
# Deutsche Schluessel werden weiter gelesen, aber nicht still: die Datei
# kommt zurueck, dazu eine Warnung, die jeden Schluessel beim Namen nennt.
# Ein hartes Abweisen legte eine laufende Einrichtung lahm; ein stilles
# Annehmen liesse zwei Formate nebeneinander stehen.
DEUTSCH = {
    "rules": "regeln",
    "name": "bezeichnung",
    "placeholder": "platzhalter",
    "type": "art",
    "words": "woerter",
    "ignore_case": "ohne_gross",
    "labels": "etiketten",
    "value_form": "wertform",
    "pattern": "muster",
    "window": "fenster",
    "same_line": "gleiche_zeile",
    "max_distance": "hoechstabstand",
    "not_after": "nicht_nach",
}

# Die Arten und die Wertformen tragen ebenfalls englische Namen — ein
# englischer Schluessel mit deutschem Wert waere eine halbe Umstellung.
ARTEN_DEUTSCH = {"wordlist": "wortliste", "label": "etikett", "regex": "regex"}

# Wertformen. Der Anwender waehlt aus dieser Liste, statt Regex zu schreiben —
# ein falsch geschriebenes Muster ist eine Fehlerquelle, die man ihm nicht
# aufhalsen sollte.
WERTFORMEN = {
    # Mit Grenzen: sonst zerschnitt eine laengere Nummer in Stuecke, und
    # `digits_grouped` griff mit `\s` ueber Zeilenumbrueche (Gegenpruefung
    # 28.11.2026).
    "digits": r"(?<!\d){min_digits}(?!\d)",
    "digits_grouped": r"(?<!\d)\d[\d. \t'-]{{{min},{max}}}\d(?!\d)",
    # Endet nie auf Punkt oder Strich: der Satzpunkt nach «P48213.» ging
    # sonst im Platzhalter mit (seit 2.10.0).
    "alphanumeric": r"(?<![A-Za-z0-9])[A-Za-z0-9][A-Za-z0-9.\-]{{{min},{max}}}(?<![.\-])(?![A-Za-z0-9])",
    # Mit Grenzen und ohne Zeilenumbruch: «FALL123456» wurde sonst vorn und
    # hinten angeschnitten (Gegenpruefung 28.11.2026).
    "letter_digits": r"(?<![A-Za-z0-9])[A-Za-z]{{1,3}}[-. \t]?\d{{{min},{max}}}(?![A-Za-z0-9])",
    "to_end_of_line": r"[^\n]{{{min},{max}}}",
}
WERTFORMEN_DEUTSCH = {
    "digits": "ziffern",
    "digits_grouped": "ziffern_gruppiert",
    "alphanumeric": "alphanumerisch",
    "letter_digits": "buchstabe_ziffern",
    "to_end_of_line": "bis_zeilenende",
}


def _feld(spec: dict[str, Any], name: str, vorgabe: Any = None, altlasten: set[str] | None = None) -> Any:
    """Ein Feld der Regel — englisch, sonst deutsch, sonst die Vorgabe.

    ⚠️ `in` und nicht `get(...) or`: ein ausdrueckliches `false` oder eine
    leere Liste ist eine Angabe des Anwenders und keine fehlende. Bei
    `same_line: false` haette `or` die Vorgabe `true` zurueckgegeben und
    die Regel still anders wirken lassen, als sie dasteht.
    """
    if name in spec:
        return spec[name]
    deutsch = DEUTSCH.get(name)
    if deutsch and deutsch in spec:
        if altlasten is not None:
            altlasten.add(f"{deutsch} → {name}")
        return spec[deutsch]
    return vorgabe

# Ein Platzhalter unter drei Zeichen ist fast immer ein Fehler: «AG», «Bern»,
# «Wil» in einer Wortliste zerlegen jeden Text. Dieselbe Lehre wie bei den
# 23 Heimatorten mit zwei Zeichen (`Au`, `Rue`, `Sur`).
MIN_WORTLAENGE = 3

# Zeitschranke fuer eigene Regex. Ein unglueklich geschachtelter Ausdruck
# ((a+)+b) laeuft exponentiell und legt die App still lahm.
REGEX_BUDGET = 0.25
# Die harte Grenze beim Anwenden, je Regel und Text (Gesamtanalyse 1.12.2026,
# G13). `re` laesst sich nicht unterbrechen; jede Vorpruefung oben ist eine
# Heuristik, und `(xy|xyxy)+!` kam an allen vorbei. Eigene Regeln laufen
# deshalb mit dem Paket `regex`, das nach dieser Zeit abbricht. Das ist die
# Wache an der richtigen Stelle; die Vorpruefungen bleiben, damit eine
# langsame Regel schon beim Speichern auffaellt und nicht erst beim Maskieren.
LAUFZEIT_JE_REGEL = 2.0
PROBE = ("Musterstrasse 12, 3011 Bern, Dossier 2024-1234567890 " * 200)


@dataclass(frozen=True)
class Regel:
    id: str
    bezeichnung: str
    platzhalter: str
    tag: str
    recognizer: Recognizer


# Kurze Wiederholungen: daran zeigt sich katastrophales Backtracking, das
# auf `PROBE` nicht auffiel; `(a+)+b` bestand sie (Gegenpruefung 28.11.2026).
PROBEN_KURZ = tuple(z * 20 + "!" for z in ("a", "1", " ", "x.", "ab", "-"))
_GESCHACHTELT = re.compile(r"\((?:[^()\\]|\\.)*[+*](?:[^()\\]|\\.)*\)[+*{]")
# Wachstumsprobe: jedes Zeichen des Musters, wiederholt, ohne passendes Ende.
# `(X{1,5})+!`, `(b|bb)+z` und `((b+)c?)+z` bestanden die Proben oben und die
# statische Pruefung (Gegenpruefung 28.11.2026). Die Laenge waechst in
# Schritten; sobald die Zeit je Schritt sich vervielfacht oder eine Grenze
# reisst, ist die Regel abgelehnt, BEVOR die naechste, laengere Probe den
# Server aufhaelt. `re` laesst sich nicht unterbrechen, deshalb klein anfangen.
WACHSTUM_LAENGEN = (8, 12, 16, 20, 24)
WACHSTUM_GRENZE = 0.05


def _pruefe_regex(muster: Any, id: str) -> None:
    # Zweimal: mit `regex` (das beim Anwenden laeuft, mit Zeitgrenze) und mit
    # dem Standard-`re`. `regex` rechnet manche Muster harmlos, an denen `re`
    # haengt, aber nur bis zu einer gewissen Laenge; was schon unter `re` auf
    # kurzen Proben explodiert, wird beim Speichern abgelehnt und nicht erst
    # beim Maskieren an der Zeitgrenze.
    try:
        std = re.compile(muster.pattern,
                         re.IGNORECASE if muster.flags & _rx.IGNORECASE else 0)
    except re.error:
        std = None
    try:
        _pruefe_regex_zeit(muster, id, {"timeout": LAUFZEIT_JE_REGEL})
        if std is not None:
            _pruefe_regex_zeit(std, id, {})
    except TimeoutError:
        raise Abbruch(
            f"Regel {id!r}: das Muster rechnet bei einer Probe laenger als "
            f"{LAUFZEIT_JE_REGEL:g} s. Regel abgelehnt.",
            schluessel="regel_zu_langsam", id=id, dauer="∞")


def _dauer(muster: Any, probe: str, zeit: dict[str, Any]) -> float:
    beginn = time.perf_counter()
    muster.search(probe, **zeit)
    return time.perf_counter() - beginn


def _pruefe_regex_zeit(muster: Any, id: str, zeit: dict[str, Any]) -> None:
    if _GESCHACHTELT.search(muster.pattern):
        raise Abbruch(
            f"Regel {id!r}: geschachtelte Quantoren wie (a+)+ koennen bei "
            f"gewoehnlichem Text minutenlang rechnen. Regel abgelehnt.",
            schluessel="regel_zu_langsam", id=id, dauer="∞")
    zeichen = {"a", "1", " ", ".", "-", "x"}
    zeichen |= {c for c in muster.pattern if c.isalnum() or c in "-_.,:/'@#"}
    # Dazu Stuecke aus zwei bis vier Zeichen, wie sie im Muster stehen:
    # `(xy|xyxy)+!` wiederholt «xy», nicht ein einzelnes Zeichen, und kam an
    # der Einzelzeichen-Probe vorbei (Gesamtanalyse 1.12.2026, G13).
    stuecke: set[str] = set()
    for lauf in re.findall(r"[A-Za-z0-9]{2,}", muster.pattern):
        for laenge in (2, 3, 4):
            stuecke |= {lauf[i:i + laenge] for i in range(len(lauf) - laenge + 1)}
    proben = sorted(zeichen)[:60] + sorted(stuecke)[:40]
    for z in proben:
        for teil in dict.fromkeys((z, z.lower(), z.upper())):
            vorher = 0.0
            for n in WACHSTUM_LAENGEN:
                probe = teil * n + "\x00"
                t = _dauer(muster, probe, zeit)
                # Ein Verdacht zaehlt erst, wenn er sich wiederholt: stockt der
                # Rechner einmal 2 ms, fiel sonst eine harmlose Regel durch.
                for _ in range(2):
                    if t <= 0.002:
                        break
                    t = min(t, _dauer(muster, probe, zeit))
                if t > WACHSTUM_GRENZE or (n >= 16 and t > 0.002
                                           and t > 3 * max(vorher, 1e-6)):
                    raise Abbruch(
                        f"Regel {id!r}: das Muster rechnet bei wiederholten "
                        f"Zeichen exponentiell lange. Regel abgelehnt.",
                        schluessel="regel_zu_langsam", id=id, dauer="∞")
                vorher = t
    beginn = time.perf_counter()
    muster.findall(PROBE, **zeit)
    for probe in PROBEN_KURZ:
        muster.findall(probe, **zeit)
    dauer = time.perf_counter() - beginn
    if dauer > REGEX_BUDGET:
        raise Abbruch(
            f"Regel {id!r}: das Muster braucht {dauer:.2f} s auf einer "
            f"Probezeile von {len(PROBE)} Zeichen. Das ist zu langsam und "
            f"deutet auf katastrophales Backtracking hin, meist geschachtelte "
            f"Quantoren wie (a+)+. Regel abgelehnt.",
            schluessel="regel_zu_langsam", id=id, dauer=f"{dauer:.2f}")


def _nicht_negativ(spec: dict[str, Any], name: str, vorgabe: int, id: str,
                   altlasten: set[str] | None) -> int:
    """Ein Abstand: ganze Zahl ab 0. `window: -10` machte die Regel still
    wirkungslos (Gegenpruefung 28.11.2026)."""
    wert = int(_feld(spec, name, vorgabe, altlasten))
    if wert < 0:
        raise Abbruch(f"Regel {id!r}: `{name}` darf nicht negativ sein.",
                      schluessel="regel_feldtyp")
    return wert


def _muster_wortliste(spec: dict[str, Any], id: str, altlasten: set[str] | None) -> Any:
    """Art `wordlist` (aus `_baue` herausgeloest, seit 2.10.0, O8-G1)."""
    woerter = [str(w) for w in _feld(spec, "words", [], altlasten)
               if str(w).strip()]
    if not woerter:
        raise Abbruch(f"Regel {id!r}: `words` ist leer.",
                      schluessel="regel_woerter_leer", id=id)
    kurz = [w for w in woerter if len(w) < MIN_WORTLAENGE]
    if kurz:
        raise Abbruch(
            f"Regel {id!r}: zu kurze Eintraege {kurz}. Unter "
            f"{MIN_WORTLAENGE} Zeichen zerlegt eine Wortliste den ganzen "
            f"Text. «AG», «Wil» und «Au» kommen als Silbe ueberall vor.",
            schluessel="regel_woerter_kurz", id=id,
            kurz=", ".join(kurz), min=MIN_WORTLAENGE)
    # Laengste zuerst, sonst gewinnt das kuerzere Teilwort. Die Grenze nur
    # dort, wo der Eintrag mit einem Wortzeichen beginnt oder endet: nach
    # «Dr.» oder «C++» gibt es kein `\b`, und die Regel traf nie
    # (Gegenpruefung 27.11.2026).
    def grenzen(w: str) -> str:
        vorne = r"(?<!\w)" if re.match(r"\w", w) else ""
        hinten = r"(?!\w)" if re.search(r"\w$", w) else ""
        return vorne + re.escape(w) + hinten
    alternativen = "|".join(
        grenzen(w) for w in sorted(woerter, key=len, reverse=True))
    muster = _rx.compile(rf"(?:{alternativen})",
                        _rx.IGNORECASE
                        if _feld(spec, "ignore_case", False, altlasten)
                        else 0)
    return muster


def _muster_etikett(spec: dict[str, Any], id: str, altlasten: set[str] | None
                    ) -> tuple[Any, tuple[str, ...]]:
    """Art `label`: Muster und Etiketten (seit 2.10.0, O8-G1)."""
    etiketten = tuple(str(e)
                      for e in _feld(spec, "labels", [], altlasten)
                      if str(e))
    if not etiketten:
        raise Abbruch(
            f"Regel {id!r}: `labels` ist leer. Ohne Etikett wuerde die "
            f"Wertform jede beliebige Zahl im Dokument treffen.",
            schluessel="regel_etiketten_leer", id=id)
    form = _feld(spec, "value_form", "digits", altlasten)
    for engl, dtsch in WERTFORMEN_DEUTSCH.items():
        if form == dtsch and dtsch != engl:
            if altlasten is not None:
                altlasten.add(f"{dtsch} → {engl}")
            form = engl
    if form not in WERTFORMEN:
        raise Abbruch(
            f"Regel {id!r}: Wertform {form!r} unbekannt. "
            f"Moeglich: {', '.join(sorted(WERTFORMEN))}",
            schluessel="regel_wertform", id=id, form=str(form),
            moeglich=", ".join(sorted(WERTFORMEN)))
    mn, mx = int(spec.get("min", 1)), int(spec.get("max", 20))
    if not 1 <= mn <= mx <= 200:
        raise Abbruch(f"Regel {id!r}: min/max unplausibel ({mn}/{mx}).",
                      schluessel="regel_min_max", id=id, min=mn, max=mx)
    # Bei den gruppierten Formen zaehlen die Randziffern separat.
    # Nur bei `digits_grouped`: `letter_digits` hat keine Randziffern, und
    # aus `min: 2, max: 2` wurde `\d{0,0}` (Gegenpruefung 27.11.2026).
    min_original = mn
    if form == "digits_grouped":
        mn, mx = max(0, mn - 2), max(0, mx - 2)
    # `alphanumeric` hat ein erstes Zeichen ausserhalb der Wiederholung:
    # `min: 4` verlangte sonst fuenf (Gegenpruefung 28.11.2026).
    if form == "alphanumeric":
        mn, mx = max(0, mn - 1), max(0, mx - 1)
    quelle = WERTFORMEN[form].format(
        min=mn, max=mx, min_digits=rf"\d{{{mn},{mx}}}")
    # `digits_grouped` mit `min: 1`: auch eine einzelne Ziffer. Das Muster
    # verlangte sonst wegen `\d…\d` mindestens zwei.
    if form == "digits_grouped" and min_original <= 1:
        quelle = (rf"(?<!\d)(?:\d[\d. \t'-]{{{mn},{mx}}}\d|\d)(?!\d)")
    # `to_end_of_line` beginnt beim Etikett selbst: Text VOR dem Etikett auf
    # derselben Zeile verbrauchte sonst die Laenge, und das Ende des Werts
    # blieb stehen (Gegenpruefung 28.11.2026).
    if form == "to_end_of_line":
        alternativen = "|".join(re.escape(e) for e in
                                sorted(etiketten, key=len, reverse=True))
        # Bis zum Zeilenende, wie der Name sagt: `max` liess sonst das Ende
        # eines langen Werts im Klartext stehen.
        quelle = rf"(?i:{alternativen})[ \t:.\-]*[^\n]{{{mn},}}"
    muster = _rx.compile(quelle)
    return muster, etiketten


def _muster_regex(spec: dict[str, Any], id: str, altlasten: set[str] | None
                 ) -> tuple[Any, tuple[str, ...]]:
    """Art `regex`: Muster und Etiketten (seit 2.10.0, O8-G1)."""
    roh = _feld(spec, "pattern", altlasten=altlasten)
    if not roh:
        raise Abbruch(f"Regel {id!r}: `pattern` fehlt.",
                      schluessel="regel_muster_fehlt", id=id)
    try:
        # `ignore_case` gilt auch hier, nicht nur bei Wortlisten.
        muster = _rx.compile(roh, _rx.IGNORECASE
                             if _feld(spec, "ignore_case", False, altlasten)
                             else 0)
    except _rx.error as fehler:
        # Die Stelle ist uebersetzbar, der Text von `re` nicht.
        raise Abbruch(f"Regel {id!r}: ungueltiges Muster (Stelle {(fehler.pos or 0) + 1}).",
                      schluessel="regel_muster_ungueltig", id=id,
                      stelle=(fehler.pos or 0) + 1)
    # Ein Muster, das die leere Zeichenkette trifft (`foo|`, `a*`), setzte
    # an jede Stelle des Textes einen Platzhalter (Gegenpruefung 28.11.2026).
    try:
        leer = muster.fullmatch("", timeout=LAUFZEIT_JE_REGEL) is not None or any(
            m.start() == m.end() for probe in ("Hallo Welt 12", PROBE[:200])
            for m in muster.finditer(probe, timeout=LAUFZEIT_JE_REGEL))
    except TimeoutError:
        raise Abbruch(f"Regel {id!r}: das Muster rechnet zu lange. Regel abgelehnt.",
                      schluessel="regel_zu_langsam", id=id, dauer="∞")
    if leer:
        raise Abbruch(f"Regel {id!r}: das Muster trifft auch leeren Text "
                      f"(etwa ein `|` am Ende oder `*`). Regel abgelehnt.",
                      schluessel="regel_muster_leer", id=id)
    _pruefe_regex(muster, id)
    etiketten = tuple(str(e)
                      for e in _feld(spec, "labels", [], altlasten)
                      if str(e))
    return muster, etiketten


def _baue(spec: dict[str, Any], altlasten: set[str] | None = None) -> Regel:
    if not isinstance(spec, dict) or "id" not in spec:
        raise Abbruch("Eine Regel hat keine Kennung (`id`).",
                      schluessel="regel_ohne_kennung")
    id = str(spec["id"]).strip()
    if not re.fullmatch(r"[a-z0-9_]{2,32}", id):
        raise Abbruch(
            f"Regel-Kennung {id!r}: nur Kleinbuchstaben, Ziffern und "
            f"Unterstrich, 2 bis 32 Zeichen.",
            schluessel="regel_kennung", id=id)

    platzhalter = str(_feld(spec, "placeholder", altlasten=altlasten)
                      or id).strip()
    # Mit einem Buchstaben vorne, wie `PLACEHOLDER_RE` verlangt: `[2026Fall_1]`
    # wurde vergeben und beim Zurueckwandeln nie erkannt.
    # Unterstrich erlaubt wie in `PLACEHOLDER_RE`: sonst scheiterte jede Regel
    # mit `id: fall_nr` ohne eigenen Platzhalter (Gegenpruefung 28.11.2026).
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{1,19}", platzhalter):
        raise Abbruch(
            f"Regel {id!r}: Platzhalter {platzhalter!r} muss mit einem "
            f"Buchstaben beginnen und alphanumerisch sein, 2 bis 20 Zeichen. "
            f"Er landet als [{platzhalter}_1] im Text.",
            schluessel="regel_platzhalter", id=id, platzhalter=platzhalter)

    art = _feld(spec, "type", "label", altlasten)
    # Eine deutsche Art bei englischem Schluessel wird ebenfalls gemeldet.
    for engl, dtsch in ARTEN_DEUTSCH.items():
        if art == dtsch and dtsch != engl:
            if altlasten is not None:
                altlasten.add(f"{dtsch} → {engl}")
            art = engl
    # `stage` wird gelesen, uebergangen und gemeldet. Eine Stufenwahl fuer
    # eigene Regeln hat keine Wirkung: `merge` holt die Stufe aus der
    # Taxonomie des Packs, und `X_<id>` steht dort nicht. Nicht abweisen —
    # eine Regeldatei mit `stage` legte sonst die ganze Einrichtung lahm; und
    # nicht still uebergehen — sonst glaubte der Anwender an einen Vorrang,
    # den es nicht gibt.
    for _alt in ("stage", "stufe"):
        if _alt in spec and altlasten is not None:
            altlasten.add(f"{_alt} → ✕")
    stufe = 2
    etiketten: tuple[str, ...] = ()
    verlangt = False

    if art == "wordlist":
        muster = _muster_wortliste(spec, id, altlasten)
    elif art == "label":
        muster, etiketten = _muster_etikett(spec, id, altlasten)
        verlangt = True
    elif art == "regex":
        muster, etiketten = _muster_regex(spec, id, altlasten)
        verlangt = bool(etiketten)
    else:
        raise Abbruch(
            f"Regel {id!r}: Art {art!r} unbekannt. "
            f"Moeglich: {', '.join(sorted(ARTEN_DEUTSCH))}",
            schluessel="regel_art", id=id, art=str(art),
            moeglich=", ".join(sorted(ARTEN_DEUTSCH)))

    rec = Recognizer(
        tag=f"X_{id}",
        stage=stufe,
        regex=muster,
        validator=None,
        anchor_words=tuple(sorted(
            {v for w in etiketten for v in anchor_variants(w)})),
        anchor_required=verlangt,
        anchor_window=_nicht_negativ(spec, "window", 40, id, altlasten),
        anchor_after=False,
        anchor_same_line=bool(_feld(spec, "same_line", True, altlasten)),
        anchor_max_distance=None,
        anchor_max_words=_nicht_negativ(spec, "max_distance", 3, id, altlasten),
        anchor_not_davor=True,
        anchor_not=tuple(sorted(
            {v for w in _feld(spec, "not_after", (), altlasten)
             for v in anchor_variants(w)})),
    )
    return Regel(id=id,
                 bezeichnung=str(_feld(spec, "name", altlasten=altlasten)
                                 or id),
                 platzhalter=platzhalter, tag=f"X_{id}", recognizer=rec)


def lade(pfad: str | Path | None = None, pack: Pack | None = None,
         altlasten: set[str] | None = None) -> list[Regel]:
    """Regeln aus der YAML-Datei. Fehlt sie, ist das kein Fehler.

    `altlasten` ist eine Menge, in die veraltete Schluessel eingetragen
    werden — deutsche und `stage`. Ein Ausgabefeld und kein Rueckgabewert:
    `lade()` hat vier Aufrufer, und nur einer interessiert sich dafuer.
    """
    pfad = vorgabe() if pfad is None else Path(pfad)
    if not pfad.is_file():
        return []

    # Eine Regeldatei aus einem Windows-Editor (cp1252, UTF-16) gab einen
    # Absturz mit 500 statt einer Absage (Gegenpruefung 28.11.2026).
    try:
        text = pfad.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        raise Abbruch("Regeldatei ist nicht in UTF-8 gespeichert.",
                      schluessel="regeln_kein_utf8")
    return lade_text(text, pack, altlasten)


def lade_text(text: str, pack: Pack | None = None,
              altlasten: set[str] | None = None) -> list[Regel]:
    """Wie `lade`, aber aus einem Text (seit 2.9.0).

    `PUT /api/regeln` prueft damit vor dem Speichern, ohne die Regeln
    vorher in eine temporaere Datei zu legen; sie koennen Namen tragen.
    """
    # Keine Anker und Verweise (`&a` / `*a`): eine Kette davon blaeht sich beim
    # Lesen auf, und eine Regeldatei braucht sie nicht (Gegenpruefung 28.11.2026).
    try:
        if any(isinstance(e, yaml.AliasEvent) for e in yaml.parse(text)):
            raise Abbruch("Regeldatei mit YAML-Verweisen (*name) wird nicht "
                          "gelesen.", schluessel="regeln_alias")
    except yaml.YAMLError:
        pass
    try:
        daten = yaml.safe_load(text) or {}
    except yaml.YAMLError as fehler:
        # Die Zeile ist uebersetzbar, der Text des YAML-Lesers nicht.
        marke = getattr(fehler, "problem_mark", None)
        zeile = marke.line + 1 if marke is not None else 0
        # Nur die Zeile, nicht der englische Text des YAML-Lesers: der ginge
        # sonst ueber `begruendet` in die Antwort (Gegenpruefung 28.11.2026).
        raise Abbruch(f"Regeldatei ist kein gueltiges YAML (Zeile {zeile}).",
                      schluessel="regeln_kein_yaml", zeile=zeile)
    # Die Wurzel muss ein Objekt mit `rules:` sein. Eine blosse Liste wurde
    # still als «keine Regeln» gelesen, und `PUT /api/regeln` ueberschrieb so
    # die bestehende Datei mit nichts (Gegenpruefung 27.11.2026).
    if not isinstance(daten, dict):
        raise Abbruch("Regeldatei: oben muss `rules:` stehen, mit den Regeln "
                      "darunter.", schluessel="regeln_form")
    liste = _feld(daten, "rules", [], altlasten)
    # Eine Datei in einem anderen Format (`patterns:` statt `rules:`) ergab
    # still null Regeln, und die Oberflaeche meldete «Gespeichert» (Issue #24,
    # 8.12.2026). Was oben steht und weder `version` noch `rules` ist, wird
    # abgewiesen, statt uebergangen.
    erlaubt = {"version", "rules", "active", DEUTSCH.get("rules", "rules")}
    fremd = sorted(str(k) for k in daten if str(k) not in erlaubt
                   and not (altlasten is not None and str(k) in altlasten))
    # Auch neben einer gueltigen Liste: ein angehaengter `patterns:`-Block
    # fiel sonst still weg (Gegenpruefung 8.12.2026, B4).
    if fremd:
        raise Abbruch("Regeldatei: oben muss `rules:` stehen, mit den Regeln "
                      "darunter.", schluessel="regeln_form")
    if not isinstance(liste, list):
        raise Abbruch("Regeldatei: unter `rules:` steht keine Liste.",
                      schluessel="regeln_form")
    # `active: false` schaltet die eigenen Regeln aus, ohne sie zu loeschen
    # (seit 2.10.0). Nur wahr oder falsch: «nein» als Text waere sonst wahr.
    if "active" in daten and not isinstance(daten["active"], bool):
        raise Abbruch("Regeldatei: `active` ist true oder false.",
                      schluessel="regeln_form")
    # Ein falscher Feldtyp (`words: 123`) war ein TypeError und ein 500 bei
    # jedem Maskieren und beim Oeffnen des Editors (Gegenpruefung 28.11.2026).
    try:
        regeln = [_baue(s, altlasten) for s in liste]
    except (TypeError, ValueError, AttributeError):
        # Ohne den Text der Ausnahme, wie beim YAML-Fehler darueber.
        raise Abbruch("Regeldatei: ein Feld hat den falschen Typ.",
                      schluessel="regel_feldtyp")

    kennungen = [r.id for r in regeln]
    doppelt = {k for k in kennungen if kennungen.count(k) > 1}
    if doppelt:
        raise Abbruch(f"Doppelte Regel-Kennungen: {sorted(doppelt)}",
                      schluessel="regeln_doppelt",
                      kennungen=", ".join(sorted(doppelt)))

    # Zwei eigene Regeln mit demselben Platzhalter zaehlen gemeinsam: aus
    # AlphaWert und BetaWert wurden beide `[Fall_1]`, und das Woerterbuch
    # behielt nur einen (Gegenpruefung 27.11.2026).
    # Ohne Ruecksicht auf die Schreibweise: `Fall` und `fall` sehen im Text
    # verwechselbar aus und fallen beim Zurueckwandeln zusammen
    # (Gegenpruefung 28.11.2026).
    platzhalter = [r.platzhalter.lower() for r in regeln]
    doppelt = {r.platzhalter for r in regeln
               if platzhalter.count(r.platzhalter.lower()) > 1}
    if doppelt:
        raise Abbruch(f"Platzhalter mehrfach vergeben: {sorted(doppelt)}",
                      schluessel="regel_platzhalter_doppelt",
                      platzhalter=", ".join(sorted(doppelt)))

    # Der Platzhalter-Namensraum darf nicht mit dem Pack kollidieren, sonst
    # zeigt [Name_1] auf zwei verschiedene Werte und die Rueckfuehrung ist
    # kaputt — ein Fehler, den man erst beim Zurueckschreiben bemerkt.
    if pack is not None:
        # Ohne Ruecksicht auf die Schreibweise: `fullname` neben `FULLNAME`
        # sieht in einem Text gleich aus (Gegenpruefung 28.11.2026).
        belegt = {t.placeholder.lower() for t in pack.get_tags() if t.placeholder}
        kollision = {r.platzhalter for r in regeln if r.platzhalter.lower() in belegt}
        if kollision:
            raise Abbruch(
                f"Platzhalter {sorted(kollision)} sind im Pack bereits "
                f"vergeben. Anderen Namen waehlen, sonst zeigt derselbe "
                f"Platzhalter auf zwei verschiedene Werte.",
                schluessel="regel_platzhalter_vergeben",
                platzhalter=", ".join(sorted(kollision)))
    return regeln


# Der Schalter der eigenen Regeln: eine
# Zeile `active: false` oben in der Regeldatei. In der Datei und nicht in den
# Einstellungen, damit Oberflaeche, `/v1` und MCP denselben Stand sehen und
# die Datei nur EINEN Verwalter hat (`PUT /api/regeln`). Die Regeln der IT
# kennen den Schalter nicht: `Zustand.regeln` fragt ihn nur fuer die eigenen.
_SCHALTER = re.compile(r"^active[ \t]*:.*(?:\r?\n|$)", re.M)

# Was im Feld steht, solange es noch keine eigene Regeldatei gibt: zwei
# Beispiele, ausgeschaltet. Etiketten in vier Sprachen, Schluessel englisch.
BEISPIEL = """version: 1
rules:
  - id: dossier
    name: Dossier-Nr.
    placeholder: Dossier
    type: label
    labels: ["Dossier-Nr.", "Dossiernummer", "No de dossier",
             "N. dossier", "File no."]
    value_form: digits_grouped
    min: 4
    max: 14

  - id: personen_nr
    name: Personen-Nr.
    placeholder: PersNr
    type: label
    labels: ["Personen-Nr.", "Personennummer", "No de personne",
             "N. persona", "Person no."]
    value_form: alphanumeric
    min: 4
    max: 12
"""


def ohne_schalter(text: str) -> str:
    """Die Regeldatei ohne die Zeile `active:`, so wie das Feld sie zeigt."""
    return _SCHALTER.sub("", text).lstrip("\n")


def mit_schalter(text: str, an: bool) -> str:
    """Den Schalter setzen: ausgeschaltet steht `active: false` zuoberst."""
    rest = ohne_schalter(text)
    return rest if an else "active: false\n" + rest


def ist_aktiv(pfad: str | Path | None = None) -> bool:
    """Gilt die eigene Regeldatei? Fehlt sie, gibt es nichts anzuwenden.

    Eine unlesbare Datei gilt als eingeschaltet: dann meldet `lade` den
    Fehler, statt ihn hinter einem stillen «aus» zu verstecken.
    """
    pfad = vorgabe() if pfad is None else Path(pfad)
    if not pfad.is_file():
        return False
    try:
        daten = yaml.safe_load(pfad.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, yaml.YAMLError):
        return True
    return not (isinstance(daten, dict) and daten.get("active") is False)


def gegen_zentral(regeln: list[Regel], zentral: list[Regel]) -> None:
    """Eigene Regeln gegen die zentralen der IT pruefen (seit 2.9.0).

    Eine eigene Regel mit der Kennung einer zentralen fiel beim Maskieren
    still weg, war aber als gespeichert und aktiv gemeldet; ihr Wert blieb
    im Klartext (Gegenpruefung 8.12.2026, B2). Ein gemeinsamer Platzhalter
    gab zwei Werten dieselbe Nummer, und die Rueckwandlung setzte still den
    falschen ein (B3). Beides wird abgewiesen, beim Speichern wie beim
    Maskieren, denn die IT kann eine zentrale Regel spaeter hinzufuegen.
    """
    if not zentral:
        return
    kennungen = {r.id for r in zentral}
    gleich = sorted({r.id for r in regeln if r.id in kennungen})
    if gleich:
        raise Abbruch(
            f"Regel-Kennungen {gleich} sind von der IT schon vergeben. "
            f"Anderen Namen waehlen.",
            schluessel="regeln_kennung_zentral",
            kennungen=", ".join(gleich))
    plaetze = {r.platzhalter.lower() for r in zentral}
    gleich = sorted({r.platzhalter for r in regeln
                     if r.platzhalter.lower() in plaetze})
    if gleich:
        raise Abbruch(
            f"Platzhalter {gleich} sind von einer Regel der IT schon "
            f"vergeben. Anderen Namen waehlen.",
            schluessel="regel_platzhalter_zentral",
            platzhalter=", ".join(gleich))


def erkenne(text: str, regeln: list[Regel]) -> list[Span]:
    """Treffer der Benutzerregeln. Quelle `benutzer`, damit sie im Bericht
    von Modell- und Packtreffern unterscheidbar sind."""
    out: list[Span] = []
    for regel in regeln:
        rec = regel.recognizer
        vergeben: set[int] = set()
        try:
            # `rec.regex` ist bei eigenen Regeln ein Muster aus `regex` (mit
            # Zeitgrenze), nicht aus `re`; `Recognizer` nennt den Typ von `re`.
            treffer = list(rec.regex.finditer(text, timeout=LAUFZEIT_JE_REGEL))  # type: ignore[call-overload]
        except TimeoutError:
            raise Abbruch(
                f"Regel {regel.id!r}: das Muster rechnete auf diesem Text "
                f"laenger als {LAUFZEIT_JE_REGEL:g} s und wurde abgebrochen.",
                schluessel="regel_zu_langsam", id=regel.id,
                dauer=f">{LAUFZEIT_JE_REGEL:g}")
        for m in treffer:
            start, end = m.start(), m.end()
            if start == end:
                continue
            if rec.anchor_words:
                start = rec.trim_to_anchor(text, start, end)
            if rec.blocked(text, start, end):
                continue
            if rec.anchor_required and not rec.has_anchor(text, start, end):
                continue
            # Zu einem Etikett gehoert EIN Wert: der erste danach. Seit der
            # Abstand in Woertern zaehlt, griff die Regel sonst auch das Wort
            # hinter dem Wert («Kunden-Nr. AB12 aktiv»).
            if rec.anchor_required and rec.anchor_words:
                etikett = start - (rec.anchor_distance(text, start, end) or 0)
                if etikett in vergeben:
                    continue
                vergeben.add(etikett)
            out.append(Span(regel.tag, start, end, source="benutzer"))
    return out


def aktionen(regeln: list[Regel]) -> dict[str, str]:
    return {r.tag: "mask" for r in regeln}


def platzhalter(regeln: list[Regel]) -> dict[str, str]:
    return {r.tag: r.platzhalter for r in regeln}


def stufen(regeln: list[Regel]) -> dict[str, int]:
    return {r.tag: r.recognizer.stage for r in regeln}
