"""Révision de la spec Delivery (REQ-USINE-014).

Le profil (`specs/delivery.yaml`) porte les garde-fous de l'application : il doit rester
valide, et toute modification exige le label `delivery:revision` (posé par la console après le
« oui » explicite de Nicolas) et une nouvelle ligne d'historique datée.

Usage : check_delivery.py <sha de base> <labels séparés par des virgules>
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from delivery import (  # noqa: E402
    DEPOT_BUILDING_BLOCKS,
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


def verifier_building_blocks(
    utilises: tuple[str, ...], version: str, pyproject: str | None, catalogue: dict | None
) -> list[str]:
    """REQ-USINE-017 : building blocks déclarés présents au catalogue et installés.

    `catalogue` : modules de `specs/architecture.yaml` du dépôt des building blocks, à la
    version déclarée (None s'il n'a pas pu être lu).
    """
    if not utilises:
        return []
    erreurs = []
    if catalogue is None:
        erreurs.append(
            f"building blocks : catalogue de {DEPOT_BUILDING_BLOCKS} introuvable en {version}"
        )
    else:
        for nom in utilises:
            if nom not in catalogue:
                erreurs.append(
                    f"building blocks : « {nom} » absent du catalogue {DEPOT_BUILDING_BLOCKS} "
                    f"en {version}"
                )
    attendu = f"git+https://github.com/{DEPOT_BUILDING_BLOCKS}@{version}"
    if not any(
        attendu in d and d.split("[")[0].split("@")[0].strip() == "building-blocks"
        for d in _dependances(pyproject)
    ):
        erreurs.append(
            f"building blocks : dépendance « building-blocks @ {attendu} » "
            "absente de pyproject.toml"
        )
    return erreurs


def _dependances(pyproject: str | None) -> list[str]:
    """Dépendances déclarées de `pyproject.toml` (les commentaires ne comptent pas)."""
    import tomllib

    try:
        projet = tomllib.loads(pyproject or "").get("project") or {}
    except tomllib.TOMLDecodeError:
        return []
    return [str(d) for d in projet.get("dependencies") or []]


def _catalogue(dossier: Path) -> dict | None:
    fichier = dossier / "specs" / "architecture.yaml"
    if not fichier.is_file():
        return None
    import yaml

    return (yaml.safe_load(fichier.read_text(encoding="utf-8")) or {}).get("modules") or {}


def main(argv: list[str]) -> int:
    base = argv[1] if len(argv) > 1 else "origin/main"
    labels = {x.strip() for x in (argv[2] if len(argv) > 2 else "").split(",") if x.strip()}
    chemin = racine_app() / FICHIER_DELIVERY
    if not chemin.is_file():
        chemin = racine_app() / FICHIER_ANCIEN
    apres = chemin.read_text(encoding="utf-8") if chemin.is_file() else None
    erreurs = verifier(_version(base), apres, labels)
    if apres is not None and not erreurs:
        profil = lire(apres)
        dossier = Path(os.environ.get("USINE_CATALOGUE") or racine_app() / ".building-blocks")
        pyproject = racine_app() / "pyproject.toml"
        erreurs += verifier_building_blocks(
            profil.building_blocks,
            profil.version_building_blocks,
            pyproject.read_text(encoding="utf-8") if pyproject.is_file() else None,
            _catalogue(dossier),
        )
        from registre import charger as registre
        from registre import verifier_declaration

        erreurs += verifier_declaration(profil.depot, profil.building_blocks, registre())
    for erreur in erreurs:
        print(erreur)
    if not erreurs:
        print("Spec Delivery OK.")
    return 1 if erreurs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
