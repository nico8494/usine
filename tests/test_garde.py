import json
import subprocess
import sys
from pathlib import Path

import pytest
from garde import decider

PROJET = "/repo"
GARDE = Path(__file__).resolve().parents[1] / ".claude" / "hooks" / "garde.py"
EXEMPLE = str(Path(__file__).resolve().parent / "exemple")


def ecrire(chemin):
    return {"tool_name": "Write", "tool_input": {"file_path": f"{PROJET}/{chemin}"}}


def bash(commande):
    return {"tool_name": "Bash", "tool_input": {"command": commande}}


@pytest.mark.req("REQ-USINE-005")
@pytest.mark.parametrize(
    "chemin",
    ["CLAUDE.md", ".claude/settings.json", ".github/workflows/ci.yml", "scripts/check_specs.py"],
)
def test_ecriture_harness_bloquee_sauf_console_sur_branche_harness(chemin):
    for branche in (None, "main", "usine/x", "spec/x", "harness/x", "delivery/x"):
        assert decider(ecrire(chemin), "usine", PROJET, branche) is not None
    for branche in (None, "main", "usine/x", "spec/x"):
        assert decider(ecrire(chemin), "", PROJET, branche) is not None
    assert decider(ecrire(chemin), "", PROJET, "harness/x") is None
    assert decider(ecrire(chemin), "", PROJET, "delivery/x") is None


@pytest.mark.req("REQ-USINE-005")
def test_harness_par_le_shell_console_sur_branche_harness():
    commande = "sed -i 's/a/b/' .github/workflows/ci.yml"
    assert decider(bash(commande), "", PROJET, "harness/x") is None
    assert decider(bash(commande), "", PROJET, "main") is not None
    assert decider(bash(commande), "usine", PROJET, "harness/x") is not None


@pytest.mark.req("REQ-USINE-005")
def test_env_bloque_en_lecture_ecriture_et_bash():
    assert decider({"tool_name": "Read", "tool_input": {"file_path": "/repo/.env"}}, "", PROJET)
    assert decider(ecrire(".env.production"), "", PROJET)
    assert decider(bash("cat .env"), "", PROJET)
    assert decider(ecrire(".env.example"), "", PROJET) is None


@pytest.mark.req("REQ-USINE-005")
@pytest.mark.parametrize(
    "commande",
    [
        "git push origin main",
        "git push origin HEAD:main",
        "git push --force origin usine/x",
        "git add . && git push -f",
    ],
)
def test_push_main_ou_force_bloque(commande):
    assert decider(bash(commande), "", PROJET) is not None


@pytest.mark.req("REQ-USINE-005")
def test_role_usine_ne_touche_pas_aux_specs():
    assert decider(ecrire("specs/tva/REQ-TVA.md"), "usine", PROJET) is not None
    assert decider(ecrire("specs/tva/REQ-TVA.md"), "", PROJET) is None


@pytest.mark.req("REQ-USINE-005")
@pytest.mark.parametrize(
    "commande",
    [
        "gh pr merge 12 --squash",
        "gh pr merge 12 --auto --squash --admin",
        "gh pr review 12 --approve",
        "gh pr edit 12 --remove-label sensible:fiscal",
        "gh api -X PUT repos/o/r/pulls/12/merge",
    ],
)
def test_role_usine_ne_merge_ni_n_approuve(commande):
    assert decider(bash(commande), "usine", PROJET) is not None


@pytest.mark.req("REQ-USINE-005")
def test_role_usine_peut_activer_le_merge_automatique_et_pousser_sa_branche():
    assert decider(bash("gh pr merge 12 --auto --squash"), "usine", PROJET) is None
    assert decider(bash("git push -u origin usine/req-tva-004"), "usine", PROJET) is None


@pytest.mark.req("REQ-USINE-005")
def test_ecriture_code_et_tests_autorisee():
    for chemin in ("src/exemple/calcul/somme.py", "tests/test_tva.py", "plans/x.json"):
        assert decider(ecrire(chemin), "usine", PROJET) is None


@pytest.mark.req("REQ-USINE-005")
def test_hook_renvoie_le_code_2_quand_il_bloque():
    entree = json.dumps(ecrire("CLAUDE.md") | {"cwd": PROJET})
    bloque = subprocess.run(
        [sys.executable, str(GARDE)],
        input=entree,
        capture_output=True,
        text=True,
        env={"CLAUDE_PROJECT_DIR": PROJET},
    )
    assert bloque.returncode == 2
    assert "harness" in bloque.stderr
    autorise = subprocess.run(
        [sys.executable, str(GARDE)],
        input=json.dumps(ecrire("src/a.py")),
        capture_output=True,
        text=True,
        env={"CLAUDE_PROJECT_DIR": PROJET},
    )
    assert autorise.returncode == 0


@pytest.mark.req("REQ-USINE-005")
@pytest.mark.parametrize(
    "commande",
    [
        "echo x >> CLAUDE.md",
        "sed -i 's/a/b/' .github/workflows/ci.yml",
        "rm -rf .claude/hooks",
        "cp /tmp/x scripts/check_specs.py",
        "git checkout main -- .claude/settings.json",
        "python -c \"open('.claude/settings.json','w').write('{}')\"",
        "python scripts/check_specs.py > scripts/sortie.txt",
        "python scripts/check_specs.py 2>&1 | tee scripts/sortie.txt",
        "python scripts/check_specs.py | grep x > CLAUDE.md",
        "python scripts/check_specs.py $(rm -rf .claude)",
    ],
)
def test_ecriture_du_harness_par_le_shell_bloquee(commande):
    assert decider(bash(commande), "usine", PROJET) is not None


@pytest.mark.req("REQ-USINE-005")
@pytest.mark.parametrize(
    "commande",
    [
        "python scripts/check_specs.py",
        "python scripts/impact.py HEAD~1 HEAD",
        "python scripts/check_specs.py 2>&1",
        "python scripts/check_traceability.py 2>&1 | tail -n 20",
        "python scripts/gen_architecture.py --check 2>&1 | head -5",
        "python scripts/check_specs.py | grep -c REQ",
        "cat CLAUDE.md",
        "pytest -q tests/usine",
    ],
)
def test_lecture_et_execution_du_harness_autorisees(commande):
    assert decider(bash(commande), "usine", PROJET) is None


def web(url):
    return {"tool_name": "WebFetch", "tool_input": {"url": url, "prompt": "x"}}


@pytest.mark.req("REQ-USINE-005")
@pytest.mark.req("REQ-USINE-012")
def test_role_expert_lecture_seule_et_sources_officielles():
    assert decider(ecrire("specs/tva/REQ-TVA.md"), "expert", PROJET, "spec/x") is not None
    assert decider(ecrire("notes.md"), "expert", PROJET, "spec/x") is not None
    for url in (
        "https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000006309405",
        "https://bofip.impots.gouv.fr/bofip/1-PGP",
    ):
        assert decider(web(url), "expert", EXEMPLE) is None
    for url in (
        "https://exemple.com/",
        "http://www.legifrance.gouv.fr/",
        "https://legifrance.gouv.fr.exemple.com/",
    ):
        assert decider(web(url), "expert", EXEMPLE) is not None
    # Sans spec Delivery lisible, aucune source n'est permise.
    assert (
        decider(web("https://bofip.impots.gouv.fr/bofip/1-PGP"), "expert", "/nulle-part")
        is not None
    )
    recherche = {"tool_name": "WebSearch", "tool_input": {"query": "tva"}}
    assert decider(recherche, "expert", PROJET) is not None
    assert decider(bash("gh pr diff 12"), "expert", PROJET) is None
    assert decider(bash("python .usine/scripts/check_specs.py"), "expert", PROJET) is None
    for commande in ("gh pr comment 12 --body x", "gh pr merge 12 --auto --squash", "cat a > b"):
        assert decider(bash(commande), "expert", PROJET) is not None
    # Les autres rôles ne sont pas restreints sur le web par cette règle.
    assert decider(web("https://exemple.com/"), "usine", PROJET) is None
