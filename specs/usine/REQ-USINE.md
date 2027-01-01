# Usine — exigences

## REQ-USINE-001 — Format des specs

- **Statut** : validée
- **Contexte** : une spec mal formée ne peut être ni tracée ni implémentée sans interprétation.

### Règle

| Condition | Résultat |
|---|---|
| Module déclaré dans `architecture.yaml` sans `specs/<id>/module.md` | Erreur |
| Fichier `specs/<id>/REQ-*.md` dont le module n'est pas déclaré | Erreur |
| Exigence dont le préfixe diffère de celui du module | Erreur |
| Exigence sans statut `brouillon`, `validée` ou `retirée` | Erreur |
| Exigence `validée` sans section « Critères d'acceptation » non vide | Erreur |
| Identifiant d'exigence déclaré deux fois | Erreur |

### Critères d'acceptation

- Les specs du dépôt passent le contrôle (0 erreur).
- Une exigence `REQ-TVA-001` placée dans `specs/socle/` produit exactement 1 erreur de préfixe.
- Une exigence validée sans critères produit exactement 1 erreur.

## REQ-USINE-002 — Traçabilité spec → test

- **Statut** : validée
- **Contexte** : chaque règle validée doit être vérifiée par au moins un test.

### Règle

| Condition | Résultat |
|---|---|
| Exigence `validée` sans test marqué `@pytest.mark.req("<id>")`, citée par un plan de la PR | Erreur |
| Exigence `validée` sans test, non citée par un plan de la PR (PR de spec, `main` en attente de l'usine) | Avertissement « en attente d'implémentation » |
| Test marqué avec un identifiant absent des specs | Erreur |
| Test marqué avec une exigence `retirée` | Erreur dans une PR qui modifie `src/`, `tests/` ou `plans/` ; avertissement « en attente de retrait par l'usine » dans une PR de spec, dans une PR de harness qui ne touche que `tests/usine/` et un plan `plans/harness-…` (révision du 17/12/2026 : la PR Harness 108 échouait sur une exigence d'interface retirée par la spec 104, en attente de la PR Code 106), ou sans liste de chemins (`main` juste après le merge d'une spec) — révision du 15/12/2026 : une PR de spec qui retire une exigence ne supprime pas elle-même les tests, l'usine le fait dans sa PR Code |
| Exigence `brouillon` sans test | Accepté |

### Critères d'acceptation

- Sur le dépôt, le contrôle passe.
- Une exigence validée sans test, citée par un plan, produit 1 erreur ; non citée, 0 erreur
  et 1 avertissement ; une exigence brouillon sans test, 0 erreur et 0 avertissement.
- `check_traceability.py --base origin/main` lit les chemins du diff depuis la base commune et les
  nouveaux fichiers (`tests/web/test_x.py`, `src/nouveau.py`) : retrait non toléré, comme en CI.
- PR modifiant `tests/usine/test_choix_modele.py`, `plans/harness-usine-decoupage.json` et
  `scripts/a.py` : retrait toléré ; PR modifiant `tests/usine/a.py` et `src/b.py` : non toléré.
- Un test citant une exigence retirée : 1 erreur si la PR modifie `tests/a.py` ; 0 erreur et
  1 avertissement si elle ne modifie que `specs/`.

## REQ-USINE-003 — Calcul d'impact d'un changement de spec

- **Statut** : validée
- **Contexte** : l'agent ne travaille que dans le périmètre calculé, de façon déterministe.

### Règle

| Condition | Résultat |
|---|---|
| Exigence ajoutée ou dont le texte change entre deux révisions | Listée avec son module, son statut et le type de changement (`ajoutée`, `modifiée`, `retirée`) |
| Exigence supprimée du fichier | Listée avec le changement `supprimée` |
| Exigence impactée | Tests et fichiers de code qui citent son identifiant listés |
| Module impacté | Chemins de code du module (architecture.yaml) listés |
| Contrat modifié dans architecture.yaml | Producteur et consommateurs listés comme impactés |
| Seules des exigences `brouillon` changent | `a_implementer` vaut faux |

### Critères d'acceptation

- Passer `REQ-SOCLE-002` de « 0.1.0 » à « 0.2.0 » dans ses critères donne 1 exigence modifiée,
  le module `socle`, et `tests/test_socle.py` parmi les tests.
- Ajouter une exigence brouillon donne `a_implementer` = faux.

## REQ-USINE-004 — Garde de périmètre d'une PR

- **Statut** : validée
- **Contexte** : on ne recode que ce que le plan validé prévoit.

### Règle

| Condition | Résultat |
|---|---|
| PR modifiant `src/` ou `tests/` sans plan (`plans/*.json`) dans son diff | Erreur |
| Fichier de `src/` ou `tests/` modifié et absent des fichiers du plan | Erreur |
| Plan citant une exigence inexistante ou non `validée` | Erreur |
| PR ne touchant ni `src/` ni `tests/` | Accepté sans plan |
| Vérification par l'usine avant de pousser (révision du 17/12/2026) | `check_perimeter.py --base origin/main` : mêmes règles sur le diff depuis la base, fichiers non commités et nouveaux fichiers compris |

### Critères d'acceptation

- Un plan listant `src/a.py` et une PR modifiant `src/a.py` et `src/b.py` donnent 1 erreur
  (`src/b.py`).
- Une PR ne modifiant que `specs/` passe sans plan.
- `fichiers_depuis_git` réunit, sans doublon et triés, les chemins `src/a.py`, `tests/test_a.py`
  du diff et `src/b.py`, `src/a.py` des nouveaux fichiers en `src/a.py`, `src/b.py`,
  `tests/test_a.py`.

## REQ-USINE-005 — Garde des actions de l'agent

- **Statut** : validée
- **Contexte** : les garde-fous ne doivent pas pouvoir être contournés par l'agent. Décision
  de Nicolas du 10/12/2026 : la console (rôle absent) écrit le harness, avec son « oui »
  explicite pour chaque PR, uniquement sur une branche dédiée ; l'usine jamais. Révision du
  27/12/2026 (décision de Nicolas : « PR Harness » désigne les PR de `nico8494/usine` ; dans une
  application, le harness s'écrit dans une PR SPEC-Delivery) : branche `delivery/…` dans une
  application, `harness/…` dans l'usine.

### Règle

| Condition | Résultat |
|---|---|
| Rôle `usine` : écriture sur le harness (`CLAUDE.md`, `.claude/`, `.github/`, `scripts/`), par un outil ou par le shell | Bloquée, quelle que soit la branche |
| Console : écriture sur le harness sur une branche autre que `delivery/…` ou `harness/…` (dont `main`), ou branche inconnue | Bloquée |
| Console : écriture sur le harness sur une branche `delivery/…` ou `harness/…` | Autorisée |
| Exécution d'un script du harness (`python scripts/<x>.py`), avec ou sans `2>&1` et un filtre en lecture seule (head, tail, grep) ; aucune redirection vers un fichier ni substitution de commande | Autorisée |
| Lecture ou écriture d'un fichier `.env` | Bloquée |
| `git push` vers `main`, ou avec `--force` | Bloqué |
| Rôle `usine` : écriture dans `specs/` | Bloquée |
| Rôle `usine` : `gh pr merge` sans `--auto`, `gh pr review`, `--admin` | Bloqué |
| Rôle `usine` : `gh pr merge --auto --squash` | Autorisé |
| Rôle `expert` (révision du 14/12/2026, REQ-USINE-012) : écriture d'un fichier, recherche web libre, page web hors sources officielles, commande autre que lecture de la PR ou de Git ou `python scripts/check_specs.py`, redirection | Bloqué |
| Écriture d'un fichier de code ou de test | Autorisée |

### Critères d'acceptation

- Chaque ligne du tableau ci-dessus est vérifiée par au moins un cas des tests de
  `tests/usine/test_garde.py`.

## REQ-USINE-006 — Schéma d'architecture généré

- **Statut** : validée
- **Contexte** : la carte des modules ne peut jamais être fausse.

### Règle

| Condition | Résultat |
|---|---|
| Génération | `docs/architecture.md` contient un graphe Mermaid : un nœud par module, une flèche par contrat producteur → consommateur |
| `docs/architecture.md` différent de la génération | Erreur en CI |

### Critères d'acceptation

- Le graphe généré contient un nœud par module déclaré et une flèche par couple producteur →
  consommateur : 10 modules et 7 flèches pour l'architecture actuelle.

## REQ-USINE-007 — Approbation de Nicolas sur les PR sensibles des agents

- **Statut** : validée
- **Contexte** : le 08/12/2026, une PR de Nicolas touchant le harness a été mergée sans
  approbation malgré CODEOWNERS ; la garde ne doit pas dépendre de l'interprétation de
  CODEOWNERS par GitHub. Le contrôle s'exécute avec le script de la branche de base, pour
  qu'une PR ne puisse pas le modifier à son profit.

### Règle

| Condition | Résultat |
|---|---|
| PR ne touchant aucune zone sensible | Accepté |
| PR de Nicolas (`nico8494`), quelle que soit la zone | Accepté (il est lui-même le contrôle) |
| PR d'un autre auteur touchant une zone sensible, sans approbation de Nicolas | Bloqué |
| Dernière revue de Nicolas « changements demandés » ou approbation révoquée | Bloqué |
| Approbation de Nicolas sur un commit antérieur au dernier, contenu propre de la PR modifié depuis | Bloqué |
| Approbation de Nicolas sur un commit antérieur au dernier, contenu propre de la PR identique (simple mise à jour avec main, décision du 10/12/2026) | Accepté |
| Approbation de Nicolas sur le dernier commit | Accepté |

Contenu propre de la PR : liste des fichiers qu'elle modifie par rapport à sa base commune avec
main, avec l'empreinte de leur contenu.

### Critères d'acceptation

- Les sept lignes du tableau sont vérifiées par `tests/usine/test_approbation.py`, avec une PR
  de `claude[bot]` modifiant `src/nexio_compta/fiscal/tva.py` pour les cas sensibles.

## REQ-USINE-008 — Référentiel des normes comptables et couverture

- **Statut** : validée
- **Contexte** : décision de Nicolas du 09/12/2026 : le moteur comptable est développé, donc
  sa conformité aux standards (PCG, Code de commerce, LPF, BOFiP) doit être garantie par les
  specs. Le contrôle vérifie la couverture des normes, pas la justesse des règles, qui repose
  sur les critères chiffrés, le jeu de référence et la relecture.

### Règle

| Condition | Résultat |
|---|---|
| Norme de `specs/referentiel/NORMES.md` (`## NORM-NNN — titre`) sans ligne « **Source** » ou avec un statut autre que `validée` / `retirée` | Bloqué |
| Exigence validée citant (ligne « **Normes** ») une norme inexistante ou retirée | Bloqué |
| Exigence validée d'un module en zone `schema` ou `fiscal` sans ligne « **Normes** » | Bloqué |
| Norme validée citée par aucune exigence validée et sans ligne « **Hors périmètre** » justifiée | Bloqué |
| Sinon | Accepté |

### Critères d'acceptation

- Les quatre cas de blocage et le cas accepté sont vérifiés par `tests/usine/test_normes.py`,
  à partir de specs fictives (une norme NORM-001 citée par une exigence de zone `fiscal`).

## REQ-USINE-009 — Specs en trois niveaux et dépendances

- **Statut** : validée
- **Contexte** : décision de Nicolas du 11/12/2026, avant la spec du front : séparer ce qui ne
  bouge presque jamais (normes, invariants, plan de comptes), le métier (back) et les écrans,
  pour qu'une évolution d'écran ne puisse ni porter un calcul ni modifier une règle comptable.

### Règle

| Élément | Niveau |
|---|---|
| `specs/referentiel/NORMES.md` (NORM-NNN) et `specs/referentiel/INVARIANTS.md` (INV-NNN) | fondation |
| Exigence portant la ligne « - **Niveau** : fondation » (aujourd'hui REQ-MOT-001, plan de comptes) | fondation |
| Exigence d'un module dont `niveau` vaut `interface` dans `specs/architecture.yaml` | interface |
| Toute autre exigence (`niveau: metier`, valeur par défaut) | métier |

| Condition (contrôle `specs`, `scripts/check_specs.py`) | Résultat |
|---|---|
| Module ou exigence de niveau autre que `fondation`, `metier`, `interface` | Bloqué |
| Élément de fondation (norme, invariant, exigence) citant une exigence métier ou interface | Bloqué |
| Exigence métier citant une exigence interface | Bloqué |
| Exigence interface validée sans ligne de table « Données » citant au moins une exigence non interface | Bloqué |
| Invariant sans statut `validée` ou `retirée` | Bloqué |
| Sinon | Accepté |

Une exigence interface ne décrit aucun calcul : elle affiche ce que fournissent les exigences
citées dans « Données » (gabarit `specs/_gabarits/exigence_interface.md`).

### Critères d'acceptation

- Les cinq cas de blocage et le cas accepté sont vérifiés par `tests/usine/test_niveaux.py`, à
  partir de specs fictives (un module `metier`, un module `interface`, une exigence fondation).
- Les specs du dépôt passent le contrôle : les 3 exigences du module interface ont chacune
  une ligne « Données ».

## REQ-USINE-010 — Révision lourde de la fondation

- **Statut** : validée
- **Contexte** : décision de Nicolas du 11/12/2026 : la fondation est immuable par défaut ; la
  modifier doit être un acte délibéré, motivé et sourcé. Le label `fondation:revision` n'est posé
  par la console qu'après le « oui » explicite de Nicolas à une question dédiée ; son approbation
  reste obligatoire.

### Règle

| Condition (contrôle `fondation`, `scripts/check_fondation.py`, base de la PR comparée à la branche) | Résultat |
|---|---|
| Aucun élément de fondation ajouté, modifié ou retiré | Accepté |
| Élément de fondation ajouté, modifié ou retiré, PR sans le label `fondation:revision` | Bloqué |
| Élément ajouté ou modifié sans nouvelle ligne d'historique (`  - AAAA-MM-JJ : motif (source : …)`) | Bloqué |
| Nouvelle ligne d'historique sans le mot « source » | Bloqué |
| Label présent, chaque élément ajouté ou modifié avec une nouvelle ligne d'historique sourcée | Accepté |

Le passage d'une exigence au niveau fondation est un ajout à la fondation ; son retrait, une
modification. Une différence d'espaces en fin de ligne n'est pas une modification.

### Critères d'acceptation

- Les cinq lignes du tableau sont vérifiées par `tests/usine/test_fondation.py` sur des specs
  fictives (NORM-001, INV-001, une exigence fondation), dont : INV-001 modifié avec le label et
  la ligne « 2026-12-11 : précision (source : décision de Nicolas) » → accepté ; le même sans
  label → bloqué.

## REQ-USINE-011 — Ressources de l'interface : téléchargement vérifié et compilation

- **Statut** : validée
- **Contexte** : le 11/12/2026, l'usine n'a pas pu implémenter REQ-SOCLE-005 : elle n'a pas le
  droit de télécharger (pas de `curl`), à juste titre. Décision de Nicolas du 11/12/2026 : un
  script du harness télécharge des versions figées, vérifie leur empreinte et compile la feuille
  de style ; l'usine l'exécute, la CI vérifie le résultat.

### Règle

| Élément | Valeur |
|---|---|
| Verrou | Dans `scripts/assets.py` : Tailwind CLI autonome 4.3.5 (linux-x64), `basecoat-css` 1.4.5, `htmx.org` 2.0.11, `@fontsource/inter` 5.3.1, chacun avec son URL et son empreinte SHA-256 |
| `fetch` | Télécharge chaque paquet, refuse une empreinte différente, verse dans `src/nexio_compta/static/vendor/` les fichiers retenus (CSS Basecoat hors variantes CDN, scripts Basecoat `.min.js`, `htmx.min.js`, Inter latin 400 à 700 en `.woff2`, licences) et leur inventaire `VERSIONS.json` (versions, empreinte de chaque fichier) |
| `build` | Compile `src/nexio_compta/static/src/app.css` vers `src/nexio_compta/static/app.css` (minifié) avec le binaire Tailwind, gardé en cache hors du dépôt ; l'analyse des classes utilisées est limitée à `src/nexio_compta/` (révision du 13/12/2026 : une maquette ajoutée dans `docs/` ne change plus la feuille) |
| `marque` (révision du 13/12/2026) | Copie à l'identique les images de `docs/marque/` (`.png`, `.ico`, `.svg`, `.webp`) vers `src/nexio_compta/static/marque/` |
| `check` (job CI `assets`) | Bloqué si une image de `docs/marque/` manque dans `static/marque/` ou en diffère. Sans feuille source : rien d'autre à vérifier. Sinon bloqué si un fichier versé manque ou diffère de son inventaire, si les versions diffèrent du verrou, ou si `app.css` diffère d'une compilation fraîche |
| Usine | Peut exécuter `python scripts/assets.py` ainsi que `python -m pytest` et `python -m ruff` ; ne modifie jamais le verrou (harness) |

### Critères d'acceptation

- `tests/usine/test_assets.py`, sans réseau : icône absente puis copiée à l'identique, copie
  modifiée détectée, fichier non image ignoré ; sélection des fichiers retenus (une CSS CDN
  écartée, `dist/htmx.min.js` retenu, Inter 300 écarté) ; empreinte différente refusée ;
  fichier versé modifié détecté ; versions différentes du verrou détectées ; inventaire conforme
  accepté.

## REQ-USINE-012 — Expert métier : relecture des specs avant codage

- **Statut** : validée
- **Contexte** : décision de Nicolas du 14/12/2026. Les tests prouvent que le code respecte la
  spec, pas que la spec respecte le droit : une règle mal comprise serait codée, testée et
  approuvée. Un agent expert-comptable relit donc chaque spec métier ou fondation avant son
  codage. Il ne remplace pas l'expert-comptable humain (relecture de la spec TVA avant codage,
  revue de la première clôture) : son avis est consultatif et doit être sourcé.

### Règle

| Élément | Valeur |
|---|---|
| Déclenchement | Workflow « Expert métier » (`.github/workflows/usine-expertise.yml`) sur toute PR dont le titre commence par « PR Spec » et qui modifie `specs/` hors `specs/interface/` et `specs/_gabarits/` ; lancement manuel possible pour une PR donnée (étalonnage, relance) |
| Agent | Commande `/expertiser`, rôle `NEXIO_ROLE=expert`, modèle Opus (distinct de l'implémenteur), 60 tours au plus, 30 minutes |
| Droits | Lecture du dépôt et de la PR (`gh pr view`, `gh pr diff`, `git diff`, `git log`, `git show`), `python scripts/check_specs.py`, pages web des seuls sites legifrance.gouv.fr, bofip.impots.gouv.fr, impots.gouv.fr, anc.gouv.fr et economie.gouv.fr ; aucune écriture, aucun commentaire direct, aucune recherche web libre (garde, REQ-USINE-005) |
| Avis | Structuré en trois catégories et seulement celles-ci : « contraire à la norme » (exigence, constat, source, correction), « cas non couvert » (cas chiffré complet), « question » ; plus une synthèse de deux phrases au plus ; rien sur la forme ni l'implémentation |
| Sources recevables (révision du 14/12/2026) | Une URL HTTPS d'un des cinq sites officiels, consultée par l'agent ; ou l'identifiant d'une norme au statut « validée » de `specs/referentiel/NORMES.md` (motif : le 14/12/2026, Légifrance et impots.gouv.fr ont refusé l'accès depuis GitHub, erreur 403, et aucun constat n'a pu être sourcé) ; le workflow reclasse en « question » tout « contraire à la norme » sans source recevable |
| Publication | Par le workflow (`scripts/avis_expert.py`) : commentaire « Expert métier : <n> contraire à la norme, <n> cas non couvert, <n> questions », constats par catégorie, mention « Avis consultatif » ; un avis absent est signalé |
| Portée | Consultatif : le contrôle `revue-expert` ne fait jamais échouer la fusion et n'est pas obligatoire ; la console présente les constats à Nicolas avant la question de fusion (`/spec`, étape 4 bis), qui corrige ou écarte chacun avec un motif |
| Étalonnage | Avant de s'y fier, l'expert relit une PR de test contenant des erreurs connues du FEC Indy 2026 (autoliquidation d'un service d'un prestataire UE, TVA d'une immobilisation déduite deux fois) ; chacune doit ressortir en « contraire à la norme » ou en « cas non couvert » |

### Critères d'acceptation

- `tests/usine/test_garde.py`, rôle `expert` : écriture d'un fichier bloquée ; `WebFetch` de
  `https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000006309405` et de
  `https://bofip.impots.gouv.fr/bofip/1-PGP` autorisé ; `WebFetch` de `https://exemple.com/` et
  de `http://www.legifrance.gouv.fr/` bloqué ; `WebSearch` bloqué ; `gh pr diff 12` autorisé ;
  `gh pr comment 12 --body x`, `gh pr merge 12 --auto --squash` et `cat a > b` bloqués.
- `tests/usine/test_avis_expert.py` : un avis de 1 constat « contraire à la norme » sourcé,
  0 « cas non couvert » et 2 questions donne un commentaire dont le titre est
  « Expert métier : 1 contraire à la norme, 0 cas non couvert, 2 questions » et qui contient
  l'URL ; un constat sans source porte la mention « (non sourcé) » ; un avis absent ou
  illisible donne « Expert métier : avis absent ».
- `tests/usine/test_avis_expert.py` (révision du 14/12/2026) : avec un référentiel où NORM-016 est
  « validée » et NORM-099 « brouillon », des constats « contraire à la norme » sourcés
  `NORM-016`, `https://bofip.impots.gouv.fr/bofip/1-PGP`, `NORM-099`,
  `https://exemple.com/x` et sans source donnent 2 « contraire à la norme » et 3 questions.
- L'étalonnage du 14/12/2026 (PR 76, fermée) est rejoué après l'ajout au référentiel des
  normes de TVA : les deux erreurs sortent en « contraire à la norme ».

## REQ-USINE-013 — Économie de l'usine : modèle adapté, contrôles avant de pousser, mesure

- **Statut** : validée
- **Contexte** : décision de Nicolas du 17/12/2026, pour économiser l'usage de l'abonnement
  Claude. Constat : l'essentiel de la consommation vient des relances (contrôles `assets` et
  `perimetre` en échec après le push, critères non couverts) ; un agent d'un autre fournisseur
  a été écarté (garde-fous `.claude/` et `CLAUDE.md` propres à Claude, nouvelle clé à gérer).
  Les identifiants cités dans les critères (`REQ-IHM-901`…) sont fictifs : l'usine ne dépend
  d'aucune exigence métier ou d'interface.

### Règle

| Élément | Valeur |
|---|---|
| Modèle d'une implémentation | `claude-sonnet-5-5` si toutes les exigences de l'impact sont du module `interface` et qu'aucune zone sensible n'est touchée ; `claude-opus-5-5` sinon, et si l'impact est vide (`scripts/choix_modele.py`) |
| Modèle d'une correction | `claude-sonnet-5-5` si le titre de la PR ne cite que des exigences `REQ-IHM-…` et qu'elle ne porte aucun label `sensible:*` ni `fondation:*` ; `claude-opus-5-5` sinon |
| Principe (révision du 20/12/2026, décision de Nicolas) | Tout ce que Sonnet peut prendre passe sur Sonnet ; Opus seulement pour le métier, les zones sensibles, la fondation, l'expert métier, et en cas de doute |
| Correction directe (révision du 20/12/2026, décision de Nicolas : un détail de forme ou un écart du code à une exigence validée ne passe pas par une PR Spec) | Lancement de l'implémenteur avec les exigences validées concernées et les consignes de Nicolas, sans PR à corriger ; impact = ces exigences, leurs modules, chemins, tests et zones sensibles ; une exigence inconnue ou non validée : rien à implémenter ; modèle : règle de l'implémentation ; branche `usine/correctif-<exigence principale>` ; jamais de règle nouvelle (sinon PR brouillon et question) |
| Relecteur (révision du 20/12/2026) | `claude-sonnet-5-5` si le titre de la PR ne cite que des exigences `REQ-IHM-…`, qu'elle ne porte aucun label `sensible:*` ni `fondation:*` et que ses fichiers modifiés restent dans l'interface (`src/nexio_compta/web/`, `templates/`, `static/`, `tests/web/`, `plans/`, `docs/architecture.md`) ; `claude-opus-5-5` sinon |
| Expert métier | Inchangé (Opus) |
| Contrôles avant de pousser | L'implémenteur lance tous les contrôles de la CI (`ruff`, `pytest`, `check_specs`, `check_traceability.py --base origin/main`, `gen_architecture --check`, `assets.py check`, `check_perimeter.py --base origin/main`, les deux premiers avec les mêmes chemins modifiés que la CI) avant chaque push, en implémentation comme en correction |
| Relecture des critères | Avant de pousser, l'implémenteur associe chaque critère d'acceptation de l'impact au test qui le vérifie et publie ce tableau dans le corps de la PR |
| Mesure | Chaque session inscrit dans le résumé du job : modèle, nombre de tours, durée, issue |
| Découpage d'un impact mixte (révision du 17/12/2026, décision de Nicolas) | Un impact qui contient à la fois des exigences du module `interface` et d'autres modules part en deux PR Code : d'abord le lot « métier » (toutes les exigences hors interface, zones sensibles comprises), puis le lot « interface » (exigences d'interface, sans zone sensible, donc Sonnet) ; un impact d'un seul de ces deux côtés n'est pas découpé |
| Enchaînement | La PR Code du lot métier reçoit le label `suite:interface` et un commentaire du workflow portant la base et la cible du calcul d'impact ; son merge lance le workflow « Usine — lot suivant », qui relance l'implémenteur en lot « interface » sur la même base et la même cible ; sans PR ou sans commentaire, le résumé du job demande un lancement manuel par la console |
| Découpage des specs | La console écrit une PR Spec par lot codable en une session (`/spec`, étape 1 bis) ; le découpage de l'usine ne joue qu'à l'intérieur d'une spec |

### Critères d'acceptation

- Impact `REQ-IHM-901` et `REQ-IHM-902` (module `interface`), aucune zone sensible :
  `claude-sonnet-5-5`.
- Impact `REQ-IHM-901` et `REQ-VAL-901` : `claude-opus-5-5` ; impact `REQ-IHM-901` avec la zone
  `fiscal` : `claude-opus-5-5` ; impact vide : `claude-opus-5-5`.
- Correction de « PR Code : REQ-IHM-901, REQ-IHM-903 — cartes » sans label : `claude-sonnet-5-5` ;
  avec `sensible:fiscal` ou `fondation:revision` : `claude-opus-5-5` ; titre citant aussi
  `REQ-AFF-901`, ou ne citant aucune exigence : `claude-opus-5-5`.
- Impact `REQ-AFF-901` (affectation), `REQ-IHM-901` (interface), `REQ-VAL-901` (validation), zone
  `fiscal`, lot automatique : lot « metier » avec `REQ-AFF-901` et `REQ-VAL-901`, suite
  « interface », `claude-opus-5-5` ; lot « interface » : `REQ-IHM-901` seule, aucune zone sensible,
  pas de suite, `claude-sonnet-5-5`.
- Impact `REQ-IHM-901` seule, lot automatique : lot « tout », impact inchangé, pas de suite ; lot
  « interface » demandé sur un impact sans exigence d'interface : rien à implémenter.
- Correction directe de `REQ-IHM-901` et `REQ-IHM-902` (validées, interface) : à implémenter,
  lot « directe », aucune zone sensible, `claude-sonnet-5-5` ; de `REQ-IHM-901` et `REQ-AFF-901`
  (zone `fiscal`) : `claude-opus-5-5` ; d'une exigence au statut `brouillon`, d'un identifiant
  inconnu ou d'aucune exigence : rien à implémenter.
- Relecture de « PR Code : REQ-IHM-901 — cartes » sans label, fichiers dans `src/nexio_compta/web/`
  et `tests/web/` : `claude-sonnet-5-5` ; même PR modifiant `src/nexio_compta/affectation/` :
  `claude-opus-5-5`.

## REQ-USINE-014 — Spec Delivery de l'application

- **Statut** : validée
- **Contexte** : décision de Nicolas du 26/12/2026 : une seule usine pour toutes les
  applications ; ce qui varie d'une application à l'autre n'est plus dans le harness mais dans
  sa spec Delivery, axe « fabrication », verrouillé comme la fondation et jamais relu par
  l'expert métier. Révision du 27/12/2026 (décision de Nicolas) : « profil d'usine »
  (`specs/profil-usine.yaml`) devient « spec Delivery » (`specs/delivery.yaml`), labels
  `delivery:revision` et `sensible:delivery`.

### Règle

| Élément | Règle |
|---|---|
| Fichier | `specs/delivery.yaml` du dépôt de l'application (section `interface` facultative depuis REQ-USINE-017) ; à défaut, ancien nom `specs/profil-usine.yaml`, lu et sensible de la même façon tant que l'application ne l'a pas renommé ; racine de l'application : variable `USINE_APP`, sinon le dossier courant |
| Champs obligatoires | `application`, `depot`, `code`, `interface` (`prefixe` au format `REQ-XXX`, `chemins`), `zones_sensibles` (au moins une, chacune avec au moins un chemin ; `normes` facultatif), `historique` (lignes `AAAA-MM-JJ : …`) |
| Champs facultatifs | `expert` (`actif`, `role`, `contexte`, `sources` ; actif ⇒ rôle et sources), `proprietaire` (par défaut le titulaire du dépôt), `livraison` (REQ-USINE-019 ; absente = serveur) |
| Garde-fous | zones `harness` et `delivery` réservées à l'usine ; aucun chemin à la fois sensible et d'interface |
| Usage | zones sensibles et labels (`check_sensitive_paths`), zones normées (`check_specs`), préfixe et chemins d'interface pour Sonnet (`choix_modele`), sources de l'expert (garde, `avis_expert`), propriétaire qui approuve (`check_approbation`), nom de l'application (`gen_architecture`) |
| Révision | toute modification exige le label `delivery:revision` et une nouvelle ligne d'historique ; le profil reste valide (`check_delivery`) ; label `sensible:delivery` sur la PR |

### Critères d'acceptation

- Application d'essai : préfixe `REQ-IHM`, zones normées `{calcul}`, carte des labels avec
  `sensible:calcul` → `src/exemple/calcul/`, `sensible:delivery` → `specs/delivery.yaml` et
  `sensible:harness`.
- Profil sans zone sensible, zone sans chemin, zone nommée `harness`, chemin
  `src/essai/web/ordres/` à la fois sensible et d'interface (`src/essai/web/`), préfixe `IHM`,
  historique non daté, expert actif sans rôle : chacun refusé avec son motif.
- Modifications `src/exemple/calcul/somme.py`, `src/exemple/web/ecran.py`,
  `specs/delivery.yaml` : labels requis `sensible:calcul` et `sensible:delivery` seulement.
- « PR Code : REQ-IHM-001 — écran » sans label : `claude-sonnet-5-5` ; « PR Code : REQ-CALC-001 »
  : `claude-opus-5-5`.
- Profil modifié sans label ni historique : deux erreurs ; avec le label et une ligne
  « 2027-01-05 : … » : aucune ; profil absent ou invalide : erreur.
- Application dont le fichier s'appelle encore `specs/profil-usine.yaml` : lu (application
  « Exemple ») ; sa modification exige `sensible:delivery`.
- Base sans aucun des deux fichiers (premier branchement) : seules les zones fixes s'appliquent.

## REQ-USINE-015 — Workflows réutilisables et appel des applications

- **Statut** : validée
- **Contexte** : décision de Nicolas du 26/12/2026 : une seule usine ; chaque application
  n'a que de courts workflows qui l'appellent dans une version fixée.

### Règle

| Élément | Règle |
|---|---|
| Workflows de l'usine | `usine-implemente`, `usine-relit`, `usine-expertise`, `usine-suite`, `approbation`, `controles`, tous en `workflow_call`, entrée `version` (défaut `v1`) ; aucun nom propre à une application |
| Usine dans un run | extraite à la version demandée dans `.usine/`, exclue des commits de l'application (`.git/info/exclude`) et de ses tests (`PYTEST_ADDOPTS`) |
| Modèles d'appel | `modeles/application/.github/workflows/<même nom>` : un seul job `uses: nico8494/usine/.github/workflows/<nom>@v1`, `version: v1`, `secrets: inherit` |
| Cible de l'impact | fixée au merge de la spec (`github.sha`), jamais au `main` du moment du lancement (correctif des PR 147 et 150 de Nexio Compta, 21/12/2026) |
| Expert métier | jamais déclenché par `specs/interface/` ni par `specs/delivery.yaml` ; inactif si le profil le dit |
| Version (révision du 27/12/2026, décision de Nicolas) | après chaque merge dans `main` de l'usine, CI verte, le workflow `ci-usine` déplace l'étiquette `v1` sur le commit mergé ; un changement incompatible ne se merge pas dans `main` et prépare une `v2` sur sa propre branche |
| File de fusion | les modèles déclenchent `merge_group` ; relecture et approbation, déjà faites sur la PR, y passent d'office |

### Critères d'acceptation

- Les six workflows de l'usine sont en `workflow_call` avec `version` à `v1` ; aucun ne contient
  « nexio » ni « python scripts/ ».
- Chaque modèle appelle `nico8494/usine/.github/workflows/<nom>@v1` avec `version: v1` et
  `secrets: inherit`.
- Le lancement après merge passe `-f cible="$CIBLE"` avec `CIBLE: ${{ github.sha }}`.
- Le modèle de l'expert exclut `!specs/delivery.yaml` et `!specs/interface/**`.
- Amorçage (révision du 27/12/2026, manques constatés au branchement de la cave à vin) : une
  application créée à partir du seul modèle (`modeles/application/`, marques remplacées)
  passe `check_specs`, `check_traceability`, `gen_architecture --check`, `check_delivery` et
  `check_fondation` ; chaque gabarit cité par les commandes existe dans `gabarits/` de
  l'usine ; le contrôle `tests` accepte une application sans aucun test (code 5 de pytest).

## REQ-USINE-016 — Types de PR et niveau des PR SPEC

- **Statut** : validée
- **Contexte** : décision de Nicolas du 26/12/2026 : « PR Harness » désigne seulement les PR
  qui modifient l'usine (`nico8494/usine`) ; dans une application, toute PR qui n'est pas de
  l'usine est une PR SPEC, et son titre annonce son niveau (« PR SPEC-Fondation »…). Le niveau
  déclenche l'expert et l'usine : il est contrôlé.

### Règle

| Élément | Règle |
|---|---|
| Titre | `PR SPEC-<Niveau> : <sujet>`, niveau parmi `Fondation`, `Métier` (ou `Metier`), `Interface`, `Delivery` ; obligatoire pour toute PR d'application dont l'auteur n'est pas `claude[bot]` |
| Niveau des fichiers | `specs/delivery.yaml` (ou son ancien nom), `CLAUDE.md`, `.claude/`, `.github/`, `scripts/`, `pyproject.toml` et tout fichier hors `specs/`, `src/`, `tests/`, `plans/`, `docs/architecture.md` : Delivery ; `specs/referentiel/` et toute exigence de fondation ajoutée, modifiée ou retirée : Fondation ; `specs/<module>/` d'un module de niveau `interface` : Interface ; autre fichier de `specs/` : Métier ; `src/`, `tests/`, `plans/`, `docs/architecture.md` : sans niveau |
| Concordance (contrôle `titre`) | un seul niveau par PR, Fondation pouvant s'accompagner de fichiers Métier ; le niveau du titre est celui des fichiers ; sinon bloqué |
| Amorçage (révision du 27/12/2026, première PR de la cave à vin) | base sans spec Delivery (ni `specs/delivery.yaml` ni son ancien nom) : la PR est une `PR SPEC-Delivery` qui peut contenir tous les niveaux (spec Delivery, fondation vide, premiers modules métier et interface) ; le contrôle `perimetre` y admet sans plan les fichiers `__init__.py` et `.gitkeep` de `src/` et `tests/` |
| Expert métier | déclenché par les titres `PR SPEC-Fondation` et `PR SPEC-Métier` seulement |
| Usine au merge | jamais pour `PR SPEC-Delivery`, ni avec `[usine:skip]` |
| PR Harness | dans `nico8494/usine` seulement, branche `harness/…`, mergée par Nicolas ; l'étiquette `v1` suit `main` automatiquement (REQ-USINE-015) |

### Critères d'acceptation

- « PR SPEC-Métier : x » et « PR SPEC-Metier : x » : Métier ; « PR Spec : x », « PR SPEC-Ecran : x »
  et « PR SPEC-Interface:x » : titre invalide.
- `specs/interface/REQ-IHM.md` + `plans/x.json` : Interface ; `specs/calcul/REQ-CALC.md` :
  Métier ; `specs/referentiel/NORMES.md` : Fondation ; `specs/delivery.yaml`,
  `.github/workflows/ci.yml`, `CLAUDE.md`, `scripts/assets.py`, `Dockerfile` : Delivery ;
  `src/…`, `tests/…` : aucun niveau.
- « PR SPEC-Interface » pour des fichiers Métier : « Titre « PR SPEC-Interface » pour des
  fichiers de niveau Métier » ; Métier + Interface : « Un seul niveau par PR SPEC » ;
  Fondation + Métier sous « PR SPEC-Fondation » : accepté ; PR de `claude[bot]` : jamais
  contrôlée.
- Amorçage : la PR qui pose le modèle, un module métier, un module interface et
  `src/cave/__init__.py` sur une base qui n'a qu'un `README.md` passe `titre` (« PR
  SPEC-Delivery ») et `perimetre` ; titrée « PR SPEC-Métier », elle est refusée ; la PR
  suivante qui mêle métier et interface, ou pose un `__init__.py` sans plan, est refusée.
- Le workflow de l'expert ne se déclenche que sur `PR SPEC-Fondation` et `PR SPEC-Métier` ;
  celui de l'usine ignore un commit « PR SPEC-Delivery … ».

## REQ-USINE-017 — Building blocks réutilisables entre applications

- **Statut** : validée
- **Contexte** : décision de Nicolas du 27/12/2026 : un module technique déjà fabriqué (la
  lecture de pièces par IA de Nexio Compta, utile à la cave à vin pour les étiquettes) ne doit
  pas être recodé par l'usine pour chaque application ; un seul dépôt réunit les building
  blocks réutilisables.

### Règle

| Élément | Règle |
|---|---|
| Dépôt | `nico8494/building-blocks`, public, fabriqué par l'usine comme une application ; un module par building block ; paquet `building_blocks`, un sous-paquet par building block, dépendances propres en extras |
| Catalogue | `docs/architecture.md` généré du dépôt des building blocks |
| Version | `v1` commune, déplacée sur `main` à chaque merge à CI verte par le workflow réutilisable `version.yml` (modèle `modeles/building-blocks/`) ; changement incompatible : `v2` |
| Déclaration | section facultative `building_blocks: {version: vN, utilises: [noms]}` de la spec Delivery de l'application ; noms en minuscules (`[a-z][a-z0-9_]*`) ; dépendance correspondante dans `pyproject.toml` |
| Spec Delivery sans écran | la section `interface` est facultative ; absente : aucune exigence ni aucun chemin d'interface (tout passe sur Opus) |
| Console (révision du 27/12/2026, décision de Nicolas : chaque nouveau projet vérifie les building blocks avant de refaire l'existant) | extrait le catalogue au démarrage de chaque session ; au premier branchement, confronte chaque module prévu au catalogue et déclare dès l'amorçage les building blocks réutilisés ; pour toute PR SPEC-Métier ou SPEC-Fondation, compare la spec au catalogue et ouvre sa description par « Building blocks consultés : … » ; propose de déclarer, d'enrichir ou de créer un building block plutôt que de recoder |
| Contrôle `fondation` (spec Delivery) | chaque building block déclaré existe dans le catalogue (`specs/architecture.yaml` de `nico8494/building-blocks` à la version déclarée, extrait par la CI) et `pyproject.toml` déclare, dans `[project] dependencies` (commentaires exclus), `building-blocks @ git+https://github.com/nico8494/building-blocks@<version>` ; sinon bloqué |
| Implémenteur | appelle un building block déclaré ; ne réimplémente ni ne recopie jamais ce qu'il fait ; un manque est une ambiguïté (question en commentaire, arrêt) |
| Relecteur | non conforme si du code réimplémente ou recopie un building block déclaré |

### Critères d'acceptation

- `building_blocks: {version: v1, utilises: [lecture_ia]}` : lu (`lecture_ia`, `v1`) ; sans
  version : « building_blocks sans version (attendu v1, v2…) » ; nom `Lecture-IA` : « building_blocks.utilises vide ou nom invalide ».
- Spec Delivery sans section `interface` : lue, préfixe et chemins d'interface vides.
- `lecture_ia` déclaré, présent au catalogue, dépendance déclarée : accepté ; `acces` absent du
  catalogue : « building blocks : « acces » absent du catalogue nico8494/building-blocks en
  v1 » ; dépendance seulement en commentaire : « … absente de pyproject.toml » ; catalogue
  introuvable : « building blocks : catalogue de nico8494/building-blocks introuvable en v2 ».
- Amorçage d'une application qui déclare `lecture_ia` : refusé tant que `pyproject.toml` ne
  déclare pas la dépendance, accepté ensuite.
- Le modèle `version.yml` des building blocks se déclenche à la fin du workflow `CI` sur
  `main`, seulement si elle a réussi, et appelle `nico8494/usine/.github/workflows/version.yml@v1`,
  qui déplace l'étiquette sur le commit testé.

## REQ-USINE-018 — Non-régression des building blocks

- **Statut** : validée
- **Contexte** : décision de Nicolas du 27/12/2026 : une mise à jour d'un building block faite
  pour une application ne doit pas casser les autres applications qui l'utilisent ; et la
  création d'un building block suit des critères écrits.

### Règle

| Élément | Règle |
|---|---|
| Création | besoin technique (aucune règle ni vocabulaire d'un domaine), utile à une deuxième application ou générique par nature, variations passées en paramètre ; Nicolas décide ; ordre : building block publié, inscription au registre, PR SPEC-Delivery de l'application, PR SPEC-Métier |
| Registre | `applications.yaml` de l'usine : nom, dépôt et building blocks de chaque application ; modifié par PR Harness |
| Déclaration | le contrôle de la spec Delivery refuse un building block que le registre n'inscrit pas pour ce dépôt : « registre de l'usine : <dépôt> absente de applications.yaml… » ou « <noms> non inscrit(s) pour <dépôt>… » |
| Contrat public | `contrat_public: true` dans la spec Delivery (dépôt des building blocks) : pour chaque exigence validée à la base de la PR, suppression, sortie du statut « validée », ou ligne de la Règle ou des Critères d'acceptation modifiée ou retirée = rupture ; ajout de lignes ou d'exigences = compatible ; Contexte et Historique libres |
| Rupture | bloquée sans le label `contrat:rupture`, posé après le « oui » de Nicolas à une question dédiée |
| Retest | après un merge dans `main` des building blocks, avant de déplacer `v1` : pour chaque application du registre qui utilise un building block, lancement de son workflow `controles.yml` (`workflow_dispatch`, entrée `building_blocks_ref` = commit candidat, lint et tests seulement) et attente de sa fin (45 min au plus) ; une seule en échec ou injoignable : `v1` ne bouge pas |
| Jeton | `USINE_APPS_TOKEN`, secret du dépôt des building blocks : lance la CI des applications |

### Critères d'acceptation

- Registre de l'usine : Nexio Compta sans building block, Cave à vin avec `lecture_ia` ; seule
  la cave est à retester.
- `lecture_ia` déclaré par `nico8494/cave-a-vin`, inscrit : accepté ; déclaré par un dépôt
  absent du registre ou non inscrit pour ce building block : refusé.
- Ajout d'un critère à une exigence validée, ou Contexte reformulé : compatible ; exigence
  validée supprimée, passée en brouillon, ou critère « HTTP 503 » reformulé : rupture.
- Retest : CI de la cave verte → publication ; en échec → « Cave à vin : CI failure », pas de
  publication ; lancement refusé → « Cave à vin : lancement impossible… » ; aucune application
  utilisatrice → publication.

## REQ-USINE-019 — Application livrée en artefact Claude, sans serveur

- **Statut** : validée
- **Contexte** : décision de Nicolas du 01/01/2027, à la demande de Stock Picker : livrer une
  application sous forme de page Claude privée. Essai du même jour réussi : page, base de données
  de l'artefact, analyse par Claude avec recherche web. Non prouvé : copie des données par une
  tâche planifiée.

### Règle

| Élément | Règle |
|---|---|
| Section `livraison` de la spec Delivery | facultative ; `cible` : `serveur` ou `artefact` ; absente = serveur ; autre valeur refusée |
| Cible artefact, obligatoire | `page` (dossier, dans le code et dans les chemins d'interface), `branche_donnees` (jamais `main`), `capacites` (nom → réglages, au moins une) |
| Cible artefact, facultatif | `calculs` (fichiers JavaScript, dans le code, hors des chemins d'interface, noms distincts), `format_donnees` (entier, 1 par défaut) |
| Contrôle de la page (`artefact.py controler`, contrôle `specs`) | dès que `index.html` existe : marque `__COMMIT__` présente ; calculs déclarés présents ; au moins un test `navigateur` ; si Claude est appelé (`sample`), au moins un test `claude_echec` et un `claude_incomplet` ; sinon bloqué |
| Calcul dans la page | métier : fichier séparé de `calculs`, testé avec des valeurs chiffrées ; l'écran l'appelle sans calculer (vérifié par le relecteur) |
| Publication | par la console seulement, depuis un commit de `main` aux contrôles verts, après le « oui » de Nicolas ; l'usine ne publie jamais ; toujours le même artefact, dont les données restent en place |
| Version | la page affiche le commit publié ; retour arrière = republier un commit antérieur de `main`, après un « oui » ; « Où en est l'usine ? » signale l'écart avec `main` |
| Collecte | workflow planifié de l'application ; jeu scellé (`donnees.py sceller` : format, date, empreinte de chaque fichier JSON), écrit sur la branche de données, sans push forcé |
| Copie | par une session Claude (tâche planifiée prouvée, sinon console), après `donnees.py verifier` ; format inconnu, fichier manquant, modifié ou coupé : rien n'est copié, les anciennes données restent, Nicolas est averti ; le nouveau jeu est écrit à côté de l'ancien et ne devient courant qu'à la fin |
| Secrets | aucun dans la page, ses données ou la branche de données ; secrets GitHub seulement ; le workflow de collecte cherche les secrets avant d'écrire |
| Modèle | `modeles/application-artefact/`, posé par-dessus le modèle commun ; sans `Dockerfile`, `infra/` ni `deploy/` |

### Critères d'acceptation

- Spec Delivery sans `livraison` : cible serveur, aucune erreur, `controler` répond « Livraison OK
  (serveur) ». L'application d'essai et le modèle commun passent sans modification.
- Refus, chacun avec son motif : cible `cloud`, section vide ; page absente, sans « / » final ou
  hors des chemins d'interface ; branche absente ou `main` ; capacités absentes, vides ou en
  liste ; format 0 ; calcul dans les chemins d'interface, hors du code, ou de même nom qu'un autre.
- Page sans `__COMMIT__`, calcul déclaré mais absent, aucun test `navigateur`, `claude_echec` ou
  `claude_incomplet` : un refus chacun ; sans la capacité `sample`, les deux derniers ne sont pas
  exigés ; un marqueur en commentaire ne compte pas.
- `assembler` : commit inscrit dans la page, calculs dans `calculs/` ; commit absent de `main` :
  refusé ; commit antérieur de `main` : la page d'alors. `ecart` : vide si la page n'a pas changé.
- Données : jeu scellé accepté ; format 2 au lieu de 1, fichier retiré, modifié, ajouté ou coupé,
  manifeste absent : refusés. Écriture sur `main` refusée ; deux collectes de suite : la branche
  porte le second jeu seul, `main` ne bouge pas.
- Une page d'essai est ouverte dans un navigateur avec base et Claude simulés : réponse, échec et
  réponse incomplète affichés ; son calcul rend 12,5 pour 25 % de 50.
- Amorçage depuis le modèle commun et la variante : tous les contrôles passent, sans `Dockerfile`.
- Aucun agent de l'usine n'a d'outil de publication d'artefact.
