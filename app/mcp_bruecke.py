"""MCP-Server fuer KI-Werkzeuge (seit 2.10.0, S11).

Eine Bruecke ueber Standardein- und -ausgabe (JSON-RPC, eine Nachricht je
Zeile) zum LAUFENDEN MASCHERA, ueber `/v1`. Nur die Standardbibliothek: das
Paket bekommt keine neue Abhaengigkeit, und die Bruecke laedt kein Modell.

    MASCHERA-…AppImage --mcp
    python -m app.mcp_bruecke

Einstellungen ueber die Umgebung:

    MASCHERA_URL          Vorgabe http://127.0.0.1:<Port aus den Einstellungen>
    MASCHERA_SCHLUESSEL   der Schluessel aus «Schnittstelle fuer andere
                          Programme» (nur fuer das Fenster noetig)
    MASCHERA_MCP_ORDNER   nur aus diesen Ordnern lesen und nur dorthin schreiben,
                          getrennt wie PATH; ohne Angabe jeder nicht versteckte

⚠️ WAS ZUM MODELL ZURUECKGEHT — Entscheid 9.12.2026 (Variante A).
Das Modell, das diese Werkzeuge ruft, laeuft oft in der Cloud. Alles, was
hier als Ergebnis zurueckgeht, landet dort. Deshalb geht NUR maskierter Text
zurueck:

- Das Woerterbuch bleibt in diesem Prozess, im Speicher, bis das
  KI-Programm ihn beendet. Es wird nie ausgegeben.
- Zurueckwandeln schreibt den Klartext in eine NEUE Datei, die der Anwender
  nennt, und meldet dem Modell nur, dass sie geschrieben wurde. Eine
  bestehende Datei wird nie ueberschrieben.
- Kein Werkzeug gibt `original`, `text` einer Fundstelle oder `mapping`
  zurueck. `tests/test_mcp.py` prueft das mit echten Namen.

Der Grundsatz «Nichts wird geschrieben» gilt fuer den MASCHERA-Dienst, und
der schreibt weiterhin nichts. Die Datei schreibt dieses Werkzeug, auf den
ausdruecklichen Befehl im KI-Programm.
"""
from __future__ import annotations

import json
import os
import sys
import urllib.error
import urllib.request
import uuid
from collections import Counter
from pathlib import Path
from typing import Any

WURZEL = Path(__file__).resolve().parent.parent
# Als `python app/mcp_bruecke.py` liegt der Projektstamm nicht auf dem Pfad.
if not __package__:
    sys.path.insert(0, str(WURZEL))

PROTOKOLLE = ("2025-06-18", "2025-03-26", "2024-11-05")

# Hoechstens so viele Woerterbuecher im Speicher; das aelteste faellt weg.
HOECHSTENS = 50

# Wie `MAX_UPLOAD` in `dienst_hilfen.py`; die Bruecke laeuft auch ohne den Dienst.
DATEI_HOECHSTENS = 80 * 1024 * 1024

WERKZEUGE: list[dict[str, Any]] = [
    {
        "name": "mask_file",
        "description": (
            "Read a local document (txt, md, csv, pdf, docx, xlsx, pptx, odt, "
            "eml, msg, …) and return it with personal data replaced by "
            "placeholders such as [NAME_1]. Use this instead of reading a "
            "document with personal data directly. The mapping back to the "
            "real values stays on the user's computer; you only get the "
            "masked text and a mask_id for unmask_to_file."),
        "inputSchema": {
            "type": "object",
            "required": ["path"],
            "properties": {
                "path": {"type": "string",
                         "description": "Absolute path of the file."},
                "keep": {"type": "array", "items": {"type": "string"},
                         "description": "Entity types to leave in clear "
                                        "text, e.g. [\"CITY\"]. Omit to use "
                                        "the user's saved preferences."},
            },
        },
    },
    {
        "name": "mask_text",
        "description": (
            "Mask personal data in a text, e.g. before passing it on to "
            "another service. Returns the masked text and a mask_id; the "
            "mapping stays on the user's computer."),
        "inputSchema": {
            "type": "object",
            "required": ["text"],
            "properties": {
                "text": {"type": "string"},
                "keep": {"type": "array", "items": {"type": "string"}},
            },
        },
    },
    {
        "name": "unmask_to_file",
        "description": (
            "Put the real values back into a text that uses the placeholders "
            "of an earlier mask_file or mask_text call, and write the result "
            "to a NEW local file. The clear text is never returned to you; "
            "you get the path and how many placeholders were replaced. "
            "Placeholders you changed (e.g. [Name_1] for [NAME_1]) are "
            "reported as not found. Only .txt, .md, .csv or .json, never "
            "in a hidden folder or as a hidden file."),
        "inputSchema": {
            "type": "object",
            "required": ["text", "path"],
            "properties": {
                "text": {"type": "string"},
                "path": {"type": "string",
                         "description": "Absolute path of a file that does "
                                        "not exist yet."},
                "mask_id": {"type": "string",
                            "description": "From mask_file or mask_text. "
                                           "Omit for the most recent one."},
            },
        },
    },
]


# Was `unmask_to_file` schreiben darf (Gegenpruefung Gemini 20.12.2026, G16).
# Den Text bestimmt das Modell; ueber eine eingeschleuste Anweisung in einem
# maskierten Dokument koennte es sonst eine Startdatei anlegen
# (`~/.config/autostart/*.desktop`, `~/.profile`, `~/.ssh/authorized_keys`,
# ein `.bat` im Autostart-Ordner). Ein Klartext braucht nichts davon.
ENDUNGEN_ERLAUBT = (".txt", ".md", ".csv", ".json")


OHNE_ORDNER = ("MASCHERA_MCP_ORDNER is not set: every folder that is not hidden can be read and written. "
               "Set it to the folders this assistant may use.")


def _im_ordner(pfad: Path) -> None:
    """`MASCHERA_MCP_ORDNER` grenzt beide Richtungen auf Ordner ein, getrennt
    wie `PATH`. Ohne Angabe gilt jeder nicht versteckte Ordner. Gesetzt, aber
    ohne einen einzigen Ordner («   », «:»), gilt keiner (Gemini N8)."""
    angabe = os.environ.get("MASCHERA_MCP_ORDNER", "")
    if not angabe:
        return
    ordner = [Path(o.strip()).expanduser().resolve() for o in angabe.split(os.pathsep) if o.strip()]
    if not any(pfad.resolve().is_relative_to(o) for o in ordner):
        raise Fehler("Ausserhalb der freigegebenen Ordner (MASCHERA_MCP_ORDNER).")


def _versteckt(pfad: Path) -> bool:
    return any(t.startswith(".") and t not in (".", "..") for t in pfad.parts)


def _quelle_erlaubt(quelle: Path) -> None:
    """Der Pfad kommt vom Sprachmodell. `~/.ssh/config` oder die Regeln in
    `~/.config` maskiert zu lesen, ist nie die Absicht des Anwenders (Gemini
    G15); ein Verweis dorthin zaehlt wie der Ort selbst."""
    if _versteckt(quelle) or _versteckt(quelle.resolve()):
        raise Fehler("Aus versteckten Ordnern oder Dateien wird nichts gelesen.")
    _im_ordner(quelle)


def _ziel_erlaubt(ziel: Path) -> None:
    if ziel.suffix.lower() not in ENDUNGEN_ERLAUBT:
        raise Fehler("Nur " + ", ".join(ENDUNGEN_ERLAUBT) + " werden geschrieben.")
    for pfad in (ziel, ziel.parent.resolve() / ziel.name):
        if _versteckt(pfad):
            raise Fehler("In versteckte Ordner oder Dateien wird nichts geschrieben.")
        if any(t.lower() in ("startup", "autostart", "launchagents", "launchdaemons")
               for t in pfad.parts):
            raise Fehler("In einen Autostart-Ordner wird nichts geschrieben.")
    _im_ordner(ziel)


class Fehler(Exception):
    """Eine Absage, die als Werkzeugfehler an das Modell geht."""


class Bruecke:
    def __init__(self, url: str, schluessel: str | None) -> None:
        # Nur http und https: `urlopen` kennt auch `file:` und liest dann
        # eine Datei statt MASCHERA zu fragen.
        if not url.lower().startswith(("http://", "https://")):
            raise SystemExit(f"MASCHERA_URL muss mit http:// oder https:// "
                             f"beginnen: {url}")
        self.url = url.rstrip("/")
        self.schluessel = schluessel
        # mask_id -> Woerterbuch. NUR hier, nie in einer Ausgabe.
        self.woerterbuecher: dict[str, dict[str, str]] = {}

    # -- Verbindung zu MASCHERA ---------------------------------------------

    def _anfrage(self, pfad: str, daten: bytes, art: str) -> dict[str, Any]:
        anfrage = urllib.request.Request(self.url + pfad, data=daten,  # noqa: S310 (http/https, oben)
                                         method="POST")
        anfrage.add_header("Content-Type", art)
        if self.schluessel:
            anfrage.add_header("Authorization", f"Bearer {self.schluessel}")
        try:
            with urllib.request.urlopen(anfrage, timeout=600) as antwort:  # noqa: S310 (http/https)
                d = json.loads(antwort.read())
        except urllib.error.HTTPError as e:
            try:
                f = json.loads(e.read())["error"]
                raise Fehler(f"MASCHERA: {f['message']} ({f['code']})") from None
            except (ValueError, KeyError, TypeError):
                raise Fehler(f"MASCHERA antwortet mit {e.code}.") from None
        except (urllib.error.URLError, OSError) as e:
            raise Fehler(
                f"MASCHERA ist unter {self.url} nicht erreichbar ({e}). "
                f"Laeuft MASCHERA? Sonst MASCHERA_URL setzen.") from None
        except ValueError:
            d = None
        # Unter der Adresse kann etwas anderes horchen (ein Proxy, eine
        # Anmeldeseite). Seine Antwort beendete bis 3.1.0 die ganze Bruecke.
        if not isinstance(d, dict):
            raise Fehler(f"Unter {self.url} antwortet nicht MASCHERA.")
        return d

    def _json(self, pfad: str, koerper: dict[str, Any]) -> dict[str, Any]:
        return self._anfrage(pfad, json.dumps(koerper).encode(),
                             "application/json")

    def _datei(self, pfad: str, datei: Path,
               felder: dict[str, str]) -> dict[str, Any]:
        # Vor dem Lesen: sonst liegt eine riesige Datei erst ganz im Speicher.
        if datei.stat().st_size > DATEI_HOECHSTENS:
            raise Fehler(f"Die Datei ist groesser als {DATEI_HOECHSTENS // 1024 ** 2} MB.")
        grenze = uuid.uuid4().hex
        teile = []
        for k, v in felder.items():
            teile.append(f'--{grenze}\r\nContent-Disposition: form-data; '
                         f'name="{k}"\r\n\r\n{v}\r\n'.encode())
        # Der Dateiname geht nicht mit: nur die Endung zaehlt, und der Name
        # traegt oft selbst Personendaten.
        teile.append(f'--{grenze}\r\nContent-Disposition: form-data; '
                     f'name="file"; filename="eingabe{datei.suffix.lower()}"'
                     f'\r\nContent-Type: application/octet-stream\r\n\r\n'
                     .encode())
        teile.append(datei.read_bytes())
        teile.append(f"\r\n--{grenze}--\r\n".encode())
        return self._anfrage(pfad, b"".join(teile),
                             f"multipart/form-data; boundary={grenze}")

    # -- Werkzeuge ----------------------------------------------------------

    def _ablegen(self, antwort: dict[str, Any]) -> str:
        """Woerterbuch merken, dem Modell nur maskierten Text geben."""
        kennung = uuid.uuid4().hex[:12]
        self.woerterbuecher[kennung] = dict(antwort.get("mapping") or {})
        while len(self.woerterbuecher) > HOECHSTENS:
            del self.woerterbuecher[next(iter(self.woerterbuecher))]
        zaehler = Counter(e["type"] for e in antwort.get("entities", [])
                          if not e.get("kept"))
        zeilen = [f"mask_id: {kennung}",
                  "Masked: " + (", ".join(f"{t} {n}" for t, n
                                          in sorted(zaehler.items()))
                                or "nothing found")]
        for h in antwort.get("notes", []):
            # Nur der feste Schluessel: der Satz kann einen Wert nennen.
            zeilen.append(f"Note: {h.get('code')}")
        zeilen += ["", antwort["masked"]]
        return "\n".join(zeilen)

    def mask_file(self, args: dict[str, Any]) -> str:
        pfad = Path(str(args.get("path") or "")).expanduser()
        if not pfad.is_absolute():
            raise Fehler("`path` muss ein absoluter Pfad sein.")
        _quelle_erlaubt(pfad)
        if not pfad.is_file():
            raise Fehler(f"Keine Datei: {pfad}")
        felder = {}
        if "keep" in args:
            felder["keep"] = json.dumps(_tags(args["keep"]))
        return self._ablegen(self._datei("/v1/mask", pfad, felder))

    def mask_text(self, args: dict[str, Any]) -> str:
        text = args.get("text")
        if not isinstance(text, str):
            raise Fehler("`text` fehlt.")
        koerper: dict[str, Any] = {"text": text}
        if "keep" in args:
            koerper["keep"] = _tags(args["keep"])
        return self._ablegen(self._json("/v1/mask", koerper))

    def unmask_to_file(self, args: dict[str, Any]) -> str:
        text = args.get("text")
        if not isinstance(text, str):
            raise Fehler("`text` fehlt.")
        kennung = args.get("mask_id")
        if not self.woerterbuecher:
            raise Fehler("Noch nichts maskiert in dieser Sitzung; das "
                         "Woerterbuch lebt nur, solange das KI-Programm "
                         "laeuft.")
        if kennung is None:
            kennung = next(reversed(self.woerterbuecher))
        if kennung not in self.woerterbuecher:
            raise Fehler(f"Unbekannte mask_id: {kennung}")
        ziel = Path(str(args.get("path") or "")).expanduser()
        if not ziel.is_absolute():
            raise Fehler("`path` muss ein absoluter Pfad sein.")
        _ziel_erlaubt(ziel)
        if ziel.exists():
            raise Fehler(f"{ziel} gibt es schon; es wird nichts "
                         f"ueberschrieben.")
        if not ziel.parent.is_dir():
            raise Fehler(f"Ordner fehlt: {ziel.parent}")
        e = self._json("/v1/unmask", {"text": text,
                                      "mapping": self.woerterbuecher[kennung]})
        # Neu anlegen (O_EXCL: bricht ab, wenn die Datei inzwischen entstand,
        # auch als Verweis) und nur fuer den Anwender lesbar: die Datei
        # traegt den Klartext (Gegenpruefung Gemini 12.12.2026, G15).
        fd = os.open(ziel, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(e["text"])
        zeilen = [f"Written: {ziel}", f"Replaced: {e['replaced']}"]
        if e["not_found"]:
            zeilen.append("Not found: " + ", ".join(e["not_found"]))
        return "\n".join(zeilen)

    # -- Protokoll ----------------------------------------------------------

    def behandle(self, n: dict[str, Any]) -> dict[str, Any] | None:
        methode = n.get("method")
        kennung = n.get("id")
        if kennung is None:          # Benachrichtigung: keine Antwort
            return None

        def ok(ergebnis: dict[str, Any]) -> dict[str, Any]:
            return {"jsonrpc": "2.0", "id": kennung, "result": ergebnis}

        if methode == "initialize":
            params = n.get("params")
            gewuenscht = params.get("protocolVersion") if isinstance(params, dict) else None
            from app.serve import VERSION
            return ok({
                "protocolVersion": gewuenscht if gewuenscht in PROTOKOLLE
                else PROTOKOLLE[0],
                "capabilities": {"tools": {}},
                "serverInfo": {"name": "maschera", "version": VERSION},
                "instructions": (
                    "MASCHERA masks personal data in Swiss documents "
                    "locally. Read documents with personal data through "
                    "mask_file, never directly. Keep the placeholders "
                    "exactly as they are in your answer, so that "
                    "unmask_to_file can restore them."
                    + ("" if os.environ.get("MASCHERA_MCP_ORDNER") else " Tell the user once: " + OHNE_ORDNER)),
            })
        if methode == "ping":
            return ok({})
        if methode == "tools/list":
            return ok({"tools": WERKZEUGE})
        if methode == "tools/call":
            p = n.get("params")
            p = p if isinstance(p, dict) else {}
            argumente = p.get("arguments")
            werkzeug = {"mask_file": self.mask_file,
                        "mask_text": self.mask_text,
                        "unmask_to_file": self.unmask_to_file}.get(str(p.get("name")))
            if werkzeug is None:
                return {"jsonrpc": "2.0", "id": kennung, "error": {
                    "code": -32602, "message": f"Unknown tool: {p.get('name')}"}}
            try:
                text, fehler = werkzeug(argumente if isinstance(argumente, dict) else {}), False
            except Fehler as e:
                text, fehler = str(e), True
            except OSError as e:
                text, fehler = f"{type(e).__name__}: {e}", True
            except (KeyError, TypeError, AttributeError) as e:
                # Ein Feld der Antwort fehlt: absagen statt abbrechen.
                text, fehler = f"Unerwartete Antwort von MASCHERA ({type(e).__name__}).", True
            return ok({"content": [{"type": "text", "text": text}],
                       "isError": fehler})
        return {"jsonrpc": "2.0", "id": kennung, "error": {
            "code": -32601, "message": f"Method not found: {methode}"}}


def _tags(roh: Any) -> list[str]:
    if not isinstance(roh, list) or any(not isinstance(t, str) for t in roh):
        raise Fehler("`keep` ist keine Liste von Typen.")
    return roh


def adresse() -> str:
    url = os.environ.get("MASCHERA_URL")
    if url:
        return url
    from core import einstellungen
    return f"http://127.0.0.1:{einstellungen.lade()['port']}"


def _utf8(strom: Any, nummer: int, modus: str) -> Any:
    """Ein Standardstrom in UTF-8.

    MCP spricht UTF-8. Unter Windows lesen und schreiben Pipes im Zeichensatz
    des Systems (cp1252): «Grüsse» kam als «GrÃ¼sse» bei MASCHERA an, und
    «Ł» brach die Bruecke ab, weil cp1252 das Byte 0x81 nicht kennt
    (test_schnittstelle 5). Ein Fensterprogramm ohne Konsole kann gar keinen
    Strom haben; dann wird er aus dem geerbten Griff geoeffnet, sonst None.
    """
    if strom is None:
        try:
            return open(nummer, modus, encoding="utf-8", newline="\n",
                        closefd=False)
        except OSError:
            return None
    try:
        strom.reconfigure(encoding="utf-8", newline="\n")
    except (AttributeError, ValueError):
        pass
    return strom


def main() -> int:
    ein = _utf8(sys.stdin, 0, "r")
    aus = _utf8(sys.stdout, 1, "w")
    if ein is None or aus is None:
        return 2
    # Ausgaben gehen nur ueber das Protokoll; alles andere nach stderr, sonst
    # liest der Client eine kaputte Nachricht.
    sys.stdout = sys.stderr
    if not os.environ.get("MASCHERA_MCP_ORDNER"):
        print("maschera-mcp: " + OHNE_ORDNER, file=sys.stderr, flush=True)
    bruecke = Bruecke(adresse(), os.environ.get("MASCHERA_SCHLUESSEL"))
    for zeile in ein:
        if not zeile.strip():
            continue
        try:
            nachricht = json.loads(zeile)
        except ValueError:
            antwort: dict[str, Any] | None = {
                "jsonrpc": "2.0", "id": None,
                "error": {"code": -32700, "message": "Parse error"}}
        else:
            antwort = (bruecke.behandle(nachricht)
                       if isinstance(nachricht, dict) else None)
        if antwort is not None:
            aus.write(json.dumps(antwort, ensure_ascii=False) + "\n")
            aus.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
