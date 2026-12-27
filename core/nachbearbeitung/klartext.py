"""Wenn Firmen oder Orte im Klartext bleiben: Personen und Orte darin trotzdem finden."""
from __future__ import annotations

import re
from dataclasses import replace

from core.laeufer import Scored
from core.masking import Span
from core.nachbearbeitung.wortarten import _anredewort, _firma, _leerwort, _namenswort, _orgwort, _SCHLUSS, _WORT
from core.woerter import Woerter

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
