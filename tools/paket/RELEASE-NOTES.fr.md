# MASCHERA 2.5.1

**Mise à jour de sécurité et de fiabilité, merci de mettre à jour.** Six contrôles indépendants par un second modèle d'IA, **Google Gemini 4 Neon High** (dans Antigravity), ont trouvé des points faibles dans la lecture des PDF, Word et courriels. Chaque constatation a été reproduite et corrigée avec **Claude Code (Anthropic, Claude Opus 5.5)**, chacune avec son propre test.

- **PDF :** PyMuPDF 2.2 avec Brotli 1.2.1, qui n'a plus la faille CVE-2026-111497, seulement le cœur, sans les paquets supplémentaires qui apporteraient onnxruntime. PDF et Word sont désormais lus dans un **processus séparé** avec une limite de temps (et de mémoire sous Linux et dans Docker) : un fichier endommagé ou préparé s'arrête là, pas dans l'app. Le contrôle préalable contre Brotli ferme d'autres failles.
- **Word :** un fichier avec une taille falsifiée dans le ZIP ou des tableaux profondément imbriqués pouvait remplir la mémoire. Ce n'est plus possible.
- Un **site web étranger** ouvert dans le même navigateur ne peut plus rien déclencher dans MASCHERA : les POST et PUT d'autres sites sont refusés.
- Une saisie erronée à l'API donne un refus au lieu d'un plantage. Les réponses ne contiennent plus de chemins du serveur.
- Qui avait confirmé un **type particulièrement sensible** en clair ne pouvait plus masquer ensuite. Corrigé.
- **Plus de graphies** sont entièrement masquées : IBAN en minuscules, en groupes inégaux, sur un saut de ligne ou avec « - », courriel avec accent ou apostrophe, téléphone avec « (0) », AVS avec traits d'union ou barres obliques, plaques en deux groupes, Amex et Diners, montants comme « 280 CHF », « 350.- Fr. », « EUR 12.500,00 » ou « Frs. 1'200.– », référence QR et IDE dans d'autres graphies. Si deux trouvailles se chevauchent, le reste reste masqué ; un rôle familial juste avant un nom aussi.
- Sur 2000 cas synthétiques : taux de fuite 0,15 % au lieu de 0,16 %, F1 0,900. Les documents de référence restent à 6 fuites.
- **Word** lit correctement champs de formulaire, zones de texte, formules et tableaux imbriqués, aussi en Strict Open XML, et signale ce qu'il ne lit pas. **Courriel** lit entièrement les messages transférés, toutes les parties texte, les invitations, Reply-To, Bcc et les en-têtes répétés. **Outlook** montre la date, l'adresse de l'expéditeur, Bcc et les destinataires. **PDF** signale les pages scannées, notes, pièces jointes, liens courriel et métadonnées.
- Les fichiers texte en UTF-16 sont lus correctement, les fichiers binaires mal nommés refusés.
- Vue étroite : chaque tuile occupe quatre cinquièmes de la hauteur libre, vide ou remplie ; on voit le dernier cinquième de la suivante. En vue large, les étapes sont au centre, « Nouveau » à gauche. Le masquage à la main n'abîme plus les espaces réservés.
- **Tests :** des générateurs de variantes produisent toutes les combinaisons pour les numéros (type, séparateur, langue), les courriels imbriqués et les graphies du filtre PDF, au lieu de cas isolés.
