# <Nom du module> — exigences

<!-- Gabarit : copier dans specs/<id>/REQ-<PREFIXE>.md.
Règles de forme (vérifiées par .usine/scripts/check_specs.py) :
- chaque exigence commence par « ## REQ-<PREFIXE>-<NNN> — <titre> » ;
- le préfixe est celui du module dans specs/architecture.yaml ;
- une ligne « - **Statut** : brouillon » ou « - **Statut** : validée » ;
- une sous-section « ### Critères d'acceptation » non vide.
Seules les exigences « validée » sont implémentées par l'usine et doivent avoir un test.
Gabarit du niveau métier ; pour un écran : exigence_interface.md ; pour la fondation :
exigence_fondation.md (REQ-USINE-009). Une exigence métier ne cite jamais une exigence d'interface.
Un identifiant n'est jamais réutilisé : une exigence abandonnée passe au statut « retirée ». -->

## REQ-<PREFIXE>-001 — <Titre court>

- **Statut** : brouillon
- **Contexte** : <pourquoi cette règle existe, source (texte officiel ou décision de Nicolas datée)>

### Règle

| Condition | Résultat |
|---|---|
| <cas> | <ce que fait l'application> |

### Critères d'acceptation

- Avec <données d'entrée précises, issues du jeu de référence si possible>,
  l'application produit <résultat chiffré exact>.
