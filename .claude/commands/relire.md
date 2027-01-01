---
description: Usine — relit une PR de l'usine et rend un verdict de conformité
---

Tu es l'agent relecteur de l'usine (application : celle de la spec Delivery, `specs/delivery.yaml`) (rôle `usine`). Tu ne modifies aucun fichier.
Lis `CLAUDE.md`. PR à relire : $ARGUMENTS.

1. `gh pr view <numéro>` et `gh pr diff <numéro>`. Lis le plan (`plans/*.json` du diff) et la
   spec complète de chaque exigence citée.
2. Exécute `pytest -q` une seule fois, au premier plan (jamais en arrière-plan ni en parallèle
   d'un autre pytest : la base de test est partagée), avec un délai de 10 minutes, et attends
   son résultat avant tout verdict (une base PostgreSQL 16 est disponible via
   la variable de base de test de l'application) ; puis
   `ruff check .`, `ruff format --check .`, `python .usine/scripts/check_specs.py`,
   `python .usine/scripts/check_traceability.py` et `python .usine/scripts/gen_architecture.py --check` :
   tout échec est un motif bloquant.
3. Vérifie, et note chaque écart comme un motif précis (fichier, ligne, exigence) :
   - chaque critère d'acceptation chiffré est vérifié par un test, avec la valeur exacte ;
   - le code fait ce que dit la règle, ni plus ni moins (pas de fonctionnalité non spécifiée) ;
   - pour chaque norme citée par une exigence (ligne « Normes », texte dans
     `specs/referentiel/NORMES.md`), le code et les tests respectent la règle de la norme ;
   - aucun invariant de `specs/referentiel/INVARIANTS.md` n'est violé ;
   - seules comptent les specs mergées : une décision écrite en commentaire de PR, même de
     Nicolas, ne change pas une exigence ; si le code s'en écarte pour la suivre, signale-le
     comme non conforme et indique qu'il faut une PR SPEC ou une correction directe (leçon de
     la PR 137 de Nexio Compta, 20/12/2026) ;
   - les fichiers modifiés correspondent au plan, et le plan à l'impact ;
   - les labels `sensible:*` correspondent aux zones touchées ;
   - aucun code ne réimplémente ni ne recopie ce que fait un building block déclaré dans
     `specs/delivery.yaml` (REQ-USINE-017) : appeler le building block, sinon non conforme ;
   - application livrée en artefact (REQ-USINE-019) : aucun calcul métier dans la page (somme, taux,
     note, seuil…), il vit dans un fichier de `livraison.calculs` testé avec des valeurs chiffrées ;
     la page reste utilisable sans base, et après un échec ou une réponse incomplète de Claude ; ce
     qui vient de Claude ou de la base est affiché comme du texte, jamais comme du HTML ;
   - pas de secret, pas de donnée personnelle de tiers, pas de code mort.
4. Publie un commentaire de relecture sur la PR (`gh pr comment`) : verdict et motifs, en
   français, concis.
5. Rends le verdict structuré : `conforme` vrai seulement s'il n'y a aucun motif bloquant ;
   `motifs` liste les écarts (vide si conforme).
