"""Application livrée sous forme d'artefact Claude (REQ-USINE-019).

Usage :
  artefact.py controler                       contrôle de la CI : page datable et testée
  artefact.py assembler <dossier> --essai     page du dossier de travail, pour les tests
  artefact.py assembler <dossier> <commit>    page d'un commit de main, à publier par la console
  artefact.py ecart <commit publié>           ce qui a changé sur main depuis la publication

Seule la console publie, après le « oui » de Nicolas : ce script prépare les fichiers, il ne
publie rien. Une application livrée sur serveur n'est pas concernée : « controler » l'accepte.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path, PurePosixPath

sys.path.insert(0, str(Path(__file__).resolve().parent))

from delivery import FICHIER_DELIVERY, Profil, charger, lire, racine_app  # noqa: E402

ACCUEIL = "index.html"
MARQUE = "__COMMIT__"
DOSSIER_CALCULS = "calculs"
PRINCIPALE = "origin/main"


class Refus(Exception):
    """Motif explicite, affiché sans trace."""


def _marqueurs(racine: Path) -> set[str]:
    """REQ-USINE-019 : marqueurs pytest posés dans les tests de l'application."""
    trouves: set[str] = set()
    for fichier in sorted((racine / "tests").rglob("*.py")):
        texte = fichier.read_text(encoding="utf-8")
        trouves |= set(re.findall(r"^\s*@pytest\.mark\.(\w+)", texte, re.MULTILINE))
    return trouves


def controler(racine: Path, profil: Profil) -> list[str]:
    """REQ-USINE-019 : la page affiche son commit ; elle est testée dans un navigateur, échec et
    réponse incomplète de Claude compris. Sans page encore écrite (amorçage) : rien à vérifier."""
    livraison = profil.livraison
    accueil = racine / livraison.page / ACCUEIL
    if not livraison.artefact or not accueil.is_file():
        return []
    erreurs = []
    if MARQUE not in accueil.read_text(encoding="utf-8"):
        erreurs.append(f"{livraison.page}{ACCUEIL} : la marque {MARQUE} manque (commit publié)")
    for calcul in livraison.calculs:
        if not (racine / calcul).is_file():
            erreurs.append(f"{calcul} : fichier de calcul déclaré mais absent")
    attendus = {"navigateur": "aucun test de la page dans un navigateur"}
    if "sample" in livraison.capacites:
        attendus["claude_echec"] = "aucun test d'un échec de Claude"
        attendus["claude_incomplet"] = "aucun test d'une réponse incomplète de Claude"
    presents = _marqueurs(racine)
    for marqueur, motif in attendus.items():
        if marqueur not in presents:
            erreurs.append(f"page : {motif} (@pytest.mark.{marqueur})")
    return erreurs


def _git(racine: Path, *args: str) -> bytes:
    sortie = subprocess.run(["git", *args], cwd=racine, capture_output=True)
    if sortie.returncode:
        raise Refus(f"git {args[0]} : {sortie.stderr.decode(errors='replace').strip()}")
    return sortie.stdout


def _commit_de_main(racine: Path, commit: str) -> str:
    """REQ-USINE-019 : seul un commit déjà sur main se publie (retour arrière compris)."""
    if not re.fullmatch(r"[0-9a-f]{7,40}", commit):
        raise Refus(f"« {commit} » n'est pas un commit")
    complet = _git(racine, "rev-parse", "--verify", f"{commit}^{{commit}}").decode().strip()
    ancetre = subprocess.run(
        ["git", "merge-base", "--is-ancestor", complet, PRINCIPALE], cwd=racine, capture_output=True
    )
    if ancetre.returncode:
        raise Refus(f"{commit} n'est pas sur main : rien à publier")
    return complet


def _fichiers(racine: Path, commit: str | None, profil: Profil) -> dict[str, bytes]:
    """Chemin publié → contenu : la page à la racine, les calculs dans `calculs/`."""
    page = profil.livraison.page
    if commit is None:
        sources = [
            f.relative_to(racine).as_posix()
            for f in sorted((racine / page).rglob("*"))
            if f.is_file()
        ]
    else:
        brut = _git(racine, "ls-tree", "-r", "-z", "--name-only", commit, "--", page)
        sources = [nom for nom in brut.decode().split("\0") if nom]

    def contenu(chemin: str) -> bytes:
        if commit is not None:
            return _git(racine, "show", f"{commit}:{chemin}")
        if not (racine / chemin).is_file():
            raise Refus(f"{chemin} absent")
        return (racine / chemin).read_bytes()

    publies = {nom.removeprefix(page): contenu(nom) for nom in sources}
    for calcul in profil.livraison.calculs:
        publies[f"{DOSSIER_CALCULS}/{PurePosixPath(calcul).name}"] = contenu(calcul)
    return publies


def assembler(racine: Path, sortie: Path, commit: str | None) -> dict:
    """REQ-USINE-019 : écrit les fichiers à publier et renvoie commit, fichiers et capacités."""
    if commit is not None:
        commit = _commit_de_main(racine, commit)
        profil = lire(_git(racine, "show", f"{commit}:{FICHIER_DELIVERY}").decode())
    else:
        profil = charger(racine)
    if not profil.livraison.artefact:
        raise Refus("application livrée sur serveur : aucun artefact")
    if sortie.exists() and any(sortie.iterdir()):
        raise Refus(f"{sortie} n'est pas vide")
    fichiers = _fichiers(racine, commit, profil)
    accueil = fichiers.get(ACCUEIL, b"").decode("utf-8")
    if MARQUE not in accueil:
        raise Refus(f"{ACCUEIL} absent ou sans la marque {MARQUE}")
    version = commit[:12] if commit else "essai"
    fichiers[ACCUEIL] = accueil.replace(MARQUE, version).encode("utf-8")
    for nom, contenu in fichiers.items():
        cible = sortie / nom
        cible.parent.mkdir(parents=True, exist_ok=True)
        cible.write_bytes(contenu)
    return {
        "commit": version,
        "fichiers": sorted(fichiers),
        "capacites": profil.livraison.capacites,
        "format_donnees": profil.livraison.format_donnees,
    }


def ecart(racine: Path, publie: str) -> list[str]:
    """REQ-USINE-019 : fichiers de la page ou des calculs changés sur main depuis `publie`."""
    publie = _commit_de_main(racine, publie)
    livraison = lire(_git(racine, "show", f"{PRINCIPALE}:{FICHIER_DELIVERY}").decode()).livraison
    chemins = [livraison.page, *livraison.calculs, FICHIER_DELIVERY]
    brut = _git(racine, "diff", "-z", "--name-only", publie, PRINCIPALE, "--", *chemins)
    return [nom for nom in brut.decode().split("\0") if nom]


def main(argv: list[str]) -> int:
    racine = racine_app()
    try:
        if argv == ["controler"]:
            try:
                profil = charger(racine)
            except (FileNotFoundError, ValueError) as erreur:
                # Spec Delivery absente ou invalide : c'est au contrôle « fondation » de le dire.
                print(f"Livraison non contrôlée : {erreur}")
                return 0
            erreurs = controler(racine, profil)
            for erreur in erreurs:
                print(erreur)
            if not erreurs:
                print(f"Livraison OK ({profil.livraison.cible}).")
            return 1 if erreurs else 0
        if len(argv) == 3 and argv[0] == "assembler":
            commit = None if argv[2] == "--essai" else argv[2]
            resultat = assembler(racine, Path(argv[1]), commit)
            print(json.dumps(resultat, ensure_ascii=False, indent=2))
            return 0
        if len(argv) == 2 and argv[0] == "ecart":
            changes = ecart(racine, argv[1])
            print("\n".join(["À publier :", *changes]) if changes else "Page à jour avec main.")
            return 0
    except Refus as refus:
        print(f"Refusé : {refus}")
        return 1
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
