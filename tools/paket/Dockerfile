# MASCHERA als Abbild — die Anwendung, nicht das Training.
#
#     fish tools/paket/bauen.fish
#
# Der Bau-Kontext ist der PROJEKTSTAMM, nicht dieses Verzeichnis. Der Punkt
# am Ende ist Absicht: `runs/`, `packs/` und `core/` liegen dort. Was NICHT
# mitfaehrt, steht in `.dockerignore` — eine Sperre, keine Aufraeumhilfe.
#
# OHNE torch seit 2.10.0 (S12): das Modell rechnet als ONNX FP32 mit
# onnxruntime. Exportiert wird in einer eigenen Stufe `onnx` mit torch, samt
# strengem Vergleich; ins Abbild kommt nur das Ergebnis. Messung und
# Begruendung im Kopf von `tools/paket/requirements-paket.txt`.

# Fest auf den Digest (seit 2.6.0, Gesamtanalyse G15), wie unten.
FROM python:3.13-slim@sha256:8ecf205d1da0963036b80808e1d91b2a92c6eb305ecf9e663b5b4934e33d0f1f AS onnx

# Dieselben Schritte wie `tools/paket/onnx_bauen.fish` und der Job
# `onnx-export` in pakete.yml: torch EINZELN vom CPU-Index, ohne
# Abhaengigkeiten, als Datei mitgegeben (ein Zusatzindex galte fuer jedes
# Paket: Dependency Confusion); alles andere aus `sperre/linux-onnx.txt`.
# ⚠️ Danach wird NACHGESEHEN, dass es die CPU-Fassung ist.
COPY tools/paket/sperre/linux-torch.txt /bau/torch.txt
COPY tools/paket/sperre/linux-onnx.txt /bau/onnx.txt
COPY tools/paket/sperre/pdf.txt /bau/pdf.txt
RUN python -m venv /opt/export \
 && /opt/export/bin/pip download --no-cache-dir --no-deps --require-hashes \
      --index-url https://download.pytorch.org/whl/cpu -r /bau/torch.txt -d /bau/torch \
 && /opt/export/bin/pip install --no-cache-dir --no-deps --no-index /bau/torch/torch-*.whl \
 && /opt/export/bin/pip install --no-cache-dir --require-hashes --no-deps -r /bau/onnx.txt \
 && /opt/export/bin/pip install --no-cache-dir --require-hashes --no-deps -r /bau/pdf.txt \
 && /opt/export/bin/python -c "import torch, sys; v = torch.__version__; \
print('torch', v); sys.exit(0 if '+cpu' in v else 1)"
WORKDIR /export
COPY runs/ch-v83/ runs/ch-v83/
COPY packs/ packs/
COPY core/ core/
COPY tools/build_release.py tools/onnx_vergleich.py tools/evaluate_model.py tools/
# Gewichte gegen das Manifest, Export samt Pruefsummen (ohne sie startet
# `app/serve.py` nicht), dann streng gegen torch: kippt eine Wahrscheinlichkeit
# an einer Schwelle, bricht der Bau ab.
ENV HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 HF_HUB_DISABLE_TELEMETRY=1 \
    ORT_DISABLE_TELEMETRY=1 PYTHONDONTWRITEBYTECODE=1
RUN /opt/export/bin/python -c "import sys; from pathlib import Path; \
from core import modell; s = modell.pruefe(Path('runs/ch-v83'), modell.manifest('ch')); \
print(s or 'Gewichte wie im Manifest'); sys.exit(1 if s else 0)" \
 && /opt/export/bin/python tools/build_release.py --checkpoint runs/ch-v83 \
      --out /onnx/ch-v83 --no-trim --no-quantize --tabelle-halb \
 && /opt/export/bin/python tools/onnx_vergleich.py --torch runs/ch-v83 \
      --onnx /onnx/ch-v83 --streng

# Fest auf den Digest (seit 2.6.0, Gesamtanalyse G15): derselbe Tag kann
# morgen ein anderes Abbild sein. Dependabot (`docker` in dependabot.yml)
# schlaegt neue Digests vor; der Bau holt mit `apt-get upgrade` trotzdem die
# Sicherheitsupdates von Debian.
FROM python:3.13-slim@sha256:8ecf205d1da0963036b80808e1d91b2a92c6eb305ecf9e663b5b4934e33d0f1f AS bau

# Die Laufzeit des Pakets aus `requirements-paket.txt`, nicht
# `requirements.txt`. Warum es zwei Listen gibt, sagt ihr eigener Kopf.
# Installiert wird aus den Sperrlisten (seit 2.8.0, G8): jede Fassung fest,
# jedes Rad mit sha256, `--require-hashes --no-deps`. Erzeugt von
# `tools/paket/sperren.fish`.
COPY tools/paket/sperre/linux-paket.txt /bau/sperre.txt
# PyMuPDF ohne Abhaengigkeiten, sonst kaemen pymupdf-layout und pymupdf4llm
# mit (EN-033).
COPY tools/paket/sperre/pdf.txt /bau/pdf.txt
# Was die Laufzeit nie laedt, kommt nach dem Einrichten weg (G22).
COPY tools/paket/ballast.txt /bau/ballast.txt
# Die Lizenzen der Bibliotheken, nach dem Ballast erzeugt (seit 2.8.0, Ge26).
COPY tools/paket/drittlizenzen.py /bau/drittlizenzen.py
#
# Seit 2.10.0 ohne torch und ohne transformers; die letzte Pruefung sieht
# nach, dass keines von beiden hineingeraten ist und onnxruntime laedt.
#
# pip wird nicht mehr aufgefrischt: das waere das einzige Paket ohne
# Pruefsumme. Das pip aus dem Abbild genuegt und geht am Ende hinaus.
RUN python -m venv /opt/venv \
 && /opt/venv/bin/pip install --no-cache-dir --require-hashes --no-deps -r /bau/sperre.txt \
 && /opt/venv/bin/pip install --no-cache-dir --require-hashes --no-deps -r /bau/pdf.txt \
 && /opt/venv/bin/python -c "import importlib.util as u, sys, onnxruntime; \
fremd = [m for m in ('torch', 'transformers') if u.find_spec(m)]; \
print('onnxruntime', onnxruntime.__version__, 'fremd:', fremd); sys.exit(1 if fremd else 0)" \
 && /opt/venv/bin/python -m pip uninstall -y pip \
 && cd /opt/venv/lib/python3.13/site-packages \
 && grep -v -e '^#' -e '^$' /bau/ballast.txt | xargs rm -rf \
 && /opt/venv/bin/python /bau/drittlizenzen.py --aus /bau/lizenzen-dritter.txt


FROM python:3.13-slim@sha256:8ecf205d1da0963036b80808e1d91b2a92c6eb305ecf9e663b5b4934e33d0f1f

COPY --from=bau /opt/venv /opt/venv
# pip wird im Betrieb nie aufgerufen. Es bringt eigene Kopien von urllib3,
# msgpack und setuptools mit, die Scanner melden (trivy, 17.10.2026:
# 4 HIGH, alle nur in pip). Ohne pip keine Meldung und weniger Angriffsflaeche.
#
# `apt-get upgrade`: das offizielle Abbild hinkt Debian hinterher. Am 13.11.2026
# fehlte darin der zlib-Fix aus DSA-6613-1 (trivy: 2 HIGH), den Debian schon
# ausgeliefert hatte. So bringt jeder Bau die Sicherheitsupdates von Debian mit.
RUN rm -rf /usr/local/lib/python3.13/site-packages/pip \
           /usr/local/lib/python3.13/site-packages/pip-*.dist-info \
           /usr/local/bin/pip /usr/local/bin/pip3* \
 && apt-get update \
 && apt-get upgrade -y --no-install-recommends \
 && rm -rf /var/lib/apt/lists/*
ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    # ⚠️ KEIN Nachladen von aussen. Ohne diese beiden fragt
    # `transformers` beim Start den Hub — und in einem Netz ohne Ausgang
    # haengt der Start dann in Zeitueberschreitungen, statt zu sagen,
    # was fehlt. Das Modell liegt im Abbild; es gibt nichts zu holen.
    HF_HUB_OFFLINE=1 \
    TRANSFORMERS_OFFLINE=1 \
    HF_HUB_DISABLE_TELEMETRY=1 \
    # ⚠️ Vier Faeden: die Zielmaschine hat 4 physische Kerne mit SMT.
    # Bei torch bringt SMT meist nichts und schadet manchmal.
    OMP_NUM_THREADS=4 \
    MKL_NUM_THREADS=4

# ⚠️ Den Benutzer VOR dem Kopieren anlegen, und dann mit `--chown`
# kopieren. Der erste Bau machte es umgekehrt — kopieren, dann
# `chown -R /maschera` — und kostete **345 MB**: `chown` aendert jede
# Datei, also schreibt Docker das ganze Modell ein zweites Mal in eine
# neue Schicht. Gemessen mit `docker history`, nicht vermutet.
#
# ⚠️ Nicht als root laufen. Das Werkzeug nimmt Dateien von aussen entgegen
# und gibt sie an `pymupdf` und `mailbox` weiter — genau die Stelle, an
# der eine kaputte Datei etwas versucht.
# Angaben fuer die Paketseite auf GitHub: sie ordnet das Abbild dem
# Repository zu und nennt die Lizenz des GEBAUTEN Pakets (siehe LIZENZ.md).
LABEL org.opencontainers.image.source="https://github.com/semprerudi/maschera" \
      org.opencontainers.image.title="MASCHERA" \
      org.opencontainers.image.description="Lokale Pseudonymisierung fuer Schweizer Dokumente" \
      org.opencontainers.image.licenses="AGPL-3.0-only" \
      org.opencontainers.image.url="https://www.maschera.ch"

RUN useradd --create-home --uid 10001 maschera
USER maschera
WORKDIR /maschera

# Reihenfolge nach Aenderungshaeufigkeit: das Modell zuerst, damit eine
# Codeaenderung es nicht neu schichtet. Als ONNX aus der Stufe `onnx`.
COPY --from=onnx --chown=maschera:maschera /onnx/ch-v83/ onnx/ch-v83/
COPY --chown=maschera:maschera packs/ packs/
COPY --chown=maschera:maschera core/ core/
# Aus `tools/` nichts: seit 2.7.0 liegen Dokumentleser, Mitschreiber und
# torch-Laeufer in `core/`. `tests/test_verpackung.py` Punkt 12 haelt fest, dass
# `app/` nichts aus `tools/` importiert.
COPY --chown=maschera:maschera app/ app/
# Die Lizenztexte — das Abbild steht unter AGPL-3.0.
COPY --chown=maschera:maschera LICENSE LICENSE-AGPL-3.0.txt LIZENZ.md \
     lizenzen/
COPY --from=bau --chown=maschera:maschera /bau/lizenzen-dritter.txt lizenzen/
# `app/` ist seit 2.9.0 ein Paket mit `__init__.py` (O8-G8); seine Module
# importieren sich als `from app import …`. Bis 2.8 hing der Import an
# `sys.path`-Eingriffen, und ein leeres `__init__.py` brach ihn deshalb.

# ⚠️ HOME setzen, weil `core/pfade.py` die Einstellungen unter
# `~/.config/maschera/` sucht. Ohne die Zeile schreibt der Dienst in ein
# Verzeichnis, das beim naechsten Start weg ist — und die Einstellungen
# waeren still fluechtig statt dauerhaft.
ENV HOME=/home/maschera

# Das Verzeichnis MUSS im Abbild existieren und `maschera` gehoeren, BEVOR
# `VOLUME` es benennt. Sonst legt Docker das benannte Volumen als root an,
# und der Dienst — der als `maschera` laeuft — darf nicht hineinschreiben:
#
#     {"fehler":"Nicht gespeichert: [Errno 13] Permission denied:
#      '/home/maschera/.config/maschera/vorlagen.json'"}
#
# Docker uebernimmt Inhalt UND Eigentuemer aus dem Abbild, wenn es ein
# neues benanntes Volumen anlegt — aber nur, wenn dort etwas steht.
#
# Das Meldefach (seit 3.0.0-test.24) aus demselben Grund im Abbild: nur die
# Teststufe haengt dort ein Volumen ein (`compose.meldungen.yaml`), und es
# soll `maschera` gehoeren. Ohne Volumen bleibt der Ordner leer und
# unbenutzt; der Endpunkt antwortet ohnehin nur mit `MASCHERA_MELDUNGEN`.
RUN mkdir -p /home/maschera/.config/maschera /home/maschera/meldungen
VOLUME ["/home/maschera/.config/maschera"]

EXPOSE 4141

# `--host 0.0.0.0` IST hier richtig, und nur hier. Der Container hat
# seinen eigenen Netzwerkraum; ohne die Fahne ist der Dienst nicht einmal
# fuer einen Proxy daneben erreichbar. Die Absicherung passiert eine Ebene
# hoeher: `compose.yaml` veroeffentlicht den Port NUR auf 127.0.0.1 des
# Wirts.
#
# Wer daraus schliesst, MASCHERA sei fuer den offenen Betrieb gedacht,
# liest es falsch. `app/oberflaeche.py` warnt beim Start ausdruecklich, und die
# Warnung bleibt im Protokoll stehen.
# Mit MASCHERA_BENUTZER_KOPF weist der Dienst jede Anfrage ohne Benutzer ab,
# auch diese; die Pruefung schickt deshalb einen eigenen Namen mit. Ohne ihn
# stand der Container nie auf healthy (Gegenpruefung 8.12.2026, B1).
HEALTHCHECK --interval=30s --timeout=5s --start-period=90s --retries=3 \
  CMD python -c "import os, urllib.request as u; \
k = os.environ.get('MASCHERA_BENUTZER_KOPF', '').strip(); \
u.urlopen(u.Request('http://127.0.0.1:4141/api/zustand', \
headers={k: 'healthcheck'} if k else {}), timeout=4)" || exit 1

# gunicorn, nicht `app/oberflaeche.py`: der Flask-Entwicklungsserver ist fuer den
# Betrieb nicht gedacht.
#
# EIN Arbeiter, acht Faeden. Zwei Prozesse haetten jeder ihr eigenes Modell
# (doppelter Speicher) und jeder seine eigene Sperre — und die Sperre
# verhindert, dass zwei Dokumente ihre Vertrauenswerte vermischen. Siehe
# `app/wsgi.py`.
#
# `--timeout 900`: ein grosses PDF braucht auf wenigen CPU-Kernen Minuten.
# Laenger als `PDF_ZEITLIMIT_GROSS` in `core/dokumente/leser.py` (840 s), sonst
# endet ein grosser Scan ohne Meldung. Die Vorgabe von 30 s wuerde den Arbeiter mitten im Dokument abschiessen.
ENV MASCHERA_ONNX=onnx/ch-v83
# Keine Telemetrie von onnxruntime (Befund 26.10.2026, siehe app/serve.py).
ENV ORT_DISABLE_TELEMETRY=1
# «Systeminfo» im Menue nennt die Paketart (seit 2.6.0).
ENV MASCHERA_DOCKER=1
ENTRYPOINT ["gunicorn"]
# ⚠️ Kein `--access-logfile`: jede Anfrage mit Adresse, Pfad und Zeit kaeme
# sonst ins Docker-Protokoll auf der Platte, entgegen NFA-031 («kein
# Protokoll im Dienst») und dem abgeschalteten Werkzeug-Protokoll in
# app/serve.py (Gegenpruefung 28.11.2026). gunicorn schreibt ohne die Flagge
# nur Start, Stopp und Fehler. `--no-control-socket`: die Steuerschnittstelle
# braucht hier niemand, und im schreibgeschuetzten Abbild scheiterte sie bei
# jedem Start mit einer Fehlerzeile.
CMD ["--workers", "1", "--threads", "8", "--timeout", "900", \
     "--no-control-socket", \
     "--bind", "0.0.0.0:4141", \
     "app.wsgi:anwendung"]
