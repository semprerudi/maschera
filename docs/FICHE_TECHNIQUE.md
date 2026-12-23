# MASCHERA : fiche technique sécurité informatique

Pour la sécurité informatique et la protection des données d'une organisation qui
souhaite exploiter MASCHERA comme serveur. État : version 3.1.0. Allemand :
[DATENBLATT.md](DATENBLATT.md), anglais : [DATASHEET.md](DATASHEET.md), italien :
[SCHEDA_TECNICA.md](SCHEDA_TECNICA.md). L'installation est décrite dans
[GUIDE_SERVEUR.md](GUIDE_SERVEUR.md).

Chaque affirmation de cette fiche est couverte par un test dans le code ou par une
référence ; les identifiants entre parenthèses (`T-…`) figurent dans
[`specs/erzeugt/testkatalog.md`](../specs/erzeugt/testkatalog.md). Si cette fiche
diverge du code ou de [`specs/13_sicherheit.md`](../specs/13_sicherheit.md), le code
et le chapitre 13 font foi. En cas de divergence entre les langues, la version
allemande fait foi.

## Ce que fait MASCHERA

MASCHERA remplace les données personnelles d'un texte (noms, adresses, numéros AVS,
IBAN et plus encore, 47 types) par des marqueurs comme `[FULLNAME_1]`. La personne
copie à la main le texte masqué dans un service d'IA, colle la réponse en retour, et
MASCHERA rétablit les valeurs réelles. **Il s'agit d'une pseudonymisation, pas d'une
anonymisation :** elle est réversible grâce au dictionnaire, et une donnée non
détectée part avec le texte. La personne vérifie le texte masqué avant de le
transmettre.

| | |
|---|---|
| Licence | AGPL-3.0, code source sur GitHub (`semprerudi/maschera`) |
| Mode d'exploitation ici | image Docker `ghcr.io/semprerudi/maschera`, sur votre propre infrastructure |
| Langues | allemand, français, italien, anglais |
| Détection | un modèle de langue (dans l'image) et des motifs fixes avec chiffres de contrôle, tous deux dans le service |
| Calcul | CPU, x86-64 ; aucune carte graphique nécessaire |

## Flux de données

```
Navigateur ──HTTPS──> Proxy d'authentification ──HTTP──> MASCHERA (conteneur)
   │                                                        │
   │ coller le texte masqué à la main                       └─ aucune connexion sortante
   v
Service d'IA (choisi par l'informatique)
```

- **MASCHERA n'envoie rien à un service d'IA.** Il n'existe aucun point d'accès pour
  cela ; `/api/senden` répond 404 (`T-API-10`). Le collage se fait à la main.
- **Aucune connexion vers l'extérieur**, à une exception près : « Rechercher des mises
  à jour » demande à GitHub, sur clic, la version la plus récente. L'informatique le
  désactive par une règle, et le service ne demande alors jamais (`T-API-45`). Le
  modèle se trouve dans l'image ; Hugging Face est mis hors ligne à chaque point
  d'entrée.
- **Aucune télémétrie.** Aucune police externe (le service fournit lui-même IBM Plex),
  aucun script tiers, aucun pixel de suivi. Une Content Security Policy n'autorise que
  l'adresse propre.

## Ce qui est enregistré

| | |
|---|---|
| Documents, textes masqués, dictionnaire | **jamais.** Un document téléversé reste en mémoire vive ; fichiers Office, PDF et images passent par l'entrée standard dans un processus de lecture séparé et ne touchent pas le répertoire temporaire (`T-API-43`). Le dictionnaire à télécharger est créé dans le navigateur |
| Journal d'accès | **aucun.** Sans `--access-logfile`, journal de Werkzeug désactivé. Le journal du conteneur reçoit les messages de démarrage et d'erreur, jamais le contenu d'un document |
| Réglages | uniquement sur ordre exprès de la personne : modèles, règles personnelles, préférences de texte en clair, réglages. Dans le volume `/home/maschera/.config/maschera`, un dossier par utilisateur avec droits 0700, fichiers 0600 (`T-API-39`, `T-API-44`) |
| Événements d'erreur | les cinq derniers, uniquement en mémoire : heure, clé, type d'exception, jamais son texte. Vide sous un nom non local (`T-API-41`) |

Les modèles et les règles personnelles peuvent contenir des noms si une personne les
écrit ainsi. Le volume doit donc être sauvegardé et soumis aux mêmes règles que les
autres données de travail.

## Accès et utilisateurs

- **MASCHERA n'a pas d'authentification propre.** Le proxy d'authentification de
  l'organisation se place devant le service (OIDC, par exemple Entra ID via
  oauth2-proxy, Authelia, Authentik).
- **Les utilisateurs viennent du proxy.** `MASCHERA_BENUTZER_KOPF` désigne l'en-tête
  qui porte le nom d'utilisateur. Sans en-tête valable, le service répond 403 à tout,
  sans repli sur un dossier commun (`T-API-44`).
- **Le service fait confiance à l'en-tête parce qu'il n'est joignable que par le
  proxy.** L'exploitation doit le garantir : port publié seulement sur `127.0.0.1` ou
  pas du tout, et le proxy écrase un en-tête envoyé par le navigateur. MASCHERA ne
  peut pas le vérifier lui-même.
- **Contrôle du nom :** `MASCHERA_WIRT` indique le nom sous lequel le service est
  joignable ; tout autre `Host:` reçoit 403 (protection contre le DNS rebinding). Les
  requêtes d'écriture venant de pages tierces sont refusées (`T-API-31`).

## Règles de l'informatique

Un dossier monté en lecture seule (`/etc/maschera`) fixe ce qu'aucune personne ne
peut modifier (`T-API-45`, `T-OBERFLAECHE-101`) :

| Règle | Effet |
|---|---|
| `update_suche: false` | le service ne contacte jamais GitHub |
| `pflicht_tags` | ces types restent toujours masqués, même pour un seul document |
| `dienste` | seuls ces services d'IA sont proposés |
| `hinweis`, `hinweis_link` | une phrase par langue et un lien, par exemple vers la directive sur l'IA |
| `regeln.yaml` | motifs propres à l'organisation (numéros de client, de dossier), pour tous, non désactivables |

Une règle erronée interrompt le démarrage, avec le motif dans le journal du conteneur.
Ainsi, une règle n'est jamais ignorée en silence.

### Déploiement sur des ordinateurs Windows

L’installeur signé se déploie avec Intune, SCCM ou une stratégie de groupe, sans fenêtre, pour tous
les comptes d’un ordinateur (depuis 3.1.0, session avec droits élevés) :

```powershell
MASCHERA-latest-x64-setup.exe /ALLUSERS /VERYSILENT /NORESTART
```

La version Windows lit les mêmes règles dans `C:\ProgramData\MASCHERA`. Sans `/ALLUSERS`, MASCHERA
s’installe seulement pour la personne connectée, sans droits d’administrateur.

## Conteneur

| | |
|---|---|
| Base | `python:3.13-slim`, fixée par somme de contrôle ; à chaque construction avec les mises à jour de sécurité de Debian |
| Utilisateur | `maschera` (UID 10001), pas root |
| Modèle `compose.yaml` | système de fichiers en lecture seule, `/tmp` en tmpfs avec `noexec`, `nosuid`, `nodev` ; toutes les capabilities retirées ; `no-new-privileges` ; mémoire limitée à 6 Go (`T-VERPACKUNG-43`) |
| Port | 4141 dans le conteneur ; le modèle ne le publie que sur `127.0.0.1` |
| Contrôle de santé | `GET /api/zustand` toutes les 30 secondes |
| Taille | environ 3,1 Go, modèle compris |
| Simultanéité | un document à la fois ; les autres requêtes attendent |

## Chaîne d'approvisionnement

- **Image signée :** cosign sans clé propre, lié au processus de publication sur
  GitHub ; avec une attestation de provenance signée (SLSA). Les commandes de
  vérification figurent dans [GUIDE_SERVEUR.md](GUIDE_SERVEUR.md).
- **SBOM** (SPDX) pour l'image à chaque publication.
- **Recherche de vulnérabilités :** trivy analyse l'image dans le processus de
  publication et s'arrête sur un résultat corrigeable de niveau « élevé » ou
  « critique ».
- **Dépendances** fixées avec somme de contrôle (`--require-hashes`), aucun index de
  paquets supplémentaire hormis celui de PyTorch pour la version CPU, utilisé seulement à la construction
  (export ONNX) ; les paquets fonctionnent sans PyTorch.
- **Modèle** en version fixe, somme de contrôle par fichier, uniquement `safetensors`,
  uniquement via https (`T-MODELL-12`, `T-MODELL-15`, `T-MODELL-16`).
- **Entrées :** les fichiers Office (Word, Excel, PowerPoint, OpenDocument), les PDF et
  les images sont lus et écrits dans des processus séparés avec limites de temps
  et de mémoire, les e-mails (`.eml`, `.msg`, `.mbox`) dans le service lui-même, avec
  la limite de taille du téléversement ; DTD, bombes ZIP et imbrications profondes
  sont refusées. Les lecteurs sont testés par fuzzing (`T-VARIANTEN-6`).

## Qualité de la détection

Mesurée avec le modèle fourni ; chiffres et méthode dans le
[README](../README.md). Sur 2000 textes générés, 0,01 % des caractères de données
personnelles sont restés lisibles ; sur neuf documents réels, aucune des 280 données
n'a été manquée, sur 40 biographies de Wikipédia 0,8 % des données sont restées en partie
lisibles. Les documents
réels de l'organisation peuvent donner d'autres résultats. C'est pourquoi la
relecture avant transmission reste obligatoire.

## Signaler une vulnérabilité, assistance

- Signalement privé via GitHub (onglet **Security**, **Report a vulnerability**),
  première réponse dans les 7 jours. Détails : [SECURITY.md](../SECURITY.md).
- Seule la série la plus récente est prise en charge ; les séries plus anciennes ne reçoivent plus de corrections.
- Pas de contrat de maintenance, pas de disponibilité garantie. Si vous en avez
  besoin, adressez-vous au développeur au préalable.

## Ce qui n'est pas garanti

- Une détection complète. Une donnée non détectée part avec le texte.
- Une protection contre un attaquant ayant accès au serveur ou au volume.
- Une évaluation selon la nLPD ou le RGPD pour l'usage concret. Elle revient, avant la
  mise en production, au service de protection des données de l'organisation.
