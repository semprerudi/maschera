"""Schalter, die vor jedem fremden Import stehen muessen (seit 2.7.0 hier).

Bis 2.7.0 stand derselbe Block in allen vier Einstiegen (`app/oberflaeche.py`,
`app/serve.py`, `app/fenster.py`, `app/wsgi.py`; Gesamtanalyse G4). Eine
Kopie, die einen Schalter nicht nachgetragen bekommt, schickt auf genau
diesem Weg wieder etwas hinaus.

⚠️ ZUERST, vor jedem fremden Import (Befund 26.10.2026): onnxruntime 1.31
schickt sonst beim Laden Telemetrie an Microsoft (1DS, gemessen: HTTPS zu
mobile.events.data.microsoft.com). Es kam ungefragt ueber PyMuPDF 2.0 in
die Pakete. «Kein Nachladen von aussen» gilt auch fuer Bibliotheken.

Dasselbe fuer Hugging Face: das Modell liegt immer lokal. Gemessen fragt
`from_pretrained` mit einem lokalen Ordner nicht nach (27.11.2026); die
Schalter halten das fest, auch wenn sich die Bibliothek aendert.

Dieses Modul importiert nur `os`. `tests/test_fenster.py` Punkt 31 prueft
am Verhalten, dass jeder Einstieg die Schalter gesetzt hat, bevor er ein
fremdes Paket laedt. Die Starter der Pakete (AppRun, Dockerfile,
windows_start.py, maschera-start) setzen sie zusaetzlich selbst.
"""
import os

SCHALTER = {
    "ORT_DISABLE_TELEMETRY": "1",
    "HF_HUB_OFFLINE": "1",
    "TRANSFORMERS_OFFLINE": "1",
    "HF_HUB_DISABLE_TELEMETRY": "1",
    # transformers 5.26 laedt sonst Rechenkerne vom Hub (Paket `kernels`),
    # auch beim Laden eines lokalen Modells. Gilt fuer jedes Laden, auch in
    # den Werkzeugen; `core/inference.py` sagt es zusaetzlich ausdruecklich.
    "USE_HUB_KERNELS": "NO",
}


def abschotten() -> None:
    """Die Schalter setzen, ohne eine ausdrueckliche Angabe zu ueberschreiben."""
    for name, wert in SCHALTER.items():
        os.environ.setdefault(name, wert)
