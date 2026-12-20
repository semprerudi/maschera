"""Presidio, GLiNER und OpenAI Privacy Filter auf den Testsaetzen; Auswertung.

    python fremde.py laufen <satz> presidio|gliner|opf   # Vorhersagen
    python fremde.py auswerten <satz>                     # Tabelle

<satz> ist wiki, frei oder synthetisch; zuerst `saetze.py <satz>`. Laeuft in
einer eigenen Umgebung mit den fremden Werkzeugen (Fassungen im README dieses
Ordners), nicht in der von MASCHERA. Die Auswertung braucht nur Python.

Regel fuer alle gleich und ohne Ruecksicht auf die Bezeichnung: ein
Personendatum ist GESCHUETZT, wenn jedes Zeichen ausser Leerraum in einer
vorhergesagten Spanne liegt; sonst ist es ein LECK. Sichtbare Zeichen: Anteil
der Zeichen von Kern und Organisationen, die lesbar bleiben. Uebermaskierung:
Anteil der maskierten Zeichen, die weder in einem Personendatum noch in der
Zone «darf» liegen.
"""
from __future__ import annotations

import json
import sys
import time
from collections import defaultdict
from pathlib import Path

# Arbeitsordner, nicht verfolgt (wie die Modelle unter runs/)
AUS = Path(__file__).resolve().parent.parent.parent / "runs" / "vergleich"

GRUPPEN = {
    "Namen": {"FULLNAME", "GIVENNAME"},
    "Organisationen": {"ORG", "HEALTHCARE_ORG"},
    "Adresse": {"STREET", "BUILDINGNUM", "ZIPCODE", "CITY"},
    "Datum": {"DATE"},
    "E-Mail": {"EMAIL"},
    "Telefon": {"PHONE"},
    "AHV-Nummer": {"AHVN13"},
    "IBAN": {"IBAN"},
    "Fall-, Patienten-, Policennr.": {"CASE_ID", "PATIENT_ID", "INSURANCE_POLICY"},
}
KERN = ["Namen", "Adresse", "Datum", "E-Mail", "Telefon", "AHV-Nummer", "IBAN"]
SYSTEME = (("presidio", "Presidio"), ("gliner", "GLiNER PII"),
           ("opf", "OpenAI Privacy Filter"))


def stuecke(text: str, groesse: int) -> list[tuple[int, str]]:
    """Text in Stuecke an Zeilengrenzen, je mit Versatz (GLiNER sieht wenig)."""
    aus, start = [], 0
    while start < len(text):
        ende = min(len(text), start + groesse)
        if ende < len(text):
            nl = text.rfind("\n", start + groesse // 2, ende)
            if nl == -1:
                nl = text.rfind(" ", start + groesse // 2, ende)
            if nl != -1:
                ende = nl + 1
        aus.append((start, text[start:ende]))
        start = ende
    return aus


def presidio():
    from presidio_analyzer import AnalyzerEngine, RecognizerRegistry
    from presidio_analyzer.nlp_engine import NlpEngineProvider
    sprachen = ["de", "fr", "it", "en"]
    nlp = NlpEngineProvider(nlp_configuration={
        "nlp_engine_name": "spacy",
        "models": [{"lang_code": s, "model_name": f"{s}_core_{'web' if s == 'en' else 'news'}_lg"}
                   for s in sprachen]}).create_engine()
    reg = RecognizerRegistry(supported_languages=sprachen)
    reg.load_predefined_recognizers(languages=sprachen, nlp_engine=nlp)
    eng = AnalyzerEngine(nlp_engine=nlp, registry=reg, supported_languages=sprachen)

    def f(d):
        return [(r.start, r.end, r.entity_type)
                for r in eng.analyze(text=d["text"], language=d["lang"])]
    return f


GLINER_LABELS = ["person", "organization", "address", "street address", "city",
                 "postal code", "date", "date of birth", "email", "phone number",
                 "iban", "bank account number", "social security number",
                 "identity card number", "passport number", "health insurance number",
                 "medical record number", "insurance number", "username", "ip address",
                 "credit card number", "url", "nationality", "religion"]


def gliner():
    from gliner import GLiNER
    m = GLiNER.from_pretrained("urchade/gliner_multi_pii-v1")

    def f(d):
        aus = []
        for v, t in stuecke(d["text"], 1000):
            for e in m.predict_entities(t, GLINER_LABELS, threshold=0.5):
                aus.append((v + e["start"], v + e["end"], e["label"]))
        return aus
    return f


def opf():
    """Offizielle Bibliothek von OpenAI (github.com/openai/privacy-filter) mit
    ihrem Viterbi-Decoder und der mitgelieferten Kalibrierung, ganzes Dokument."""
    from huggingface_hub import snapshot_download
    from opf import OPF
    ck = Path(snapshot_download("openai/privacy-filter")) / "original"
    o = OPF(model=str(ck), device="cpu")

    def f(d):
        r = o.redact(d["text"])
        return [(sp.start, sp.end, sp.label) for sp in r.detected_spans]
    return f


def lade(satz: str) -> list[dict]:
    p = AUS / f"{satz}.json"
    if not p.is_file():
        raise SystemExit(f"{p} fehlt: zuerst saetze.py {satz}")
    return json.loads(p.read_text(encoding="utf-8"))


def laufen(satz: str, name: str) -> None:
    testsatz = lade(satz)
    f = {"presidio": presidio, "gliner": gliner, "opf": opf}[name]()
    aus, t0 = [], time.time()
    for i, d in enumerate(testsatz, 1):
        aus.append([{"start": a, "end": b, "tag": t} for a, b, t in f(d)])
        if i % 25 == 0:
            print(f"{name} {i}/{len(testsatz)} {time.time() - t0:.0f}s", flush=True)
    (AUS / f"ergebnis_{satz}_{name}.json").write_text(json.dumps(
        {"sekunden": time.time() - t0, "spannen": aus}))
    print("ok", name, f"{time.time() - t0:.0f}s")


def bewerten(testsatz: list[dict], vorhersagen: list[list[dict]]):
    je = defaultdict(lambda: [0, 0])   # gruppe -> [gold, leck]
    zeichen = [0, 0]                   # Kern und Org: [Zeichen, sichtbar]
    sprache = defaultdict(lambda: [0, 0])
    maskiert = daneben = 0
    for d, vor in zip(testsatz, vorhersagen, strict=True):
        text = d["text"]
        bedeckt = bytearray(len(text))
        for s in vor:
            for k in range(max(0, s["start"]), min(len(text), s["end"])):
                bedeckt[k] = 1
        gold = bytearray(len(text))
        for g in d.get("neutral", []):   # darf, muss nicht
            for k in range(g["start"], g["end"]):
                gold[k] = 1
        for g in d["gold"]:
            for k in range(g["start"], g["end"]):
                gold[k] = 1
            leck = any(not bedeckt[k] for k in range(g["start"], g["end"])
                       if not text[k].isspace())
            for name, tags in GRUPPEN.items():
                if g["tag"] in tags:
                    je[name][0] += 1
                    je[name][1] += leck
            je["alle 47 Arten"][0] += 1
            je["alle 47 Arten"][1] += leck
            if any(g["tag"] in GRUPPEN[n] for n in [*KERN, "Organisationen"]):
                for k in range(g["start"], g["end"]):
                    if not text[k].isspace():
                        zeichen[0] += 1
                        zeichen[1] += not bedeckt[k]
            if any(g["tag"] in GRUPPEN[n] for n in KERN):
                je["Kern"][0] += 1
                je["Kern"][1] += leck
                sprache[d["lang"]][0] += 1
                sprache[d["lang"]][1] += leck
        for k in range(len(text)):
            if bedeckt[k] and not text[k].isspace():
                maskiert += 1
                daneben += not gold[k]
    return (je, sprache, (daneben / maskiert if maskiert else 0.0),
            zeichen[1] / max(zeichen[0], 1))


def auswerten(satz: str) -> None:
    testsatz = lade(satz)
    systeme = {"MASCHERA": ([d["maschera"] for d in testsatz], None)}
    for n, titel in SYSTEME:
        p = AUS / f"ergebnis_{satz}_{n}.json"
        if p.is_file():
            e = json.loads(p.read_text())
            systeme[titel] = (e["spannen"], e["sekunden"])
    erg = {n: bewerten(testsatz, v) for n, (v, _) in systeme.items()}
    print(f"{'Leckrate (Anteil ungeschuetzt)':<32}" + "".join(f"{n[:22]:>24}" for n in systeme))
    for z in ["Kern", *GRUPPEN, "alle 47 Arten"]:
        gold = erg["MASCHERA"][0][z][0]
        r = f"{z + f' ({gold})':<32}"
        for n in systeme:
            g, leck = erg[n][0][z]
            r += f"{100 * leck / g:>23.1f}%" if g else f"{'':>24}"
        print(r)
    print()
    for s in ("de", "fr", "it", "en"):
        r = f"{'Kern, ' + s:<32}"
        for n in systeme:
            g, leck = erg[n][1][s]
            r += f"{100 * leck / g:>23.1f}%" if g else f"{'':>24}"
        print(r)
    print()
    for titel, stelle in (("Sichtbare Zeichen (Kern+Org)", 3), ("Uebermaskierung (Zeichen)", 2)):
        print(f"{titel:<32}" + "".join(f"{100 * erg[n][stelle]:>23.1f}%" for n in systeme))
    print(f"{'Laufzeit (CPU)':<32}" + "".join(
        f"{(f'{sek:.0f} s' if sek else '-'):>24}" for _, (_, sek) in systeme.items()))


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "laufen":
        laufen(sys.argv[2], sys.argv[3])
    elif len(sys.argv) == 3 and sys.argv[1] == "auswerten":
        auswerten(sys.argv[2])
    else:
        raise SystemExit(__doc__)
