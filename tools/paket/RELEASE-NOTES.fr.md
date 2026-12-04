# MASCHERA 2.7.0

**Beaucoup moins de fuites, et tout ce que vous nous avez signalé.** Sur 2000 textes d'exercice, 35 données personnelles restent lisibles en tout ou en partie, contre 398 avec 2.5.1. Deux contrôles complets par des seconds modèles d'IA, **Google Gemini Neon** (dans Antigravity) et **Qwen3.8-27B** (en local, dans Unsloth Studio), ont été reproduits et corrigés avec **Claude Code (Anthropic, Claude Opus 5.5)**, chaque constatation avec son propre test. 2.6.0 n'a pas été publiée séparément ; ses changements sont inclus ici.

## Détection

- **Les professions restent masquées en entier.** Jusqu'ici, le premier mot restait souvent lisible (« Analyste », « Sostituto verificatore ») quand le reste était lu comme une organisation.
- Les **numéros de dossier** sont masqués en entier, pas en morceaux (« 526.4-1441/3/2/1 »), aussi derrière leur étiquette à la ligne suivante.
- Un **âge** après un nom (« Anna Meier (65) ») et les **noms de lieux** composés sont masqués plus sûrement.
- Un numéro AVS avec un chiffre de contrôle faux est masqué si une étiquette AVS figure sur la même ligne.
- **Un nom après un titre** (« Dr Marco Berset », « Maître Olivier Favre », « l'Avv. Matteo Fontana ») compte comme nom, même si le modèle y voit une organisation. Jusqu'ici, il était masqué, mais lisible dès que les organisations devaient rester en clair.
- **Moins de masquage inutile :** articles, formules de politesse, titres de procès-verbaux (« Traktanden », « Protokoll », « procès-verbal », « verbale », « agenda ») et intitulés comme « Présidence » restent lisibles. Les sigles de rôle comme « PL » sont une profession, des initiales juste après un nom (« Petra Arnold, PA ») un nom.
- Sur 2000 textes d'exercice : taux de fuite 0,04 % (35 fuites ; 2.5.1 : 0,15 %, 398). Les documents de référence restent à 6 fuites. La ponctuation à côté d'un espace réservé ne compte plus comme fuite.

## Interface

- **Signaler un problème** ouvre une boîte de dialogue : ce qui doit figurer dans un signalement, l'avertissement de ne jamais coller de vraies données personnelles, et les informations système à copier dans un signalement préparé sur GitHub.
- Dans la fenêtre de l'app, **Enregistrer et redémarrer** fonctionne à nouveau.
- Les longues suites de lignes vides des courriels et PDF deviennent un seul saut de paragraphe.
- Au clavier, un cadre montre le champ actif, et Tab reste dans une boîte de dialogue ouverte.
- Un fichier endommagé de modèles ou de types en clair est signalé au lieu de paraître vide.
- Sans dictionnaire, MASCHERA ne dit plus « anonymisé définitivement », et l'écran d'accueil ne promet plus que l'IA ne voit jamais tes données : ce qui a été manqué reste dans le texte.

## Sécurité et paquets

- Les règles personnelles s'arrêtent après 2 secondes par règle et par texte au lieu de bloquer le service.
- La page d'erreur de la fenêtre n'insère plus l'erreur en HTML. Le contrat, le tokenizer et la configuration du modèle sont vérifiés au démarrage par leurs sommes de contrôle.
- L'AppImage porte sa source de mise à jour au format GitHub : Gear Lever et l'installateur de paquets de CachyOS retiennent d'où elle vient.
- Une version n'est construite que si la suite de tests passe sur le commit étiqueté.
- `SHA256SUMS` est signé avec cosign, SBOM désormais aussi pour Windows et les deux Mac. L'image Docker et l'AppImage sont environ 170 Mo plus petites.

## Sous le capot

- Le code est découpé en parties plus petites (service, fenêtre, interface), le paquet suisse est interchangeable, et chaque fonction porte des types vérifiés par mypy.
- Nouveaux tests dans un vrai navigateur (Chromium) : pas d'erreur dans la console, parties cachées vraiment cachées, focus clavier, largeur de téléphone sans défilement latéral. Couverture des tests : 79 %.
