# Modèle du dépôt `nico8494/building-blocks` (REQ-USINE-017)

Le dépôt des building blocks est une application de l'usine comme une autre, avec quatre
différences :

| Point | Building blocks |
|---|---|
| Visibilité | **public** (aucun secret) : les applications privées l'installent sans jeton |
| Spec Delivery | pas de section `interface` (aucun écran) ; expert désactivé ; `code: src/building_blocks/` |
| Paquet | `building_blocks`, un sous-paquet par building block (`building_blocks/lecture_ia/`), ses dépendances propres en extras (`[project.optional-dependencies] lecture-ia = [...]`) |
| Version | en plus des six workflows d'appel, `version.yml` (ce dossier) : `v1` suit `main` à CI verte, après le retest de chaque application utilisatrice (REQ-USINE-018) |
| Contrat | `contrat_public: true` dans la spec Delivery : toute rupture d'une exigence validée est bloquée sans le label `contrat:rupture` |
| Secret en plus | `USINE_APPS_TOKEN` : jeton GitHub à grain fin, sur les dépôts des applications utilisatrices, droits « Actions : lecture et écriture » et « Contents : lecture » ; il lance leur CI avant publication |

Chaque building block est un module de `specs/architecture.yaml` (`niveau: metier`), avec son
`module.md` (responsabilité, contrat d'entrée et de sortie) et ses exigences. Le schéma généré
`docs/architecture.md` sert de catalogue à toutes les applications.

Règles de conception d'un building block :
- rien de propre à une application : ni vocabulaire métier, ni règle, ni constante d'un
  domaine (taux, comptes…) ; ce qui varie d'une application à l'autre (consigne, schéma de
  réponse, contrôles, configuration) est un **paramètre** fourni par l'application ;
- pas d'accès direct à la base de l'application : une trace ou un stockage passe par une
  fonction fournie par l'application ;
- un changement incompatible ne se merge pas dans `main` : il prépare une `v2`.

Amorçage : comme une application (`.usine/modeles/application/README.md`), avec ce dossier en
plus, puis réglages GitHub identiques (secret `CLAUDE_CODE_OAUTH_TOKEN`, Allow squash merging
et Allow auto-merge, ruleset de `main`), et le réglage d'approbation des contributeurs externes
(Settings → Actions → General), puisque le dépôt est public.
