"""Titre d'une PR SPEC et niveau des fichiers modifiés (REQ-USINE-016)."""

import pytest
from check_titre import niveau_annonce, niveaux_des_fichiers, verifier

MODULES = {"calcul": {"niveau": "metier"}, "interface": {"niveau": "interface"}}


@pytest.mark.req("REQ-USINE-016")
def test_niveau_lu_dans_le_titre():
    assert niveau_annonce("PR SPEC-Métier : arrondi par taux") == "Métier"
    assert niveau_annonce("PR SPEC-Metier : arrondi par taux") == "Métier"
    assert niveau_annonce("PR SPEC-Delivery : branchement v1 [usine:skip]") == "Delivery"
    for titre in ("PR Spec : arrondi", "PR SPEC-Ecran : x", "PR SPEC-Interface:x", "Correctif"):
        assert niveau_annonce(titre) is None


@pytest.mark.req("REQ-USINE-016")
def test_niveau_des_fichiers():
    def niveaux(*fichiers, fondation=False):
        return niveaux_des_fichiers(list(fichiers), MODULES, fondation)

    assert niveaux("specs/interface/REQ-IHM.md", "plans/x.json") == {"Interface"}
    assert niveaux("specs/calcul/REQ-CALC.md", "docs/architecture.md") == {"Métier"}
    assert niveaux("specs/architecture.yaml") == {"Métier"}
    assert niveaux("specs/referentiel/NORMES.md") == {"Fondation"}
    assert niveaux("specs/calcul/REQ-CALC.md", fondation=True) == {"Fondation", "Métier"}
    assert niveaux("specs/delivery.yaml", ".github/workflows/ci.yml", "CLAUDE.md") == {"Delivery"}
    assert niveaux("scripts/assets.py", "pyproject.toml", "Dockerfile") == {"Delivery"}
    assert niveaux("src/exemple/calcul/x.py", "tests/test_x.py") == set()


@pytest.mark.req("REQ-USINE-016")
def test_titre_et_niveau_concordent():
    assert verifier("PR SPEC-Interface : badge", "nico8494", {"Interface"}) == []
    assert verifier("PR SPEC-Fondation : NORM-033", "nico8494", {"Fondation", "Métier"}) == []
    assert verifier("PR SPEC-Delivery : v1", "nico8494", {"Delivery"}) == []
    assert verifier("PR SPEC-Métier : rien", "nico8494", set()) == []
    (erreur,) = verifier("PR SPEC-Interface : badge", "nico8494", {"Métier"})
    assert erreur == "Titre « PR SPEC-Interface » pour des fichiers de niveau Métier"
    (erreur,) = verifier("PR SPEC-Métier : lot", "nico8494", {"Métier", "Interface"})
    assert erreur.startswith("Un seul niveau par PR SPEC")
    assert verifier("PR SPEC-Delivery : x", "nico8494", {"Delivery", "Métier"}) != []
    assert verifier("PR Spec : ancien titre", "nico8494", {"Métier"})[0].startswith(
        "Titre invalide"
    )


@pytest.mark.req("REQ-USINE-016")
def test_les_pr_de_l_usine_ne_sont_pas_controlees():
    assert verifier("REQ-IHM-003 : pastilles", "claude[bot]", {"Interface", "Métier"}) == []


@pytest.mark.req("REQ-USINE-016")
def test_amorcage_tous_niveaux_sous_spec_delivery():
    niveaux = {"Delivery", "Fondation", "Métier", "Interface"}
    assert verifier("PR SPEC-Delivery : amorçage", "nico8494", niveaux, True) == []
    (erreur,) = verifier("PR SPEC-Métier : amorçage", "nico8494", niveaux, True)
    assert erreur.startswith("Amorçage")
