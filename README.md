# Usine commune

Harness partagé par toutes les applications de Nicolas : les agents (implémenteur, relecteur,
expert métier) et les contrôles qui transforment des specs validées en code, testé et déployé.

- **Commun ici** : scripts de contrôle, garde, commandes des agents, workflows réutilisables,
  règles de l'usine (`REQ-USINE`).
- **Propre à chaque application**, dans son dépôt : `specs/profil-usine.yaml` (chemins,
  préfixe des écrans, zones sensibles, profil d'expert, pile, déploiement), ses specs
  (fondation, métier, interface), son code.

Les scripts s'exécutent contre le dépôt d'une application : `USINE_APP=<dossier>` ou le dossier
courant. `tests/exemple/` est une petite application d'essai qui sert de banc de test.

Version en préparation : v1 (lots 1 à 4, voir les PR).
