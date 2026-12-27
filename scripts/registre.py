"""Registre des applications de l'usine et de leurs building blocks (REQ-USINE-018)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml

FICHIER = Path(__file__).resolve().parent.parent / "applications.yaml"


@dataclass(frozen=True)
class Application:
    nom: str
    depot: str
    building_blocks: tuple[str, ...]


def charger(texte: str | None = None) -> list[Application]:
    """REQ-USINE-018 : applications du registre, dans l'ordre du fichier."""
    donnees = yaml.safe_load(texte if texte is not None else FICHIER.read_text("utf-8")) or {}
    return [
        Application(str(a["nom"]), str(a["depot"]), tuple(a.get("building_blocks") or ()))
        for a in donnees.get("applications") or []
    ]


def consommateurs(applications: list[Application]) -> list[Application]:
    """REQ-USINE-018 : applications qui utilisent au moins un building block, à retester."""
    return [a for a in applications if a.building_blocks]


def verifier_declaration(
    depot: str, utilises: tuple[str, ...], applications: list[Application]
) -> list[str]:
    """REQ-USINE-018 : un building block déclaré par l'application figure au registre."""
    if not utilises:
        return []
    inscrite = next((a for a in applications if a.depot == depot), None)
    if inscrite is None:
        return [
            f"registre de l'usine : {depot} absente de applications.yaml de nico8494/usine "
            "(à ajouter par une PR Harness)"
        ]
    manquants = [u for u in utilises if u not in inscrite.building_blocks]
    if manquants:
        return [
            f"registre de l'usine : {', '.join(manquants)} non inscrit(s) pour {depot} dans "
            "applications.yaml de nico8494/usine (à ajouter par une PR Harness)"
        ]
    return []
