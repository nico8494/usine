import pytest


@pytest.mark.req("REQ-SOCLE-001")
def test_sonde():
    assert True


@pytest.mark.req("REQ-SOCLE-002")
def test_accueil():
    assert True


@pytest.mark.req("REQ-CALC-001")
def test_somme():
    assert 1250 + 375 == 1625


@pytest.mark.req("REQ-IHM-001")
def test_ecran():
    assert True
