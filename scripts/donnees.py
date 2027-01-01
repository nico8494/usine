"""Données collectées d'une application livrée en artefact (REQ-USINE-019).

Usage :
  donnees.py sceller <dossier>      après la collecte : écrit le manifeste (format, empreintes)
  donnees.py verifier <dossier>     avant toute copie dans l'artefact : refuse un jeu incomplet
  donnees.py pousser <dossier>      écrit le jeu sur la branche de données, jamais sur main

Le jeu est un dossier de fichiers JSON, un objet par fichier, et `manifeste.json`. Le format et
la branche viennent de la section « livraison » de la spec Delivery.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from delivery import BRANCHES_INTERDITES, charger, racine_app  # noqa: E402

MANIFESTE = "manifeste.json"
# Taille d'un document de la base d'un artefact, sans ses espaces.
OCTETS_MAX = 256 * 1024
AUTEUR = ("-c", "user.name=collecte", "-c", "user.email=collecte@users.noreply.github.com")


def _empreinte(chemin: Path) -> str:
    return hashlib.sha256(chemin.read_bytes()).hexdigest()


def _jeu(dossier: Path) -> dict[str, Path]:
    return {
        f.relative_to(dossier).as_posix(): f
        for f in sorted(dossier.rglob("*"))
        if f.is_file() and f.name != MANIFESTE
    }


def _illisible(nom: str, chemin: Path) -> str | None:
    """REQ-USINE-019 : chaque fichier est un objet JSON non vide, à la taille d'un document."""
    if chemin.suffix != ".json":
        return f"{nom} : seuls des fichiers JSON sont copiés"
    try:
        contenu = json.loads(chemin.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return f"{nom} : JSON illisible ou coupé"
    if not isinstance(contenu, dict) or not contenu:
        return f"{nom} : objet JSON non vide attendu"
    compact = json.dumps(contenu, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    if len(compact) > OCTETS_MAX:
        return f"{nom} : plus de 256 Kio, à découper"
    return None


def sceller(dossier: Path, version: int, instant: datetime | None = None) -> list[str]:
    """REQ-USINE-019 : écrit le manifeste d'un jeu complet ; sinon, erreurs et aucun manifeste."""
    (dossier / MANIFESTE).unlink(missing_ok=True)
    jeu = _jeu(dossier)
    if not jeu:
        return ["aucune donnée collectée"]
    erreurs = [e for nom, chemin in jeu.items() if (e := _illisible(nom, chemin))]
    if erreurs:
        return erreurs
    manifeste = {
        "format": version,
        "collecte": (instant or datetime.now(UTC)).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "fichiers": {nom: _empreinte(chemin) for nom, chemin in jeu.items()},
    }
    texte = json.dumps(manifeste, ensure_ascii=False, indent=2) + "\n"
    (dossier / MANIFESTE).write_text(texte, encoding="utf-8")
    return []


def verifier(dossier: Path, version: int) -> list[str]:
    """REQ-USINE-019 : motifs de refus d'un jeu ; la copie n'a lieu que s'il n'y en a aucun."""
    try:
        manifeste = json.loads((dossier / MANIFESTE).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return [f"{MANIFESTE} absent ou illisible"]
    if not isinstance(manifeste, dict) or manifeste.get("format") != version:
        recu = manifeste.get("format") if isinstance(manifeste, dict) else None
        return [f"format {recu} inconnu (attendu {version})"]
    annonces = manifeste.get("fichiers")
    if not isinstance(annonces, dict) or not annonces or not manifeste.get("collecte"):
        return [f"{MANIFESTE} incomplet"]
    jeu = _jeu(dossier)
    erreurs = [f"{nom} : annoncé mais absent" for nom in annonces if nom not in jeu]
    for nom, chemin in jeu.items():
        if nom not in annonces:
            erreurs.append(f"{nom} : présent mais non annoncé")
        elif _empreinte(chemin) != annonces[nom]:
            erreurs.append(f"{nom} : contenu différent du manifeste")
        elif erreur := _illisible(nom, chemin):
            erreurs.append(erreur)
    return erreurs


def _git(racine: Path, *args: str, tolere: bool = False) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *AUTEUR, *args], cwd=racine, check=not tolere, capture_output=True, text=True
    )


def pousser(racine: Path, dossier: Path, branche: str, version: int) -> list[str]:
    """REQ-USINE-019 : remplace le jeu de la branche de données, jamais main, sans push forcé."""
    if not branche or branche in BRANCHES_INTERDITES:
        return [f"branche de données « {branche} » refusée"]
    erreurs = verifier(dossier, version)
    if erreurs:
        return erreurs
    reference = f"refs/heads/{branche}"
    existe = bool(_git(racine, "ls-remote", "origin", reference).stdout.strip())
    parent: list[str] = []
    if existe:
        _git(racine, "fetch", "-q", "--depth", "1", "origin", reference)
        parent = ["-p", _git(racine, "rev-parse", "FETCH_HEAD").stdout.strip()]
    with tempfile.TemporaryDirectory() as temporaire:
        arbre = Path(temporaire) / "jeu"
        _git(racine, "worktree", "add", "--detach", "--no-checkout", str(arbre))
        try:
            _git(arbre, "read-tree", "--empty")
            shutil.copytree(dossier, arbre, dirs_exist_ok=True)
            _git(arbre, "add", "-A", "-f")
            collecte = json.loads((dossier / MANIFESTE).read_text(encoding="utf-8"))["collecte"]
            contenu = _git(arbre, "write-tree").stdout.strip()
            message = f"Collecte du {collecte}"
            commit = _git(arbre, "commit-tree", contenu, *parent, "-m", message).stdout.strip()
            _git(arbre, "push", "-q", "origin", f"{commit}:{reference}")
        finally:
            _git(racine, "worktree", "remove", "--force", str(arbre), tolere=True)
    return []


def main(argv: list[str]) -> int:
    if len(argv) != 2 or argv[0] not in {"sceller", "verifier", "pousser"}:
        print(__doc__)
        return 2
    livraison = charger().livraison
    if not livraison.artefact:
        print("Refusé : application livrée sur serveur, aucune branche de données")
        return 1
    dossier = Path(argv[1])
    if argv[0] == "sceller":
        erreurs = sceller(dossier, livraison.format_donnees)
    elif argv[0] == "verifier":
        erreurs = verifier(dossier, livraison.format_donnees)
    else:
        erreurs = pousser(
            racine_app(), dossier, livraison.branche_donnees, livraison.format_donnees
        )
    for erreur in erreurs:
        print(f"Refusé : {erreur}")
    if not erreurs:
        print("Données OK.")
    return 1 if erreurs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
