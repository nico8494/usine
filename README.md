# Usine commune

Harness partagé par toutes les applications de Nicolas : les agents (implémenteur, relecteur,
expert métier) et les contrôles qui transforment des specs validées en code, testé et déployé.

- **Commun ici** : scripts de contrôle, garde, commandes des agents, workflows réutilisables,
  règles de l'usine (`REQ-USINE`).
- **Propre à chaque application**, dans son dépôt : ses specs aux quatre niveaux (Fondation,
  Métier, Interface, Delivery ; Delivery = `specs/delivery.yaml` et la configuration de sa
  chaîne de livraison) et son code.
- **Console** : `CONSOLE.md`, mode d'emploi commun de la session Claude de chaque application.
- **Types de PR** : PR Harness ici ; PR SPEC-<Niveau> et PR Code dans les applications (voir
  `CLAUDE.md`).

Les scripts s'exécutent contre le dépôt d'une application : `USINE_APP=<dossier>` ou le dossier
courant. `tests/exemple/` est une petite application d'essai qui sert de banc de test.

Version publiée : `v1` (étiquette déplacée après chaque PR Harness compatible).
