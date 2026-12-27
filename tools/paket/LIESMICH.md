# MASCHERA verpacken — Docker, AppImage, Flatpak

Die Fassung steht an einer Stelle: `VERSION` in `app/serve.py`. Alle
Bauskripte lesen sie dort über `tools/paket/fassung.fish`.

Wer MASCHERA in einer Organisation betreibt, beginnt mit
[`docs/SERVERBETRIEB.md`](../../docs/SERVERBETRIEB.md) (englisch
[`docs/SERVER_SETUP.md`](../../docs/SERVER_SETUP.md), französisch
[`docs/GUIDE_SERVEUR.md`](../../docs/GUIDE_SERVEUR.md), italienisch
[`docs/GUIDA_SERVER.md`](../../docs/GUIDA_SERVER.md)) und dem Datenblatt
[`docs/DATENBLATT.md`](../../docs/DATENBLATT.md). Diese Datei beschreibt den Bau.

| | |
|---|---|
| `Dockerfile` | das Abbild. Bau-Kontext ist der **Projektstamm** |
| `compose.yaml` | Betrieb mit Docker Compose. Port nur auf 127.0.0.1 |
| `bauen.fish` | baut das Abbild und hinterlegt die Fassung für `compose` |
| `requirements-paket.txt` | die Laufzeit des Pakets, ohne torch |
| `requirements-*.txt` | was jeder Bauweg braucht, mit Untergrenzen |
| `sperren.fish` | erzeugt daraus die Sperrlisten in `sperre/`: feste Fassungen mit sha256 |
| `sperre/` | was **wirklich** installiert wird; Docker, AppImage, Windows und macOS nehmen nur diese (seit 2.8.0); das Flatpak ist über `flatpak-python-deps.json` mit Prüfsummen festgelegt, aufgelöst mit den Sperrlisten als Vorgabe (`flatpak_deps.py`, seit 2.9.0) |
| `sbom_liste.py` | die SBOM-Liste aus dem, was PyInstaller eingepackt hat |
| `appimage_bauen.fish` | baut die AppImage nach `dist/` |
| `AppRun`, `maschera.desktop` | der Start der AppImage |
| `ch.maschera.Maschera.yml` | das Flatpak |
| `.dockerignore` | im Projektstamm. **Eine Sperre, keine Aufräumhilfe** |

---

## Docker

### Das Modell holen

Die Gewichte sind nicht im Repository — 1,2 GB gehören nicht in Git. Das
Abbild erwartet sie unter `runs/ch-v83` im Projektstamm:

```fish
hf download semprerudi/maschera-ch-v83 --local-dir runs/ch-v83
```

`.dockerignore` lässt aus `runs/` **nur** dieses eine Verzeichnis in den
Bau-Kontext.

### Bauen

```fish
fish tools/paket/bauen.fish
```

**Rund 1,3 GB ausgepackt.** `docker images` zeigt je nach Einstellung 2,3 GB, weil neuere
Fassungen von Docker die gepackten Schichten dazuzählen. Woraus (gemessen am 26.12.2026):

| | |
|---|---|
| `onnx/ch-v83` | 874 MB, das Modell als ONNX |
| Abhängigkeiten | 292 MB, darin onnxruntime, PyMuPDF und numpy |
| Grundabbild mit Python | rund 135 MB |
| MASCHERA selbst | rund 15 MB, davon 10 MB Sprachdaten der Texterkennung und Kern |

⚠️ **PyTorch ist seit 2.10.0 nicht mehr dabei** (EN-039). Es rechnet nur beim Bauen: Die Stufe `onnx`
im `Dockerfile` exportiert das Modell und vergleicht das Ergebnis streng mit dem Original.
Weicht es ab, bricht der Bau ab.

⚠️ **Der Benutzer wird VOR dem Kopieren angelegt** und mit `--chown`
kopiert. Ein `chown -R` danach ändert jede Datei, und Docker schriebe
das ganze Modell ein zweites Mal in eine neue Schicht.

### Betreiben

```fish
docker compose -f tools/paket/compose.yaml up -d
```

Danach hört der Dienst auf `127.0.0.1:4141` **des Wirts** — und sonst
nirgends.

### Prüfen, dass es wirklich läuft

```fish
docker inspect --format '{{.State.Health.Status}}' maschera
```

Und die Kette selbst — die Prüfsumme muss greifen, nicht nur das Modell:

```fish
curl -s -X POST -H "Content-Type: application/json" \
  -d '{"text":"Planzer Paket AG in Lugano, AHV 756.9217.0769.85"}' \
  http://127.0.0.1:4141/api/anonymisieren
```

Erwartet: `[ORG_1], AHV [AHVN13_1]`.

Und dass die Einstellungen einen Neustart überleben:

```fish
curl -s -X PUT -H "Content-Type: application/json" \
  -d '{"vorlagen":[{"name":"Probe","text":"kurz"}]}' \
  http://127.0.0.1:4141/api/vorlagen
and docker compose -f tools/paket/compose.yaml restart
and curl -s http://127.0.0.1:4141/api/vorlagen
```

Das Verzeichnis für die Einstellungen muss im Abbild existieren und dem
Benutzer `maschera` gehören, **bevor** `VOLUME` es benennt — sonst legt
Docker das Volumen als root an, und der Dienst darf nicht hineinschreiben.

### Aktualisieren

Am einfachsten wird dort gebaut, wo der Dienst läuft:

```fish
git pull
and fish tools/paket/bauen.fish
and docker compose -f tools/paket/compose.yaml up -d
```

Soll dort nicht gebaut werden:

```fish
docker save maschera:<fassung> | zstd -T0 \
  | ssh <ziel> 'zstd -d | docker load'
```

---

## ⚠️ Was der Betrieb auf einem anderen Rechner ändert

MASCHERA ist dafür entworfen, dass **der Klartext auf der Maschine
bleibt, auf der die Datei liegt.** Läuft der Dienst auf einem anderen
Rechner, gilt das nicht mehr — die Dokumente reisen dorthin. Das ist
kein Fehler, aber ein anderes Sicherheitsmodell, und es gehört gewusst
statt vorausgesetzt.

| | |
|---|---|
| **Keine Anmeldung** | Das Werkzeug hat keine. `app/oberflaeche.py` warnt beim Start ausdrücklich. Ohne Proxy mit Anmeldung kann jeder, der den Namen kennt, Personendaten hochladen |
| **Einstellungen je Benutzer nur mit Anmelde-Proxy** | Ohne `MASCHERA_BENUTZER_KOPF` liegen Regeln, Vorlagen und Vorlieben in **einem** Verzeichnis, und bei mehreren Nutzern sieht jeder die aller. Seit 2.9.0 hat mit der Variablen jeder seinen eigenen Ordner, siehe «Benutzer» unten |
| **Ein Dokument zur Zeit** | Eine Sperre um die ganze Kette. Zwei gleichzeitige Anfragen warten aufeinander |

### Die wichtigste Zeile

```yaml
ports:
  - "127.0.0.1:4141:4141"
```

Ohne das `127.0.0.1:` veröffentlicht Docker den Port auf **allen**
Schnittstellen — **und zwar an der Firewall vorbei**, weil Docker seine
Regeln in die Kette `DOCKER` einhängt und nicht in `INPUT`. Eine
ufw-Regel, die den Port sperrt, wirkt dann nicht. Das ist der häufigste
Weg, einen Dienst versehentlich ins Netz zu stellen, und er sieht in der
Konfiguration nach nichts aus.

Der Dienst bindet **im Container** auf `0.0.0.0` — das muss er, sonst ist
er nicht einmal für den Proxy davor erreichbar. Der Schutz sitzt eine
Ebene höher.

### Der Proxy davor

Wer MASCHERA im Netz anbietet, stellt einen Reverse Proxy **mit
Anmeldung** davor und trägt dessen Namen in `MASCHERA_WIRT` ein
(`tools/paket/.env`, Vorlage `.env.beispiel`). Der Dienst weist jeden
Namen ab, den er nicht kennt — Schutz gegen DNS-Rebinding.

Ein Beispiel mit Caddy:

```caddyfile
maschera.example.ch {
    basicauth {
        # Hash erzeugen mit: caddy hash-password
        anwender <BCRYPT-HASH>
    }
    # 100 MB, mehr als die 80 MB von MASCHERA: grosse PDF und Mailarchive laufen sonst in ein 413,
    # und die Meldung sagt dann nicht, woran es lag.
    request_body {
        max_size 100MB
    }
    reverse_proxy 127.0.0.1:4141
}
```

⚠️ **`basicauth` ist das Mindeste, nicht das Richtige.** Es schützt gegen
Vorbeikommende, nicht gegen einen ernsthaften Angreifer, und es hat keine
Sitzungsverwaltung. Für ein Werkzeug, das Personendaten entgegennimmt,
ist eine echte Anmeldung — OIDC, mTLS, oder gar kein öffentlicher Name —
der Massstab.

⚠️ **Prüfen, dass die Anmeldung wirklich greift.** Bei manchen Proxys
lässt ein falsch geschriebener Name einer Middleware die Anfrage still
durch — die Anmeldung fehlt dann einfach, ohne Fehlermeldung. Nach dem
ersten Start von aussen aufrufen: es muss eine Anmeldung kommen, nicht
die Anwendung.

---

### Benutzer: eigene Einstellungen je Person (seit 2.9.0)

Steht ein Anmelde-Proxy vor dem Dienst, reicht er meist den Namen des
angemeldeten Benutzers in einer Kopfzeile weiter. `MASCHERA_BENUTZER_KOPF`
nennt diese Kopfzeile; dann hat jeder Benutzer eigene Vorlagen, Regeln,
Klartext-Vorlieben und Einstellungen, abgelegt im Volumen unter
`benutzer/<name>/`:

| Proxy | Kopfzeile | Was es dort braucht |
|---|---|---|
| oauth2-proxy | `X-Forwarded-User` | `--pass-user-headers` (Vorgabe) |
| Authelia, Authentik | `Remote-User` | Traefik: `authResponseHeaders=Remote-User` |
| Traefik ForwardAuth allgemein | die durchgereichte | `authResponseHeaders` |
| nginx `auth_request` | frei gewählt | `auth_request_set` und `proxy_set_header` |

```sh
MASCHERA_WIRT=maschera.firma.ch
MASCHERA_BENUTZER_KOPF=X-Forwarded-User
```

- **Ohne gültige Kopfzeile antwortet der Dienst auf alles mit 403**
  (`benutzer_fehlt`). Das ist Absicht: ein Proxy, der die Kopfzeile nicht
  setzt, fällt sofort auf, statt still alle in einen Ordner zu legen.
- Der Ordnername ist der Benutzername klein geschrieben, wenn er nur aus
  a bis z, Ziffern und `. _ @ -` besteht (ohne Umlaute), sonst `_` und eine
  Prüfsumme; `pfade.ordnername('Name')` im Container nennt ihn. Wer
  austritt: seinen Ordner im Volumen löschen.
- `MASCHERA_REGELN` oder `--regeln` zusammen mit der Variablen bricht den
  Start ab: ein fester Regelpfad gälte für alle.

⚠️ **Der Dienst glaubt der Kopfzeile, weil er nur über den Proxy
erreichbar ist.** Zwei Dinge müssen deshalb stimmen: der Port hängt an
`127.0.0.1` (siehe «Die wichtigste Zeile»), und der Proxy setzt die
Kopfzeile selbst und **überschreibt** eine, die der Browser mitschickt.
Sonst kann sich jeder als jeder ausgeben. Nach dem Einrichten von
aussen prüfen: `curl -H "X-Forwarded-User: test" https://maschera.firma.ch/`
muss bei der Anmeldung landen, nicht in der Oberfläche.

### Vorgaben der IT (seit 2.9.0)

Was die IT für alle festlegt und kein Benutzer ändern kann, liegt in einem
Ordner, schreibgeschützt eingehängt nach `/etc/maschera` (oder wohin
`MASCHERA_VORGABEN` zeigt):

```yaml
volumes:
  - ./vorgaben:/etc/maschera:ro
```

`vorgaben.json`, jedes Feld ist freiwillig:

```json
{ "update_suche": false,
  "pflicht_tags": ["FULLNAME", "GIVENNAME", "AHVN13", "IBAN"],
  "hinweis": { "de": "Bitte die KI-Weisung beachten.",
               "fr": "Merci de respecter la directive sur l'IA.",
               "it": "Si prega di rispettare la direttiva sull'IA.",
               "en": "Please follow the AI policy." },
  "hinweis_link": "https://intranet.firma.ch/ki-weisung",
  "dienste": [ { "id": "copilot", "name": "Copilot",
                 "url": "https://copilot.firma.ch" } ] }
```

| Feld | Wirkung |
|---|---|
| `update_suche` | `false` schaltet «Nach Updates suchen» ab; der Dienst fragt nie bei GitHub |
| `pflicht_tags` | diese Tags kann niemand auf Klartext stellen, auch nicht für ein einzelnes Dokument |
| `hinweis`, `hinweis_link` | ein Satz je Sprache und ein Link, etwa auf die KI-Weisung der Firma |
| `dienste` | nur diese KI-Dienste stehen im Menü «Dienst öffnen» |

Dazu `regeln.yaml` im Format der eigenen Regeln (Kundennummern,
Dossiernummern): sie gelten bei allen und lassen sich nicht abschalten.
Die eigenen Regeln jedes Benutzers kommen dazu.

- **Gelesen beim Start.** Nach einer Änderung den Dienst neu starten.
- **Ein Fehler bricht den Start ab**, mit dem Grund in der Startmeldung
  (`docker logs maschera`): ein Tippfehler im Feldnamen, ein unbekannter
  Tag, ein Link ohne `https`. So gilt nie still eine Vorgabe nicht.
- Die Tagnamen stehen in `specs/erzeugt/tags.md` und unter `/api/tags`.

## Was im Abbild NICHT ist

| | warum |
|---|---|
| `packs/*/nomenclatures/` | rund 100 MB, und **die Laufzeit liest sie nicht**. Nur `packs/ch/generators/injector.py` greift darauf zu, und der erzeugt synthetische Trainingsdaten |
| `runs/*` ausser `ch-v83` | andere Trainingsläufe |
| `release/` | der ONNX-Bau |
| `*.jsonl` | Trainingsdaten |
| `tests/`, `docs/`, `beispiele/` | Entwicklung |

Aus `tools/` geht seit 2.7.0 **nichts** mit: Dokumentleser, Mitschreiber und
`TorchScorer` liegen in `core/`. `tests/test_verpackung.py` Punkt 12 hält fest, dass
`app/` nichts aus `tools/` importiert und keine Verpackung etwas daraus mitnimmt.

---

## Die AppImage

```fish
fish tools/paket/appimage_bauen.fish
```

Ergebnis: `dist/MASCHERA-<fassung>-x86_64.AppImage`, **rund 1,1 GB**.
Eine Datei, kein root, kein Paketmanager, läuft auf Arch wie auf Ubuntu.

Braucht `appimagetool` und `uv`, und das Modell unter `runs/ch-v83`
wie beim Docker-Bau.

⚠️ **Warum `uv` und nicht das System-Python.** Eine AppImage wird zur
Laufzeit unter `/tmp/.mount_XXXXXX` eingehängt — der Pfad ist bei jedem
Start ein anderer. Ein `venv` trägt seinen Pfad **absolut** in
`pyvenv.cfg` und in jedem Startskript; er wäre nach dem Einhängen kaputt.
`uv` liefert ein eigenständiges, verschiebbares CPython, und die Pakete
gehen über `pip install --target` in ein Verzeichnis, das `AppRun` per
`PYTHONPATH` findet. Beides überlebt den Ortswechsel.

⚠️ **`HF_HUB_OFFLINE=1` und `TRANSFORMERS_OFFLINE=1` in `AppRun`.** Ohne
sie fragt `transformers` beim Start den Hub — ein Netzzugriff, den
dieses Werkzeug nicht macht.

⚠️ **Die AppImage öffnet ein eigenes Fenster, keinen Browser.**
`app/fenster.py` trägt den Dienst in einem Faden und das Fenster im
Hauptprogramm. Das ist kein Aussehen: MASCHERA verspricht, dass nichts
das Gerät verlässt, und ein Fenster mit Adresszeile, Lesezeichen und
Verlauf sagt das Gegenteil. Fehlt `pywebview`, **sagt** `fenster.py` das,
statt still in den Browser auszuweichen. `--im-browser` gibt es als
ausdrückliche Wahl.

Für Aktualisierungen über Gearlever und andere AppImage-Verwalter:
`MASCHERA_UPDATE_URL` in `tools/paket/.env` (siehe `.env.beispiel`).

### Adresse und Port

Beide kommen aus `~/.config/maschera/einstellungen.json` — **derselben
Datei**, die die Oberfläche unter «Einstellungen» schreibt. Vorgabe
`127.0.0.1:4141`. `tests/test_fenster.py` Punkt 5 hält fest, dass das
Fenster keinen eigenen Port wählt.

Lässt sich dort nicht binden — meist, weil MASCHERA schon läuft oder das
Docker-Paket den Port hält —, kommt ein kleiner Dialog: Adresse als
Textfeld, Port als Drehfeld, vorbelegt mit dem nächsten freien. **Die
Wahl wird sofort gesichert** und gilt beim nächsten Start.

⚠️ **Geprüft wird BINDEN, nicht Antworten.** Ein Port kann von einem
Dienst gehalten werden, der nicht antwortet, und dann scheitert der
Start trotzdem. **Beim Drücken wird nochmals geprüft:** zwischen
Vorschlag und Klick können Sekunden liegen.

---

## Flatpak

`ch.maschera.Maschera.yml` baut ein Flatpak für Debian, Ubuntu, Fedora,
openSUSE und alle anderen Distributionen mit Flatpak. Das Modell fährt
nicht mit: der erste Start holt es und **fragt vorher** — mit Quelle,
Grösse und Ziel.

⚠️ **Kein `.deb`, und der Grund ist gemessen.** Debian und Ubuntu
paketieren PyTorch, transformers und tokenizers nicht — ein `.deb` kann
seine Hauptabhängigkeit also nicht aus dem System beziehen. Das Flatpak
bringt seine Laufzeit selbst mit und deckt dieselben Distributionen in
**einem** Bauweg.

---

## Windows und macOS

`WINDOWS.md` und `MACOS.md` sind die Drehbücher dafür — Reihenfolge und
Begründung. Beide sind **noch nicht gelaufen**; jede sagt in ihrem
Abschnitt 6 ausdrücklich, was feststeht und was auf der Maschine erst
gemessen werden muss.
