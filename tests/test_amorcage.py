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


def _git(depot: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-c", "user.name=Essai", "-c", "user.email=e@x.fr", *args],
        cwd=depot,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()


MODULES = """modules:
  cave:
    nom: Cave
    niveau: metier
    prefixe: CAVE
    statut: actif
    sensible: false
    code: [src/cave/stock/]
  interface:
    nom: Écrans
    niveau: interface
    prefixe: IHM
    statut: actif
    sensible: false
    code: [src/cave/web/]
contrats: {}
"""


@pytest.fixture
def application(tmp_path):
    return creer_application(tmp_path)


def creer_application(tmp_path, *variantes: str):
    """Dépôt neuf : un premier commit README (base), puis la PR d'amorçage de CONSOLE.md.

    `variantes` : modèles posés par-dessus le modèle commun (REQ-USINE-019)."""
    depot = tmp_path / "cave-a-vin"
    depot.mkdir()
    _git(depot, "init", "-q", "-b", "main")
    (depot / "README.md").write_text("# Cave à vin\n", encoding="utf-8")
    _git(depot, "add", "-A")
    _git(depot, "commit", "-qm", "Initial commit")
    for modele in (MODELE, *(USINE / "modeles" / v for v in variantes)):
        shutil.copytree(
            modele,
            depot,
            dirs_exist_ok=True,
            ignore=shutil.ignore_patterns("README.md", ".ruff_cache", "__pycache__"),
        )
    for fichier in depot.rglob("*"):
        if fichier.is_file() and ".git" not in fichier.parts:
            texte = fichier.read_text(encoding="utf-8")
            for marque, valeur in MARQUES.items():
                texte = texte.replace(marque, valeur)
            texte = texte.replace("AAAA-MM-JJ", "2026-12-27").replace("JJ/MM/AAAA", "27/12/2026")
            fichier.write_text(texte, encoding="utf-8")
    (depot / "specs" / "architecture.yaml").write_text(MODULES, encoding="utf-8")
    for module, prefixe in (("cave", "CAVE"), ("interface", "IHM")):
        dossier = depot / "specs" / module
        dossier.mkdir()
        (dossier / "module.md").write_text(f"# {module}\n", encoding="utf-8")
        (dossier / f"REQ-{prefixe}.md").write_text(
            f"# {module}\n\n## REQ-{prefixe}-001 — Premier jet\n\n- **Statut** : brouillon\n\n"
            "### Critères d'acceptation\n\n- À préciser.\n",
            encoding="utf-8",
        )
    (depot / "src" / "cave").mkdir(parents=True)
    (depot / "src" / "cave" / "__init__.py").write_text('"""Cave à vin."""\n', encoding="utf-8")
    (depot / ".usine").symlink_to(USINE)
    (depot / ".git" / "info" / "exclude").write_text(".usine/\n", encoding="utf-8")
    assert _script(depot, "gen_architecture.py").returncode == 0
    _git(depot, "checkout", "-q", "-b", "delivery/amorcage")
    _git(depot, "add", "-A")
    _git(depot, "commit", "-qm", "PR SPEC-Delivery : amorçage")
    return depot


def _modifies(depot: Path, base: str) -> Path:
    chemin = depot.parent / "changed.txt"
    chemin.write_text(_git(depot, "diff", "--name-only", base, "HEAD") + "\n", encoding="utf-8")
    return chemin


@pytest.mark.req("REQ-USINE-015")
def test_application_neuve_conforme_aux_controles_de_l_usine(application):
    for nom, args in (
        ("check_specs.py", ()),
        ("check_traceability.py", ()),
        ("gen_architecture.py", ("--check",)),
        ("check_delivery.py", ("main", "")),
        ("check_fondation.py", ("main", "")),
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


@pytest.mark.req("REQ-USINE-016")
def test_pr_d_amorcage_acceptee_par_titre_et_perimetre(application):
    modifies = _modifies(application, "main")
    titre = "PR SPEC-Delivery : amorçage de la cave à vin"
    for nom, args in (
        ("check_titre.py", (str(modifies), titre, "nico8494", "main")),
        ("check_perimeter.py", (str(modifies), "main")),
    ):
        resultat = _script(application, nom, *args)
        assert resultat.returncode == 0, (nom, resultat.stdout, resultat.stderr)
    refus = _script(
        application, "check_titre.py", str(modifies), "PR SPEC-Métier : x", "nico8494", "main"
    )
    assert refus.returncode == 1 and "Amorçage" in refus.stdout


@pytest.mark.req("REQ-USINE-016")
def test_apres_l_amorcage_les_regles_ordinaires_reprennent(application):
    base = _git(application, "rev-parse", "HEAD")
    (application / "src" / "cave" / "stock").mkdir()
    (application / "src" / "cave" / "stock" / "__init__.py").write_text("", encoding="utf-8")
    ihm = application / "specs" / "interface" / "REQ-IHM.md"
    ihm.write_text(ihm.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    metier = application / "specs" / "cave" / "REQ-CAVE.md"
    metier.write_text(metier.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    _git(application, "add", "-A")
    _git(application, "commit", "-qm", "suite")
    modifies = _modifies(application, base)
    titre = _script(
        application, "check_titre.py", str(modifies), "PR SPEC-Métier : x", "nico8494", base
    )
    assert titre.returncode == 1 and "Un seul niveau" in titre.stdout
    perimetre = _script(application, "check_perimeter.py", str(modifies), base)
    assert perimetre.returncode == 1 and "sans plan" in perimetre.stdout


@pytest.mark.req("REQ-USINE-017")
def test_amorcage_qui_declare_un_building_block(application, tmp_path):
    """La PR d'amorçage déclare `lecture_ia` : contrôlé contre le catalogue et pyproject.toml."""
    delivery = application / "specs" / "delivery.yaml"
    texte = delivery.read_text(encoding="utf-8").replace(
        "historique:", "building_blocks:\n  version: v1\n  utilises: [lecture_ia]\nhistorique:"
    )
    delivery.write_text(texte, encoding="utf-8")
    catalogue = tmp_path / "catalogue"
    (catalogue / "specs").mkdir(parents=True)
    (catalogue / "specs" / "architecture.yaml").write_text(
        "modules:\n  lecture_ia:\n    nom: Lecture\n", encoding="utf-8"
    )

    def controle():
        return subprocess.run(
            [sys.executable, ".usine/scripts/check_delivery.py", "main", ""],
            cwd=application,
            env={**os.environ, "USINE_APP": str(application), "USINE_CATALOGUE": str(catalogue)},
            capture_output=True,
            text=True,
        )

    sans_dependance = controle()
    assert sans_dependance.returncode == 1 and "absente de pyproject.toml" in sans_dependance.stdout
    pyproject = application / "pyproject.toml"
    pyproject.write_text(
        pyproject.read_text(encoding="utf-8").replace(
            "dependencies = []",
            'dependencies = ["building-blocks @ git+https://github.com/nico8494/building-blocks@v1"]',
        ),
        encoding="utf-8",
    )
    assert controle().returncode == 0, controle().stdout
    version = _script(application, "delivery.py", "version-building-blocks")
    assert version.stdout.strip() == "v1"
