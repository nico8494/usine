# <Nom de l'application> — règles pour Claude

@.usine/CLAUDE.md

Règles propres à l'application, en plus de celles de l'usine (importées ci-dessus). Tout ce que
l'usine doit savoir d'elle (chemins, zones sensibles, expert, pile) est dans
`specs/profil-usine.yaml`.

## Invariants (jamais négociables)

@specs/referentiel/INVARIANTS.md

## Pile technique et contrôles propres

<Langage, framework, base de données.> Contrôles à lancer en plus de ceux de l'usine avant
d'ouvrir une PR : <par exemple « python scripts/assets.py check » pour les styles d'interface>.

## Données de référence

<Jeu de référence qui fait foi pour les tests chiffrés des zones sensibles.>
