"""Révision de la spec Delivery (REQ-USINE-014).

Le profil (`specs/delivery.yaml`) porte les garde-fous de l'application : il doit rester
valide, et toute modification exige le label `delivery:revision` (posé par la console après le
« oui » explicite de Nicolas) et une nouvelle ligne d'historique datée.

Usage : check_delivery.py <sha de base> <labels séparés par des virgules>
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from delivery import (  # noqa: E402
    FICHIER_ANCIEN,
    FICHIER_DELIVERY,
    LABEL_REVISION,
    lire,
    racine_app,
)


def verifier(avant: str | None, apres: str | None, labels: set[str]) -> list[str]:
    """REQ-USINE-014 : erreurs bloquantes pour une PR qui touche la spec Delivery."""
    if apres is None:
        return [f"{FICHIER_DELIVERY} absent : l'application doit déclarer sa spec Delivery"]
    try:
        profil = lire(apres)
    except ValueError as erreur:
        return [str(erreur)]
    if avant is None or avant.strip() == apres.strip():
        return []
    erreurs = []
    if LABEL_REVISION not in labels:
        erreurs.append(f"Spec Delivery modifiée sans le label « {LABEL_REVISION} »")
    try:
        ancien = lire(avant).historique
    except ValueError:
        ancien = []
    if not [h for h in profil.historique if h not in ancien]:
        erreurs.append("Spec Delivery modifiée sans nouvelle ligne d'historique datée")
    return erreurs


def _version(sha: str) -> str | None:
    for fichier in (FICHIER_DELIVERY, FICHIER_ANCIEN):
        sortie = subprocess.run(
            ["git", "show", f"{sha}:{fichier}"],
            cwd=racine_app(),
            capture_output=True,
            text=True,
        )
        if sortie.returncode == 0:
            return sortie.stdout
    return None


def main(argv: list[str]) -> int:
    base = argv[1] if len(argv) > 1 else "origin/main"
    labels = {x.strip() for x in (argv[2] if len(argv) > 2 else "").split(",") if x.strip()}
    chemin = racine_app() / FICHIER_DELIVERY
    if not chemin.is_file():
        chemin = racine_app() / FICHIER_ANCIEN
    apres = chemin.read_text(encoding="utf-8") if chemin.is_file() else None
    erreurs = verifier(_version(base), apres, labels)
    for erreur in erreurs:
        print(erreur)
    if not erreurs:
        print("Spec Delivery OK.")
    return 1 if erreurs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
