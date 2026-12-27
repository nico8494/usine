"""Retest des applications utilisatrices avant de publier un building block (REQ-USINE-018).

Pour chaque application du registre qui utilise un building block, lance son workflow `CI`
(`controles.yml`) sur `main` avec le commit candidat des building blocks, attend sa fin et
rend un échec si une application échoue : l'étiquette v1 ne bouge alors pas.

Usage : retester.py <sha candidat>   (jeton GH_TOKEN : actions en écriture sur les applications)
"""

from __future__ import annotations

import json
import subprocess
import sys
import time
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from registre import Application, charger, consommateurs  # noqa: E402

WORKFLOW = "controles.yml"
ATTENTE_MAX = 45 * 60
PAS = 20


def _gh(*args: str) -> str:
    return subprocess.run(["gh", *args], check=True, capture_output=True, text=True).stdout


def retester(
    applications: list[Application],
    sha: str,
    gh: Callable[..., str] = _gh,
    dormir: Callable[[float], None] = time.sleep,
    maintenant: Callable[[], datetime] = lambda: datetime.now(UTC),
) -> list[str]:
    """REQ-USINE-018 : échecs du retest ; liste vide si toutes les applications sont vertes."""
    echecs = []
    for application in consommateurs(applications):
        depuis = maintenant()
        try:
            gh(
                "workflow",
                "run",
                WORKFLOW,
                "-R",
                application.depot,
                "--ref",
                "main",
                "-f",
                f"building_blocks_ref={sha}",
            )
        except subprocess.CalledProcessError:
            echecs.append(
                f"{application.nom} : lancement impossible (jeton USINE_APPS_TOKEN, ou modèle "
                "controles.yml de l'application sans l'entrée building_blocks_ref)"
            )
            continue
        conclusion, attendu = None, 0
        while conclusion is None and attendu <= ATTENTE_MAX:
            dormir(PAS)
            attendu += PAS
            runs = json.loads(
                gh(
                    "run",
                    "list",
                    "-R",
                    application.depot,
                    "--workflow",
                    WORKFLOW,
                    "--event",
                    "workflow_dispatch",
                    "--limit",
                    "5",
                    "--json",
                    "createdAt,status,conclusion",
                )
            )
            for run in runs:
                cree = datetime.fromisoformat(run["createdAt"].replace("Z", "+00:00"))
                if cree >= depuis.replace(microsecond=0) and run["status"] == "completed":
                    conclusion = run["conclusion"]
                    break
        if conclusion != "success":
            echecs.append(f"{application.nom} : CI {conclusion or 'sans réponse après 45 min'}")
    return echecs


def main(argv: list[str]) -> int:
    echecs = retester(charger(), argv[1])
    for echec in echecs:
        print(f"- {echec}")
    if echecs:
        print("Retest des applications utilisatrices en échec : v1 n'est pas déplacée.")
        return 1
    print("Applications utilisatrices vertes (ou aucune) : publication autorisée.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
