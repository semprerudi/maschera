"""Fehler melden, NUR auf der Teststufe.

Rueckmeldung 14.12.2026: auf maschera-test soll man einen Fehler mit Text,
beliebig vielen Bildschirmfotos und dem Testprotokoll melden koennen. Die
Meldung liegt danach im Meldefach des Testcontainers; Claude Code holt sie
(`tools/meldungen.fish holen`), setzt sie um und loescht sie wieder.

⚠️ DIE AUSNAHME VON «NICHTS WIRD GESCHRIEBEN» IST ENG, UND ZWAR DOPPELT:
der Endpunkt antwortet nur auf einer Teststufe (`teststufe()`) UND wenn der
Betrieb ein Meldefach nennt (`MASCHERA_MELDUNGEN`). Beides setzt nur
`compose.meldungen.yaml`, das nur `auf_server.fish --test` mitnimmt.
Ueberall sonst ist der Endpunkt 404 wie `/api/senden` (T-API-59).

Bis 3.1.0 entschied allein `-test` in `VERSION`. Mit dem Release 3.1.0 auf
der Testumgebung verschwanden dort die gelbe Kopfzeile und «Fehler melden»
(Rueckmeldung 23.12.2026). Die Testumgebung behaelt nach einem Release aber
eben diesen Stand als Test; deshalb sagt es seither der Betrieb.

Geschrieben wird, was der Anwender abschickt: sein Text, seine Bilder, seine
Testdateien und
das Protokoll, das ihm das Formular vorher zeigt. Das Protokoll fuehrt keine
Inhalte (`app/static/js/meldung.js`), aber gepruefte Form hat es hier nicht:
es ist JSON bis zu einer Grenze, mehr nicht.
"""
from __future__ import annotations

import json
import os
import secrets
import time
from pathlib import Path

from flask import Flask, jsonify, request

from app.dienst_antworten import ereignisse, fehler
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from flask.typing import ResponseReturnValue
    from app.serve import Zustand

TEXT_HOECHSTENS = 20_000          # Zeichen
PROTOKOLL_HOECHSTENS = 512 * 1024  # Bytes
BILDER_HOECHSTENS = 40
DATEIEN_HOECHSTENS = 10           # Testdateien; zusammen unter MAX_UPLOAD
FAECHER_HOECHSTENS = 300           # Meldungen im Fach, dann 507

# Nur Bilder, am Anfang der Datei erkannt, nicht am Namen.
_BILDARTEN = (
    (b"\x89PNG\r\n\x1a\n", ".png"),
    (b"\xff\xd8\xff", ".jpg"),
    (b"GIF87a", ".gif"),
    (b"GIF89a", ".gif"),
)


def _bildart(kopf: bytes) -> str | None:
    for marke, endung in _BILDARTEN:
        if kopf.startswith(marke):
            return endung
    if kopf[:4] == b"RIFF" and kopf[8:12] == b"WEBP":
        return ".webp"
    return None


def _dateiname(name: str, i: int) -> str:
    """Der Name einer Testdatei im Fach: Nummer vorn, nur sichere Zeichen.
    Kein Pfadteil kommt durch, kein Punkt am Anfang."""
    stamm = Path(name.replace("\\", "/")).name
    sicher = "".join(c if c.isalnum() or c in "._-" else "_" for c in stamm).lstrip("._")
    return f"datei-{i:02d}-{sicher[:80] or 'ohne-name'}"


def teststufe(version: str) -> bool:
    """Ist das die Testumgebung? Sie sagt es selbst (`MASCHERA_TESTSTUFE=1`);
    eine Fassung `X.Y.Z-test.N` ist es ueberall."""
    return "-test" in version or os.environ.get("MASCHERA_TESTSTUFE", "").strip() == "1"


def fach(version: str) -> Path | None:
    """Das Meldefach, wenn Melden hier erlaubt ist; sonst None."""
    if not teststufe(version):
        return None
    ort = os.environ.get("MASCHERA_MELDUNGEN", "").strip()
    if not ort:
        return None
    p = Path(ort)
    return p if p.is_dir() else None


def registriere(app: Flask, z: Zustand, VERSION: str) -> None:
    del z  # gebraucht wird nur die Fassung

    @app.post("/api/meldung")
    def meldung() -> ResponseReturnValue:
        ort = fach(VERSION)
        if ort is None:
            return fehler("Fehler melden gibt es nur auf der Teststufe.", 404,
                          schluessel="meldung_aus")
        text = request.form.get("text", "")
        if not isinstance(text, str) or len(text) > TEXT_HOECHSTENS:
            return fehler("Der Text ist zu lang.", schluessel="meldung_text")
        roh_protokoll = request.form.get("protokoll", "[]")
        if len(roh_protokoll.encode("utf-8")) > PROTOKOLL_HOECHSTENS:
            return fehler("Das Protokoll ist zu gross.", schluessel="meldung_protokoll")
        try:
            protokoll = json.loads(roh_protokoll)
        except ValueError:
            return fehler("Das Protokoll ist kein JSON.", schluessel="meldung_protokoll")
        dateien = request.files.getlist("bild")
        if len(dateien) > BILDER_HOECHSTENS:
            return fehler(f"Höchstens {BILDER_HOECHSTENS} Bilder.",
                          schluessel="meldung_bilder", anzahl=BILDER_HOECHSTENS)
        bilder: list[tuple[bytes, str]] = []
        for d in dateien:
            daten = d.read()
            endung = _bildart(daten[:16])
            if endung is None:
                return fehler("Nur Bilder (PNG, JPEG, GIF, WebP).",
                              schluessel="meldung_bildart")
            bilder.append((daten, endung))
        anhaenge = request.files.getlist("datei")
        if len(anhaenge) > DATEIEN_HOECHSTENS:
            return fehler(f"Höchstens {DATEIEN_HOECHSTENS} Dateien.",
                          schluessel="meldung_dateien", anzahl=DATEIEN_HOECHSTENS)
        testdateien = [(_dateiname(d.filename or "", i), d.read())
                       for i, d in enumerate(anhaenge, 1)]
        if not text.strip() and not bilder and not testdateien:
            return fehler("Bitte einen Text, ein Bild oder eine Datei.", schluessel="meldung_leer")
        if sum(1 for _ in ort.iterdir()) >= FAECHER_HOECHSTENS:
            return fehler("Das Meldefach ist voll.", 507, schluessel="meldung_voll")

        kennung = time.strftime("%Y%m%d-%H%M%S") + "-" + secrets.token_hex(3)
        ziel = ort / kennung
        ziel.mkdir(mode=0o700)
        (ziel / "text.md").write_text(text, encoding="utf-8")
        (ziel / "protokoll.json").write_text(json.dumps({
            "fassung": VERSION,
            "zeit": time.strftime("%Y-%m-%d %H:%M:%S %z"),
            "browser": request.headers.get("User-Agent", "")[:300],
            "server_fehler": ereignisse(),
            "oberflaeche": protokoll,
        }, ensure_ascii=False, indent=1), encoding="utf-8")
        for i, (daten, endung) in enumerate(bilder, 1):
            (ziel / f"bild-{i:02d}{endung}").write_bytes(daten)
        for name, daten in testdateien:
            (ziel / name).write_bytes(daten)
        return jsonify({"ok": True, "kennung": kennung, "bilder": len(bilder),
                        "dateien": len(testdateien)})
