"""Format des specs (REQ-USINE-001), normes (REQ-USINE-008) et niveaux (REQ-USINE-009)."""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from specs_lib import (  # noqa: E402
    NIVEAUX,
    REQ_ID,
    ROOT,
    STATUTS,
    ZONES_NORMEES,
    Specs,
    charger_dossier,
)


def verifier(specs: Specs, racine: Path = ROOT) -> list[str]:
    erreurs = []
    for module_id, module in specs.modules.items():
        if not (racine / "specs" / module_id / "module.md").is_file():
            erreurs.append(f"Module « {module_id} » : specs/{module_id}/module.md manquant")
        if not module.get("prefixe"):
            erreurs.append(f"Module « {module_id} » : préfixe manquant dans architecture.yaml")

    vus: dict[str, str] = {}
    for exigence in specs.exigences:
        module = specs.modules.get(exigence.module)
        if module is None:
            erreurs.append(f"{exigence.fichier} : module « {exigence.module} » non déclaré")
        elif exigence.prefixe != str(module.get("prefixe")):
            erreurs.append(
                f"{exigence.id} ({exigence.fichier}) : préfixe attendu « {module.get('prefixe')} »"
            )
        if exigence.id in vus:
            erreurs.append(
                f"{exigence.id} déclarée deux fois : {vus[exigence.id]}, {exigence.fichier}"
            )
        vus[exigence.id] = exigence.fichier
        if exigence.statut not in STATUTS:
            erreurs.append(f"{exigence.id} : statut « {exigence.statut} » invalide")
        if exigence.statut == "validée" and not exigence.a_criteres:
            erreurs.append(f"{exigence.id} : validée sans critères d'acceptation")

    erreurs.extend(verifier_normes(specs))
    erreurs.extend(verifier_niveaux(specs))

    for nom, contrat in specs.contrats.items():
        for module_id in [contrat.get("produit_par"), *(contrat.get("consomme_par") or [])]:
            if module_id not in specs.modules:
                erreurs.append(f"Contrat « {nom} » : module « {module_id} » non déclaré")
    return erreurs


def verifier_normes(specs: Specs) -> list[str]:
    """REQ-USINE-008 : référentiel complet, normes citées existantes, couverture totale."""
    erreurs = []
    normes = {}
    for norme in specs.normes:
        if norme.id in normes:
            erreurs.append(f"{norme.id} déclarée deux fois dans le référentiel")
        normes[norme.id] = norme
        if norme.statut not in {"validée", "retirée"}:
            erreurs.append(f"{norme.id} : statut « {norme.statut} » invalide")
        if not norme.source:
            erreurs.append(f"{norme.id} : source manquante")

    citees: set[str] = set()
    for exigence in specs.exigences:
        if exigence.statut != "validée":
            continue
        for ref in exigence.normes:
            if ref not in normes:
                erreurs.append(f"{exigence.id} : norme {ref} inexistante")
            elif normes[ref].statut != "validée":
                erreurs.append(f"{exigence.id} : norme {ref} au statut « {normes[ref].statut} »")
            citees.add(ref)
        zone = (specs.modules.get(exigence.module) or {}).get("sensible")
        if zone in ZONES_NORMEES and not exigence.normes:
            erreurs.append(f"{exigence.id} : zone sensible « {zone} » sans ligne « Normes »")

    for norme in normes.values():
        if norme.statut == "validée" and norme.id not in citees and not norme.hors_perimetre:
            erreurs.append(
                f"{norme.id} : appliquée par aucune exigence validée et sans « Hors périmètre »"
            )
    return erreurs


def verifier_niveaux(specs: Specs) -> list[str]:
    """REQ-USINE-009 : niveaux connus, dépendances descendantes, interface adossée au métier."""
    erreurs = []
    for module_id in specs.modules:
        if specs.niveau_module(module_id) not in NIVEAUX:
            erreurs.append(
                f"Module « {module_id} » : niveau « {specs.niveau_module(module_id)} » inconnu"
            )
    par_id = specs.par_id()
    for exigence in specs.exigences:
        if exigence.statut == "retirée":
            continue
        niveau = specs.niveau(exigence)
        if niveau not in NIVEAUX:
            erreurs.append(f"{exigence.id} : niveau « {niveau} » inconnu")
            continue
        for ref in exigence.references:
            cible = par_id.get(ref)
            if cible is None or specs.niveau(cible) not in NIVEAUX:
                continue
            if NIVEAUX[specs.niveau(cible)] > NIVEAUX[niveau]:
                erreurs.append(
                    f"{exigence.id} (niveau {niveau}) cite {ref} (niveau {specs.niveau(cible)})"
                )
        if niveau == "interface" and exigence.statut == "validée":
            sources = [par_id[r] for r in exigence.donnees if r in par_id]
            if not any(specs.niveau(s) != "interface" for s in sources):
                erreurs.append(
                    f"{exigence.id} : interface sans ligne « Données » citant une exigence métier"
                )
    textes_fondation = [(n.id, n.texte) for n in specs.normes] + list(specs.invariants.items())
    for element, texte in textes_fondation:
        for ref in sorted(set(re.findall(REQ_ID, texte))):
            cible = par_id.get(ref)
            if cible is not None and specs.niveau(cible) != "fondation":
                erreurs.append(f"{element} (fondation) cite {ref} (niveau {specs.niveau(cible)})")
    for inv_id, texte in specs.invariants.items():
        if "**Statut** : validée" not in texte and "**Statut** : retirée" not in texte:
            erreurs.append(f"{inv_id} : statut manquant ou invalide")
    return erreurs


def main() -> int:
    specs = charger_dossier()
    erreurs = verifier(specs)
    if erreurs:
        print("Specs en échec :")
        for erreur in erreurs:
            print(f"  - {erreur}")
        return 1
    validees = sum(e.statut == "validée" for e in specs.exigences)
    print(
        f"Specs OK : {len(specs.modules)} modules, {len(specs.exigences)} exigences "
        f"dont {validees} validées ; {len(specs.normes)} normes au référentiel."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
