"""Regeln nach dem Modell: Spannen geraderuecken, teilen, umbenennen, verwerfen.

Jede Regel nimmt Text, Spannen und die Wortlisten des Packs (`core/woerter.py`)
und gibt Spannen zurueck. Reihenfolge und Vorrang stehen in `core/inference.py`.
"""

from __future__ import annotations

import re
from dataclasses import replace

from core.laeufer import Scored
from core.masking import Span
from core.woerter import Woerter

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
# "aus" gar nicht (nur fuer Vergleichsmessungen).
ORG_KETTE = "kette"


def _namenslauf(text: str, a: int, b: int, listen: Woerter) -> tuple[int, int] | None:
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
        if (len(lauf) < 2 and _namenswort(w) and not _leerwort(w, listen)
                and "." not in m.group().rstrip(",;:)»\"”")
                and not _titelwort(m.group(), listen) and not _firma([w], listen)
                and not _orgwort(w, listen)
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
        if (_grosswort(v) and not v.endswith(".") and not _titelwort(v, listen)
                and not _leerwort(vk, listen) and not _orgwort(vk, listen)
                and not vk.endswith(tuple(listen.berufsendungen))):
            return None
    x, y = lauf[0].start(), lauf[-1].end()
    while x < y and text[x] in "(«\"„“":
        x += 1
    while y > x and text[y - 1] in _SCHLUSS:
        y -= 1
    return (x, y) if x < y else None


def _org_kette_teilen(text: str, s: Span, personen: set[str], listen: Woerter) -> list[Span]:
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
    if (ganz and all(w in personen for w in ganz) and not _firma(ganz, listen)
            and not any(_orgwort(w, listen) for w in ganz)):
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
        if not woerter or _firma(woerter, listen):
            continue
        lauf = _namenslauf(text, x, y, listen)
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
                       and not any(_firma(text[p:q].split(), listen)
                                   or any(_orgwort(w.strip(_SCHLUSS), listen)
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
        if m and w in personen and not _orgwort(w, listen) and not _firma([w], listen):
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


def _raender_saeubern(text: str, spans: list[Span]) -> list[Span]:
    """Schritt 1: Satzzeichen und einzelne Klammern am Rand weg."""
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
    return gesaeubert


def _nur_anrede(text: str, s: Span, listen: Woerter) -> bool:
    """Eine Anrede als ORG oder JOBTITLE faellt auch neben einem Namen weg
    («Frau» vor «Wolf», G7): als Name bleibt sie, «Herr» ist auch ein Nachname."""
    return s.tag in ("ORG", "JOBTITLE") and all(
        _anredewort(w, listen) or w.lower() in listen.zuhanden
        for w in text[s.start:s.end].split())


def _anrede_als_vorname(text: str, s: Span, listen: Woerter) -> bool:
    """Eine abgekuerzte Anrede, die das Modell als Vornamen liefert («Hrn.» vor
    «Peter Zbinden», Pruefung vor 2.8.0): sie ist nie ein Vorname. Ein einzelner
    Buchstabe («M.») bleibt, er kann eine Initiale sein; ausgeschriebene Anreden
    auch, «Herr» ist ein Nachname."""
    w = text[s.start:s.end].strip()
    kern = w.rstrip(".")
    return (s.tag == "GIVENNAME" and " " not in w and len(kern) > 1
            and _anredewort(w, listen)
            and (w.endswith(".") or kern.lower() in listen.anrede_kurz))


def _leeres_weg(text: str, gesaeubert: list[Span], listen: Woerter) -> list[Span]:
    """Schritt 5: Leerwoerter, Gliederungswoerter, Monate, Zimmerzahlen und Mengen weg."""
    # 5. Ein Leerwort allein faellt weg, aber nur, wenn direkt daneben kein
    #    anderer Namensteil steht: in «Tom Le» ist «Le» ein Nachname.
    namensteile = [(s.start, s.end) for s in gesaeubert if s.tag in listen.tags_namen]
    def allein(s: Span) -> bool:
        return not any((a, b) != (s.start, s.end)
                       and (0 <= s.start - b <= 2 or 0 <= a - s.end <= 2)
                       for a, b in namensteile)
    # Gliederungswoerter fallen auch neben einem Namen weg («Vorsitz: Petra
    # Arnold»): sie sind nie ein Nachname, anders als «Le» in «Tom Le».
    return [s for s in gesaeubert
            if not (_gliederwort(text[s.start:s.end], listen) or _nur_anrede(text, s, listen)
                    # «1» aus der Zeile «## 1» vor einer Folie ist keine Firma
                    or (s.tag == "ORG" and re.fullmatch(r"\W*\d{1,3}\W*",
                                                       text[s.start:s.end]))
                    or (_leerwort(text[s.start:s.end], listen) and allein(s))
                    or (s.tag in listen.tags_namen
                        and _monat_nach_zeitwort(text, s.start, s.end, listen))
                    or (s.tag not in listen.tags_namen
                        and _bindewort(text[s.start:s.end], listen))
                    or _zimmerzahl(text, s.start, s.end, listen)
                    or _menge(text, s, listen))]


def _personen_aus_firmen(text: str, gesaeubert: list[Span], listen: Woerter) -> list[Span]:
    """Schritt 6: Personen, die das Modell als ORG oder JOBTITLE liefert."""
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
        partikel = _partikelname(text, s.start, s.end, listen) if s.tag == "ORG" else None
        if partikel is not None and any(
                0 < s.start - e <= 1 and text[e:s.start].isspace() for e in namen_ende):
            getrennt.append(Span("FULLNAME", s.start, partikel, source=s.source))
            rest = _rest_behalten(text, partikel, s.end, listen)
            if rest:
                getrennt.append(Span(s.tag, *rest, source=s.source))
            continue
        if _firma(woerter, listen):
            # «Mr John Smith of Example Holding AG» (seit 2.9.0, O8-G12): das
            # Firmenwort steht hinter einem Verbindungswort. Ist der Teil
            # davor eine Person nach Anrede oder Titel ohne Firmenwort, wird
            # er geteilt; das Verbindungswort bleibt lesbar.
            verb = next((m for m in _WORT.finditer(text, s.start, s.end)
                         if m.group().lower() in listen.verbinder), None)
            links = text[s.start:verb.start()].split() if verb else []
            namen_v = (_namen_nach_titel(text, s.start, verb.start(), listen)
                       if verb and links and not _firma(links, listen) else [])
            # «[Jean][-Luc Rochat de Banque Cantonale SA]», «[Jean-Luc] [Rochat de …]»:
            # der Treffer beginnt mitten im Namen, der davor anfing.
            vor = getrennt[-1] if getrennt and getrennt[-1].tag in listen.tags_namen else None
            klebt = vor is not None and vor.start < s.start <= vor.end and text[s.start] == "-"
            if (verb and not namen_v and 1 <= len(links) <= 2 and (klebt or s.start - 1 in vornamen_ende | namen_ende)
                    and all(_namenswort(w.lstrip("-")) and not _orgwort(w.lstrip("-"), listen) for w in links)
                    and not _firma(links, listen)):
                ab = s.start
                if klebt:
                    ab = getrennt.pop().start
                namen_v = [(ab, s.start + len(text[s.start:verb.start()].rstrip()))]
                s = replace(s, start=ab)
            if not namen_v or not verb:
                getrennt.append(s)
                continue
            stellen = [s.start, *[g for n in namen_v for g in n], verb.start()]
            for i in range(0, len(stellen), 2):
                rest = _rest_behalten(text, stellen[i], stellen[i + 1], listen)
                if rest:
                    getrennt.append(Span(s.tag, *rest, source=s.source))
            getrennt.extend(Span("FULLNAME", x, y, source=s.source)
                            for x, y in namen_v)
            rest = _rest_behalten(text, verb.end(), s.end, listen)
            if rest:
                getrennt.append(Span(s.tag, *rest, source=s.source))
            continue
        if (s.tag == "ORG" and 1 <= len(woerter) <= 2
                and all(_grosswort(w) and not _leerwort(w, listen) for w in woerter)
                and any(0 < s.start - e <= 1 and text[e:s.start].isspace()
                        for e in vornamen_ende)):
            getrennt.append(Span("FULLNAME", s.start, s.end, source=s.source))
            continue
        namen_t = _namen_nach_titel(text, s.start, s.end, listen)
        if not namen_t:
            getrennt.append(s)
            continue
        stellen = [s.start, *[g for n in namen_t for g in n], s.end]
        for i in range(0, len(stellen), 2):
            rest = _rest_behalten(text, stellen[i], stellen[i + 1], listen)
            if rest:
                getrennt.append(Span(s.tag, *rest, source=s.source))
        getrennt.extend(Span("FULLNAME", x, y, source=s.source)
                        for x, y in namen_t)
    return sorted(getrennt, key=lambda s: (s.start, s.end))


def _org_ketten(text: str, gesaeubert: list[Span], listen: Woerter) -> list[Span]:
    """Schritt 7: Personennamen in einer ORG-Kette (seit 2.9.0, M1, O8-G11)."""
    # Was im Dokument schon als Person erkannt ist, zaehlt als Beleg.
    personen = {w.strip(_SCHLUSS) for p in gesaeubert if p.tag in listen.tags_namen
                for w in text[p.start:p.end].split()}
    return sorted(
        (t for p in gesaeubert
         for t in (_org_kette_teilen(text, p, personen, listen) if p.tag == "ORG" else [p])),
        key=lambda s: (s.start, s.end))


def _kuerzel_pruefen(text: str, gesaeubert: list[Span], listen: Woerter) -> list[Span]:
    """Schritte 2 bis 4: Rollen- und Personenkuerzel, Form von EMAIL und URL."""
    namen = sorted((s.end for s in gesaeubert if s.tag == "FULLNAME"))
    out: list[Span] = []
    for s in gesaeubert:
        wort = text[s.start:s.end]
        tag = s.tag
        if _KUERZEL.fullmatch(wort) and tag not in ("GIVENNAME", "FULLNAME") \
                and _initialen_davor(text, s.start, wort):
            tag = "FULLNAME"
        elif wort in listen.rollenkuerzel:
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


def formen_pruefen(text: str, spans: list[Span], listen: Woerter) -> list[Span]:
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
    gesaeubert = _raender_saeubern(text, spans)
    gesaeubert = _leeres_weg(text, gesaeubert, listen)
    gesaeubert = _personen_aus_firmen(text, gesaeubert, listen)
    gesaeubert = _org_ketten(text, gesaeubert, listen)
    # Schritt 6 und 7 lassen vom Briefkopf «Madame Sandrine Pittet-Rochat»
    # (eine ORG-Spanne) den Rest «Madame» als ORG stehen, und die
    # Propagation trug ihn als `[ORG_1]` an jede Anrede im Brief. Deshalb
    # die Anrede-Regel aus Schritt 5 hier noch einmal (O8-G12).
    gesaeubert = [s for s in gesaeubert
                  if not (_nur_anrede(text, s, listen) or _anrede_als_vorname(text, s, listen))]
    return _gesundheit(text, _kuerzel_pruefen(text, gesaeubert, listen), listen)


def _gesundheit(text: str, spans: list[Span], listen: Woerter) -> list[Span]:
    """Ein Spital ist keine beliebige Firma: es bleibt verdeckt, auch wenn der
    Anwender Firmen im Klartext laesst (EN-005)."""
    art = next(iter(listen.tags_gesundheit), None)
    if listen.gesundheit is None or art is None:
        return spans
    return [replace(s, tag=art) if s.tag == "ORG" and listen.gesundheit.search(text, s.start, s.end) else s
            for s in spans]

_GROSSWORT = re.compile(r"[A-ZÄÖÜÀÂÉÈÊÎÔÛÇ][\w'’.-]*")


def orte_und_vornamen(text: str, spans: list[Span], listen: Woerter) -> list[Span]:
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
                and woerter[-1].group().lower() in listen.und):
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
            if (zwischen and all(w in listen.ortsteile for w in zwischen)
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
                or _titelwort(m.group(1), listen):
            continue
        vorher = text[max(0, m.start(1) - 30):m.start(1)]
        wort = re.search(r"(\S+)\s*$", vorher)
        zeilenanfang = not vorher.strip() or vorher.rstrip(" ").endswith("\n")
        if zeilenanfang or (wort is not None and _titelwort(wort.group(1), listen)):
            namen[k] = Span(s.tag, m.start(1), s.end, source=s.source)
    return sorted(namen, key=lambda x: (x.start, x.end))

# «T. » direkt vor einem Namen (Regel 4 in `orte_und_vornamen`).
_INITIALE_DAVOR = re.compile(r"(?<![\w.])([A-ZÄÖÜÀÂÉÈÊÎÔÛÇ]\.) $")

_INITIALE = re.compile(r"[A-ZÄÖÜÀÂÉÈÊÎÔÛÇ]\.?")


def namen_angleichen(text: str, spans: list[Span], listen: Woerter) -> list[Span]:
    """Dieselbe Person bekommt im ganzen Text denselben Platzhalter (seit 3.1.0).

    Das Modell zerlegt Namen uneinheitlich: im Briefkopf «Anna Weber» als ein
    FULLNAME, unter dem Gruss «Anna» und «Weber» einzeln. Der KI-Dienst sah
    dann zwei Personen. Hier gilt ueberall: Vorname GIVENNAME, Nachname FULLNAME.

    1. «T» vor «. Meier»: der Punkt gehoert zur Initiale.
    2. Ein Wort mit beiden Arten («Markus» als FULLNAME und als GIVENNAME)
       bekommt eine. Direkt vor einem Namen ist es ein Vorname, direkt nach
       einem Vornamen oder einer Anrede ein Nachname. Widersprechen sich die
       Stellen («Martin Huber», «Paul Martin»), bleibt alles, wie es ist.
    3. «T. Meier» wird geteilt, wenn «Meier» anderswo allein als Nachname steht.

    Nur Modelltreffer. Maskiert bleibt mindestens, was vorher maskiert war:
    ein Name mit Bindestrich wird nicht zum Vornamen, weil `propagate` nur
    bei FULLNAME auch die Teile sucht.
    """
    namen = sorted((s for s in spans if s.tag in ("FULLNAME", "GIVENNAME")
                    and s.source == "model"), key=lambda s: s.start)
    if len(namen) < 2:
        return spans
    andere = [s for s in spans if s.tag not in ("FULLNAME", "GIVENNAME") or s.source != "model"]

    def folgt(i: int) -> bool:
        return (i + 1 < len(namen)
                and text[namen[i].end:namen[i + 1].start] in (" ", "\u00a0"))

    # 1. Punkt der Initiale
    for i, s in enumerate(namen[:-1]):
        if (_INITIALE.fullmatch(text[s.start:s.end]) and text[s.end - 1] != "."
                and re.fullmatch(r"\.[ \u00a0]", text[s.end:namen[i + 1].start])
                and not any(a.start < s.end + 1 and s.end < a.end for a in andere)):
            namen[i] = replace(s, end=s.end + 1)

    # 2. Eine Art je Wort
    arten: dict[str, set[str]] = {}
    for s in namen:
        arten.setdefault(text[s.start:s.end], set()).add(s.tag)
    belege: dict[str, set[str]] = {}
    for i, s in enumerate(namen):
        wort = text[s.start:s.end]
        if len(arten[wort]) < 2:
            continue
        davor = text[max(0, s.start - 40):s.start].split()
        if folgt(i):
            belege.setdefault(wort, set()).add("GIVENNAME")
        elif ((i and folgt(i - 1))
              or (davor and text[s.start - 1] != "\n" and _titelwort(davor[-1], listen))):
            belege.setdefault(wort, set()).add("FULLNAME")
    for i, s in enumerate(namen):
        beleg = belege.get(text[s.start:s.end], set())
        if len(beleg) == 1 and s.tag not in beleg:
            art = next(iter(beleg))
            if art == "FULLNAME" or not re.search(r"[\s-]", text[s.start:s.end]):
                namen[i] = replace(s, tag=art)

    # 3. Vorname und Nachname trennen
    nachnamen = {text[s.start:s.end] for i, s in enumerate(namen)
                 if s.tag == "FULLNAME" and not folgt(i)}
    aus: list[Span] = []
    for s in namen:
        m = re.match(r"(\S+)[ \u00a0](?=\S)", text[s.start:s.end])
        if (s.tag == "FULLNAME" and m and text[s.start + m.end():s.end] in nachnamen
                and "-" not in m[1] and not _titelwort(m[1], listen)
                and (_INITIALE.fullmatch(m[1]) or _namenswort(m[1]))):
            aus.append(replace(s, tag="GIVENNAME", end=s.start + m.end(1)))
            aus.append(replace(s, start=s.start + m.end()))
        else:
            aus.append(s)
    return sorted(andere + aus, key=lambda s: s.start)


def sachwoerter(text: str, spans: list[Span], listen: Woerter) -> frozenset[str]:
    """Der hintere Teil eines Doppelworts, der im Text eine Sache ist (seit 3.5.0).

    «Odermatt-Knie» galt als Doppelname, und `propagate` verdeckte danach jedes
    «Knie» eines Artikels, dreissigmal (25.12.2026). Eine Sache ist er, wenn vor
    dem blossen Wort zwei verschiedene Woerter stehen, die vor Personen nicht
    vorkommen («zwei Knie», «linkes Knie»). Das Doppelwort selbst bleibt verdeckt,
    und «Meier-Zumsteg» wird weiter zerlegt. Traegt auch nur ein anderer Treffer
    das Wort als eigenen Namen («Fredy Knie»), sucht `propagate` es wie immer.
    """
    teile = {w.rsplit("-", 1)[1] for s in spans if s.tag == "FULLNAME"
             for w in s.value(text).split()[-1:] if "-" in w.strip("-")}
    aus = set()
    for teil in teile:
        if len(teil) < 3 or not teil[0].isupper():
            continue
        davor = {m[1].lower() for m in re.finditer(rf"(?<!\w)(\w+)\s{{1,3}}{re.escape(teil)}(?![\w-])", text)}
        if len(davor & listen.sachzeiger) >= 2:
            aus.add(teil)
    return frozenset(aus)


def alter_nach_namen(text: str, spans: list[Span], listen: Woerter) -> list[Span]:
    """Eine Zahl von 1 bis 110 in Klammern direkt hinter einem Namen ist das
    Alter (seit 3.1.0). Das Modell liess es bei seltenen Vornamen stehen."""
    neu = []
    for s in spans:
        if s.tag not in ("FULLNAME", "GIVENNAME") or s.source != "model":
            continue
        m = listen.alter_klammer.match(text, s.end)
        if (m and 1 <= int(m[1]) <= 110
                and not any(a.start < m.end(1) and m.start(1) < a.end for a in spans)):
            neu.append(replace(s, tag="AGE", start=m.start(1), end=m.end(1)))
    return sorted(spans + neu, key=lambda s: s.start) if neu else spans


def strassen_ganz(text: str, spans: list[Span], listen: Woerter) -> list[Span]:
    """Strasse und Hausnummer vollstaendig (seit 3.5.0).

    «12, rue du Lac»: das Modell liess die Nummer in fast jeder zweiten Adresse
    stehen, manchmal alles. Dahinter ergaenzt die Regel, was fehlt: «Nr. 8»,
    «2/3», «12-14». Muster und eigene Regeln bleiben, wie sie sind."""
    def einsetzen(alle: list[Span], teile: list[tuple[str, int, int]]) -> list[Span]:
        a, b = teile[0][1], teile[-1][2]
        drin = [s for s in alle if s.source == "model" and a <= s.start and s.end <= b]
        rest = [s for s in alle if s not in drin]
        neu = []
        for tag, x, y in teile:
            for s in rest:                       # ein Nachbar ragt herein: er bleibt
                if s.start < y and x < s.end:
                    x, y = (max(x, s.end), y) if s.start <= x else (x, s.start)
            if x < y:
                neu.append(Span(tag, x, y, source="model"))
        return sorted(rest + neu, key=lambda s: s.start)

    if listen.nummer_vor_strasse is None:
        return spans
    for m in listen.nummer_vor_strasse.finditer(text):
        a, b = m.span(2 if m[2] else 3)
        # Hinter dem ersten Wort beginnt schon etwas anderes: «12 rue du Lac Vevey»
        if m[2]:
            for s in spans:
                if a + 4 < s.start < b < s.end or (a + 4 < s.start and s.end == b and s.tag in ("CITY", "FULLNAME")
                                                   and text[a:s.start].split()[-1][:1].isupper()):
                    b = s.start
            b = a + len(text[a:b].rstrip())
        spans = einsetzen(spans, [("BUILDINGNUM", *m.span(1)), ("STREET", a, b)])
    for s in [s for s in spans if s.tag == "STREET"]:
        n = listen.nummer_nach_strasse.match(text, s.end)
        if n and not all(any(x.start <= i < x.end for x in spans) for i in range(*n.span(1))):
            spans = einsetzen(spans, [("BUILDINGNUM", *n.span(1))])
    return spans


_ZEITMARKE = re.compile(r"^[ \t]*(?:\d{1,3}:)?\d{2}:\d{2}[.,]\d{3}[ \t]*-->[ \t]*(?:\d{1,3}:)?\d{2}:\d{2}[.,]\d{3}(?=\s|$)",
                        re.M)


def zeitmarken_frei(text: str, spans: list[Span]) -> list[Span]:
    """Die Zeitmarken eines Untertitels («00:01:02,500 --> 00:01:04,000») sind
    keine Angabe zu einer Person (seit 3.5.0). Verdeckt waere die Datei
    unbrauchbar. Eigene Regeln des Anwenders bleiben."""
    if "-->" not in text:
        return spans
    marken = [m.span() for m in _ZEITMARKE.finditer(text)]
    return [s for s in spans if s.source == "benutzer"
            or not any(a <= s.start and s.end <= b for a, b in marken)]


# Feldnamen: `"kundin":` in JSON, `<arbeitgeber>` in XML, `berater:` und
# `berater=` klein am Zeilenanfang in YAML und INI. Immer ein einziges Wort.
_FELDNAME = re.compile(r"""(?P<json>"[^\W\d][\w.-]*"(?=\s*:))|(?P<xml></?[^\W\d][\w.:-]*(?=[\s/>]))"""
                       r"""|^[ \t]*(?:-[ \t]+)?(?P<zeile>[a-zäöü_][\w.-]*)(?=[ \t]*=|:(?:\s|$))""", re.M)


_BIS_WERT = re.compile(r"[^:\t\r\n]{1,60}")


def beschriftung_frei(text: str, spans: list[Span], listen: Woerter) -> list[Span]:
    """«Caisse maladie: …», «Stato civile» allein auf der Zeile: die Beschriftung
    eines Felds ist keine Firma (seit 3.5.0). Kurze Grossbuchstaben bleiben, «CAP»
    ist auch ein Versicherer; ebenso, was hinter einer Beschriftung steht."""
    namen = {n.replace("-", " ") for n, _ in listen.felder} | listen.beschriftungen
    aus = []
    for s in spans:
        if s.tag == "ORG" and s.source == "model":
            # Die Zelle oder Zeile bis zum Doppelpunkt: oft ist nur ein Teil getroffen.
            a = max(text.rfind("\n", 0, s.start), text.rfind("\t", 0, s.start)) + 1
            m = _BIS_WERT.match(text, a)
            feld = m[0].strip() if m else ""
            if (m and s.end <= m.end() + 1 and len(feld) > 4 and not feld.isupper()
                    and feld.lower().replace("'", "’").replace("-", " ") in namen
                    and (text[m.end():m.end() + 1] in (":", "\t") or text[a - 1:a] != "\t")):
                continue
        aus.append(s)
    return aus


def feldnamen_frei(text: str, spans: list[Span]) -> list[Span]:
    """Ein Beruf oder eine Verwandtschaft als Name eines Feldes ist keine
    Angabe (seit 3.5.0): verdeckt waere die Datei unbrauchbar. Der Wert
    daneben bleibt verdeckt, ebenso ein Personenname als Feldname."""
    verdacht = [s for s in spans if s.source == "model" and s.tag in ("JOBTITLE", "FAMILYROLE", "ORG")]
    if not verdacht:
        return spans
    felder = [(*m.span(m.lastgroup or 0), m.lastgroup == "xml" and m[0].strip("</")[:1].islower())
              for m in _FELDNAME.finditer(text)]
    weg = {id(s) for s in verdacht for a, b, firma in felder
           if a <= s.start and s.end <= b and (s.tag != "ORG" or firma)}
    return [s for s in spans if id(s) not in weg]


def webname_ganz(text: str, spans: list[Span], listen: Woerter) -> list[Span]:
    """Liegen in einer Webadresse zwei oder mehr Treffer mit einer Luecke
    dazwischen («[muster-ag].[ch]»), wird sie ein Treffer (seit 3.1.0)."""
    for m in listen.webname.finditer(text):
        drin = [s for s in spans if s.start < m.end() and m.start() < s.end]
        if len(drin) < 2 or any(s.start < m.start() or s.end > m.end() for s in drin):
            continue
        ganz = Span("URL", m.start(), m.end(), source=drin[0].source)
        spans = sorted([s for s in spans if s not in drin] + [ganz], key=lambda s: s.start)
    return spans

# Ab diesem Gewicht gilt eine Spanne einer Art im Klartext als Name. Gemessen am
# 22.12.2026 an 56 von Hand markierten Texten: von 32 Namen, die das Modell als
# Firma las, faengt 0.05 deren 26; von 405 anderen Firmenspannen werden 52
# mitmaskiert, viele davon tragen selbst einen Personennamen.
PERSON_AB = 0.05


def _person_bei_firma(text: str, s: Scored, listen: Woerter) -> tuple[int, int] | None:
    """«[Vorname Nachname] bei [Firma AG]» in einem Treffer: Ende der Person und
    Anfang der Firma, sonst None."""
    m = listen.vor_firma_muster.search(text[s.start:s.end])
    if not m:
        return None
    links = text[s.start:s.start + m.start()].split()
    if (2 <= len(links) <= 3 and all(_namenswort(w) and not _orgwort(w, listen) for w in links)
            and not _firma(links, listen) and _firma(text[s.start + m.end():s.end].split(), listen)):
        return s.start + m.start(), s.start + m.end()
    return None


def _endet_auf_firma(text: str, listen: Woerter) -> bool:
    """Endet der Treffer auf ein Firmenwort? Was das Modell dahinter noch
    mitnahm («Helvetia Treuhand AG, und Frau»), zaehlt nicht."""
    woerter = [w.lower().strip(_SCHLUSS) for w in text.split()]
    while woerter and (not woerter[-1] or woerter[-1] in listen.leerwoerter):
        woerter.pop()
    return bool(woerter) and woerter[-1] in listen.firmenwoerter


# Ein einzelnes Wort in einer Kette ist nur mit viel Gewicht ein Name: «Migros»
# steht dort ebenso oft wie «Deniz». Ganz vorn genuegt `VORN_AB`. Zwei Woerter
# neben einer Firma genuegen mit wenig, eine Anrede davor ohne. Messung in
# T-INFERENCE-Z32.
EINZELN_AB = 0.2
VORN_AB = 0.003
PAAR_AB = 0.005


def _personen_in_kette(text: str, s: Scored, listen: Woerter) -> list[tuple[int, int]]:
    """Personen in «[Banque Romande SA, et Mme Claire Rochat chez Migros SA]»:
    die Spanne an Komma und Bindewort zerlegt, jedes Stueck fuer sich
    (Gemini N4)."""
    grenzen = [s.start, *[g for m in listen.kette_trenner.finditer(text, s.start, s.end)
                          for g in m.span()], s.end]
    namen = []
    # Zwei Woerter in einer Kette mit einer Firma: das Gewicht sagt nichts mehr,
    # «Beat Lüthi und Muster Bau GmbH» hatte 0.0000 (Gegenlese 23.12.2026).
    paar_ab = 0.0 if len(grenzen) > 2 and _firma(text[s.start:s.end].split(), listen) else PAAR_AB
    for a, b in zip(grenzen[::2], grenzen[1::2], strict=True):
        woerter = [m for m in _WORT.finditer(text, a, b) if any(c.isalnum() for c in m.group())]
        # «[Beat Lüthi und] [Muster AG]»: das Bindewort haengt am Ende.
        while woerter and woerter[-1].group().lower() in listen.und | listen.vor_firma:
            woerter.pop()
        # «[Ro][chat, Hug AG]», «[Re][to Hofer et Hug SA]»: der Treffer beginnt
        # mitten im Wort eines Namens.
        if (a == s.start and a and text[a - 1].isalpha() and text[a:a + 1].islower() and woerter
                and len(grenzen) > 2):
            ganz = (len(woerter) <= 3 and not _firma([m.group() for m in woerter], listen)
                    and all(_namenswort(m.group()) for m in woerter[1:]))
            namen.append((a, woerter[-1 if ganz else 0].end()))
            continue
        anrede = False
        while woerter and _anredewort(woerter[0].group(), listen):
            anrede = True
            woerter.pop(0)
        if anrede:
            # «Frau Lüthi von der Emmi AG»: der Name endet vor dem Bindewort.
            schnitt = next((i for i, m in enumerate(woerter)
                            if i and m.group().lower() in listen.verbinder
                            and _firma([w.group() for w in woerter[i:]], listen)), None)
            woerter = woerter[:schnitt]
        if not 1 <= len(woerter) <= 3 or _firma([m.group() for m in woerter], listen):
            continue
        if not all(_namenswort(m.group()) and not _orgwort(m.group(), listen)
                   and not _leerwort(m.group(), listen) and not any(c.isdigit() for c in m.group())
                   for m in woerter):
            continue
        einzeln = VORN_AB if a == s.start and len(grenzen) > 2 else EINZELN_AB
        if anrede or s.person >= (einzeln if len(woerter) == 1 else paar_ab if len(woerter) == 2 else PAAR_AB):
            ende = woerter[-1].end()
            while text[ende - 1] in _SCHLUSS:
                ende -= 1
            namen.append((woerter[0].start(), ende))
    return namen


def firma_statt_ort(text: str, muster: list[Span], listen: Woerter) -> list[Span]:
    """«Rechnung von Muster Bau AG»: eine Firma, kein Heimatort im Aargau (seit
    3.5.0). Nach «Heimatort:» und Verwandten bleibt jeder Ort ein Ort."""
    aus = []
    for s in muster:
        if s.tag in listen.tags_herkunft and s.source == "regex":
            davor = text[max(0, s.start - 40):s.start].split()
            *ort, ende = text[s.start:s.end].lower().split()
            # «geb. 1946, von Zurazch AG»: hinter einem Komma oder einer Zahl steht
            # der Heimatort, auch mit Tippfehler; eine Firma steht hinter einem Wort.
            if (len(davor) > 1 and davor[-1].lower() in listen.vor_herkunft and davor[-2][-1].isalpha()
                    and _firma([ende], listen)
                    # Nur das letzte Wort: «von Aarau und Baden AG» sind zwei Orte.
                    and ort and ort[-1].strip("()") not in listen.orte_mit_firmenform):
                s = replace(s, tag="ORG")
        elif s.tag == "ORG" and s.source == "regex" and listen.tags_herkunft:
            # Umgekehrt: «Aarau und Baden AG» sind zwei Gemeinden.
            *ort, ende = text[s.start:s.end].lower().split()
            if (_firma([ende], listen) and len(ort) > 1
                    and all(w.strip("(),") in listen.orte_mit_firmenform | listen.orte | listen.und for w in ort)):
                s = replace(s, tag=min(listen.tags_herkunft))
        aus.append(s)
    return aus


def firma_hinter_person(text: str, muster: list[Span], modell: list[Span], listen: Woerter) -> list[Span]:
    """Das Muster fuer «Strub und Partner AG» nimmt auch «Lüthi und Muster Bau
    GmbH» als eine Firma und gewaenne gegen den Namen davor. Bleiben Firmen im
    Klartext, beginnt es hinter dem Bindewort. «Partner AG» allein ist keine
    Firma, dort bleibt das Muster ganz."""
    namen = [m for m in modell if m.tag in listen.tags_namen]
    aus = []
    for s in muster:
        if s.tag == "ORG" and s.source == "regex":
            for n in namen:
                if n.start < s.end and s.start < n.end < s.end:
                    wort = _WORT.match(text, n.end)
                    t = listen.kette_trenner.match(text, wort.end() if wort else n.end)
                    if t and t.end() < s.end:
                        rest = text[t.end():s.end].split()
                        if not all(_firma([w], listen) for w in rest):
                            s = replace(s, start=t.end())
                            break
        aus.append(s)
    return aus


def namen_im_klartext(text: str, spannen: list[Scored], ohne: set[str], listen: Woerter) -> list[Scored]:
    """Laesst der Anwender eine Art im Klartext (etwa Firmen), stuende ein Name
    offen da, den das Modell faelschlich so einordnet («Josiane Pittet» als
    Firma). Solange die Art maskiert wird, faellt das nicht auf.

    Das Modell weiss es meist besser, als sein Entscheid zeigt: neben der Firma
    liegt Gewicht auf «Person». Eine solche Spanne wird als Name maskiert. Ein
    Name, der auf ein Firmenwort endet («Livit AG»), bleibt eine Firma. Steht
    eine Person davor («Sandro Bernasconi bei Muster Treuhand AG»), wird sie
    abgetrennt. Ein einzelnes Wort direkt vor einem Namen («[Sandro] [Bernasconi]»)
    gehoert zu ihm (Gemini G7)."""
    aus = []
    for s in spannen:
        if s.tag == "ORG" and "ORG" in ohne:
            person = _person_bei_firma(text, s, listen)
            if person:
                aus.append(replace(s, tag="FULLNAME", end=person[0]))
                s = replace(s, start=person[1])
        if (s.tag in ohne and s.tag not in listen.tags_namen and s.tag not in listen.tags_nachrang
                and s.person >= PERSON_AB and any(c.isalpha() for c in text[s.start:s.end])
                and not _endet_auf_firma(text[s.start:s.end], listen)):
            # «[Claire Rochat und] [Muster AG]»: das Bindewort bleibt stehen.
            m = listen.binde_am_ende.search(text, s.start, s.end)
            s = replace(s, tag="FULLNAME", end=m.start() if m and m.start() > s.start else s.end)
        elif s.tag == "ORG" and "ORG" in ohne:
            ab = s.start
            for a, b in _personen_in_kette(text, s, listen):
                if ab < a:
                    aus.append(replace(s, start=ab, end=a))
                # Die Schwelle fuer Namen gilt dem Gewicht der Firma nicht.
                aus.append(replace(s, tag="FULLNAME", start=a, end=b, score=1.0))
                ab = b
            if ab == s.end:
                continue
            s = replace(s, start=ab)
        aus.append(s)
    if "ORG" in ohne:
        namen = {s.start for s in aus if s.tag in listen.tags_namen}
        for i, s in enumerate(aus):
            wort = text[s.start:s.end]
            if (s.tag == "ORG" and s.end + 1 in namen and text[s.end] in " \u00a0"
                    and len(wort.split()) == 1 and wort[-1].isalpha() and _namenswort(wort)
                    and not _orgwort(wort, listen) and not _firma([wort], listen)):
                aus[i] = replace(s, tag="FULLNAME")
    return aus


# Ab diesem Ortsgewicht gilt eine Firmenspanne als Ort: nach einem Ortswort
# genuegt wenig, ohne eines braucht es viel. Gemessen am 23.12.2026, Zahlen in
# T-INFERENCE-Z31.
ORT_NACH_WORT = 0.005
ORT_ALLEIN = 0.05


def _orte_nach_wort(text: str, s: Scored, listen: Woerter) -> list[tuple[int, int]]:
    """Jeder Ort hinter einem Ortswort in einem Firmentreffer. Das Ortswort steht
    im Treffer oder direkt davor. Belegt ist er durch das Gewicht des Modells,
    eine Firma davor («Muster AG in Bern») oder die Ortsliste."""
    links = text.rfind(" ", 0, max(0, s.start - 1)) + 1
    orte: list[tuple[int, int]] = []
    for m in listen.ort_nach_wort.finditer(text[:s.end], links):
        a, b = m.span(1)
        while text[b - 1] in _SCHLUSS:
            b -= 1
        if orte and a < orte[-1][1]:
            continue
        # «in Muster Treuhand AG»: bis zum naechsten Komma steht ein Firmenwort.
        folgt = re.split(r"[,;\n]", text[a:min(s.end, a + 200)], maxsplit=1)[0]
        davor = text[max(s.start, m.start() - 200):m.start()].split()
        if a < s.start or _firma(folgt.split(), listen):
            continue
        if (s.ort >= ORT_NACH_WORT or _firma(davor, listen)
                or any(w.lower() in listen.orte for w in text[a:b].split())):
            orte.append((a, b))
            # «in Bern und Thun sowie Chur»: die Aufzaehlung geht mit, solange sie
            # bekannte Orte nennt.
            while ((w := listen.weiterer_ort.match(text, b, s.end))
                    and w.group(1).lower() in listen.orte):
                b = w.end(1)
                orte.append((w.start(1), b))
    return orte


def orte_im_klartext(text: str, spannen: list[Scored], ohne: set[str], listen: Woerter) -> list[Scored]:
    """Bleiben Firmen im Klartext, stuende ein Ort offen da, den das Modell als
    Firma liest. Meist nimmt es den ganzen Satzteil: «[Frau Brunner lebt in
    Aarau], E-Mail …». Der Ort hinter dem Ortswort wird abgetrennt; ein Treffer,
    der selbst nach viel Ort aussieht oder nur ein bekannter Ort ist, wird ganz
    einer. Ein Ort im Namen einer Firma («Banque de Genève») bleibt mit ihr."""
    if "ORG" not in ohne or "CITY" in ohne:
        return spannen
    aus = []
    for s in spannen:
        if s.tag != "ORG":
            aus.append(s)
            continue
        ab = s.start
        # Die Schwelle fuer CITY gilt dem Gewicht der Firma nicht.
        for a, b in _orte_nach_wort(text, s, listen):
            if ab < a:
                aus.append(replace(s, start=ab, end=a))
            aus.append(replace(s, tag="CITY", start=a, end=b, score=1.0))
            ab = b
        if ab > s.start:
            if any(c.isalnum() for c in text[ab:s.end]):
                aus.append(replace(s, start=ab))
            continue
        # «et Chavannes»: das Bindewort gehoert nicht zum Ort.
        woerter = list(_WORT.finditer(text, s.start, s.end))
        while woerter and woerter[0].group().lower() in listen.und:
            woerter.pop(0)
        bekannt = [m.group().strip(_SCHLUSS).lower() in listen.orte for m in woerter]
        if (1 <= len(woerter) <= 3 and not _firma([m.group() for m in woerter], listen)
                and (s.ort >= ORT_ALLEIN or all(bekannt))):
            if woerter[0].start() > s.start:
                aus.append(replace(s, end=woerter[0].start()))
            aus.append(replace(s, tag="CITY", start=woerter[0].start(), score=1.0))
        else:
            aus.append(s)
    return aus
