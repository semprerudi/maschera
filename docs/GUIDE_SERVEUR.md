# Exploiter MASCHERA dans une organisation

Ce guide installe MASCHERA comme service Docker pour plusieurs personnes : derrière
l'authentification de l'organisation, avec des réglages propres à chaque personne et
des règles fixées par l'informatique. État : version 3.5.0. Allemand :
[SERVERBETRIEB.md](SERVERBETRIEB.md), anglais : [SERVER_SETUP.md](SERVER_SETUP.md),
italien : [GUIDA_SERVER.md](GUIDA_SERVER.md). Ce que le service enregistre et où il se
connecte figure dans la [fiche technique sécurité informatique](FICHE_TECHNIQUE.md).
En cas de divergence entre les langues, la version allemande fait foi.

## 1. Ce dont vous avez besoin

- Un serveur Linux avec Docker et Docker Compose, x86-64.
- Mémoire vive : le modèle limite le service à 6 Go (environ 2 au repos) ; il faut y ajouter le proxy.
- Environ 5 Go d'espace pour l'image.
- Un nom dans le réseau interne, par exemple `maschera.firma.ch`, avec un certificat
  TLS.
- Une authentification qui transmet un nom d'utilisateur dans un en-tête :
  oauth2-proxy (OIDC, par exemple Entra ID), Authelia, Authentik ou `auth_request`
  dans nginx.

Le serveur n'a pas besoin de connexion Internet, sauf pour récupérer l'image.

## 2. Récupérer et vérifier l'image

```sh
docker pull ghcr.io/semprerudi/maschera:3.5.0
```

La signature montre que l'image provient du processus de publication du dépôt :

```sh
cosign verify ghcr.io/semprerudi/maschera:3.5.0 \
    --certificate-identity https://github.com/semprerudi/maschera/.github/workflows/release.yml@refs/tags/v3.5.0 \
    --certificate-oidc-issuer https://token.actions.githubusercontent.com
```

Sans Internet sur le serveur : récupérer et vérifier sur un autre ordinateur, puis
transférer avec `docker save` et `docker load`.

## 3. Le dossier sur le serveur

```
maschera/
├── compose.yaml
├── .env            les secrets du proxy, pas dans le dépôt
└── vorgaben/
    ├── vorgaben.json
    └── regeln.yaml  (facultatif)
```

Les noms `vorgaben/`, `vorgaben.json` et `regeln.yaml` sont fixes : le service les
cherche sous ces noms.

### `compose.yaml`

Un exemple avec oauth2-proxy dans le même Compose. MASCHERA ne publie **aucun** port ;
il n'est joignable que par le proxy, et celui-ci uniquement sur `127.0.0.1`. Devant se
trouve le proxy TLS que vous exploitez déjà (nginx, Traefik, Caddy), qui transmet
`https://maschera.firma.ch` à `127.0.0.1:4180`.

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

**Mémoire :** `mem_limit: 6g` suffit au service avec le modèle (environ 2 Go) et à un grand
scan : 76 Mo et 37 pages ont demandé 5 Go au total. Sans grands scans, 4 Go suffisent. Avec
moins, le noyau arrête le conteneur au lieu que le lecteur s'interrompe proprement.

Et `.env`, avec les valeurs de l'enregistrement de l'application auprès de votre
service d'authentification :

```sh
OAUTH2_PROXY_OIDC_ISSUER_URL=https://login.microsoftonline.com/<tenant-id>/v2.0
OAUTH2_PROXY_CLIENT_ID=<client-id>
OAUTH2_PROXY_CLIENT_SECRET=<client-secret>
OAUTH2_PROXY_COOKIE_SECRET=<32 octets aléatoires, base64>
```

⚠️ **La partie oauth2-proxy est un exemple**, non testé avec chaque service
d'authentification. Pour les noms de champs, suivez la documentation d'oauth2-proxy
et fixez la version au lieu d'utiliser `latest`. La recette de la section 5 montre si
l'authentification fonctionne réellement ; sans elle, le service ne doit pas être mis
en production.

**Autres services d'authentification :** seuls deux points comptent. MASCHERA n'est
joignable que par le proxy, et le proxy définit lui-même l'en-tête avec le nom
d'utilisateur et écrase celui que le navigateur envoie. L'en-tête utilisé par chaque
service (`Remote-User` chez Authelia et Authentik, `X-Forwarded-User` ou, comme dans
l'exemple ci-dessus, `X-Forwarded-Email` chez oauth2-proxy) figure dans
[`tools/paket/LIESMICH.md`](../tools/paket/LIESMICH.md), section « Benutzer ».

### Effet des variables

| Variable | Effet |
|---|---|
| `MASCHERA_WIRT` | le nom sous lequel le service est appelé. Tout autre nom reçoit 403 |
| `MASCHERA_BENUTZER_KOPF` | l'en-tête avec le nom d'utilisateur. Chaque personne a ses propres modèles, règles et réglages dans `benutzer/<name>/` du volume. Sans en-tête valable, le service répond 403 à tout |

Avec `X-Forwarded-Email`, le dossier porte le nom de l'adresse e-mail, en minuscules.
Il est ainsi facile à retrouver lorsqu'une personne quitte l'organisation.

## 4. Les règles de l'informatique

`vorgaben/vorgaben.json`, chaque champ est facultatif :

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

| Champ | Effet |
|---|---|
| `update_suche` | `false` : « Rechercher des mises à jour » disparaît, le service ne contacte jamais GitHub |
| `pflicht_tags` | ces types restent toujours masqués. Les noms des types figurent dans [`specs/erzeugt/tags.md`](../specs/erzeugt/tags.md) |
| `hinweis`, `hinweis_link` | une phrase par langue, 500 caractères au plus, et un lien `https`. Apparaît en haut de l'interface |
| `dienste` | seuls ces services d'IA sont proposés |

`vorgaben/regeln.yaml` accueille les motifs propres à l'organisation, au format des
règles personnelles ([`specs/14_regeln.md`](../specs/14_regeln.md)). Ils valent pour
tous et ne peuvent pas être désactivés.

La lecture a lieu au démarrage. **Une erreur dans les règles interrompt le
démarrage**, avec le motif dans le journal (`docker compose logs maschera`). Après une
modification :

```sh
docker compose restart maschera
```

## 5. Recette

Le service n'est mis en production que lorsque tous les points sont remplis.

**Le service tourne :**

```sh
docker compose ps
```

`maschera` est à l'état `healthy`. Peu après le démarrage, il indique `starting` tant
que le modèle se charge.

**La détection fonctionne :**

```sh
docker compose exec maschera python -c "
import json, urllib.request as u
r = u.Request('http://127.0.0.1:4141/api/anonymisieren',
    data=json.dumps({'text': 'Planzer Paket AG in Lugano, AHV 756.9217.0769.85'}).encode(),
    headers={'Content-Type': 'application/json', 'X-Forwarded-Email': 'probe@firma.ch'})
print(json.load(u.urlopen(r))['maskiert'])"
```

Attendu : `[ORG_1], AHV [AHVN13_1]`. L'essentiel est que l'entreprise et le numéro
AVS soient remplacés ; ici, le modèle rattache le lieu à l'entreprise.

**Personne n'entre sans authentification.** Depuis un autre ordinateur du réseau :

```sh
curl -sI https://maschera.firma.ch/
```

La réponse redirige vers l'authentification (statut 302 ou 401). Si elle indique
`200` et que MASCHERA répond, l'authentification manque : ne pas mettre en
production.

**Un en-tête falsifié n'aide pas :**

```sh
curl -sI -H "X-Forwarded-Email: chef@firma.ch" https://maschera.firma.ch/api/zustand
```

Ici aussi, une redirection vers l'authentification, jamais une réponse de MASCHERA.

**MASCHERA n'est pas joignable en contournant le proxy :**

```sh
curl -s --max-time 5 http://<server>:4141/
curl -s --max-time 5 http://<server>:4180/
```

Les deux échouent (pas de connexion). Si l'un répond, un port est publié vers
l'extérieur : dans `compose.yaml`, `127.0.0.1:` doit précéder chaque indication de
port. Docker contourne alors le pare-feu du serveur ; un blocage dans ufw ou
firewalld n'a aucun effet.

**Dans l'interface,** après l'authentification dans le navigateur :

- la remarque de l'informatique apparaît en haut avec le lien ;
- le menu ne contient pas « Rechercher des mises à jour » lorsque la recherche est
  désactivée ;
- dans les réglages, les types obligatoires et les services sont verrouillés ;
- un modèle enregistré par la personne A n'est pas visible pour la personne B.

## 6. Exploitation

**Mettre à jour :** augmenter la version dans `compose.yaml`, vérifier la nouvelle
image comme à la section 2, puis

```sh
docker compose pull maschera
docker compose up -d
```

**Être informé des nouvelles versions :** MASCHERA ne les cherche jamais d'elle-même. Sur GitHub,
choisissez « Watch », « Custom », « Releases », ou abonnez-vous au flux
`https://github.com/semprerudi/maschera/releases.atom`.

**Revenir à la version précédente :** remettre l'ancienne version dans `compose.yaml` et
exécuter les deux mêmes commandes. Les réglages et les règles sont conservés dans les deux sens. Les nouveautés figurent dans le menu sous
« Notes de version » et sur la page de publication.

**Sauvegarder :** le volume `maschera-config` (modèles, règles, réglages de chaque
personne) et le dossier `vorgaben/`. Il n'y a pas de documents à sauvegarder ; le
service n'en enregistre aucun.

**Une personne quitte l'organisation :** supprimer son dossier `benutzer/<name>/`
dans le volume. Le dossier porte le nom en minuscules s'il ne contient que a à z,
des chiffres et `. _ @ -` et commence par une lettre ou un chiffre. Tout autre nom
(accent, espace) devient `_` suivi d'une somme de contrôle. Pour savoir de quel
dossier il s'agit :

```sh
docker compose exec maschera python -c \
  "from core import pfade; print(pfade.ordnername('Name wie im Kopf'))"
```

Remplacez `Name wie im Kopf` par le nom tel qu'il figure dans l'en-tête.

**Journal :** `docker compose logs maschera` affiche les messages de démarrage et
d'erreur. Le service ne tient pas de journal d'accès ; si vous en avez besoin,
utilisez celui du proxy. Il contient alors l'utilisateur et l'heure, jamais le
contenu d'un document.

**Charge :** un document à la fois. Les autres requêtes attendent que le précédent
soit terminé. Cela suffit pour un essai avec un service ; pour de nombreuses
personnes simultanées, contactez au préalable le développeur.

## 7. Pour un premier essai sans authentification

Pour regarder MASCHERA d'abord sur votre propre ordinateur, ni proxy ni règles ne
sont nécessaires :

```sh
docker run -d --name maschera -p 127.0.0.1:4141:4141 \
    ghcr.io/semprerudi/maschera:3.5.0
```

Ensuite `http://127.0.0.1:4141` dans le navigateur. Ainsi, le service n'est joignable
que depuis cet ordinateur et n'appartient à personne d'autre. Pour plusieurs
personnes, l'installation ci-dessus s'applique.
