#!/usr/bin/env python3
"""Beschriftete Felder und Tabellenspalten (`core/felder.py`), ohne Modell."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core import kette
from core.felder import beschriftete_felder, finde
from core.masking import Span
from core.woerter import woerter
from packs import load_pack

PACK = load_pack("ch")
LISTEN = woerter(PACK)
failures: list[str] = []


def check(ok: bool, was: str) -> None:
    if not ok:
        failures.append(was)
        print(f"   FEHL {was}")


def treffer(text: str) -> list[tuple[str, str]]:
    return [(tag, text[a:b]) for tag, a, b in finde(text, LISTEN)]


print("1. Beschriftung und Wert, in vier Sprachen und allen Lagen (seit 3.5.0)")
for text, soll in (
        ("Konfession: reformiert", [("RELIGION", "reformiert")]),
        ("Confession : catholique romaine", [("RELIGION", "catholique romaine")]),
        ("Âge: 45 ans", [("AGE", "45")]),
        ("Età (anni): 7", [("AGE", "7")]),
        ("Lieu d'origine: Vevey VD", [("PLACE_OF_ORIGIN", "Vevey VD")]),
        ("Jahrgang: 1961", [("DATE", "1961")]),
        ("Geburtsdatum\t3. März 1980", [("DATE", "3. März 1980")]),
        ("Date of birth: 12/04/1977", [("DATE", "12/04/1977")]),
        ("PLZ: 8001 Zürich", [("ZIPCODE", "8001")]),
        ("Hausnummer: 12a", [("BUILDINGNUM", "12a")]),
        ("Zivilstand:\nledig\nBemerkung: keine", [("MARITALSTATUS", "ledig")]),
        ("Alter:\t45\tBeruf:\tKöchin", [("AGE", "45"), ("JOBTITLE", "Köchin")]),
        ("Vorname: Eva\tAlter: 31\tOrt: Bern", [("GIVENNAME", "Eva"), ("AGE", "31"), ("CITY", "Bern")]),
        ('{\n  "alter": 45,\n  "konfession": "reformiert",\n}', [("AGE", "45"), ("RELIGION", "reformiert")]),
        ("Nachname: von Arx", [("FULLNAME", "von Arx")]),
        ("Numéro de client: 48.528.387", [("CASE_ID", "48.528.387")]),
        ("Personal-Nr.: MA2939", [("CASE_ID", "MA2939")]),
        ("Numero di polizza\t14791", [("INSURANCE_POLICY", "14791")]),
        ("Patient ID: 86242", [("PATIENT_ID", "86242")]),
        ("Adresse: Im Grund 12, 8610 Uster", [("STREET", "Im Grund"), ("BUILDINGNUM", "12")]),
        ("Rue: Postfach 112", [("STREET", "Postfach"), ("BUILDINGNUM", "112")]),
        ("Nom d'utilisateur: u.koch", [("USERNAME", "u.koch")]),
        ("Stipendio: 5'540.00 CHF", [("AMOUNT", "5'540.00 CHF")]),
        ("Login: 83kaya", [("USERNAME", "83kaya")]),
        ("Kinder: Lea und Tim", [("GIVENNAME", "Lea und Tim")]),
        ("Permis: B", [("PERMIT_TYPE", "B")]),
        ("Aufenthaltsstatus: Ausweis C", [("PERMIT_TYPE", "C")]),
        ("Krankenkasse: CSS", [("HEALTHCARE_ORG", "CSS")]),
        ("Caisse-maladie: CSS", [("HEALTHCARE_ORG", "CSS")]),
        ("Lohn: 850", [("AMOUNT", "850")]),
        ("Salaire: CHF 95.50", [("AMOUNT", "CHF 95.50")]),
        ("Konfession: reformiert\r\nAlter: 9\r", [("RELIGION", "reformiert"), ("AGE", "9")])):
    check(treffer(text) == soll, f"{text!r}: {treffer(text)}")

print("\n2. Spalten einer Tabelle ohne Beschriftung je Wert (seit 3.5.0)")
for z in ("\t", ";", "|", ","):
    text = "\n".join(z.join(r) for r in (("Name", "Alter", "Konfession"), ("Muster", "45", "reformiert"),
                                         ("Beispiel", "", "keine"), ("Test", "8", "katholisch"))) + "\nEin Satz danach, 44, ruhig."
    check(treffer(text) == [("AGE", "45"), ("RELIGION", "reformiert"), ("RELIGION", "keine"),
                            ("AGE", "8"), ("RELIGION", "katholisch")], f"Trenner {z!r}: {treffer(text)}")

T2 = "Name\tLohn\nMuster\t5400\nBeispiel\t6100"
check(treffer(T2) == [("AMOUNT", "5400"), ("AMOUNT", "6100")], f"zwei Spalten: {treffer(T2)}")

print("\n3. Was keine Angabe ist, bleibt stehen (seit 3.5.0)")
for text in ("Das Alter: ein Thema für alle", "Alter: siehe Beilage", "Nationalität: unbekannt", "Alter: 3.5 Milliarden",
             "Religion\t3 Lektionen", "Religion: Der Unterricht fällt am Montag aus.", "Konfession:\nZivilstand: \nNationalität:",
             "Name\tAlter\tBeruf\tNationalität", "Konfession:", "Wir erheben Geschlecht, Alter, Beruf\nund, wenn nötig, Adresse",
             "PLZ: 123", "Name: nicht zutreffend", "Vorname: Zutreffendes ankreuzen", "Prénom: veuillez cocher", "Nome: non applicabile",
             "First name: not applicable", "Lohn: 13 Monate", "Jahrgang: 45 Flaschen", "Beruf: https://example.ch",
             "Kundennummer: siehe Rechnung", "Kundennummer: 12", "Arbeitgeber: keine Angabe", "Lohn: nach Vereinbarung", "Ausweis: ja", "Adresse: siehe oben",
             "Login: 3 Versuche frei", "Login: letzter Monat",
             "Ort: Online via Teams", "Kinder: 2",
             "Kinder: ermässigt", "Kinder: herzlich willkommen", "Zivilstand: bitte ankreuzen", "Nationalität: gemäss Pass",
             "Occupation: required", "Identifiant: obligatoire", "Zeit\tReligion\tDeutsch\nMontag\tZimmer 3\tZimmer 4", "Kinder: keine", "Enfants: gratuit", "Strasse: gesperrt", "Via: E-Mail", "Arbeitgeber: keine Angabe, bitte nachfragen."):
    check(not treffer(text), f"{text!r}: {treffer(text)}")

print("\n4. Vorrang: Muster und eigene Regeln bleiben, das Modell weicht (seit 3.5.0)")
T = "Beruf: Koch\nJahrgang: 1961\nNationalität: Schweiz und Italien"


def spanne(tag: str, wert: str, quelle: str = "model") -> Span:
    return Span(tag, T.index(wert), T.index(wert) + len(wert), source=quelle)


def nachher(*spannen: Span, klartext: str = "") -> set[tuple[str, str]]:
    return {(s.tag, T[s.start:s.end]) for s in beschriftete_felder(T, list(spannen), LISTEN, lambda t: t == klartext)}


ALLE = {("JOBTITLE", "Koch"), ("DATE", "1961"), ("NATIONALITY", "Schweiz und Italien")}
check(nachher() == ALLE, f"ohne Modell: {nachher()}")
check(nachher(spanne("FULLNAME", "Koch"), spanne("ZIPCODE", "1961", "regex"), spanne("COUNTRY", "Italien")) == ALLE,
      "eine falsche Art des Modells bleibt stehen")
_eigen = nachher(spanne("X_LAND", "Schweiz", "benutzer"))
check({("X_LAND", "Schweiz"), ("NATIONALITY", "und Italien")} <= _eigen, f"eigene Regel verdraengt: {_eigen}")
check(("FULLNAME", "Koch") in nachher(spanne("FULLNAME", "Koch"), klartext="JOBTITLE"),
      "Beruf im Klartext deckt auf, was das Modell als Namen sah")
T3 = "Hausarzt: Dr. Stein\nNachname: Stein\nKrankenkasse: Helsana"
_s = [Span("FULLNAME", T3.index("Stein"), T3.index("Stein") + 5), Span("GIVENNAME", T3.rindex("Stein"), T3.rindex("Stein") + 5)]
_n = beschriftete_felder(T3, _s, LISTEN)
check(_s[1] in _n and len(_n) == 3, "ein schon verdeckter Name wechselt die Art")
# Die Krankenkasse sagt etwas ueber die Gesundheit und bleibt verdeckt, auch wenn Firmen im Klartext stehen (G4).
T5 = "Krankenkasse: CSS Versicherung AG\nArbeitgeber: Kern AG"
_v5 = {(s.tag, T5[s.start:s.end]) for s in beschriftete_felder(T5, [], LISTEN, lambda t: t == "ORG")}
check(_v5 == {("HEALTHCARE_ORG", "CSS Versicherung AG")}, f"Firmen im Klartext: {_v5}")
masked = kette.maskiere(T, PACK, None)[1].masked
check(not any(w in masked for w in ("Koch", "1961", "Schweiz", "Italien")), f"die Kette laesst Werte stehen: {masked!r}")

print("\n5. Ganze Firmennamen mit Punkt, und Angaben ohne Doppelpunkt (seit 3.5.0)")
for text, soll in (
        ("Krankenkasse: CSS Versicherung AG.", [("HEALTHCARE_ORG", "CSS Versicherung AG")]),
        ("Cassa malati: Helsana Assicurazioni SA.", [("HEALTHCARE_ORG", "Helsana Assicurazioni SA")]),
        ("Caisse-maladie : Groupe Mutuel Assurances SA.", [("HEALTHCARE_ORG", "Groupe Mutuel Assurances SA")]),
        ("Krankenkasse: Swica.", [("HEALTHCARE_ORG", "Swica")]),
        ("Krankenkasse: Die Police wird später nachgereicht.", []),
        ("Beruf: Wird von der Leitung ergänzt.", []),
        ("Tel. Studer / Lohn 6200 / ref. / verh. / 48 J.",
         [("AMOUNT", "6200"), ("RELIGION", "ref."), ("MARITALSTATUS", "verh."), ("AGE", "48")]),
        ("appel / salaire 5400 / mariée", [("AMOUNT", "5400"), ("MARITALSTATUS", "mariée")]),
        ("salario 4800 / sposato", [("AMOUNT", "4800"), ("MARITALSTATUS", "sposato")]),
        ("salary 7100 / married", [("AMOUNT", "7100"), ("MARITALSTATUS", "married")]),
        ("Der Lohn 2024 steigt um 2 Prozent.", []), ("Lohn 13 Mal", []), ("Lohn 5000 Mitarbeitende", []),
        ("Betreff / ref. / Rechnung", []), ("Er ist verh. und wohnt in Bern.", []), ("48 J. / Garantie", [])):
    check(treffer(text) == soll, f"{text!r}: {treffer(text)}")

if failures:
    print(f"\n{len(failures)} FEHLER")
    sys.exit(1)
print("\nOK: beschriftete Felder und Spalten werden verdeckt, gewoehnlicher Text nicht.")
