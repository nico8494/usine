"""Génère docs/architecture.md depuis specs/architecture.yaml (REQ-USINE-006).

Usage : gen_architecture.py           écrit le fichier
        gen_architecture.py --check   échoue si le fichier n'est pas à jour
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from specs_lib import ROOT, Specs, charger_dossier  # noqa: E402

CIBLE = ROOT / "docs" / "architecture.md"


def _nom_application() -> str:
    from delivery import charger

    try:
        return charger(ROOT).application
    except FileNotFoundError:
        return "l'application"


STYLES = {
    "actif": "fill:#dcfce7,stroke:#16a34a",
    "a_specifier": "fill:#f3f4f6,stroke:#9ca3af,stroke-dasharray: 4 3",
}


def generer(specs: Specs) -> str:
    compte: dict[str, dict[str, int]] = {}
    for e in specs.exigences:
        compte.setdefault(e.module, {}).setdefault(e.statut or "?", 0)
        compte[e.module][e.statut or "?"] += 1

    lignes = ["```mermaid", "flowchart LR"]
    for module_id, module in specs.modules.items():
        validees = compte.get(module_id, {}).get("validée", 0)
        total = sum(compte.get(module_id, {}).values())
        sensible = f"<br/>⚠ {module['sensible']}" if module.get("sensible") else ""
        lignes.append(
            f'  {module_id}["{module["nom"]}<br/>{validees}/{total} exigences validées{sensible}"]'
        )
    for nom, contrat in specs.contrats.items():
        for consommateur in contrat.get("consomme_par") or []:
            lignes.append(f"  {contrat['produit_par']} -->|{nom}| {consommateur}")
    for module_id, module in specs.modules.items():
        style = STYLES.get(module.get("statut", ""), "")
        if style:
            lignes.append(f"  style {module_id} {style}")
    lignes.append("```")

    table = ["| Module | Statut | Zone sensible | Fiche |", "|---|---|---|---|"]
    for module_id, module in specs.modules.items():
        table.append(
            f"| {module['nom']} | {module.get('statut', '')} | {module.get('sensible') or '—'} "
            f"| [module.md](../specs/{module_id}/module.md) |"
        )
    return "\n".join(
        [
            f"# Architecture de {_nom_application()}",
            "",
            "Fichier généré par `scripts/gen_architecture.py` depuis `specs/architecture.yaml`.",
            "Ne pas l'éditer à la main.",
            "",
            *lignes,
            "",
            *table,
            "",
        ]
    )


def main() -> int:
    contenu = generer(charger_dossier())
    if "--check" in sys.argv:
        if not CIBLE.exists() or CIBLE.read_text(encoding="utf-8") != contenu:
            print("docs/architecture.md n'est pas à jour : lancer scripts/gen_architecture.py")
            return 1
        print("Schéma d'architecture à jour.")
        return 0
    CIBLE.parent.mkdir(exist_ok=True)
    CIBLE.write_text(contenu, encoding="utf-8")
    print(f"Écrit : {CIBLE.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
