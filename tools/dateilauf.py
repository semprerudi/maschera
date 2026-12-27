"""Dateien durch den Dienst schicken und Zeit und Speicher messen (seit 3.5.0).

Nur Standardbibliothek und ohne Bezug auf den Rest des Projekts:
`tools/mess_dateien.py` schickt diesen Quelltext in den Container des Servers
und laesst ihn dort laufen. So misst er den Dienst und nicht das Netz.
"""
import http.client
import io
import json
import sys
import threading
import time
import uuid
import zipfile
from pathlib import Path


def formular(felder, datei):
    """(Koerper, Inhaltstyp) eines Formulars mit einer Datei."""
    grenze = uuid.uuid4().hex
    teile = [f'--{grenze}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
             for k, v in felder.items()]
    teile += [f'--{grenze}\r\nContent-Disposition: form-data; name="datei"; filename="{datei[0]}"\r\n'
              "Content-Type: application/octet-stream\r\n\r\n".encode(), datei[1], f"\r\n--{grenze}--\r\n".encode()]
    return b"".join(teile), "multipart/form-data; boundary=" + grenze


def netz(wirt, port):
    """Ein Rufer ueber HTTP: (weg, felder, datei, json) -> (Code, Koerper, Kopfzeilen)."""
    def ruf(weg, felder=None, datei=None, js=None):
        koerper, art = (json.dumps(js).encode(), "application/json") if js is not None else formular(felder or {}, datei)
        v = http.client.HTTPConnection(wirt, port, timeout=900)
        try:
            v.request("POST", weg, koerper, {"Content-Type": art, "Sec-Fetch-Site": "same-origin"})
            a = v.getresponse()
            return a.status, a.read(), dict(a.getheaders())
        finally:
            v.close()
    return ruf


class Speicher:
    """Hoechster Arbeitsspeicher des Containers, ohne den Zwischenspeicher der Platte."""

    def __init__(self, datei="/sys/fs/cgroup/memory.stat"):
        self.datei, self.spitze, self.ende = Path(datei), 0, threading.Event()

    def _messen(self):
        while not self.ende.wait(0.2):
            for z in self.datei.read_text().splitlines():
                if z.startswith("anon "):
                    self.spitze = max(self.spitze, int(z.split()[1]))

    def __enter__(self):
        if self.datei.is_file():
            threading.Thread(target=self._messen, daemon=True).start()
        return self

    def __exit__(self, *_):
        self.ende.set()


def _gut(antwort, was):
    code, koerper, kopf = antwort
    if code != 200:
        raise RuntimeError(f"{was}: {code} {koerper[:200]!r}")
    return koerper, kopf


def ablauf(ruf, dateien, melden=lambda _: None):
    """Eine Gruppe ganz durch: lesen, zusammen maskieren, jede Datei bauen und zurueckwandeln.

    PDF kommen ohne Platzhalter zurueck (leerer Balken), die anderen mit; nur
    von dort fuehrt ein Weg zurueck. -> (Zeiten, Woerterbuch, Text, Ergebnisse)
    """
    zeiten = {}

    def schritt(name, weg, was, **mehr):
        beginn = time.perf_counter()
        aus = _gut(ruf(weg, **mehr), was)
        zeiten[name] = zeiten.get(name, 0.0) + time.perf_counter() - beginn
        melden(f"{was}: {time.perf_counter() - beginn:.1f} s")
        return aus

    texte = [json.loads(schritt("lesen", "/api/lesen", f"{d[0]} lesen", datei=d, felder={"ganz": "1"})[0])["original"] for d in dateien]
    m = json.loads(schritt("maskieren", "/api/anonymisieren", "maskieren",
                           js={"text": "\n\n".join(texte), "sprache": "de", "ohne": []})[0])
    wb = m["woerterbuch"]
    ergebnisse = {}
    for name, daten in dateien:
        ist_pdf = name.endswith(".pdf")
        neu, kopf = schritt("datei", "/api/dokument", f"{name} bauen", datei=(name, daten),
                            felder={"woerterbuch": json.dumps(wb), "tags": "0" if ist_pdf else "1"})
        zurueck = b""
        if not ist_pdf:
            zurueck, _ = schritt("zurueck", "/api/dokument-zurueck", f"{name} zurueck", datei=(name, neu),
                                 felder={"woerterbuch": json.dumps(wb)})
        rest = {k.lower(): v for k, v in kopf.items()}.get("x-maschera-rest", "")
        ergebnisse[name] = (neu, zurueck, rest)
    return zeiten, wb, m, ergebnisse


def haupt(eingabe):
    """Gruppen als ZIP in `eingabe`, Ergebnisse als ZIP auf der Ausgabe."""
    with zipfile.ZipFile(io.BytesIO(eingabe)) as ein:
        auftrag = json.loads(ein.read("auftrag.json"))
        gruppen = {g: [(n, ein.read(f"{g}/{n}")) for n in namen] for g, namen in auftrag["gruppen"].items()}
    puffer, bericht = io.BytesIO(), {}
    with zipfile.ZipFile(puffer, "w") as aus:
        for g, dateien in gruppen.items():
            with Speicher(*auftrag["speicher"]) as s:
                try:
                    zeiten, wb, m, erg = ablauf(netz(auftrag["wirt"], auftrag["port"]), dateien,
                                                lambda z, g=g: print(f"   {g}: {z}", file=sys.stderr, flush=True))
                except (RuntimeError, OSError) as e:
                    bericht[g] = {"fehler": str(e)}
                    continue
            bericht[g] = {"zeiten": zeiten, "speicher": s.spitze, "rest": {n: e[2] for n, e in erg.items()}}
            aus.writestr(f"{g}/antwort.json", json.dumps({"woerterbuch": wb, "antwort": m}))
            for n, (neu, zurueck, _) in erg.items():
                aus.writestr(f"{g}/neu/{n}", neu)
                aus.writestr(f"{g}/zurueck/{n}", zurueck)
        aus.writestr("bericht.json", json.dumps(bericht))
    sys.stdout.buffer.write(puffer.getvalue())


if __name__ == "__main__":
    haupt(sys.stdin.buffer.read())
