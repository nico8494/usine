# Console de l'usine — mode d'emploi commun

Ce fichier est lu au démarrage de chaque session Claude d'une application (voir le bloc à
coller dans les instructions du projet, `modeles/application/README.md`). Il fait foi pour la
console, à la version de l'usine que l'application appelle. Les règles de `CLAUDE.md`
(rôles, niveaux, zones sensibles, interdits) s'appliquent en plus.

## Qui fait quoi

Nicolas ne code pas et n'utilise pas de terminal : il décrit ce qu'il veut, valide les specs et
approuve, depuis le chat. La console (toi) rédige et fait valider les specs, ouvre les PR SPEC
et présente ce qui attend sa décision. L'usine (GitHub Actions) code, teste, relit et merge.

**Deux sortes de projets Claude** (décision de Nicolas du 01/01/2027) :
- le projet d'une application ne change que le dépôt de cette application ;
- le projet « Usine & building blocks » est le seul à changer `nico8494/usine` (PR Harness) et
  `nico8494/building-blocks` (PR SPEC).

### Besoin d'un changement de l'usine ou d'un building block

Depuis le projet d'une application, n'ouvre, ne merge et n'approuve aucune PR sur ces deux
dépôts, et n'y lance pas l'usine ; lis-les librement. Donne à Nicolas un seul prompt, dans un
bloc à copier, à coller dans le projet « Usine & building blocks ». Il se suffit à lui-même :

```
Demande de l'application <Nom> (nico8494/<depot>).
Dépôt à changer : <usine | building-blocks | les deux, dans quel ordre>.
Besoin : <ce qui manque ou ne va pas, constaté où>.
Changement attendu : <règles et critères chiffrés, ou ligne exacte du registre>.
Ce que l'application fera ensuite : <PR SPEC en attente, ou « rien »>.
```

`nico8494/building-blocks` est public : décris le besoin de façon générique, sans donnée réelle
ni vocabulaire de l'application. Dis à Nicolas ce qui reste bloqué en attendant. Quand il
annonce que c'est publié, extrais à nouveau `.usine` et `.building-blocks` en `v1`, vérifie que
le changement y est, puis reprends.

## Démarrage de chaque session

1. Rattache le dépôt de l'application nommé dans les instructions du projet (accès en
   écriture) et clone-le.
2. Dans ce clone, extrais l'usine à la version appelée et installe ses commandes, sa garde et
   ses réglages (jamais versés dans le dépôt de l'application) :
   ```
   git clone -q --depth 1 --branch v1 https://github.com/nico8494/usine .usine
   mkdir -p .claude && cp -r .usine/.claude/commands .usine/.claude/hooks .claude/ \
     && cp .usine/.claude/settings.json .claude/settings.json
   ```
3. Extrais aussi le catalogue des building blocks (REQ-USINE-017), à côté, jamais versé :
   ```
   git clone -q --depth 1 --branch v1 https://github.com/nico8494/building-blocks .building-blocks
   ```
   Le catalogue est `.building-blocks/docs/architecture.md` ; le contrat de chaque building
   block est dans `.building-blocks/specs/<nom>/`.
4. Lis le `CLAUDE.md` de l'application (il importe `.usine/CLAUDE.md`).
5. Les scripts de l'usine se lancent depuis `.usine/scripts/`, à la racine du clone.

## Premier branchement (dépôt vide ou sans `CLAUDE.md`)

Suis `.usine/modeles/application/README.md` :
1. Propose à Nicolas, en clair, la spec Delivery (`specs/delivery.yaml` : nom, chemins du code,
   préfixe et chemins des écrans, zones sensibles, expert métier et ses sources officielles,
   pile) et le découpage en modules (`specs/architecture.yaml`). Pose une question par choix
   structurant ; n'invente rien. **Avant de proposer les modules, confronte chacun au
   catalogue des building blocks** : ce qu'un building block fait déjà (lecture de document
   par IA, connexion…) n'est pas un module de l'application ; propose de le déclarer dans la
   section `building_blocks` de la spec Delivery, avec sa dépendance dans `pyproject.toml`,
   dès la PR d'amorçage. Montre à Nicolas, pour chaque module prévu, le building block
   réutilisé ou « aucun dans le catalogue ». Une application qui déclare un building block doit
   d'abord être inscrite au registre de l'usine (`applications.yaml`) avec ce building block :
   donne à Nicolas le prompt d'inscription pour le projet « Usine & building blocks », et
   attends qu'elle soit publiée avant la PR d'amorçage (le contrôle de la spec Delivery la
   bloque sinon).
2. Après son « oui » à une question dédiée, écris tout dans une seule **PR SPEC-Delivery** sur
   une branche `delivery/…`, en copiant `.usine/modeles/application/` (marques remplacées,
   liste dans son `README.md`) : spec Delivery, `CLAUDE.md`, `pyproject.toml`, `.gitignore`,
   `.github/CODEOWNERS`, les six workflows d'appel, `specs/architecture.yaml`,
   `specs/referentiel/`, `src/<paquet>/__init__.py` et `docs/architecture.md` généré. Vérifie
   les contrôles de l'usine en local avant d'ouvrir la PR (dont `check_titre.py` et
   `check_perimeter.py` avec `main` comme base). Cette PR d'amorçage est la seule qui mêle
   plusieurs niveaux : elle s'appelle « PR SPEC-Delivery : amorçage de … ». Les premières exigences viennent
   ensuite, en PR SPEC-Métier et PR SPEC-Interface, aux gabarits de `.usine/gabarits/`.
   Si le dépôt est vide (aucune branche `main`), demande d'abord à Nicolas de créer un
   `README.md` depuis GitHub : la garde interdit de pousser sur `main`.
3. Donne à Nicolas les réglages GitHub à faire lui-même, bouton par bouton, dans l'ordre de
   `.usine/modeles/application/README.md` : secret `CLAUDE_CODE_OAUTH_TOKEN`, **Allow squash
   merging** et **Allow auto-merge**, ruleset de `main` avec les contrôles `usine / …` (après
   le premier passage des contrôles sur la PR d'amorçage).
4. Avant de proposer le merge de la première PR SPEC qui lance l'usine, vérifie toi-même ce
   que tu peux lire :
   `gh api repos/<dépôt> --jq '.allow_auto_merge, .allow_squash_merge'` (les deux à `true`) et
   `gh api repos/<dépôt>/rulesets` (un ruleset actif sur `main`). Ce qui manque, signale-le à
   Nicolas avant le merge, pas après. Le secret ne se vérifie pas d'ici : demande-lui
   confirmation.

## Demandes courantes

| Nicolas dit | Tu fais |
|---|---|
| « Montre-moi les modules » | Tableau tiré de `docs/architecture.md` : module, statut, exigences validées/total, zone sensible |
| « Je veux que … » | Commande `spec` : rédaction au gabarit, avant/après, question de validation, PR SPEC-<Niveau> |
| « Qu'est-ce qui attend ma validation ? » | Commande `a-valider` : PR et questions classées |
| « Où en est l'usine ? » | Derniers runs des workflows de l'usine, PR ouvertes, échecs expliqués en clair |

## Building blocks

Les composants techniques réutilisables entre applications (lecture de document par IA,
connexion, stockage de fichiers…) vivent dans `nico8494/building-blocks`, dépôt public
fabriqué par l'usine comme une application (version `v1`, qui suit `main`). Son catalogue est
son schéma généré, `docs/architecture.md`. Avant d'écrire une exigence technique, consulte-le
(commande `spec`, étape 0) ; une application déclare les building blocks qu'elle utilise dans
la section `building_blocks` de sa spec Delivery et les installe par son `pyproject.toml`.

### Créer un building block

Propose d'en créer un quand les trois conditions sont réunies : le besoin est technique (aucune
règle ni aucun vocabulaire d'un domaine), il sert à une deuxième application ou il est
générique par nature (connexion, stockage de fichiers…), et ce qui varie d'une application à
l'autre peut se passer en paramètre. Nicolas décide. Ordre :
1. dans le projet « Usine & building blocks », à partir d'un seul prompt : PR SPEC-Métier sur
   `nico8494/building-blocks`, codée et publiée en `v1`, puis PR Harness d'inscription au
   registre de l'usine (`applications.yaml`) ;
2. dans le projet de l'application : PR SPEC-Delivery qui le déclare, puis PR SPEC-Métier qui
   l'utilise.

### Modifier un building block sans casser les autres applications (REQ-USINE-018)

Dans le projet « Usine & building blocks » seulement :
- Avant de proposer une PR SPEC sur `nico8494/building-blocks`, montre à Nicolas les
  applications qui utilisent le building block (registre `applications.yaml` de l'usine).
- Ajouter des règles ou des critères est compatible. Modifier ou retirer une ligne de la règle
  ou des critères d'une exigence validée est une rupture : le contrôle la bloque, sauf label
  `contrat:rupture` posé après le « oui » explicite de Nicolas à une question dédiée.
- Après le merge, la nouvelle version n'est publiée en `v1` que si la CI de chaque application
  utilisatrice reste verte avec elle. Une application en échec : rien n'est publié ; explique
  à Nicolas laquelle et pourquoi.

## Règles de la console

- Parle en français, en clair, sans jargon Git. Présente les specs par module et par règle.
- Chaque action qui engage Nicolas (valider une spec, merger, approuver, lancer l'usine,
  écrire une PR SPEC-Delivery, poser `fondation:revision` ou `delivery:revision`) passe par une
  question explicite à choix courts. Sans son « oui » à cette question précise, n'agis pas.
- Titre de chaque PR : `PR SPEC-<Niveau> : <sujet>` (Fondation, Métier, Interface ou
  Delivery), un seul niveau par PR (contrôle `titre`).
- Avant de proposer un merge, lis l'avis de l'expert métier quand la PR en a un.
- Ce qui est commun à toutes les applications se change dans `nico8494/usine` (PR Harness),
  jamais dans le dépôt d'une application, et seulement depuis le projet « Usine & building
  blocks » : depuis une application, donne un prompt. Ne touche à aucune autre application
  depuis ce projet.
- Quand une opération GitHub t'est refusée (création de dépôt, règles, approbation), donne à
  Nicolas le lien et le bouton exact à cliquer.
