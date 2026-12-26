"""Amorçage d'une application neuve à partir du seul modèle de l'usine (REQ-USINE-015).

Leçon du 26/12/2026 (cave à vin) : le modèle n'avait ni gabarits, ni `pyproject.toml`. Une
application créée en remplaçant les marques du modèle passe tous les contrôles de l'usine.
"""

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

USINE = Path(__file__).resolve().parent.parent
MODELE = USINE / "modeles" / "application"
MARQUES = {"__APP__": "cave", "__NOM__": "Cave à vin", "__DEPOT__": "cave-a-vin"}


def _script(depot: Path, nom: str, *args: str):
    return subprocess.run(
        [sys.executable, f".usine/scripts/{nom}", *args],
        cwd=depot,
        env={**os.environ, "USINE_APP": str(depot)},
        capture_output=True,
        text=True,
    )


@pytest.fixture
def application(tmp_path):
    depot = tmp_path / "cave-a-vin"
    shutil.copytree(
        MODELE, depot, ignore=shutil.ignore_patterns("README.md", ".ruff_cache", "__pycache__")
    )
    for fichier in depot.rglob("*"):
        if fichier.is_file():
            texte = fichier.read_text(encoding="utf-8")
            for marque, valeur in MARQUES.items():
                texte = texte.replace(marque, valeur)
            texte = texte.replace("AAAA-MM-JJ", "2026-12-27").replace("JJ/MM/AAAA", "27/12/2026")
            fichier.write_text(texte, encoding="utf-8")
    (depot / "src" / "cave").mkdir(parents=True)
    (depot / "src" / "cave" / "__init__.py").write_text('"""Cave à vin."""\n', encoding="utf-8")
    (depot / ".usine").symlink_to(USINE)
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=depot, check=True)
    subprocess.run(["git", "add", "-A"], cwd=depot, check=True)
    subprocess.run(
        ["git", "-c", "user.name=Essai", "-c", "user.email=e@x.fr", "commit", "-qm", "départ"],
        cwd=depot,
        check=True,
    )
    return depot


@pytest.mark.req("REQ-USINE-015")
def test_application_neuve_conforme_aux_controles_de_l_usine(application):
    assert _script(application, "gen_architecture.py").returncode == 0
    for nom, args in (
        ("check_specs.py", ()),
        ("check_traceability.py", ()),
        ("gen_architecture.py", ("--check",)),
        ("check_delivery.py", ("HEAD", "")),
        ("check_fondation.py", ("HEAD", "")),
    ):
        resultat = _script(application, nom, *args)
        assert resultat.returncode == 0, (nom, resultat.stdout, resultat.stderr)
    assert not [m for m in MARQUES if m in (application / "pyproject.toml").read_text()]


@pytest.mark.req("REQ-USINE-015")
def test_chaque_gabarit_cite_par_les_commandes_existe():
    cites = set()
    for commande in (USINE / ".claude" / "commands").glob("*.md"):
        cites |= set(re.findall(r"\.usine/(gabarits/[\w.-]+\.md)", commande.read_text()))
    assert cites, "aucun gabarit cité"
    for chemin in cites:
        assert (USINE / chemin).is_file(), chemin
    assert "specs/_gabarits/" not in (USINE / ".claude/commands/spec.md").read_text()
