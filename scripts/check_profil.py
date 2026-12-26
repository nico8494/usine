"""Révision du profil d'usine (REQ-USINE-014).

Le profil (`specs/profil-usine.yaml`) porte les garde-fous de l'application : il doit rester
valide, et toute modification exige le label `profil:revision` (posé par la console après le
« oui » explicite de Nicolas) et une nouvelle ligne d'historique datée.

Usage : check_profil.py <sha de base> <labels séparés par des virgules>
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from profil import FICHIER_PROFIL, LABEL_REVISION, lire, racine_app  # noqa: E402


def verifier(avant: str | None, apres: str | None, labels: set[str]) -> list[str]:
    """REQ-USINE-014 : erreurs bloquantes pour une PR qui touche le profil d'usine."""
    if apres is None:
        return [f"{FICHIER_PROFIL} absent : l'application doit déclarer son profil d'usine"]
    try:
        profil = lire(apres)
    except ValueError as erreur:
        return [str(erreur)]
    if avant is None or avant.strip() == apres.strip():
        return []
    erreurs = []
    if LABEL_REVISION not in labels:
        erreurs.append(f"Profil d'usine modifié sans le label « {LABEL_REVISION} »")
    try:
        ancien = lire(avant).historique
    except ValueError:
        ancien = []
    if not [h for h in profil.historique if h not in ancien]:
        erreurs.append("Profil d'usine modifié sans nouvelle ligne d'historique datée")
    return erreurs


def _version(sha: str) -> str | None:
    sortie = subprocess.run(
        ["git", "show", f"{sha}:{FICHIER_PROFIL}"],
        cwd=racine_app(),
        capture_output=True,
        text=True,
    )
    return sortie.stdout if sortie.returncode == 0 else None


def main(argv: list[str]) -> int:
    base = argv[1] if len(argv) > 1 else "origin/main"
    labels = {x.strip() for x in (argv[2] if len(argv) > 2 else "").split(",") if x.strip()}
    chemin = racine_app() / FICHIER_PROFIL
    apres = chemin.read_text(encoding="utf-8") if chemin.is_file() else None
    erreurs = verifier(_version(base), apres, labels)
    for erreur in erreurs:
        print(erreur)
    if not erreurs:
        print("Profil d'usine OK.")
    return 1 if erreurs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
