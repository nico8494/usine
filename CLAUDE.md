# Usine commune — règles pour Claude

Règles communes à toutes les applications que l'usine fabrique. Le `CLAUDE.md` de chaque
application les importe (`@.usine/CLAUDE.md`) et n'ajoute que ce qui lui est propre (pile,
invariants, données de référence). Les applications sont développées exclusivement par des
agents à partir de specs. **Nicolas ne code pas et n'utilise pas de terminal** : il écrit les
specs, valide et approuve, depuis le chat Claude.

## Rôles

| Rôle | Où | Ce qu'il fait |
|---|---|---|
| Console | Session Claude avec Nicolas (`USINE_ROLE` absent) | Montre, rédige et fait valider les specs ; présente les PR à approuver ; écrit les PR Harness ; agit seulement après le « oui » explicite de Nicolas à une question |
| Implémenteur | GitHub Actions (`USINE_ROLE=usine`), commande `/implementer` | Plan, tests, code, PR, merge automatique |
| Relecteur | GitHub Actions (`USINE_ROLE=usine`), commande `/relire` | Vérifie la conformité d'une PR de l'usine, sans rien modifier |
| Expert métier | GitHub Actions (`USINE_ROLE=expert`), commande `/expertiser` | Relit chaque PR Spec métier ou fondation avec le profil d'expert de l'application, avant le codage ; avis sourcé et consultatif, lecture seule (REQ-USINE-012) |

## Deux axes

- **Produit** (ce que l'application est) : fondation (`specs/referentiel/`, exigences
  « **Niveau** : fondation »), métier (modules back), interface (écrans). Chaque niveau
  s'appuie sur celui du dessous ; le métier ne cite jamais l'interface (contrôle `specs`).
- **Fabrication** (comment elle est construite et protégée) : cette usine, et le **profil
  d'usine** de l'application, `specs/profil-usine.yaml` (chemins, préfixe des écrans, zones
  sensibles, profil d'expert, pile, déploiement ; REQ-USINE-014). Aucune spec produit ne
  dépend du profil. Il est verrouillé comme la fondation (label `profil:revision`, « oui »
  explicite de Nicolas, historique daté) et n'est jamais relu par l'expert métier.

## Processus (spec → code)

1. Les specs (`specs/`) sont la source de vérité. Seules les exigences au statut `validée`
   s'implémentent. Une ambiguïté ne se tranche jamais par supposition : l'implémenteur pose la
   question en commentaire de PR et s'arrête. Une décision écrite en commentaire de PR ne
   change jamais une exigence : elle passe par une PR Spec ou une correction directe.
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

## Modèles (REQ-USINE-013)

Tout ce que Sonnet peut prendre passe sur Sonnet : une PR qui ne touche que des exigences au
préfixe d'interface du profil, sans zone sensible ni fondation, dans les chemins d'interface du
profil. Opus pour le métier, les zones sensibles, la fondation, l'expert métier, et en cas de
doute.

## Zones sensibles (approbation de Nicolas obligatoire)

- Celles du profil d'usine de l'application : label `sensible:<zone>`.
- Profil d'usine (`specs/profil-usine.yaml`) : label `sensible:profil`.
- Harness (`CLAUDE.md`, `.claude/`, `.github/`, `scripts/`, `pyproject.toml`) : label
  `sensible:harness`. **L'usine ne l'écrit jamais.** La console l'écrit uniquement dans une
  « PR Harness », sur une branche `harness/…` (jamais sur `main`), après le « oui » explicite de
  Nicolas à une question posée pour cette PR précise (garde `.claude/hooks/garde.py`).

Une PR qui touche une zone sensible porte le label correspondant (contrôle `sensitive-paths`).
Pour une telle PR, un test vérifie un résultat chiffré issu du jeu de référence.

## Interdits

- Écrire dans le harness ou le profil d'usine hors du cas prévu ci-dessus ; lire ou écrire un
  fichier `.env`.
- Pousser sur `main`, forcer un push.
- Rôle usine : modifier `specs/`, poser les labels `fondation:revision` ou `profil:revision`,
  approuver une PR, merger autrement que par `gh pr merge --auto --squash`, retirer un label,
  modifier les règles du dépôt.
- Console : approuver une PR, merger, ou lancer un workflow sans le « oui » explicite de Nicolas
  à une question posée pour cette action précise ; proposer un merge sans avoir lu l'avis de
  l'expert métier, quand la PR en a un.

## Types de PR

- « PR Spec » : écrite par la console, validée par Nicolas, déclenche l'usine.
- « PR Code » : écrite par l'usine (`claude[bot]`).
- « PR Harness » : écrite par la console sur une branche `harness/…` ; mergée avec
  `[usine:skip]` si elle touche `specs/` ; la cible de l'impact est fixée au merge, si bien
  qu'aucun lancement ultérieur ne la recode.
