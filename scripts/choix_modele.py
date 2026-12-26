"""Choix du modèle de l'agent implémenteur (REQ-USINE-013).

Usage :
  choix_modele.py <impact.json>                         implémentation après merge d'une spec
  choix_modele.py --correction "<titre>" "<labels>"     correction d'une PR de l'usine
  choix_modele.py --lot <auto|metier|interface> <impact.json>
      écrit l'impact du lot sur la sortie (lot « auto » : « metier » si l'impact mêle des
      exigences d'interface et d'autres modules, sinon l'impact entier)
  choix_modele.py --relecture "<titre>" "<labels>" < fichiers modifiés (un par ligne)
  choix_modele.py --directe "<REQ-…,REQ-…>"
      écrit l'impact d'une correction directe (écart du code à des exigences validées, sans
      PR SPEC) : les exigences citées, leurs modules, chemins, tests et zones sensibles

Principe (décision de Nicolas du 20/12/2026) : tout ce que Sonnet peut prendre passe sur
Sonnet. Sonnet pour une PR qui ne touche que des exigences d'interface, sans zone sensible ni
fondation (implémentation, correction directe, correction d'une PR, relecture) ; Opus pour le
métier, les zones sensibles, la fondation, l'expert métier, et en cas de doute.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

OPUS = "claude-opus-5-5"
SONNET = "claude-sonnet-5-5"
PREFIXES_SENSIBLES = ("sensible:", "fondation:")

sys.path.insert(0, str(Path(__file__).resolve().parent))

from delivery import charger as _charger_profil  # noqa: E402

# Toujours admis dans une PR d'interface, quelle que soit l'application.
CHEMINS_COMMUNS_INTERFACE = ("plans/", "docs/architecture.md")


def _profil():
    try:
        return _charger_profil()
    except FileNotFoundError:
        return None


def prefixe_interface() -> str:
    """Préfixe des exigences d'écran, lu dans la spec Delivery (REQ-IHM par défaut)."""
    profil = _profil()
    return (profil.prefixe_interface if profil else "REQ-IHM") + "-"


def chemins_interface() -> tuple[str, ...]:
    profil = _profil()
    return (profil.chemins_interface if profil else ()) + CHEMINS_COMMUNS_INTERFACE


def est_interface(exigence: dict) -> bool:
    return str(exigence.get("id", "")).startswith(prefixe_interface())


def choisir_implementation(impact: dict) -> str:
    """REQ-USINE-013 : modèle pour une implémentation, d'après l'impact calculé."""
    exigences = impact.get("exigences") or []
    if not exigences or impact.get("sensibles"):
        return OPUS
    if all(est_interface(e) for e in exigences):
        return SONNET
    return OPUS


def choisir_correction(titre: str, labels: list[str]) -> str:
    """REQ-USINE-013 : modèle pour la correction d'une PR, d'après son titre et ses labels."""
    if any(label.startswith(PREFIXES_SENSIBLES) for label in labels):
        return OPUS
    ids = re.findall(r"REQ-[A-Z0-9]+-\d{3}", titre)
    if ids and all(i.startswith(prefixe_interface()) for i in ids):
        return SONNET
    return OPUS


def choisir_relecture(titre: str, labels: list[str], fichiers: list[str]) -> str:
    """REQ-USINE-013 : modèle du relecteur : Sonnet seulement pour une PR d'interface (titre,
    labels et fichiers modifiés), Opus sinon."""
    if any(not f.startswith(chemins_interface()) for f in fichiers if f.strip()):
        return OPUS
    return choisir_correction(titre, labels)


def lot_auto(impact: dict) -> str:
    """REQ-USINE-013 : « metier » si l'impact mêle interface et autres modules, sinon « tout »."""
    modules = {est_interface(e) for e in impact.get("exigences") or []}
    return "metier" if modules == {True, False} else "tout"


def filtrer_lot(impact: dict, lot: str) -> dict:
    """REQ-USINE-013 : impact réduit aux exigences du lot, avec le lot et la suite à lancer."""
    if lot == "auto":
        lot = lot_auto(impact)
    exigences = impact.get("exigences") or []
    if lot == "metier":
        garder = [e for e in exigences if not est_interface(e)]
    elif lot == "interface":
        garder = [e for e in exigences if est_interface(e)]
    else:
        garder = list(exigences)
    reste = [e for e in exigences if e not in garder]
    return {
        **impact,
        "exigences": garder,
        "a_implementer": bool(impact.get("a_implementer")) and bool(garder),
        # Les zones sensibles (schéma, fiscal, infra) relèvent du lot métier ; le contrôle
        # sensitive-paths de la CI vérifie de toute façon les chemins réellement modifiés.
        "sensibles": [] if lot == "interface" else impact.get("sensibles") or [],
        "lot": lot,
        "suite": "interface" if lot == "metier" and reste else "",
    }


def impact_direct(specs, ids: list[str], racine: Path | None = None) -> dict:
    """REQ-USINE-013 : impact d'une correction directe, sans changement de spec.

    Les exigences citées doivent exister et être validées ; sinon, rien à implémenter (une
    règle nouvelle passe par une PR SPEC)."""
    from impact import references
    from specs_lib import ROOT

    racine = racine or ROOT
    par_id = specs.par_id()
    ids = [i.strip().upper() for i in ids if i.strip()]
    inconnues = [i for i in ids if i not in par_id or par_id[i].statut != "validée"]
    exigences = [
        {
            "id": i,
            "module": par_id[i].module,
            "statut": par_id[i].statut,
            "changement": "correction directe",
        }
        for i in ids
        if i not in inconnues
    ]
    modules = sorted({e["module"] for e in exigences})
    connues = {e["id"] for e in exigences}
    tests = references("tests", connues, racine)
    code = references("src", connues, racine)
    return {
        "a_implementer": bool(exigences) and not inconnues,
        "exigences": exigences,
        "inconnues": inconnues,
        "contrats_modifies": [],
        "modules": modules,
        "chemins_modules": sorted(
            {c for m in modules for c in (specs.modules.get(m, {}).get("code") or [])}
        ),
        "tests": sorted({f for fichiers in tests.values() for f in fichiers}),
        "code": sorted({f for fichiers in code.values() for f in fichiers}),
        "sensibles": sorted(
            {
                str(specs.modules[m].get("sensible"))
                for m in modules
                if m in specs.modules and specs.modules[m].get("sensible")
            }
        ),
        "lot": "directe",
        "suite": "",
    }


def main(argv: list[str]) -> int:
    if argv[:1] == ["--lot"]:
        impact = json.loads(Path(argv[2]).read_text(encoding="utf-8"))
        print(json.dumps(filtrer_lot(impact, argv[1]), ensure_ascii=False, indent=2))
    elif argv[:1] == ["--relecture"]:
        titre = argv[1] if len(argv) > 1 else ""
        labels = [x for x in (argv[2] if len(argv) > 2 else "").split(",") if x]
        print(choisir_relecture(titre, labels, sys.stdin.read().splitlines()))
    elif argv[:1] == ["--directe"]:
        from specs_lib import charger_dossier

        ids = (argv[1] if len(argv) > 1 else "").replace(" ", ",").split(",")
        print(json.dumps(impact_direct(charger_dossier(), ids), ensure_ascii=False, indent=2))
    elif argv[:1] == ["--correction"]:
        titre = argv[1] if len(argv) > 1 else ""
        labels = [x for x in (argv[2] if len(argv) > 2 else "").split(",") if x]
        print(choisir_correction(titre, labels))
    else:
        print(choisir_implementation(json.loads(Path(argv[0]).read_text(encoding="utf-8"))))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
