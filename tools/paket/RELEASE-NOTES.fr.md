# MASCHERA 3.0.0

**MASCHERA vous rend désormais des documents entiers masqués, dans leur propre format, et pas seulement du texte.** La détection masque en outre davantage d’identifiants en entier, et les paquets sont plus légers.

## L’essentiel

- **Des documents entiers, masqués dans leur format.** Word, PDF, images, PowerPoint, Excel et OpenDocument, modèles compris. La mise en forme reste, chaque marqueur est surligné en noir. Dans les PDF et les images, la valeur reçoit une barre noire et est retirée, pas seulement cachée.
- **Avec tags ou noirci.** Avec tags, la réponse d’une IA peut être rétablie. Noirci, le fichier est destiné à des personnes et ne peut plus être rétabli.
- **Les endroits cachés aussi.** En-têtes et pieds de page, commentaires, suivi des modifications, masques des diapositives, notes et texte des images sont masqués ; l’auteur et l’entreprise sont supprimés. Pour finir, MASCHERA relit le fichier terminé et avertit s’il contient encore une valeur.
- **Images et scans** (PNG, JPEG, BMP, TIFF, GIF) sont lus par reconnaissance de texte.
- **Meilleure détection.** Numéros de suivi, numéros de TVA étrangers, un jour de la semaine devant une date, mots avec trait d’union ainsi que mois et année sont désormais masqués en entier. Mesuré comme travaille l’application : 27 fuites au lieu de 36 sur 2000 textes d’exercice, 0 au lieu de 3 sur les documents de référence.
- **Pour d’autres programmes :** une interface et un serveur MCP. Des outils d’IA comme Claude Desktop peuvent utiliser MASCHERA et ne voient que du texte masqué.
- **Des paquets plus légers sans PyTorch**, avec les mêmes résultats.
- **Plus simple à utiliser :** deux vues au lieu de cinq étapes. « Masquer » montre l’original à côté du texte masqué et de son vocabulaire ; souvent, le travail s’arrête là. « Continuer avec l’IA » montre le prompt, la réponse et le texte final. On passe de l’une à l’autre en haut, une coche verte marque l’étape terminée, et « Reprendre dans le prompt » mène directement à la seconde vue. Dans une fenêtre étroite, « Texte » et « Vocabulaire » sont deux onglets, les messages sont des bannières en trois couleurs, et l’aide explique les deux vues et, pour chaque format, ce qui arrive à votre fichier. Les boutons principaux en couleur se trouvent sous leur carte, et la touche Tab suit la page telle qu’on la voit.
- **Pour les organisations :** le journal du serveur ne nomme plus que le type d’erreur, jamais un morceau de texte.
