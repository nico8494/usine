"""Contrôle des zones sensibles d'une PR.

Une PR qui modifie une zone sensible doit porter le label correspondant. Le label signale à
la revue humaine qu'une spec validée et un test chiffré sont exigés avant le merge.

Usage : check_sensitive_paths.py <fichier des chemins modifiés> <labels séparés par des virgules>
"""

import fnmatch
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from delivery import ZONES_FIXES, charger  # noqa: E402


def zones() -> dict[str, list[str]]:
    """Zones sensibles de la spec Delivery de l'application, plus harness et delivery (fixes).

    Sans profil (premier branchement d'une application, base antérieure à son profil) : zones
    fixes seulement ; la PR qui crée le profil touche le harness, donc reste sensible.
    """
    try:
        return charger().toutes_les_zones()
    except FileNotFoundError:
        return {f"sensible:{nom}": list(chemins) for nom, chemins in ZONES_FIXES.items()}


def _dans(chemin: str, motif: str) -> bool:
    if motif.endswith("/"):
        return chemin.startswith(motif)
    return chemin == motif or fnmatch.fnmatch(chemin, motif)


def required_labels(
    changed_paths: list[str], carte: dict[str, list[str]] | None = None
) -> dict[str, list[str]]:
    carte = zones() if carte is None else carte
    required: dict[str, list[str]] = {}
    for path in changed_paths:
        for label, patterns in carte.items():
            if any(_dans(path, pattern) for pattern in patterns):
                required.setdefault(label, []).append(path)
    return required


def main() -> int:
    changed = [line.strip() for line in Path(sys.argv[1]).read_text().splitlines() if line.strip()]
    labels = {label.strip() for label in sys.argv[2].split(",") if label.strip()}

    required = required_labels(changed)
    missing = {label: paths for label, paths in required.items() if label not in labels}
    if missing:
        print("Zones sensibles modifiées sans le label requis :")
        for label, paths in sorted(missing.items()):
            print(f"  - {label} : {', '.join(paths)}")
        return 1
    if required:
        print(
            f"Zones sensibles signalées : {', '.join(sorted(required))}. Revue renforcée requise."
        )
    else:
        print("Aucune zone sensible modifiée.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
