import pytest
from check_perimeter import fichiers_depuis_git
from choix_modele import (
    OPUS,
    SONNET,
    choisir_correction,
    choisir_implementation,
    choisir_relecture,
    filtrer_lot,
    impact_direct,
)


def _req(i, module):
    return {"id": i, "module": module, "statut": "validée", "changement": "modifiée"}


@pytest.mark.req("REQ-USINE-013")
def test_interface_seule_sans_zone_sensible_donne_sonnet():
    impact = {
        "exigences": [_req("REQ-IHM-901", "interface"), _req("REQ-IHM-902", "interface")],
        "sensibles": [],
    }
    assert choisir_implementation(impact) == SONNET


@pytest.mark.req("REQ-USINE-013")
def test_metier_ou_zone_sensible_donne_opus():
    assert (
        choisir_implementation(
            {
                "exigences": [_req("REQ-IHM-901", "interface"), _req("REQ-VAL-901", "validation")],
                "sensibles": [],
            }
        )
        == OPUS
    )
    assert (
        choisir_implementation(
            {"exigences": [_req("REQ-IHM-901", "interface")], "sensibles": ["fiscal"]}
        )
        == OPUS
    )
    assert choisir_implementation({"exigences": [], "sensibles": []}) == OPUS


@pytest.mark.req("REQ-USINE-013")
def test_correction_selon_titre_et_labels():
    titre = "PR Code : REQ-IHM-901, REQ-IHM-903 — cartes"
    assert choisir_correction(titre, []) == SONNET
    assert choisir_correction(titre, ["sensible:calcul"]) == OPUS
    assert choisir_correction(titre, ["fondation:revision"]) == OPUS
    assert choisir_correction("PR Code : REQ-IHM-901, REQ-AFF-901 — x", []) == OPUS
    assert choisir_correction("PR Code : correctif", []) == OPUS


@pytest.mark.req("REQ-USINE-004")
def test_fichiers_depuis_git_fusionne_diff_et_nouveaux_fichiers():
    diff = "src/a.py\ntests/test_a.py\n"
    nouveaux = "src/b.py\nsrc/a.py\n\n"
    assert fichiers_depuis_git(diff, nouveaux) == ["src/a.py", "src/b.py", "tests/test_a.py"]


@pytest.mark.req("REQ-USINE-013")
def test_impact_mixte_decoupe_en_lot_metier_puis_interface():
    impact = {
        "a_implementer": True,
        "exigences": [
            _req("REQ-AFF-901", "affectation"),
            _req("REQ-IHM-901", "interface"),
            _req("REQ-VAL-901", "validation"),
        ],
        "sensibles": ["fiscal"],
    }
    metier = filtrer_lot(impact, "auto")
    assert metier["lot"] == "metier"
    assert [e["id"] for e in metier["exigences"]] == ["REQ-AFF-901", "REQ-VAL-901"]
    assert metier["suite"] == "interface"
    assert choisir_implementation(metier) == OPUS
    interface = filtrer_lot(impact, "interface")
    assert [e["id"] for e in interface["exigences"]] == ["REQ-IHM-901"]
    assert interface["suite"] == ""
    assert interface["sensibles"] == []
    assert choisir_implementation(interface) == SONNET


@pytest.mark.req("REQ-USINE-013")
def test_impact_d_un_seul_niveau_non_decoupe():
    impact = {
        "a_implementer": True,
        "exigences": [_req("REQ-IHM-901", "interface")],
        "sensibles": [],
    }
    lot = filtrer_lot(impact, "auto")
    assert lot["lot"] == "tout"
    assert lot["suite"] == ""
    assert lot["exigences"] == impact["exigences"]
    vide = filtrer_lot(
        {"a_implementer": True, "exigences": [_req("REQ-AFF-901", "affectation")]}, "interface"
    )
    assert vide["a_implementer"] is False


class _Exigence:
    def __init__(self, module, statut="validée"):
        self.module, self.statut = module, statut


class _Specs:
    modules = {
        "interface": {"code": ["src/exemple/web/"]},
        "affectation": {"code": ["src/exemple/calcul/"], "sensible": "fiscal"},
    }

    def par_id(self):
        return {
            "REQ-IHM-901": _Exigence("interface"),
            "REQ-IHM-902": _Exigence("interface"),
            "REQ-IHM-903": _Exigence("interface", "brouillon"),
            "REQ-AFF-901": _Exigence("affectation"),
        }


@pytest.mark.req("REQ-USINE-013")
def test_correction_directe_interface_donne_sonnet(tmp_path):
    impact = impact_direct(_Specs(), ["REQ-IHM-901", "req-ihm-902"], tmp_path)
    assert impact["a_implementer"] is True
    assert [e["id"] for e in impact["exigences"]] == ["REQ-IHM-901", "REQ-IHM-902"]
    assert impact["sensibles"] == [] and impact["lot"] == "directe"
    assert choisir_implementation(impact) == SONNET


@pytest.mark.req("REQ-USINE-013")
def test_correction_directe_metier_ou_inconnue(tmp_path):
    impact = impact_direct(_Specs(), ["REQ-IHM-901", "REQ-AFF-901"], tmp_path)
    assert impact["sensibles"] == ["fiscal"]
    assert choisir_implementation(impact) == OPUS
    for ids in (["REQ-IHM-903"], ["REQ-IHM-999"], []):
        assert impact_direct(_Specs(), ids, tmp_path)["a_implementer"] is False


@pytest.mark.req("REQ-USINE-013")
def test_relecture_sonnet_seulement_pour_une_pr_d_interface():
    titre = "PR Code : REQ-IHM-901 — cartes"
    web = ["src/exemple/web/ecran.py", "tests/web/test_ihm_901.py"]
    assert choisir_relecture(titre, [], web) == SONNET
    assert choisir_relecture(titre, [], [*web, "src/exemple/calcul/somme.py"]) == OPUS
    assert choisir_relecture(titre, ["sensible:calcul"], web) == OPUS
    assert choisir_relecture("PR Code : REQ-AFF-901 — x", [], web) == OPUS
