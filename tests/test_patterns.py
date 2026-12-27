"""Test der Regex-Recognizer (SPEC §3 Stufe 1 und 2).

    python3 tests/test_patterns.py

Drei Ebenen:
  1. Treffer in DE/FR/IT/EN
  2. Decoys und Negativanker — was NICHT anschlagen darf
  3. Falsch-Positiv-Messung: wie stark ist eine Prüfsumme wirklich?
"""

from __future__ import annotations

import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.recognizers import recognize
from packs.ch.validators.checksums import is_valid_gln, luhn_check_digit

failures: list[str] = []


def check(cond: bool, msg: str) -> None:
    if not cond:
        failures.append(msg)


def tags(text: str) -> set[str]:
    return {s.tag for s in recognize(text)}


def values(text: str, tag: str) -> list[str]:
    return [text[s.start : s.end] for s in recognize(text) if s.tag == tag]


# ---------------------------------------------------------------------------
# 1. Positivfälle, vier Sprachen
# ---------------------------------------------------------------------------

print("1. Treffer in vier Sprachen")

POSITIVE = [
    ("de", "Versichertennummer 756.9217.0769.85", "AHVN13"),
    ("fr", "Numéro AVS: 756.9217.0769.85", "AHVN13"),
    ("de", "Firma eingetragen unter CHE-116.281.710 MWST", "UID"),
    ("it", "Iscritta con CHE-116.281.710 IVA", "UID"),
    ("de", "Konto CH93 0076 2011 6238 5295 7", "IBAN"),
    ("de", "EGID 1234567 des Gebäudeidentifikators", "EGID"),
    ("fr", "identificateur fédéral de bâtiment 1234567", "EGID"),
    ("it", "identificatore federale dell'edificio 1234567", "EGID"),
    ("en", "federal building identifier 1234567", "EGID"),
    ("de", "EWID 12", "EWID"),
    ("fr", "identificateur de logement 12", "EWID"),
    ("de", "BFS-Nr. 351 der Gemeinde", "MUNICIPALITY_ID"),
    ("fr", "numéro OFS 6621", "MUNICIPALITY_ID"),
    ("de", "Telefon +41 79 123 45 67", "PHONE"),
    ("de", "Telefon 044 123 45 67", "PHONE"),
    ("de", "Fahrzeug ZH 123456", "PLATE"),
    ("de", "wohnhaft in 3011 Bern", "ZIPCODE"),
    ("fr", "domicilié à 1204 Genève", "ZIPCODE"),
    ("de", "Der Betrag von CHF 1'250.00 ist geschuldet", "AMOUNT"),
    ("fr", "Le montant de 1250 francs est dû", "AMOUNT"),
    ("it", "L'importo di 1250 franchi è dovuto", "AMOUNT"),
    ("de", "Er besitzt Ausweis B", "PERMIT_TYPE"),
    ("fr", "Il détient le permis C", "PERMIT_TYPE"),
    ("it", "Titolare del permesso Ci", "PERMIT_TYPE"),
    ("de", "ZSR-Nr. A123456 der santésuisse", "ZSR_RCC"),
    ("de", "Patientennummer P-2024-0815", "PATIENT_ID"),
    ("fr", "numéro de patient P-2024-0815", "PATIENT_ID"),
    ("de", "Parzelle 1234 in der Gemeinde", "PARCEL"),
    ("fr", "parcelle 1234", "PARCEL"),
    ("de", "Kontakt: rita.bertschi@example.ch", "EMAIL"),
    ("de", "Siehe https://www.example.ch/formular", "URL"),
    ("de", "Server 192.0.2.15", "IPADDRESS"),
    ("de", "Reisepass X1234567 ausgestellt", "IDDOC"),
    ("de", "Versichertenkarte 80756123456789012345", "INSURANCE_CARD"),
    ("de", "Referenz 21 00000 00003 13947 14300 09017", "QR_REFERENCE"),
    ("de", "GLN der Medizinalperson: 7601003000009", "GLN"),
    ("de", "Hans Meier, von Hautemorges VD", "PLACE_OF_ORIGIN"),
    ("de", "Heimatort Biel/Bienne BE", "PLACE_OF_ORIGIN"),
    ("de", "Er ist von Hautemorges VD und wohnt hier.", "PLACE_OF_ORIGIN"),
    ("fr", "Il est originaire de Vaz/Obervaz GR", "PLACE_OF_ORIGIN"),
    ("it", "attinente di Sant'Antonino TI", "PLACE_OF_ORIGIN"),
    ("de", "Heimatort: Ursy (Montet (Glâne)) FR", "PLACE_OF_ORIGIN"),
]

missed = []
for lang, text, expected in POSITIVE:
    found = tags(text)
    ok = expected in found
    if not ok:
        missed.append((lang, expected, text))
    print(f"   {'OK  ' if ok else 'FEHL'} [{lang}] {expected:<16} {text[:46]}")

check(not missed, f"{len(missed)} Positivfaelle nicht erkannt: "
                  f"{[(m[0], m[1]) for m in missed]}")

# ---------------------------------------------------------------------------
# 2. Was NICHT anschlagen darf
# ---------------------------------------------------------------------------

print("\n2a. Amtliche Form mit einer falschen Ziffer, ohne Etikett (seit 3.5.0)")
# Ein Tippfehler oder eine im Scan falsch gelesene Ziffer liess die ganze
# Nummer stehen, in der Tabellenspalte steht das Etikett weit weg.
_vor2a = len(failures)
for _wert, _tag in (("756.9217.0769.86", "AHVN13"), ("756 9217 0769 86", "AHVN13"),
                    ("CHE-116.281.711", "UID"), ("CH93 0076 2011 6238 5296 0", "IBAN"),
                    ("CH9300762011623852960", "IBAN"), ("DE89 3704 0044 0532 0130 01", "IBAN"),
                    ("21 00000 00003 13947 14300 09018", "QR_REFERENCE"),
                    ("4111 1111 1111 1112", "CREDITCARD")):
    for _satz in ("{}", "Zumsteg\tOlten\t{}\tVertrag", "Bitte pruefen Sie {}, danke."):
        _t2a = _satz.format(_wert)
        _s2a = [s for s in recognize(_t2a) if s.tag == _tag and _t2a[s.start:s.end] == _wert]
        check(bool(_s2a), f"{_tag}: {_t2a!r} bleibt offen")
if len(failures) == _vor2a:
    print("   OK   AHV, UID, IBAN, QR-Referenz und Kartennummer")

print("\n2. Decoys und Negativanker")

NEGATIVE = [
    # Lose Ziffernfolgen: die Pruefziffer entscheidet allein. Die amtliche,
    # gruppierte Form gilt seit 3.5.0 auch mit einer falschen Ziffer (2a).
    ("7569217076986", "AHVN13", "AHV-Nummer ohne Gruppen, falsche Pruefziffer"),
    ("Artikel 756-92170769-86", "AHVN13", "andere Gruppen, falsche Pruefziffer"),
    ("CHE116281711", "UID", "UID ohne Gruppen, falsche Pruefziffer"),
    ("DE12 3456 7890", "IBAN", "zu kurz fuer eine IBAN"),
    ("Seriennummer 21000000000313947143000901", "QR_REFERENCE", "26 Ziffern ohne Gruppen"),
    ("Code 7111 1111 1111 1111", "CREDITCARD", "keine Kartenkennung"),
    ("Der Vermögensfreibetrag von 4000 Franken", "AMOUNT", "Freibetrag = Decoy"),
    ("Die Gebühr beträgt CHF 50.00", "AMOUNT", "Gebuehr = Decoy"),
    ("Gestützt auf Art. 6 Abs. 1 Bst. i RHG", "PERMIT_TYPE", "Rechtsverweis"),
    ("Die Zahl 1234567 steht ohne Kontext", "EGID", "EGID ohne Anker"),
    ("Wohnung 12 im zweiten Stock", "EWID", "EWID ohne Anker"),
    ("Nummer 351 auf der Liste", "MUNICIPALITY_ID", "BFS-Nr ohne Anker"),
    ("Die Nummer A123456", "ZSR_RCC", "ZSR ohne Anker"),
    ("Grundstueck der Nachbarn", "PARCEL", "Parzelle ohne Zahl"),
    ("innert 30 Tagen seit Eröffnung", "AMOUNT", "Frist ist kein Betrag"),
    ("Version 2.1, Stand 01.2026", "IPADDRESS", "Versionsnummer"),
    ("7601003000009 steht ohne Kontext", "GLN", "GLN ohne Anker"),
    ("Die Firma hat ihren Sitz in Zug ZG", "PLACE_OF_ORIGIN", "Sitz ist kein Heimatort"),
    ("Er wohnt in Bern BE", "PLACE_OF_ORIGIN", "Wohnort ist kein Heimatort"),
    ("Die Muster Treuhand AG hat geantwortet", "PLACE_OF_ORIGIN",
     "Firma auf AG ist kein Heimatort — 'AG' ist auch ein Kantonskuerzel"),
    # Seit 2.10.0: ein Kantonskuerzel am Zeilenende und eine Nummer auf der
    # naechsten Zeile sind keine Autonummer. Vorher riss «Sulz AG» ueber
    # der Telefonnummer in CITY «Sulz» und PLATE «AG\n051 526».
    ("Bundesamt für Migration, Sulz AG\n051 526 28 13", "PLATE",
     "Kantonskuerzel am Zeilenende, Telefon darunter"),
    ("Muster Treuhand AG\n4500 Solothurn", "PLATE",
     "Firma auf AG am Zeilenende, PLZ darunter"),
]

# --- 2b. Das Behoerdenmuster darf nicht ueber den Namen hinausfressen -------
#
# Eine Fortsetzung, die beliebige Woerter aufnimmt, greift weiter, sobald
# {ORG} mitten in einem Satz steht statt in einer Signatur mit
# Zeilenumbruch. Eine Fortsetzung braucht eine Einschraenkung dessen, was
# ein Fortsetzungswort sein darf.
print("\n2b. Behoerdenmuster: der Name endet, wo der Satz weitergeht")

GRENZE = [
    ("Federal Office of Topography has approved the terms", "Federal Office of Topography"),
    ("Bundesamt fuer Migration hat die Unterlagen bereits", "Bundesamt fuer Migration"),
    ("Bundesamt für Statistik wurde bereits informiert", "Bundesamt für Statistik"),
    ("Office fédéral de la statistique ne peut pas confirmer", "Office fédéral de la statistique"),
    ("Ufficio federale di topografia non ha ancora risposto", "Ufficio federale di topografia"),
    # Positivfaelle: die vollstaendigen Namen muessen ganz erkannt bleiben.
    ("Office fédéral de la santé publique", "Office fédéral de la santé publique"),
    ("Département fédéral des finances", "Département fédéral des finances"),
    ("Ufficio federale della sanità pubblica", "Ufficio federale della sanità pubblica"),
    ("Dipartimento federale degli affari esteri", "Dipartimento federale degli affari esteri"),
    ("Federal Department of Home Affairs", "Federal Department of Home Affairs"),
    # Eine Mindestlaenge fuer kleingeschriebene Fortsetzungen genuegt nicht:
    # italienische und franzoesische VERBEN — «risultano», «essere» — bestehen
    # sie muehelos. Deshalb eine GESCHLOSSENE Sachgebietsliste, abgeleitet aus
    # `_BEH_SACH` in nomenclatures/build.py. Ein Verb steht dort nicht.
    ("presso Ufficio federale di statistica risultano essere",
     "Ufficio federale di statistica"),
    ("presso Ufficio delle contribuzioni risultano essere",
     "Ufficio delle contribuzioni"),
    ("Office fédéral de la statistique a rendu sa décision",
     "Office fédéral de la statistique"),
    # Der Punkt am Wortende ist ein SATZENDE, kein Namensteil. Er stand im
    # Zeichenvorrat, damit «St. Gallen» funktioniert — und nahm dafuer jeden
    # Schlusspunkt mit.
    ("Republik und Kanton Freiburg. Der Entscheid",
     "Republik und Kanton Freiburg"),
    ("Repubblica e Cantone Vallese. La decisione",
     "Repubblica e Cantone Vallese"),
    ("Staat und Kanton St. Gallen", "Staat und Kanton St. Gallen"),
    ("Republik und Kanton Appenzell Ausserrhoden",
     "Republik und Kanton Appenzell Ausserrhoden"),
]

# --- 2c. Firmennamen mit Bindeglied ----------------------------------------
#
# «Strub & Partner GmbH» — das Modell bricht gern am kaufmaennischen Und,
# und dahinter faengt nichts wieder an.
#
# Die NEIN-Faelle sind der eigentliche Test: ein Muster, das beliebig viele
# grossgeschriebene Woerter vor der Rechtsform zulaesst, frisst
# «Glaeubiger», «Zwischen», «Between» mit. Das Bindeglied an fester Stelle
# verhindert es.
GRENZE += [
    ("Die Strub & Partner GmbH hat geantwortet", "Strub & Partner GmbH"),
    ("Glaeubiger Strub & Partner GmbH", "Strub & Partner GmbH"),
    ("Rechnung der Müller&Sohn AG", "Müller&Sohn AG"),
    ("Contrat avec Dupont & Fils Sàrl", "Dupont & Fils Sàrl"),
    ("Beratung durch Meier und Partner AG", "Meier und Partner AG"),
]

print("\n2c. Firmenmuster greift nicht auf das Wort davor ueber")
OHNE_TREFFER = [
    "Zwischen Limmat Bau GmbH und dem Kunden",
    "Glaeubiger Alpin Treuhand AG",
    "Wir haben die Unterlagen an die AG geschickt",
    "Sehr geehrte Damen und Herren",
]
for text in OHNE_TREFFER:
    treffer = [text[h.start:h.end] for h in recognize(text) if h.tag == "ORG"]
    # Ein Behoerdenmuster darf hier greifen; das Firmenmuster nicht.
    zuviel = [t for t in treffer if "GmbH" in t or t.endswith(" AG")]
    check(not any(t.split()[0] in ("Zwischen", "Glaeubiger", "Wir", "Sehr")
                  for t in zuviel),
          f"Firmenmuster frisst das Wort davor: {zuviel} in {text!r}")
print(f"   OK   {len(OHNE_TREFFER)} Faelle ohne Uebergriff")

for text, soll in GRENZE:
    treffer = [h for h in recognize(text) if h.tag == "ORG"]
    gefunden = [text[h.start:h.end] for h in treffer]
    check(soll in gefunden,
          f"Behoerdenmuster: {soll!r} nicht sauber abgegrenzt -> {gefunden}")
    zuviel = [g for g in gefunden if g != soll and soll in g]
    check(not zuviel, f"Behoerdenmuster frisst weiter: {zuviel}")
print(f"   OK   {len(GRENZE)} Grenzfaelle sauber abgeschnitten")

for text, forbidden, why in NEGATIVE:
    found = tags(text)
    ok = forbidden not in found
    check(ok, f"{forbidden} faelschlich erkannt in {text!r} ({why})")
    print(f"   {'OK  ' if ok else 'FEHL'} {forbidden:<16} abgelehnt: {why}")

# ---------------------------------------------------------------------------
# 3. Wie stark ist eine Pruefsumme allein?
# ---------------------------------------------------------------------------

print("\n3. Falsch-Positiv-Rate der Pruefsummen auf Zufallsziffern")

rng = random.Random(4711)
N = 20000

gln_hits = sum(
    1 for _ in range(N)
    if is_valid_gln("".join(str(rng.randint(0, 9)) for _ in range(13)))
)
luhn_hits = 0
for _ in range(N):
    d = "".join(str(rng.randint(0, 9)) for _ in range(16))
    if luhn_check_digit(d[:-1]) == int(d[-1]):
        luhn_hits += 1

print(f"   EAN-13 auf 13 Zufallsziffern : {100*gln_hits/N:5.2f} %")
print(f"   Luhn auf 16 Zufallsziffern   : {100*luhn_hits/N:5.2f} %")
print("   -> Pruefsumme allein ist kein Beweis. GLN braucht deshalb einen")
print("      Anker, CREDITCARD eine echte Kartenkennung im Muster.")

check(8 < 100 * gln_hits / N < 12, "EAN-13-Trefferquote unerwartet")
check(8 < 100 * luhn_hits / N < 12, "Luhn-Trefferquote unerwartet")

# Gegenprobe: mit Kartenkennung im Muster faellt Zufall praktisch weg
random_digits = " ".join(
    "".join(str(rng.randint(0, 9)) for _ in range(16)) for _ in range(2000)
)
cc = len([s for s in recognize(random_digits) if s.tag == "CREDITCARD"])
print(f"   CREDITCARD auf 2000 Zufallszahlen mit Muster+Luhn: {cc} Treffer "
      f"({100*cc/2000:.2f} %)")

# ---------------------------------------------------------------------------
# USERNAME: Paarschreibweise — «username/password» ist ein Wortpaar, kein
# Etikett mit Wert.
# ---------------------------------------------------------------------------
print("\n9. USERNAME — Etikett gegen Paarschreibweise")

def _user(text):
    return [text[s.start:s.end] for s in recognize(text) if s.tag == "USERNAME"]

for text, erwartet in [
    ("Benutzername: a.bertschinger", ["a.bertschinger"]),
    ("Login mmueller seit gestern", ["mmueller"]),
    ("Anmeldename=p.dupont", ["p.dupont"]),
    ("Username\tk.steiner", ["k.steiner"]),
    ("Kontoname: rvonwil", ["rvonwil"]),
    # Der Befund: der Anker griff, "password" wurde zum Benutzernamen.
    ("ORA-01017: invalid username/password", []),
    # Und die Nachfolgefalle: ein Lookbehind nur gegen / verschob den Treffer
    # um ein Zeichen ("assword") — Teilmaskierung statt keiner Maskierung.
    ("nom d'utilisateur/mot de passe", []),
]:
    got = _user(text)
    check(got == erwartet, f"USERNAME {text!r} -> {got}, erwartet {erwartet}")
    print(f"   {text!r:<40} -> {got}")

# ---------------------------------------------------------------------------
# IPADDRESS: Uhrzeit ist keine IPv6. Die Kopfzeile `Date:` einer Mail darf
# nicht zu `[IP_1]` werden.
# ---------------------------------------------------------------------------
print("\n10. IPADDRESS — Uhrzeit gegen IPv6")

def _ip(text):
    return [text[s.start:s.end] for s in recognize(text) if s.tag == "IPADDRESS"]

for text, erwartet in [
    ("Verbindung zu 10.42.7.19 auf Port 1521", ["10.42.7.19"]),
    ("Server 2001:0db8:85a3:0000:0000:8a2e:0370:7334 erreichbar",
     ["2001:0db8:85a3:0000:0000:8a2e:0370:7334"]),
    ("Adresse fe80::1ff:fe23:4567:890a im Log", ["fe80::1ff:fe23:4567:890a"]),
    ("localhost ::1 antwortet", ["::1"]),
    # Der Befund und seine Geschwister:
    ("Date: Mon, 03 Aug 2026 08:12:00 +0200", []),
    ("Absturz um 14:30:59 protokolliert", []),
    ("Dauer 1:02:33 Stunden", []),
    ("Zeitraum 08:00-17:00", []),
]:
    got = _ip(text)
    check(got == erwartet, f"IPADDRESS {text!r} -> {got}, erwartet {erwartet}")
    print(f"   {text!r:<58} -> {got}")

# ---------------------------------------------------------------------------
# ORG: Behoerdennamen — Zefix ist das HANDELSregister, Behoerden stehen
# dort nicht.
# ---------------------------------------------------------------------------
print("\n11. ORG — Behoerdennamen viersprachig")

def _org(text):
    treffer = [text[s.start:s.end] for s in recognize(text) if s.tag == "ORG"]
    return max(treffer, key=len) if treffer else None

for text, erwartet in [
    ("Bundesamt für Gesundheit", "Bundesamt für Gesundheit"),
    ("Bildungs- und Kulturdepartement BKD",
     "Bildungs- und Kulturdepartement BKD"),
    ("Repubblica e Cantone Ticino", "Repubblica e Cantone Ticino"),
    ("Dipartimento delle Istituzioni", "Dipartimento delle Istituzioni"),
    ("Sezione della popolazione", "Sezione della popolazione"),
    ("Ufficio dello stato civile", "Ufficio dello stato civile"),
    ("Office des poursuites", "Office des poursuites"),
    ("Service de la population", "Service de la population"),
    ("Einwohnergemeinde", "Einwohnergemeinde"),
    ("Betreibungsamt", "Betreibungsamt"),
    # Der Ortsname gehoert NICHT dazu — er ist eine eigene CITY-Spanne.
    ("Controllo abitanti di Bern", "Controllo abitanti"),
    # Italienisch auch ohne Artikel, und mit einbuchstabigem «e»:
    ("Sezione popolazione", "Sezione popolazione"),
    ("Settore giuridico e vigilanza", "Settore giuridico e vigilanza"),
    ("Gemeindeverwaltung", "Gemeindeverwaltung"),
    # `-verwaltung` als Suffix war zu generisch:
    ("eine Schnittstelle zur Geschaeftsverwaltung oder", None),
    ("Die Vermoegensverwaltung kostet", None),
    # Falsch-Positiv-Kandidaten:
    ("Die Gesamtkosten betragen 500 Franken.", None),
    ("Der Beamte prüfte das Gesuch.", None),
    ("Er wohnt im Kanton Bern.", None),
]:
    got = _org(text)
    check(got == erwartet, f"ORG {text!r} -> {got!r}, erwartet {erwartet!r}")
    print(f"   {text!r:<54} -> {got!r}")

# ---------------------------------------------------------------------------
# Geschlossene Wertlisten aus dem Amtlichen Katalog der Merkmale (BFS).
# Verankert am Merkmalsnamen — ohne Anker traefe «ledig» in «lediglich».
# ---------------------------------------------------------------------------
print("\n12. Katalog der Merkmale — verankerte Auspraegungen")

for text, tag, erwartet in [
    ("Zivilstand: verheiratet", "MARITALSTATUS", "verheiratet"),
    ("État civil: célibataire", "MARITALSTATUS", "célibataire"),
    ("Stato civile: coniugato", "MARITALSTATUS", "coniugato"),
    ("Zivilstand: in eingetragener Partnerschaft", "MARITALSTATUS",
     "in eingetragener Partnerschaft"),
    ("Konfession: römisch-katholisch", "RELIGION", "römisch-katholisch"),
    ("Geschlecht: weiblich", "SEX", "weiblich"),
    # Formulare schreiben die Kurzform. Sicher nur durch die enge Bindung:
    ("Geschlecht: w", "SEX", "w"),
    ("Sesso: f", "SEX", "f"),
    ("Die Wohnung ist 80 m gross", "SEX", None),
    ("Siehe Anhang f und Beilage m", "SEX", None),
    ("Meldeverhältnis: Hauptwohnsitz", "RESIDENCE_STATUS", "Hauptwohnsitz"),
    # Ohne Anker darf NICHTS greifen:
    ("Die Gebuehr betraegt lediglich 50 Franken.", "MARITALSTATUS", None),
    ("Er ist ledig und wohnt in Bern.", "MARITALSTATUS", None),
]:
    treffer = [text[s.start:s.end] for s in recognize(text) if s.tag == tag]
    got = max(treffer, key=len) if treffer else None
    check(got == erwartet, f"{tag} {text!r} -> {got!r}, erwartet {erwartet!r}")
    print(f"   {text!r:<46} -> {got!r}")

print("\n13. Gegenpruefung 27.11.2026: Schreibweisen, die durchrutschten")
from core.inference import filter_text
from packs import load_pack
_P13 = load_pack("ch")
for text, tag in [
    ("IBAN: ch93 0076 2011 6238 5295 7", "IBAN"),
    ("IBAN: CH93 00762011623852957", "IBAN"),
    ("IBAN: DE89 37040044 0532013000", "IBAN"),
    ("Tel. +41 (0)44 500 12 34", "PHONE"),
    ("Tel. 0041 (0)31 500 12 34", "PHONE"),
    ("andré.brülhart@beispiel.ch", "EMAIL"),
    ("info@müller-bau.ch", "EMAIL"),
    ("Karte 3782 822463 10005", "CREDITCARD"),
    ("Diners 3056 930902 5904", "CREDITCARD"),
    ("756-9217-0769-85", "AHVN13"),
    ("Kontrollschild ZH 123 456", "PLATE"),
    ("Bürgerort: Wangen an der Aare BE", "PLACE_OF_ORIGIN"),
    ("1024 Écublens", "ZIPCODE"),
]:
    r = filter_text(text, _P13, None)
    wert = text.split(" ", 1)[1] if tag in ("IBAN",) else None
    check(any(s.tag == tag for s in r.spans), f"{tag} nicht erkannt: {text!r} -> {r.masked!r}")
    # Kein Rest: die Ziffern und Buchstaben des Werts stehen nicht mehr da.
    rest = [w for w in ("2957", "3000", "12 34", "brü", "müller", "10005", "5904", "-85", "456", "1024")
            if w in text and w in r.masked]
    check(not rest, f"{text!r}: Rest im Klartext {rest} -> {r.masked!r}")
    print(f"   {text!r:<38} -> {r.masked!r}")
# Gegenrichtung: was nicht gemeint ist, bleibt.
for text in ("Speicher 4096 MB frei", "Port 5432 TCP", "Mail an info@ ohne Domain"):
    r = filter_text(text, _P13, None)
    check(r.masked == text, f"zu viel maskiert: {text!r} -> {r.masked!r}")

print("\n14. Gegenpruefung 28.11.2026: weitere Schreibweisen")
for text, tag, rest in [
    ("Konto:\r\nCH93 0076 2011\r\n6238 5295 7\r\nBank", "IBAN", "6238"),
    ("IBAN: CH93 - 0076 - 2011 - 6238 - 5295 - 7 bitte.", "IBAN", "5295"),
    ("Numéro IDE: che-116.281.710 tva.", "UID", "281"),
    ("Referenz: 21.00000.00003.13947.14300.09017.", "QR_REFERENCE", "13947"),
    ("Referenz: 21-00000-00003-13947-14300-09017.", "QR_REFERENCE", "13947"),
    ("Kreditkarte: 4532.0151.1283.0366 gueltig.", "CREDITCARD", "1283"),
    ("Bonus 4'200.00 CHF und Zulage 350.- Fr.", "AMOUNT", "4'200"),
    ("les charges à 280 CHF.", "AMOUNT", "280"),
    ("(approx. EUR 2,600.00)", "AMOUNT", "600"),
    ("numéro RCC K1234.56", "ZSR_RCC", "1234"),
    ("jean.d'angelo@beispiel.ch", "EMAIL", "angelo"),
]:
    r = filter_text(text, _P13, None)
    check(any(s.tag == tag for s in r.spans), f"{tag} nicht erkannt: {text!r} -> {r.masked!r}")
    check(rest not in r.masked, f"{text!r}: Rest {rest!r} im Klartext -> {r.masked!r}")
    print(f"   {text[:38]!r:<42} -> {r.masked!r}")
# Seit 3.5.0: eine ausgeschriebene Menge ist keine Postleitzahl, ein Ort bleibt
# einer, auch wenn er wie ein Mass heisst (Watt ZH) oder so beginnt (Wattwil).
for text, plz in (("Produziert: 7069 Stück", False), ("Es kamen 2500 Besucher.", False),
                  ("8105 Watt", True), ("9630 Wattwil", True), ("8712 Stäfa", True)):
    r = filter_text(text, _P13, None)
    check(any(s.tag == "ZIPCODE" for s in r.spans) is plz, f"Menge oder Ort: {text!r} -> {r.masked!r}")
for text in ("Speicher 4096 MB frei", "Port 5432 TCP", "Seite 3 von 12"):
    r = filter_text(text, _P13, None)
    check(r.masked == text, f"zu viel maskiert: {text!r} -> {r.masked!r}")

print("\n15. Letzte Gegenpruefung 28.11.2026: typografische Striche, GLN gruppiert, IBAN mit / und drei Zeilen")
from packs.ch.validators.checksums import ean13 as _ean15
_gln15 = "760100000000" + str(_ean15("760100000000"))
for text, tag, rest in [
    ("AHV: 756–9217–0769–85", "AHVN13", "9217"),
    ("AHV: 756\u20119217\u20110769\u201185", "AHVN13", "9217"),
    ("Karte: 4111–1111–1111–1111", "CREDITCARD", "1111"),
    (f"GLN-Nr. {_gln15[:3]}.{_gln15[3:7]}.{_gln15[7:11]}.{_gln15[11:]}", "GLN", _gln15[3:7]),
    ("IBAN: CH93/0076/2011/6238/5295/7", "IBAN", "6238"),
    ("Konto:\nCH93 0076\n2011 6238\n5295 7", "IBAN", "6238"),
]:
    r = filter_text(text, _P13, None)
    check(any(s.tag == tag for s in r.spans), f"{tag} nicht erkannt: {text!r} -> {r.masked!r}")
    check(rest not in r.masked, f"{text!r}: Rest {rest!r} im Klartext -> {r.masked!r}")
    print(f"   {text[:38]!r:<42} -> {r.masked!r}")

print("\n16. Umbau Schritt 5: Kern und Dienst importieren keinen Pack fest")
_vor16 = len(failures)
# Gesamtanalyse G2: vier Kernmodule importierten aus `packs.ch`, ein zweiter
# Pack haette den Schweizer mitgebracht. Laenderlogik kommt ueber
# `packs.load_pack()` und den Adapter (`get_validators`, `get_generators`,
# `PACK_DIR`, `NAME`); international Gueltiges liegt im Kern.
import re as _re16
from pathlib import Path as _P16
_w16 = _P16(__file__).resolve().parent.parent
_fest16 = _re16.compile(r"^\s*(from|import)\s+packs\.[a-z]+\b|[\"']packs[\"']\s*/\s*[\"'][a-z]+[\"']", _re16.M)
for _d16 in sorted([*(_w16 / "core").rglob("*.py"), *(_w16 / "app").glob("*.py")]):
    _t16 = _d16.read_text(encoding="utf-8")
    for _m16 in _fest16.finditer(_t16):
        check(False, f"{_d16.relative_to(_w16)}: fester Pack-Bezug {_m16.group(0).strip()!r}")
# Schweizer Kennungen beim Namen gehoeren in den Pack (taxonomy.yaml:
# `schwere`, `kennung`, `weiterverfolgen`), nicht als Liste in den Kern.
_ch16 = ("AHVN13", "UID", "GLN", "EGID", "EWID", "ZSR_RCC", "CANTON",
         "HEALTHCARE_ORG", "MUNICIPALITY_ID", "PERMIT_TYPE", "RESIDENCE_STATUS",
         "QR_REFERENCE", "INSURANCE_CARD", "SOCIAL_INSURANCE", "PATIENT_ID",
         "CASE_ID", "IDDOC")
_lit16 = _re16.compile(r"[\"'](" + "|".join(_ch16) + r")[\"']")
for _d16 in sorted([*(_w16 / "core").rglob("*.py"), *(_w16 / "app").glob("*.py")]):
    for _m16 in _lit16.finditer(_d16.read_text(encoding="utf-8")):
        check(False, f"{_d16.relative_to(_w16)}: Schweizer Tag {_m16.group(1)} im Code statt im Pack")
import packs as _packs16
_tags16 = {_t.tag: _t for _t in _packs16.load_pack("ch").get_tags()}
check(_tags16["AHVN13"].schwere == "direkt" and _tags16["CASE_ID"].kennung
      and _tags16["FULLNAME"].weiterverfolgen == "teile" and _tags16["STREET"].weiterverfolgen == "wert",
      "taxonomy.yaml traegt schwere/kennung/weiterverfolgen nicht wie vorher die Listen im Kern")
check(not _packs16.load_pack("ch").validate(), "validate() meldet Befunde")
_ad16 = _packs16.load_pack("ch")
check(_ad16.NAME == "ch" and _ad16.PACK_DIR.name == "ch", "Adapter ohne NAME/PACK_DIR")
check({"AHVN13", "IBAN"} <= set(_ad16.get_validators()), "Adapter liefert die Pruefsummen nicht")
from core.pruefsummen import is_valid_iban as _iban16
check(_iban16("DE89 3704 0044 0532 0130 00", countries=()) and not _iban16("DE89 3704 0044 0532 0130 01", countries=()),
      "IBAN-Pruefung im Kern falsch")
if len(failures) == _vor16:
    print("   OK   kein fester Pack-Bezug in core/ und app/, Adapter vollstaendig")

print("17. Datum und Zeit auf Plakaten (seit 3.5.0)")
_vor17 = len(failures)
for _t17, _soll17 in (
        ("ENGELBERG, 5. – 8. MÄRZ 26", {"5. – 8. MÄRZ 26"}), ("vom 5. bis 8. März 2027", {"5. bis 8. März 2027", "8. März 2027"}),
        ("DO — 5.MÄRZ", {"DO", "5.MÄRZ"}), ("Sa, 7. März, ab 17 Uhr", {"Sa", "7. März"}),
        ("du 5 au 8 mars 2027", {"5 au 8 mars 2027", "8 mars 2027"}), ("5.–8. März 19 Uhr", {"5.–8. März"}),
        ("Bundesgesetz vom 19.Juni 1992", set()), ("2-3 may apply", set()), ("am 1. August wird gefeiert", set()),
        ("Er war so 3 Meter weg", set()), ("Seite 5 - 8", set())):
    check(set(values(_t17, "DATE")) == _soll17, f"{_t17!r}: {values(_t17, 'DATE')}")
for _t17, _soll17 in (("10 - 21 Uhr", ["10"]), ("9 - 16 Uhr", ["9"]), ("08:30–12 Uhr", ["08:30"]), ("10 - 21 Stück", [])):
    check(values(_t17, "TIME") == _soll17, f"{_t17!r}: {values(_t17, 'TIME')}")
if len(failures) == _vor17:
    print("   OK   Zeitraum, Monat ohne Leerraum, Wochentag; Gesetz und Zahlen bleiben")

print("18. Tabellen: keine Nummer ueber zwei Spalten, keine mitten in einer Zahl (seit 3.5.0)")
_vor18 = len(failures)
for _tag18, _t18, _soll18 in (
        ("PHONE", "1970.0\t3303498.22", []), ("PHONE", "7064398.0353", []), ("PHONE", "2220.096 842 28 70", []),
        ("PHONE", "Tel.\t079 555 12 34\t12", ["079 555 12 34"]), ("PHONE", "+41 (0)44 500 12 34", ["+41 (0)44 500 12 34"]),
        ("PHONE", "0445001234/0795551234", ["0445001234", "0795551234"]), ("PHONE", "079\n555 12 34", ["079\n555 12 34"]),
        ("PLATE", "Oberried FR\t0.02", []), ("PLATE", "Studen BE\t77", []), ("PLATE", "FR 12.50", []),
        ("PLATE", "Wagen FR 123456, ZH·12", ["FR 123456", "ZH·12"]), ("PLATE", "Halter: ZH 12.", ["ZH 12"]),
        ("ZIPCODE", "4646324.5496\tHabibija", []), ("ZIPCODE", "5496\tWürenlos", ["5496"])):
    check(values(_t18, _tag18) == _soll18, f"{_tag18} {_t18!r}: {values(_t18, _tag18)}")
if len(failures) == _vor18:
    print("   OK   Telefon, Autonummer und PLZ bleiben in ihrer Spalte")

print("19. Name in einem sozialen Netz (seit 3.5.0)")
_vor19 = len(failures)
for _t19, _soll19 in (
        ("Ablage unter Skype: renate.zumsteg suchen", ["renate.zumsteg"]), ("Instagram reto_92.", ["reto_92"]),
        ("Threema: @zumsteg.r", ["zumsteg.r"]), ("Instagram: Neue Bilder", []), ("Facebook und Twitter-Konto", []),
        ("Skype ist langsam, Version 8.1", []), ("auf Facebook z.B. gestern", [])):
    check(values(_t19, "USERNAME") == _soll19, f"{_t19!r}: {values(_t19, 'USERNAME')}")
if len(failures) == _vor19:
    print("   OK   Benutzername gefunden, gewoehnliche Woerter bleiben")

print()
if failures:
    print(f"FEHLGESCHLAGEN — {len(failures)} Problem(e):")
    for f in failures:
        print(f"  - {f}")
    raise SystemExit(1)
print("Alle Pruefungen bestanden.")
