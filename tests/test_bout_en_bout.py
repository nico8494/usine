"""Essai de bout en bout : les scripts appelés comme dans les workflows, contre une copie de
l'application d'essai versionnée avec git, l'usine extraite dans `.usine/` (REQ-USINE-015)."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

USINE = Path(__file__).resolve().parent.parent
EXEMPLE = USINE / "tests" / "exemple"


def _git(depot: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=depot, check=True, capture_output=True, text=True
    ).stdout.strip()


def _script(depot: Path, nom: str, *args: str, entree: str | None = None):
    env = {**os.environ, "USINE_APP": str(depot)}
    return subprocess.run(
        [sys.executable, f".usine/scripts/{nom}", *args],
        cwd=depot,
        env=env,
        input=entree,
        capture_output=True,
        text=True,
    )


@pytest.fixture
def depot(tmp_path):
    racine = tmp_path / "application"
    shutil.copytree(EXEMPLE, racine)
    _git(racine, "init", "-q", "-b", "main")
    _git(racine, "config", "user.email", "essai@exemple.fr")
    _git(racine, "config", "user.name", "Essai")
    _git(racine, "add", "-A")
    _git(racine, "commit", "-q", "-m", "départ")
    (racine / ".usine").symlink_to(USINE)
    (racine / ".git" / "info" / "exclude").write_text(".usine/\n", encoding="utf-8")
    return racine


def _commit_spec(depot: Path, fichier: str, avant: str, apres: str) -> tuple[str, str]:
    base = _git(depot, "rev-parse", "HEAD")
    chemin = depot / fichier
    chemin.write_text(chemin.read_text(encoding="utf-8").replace(avant, apres), "utf-8")
    _git(depot, "commit", "-qam", "PR Spec")
    return base, _git(depot, "rev-parse", "HEAD")


@pytest.mark.req("REQ-USINE-015")
def test_spec_d_ecran_codee_par_sonnet(depot):
    base, cible = _commit_spec(
        depot, "specs/interface/REQ-IHM.md", "« Total : 16,25 € »", "« Total : 16,25 € TTC »"
    )
    impact = _script(depot, "impact.py", base, cible)
    assert impact.returncode == 0, impact.stderr
    donnees = json.loads(impact.stdout)
    assert [e["id"] for e in donnees["exigences"]] == ["REQ-IHM-001"]
    (depot / "impact.json").write_text(impact.stdout, encoding="utf-8")
    assert _script(depot, "choix_modele.py", "impact.json").stdout.strip() == "claude-sonnet-5-5"
    assert ".usine/" not in _git(depot, "status", "--porcelain")


@pytest.mark.req("REQ-USINE-015")
def test_spec_d_une_zone_sensible_codee_par_opus_avec_label(depot):
    base, cible = _commit_spec(depot, "specs/calcul/REQ-CALC.md", "donne 1 625.", "donne 1 625 €.")
    impact = json.loads(_script(depot, "impact.py", base, cible).stdout)
    assert impact["sensibles"] == ["calcul"]
    (depot / "impact.json").write_text(json.dumps(impact), encoding="utf-8")
    assert _script(depot, "choix_modele.py", "impact.json").stdout.strip() == "claude-opus-5-5"
    (depot / "modifs.txt").write_text("src/exemple/calcul/__init__.py\n", encoding="utf-8")
    sans_label = _script(depot, "check_sensitive_paths.py", "modifs.txt", "")
    assert sans_label.returncode == 1 and "sensible:calcul" in sans_label.stdout
    assert (
        _script(depot, "check_sensitive_paths.py", "modifs.txt", "sensible:calcul").returncode == 0
    )


@pytest.mark.req("REQ-USINE-014")
def test_profil_modifie_sans_revision_bloque(depot):
    base = _git(depot, "rev-parse", "HEAD")
    profil = depot / "specs" / "delivery.yaml"
    profil.write_text(
        profil.read_text(encoding="utf-8").replace(
            "chemins: [src/exemple/calcul/]", "chemins: [x/]"
        ),
        encoding="utf-8",
    )
    refus = _script(depot, "check_delivery.py", base, "")
    assert refus.returncode == 1
    assert "delivery:revision" in refus.stdout


@pytest.mark.req("REQ-USINE-015")
def test_controles_de_la_ci_verts_sur_l_application_d_essai(depot):
    for nom, args in (
        ("check_specs.py", ()),
        ("check_traceability.py", ()),
        ("gen_architecture.py", ("--check",)),
        ("check_delivery.py", ("HEAD", "")),
    ):
        resultat = _script(depot, nom, *args)
        assert resultat.returncode == 0, (nom, resultat.stdout, resultat.stderr)
