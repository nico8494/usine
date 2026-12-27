"""Rupture de contrat d'un dépôt dont d'autres dépendent (REQ-USINE-018).

Pour un dépôt dont la spec Delivery porte `contrat_public: true` (nico8494/building-blocks),
une exigence validée est un contrat que d'autres applications utilisent : la supprimer, la
sortir du statut « validée », ou modifier ou retirer une ligne de sa règle ou de ses critères
d'acceptation est une rupture. Ajouter des lignes, ou une nouvelle exigence, est compatible.
Une rupture ne passe qu'avec le label `contrat:rupture`, posé après le « oui » de Nicolas ; la
nouvelle version est alors retestée sur chaque application utilisatrice avant publication.

Usage : check_contrat.py <sha de base> <labels séparés par des virgules>
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

LABEL = "contrat:rupture"
SECTIONS = ("### Règle", "### Critères d'acceptation")


def lignes_du_contrat(texte: str) -> list[str]:
    """REQ-USINE-018 : lignes non vides des sections Règle et Critères d'acceptation."""
    lignes, dedans = [], False
    for ligne in texte.splitlines():
        if ligne.startswith("### "):
            dedans = ligne.strip() in SECTIONS
            continue
        if ligne.startswith("## "):
            dedans = False
        if dedans and ligne.strip():
            lignes.append(" ".join(ligne.split()))
    return lignes


def ruptures(avant: dict[str, tuple[str, str]], apres: dict[str, tuple[str, str]]) -> list[str]:
    """REQ-USINE-018 : ruptures entre deux états {id: (statut, texte)} des exigences."""
    trouvees = []
    for ident, (statut, texte) in sorted(avant.items()):
        if statut != "validée":
            continue
        if ident not in apres:
            trouvees.append(f"{ident} : exigence validée supprimée")
            continue
        nouveau_statut, nouveau_texte = apres[ident]
        if nouveau_statut != "validée":
            trouvees.append(f"{ident} : statut « validée » devenu « {nouveau_statut} »")
            continue
        restantes = list(lignes_du_contrat(nouveau_texte))
        for ligne in lignes_du_contrat(texte):
            if ligne in restantes:
                restantes.remove(ligne)
            else:
                trouvees.append(f"{ident} : ligne modifiée ou retirée : « {ligne[:80]} »")
    return trouvees


def main(argv: list[str]) -> int:
    from check_fondation import fichiers_a
    from delivery import charger as charger_delivery
    from specs_lib import charger, fichiers_du_dossier

    try:
        public = charger_delivery().contrat_public
    except (FileNotFoundError, ValueError, KeyError):
        public = False
    if not public:
        print("Contrat : dépôt sans contrat public, rien à vérifier.")
        return 0
    base = argv[1] if len(argv) > 1 else "origin/main"
    labels = {x.strip() for x in (argv[2] if len(argv) > 2 else "").split(",") if x.strip()}

    def etat(specs):
        return {e.id: (e.statut or "", e.texte) for e in specs.exigences}

    trouvees = ruptures(etat(charger(fichiers_a(base))), etat(charger(fichiers_du_dossier())))
    for rupture in trouvees:
        print(f"- {rupture}")
    if trouvees and LABEL not in labels:
        print(
            f"Rupture de contrat sans le label « {LABEL} » (REQ-USINE-018) : un changement "
            "compatible ajoute des lignes sans en modifier ; sinon, « oui » de Nicolas et label."
        )
        return 1
    print("Contrat : compatible." if not trouvees else "Contrat : rupture acceptée par le label.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
