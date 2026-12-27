# Running MASCHERA in an organisation

This guide sets MASCHERA up as a Docker service for several people: behind the
organisation's login, with settings of their own for each person and with policies
set by IT. As of release 3.5.0. German: [SERVERBETRIEB.md](SERVERBETRIEB.md),
French: [GUIDE_SERVEUR.md](GUIDE_SERVEUR.md), Italian: [GUIDA_SERVER.md](GUIDA_SERVER.md).
What the service stores and where it connects to is in the
[IT security datasheet](DATASHEET.md).

## 1. What you need

- A Linux server with Docker and Docker Compose, x86-64.
- Memory: the template limits the service to 6 GB (about 2 when idle); the proxy comes on top.
- About 5 GB of disk space for the image.
- A name on the internal network, for example `maschera.company.ch`, with a TLS
  certificate.
- A login that passes the user name on in a header: oauth2-proxy (OIDC, for example
  Entra ID), Authelia, Authentik or `auth_request` in nginx.

The server needs no internet connection, except to fetch the image.

## 2. Fetch and verify the image

```sh
docker pull ghcr.io/semprerudi/maschera:3.5.0
```

The signature shows that the image comes from the repository's release workflow:

```sh
cosign verify ghcr.io/semprerudi/maschera:3.5.0 \
    --certificate-identity https://github.com/semprerudi/maschera/.github/workflows/release.yml@refs/tags/v3.5.0 \
    --certificate-oidc-issuer https://token.actions.githubusercontent.com
```

Without internet on the server: fetch and verify on another machine, then move it
across with `docker save` and `docker load`.

## 3. The folder on the server

```
maschera/
├── compose.yaml
├── .env            the proxy's secrets, not for a repository
└── vorgaben/
    ├── vorgaben.json
    └── regeln.yaml  (optional)
```

### `compose.yaml`

An example with oauth2-proxy in the same Compose file. MASCHERA itself publishes
**no** port; it can only be reached through the proxy, and the proxy only on
`127.0.0.1`. In front of it sits the TLS proxy you already run (nginx, Traefik, Caddy),
forwarding `https://maschera.company.ch` to `127.0.0.1:4180`.

```yaml
services:
  maschera:
    image: ghcr.io/semprerudi/maschera:3.5.0
    restart: unless-stopped
    environment:
      MASCHERA_WIRT: maschera.company.ch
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

  login:
    image: quay.io/oauth2-proxy/oauth2-proxy:latest
    restart: unless-stopped
    ports:
      - "127.0.0.1:4180:4180"
    env_file: .env
    environment:
      OAUTH2_PROXY_HTTP_ADDRESS: 0.0.0.0:4180
      OAUTH2_PROXY_UPSTREAMS: http://maschera:4141
      OAUTH2_PROXY_PROVIDER: oidc
      OAUTH2_PROXY_REDIRECT_URL: https://maschera.company.ch/oauth2/callback
      OAUTH2_PROXY_EMAIL_DOMAINS: company.ch
      OAUTH2_PROXY_REVERSE_PROXY: "true"
      OAUTH2_PROXY_UPSTREAM_TIMEOUT: 900s

volumes:
  maschera-config:
```

**Memory:** `mem_limit: 6g` leaves room for the service with the model (about 2 GB)
and one large scan: 76 MB with 37 pages took 5 GB in total. Without large scans, 4 GB is
enough. With less, the kernel kills the container instead of the reader stopping cleanly.

And `.env`, with the values from the app registration at your identity provider:

```sh
OAUTH2_PROXY_OIDC_ISSUER_URL=https://login.microsoftonline.com/<tenant-id>/v2.0
OAUTH2_PROXY_CLIENT_ID=<client-id>
OAUTH2_PROXY_CLIENT_SECRET=<client-secret>
OAUTH2_PROXY_COOKIE_SECRET=<32 random bytes, base64>
```

⚠️ **The oauth2-proxy part is an example**, not tested with every identity provider.
Follow the oauth2-proxy documentation for the field names and pin a version instead
of `latest`. Whether the login really works is shown by the acceptance checks in
section 5; without them the service does not go live.

**Other login services:** only two things matter. MASCHERA can be reached through the
proxy and nothing else, and the proxy sets the header with the user name itself and
overwrites one the browser sends. Which header which service uses (`Remote-User` for
Authelia and Authentik, `X-Forwarded-User` or, as in the example above,
`X-Forwarded-Email` for oauth2-proxy) is listed in
[`tools/paket/LIESMICH.md`](../tools/paket/LIESMICH.md), section «Benutzer» (German).

### What the variables do

| Variable | Effect |
|---|---|
| `MASCHERA_WIRT` | the host name the service is called under. Any other name gets 403 |
| `MASCHERA_BENUTZER_KOPF` | the header with the user name. Every person has their own templates, rules and settings in `benutzer/<name>/` in the volume. Without a valid header the service answers every request with 403 |

With `X-Forwarded-Email` the folder is named after the mail address, in lower case.
That makes it easy to find when a person leaves.

## 4. IT policies

`vorgaben/vorgaben.json`, every field is optional:

```json
{ "update_suche": false,
  "pflicht_tags": ["FULLNAME", "GIVENNAME", "AHVN13", "IBAN"],
  "hinweis": { "de": "Bitte beachten Sie die KI-Weisung.",
               "fr": "Veuillez respecter la directive sur l'IA.",
               "it": "Si prega di rispettare la direttiva sull'IA.",
               "en": "Please follow the AI policy." },
  "hinweis_link": "https://intranet.company.ch/ai-policy",
  "dienste": [ { "id": "copilot", "name": "Copilot",
                 "url": "https://copilot.microsoft.com" } ] }
```

| Field | Effect |
|---|---|
| `update_suche` | `false`: «Check for updates» disappears, the service never asks GitHub |
| `pflicht_tags` | these kinds always stay masked. The names of the kinds are in [`specs/erzeugt/tags.md`](../specs/erzeugt/tags.md) |
| `hinweis`, `hinweis_link` | one sentence per language, at most 500 characters, and an `https` link. Shown at the top of the interface |
| `dienste` | only these AI services can be chosen |

`vorgaben/regeln.yaml` holds the organisation's own patterns, in the format of the own
rules ([`specs/14_regeln.md`](../specs/14_regeln.md), German). They apply to everyone
and cannot be turned off.

The folder is read at start. **An error in the policies stops the start**, with the
reason in the log (`docker compose logs maschera`). After a change:

```sh
docker compose restart maschera
```

## 5. Acceptance

The service goes live only when every point holds.

**The service is running:**

```sh
docker compose ps
```

`maschera` shows `healthy`. Shortly after the start it shows `starting` while the model
loads.

**Detection works:**

```sh
docker compose exec maschera python -c "
import json, urllib.request as u
r = u.Request('http://127.0.0.1:4141/api/anonymisieren',
    data=json.dumps({'text': 'Planzer Paket AG in Lugano, AHV 756.9217.0769.85'}).encode(),
    headers={'Content-Type': 'application/json', 'X-Forwarded-Email': 'probe@company.ch'})
print(json.load(u.urlopen(r))['maskiert'])"
```

Expected: `[ORG_1], AHV [AHVN13_1]`. What matters is that the company and the AHV
number are replaced; the model pulls the town into the company here.

**Nobody gets in without logging in.** From another machine on the network:

```sh
curl -sI https://maschera.company.ch/
```

The answer redirects to the login (status 302 or 401). If it says `200` and MASCHERA
answers, the login is missing: do not go live.

**A forged header does not help:**

```sh
curl -sI -H "X-Forwarded-Email: boss@company.ch" https://maschera.company.ch/api/zustand
```

Again a redirect to the login, never an answer from MASCHERA.

**MASCHERA cannot be reached around the proxy:**

```sh
curl -s --max-time 5 http://<server>:4141/
curl -s --max-time 5 http://<server>:4180/
```

Both fail (no connection). If one answers, a port is published to the outside: in
`compose.yaml` every port needs `127.0.0.1:` in front. Docker bypasses the server's
firewall here; a block in ufw or firewalld has no effect.

**In the interface,** after logging in with a browser:

- the IT note with its link is shown at the top;
- «Check for updates» is missing from the menu when the update check is off;
- in the settings, the mandatory kinds and the services are locked;
- a template saved by person A is not visible to person B.

## 6. Operation

**Updating:** raise the version in `compose.yaml`, verify the new image as in section 2,
then

```sh
docker compose pull maschera
docker compose up -d
```

**Hearing about new versions:** MASCHERA never asks on its own. On GitHub choose «Watch»,
«Custom», «Releases», or subscribe to the feed
`https://github.com/semprerudi/maschera/releases.atom`.

**Going back to the previous version:** enter the old version in `compose.yaml` again and run
the same two commands. Settings and policies stay in both directions. What is new is listed in the menu under «Release notes»
and on the release page.

**Backup:** the volume `maschera-config` (templates, rules and settings of every person)
and the folder `vorgaben/`. There are no documents to back up; the service stores none.

**A person leaves:** delete their folder `benutzer/<name>/` in the volume. The folder
is named after the user, in lower case, if the name consists only of a to z, digits and
`. _ @ -` and starts with a letter or digit. Any other name (umlaut, space) becomes `_`
and a checksum. To find the folder:

```sh
docker compose exec maschera python -c \
  "from core import pfade; print(pfade.ordnername('Name as in the header'))"
```

**Logs:** `docker compose logs maschera` shows start and error messages. The service
keeps no access log; if you need one, use the proxy's. It then holds user and time,
never document content.

**Load:** one document at a time. Further requests wait until the previous one is done.
That is enough for a trial with one department; for many people at the same time,
contact the developer first.

## 7. A first look without login

To look at MASCHERA on your own machine first, you need neither proxy nor policies:

```sh
docker run -d --name maschera -p 127.0.0.1:4141:4141 \
    ghcr.io/semprerudi/maschera:3.5.0
```

Then open `http://127.0.0.1:4141` in the browser. The service can only be reached
from this machine and belongs to nobody else. For several people, use the setup above.
