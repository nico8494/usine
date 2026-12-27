"""Spec Delivery d'une application (REQ-USINE-014)."""

from pathlib import Path

import pytest
import yaml
from check_sensitive_paths import required_labels
from choix_modele import OPUS, SONNET, choisir_correction, choisir_implementation
from delivery import charger, lire, verifier

BASE = {
    "application": "Essai",
    "depot": "nico8494/essai",
    "code": "src/essai/",
    "interface": {"prefixe": "REQ-ECR", "chemins": ["src/essai/web/"]},
    "zones_sensibles": {"bourse": {"chemins": ["src/essai/ordres/"], "normes": True}},
    "historique": ["2026-12-26 : création (source : décision de Nicolas du 26/12/2026)"],
}


def _avec(**modifs):
    donnees = yaml.safe_load(yaml.safe_dump(BASE))
    donnees.update(modifs)
    return donnees


@pytest.mark.req("REQ-USINE-014")
def test_profil_de_l_application_d_essai_lu():
    profil = charger()
    assert profil.application == "Exemple"
    assert profil.prefixe_interface == "REQ-IHM"
    assert profil.zones_normees == {"calcul"}
    carte = profil.toutes_les_zones()
    assert carte["sensible:calcul"] == ["src/exemple/calcul/"]
    assert carte["sensible:delivery"] == ["specs/delivery.yaml", "specs/profil-usine.yaml"]
    assert "sensible:harness" in carte


@pytest.mark.req("REQ-USINE-014")
def test_profil_valide_sans_erreur():
    assert verifier(BASE) == []
    assert lire(yaml.safe_dump(BASE)).zones_normees == {"bourse"}


@pytest.mark.req("REQ-USINE-014")
def test_garde_fous_du_profil():
    assert "delivery : « zones_sensibles » manquant" in verifier(_avec(zones_sensibles={}))
    assert "delivery : zone « bourse » sans chemin" in verifier(
        _avec(zones_sensibles={"bourse": {"chemins": []}})
    )
    assert "delivery : la zone « harness » est réservée à l'usine" in verifier(
        _avec(zones_sensibles={"harness": {"chemins": ["x/"]}})
    )
    melange = _avec(zones_sensibles={"bourse": {"chemins": ["src/essai/web/ordres/"]}})
    assert any("à la fois sensible et d'interface" in e for e in verifier(melange))
    assert "delivery : préfixe d'interface invalide (attendu REQ-XXX)" in verifier(
        _avec(interface={"prefixe": "IHM", "chemins": ["a/"]})
    )
    assert any("non datée" in e for e in verifier(_avec(historique=["création"])))
    assert "delivery : expert actif sans rôle ni sources" in verifier(_avec(expert={"actif": True}))
    with pytest.raises(ValueError):
        lire(yaml.safe_dump(_avec(depot="")))


@pytest.mark.req("REQ-USINE-014")
def test_zones_sensibles_lues_dans_le_profil():
    requis = required_labels(
        ["src/exemple/calcul/somme.py", "src/exemple/web/ecran.py", "specs/delivery.yaml"]
    )
    assert requis == {
        "sensible:calcul": ["src/exemple/calcul/somme.py"],
        "sensible:delivery": ["specs/delivery.yaml"],
    }


@pytest.mark.req("REQ-USINE-014")
def test_prefixe_d_interface_lu_dans_le_profil():
    assert choisir_correction("PR Code : REQ-IHM-001 — écran", []) == SONNET
    assert choisir_correction("PR Code : REQ-CALC-001 — somme", []) == OPUS
    impact = {"exigences": [{"id": "REQ-IHM-001", "module": "ecrans"}], "sensibles": []}
    assert choisir_implementation(impact) == SONNET


@pytest.mark.req("REQ-USINE-014")
def test_revision_du_profil_exige_label_et_historique():
    from check_delivery import verifier as verifier_revision

    avant = yaml.safe_dump(BASE, allow_unicode=True)
    zone_retiree = _avec(zones_sensibles={"autre": {"chemins": ["src/essai/autre/"]}})
    sans_histo = yaml.safe_dump(zone_retiree, allow_unicode=True)
    assert verifier_revision(avant, avant, set()) == []
    assert verifier_revision(avant, sans_histo, set()) == [
        "Spec Delivery modifiée sans le label « delivery:revision »",
        "Spec Delivery modifiée sans nouvelle ligne d'historique datée",
    ]
    zone_retiree["historique"] = [*BASE["historique"], "2027-01-05 : zone bourse renommée"]
    ok = yaml.safe_dump(zone_retiree, allow_unicode=True)
    assert verifier_revision(avant, ok, {"delivery:revision"}) == []
    assert verifier_revision(avant, None, set())[0].endswith("déclarer sa spec Delivery")
    invalide = yaml.safe_dump(_avec(zones_sensibles={}), allow_unicode=True)
    assert verifier_revision(avant, invalide, {"delivery:revision"}) != []


@pytest.mark.req("REQ-USINE-014")
def test_sans_profil_seules_les_zones_fixes_s_appliquent(tmp_path, monkeypatch):
    """Premier branchement : la base de la PR n'a pas encore de spec Delivery."""
    monkeypatch.setenv("USINE_APP", str(tmp_path))
    assert required_labels([".github/workflows/ci.yml", "specs/delivery.yaml"]) == {
        "sensible:harness": [".github/workflows/ci.yml"],
        "sensible:delivery": ["specs/delivery.yaml"],
    }
    assert not required_labels(["src/app/calcul.py"])


@pytest.mark.req("REQ-USINE-014")
def test_ancien_nom_lu_tant_que_l_application_ne_l_a_pas_renomme(tmp_path, monkeypatch):
    """Transition du 27/12/2026 : `specs/profil-usine.yaml` reste lu, et reste sensible."""
    (tmp_path / "specs").mkdir()
    source = Path(__file__).parent / "exemple" / "specs" / "delivery.yaml"
    (tmp_path / "specs" / "profil-usine.yaml").write_text(source.read_text(encoding="utf-8"))
    monkeypatch.setenv("USINE_APP", str(tmp_path))
    assert charger().application == "Exemple"
    assert "sensible:delivery" in required_labels(["specs/profil-usine.yaml"])


@pytest.mark.req("REQ-USINE-017")
def test_building_blocks_declares_dans_la_spec_delivery():
    declare = lire(
        yaml.safe_dump(_avec(building_blocks={"version": "v1", "utilises": ["lecture_ia"]}))
    )
    assert declare.building_blocks == ("lecture_ia",)
    assert declare.version_building_blocks == "v1"
    assert lire(yaml.safe_dump(BASE)).building_blocks == ()
    assert verifier(_avec(building_blocks={"utilises": ["lecture_ia"]})) == [
        "delivery : building_blocks sans version (attendu v1, v2…)"
    ]
    assert verifier(_avec(building_blocks={"version": "v1", "utilises": ["Lecture-IA"]})) == [
        "delivery : building_blocks.utilises vide ou nom invalide"
    ]


@pytest.mark.req("REQ-USINE-017")
def test_depot_sans_ecran_sans_section_interface():
    sans_ecran = _avec()
    del sans_ecran["interface"]
    profil = lire(yaml.safe_dump(sans_ecran))
    assert profil.prefixe_interface == "" and profil.chemins_interface == ()


@pytest.mark.req("REQ-USINE-017")
def test_building_blocks_declares_au_catalogue_et_installes():
    from check_delivery import verifier_building_blocks

    pyproject = (
        "[project]\n"
        'dependencies = ["building-blocks @ git+https://github.com/nico8494/building-blocks@v1"]'
    )
    catalogue = {"lecture_ia": {"nom": "Lecture de documents par IA"}}
    assert verifier_building_blocks(("lecture_ia",), "v1", pyproject, catalogue) == []
    assert verifier_building_blocks((), "", None, None) == []
    assert verifier_building_blocks(("acces",), "v1", pyproject, catalogue) == [
        "building blocks : « acces » absent du catalogue nico8494/building-blocks en v1"
    ]
    commentaire = (
        '[project]\n# "building-blocks @ git+https://github.com/nico8494/building-blocks@v1"\n'
        "dependencies = []"
    )
    assert verifier_building_blocks(("lecture_ia",), "v1", commentaire, catalogue) == [
        "building blocks : dépendance « building-blocks @ "
        "git+https://github.com/nico8494/building-blocks@v1 » absente de pyproject.toml"
    ]
    assert verifier_building_blocks(("lecture_ia",), "v2", pyproject, None) == [
        "building blocks : catalogue de nico8494/building-blocks introuvable en v2",
        "building blocks : dépendance « building-blocks @ "
        "git+https://github.com/nico8494/building-blocks@v2 » absente de pyproject.toml",
    ]
