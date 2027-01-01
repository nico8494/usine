# Brancher une application sur l'usine

Une application garde dans son dépôt ses specs, son code et six workflows courts (ce dossier) qui
appellent ceux de l'usine dans une version fixée (`@v1`). Toute la logique reste dans l'usine.

## Fichiers à copier dans le dépôt de l'application

| Fichier | Rôle |
|---|---|
| `.github/workflows/usine-implemente.yml` | déclencheurs (merge d'une spec, lancement par la console) et file d'attente |
| `.github/workflows/usine-relit.yml` | relecture de chaque PR de l'usine |
| `.github/workflows/usine-expertise.yml` | relecture experte des PR SPEC-Métier et SPEC-Fondation (jamais Interface ni Delivery) |
| `.github/workflows/usine-suite.yml` | lot interface après le lot métier |
| `.github/workflows/approbation.yml` | approbation du propriétaire sur les PR sensibles |
| `.github/workflows/controles.yml` | lint, tests, traçabilité, specs, fondation, secrets, zones sensibles, périmètre |
| `specs/delivery.yaml` | Spec Delivery de l'application (voir `tests/exemple/specs/delivery.yaml`) |
| `specs/architecture.yaml` | modules et contrats (vide au départ) |
| `specs/referentiel/NORMES.md`, `INVARIANTS.md` | fondation (vide au départ) |
| `CLAUDE.md` | règles propres à l'application, importe celles de l'usine |
| `pyproject.toml` | paquet Python, dépendances, réglages ruff et pytest (contrôles `lint` et `tests`) |
| `.gitignore` | exclut `.usine/` et les commandes copiées de l'usine |
| `.github/CODEOWNERS` | approbation du propriétaire sur Delivery, fondation et zones sensibles |

Marques à remplacer dans ces fichiers : `__NOM__` (nom affiché), `__DEPOT__` (nom du dépôt),
`__APP__` (nom du paquet Python, en minuscules), dates `AAAA-MM-JJ`. Créer `src/__APP__/__init__.py`
et générer `docs/architecture.md` (`python .usine/scripts/gen_architecture.py`). Les gabarits des
exigences sont dans l'usine : `.usine/gabarits/`.

Une application avec PostgreSQL passe `postgres: true` (et, si besoin, `variable_base`) dans
`usine-implemente.yml`, `usine-relit.yml` et `controles.yml`. Les contrôles propres à sa pile
(ressources d'interface, par exemple) restent dans un workflow de l'application.

## Variante : application livrée en artefact Claude, sans serveur (REQ-USINE-019)

Copier ce dossier, puis `modeles/application-artefact/` par-dessus (mêmes marques) : sa spec
Delivery, son `pyproject.toml`, son `CODEOWNERS` et son workflow de collecte remplacent ou
complètent ceux du modèle commun. Ni `Dockerfile`, ni `infra/`, ni `deploy/`. Les réglages GitHub
sont les mêmes ; la branche de données se crée seule à la première collecte.

## Réglages GitHub, une fois par dépôt

1. **Secret** : `CLAUDE_CODE_OAUTH_TOKEN` (abonnement Claude de Nicolas). L'usine est un dépôt
   public : chaque application la lit avec son propre jeton, sans secret ni réglage d'accès.
2. **Merge des PR** (Settings → General → Pull Requests) : cocher **Allow squash merging** et
   **Allow auto-merge**. Sans ce dernier, l'implémenteur ne peut pas programmer le merge de sa
   PR Code (`gh pr merge --auto --squash` refusé) et s'arrête : leçon de la PR 3 de
   `nico8494/building-blocks`, 27/12/2026.
3. **Protection de `main`** (ruleset) : suppression et push forcé interdits, PR obligatoire,
   contrôles obligatoires nommés `usine / <job>` : `usine / lint`, `usine / tests`,
   `usine / traceability`, `usine / specs`, `usine / fondation`, `usine / titre`,
   `usine / secrets`, `usine / sensitive-paths`, `usine / perimetre`, `usine / revue-agent`,
   `usine / approbation-nicolas` (plus les contrôles propres à l'application) ; GitHub ne les
   propose qu'après leur premier passage, sur la PR d'amorçage. Contournement : « Repository
   admin ». Facultatif : la **file de fusion** (merge queue) à la place de « branche à jour
   avant fusion », pour que chaque merge ne remette plus les autres PR en retard.
4. **CODEOWNERS** : le propriétaire sur `specs/delivery.yaml`, `specs/referentiel/`,
   `.github/` et les chemins des zones sensibles de la spec Delivery.

## Changer de version d'usine

Remplacer `@v1` et `version: v1` par la nouvelle version dans les six fichiers, dans une seule
PR SPEC-Delivery, à un moment où aucun run de l'usine n'est en cours.

## Projet Claude de l'application

Un projet Claude par application. Ses instructions tiennent en quatre lignes ; tout le reste
est dans `CONSOLE.md` de l'usine, à la version appelée :

```
Application : <Nom> — dépôt GitHub : nico8494/<depot> — usine : v1.

Tu es la console de mon usine. Au démarrage de chaque session : rattache et clone le dépôt
ci-dessus, extrais l'usine (git clone -q --depth 1 --branch v1
https://github.com/nico8494/usine .usine), puis lis et suis .usine/CONSOLE.md, qui fait foi.
Ne touche à aucune autre application depuis ce projet.
```

## Building blocks

Les PR sur `nico8494/usine` et `nico8494/building-blocks` se font uniquement depuis le projet
Claude « Usine & building blocks ». La console de l'application n'en ouvre pas : elle donne à
Nicolas un prompt à y coller (`CONSOLE.md`, « Besoin d'un changement de l'usine ou d'un
building block »).

Avant de déclarer un building block, l'application est inscrite avec lui au registre de
l'usine (`applications.yaml`, PR Harness, par ce prompt). Son modèle `controles.yml` accepte le
lancement manuel `building_blocks_ref` : le dépôt des building blocks s'en sert pour la retester
avant de publier une nouvelle version (REQ-USINE-018).

Pour utiliser un building block de `nico8494/building-blocks` : section `building_blocks` de
`specs/delivery.yaml` et ligne de dépendance dans `pyproject.toml` (exemples en commentaire
dans les deux modèles), dans une PR SPEC-Delivery. Le dépôt des building blocks lui-même suit
`modeles/building-blocks/README.md`.
