"""Application livrée en artefact Claude, sans serveur (REQ-USINE-019)."""

import json
import re
import subprocess
import sys

import artefact
import donnees
import pytest
import yaml
from delivery import charger, lire, verifier
from test_amorcage import USINE, _git, _modifies, _script, creer_application

sys.path.insert(0, str(USINE / "gabarits"))
from page_artefact import (  # noqa: E402, F401 — fixtures du gabarit, essayées ici
    adresse,
    navigateur,
    ouvrir,
)

pytestmark = pytest.mark.req("REQ-USINE-019")

LIVRAISON = {
    "cible": "artefact",
    "page": "src/essai/page/",
    "branche_donnees": "donnees",
    "capacites": {"db": {}, "sample": {"webSearch": True}},
    "calculs": ["src/essai/calculs/part.js"],
}
BASE = {
    "application": "Essai",
    "depot": "nico8494/essai",
    "code": "src/essai/",
    "interface": {"prefixe": "REQ-IHM", "chemins": ["src/essai/page/", "tests/web/"]},
    "zones_sensibles": {"collecte": {"chemins": ["src/essai/collecte/"]}},
    "historique": ["2027-01-01 : création (source : décision de Nicolas du 01/01/2027)"],
}

PAGE = """<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><title>Essai</title></head><body>
<p id="version">__COMMIT__</p><p id="part"></p><p id="note"></p>
<button id="analyser">Analyser</button><p id="avis"></p>
<script src="calculs/part.js"></script>
<script>
const ecrire = (id, texte) => { document.getElementById(id).textContent = texte; };
(async () => {
  const db = await claude.use("db");
  if (!db) return ecrire("note", "Données indisponibles");
  const note = await db.doc("notes/a").get();
  ecrire("note", note.exists ? "Note " + note.data().valeur : "Aucune donnée");
  ecrire("part", String(part(50, 25)));
})();
document.getElementById("analyser").onclick = async () => {
  const sample = await claude.use("sample");
  if (!sample) return ecrire("avis", "Analyse indisponible");
  try {
    const r = await sample("avis", {webSearch: true});
    ecrire("avis", r.truncated ? "Réponse incomplète" : r.text);
  } catch (e) { ecrire("avis", "Échec : " + e.code); }
};
</script></body></html>
"""
TESTS = """import pytest


@pytest.mark.req("REQ-IHM-001")
@pytest.mark.navigateur
@pytest.mark.claude_echec
@pytest.mark.claude_incomplet
def test_page(): ...
"""


def _avec(**modifs):
    return {**BASE, "livraison": {**LIVRAISON, **modifs}}


def _sans(cle):
    return {**BASE, "livraison": {c: v for c, v in LIVRAISON.items() if c != cle}}


# --- Point 1 : section « livraison » de la spec Delivery ---


def test_sans_section_livraison_l_application_reste_sur_serveur():
    assert verifier(BASE) == []
    assert lire(yaml.safe_dump(BASE)).livraison.cible == "serveur"
    assert lire(yaml.safe_dump({**BASE, "livraison": {"cible": "serveur"}})).livraison.page == ""
    assert charger().livraison.artefact is False  # application d'essai, inchangée


def test_cible_artefact_lue():
    livraison = lire(yaml.safe_dump(_avec())).livraison
    assert livraison.artefact and livraison.page == "src/essai/page/"
    assert livraison.branche_donnees == "donnees" and livraison.format_donnees == 1
    assert livraison.capacites == {"db": {}, "sample": {"webSearch": True}}
    assert livraison.calculs == ("src/essai/calculs/part.js",)


@pytest.mark.parametrize(
    ("spec", "motif"),
    [
        ({**BASE, "livraison": {"cible": "cloud"}}, "« cloud » inconnue"),
        ({**BASE, "livraison": None}, "« None » inconnue"),
        ({**BASE, "livraison": "artefact"}, "« None » inconnue"),
        (_sans("page"), "livraison.page manquant"),
        (_avec(page="src/essai/page"), "livraison.page manquant"),
        (_avec(page="src/essai/autre/"), "hors du code ou des chemins d'interface"),
        (_avec(page="page/"), "hors du code ou des chemins d'interface"),
        (_sans("branche_donnees"), "branche_donnees manquante"),
        (_avec(branche_donnees="main"), "ne peut pas être « main »"),
        (_sans("capacites"), "capacites manquantes"),
        (_avec(capacites={}), "capacites manquantes"),
        (_avec(capacites=["db"]), "capacites manquantes"),
        (_avec(format_donnees=0), "format_donnees invalide"),
        (_avec(calculs=["src/essai/page/part.js"]), "dans les chemins d'interface"),
        (_avec(calculs=["scripts/part.js"]), "hors du code"),
        (_avec(calculs="part.js"), "calculs invalide"),
        (_avec(calculs=["src/essai/a/x.js", "src/essai/b/x.js"]), "même nom"),
    ],
)
def test_section_livraison_refusee(spec, motif):
    from check_delivery import verifier as verifier_revision

    (erreur,) = verifier(spec)
    assert motif in erreur
    assert verifier_revision(None, yaml.safe_dump(spec, allow_unicode=True), set()) == [erreur]


# --- Point 5 : page testée, calcul à part ---


@pytest.fixture
def depot(tmp_path):
    """Dépôt d'une application en artefact, avec son `origin/main`."""
    racine, origine = tmp_path / "essai", tmp_path / "origine.git"
    for chemin, texte in {
        "specs/delivery.yaml": yaml.safe_dump(_avec(), allow_unicode=True),
        "src/essai/page/index.html": PAGE,
        "src/essai/calculs/part.js": "const part = (v, pourcent) => (v * pourcent) / 100;\n",
        "tests/web/test_page.py": TESTS,
    }.items():
        (racine / chemin).parent.mkdir(parents=True, exist_ok=True)
        (racine / chemin).write_text(texte, encoding="utf-8")
    subprocess.run(["git", "init", "-q", "--bare", str(origine)], check=True)
    _git(racine, "init", "-q", "-b", "main")
    _git(racine, "remote", "add", "origin", str(origine))
    _commit(racine, "page")
    return racine


def _commit(racine, message):
    _git(racine, "add", "-A")
    _git(racine, "commit", "-qm", message)
    _git(racine, "push", "-q", "origin", "main")
    return _git(racine, "rev-parse", "HEAD")


def _controler(racine):
    return artefact.controler(racine, charger(racine))


def test_page_complete_acceptee_et_serveur_non_concerne(depot):
    assert _controler(depot) == []
    essai = USINE / "tests" / "exemple"
    assert artefact.controler(essai, charger(essai)) == []


@pytest.mark.parametrize("marqueur", ["navigateur", "claude_echec", "claude_incomplet"])
def test_page_sans_un_des_tests_exiges_refusee(depot, marqueur):
    tests = depot / "tests" / "web" / "test_page.py"
    ligne = f"@pytest.mark.{marqueur}\n"
    tests.write_text(TESTS.replace(ligne, f"# {ligne}"), encoding="utf-8")
    (erreur,) = _controler(depot)
    assert f"@pytest.mark.{marqueur}" in erreur


def test_sans_claude_ses_tests_ne_sont_pas_exiges(depot):
    spec = yaml.safe_dump(_avec(capacites={"db": {}}), allow_unicode=True)
    (depot / "specs/delivery.yaml").write_text(spec, encoding="utf-8")
    (depot / "tests/web/test_page.py").write_text("@pytest.mark.navigateur\n", encoding="utf-8")
    assert _controler(depot) == []


def test_page_sans_commit_ou_calcul_absent_refusee(depot):
    (depot / "src/essai/page/index.html").write_text("<!DOCTYPE html>", encoding="utf-8")
    (depot / "src/essai/calculs/part.js").unlink()
    erreurs = _controler(depot)
    assert len(erreurs) == 2
    assert "__COMMIT__" in erreurs[0] and "déclaré mais absent" in erreurs[1]


def test_controle_lance_par_la_ci_et_sans_effet_sur_un_serveur(tmp_path):
    controles = (USINE / ".github/workflows/controles.yml").read_text(encoding="utf-8")
    assert "python .usine/scripts/artefact.py controler" in controles
    serveur = _script(creer_application(tmp_path), "artefact.py", "controler")
    assert serveur.returncode == 0 and "Livraison OK (serveur)" in serveur.stdout


# --- Points 2 et 3 : publication, version, retour arrière ---


def test_page_assemblee_ecart_et_retour_arriere(depot, tmp_path):
    premier = _git(depot, "rev-parse", "HEAD")
    resultat = artefact.assembler(depot, tmp_path / "a", premier)
    assert resultat["fichiers"] == ["calculs/part.js", "index.html"]
    assert resultat["capacites"] == LIVRAISON["capacites"]
    assert premier[:12] in (tmp_path / "a" / "index.html").read_text()
    assert artefact.ecart(depot, premier) == []
    (depot / "README.md").write_text("x")
    _commit(depot, "sans effet sur la page")
    assert artefact.ecart(depot, premier[:12]) == []
    page = depot / "src/essai/page/index.html"
    page.write_text(PAGE.replace("Analyser", "Étudier"), encoding="utf-8")
    second = _commit(depot, "bouton")
    assert artefact.ecart(depot, premier) == ["src/essai/page/index.html"]
    artefact.assembler(depot, tmp_path / "b", second)
    artefact.assembler(depot, tmp_path / "c", premier)
    assert "Étudier" in (tmp_path / "b" / "index.html").read_text(encoding="utf-8")
    assert "Analyser" in (tmp_path / "c" / "index.html").read_text(encoding="utf-8")


def test_publication_refusee_hors_de_main(depot, tmp_path):
    _git(depot, "checkout", "-q", "-b", "usine/essai")
    (depot / "src/essai/page/a.css").write_text("p{}")
    _git(depot, "add", "-A")
    _git(depot, "commit", "-qm", "brouillon")
    with pytest.raises(artefact.Refus, match="n'est pas sur main"):
        artefact.assembler(depot, tmp_path / "a", _git(depot, "rev-parse", "HEAD"))
    with pytest.raises(artefact.Refus, match="n'est pas un commit"):
        artefact.assembler(depot, tmp_path / "a", "main")


def test_l_usine_n_a_aucun_outil_de_publication():
    for chemin in (USINE / ".github" / "workflows").glob("*.yml"):
        for outils in re.findall(r'--allowedTools "([^"]*)"', chemin.read_text(encoding="utf-8")):
            assert "mcp__" not in outils and "Artifact" not in outils, chemin.name


# --- Point 4 : données ---


@pytest.fixture
def jeu(tmp_path):
    dossier = tmp_path / "jeu"
    (dossier / "cours").mkdir(parents=True)
    (dossier / "cours" / "a.json").write_text('{"cours": 10}', encoding="utf-8")
    (dossier / "resume.json").write_text('{"nombre": 1}', encoding="utf-8")
    assert donnees.sceller(dossier, 1) == []
    return dossier


def test_jeu_scelle_accepte_et_format_inconnu_refuse(jeu):
    assert donnees.verifier(jeu, 1) == []
    assert donnees.verifier(jeu, 2) == ["format 1 inconnu (attendu 2)"]


@pytest.mark.parametrize(
    ("abimer", "motif"),
    [
        (lambda d: (d / "resume.json").unlink(), "annoncé mais absent"),
        (lambda d: (d / "resume.json").write_text('{"nombre": 2}'), "contenu différent"),
        (lambda d: (d / "resume.json").write_text('{"nombre":'), "contenu différent"),
        (lambda d: (d / "b.json").write_text('{"x": 1}'), "non annoncé"),
        (lambda d: (d / "manifeste.json").unlink(), "absent ou illisible"),
        (lambda d: (d / "manifeste.json").write_text('{"format": 1}'), "incomplet"),
    ],
)
def test_jeu_incomplet_refuse(jeu, abimer, motif):
    abimer(jeu)
    (erreur,) = donnees.verifier(jeu, 1)
    assert motif in erreur


def test_collecte_illisible_ou_vide_jamais_scellee(jeu, tmp_path):
    (jeu / "resume.json").write_text('{"nombre":')
    assert donnees.sceller(jeu, 1) == ["resume.json : JSON illisible ou coupé"]
    assert not (jeu / "manifeste.json").exists()
    (jeu / "resume.json").write_text(json.dumps({"x": "a" * 300_000}))
    assert "256 Kio" in donnees.sceller(jeu, 1)[0]
    vide = tmp_path / "vide"
    vide.mkdir()
    assert donnees.sceller(vide, 1) == ["aucune donnée collectée"]


def test_donnees_ecrites_sur_leur_branche_jamais_sur_main(depot, jeu):
    avant = _git(depot, "rev-parse", "origin/main")
    assert donnees.pousser(depot, jeu, "main", 1) == ["branche de données « main » refusée"]
    assert donnees.pousser(depot, jeu, "donnees", 1) == []
    (jeu / "resume.json").unlink()
    assert donnees.pousser(depot, jeu, "donnees", 1) != []
    assert donnees.sceller(jeu, 1) == [] and donnees.pousser(depot, jeu, "donnees", 1) == []
    _git(depot, "fetch", "-q", "origin", "main", "donnees:refs/remotes/origin/donnees")
    fichiers = _git(depot, "ls-tree", "-r", "--name-only", "origin/donnees").splitlines()
    assert fichiers == ["cours/a.json", "manifeste.json"]
    assert _git(depot, "rev-parse", "origin/main") == avant
    assert _git(depot, "status", "--porcelain") == ""


# --- Points 6 et 7 : secrets et modèle ---


def test_variante_artefact_conforme_des_l_amorcage(tmp_path):
    application = creer_application(tmp_path, "application-artefact")
    for nom, args in (
        ("check_specs.py", ()),
        ("check_traceability.py", ()),
        ("gen_architecture.py", ("--check",)),
        ("check_delivery.py", ("main", "")),
        ("check_fondation.py", ("main", "")),
        ("artefact.py", ("controler",)),
    ):
        resultat = _script(application, nom, *args)
        assert resultat.returncode == 0, (nom, resultat.stdout, resultat.stderr)
    modifies = _modifies(application, "main")
    titre = "PR SPEC-Delivery : amorçage"
    for nom, args in (
        ("check_titre.py", (str(modifies), titre, "nico8494", "main")),
        ("check_perimeter.py", (str(modifies), "main")),
    ):
        assert _script(application, nom, *args).returncode == 0, nom
    assert charger(application).livraison.artefact
    for absent in ("Dockerfile", "infra", "deploy"):
        assert not (application / absent).exists()
        assert f"/{absent}" not in (application / ".github/CODEOWNERS").read_text()
    for fichier in application.rglob("*"):
        if fichier.is_file() and not {".git", ".usine"} & set(fichier.parts):
            assert "__APP__" not in fichier.read_text(encoding="utf-8"), fichier


def test_collecte_du_modele_sans_secret_ni_ecriture_sur_main():
    chemin = USINE / "modeles/application-artefact/.github/workflows/collecte.yml"
    workflow = yaml.safe_load(chemin.read_text(encoding="utf-8"))
    etapes = [str(e.get("run", "")) for e in workflow["jobs"]["collecte"]["steps"]]
    ordre = [
        next(i for i, e in enumerate(etapes) if motif in e)
        for motif in ("-m __APP__.collecte", "donnees.py sceller", "gitleaks", "donnees.py pousser")
    ]
    assert ordre == sorted(ordre)
    assert not any("git push" in e for e in etapes)
    assert workflow["permissions"] == {"contents": "write"}


# --- Gabarit de test de la page, essayé dans un vrai navigateur ---


@pytest.fixture(scope="session")
def page_assemblee(tmp_path_factory):
    dossier = tmp_path_factory.mktemp("page")
    (dossier / "calculs").mkdir()
    (dossier / "index.html").write_text(PAGE.replace("__COMMIT__", "essai"), encoding="utf-8")
    (dossier / "calculs" / "part.js").write_text("const part = (v, p) => (v * p) / 100;\n")
    return dossier


@pytest.mark.parametrize(
    ("claude", "attendu"),
    [
        ({"texte": "Solide"}, "Solide"),
        ({"texte": "Sol", "incomplet": True}, "Réponse incomplète"),
        ({"erreur": "rate_limited"}, "Échec : rate_limited"),
        (None, "Analyse indisponible"),
    ],
)
def test_gabarit_de_page_dans_un_navigateur(ouvrir, claude, attendu):  # noqa: F811
    page = ouvrir(base={"notes/a": {"valeur": 3}}, claude=claude)
    page.wait_for_function("document.getElementById('part').textContent !== ''")
    assert page.inner_text("#version") == "essai"
    assert page.inner_text("#note") == "Note 3"
    assert page.inner_text("#part") == "12.5"
    page.click("#analyser")
    page.wait_for_function("document.getElementById('avis').textContent !== ''")
    assert page.inner_text("#avis") == attendu
    demandes = page.evaluate("simule.demandes")
    assert demandes == ([{"demande": "avis", "webSearch": True}] if claude else [])


def test_gabarit_sans_base_ni_donnee(ouvrir):  # noqa: F811
    for base, attendu in ((None, "Données indisponibles"), ({}, "Aucune donnée")):
        page = ouvrir(base=base)
        page.wait_for_function("document.getElementById('note').textContent !== ''")
        assert page.inner_text("#note") == attendu
