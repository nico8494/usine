"""Garde de destruction d'un plan OpenTofu (REQ-INFRA-004).

Usage : check_plan.py <plan.json> [--autoriser-destruction]
plan.json : sortie de `tofu show -json plan.out`.

Un plan qui supprime ou remplace une ressource est refusé, sauf autorisation explicite
(lancement manuel du déploiement, après le « oui » de Nicolas). Le résumé du plan est
écrit dans le résumé de l'exécution GitHub quand GITHUB_STEP_SUMMARY est défini.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path


def analyser(plan: dict) -> dict[str, list[str]]:
    resume: dict[str, list[str]] = {"création": [], "modification": [], "destruction": []}
    for changement in plan.get("resource_changes") or []:
        actions = set((changement.get("change") or {}).get("actions") or [])
        adresse = changement.get("address", "?")
        if "delete" in actions:
            libelle = "remplacement" if "create" in actions else "suppression"
            resume["destruction"].append(f"{adresse} ({libelle})")
        elif "create" in actions:
            resume["création"].append(adresse)
        elif "update" in actions:
            resume["modification"].append(adresse)
    return resume


def rapport(resume: dict[str, list[str]]) -> str:
    lignes = ["## Plan OpenTofu", ""]
    for nature, adresses in resume.items():
        lignes.append(f"- **{nature}** : {len(adresses)}")
        lignes.extend(f"  - `{a}`" for a in adresses)
    return "\n".join(lignes) + "\n"


def decider(resume: dict[str, list[str]], destruction_autorisee: bool) -> str | None:
    if resume["destruction"] and not destruction_autorisee:
        return (
            "Le plan supprime ou remplace des ressources : application refusée. "
            "Relancer le déploiement manuellement avec autoriser_destruction, "
            "après accord de Nicolas."
        )
    return None


def main() -> int:
    plan = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    resume = analyser(plan)
    texte = rapport(resume)
    print(texte)
    sommaire = os.environ.get("GITHUB_STEP_SUMMARY")
    if sommaire:
        with open(sommaire, "a", encoding="utf-8") as fichier:
            fichier.write(texte)
    motif = decider(resume, "--autoriser-destruction" in sys.argv)
    if motif:
        print(motif)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
