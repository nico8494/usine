"""Révision lourde de la fondation (REQ-USINE-010).

Compare les specs de la branche à celles de la base de la PR. Tout élément de fondation ajouté,
modifié ou retiré (norme, invariant, exigence de niveau fondation) exige :
- le label `fondation:revision` sur la PR ;
- une nouvelle ligne d'historique datée (AAAA-MM-JJ) qui cite sa source, sauf s'il est retiré.

Usage : check_fondation.py <sha de base> <labels séparés par des virgules>
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from specs_lib import ROOT, Specs, charger, fichiers_du_dossier, historique  # noqa: E402

LABEL = "fondation:revision"


def fondation(specs: Specs) -> dict[str, str]:
    """REQ-USINE-010 : {identifiant: texte} des éléments de fondation."""
    elements = {n.id: n.texte for n in specs.normes}
    elements.update(specs.invariants)
    for exigence in specs.exigences:
        if specs.niveau(exigence) == "fondation":
            elements[exigence.id] = exigence.texte
    return elements


def _normalise(texte: str) -> str:
    return "\n".join(ligne.rstrip() for ligne in texte.strip().splitlines())


def verifier(avant: Specs, apres: Specs, labels: set[str]) -> list[str]:
    """REQ-USINE-010 : erreurs bloquantes pour une PR qui touche la fondation."""
    base, tete = fondation(avant), fondation(apres)
    touches = sorted(
        i
        for i in set(base) | set(tete)
        if _normalise(base.get(i, "")) != _normalise(tete.get(i, ""))
    )
    if not touches:
        return []
    # Historique de référence : texte de base de l'élément, même s'il n'était pas fondation.
    textes_base = {e.id: e.texte for e in avant.exigences} | base
    erreurs = []
    if LABEL not in labels:
        erreurs.append(f"Fondation modifiée ({', '.join(touches)}) sans le label « {LABEL} »")
    for element in touches:
        if element not in tete:
            continue
        ancien = historique(textes_base.get(element, ""))
        nouveau = historique(tete[element])
        ajouts = [e for e in nouveau if e not in ancien]
        if not ajouts:
            erreurs.append(f"{element} : modifié sans nouvelle ligne d'historique datée")
        elif not any("source" in texte.lower() for _, texte in ajouts):
            erreurs.append(f"{element} : la nouvelle ligne d'historique ne cite pas sa source")
    return erreurs


def fichiers_a(sha: str) -> dict[str, str]:
    """Fichiers de specs/ (.md, .yaml) au commit `sha`."""
    noms = subprocess.run(
        ["git", "ls-tree", "-r", "--name-only", sha, "specs/"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.split()
    fichiers = {}
    for nom in noms:
        if nom.endswith((".md", ".yaml")):
            fichiers[nom] = subprocess.run(
                ["git", "show", f"{sha}:{nom}"],
                cwd=ROOT,
                check=True,
                capture_output=True,
                text=True,
            ).stdout
    return fichiers


def main() -> int:
    base_sha = sys.argv[1]
    labels = {label.strip() for label in sys.argv[2].split(",") if label.strip()}
    erreurs = verifier(charger(fichiers_a(base_sha)), charger(fichiers_du_dossier()), labels)
    for erreur in erreurs:
        print(f"- {erreur}")
    if erreurs:
        print("Révision de la fondation incomplète (REQ-USINE-010).")
        return 1
    print("Fondation : aucune modification, ou révision conforme.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
