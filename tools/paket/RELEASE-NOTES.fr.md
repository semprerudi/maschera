# MASCHERA 2.9.2

**MASCHERA pour les organisations : un serveur, des réglages propres à chaque utilisateur et des règles fixées par l'informatique.** Derrière un proxy d'authentification, chaque utilisateur garde ses propres modèles, règles et réglages. L'informatique peut désactiver la recherche de mises à jour, faire masquer certains tags en tout temps, fixer la liste des services d'IA et ajouter des règles centrales, et l'interface affiche ces règles ouvertement. Une fiche technique et un guide du serveur en allemand et en anglais décrivent ce qui circule où et comment le vérifier. La détection est aussi précise qu'en 2.8.0 (36 fuites sur 2000 textes d'exercice, 6 sur les documents de référence), et moins de noms sont pris pour des organisations.

## Pour les organisations

- **Des réglages propres à chaque utilisateur sur un serveur commun.** Si MASCHERA tourne derrière un proxy d'authentification, `MASCHERA_BENUTZER_KOPF` indique l'en-tête qui porte le nom d'utilisateur. Chaque utilisateur a alors ses propres modèles, règles, préférences de texte en clair et réglages, dans un dossier que seul le service peut lire. Sans en-tête valable, le service refuse la requête au lieu de se rabattre sur un dossier commun.
- **Des règles fixées par l'informatique** depuis un dossier en lecture seule (`MASCHERA_VORGABEN`, sinon `/etc/maschera`) : pas de recherche de mises à jour, des tags qui ne doivent jamais rester en clair, une remarque avec un lien, une liste fixe de services d'IA et des règles centrales qui s'appliquent même si un utilisateur désactive ses propres règles. Une règle erronée de l'informatique arrête le démarrage au lieu d'être ignorée.
- **L'interface affiche ces règles** au lieu de refuser seulement à l'enregistrement : la recherche de mises à jour disparaît du menu, les tags obligatoires sont verrouillés (aussi pour « Supprimer »), les services fixes ne peuvent pas être modifiés, et la remarque de l'informatique apparaît au-dessus du champ de saisie, dans la langue de l'interface.
- Une règle personnelle qui reprend l'identifiant ou l'espace réservé d'une règle de l'informatique est refusée à l'enregistrement, au lieu d'être annoncée comme enregistrée puis ignorée.
- **Fiche technique et guide du serveur** en allemand et en anglais ([DATASHEET.md](https://github.com/semprerudi/maschera/blob/main/docs/DATASHEET.md), [SERVER_SETUP.md](https://github.com/semprerudi/maschera/blob/main/docs/SERVER_SETUP.md)) : flux de données, ce qui est enregistré, accès par le proxy d'authentification, conteneur, chaîne d'approvisionnement et limites, avec des commandes pour vérifier chaque point.

## Détection

- Les résultats de la forme « nom, fonction, entreprise » sont coupés aux virgules, et le nom devient une personne. Sur 2000 textes d'exercice, 262 noms au lieu de 368 sont classés comme organisation.
- La civilité dans l'en-tête d'une lettre reste lisible au lieu de devenir un marqueur d'organisation dans toute la lettre, comme annoncé avec 2.8.0.

## Sécurité

- Les documents téléversés ne touchent plus le disque : ils restent en mémoire et parviennent au processus de lecture par un tube.
- « Ouvrir dans le navigateur » remet au navigateur un jeton à usage unique au lieu de la clé de session, qui pouvait sinon apparaître dans la liste des processus.
- Le contrôle des PDF lit chaque flux compressé comme le fait la bibliothèque PDF. Ce qu'il ne peut pas lire est refusé, pas laissé passer.
- Les lecteurs de documents ont été soumis à du fuzzing. Un en-tête de courriel cassé ou un fichier Word ou Outlook endommagé donnent désormais un message clair en quatre langues au lieu d'une erreur.
- Le téléchargement du modèle et la recherche de mises à jour passent uniquement par https.
- Chaque fichier de la version porte une attestation de provenance signée (SLSA), pas seulement l'image Docker.

## Corrections

- Des règles personnelles dans un autre format (`patterns:` au lieu de `rules:`) sont désormais refusées au lieu d'être enregistrées comme zéro règle. Le message à l'enregistrement indique le nombre de règles chargées (ticket n° 24).

## Sous le capot

- Les constatations des contrôles par **Claude Opus 5.5** (du candidat 2.8.0 et de la stratégie d'ensemble) et par **Google Gemini Neon** (dans Antigravity) ont été reproduites et corrigées avec **Claude Code (Anthropic, Claude Opus 5.5)**, chacune avec son propre test.
- Les tests sur GitHub tournent sur exactement les versions de paquets livrées. mypy vérifie strictement le noyau, et un OpenSSF Scorecard et un contrôle de publiccode.yml tournent à chaque modification.
- Les versions 2.9.0 et 2.9.1 ont été étiquetées mais pas livrées. Pour 2.9.0 : le test de fumée des paquets Windows et macOS s'est arrêté, car ses lettres de référence montraient encore le masquage de 2.8.0. Cette version a le même contenu, avec la référence mise à jour ; la comparaison tourne désormais aussi avant chaque version. Pour 2.9.1, la vérification de style ruff a trouvé une directive superflue ; elle tourne désormais aussi avant chaque version.
- Un modèle de menaces en anglais : [THREAT_MODEL.md](https://github.com/semprerudi/maschera/blob/main/docs/THREAT_MODEL.md).
- Le paquet pour Mac Intel s'arrêtera avec la dernière version avant que GitHub ne retire ses machines Intel (vers août 2027) ; Docker reste disponible pour ces Mac.
