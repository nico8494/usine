import check_specs
import check_traceability
import pytest
from gen_architecture import generer
from specs_lib import charger, charger_dossier, marques_des_tests

ARCHI = """
modules:
  socle: {nom: Socle, prefixe: SOCLE, statut: actif, code: [src/a.py]}
  tva: {nom: TVA, prefixe: TVA, statut: actif, code: [src/tva/]}
contrats: {}
"""


def exigence(req, statut="validée", criteres="- 1 + 1 = 2"):
    return (
        f"## {req} — Titre\n\n- **Statut** : {statut}\n\n### Règle\n\nx\n\n"
        f"### Critères d'acceptation\n\n{criteres}\n"
    )


@pytest.mark.req("REQ-USINE-001")
def test_specs_du_depot_conformes():
    assert check_specs.verifier(charger_dossier()) == []


@pytest.mark.req("REQ-USINE-001")
def test_prefixe_incorrect_et_criteres_manquants(tmp_path):
    for m in ("socle", "tva"):
        (tmp_path / "specs" / m).mkdir(parents=True)
        (tmp_path / "specs" / m / "module.md").write_text("# m")
    specs = charger(
        {
            "specs/architecture.yaml": ARCHI,
            "specs/socle/REQ-SOCLE.md": exigence("REQ-TVA-001"),
            "specs/tva/REQ-TVA.md": exigence("REQ-TVA-002", criteres=""),
        }
    )
    erreurs = check_specs.verifier(specs, tmp_path)
    assert len([e for e in erreurs if "préfixe" in e]) == 1
    assert len([e for e in erreurs if "sans critères" in e]) == 1
    assert len(erreurs) == 2


@pytest.mark.req("REQ-USINE-002")
def test_tracabilite_du_depot():
    erreurs, _ = check_traceability.verifier(
        charger_dossier(), marques_des_tests(), retrait_tolere=True
    )
    assert erreurs == []


@pytest.mark.req("REQ-USINE-002")
def test_validee_sans_test_en_erreur_brouillon_accepte():
    specs = charger(
        {
            "specs/architecture.yaml": ARCHI,
            "specs/tva/REQ-TVA.md": exigence("REQ-TVA-001") + exigence("REQ-TVA-002", "brouillon"),
        }
    )
    message = "REQ-TVA-001 (specs/tva/REQ-TVA.md) validée mais couverte par aucun test"
    erreurs, avertissements = check_traceability.verifier(specs, {}, {"REQ-TVA-001"})
    assert erreurs == [message]
    assert avertissements == []
    erreurs, avertissements = check_traceability.verifier(specs, {})
    assert erreurs == []
    assert avertissements == [f"{message} : en attente d'implémentation"]


@pytest.mark.req("REQ-USINE-002")
def test_test_citant_une_exigence_retiree_ou_inconnue():
    specs = charger(
        {
            "specs/architecture.yaml": ARCHI,
            "specs/tva/REQ-TVA.md": exigence("REQ-TVA-001", "retirée"),
        }
    )
    erreurs, _ = check_traceability.verifier(
        specs, {"REQ-TVA-001": ["tests/a.py"], "REQ-TVA-009": ["tests/b.py"]}
    )
    assert len(erreurs) == 2


@pytest.mark.req("REQ-USINE-002")
def test_exigence_retiree_toleree_dans_une_pr_de_spec():
    specs = charger(
        {
            "specs/architecture.yaml": ARCHI,
            "specs/tva/REQ-TVA.md": exigence("REQ-TVA-001", "retirée"),
        }
    )
    marques = {"REQ-TVA-001": ["tests/a.py"]}
    assert check_traceability.retrait_en_attente(["specs/tva/REQ-TVA.md"])
    assert check_traceability.retrait_en_attente([])
    assert not check_traceability.retrait_en_attente(["specs/tva/REQ-TVA.md", "tests/a.py"])
    assert not check_traceability.retrait_en_attente(["plans/x.json"])
    assert check_traceability.retrait_en_attente(
        ["tests/usine/test_choix_modele.py", "plans/harness-usine-decoupage.json", "scripts/a.py"]
    )
    assert not check_traceability.retrait_en_attente(["tests/usine/a.py", "src/b.py"])
    erreurs, avertissements = check_traceability.verifier(specs, marques, retrait_tolere=True)
    assert erreurs == []
    assert avertissements == [
        "REQ-TVA-001 citée par tests/a.py est retirée : en attente de retrait par l'usine"
    ]


@pytest.mark.req("REQ-USINE-006")
def test_schema_un_noeud_par_module_une_fleche_par_contrat():
    specs = charger_dossier()
    lignes = generer(specs).splitlines()
    fleches = sum(len(c.get("consomme_par") or []) for c in specs.contrats.values())
    assert sum(1 for ligne in lignes if "exigences validées" in ligne) == len(specs.modules)
    assert sum(1 for ligne in lignes if "-->|" in ligne) == fleches
    assert (len(specs.modules), fleches) == (3, 1)


@pytest.mark.req("REQ-USINE-006")
def test_schema_du_depot_a_jour():
    from gen_architecture import CIBLE

    assert CIBLE.read_text(encoding="utf-8") == generer(charger_dossier())


@pytest.mark.req("REQ-USINE-002")
def test_traceabilite_base_lit_les_memes_chemins_que_la_ci(tmp_path, monkeypatch):
    import check_perimeter

    monkeypatch.setattr(
        check_perimeter,
        "_git",
        lambda *args: {
            "merge-base": "abc\n",
            "diff": "tests/web/test_x.py\n",
            "ls-files": "src/nouveau.py\n",
        }[args[0]],
    )
    modifies = check_perimeter.modifies_depuis("origin/main")
    assert modifies == ["src/nouveau.py", "tests/web/test_x.py"]
    assert not check_traceability.retrait_en_attente(modifies)
