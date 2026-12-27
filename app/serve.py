#!/usr/bin/env python3
"""Der Flask-Kern. Die bestehende Kette hinter den Endpunkten aus
`specs/07_api.md`.

    python3 app/serve.py --model runs/ch-v83
    python3 app/serve.py --onnx release/ch-v83 --port 4141
    python3 app/serve.py --ohne-modell            # nur Stufe 1 und 2

Dies ist derselbe Kern, den das eigene Fenster (`app/fenster.py`) benutzt —
ohne Browser, ohne Fenster. `app/oberflaeche.py` legt die Auslieferung der
Oberflaeche darum; die Endpunkte sind dieselben.

⚠️ GRUNDSAETZE, die im Code stehen und nicht in einer Konfiguration:

  1. **Nur 127.0.0.1 — und nur unter dem eigenen Namen.** Wer
     `--host 0.0.0.0` setzt, macht ein Werkzeug, das Personendaten
     verarbeitet, im Netz auf. Das ist moeglich — der Serverbetrieb hinter
     einem Reverse Proxy mit Anmeldung braucht es —, aber es ist eine
     bewusste Handlung mit einer Warnung, kein Standardwert.

     Die Adresse allein genuegt nicht: ein fremder `Host:`-Kopf bekommt
     403. Sonst waere «nur lokal» eine Aussage ueber die Adresse und keine
     ueber den Namen, und DNS-Rebinding fuehrt am CORS-Schutz des Browsers
     vorbei. Siehe `erlaubte_wirte()` weiter unten.

  2. **Nichts wird geschrieben.** Kein Zugriffsprotokoll mit Text, keine
     Zwischendatei, kein Zwischenspeicher. Was hier durchlaeuft, existiert
     nur im Arbeitsspeicher. Genauer: nichts wird geschrieben ausser den
     EINSTELLUNGEN des Anwenders — `PUT /api/regeln`, `/api/vorlieben`,
     `/api/vorlagen`, `/api/einstellungen` —, alle nach
     `~/.config/maschera/`, alle nur auf ausdruecklichen Befehl. Kein
     Dokumentinhalt, kein Woerterbuch, kein Protokoll.

  3. **Ein Dokument zur Zeit.** Der Laeufer ist nicht wiedereintrittsfaehig
     — der `Mitschreiber` merkt sich die Vertrauenswerte des letzten Laufs.
     Zwei gleichzeitige Anfragen wuerden ihre Werte vermischen und
     Vertrauenswerte des einen Dokuments am anderen anzeigen. Deshalb eine
     Sperre um die ganze Kette. `/api/zustand` bleibt daneben erreichbar.

  4. **Ohne Modell ist kein Betriebszustand.** `--ohne-modell` laeuft, aber
     jede Antwort traegt den Hinweis, dass Namen, Daten und Adressen im
     Klartext bleiben. Ein Server, der still ohne Modell laeuft, ist eine
     Leckquelle mit gruener Anzeige.
"""

from __future__ import annotations

import bisect
import io
import os
import time

import sys
import threading
from collections import deque
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

# Kein Zugriffsprotokoll: der Entwicklungsserver von Werkzeug schrieb jede
# Anfrage mit Adresse auf stderr. Inhalte standen nie darin, aber MASCHERA
# protokolliert nicht (Gegenpruefung 28.11.2026).
import logging as _logging
_logging.getLogger("werkzeug").setLevel(_logging.ERROR)

WURZEL = Path(__file__).resolve().parent.parent
# Als Datei gestartet (`python app/serve.py`, die Starter der Pakete) fehlt
# der Projektstamm im Suchpfad; mit `python -m app.serve` oder unter
# gunicorn ist er schon da. `app/` ist seit 2.9.0 ein Paket (O8-G8),
# seine Module importieren sich als `from app import …`.
if not __package__:
    sys.path.insert(0, str(WURZEL))
# ⚠️ ZUERST, vor jedem fremden Import: Telemetrie und Netz der Bibliotheken
# aus. Begruendung und Liste in `core/umgebung.py`.
from core import umgebung  # noqa: E402
umgebung.abschotten()

from flask import Flask, Request  # noqa: E402

from core import user_rules, vorgaben  # noqa: E402
from core.hinweise import Abbruch, hinweis  # noqa: E402
from core import fortschritt as seitenstand  # noqa: E402
from core import kette  # noqa: E402
from packs import aktiv, load_pack  # noqa: E402,F401

from core.dokumente import ALLE, lies  # noqa: E402,F401
from core.mitschreiber import Mitschreiber  # noqa: E402

# Seit 2.7.0 in eigenen Dateien neben dieser (Gesamtanalyse G3). Die Namen
# aus `dienst_hilfen` werden hier weitergereicht: Werkzeuge und Pruefungen
# finden sie in `serve` wie bisher.
from app import dienst_einstellungen  # noqa: E402
from app import dienst_meldung  # noqa: E402
from app.antwortformen import Hinweis, MaskierAntwort, Spanne, Verworfen  # noqa: E402
from app import dienst_maskieren  # noqa: E402
from app import dienst_system  # noqa: E402
from app import dienst_waechter  # noqa: E402
from app.dienst_hilfen import (FALSCH, LEERER_BEFUND, MAX_UPLOAD,  # noqa: E402,F401
                           NAME_HOECHSTENS, WAHR, WIRTE_LOKAL,
                           _hinweise_ohne_modell, _lies_roh, _sicherer_name,
                           erlaubte_wirte, kurzpfad, paketart, wahrheitswert,
                           wirt_von, wirt_warnung)
from typing import TYPE_CHECKING, Any  # noqa: E402

if TYPE_CHECKING:
    from core.inference import FilterResult
    from core.masking import Span
    from core.rechenwerk import Rechenwerk

# Die Versionsnummer der Anwendung, unabhaengig von der Modellfassung.
#
# Die einzige Quelle: sie steht in `/api/zustand`, in der Oberflaeche, im
# Namen der AppImage und in der Docker-Marke, und die Bauskripte lesen sie
# hier heraus. `tests/test_verpackung.py` Punkt 7 prueft, dass es bei dieser
# einen Stelle bleibt. In einem Fehlerbericht sagt sie, welcher Stand
# gemeint ist.
VERSION = "4.0.0-grafik.1"


class Zustand:
    """Alles, was der Server zwischen den Anfragen behaelt.

    Bewusst ein Objekt und keine Modulvariablen: der Test baut sich damit
    eine eigene Anwendung ohne Modell, ohne globalen Zustand zu beruehren.
    """

    def __init__(self, pack_name: str | None = None, model: str | None = None,
                 onnx: str | None = None, max_length: int = 512,
                 regeln_pfad: str | None = None) -> None:
        self.pack = load_pack(pack_name)
        self.pack_name = self.pack.NAME
        self.max_length = max_length
        self.regeln_pfad = regeln_pfad
        # Ein fester Regelpfad gilt fuer ALLE. Mit Benutzern je eigener
        # Ordner (seit 2.9.0) hiesse das: eine Regel von A maskierte bei B mit,
        # und B koennte sie aendern. Lieber beim Start abbrechen als die
        # Trennung still aufheben.
        if (os.environ.get("MASCHERA_BENUTZER_KOPF", "").strip()
                and (regeln_pfad or os.environ.get("MASCHERA_REGELN"))):
            raise Abbruch(
                "MASCHERA_BENUTZER_KOPF und ein fester Regelpfad (--regeln "
                "oder MASCHERA_REGELN) schliessen sich aus: mit Benutzern hat "
                "jeder seine eigenen Regeln. Einen der beiden weglassen.",
                schluessel="benutzer_regeln_fest")
        # Die zentralen Vorgaben der IT (seit 2.9.0), einmal beim Start. Ein
        # Fehler darin bricht hier ab, siehe `core/vorgaben.py`.
        self.vorgaben = vorgaben.lade(self.pack)
        self.sperre = threading.Lock()
        self.modellname: str | None = None
        self.scorer: Mitschreiber | None = None
        # Grafikkarte oder Prozessor (seit 4.0.0): nur beim ONNX-Modell.
        self.rechenwerk: Rechenwerk | None = None

        # Eigene Sperre, nicht `self.sperre`. Der Lauf haelt jene die ganze Zeit;
        # wer den Stand abfragt, wuerde bis zum Ende warten — und genau waehrend
        # des Laufs will ihn jemand wissen.
        self._standsperre = threading.Lock()
        # Je Anfrage ein Stand (Gemini G6, 23.12.2026): einer fuer alle zeigte
        # im Serverbetrieb den Balken des Nachbarn. Die Kennung wuerfelt der
        # Browser.
        self._staende: dict[str, dict[str, Any]] = {}
        self._laeufe: dict[str, Any] = {}
        # Ein Abbruch kann ankommen, bevor die Anfrage an die Reihe kommt.
        self._abgesagt: deque[str] = deque(maxlen=200)

        if onnx:
            from core.laeufer import OnnxScorer
            # `Any`: der zweite Zweig nimmt einen TorchScorer, und der wird
            # erst dort importiert (torch ist schwer).
            from core import modell as _modell
            from concurrent.futures import ThreadPoolExecutor
            # Wie beim torch-Weg: die Pruefsummen laufen neben dem Laden, und
            # eine Abweichung bricht den Start ab (seit 2.10.0, S12). Bis dahin
            # startete das Intel-Mac-Paket ein ONNX-Modell ungeprueft.
            # Gegen das Manifest des Programms, und alles ausser den
            # grossen Gewichten VOR dem Laden (G6, 12.12.2026): Graph,
            # Tokenizer und Pack sind klein und werden zuerst gelesen.
            _m = _modell.manifest(pack_name)
            _schaeden = _modell.pruefe_onnx_beim_start(Path(onnx), _m, "klein")
            if _schaeden:
                raise Abbruch(
                    "ABBRUCH: Das Modell stimmt nicht mit seinen Pruefsummen "
                    "ueberein: " + "; ".join(_schaeden),
                    "modell_weicht_ab", teile="; ".join(_schaeden))
            with ThreadPoolExecutor(max_workers=1) as _pool:
                _pruefung = _pool.submit(_modell.pruefe_onnx_beim_start,
                                         Path(onnx), _m, "gross")
                roh: Any = OnnxScorer(onnx, max_length)
                _schaeden = _pruefung.result()
            if _schaeden:
                raise Abbruch(
                    "ABBRUCH: Das Modell stimmt nicht mit seinen Pruefsummen "
                    "ueberein: " + "; ".join(_schaeden),
                    "modell_weicht_ab", teile="; ".join(_schaeden))
            roh.check_contract(self.pack)
            self.scorer = Mitschreiber(roh)
            self.rechenwerk = roh.session
            self.modellname = onnx
        elif model:
            from core.laeufer import TorchScorer
            from core import modell as _modell
            from concurrent.futures import ThreadPoolExecutor
            # Die Pruefsummen laufen NEBEN dem Laden: beide lesen dieselben
            # 1,2 GB, und hashlib gibt die Sperre des Interpreters frei.
            # Weicht etwas ab, bricht der Start ab, bevor das Modell auch nur
            # einen Text gesehen hat (safetensors fuehrt beim Laden keinen
            # Code aus).
            # Konfiguration und Tokenizer VOR dem Laden, wie beim ONNX-Weg
            # (Gemini G16, 23.12.2026): sie steuern, was geladen wird.
            _m = _modell.manifest(pack_name)
            _schaeden = _modell.pruefe_beim_start(Path(model), _m, "klein")
            if not _schaeden:
                with ThreadPoolExecutor(max_workers=1) as _pool:
                    _pruefung = _pool.submit(_modell.pruefe_beim_start,
                                             Path(model), _m, "gross")
                    roh = TorchScorer(model, max_length)
                    _schaeden = _pruefung.result()
            if _schaeden:
                raise Abbruch(
                    "ABBRUCH: Das Modell stimmt nicht mit dem Manifest "
                    "ueberein: " + "; ".join(_schaeden),
                    "modell_weicht_ab", teile="; ".join(_schaeden))
            roh.check_contract(self.pack)
            self.scorer = Mitschreiber(roh)
            self.modellname = model

    # -- Fortschritt --------------------------------------------------------
    #
    # Nach dem Tokenisieren steht die Zahl der Fenster FEST, bevor gerechnet
    # wird. Ein Text ist damit nicht «irgendwie lang», sondern «31 Fenster»,
    # und der Balken zeigt etwas Gemessenes.
    #
    # Geschrieben wird nichts: der Stand lebt im Arbeitsspeicher und traegt
    # drei Zahlen und ein Wort — kein Dokumentinhalt, kein Platzhalter, kein
    # Wert.

    @contextmanager
    def lauf(self, kennung: str, anzahl: int) -> Iterator[None]:
        """Eine Anfrage: ihr Stand unter `/api/fortschritt`, ihr Ende ueber
        `/api/abbruch`. `anzahl` wie bei `fortschritt.lauf`."""
        with seitenstand.lauf(lambda a, b, c: self.melde(kennung, a, b, c),
                              lambda: self.stand_aus(kennung), anzahl) as stand:
            if kennung:
                with self._standsperre:
                    self._laeufe[kennung] = stand
                    abgesagt = kennung in self._abgesagt
                if abgesagt:
                    stand.beenden()
            try:
                yield
            finally:
                with self._standsperre:
                    if self._laeufe.get(kennung) is stand:
                        del self._laeufe[kennung]

    def abbrechen(self, kennung: str) -> bool:
        with self._standsperre:
            self._abgesagt.append(kennung)
            stand = self._laeufe.get(kennung)
        if stand is not None:
            stand.beenden()
        return stand is not None

    def melde(self, kennung: str, schritt: int, von: int, phase: str) -> None:
        with self._standsperre:
            # `seiten:schwaerzen:12:60`: was gerade geschieht und an welcher
            # Seite (seit 3.1.0, `core/fortschritt.py`).
            name, _, rest = phase.partition(":")
            was, _, seite = rest.partition(":")
            n, _, anzahl = seite.partition(":")
            self._staende[kennung] = {"aktiv": True, "schritt": schritt, "von": von,
                           "phase": name, "was": was, "seite": int(n or 0),
                           "seiten": int(anzahl or 0)}

    def stand_aus(self, kennung: str) -> None:
        with self._standsperre:
            self._staende.pop(kennung, None)

    def stand(self, kennung: str) -> dict[str, Any]:
        with self._standsperre:
            return dict(self._staende.get(kennung) or
                        {"aktiv": False, "schritt": 0, "von": 0, "phase": ""})

    # -- abgeleitete Tabellen, je Anfrage frisch, weil Regeln sich aendern --

    def regeln(self, anwenden: bool = True) -> list[user_rules.Regel]:
        """Die zentralen Regeln der IT, dann die eigenen.

        Die zentralen gelten immer, auch mit `regeln: false`: abschalten
        kann der Benutzer nur seine eigenen. Eine eigene Regel mit derselben
        Kennung oder demselben Platzhalter wie eine zentrale wird
        abgewiesen, nicht still uebergangen (Gegenpruefung 8.12.2026, B2/B3).
        """
        zentral = list(self.vorgaben.regeln)
        # Ausgeschaltet (`active: false`, seit 2.10.0) wie `regeln: false`.
        if not anwenden or not user_rules.ist_aktiv(self.regeln_pfad):
            return zentral
        eigene = user_rules.lade(self.regeln_pfad, self.pack)
        user_rules.gegen_zentral(eigene, zentral)
        return zentral + eigene

    @property
    def ohne_modell(self) -> bool:
        return self.scorer is None


def _durchlauf(z: Zustand, text: str, ohne: set[str], woerterbuch: bool,
               regelsatz: list[Any], hinweise: list[Hinweis]) -> MaskierAntwort:
    """Ein Dokument durch die Kette. Erwartet, dass `z.sperre` gehalten wird."""
    # Aktionen, Straffung und Schwellen kommen aus `core/kette.py`, derselben
    # Stelle wie fuer die Werkzeuge (seit 2.10.0, O8-G2).
    actions = kette.aktionen(z.pack, regelsatz, ohne)

    if z.scorer is not None:
        z.scorer.werte.clear()

    # Der Melder haengt am ROHEN Laeufer (`inner`), nicht am `Mitschreiber`:
    # die Fensterschleife liegt eine Ebene tiefer, und der Mitschreiber reicht
    # `score()` nur weiter.
    roh: Any = z.scorer
    while roh is not None and not hasattr(roh, "labels"):
        roh = getattr(roh, "inner", None)
    if roh is not None:
        # Nach dem letzten Fenster kommt noch Arbeit: Schwellen, Ueberlappungen,
        # Propagation, Ersetzen. Deshalb wechselt die Phase beim letzten Fenster
        # auf «maskieren» — sonst stuende der Balken auf 100 %, und es ginge
        # trotzdem weiter.
        stand = seitenstand.aktuell()

        def fenster(nr: int, von: int) -> None:
            if stand is not None:
                stand.pruefen()
                stand.melder(nr, von, "modell" if nr < von else "maskieren")
        roh.melde = fenster
    t0 = time.monotonic()
    try:
        # Leerzeilen werden darin zusammengefasst: alle Positionen der Antwort
        # beziehen sich auf den gestrafften Text, und er geht als `original`
        # zurueck.
        text, ergebnis = kette.maskiere(
            text, z.pack, z.scorer, ohne=ohne, regelsatz=regelsatz,
            woerterbuch=woerterbuch)
    finally:
        # In `finally`: bricht die Kette ab, bliebe die Anzeige sonst ewig
        # «laeuft» stehen.
        if roh is not None:
            roh.melde = None
    dauer_ms = int((time.monotonic() - t0) * 1000)
    antwort = _antwort(z, text, ergebnis, regelsatz, actions, dauer_ms, hinweise)
    # Was dieser Lauf lesbar liess, nicht was die Einstellungen gerade sagen:
    # sie koennen sich danach aendern (Gemini G4).
    antwort["ohne"] = sorted(ohne)
    return antwort


def _antwort(z: Zustand, text: str, ergebnis: FilterResult, regelsatz: list[Any],
             actions: dict[str, str], dauer_ms: int,
             hinweise: list[Hinweis]) -> MaskierAntwort:
    """Das Ergebnis der Kette in der Form des API-Vertrags: Spannen mit
    Platzhalter, Herkunft und Zeile, Verworfenes, Kennzahlen. Aus `_durchlauf`
    herausgeloest (seit 2.10.0, O8-G1): dort wird gerechnet, hier geformt."""
    plaetze = {t.tag: t.placeholder for t in z.pack.get_tags()}
    plaetze.update({r.tag: r.platzhalter for r in regelsatz})
    budgets = {t.tag: t.budget for t in z.pack.get_tags()}
    bspd = {t.tag: t.bspd for t in z.pack.get_tags()}
    _STUFE_EINS = {t.tag: t.stage for t in z.pack.get_tags()}
    # Die Aufloesung des Vertrauens steht bei `Mitschreiber.vertrauen_zu` in
    # `core/mitschreiber.py`, dort, wo die Werte abgelegt werden — eine
    # Stelle fuer Oberflaeche und Kommandozeile. Nicht hierher kopieren.
    def vertrauen_zu(s: Span) -> float | None:
        return z.scorer.vertrauen_zu(s) if z.scorer else None

    if len(text) > z.max_length * 3:
        hinweise.append(hinweis(
            "fenster",
            f"Länger als ein Fenster ({z.max_length} Token). "
            f"Wird überlappend verarbeitet.",
            token=z.max_length))
    if ergebnis.erweitert:
        hinweise.append(hinweis(
            "wortgrenzen",
            f"{ergebnis.erweitert} Modellspannen lagen mitten in einem Wort "
            f"und wurden auf Wortgrenzen gezogen.",
            anzahl=ergebnis.erweitert))

    # Der Platzhalter laesst sich NICHT ueber den Wert allein nachschlagen:
    # derselbe Nachname kann einmal FULLNAME und einmal GIVENNAME sein, und
    # im Rueckwaertsindex gewaenne der zuletzt eingetragene. Deshalb ueber
    # Wert UND Praefix — dieselbe Loesung wie in `filter_document.py`.
    # Einmal umgedreht statt je Spanne durchsucht; `setdefault` haelt den
    # ersten Treffer.
    rueckwaerts: dict[tuple[str, str], str] = {}
    for ph, v in ergebnis.dictionary.items():
        rueckwaerts.setdefault((ph[1:].rsplit("_", 1)[0], v), ph)

    def platzhalter(tag: str, wert: str) -> str | None:
        praefix = plaetze.get(tag)
        if not praefix or actions.get(tag) != "mask":
            return None
        return rueckwaerts.get((praefix, wert))

    # Die Umbrueche stehen einmal da, und `bisect` findet die Zeile. Von vorne
    # zu zaehlen hiesse je Spanne einmal durch den halben Text.
    # `tests/test_api.py` vergleicht beide Wege ueber tausend Stellen — sonst
    # zeigt ein Befund auf die falsche Zeile.
    _umbrueche = [i for i, ch in enumerate(text) if ch == "\n"]

    def quelle_von(s: Span) -> str:
        """Die Herkunft, wie API-Vertrag und Oberflaeche sie nennen.

        Intern heissen eigene Regeln `benutzer` und Pruefziffertreffer `regex`.
        Die Oberflaeche kennt `rule` und `checksum` und zeigte deshalb weder den
        gepunkteten Rahmen noch «durch Pruefziffer bestaetigt» (Gegenpruefung
        27.11.2026). Uebersetzt wird nur hier, an der Grenze nach aussen.
        """
        if s.source == "benutzer":
            return "rule"
        if s.source == "regex" and _STUFE_EINS.get(s.tag) == 1:
            return "checksum"
        return s.source

    def zeile_von(pos: int) -> int:
        return bisect.bisect_left(_umbrueche, pos) + 1

    spans: list[Spanne] = []
    maskierte_zeichen = 0
    for s in ergebnis.spans:
        wert = s.value(text)
        if actions.get(s.tag) == "mask":
            maskierte_zeichen += s.end - s.start
        spans.append({
            "tag": s.tag,
            "start": s.start,
            "end": s.end,
            "platzhalter": platzhalter(s.tag, wert),
            # Erkannt, aber bewusst nicht ersetzt: aus den Vorlieben oder ein
            # Tag, das ohnehin im Klartext bleibt. Die Oberflaeche rahmt diese
            # Stellen in 02 hellgrau, damit «erkannt» nicht wie «uebersehen»
            # aussieht.
            "klartext": actions.get(s.tag) == "tag_only",
            "quelle": quelle_von(s),
            "vertrauen": vertrauen_zu(s),
            "bspd": bool(bspd.get(s.tag, False)),
            "budget": budgets.get(s.tag),
            "zeile": zeile_von(s.start),
        })

    verworfen: list[Verworfen] = []
    for tag, wert, grund in ergebnis.dropped:
        verworfen.append({"tag": tag, "text": wert, "grund": grund})

    return {
        "maskiert": ergebnis.masked,
        "original": text,
        "spans": spans,
        "woerterbuch": ergebnis.dictionary,
        "verworfen": verworfen,
        "hinweise": hinweise,
        "ohne": [],
        "kennzahlen": {
            "zeichen": len(text),
            "maskiert": maskierte_zeichen,
            "anteil": round(maskierte_zeichen / max(1, len(text)), 3),
            "fundstellen": len(spans),
            "woerterbucheintraege": len(ergebnis.dictionary),
            # Gemessen, nicht geschaetzt: die Dauer steht in der Antwort und damit
            # in einem Fehlerbericht.
            "dauer_ms": dauer_ms,
        },
    }


class _SpeicherRequest(Request):
    """Hochgeladene Dateien bleiben im Speicher (seit 2.9.0, O8-G5).

    Werkzeug legt jede Datei ueber 500 KB in eine temporaere Datei auf der
    Platte, bevor der Endpunkt sie sieht. Die Datei traegt Personendaten,
    und ein Absturz liesse sie dort liegen. `MAX_CONTENT_LENGTH` begrenzt,
    was so im Speicher landet, auf `MAX_UPLOAD`.
    """

    def _get_file_stream(self, total_content_length: int | None,
                         content_type: str | None, filename: str | None = None,
                         content_length: int | None = None) -> io.BytesIO:
        return io.BytesIO()


def baue(z: Zustand) -> Flask:
    app = Flask(__name__)
    app.request_class = _SpeicherRequest
    app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD
    # Das Woerterbuch kommt als Formularfeld zur Datei. Flask nimmt dort nur
    # 500 KB an; eine Tabelle mit 10 000 Zeilen hat mehr, und die Datei liess
    # sich nicht erzeugen (gemessen 23.12.2026). Der Upload bleibt begrenzt.
    app.config["MAX_FORM_MEMORY_SIZE"] = MAX_UPLOAD
    # `app.json` ist der DefaultJSONProvider; der Typ nennt die Basisklasse.
    app.json.ensure_ascii = False  # type: ignore[attr-defined]
    app.json.sort_keys = False  # type: ignore[attr-defined]
    # Seit 2.7.0 in eigenen Dateien (Gesamtanalyse G3): die Wachen vor und
    # nach jedem Endpunkt, dann die Endpunkte in drei Gruppen.
    dienst_waechter.einrichten(app)
    dienst_system.registriere(app, z, VERSION)
    dienst_maskieren.registriere(app, z, _durchlauf)
    dienst_einstellungen.registriere(app, z)
    # Nur auf der Teststufe mit Meldefach; sonst 404.
    dienst_meldung.registriere(app, z, VERSION)
    return app


# ---------------------------------------------------------------------------

def main() -> int:
    # Ablauf, Argumente und Warnungen in `dienst_start.py`, gemeinsam mit
    # `app/oberflaeche.py` (seit 2.7.0).
    from app import dienst_start
    return dienst_start.starten(
        "Flask-Kern von MASCHERA.", baue, "/api/zustand")


if __name__ == "__main__":
    raise SystemExit(main())
