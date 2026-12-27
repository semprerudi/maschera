"""Was ist das fuer ein Wort? Titel, Anrede, Firma, Menge, Monat; dazu Namen hinter Titeln und Partikeln."""
from __future__ import annotations

import re

from core.masking import Span
from core.woerter import Woerter

# bleibt (Abkuerzungen wie «Dr.», «AG.»); ein Bindestrich auch (Namen).
_RAND = set(" \t\n,;:«»\"„“”‚‘")

_KUERZEL = re.compile(r"[A-ZÄÖÜ]{2,4}|(?:[A-ZÄÖÜ]\.){2,4}")

# Zwischen Name und Kuerzel: Komma, Klammer, Strich, Schraegstrich, Leerraum.
_ZWISCHEN = re.compile(r"[\s,(\-–/]*")

# Form einiger Arten, die sich an ihrem Aufbau erkennen lassen. Ein Treffer
# des Modells ohne diese Form traegt die falsche Art.
_FORM = {
    "EMAIL": lambda w: "@" in w,
    "URL": lambda w: "." in w or "://" in w,
}

_WORT_DAVOR = re.compile(r"([\w'’]+)[\s-]*$")


def _monat_nach_zeitwort(text: str, a: int, b: int, listen: Woerter) -> bool:
    if text[a:b].lower() not in listen.monate:
        return False
    m = _WORT_DAVOR.search(text, max(0, a - 30), a)
    return m is not None and m.group(1).lower().replace("’", "'") in listen.zeitwoerter

# Nach der Zahl: Bruchteil, Strich oder Leerraum, dann das Zimmerwort
_ZIMMER_DANACH = re.compile(r"(?:½|[.,]5)?\s?-?\s?([\w.]+)")


def _bindewort(wort: str, listen: Woerter) -> bool:
    # «ET» in Grossbuchstaben ist ein Kuerzel, kein «et» (wie bei _leerwort).
    if len(wort) > 1 and wort.isupper():
        return False
    return wort.lower() in listen.bindewoerter


def _zimmerzahl(text: str, a: int, b: int, listen: Woerter) -> bool:
    """«3½» in «3½-Zimmer»: eine Wohnungsgroesse, kein Alter (seit 2.10.0)."""
    if not re.fullmatch(r"\d{1,2}(?:½|[.,]5)?", text[a:b]):
        return False
    m = _ZIMMER_DANACH.match(text, b)
    return m is not None and m.group(1).lower() in listen.zimmerwoerter


_NACKTE_ZAHL = re.compile(r"\d[\d.,'’]*")
_VOR_ZAHL = re.compile(r"(?<![\w-])([^\W\d_]+)(?:[ \u00a0]?:)?[ \u00a0]{1,3}$")
_NACH_ZAHL = re.compile(r"[ \u00a0]([^\W\d_]+)")


def _menge(text: str, s: Span, listen: Woerter) -> bool:
    """«Kilometerstand 49889», «7069 Stück»: eine Menge (seit 3.5.0).

    Nur fuer Treffer des Modells auf eine nackte Zahl; Muster und eigene Regeln
    kommen hier nicht vorbei. Folgt ein gross geschriebenes Wort, das keine
    Einheit ist, bleibt eine Postleitzahl: «Umsatz 3600 Thun»."""
    if s.tag not in listen.tags_nummern or not _NACKTE_ZAHL.fullmatch(text, s.start, s.end):
        return False
    danach = _NACH_ZAHL.match(text, s.end)
    if danach and danach.group(1).lower() in listen.mengeneinheiten:
        return True
    if danach and danach.group(1)[0].isupper():
        return False
    davor = _VOR_ZAHL.search(text, max(0, s.start - 40), s.start)
    return davor is not None and davor.group(1).lower() in listen.mengenwoerter


def _gliederwort(wort: str, listen: Woerter) -> bool:
    return wort.lower().rstrip(".:") in listen.gliederwoerter


def _leerwort(wort: str, listen: Woerter) -> bool:
    klein = wort.lower()
    # Zuerst: Ueberschriften stehen oft in Grossbuchstaben («TRAKTANDEN»).
    if klein.rstrip(".:") in listen.gliederwoerter:
        return True
    # In Grossbuchstaben ist es ein Kuerzel («Technicienne ET»), kein Artikel.
    if len(wort.rstrip(".")) > 1 and wort.isupper():
        return False
    return klein.rstrip(".") in listen.leerwoerter or klein in listen.leerwoerter


def _orgwort(wort: str, listen: Woerter) -> bool:
    w = wort.lower().strip(_SCHLUSS + "(«\"„“")
    return (w in listen.orgwoerter or w in listen.orte
            or (len(w) >= 7 and w.endswith(("ung", "schaft", "heit", "keit"))))

_WORT = re.compile(r"\S+")

_SCHLUSS = ".,;:)»\"”"


def _titelwort(wort: str, listen: Woerter) -> bool:
    form = re.split(r"['’]", wort.rstrip(_SCHLUSS.replace(".", "")))[-1]
    if form.lstrip("(«\"„“") in listen.titel_form:
        return True
    roh = re.split(r"['’]", wort.rstrip(_SCHLUSS))[-1]
    # In Grossbuchstaben ohne Punkt ist es ein Kuerzel («SM DR EGZ»), kein
    # Titel. Mit Punkt schon: «DR. MED. CHRISTINE ZURBRIGGEN» im Briefkopf.
    if len(roh) > 1 and roh.isupper() and not form.endswith("."):
        return False
    # «l'Avv.», «dell'avv.»: das Wort nach dem Apostroph
    w = roh.lower()
    if (roh.islower() or roh.isupper()) and w.rstrip(".") in listen.titel_klein:
        return True
    return w in listen.titel or w.rstrip(".") in listen.titel


def _anredewort(wort: str, listen: Woerter) -> bool:
    form = wort.rstrip(_SCHLUSS.replace(".", ""))
    if form in listen.titel_form and form not in ("RA", "RAin"):
        return True
    return wort.rstrip(_SCHLUSS).lower() in listen.anreden


def _mehrzahl(wort: str, listen: Woerter) -> bool:
    form = wort.rstrip(_SCHLUSS.replace(".", ""))
    return form in listen.mehrzahl or form.rstrip(".").lower() in listen.mehrzahl


def _mehrzahl_davor(text: str, a: int, listen: Woerter) -> bool:
    """Steht vor dem Treffer «MM. Dubois et» oder «Herren Meier und»?

    Das Modell trennt den zweiten Namen ab («et Favre» als ORG, «Favre»
    als JOBTITLE); er gehoert aber zur Anrede in der Mehrzahl (G6).
    """
    woerter = text[max(0, a - 60):a].split()
    und = bool(woerter) and woerter[-1].lower() in listen.und
    if und:
        woerter.pop()
    namen = 0
    while woerter and _namenswort(woerter[-1]) and not _titelwort(woerter[-1], listen) \
            and not woerter[-1].endswith((",", ";", ":")) and namen < 3:
        woerter.pop()
        namen += 1
    if not woerter or not namen or not _mehrzahl(woerter[-1], listen):
        return False
    # Ohne «und» davor muss der Treffer selbst mit «und» beginnen.
    return und or text[a:].split(maxsplit=1)[0].lower() in listen.und


def _firma(woerter: list[str], listen: Woerter) -> bool:
    return any(w.lower().strip(_SCHLUSS + "(«\"„“") in listen.firmenwoerter
               for w in woerter)


def _grosswort(wort: str) -> bool:
    w = wort.lstrip("(«\"„“")
    return bool(w) and w[0].isupper() and any(c.isalpha() for c in w)


def _namenswort(wort: str) -> bool:
    """Gross geschrieben, aber kein kurzes Kuerzel («dipl. ETH», «HFP»)."""
    kern = wort.strip(_SCHLUSS + "(«\"„“")
    return _grosswort(wort) and not (kern.isupper() and len(kern) <= 4)


def _partikelname(text: str, a: int, b: int, listen: Woerter) -> int | None:
    """Ende eines Nachnamens mit Partikel am Anfang von text[a:b]
    («von Gunten», «van der Berg», «de la Tour», «d'Alessandro»), oder None.
    Bis zu drei Partikel, dann ein gross geschriebenes Wort."""
    woerter = list(_WORT.finditer(text, a, b))
    i = 0
    while i < min(3, len(woerter)) and woerter[i].group().lower() in listen.partikel:
        i += 1
    if i < len(woerter):
        w = woerter[i]
        m = listen.partikel_muster.match(w.group())
        kern = w.group()[m.end():] if m else w.group()
        if (i or m) and _namenswort(kern) and not _firma([kern], listen) \
                and not _orgwort(kern.strip(_SCHLUSS), listen):
            ende = w.end()
            while ende > w.start() and text[ende - 1] in _SCHLUSS:
                ende -= 1
            return ende
    return None


def _namen_nach_titel(text: str, a: int, b: int, listen: Woerter) -> list[tuple[int, int]]:
    """Personennamen nach einem Titel innerhalb von text[a:b].

    Ein Titel (`TITEL`) direkt vor dem Treffer zaehlt mit: «Dr» und
    «. Simon» kamen als zwei Treffer. Nach dem Titel bis zu drei Woerter mit
    grossem Anfang; ein Komma, ein klein geschriebenes Wort oder ein
    weiterer Titel beendet den Namen.
    """
    davor = re.search(r"(\S+)\s*$", text[max(0, a - 24):a])
    titel_offen = davor is not None and _titelwort(davor.group(1), listen)
    mehrzahl = davor is not None and titel_offen and _mehrzahl(davor.group(1), listen)
    if not titel_offen and _mehrzahl_davor(text, a, listen):
        titel_offen = mehrzahl = True
    namen: list[tuple[int, int]] = []
    lauf: list[tuple[int, int]] = []

    versalien = False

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
                wort.lower() in listen.partikel or listen.partikel_muster.match(wort)):
            ende = _partikelname(text, m.start(), b, listen)
            if ende is not None:
                lauf.append((m.start(), ende))
                while i < len(woerter) and woerter[i].start() < ende:
                    i += 1
                schliessen()
                titel_offen = False
                continue
        if _titelwort(wort, listen):
            schliessen()
            titel_offen = True
            # «PROF. DR. ANNA KELLER»: hier ist ANNA ein Name und kein Kuerzel.
            versalien = wort.isupper() and len(wort) > 2
            mehrzahl = _mehrzahl(wort, listen)
            continue
        if mehrzahl and wort.lower() in listen.und:
            schliessen()
            continue
        # Eine Initiale mit Punkt vor einem Namen: «Frau T. Meier», «Mme T.
        # Rochat». Als Kuerzel («HFP») beendete sie den
        # Namen, und die ganze Zeile blieb ORG.
        initiale = (len(text[x:y]) == 1 and text[x:y].isupper()
                    and text[y:y + 1] == "." and i < len(woerter)
                    and _namenswort(woerter[i].group()))
        kurz = (versalien and y - x >= 3 and text[x:y].isupper()
                and _grosswort(wort) and not _orgwort(text[x:y], listen))
        if titel_offen and (_namenswort(text[x:y]) or initiale or kurz) and len(lauf) < 3 \
                and not _leerwort(text[x:y], listen) and not _firma([text[x:y]], listen):
            lauf.append((x, y))
            if wort.endswith((",", ";", ":")):
                schliessen()
                titel_offen = False
            continue
        schliessen()
        titel_offen = False
    schliessen()
    return namen


def _rest_behalten(text: str, a: int, b: int, listen: Woerter) -> tuple[int, int] | None:
    """Was von einem Treffer neben den Namen bleibt, ohne «und» am Rand.

    Titel bleiben darin: «Étude de Maître» und «dipl.» sind Teil der
    Organisation oder der Funktion und blieben sonst als einziges Stueck im
    Klartext (synthetische Messung 4.12.2026).
    """
    woerter = [m for m in _WORT.finditer(text, a, b)]
    while woerter and woerter[0].group().lower().strip(_SCHLUSS) in listen.und:
        woerter.pop(0)
    while woerter and woerter[-1].group().lower().strip(_SCHLUSS) in listen.und:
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
