# MASCHERA in einer Organisation betreiben

Diese Anleitung richtet MASCHERA als Docker-Dienst für mehrere Personen ein: hinter
der Anmeldung der Organisation, mit eigenen Einstellungen je Person und mit Vorgaben
der IT. Stand: Fassung 3.5.1. Englisch: [SERVER_SETUP.md](SERVER_SETUP.md),
französisch: [GUIDE_SERVEUR.md](GUIDE_SERVEUR.md), italienisch: [GUIDA_SERVER.md](GUIDA_SERVER.md).
Was der Dienst speichert und wohin er sich verbindet, steht im
[Datenblatt IT-Sicherheit](DATENBLATT.md).

## 1. Was Sie brauchen

- Einen Linux-Server mit Docker und Docker Compose, x86-64.
- Arbeitsspeicher: die Vorlage begrenzt den Dienst auf 6 GB (im Ruhezustand rund 2); dazu kommt der Proxy.
- Rund 5 GB Platz für das Abbild.
- Einen Namen im internen Netz, etwa `maschera.firma.ch`, mit TLS-Zertifikat.
- Eine Anmeldung, die einen Benutzernamen in einer Kopfzeile weiterreicht: oauth2-proxy
  (OIDC, etwa Entra ID), Authelia, Authentik oder `auth_request` in nginx.

Der Server braucht keine Verbindung ins Internet, ausser um das Abbild zu holen.

## 2. Das Abbild holen und prüfen

```sh
docker pull ghcr.io/semprerudi/maschera:3.5.1
```

Die Signatur zeigt, dass das Abbild aus dem Release-Ablauf des Repositorys stammt:

```sh
cosign verify ghcr.io/semprerudi/maschera:3.5.1 \
    --certificate-identity https://github.com/semprerudi/maschera/.github/workflows/release.yml@refs/tags/v3.5.1 \
    --certificate-oidc-issuer https://token.actions.githubusercontent.com
```

Ohne Internet auf dem Server: auf einem anderen Rechner holen und prüfen, dann mit
`docker save` und `docker load` hinübertragen.

## 3. Der Ordner auf dem Server

```
maschera/
├── compose.yaml
├── .env            die Geheimnisse des Proxys, nicht ins Repository
└── vorgaben/
    ├── vorgaben.json
    └── regeln.yaml  (freiwillig)
```

### `compose.yaml`

Ein Beispiel mit oauth2-proxy im selben Compose. MASCHERA selbst veröffentlicht
**keinen** Port; erreichbar ist es nur über den Proxy, und der nur an `127.0.0.1`.
Davor steht der TLS-Proxy, den Sie schon betreiben (nginx, Traefik, Caddy), und leitet
`https://maschera.firma.ch` an `127.0.0.1:4180` weiter.

```yaml
services:
  maschera:
    image: ghcr.io/semprerudi/maschera:3.5.1
    restart: unless-stopped
    environment:
      MASCHERA_WIRT: maschera.firma.ch
      MASCHERA_BENUTZER_KOPF: X-Forwarded-Email
    volumes:
      - maschera-config:/home/maschera/.config/maschera
      - ./vorgaben:/etc/maschera:ro
    read_only: true
    tmpfs:
      - /tmp:size=256m,mode=1777,noexec,nosuid,nodev
    security_opt:
      - no-new-privileges:true
    cap_drop:
      - ALL
    mem_limit: 6g

  anmeldung:
    image: quay.io/oauth2-proxy/oauth2-proxy:latest
    restart: unless-stopped
    ports:
      - "127.0.0.1:4180:4180"
    env_file: .env
    environment:
      OAUTH2_PROXY_HTTP_ADDRESS: 0.0.0.0:4180
      OAUTH2_PROXY_UPSTREAMS: http://maschera:4141
      OAUTH2_PROXY_PROVIDER: oidc
      OAUTH2_PROXY_REDIRECT_URL: https://maschera.firma.ch/oauth2/callback
      OAUTH2_PROXY_EMAIL_DOMAINS: firma.ch
      OAUTH2_PROXY_REVERSE_PROXY: "true"
      OAUTH2_PROXY_UPSTREAM_TIMEOUT: 900s

volumes:
  maschera-config:
```

**Speicher:** `mem_limit: 6g` lässt Platz für den Dienst samt Modell (rund 2 GB) und
einen grossen Scan: 76 MB mit 37 Seiten brauchten zusammen 5 GB. Ohne grosse Scans genügen 4 GB.
Mit weniger beendet der Kernel den Container, statt dass der Leser geordnet abbricht.

Und `.env`, mit den Werten aus der App-Registrierung bei Ihrem Anmeldedienst:

```sh
OAUTH2_PROXY_OIDC_ISSUER_URL=https://login.microsoftonline.com/<tenant-id>/v2.0
OAUTH2_PROXY_CLIENT_ID=<client-id>
OAUTH2_PROXY_CLIENT_SECRET=<client-secret>
OAUTH2_PROXY_COOKIE_SECRET=<32 zufällige Bytes, base64>
```

⚠️ **Der oauth2-proxy-Teil ist ein Beispiel**, nicht mit jedem Anmeldedienst geprüft.
Halten Sie sich bei den Feldnamen an die Dokumentation von oauth2-proxy und legen Sie
die Fassung fest, statt `latest` zu verwenden. Ob die Anmeldung wirklich greift, zeigt
die Abnahme in Abschnitt 5; ohne sie gehört der Dienst nicht in Betrieb.

**Andere Anmeldedienste:** wichtig sind nur zwei Dinge. MASCHERA ist ausschliesslich über
den Proxy erreichbar, und der Proxy setzt die Kopfzeile mit dem Benutzernamen selbst
und überschreibt eine, die der Browser mitschickt. Welche Kopfzeile welcher Dienst
verwendet (`Remote-User` bei Authelia und Authentik, `X-Forwarded-User` oder, wie im
Beispiel oben, `X-Forwarded-Email` bei oauth2-proxy), steht in [`tools/paket/LIESMICH.md`](../tools/paket/LIESMICH.md),
Abschnitt «Benutzer».

### Was die Variablen bewirken

| Variable | Wirkung |
|---|---|
| `MASCHERA_WIRT` | der Name, unter dem der Dienst aufgerufen wird. Jeder andere Name bekommt 403 |
| `MASCHERA_BENUTZER_KOPF` | die Kopfzeile mit dem Benutzernamen. Jede Person hat eigene Vorlagen, Regeln und Einstellungen in `benutzer/<name>/` im Volumen. Ohne gültige Kopfzeile antwortet der Dienst auf alles mit 403 |

Mit `X-Forwarded-Email` heisst der Ordner wie die Mailadresse, klein geschrieben. Das
macht ihn beim Austritt einer Person leicht zu finden.

## 4. Die Vorgaben der IT

`vorgaben/vorgaben.json`, jedes Feld ist freiwillig:

```json
{ "update_suche": false,
  "pflicht_tags": ["FULLNAME", "GIVENNAME", "AHVN13", "IBAN"],
  "hinweis": { "de": "Bitte beachten Sie die KI-Weisung.",
               "fr": "Veuillez respecter la directive sur l'IA.",
               "it": "Si prega di rispettare la direttiva sull'IA.",
               "en": "Please follow the AI policy." },
  "hinweis_link": "https://intranet.firma.ch/ki-weisung",
  "dienste": [ { "id": "copilot", "name": "Copilot",
                 "url": "https://copilot.microsoft.com" } ] }
```

| Feld | Wirkung |
|---|---|
| `update_suche` | `false`: «Nach Updates suchen» verschwindet, der Dienst fragt nie bei GitHub |
| `pflicht_tags` | diese Arten bleiben immer maskiert. Die Namen der Arten stehen in [`specs/erzeugt/tags.md`](../specs/erzeugt/tags.md) |
| `hinweis`, `hinweis_link` | ein Satz je Sprache, höchstens 500 Zeichen, und ein `https`-Verweis. Erscheint oben in der Oberfläche |
| `dienste` | nur diese KI-Dienste stehen zur Auswahl |

`vorgaben/regeln.yaml` nimmt eigene Muster der Organisation auf, im Format der eigenen
Regeln ([`specs/14_regeln.md`](../specs/14_regeln.md)). Sie gelten für alle und lassen
sich nicht abschalten.

Gelesen wird beim Start. **Ein Fehler in den Vorgaben bricht den Start ab**, mit dem
Grund im Protokoll (`docker compose logs maschera`). Nach einer Änderung:

```sh
docker compose restart maschera
```

## 5. Abnahme

Erst wenn alle Punkte stimmen, geht der Dienst in Betrieb.

**Der Dienst läuft:**

```sh
docker compose ps
```

`maschera` steht auf `healthy`. Kurz nach dem Start steht dort `starting`, solange
das Modell lädt.

**Die Erkennung arbeitet:**

```sh
docker compose exec maschera python -c "
import json, urllib.request as u
r = u.Request('http://127.0.0.1:4141/api/anonymisieren',
    data=json.dumps({'text': 'Planzer Paket AG in Lugano, AHV 756.9217.0769.85'}).encode(),
    headers={'Content-Type': 'application/json', 'X-Forwarded-Email': 'probe@firma.ch'})
print(json.load(u.urlopen(r))['maskiert'])"
```

Erwartet: `[ORG_1], AHV [AHVN13_1]`. Entscheidend ist, dass Firma und AHV-Nummer
ersetzt sind; das Modell zieht den Ort hier in die Firma.

**Ohne Anmeldung kommt niemand hinein.** Von einem anderen Rechner im Netz:

```sh
curl -sI https://maschera.firma.ch/
```

Die Antwort leitet zur Anmeldung weiter (Status 302 oder 401). Steht dort `200` und
MASCHERA antwortet, fehlt die Anmeldung: nicht in Betrieb nehmen.

**Eine gefälschte Kopfzeile hilft nicht:**

```sh
curl -sI -H "X-Forwarded-Email: chef@firma.ch" https://maschera.firma.ch/api/zustand
```

Auch hier eine Weiterleitung zur Anmeldung, nie eine Antwort von MASCHERA.

**MASCHERA ist am Proxy vorbei nicht erreichbar:**

```sh
curl -s --max-time 5 http://<server>:4141/
curl -s --max-time 5 http://<server>:4180/
```

Beide schlagen fehl (keine Verbindung). Antwortet einer, ist ein Port nach aussen
veröffentlicht: in `compose.yaml` gehört `127.0.0.1:` vor jede Portangabe. Docker umgeht
dabei die Firewall des Servers, eine Sperre in ufw oder firewalld wirkt nicht.

**In der Oberfläche,** nach der Anmeldung im Browser:

- oben steht der Hinweis der IT mit dem Verweis;
- im Menü fehlt «Nach Updates suchen», wenn die Update-Suche aus ist;
- in den Einstellungen sind die Pflicht-Arten und die Dienste gesperrt;
- eine Vorlage, die Person A speichert, sieht Person B nicht.

## 6. Betrieb

**Aktualisieren:** die Fassung in `compose.yaml` erhöhen, das neue Abbild prüfen wie in
Abschnitt 2, dann

```sh
docker compose pull maschera
docker compose up -d
```

**Von neuen Fassungen erfahren:** MASCHERA fragt nie von sich aus nach. Auf GitHub «Watch»,
«Custom», «Releases» wählen oder den Feed
`https://github.com/semprerudi/maschera/releases.atom` abonnieren.

**Zurück auf die vorige Fassung:** in `compose.yaml` wieder die alte Fassung eintragen und
dieselben zwei Befehle ausführen. Einstellungen und Vorgaben bleiben in beiden Richtungen. Die Neuerungen stehen im Menü unter
«Versionshinweise» und auf der Release-Seite.

**Sichern:** das Volumen `maschera-config` (Vorlagen, Regeln, Einstellungen jeder
Person) und den Ordner `vorgaben/`. Dokumente gibt es nicht zu sichern; der Dienst
speichert keine.

**Eine Person tritt aus:** ihren Ordner `benutzer/<name>/` im Volumen löschen. Der
Ordner heisst wie der Name, klein geschrieben, wenn er nur aus a bis z, Ziffern und
`. _ @ -` besteht und mit einem Buchstaben oder einer Ziffer beginnt. Jeder andere Name
(Umlaut, Leerzeichen) wird zu `_` und einer Prüfsumme. Welcher Ordner es ist, sagt:

```sh
docker compose exec maschera python -c \
  "from core import pfade; print(pfade.ordnername('Name wie im Kopf'))"
```

**Protokoll:** `docker compose logs maschera` zeigt Start- und Fehlermeldungen. Ein
Zugriffsprotokoll führt der Dienst nicht; wer eines braucht, nimmt das des Proxys.
Es enthält dann Benutzer und Zeit, nie einen Dokumentinhalt.

**Last:** ein Dokument zur Zeit. Weitere Anfragen warten, bis das vorherige fertig ist.
Für einen Versuch mit einer Abteilung reicht das; für viele gleichzeitige Personen
melden Sie sich vorher beim Entwickler.

## 7. Für einen ersten Versuch ohne Anmeldung

Wer MASCHERA zuerst auf dem eigenen Rechner ansehen will, braucht weder Proxy noch
Vorgaben:

```sh
docker run -d --name maschera -p 127.0.0.1:4141:4141 \
    ghcr.io/semprerudi/maschera:3.5.1
```

Danach `http://127.0.0.1:4141` im Browser. So ist der Dienst nur von diesem Rechner aus
erreichbar und gehört niemandem sonst. Für mehrere Personen gilt die Einrichtung oben.
