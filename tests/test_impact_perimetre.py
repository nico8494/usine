from pathlib import Path

import pytest
from check_perimeter import verifier
from impact import calculer
from specs_lib import charger, charger_dossier, fichiers_du_dossier

RACINE = Path(__file__).resolve().parent / "exemple"


@pytest.mark.req("REQ-USINE-003")
def test_changement_d_un_critere_socle():
    avant = fichiers_du_dossier()
    apres = dict(avant)
    apres["specs/socle/REQ-SOCLE.md"] = avant["specs/socle/REQ-SOCLE.md"].replace(
        "contient « Exemple ».", "contient « Exemple v2 »."
    )
    assert apres["specs/socle/REQ-SOCLE.md"] != avant["specs/socle/REQ-SOCLE.md"]
    impact = calculer(charger(avant), charger(apres), RACINE)
    assert impact["exigences"] == [
        {"id": "REQ-SOCLE-002", "module": "socle", "statut": "validée", "changement": "modifiée"}
    ]
    assert impact["modules"] == ["socle"]
    assert "tests/test_socle.py" in impact["tests"]
    assert impact["a_implementer"] is True


@pytest.mark.req("REQ-USINE-003")
def test_ajout_brouillon_rien_a_implementer():
    avant = fichiers_du_dossier()
    apres = dict(avant)
    apres["specs/socle/REQ-SOCLE.md"] += (
        "\n## REQ-SOCLE-999 — Exigence de test\n\n- **Statut** : brouillon\n\n"
        "### Critères d'acceptation\n\n- à préciser\n"
    )
    impact = calculer(charger(avant), charger(apres), RACINE)
    assert [e["changement"] for e in impact["exigences"]] == ["ajoutée"]
    assert impact["a_implementer"] is False


@pytest.mark.req("REQ-USINE-003")
def test_contrat_modifie_propage_aux_consommateurs():
    avant = fichiers_du_dossier()
    apres = dict(avant)
    apres["specs/architecture.yaml"] = avant["specs/architecture.yaml"].replace(
        "consomme_par: [interface]", "consomme_par: []"
    )
    impact = calculer(charger(avant), charger(apres), RACINE)
    assert impact["contrats_modifies"] == ["resultat"]
    assert set(impact["modules"]) == {"calcul", "interface"}
    assert impact["a_implementer"] is True


@pytest.mark.req("REQ-USINE-004")
def test_fichier_hors_plan_en_erreur():
    plans = {"plans/x.json": {"exigences": ["REQ-SOCLE-001"], "fichiers": ["src/a.py"]}}
    erreurs = verifier(["src/a.py", "src/b.py", "plans/x.json"], plans, charger_dossier())
    assert erreurs == ["src/b.py modifié hors du plan"]


@pytest.mark.req("REQ-USINE-004")
def test_sans_plan_et_specs_seules():
    assert verifier(["src/a.py"], {}, charger_dossier()) == [
        "La PR modifie src/ ou tests/ sans plan (plans/*.json) dans son diff"
    ]
    assert verifier(["specs/socle/REQ-SOCLE.md"], {}, charger_dossier()) == []


@pytest.mark.req("REQ-USINE-004")
def test_plan_citant_une_exigence_brouillon_ou_inconnue():
    specs = charger_dossier()
    plans = {"plans/x.json": {"exigences": ["REQ-XXX-001"], "fichiers": ["tests/*"]}}
    assert verifier(["tests/test_a.py"], plans, specs) == [
        "plans/x.json : exigence REQ-XXX-001 inexistante"
    ]
