# MASCHERA 2.8.0

**Des paquets traçables, la fenêtre de l'application réservée à elle-même, et les noms après une civilité abrégée reconnus.** Les paquets pour Windows, macOS, AppImage et Docker n'installent plus que des paquets Python fixés avec somme de contrôle et contiennent les licences de tout ce qu'ils embarquent ; Windows et macOS tirent leur liste des composants du paquet lui-même. La détection est aussi précise qu'en 2.7.0 (35 fuites sur 2000 textes d'exercice, 6 sur les documents de référence).

## Détection

- **Les noms après une civilité abrégée** (« M. Lenoir », « Fr. Meier », « Hrn. Zbinden », « RA Kurt Bühler ») sont une personne, même quand le modèle les prend pour une organisation. Jusqu'ici, ils restaient lisibles dès que les organisations devaient rester en clair. Après une civilité au pluriel, cela vaut aussi pour le second nom (« MM. Dubois et Favre », « Herren Meier und Graf »).
- Une civilité que le modèle prend seule pour une organisation (« Frau », « Monsieur ») reste lisible. Dans un en-tête de lettre, où le modèle prend civilité et nom ensemble pour une organisation, la civilité peut encore devenir un marqueur d'organisation ; aucun nom ne reste visible.
- Si un courriel transféré ne peut pas être décodé, une remarque le signale. Jusqu'ici, son texte brut passait sans un mot, et les noms qu'il contenait n'étaient pas vérifiés.

## Interface

- Avant de laisser les organisations ou les fonctions en clair, une remarque explique que le modèle englobe parfois un nom dans un résultat « nom, fonction, entreprise », et que ces noms restent alors lisibles.
- Si le fichier des réglages ne peut pas être lu, les réglages le disent au lieu de reprendre en silence les valeurs par défaut.
- Formulations plus professionnelles dans les menus, les messages, l'aide, les mentions légales, l'accueil et la fenêtre de démarrage, dans les quatre langues.
- « Signaler un problème » indique dans les informations système les cinq dernières erreurs techniques : heure, clé et type, jamais leur texte. Elles restent en mémoire et n'apparaissent que sur votre propre ordinateur.

## Sécurité et paquets

- **Dans la fenêtre de l'application, l'interface n'appartient qu'à elle :** chaque démarrage crée une clé de session, et les autres programmes du même ordinateur sont refusés. Les modes serveur et navigateur restent inchangés.
- **Paquets fixés avec somme de contrôle :** Windows, macOS, AppImage et Docker n'installent leurs dépendances Python qu'à partir de listes verrouillées (`tools/paket/sperre/`) ; le Flatpak était déjà fixé avec des sommes de contrôle. Une même construction ne prend plus des paquets différents selon le jour, et un fichier remplacé arrête la construction.
- Le SBOM de Windows et de macOS indique ce qui se trouve dans le paquet, pas tout l'environnement de construction. L'image Docker porte une provenance signée (SLSA) ; le README montre comment la vérifier.
- Windows, macOS, AppImage et Docker contiennent les textes de licence de toutes les bibliothèques fournies dans `lizenzen-dritter.txt` ; dans le Flatpak, ils figurent dans les métadonnées de chaque bibliothèque.
- Les règles, modèles, préférences et réglages ne sont lisibles que par vous et sont écrits en une seule étape : si l'écriture s'interrompt, l'ancien fichier reste intact.
- Le service local ne répond plus à l'adresse `0.0.0.0` ; sous Linux et macOS, une page web étrangère pouvait l'atteindre par là.
- Le démarrage vérifie aussi les poids du modèle par rapport au manifeste, pas seulement les petits fichiers. Le paquet pour Mac Intel, avec son modèle ONNX, est couvert par `SHA256SUMS`.
- Pour le paquet Mac Intel, le code source indique toutes les failles connues de son PyMuPDF 1.28.2 et si MASCHERA peut les atteindre.

## Sous le capot

- Les constatations des contrôles complets par **Google Gemini Neon** (dans Antigravity), **Qwen3.8-27B** (en local, dans Unsloth Studio) et **Claude Opus 5.5** ont été reproduites et corrigées avec **Claude Code (Anthropic, Claude Opus 5.5)**, chacune avec son propre test.
- Le lecteur de documents, le démarrage de la fenêtre et le paquet suisse sont découpés en parties plus petites et nommées. ESLint vérifie désormais l'interface, ruff davantage de classes de règles, et plusieurs tests appellent le code au lieu de chercher dans son texte.
- Le README montre le déroulement sous forme de courte animation.
- Le site a une nouvelle page en quatre langues pour protéger vos documents avant ChatGPT & Co. : [www.maschera.ch/fr/proteger-documents-chatgpt/](https://www.maschera.ch/fr/proteger-documents-chatgpt/).
