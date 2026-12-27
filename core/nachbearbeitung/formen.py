"""Formen pruefen: Raender, leere Funde, Firmen und Namen in Ketten, Kuerzel, Gesundheit."""
from __future__ import annotations

import re
from dataclasses import replace

from core.masking import Span
from core.nachbearbeitung.wortarten import (
    _anredewort,
    _bindewort,
    _firma,
    _FORM,
    _gliederwort,
    _grosswort,
    _KUERZEL,
    _leerwort,
    _menge,
    _monat_nach_zeitwort,
    _namen_nach_titel,
    _namenswort,
    _orgwort,
    _partikelname,
    _RAND,
    _rest_behalten,
    _SCHLUSS,
    _titelwort,
    _WORT,
    _zimmerzahl,
    _ZWISCHEN,
)
from core.woerter import Woerter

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
