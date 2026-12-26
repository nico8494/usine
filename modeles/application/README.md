# Brancher une application sur l'usine

Une application garde dans son dépôt ses specs, son code et six workflows courts (ce dossier) qui
appellent ceux de l'usine dans une version fixée (`@v1`). Toute la logique reste dans l'usine.

## Fichiers à copier dans le dépôt de l'application

| Fichier | Rôle |
|---|---|
| `.github/workflows/usine-implemente.yml` | déclencheurs (merge d'une spec, lancement par la console) et file d'attente |
| `.github/workflows/usine-relit.yml` | relecture de chaque PR de l'usine |
| `.github/workflows/usine-expertise.yml` | relecture experte des PR Spec métier et fondation (jamais l'interface ni le profil) |
| `.github/workflows/usine-suite.yml` | lot interface après le lot métier |
| `.github/workflows/approbation.yml` | approbation du propriétaire sur les PR sensibles |
| `.github/workflows/controles.yml` | lint, tests, traçabilité, specs, fondation, secrets, zones sensibles, périmètre |
| `specs/profil-usine.yaml` | profil d'usine de l'application (voir `tests/exemple/specs/profil-usine.yaml`) |

Une application avec PostgreSQL passe `postgres: true` (et, si besoin, `variable_base`) dans
`usine-implemente.yml`, `usine-relit.yml` et `controles.yml`. Les contrôles propres à sa pile
(ressources d'interface, par exemple) restent dans un workflow de l'application.

## Réglages GitHub, une fois par dépôt

1. **Secrets** : `CLAUDE_CODE_OAUTH_TOKEN` (abonnement Claude de Nicolas) et `USINE_TOKEN`
   (jeton en lecture seule sur `nico8494/usine`, tant que l'usine est un dépôt privé).
2. **Accès à l'usine** : dans `nico8494/usine`, Settings → Actions → General → Access, autoriser
   les dépôts de `nico8494` à utiliser ses workflows.
3. **Protection de `main`** : contrôles obligatoires nommés `usine / <job>` (par exemple
   `usine / approbation-nicolas`, `usine / revue-agent`, `usine / tests`) ; activer la **file de
   fusion** (merge queue) à la place de « branche à jour avant fusion » : chaque merge ne remet
   plus les autres PR en retard.
4. **CODEOWNERS** : le propriétaire sur `specs/profil-usine.yaml`, `specs/referentiel/`,
   `.github/` et les chemins des zones sensibles du profil.

## Changer de version d'usine

Remplacer `@v1` et `version: v1` par la nouvelle version dans les six fichiers, dans une seule
PR Harness, à un moment où aucun run de l'usine n'est en cours.
