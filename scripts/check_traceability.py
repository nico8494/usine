"""Contrôle de traçabilité spec → test (REQ-USINE-002).

Usage : check_traceability.py [fichier des chemins modifiés par la PR]
        check_traceability.py --base <révision>   (usine, avant de pousser : mêmes chemins que
        la CI, diff depuis la révision, fichiers non commités et nouveaux fichiers compris)

- Une exigence « validée » sans test est une erreur si elle est citée par un plan
  (plans/*.json) modifié dans la PR ; sinon un avertissement : elle est en attente
  d'implémentation par l'usine (cas d'une PR de spec, ou de main juste après son merge).
- Chaque marqueur de test renvoie à une exigence existante et non « retirée ». Exception
  (révision du 15/12/2026) : dans une PR qui ne modifie ni `src/`, ni `tests/`, ni `plans/`
  (PR de spec), ou sans liste de chemins (main juste après le merge d'une spec), un test qui
  cite une exigence retirée est un avertissement « en attente de retrait par l'usine ».
- Une exigence « brouillon » peut ne pas avoir de test.
"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from specs_lib import ROOT, Specs, charger_dossier, marques_des_tests  # noqa: E402

ZONES_DE_CODE = ("src/", "tests/", "plans/")
EN_ATTENTE = "en attente d'implémentation"


def exigences_planifiees(modifies: list[str], racine: Path = ROOT) -> set[str]:
    planifiees: set[str] = set()
    for chemin in modifies:
        fichier = racine / chemin
        if chemin.startswith("plans/") and chemin.endswith(".json") and fichier.exists():
            plan = json.loads(fichier.read_text(encoding="utf-8"))
            planifiees.update(plan.get("exigences") or [])
    return planifiees


def retrait_en_attente(modifies: list[str] | None) -> bool:
    """REQ-USINE-002 : vrai pour une PR de spec ou de harness, ou sans liste de chemins.

    Une PR de harness (révision du 17/12/2026) ne touche que `tests/usine/` et un plan
    `plans/harness-…` : elle ne retire pas le code d'une exigence, ce n'est pas à elle de le faire.
    """
    if not modifies:
        return True
    return not any(
        chemin.startswith(ZONES_DE_CODE)
        and not chemin.startswith("tests/usine/")
        and not chemin.startswith("plans/harness-")
        for chemin in modifies
    )


def verifier(
    specs: Specs,
    marques: dict[str, list[str]],
    planifiees: set[str] | None = None,
    retrait_tolere: bool = False,
) -> tuple[list[str], list[str]]:
    """Renvoie (erreurs, avertissements)."""
    planifiees = planifiees or set()
    erreurs, avertissements = [], []
    exigences = specs.par_id()
    for exigence in specs.exigences:
        if exigence.statut == "validée" and exigence.id not in marques:
            message = f"{exigence.id} ({exigence.fichier}) validée mais couverte par aucun test"
            if exigence.id in planifiees:
                erreurs.append(message)
            else:
                avertissements.append(f"{message} : {EN_ATTENTE}")
    for req, fichiers in sorted(marques.items()):
        if req not in exigences:
            erreurs.append(f"{req} citée par {', '.join(fichiers)} n'existe dans aucune spec")
        elif exigences[req].statut == "retirée":
            message = f"{req} citée par {', '.join(fichiers)} est retirée"
            if retrait_tolere:
                avertissements.append(f"{message} : en attente de retrait par l'usine")
            else:
                erreurs.append(message)
    return erreurs, avertissements


def main() -> int:
    modifies = []
    if sys.argv[1:2] == ["--base"]:
        from check_perimeter import modifies_depuis

        modifies = modifies_depuis(sys.argv[2])
    elif len(sys.argv) > 1:
        lignes = Path(sys.argv[1]).read_text().splitlines()
        modifies = [ligne.strip() for ligne in lignes if ligne.strip()]
    specs = charger_dossier()
    erreurs, avertissements = verifier(
        specs,
        marques_des_tests(),
        exigences_planifiees(modifies),
        retrait_tolere=retrait_en_attente(modifies),
    )
    for avertissement in avertissements:
        print(f"Avertissement : {avertissement}")
    if erreurs:
        print("Traçabilité en échec :")
        for erreur in erreurs:
            print(f"  - {erreur}")
        return 1
    en_attente = [a for a in avertissements if a.endswith(EN_ATTENTE)]
    couvertes = sum(e.statut == "validée" for e in specs.exigences) - len(en_attente)
    print(
        f"Traçabilité OK : {couvertes} exigences validées couvertes, "
        f"{len(en_attente)} en attente d'implémentation."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
