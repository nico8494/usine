"""Titre d'une PR SPEC et niveau des fichiers qu'elle modifie (REQ-USINE-016).

Dans une application, toute PR qui n'est pas de l'usine (`claude[bot]`) est une PR SPEC :
son titre commence par « PR SPEC-<Niveau> : » et le niveau annoncé est celui des fichiers
modifiés. Le niveau déclenche l'expert métier et l'usine : il ne peut donc pas être faux.

Usage : check_titre.py <fichiers modifiés> <titre> <auteur> <sha de base>
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from delivery import FICHIER_DELIVERY, ZONES_FIXES, amorcage  # noqa: E402

AUTEUR_USINE = "claude[bot]"
NIVEAUX = ("Fondation", "Métier", "Interface", "Delivery")
_TITRE = re.compile(r"^PR SPEC-(Fondation|M[ée]tier|Interface|Delivery) : \S")
# Fichiers sans niveau : plan de la console, schéma généré, code et tests (contrôle périmètre).
NEUTRES = ("plans/", "docs/architecture.md", "src/", "tests/")


def niveau_annonce(titre: str) -> str | None:
    """REQ-USINE-016 : niveau du titre, « Métier » avec ou sans accent ; None si invalide."""
    trouve = _TITRE.match(titre)
    if not trouve:
        return None
    return "Métier" if trouve.group(1) in {"Métier", "Metier"} else trouve.group(1)


def _dans(chemin: str, motif: str) -> bool:
    return chemin.startswith(motif) if motif.endswith("/") else chemin == motif


def niveaux_des_fichiers(fichiers: list[str], modules: dict, fondation_touchee: bool) -> set[str]:
    """REQ-USINE-016 : niveaux des fichiers modifiés."""
    niveaux = {"Fondation"} if fondation_touchee else set()
    delivery = [m for chemins in ZONES_FIXES.values() for m in chemins]
    for chemin in fichiers:
        if not chemin or chemin.startswith(NEUTRES):
            continue
        if chemin == FICHIER_DELIVERY or any(_dans(chemin, m) for m in delivery):
            niveaux.add("Delivery")
        elif chemin.startswith("specs/referentiel/"):
            niveaux.add("Fondation")
        elif chemin.startswith("specs/"):
            parties = chemin.split("/")
            module = modules.get(parties[1]) if len(parties) > 2 else None
            if module and module.get("niveau") == "interface":
                niveaux.add("Interface")
            else:
                niveaux.add("Métier")
        else:
            niveaux.add("Delivery")
    return niveaux


def verifier(
    titre: str, auteur: str, niveaux: set[str], premier_branchement: bool = False
) -> list[str]:
    """REQ-USINE-016 : erreurs bloquantes ; aucune pour une PR de l'usine.

    Amorçage (base sans spec Delivery) : une seule PR SPEC-Delivery pose la spec Delivery, les
    premiers modules et le paquet vide ; tous les niveaux y sont admis.
    """
    if auteur == AUTEUR_USINE:
        return []
    annonce = niveau_annonce(titre)
    if annonce is None:
        return [
            "Titre invalide : une PR d'application commence par « PR SPEC-<Niveau> : », "
            f"niveau parmi {', '.join(NIVEAUX)}"
        ]
    if premier_branchement:
        if annonce != "Delivery":
            return ["Amorçage de l'application : la première PR est une « PR SPEC-Delivery »"]
        return []
    attendus = set(niveaux)
    if "Fondation" in attendus:
        attendus.discard("Métier")
    if len(attendus) > 1:
        return [f"Un seul niveau par PR SPEC : fichiers de niveaux {', '.join(sorted(attendus))}"]
    if attendus and annonce not in attendus:
        (reel,) = attendus
        return [f"Titre « PR SPEC-{annonce} » pour des fichiers de niveau {reel}"]
    return []


def main() -> int:
    from check_fondation import fichiers_a, fondation
    from specs_lib import charger, fichiers_du_dossier

    fichiers = Path(sys.argv[1]).read_text(encoding="utf-8").split()
    titre, auteur, base = sys.argv[2], sys.argv[3], sys.argv[4]
    avant, apres = charger(fichiers_a(base)), charger(fichiers_du_dossier())
    elements_avant, elements_apres = fondation(avant), fondation(apres)
    touchee = any(
        elements_avant.get(i, "").strip() != elements_apres.get(i, "").strip()
        for i in set(elements_avant) | set(elements_apres)
    )
    erreurs = verifier(
        titre, auteur, niveaux_des_fichiers(fichiers, apres.modules, touchee), amorcage(base)
    )
    for erreur in erreurs:
        print(f"- {erreur}")
    if erreurs:
        print("Titre de la PR non conforme (REQ-USINE-016).")
        return 1
    print("Titre de la PR conforme.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
