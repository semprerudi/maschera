"""Ueber den ganzen Text angleichen: Namen, Orte, Alter, Strassen; Feldnamen und Zeitmarken bleiben lesbar."""
from __future__ import annotations

import re
from dataclasses import replace

from core.masking import Span
from core.nachbearbeitung.wortarten import _namenswort, _titelwort
from core.woerter import Woerter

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
