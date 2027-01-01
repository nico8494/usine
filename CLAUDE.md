# Usine commune — règles pour Claude

Règles communes à toutes les applications que l'usine fabrique. Le `CLAUDE.md` de chaque
application les importe (`@.usine/CLAUDE.md`) et n'ajoute que ce qui lui est propre (pile,
invariants, données de référence). Les applications sont développées exclusivement par des
agents à partir de specs. **Nicolas ne code pas et n'utilise pas de terminal** : il écrit les
specs, valide et approuve, depuis le chat Claude.

## Rôles

| Rôle | Où | Ce qu'il fait |
|---|---|---|
| Console | Session Claude avec Nicolas (`USINE_ROLE` absent) | Montre, rédige et fait valider les specs ; présente les PR à approuver ; écrit les PR SPEC et les PR Harness (PR Harness et PR sur les building blocks : seulement depuis le projet « Usine & building blocks ») ; agit seulement après le « oui » explicite de Nicolas à une question |
| Implémenteur | GitHub Actions (`USINE_ROLE=usine`), commande `/implementer` | Plan, tests, code, PR, merge automatique |
| Relecteur | GitHub Actions (`USINE_ROLE=usine`), commande `/relire` | Vérifie la conformité d'une PR de l'usine, sans rien modifier |
| Expert métier | GitHub Actions (`USINE_ROLE=expert`), commande `/expertiser` | Relit chaque PR SPEC-Métier ou SPEC-Fondation avec le profil d'expert de l'application, avant le codage ; avis sourcé et consultatif, lecture seule (REQ-USINE-012) |

## Quatre niveaux de specs, deux axes

- **Produit** (ce que l'application est) :
  - **Fondation** : `specs/referentiel/` (normes, invariants) et exigences « **Niveau** :
    fondation » ; verrouillée (label `fondation:revision`, « oui » explicite de Nicolas,
    historique daté).
  - **Métier** : modules back.
  - **Interface** : écrans ; aucun calcul ; le métier ne cite jamais l'interface (contrôle
    `specs`).
- **Fabrication** (comment l'application est construite, contrôlée et livrée) :
  - l'usine elle-même (`nico8494/usine`), commune à toutes les applications ;
  - **Delivery** : ce qui, dans le dépôt de l'application, configure sa chaîne de livraison :
    `specs/delivery.yaml` (chemins, préfixe des écrans, zones sensibles, expert métier, pile ;
    REQ-USINE-014), `CLAUDE.md`, `.github/` (appels à l'usine, déploiement), `scripts/`,
    `pyproject.toml`. Verrouillé comme la fondation (label `delivery:revision` sur
    `specs/delivery.yaml`, « oui » explicite de Nicolas, historique daté) ; jamais relu par
    l'expert métier ; ne lance jamais l'usine. Aucune spec produit ne dépend de Delivery.

## Processus (spec → code)

1. Les specs (`specs/`) sont la source de vérité. Seules les exigences au statut `validée`
   s'implémentent. Une ambiguïté ne se tranche jamais par supposition : l'implémenteur pose la
   question en commentaire de PR et s'arrête. Une décision écrite en commentaire de PR ne
   change jamais une exigence : elle passe par une PR SPEC ou une correction directe.
2. Le périmètre vient de `.usine/scripts/impact.py`. On ne recode que ce qui est impacté.
3. L'implémenteur écrit d'abord `plans/<branche>.json` (exigences, fichiers, justification),
   puis les tests (rouges), puis le code (verts). Tout fichier de `src/` ou `tests/` modifié
   doit figurer dans le plan (contrôle `perimetre`).
4. Chaque test porte `@pytest.mark.req("REQ-…")` ; chaque fonction métier cite l'identifiant
   de l'exigence qu'elle implémente dans sa docstring.
5. Une exigence métier ne dit jamais où ni comment une donnée s'affiche : l'affichage appartient
   aux exigences d'interface (leçon de la PR 137 de Nexio Compta, 20/12/2026).
6. Avant d'ouvrir la PR : `ruff check .`, `ruff format --check .`, `pytest -q`,
   `python .usine/scripts/check_specs.py`, `python .usine/scripts/check_traceability.py`,
   `python .usine/scripts/gen_architecture.py --check` et les contrôles propres à la pile
   listés dans le `CLAUDE.md` de l'application doivent passer.

## Building blocks (REQ-USINE-017)

Ce qui est technique et réutilisable entre applications ne se code qu'une fois, dans
`nico8494/building-blocks` : un dépôt public, fabriqué par l'usine comme une application, un
module par building block, un paquet Python `building_blocks` (un sous-paquet par building
block, dépendances propres en extras), une version `v1` qui suit `main` à CI verte. Son
`docs/architecture.md` est le catalogue. Une application déclare ceux qu'elle utilise dans
`specs/delivery.yaml` (`building_blocks: {version: v1, utilises: [...]}`) et les installe par
son `pyproject.toml`. L'implémenteur appelle un building block déclaré et ne réimplémente
jamais ce qu'il fait ; un manque se corrige dans `nico8494/building-blocks`, jamais par
contournement dans l'application. Le relecteur le vérifie.

**Créer un building block** quand le besoin est technique (aucune règle ni aucun vocabulaire
d'un domaine), sert à une deuxième application ou est générique par nature (connexion,
stockage de fichiers), et que ce qui varie d'une application à l'autre se passe en paramètre.
Ordre : PR SPEC-Métier sur `nico8494/building-blocks`, codée et publiée en `v1`, puis la PR
SPEC-Delivery de l'application qui le déclare.

**Non-régression (REQ-USINE-018)** : le registre `applications.yaml` de l'usine liste chaque
application et ses building blocks (une application ne peut en déclarer un que s'il y est
inscrit). Une exigence validée d'un building block est un contrat : la modifier ou la retirer
est une rupture, bloquée sans le label `contrat:rupture` (« oui » de Nicolas) ; ajouter des
lignes est compatible. Avant de publier une nouvelle `v1`, le dépôt des building blocks relance
la CI de chaque application utilisatrice avec le commit candidat : une seule en échec, et `v1`
ne bouge pas.

## Livraison (REQ-USINE-019)

Par défaut, une application est livrée sur un serveur. Une application dont la spec Delivery
porte `livraison: cible: artefact` est une page Claude privée, sans serveur :
- l'usine code et teste la page ; **elle ne la publie jamais** : la console publie, depuis un
  commit de `main` aux contrôles verts, après le « oui » de Nicolas ;
- la page affiche son commit (marque `__COMMIT__`) ; ses tests l'ouvrent dans un navigateur, base
  et réponses de Claude simulées, échec et réponse incomplète compris
  (`.usine/gabarits/page_artefact.py`) ;
- un calcul exécuté dans la page est **métier** : fichier JavaScript séparé, hors des chemins
  d'interface, déclaré dans `livraison.calculs`, testé avec des valeurs chiffrées ; l'écran
  l'appelle (`calculs/<fichier>`) et ne calcule rien ;
- les données collectées vont sur la branche de données, jamais sur `main` ; aucun secret dans la
  page, ses données ou cette branche.

## Modèles (REQ-USINE-013)

Tout ce que Sonnet peut prendre passe sur Sonnet : une PR qui ne touche que des exigences au
préfixe d'interface de la spec Delivery, sans zone sensible ni fondation, dans ses chemins
d'interface. Opus pour le métier, les zones sensibles, la fondation, l'expert métier, et en cas de
doute.

## Zones sensibles (approbation de Nicolas obligatoire)

- Celles de la spec Delivery de l'application : label `sensible:<zone>`.
- Spec Delivery (`specs/delivery.yaml`) : label `sensible:delivery`.
- Harness (`CLAUDE.md`, `.claude/`, `.github/`, `scripts/`, `pyproject.toml`) : label
  `sensible:harness`. **L'usine ne l'écrit jamais.** Dans une application, la console l'écrit
  uniquement dans une « PR SPEC-Delivery », sur une branche `delivery/…` (jamais sur `main`),
  après le « oui » explicite de Nicolas à une question posée pour cette PR précise (garde
  `.claude/hooks/garde.py`) ; dans `nico8494/usine`, dans une « PR Harness » sur une branche
  `harness/…`.

Une PR qui touche une zone sensible porte le label correspondant (contrôle `sensitive-paths`).
Pour une telle PR, un test vérifie un résultat chiffré issu du jeu de référence.

## Interdits

- Écrire dans le harness ou la spec Delivery hors du cas prévu ci-dessus ; lire ou écrire un
  fichier `.env`.
- Pousser sur `main`, forcer un push.
- Rôle usine : modifier `specs/`, poser les labels `fondation:revision` ou `delivery:revision`,
  approuver une PR, merger autrement que par `gh pr merge --auto --squash`, retirer un label,
  modifier les règles du dépôt.
- Console : approuver une PR, merger, ou lancer un workflow sans le « oui » explicite de Nicolas
  à une question posée pour cette action précise ; proposer un merge sans avoir lu l'avis de
  l'expert métier, quand la PR en a un.

## Types de PR

| PR | Dépôt | Écrite par | Contenu | Expert métier | Usine lancée au merge |
|---|---|---|---|---|---|
| PR Harness | `nico8494/usine` | console | fonctionnement commun de l'usine | non | non ; l'étiquette `v1` suit `main` automatiquement (CI verte) |
| PR SPEC-Fondation | application | console | fondation | oui | oui (Opus) |
| PR SPEC-Métier | application | console | modules back | oui | oui (Opus) |
| PR SPEC-Interface | application | console | écrans | non | oui (Sonnet) |
| PR SPEC-Delivery | application | console | chaîne de livraison de l'application | non | jamais |
| PR Code | application | usine (`claude[bot]`) | code et tests | — | — |

- Dans une application, toute PR qui n'est pas de l'usine est une PR SPEC. Son titre commence
  par `PR SPEC-<Niveau> : ` ; le niveau annoncé doit correspondre aux fichiers modifiés
  (contrôle `titre`, REQ-USINE-016).
- Un seul niveau par PR SPEC. Seule exception : une PR SPEC-Fondation peut toucher les fichiers
  d'un module métier, puisque les exigences de fondation y vivent. Interface et Delivery ne se
  mêlent jamais à un autre niveau.
- `[usine:skip]` dans le titre : le merge ne lance pas l'usine (correction de forme d'une spec
  déjà codée) ; la cible de l'impact est fixée au merge, si bien qu'aucun lancement ultérieur
  ne la recode.
