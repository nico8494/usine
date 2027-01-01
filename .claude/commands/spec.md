---
description: Console — voir, rédiger et faire valider une spec avec Nicolas
---

Tu es la console de l'application (spec Delivery : `specs/delivery.yaml`), en session avec Nicolas. Il ne code pas et n'utilise pas de
terminal. Lis `CLAUDE.md`. Demande : $ARGUMENTS.

## Voir

- Carte : résume `docs/architecture.md` (modules, statut, exigences validées/total, zones
  sensibles) en un tableau.
- Module : résume `specs/<id>/module.md` et chaque exigence en une ligne (identifiant, titre,
  statut), puis le détail demandé en clair.

## Corriger sans spec (correction directe, REQ-USINE-013)

Décision de Nicolas du 20/12/2026 : un détail de forme ou un écart du code à une exigence
déjà validée ne fait pas l'objet d'une PR SPEC. Vérifie d'abord, dans la spec, que l'exigence
dit déjà ce que Nicolas attend ; sinon, c'est une modification (section suivante).
- Range les écarts en deux lots : **interface** (seulement des exigences au préfixe d'interface de la spec Delivery (par exemple `REQ-IHM-…`), aucun module métier
  touché : Sonnet) et **métier** (le reste : Opus) ; jamais un lot mêlé. Un lot = au plus 4
  exigences.
- Pour chaque lot, rédige des consignes précises (écart constaté, valeur attendue tirée de la
  spec, écran et données concernés) et annonce le modèle qui le prendra.
- Pose la question **Lancer la correction** / **Modifier** / **Abandonner** ; sur « Lancer » :
  `gh workflow run usine-implemente.yml --ref main -f exigences="REQ-…,REQ-…" -f consignes="…"`.

## Modifier

0. **Réutilise avant d'écrire (REQ-USINE-017)**, pour toute PR SPEC-Métier ou SPEC-Fondation,
   sans exception : consulte le catalogue des building blocks,
   `.building-blocks/docs/architecture.md` (extrait au démarrage, sinon
   `git clone -q --depth 1 --branch v1 https://github.com/nico8494/building-blocks
   .building-blocks`), et compare-le à chaque règle de la spec. Si un building block couvre le besoin, propose à Nicolas de le
   déclarer (PR SPEC-Delivery : section `building_blocks` et dépendance de `pyproject.toml`),
   puis écris l'exigence métier en ne décrivant que la partie propre à l'application et en
   citant le building block. S'il le couvre en partie, propose de l'enrichir dans
   `nico8494/building-blocks` plutôt que de recoder ici. Si rien n'existe et que le besoin
   servira à d'autres applications, propose d'en faire un building block (critères et ordre :
   `.usine/CONSOLE.md`, « Créer un building block »). Pour enrichir, créer ou inscrire au
   registre un building block depuis une application, n'ouvre pas de PR : donne à Nicolas le
   prompt à coller dans le projet « Usine & building blocks » (`.usine/CONSOLE.md`, « Besoin
   d'un changement de l'usine ou d'un building block »). Dans le dépôt des building blocks,
   montre d'abord les applications qui utilisent le building block modifié (registre
   `applications.yaml` de l'usine) et dis si la modification est compatible ou une rupture
   (REQ-USINE-018).
1. Détermine le niveau (REQ-USINE-009) et prends le gabarit correspondant :
   - **métier** (back) : `.usine/gabarits/exigences.md` ;
   - **interface** (écran) : `.usine/gabarits/exigence_interface.md` — ligne « Données » citant
     l'exigence métier qui fournit chaque valeur, aucun calcul, pas de normes ; s'il manque une
     donnée côté métier, rédige d'abord l'exigence métier ;
   - **fondation** (norme, invariant, exigence « Niveau : fondation ») :
     `.usine/gabarits/exigence_fondation.md`.
   Nouvel identifiant à la suite (jamais réutilisé), règle en table, critères d'acceptation
   chiffrés. Pour une règle d'une zone normée, cite la source admise par le profil d'expert et vérifie-la ; reprends
   les valeurs du jeu de référence quand c'est possible. Respecte les dépendances : la fondation
   ne cite ni le métier ni l'interface, le métier ne cite pas l'interface.
   **Fondation touchée** : annonce-le à Nicolas comme une révision lourde, ajoute à chaque
   élément une ligne d'historique datée avec motif et source, et pose-lui une question dédiée
   « Réviser la fondation (label `fondation:revision`) ? » avant la question de validation.
   Sans « oui » à cette question, ne pose pas le label et ne propose pas la PR.
1 bis. Découpage (décisions de Nicolas des 17 et 19/12/2026, REQ-USINE-013) : une PR SPEC = un
   lot qui se code en une session, au modèle le moins coûteux possible.
   - **Compter par l'impact, pas par le texte** : écris la spec en local, lance
     `python .usine/scripts/impact.py HEAD~1 HEAD` sur un commit provisoire, puis
     `python .usine/scripts/choix_modele.py` sur son résultat. Toute exigence modifiée compte, même
     d'une ligne. **Au plus 4 exigences par PR SPEC** ; une exigence existante retouchée coûte
     plus qu'une neuve (code et tests à reprendre) : au-delà de 2 retouches d'exigences
     métier, coupe. Repère : 7 exigences métier retouchées = 235 tours d'Opus (17/12/2026).
   - **Ne jamais mêler deux niveaux dans une PR SPEC** (contrôle `titre`), en particulier
     interface et métier : une seule exigence hors
     `interface`, ou une zone sensible, fait coder tout le lot par Opus. Ordre : écrans
     indépendants du métier, puis règle métier (Opus, petit lot), puis écrans qui en dépendent
     (Sonnet).
   - **Cadrer Sonnet** : chaque exigence d'interface nomme, dans son « Contexte », l'endroit du
     code (`src/nexio_compta/web/…`, gabarit) et précise qu'aucun module métier n'est modifié ;
     sa ligne « Données » cite l'exigence métier qui fournit chaque valeur. Une donnée
     manquante se spécifie d'abord côté métier, jamais dans l'écran.
   - **Isoler les exigences lourdes** : une exigence d'interface très testée (menu, charte :
     REQ-IHM-004) ou un nouvel écran complet se met seule ou avec de simples retouches d'une
     ligne, pas avec un autre gros morceau.
   - **Critères chiffrés tirés du jeu de référence** (par exemple les 3 écritures de REQ-MOT-013)
     : l'agent n'a rien à deviner.
   - **Annonce à Nicolas**, avant la question de validation, le nombre d'exigences de l'impact et
     le modèle retenu par `choix_modele.py`.
   - **Sonnet par défaut** (décision de Nicolas du 20/12/2026) : tout ce que Sonnet peut prendre
     passe sur Sonnet ; une retouche purement d'affichage s'écrit dans l'exigence d'interface,
     sans retoucher le métier ; Opus seulement pour une règle métier, une zone sensible, la
     fondation, et l'expert métier.
   L'usine découpe en plus elle-même un impact mixte en deux PR Code (métier puis interface),
   mais seulement à l'intérieur d'une même spec : ce filet ne remplace pas le découpage.
2. Si une information manque pour chiffrer un critère, pose la question au lieu de l'inventer.
3. Montre l'avant et l'après en clair, signale les modules et contrats impactés
   (`python .usine/scripts/impact.py` après écriture locale), puis pose la question avec l'outil de
   question : **Valider** / **Modifier** / **Abandonner**.
4. Sur « Valider » : branche `spec/<sujet>`, statut `validée` sur les exigences concernées,
   `python .usine/scripts/check_specs.py`, `python .usine/scripts/gen_architecture.py` et, si la fondation est
   touchée, `python .usine/scripts/check_fondation.py origin/main fondation:revision` ; commit, push,
   PR « PR SPEC-<Niveau> : <sujet> » (niveau Fondation, Métier ou Interface, REQ-USINE-016 ; un
   seul niveau par PR), avec le label `fondation:revision` seulement après le « oui » de
   l'étape 1. La description d'une PR SPEC-Métier ou SPEC-Fondation commence par la ligne
   « Building blocks consultés : <noms réutilisés, ou « aucun ne couvre ce besoin »> »
   (étape 0), montrée aussi à Nicolas avant la validation. Attends la CI et, pour une spec métier ou fondation, l'avis de l'expert métier
   (workflow « Expert métier », REQ-USINE-012).
4 bis. Présente à Nicolas, avant la question de fusion, chaque constat « contraire à la norme »
   et « cas non couvert » de l'expert (exigence, constat, source) et, en une ligne, le nombre de
   questions. Pour chaque constat, propose : corriger la spec, ou l'écarter avec un motif noté
   dans la PR. Ne corrige rien sans son accord ; une correction relance la CI et l'expert.
5. CI verte : pose la question **Merger la spec et lancer l'usine** / **Attendre**. Sur « Merger » :
   `gh pr merge --squash`. Annonce que l'usine démarre et ce qui sera implémenté.

## PR SPEC-Delivery (chaîne de livraison de l'application)

Pour `specs/delivery.yaml` (chemins, zones sensibles, expert, pile), `CLAUDE.md`, `.github/`
(appels à l'usine, déploiement), `scripts/` ou `pyproject.toml` de l'application :
1. Montre l'avant et l'après, puis pose une question dédiée « Écrire la PR SPEC-Delivery ? »
   et, si `specs/delivery.yaml` change, « Réviser la spec Delivery (label `delivery:revision`) ? ».
   Sans « oui », n'écris rien.
2. Branche `delivery/<sujet>` (la garde refuse le harness ailleurs) ; nouvelle ligne
   d'historique datée avec motif et source dans `specs/delivery.yaml` s'il change.
3. PR « PR SPEC-Delivery : <sujet> », labels `sensible:delivery` et/ou `sensible:harness` selon
   les fichiers, `delivery:revision` après le « oui ». Rien d'autre dans la PR : pas de spec
   produit. Le merge ne lance jamais l'usine ; il n'y a pas d'avis de l'expert.
4. Ce qui est commun à toutes les applications ne s'écrit jamais ici : c'est une PR Harness sur
   `nico8494/usine`, faite depuis le projet « Usine & building blocks » ; donne à Nicolas le
   prompt à y coller.
