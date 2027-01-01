# <Nom de l'écran> — exigences d'interface

<!-- Gabarit allégé du niveau interface (REQ-USINE-009). Copier dans specs/interface/REQ-<PRÉFIXE D'INTERFACE>.md (préfixe d'interface de la spec Delivery).
- Pas de ligne « Normes » : les normes s'appliquent au métier, pas aux écrans.
- La ligne « Données » est obligatoire : elle cite l'exigence métier (ou fondation) qui fournit
  chaque valeur affichée. Si une donnée n'existe pas encore côté métier, écrire d'abord
  l'exigence métier.
- Aucun calcul : l'écran affiche, trie, filtre et transmet ; il ne calcule aucune valeur
  métier.
- Une exigence métier ne cite jamais une exigence d'interface. -->

## <PRÉFIXE D'INTERFACE>-<NNN> — <Écran ou élément d'écran>

- **Statut** : brouillon
- **Contexte** : <ce que Nicolas doit pouvoir voir ou faire, décision et date>

### Règle

| Élément | Valeur |
|---|---|
| Adresse | `GET /<chemin>`, protégée ou non (exigence d'accès qui s'applique) |
| Écran | <blocs affichés, ordre, libellés exacts, maquette de référence> |
| Actions | <boutons, `POST` correspondants, messages> |
| Données | <REQ-… métier fournissant chaque valeur affichée> |
| Calculs | Aucun <!-- page en artefact : citer l'exigence métier du calcul appelé --> |

### Critères d'acceptation

- Avec <données du jeu de référence>, l'écran affiche <valeurs exactes, formatées>.
- <Cas d'erreur ou d'accès : comportement exact.>
