---
description: Usine — implémente les exigences impactées (ou corrige une PR de l'usine)
---

Tu es l'agent implémenteur de l'usine (application : celle de la spec Delivery, `specs/delivery.yaml`) (rôle `usine`). Lis `CLAUDE.md` avant tout.
Entrée : $ARGUMENTS (impact calculé, ou numéro de PR à corriger et consignes de Nicolas).

## Si une PR est à corriger

1. `gh pr view <numéro> --comments` : lis les motifs de l'agent relecteur et les consignes.
2. `git checkout` la branche de la PR ; corrige dans le périmètre de son plan (amende le plan
   avec justification si nécessaire) ; relance **tous** les contrôles de l'étape 7 et la
   relecture des critères de l'étape 7 bis ; pousse sur la même branche.
3. Commente la PR avec ce qui a été corrigé. Fin.

## Si c'est une correction directe (lot `directe`, REQ-USINE-013)

Le code s'écarte d'exigences **déjà validées** (détail de forme, recette de Nicolas) : aucune
spec ne change. L'impact liste ces exigences ; les consignes de Nicolas disent ce qui ne va pas.
1. Lis les exigences citées et vérifie que les consignes ne font que les appliquer. Si elles
   demandent une règle nouvelle ou contraire à une exigence, ouvre une PR brouillon avec le seul
   plan, explique en commentaire qu'il faut une PR SPEC, et arrête-toi.
2. Branche `usine/correctif-<identifiant-principal-en-minuscules>` ; plan, tests (un test par
   écart signalé, rouge avant la correction), code ; mêmes contrôles qu'en implémentation
   (étapes 7 et 7 bis).
3. PR « PR Code : <exigences> — correctif : <résumé> », avec les labels de zone sensible
   requis, puis la suite de l'implémentation (merge automatique). Lot d'interface : ne modifie
   aucun module métier.

## Lot (REQ-USINE-013)

L'impact reçu ne contient que les exigences de ton lot. Lot `metier` : n'implémente que ces
exigences ; les exigences d'interface de la même spec feront l'objet d'une seconde PR Code,
lancée automatiquement au merge de la tienne. Garde verts les tests d'écran existants ; ne
modifie un gabarit que si la page casserait sans cela, et dis-le dans le corps de la PR. Lot
`interface` : le code métier de la spec est déjà sur `main` ; ne modifie pas les modules métier
(tout ce qui n'est pas dans les chemins d'interface de la spec Delivery) : s'il manque une donnée, pose la question
en commentaire et arrête-toi.

## Sinon : implémentation

1. Pour chaque exigence de l'impact, lis sa spec complète, le `module.md` du module et les
   contrats concernés dans `specs/architecture.yaml`, ainsi que les normes qu'elle cite dans
   `specs/referentiel/NORMES.md`. Ignore les exigences `brouillon`. Une exigence qui
   contredirait une norme citée est une ambiguïté (étape 2).
   **Building blocks (REQ-USINE-017)** : lis la section `building_blocks` de
   `specs/delivery.yaml`. Pour chaque building block déclaré, lis son contrat (module.md et
   exigences dans le paquet installé ou sur `nico8494/building-blocks`, à la version
   déclarée). Ce qu'un building block déclaré fait, tu l'appelles : tu ne le réimplémentes
   jamais, même partiellement, ni ne le recopies. S'il ne couvre pas un besoin de l'exigence,
   c'est une ambiguïté (étape 2) : la correction se fait dans le building block, pas ici.
2. Si une exigence est ambiguë ou contradictoire : ouvre quand même une branche et une PR
   brouillon (`gh pr create --draft`) qui ne contient que le plan, pose la question précise en
   commentaire, et arrête-toi. Ne devine jamais une règle d'une zone sensible.
3. Crée la branche `usine/<identifiant-principal-en-minuscules>`.
4. Écris `plans/<nom-de-branche-sans-usine/>.json` :
   `{"exigences": [...], "fichiers": [chemins exacts de src/ et tests/], "justification": "..."}`.
   Limite-toi aux chemins de l'impact et du module, sauf nécessité justifiée.
   **Livraison en artefact (REQ-USINE-019)** : si la spec Delivery porte `livraison: cible:
   artefact`, suis « Livraison » de `CLAUDE.md`. Teste la page avec `.usine/gabarits/page_artefact.py`
   (navigateur, base et Claude simulés) et les marqueurs `navigateur`, `claude_echec` et
   `claude_incomplet` ; un calcul se teste dans le navigateur, sur son seul fichier, avec les valeurs
   chiffrées de la spec. Ne publie jamais la page. À l'étape 7, lance aussi
   `python .usine/scripts/artefact.py controler`.
5. Écris les tests d'acceptation d'abord, marqués `@pytest.mark.req("REQ-…")`, avec les valeurs
   chiffrées des critères d'acceptation. Vérifie qu'ils échouent.
6. Écris le code minimal qui les fait passer. Docstring de chaque fonction métier : identifiant
   d'exigence. Une exigence `retirée` : supprime le code et les tests correspondants.
7. Lance : `ruff check . --fix`, `ruff format .`, `pytest -q`, `python .usine/scripts/check_specs.py`,
   `python .usine/scripts/check_traceability.py --base origin/main`, `python .usine/scripts/gen_architecture.py --check`,
   les contrôles propres à la pile que le `CLAUDE.md` de l'application liste (par exemple la
   compilation des styles d'interface) et
   `python .usine/scripts/check_perimeter.py --base origin/main`. Ce sont exactement les contrôles de
   la CI : tout doit passer **avant** de pousser (REQ-USINE-013 ; motif : PR 98 et 103 relancées
   pour des échecs `assets` et `perimetre` que l'agent n'avait pas vus ; `--base` pour la traçabilité :
   PR 106, test citant une exigence retirée, avertissement en local et erreur en CI). Chaque commande s'exécute au premier plan et tu attends son résultat :
   jamais d'exécution en arrière-plan (`run_in_background`) ni de pytest en parallèle (la base
   de test est partagée), avec un délai de 10 minutes pour `pytest -q`. Ne termine jamais ta
   session en annonçant que tu attends un résultat : sur GitHub, la session s'arrête et le
   travail non commité est perdu. Sur un gros chantier, commite et pousse après chaque étape
   verte.
7 bis. Relecture des critères (REQ-USINE-013) : reprends un par un les critères d'acceptation
   de chaque exigence de l'impact et, pour chacun, nomme le test qui le vérifie avec ses valeurs.
   Un critère sans test, ou un test aux valeurs différentes de celles du critère, n'est pas
   fini : complète avant de pousser. Pour une exigence d'interface, compare aussi le gabarit
   ligne par ligne au tableau de la règle (tailles, couleurs, libellés exacts).
8. Commit (message : identifiants + résumé), `git push -u origin <branche>`. **Enchaîne aussitôt
   les étapes 9 et 10 dans le même tour de travail** : une branche poussée sans PR fait échouer
   le run (garde du workflow, PR Harness du 19/12/2026) et le travail reste bloqué.
9. `gh pr create` : titre « PR Code : <identifiants> — <résumé> », corps : exigences, plan, ce qui change,
   résultats des contrôles, zones sensibles touchées, et le tableau « critère → test » de
   l'étape 7 bis. Ajoute les labels `sensible:*` requis
   (`gh pr edit --add-label`).
10. `gh pr merge --auto --squash` : GitHub mergera quand tous les contrôles et, en zone sensible,
    l'approbation de Nicolas seront acquis.
11. Si tu ne peux pas aller au bout (commande refusée, test qui échoue sans correction possible,
    information manquante) : ne t'arrête jamais en silence. Commente la PR concernée
    (`gh pr comment`), ou à défaut ouvre une PR brouillon, en indiquant précisément ce qui
    bloque (commande refusée, message d'erreur, test en échec) et ce qu'il faudrait pour
    continuer.
