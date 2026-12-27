# Gestire MASCHERA in un'organizzazione

Questa guida installa MASCHERA come servizio Docker per più persone: dietro
l'autenticazione dell'organizzazione, con impostazioni proprie per ogni persona e con
regole stabilite dall'informatica. Stato: versione 3.5.0. Tedesco:
[SERVERBETRIEB.md](SERVERBETRIEB.md), inglese: [SERVER_SETUP.md](SERVER_SETUP.md),
francese: [GUIDE_SERVEUR.md](GUIDE_SERVEUR.md). Che cosa salva il servizio e dove si
connette è descritto nella [scheda tecnica sicurezza informatica](SCHEDA_TECNICA.md).
In caso di divergenza tra le lingue, fa fede la versione tedesca.

## 1. Che cosa serve

- Un server Linux con Docker e Docker Compose, x86-64.
- Memoria: il modello limita il servizio a 6 GB (a riposo ne usa circa 2); a questi si aggiunge il proxy.
- Circa 5 GB di spazio per l'immagine.
- Un nome nella rete interna, per esempio `maschera.firma.ch`, con un certificato TLS.
- Un'autenticazione che trasmette un nome utente in un'intestazione: oauth2-proxy
  (OIDC, per esempio Entra ID), Authelia, Authentik o `auth_request` in nginx.

Il server non ha bisogno di una connessione a Internet, se non per scaricare
l'immagine.

## 2. Scaricare e verificare l'immagine

```sh
docker pull ghcr.io/semprerudi/maschera:3.5.0
```

La firma mostra che l'immagine proviene dal processo di rilascio del repository:

```sh
cosign verify ghcr.io/semprerudi/maschera:3.5.0 \
    --certificate-identity https://github.com/semprerudi/maschera/.github/workflows/release.yml@refs/tags/v3.5.0 \
    --certificate-oidc-issuer https://token.actions.githubusercontent.com
```

Senza Internet sul server: scaricare e verificare su un altro computer, poi
trasferire con `docker save` e `docker load`.

## 3. La cartella sul server

```
maschera/
├── compose.yaml
├── .env            i segreti del proxy, non nel repository
└── vorgaben/
    ├── vorgaben.json
    └── regeln.yaml  (facoltativo)
```

I nomi `vorgaben/`, `vorgaben.json` e `regeln.yaml` sono fissi: il servizio li cerca
con questi nomi.

### `compose.yaml`

Un esempio con oauth2-proxy nello stesso Compose. MASCHERA non pubblica **nessuna**
porta; è raggiungibile solo tramite il proxy, e questo solo su `127.0.0.1`. Davanti si
trova il proxy TLS già in uso (nginx, Traefik, Caddy), che inoltra
`https://maschera.firma.ch` a `127.0.0.1:4180`.

```yaml
services:
  maschera:
    image: ghcr.io/semprerudi/maschera:3.5.0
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

**Memoria:** `mem_limit: 6g` basta per il servizio con il modello (circa 2 GB) e per una
grande scansione: 76 MB con 37 pagine hanno richiesto 5 GB in tutto. Senza grandi scansioni
bastano 4 GB. Con meno, il kernel termina il contenitore invece di un arresto ordinato del lettore.

E `.env`, con i valori della registrazione dell'applicazione presso il proprio servizio
di autenticazione:

```sh
OAUTH2_PROXY_OIDC_ISSUER_URL=https://login.microsoftonline.com/<tenant-id>/v2.0
OAUTH2_PROXY_CLIENT_ID=<client-id>
OAUTH2_PROXY_CLIENT_SECRET=<client-secret>
OAUTH2_PROXY_COOKIE_SECRET=<32 byte casuali, base64>
```

⚠️ **La parte oauth2-proxy è un esempio**, non verificato con ogni servizio di
autenticazione. Per i nomi dei campi seguire la documentazione di oauth2-proxy e
fissare la versione invece di usare `latest`. Se l'autenticazione funziona davvero lo
mostra il collaudo della sezione 5; senza di esso il servizio non va messo in
esercizio.

**Altri servizi di autenticazione:** contano solo due cose. MASCHERA è raggiungibile
esclusivamente tramite il proxy, e il proxy imposta da sé l'intestazione con il nome
utente e sovrascrive quella inviata dal browser. Quale intestazione usa ciascun
servizio (`Remote-User` per Authelia e Authentik, `X-Forwarded-User` oppure, come
nell'esempio sopra, `X-Forwarded-Email` per oauth2-proxy) è indicato in
[`tools/paket/LIESMICH.md`](../tools/paket/LIESMICH.md), sezione «Benutzer».

### Effetto delle variabili

| Variabile | Effetto |
|---|---|
| `MASCHERA_WIRT` | il nome con cui il servizio viene richiamato. Ogni altro nome riceve 403 |
| `MASCHERA_BENUTZER_KOPF` | l'intestazione con il nome utente. Ogni persona ha modelli, regole e impostazioni propri in `benutzer/<name>/` nel volume. Senza un'intestazione valida il servizio risponde 403 a tutto |

Con `X-Forwarded-Email` la cartella porta il nome dell'indirizzo e-mail, in
minuscolo. Così è facile trovarla quando una persona lascia l'organizzazione.

## 4. Le regole dell'informatica

`vorgaben/vorgaben.json`, ogni campo è facoltativo:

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

| Campo | Effetto |
|---|---|
| `update_suche` | `false`: «Cercare aggiornamenti» scompare, il servizio non contatta mai GitHub |
| `pflicht_tags` | questi tipi restano sempre mascherati. I nomi dei tipi si trovano in [`specs/erzeugt/tags.md`](../specs/erzeugt/tags.md) |
| `hinweis`, `hinweis_link` | una frase per lingua, al massimo 500 caratteri, e un collegamento `https`. Appare in alto nell'interfaccia |
| `dienste` | sono proposti solo questi servizi di IA |

`vorgaben/regeln.yaml` accoglie i modelli propri dell'organizzazione, nel formato
delle regole proprie ([`specs/14_regeln.md`](../specs/14_regeln.md)). Valgono per
tutti e non si possono disattivare.

La lettura avviene all'avvio. **Un errore nelle regole interrompe l'avvio**, con il
motivo nel registro (`docker compose logs maschera`). Dopo una modifica:

```sh
docker compose restart maschera
```

## 5. Collaudo

Il servizio entra in esercizio solo quando tutti i punti sono soddisfatti.

**Il servizio è in funzione:**

```sh
docker compose ps
```

`maschera` è nello stato `healthy`. Subito dopo l'avvio indica `starting`, finché il
modello si carica.

**Il riconoscimento funziona:**

```sh
docker compose exec maschera python -c "
import json, urllib.request as u
r = u.Request('http://127.0.0.1:4141/api/anonymisieren',
    data=json.dumps({'text': 'Planzer Paket AG in Lugano, AHV 756.9217.0769.85'}).encode(),
    headers={'Content-Type': 'application/json', 'X-Forwarded-Email': 'probe@firma.ch'})
print(json.load(u.urlopen(r))['maskiert'])"
```

Atteso: `[ORG_1], AHV [AHVN13_1]`. L'importante è che la ditta e il numero AVS siano
sostituiti; qui il modello attribuisce il luogo alla ditta.

**Senza autenticazione non entra nessuno.** Da un altro computer della rete:

```sh
curl -sI https://maschera.firma.ch/
```

La risposta reindirizza all'autenticazione (stato 302 o 401). Se indica `200` e
risponde MASCHERA, manca l'autenticazione: non mettere in esercizio.

**Un'intestazione falsificata non serve:**

```sh
curl -sI -H "X-Forwarded-Email: chef@firma.ch" https://maschera.firma.ch/api/zustand
```

Anche qui un reindirizzamento all'autenticazione, mai una risposta di MASCHERA.

**MASCHERA non è raggiungibile aggirando il proxy:**

```sh
curl -s --max-time 5 http://<server>:4141/
curl -s --max-time 5 http://<server>:4180/
```

Entrambi falliscono (nessuna connessione). Se uno risponde, una porta è pubblicata
verso l'esterno: in `compose.yaml` ogni indicazione di porta deve iniziare con
`127.0.0.1:`. Docker aggira infatti il firewall del server; un blocco in ufw o
firewalld non ha effetto.

**Nell'interfaccia,** dopo l'autenticazione nel browser:

- in alto appare l'avviso dell'informatica con il collegamento;
- nel menu manca «Cercare aggiornamenti» quando la ricerca è disattivata;
- nelle impostazioni i tipi obbligatori e i servizi sono bloccati;
- un modello salvato dalla persona A non è visibile alla persona B.

## 6. Esercizio

**Aggiornare:** aumentare la versione in `compose.yaml`, verificare la nuova immagine
come nella sezione 2, poi

```sh
docker compose pull maschera
docker compose up -d
```

**Essere avvisati delle nuove versioni:** MASCHERA non le cerca mai da sola. Su GitHub scegliere
«Watch», «Custom», «Releases», oppure abbonarsi al feed
`https://github.com/semprerudi/maschera/releases.atom`.

**Tornare alla versione precedente:** reinserire la vecchia versione in `compose.yaml` ed
eseguire gli stessi due comandi. Impostazioni e regole restano in entrambe le direzioni. Le novità si trovano nel menu sotto «Note di
rilascio» e sulla pagina del rilascio.

**Backup:** il volume `maschera-config` (modelli, regole, impostazioni di ogni
persona) e la cartella `vorgaben/`. Non ci sono documenti da salvare; il servizio
non ne conserva.

**Una persona lascia l'organizzazione:** eliminare la sua cartella
`benutzer/<name>/` nel volume. La cartella porta il nome in minuscolo se contiene
solo lettere da a a z, cifre e `. _ @ -` e inizia con una lettera o una cifra. Ogni
altro nome (accento, spazio) diventa `_` seguito da una somma di controllo. Quale
cartella sia lo indica:

```sh
docker compose exec maschera python -c \
  "from core import pfade; print(pfade.ordnername('Name wie im Kopf'))"
```

Sostituire `Name wie im Kopf` con il nome così come appare nell'intestazione.

**Registro:** `docker compose logs maschera` mostra i messaggi di avvio e di errore.
Il servizio non tiene un registro degli accessi; chi ne ha bisogno usa quello del
proxy. Contiene allora utente e ora, mai il contenuto di un documento.

**Carico:** un documento alla volta. Le altre richieste attendono che il precedente
sia terminato. Per una prova con un reparto basta; per molte persone
contemporaneamente contattare prima lo sviluppatore.

## 7. Per una prima prova senza autenticazione

Chi vuole vedere MASCHERA prima sul proprio computer non ha bisogno né di proxy né di
regole:

```sh
docker run -d --name maschera -p 127.0.0.1:4141:4141 \
    ghcr.io/semprerudi/maschera:3.5.0
```

Poi `http://127.0.0.1:4141` nel browser. Così il servizio è raggiungibile solo da
questo computer e non appartiene a nessun altro. Per più persone vale l'installazione
descritta sopra.
