"""MASCHERA, die Oberflaeche und der Dienst.

Ein Paket seit 2.9.0 (Gegenpruefung O8-G8): die Module importieren sich als
`from app import dienst_maskieren`, nicht mehr ueber einen Eingriff in den
Suchpfad. Einstiege sind `app/serve.py`, `app/oberflaeche.py`,
`app/fenster.py` (als Datei oder mit `python -m app.<name>`) und
`app.wsgi:anwendung` fuer gunicorn.
"""
