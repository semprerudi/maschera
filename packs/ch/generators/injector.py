"""Injektor: Vorlage + Nomenklatur -> Trainingsbeispiel mit Spannen (SPEC §8).

Slot-Grammatik in den Vorlagen:

    {FULLNAME}      echte Entitaet, wird getaggt
    {@address}      Makro, gekoppelte Gruppe aus macros.yaml
    {~amount}       **Decoy**: sieht aus wie eine Entitaet, bleibt aber O
    {KOEDER}        Nachname, der zugleich eine Berufsbezeichnung ist
                    (Mueller, Berger, Tanner). Wird als FULLNAME getaggt.
    {BERUF_KOEDER}  dasselbe Doppelwort als BERUF («als Schreiner»).
                    Wird als JOBTITLE getaggt. Beide Rollen nebeneinander
                    lehren das Modell, am Kontext zu entscheiden.

Der Decoy-Mechanismus ist der Kern von SPEC §8. Ein Modell, das nur echte
Entitaeten sieht, lernt "Zahl mit CHF davor = AMOUNT". Es muss aber lernen
"Zahl mit CHF davor UND ohne Freibetrags-Kontext = AMOUNT". Dafuer braucht es
Gegenbeispiele im selben Satzbau.

**Round-Trip (SPEC §11):** Nach dem Fuellen wird fuer jede Spanne geprueft, ob
der Text an dieser Stelle exakt der eingesetzte Wert ist. Schlaegt das fehl,
ist das Beispiel unbrauchbar und wird verworfen statt stillschweigend mit
falschen Labels ins Training zu wandern. Das ist die einzige Absicherung
dagegen, dass ein Modell auf systematisch verschobene Spannen trainiert wird.
"""

from __future__ import annotations

import datetime
import json
import hashlib
import random
import re
from dataclasses import dataclass, field
from functools import lru_cache

from pathlib import Path

import yaml

from core.masking import Span
from packs.ch.generators.identifiers import GENERATORS
from typing import Any

# Seit 2.7.0 im Pack: der Generator fuer Uebungstexte ist Schweizer Arbeit
# (Vorlagen, Nomenklaturen, Kennungen) und lag bis dahin in `core/`.
PACK_DIR = Path(__file__).resolve().parent.parent
DIST = PACK_DIR / "nomenclatures" / "dist"

SLOT_RE = re.compile(r"\{(~?@?)([A-Za-z0-9_]+)(?:=([^{}]*))?\}")
# `{TAG=wert}` (seit 25.11.2026): fester Wert, trotzdem getaggt. Fuer Woerter,
# die im Satz genau so stehen muessen («Das {FAMILYROLE=Kind} wohnt bei …»).
# Stuende «Kind» als fester Text da, lernte das Modell es als O, und ein
# Zufallswert aus der Liste («Das Muettern wohnt») zerstoerte den Satz.
# Ziffern muessen erlaubt sein — sonst wird {AHVN13} nie ersetzt und
# steht als Literal im Trainingstext. Faellt nur bei Sichtpruefung auf.


@dataclass
class Example:
    text: str
    spans: list[Span]
    template_id: str
    lang: str
    decoys: list[tuple[int, int, str]] = field(default_factory=list)

    def to_bio(self, tokenizer: Any = None) -> list[tuple[str, str]]:
        """Wortweise BIO-Labels. Nur fuer Sichtpruefung — das echte Training
        arbeitet auf Subword-Ebene mit den Zeichenspannen."""
        tokens: list[tuple[str, str]] = []
        for m in re.finditer(r"\S+", self.text):
            label = "O"
            for s in self.spans:
                if m.start() >= s.start and m.end() <= s.end:
                    label = ("B-" if m.start() == s.start else "I-") + s.tag
                    break
            tokens.append((m.group(0), label))
        return tokens


# ---------------------------------------------------------------------------
# Wertquellen
# ---------------------------------------------------------------------------

# Notvorrat, damit der Injektor OHNE heruntergeladene Nomenklaturen laeuft und
# testbar bleibt. Bewusst divers besetzt: waere hier nur Mueller/Meier/Schmid,
# wuerde ein Test gegen diesen Vorrat genau die Blindstelle verbergen, um die
# es bei Namen geht.
SEED = {
    "FULLNAME": ["Meier", "Da Silva", "Yilmaz", "Rajasingam", "Dupont",
                 "Rossi", "de Weck", "Meier-Schmid", "Oezdemir", "Brunner"],
    "GIVENNAME": ["Hans", "Rita", "Mehmet", "Chantal", "Jean-Pierre",
                  "Giuseppe", "Ana", "Fatima", "Sandro", "Nadia"],
    "STREET": ["Marktgasse", "Bahnhofstrasse", "Rue du Midi", "Via Nassa",
               "Chemin des Vignes", "Untere Zaeune", "Sonnenweg"],
    "CITY": ["Bern", "Geneve", "Lugano", "St. Gallen", "Sion", "Chur"],
    "ZIPCODE": ["3011", "1204", "6900", "9000", "1950", "7000"],
    "BUILDINGNUM": ["12", "4a", "27", "108", "3"],
    "PLACE_OF_ORIGIN": ["Hautemorges VD", "Biel/Bienne BE", "Tinizong GR",
                        "Sant'Antonino TI", "Zug ZG", "Rue FR"],
    "FAMILYROLE": ["Mutter", "Vater", "Grossmutter", "mère", "padre",
                   "sister"],
    "JOBTITLE": ["Projektleiterin", "Sachbearbeiter", "cheffe de projet",
                 "Collaboratore amministrativo", "Head of Legal"],
    "ORG": ["Alpin Treuhand AG", "Limmat Bau GmbH", "Cordier Transport SA",
            "Bundesamt für Statistik", "Steueramt Köniz",
            "Ufficio dello stato civile", "Office de l'état civil"],
    "HEALTHCARE_ORG": ["Klinik Sonnenberg", "Hopital du Jura"],
    "CANTON": ["BE", "VD", "TI", "ZH", "VS", "GR"],
    "COUNTRY": ["Schweiz", "Portugal", "Tuerkei", "Italien", "Kosovo"],
    "SEX": ["maennlich", "weiblich"],
    "MARITALSTATUS": ["ledig", "verheiratet", "geschieden", "verwitwet"],
    "NATIONALITY": ["Schweizer", "portugiesisch", "italienisch"],
    "RELIGION": ["roemisch-katholisch", "evangelisch-reformiert", "konfessionslos"],
    "PERMIT_TYPE": ["Ausweis B", "Ausweis C", "permis C"],
    "RESIDENCE_STATUS": ["Niederlassung", "Aufenthalt"],
    "VOTING_RIGHTS": ["stimmberechtigt", "nicht stimmberechtigt",
                      "in Gemeindeangelegenheiten stimmberechtigt"],
    "SOCIAL_INSURANCE": ["IV-Fall 4.271.883", "Kassennummer 1348",
                         "IV-Fall 9.112.004", "Kassennummer 1.234.5",
                         "Policennr. 88.221.4"],
    # Behoerde und Nummer getrennt: eine einzige Spanne ueber Behoerde, Stadt
    # UND Nummer waeren drei Tags in einem.
    "INSURANCE_POLICY": ["POL-8842119", "V-2024-77310", "748.221.909"],
    "PATIENT_ID": ["P-2024-0815", "PAT-99127", "KL-2023-4471"],
    # Benutzernamen wie in Firmen- und Behoerdennetzen ueblich: Initial plus
    # Nachname, punktgetrennt, mit Praefix der Stelle, oder rein numerisch.
    "USERNAME": ["mmueller", "a.rossi", "ktzh-hmeier", "u284471",
                 "schmidlin_l", "adasilva", "CORP\\myilmaz", "p.dupont",
                 "grossi_m", "n.oezdemir"],
}


@lru_cache(maxsize=1)
def _nomenclatures() -> dict[str, list[dict[str, Any]]]:
    """dist/ lesen, falls vorhanden. Sonst leer -> SEED greift."""
    out: dict[str, list[dict[str, Any]]] = {}
    if not DIST.exists():
        return out
    mapping = {
        "nachnamen": "FULLNAME",
        "vornamen": "GIVENNAME",
        "strassen": "STREET",
        "ortschaften": "CITY",
        "gemeinden": "CITY",
        "heimatorte": "PLACE_OF_ORIGIN",
        "organisationen": "ORG",
        "behoerden": "behoerden",
        "merkmale": "merkmale",
        "berufe": "berufe",
        "familie": "familie",
    }
    for path in DIST.glob("*.json"):
        tag = mapping.get(path.stem)
        if not tag:
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        records = [
            e if isinstance(e, dict) else {"name": e, "weight": 1}
            for e in data["entries"]
        ]
        out.setdefault(tag, []).extend(records)
        if path.stem == "ortschaften":
            pairs = [r for r in records if r.get("plz")]
            if pairs:
                out.setdefault("_LOCALITY", []).extend(pairs)
        if path.stem in ("merkmale", "behoerden", "berufe", "familie"):
            # Format TAG|lang|wert. Die geschlossenen Listen aus dem Amtlichen
            # Katalog der Merkmale werden SPRACHRICHTIG gezogen — eine deutsche
            # Auspraegung in einer franzoesischen Vorlage lehrt eine Sprachmischung,
            # die in echten Dokumenten nicht vorkommt.
            out.pop(path.stem, None)
            for r in records:
                teile = r["name"].split("|", 2)
                if len(teile) != 3:
                    continue
                merkmal, sprache, wert = teile
                # Gewicht nur bei den Berufen; Merkmale und Behoerden
                # werden gleichverteilt gezogen wie bisher.
                w = (r.get("weight", 1) if path.stem in ("berufe", "familie")
                     else 1)
                out.setdefault(f"{merkmal}@{sprache}", []).append(
                    {"name": wert, "weight": w})
            continue
        if path.stem == "strassen":
            full = [r for r in records if r.get("plz") and r.get("city")]
            if full:
                out["_ADDRESS"] = full
    return out


# Notvorrat als PAARE, damit PLZ und Ort auch ohne Nomenklatur zusammenpassen.
SEED_LOCALITY = [("3011", "Bern"), ("1204", "Geneve"), ("6900", "Lugano"),
                 ("9000", "St. Gallen"), ("7000", "Chur"), ("4051", "Basel"),
                 ("6600", "Locarno"), ("1950", "Sion")]


def _pick_locality(rng: random.Random) -> tuple[str, str]:
    """Ein zusammengehoeriges Paar (PLZ, Ort)."""
    pairs = _nomenclatures().get("_LOCALITY")
    if pairs:
        r = rng.choice(pairs)
        return r["plz"], r["name"]
    return rng.choice(SEED_LOCALITY)


def _pick_address(rng: random.Random) -> dict[str, Any] | None:
    """Strasse, PLZ und Ort aus EINEM Datensatz — sie gehoeren zusammen."""
    records = _nomenclatures().get("_ADDRESS")
    if not records:
        return None
    return rng.choice(records)


@lru_cache(maxsize=32)
def _weighted(tag: str) -> tuple[list[Any], list[Any]]:
    """Datensaetze und KUMULIERTE Gewichte je Tag — einmal berechnet.

    Die Gewichtungsliste bei jedem Namensgriff neu aufzubauen, ueber alle
    rund 220 000 Nachnamen, kostet bei Hunderttausenden Spannen Milliarden
    ueberfluessige Operationen. Ein O(n)-Aufruf in einer heissen Schleife
    faellt bei einem Notvorrat von zehn Namen nicht auf und explodiert mit
    echten Daten.
    """
    records = _nomenclatures().get(tag) or []
    records = _zone(tag, records)
    total = 0
    cumulative = []
    for r in records:
        # Wurzel daempft die Verteilung: haeufige Namen bleiben haeufig, aber
        # die Top-20 erdruecken nicht den ganzen Rest.
        total += max(1, int(r.get("weight", 1) ** 0.5))
        cumulative.append(total)
    return records, cumulative


# --- Rauschen: echte Dokumente sind nicht sauber ----------------------------
#
# Ein Name mit vertauschten Buchstaben («Pasuqale») steht in keiner
# Nomenklatur und damit in keinem einzigen Trainingsbeispiel. Ein Modell,
# das nur saubere Nomenklaturwerte sieht, lernt Namen aus einer Liste
# WIEDERZUERKENNEN statt sie an ihrer Form zu erkennen — ein Woerterbuch
# statt einer Sprache.
#
# Die Fehlerarten sind aus echten Dokumenten abgeleitet, nicht erfunden:
# Vertauschung (Tippfehler), fehlender Buchstabe, doppelter Buchstabe,
# aufgeloester Umlaut (Systeme, die Umlaute strippen), Versalien
# (Formulare in Grossschrift).
_UMLAUTE = {"ä": "ae", "ö": "oe", "ü": "ue", "Ä": "Ae", "Ö": "Oe", "Ü": "Ue",
            "à": "a", "é": "e", "è": "e", "ê": "e", "î": "i", "ô": "o",
            "û": "u", "ç": "c"}


def verrausche(wert: str, rng: random.Random) -> str:
    """Einen Wert leicht beschaedigen — wie ein Mensch oder ein Altsystem."""
    if len(wert) < 4:
        return wert
    art = rng.choice(("tausch", "fehlt", "doppelt", "umlaut", "versal"))

    if art == "umlaut":
        ersetzt = "".join(_UMLAUTE.get(z, z) for z in wert)
        # Nur melden, wenn sich wirklich etwas geaendert hat — sonst waere
        # jeder fuenfte Rauschgriff wirkungslos und die Rate gelogen.
        return ersetzt if ersetzt != wert else wert
    if art == "versal":
        return wert.upper()

    # Position im Wortinneren: der erste Buchstabe traegt zu viel Signal,
    # ihn zu beschaedigen macht den Namen unkenntlich statt tippfehlerhaft.
    i = rng.randrange(1, len(wert) - 1)
    if art == "tausch":
        return wert[:i] + wert[i + 1] + wert[i] + wert[i + 2:]
    if art == "fehlt":
        return wert[:i] + wert[i + 1:]
    return wert[:i] + wert[i] + wert[i:]


# Tags, bei denen Rauschen sinnvoll ist. NICHT bei Pruefsummen-Tags: eine
# beschaedigte AHV-Nummer ist keine AHV-Nummer mehr, Stufe 1 verwirft sie
# zu Recht, und das Beispiel lehrt nichts ausser einem Widerspruch.
VERRAUSCHBAR = {"FULLNAME", "GIVENNAME", "STREET", "CITY", "ORG",
                "PLACE_OF_ORIGIN"}


# --- Haltezone: trennt Erkennen von Auswendiglernen ------------------------
#
# Ziehen Trainings- und Auswertungssatz aus DERSELBEN Nomenklatur, ist «das
# Modell erkennt Namen» nicht von «das Modell hat die Nachnamenliste
# auswendig gelernt» zu unterscheiden.
#
# Ein Zehntel der Werte wird deshalb deterministisch zurueckgehalten. Der
# Trainingssatz sieht sie NIE, der Auswertungssatz NUR sie. Faellt der Wert
# dort ab, hat das Modell die Liste gelernt und nicht die Form.
#
# Deterministisch ueber den Wert selbst, nicht ueber den Index: baut sich die
# Nomenklatur neu und aendert die Reihenfolge, bleibt die Trennung dieselbe.
HALTEZONE = 10          # jeder zehnte Wert
_zonenmodus: str | None = None      # None | "training" | "halten"


def setze_zone(modus: str | None) -> None:
    """None = alle Werte, 'training' = neun Zehntel, 'halten' = ein Zehntel."""
    global _zonenmodus
    if modus not in (None, "training", "halten"):
        raise ValueError(f"Unbekannter Zonenmodus: {modus}")
    _zonenmodus = modus
    _weighted.cache_clear()


def _in_haltezone(name: str) -> bool:
    return int(hashlib.sha256(name.encode("utf-8")).hexdigest()[:8], 16) \
        % HALTEZONE == 0


def _zone(tag: str, records: list[Any]) -> list[Any]:
    if _zonenmodus is None or not records:
        return records
    # Den Sprachzusatz abschneiden. `_weighted` wird auch mit "ORG@de"
    # aufgerufen, und "ORG@de" steht nicht in VERRAUSCHBAR. Ohne diese Zeile
    # hielte die Haltezone Firmennamen zurueck und Behoerdennamen nicht — ein
    # Filter, der nichts filtert, sieht von aussen aus wie einer, der nichts zu
    # tun hat.
    tag = tag.split("@", 1)[0]
    # Nur bei den Tags, um die es geht. Bei einer Liste von acht Zivilstaenden
    # wuerde ein Zehntel Rueckhalt die Vorlage unbrauchbar machen.
    if tag not in VERRAUSCHBAR:
        return records
    halten = _zonenmodus == "halten"
    gefiltert = [r for r in records if _in_haltezone(r["name"]) == halten]
    return gefiltert or records


def _pick(tag: str, rng: random.Random, lang: str = "de") -> str:
    """Einen Wert fuer ein Tag ziehen. Nomenklatur schlaegt Notvorrat.

    `lang` zaehlt nur fuer die geschlossenen Listen aus dem Amtlichen Katalog
    der Merkmale (`MARITALSTATUS`, `SEX`, `RELIGION`, `RESIDENCE_STATUS`,
    `VOTING_RIGHTS`, `PERMIT_TYPE`). Namen und Orte sind sprachneutral —
    ein Tessiner Nachname steht auch in einer deutschen Vorlage.
    """
    wert = _pick_roh(tag, rng, lang)
    if _rauschrate and tag in VERRAUSCHBAR and rng.random() < _rauschrate:
        return verrausche(wert, rng)
    return wert


_rauschrate = 0.0


# Tags, bei denen die Sprachliste die allgemeine Liste NICHT verdeckt,
# sondern sich mit ihr teilt — und zu welchem Anteil sie zum Zug kommt.
#
# Der Vorrang der Sprachliste in `_pick_roh` ist fuer GESCHLOSSENE Kataloge
# gebaut: bei `MARITALSTATUS`, `SEX`, `RELIGION`, `RESIDENCE_STATUS`,
# `VOTING_RIGHTS` und `PERMIT_TYPE` waere eine deutsche Auspraegung in einer
# franzoesischen Vorlage schlicht falsch, und eine allgemeine Liste gibt es
# dort nicht.
#
# `ORG` ist anders: `behoerden.json` liefert rund 190 Eintraege je Sprache
# (`ORG@de` …), `organisationen.json` rund 20 000 Firmennamen. Verdeckte die
# Sprachliste die allgemeine, saehe das Modell als `ORG` nur Bundesaemter —
# und hielte `Šarić & Partner GmbH` fuer einen Personennamen.
#
# 0.5 und nicht mehr: Post von Behoerden kommt in echten Dokumenten
# haeufig vor und soll es in den Trainingsdaten bleiben. Ueber die
# Haelfte der `ORG`-Slots in den Vorlagen steht aber in
# Firmenzusammenhaengen.
GETEILT = {"ORG": 0.5}


def _pick_roh(tag: str, rng: random.Random, lang: str = "de") -> str:
    if tag in GENERATORS:
        return GENERATORS[tag](rng)

    if _nomenclatures().get(f"{tag}@{lang}"):
        anteil = GETEILT.get(tag)
        # Kein Anteil = geschlossener Katalog = Sprachliste allein.
        if anteil is None or rng.random() < anteil:
            records, cumulative = _weighted(f"{tag}@{lang}")
            if records:
                return rng.choices(records,
                                   cum_weights=cumulative, k=1)[0]["name"]

    records, cumulative = _weighted(tag)
    if records:
        # PLACE_OF_ORIGIN braucht die UEBLICHE Schreibweise mit Kantonskuerzel:
        # "Hautemorges VD", nicht "Hautemorges". Das Kuerzel ist der Anker des
        # Stufe-2-Musters — ohne es wird der Heimatort nicht erkannt, und das
        # Trainingsset lehrt eine Form, die im Dokument nicht vorkommt.
        field = "written" if tag == "PLACE_OF_ORIGIN" else "name"
        chosen = rng.choices(records, cum_weights=cumulative, k=1)[0]
        return chosen.get(field) or chosen["name"]

    if tag in SEED:
        return rng.choice(SEED[tag])

    return _fallback(tag, rng)


# Tatsaechlich vergebene Vorwahlen. "045" gibt es nicht — erfundene Vorwahlen
# im Trainingsset lehren das Modell ein Muster, das in echten Dokumenten
# nie vorkommt.
_AREA = ["21", "22", "24", "26", "27", "31", "32", "33", "34", "41", "43",
         "44", "51", "52", "55", "56", "58", "61", "62", "71", "76", "77",
         "78", "79", "81", "91"]


def _akte(rng: random.Random) -> str:
    """Fallnummern ausserhalb der Aemter: nackte Zahl, Jahr mit Laufnummer,
    Kuerzel. `_fallback` kennt nur die eine Form der Vorlagen (seit 3.5.0)."""
    n, j = rng.randint(100, 9_999_999), rng.randint(2015, 2027)
    k = rng.choice(["INC", "REQ", "SR", "TCK", "CS", "VB", "BG", "ZH", "RA"])
    return rng.choice([
        str(rng.randint(10_000, 99_999)), str(rng.randint(100_000, 9_999_999)),
        f"{j}-{n % 10_000:04d}", f"{j}/{n % 1000}", f"{k}{n:07d}", f"{k}-{n % 100_000}",
        f"{k}.{j}.{n % 100_000:05d}", f"{n % 1000}.{rng.randint(1, 9)}-{n % 10_000}",
        f"{rng.randint(1, 9)}{rng.choice('ABC')}_{n % 1000}/{j}"])


_MONATE = {
    "de": "Januar Februar März April Mai Juni Juli August September Oktober November Dezember",
    "fr": "janvier février mars avril mai juin juillet août septembre octobre novembre décembre",
    "it": "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre",
    "en": "January February March April May June July August September October November December",
}


def _anlasstag(rng: random.Random, sprache: str) -> str:
    monat = rng.choice(_MONATE[sprache].split())
    if rng.random() < 0.4:
        monat = monat.upper()
    a = rng.randint(1, 25)
    b, punkt = a + rng.randint(1, 3), "." if sprache == "de" else ""
    jahr = rng.choice(["", "", f" {rng.randint(2024, 2028)}", f" {rng.randint(24, 28)}"])
    strich = rng.choice([" - ", " – ", "–", ".-" if punkt else "-"])
    tag = f"{a}{punkt}" if rng.random() < 0.5 else (
        f"{a}{strich}{b}{punkt}" if strich == ".-" else f"{a}{punkt}{strich}{b}{punkt}")
    return f"{tag}{'' if punkt and rng.random() < 0.3 else ' '}{monat}{jahr}"


def _fallback(tag: str, rng: random.Random) -> str:
    """Fuer Tags ohne Liste: aus dem Muster erzeugen."""
    if tag == "DATE":
        d, m, y = rng.randint(1, 28), rng.randint(1, 12), rng.randint(1950, 2026)
        return rng.choice([f"{d:02d}.{m:02d}.{y}", f"{d}. {['Januar','Februar','Maerz','April','Mai','Juni','Juli','August','September','Oktober','November','Dezember'][m-1]} {y}", f"{y}-{m:02d}-{d:02d}"])
    if tag == "TIME":
        return f"{rng.randint(7,18):02d}:{rng.choice(['00','15','30','45'])}"
    if tag == "PHONE":
        return rng.choice([
            f"+41 {rng.choice(_AREA)} {rng.randint(100,999)} {rng.randint(10,99)} {rng.randint(10,99)}",
            f"0{rng.choice(_AREA)} {rng.randint(100,999)} {rng.randint(10,99)} {rng.randint(10,99)}",
        ])
    if tag == "EMAIL":
        return f"{rng.choice(['info','kontakt','a.muster','m.beispiel'])}@{rng.choice(['example.ch','muster.ch','gemeinde.ch'])}"
    if tag == "AGE":
        return str(rng.randint(18, 92))
    if tag == "AMOUNT":
        return f"CHF {rng.randint(1,9)}'{rng.randint(0,999):03d}.{rng.choice(['00','50','--'])}"
    if tag == "EGID":
        return str(rng.randint(100000, 9999999))
    if tag == "EWID":
        return str(rng.randint(1, 120))
    if tag == "MUNICIPALITY_ID":
        return str(rng.randint(1, 6810))
    if tag == "PLATE":
        return f"{rng.choice(SEED['CANTON'])} {rng.randint(1, 999999)}"
    if tag == "CASE_ID":
        return f"{rng.choice(['EWK','SOZ','BAU','STA'])}-{rng.randint(2015,2026)}-{rng.randint(1,99999):05d}"
    if tag == "IDDOC":
        return f"{rng.choice('XSFCA')}{rng.randint(1000000,9999999)}"
    if tag == "PARCEL":
        return str(rng.randint(1, 4999))
    if tag == "URL":
        return f"https://www.{rng.choice(['example','muster','gemeinde'])}.ch/{rng.choice(['formular','dienste','a/b'])}"
    if tag == "ZSR_RCC":
        return f"{rng.choice('ABCDEFGHKLMNPRSTVWZ')}{rng.randint(100000, 999999)}"
    if tag == "INSURANCE_CARD":
        return "80756" + "".join(str(rng.randint(0, 9)) for _ in range(15))
    if tag == "IPADDRESS":
        return ".".join(str(rng.randint(1, 254)) for _ in range(4))
    return f"<{tag}>"


# ---------------------------------------------------------------------------
# Datumskohaerenz
# ---------------------------------------------------------------------------
# Zieht jeder {DATE}-Slot unabhaengig, entstehen Zeilen wie "Referenzperiode:
# vom 15.01.2003 bis 07.05.1964" — ein Zeitraum, der rueckwaerts laeuft. Die
# Labels bleiben korrekt, die Prosa ist unmoeglich, und ein unmoegliches
# Umfeld ist eines, das das Modell nie antreffen wird.
#
# Regel: Ein Dokument hat sein EIGENES Datum, aktuell (2019-2026). Die uebrigen
# Daten schreiten davon vorwaerts. Ausnahme sind Geburtsdaten, die Jahrzehnte
# davor liegen und am ANKUENDIGUNGSTEXT erkannt werden, nicht geraten.

_BIRTH_MARKERS = (
    "geboren am", "geboren", "geburtsdatum", "geb.",
    "né le", "née le", "date de naissance", "naissance",
    "nato il", "nata il", "data di nascita",
    "born on", "date of birth",
)

# Marker in derselben Form wie das Suchfenster: Satzzeichen zu Leerraum.
_NORMALISED_MARKERS = tuple(
    " ".join(re.sub(r"[^\w\s]", " ", m).split()) for m in _BIRTH_MARKERS
)

# Monatsnamen je Sprache — "Decision dated 27. Oktober 2021" in einer
# englischen Vorlage waere eine Sprachmischung.
_MONTHS = {
    "de": ["Januar", "Februar", "Maerz", "April", "Mai", "Juni", "Juli",
           "August", "September", "Oktober", "November", "Dezember"],
    "fr": ["janvier", "février", "mars", "avril", "mai", "juin", "juillet",
           "août", "septembre", "octobre", "novembre", "décembre"],
    "it": ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno",
           "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre"],
    "en": ["January", "February", "March", "April", "May", "June", "July",
           "August", "September", "October", "November", "December"],
}


def _announces_birth(tail: str) -> bool:
    """Steht unmittelbar vor dem Slot eine Geburtsankuendigung?

    ANKERT AM ENDE und ueberschreitet keine Satzgrenze. Sucht man in einem
    breiten Fenster, erwischt man die Ankuendigung des vorherigen Satzes: in
    "geboren am 29.08.1945. Ab {DATE}" wuerde auch das zweite Datum zu einer
    Geburt.
    """
    cut = max(tail.rfind("."), tail.rfind("\n"), tail.rfind(";"))
    # Satzzeichen zu Leerraum machen, dann an Wortgrenzen suchen. Im
    # Formularfeld steht "Geburtsdatum:", nicht "Geburtsdatum ".
    window = re.sub(r"[^\w\s]", " ", tail[cut + 1:][-40:].lower())
    return any(re.search(rf"\b{re.escape(m)}\b", window)
               for m in _NORMALISED_MARKERS)


def _format_date(d: datetime.date, rng: random.Random, lang: str = "de") -> str:
    month = _MONTHS.get(lang, _MONTHS["de"])[d.month - 1]
    written = {
        "de": f"{d.day}. {month} {d.year}",
        "fr": f"{d.day} {month} {d.year}",
        "it": f"{d.day} {month} {d.year}",
        "en": f"{d.day} {month} {d.year}",
    }[lang if lang in _MONTHS else "de"]
    numeric = (f"{d.year}-{d.month:02d}-{d.day:02d}" if lang == "en"
               else f"{d.day:02d}.{d.month:02d}.{d.year}")
    return rng.choice([f"{d.day:02d}.{d.month:02d}.{d.year}", written, numeric])


# Decoys: sehen aus wie Entitaeten, sind aber keine. Muessen O bleiben.
# Decoys je Sprache. Ein deutscher Decoy in einer franzoesischen Vorlage
# ("Paiement binnen 10 Arbeitstagen") ist doppelt schaedlich: das Modell lernt
# eine Sprachmischung, die in echten Dokumenten nicht vorkommt, und die
# franzoesische Vorlage verliert genau das Gegenbeispiel, fuer das sie da ist.
DECOYS = {
    "amount": {
        "de": ["der Vermoegensfreibetrag von 4000 Franken",
               "die Gebuehr von CHF 50.00",
               "der Grundbedarf von CHF 1'200.00",
               "eine Pauschale von CHF 300.00"],
        "fr": ["la franchise de 300 francs",
               "l'émolument de CHF 50.00",
               "le montant maximal de CHF 1'200.00",
               "un forfait de CHF 300.00"],
        "it": ["la franchigia di 300 franchi",
               "la tassa di CHF 50.00",
               "l'importo massimo di CHF 1'200.00",
               "un forfait di CHF 300.00"],
        "en": ["the tax-free allowance of CHF 4,000",
               "the fee of CHF 50.00",
               "a flat rate of CHF 300.00"],
    },
    "legal": {
        "de": ["Art. 6 Abs. 1 Bst. i RHG (SR 431.02)",
               "Art. 12 Abs. 3 DSG (SR 235.1)",
               "gestuetzt auf Art. 5 ZGB"],
        "fr": ["art. 6 al. 1 let. i LHR (RS 431.02)",
               "art. 12 al. 3 LPD (RS 235.1)",
               "fondé sur l'art. 5 CC"],
        "it": ["art. 6 cpv. 1 lett. i LArRa (RS 431.02)",
               "art. 12 cpv. 3 LPD (RS 235.1)",
               "fondato sull'art. 5 CC"],
        "en": ["Art. 6 para. 1 let. i RHA (SR 431.02)",
               "Art. 12 para. 3 FADP (SR 235.1)"],
    },
    "deadline": {
        "de": ["innert 30 Tagen", "binnen 10 Arbeitstagen",
               "innerhalb von 3 Monaten"],
        "fr": ["dans un délai de 30 jours", "sous 10 jours ouvrables",
               "dans les 3 mois"],
        "it": ["entro 30 giorni", "entro 10 giorni lavorativi",
               "entro 3 mesi"],
        "en": ["within 30 days", "within 10 working days",
               "within 3 months"],
    },
    "number": {
        "de": ["Version 2.1", "Seite 3 von 12", "Formular 1150",
               "Raum 204", "Postfach 3001"],
        "fr": ["version 2.1", "page 3 sur 12", "formulaire 1150",
               "bureau 204", "case postale 3001"],
        "it": ["versione 2.1", "pagina 3 di 12", "modulo 1150",
               "ufficio 204", "casella postale 3001"],
        "en": ["version 2.1", "page 3 of 12", "form 1150",
               "room 204", "P.O. Box 3001"],
    },
    # IT-Support ist der schwierigste Fall: Technik steht direkt neben
    # Personendaten, und vieles SIEHT aus wie ein Identifikator. Ohne diese
    # Gegenbeispiele lernt das Modell "Ziffernfolge mit Punkten = AHV-Nummer"
    # und maskiert Versionsnummern, Ports und Zeitstempel.
    "technical": {
        "de": ["Exit-Code 137", "Port 5432", "HTTP 502 Bad Gateway",
               "Build 2024.3.1-rc2", "PID 18442", "Commit a3f91c",
               "Speicherbedarf 4096 MB", "Timeout nach 30000 ms"],
        "fr": ["code de sortie 137", "port 5432", "HTTP 502 Bad Gateway",
               "build 2024.3.1-rc2", "PID 18442", "commit a3f91c",
               "délai dépassé après 30000 ms"],
        "it": ["codice di uscita 137", "porta 5432", "HTTP 502 Bad Gateway",
               "build 2024.3.1-rc2", "PID 18442", "commit a3f91c",
               "timeout dopo 30000 ms"],
        "en": ["exit code 137", "port 5432", "HTTP 502 Bad Gateway",
               "build 2024.3.1-rc2", "PID 18442", "commit a3f91c",
               "timed out after 30000 ms"],
    },
    "trace": {
        "de": ["at ch.example.registry.PersonService.load(PersonService.java:214)",
               "NullPointerException in Zeile 88",
               "java.sql.SQLException: ORA-01722: invalid number",
               "Stack: 0x00007ffce4a1b230"],
        "fr": ["at ch.example.registry.PersonService.load(PersonService.java:214)",
               "NullPointerException à la ligne 88",
               "java.sql.SQLException: ORA-01722: invalid number"],
        "it": ["at ch.example.registry.PersonService.load(PersonService.java:214)",
               "NullPointerException alla riga 88",
               "java.sql.SQLException: ORA-01722: invalid number"],
        "en": ["at ch.example.registry.PersonService.load(PersonService.java:214)",
               "NullPointerException at line 88",
               "java.sql.SQLException: ORA-01722: invalid number"],
    },
    # Seit 25.11.2026: allgemeine Personen- und Leitungswoerter, die KEIN
    # Beruf und keine Funktion einer bestimmten Person sind. Sie bleiben O.
    # Ohne sie lernte das Modell «Personenwort neben einem Namen = JOBTITLE»
    # (Pruefset berufe: Bauherrn, Bauleitung, Vertreter als JOBTITLE).
    "personenwort": {
        "de": ["die Mitarbeitenden", "der Kunde", "die Kundin", "die Patientin",
               "der Bauherr", "die Teilnehmenden", "die betroffene Person",
               "der Antragsteller", "die Gesuchstellerin", "die Angestellten",
               "die Geschäftsleitung", "die Projektleitung", "die Bauleitung",
               "die Abteilung", "der Arbeitgeber", "die Vertreterinnen und Vertreter",
               "die Fachleute", "das Team"],
        "fr": ["les collaborateurs", "le client", "la cliente", "la patiente",
               "le maître d'ouvrage", "les participants", "la personne concernée",
               "le requérant", "les employés", "la direction",
               "la direction de projet", "l'employeur", "l'équipe"],
        "it": ["i collaboratori", "il cliente", "la cliente", "la paziente",
               "il committente", "i partecipanti", "la persona interessata",
               "il richiedente", "i dipendenti", "la direzione",
               "la direzione del progetto", "il datore di lavoro", "il team"],
        "en": ["the staff", "the customer", "the patient", "the client",
               "the participants", "the data subject", "the applicant",
               "the employees", "the management", "the project management team",
               "the employer", "the team"],
    },
    # Seit 25.11.2026: Woerter, die eine Familienbeziehung ENTHALTEN, aber
    # keine sind. Sie bleiben O, damit FAMILYROLE nicht auf «Mutter» in
    # «Muttergesellschaft» anschlaegt.
    "verwandt": {
        "de": ["die Muttergesellschaft", "die Schwesterfirma", "das Vaterland",
               "die Kinderkrippe", "die Elternzeitschrift", "der Mutterschutz",
               "die Vaterschaftsurlaubsregelung", "die Tochtergesellschaft",
               "der Eheschutz", "das Scheidungsverfahren", "das Besuchsrecht",
               "die Kinderzulage", "der Unterhaltsbeitrag",
               "die elterliche Sorge", "das Kindesverhältnis"],
        "fr": ["la société mère", "la société sœur", "la crèche",
               "le congé de maternité", "la filiale", "la procédure de divorce",
               "le droit de visite", "les allocations familiales",
               "les mesures protectrices de l'union conjugale",
               "l'autorité parentale", "la contribution d'entretien"],
        "it": ["la società madre", "la società sorella", "l'asilo nido",
               "il congedo di maternità", "la società figlia",
               "la procedura di divorzio", "il diritto di visita",
               "gli assegni familiari", "l'autorità parentale",
               "le misure a tutela dell'unione coniugale",
               "il contributo di mantenimento"],
        "en": ["the parent company", "the sister company", "the daycare",
               "the maternity leave policy", "the subsidiary",
               "the divorce proceedings", "the visitation rights",
               "the child allowance", "the parental authority",
               "the maintenance contribution"],
    },
    # Seit 25.11.2026 (Feedback Test 2, Sitzungsprotokoll): Fachwoerter aus
    # Projekt-, IT- und Verwaltungstexten und Gruppen von Behoerden. Das
    # Modell nahm «Risikoanalyse», «Datenbank», «Kantone» als JOBTITLE. Sie
    # bleiben O.
    "fachwort": {
        "de": ["die Situationsanalyse", "die Risikoanalyse", "die Schutzbedarfsanalyse",
               "die Datenbank", "der Suchindex", "die Langzeitsicherung",
               "die Kantone", "die Gemeinden", "der Direktionsbereich",
               "das Fokusteam", "die Projektauftragsfreigabe", "die Machbarkeitsstudie",
               "die Schnittstelle", "das Pflichtenheft", "die Anforderungsanalyse",
               "die Migration", "der Testbetrieb", "die Abnahme", "das Lastenheft",
               "die Ausschreibung", "der Projektauftrag", "die Initialisierungsphase",
               "der Statusbericht", "die Ressourcenplanung", "die Business-Analyse"],
        "fr": ["l'analyse de situation", "l'analyse des risques", "la base de données",
               "l'index de recherche", "l'archivage à long terme", "les cantons",
               "les communes", "le cahier des charges", "l'étude de faisabilité",
               "l'interface", "la migration", "la phase d'initialisation",
               "le rapport d'état", "l'appel d'offres", "la recette"],
        "it": ["l'analisi della situazione", "l'analisi dei rischi", "la banca dati",
               "l'indice di ricerca", "l'archiviazione a lungo termine", "i Cantoni",
               "i Comuni", "il capitolato d'oneri", "lo studio di fattibilità",
               "l'interfaccia", "la migrazione", "la fase di inizializzazione",
               "il rapporto sullo stato", "il bando di concorso", "il collaudo"],
        "en": ["the situation analysis", "the risk analysis", "the database",
               "the search index", "the long-term archive", "the cantons",
               "the municipalities", "the requirements specification",
               "the feasibility study", "the interface", "the migration",
               "the initiation phase", "the status report", "the tender",
               "the acceptance test"],
    },
    "place": {
        "de": ["im Sinne von Art. 2", "gemaess Ziffer 4.2"],
        "fr": ["au sens de l'art. 2", "selon le chiffre 4.2"],
        "it": ["ai sensi dell'art. 2", "secondo la cifra 4.2"],
        "en": ["within the meaning of Art. 2", "under section 4.2"],
    },
}


# Kuerzel von Systemen und Vorhaben («GBDBS», «(EGBA)», «LZS-Tage»): sie
# bleiben O. Erzeugt statt aufgezaehlt, damit das Modell nicht eine Liste
# lernt, sondern dass ein beliebiges Kuerzel im Fliesstext kein Beruf ist.
def _systemkuerzel(rng: random.Random) -> str:
    k = "".join(rng.choice("ABCDEFGHIKLMNOPRSTUVWZ") for _ in range(rng.randint(2, 6)))
    return rng.choice([k, k, f"({k})", f"{k}-Tage", f"{k}-Projekt", f"-/{k}",
                       f"{k}-Datenbank", f"System {k}"])


def pick_decoy(kind: str, lang: str, rng: random.Random) -> str:
    if kind == "systemkuerzel":
        return _systemkuerzel(rng)
    pool = DECOYS.get(kind)
    if pool is None:
        raise KeyError(f"unbekannter Decoy ~{kind}")
    return rng.choice(pool.get(lang) or pool["de"])


# ---------------------------------------------------------------------------
# Injektion
# ---------------------------------------------------------------------------

@lru_cache(maxsize=1)
def _macros() -> dict[str, Any]:
    with (PACK_DIR / "macros.yaml").open(encoding="utf-8") as fh:
        return yaml.safe_load(fh)["macros"]


def _expand_macro(name: str, rng: random.Random, lang: str = "de") -> list[Any]:
    """Makro aufloesen. Varianten mit `lang` gelten nur fuer diese Sprache.

    Ohne den Filter landete ", geboren am " in franzoesischen Vorlagen.
    """
    macro = _macros().get(name)
    if not macro:
        raise KeyError(f"unbekanntes Makro @{name}")
    passend = [v for v in macro["variants"]
               if "lang" not in v or v["lang"] == lang]
    if not passend:
        passend = [v for v in macro["variants"] if "lang" not in v]
    # `weight` (Vorgabe 1) macht die Mischung zur Entscheidung statt zum
    # Nebenprodukt davon, wieviele Varianten jemand hingeschrieben hat. Beim
    # `person`-Makro haengt genau daran, wie oft das Modell die
    # Register-Reihenfolge sieht.
    gewichte = [v.get("weight", 1) for v in passend]
    return rng.choices(passend, weights=gewichte, k=1)[0]["parts"]


# Nachnamen, die zugleich Berufsbezeichnungen sind (aus `berufe.json`,
# KOEDER|lang|name). Sie stehen in den Vorlagen neben einer echten Funktion und
# muessen FULLNAME bleiben: sonst lernt das Modell, «Berger» als Beruf im
# Klartext stehen zu lassen. Ohne Nomenklatur ein kleiner Notvorrat.
SEED_KOEDER = {"de": ["Müller", "Weber", "Schneider", "Fischer", "Koch"],
               "fr": ["Berger", "Mercier", "Boulanger"],
               "it": ["Sarto", "Pastore", "Fabbro"],
               "en": ["Tanner", "Smith", "Baker"]}


# Rollen in Sitzungsprotokollen, meist als Kuerzel hinter dem Namen
# («Vorname Nachname, PL»). Seit 25.11.2026 (Feedback Test 2): ohne sie
# nahm das Modell «Nachname, PL LE ISC» als eine ORG-Spanne.
ROLLEN = {
    "de": ["PL", "TPL", "PA", "BO", "PO", "BL", "Stv. BL", "Stv. PL", "Mitglied PA",
           "GL", "Leiter", "Leiterin", "BA", "SM", "DSB", "ISBO", "Projektleiter",
           "Projektleiterin", "Teilprojektleiterin", "Anwendervertreterin",
           "Anwendervertreter", "Business Analyst", "Fachverantwortliche"],
    "fr": ["CP", "CdP", "PO", "BA", "SM", "membre du CoPil", "suppl. CP",
           "cheffe de projet", "chef de projet", "secrétaire", "responsable métier",
           "représentante des utilisateurs"],
    "it": ["CP", "PO", "BA", "SM", "membro CP", "sost. CP", "capoprogetto",
           "segretaria", "responsabile tecnico", "rappresentante degli utenti"],
    "en": ["PM", "PO", "BA", "SM", "deputy PM", "SC member", "CIO", "CISO",
           "project manager", "business analyst", "user representative"],
}


def _rolle(rng: random.Random, lang: str) -> str:
    return rng.choice(ROLLEN.get(lang) or ROLLEN["de"])


def _einheit(rng: random.Random) -> str:
    teil = lambda: "".join(rng.choice("ABCDEFGHIKLMNOPRSTUVZ")
                           for _ in range(rng.randint(2, 4)))
    return rng.choice([teil(), teil(), f"{teil()} {teil()}", f"{teil()}-{teil()}"])


def _koeder(rng: random.Random, lang: str) -> str:
    records, cumulative = _weighted(f"KOEDER@{lang}")
    if records:
        return rng.choices(records, cum_weights=cumulative, k=1)[0]["name"]
    return rng.choice(SEED_KOEDER.get(lang) or SEED_KOEDER["de"])


def inject(template: dict[str, Any], rng: random.Random) -> Example | None:
    """Eine Vorlage fuellen. None, wenn der Round-Trip scheitert."""
    out: list[str] = []
    spans: list[Span] = []
    decoys: list[tuple[int, int, str]] = []
    pos = 0

    def emit_literal(s: str) -> None:
        nonlocal pos
        out.append(s)
        pos += len(s)

    def emit_tag(tag: str, canonical: str | None,
                 wert: str | None = None) -> None:
        nonlocal pos
        if tag == "DATE" and wert is None:
            tail = "".join(out)
            if _announces_birth(tail):
                # Geburtsdatum: Jahrzehnte vor dem Dokument
                value = _format_date(
                    doc_date - datetime.timedelta(days=rng.randrange(6570, 32850)),
                    rng, lang,
                )
            else:
                if cursor["first"]:
                    cursor["first"] = False
                else:
                    cursor["date"] = cursor["date"] + datetime.timedelta(
                        days=rng.randrange(1, 400)
                    )
                value = _format_date(cursor["date"], rng, lang)
            out.append(value)
            spans.append(Span(tag, pos, pos + len(value), canonical=canonical))
            pos += len(value)
            return

        if wert is not None:
            value = wert
        elif tag in ("STREET", "ZIPCODE", "CITY") and canonical:
            if not context:
                # Ganze Adresse aus einem Datensatz. Nur wenn kein
                # Strassenverzeichnis da ist, faellt es auf getrennte Quellen
                # zurueck — dann stimmt die Kopplung nicht, aber es laeuft.
                address = _pick_address(rng)
                if address:
                    context["STREET"] = address["name"]
                    context["ZIPCODE"] = address["plz"]
                    context["CITY"] = address["city"]
                else:
                    plz, ort = _pick_locality(rng)
                    context["ZIPCODE"], context["CITY"] = plz, ort
                    context["STREET"] = _pick("STREET", rng)
            value = context.get(tag) or _pick(tag, rng, lang)
        else:
            value = _pick(tag, rng, lang)
        out.append(value)
        spans.append(Span(tag, pos, pos + len(value), canonical=canonical))
        pos += len(value)

    # Kohaerenzkontext einer Makroinstanz: PLZ und Ort muessen zusammenpassen.
    # Ohne das entsteht "Untere Zaeune 108, 6900 Lugano" — Strasse aus Bern,
    # PLZ aus Lugano. Das Modell lernt dann, dass PLZ und Ort nichts miteinander
    # zu tun haben, und der ZIPCODE-Recognizer verliert seinen einzigen Anker.
    context: dict[str, str] = {}
    lang = template.get("lang", "de")

    # Eigenes Datum des Dokuments. Alle uebrigen Daten schreiten davon vorwaerts.
    doc_date = datetime.date(2019, 1, 1) + datetime.timedelta(
        days=rng.randrange(0, 2600)
    )
    cursor: dict[str, Any] = {"date": doc_date, "first": True}

    text = template["text"]
    last = 0
    for m in SLOT_RE.finditer(text):
        emit_literal(text[last:m.start()])
        prefix, name, fest = m.group(1), m.group(2), m.group(3)

        if prefix == "~":
            value = pick_decoy(name, template.get("lang", "de"), rng)
            decoys.append((pos, pos + len(value), name))
            emit_literal(value)

        elif prefix == "@":
            parts = _expand_macro(name, rng, template.get("lang", "de"))
            # Alle Teile derselben Makroinstanz teilen eine Gruppenkennung,
            # damit die Propagation sie als Einheit behandelt (Adressleck).
            gid = f"@{name}:{len(spans)}"
            context.clear()  # jede Makroinstanz zieht ihren eigenen Ort
            for part in parts:
                if part.isupper() and part.isidentifier():
                    emit_tag(part, gid)
                else:
                    emit_literal(part)

        elif name == "KOEDER":
            emit_tag("FULLNAME", None, _koeder(rng, template.get("lang", "de")))

        elif name == "BERUF_KOEDER":
            sprache = template.get("lang", "de")
            wort = _koeder(rng, sprache)
            # Deutsch schreibt Nomen gross; sonst steht der Beruf im Satz klein
            # («en tant que berger»), der Name gross.
            if sprache != "de":
                wort = wort[:1].lower() + wort[1:]
            emit_tag("JOBTITLE", None, wort)

        elif name == "ROLLE":
            # Rollenkuerzel aus Sitzungsprotokollen («PL», «Stv. BL»), JOBTITLE.
            emit_tag("JOBTITLE", None, _rolle(rng, template.get("lang", "de")))

        elif name == "AKTE":
            # Fallnummer in den Formen, die in Mails und Protokollen stehen.
            emit_tag("CASE_ID", None, _akte(rng))

        elif name == "ANLASSTAG":
            # Datum, wie es auf Plakaten steht («5. - 8. MÄRZ 26», «7.MÄRZ»).
            emit_tag("DATE", None, _anlasstag(rng, template.get("lang", "de")))

        elif name == "EINHEIT":
            # Kuerzel einer Organisationseinheit («LE ISC», «BJ»), ORG.
            emit_tag("ORG", None, _einheit(rng))

        elif fest is not None:
            emit_tag(name, None, fest)

        else:
            emit_tag(name, None)

        last = m.end()
    emit_literal(text[last:])

    final = "".join(out)

    # Kein Platzhalter der Form <TAG> darf durchrutschen. Er entsteht, wenn ein
    # Tag weder Generator noch Nomenklatur noch Notvorrat hat — und stuende dann
    # als Literal im Trainingstext, wo das Modell ihn brav mitlernt.
    if re.search(r"<[A-Z][A-Z0-9_]{2,}>", final):
        return None

    # Vorlage ganz in Grossbuchstaben («FRAU ANNA MUSTER»). Aendert sich dabei
    # die Laenge («ß»), stimmen die Spannen nicht mehr: verwerfen.
    if template.get("versal"):
        gross = final.upper()
        if len(gross) != len(final):
            return None
        final = gross

    # --- Round-Trip: jede Spanne muss zeichengenau sitzen -------------------
    for s in spans:
        if not (0 <= s.start < s.end <= len(final)):
            return None
    if any(final[s.start:s.end].strip() == "" for s in spans):
        return None
    # Decoys duerfen sich nicht mit Spannen ueberlappen
    for a, b, _ in decoys:
        if any(a < s.end and s.start < b for s in spans):
            return None

    return Example(text=final, spans=spans,
                   template_id=template.get("id", "?"),
                   lang=template.get("lang", "de"), decoys=decoys)


# Wachen fuer die Vorlagenbank.
# Von Hand geschriebene Vorlagen verletzen das selten. Sobald die Bank von
# einem LLM erzeugt wird — wie in SPEC §8 vorgesehen — ist beides haeufig, und
# beide Fehler sind still: die Labels sehen richtig aus, das Ergebnis ist Schrott.

_ADJACENT = re.compile(r"\{[~@]?\w+\}[ \t]*\{[~@]?\w+\}")
_LITERAL_ESCAPE = re.compile(r"\\[nrt]")


def check_template(t: dict[str, Any]) -> list[str]:
    """Befunde zu einer Vorlage. Leere Liste = in Ordnung."""
    problems: list[str] = []
    text = t.get("text", "")

    # Zwei Slots nur durch Leerzeichen getrennt liefern benachbarte Entitaeten
    # ohne 'O' dazwischen. Bei GLEICHEM Tag sind sie in BIO nicht mehr von EINER
    # laengeren Entitaet zu unterscheiden.
    #
    # Bei VERSCHIEDENEN Tags ist das kein Problem — `B-DATE` neben `B-TIME` ist
    # eindeutig, und es kommt in echten Dokumenten laufend vor: «Gesendet:
    # Dienstag, 03.08.2026 08:12», «Zivilstandsamt, Köniz». Die Wache prueft
    # deshalb nur gleiche Tags; eine Warnung, die man immer wegklickt, ist
    # schlimmer als keine.
    for m in _ADJACENT.finditer(text):
        tags = re.findall(r"\{([@~]?\w+)[^}]*\}", m.group(0))
        if len(set(tags)) < len(tags):
            problems.append(
                f"benachbarte Slots MIT GLEICHEM TAG: {m.group(0)!r}: in BIO "
                f"nicht von einer laengeren Entitaet unterscheidbar")

    # Das Modell schreibt manchmal die zwei Zeichen '\' und 'n' statt eines
    # Zeilenumbruchs. Wird direkt danach ein Wert eingesetzt, klebt der
    # Tokenizer das 'n' an den Anfang der Entitaet ('\n09.06.1965' -> Token
    # 'n09'): dieses Token bleibt O, der Rest wird I-DATE. Eine BIO-Zeile mit
    # I- ohne B- verwirft das Training. Normalisiert statt verworfen — die
    # Vorlage ist sonst brauchbar.
    for m in _LITERAL_ESCAPE.finditer(text):
        problems.append(f"literaler Escape {m.group(0)!r} statt Zeilenumbruch")

    return problems


def normalize_template(t: dict[str, Any]) -> dict[str, Any]:
    """Literale Escapes in echte Zeichen wandeln."""
    text = t.get("text", "")
    text = text.replace("\\n", "\n").replace("\\t", "\t").replace("\\r", "")
    return {**t, "text": text}


# Decoys sind PHRASEN, keine Werte. Alle `amount`-Decoys sind Nominalphrasen
# mit Artikel («eine Pauschale von CHF 300.00»). Setzt eine Vorlage ein eigenes
# Etikett davor, entsteht kaputtes Deutsch:
#
#     Gebuehr: {~amount}   ->   «Gebuehr: eine Pauschale von CHF 300.00»
#
# Kein Label-Test kann das finden: die Labels sind korrekt, nur die Prosa
# ist unmoeglich.
_ETIKETT_VOR_DECOY = re.compile(
    r"(?i)\b(?:Geb(?:ü|ue)hr(?:enrahmen)?|Betrag|Kosten|Preis|Summe|Ansatz|"
    r"(?:é|e)molument|taxe|frais|montant|tassa|importo|spese|fee|amount)"
    r"\s*:?\s*\{~amount\}"
)


# Die `amount`-Familie muss EINHEITLICH aus Nominalphrasen bestehen. Mischt sie
# Phrasen und ganze Saetze, ist jede Vorlage entweder fuer die einen oder fuer
# die anderen falsch:
#
#     «Gebuehr {~amount}»          + Phrase  -> «Gebuehr eine Pauschale von …»
#     «Verrechnet wird {~amount}»  + Satz    -> «Verrechnet wird die Gebuehr
#                                                betraegt CHF 50.00»
#
# Eine Wache auf die Vorlagen allein genuegt also nicht — die DATEN muessen
# einheitlich sein.
_FINITES_VERB = re.compile(
    r"(?i)\b(?:betr(?:ae|ä)gt|bel(?:ae|ä)uft|ist|sind|s'élève|se monte|"
    r"ammonta|corrisponde|amounts?|equals)\b")


def pruefe_decoys() -> list[str]:
    """Jede `amount`-Ausprägung muss eine Nominalphrase sein, kein Satz."""
    problems = []
    for sprache, werte in DECOYS.get("amount", {}).items():
        for wert in werte:
            if _FINITES_VERB.search(wert):
                problems.append(
                    f"amount/{sprache}: {wert!r} ist ein SATZ, keine "
                    f"Nominalphrase. Die Familie muss einheitlich sein.")
    return problems


def pruefe_decoy_stellung(text: str, template_id: str) -> str | None:
    """Ein Etikett unmittelbar vor einem Phrasen-Decoy ergibt keinen Satz."""
    m = _ETIKETT_VOR_DECOY.search(text)
    if m:
        return (f"{template_id}: {m.group(0)!r}: `{{~amount}}` ist eine "
                f"PHRASE mit Artikel. Ein Etikett davor ergibt "
                f"«Gebuehr eine Pauschale von …». Etikett weglassen oder "
                f"ein Verb einsetzen («Erhoben wird {{~amount}}»).")
    return None


def load_templates(lang: str | None = None, strict: bool = False,
                   zusatz: bool = False) -> list[dict[str, Any]]:
    """`zusatz`: die Zusatzvorlagen (`templates/zusatz/`) statt der uebrigen.

    Sie zielen auf einzelne Schwaechen des Modells und werden nur auf
    Verlangen gezogen: `mess_synthetisch.py` misst weiter auf denselben
    Texten, und die veroeffentlichten Zahlen bleiben vergleichbar.
    """
    out: list[dict[str, Any]] = []
    root = PACK_DIR / "templates"
    for path in sorted(root.rglob("*.yaml")):
        if (path.parent.parent.name == "zusatz") != zusatz:
            continue
        data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        for t in data.get("templates", []):
            # Trainingssperre. Vorlagen und Dokumente des Testsets duerfen NIE
            # in den Trainingssatz. Waeren sie drin, pruefte das Modell sich
            # selbst und die Leckrate auf echten Dokumenten waere geschoent.
            # `packs/ch/eval/` liegt bereits ausserhalb von `templates/`; das
            # hier faengt den Fall ab, dass eine Datei verschoben wird.
            if t.get("eval_only") or data.get("eval_only"):
                raise SystemExit(
                    f"ABBRUCH: {path} traegt `eval_only` und liegt im "
                    f"Vorlagenbaum. Testdokumente gehoeren nach "
                    f"packs/{PACK_DIR.name}/eval/, nicht nach "
                    f"packs/{PACK_DIR.name}/templates/."
                )
            t.setdefault("lang", path.parent.name)
            problem = pruefe_decoy_stellung(t.get("text", ""),
                                            t.get("id", path.name))
            if problem:
                if strict:
                    raise SystemExit(f"ABBRUCH: {problem}")
                print(f"  WARNUNG {problem}")
            if lang is not None and t["lang"] != lang:
                continue
            t = normalize_template(t)
            problems = check_template(t)
            if problems:
                message = f"{t.get('id','?')}: " + "; ".join(problems)
                if strict:
                    raise SystemExit(f"Vorlage fehlerhaft: {message}")
                print(f"  WARNUNG Vorlage {message}")
                continue
            out.append(t)
    return out


def generate(n: int, seed: int = 0, lang: str | None = None,
             rauschen: float = 0.0, zone: str | None = None,
             zusatz: bool = False) -> list[Example]:
    """`rauschen` — Anteil der Namen und Orte mit einem Tippfehler (0.0–1.0).
    `zone` — None (alle Werte), "training" (neun Zehntel), "halten" (ein Zehntel).
    """
    global _rauschrate
    _rauschrate = rauschen
    setze_zone(zone)
    rng = random.Random(seed)  # noqa: S311 (Trainingsdaten, reproduzierbar, keine Kryptographie)
    templates = load_templates(lang, zusatz=zusatz)
    if not templates:
        raise SystemExit("keine Vorlagen gefunden")
    out: list[Example] = []
    tries = 0
    while len(out) < n and tries < n * 10:
        tries += 1
        ex = inject(rng.choice(templates), rng)
        if ex:
            out.append(ex)
    return out
