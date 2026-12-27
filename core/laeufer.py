"""Das Modell laufen lassen: Text hinein, Spannen mit Wahrscheinlichkeit heraus.

`OnnxScorer` rechnet beim Anwender (onnxruntime, tokenizers), `TorchScorer` im
Training und in der Messung. Beide gehen denselben Weg durch den Text
(`_Laeufer`). Was danach mit den Spannen geschieht, steht in `core/inference.py`.
"""

from __future__ import annotations

import json
from bisect import bisect_left, bisect_right
from dataclasses import dataclass, replace
from itertools import accumulate
from pathlib import Path
from typing import TYPE_CHECKING, Any, Protocol

from core.rechenwerk import Rechenwerk
from core.woerter import Woerter, woerter
from packs import load_pack

if TYPE_CHECKING:
    from packs import Pack


ORTE = frozenset({"CITY"})


@dataclass(frozen=True)
class Scored:
    tag: str
    start: int
    end: int
    score: float
    # Das groesste Gewicht, das das Modell in der Spanne auf einen Personennamen
    # legte, auch wenn eine andere Art gewann (`namen_im_klartext`).
    person: float = 0.0
    # Ebenso fuer einen Ort (seit 3.1.0): «lebt in Aarau, E-Mail …» las das
    # Modell als Firma.
    ort: float = 0.0


def zeilenschnitte(text: str, offsets: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """Wo eine Tabelle zwischen zwei Zeilen geschnitten werden darf: je Stelle
    das erste Token der Zeile und das erste der Zeile davor.

    Eine Tabellenzeile traegt einen Tabulator (`core/dokumente/`: Excel, CSV,
    Tabellen in Word und PowerPoint). Sie steht fuer sich, in Excel sogar mit
    der Spalte vor jedem Wert; Fliesstext tut das nicht.
    """
    if "\t" not in text:
        return []
    anfaenge = [a for a, _ in offsets]
    schnitte: list[tuple[int, int]] = []
    ort, davor = 0, None                # davor: erstes Token der Tabellenzeile davor
    for zeile in text.splitlines(keepends=True):
        token = bisect_left(anfaenge, ort)
        ort += len(zeile)
        tabelle = "\t" in zeile
        if tabelle and davor is not None and davor < token < len(offsets):
            schnitte.append((token, davor))
        davor = token if tabelle else None
    return schnitte


def fensterplan(token: int, nutz: int, step: int,
                schnitte: list[tuple[int, int]] | None = None) -> list[tuple[int, int]]:
    """Anfang und Ende jedes Fensters, bevor gerechnet wird.

    Die Laenge des Plans traegt den Fortschrittsbalken: etwas Gemessenes und
    keine Schaetzung.

    Fliesstext ueberlappt um `nutz - step`, damit ein Wert an der Schnittkante
    in einem der beiden Fenster ganz steht. In einer Tabelle endet das Fenster
    zwischen zwei Zeilen, und das naechste beginnt mit der letzten Zeile davor
    (seit 3.5.0): kein Wert wird zerschnitten, und eine lange Liste braucht ein
    Fuenftel weniger Rechnung.
    """
    plan: list[tuple[int, int]] = []
    schnitte = schnitte or []
    enden = [s for s, _ in schnitte]
    begin = 0
    while True:
        ende = min(begin + nutz, token)
        weiter = begin + step
        if ende < token:
            i = bisect_right(enden, ende) - 1
            # Nur, wenn es weiter kommt als die feste Ueberlappung.
            if i >= 0 and schnitte[i][1] > weiter:
                ende, weiter = schnitte[i]
        plan.append((begin, ende))
        if ende >= token:
            return plan
        begin = weiter


def kopf_paesse(logits: Any, kopf_alt: int | None) -> list[tuple[Any, Any]]:
    """Tokenentscheide aus den Logits: (Label-Index, Vertrauen) je Pass.

    Ein Pass: Softmax ueber alle Labels, wie bisher.

    Zwei Paesse, wenn das Modell `kopf_alt` traegt (seit 25.11.2026): die
    ersten `kopf_alt` Labels sind der Kopf eines aelteren Modells, die
    uebrigen wurden angehaengt (`train.py --start-von --nur-kopf`).
      Pass alt: Softmax NUR ueber die alten Labels. Die alten Tags entscheiden
                damit genau wie das Ausgangsmodell, Wert fuer Wert; die neuen
                Labels koennen ihnen keine Wahrscheinlichkeit wegnehmen.
      Pass neu: Softmax ueber «O» und die neuen Labels. Die neuen Tags
                kommen zusaetzlich dazu, sie ersetzen nichts.
    Anlass: in EINER Softmax senkten JOBTITLE und FAMILYROLE die
    Wahrscheinlichkeit alter Labels unter ihre Schwelle, und Lecks
    verschoben sich (ch-v67k, Schwelle 0.6: drei Lecks mehr).

    `logits` ist ein numpy-Feld (Token x Labels). Rueckgabe: Liste von
    (beste Indizes im vollen Labelraum, Vertrauen) als numpy-Felder.
    """
    import numpy as np

    def softmax(x: Any) -> Any:
        e = np.exp(x - x.max(axis=-1, keepdims=True))
        return e / e.sum(axis=-1, keepdims=True)

    zeilen = np.arange(logits.shape[0])
    n = logits.shape[-1]
    if not kopf_alt or kopf_alt >= n:
        p = softmax(logits)
        b = p.argmax(axis=-1)
        return [(b, p[zeilen, b])]
    alt = softmax(logits[:, :kopf_alt])
    b_alt = alt.argmax(axis=-1)
    idx = np.array([0] + list(range(kopf_alt, n)))
    neu = softmax(logits[:, idx])
    b_neu = neu.argmax(axis=-1)
    return [(b_alt, alt[zeilen, b_alt]), (idx[b_neu], neu[zeilen, b_neu])]


def artgewicht(logits: Any, labels: list[str], kopf_alt: int | None, tags: frozenset[str]) -> Any:
    """Je Token die Wahrscheinlichkeit, dass es zu einer dieser Arten gehoert,
    gerechnet wie der erste Pass in `kopf_paesse`."""
    import numpy as np
    n = min(kopf_alt or logits.shape[-1], logits.shape[-1])
    x = logits[:, :n]
    e = np.exp(x - x.max(axis=-1, keepdims=True))
    spalten = [i for i, l in enumerate(labels[:n]) if l[2:] in tags]
    return e[:, spalten].sum(axis=-1) / e.sum(axis=-1)


def spannen_aus_paessen(paesse: list[dict[tuple[int, int], tuple[str, float]]], text: str, listen: Woerter,
                        person: dict[tuple[int, int], float] | None = None,
                        ort: dict[tuple[int, int], float] | None = None) -> list["Scored"]:
    """Je Pass die Tokenlabels zu Spannen machen und alles zusammenlegen.

    `paesse` ist je Pass ein dict (Offset -> (Label, Vertrauen)). Das
    Vertrauen einer Spanne ist das kleinste der Token, die sie ueberschneiden
    (Begruendung bei den Laeufern). Beide Laeufer rufen dies auf: zwei
    Laeufer, ein Verhalten.
    """
    from core.alignment import decode
    spannen: list[Scored] = []
    for results in paesse:
        geordnet = sorted(results.items())
        off = [k for k, _ in geordnet]
        lab = [v[0] for _, v in geordnet]
        # Suchen statt alle Token je Spanne durchgehen: eine Tabelle mit 3000
        # Zeilen brauchte 82 Sekunden, vier Fuenftel davon hier (seit 3.5.0).
        anfaenge = [k[0] for k in off]
        weiteste = list(accumulate((k[1] for k in off), max))
        for span in decode(off, lab, text):
            stellen = [k for k in off[bisect_right(weiteste, span.start):
                                      bisect_left(anfaenge, span.end)] if span.start < k[1]]
            spannen.append(Scored(
                span.tag, span.start, span.end,
                min((results[k][1] for k in stellen), default=0.0),
                max((person.get(k, 0.0) for k in stellen), default=0.0) if person else 0.0,
                max((ort.get(k, 0.0) for k in stellen), default=0.0) if ort else 0.0))
    return _rand_saeubern(_zusammenfuegen(spannen, text, listen), text, listen)

# Zeichen, die an den Rand einer Berufs- oder Familienspanne nicht gehoeren
# (Feedback Test 2, 25.11.2026: «(EGBA)», «-/UID» als JOBTITLE). Der Punkt
# am Ende bleibt: «avv.», «Dr.», «Stv.» sind Abkuerzungen.
_RAND_VORN = "([{-/–—«‹\"'„“,;:"

_RAND_HINTEN = ")]}-/–—»›\"'“”,;:"


def _rand_saeubern(spannen: list["Scored"], text: str, listen: Woerter) -> list["Scored"]:
    """Nur fuer die Tags des zweiten Kopfs: Satzzeichen am Rand abschneiden.

    Eine schliessende Klammer bleibt, wenn die Spanne ihre oeffnende traegt
    («Leiter (a. i.)»). Bleibt weniger als zwei Zeichen oder kein Buchstabe,
    faellt die Spanne weg. Die alten Tags bleiben unberuehrt: dort entscheidet
    weiter allein das Modell, wie vor dem zweiten Kopf.
    """
    aus: list[Scored] = []
    for sp in spannen:
        if sp.tag not in listen.tags_nachrang:
            aus.append(sp)
            continue
        a, b = sp.start, sp.end
        while a < b and (text[a] in _RAND_VORN or text[a].isspace()):
            a += 1
        while a < b and (text[b - 1] in _RAND_HINTEN or text[b - 1].isspace()):
            if text[b - 1] == ")" and "(" in text[a:b - 1]:
                break
            b -= 1
        wert = text[a:b]
        if len(wert) < 2 or not any(c.isalpha() for c in wert):
            continue
        aus.append(sp if (a, b) == (sp.start, sp.end)
                   else replace(sp, start=a, end=b))
    return aus


def _zusammenfuegen(spannen: list["Scored"], text: str, listen: Woerter) -> list["Scored"]:
    aus: list[Scored] = []
    for sp in sorted(spannen, key=lambda x: (x.start, x.end)):
        vor = aus[-1] if aus else None
        if (vor is not None and sp.tag == vor.tag
                and sp.tag in listen.tags_zusammenhaengend and vor.end <= sp.start
                and text[vor.end:sp.start].strip(" -\t") == ""
                and "\n" not in text[vor.end:sp.start]):
            aus[-1] = Scored(vor.tag, vor.start, sp.end,
                             min(vor.score, sp.score), max(vor.person, sp.person), max(vor.ort, sp.ort))
        else:
            aus.append(sp)
    return aus


class Scorer(Protocol):
    """Alles, was Zeichenspannen mit Wahrscheinlichkeit liefert."""

    def score(self, text: str) -> list[Scored]: ...


# ---------------------------------------------------------------------------
# Die Laeufer: ein Weg durch den Text, zwei Rechenwerke
# ---------------------------------------------------------------------------
class _Laeufer:
    """Der Weg durch einen Text: tokenisieren, in Fenster schneiden, rechnen,
    zusammenlegen. `OnnxScorer` und `TorchScorer` liefern nur Token und Logits.

    Bis 3.0.0 stand diese Schleife in beiden. Dreimal lief der eine Weg anders
    als der andere (Fensterung, Sondertoken, Abschneidung), und jedes Mal war
    der gemessene nicht der ausgelieferte."""

    labels: list[str]
    kopf_alt: int | None
    max_length: int
    stride: int
    cls_id: int | None
    sep_id: int | None
    _listen: Woerter | None = None

    @property
    def listen(self) -> Woerter:
        """Die Wortlisten des Packs, gegen das der Vertrag geprueft wurde."""
        if self._listen is None:
            self._listen = woerter(load_pack())
        return self._listen

    def _kodiere(self, text: str) -> tuple[list[int], list[tuple[int, int]]]:
        """Token und ihre Stellen im Text, OHNE Sondertoken: die haben keine
        Stelle im Dokument."""
        raise NotImplementedError

    def _logits(self, ids: list[int | None]) -> Any:
        """Die Ausgabe des Modells fuer ein Fenster (Token x Labels, numpy)."""
        raise NotImplementedError

    def score(self, text: str) -> list[Scored]:
        ids, offsets = self._kodiere(text)
        # Lange Dokumente in ueberlappende Fenster schneiden: ohne sie saehe
        # das Modell alles ab Token 512 nie, und am Ende stehen die
        # Signaturbloecke. Die Ueberlappung verhindert, dass ein Wert an der
        # Schnittkante zerfaellt.
        paesse: list[dict[tuple[int, int], tuple[str, float]]] = []
        person: dict[tuple[int, int], float] = {}
        ort: dict[tuple[int, int], float] = {}
        nutz = self.max_length - 2          # Platz fuer Anfangs- und Endtoken
        step = max(1, nutz - self.stride)
        # Der Plan steht VOR der Rechnung fest; darauf beruht der
        # Balken der Oberflaeche. `melde` bleibt None, wenn niemand zusieht.
        plan = fensterplan(len(ids), nutz, step, zeilenschnitte(text, offsets))
        melde = getattr(self, "melde", None)
        for nr, (begin, ende) in enumerate(plan, start=1):
            if melde is not None:
                melde(nr, len(plan))
            stueck = list(ids[begin:ende])
            if not stueck:
                break
            stellen = offsets[begin:ende]
            # Sondertoken JE FENSTER, wie im Training. Einmal um den ganzen
            # Text gesetzt, bekaeme jedes mittlere Fenster eine Eingabeform,
            # die das Modell nie gesehen hat, und das kostet Lecks. Die Logits
            # sind deshalb um eins verschoben.
            logits = self._logits([self.cls_id] + stueck + [self.sep_id])
            for ziel, tags in ((person, self.listen.tags_namen), (ort, ORTE)):
                gewicht = artgewicht(logits, self.labels, self.kopf_alt, tags)[1:-1]
                for stelle, p in zip(stellen, gewicht, strict=True):
                    ziel[stelle] = max(ziel.get(stelle, 0.0), float(p))
            for k, (best, conf) in enumerate(kopf_paesse(logits, self.kopf_alt)):
                if len(paesse) <= k:
                    paesse.append({})
                results = paesse[k]
                for i, (a, b) in enumerate(stellen):
                    if b <= a:
                        continue
                    p = float(conf[i + 1])
                    # Bei Ueberlappung gewinnt die sicherere Vorhersage.
                    prev = results.get((a, b))
                    if prev is None or p > prev[1]:
                        results[(a, b)] = (self.labels[int(best[i + 1])], p)
        # Vertrauen aus allen Token, die sich mit der Spanne UEBERSCHNEIDEN,
        # nicht nur aus den ganz enthaltenen: SentencePiece haengt das fuehrende
        # Leerzeichen an das Token, sein Anfang liegt also VOR dem Wort. Bei
        # einem Wert aus genau einem Token faende man sonst keines, und die
        # Schwelle wuerfe ihn weg.
        return spannen_aus_paessen(paesse, text, self.listen, person, ort)


# ---------------------------------------------------------------------------
# ONNX-Läufer. Braucht beim Anwender NUR onnxruntime + tokenizers, kein torch.
# ---------------------------------------------------------------------------
class OnnxScorer(_Laeufer):
    """Modell aus einem exportierten ONNX-Verzeichnis.

    Absichtlich getrennt von der Zusammenführung: `merge` und `filter_text`
    bleiben ohne Modell testbar, und der Anwender installiert kein torch.

        pip install onnxruntime tokenizers      # ~60 MB statt ~2 GB
    """

    def __init__(self, model_dir: str | Path, max_length: int = 512, stride: int = 128,
                 datei: str = "model.onnx") -> None:
        # `datei` nur fuer `build_release.py --verify`, das die fp32- und
        # die int8-Fassung im selben Verzeichnis gegeneinander laufen
        # laesst. Der Anwender laesst die Vorgabe stehen.
        import json

        import numpy as np
        import onnxruntime as ort
        from tokenizers import Tokenizer
        # Telemetrie aus, auch unter Windows (ETW); siehe app/serve.py.
        ort.disable_telemetry_events()

        self.np = np
        path = Path(model_dir)
        meta = json.loads((path / "pack.json").read_text(encoding="utf-8"))
        self.labels = meta["labels"]
        self.label_hash = meta["label_hash"]
        self.kopf_alt = meta.get("kopf_alt")
        self.tokenizer = Tokenizer.from_file(str(path / "tokenizer.json"))

        # Die wichtigste Zeile in dieser Klasse.
        #
        # `tokenizer.json` traegt aus dem Training `truncation: {max_length: 512}`.
        # Ohne dieses Abschalten schneidet `encode()` den Text auf 512 Token ab,
        # BEVOR die Fensterschleife anfaengt — die Schleife waere toter Code, und
        # alles nach Token 512 saehe das Modell nie. Am Ende eines Dokuments stehen
        # die Signaturbloecke: Name, Firma, Strasse, Ort.
        #
        #     14 000 Zeichen, abgeschnitten      ->  512 Token
        #     14 000 Zeichen, ohne Abschneidung  -> 3603 Token
        #
        # Kurze Testdokumente koennen diesen Fehler strukturell nicht sehen.
        # `tests/test_langes_dokument.py` stellt den Fall deshalb selbst her.
        self.tokenizer.no_truncation()

        # Sondertoken JE FENSTER, nicht einmal fuer den ganzen Text.
        #
        # `encode()` setzt das Anfangs- und das Endtoken um den GANZEN Text. Wird
        # danach in Fenster geschnitten, bekommt nur das erste Fenster ein
        # Anfangs- und nur das letzte ein Endtoken — jedes Fenster dazwischen
        # erhielte eine Eingabeform, die das Modell im Training nie gesehen hat,
        # und das kostet Lecks.
        #
        # Deshalb: Offsets OHNE Sondertoken holen und beide je Fenster selbst
        # setzen — genau wie `TorchScorer`.
        #
        # Die Namen stehen in `tokenizer_config.json` und werden nicht geraten.
        # mmBERT benutzt den Gemma-2-Tokenizer: die Sondertoken heissen `<bos>`
        # und `<eos>`, nicht `[CLS]`/`[SEP]`. `AutoTokenizer` liest dieselben zwei
        # Felder, deshalb stimmt der Torch-Weg mit diesem hier ueberein.
        tconf = json.loads(
            (path / "tokenizer_config.json").read_text(encoding="utf-8"))
        cls_name = tconf.get("cls_token") or tconf.get("bos_token")
        sep_name = tconf.get("sep_token") or tconf.get("eos_token")
        self.cls_id = (self.tokenizer.token_to_id(cls_name)
                       if cls_name else None)
        self.sep_id = (self.tokenizer.token_to_id(sep_name)
                       if sep_name else None)
        if self.cls_id is None or self.sep_id is None:
            raise SystemExit(
                "ABBRUCH: Tokenizer ohne Anfangs- und Endtoken.\n"
                f"  cls/bos: {cls_name!r} -> {self.cls_id}\n"
                f"  sep/eos: {sep_name!r} -> {self.sep_id}\n"
                "  Das Modell wurde mit beiden trainiert. Ohne sie ist\n"
                "  jede Vorhersage auf einer fremden Eingabeform.")
        # Grafikkarte, wenn sie da ist und dasselbe rechnet, sonst Prozessor.
        self.session = Rechenwerk(ort, np, str(path / datei), self.cls_id, self.sep_id,
                                  self.tokenizer.get_vocab_size())
        self.max_length = max_length
        self.stride = stride

    def check_contract(self, pack: Pack) -> None:
        """Labelvertrag gegen den Pack prüfen. Ohne das mappt ein alter
        Checkpoint still auf falsche Labels."""
        self._listen = woerter(pack)
        if self.label_hash != pack.get_label_hash():
            raise SystemExit(
                "ABBRUCH: Labelvertrag des Modells passt nicht zum Pack.\n"
                f"  Modell: {self.label_hash}\n"
                f"  Pack:   {pack.get_label_hash()}"
            )

    def _kodiere(self, text: str) -> tuple[list[int], list[tuple[int, int]]]:
        enc = self.tokenizer.encode(text, add_special_tokens=False)
        return enc.ids, enc.offsets

    def _logits(self, ids: list[int | None]) -> Any:
        arr = self.np.array([ids], dtype=self.np.int64)
        return self.session.run(
            None, {"input_ids": arr, "attention_mask": self.np.ones_like(arr)})[0][0]


# ---------------------------------------------------------------------------
# Der torch-Laeufer: fuer Training, Messung und den Vergleich mit ONNX; die
# Pakete liefern seit 3.0.0 ONNX aus (EN-039). Seit 2.7.0 hier und nicht mehr
# in `tools/evaluate_model.py`; torch und transformers laedt erst `__init__`.
# ---------------------------------------------------------------------------
class TorchScorer(_Laeufer):
    """Modell aus einem Trainingsordner. Braucht torch nur hier."""

    def __init__(self, model_dir: str, max_length: int = 512,
                 stride: int = 128) -> None:
        import torch
        from transformers import AutoModelForTokenClassification, AutoTokenizer

        self.torch = torch
        path = Path(model_dir)
        self.tokenizer = AutoTokenizer.from_pretrained(path, local_files_only=True)
        # ⚠️ Nur `model.safetensors`. Ohne das Flag faellt `from_pretrained`
        # still auf `pytorch_model.bin` zurueck — eine Pickle-Datei, die beim
        # Laden Code ausfuehren kann. Mit dem Flag gibt es diesen Rueckgriff
        # nicht: fehlt die safetensors-Datei, bricht das Laden ab, statt
        # etwas anderes zu oeffnen.
        # `use_kernels=False`: transformers 5.26 schaltet die Rechenkerne vom
        # Hub ohne Angabe ein (`use_kernels=None` -> True) und bricht ab, wenn
        # das Paket `kernels` fehlt (Release-Lauf 4.12.2026). MASCHERA laedt
        # keinen Code nach; die torch-Fassung der Schichten genuegt.
        self.model = AutoModelForTokenClassification.from_pretrained(
            path, use_safetensors=True, local_files_only=True,
            use_kernels=False)
        self.model.eval()
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.model.to(self.device)
        self.max_length = max_length
        self.stride = stride

        contract = path / "pack.json"
        self.cls_id = self.tokenizer.cls_token_id
        self.sep_id = self.tokenizer.sep_token_id
        if self.cls_id is None or self.sep_id is None:
            raise SystemExit(
                "ABBRUCH: Tokenizer ohne [CLS]/[SEP].\n"
                "  Das Modell wurde mit beiden trainiert. Ohne sie ist\n"
                "  jede Vorhersage auf einer fremden Eingabeform.")
        self.labels = (
            json.loads(contract.read_text(encoding="utf-8"))["labels"]
            if contract.exists()
            else [self.model.config.id2label[i]
                  for i in range(len(self.model.config.id2label))]
        )
        self.label_hash = (
            json.loads(contract.read_text(encoding="utf-8")).get("label_hash")
            if contract.exists() else None
        )
        # Zwei Koepfe (seit 25.11.2026, `train.py --nur-kopf`), siehe
        # `kopf_paesse`.
        self.kopf_alt = (
            json.loads(contract.read_text(encoding="utf-8")).get("kopf_alt")
            if contract.exists() else None
        )

    def check_contract(self, pack: Pack) -> None:
        self._listen = woerter(pack)
        # Streng wie `OnnxScorer.check_contract`: fehlt `pack.json` oder der
        # Hash darin, ist der Vertrag NICHT geprueft, und das ist ein Abbruch,
        # kein stilles Durchwinken (Gesamtanalyse 1.12.2026, G11).
        if self.label_hash is None:
            raise SystemExit(
                "ABBRUCH: Das Modell traegt keinen Labelvertrag "
                "(pack.json fehlt oder hat keinen label_hash).\n"
                "Ohne ihn ist nicht pruefbar, ob die Labels zum Pack passen."
            )
        if self.label_hash != pack.get_label_hash():
            raise SystemExit(
                "ABBRUCH: Labelvertrag des Modells passt nicht zum Pack.\n"
                f"  Modell: {self.label_hash}\n  Pack:   {pack.get_label_hash()}\n"
                "Der Datensatz wurde mit einer anderen Taxonomie erzeugt."
            )

    def _kodiere(self, text: str) -> tuple[list[int], list[tuple[int, int]]]:
        enc = self.tokenizer(text, return_offsets_mapping=True,
                             add_special_tokens=False)
        return enc["input_ids"], enc["offset_mapping"]

    def _logits(self, ids: list[int | None]) -> Any:
        arr = self.torch.tensor([ids], device=self.device)
        with self.torch.no_grad():
            logits = self.model(input_ids=arr,
                                attention_mask=self.torch.ones_like(arr)).logits[0]
        return logits.float().cpu().numpy()
