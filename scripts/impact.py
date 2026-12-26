"""Calcul de l'impact d'un changement de specs entre deux révisions (REQ-USINE-003).

Usage : impact.py <révision de base> <révision cible>   (ex. impact.py HEAD~1 HEAD)
Écrit un JSON sur la sortie standard.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import re  # noqa: E402

from specs_lib import REQ_ID, ROOT, Specs, charger  # noqa: E402

_REF = re.compile(REQ_ID)


def specs_a_la_revision(revision: str, racine: Path = ROOT) -> dict[str, str]:
    noms = subprocess.run(
        ["git", "ls-tree", "-r", "--name-only", revision, "--", "specs"],
        cwd=racine,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.split()
    fichiers = {}
    for nom in noms:
        if nom.endswith((".md", ".yaml")):
            fichiers[nom] = subprocess.run(
                ["git", "show", f"{revision}:{nom}"],
                cwd=racine,
                capture_output=True,
                text=True,
                check=True,
            ).stdout
    return fichiers


def references(dossier: str, ids: set[str], racine: Path = ROOT) -> dict[str, list[str]]:
    trouve: dict[str, list[str]] = {}
    base = racine / dossier
    if not base.exists():
        return trouve
    for chemin in sorted(base.rglob("*.py")):
        cites = set(_REF.findall(chemin.read_text(encoding="utf-8"))) & ids
        for req in cites:
            trouve.setdefault(req, []).append(str(chemin.relative_to(racine)))
    return trouve


def comparer(avant: Specs, apres: Specs) -> list[dict]:
    a, b = avant.par_id(), apres.par_id()
    changements = []
    for req in sorted(set(a) | set(b)):
        if req not in a:
            e = b[req]
            changements.append(
                {"id": req, "module": e.module, "statut": e.statut, "changement": "ajoutée"}
            )
        elif req not in b:
            changements.append(
                {"id": req, "module": a[req].module, "statut": None, "changement": "supprimée"}
            )
        elif a[req].empreinte != b[req].empreinte:
            e = b[req]
            nature = (
                "retirée" if e.statut == "retirée" and a[req].statut != "retirée" else "modifiée"
            )
            changements.append(
                {"id": req, "module": e.module, "statut": e.statut, "changement": nature}
            )
    return changements


def contrats_modifies(avant: Specs, apres: Specs) -> list[str]:
    noms = set(avant.contrats) | set(apres.contrats)
    return sorted(n for n in noms if avant.contrats.get(n) != apres.contrats.get(n))


def calculer(avant: Specs, apres: Specs, racine: Path = ROOT) -> dict:
    changements = comparer(avant, apres)
    modules = {c["module"] for c in changements}
    contrats = contrats_modifies(avant, apres)
    for nom in contrats:
        for contrat in (avant.contrats.get(nom) or {}, apres.contrats.get(nom) or {}):
            modules.add(contrat.get("produit_par"))
            modules.update(contrat.get("consomme_par") or [])
    modules.discard(None)

    ids = {c["id"] for c in changements}
    tests = references("tests", ids, racine)
    code = references("src", ids, racine)
    chemins_modules = sorted(
        {chemin for m in modules for chemin in (apres.modules.get(m, {}).get("code") or [])}
    )
    a_implementer = any(
        c["statut"] in {"validée", "retirée"} or c["changement"] == "supprimée" for c in changements
    ) or bool(contrats)
    return {
        "a_implementer": a_implementer,
        "exigences": changements,
        "contrats_modifies": contrats,
        "modules": sorted(modules),
        "chemins_modules": chemins_modules,
        "tests": sorted({f for fichiers in tests.values() for f in fichiers}),
        "code": sorted({f for fichiers in code.values() for f in fichiers}),
        "sensibles": sorted(
            {
                str(apres.modules[m].get("sensible"))
                for m in modules
                if m in apres.modules and apres.modules[m].get("sensible")
            }
        ),
    }


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__, file=sys.stderr)
        return 2
    avant = charger(specs_a_la_revision(sys.argv[1]))
    apres = charger(specs_a_la_revision(sys.argv[2]))
    print(json.dumps(calculer(avant, apres), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
