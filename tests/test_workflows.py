"""Workflows réutilisables de l'usine et modèles d'appel des applications (REQ-USINE-015)."""

from pathlib import Path

import pytest
import yaml

RACINE = Path(__file__).resolve().parent.parent
REUTILISABLES = sorted(
    p for p in (RACINE / ".github" / "workflows").glob("*.yml") if p.name != "ci-usine.yml"
)
MODELES = RACINE / "modeles" / "application" / ".github" / "workflows"


def _charger(chemin: Path) -> dict:
    donnees = yaml.safe_load(chemin.read_text(encoding="utf-8"))
    # PyYAML lit la clé « on » comme le booléen True.
    donnees["on"] = donnees.pop(True, donnees.get("on"))
    return donnees


@pytest.mark.req("REQ-USINE-015")
def test_chaque_workflow_de_l_usine_est_reutilisable_et_versionne():
    assert {p.name for p in REUTILISABLES} == {
        "approbation.yml",
        "controles.yml",
        "usine-expertise.yml",
        "usine-implemente.yml",
        "usine-relit.yml",
        "usine-suite.yml",
    }
    for chemin in REUTILISABLES:
        appel = _charger(chemin)["on"]["workflow_call"]
        assert appel["inputs"]["version"]["default"] == "v1", chemin.name
        texte = chemin.read_text(encoding="utf-8")
        assert "nexio" not in texte.lower(), chemin.name
        assert "python scripts/" not in texte, chemin.name


@pytest.mark.req("REQ-USINE-015")
def test_chaque_modele_appelle_l_usine_dans_une_version_fixee():
    for chemin in REUTILISABLES:
        modele = _charger(MODELES / chemin.name)
        (job,) = modele["jobs"].values()
        assert job["uses"] == f"nico8494/usine/.github/workflows/{chemin.name}@v1"
        assert job["with"]["version"] == "v1"
        assert job["secrets"] == "inherit"


@pytest.mark.req("REQ-USINE-015")
def test_cible_de_l_impact_fixee_au_merge():
    """Correctif du 26/12/2026 : un lancement en file ne recode pas une spec « [usine:skip] »."""
    texte = (RACINE / ".github/workflows/usine-implemente.yml").read_text(encoding="utf-8")
    assert '-f cible="$CIBLE"' in texte
    assert "CIBLE: ${{ github.sha }}" in texte


@pytest.mark.req("REQ-USINE-015")
def test_profil_d_usine_jamais_relu_par_l_expert():
    chemins = _charger(MODELES / "usine-expertise.yml")["on"]["pull_request"]["paths"]
    assert "!specs/profil-usine.yaml" in chemins
    assert "!specs/interface/**" in chemins


@pytest.mark.req("REQ-USINE-015")
def test_chaque_modele_ne_passe_que_des_entrees_declarees_par_l_usine():
    for chemin in REUTILISABLES:
        declarees = set(_charger(chemin)["on"]["workflow_call"]["inputs"])
        (job,) = _charger(MODELES / chemin.name)["jobs"].values()
        assert set(job.get("with") or {}) <= declarees, chemin.name
