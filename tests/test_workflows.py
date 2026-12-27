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


# Workflows appelés par chaque application ; version.yml ne sert qu'aux dépôts dont d'autres
# dépendent (building blocks, REQ-USINE-017).
APPLICATION = [c for c in REUTILISABLES if c.name != "version.yml"]


@pytest.mark.req("REQ-USINE-015")
def test_chaque_workflow_de_l_usine_est_reutilisable_et_versionne():
    assert {p.name for p in REUTILISABLES} == {
        "approbation.yml",
        "controles.yml",
        "usine-expertise.yml",
        "usine-implemente.yml",
        "usine-relit.yml",
        "usine-suite.yml",
        "version.yml",
    }
    for chemin in REUTILISABLES:
        appel = _charger(chemin)["on"]["workflow_call"]
        assert appel["inputs"]["version"]["default"] == "v1", chemin.name
        texte = chemin.read_text(encoding="utf-8")
        assert "nexio" not in texte.lower(), chemin.name
        assert "python scripts/" not in texte, chemin.name


@pytest.mark.req("REQ-USINE-015")
def test_chaque_modele_appelle_l_usine_dans_une_version_fixee():
    for chemin in APPLICATION:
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
    assert "!specs/delivery.yaml" in chemins
    assert "!specs/interface/**" in chemins


@pytest.mark.req("REQ-USINE-015")
def test_chaque_modele_ne_passe_que_des_entrees_declarees_par_l_usine():
    for chemin in APPLICATION:
        declarees = set(_charger(chemin)["on"]["workflow_call"]["inputs"])
        (job,) = _charger(MODELES / chemin.name)["jobs"].values()
        assert set(job.get("with") or {}) <= declarees, chemin.name


@pytest.mark.req("REQ-USINE-015")
def test_chaque_job_qui_lance_un_script_de_l_usine_installe_pyyaml():
    """Leçon du premier branchement (26/12/2026) : l'usine n'est pas un paquet installable."""
    for chemin in REUTILISABLES:
        for nom, job in _charger(chemin)["jobs"].items():
            textes = [str(e.get("run", "")) for e in job.get("steps", [])]
            assert not any("-e .usine" in t for t in textes), (chemin.name, nom)
            if any("python .usine/scripts/" in t for t in textes):
                assert any(
                    "pip install" in t and ("pyyaml" in t or '".[dev]"' in t) for t in textes
                ), (chemin.name, nom)


@pytest.mark.req("REQ-USINE-015")
def test_le_relecteur_ne_touche_au_depot_que_pour_une_pr_de_l_usine():
    """Sans dépôt extrait (PR humaine), aucune étape ne lit ni n'écrit dans `.git` ou `.usine`."""
    (job,) = _charger(RACINE / ".github/workflows/usine-relit.yml")["jobs"].values()
    for etape in job["steps"]:
        texte = str(etape.get("run", "")) + str((etape.get("with") or {}).get("path", ""))
        if ".git/" in texte or ".usine" in texte:
            assert "claude[bot]" in str(etape.get("if", "")), etape.get("name")


@pytest.mark.req("REQ-USINE-016")
def test_le_niveau_du_titre_declenche_l_expert_et_l_usine():
    (expert,) = _charger(RACINE / ".github/workflows/usine-expertise.yml")["jobs"].values()
    condition = expert["if"]
    for niveau in ("PR SPEC-Fondation", "PR SPEC-Métier"):
        assert f"'{niveau}'" in condition
    assert "Interface" not in condition and "Delivery" not in condition
    assert "'PR Spec'" not in condition
    declenche = _charger(RACINE / ".github/workflows/usine-implemente.yml")["jobs"]["declenche"]
    assert "!startsWith(github.event.head_commit.message, 'PR SPEC-Delivery')" in declenche["if"]
    assert "[usine:skip]" in declenche["if"]


@pytest.mark.req("REQ-USINE-016")
def test_le_controle_titre_fait_partie_des_controles():
    jobs = _charger(RACINE / ".github/workflows/controles.yml")["jobs"]
    textes = " ".join(str(e.get("run", "")) for e in jobs["titre"]["steps"])
    assert "check_titre.py" in textes


@pytest.mark.req("REQ-USINE-015")
def test_v1_suit_main_apres_chaque_merge_a_ci_verte():
    ci = _charger(RACINE / ".github/workflows/ci-usine.yml")
    version = ci["jobs"]["version"]
    assert version["needs"] == "tests"
    assert "refs/heads/main" in version["if"] and "push" in version["if"]
    assert version["permissions"] == {"contents": "write"}
    assert ci["permissions"] == {"contents": "read"}
    texte = " ".join(str(e.get("run", "")) for e in version["steps"])
    assert 'git tag -f v1 "$GITHUB_SHA"' in texte
    assert "git push -f origin refs/tags/v1" in texte


@pytest.mark.req("REQ-USINE-017")
def test_v1_des_building_blocks_suit_main_a_ci_verte():
    job = _charger(RACINE / ".github/workflows/version.yml")["jobs"]["version"]
    texte = " ".join(str(e.get("run", "")) for e in job["steps"])
    assert 'git tag -f "$ETIQUETTE" "$SHA"' in texte
    modele = _charger(RACINE / "modeles/building-blocks/.github/workflows/version.yml")
    assert modele["on"]["workflow_run"] == {
        "workflows": ["CI"],
        "types": ["completed"],
        "branches": ["main"],
    }
    (appel,) = modele["jobs"].values()
    assert appel["uses"] == "nico8494/usine/.github/workflows/version.yml@v1"
    assert "conclusion == 'success'" in appel["if"]
    assert set(appel["with"]) <= set(
        _charger(RACINE / ".github/workflows/version.yml")["on"]["workflow_call"]["inputs"]
    )


@pytest.mark.req("REQ-USINE-018")
def test_retest_avant_publication_et_controles_du_contrat():
    version = _charger(RACINE / ".github/workflows/version.yml")
    assert version["jobs"]["version"]["needs"] == "retest"
    texte = " ".join(str(e.get("run", "")) for e in version["jobs"]["retest"]["steps"])
    assert "retester.py" in texte
    assert "USINE_APPS_TOKEN" in version["on"]["workflow_call"]["secrets"]
    controles = _charger(RACINE / ".github/workflows/controles.yml")
    assert "building_blocks_ref" in controles["on"]["workflow_call"]["inputs"]
    for job in ("lint", "tests"):
        noms = [e.get("name") for e in controles["jobs"][job]["steps"]]
        assert "Building blocks candidats" in noms
    for job in ("traceability", "specs", "secrets"):
        assert controles["jobs"][job]["if"] == "github.event_name != 'workflow_dispatch'"
    fondation = " ".join(str(e.get("run", "")) for e in controles["jobs"]["fondation"]["steps"])
    assert "check_contrat.py" in fondation
    modele = _charger(MODELES / "controles.yml")
    assert "building_blocks_ref" in modele["on"]["workflow_dispatch"]["inputs"]
    (appel,) = modele["jobs"].values()
    assert "building_blocks_ref" in appel["with"]
