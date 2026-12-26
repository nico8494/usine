import pytest
from check_approbation import verifier

FISCAL = ["src/exemple/calcul/somme.py", "tests/test_tva.py"]
SHA = "abc123"


def revue(etat, commit=SHA, login="nico8494"):
    return {"user": {"login": login}, "state": etat, "commit_id": commit}


@pytest.mark.req("REQ-USINE-007")
def test_pr_non_sensible_acceptee():
    assert verifier(["src/exemple/main.py"], "claude[bot]", [], SHA) is None


@pytest.mark.req("REQ-USINE-007")
def test_pr_de_nicolas_acceptee():
    assert verifier(FISCAL, "nico8494", [], SHA) is None


@pytest.mark.req("REQ-USINE-007")
def test_pr_sensible_sans_approbation_bloquee():
    assert verifier(FISCAL, "claude[bot]", [], SHA) is not None
    assert verifier(FISCAL, "claude[bot]", [revue("APPROVED", login="autre")], SHA) is not None


@pytest.mark.req("REQ-USINE-007")
@pytest.mark.parametrize("etat", ["CHANGES_REQUESTED", "DISMISSED"])
def test_derniere_revue_negative_bloque(etat):
    revues = [revue("APPROVED"), revue(etat)]
    assert verifier(FISCAL, "claude[bot]", revues, SHA) is not None


@pytest.mark.req("REQ-USINE-007")
def test_approbation_sur_ancien_commit_bloquee():
    assert verifier(FISCAL, "claude[bot]", [revue("APPROVED", commit="ancien")], SHA) is not None


CONTENUS = {
    "ancien": [("src/exemple/calcul/somme.py", "added", "b1")],
    "maj-main": [("src/exemple/calcul/somme.py", "added", "b1")],
    "modifie": [("src/exemple/calcul/somme.py", "added", "b2")],
}


@pytest.mark.req("REQ-USINE-007")
def test_approbation_ancienne_contenu_modifie_bloquee():
    revues = [revue("APPROVED", commit="ancien")]
    assert verifier(FISCAL, "claude[bot]", revues, "modifie", CONTENUS.get) is not None


@pytest.mark.req("REQ-USINE-007")
def test_approbation_ancienne_simple_mise_a_jour_avec_main_acceptee():
    revues = [revue("APPROVED", commit="ancien")]
    assert verifier(FISCAL, "claude[bot]", revues, "maj-main", CONTENUS.get) is None


@pytest.mark.req("REQ-USINE-007")
def test_approbation_sur_dernier_commit_acceptee():
    revues = [revue("CHANGES_REQUESTED", commit="ancien"), revue("COMMENTED"), revue("APPROVED")]
    assert verifier(FISCAL, "claude[bot]", revues, SHA) is None
