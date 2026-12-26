"""Approbation de Nicolas sur les PR sensibles des agents (REQ-USINE-007).

Ne dépend pas de l'interprétation de CODEOWNERS par GitHub : le contrôle lit lui-même
les revues de la PR.

Usage : check_approbation.py <chemins modifiés> <auteur de la PR> <revues.json> <sha de tête>
                             [<sha de la branche de base>]
revues.json : réponse de GET /repos/{owner}/{repo}/pulls/{n}/reviews.

Une approbation posée sur un commit antérieur reste valable si le contenu propre de la PR
(fichiers qu'elle modifie par rapport à sa base, et leur contenu) est identique entre le commit
approuvé et le dernier commit : c'est le cas d'une simple mise à jour avec main.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from check_sensitive_paths import required_labels  # noqa: E402
from delivery import charger as _charger_profil


def _proprietaire() -> str:
    try:
        return _charger_profil().proprietaire
    except FileNotFoundError:
        return "nico8494"


PROPRIETAIRE = _proprietaire()


def verifier(
    modifies: list[str],
    auteur: str,
    revues: list[dict],
    sha_tete: str,
    contenu_pr: Callable[[str], object] | None = None,
) -> str | None:
    """Renvoie le motif de blocage, ou None si la PR peut être mergée (REQ-USINE-007).

    ``contenu_pr(sha)`` renvoie l'empreinte du contenu propre de la PR à ce commit ; une
    approbation antérieure reste valable si cette empreinte n'a pas changé.
    """
    zones = required_labels(modifies)
    if not zones or auteur == PROPRIETAIRE:
        return None
    dernier_etat = None
    for revue in revues:
        if (revue.get("user") or {}).get("login") == PROPRIETAIRE and revue.get("state") in {
            "APPROVED",
            "CHANGES_REQUESTED",
            "DISMISSED",
        }:
            dernier_etat = revue
    if dernier_etat is None or dernier_etat.get("state") != "APPROVED":
        return f"Zones sensibles ({', '.join(sorted(zones))}) : approbation de Nicolas requise."
    approuve = dernier_etat.get("commit_id")
    if approuve != sha_tete:
        if contenu_pr is not None and contenu_pr(approuve) == contenu_pr(sha_tete):
            return None
        return "Approbation de Nicolas antérieure au dernier commit : nouvelle approbation requise."
    return None


def contenu_via_github(base: str) -> Callable[[str], object]:
    """Empreinte du contenu propre de la PR : fichiers modifiés depuis la base commune avec
    ``base`` et empreinte de leur contenu (API compare de GitHub)."""
    depot = os.environ["GITHUB_REPOSITORY"]

    def contenu(sha: str) -> object:
        sortie = subprocess.run(
            [
                "gh",
                "api",
                f"repos/{depot}/compare/{base}...{sha}",
                "--jq",
                "[.files[] | [.filename, .status, .sha]]",
            ],
            capture_output=True,
            text=True,
            check=True,
        ).stdout
        return sorted(tuple(f) for f in json.loads(sortie))

    return contenu


def main() -> int:
    lignes = Path(sys.argv[1]).read_text().splitlines()
    modifies = [ligne.strip() for ligne in lignes if ligne.strip()]
    revues = json.loads(Path(sys.argv[3]).read_text() or "[]")
    contenu = contenu_via_github(sys.argv[5]) if len(sys.argv) > 5 else None
    motif = verifier(modifies, sys.argv[2], revues, sys.argv[4], contenu)
    if motif:
        print(motif)
        return 1
    print("Approbation : rien à exiger, ou approbation de Nicolas valable pour le dernier commit.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
