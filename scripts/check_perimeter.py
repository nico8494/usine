"""Garde de périmètre d'une PR (REQ-USINE-004).

Usage : check_perimeter.py <fichier des chemins modifiés> [<sha de base>]
        check_perimeter.py --base <révision>   (usine, avant de pousser : diff depuis la
        révision, fichiers non commités et nouveaux fichiers compris)

Un plan est un fichier plans/<nom>.json ajouté ou modifié dans la PR :
{"exigences": ["REQ-CALC-001"], "fichiers": ["src/exemple/calcul/somme.py", "tests/..."],
 "justification": "..."}
Les entrées de « fichiers » acceptent les jokers (fnmatch).
Amorçage (REQ-USINE-016) : si la base n'a pas encore de spec Delivery, la PR d'amorçage peut
poser `src/<paquet>/__init__.py` (et des fichiers vides de `tests/`) sans plan, puisqu'aucune
exigence n'est encore validée.
"""

from __future__ import annotations

import fnmatch
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from delivery import amorcage  # noqa: E402
from specs_lib import ROOT, Specs, charger_dossier  # noqa: E402

ZONES_PLANIFIEES = ("src/", "tests/")


def a_amorcer(chemin: str) -> bool:
    """REQ-USINE-016 : fichier qu'une PR d'amorçage pose sans plan (paquet ou dossier vide)."""
    nom = Path(chemin).name
    return chemin.startswith(ZONES_PLANIFIEES) and nom in {"__init__.py", ".gitkeep"}


def verifier(
    modifies: list[str], plans: dict[str, dict], specs: Specs, premier_branchement: bool = False
) -> list[str]:
    if premier_branchement:
        modifies = [f for f in modifies if not a_amorcer(f)]
    a_couvrir = [f for f in modifies if f.startswith(ZONES_PLANIFIEES)]
    if not a_couvrir:
        return []
    if not plans:
        return ["La PR modifie src/ ou tests/ sans plan (plans/*.json) dans son diff"]

    erreurs = []
    exigences = specs.par_id()
    autorises: list[str] = []
    for nom, plan in sorted(plans.items()):
        autorises.extend(plan.get("fichiers") or [])
        for req in plan.get("exigences") or []:
            if req not in exigences:
                erreurs.append(f"{nom} : exigence {req} inexistante")
            elif exigences[req].statut not in {"validée", "retirée"}:
                erreurs.append(f"{nom} : exigence {req} au statut « {exigences[req].statut} »")
    for fichier in a_couvrir:
        if not any(fnmatch.fnmatch(fichier, motif) for motif in autorises):
            erreurs.append(f"{fichier} modifié hors du plan")
    return erreurs


def fichiers_depuis_git(diff: str, nouveaux: str) -> list[str]:
    """REQ-USINE-004 : chemins modifiés = sortie de « git diff --name-only » + nouveaux fichiers."""
    return sorted(
        {ligne.strip() for ligne in (diff + "\n" + nouveaux).splitlines() if ligne.strip()}
    )


def _git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout


def modifies_depuis(revision: str) -> list[str]:
    """REQ-USINE-004 : chemins modifiés depuis la base commune avec la révision (usine, local)."""
    base = _git("merge-base", revision, "HEAD").strip()
    return fichiers_depuis_git(
        _git("diff", "--name-only", "--diff-filter=ACMR", base),
        _git("ls-files", "--others", "--exclude-standard"),
    )


def main() -> int:
    if sys.argv[1:2] == ["--base"]:
        modifies = modifies_depuis(sys.argv[2])
        base = None
    else:
        modifies = [
            ligne.strip() for ligne in Path(sys.argv[1]).read_text().splitlines() if ligne.strip()
        ]
        base = sys.argv[2] if len(sys.argv) > 2 else None
    plans = {}
    for chemin in modifies:
        if chemin.startswith("plans/") and chemin.endswith(".json") and (ROOT / chemin).exists():
            plans[chemin] = json.loads((ROOT / chemin).read_text(encoding="utf-8"))
    erreurs = verifier(modifies, plans, charger_dossier(), bool(base) and amorcage(base))
    if erreurs:
        print("Périmètre en échec :")
        for erreur in erreurs:
            print(f"  - {erreur}")
        return 1
    print("Périmètre OK.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
